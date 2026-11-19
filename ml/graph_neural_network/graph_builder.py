"""Build the directed graph strictly from Yatra Saarthi service records."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from ml.route_optimization.network_builder import build_transport_network

ROOT = Path(__file__).resolve().parents[2]

def build_transport_graph(db_services=None):
    """Return nodes and aggregated directed edges; never infer non-service links."""
    service_rows = []
    for service in db_services or []:
        # SQLAlchemy BusService objects are adapted here rather than coupling the ML module to Flask models.
        if isinstance(service, dict):
            service_rows.append(service)
        else:
            service_rows.append({'service_number': service.service_number, 'origin': service.origin,
                                 'destination': service.destination,
                                 'departure_time': service.departure_time.strftime('%H:%M') if service.departure_time else '',
                                 'arrival_time': service.arrival_time.strftime('%H:%M') if service.arrival_time else '',
                                 'via_routes': service.via_routes, 'stops': service.stops})
    raw = build_transport_network(ROOT, service_rows)
    nodes = sorted(raw.nodes)
    index = {name: i for i, name in enumerate(nodes)}
    grouped = defaultdict(list)
    for source, edges in raw.adjacency.items():
        for edge in edges:
            grouped[(source, edge['destination'])].append(edge)
    edges = []
    for (source, destination), records in grouped.items():
        edges.append({
            'source': source, 'destination': destination,
            'source_id': index[source], 'destination_id': index[destination],
            'service_count': len(records),
            'scheduled_minutes_mean': round(sum(x['time_minutes'] for x in records) / len(records), 3),
            'fare_mean': round(sum(x['cost'] for x in records) / len(records), 3),
            'congestion_mean': round(sum(x['congestion'] for x in records) / len(records), 3),
            'distance_km_mean': round(sum(x['distance_km'] for x in records) / len(records), 3),
        })
    return {'nodes': nodes, 'node_mapping': index, 'edges': edges, 'raw_record_count': raw.records,
            'parallel_connection_records': raw.edge_count,
            'provenance': {'connections': 'REAL DATA: service stop sequences from project CSV/database',
                           'schedule_minutes': 'REAL DATA: listed service schedules',
                           'fare': 'REAL DATA where listed',
                           'distance': 'ESTIMATED DATA: inherited scheduled-duration × 40 km/h estimate',
                           'congestion': 'REAL DATA where seat availability exists; otherwise ESTIMATED DATA baseline'}}
