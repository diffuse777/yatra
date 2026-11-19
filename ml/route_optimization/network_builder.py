"""Build a directed transport graph from Yatra Saarthi's operational services.

Service schedules and fares are project data.  The project does not contain leg
distances, so every distance is explicitly marked as a schedule-derived estimate
(40 km/h applied to scheduled minutes).  CSV seat availability gives measured
occupancy; absent occupancy uses a documented 50% baseline estimate.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ESTIMATED_SPEED_KMPH = 40.0

class TransportGraph:
    def __init__(self):
        self.adjacency = defaultdict(list)
        self.nodes = set()
        self.edge_count = 0
        self.records = 0

    def add_edge(self, source, destination, **data):
        if not source or not destination or source == destination:
            return
        self.nodes.update((source, destination))
        self.adjacency[source].append(dict(data, source=source, destination=destination))
        self.edge_count += 1

    def get_edges(self, source, destination):
        return [e for e in self.adjacency.get(source, []) if e["destination"] == destination]

def _minutes(start, end):
    try:
        a = datetime.strptime(str(start), "%H:%M")
        b = datetime.strptime(str(end), "%H:%M")
        value = (b - a).total_seconds() / 60
        return value + 1440 if value <= 0 else value
    except (ValueError, TypeError):
        return 60.0

def _stops(record):
    middle = record.get("via_stops") or record.get("via_routes") or record.get("stops") or []
    if isinstance(middle, str):
        middle = [x.strip() for x in middle.replace(";", ",").split(",") if x.strip()]
    elif isinstance(middle, list):
        middle = [x.get("name", "") if isinstance(x, dict) else str(x) for x in middle]
    return [record.get("origin", "").strip(), *middle, record.get("destination", "").strip()]

def _add_record(graph, record):
    stops = _stops(record)
    if len(stops) < 2 or not all(stops):
        return
    legs = len(stops) - 1
    duration = _minutes(record.get("departure_time"), record.get("arrival_time"))
    fare = float(record.get("fare") or 0)
    seats, total = record.get("seat_availability"), record.get("total_seats")
    if seats not in (None, "") and total not in (None, "", 0, "0"):
        congestion = max(0.0, min(100.0, (1 - float(seats) / float(total)) * 100))
        crowd_source = "REAL DATA: service seat availability / total seats"
    else:
        congestion = 50.0
        crowd_source = "ESTIMATED DATA: 50% baseline because no occupancy data is recorded"
    for a, b in zip(stops, stops[1:]):
        minutes = duration / legs
        graph.add_edge(a, b,
            time_minutes=round(minutes, 2),
            distance_km=round(minutes / 60 * ESTIMATED_SPEED_KMPH, 2),
            cost=round(fare / legs, 2), congestion=round(congestion, 2),
            service_number=str(record.get("service_number") or record.get("route_number") or "Unknown service"),
            operator=str(record.get("operator") or "Yatra Saarthi service"),
            provenance={"time": "REAL DATA: scheduled service duration", "cost": "REAL DATA: listed service fare", "distance": "ESTIMATED DATA: scheduled duration × 40 km/h (no distance field)", "congestion": crowd_source})
    graph.records += 1

def build_transport_network(project_root, db_services=None):
    graph = TransportGraph()
    for service in db_services or []:
        _add_record(graph, service)
    for name in ("govt_buses.csv", "private_buses.csv"):
        path = Path(project_root) / "data" / name
        if path.is_file():
            with path.open(encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    _add_record(graph, row)
    return graph
