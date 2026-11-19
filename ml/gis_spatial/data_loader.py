"""Adapt Flask records into plain geographic records without adding coordinates."""
from pathlib import Path
import csv

ROOT=Path(__file__).resolve().parents[2]

def collect_records(bus_stops=None, gps_rows=None, travel_routes=None):
    points=[]
    for row in bus_stops or []:
        points.append({'id':f'stop:{row.id}','kind':'bus_stop','name':row.name,'latitude':row.latitude,'longitude':row.longitude,'details':{'location':row.location,'impact_zone':row.impact_zone,'major_stop':bool(row.is_major_stop)}})
    for row in gps_rows or []:
        points.append({'id':f'gps:{row.id}','kind':'gps_observation','name':row.bus_number or row.device_id,'latitude':row.latitude,'longitude':row.longitude,'details':{'route_key':row.route_key,'device_id':row.device_id,'last_updated':row.last_updated.isoformat() if row.last_updated else None}})
    routes=[]
    for row in travel_routes or []:
        coords=[]
        if row.origin_lat is not None and row.origin_lng is not None: coords.append([row.origin_lat,row.origin_lng])
        for step in row.route_steps or []:
            if isinstance(step,dict) and isinstance(step.get('coordinates'),(list,tuple)) and len(step['coordinates'])==2: coords.append(step['coordinates'])
        if row.destination_lat is not None and row.destination_lng is not None: coords.append([row.destination_lat,row.destination_lng])
        routes.append({'id':f'travel_route:{row.id}','name':row.route_name or f'Route {row.id}','coordinates':coords,'source':'REAL DATA: persisted TravelRoute coordinates'})
    service_records=0
    for filename in ('govt_buses.csv','private_buses.csv'):
        with (ROOT/'data'/filename).open(encoding='utf-8-sig',newline='') as handle: service_records += sum(1 for _ in csv.DictReader(handle))
    return {'points':points,'routes':routes,'source_snapshot':{'csv_service_records':service_records,'persisted_bus_stops':len(bus_stops or []),'persisted_gps_observations':len(gps_rows or []),'persisted_travel_routes':len(travel_routes or [])}}
