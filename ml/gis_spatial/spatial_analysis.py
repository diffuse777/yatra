"""Distance, density, hotspot, route and straight-line coverage calculations."""
from math import asin, cos, radians, sin, sqrt

EARTH_KM=6371.0088
def haversine_km(a,b):
    lat1,lon1,lat2,lon2=map(radians,(a[0],a[1],b[0],b[1])); return 2*EARTH_KM*asin(sqrt(sin((lat2-lat1)/2)**2+cos(lat1)*cos(lat2)*sin((lon2-lon1)/2)**2))

def density(points, cell_size=.1):
    cells={}
    for p in points:
        key=(int(p['latitude']/cell_size),int(p['longitude']/cell_size)); cells[key]=cells.get(key,0)+1
    return [{'cell_id':f'{x}:{y}','point_count':count} for (x,y),count in sorted(cells.items())]

def hotspots(points, epsilon_km, min_samples):
    if not points: return {'clusters':[],'isolated_points':[],'algorithm':'DBSCAN haversine','status':'unavailable: no valid coordinates'}
    from sklearn.cluster import DBSCAN
    import numpy as np
    coordinates=np.radians([[p['latitude'],p['longitude']] for p in points]); labels=DBSCAN(eps=epsilon_km/EARTH_KM,min_samples=min_samples,metric='haversine').fit_predict(coordinates)
    clusters={}; isolated=[]
    for point,label in zip(points,labels):
        if label == -1: isolated.append(point['id'])
        else: clusters.setdefault(int(label),[]).append(point)
    return {'algorithm':'DBSCAN haversine','epsilon_km':epsilon_km,'min_samples':min_samples,'clusters':[{'cluster_id':key,'size':len(rows),'centroid':{'latitude':round(sum(x['latitude'] for x in rows)/len(rows),7),'longitude':round(sum(x['longitude'] for x in rows)/len(rows),7)},'point_ids':[x['id'] for x in rows]} for key,rows in sorted(clusters.items())],'isolated_points':isolated,'status':'completed'}

def route_analysis(routes):
    complete=[]; incomplete=[]
    for route in routes:
        coords=route['coordinates']
        if len(coords)<2: incomplete.append({'id':route['id'],'name':route['name'],'reason':'fewer than two persisted ordered coordinates'}); continue
        length=sum(haversine_km(a,b) for a,b in zip(coords,coords[1:])); complete.append({'id':route['id'],'name':route['name'],'coordinate_count':len(coords),'straight_line_segment_length_km':round(length,4),'note':'Sum of geodesic segments; not road-network distance.'})
    return {'completed_routes':complete,'incomplete_routes':incomplete,'route_count_with_spatial_geometry':len(complete),'status':'completed' if complete else 'unavailable: no persisted ordered route geometries'}

def accessibility(valid_points, radius_km):
    stops=[p for p in valid_points if p['kind']=='bus_stop']; observations=[p for p in valid_points if p['kind']!='bus_stop']
    if not stops: return {'status':'unavailable: no valid persisted bus-stop coordinates','coverage_radius_km':radius_km,'nearest_stop_distances_km':[]}
    targets=observations or stops
    values=[]
    for point in targets:
        others=[x for x in stops if x['id']!=point['id']] or stops
        nearest=min(haversine_km((point['latitude'],point['longitude']),(x['latitude'],x['longitude'])) for x in others)
        values.append({'point_id':point['id'],'nearest_stop_straight_line_km':round(nearest,4),'within_configured_radius':nearest<=radius_km})
    ds=[x['nearest_stop_straight_line_km'] for x in values]
    return {'status':'completed','coverage_radius_km':radius_km,'coverage_definition':'Straight-line geodesic distance only; not walking accessibility.','nearest_stop_distances_km':values,'average_nearest_stop_distance_km':round(sum(ds)/len(ds),4),'median_nearest_stop_distance_km':round(sorted(ds)[len(ds)//2],4),'coverage_percentage':round(sum(x['within_configured_radius'] for x in values)*100/len(values),2)}
