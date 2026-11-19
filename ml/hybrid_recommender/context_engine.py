"""Request-time eligibility and context relevance for transport candidates."""
from datetime import datetime
def eligible(item, context):
    origin=(context.get('origin') or '').strip().casefold(); destination=(context.get('destination') or '').strip().casefold()
    if origin and item['origin'].casefold()!=origin: return False
    if destination and item['destination'].casefold()!=destination: return False
    if item.get('status','').casefold() in {'cancelled','inactive'}: return False
    if context.get('maximum_budget') not in (None,'') and item.get('fare') is not None and float(item['fare'])>float(context['maximum_budget']): return False
    return True
def context_score(item, context):
    scores=[]
    if context.get('origin'): scores.append(1.0)
    if context.get('destination'): scores.append(1.0)
    budget=context.get('maximum_budget')
    if budget not in (None,'') and item.get('fare') is not None: scores.append(max(0.0,1-float(item['fare'])/max(float(budget),1)))
    preferred=context.get('preferred_time')
    if preferred and item.get('departure_time'):
        try:
            a=datetime.strptime(preferred,'%H:%M'); b=datetime.strptime(item['departure_time'],'%H:%M'); gap=abs((a-b).seconds/60); gap=min(gap,1440-gap); scores.append(max(0,1-gap/720))
        except ValueError: pass
    return round(sum(scores)/len(scores),6) if scores else .5
