from sqlalchemy.orm import Session

from app.models import RoadSegment
from app.services.data_sources import DataTier, source_badge
from app.services.gemma import gemma

# Sourced black spots — 2019 study using South Traffic Police data, plus
# reported ROB/NH-48 anchors. Coordinates from Nominatim/Photon OSM lookups
# (cached in app/data/geocode_cache.json); unresolved anchors omitted.
REPORTED_BLACK_SPOTS = [
    {"name": "College Road", "lat": 15.83349, "lng": 74.51039},
    {"name": "Gogte Circle", "lat": 15.84797, "lng": 74.50694},
    {"name": "Shri Atal Bihari Vajpayee Marg", "lat": 15.84026, "lng": 74.50833},
    {"name": "Bemco Cross", "lat": 15.81906, "lng": 74.49274},
    {"name": "Khadarawadi Cross", "lat": 15.81079, "lng": 74.47571},
    {"name": "Third Gate ROB (Belagavi-Khanapur Road)", "lat": 15.82730, "lng": 74.49958},
    # TODO: NH-48 stretch near Bedekollamath — locality not resolved in OSM;
    # add coordinates once geocoded.
]


def get_reported_black_spots() -> list[dict]:
    return [
        {
            **spot,
            "zone_type": "reported_black_spot",
            **source_badge(DataTier.REPORTED, "Publicly reported accident black spot"),
        }
        for spot in REPORTED_BLACK_SPOTS
    ]


def get_risk_segments(db: Session, week: int = 4) -> list[dict]:
    segments = (
        db.query(RoadSegment)
        .filter(RoadSegment.week_index == week)
        .order_by(RoadSegment.risk_score.desc())
        .all()
    )
    return [_segment_to_dict(s) for s in segments]


def _segment_to_dict(s: RoadSegment) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "coordinates": s.coordinates,
        "hard_braking_events": s.hard_braking_events,
        "swerving_events": s.swerving_events,
        "speed_variance": s.speed_variance,
        "risk_score": s.risk_score,
        "accident_count": s.accident_count,
        "week_index": s.week_index,
        "zone_type": "ai_predicted",
        **source_badge(DataTier.ESTIMATED, "Synthetic behavior risk score, weighted by known black-spot anchors"),
    }


def get_timeline(db: Session) -> list[dict]:
    weeks = db.query(RoadSegment.week_index).distinct().order_by(RoadSegment.week_index).all()
    timeline = []
    for (week,) in weeks:
        segments = db.query(RoadSegment).filter(RoadSegment.week_index == week).all()
        high_risk = [s for s in segments if s.risk_score > 60]
        timeline.append({
            "week": week,
            "label": f"Week {week + 1}",
            "avg_risk": round(sum(s.risk_score for s in segments) / len(segments), 1) if segments else 0,
            "high_risk_count": len(high_risk),
            "accidents": sum(s.accident_count for s in segments),
            "segments": [_segment_to_dict(s) for s in segments],
        })
    return timeline


async def explain_zone(db: Session, segment_id: int) -> dict:
    segment = db.query(RoadSegment).filter(RoadSegment.id == segment_id).first()
    if not segment:
        return {"error": "Segment not found"}

    prev_week = (
        db.query(RoadSegment)
        .filter(RoadSegment.name == segment.name, RoadSegment.week_index == max(0, segment.week_index - 1))
        .first()
    )
    braking_change = 0
    if prev_week and prev_week.hard_braking_events:
        braking_change = round(
            (segment.hard_braking_events - prev_week.hard_braking_events) / prev_week.hard_braking_events * 100
        )

    system = (
        "You are a traffic safety analyst. Explain why a road segment is flagged as accident-prone "
        "based on driving behavior data. Respond in JSON: { \"explanation\", \"risk_level\", \"recommendation\" }."
    )
    data = _segment_to_dict(segment)
    data["braking_change_pct"] = braking_change
    prompt = f"Road segment data: {data}"
    response = await gemma.generate(system, prompt)
    result = gemma.parse_json(response)
    if "explanation" not in result:
        result = {
            "explanation": (
                f"{segment.name} shows a {braking_change}% change in hard-braking events over 2 weeks, "
                f"with {segment.swerving_events} swerving incidents and speed variance of {segment.speed_variance}. "
                f"Risk score: {segment.risk_score}/100."
            ),
            "risk_level": "high" if segment.risk_score > 70 else "medium" if segment.risk_score > 45 else "low",
            "recommendation": "Deploy speed calming measures and increase patrol frequency.",
        }
    result["segment"] = _segment_to_dict(segment)
    return result
