"""Bounded training pipeline for leakage-safe directed transport link prediction."""
from __future__ import annotations
import csv, json, random, uuid, time
from datetime import datetime, timezone
from pathlib import Path
from .graph_builder import build_transport_graph
from .graph_dataset import split_edges, graph_tensor_inputs
from .feature_engineering import node_features, fit_standardizer, transform
from .gnn_model import build_gcn, normalized_adjacency
from .evaluate_gnn import evaluate
from .graph_metrics import graph_statistics
from .visualization import chart_data, save_pngs

ROOT = Path(__file__).resolve().parents[2]; RESULTS_DIR = ROOT / 'ml_results' / 'gnn'
DEFAULT_CONFIG = {'hidden_dim': 32, 'embedding_dim': 16, 'dropout': .20, 'learning_rate': .01, 'epochs': 80, 'early_stopping_patience': 12, 'random_seed': 42}

def _validate(config):
    if not (4 <= int(config['hidden_dim']) <= 128 and 2 <= int(config['embedding_dim']) <= 64 and 1 <= int(config['epochs']) <= 300 and 0 <= float(config['dropout']) < 1 and 0 < float(config['learning_rate']) <= .1):
        raise ValueError('Invalid GNN configuration values.')

def _loss(model, features, adjacency, pairs, labels, loss_fn, torch):
    logits = model(features, adjacency, torch.tensor(pairs, dtype=torch.long)); return loss_fn(logits, torch.tensor(labels, dtype=torch.float32)), logits

def train_gnn_pipeline(config=None, db_services=None):
    try:
        import torch, numpy as np
    except ImportError as exc:
        raise RuntimeError('GNN training requires PyTorch and NumPy. Install requirements.txt in the deployment environment.') from exc
    started_at = time.perf_counter(); config = dict(DEFAULT_CONFIG); config.update(config or {}); _validate(config)
    seed = int(config['random_seed']); random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    graph = build_transport_graph(db_services); edges, nodes = graph['edges'], graph['nodes']
    split = split_edges(edges, len(nodes), seed); tensor_data = graph_tensor_inputs(split, len(nodes), seed)
    train_nodes = sorted({i for edge in split['train'] for i in (edge['source_id'], edge['destination_id'])})
    raw_features = node_features(len(nodes), split['train']); scaler = fit_standardizer(raw_features, train_nodes)
    features = torch.tensor(transform(raw_features, scaler), dtype=torch.float32)
    adjacency = normalized_adjacency(len(nodes), tensor_data['adjacency_edges'])
    model = build_gcn(features.shape[1], int(config['hidden_dim']), int(config['embedding_dim']), float(config['dropout']))
    optimizer = torch.optim.Adam(model.parameters(), lr=float(config['learning_rate']), weight_decay=1e-4); loss_fn = torch.nn.BCEWithLogitsLoss()
    best_state, best_val, waiting, history = None, float('inf'), 0, []
    for epoch in range(1, int(config['epochs']) + 1):
        model.train(); optimizer.zero_grad(); train_loss, _ = _loss(model, features, adjacency, tensor_data['train']['pairs'], tensor_data['train']['labels'], loss_fn, torch); train_loss.backward(); optimizer.step()
        model.eval()
        with torch.no_grad(): val_loss, _ = _loss(model, features, adjacency, tensor_data['validation']['pairs'], tensor_data['validation']['labels'], loss_fn, torch)
        history.append({'epoch': epoch, 'train_loss': round(float(train_loss.item()), 8), 'validation_loss': round(float(val_loss.item()), 8)})
        if val_loss.item() < best_val - 1e-7:
            best_val=float(val_loss.item()); best_state={k:v.detach().clone() for k,v in model.state_dict().items()}; waiting=0
        else:
            waiting += 1
            if waiting >= int(config['early_stopping_patience']): break
    best_epoch = min(history, key=lambda item: item['validation_loss'])['epoch']; model.load_state_dict(best_state)
    metrics, probabilities = evaluate(model, features, adjacency, tensor_data['test']['pairs'], tensor_data['test']['labels'])
    model.eval()
    with torch.no_grad(): embeddings=model.encode(features, adjacency).cpu().numpy()
    centered = embeddings - embeddings.mean(axis=0, keepdims=True)
    projection = (centered @ np.linalg.svd(centered, full_matrices=False)[2][:2].T).tolist() if len(nodes) >= 2 else [[0.0, 0.0]]
    prediction_rows=[]
    for (source_id, destination_id), actual, probability in zip(tensor_data['test']['pairs'], tensor_data['test']['labels'], probabilities):
        prediction_rows.append({'source_id':source_id,'source':nodes[source_id],'destination_id':destination_id,'destination':nodes[destination_id],'actual_connection_label':int(actual),'predicted_connection_probability':round(probability,6),'split':'held_out_test'})
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    graph_info={'run_id':run_id,'task':'Self-supervised directed transport link prediction','task_reason':'No stop-level historical labels exist: all persisted historical demand rows are System Aggregate. Positive labels are observed service connections; negatives are sampled non-connections.','dataset':{'service_records':graph['raw_record_count'],'parallel_connection_records':graph['parallel_connection_records'],'unique_nodes':len(nodes),'unique_directed_connections':len(edges)},'node_mapping':graph['node_mapping'],'edges':edges,'split':{key:[(e['source_id'],e['destination_id']) for e in value] for key,value in split.items()},'training_adjacency_edges':tensor_data['adjacency_edges'],'features':{'names':scaler['feature_names'],'raw_values':raw_features,'scaler':scaler,'note':'Features and adjacency use training edges only; validation/test positives are excluded.'},'edge_features':['service_count','scheduled_minutes_mean','fare_mean','congestion_mean','distance_km_mean'],'provenance':graph['provenance'],'graph_statistics':graph_statistics(nodes,edges),'sample_counts':{key:{'positive':tensor_data[key]['positive_count'],'negative':tensor_data[key]['negative_count'],'total':len(tensor_data[key]['labels'])} for key in ('train','validation','test')}}
    payload={'run_id':run_id,'trained_at':datetime.now(timezone.utc).isoformat(),'task':graph_info['task'],'configuration':config|{'input_dim':features.shape[1],'layers':2,'optimizer':'Adam','loss':'BCEWithLogitsLoss'},'training_summary':{'epochs_completed':len(history),'best_epoch':best_epoch,'best_validation_loss':round(best_val,8),'final_training_loss':history[-1]['train_loss'],'final_validation_loss':history[-1]['validation_loss'],'duration_seconds':round(time.perf_counter()-started_at,4)},'metrics':metrics,'curve_data':chart_data(tensor_data['test']['labels'], probabilities),'training_history':history,'predictions':prediction_rows,'embedding_projection':[{'node_id':i,'name':nodes[i],'x':round(float(point[0]),6),'y':round(float(point[1]),6)} for i,point in enumerate(projection)],'graph_information':graph_info,'evaluation_information':{'split_method':'Random directed-edge split with fixed seed: 70% train, 15% validation, 15% test. Test/validation positive edges are removed from message-passing adjacency.','evaluation_set':'Held-out positive service connections + equal number of non-connection negatives.','metric_notes':'Metrics describe structural link reconstruction, not passenger demand, crowd, travel time, or route recommendations.'}}
    _save(payload, model, embeddings, torch); return payload

