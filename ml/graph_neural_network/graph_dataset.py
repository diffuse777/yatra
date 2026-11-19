"""Directed edge splitting and negative sampling without held-out-edge leakage."""
from __future__ import annotations
import random

def split_edges(edges, node_count, seed=42, train_ratio=.70, validation_ratio=.15):
    if len(edges) < 6: raise ValueError('At least six unique directed transport connections are needed for GNN link prediction.')
    items = list(edges); random.Random(seed).shuffle(items)
    n_train = max(2, int(len(items) * train_ratio)); n_val = max(1, int(len(items) * validation_ratio))
    n_val = min(n_val, len(items) - n_train - 1)
    return {'train': items[:n_train], 'validation': items[n_train:n_train+n_val], 'test': items[n_train+n_val:]}

def negative_edges(node_count, forbidden_pairs, count, rng):
    candidates = [(a, b) for a in range(node_count) for b in range(node_count) if a != b and (a, b) not in forbidden_pairs]
    if len(candidates) < count: raise ValueError('Network is too dense to sample valid negative connections.')
    return rng.sample(candidates, count)

def graph_tensor_inputs(split, node_count, seed):
    """Train adjacency contains *only* training positives; validation/test positives are excluded."""
    rng = random.Random(seed); all_positive = {(e['source_id'], e['destination_id']) for part in split.values() for e in part}
    data = {'adjacency_edges': [(e['source_id'], e['destination_id']) for e in split['train']]}
    for name, positives in split.items():
        pos = [(e['source_id'], e['destination_id']) for e in positives]
        neg = negative_edges(node_count, all_positive, len(pos), rng)
        data[name] = {'pairs': pos + neg, 'labels': [1.0] * len(pos) + [0.0] * len(neg), 'positive_count': len(pos), 'negative_count': len(neg)}
    return data
