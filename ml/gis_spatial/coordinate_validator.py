"""Coordinate validation; missing values are reported, never replaced."""
def validate_points(points):
    valid=[]; missing=[]; invalid=[]; seen=set(); duplicates=[]
    for point in points:
        lat,lon=point.get('latitude'),point.get('longitude')
        if lat is None or lon is None or lat == '' or lon == '': missing.append(point); continue
        try: lat=float(lat); lon=float(lon)
        except (ValueError,TypeError): invalid.append({**point,'validation_error':'non_numeric_coordinate'}); continue
        if not -90 <= lat <= 90 or not -180 <= lon <= 180: invalid.append({**point,'validation_error':'out_of_wgs84_range'}); continue
        key=(round(lat,7),round(lon,7))
        item={**point,'latitude':lat,'longitude':lon,'crs':'EPSG:4326'}
        if key in seen: duplicates.append(item)
        else: seen.add(key)
        valid.append(item)
    return {'valid':valid,'missing':missing,'invalid':invalid,'duplicates':duplicates,'report':{'total_geographical_records':len(points),'valid_coordinates':len(valid),'missing_coordinates':len(missing),'invalid_coordinates':len(invalid),'duplicate_coordinate_records':len(duplicates),'unique_geographical_locations':len(seen),'coordinate_reference_system':'EPSG:4326 (WGS 84 latitude/longitude)'}}
