"""Third pass: Nominatim bounded viewbox search for unresolved Belagavi keys.

Uses viewbox+bounded=1 around the Belagavi metro so Nominatim returns only
OSM features inside the city — catches suburbs/roads Nominatim's global
search missed. Run: uv run --no-project --python 3.12 geocode_belagavi_retry2.py
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_PATH = HERE / "geocode_cache.json"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
UA = "belagavi-city-research/1.0 (hackathon civic demo)"

# viewbox: left,top,right,bottom  (lng,lat order for Nominatim)
VIEWBOX = "74.00,16.10,74.80,15.55"
LAT_MIN, LAT_MAX = 15.55, 16.10
LNG_MIN, LNG_MAX = 73.95, 74.80


def load_cache():
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def save_cache(c):
    CACHE_PATH.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")


def search(name: str):
    params = urllib.parse.urlencode({
        "q": name,
        "format": "json",
        "limit": 5,
        "countrycodes": "in",
        "viewbox": VIEWBOX,
        "bounded": 1,
    })
    req = urllib.request.Request(f"{NOMINATIM}?{params}", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:
        print(f"  err {name}: {exc}", file=sys.stderr)
        return []


def pick(results):
    # prefer place/suburb/neighbourhood/locality types, then roads
    pref = {"suburb": 0, "neighbourhood": 1, "quarter": 2, "village": 3,
            "hamlet": 4, "locality": 5, "residential": 6}
    def score(r):
        return pref.get(r.get("type") or r.get("class") or "", 9)
    results = [r for r in results
               if LAT_MIN <= float(r["lat"]) <= LAT_MAX and LNG_MIN <= float(r["lon"]) <= LNG_MAX]
    if not results:
        return None
    results.sort(key=score)
    t = results[0]
    return {"lat": float(t["lat"]), "lng": float(t["lon"]),
            "display_name": t.get("display_name", ""),
            "osm_type": t.get("osm_type"), "osm_id": t.get("osm_id"),
            "type": t.get("type"), "importance": t.get("importance"),
            "via": "nominatim-bounded"}


def main():
    cache = load_cache()
    unresolved = [k for k, v in cache.items() if not v.get("result")]
    print(f"{len(unresolved)} unresolved")
    for i, key in enumerate(unresolved):
        entry = cache[key]
        name = entry["query"].split(",")[0]
        results = search(name)
        hit = pick(results)
        if hit:
            hit["matched_query"] = name
            entry["result"] = hit
            print(f"HIT  {key}: {hit['lat']:.5f},{hit['lng']:.5f} ({hit['type']})")
        else:
            print(f"MISS {key}")
        save_cache(cache)
        time.sleep(1.1)
    hits = sum(1 for v in cache.values() if v.get("result"))
    print(f"Done. {hits}/{len(cache)} resolved.")


if __name__ == "__main__":
    main()
