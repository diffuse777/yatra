"""Attribute-based similarity without arbitrary identifier values."""
def content_score(item, context):
    checks=[]
    for key in ('origin','destination','preferred_transport_type'):
        wanted=(context.get(key) or '').strip().casefold()
        actual=(item.get('bus_type') if key=='preferred_transport_type' else item.get(key)) or ''
        if wanted: checks.append(1.0 if wanted in str(actual).casefold() else 0.0)
    interests=[str(x).casefold() for x in context.get('interests',[]) if x]
    if interests:
        text=' '.join([item.get('destination',''),item.get('bus_type',''),*item.get('amenities',[])]).casefold(); checks.append(sum(x in text for x in interests)/len(interests))
    return round(sum(checks)/len(checks),6) if checks else 0.5
