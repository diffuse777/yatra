"""Explicit GIS execution and immutable result artifacts."""
import json, uuid
from datetime import datetime, timezone
from pathlib import Path
from .config import validate_config
from .data_loader import collect_records
from .coordinate_validator import validate_points
from .spatial_analysis import density, hotspots, route_analysis, accessibility

ROOT=Path(__file__).resolve().parents[2]; RESULTS_DIR=ROOT/'ml_results'/'gis_spatial'

def run_spatial_analysis(config=None, bus_stops=None, gps_rows=None, travel_routes=None):
    value=validate_config(config); raw=collect_records(bus_stops,gps_rows,travel_routes); checked=validate_points(raw['points'])
    valid=checked['valid']; stop_points=[p for p in valid if p['kind']=='bus_stop']
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    result={'run_id':run_id,'executed_at':datetime.now(timezone.utc).isoformat(),'status':'completed','configuration':value,'data_readiness':checked['report']|raw['source_snapshot']|{'available_routes':len(raw['routes']),'available_stops':len(bus_stops or []),'available_gps_observations':len(gps_rows or []),'spatial_demand_analysis':'unavailable: StopAnalytics records are system aggregate and have no geographic stop label.'},'validation_report':{'invalid_records':[{'id':x['id'],'error':x.get('validation_error')} for x in checked['invalid']],'missing_coordinate_records':[x['id'] for x in checked['missing']],'duplicate_coordinate_records':[x['id'] for x in checked['duplicates']]},'map_data':{'crs':'EPSG:4326','stops':[p for p in valid if p['kind']=='bus_stop'],'gps_observations':[p for p in valid if p['kind']=='gps_observation'],'routes':[r for r in raw['routes'] if len(r['coordinates'])>=2],'note':'Only persisted valid WGS84 coordinates are included. No coordinates are inferred from service names.'},'density_analysis':{'status':'completed' if stop_points else 'unavailable: no valid persisted bus-stop coordinates','cell_size_degrees':.1,'cells':density(stop_points)},'hotspot_analysis':hotspots(stop_points,value['dbscan_epsilon_km'],value['dbscan_min_samples']),'route_analysis':route_analysis(raw['routes']),'accessibility_analysis':accessibility(valid,value['coverage_radius_km']),'limitations':['Bus CSV records supply stop and route identifiers but no coordinates.','No persisted BusStop, GPS telemetry, BusService, or BusRoute records were present at this run.','Location-level demand analysis is disabled because StopAnalytics is system-wide aggregate only.']}
    _save(result); return result

def _save(result):
    RESULTS_DIR.mkdir(parents=True,exist_ok=True); run_dir=RESULTS_DIR/result['run_id']; run_dir.mkdir()
    files={'results.json':result,'configuration.json':result['configuration'],'data_readiness.json':result['data_readiness'],'coordinate_validation.json':result['validation_report'],'map_data.json':result['map_data'],'metrics.json':{'data_readiness':result['data_readiness'],'density_status':result['density_analysis']['status'],'hotspot_status':result['hotspot_analysis']['status'],'route_status':result['route_analysis']['status'],'accessibility_status':result['accessibility_analysis']['status']},'run_information.json':{key:result[key] for key in ('run_id','executed_at','status')}}
    for name,body in files.items(): (run_dir/name).write_text(json.dumps(body,indent=2),encoding='utf-8')
    (RESULTS_DIR/'latest_run.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def load_latest_results():
    file=RESULTS_DIR/'latest_run.json'; return json.loads(file.read_text(encoding='utf-8')) if file.is_file() else None

def load_run(run_id):
    file=RESULTS_DIR/run_id/'results.json'; return json.loads(file.read_text(encoding='utf-8')) if file.is_file() else None

def list_history():
    if not RESULTS_DIR.is_dir(): return []
    items=[]
    for directory in RESULTS_DIR.iterdir():
        file=directory/'run_information.json'
        if directory.is_dir() and file.is_file():
            info=json.loads(file.read_text(encoding='utf-8')); items.append(info)
    return sorted(items,key=lambda x:x['executed_at'],reverse=True)
