"""Belagavi water-supply zone metadata.

Facts [sourced]:
  - Main source: Hidkal Dam (via KUWS&DB bulk supply; L&T operates the
    24x7 project for KUWS&DB).
  - 24x7 supply covers 14 of 58 BCC wards (extended from 10 in Aug 2025,
    incl. Rani Channamma Nagar and Kanabargi).
  - Other areas receive water roughly twice a week.
  - BCC lists 110 LPCD per capita.
  - Old-city pipes are very old and hard to repair in narrow lanes;
    roads dug for the project have caved in.

The exact 24x7 ward list is NOT published in sources found, so the
per-locality mapping below is a spatial approximation:
  - "24x7" entries marked sourced_anchor=true are the two wards named in
    the sourced reports (Rani Channamma Nagar, Kanabargi).
  - All other "24x7" assignments are SIMULATED (plausible central/newer
    wards) until the official BCC ward list is obtained. See TODO.
"""

from __future__ import annotations

SIMULATED_NOTE = (
    "24x7 ward list is approximate — only Rani Channamma Nagar and "
    "Kanabargi are confirmed by reports; replace with official BCC list."
)

WATER_AUTHORITY = "Belagavi City Corporation / KUWS&DB / L&T"
BULK_SOURCE = "Hidkal Dam"
PER_CAPITA_LPCD = 110  # BCC published figure

# Locality slug -> supply mode. Slugs match belagavi_canonical.json / seed wards.
SUPPLY_MODES: dict[str, dict] = {
    # --- Confirmed 24x7 anchors [sourced] ---
    "rani_channamma_nagar": {"mode": "24x7", "sourced_anchor": True},
    "kanabargi": {"mode": "24x7", "sourced_anchor": True},
    # --- Simulated 24x7 (central / newer wards, pending official list) ---
    "shivaji_nagar": {"mode": "24x7", "sourced_anchor": False},
    "hanuman_nagar": {"mode": "24x7", "sourced_anchor": False},
    "veerbhadra_nagar": {"mode": "24x7", "sourced_anchor": False},
    "maratha_colony": {"mode": "24x7", "sourced_anchor": False},
    "shastri_nagar": {"mode": "24x7", "sourced_anchor": False},
    "kapileshwar_colony": {"mode": "24x7", "sourced_anchor": False},
    "udyambag": {"mode": "24x7", "sourced_anchor": False},
    "vadgaon": {"mode": "24x7", "sourced_anchor": False},
    "mahantesh_nagar": {"mode": "24x7", "sourced_anchor": False},
    "anand_nagar": {"mode": "24x7", "sourced_anchor": False},
    "ramteerth_nagar": {"mode": "24x7", "sourced_anchor": False},
    "jadhav_nagar": {"mode": "24x7", "sourced_anchor": False},
    "keshav_nagar": {"mode": "24x7", "sourced_anchor": False},
    # Everything else defaults to intermittent (~twice-weekly supply).
}


def supply_mode_for(ward_name: str) -> dict:
    """Resolve supply mode for a ward/locality name (substring match)."""
    name = (ward_name or "").lower()
    for slug, meta in SUPPLY_MODES.items():
        label = slug.replace("_", " ")
        if label in name or slug in name:
            return {
                "supply_mode": meta["mode"],
                "sourced_anchor": meta["sourced_anchor"],
                "simulated": not meta["sourced_anchor"],
                "note": SIMULATED_NOTE,
            }
    return {
        "supply_mode": "intermittent",
        "sourced_anchor": False,
        "simulated": False,
        "note": "Intermittent supply (~twice weekly) per BCC/KUWS&DB reporting.",
    }
