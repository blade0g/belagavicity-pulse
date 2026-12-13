"""
Offline planner for the Civic Agent.

The agent loop normally asks Gemma to (1) pick a tool and (2) write the final answer.
When Gemma is unavailable (no API key, no Ollama, network down) this module plays the
LLM's role with deterministic rules, emitting the same JSON protocol the loop expects:

    {"action": "call_tool", "tool": ..., "params": {...}}
    {"action": "final_answer", "text": ...}

Every fact in the final answer is read from a real tool result, so the agent's
"no unverified facts" guarantee still holds.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from app.database import SessionLocal
from app.models import Ward

OFFLINE_NOTE = "(Answered by CityPulse's built-in planner; add a GOOGLE_API_KEY for Gemma-written explanations.)"

_EVENT_KEYWORDS: list[tuple[str, str]] = [
    (r"pipe|burst", "pipe_burst"),
    (r"flood|monsoon|nallah|nala\b|waterlog", "monsoon_nallah_flood"),
    (r"festival|ganesh|dasara|dussehra|procession|crowd", "festival"),
    (r"protest|strike|rally|session|dharna", "protest"),
    (r"heat|summer|drought|water stress|shortage", "heatwave"),
]
_EVENT_LABELS = {
    "heatwave": "Summer water stress / heatwave",
    "festival": "Ganesh / Dasara festival crowds",
    "pipe_burst": "Water main pipe burst",
    "protest": "Protest / council session",
    "monsoon_nallah_flood": "Monsoon nallah flood",
}


# --------------------------------------------------------------------------- parsing


def _split_conversation(conv: str) -> list[tuple[str, str]]:
    parts = re.split(r"(?m)^(USER|ASSISTANT): ", conv)
    msgs = [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
    return [(r, c) for r, c in msgs if not c.startswith("(respond with a single JSON")]


def _analyse(conv: str) -> tuple[str, Optional[tuple[str, dict, dict]]]:
    """Return (latest real user question, (tool, params, result) of the newest tool result after it)."""
    msgs = _split_conversation(conv)
    q_idx = -1
    for i, (role, content) in enumerate(msgs):
        if role == "USER" and not content.startswith(("TOOL_RESULT", "ERROR:")):
            q_idx = i
    question = msgs[q_idx][1] if q_idx >= 0 else ""
    last_result = None
    params_by_tool: dict[str, dict] = {}
    for role, content in msgs[q_idx + 1:] if q_idx >= 0 else []:
        if role == "ASSISTANT" and content.startswith("{"):
            try:
                j = json.loads(content)
                if j.get("action") == "call_tool":
                    params_by_tool[j.get("tool", "")] = j.get("params") or {}
            except Exception:
                pass
        m = re.match(r"TOOL_RESULT for (\w+):\n(.*?)\n\nContinue:", content, re.S)
        if role == "USER" and m:
            try:
                last_result = (m.group(1), params_by_tool.get(m.group(1), {}), json.loads(m.group(2)))
            except Exception:
                pass
    return question, last_result


def _ward_names() -> list[str]:
    db = SessionLocal()
    try:
        return [w.name for w in db.query(Ward).order_by(Ward.id).all()]
    finally:
        db.close()


def _find_ward(text: str, wards: list[str]) -> Optional[str]:
    t = text.lower()
    m = re.search(r"ward\s*(?:no\.?|number|#)?\s*(\d{1,2})\b", t)
    if m:
        n = m.group(1)
        for w in wards:
            if re.match(rf"bcc ward {n}\b", w.lower()):
                return w
    for w in wards:
        if "—" in w:
            loc = w.split("—", 1)[1].strip().lower()
            if loc and re.search(rf"\b{re.escape(loc)}\b", t):
                return w
    return None


def _find_named(text: str, names: list[str]) -> Optional[str]:
    t = text.lower()
    for n in sorted(set(names), key=len, reverse=True):
        if n and n.lower() in t:
            return n
    return None


def _signal_and_segment_names() -> tuple[list[str], list[str], Optional[str]]:
    from app.services import risk_zones, traffic

    db = SessionLocal()
    try:
        feed = traffic.get_traffic_feed(db)
        segs = risk_zones.get_risk_segments(db)
    finally:
        db.close()
    worst = max(feed, key=lambda s: s.get("congestion_pct", 0), default=None)
    return (
        [s.get("name", "") for s in feed],
        [s.get("name", "") for s in segs],
        worst.get("name") if worst else None,
    )


def _final(text: str) -> str:
    return json.dumps({"action": "final_answer", "text": text})


def _call(tool: str, params: dict[str, Any], why: str) -> str:
    return json.dumps({"action": "call_tool", "tool": tool, "params": params, "reasoning": f"Offline planner: {why}"})


# --------------------------------------------------------------------------- planning


def _plan(question: str) -> str:
    q = question.lower()
    wards = _ward_names()
    ward = _find_ward(question, wards)
    need_ward = (
        "Which ward or area do you mean? Try a locality such as Tilakwadi, Shahapur or Kanabargi, "
        "or a ward number such as Ward 21."
    )

    if re.search(r"\b(file|raise|register|lodge|submit|report)\b.*\bcomplaint", q) or re.search(r"\bcomplaint\b.*\b(file|raise|register|lodge)\b", q):
        if not ward:
            return _final("I can file that complaint, but I need the ward. " + need_ward)
        category = "other"
        for pat, cat in [
            (r"no water|no supply|not coming|nothing", "no-supply"),
            (r"pressure|trickle|slow", "low-pressure"),
            (r"leak|burst|overflow", "leakage"),
            (r"dirty|contamina|smell|muddy|colou?r|sewage", "contamination"),
        ]:
            if re.search(pat, q):
                category = cat
                break
        return _call("file_complaint", {"ward_name": ward, "category": category, "description": question.strip()[:300]}, f"filing a {category} complaint for {ward}")

    if not (ward and "complaint" in q):
        for pat, event in _EVENT_KEYWORDS:
            if re.search(pat, q):
                if event == "heatwave" and not re.search(r"stress|simulat|what if|scenario|cascade|resilien|heatwave", q):
                    continue
                return _call("run_metabolism_stress_test", {"event_type": event}, f"simulating {_EVENT_LABELS[event]}")

    if not ward and re.search(r"\b(worst|most|highest|top|rank|neediest|critical|priority|dry|lowest)\b", q) and re.search(r"ward|water|supply|health|risk|area|locality|neighbou?rhood", q):
        metric = "health_risk" if re.search(r"health|disease|dengue|mosquito|illness", q) else "water_priority"
        return _call("rank_wards", {"metric": metric, "limit": 5}, f"ranking wards by {metric.replace('_', ' ')}")

    if re.search(r"\b(bus|route|commute|trust score|transport|nwkrtc|kstrtc)\b", q):
        m = re.search(r"from\s+(.+?)\s+to\s+(.+?)\s*(?:[?.!,]|$| at | in the )", question, re.I)
        if m:
            return _call("get_trust_score_route", {"from_area": m.group(1).strip(), "to_area": m.group(2).strip()}, "ranking bus routes by trust score")
        return _final("Tell me where you are travelling from and to, for example: 'Best bus from Tilakwadi to Camp'.")

    signals, segments, worst = _signal_and_segment_names()

    if re.search(r"accident|black ?spot|crash|risk zone|unsafe|dangerous|hard brak|swerv|road risk", q):
        area = _find_named(question, segments + signals) or (ward.split("—", 1)[-1].strip() if ward else None) or "College Road"
        return _call("check_risk_zone", {"area": area}, f"checking accident risk around {area}")

    if re.search(r"traffic|congest|signal|\bjam\b|junction|ambulance|gridlock", q):
        area = _find_named(question, signals) or worst or "College Road"
        return _call("get_traffic_status", {"area": area}, f"checking live congestion at {area}")

    if re.search(r"health|disease|dengue|malaria|mosquito|fever|outbreak|illness|sick|stagnant|epidemic", q):
        if not ward:
            return _final("Which ward should I check the health risk for? " + need_ward)
        return _call("get_ward_health_risk", {"ward_name": ward}, f"reading the Health Watch score for {ward}")

    if ward and re.search(r"complaint|water|supply|tanker|leak|pressure|dirty|contamin|issue|problem", q):
        return _call("get_water_complaints", {"ward_name": ward}, f"listing water complaints for {ward}")

    if ward:
        return _call("get_ward_health_risk", {"ward_name": ward}, f"reading the Health Watch score for {ward}")

    return _call("search_civic_knowledge", {"query": question.strip()[:200]}, "searching the civic complaint knowledge base")


# --------------------------------------------------------------------------- composing


def _risk_word(score: float) -> str:
    return "high" if score >= 65 else "moderate" if score >= 40 else "low"


def _compose(tool: str, params: dict, r: dict) -> str:
    if not r.get("ok", True):
        msg = r.get("message") or r.get("error") or "the tool could not answer."
        known = r.get("known_wards")
        extra = f" Some wards I know: {', '.join(known[:5])}." if known else ""
        return f"I tried `{tool}` but it reported: {msg}{extra}"

    if tool == "get_ward_health_risk":
        f = r.get("features") or {}
        s = float(r.get("risk_score") or 0)
        return (
            f"{r['ward_name']} has a Health Watch risk score of {s:.1f}/100 ({_risk_word(s)} risk, trend {r.get('trend', 'flat')}). "
            f"Inputs: {f.get('stagnant_reports_7d', 0)} stagnant-water reports and {f.get('complaint_count_7d', 0)} complaints in the last 7 days, "
            f"temperature {f.get('temp_c', '?')}°C ({f.get('temp_anomaly_c', 0):+} vs normal). "
            "Score = stagnant water 30% + heat anomaly 25% + complaint density 25% + water stress 20%. This is an early-warning indicator, not a medical diagnosis."
        )

    if tool == "get_water_complaints":
        items = r.get("complaints") or []
        if not items:
            return f"{r['ward_name']} has no water complaints on record right now."
        lines = [f"{r['ward_name']} has {r.get('count', len(items))} water complaint(s):"]
        for c in items[:5]:
            lines.append(f"- #{c.get('id')} {c.get('type', 'other')}: {c.get('description', '')[:90]} (status: {c.get('status')})")
        return "\n".join(lines)

    if tool == "file_complaint":
        c = r.get("complaint") or {}
        return (
            f"Complaint #{c.get('id')} filed for {c.get('ward_name') or params.get('ward_name')}: "
            f"{c.get('type') or params.get('category')} — \"{(c.get('description') or params.get('description', ''))[:100]}\" "
            f"(status: {c.get('status', 'open')})."
        )

    if tool == "rank_wards":
        rows = r.get("ranking") or []
        if r.get("metric") == "health_risk":
            lines = ["Wards with the highest health risk right now:"]
            for i, w in enumerate(rows, 1):
                lines.append(f"{i}. {w['ward_name']} — risk {w['risk_score']}/100 (trend {w.get('trend')})")
        else:
            lines = ["Wards with the highest water-distribution priority (neediest first):"]
            for i, w in enumerate(rows, 1):
                lines.append(
                    f"{i}. {w['ward_name']} — fairness score {w['fairness_score']}, {w.get('days_since_supply')} days since last supply, "
                    f"priority {w.get('priority')}"
                )
        return "\n".join(lines)

    if tool == "get_traffic_status":
        sigs = r.get("signals") or []
        lines = [f"Traffic around {r.get('area')}:"]
        for s in sigs[:4]:
            lines.append(f"- {s.get('name')}: {s.get('congestion_pct', 0):.0f}% congestion, queue {s.get('queue_length', '?')} vehicles ({s.get('status')})")
        for e in (r.get("events") or [])[:2]:
            lines.append(f"- Event: {e.get('title') or e.get('location')}")
        return "\n".join(lines) if len(lines) > 1 else f"No live signal data matched {r.get('area')}."

    if tool == "check_risk_zone":
        segs = sorted(r.get("segments") or [], key=lambda s: s.get("risk_score", 0), reverse=True)
        lines = [f"Accident risk near {r.get('area')}:"]
        for s in segs[:3]:
            lines.append(f"- {s.get('name')}: risk {s.get('risk_score')}/100, {s.get('hard_braking_events')} hard brakes, {s.get('swerving_events')} swerves, {s.get('accident_count')} accident(s)")
        spots = r.get("black_spots") or []
        if spots:
            names = ", ".join(str(b.get("name")) for b in spots[:4])
            lines.append(f"- Reported black spots nearby: {names}")
        return "\n".join(lines)

    if tool == "get_trust_score_route":
        alts = ", ".join(r.get("alternatives") or [])
        return (
            f"Best option from {r.get('from_area')} to {r.get('to_area')} at {r.get('time_slot')}: {r.get('recommended_route')} "
            f"(trust score {r.get('trust_score')}). {r.get('reasoning', '')}" + (f" Alternatives: {alts}." if alts else "")
        )

    if tool == "run_metabolism_stress_test":
        vb, va = r.get("vitals_before", {}), r.get("vitals_after", {})
        label = _EVENT_LABELS.get(r.get("event_type", ""), r.get("event_type"))
        return (
            f"Stress test — {label}: city resilience falls from {r.get('resilience_before')} to {r.get('resilience_after')}. "
            f"Water pressure {vb.get('water_pressure')}% → {va.get('water_pressure')}%, traffic flow {vb.get('traffic_flow')}% → {va.get('traffic_flow')}%, "
            f"grid load {vb.get('energy_load')}% → {va.get('energy_load')}%, air quality index {vb.get('air_quality_index')} → {va.get('air_quality_index')}. "
            "These figures come from the simulated cascade model."
        )

    if tool == "search_civic_knowledge":
        ms = r.get("matches") or []
        if not ms:
            return "I found nothing relevant in the civic complaint records."
        lines = ["Closest matches in the civic records:"]
        for m in ms[:3]:
            lines.append(f"- [{m.get('source')}] {str(m.get('text'))[:160]}")
        return "\n".join(lines)

    return json.dumps(r, default=str)[:600]


# --------------------------------------------------------------------------- entry point


async def offline_llm(system: str, conversation: str, *, kind: str = "decision") -> str:
    question, last = _analyse(conversation)
    if last:
        tool, params, result = last
        return _final(_compose(tool, params, result) + "\n\n" + OFFLINE_NOTE)
    if not question:
        return _final("Ask me about a ward or area: water, traffic, accident risk, bus routes, health risk, or a city stress test.")
    return _plan(question)
