"""Second-pass geocoding for Belagavi localities that missed first pass.

Tries alternate Nominatim spellings, then an Overpass name search inside
the Belagavi city area. Merges results into geocode_cache.json.
Run: uv run --no-project --python 3.12 backend/app/data/geocode_belagavi_retry.py
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_PATH = HERE / "geocode_cache.json"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "belagavi-city-research/1.0 (hackathon civic demo; contact: local-dev)"

# keys that returned result=null in pass 1
MISS_KEYS = [
    "wadagaon", "mandoli_road", "mazagaon", "raghunath_pet", "fourth_gate",
    "chidambar_nagar", "jadhav_nagar", "samgameshwar_nagar", "yellur_road",
    "anand_nagar", "shivateerth_colony", "shiv_bhushan_nagar", "kanabargi",
    "rani_channamma_nagar", "kapileshwar_colony", "keshav_nagar", "macche",
    "peeranwadi", "dhamane", "gogte_circle", "bemco_cross",
    "khadarawadi_cross", "nh48_bedekollamath", "rpd_circle",
    "peeranwadi_bypass", "hidkal_dam", "rani_channamma_stadium",
]

# human name -> alt query attempts (in order)
ALT_QUERIES: dict[str, list[str]] = {
    "wadagaon": ["Wadagaon, Karnataka", "Wadagon, Belagavi", "Wadgaon, Belagavi"],
    "mandoli_road": ["Mandoli Road, Karnataka", "Mandoli, Belagavi", "Mandi mandi road Belagavi"],
    "mazagaon": ["Mazagaon, Karnataka", "Mazagon, Belagavi", "Maza gaon Belagavi"],
    "raghunath_pet": ["Raghunathpet, Belagavi", "Raghunath Peth, Belagavi", "Raghunathpet, Karnataka"],
    "fourth_gate": ["Fourth Gate Belagavi", "4th Gate, Belagavi"],
    "chidambar_nagar": ["Chidambarnagar, Belagavi", "Chidambar Nagar, Karnataka"],
    "jadhav_nagar": ["Jadhav Nagar, Karnataka", "Jadhavnagar, Belagavi"],
    "samgameshwar_nagar": ["Samgameshwar Nagar, Karnataka", "Shamgaeshwar Nagar, Belagavi", "Sam Gameshwar Belagavi"],
    "yellur_road": ["Yellur Road, Karnataka", "Yellur, Belagavi"],
    "anand_nagar": ["Anand Nagar, Karnataka", "Anandnagar, Belagavi"],
    "shivateerth_colony": ["Shivateerth Colony, Karnataka", "Shivayateerth, Belagavi", "Shiva Teerth Colony Belagavi"],
    "shiv_bhushan_nagar": ["Shiva Basava Nagar, Karnataka", "Shiv Basava Nagar, Belagavi"],
    "kanabargi": ["Kanabargi, Karnataka", "Kanaborgi, Belagavi", "Kanbargi, Belagavi"],
    "rani_channamma_nagar": ["Rani Channamma Nagar, Karnataka", "Rani Channama Nagar, Belagavi"],
    "kapileshwar_colony": ["Kapileshwar Colony, Karnataka", "Kapileshwar, Belagavi"],
    "keshav_nagar": ["Keshav Nagar, Karnataka", "Keshavnagar, Belagavi"],
    "macche": ["Macche, Karnataka", "Mache, Belagavi", "Machhe, Belagavi"],
    "peeranwadi": ["Peeranwadi, Karnataka", "Piranwadi, Belagavi"],
    "dhamane": ["Dhamane, Karnataka", "Dhamani, Belagavi"],
    "gogte_circle": ["Gogte Circle, Karnataka", "Gogate Circle, Belagavi", "Gogde Circle Belagavi"],
    "bemco_cross": ["Bemco Cross, Karnataka", "BEMCO, Belagavi"],
    "khadarawadi_cross": ["Khadaravadi Cross, Belagavi", "Khadarwadi, Belagavi", "Khadarawadi, Karnataka"],
    "nh48_bedekollamath": ["Bedekolamath, Belagavi", "Bedekulmath, Belagavi", "Bedekollamath, Karnataka"],
    "rpd_circle": ["RPD Circle, Karnataka", "R P D Circle Belagavi", "Ratnagiri? no"],
    "peeranwadi_bypass": ["Peeranwadi Bypass Road, Belagavi", "Peeranwadi, Belagavi"],
    "hidkal_dam": ["Hidkal, Karnataka", "Hidkal Dam, Karnataka", "Hidkal, Belagavi district"],
    "rani_channamma_stadium": ["Rani Channamma Stadium, Karnataka", "RCB Stadium? no", "Rani Channamma Cricket Stadium, Belagavi"],
}


def load_cache() -> dict:
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def nominatim(query: str) -> dict | None:
    params = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1, "countrycodes": "in"})
    req = urllib.request.Request(f"{NOMINATIM}?{params}", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
    except Exception as exc:
        print(f"  nominatim error {query}: {exc}", file=sys.stderr)
        return None
    if not data:
        return None
    t = data[0]
    return {"lat": float(t["lat"]), "lng": float(t["lon"]), "display_name": t.get("display_name", ""),
            "osm_type": t.get("osm_type"), "osm_id": t.get("osm_id"), "type": t.get("type"),
            "importance": t.get("importance"), "via": "nominatim"}


def overpass_name_search(name: str) -> dict | None:
    """Search named features within ~15km of Belagavi center via Overpass."""
    # Belagavi city center
    clat, clng = 15.8573, 74.5069
    dlat, dlng = 0.15, 0.20
    south, north = clat - dlat, clat + dlat
    west, east = clng - dlng, clng + dlng
    query = f"""
    [out:json][timeout:25];
    (
      node["name"~"^{name}$", i]( {south},{west},{north},{east} );
      way["name"~"^{name}$", i]( {south},{west},{north},{east} );
      relation["name"~"^{name}$", i]( {south},{west},{north},{east} );
    );
    out center tags;
    """
    req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": query}).encode(),
                                 headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            data = json.loads(resp.read().decode())
    except Exception as exc:
        print(f"  overpass error {name}: {exc}", file=sys.stderr)
        return None
    elems = data.get("elements", [])
    if not elems:
        return None
    # prefer place/suburb/neighbourhood types, then anything
    def score(e):
        t = (e.get("tags") or {}).get("place") or (e.get("tags") or {}).get("highway") or ""
        return {"suburb": 0, "neighbourhood": 1, "quarter": 2, "village": 3, "hamlet": 4}.get(t, 9)
    elems.sort(key=score)
    e = elems[0]
    tags = e.get("tags") or {}
    center = e.get("center") or {}
    lat = center.get("lat") or e.get("lat")
    lng = center.get("lon") or e.get("lon")
    if lat is None:
        return None
    return {"lat": float(lat), "lng": float(lng),
            "display_name": tags.get("name", name),
            "osm_type": e.get("type"), "osm_id": e.get("id"),
            "type": tags.get("place") or tags.get("highway") or "feature",
            "importance": None, "via": "overpass"}


def main() -> None:
    cache = load_cache()
    for key in MISS_KEYS:
        entry = cache.get(key)
        if entry is None:
            continue
        if entry.get("result"):
            continue
        human = entry["query"].split(",")[0]
        found = None
        tried = []
        for alt in ALT_QUERIES.get(key, []):
            if "? no" in alt:
                continue
            tried.append(alt)
            found = nominatim(alt)
            if found:
                break
            time.sleep(1.1)
        if not found:
            # Overpass by bare name within city bbox
            found = overpass_name_search(human)
            time.sleep(2)
        if found:
            found["matched_query"] = tried[-1] if tried else entry["query"]
            cache[key]["result"] = found
            print(f"HIT  {key}: {found['lat']:.5f},{found['lng']:.5f} via {found['via']}")
        else:
            cache[key]["result"] = None
            cache[key]["exhausted"] = True
            print(f"MISS {key} (exhausted)")
        save_cache(cache)
        time.sleep(1.1)
    hits = sum(1 for v in cache.values() if v.get("result"))
    print(f"Done. {hits}/{len(cache)} resolved.")


if __name__ == "__main__":
    main()
