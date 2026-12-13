"""Geocode Belagavi localities/anchors via Nominatim with on-disk cache.

Run:  uv run --no-project --python 3.12 backend/app/data/geocode_belagavi.py
Writes backend/app/data/geocode_cache.json  { "query": {lat,lng,display_name,...} }
Respects Nominatim usage policy: max 1 req/sec, descriptive User-Agent.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_PATH = HERE / "geocode_cache.json"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
UA = "belagavi-city-research/1.0 (hackathon civic demo; contact: local-dev)"

# (key, query) — key is our canonical slug
QUERIES: list[tuple[str, str]] = [
    # --- Sourced localities ---
    ("tilakwadi", "Tilakwadi, Belagavi"),
    ("wadagaon", "Wadagaon, Belagavi"),
    ("shahapur", "Shahapur, Belagavi"),
    ("mandoli_road", "Mandoli Road, Belagavi"),
    ("mazagaon", "Mazagaon, Belagavi"),
    ("ramteerth_nagar", "Ramteerth Nagar, Belagavi"),
    ("raghunath_pet", "Raghunath Pet, Belagavi"),
    ("fourth_gate", "Fourth Gate, Belagavi"),
    ("chidambar_nagar", "Chidambar Nagar, Belagavi"),
    ("jadhav_nagar", "Jadhav Nagar, Belagavi"),
    ("samgameshwar_nagar", "Samgameshwar Nagar, Belagavi"),
    ("yellur_road", "Yellur Road, Belagavi"),
    ("hindalga", "Hindalga, Belagavi"),
    ("anand_nagar", "Anand Nagar, Belagavi"),
    ("mahantesh_nagar", "Mahantesh Nagar, Belagavi"),
    ("shivateerth_colony", "Shivateerth Colony, Belagavi"),
    ("shiv_bhushan_nagar", "Shiva Basava Nagar, Belagavi"),
    ("kanabargi", "Kanabargi, Belagavi"),
    ("rani_channamma_nagar", "Rani Channamma Nagar, Belagavi"),
    ("shastri_nagar", "Shastri Nagar, Belagavi"),
    ("kapileshwar_colony", "Kapileshwar Colony, Belagavi"),
    ("udyambag", "Udyambag, Belagavi"),
    ("vadgaon", "Vadgaon, Belagavi"),
    ("hanuman_nagar", "Hanuman Nagar, Belagavi"),
    ("veerbhadra_nagar", "Veerbhadra Nagar, Belagavi"),
    ("shivaji_nagar", "Shivaji Nagar, Belagavi"),
    ("maratha_colony", "Maratha Colony, Belagavi"),
    ("nanawadi", "Nanawadi, Belagavi"),
    ("khasbag", "Khasbag, Belagavi"),
    # --- Verify-only localities ---
    ("camp", "Camp, Belagavi"),
    ("sadashiv_nagar", "Sadashiv Nagar, Belagavi"),
    ("angol", "Angol, Belagavi"),
    ("hindwadi", "Hindwadi, Belagavi"),
    ("sambhaji_nagar", "Sambhaji Nagar, Belagavi"),
    ("keshav_nagar", "Keshav Nagar, Belagavi"),
    ("laxmi_nagar", "Laxmi Nagar, Belagavi"),
    # --- Planned-merge villages (future scope) ---
    ("bastawad", "Bastawad, Belagavi"),
    ("modaga", "Modaga, Belagavi"),
    ("macche", "Macche, Belagavi"),
    ("halaga", "Halaga, Belagavi"),
    ("sambra", "Sambra, Belagavi"),
    ("peeranwadi", "Peeranwadi, Belagavi"),
    ("dhamane", "Dhamane, Belagavi"),
    ("kakati", "Kakati, Belagavi"),
    ("honaga", "Honaga, Belagavi"),
    ("bennali", "Bennali, Belagavi"),
    # --- Black spots / junction anchors / landmarks ---
    ("college_road", "College Road, Belagavi"),
    ("gogte_circle", "Gogte Circle, Belagavi"),
    ("atal_bihari_vajpayee_marg", "Shri Atal Bihari Vajpayee Marg, Belagavi"),
    ("bemco_cross", "Bemco Cross, Belagavi"),
    ("khadarawadi_cross", "Khadarawadi Cross, Belagavi"),
    ("third_gate", "Third Gate, Belagavi"),
    ("belagavi_khanapur_road", "Belagavi Khanapur Road"),
    ("nh48_bedekollamath", "Bedekollamath, Belagavi"),
    ("chennamma_circle", "Chennamma Circle, Belagavi"),
    ("rpd_circle", "RPD Circle, Belagavi"),
    ("congress_road", "Congress Road, Belagavi"),
    ("khanapur_road", "Khanapur Road, Belagavi"),
    ("peeranwadi_bypass", "Peeranwadi Bypass, Belagavi"),
    ("hidkal_dam", "Hidkal Dam"),
    ("suvarna_soudha", "Suvarna Soudha, Belagavi"),
    ("rani_channamma_stadium", "Rani Channamma Stadium, Belagavi"),
]


def load_cache() -> dict:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def geocode(query: str) -> dict | None:
    params = urllib.parse.urlencode(
        {"q": query, "format": "json", "limit": 1, "countrycodes": "in"}
    )
    req = urllib.request.Request(
        f"{NOMINATIM}?{params}",
        headers={"User-Agent": UA, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"  ERROR {query}: {exc}", file=sys.stderr)
        return None
    if not data:
        return None
    top = data[0]
    return {
        "lat": float(top["lat"]),
        "lng": float(top["lon"]),
        "display_name": top.get("display_name", ""),
        "osm_type": top.get("osm_type"),
        "osm_id": top.get("osm_id"),
        "type": top.get("type"),
        "importance": top.get("importance"),
    }


def main() -> None:
    cache = load_cache()
    pending = [(k, q) for k, q in QUERIES if k not in cache]
    print(f"{len(QUERIES)} queries, {len(pending)} uncached")
    for i, (key, query) in enumerate(pending):
        result = geocode(query)
        cache[key] = {"query": query, "result": result}
        status = "HIT" if result else "MISS"
        coords = f"{result['lat']:.5f},{result['lng']:.5f}" if result else "-"
        print(f"[{i+1}/{len(pending)}] {status} {key}: {coords}  <- {query}")
        save_cache(cache)
        time.sleep(1.1)  # Nominatim policy: <=1 req/sec
    save_cache(cache)
    hits = sum(1 for v in cache.values() if v.get("result"))
    print(f"Done. {hits}/{len(cache)} resolved.")


if __name__ == "__main__":
    main()
