DEFAULT_WEIGHTS={'content':.45,'context':.55,'collaborative':0.0,'preference':0.0}
def validate_config(data=None):
    value=dict(DEFAULT_WEIGHTS); value.update(data or {})
    for key in value:
        value[key]=float(value[key])
        if value[key]<0: raise ValueError('Recommendation weights must be non-negative.')
    if sum(value.values())<=0: raise ValueError('At least one recommendation weight must be positive.')
    return value
