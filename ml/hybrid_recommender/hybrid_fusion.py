def fuse(scores, weights, active):
    enabled={k:weights.get(k,0) for k in active if weights.get(k,0)>0}
    total=sum(enabled.values())
    if not total: return 0.0,{}
    normalized={k:v/total for k,v in enabled.items()}
    return round(sum(scores.get(k,0)*normalized[k] for k in normalized),6),normalized
