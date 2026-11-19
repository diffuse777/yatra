"""Reusable saved-GNN structural connection prediction interface."""
from __future__ import annotations
import json
from pathlib import Path
from .feature_engineering import transform
from .gnn_model import build_gcn, normalized_adjacency

ROOT=Path(__file__).resolve().parents[2]; RESULTS_DIR=ROOT/'ml_results'/'gnn'
def load_gnn_results():
    path=RESULTS_DIR/'latest_run.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None

def predict_connection(source, destination):
    payload=load_gnn_results()
    if not payload: raise ValueError('No trained GNN result is available. An administrator must train it first.')
    info=payload['graph_information']; mapping=info['node_mapping']
    if source not in mapping or destination not in mapping: raise ValueError('Unknown source or destination transport node.')
    try: import torch
    except ImportError as exc: raise RuntimeError('PyTorch is required to load the trained GNN.') from exc
    config=payload['configuration']; model=build_gcn(config['input_dim'],config['hidden_dim'],config['embedding_dim'],config['dropout'])
    checkpoint=torch.load(RESULTS_DIR/'model'/'gnn_link_predictor.pt',map_location='cpu',weights_only=True); model.load_state_dict(checkpoint['state_dict']); model.eval()
    features=torch.tensor(transform(info['features']['raw_values'],info['features']['scaler']),dtype=torch.float32); adjacency=normalized_adjacency(len(mapping),[tuple(x) for x in info['training_adjacency_edges']])
    with torch.no_grad(): probability=torch.sigmoid(model(features,adjacency,torch.tensor([[mapping[source],mapping[destination]]]))).item()
    return {'source':source,'destination':destination,'connection_probability':round(probability,6),'task':payload['task'],'warning':'Structural link probability only; it does not confirm a bookable/live service or predict demand, time, or congestion.'}
