"""Validate geocode_cache.json results against Belagavi metro bbox.

Rejects hits that resolved to the wrong city (e.g. Bengaluru, Andhra)
or to the Belagavi city node itself. Marks rejected entries exhausted.
Run: uv run --no-project --python 3.12 backend/app/data/geocode_validate.py
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "geocode_cache.json"

# Generous Belagavi metro/district bbox used for sanity checks
LAT_MIN, LAT_MAX = 15.55, 16.10
LNG_MIN, LNG_MAX = 73.95, 74.80

# Keys allowed to legitimately sit outside the metro bbox (distant merge villages)
# are still kept only if within the district-ish box above.


def main() -> None:
    cache = json.loads(CACHE.read_text(encoding="utf-8"))
    rejected = []
    for key, entry in cache.items():
        res = entry.get("result")
        if not res:
            continue
        lat, lng = res["lat"], res["lng"]
        bad = not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX)
        # reject hits that are just the Belagavi city node itself
        if abs(lat - 15.8572666) < 0.001 and abs(lng - 74.5069343) < 0.001:
            bad = True
        if bad:
            entry["result"] = None
            entry["rejected_wrong_city"] = {
                "lat": lat, "lng": lng,
                "display_name": res.get("display_name"),
            }
            rejected.append((key, res.get("display_name"), lat, lng))
    CACHE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    hits = sum(1 for v in cache.values() if v.get("result"))
    print(f"Rejected {len(rejected)} wrong-city hits; {hits}/{len(cache)} resolved.")
    for r in rejected:
        print("  REJ", r)


if __name__ == "__main__":
    main()