def _save(payload, model, embeddings, torch):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True); run_dir=RESULTS_DIR/payload['run_id']; (run_dir/'model').mkdir(parents=True)
    artifacts={'results.json':payload,'metrics.json':payload['metrics'],'node_mapping.json':payload['graph_information']['node_mapping'],'graph_information.json':payload['graph_information'],'training_history.json':payload['training_history'],'evaluation_information.json':payload['evaluation_information'],'run_information.json':{k:payload[k] for k in ('run_id','trained_at','task','configuration','training_summary')}}
    for name,body in artifacts.items(): (run_dir/name).write_text(json.dumps(body,indent=2),encoding='utf-8')
    with (run_dir/'predictions.csv').open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=payload['predictions'][0].keys()); writer.writeheader(); writer.writerows(payload['predictions'])
    import numpy as np; np.save(run_dir/'node_embeddings.npy',embeddings); torch.save({'state_dict':model.state_dict(),'configuration':payload['configuration']},run_dir/'model'/'gnn_link_predictor.pt')
    pngs = save_pngs(run_dir, payload['training_history'], [row['actual_connection_label'] for row in payload['predictions']], [row['predicted_connection_probability'] for row in payload['predictions']], payload['graph_information'], payload['embedding_projection'], payload['metrics'])
    (run_dir/'visualization_information.json').write_text(json.dumps({'files':pngs},indent=2),encoding='utf-8')
    # Latest aliases support page loading; immutable run folders retain prior experiments.
    for name,body in artifacts.items(): (RESULTS_DIR/name).write_text(json.dumps(body,indent=2),encoding='utf-8')
    (RESULTS_DIR/'predictions.csv').write_text((run_dir/'predictions.csv').read_text(encoding='utf-8'),encoding='utf-8'); np.save(RESULTS_DIR/'node_embeddings.npy',embeddings)
    (RESULTS_DIR/'model').mkdir(exist_ok=True); torch.save({'state_dict':model.state_dict(),'configuration':payload['configuration']},RESULTS_DIR/'model'/'gnn_link_predictor.pt')
    (RESULTS_DIR/'visualization_information.json').write_text((run_dir/'visualization_information.json').read_text(encoding='utf-8'),encoding='utf-8')
    (RESULTS_DIR/'latest_run.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
