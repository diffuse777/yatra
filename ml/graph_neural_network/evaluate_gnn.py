"""Held-out evaluation helpers for GNN link prediction."""
from .graph_metrics import link_metrics

def evaluate(model, features, adjacency, pairs, labels):
    import torch
    model.eval()
    with torch.no_grad():
        logits = model(features, adjacency, torch.tensor(pairs, dtype=torch.long))
        probabilities = torch.sigmoid(logits).cpu().tolist()
    return link_metrics(labels, probabilities), probabilities
