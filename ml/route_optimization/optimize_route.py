"""Application-facing NSGA-II optimisation and persisted result artifacts."""
from __future__ import annotations
import csv, json, uuid
from datetime import datetime, timezone
from pathlib import Path
from .network_builder import build_transport_network
from .nsga2_optimizer import NSGA2Optimizer, DEFAULT_CONFIG
from .compromise_selector import select_compromise, validate_weights

ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "ml_results" / "nsga2"

def _serialize(item, route_id):
    values = item["evaluation"]
    return {"route_id": route_id, "stop_sequence": item["route"], "travel_time_minutes": values["travel_time_minutes"], "distance_km": values["distance_km"], "cost_inr": values["cost_inr"], "congestion_score": values["congestion_score"], "pareto_rank": item["rank"], "crowding_distance": None if item["crowding_distance"] == float("inf") else round(item["crowding_distance"], 6), "services": [{"service_number": e["service_number"], "operator": e["operator"]} for e in values["edges"]], "data_provenance": values["provenance"]}

def _service_rows(db_services):
    rows = []
    for s in db_services or []:
        rows.append({"service_number": s.service_number, "origin": s.origin, "destination": s.destination, "departure_time": s.departure_time.strftime("%H:%M") if s.departure_time else "", "arrival_time": s.arrival_time.strftime("%H:%M") if s.arrival_time else "", "via_routes": s.via_routes, "stops": s.stops})
    return rows

def optimize_route(source, destination, config=None, weights=None, db_services=None):
    source, destination = (source or "").strip(), (destination or "").strip()
    if not source or not destination or source == destination: raise ValueError("Source and destination must be different non-empty transport nodes.")
    graph = build_transport_network(ROOT, _service_rows(db_services))
    if source not in graph.nodes: raise ValueError(f"Unknown source: {source}")
    if destination not in graph.nodes: raise ValueError(f"Unknown destination: {destination}")
    optimizer = NSGA2Optimizer(graph, source, destination, config)
    result = optimizer.run(); weights = validate_weights(weights)
    routes = [_serialize(x, f"R{i + 1}") for i, x in enumerate(result["population"])]
    pareto = [_serialize(x, f"P{i + 1}") for i, x in enumerate(result["pareto"])]
    # Apply transparent preference scoring only to the already-calculated front.
    raw_by_path = {tuple(x["route"]): x for x in result["pareto"]}
    compromise_raw, weights = select_compromise(list(raw_by_path.values()), weights)
    compromise = _serialize(compromise_raw, "recommended") if compromise_raw else None
    if compromise: compromise["weighted_compromise_score"] = compromise_raw["compromise_score"]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    payload = {"run_id": run_id, "optimization_timestamp": datetime.now(timezone.utc).isoformat(), "source": source, "destination": destination, "configuration": optimizer.config | {"objective_count": 4, "weights": weights}, "network": {"available_transport_nodes": len(graph.nodes), "available_connections": graph.edge_count, "available_route_records": graph.records, "data_classification": {"schedule_time": "REAL DATA", "fare": "REAL DATA where listed", "distance": "ESTIMATED DATA: scheduled duration × 40 km/h", "congestion": "REAL DATA where seat availability exists; otherwise ESTIMATED DATA: 50% baseline"}}, "routes": routes, "pareto_routes": pareto, "best_compromise_route": compromise, "optimization_history": result["history"], "insights": {"total_candidate_routes_evaluated": len(result["population"]) + optimizer.config["population_size"] * optimizer.config["generations"], "valid_routes": len(result["population"]), "invalid_routes_rejected": result["invalid_rejected"], "routes_repaired": result["repaired"], "pareto_optimal_route_count": len(pareto), "best_travel_time_route": min(pareto, key=lambda x: x["travel_time_minutes"], default=None), "best_distance_route": min(pareto, key=lambda x: x["distance_km"], default=None), "best_cost_route": min(pareto, key=lambda x: x["cost_inr"], default=None), "lowest_congestion_route": min(pareto, key=lambda x: x["congestion_score"], default=None)}}
    _save(payload); return payload

def _save(payload):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True); run_dir = RESULTS_DIR / payload["run_id"]; run_dir.mkdir()
    json_artifacts = (("optimization_results.json", payload), ("pareto_routes.json", payload["pareto_routes"]), ("optimization_history.json", payload["optimization_history"]), ("configuration.json", payload["configuration"]), ("run_information.json", {k: payload[k] for k in ("run_id", "optimization_timestamp", "source", "destination", "network")}))
    for name, body in json_artifacts:
        (run_dir / name).write_text(json.dumps(body, indent=2), encoding="utf-8")
    with (run_dir / "route_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["route_id", "stop_sequence", "travel_time_minutes", "distance_km", "cost_inr", "congestion_score", "pareto_rank", "crowding_distance"]); writer.writeheader()
        for row in payload["routes"]:
            writer.writerow({key: (" → ".join(row[key]) if key == "stop_sequence" else row.get(key)) for key in writer.fieldnames})
    # Root-level files are the latest-result convenience view; immutable per-run copies remain above.
    for name, body in json_artifacts:
        (RESULTS_DIR / name).write_text(json.dumps(body, indent=2), encoding="utf-8")
    (RESULTS_DIR / "route_comparison.csv").write_text((run_dir / "route_comparison.csv").read_text(encoding="utf-8"), encoding="utf-8")
    (RESULTS_DIR / "latest_run.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

def load_latest_results():
    path = RESULTS_DIR / "latest_run.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

def list_network_nodes(db_services=None):
    return sorted(build_transport_network(ROOT, _service_rows(db_services)).nodes)
