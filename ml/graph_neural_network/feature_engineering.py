"""Leakage-safe structural feature engineering for graph link prediction."""
from __future__ import annotations
import math

FEATURE_NAMES = ['train_out_degree', 'train_in_degree', 'train_incident_service_count', 'train_mean_scheduled_minutes']

def node_features(node_count, train_edges):
    out_degree = [0.0] * node_count; in_degree = [0.0] * node_count
    services = [0.0] * node_count; total_minutes = [0.0] * node_count
    for edge in train_edges:
        a, b, count, minutes = edge['source_id'], edge['destination_id'], edge['service_count'], edge['scheduled_minutes_mean']
        out_degree[a] += 1; in_degree[b] += 1; services[a] += count; services[b] += count
        total_minutes[a] += minutes; total_minutes[b] += minutes
    features = []
    for i in range(node_count):
        incident = out_degree[i] + in_degree[i]
        features.append([out_degree[i], in_degree[i], services[i], total_minutes[i] / incident if incident else 0.0])
    return features

def fit_standardizer(rows, train_node_ids):
    if not train_node_ids: train_node_ids = list(range(len(rows)))
    means = [sum(rows[i][j] for i in train_node_ids) / len(train_node_ids) for j in range(len(FEATURE_NAMES))]
    stds = []
    for j, mean in enumerate(means):
        value = math.sqrt(sum((rows[i][j] - mean) ** 2 for i in train_node_ids) / len(train_node_ids))
        stds.append(value if value > 1e-8 else 1.0)
    return {'feature_names': FEATURE_NAMES, 'means': means, 'stds': stds}

def transform(rows, scaler):
    return [[(x - scaler['means'][j]) / scaler['stds'][j] for j, x in enumerate(row)] for row in rows]
