"""Objective evaluation for valid graph paths."""
def evaluate_route(graph, route, transfer_wait_minutes=15):
    edges = []
    for start, end in zip(route, route[1:]):
        choices = graph.get_edges(start, end)
        if not choices:
            return None
        # An edge choice is part of a candidate service; choose it deterministically.
        edges.append(min(choices, key=lambda x: (x["time_minutes"], x["cost"])))
    time = sum(e["time_minutes"] for e in edges) + max(0, len(edges) - 1) * transfer_wait_minutes
    distance = sum(e["distance_km"] for e in edges)
    cost = sum(e["cost"] for e in edges)
    travel_minutes = sum(e["time_minutes"] for e in edges) or 1
    congestion = sum(e["congestion"] * e["time_minutes"] for e in edges) / travel_minutes
    provenance = {key: sorted({e["provenance"][key] for e in edges}) for key in ("time", "distance", "cost", "congestion")}
    return {"travel_time_minutes": round(time, 2), "distance_km": round(distance, 2), "cost_inr": round(cost, 2), "congestion_score": round(congestion, 2), "edges": edges, "provenance": provenance}

def objectives(result):
    return (result["travel_time_minutes"], result["distance_km"], result["cost_inr"], result["congestion_score"])
