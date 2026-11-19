"""Transparent weighted compromise decision support for an unchanged Pareto front."""
DEFAULT_WEIGHTS = {"travel_time": .35, "distance": .20, "cost": .25, "congestion": .20}

def validate_weights(weights=None):
    value = dict(DEFAULT_WEIGHTS); value.update(weights or {})
    if any(float(x) < 0 for x in value.values()) or abs(sum(map(float, value.values())) - 1) > .0001:
        raise ValueError("Objective weights must be non-negative and sum to 1.")
    return {k: float(v) for k, v in value.items()}

def select_compromise(routes, weights=None):
    if not routes: return None
    weights = validate_weights(weights)
    lows = [min(x["objectives"][i] for x in routes) for i in range(4)]
    highs = [max(x["objectives"][i] for x in routes) for i in range(4)]
    for route in routes:
        normalized = [(x - lows[i]) / (highs[i] - lows[i]) if highs[i] != lows[i] else 0 for i, x in enumerate(route["objectives"])]
        route["normalized_objectives"] = normalized
        route["compromise_score"] = round(sum(normalized[i] * list(weights.values())[i] for i in range(4)), 6)
    return min(routes, key=lambda x: x["compromise_score"]), weights
