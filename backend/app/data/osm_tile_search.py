"""Download OSM data for Belagavi metro via the main OSM API (bbox tiles),
extract named features (nodes + ways via node refs), and write a name index.

Run: uv run --no-project --python 3.12 app/data/osm_tile_search.py
Writes app/data/osm_names.json
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_PATH = HERE / "osm_names.json"
OSM_MAP = "https://api.openstreetmap.org/api/0.6/map"
UA = "belagavi-city-research/1.0 (hackathon civic demo)"

S, W, N, E = 15.55, 74.00, 16.10, 74.80
TILE = 0.25


def tiles():
    lat = S
    while lat < N:
        lng = W
        while lng < E:
            yield lng, lat, min(lng + TILE, E), min(lat + TILE, N)
            lng += TILE
        lat += TILE


def fetch_tile(bbox):
    w, s, e, n = bbox
    url = f"{OSM_MAP}?bbox={w},{s},{e},{n}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.read()
    except Exception as exc:
        print(f"  tile {bbox} ERR {exc}", file=sys.stderr)
        return None


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def main():
    names: dict[str, list] = {}
    all_nodes: dict[str, tuple[float, float]] = {}
    tiles_list = list(tiles())
    raw_ways = []  # (tags_dict, [node_ids])
    raw_relations = []

    for i, bbox in enumerate(tiles_list):
        xml = fetch_tile(bbox)
        if not xml:
            continue
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            continue
        for el in root.iter():
            if el.tag == "node":
                try:
                    all_nodes[el.get("id")] = (float(el.get("lat")), float(el.get("lon")))
                except (TypeError, ValueError):
                    pass
        # second pass for ways/relations after nodes collected (same doc order ok)
        for el in root.iter():
            if el.tag == "node":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                name = tags.get("name")
                if name and el.get("lat"):
                    key = norm(name)
                    names.setdefault(key, []).append({
                        "name": name, "lat": float(el.get("lat")), "lng": float(el.get("lon")),
                        "osm_type": "node", "osm_id": el.get("id"),
                        "place": tags.get("place"), "highway": tags.get("highway"),
                    })
            elif el.tag == "way":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                nds = [nd.get("ref") for nd in el.findall("nd")]
                if tags.get("name"):
                    raw_ways.append((tags, nds, el.get("id")))
            elif el.tag == "relation":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                if tags.get("name") and tags.get("boundary") == "administrative":
                    raw_relations.append((tags, el.get("id")))
        print(f"tile {i+1}/{len(tiles_list)} done ({len(all_nodes)} nodes so far)")
        time.sleep(1)

    # resolve way centroids
    for tags, nds, oid in raw_ways:
        pts = [all_nodes[n] for n in nds if n in all_nodes]
        if not pts:
            continue
        lat = sum(p[0] for p in pts) / len(pts)
        lng = sum(p[1] for p in pts) / len(pts)
        name = tags["name"]
        key = norm(name)
        names.setdefault(key, []).append({
            "name": name, "lat": lat, "lng": lng,
            "osm_type": "way", "osm_id": oid,
            "place": tags.get("place"), "highway": tags.get("highway"),
        })

    OUT_PATH.write_text(json.dumps(names, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {sum(len(v) for v in names.values())} named features, {len(names)} unique names, {len(raw_relations)} admin relations")


if __name__ == "__main__":
    main()
