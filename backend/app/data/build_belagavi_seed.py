"""Build Belagavi seed data from geocode_cache.json.

Emits:
  - belagavi_canonical.json  (wards + roads for canonical_locations.py)
  - ward_seed_data.json      (ward baselines for seed/data.py + ward_baseline.py)

Ward grouping rule (DATA INTEGRITY):
  BCC has 58 administrative wards, but the official ward-number-to-locality
  mapping is NOT published in any source found. We therefore group the
  geocoded localities into wards 1-58 SPATIALLY (sorted by bearing around
  the city center) and mark every ward "approximate": true.
  TODO: replace with the official BCC ward map when available.

Populations are estimates (simulated) — BCC does not publish ward-level
population. Total assumed ~600k across 58 wards.

Run: uv run --no-project --python 3.12 app/data/build_belagavi_seed.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_PATH = HERE / "geocode_cache.json"
CANONICAL_PATH = HERE / "belagavi_canonical.json"
SEED_PATH = HERE / "ward_seed_data.json"

CENTER_LAT, CENTER_LNG = 15.8573, 74.5069
N_WARDS = 58
TOTAL_POP = 600_000  # simulated estimate for BCC

# Localities that belong to the civic wards (excludes merge villages,
# black spots, junction anchors, landmarks)
LOCALITY_KEYS = [
    "tilakwadi", "wadagaon", "shahapur", "mazagaon", "ramteerth_nagar",
    "raghunath_pet", "fourth_gate", "chidambar_nagar", "jadhav_nagar",
    "samgameshwar_nagar", "yellur_road", "hindalga", "anand_nagar",
    "mahantesh_nagar", "shivateerth_colony", "shiv_bhushan_nagar",
    "kanabargi", "rani_channamma_nagar", "shastri_nagar",
    "kapileshwar_colony", "udyambag", "vadgaon", "hanuman_nagar",
    "veerbhadra_nagar", "shivaji_nagar", "maratha_colony", "nanawadi",
    "khasbag", "camp", "sadashiv_nagar", "angol", "hindwadi",
    "sambhaji_nagar", "keshav_nagar", "laxmi_nagar",
]

# key -> display name (title-cased)
DISPLAY = {
    "tilakwadi": "Tilakwadi", "wadagaon": "Wadagaon", "shahapur": "Shahapur",
    "mazagaon": "Mazagaon", "ramteerth_nagar": "Ramteerth Nagar",
    "raghunath_pet": "Raghunath Pet", "fourth_gate": "Fourth Gate",
    "chidambar_nagar": "Chidambar Nagar", "jadhav_nagar": "Jadhav Nagar",
    "samgameshwar_nagar": "Samgameshwar Nagar", "yellur_road": "Yellur Road",
    "hindalga": "Hindalga", "anand_nagar": "Anand Nagar",
    "mahantesh_nagar": "Mahantesh Nagar", "shivateerth_colony": "Shivateerth Colony",
    "shiv_bhushan_nagar": "Shiva Basava Nagar", "kanabargi": "Kanabargi",
    "rani_channamma_nagar": "Rani Channamma Nagar", "shastri_nagar": "Shastri Nagar",
    "kapileshwar_colony": "Kapileshwar Colony", "udyambag": "Udyambag",
    "vadgaon": "Vadgaon", "hanuman_nagar": "Hanuman Nagar",
    "veerbhadra_nagar": "Veerbhadra Nagar", "shivaji_nagar": "Shivaji Nagar",
    "maratha_colony": "Maratha Colony", "nanawadi": "Nanawadi",
    "khasbag": "Khasbag", "camp": "Camp", "sadashiv_nagar": "Sadashiv Nagar",
    "angol": "Angol", "hindwadi": "Hindwadi", "sambhaji_nagar": "Sambhaji Nagar",
    "keshav_nagar": "Keshav Nagar", "laxmi_nagar": "Laxmi Nagar",
}

# Belagavi arterial roads (coords from geocoded anchors; approximate paths)
ROADS = [
    {"name": "College Road", "coordinates": [[74.5104, 15.8335], [74.5069, 15.8450], [74.5083, 15.8403]]},
    {"name": "NH-48", "coordinates": [[74.30, 15.83], [74.45, 15.84], [74.51, 15.84]]},
    {"name": "Khanapur Road", "coordinates": [[74.5139, 15.8403], [74.5069, 15.8573], [74.5200, 15.8700]]},
    {"name": "Congress Road", "coordinates": [[74.5000, 15.8306], [74.5069, 15.8450]]},
    {"name": "Belagavi-Khanapur Road", "coordinates": [[74.4996, 15.8273], [74.5104, 15.8335]]},
    {"name": "Atal Bihari Vajpayee Marg", "coordinates": [[74.5083, 15.8403], [74.5200, 15.8470]]},
    {"name": "Gokak Road", "coordinates": [[74.5069, 15.8573], [74.52, 15.87], [74.53, 15.89]]},
    {"name": "Solapur Road", "coordinates": [[74.5069, 15.8573], [74.49, 15.86], [74.47, 15.865]]},
]


def load_cache() -> dict:
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def bearing(lat: float, lng: float) -> float:
    return math.degrees(math.atan2(lng - CENTER_LNG, lat - CENTER_LAT)) % 360


def polygon(lat: float, lng: float, size: float = 0.008) -> list:
    return [
        [lng - size, lat - size], [lng + size, lat - size],
        [lng + size, lat + size], [lng - size, lat + size],
        [lng - size, lat - size],
    ]


def main() -> None:
    cache = load_cache()

    # Collect resolved localities with coords
    localities = []
    for key in LOCALITY_KEYS:
        res = (cache.get(key) or {}).get("result")
        name = DISPLAY[key]
        if res:
            localities.append({
                "key": key,
                "name": name,
                "lat": res["lat"],
                "lng": res["lng"],
                "verified": True,
                "confidence": "high" if any(
                    tok in (res.get("display_name") or "").lower()
                    for tok in name.lower().split()
                ) else "low",
                "osm": f"{res.get('osm_type')}/{res.get('osm_id')}",
            })
        else:
            localities.append({
                "key": key,
                "name": name,
                "lat": None,
                "lng": None,
                "verified": False,
                "note": "Named locality (sourced) but no OSM/Nominatim match — excluded from map anchors.",
            })

    # Sort resolved localities by bearing for spatial ward grouping
    resolved = sorted(
        [l for l in localities if l["verified"]],
        key=lambda l: bearing(l["lat"], l["lng"]),
    )

    # Distribute resolved localities across 58 wards round-robin by bearing
    ward_localities: list[list[dict]] = [[] for _ in range(N_WARDS)]
    for i, loc in enumerate(resolved):
        ward_localities[i % N_WARDS].append(loc)

    # Attach unresolved localities to the ward of their nearest resolved
    # neighbor is impossible (no coords) — list them in a separate
    # "unmapped_localities" section instead.
    unresolved = [l for l in localities if not l["verified"]]

    # Build ward entries
    weights = []
    for members in ward_localities:
        w = 1.0 + 1.5 * len(members)
        weights.append(w)
    total_w = sum(weights)

    wards = []
    seed_wards = []
    for i, members in enumerate(ward_localities):
        ward_no = i + 1
        if members:
            lat = sum(m["lat"] for m in members) / len(members)
            lng = sum(m["lng"] for m in members) / len(members)
            primary = members[0]["name"]
            loc_names = [m["name"] for m in members]
            centroid_source = "mean of geocoded localities"
        else:
            # deterministic ring position for empty wards
            ang = 2 * math.pi * i / N_WARDS
            lat = CENTER_LAT + 0.09 * math.sin(ang)
            lng = CENTER_LNG + 0.11 * math.cos(ang)
            primary = None
            loc_names = []
            centroid_source = "interpolated ring position (no locality assigned)"

        pop = round(TOTAL_POP * weights[i] / total_w)
        name = f"BCC Ward {ward_no}" + (f" — {primary}" if primary else "")

        wards.append({
            "name": name,
            "bcc_ward_number": ward_no,
            "lat": round(lat, 5),
            "lng": round(lng, 5),
            "population": pop,
            "population_simulated": True,
            "localities": loc_names,
            "approximate": True,
            "centroid_source": centroid_source,
            "coordinates": [[round(lng, 5), round(lat, 5)]],
        })
        seed_wards.append({
            "name": name,
            "bcc_ward_number": ward_no,
            "population_2011": None,
            "population_estimate_2026": pop,
            "area_sq_km": round(1.5 + 0.4 * len(members), 1),
            "lat": round(lat, 5),
            "lng": round(lng, 5),
            "zone": ("Central" if abs(lat - CENTER_LAT) < 0.02 and abs(lng - CENTER_LNG) < 0.02 else
                     "North" if lat > CENTER_LAT else "South" if lat < CENTER_LAT - 0.03 else
                     "East" if lng > CENTER_LNG + 0.02 else "West"),
            "complaint_weight": round(0.9 + 0.2 * len(members), 2),
            "leakage_weight": round(0.9 + 0.15 * len(members), 2),
            "polygon": polygon(lat, lng),
            "approximate": True,
            "localities": loc_names,
        })

    canonical = {
        "city": "Belagavi",
        "alias": "Belgaum",
        "household_size": 4.0,
        "center": {"lat": CENTER_LAT, "lng": CENTER_LNG},
        "wards": wards,
        "unmapped_localities": [
            {"name": l["name"], "verified": False} for l in unresolved
        ],
        "roads": ROADS,
        "_note": (
            "BCC has 58 wards but the official ward-number-to-locality mapping is "
            "not public. Localities were grouped into wards 1-58 SPATIALLY "
            "(approximate: true). Populations are simulated estimates. "
            "TODO: replace with the official BCC ward map."
        ),
    }
    CANONICAL_PATH.write_text(json.dumps(canonical, indent=2, ensure_ascii=False), encoding="utf-8")

    seed = {
        "_note": (
            "Belagavi BCC ward baselines. Ward-locality grouping is SPATIAL and "
            "approximate (official BCC ward map unavailable). Populations are "
            "simulated estimates (~600k total), not census data. Locality coords "
            "from Nominatim/Photon OSM lookups, cached in geocode_cache.json."
        ),
        "census_base_year": None,
        "annual_growth_rate": 0.025,
        "household_divisor": 4.0,
        "wards": seed_wards,
    }
    SEED_PATH.write_text(json.dumps(seed, indent=2, ensure_ascii=False), encoding="utf-8")

    n_with_loc = sum(1 for w in wards if w["localities"])
    print(f"Wrote {len(wards)} wards ({n_with_loc} with localities) -> {CANONICAL_PATH.name}, {SEED_PATH.name}")
    print(f"Resolved localities: {len(resolved)}, unresolved: {len(unresolved)}")


if __name__ == "__main__":
    main()
