import json,uuid
from datetime import datetime,timezone
from pathlib import Path
from .config import validate_config
from .data_loader import load_items,interaction_readiness
from .collaborative_filtering import collaborative_status
ROOT=Path(__file__).resolve().parents[2]; RESULTS_DIR=ROOT/'ml_results'/'hybrid_recommendation'
def train_recommender(weights=None,local_buses=None,private_buses=None,bookings=None,preferences=None):
    weights=validate_config(weights); items,invalid=load_items(local_buses,private_buses)
    # Keep source identifiers, but do not expose duplicate catalog candidates.
    deduped=[]; seen=set()
    for item in items:
        key=(item['category'],item['name'],item['origin'],item['destination'],item.get('departure_time'),item.get('arrival_time'))
        if key in seen: invalid+=1; continue
        seen.add(key); deduped.append(item)
    items=deduped
    if not items: raise ValueError('No active transport items are available to build the recommendation catalog.')
    readiness=interaction_readiness(bookings,preferences); collaborative=collaborative_status(readiness)
    active=['content','context']; weights['collaborative']=0.0;weights['preference']=0.0
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    artifact={'run_id':run_id,'trained_at':datetime.now(timezone.utc).isoformat(),'status':'ready','items':items,'weights':weights,'active_components':active,'component_status':{'content':'active: transport attributes','context':'active: current travel request', 'collaborative':collaborative,'preference':'unavailable: no usable passenger preference records in this run'},'data_readiness':{'available_items':len(items),'government_transport_records':sum(x['category']=='government_bus' for x in items),'private_transport_records':sum(x['category']=='private_bus' for x in items),'invalid_or_excluded_records':invalid}|readiness,'evaluation':{'status':'unavailable','reason':'No genuine user-item interaction/relevance holdout exists; precision@K, recall@K, NDCG and MAP are not calculated.'}}
    RESULTS_DIR.mkdir(parents=True,exist_ok=True); directory=RESULTS_DIR/run_id;directory.mkdir()
    for name,body in {'artifact.json':artifact,'configuration.json':weights,'data_readiness.json':artifact['data_readiness'],'evaluation.json':artifact['evaluation'],'run_information.json':{k:artifact[k] for k in ('run_id','trained_at','status')}}.items():(directory/name).write_text(json.dumps(body,indent=2),encoding='utf-8')
    (RESULTS_DIR/'latest.json').write_text(json.dumps(artifact,indent=2),encoding='utf-8');return artifact
def load_latest():
    p=RESULTS_DIR/'latest.json';return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None
