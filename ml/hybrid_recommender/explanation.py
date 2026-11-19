def explain(item, context, scores, active):
    pieces=[]
    if context.get('origin') and context.get('destination'): pieces.append('matches the selected origin and destination')
    if context.get('maximum_budget') not in (None,'') and item.get('fare') is not None: pieces.append('fits the requested budget')
    if context.get('preferred_time') and item.get('departure_time'): pieces.append('is scored against the requested departure time')
    pieces.append('ranked from transport attributes and current trip context')
    if 'collaborative' not in active: pieces.append('no collaborative score was used because genuine interaction data is unavailable')
    return '; '.join(pieces)+'.'
