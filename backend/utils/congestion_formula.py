"""
Rule-based congestion estimate using the BPR (Bureau of Public Roads) function.

The BPR function is the standard volume-delay formula in traffic engineering:

    travel_time = free_flow_time * (1 + ALPHA * (V / C) ** BETA)

V = traffic volume (PCU per hour), C = road capacity (PCU per hour).
"Congestion delay" is the extra time beyond free-flow: ALPHA * (V / C) ** BETA.

Replacing N private vehicles with public transport removes N vehicles from the
road but adds the buses needed to carry those people, so the net volume removed
is  N * PCU_PER_PRIVATE_VEHICLE - buses * BUS_PCU.

The estimate compares the delay at peak hour before and after that change.
All numbers below are planning assumptions (not measured data); edit them here.
"""
import math

# BPR function parameters (standard values from the original BPR curve)
ALPHA = 0.15
BETA = 4.0

CAPACITY_PER_LANE = 1500        # PCU per hour per lane, typical urban arterial planning value
PCU_PER_PRIVATE_VEHICLE = 1.0   # passenger car units for one private car
CAR_OCCUPANCY = 1.5             # people per private car
BUS_CAPACITY = 60               # people per city bus
BUS_PCU = 3.0                   # one bus takes the road space of about 3 cars

# Per-road assumptions: total lanes (both directions) and how congested the road
# is at peak (0-1, from the project's road profiles). Peak volume/capacity is
# derived from congestion: V/C = 0.75 + 0.5 * congestion  (0.95 -> 1.225, over capacity).
ROADS = {
    "Outer Ring Road":     {"lanes": 6, "congestion": 0.95},
    "Hosur Road":          {"lanes": 6, "congestion": 0.88},
    "Old Madras Road":     {"lanes": 4, "congestion": 0.82},
    "Bellary Road":        {"lanes": 6, "congestion": 0.78},
    "Tumkur Road":         {"lanes": 6, "congestion": 0.80},
    "Mysore Road":         {"lanes": 4, "congestion": 0.86},
    "Bannerghatta Road":   {"lanes": 4, "congestion": 0.87},
    "Whitefield Road":     {"lanes": 4, "congestion": 0.89},
    "Sarjapur Road":       {"lanes": 4, "congestion": 0.90},
    "Marathahalli Bridge": {"lanes": 4, "congestion": 0.91},
}
DEFAULT_ROAD = {"lanes": 4, "congestion": 0.85}

_ROADS_BY_KEY = {name.lower(): (name, params) for name, params in ROADS.items()}


def road_params(road: str):
    """(display name, params) for a road; unknown roads get default assumptions."""
    name, params = _ROADS_BY_KEY.get(road.strip().lower(), (road.strip(), DEFAULT_ROAD))
    lanes = params["lanes"]
    capacity = lanes * CAPACITY_PER_LANE
    peak_vc = 0.75 + 0.5 * params["congestion"]
    return name, {
        "lanes": lanes,
        "congestion": params["congestion"],
        "capacity": capacity,
        "peak_vc": round(peak_vc, 3),
        "peak_volume": round(peak_vc * capacity),
    }


def bpr_delay(vc: float) -> float:
    """Congestion delay as a fraction of free-flow travel time."""
    return ALPHA * max(vc, 0.0) ** BETA


def estimate(road: str, vehicles: int):
    """Estimate how much peak-hour congestion drops when `vehicles` private vehicles switch to buses."""
    if vehicles < 0:
        raise ValueError("vehicles must be >= 0")
    name, p = road_params(road)

    buses = math.ceil(vehicles * CAR_OCCUPANCY / BUS_CAPACITY) if vehicles else 0
    pcu_removed = max(vehicles * PCU_PER_PRIVATE_VEHICLE - buses * BUS_PCU, 0.0)

    vc_before = p["peak_volume"] / p["capacity"]
    vc_after = max(p["peak_volume"] - pcu_removed, 0.0) / p["capacity"]

    delay_before, delay_after = bpr_delay(vc_before), bpr_delay(vc_after)
    congestion_reduction = 100.0 * (delay_before - delay_after) / delay_before if delay_before else 0.0
    travel_time_reduction = 100.0 * (delay_before - delay_after) / (1 + delay_before)

    return {
        "road": name,
        "vehicles": vehicles,
        "congestion_reduction": round(congestion_reduction, 2),
        "travel_time_reduction": round(travel_time_reduction, 2),
        "buses_added": buses,
        "pcu_removed": round(pcu_removed, 1),
        "vc_before": round(vc_before, 3),
        "vc_after": round(vc_after, 3),
        "road_assumptions": p,
    }


def parameters():
    """The global assumptions, for display."""
    return {
        "alpha": ALPHA,
        "beta": BETA,
        "capacity_per_lane": CAPACITY_PER_LANE,
        "car_occupancy": CAR_OCCUPANCY,
        "bus_capacity": BUS_CAPACITY,
        "bus_pcu": BUS_PCU,
        "pcu_per_private_vehicle": PCU_PER_PRIVATE_VEHICLE,
    }
