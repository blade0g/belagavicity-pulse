# Define adjacency between Belagavi junctions — which junctions are
# "neighbors" of which (approximate connectivity along main corridors)
JUNCTION_ADJACENCY = {
    "college_road": ["gogte_circle", "congress_road", "khanapur_road"],
    "gogte_circle": ["college_road", "chennamma_circle", "rpd_circle"],
    "chennamma_circle": ["gogte_circle", "rpd_circle", "khanapur_road"],
    "rpd_circle": ["chennamma_circle", "gogte_circle"],
    "congress_road": ["college_road", "third_gate", "bemco_cross"],
    "khanapur_road": ["college_road", "chennamma_circle", "khadarawadi_cross"],
    "bemco_cross": ["congress_road", "third_gate"],
    "khadarawadi_cross": ["khanapur_road"],
    "third_gate": ["congress_road", "bemco_cross"],
}

BASE_RED_LIGHT_SECONDS = 30   # equivalent to the original's "2" unit
CONGESTED_RED_LIGHT_SECONDS = 60  # equivalent to the original's "4" unit
CONGESTION_THRESHOLD = 25  # vehicles — tune this per real image test results


def compute_signal_durations(vehicle_counts: dict) -> dict:
    """
    vehicle_counts: {junction_id: vehicle_count}
    Returns: {junction_id: red_light_duration_seconds}
    Same core rule as the original notebook: if a junction is congested,
    its NEIGHBORS get a longer red light (to hold back inflow and let the
    congested junction clear) — congested junction itself keeps base timing.
    """
    durations = {j: BASE_RED_LIGHT_SECONDS for j in vehicle_counts}
    for junction, count in vehicle_counts.items():
        if count >= CONGESTION_THRESHOLD:
            for neighbor in JUNCTION_ADJACENCY.get(junction, []):
                if neighbor in durations:
                    durations[neighbor] = CONGESTED_RED_LIGHT_SECONDS
    return durations
