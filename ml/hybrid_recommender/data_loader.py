"""Adapt genuine database transport records into recommendation items."""
def _time(value): return value.strftime('%H:%M') if value else None
def load_items(local_buses, private_buses):
    items=[]; invalid=0
    for row in local_buses or []:
        if not row.origin or not row.destination: invalid+=1; continue
        items.append({'item_id':f'local:{row.id}','source':'REAL DATA: LocalBus database record','category':'government_bus','name':row.bus_number,'operator':row.operator,'origin':row.origin,'destination':row.destination,'departure_time':_time(row.departure_time),'arrival_time':_time(row.arrival_time),'fare':row.fare,'bus_type':row.bus_type,'via_stops':row.via_stops or [],'seat_availability':row.seat_availability,'total_seats':row.total_seats,'status':row.status,'booking_url':None})
    for row in private_buses or []:
        if not row.origin or not row.destination: invalid+=1; continue
        items.append({'item_id':f'private:{row.id}','source':'REAL DATA: PrivateOperator database record','category':'private_bus','name':row.bus_number,'operator':row.operator_name,'origin':row.origin,'destination':row.destination,'departure_time':_time(row.departure_time),'arrival_time':_time(row.arrival_time),'fare':row.fare,'bus_type':row.bus_type,'via_stops':row.via_stops or [],'amenities':row.amenities or [],'seat_availability':row.seat_availability,'total_seats':row.total_seats,'status':row.status,'booking_url':row.booking_url})
    return items,invalid

def interaction_readiness(bookings, preferences):
    # A booking is an observed passenger/service event only when it carries both an identity and service id.
    valid=[x for x in bookings or [] if x.passenger_phone and x.service_number]
    users={x.passenger_phone for x in valid}; return {'users':len(users),'genuine_interactions':len(valid),'usable_preference_records':len(preferences or []),'collaborative_available':len(users)>=2 and len(valid)>=5}
