"""Photon (komoot) geocoding pass for unresolved Belagavi keys.

Photon is Nominatim-backed with bbox filtering and better fuzzy matching.
Run: uv run --no-project --python 3.12 app/data/geocode_belagavi_photon.py
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_PATH = HERE / "geocode_cache.json"
PHOTON = "https://photon.komoot.io/api/"
UA = "belagavi-city-research/1.0 (hackathon civic demo)"
BBOX = "74.00,15.55,74.80,16.10"  # left,bottom,right,top? photon uses left,bottom,right,top = minLng,minLat,maxLng,maxLat
LAT_MIN, LAT_MAX = 15.55, 16.10
LNG_MIN, LNG_MAX = 74.00, 74.80


def load_cache():
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def save_cache(c):
    CACHE_PATH.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")


def photon(q: str):
    params = urllib.parse.urlencode({"q": q, "bbox": BBOX, "limit": 5})
    req = urllib.request.Request(f"{PHOTON}?{params}", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:
        print(f"  photon err {q}: {exc}", file=sys.stderr)
        return {"features": []}


def pick(features):
    # score: place/locality types best, then street, then anything named
    def score(f):
        p = f.get("properties", {})
        osm_key = p.get("osm_key", "")
        osm_val = p.get("osm_value", "")
        if osm_key == "place":
            return {"suburb": 0, "neighbourhood": 1, "quarter": 2, "village": 3,
                    "hamlet": 4, "locality": 5}.get(osm_val, 6)
        if osm_key == "highway":
            return 7
        return 8
    cands = []
    for f in features:
        coords = f.get("geometry", {}).get("coordinates")
        if not coords:
            continue
        lng, lat = coords[0], coords[1]
        if not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX):
            continue
        p = f.get("properties", {})
        if not p.get("name"):
            continue
        cands.append((score(f), lat, lng, p, f))
    if not cands:
        return None
    cands.sort(key=lambda x: x[0])
    _, lat, lng, p, f = cands[0]
    return {
        "lat": lat, "lng": lng,
        "display_name": p.get("name", ""),
        "osm_type": p.get("osm_type"), "osm_id": p.get("osm_id"),
        "type": p.get("osm_value") or p.get("type"),
        "importance": p.get("importance"),
        "via": "photon",
        "extra": {"city": p.get("city"), "district": p.get("district"),
                  "county": p.get("county"), "osm_key": p.get("osm_key"),
                  "osm_value": p.get("osm_value")},
    }


def main():
    cache = load_cache()
    unresolved = [k for k, v in cache.items() if not v.get("result")]
    print(f"{len(unresolved)} unresolved")
    for key in unresolved:
        entry = cache[key]
        name = entry["query"].split(",")[0]
        queries = [name]
        # add road/nagar variants
        if not name.lower().endswith(("road", "nagar", "colony", "pet", "circle", "cross", "gate")):
            queries.append(f"{name} road")
            queries.append(f"{name} nagar")
        hit = None
        for q in queries:
            hit = pick(photon(q).get("features", []))
            if hit:
                hit["matched_query"] = q
                break
            time.sleep(0.5)
        if hit:
            entry["result"] = hit
            print(f"HIT  {key}: {hit['lat']:.5f},{hit['lng']:.5f} ({hit['type']}) <- {hit['matched_query']}")
        else:
            print(f"MISS {key}")
        save_cache(cache)
        time.sleep(0.6)
    hits = sum(1 for v in cache.values() if v.get("result"))
    print(f"Done. {hits}/{len(cache)} resolved.")


if __name__ == "__main__":
    main()
