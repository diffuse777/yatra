from .content_based import content_score
from .context_engine import eligible,context_score
from .hybrid_fusion import fuse
from .explanation import explain
from .train import load_latest
def recommend_travel(context, top_k=5):
    artifact=load_latest()
    if not artifact: raise ValueError('No recommendation catalog is trained. An administrator must refresh it first.')
    top_k=int(top_k)
    if not 1<=top_k<=20: raise ValueError('top_k must be between 1 and 20.')
    active=artifact['active_components']; out=[]
    for item in artifact['items']:
        if not eligible(item,context): continue
        scores={'content':content_score(item,context),'context':context_score(item,context)}
        final,weights=fuse(scores,artifact['weights'],active)
        out.append({**item,'content_score':scores['content'],'context_score':scores['context'],'collaborative_score':None,'preference_score':None,'active_weights':weights,'hybrid_score':final,'explanation':explain(item,context,scores,active)})
    out.sort(key=lambda x:(-x['hybrid_score'], x['fare'] if x['fare'] is not None else float('inf'),x['item_id']))
    return {'generated_at':artifact['trained_at'],'context':context,'active_components':active,'component_status':artifact['component_status'],'recommendations':out[:top_k],'candidate_count':len(out),'evaluation_note':artifact['evaluation']}
