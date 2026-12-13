"""DEPRECATED — superseded by build_belagavi_seed.py.

This script generated the old Bengaluru/BBMP ward seed. Belagavi ward data
is now produced by app/data/build_belagavi_seed.py from geocode_cache.json
(Nominatim/Photon lookups). Kept as a thin shim so existing references do
not break.
"""

from app.data.build_belagavi_seed import main

if __name__ == "__main__":
    main()
