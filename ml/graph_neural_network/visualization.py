"""Persist actual training/evaluation visualizations without touching model outputs."""
from pathlib import Path
import os

def chart_data(labels, probabilities):
    from sklearn.metrics import roc_curve, precision_recall_curve
    fpr, tpr, _ = roc_curve(labels, probabilities)
    precision, recall, _ = precision_recall_curve(labels, probabilities)
    return {'roc_curve': [{'false_positive_rate':round(float(x),8),'true_positive_rate':round(float(y),8)} for x,y in zip(fpr,tpr)], 'precision_recall_curve': [{'recall':round(float(x),8),'precision':round(float(y),8)} for x,y in zip(recall,precision)]}

def save_pngs(directory, history, labels, probabilities, graph_info, projection, metrics):
    """PNG exports use only persisted training/evaluation arrays from this run.

    Charts are a convenience artifact, not a training requirement.  A missing
    local plotting stack must never invalidate an otherwise successful model
    run or prevent its metrics/results from being persisted.
    """
    cache = Path(directory) / '.matplotlib-cache'; cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(cache))
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import networkx as nx
    except ImportError:
        return []
    directory = Path(directory); output = directory / 'visualizations'; output.mkdir(parents=True, exist_ok=True)
    def save(name): plt.tight_layout(); plt.savefig(output / name, dpi=150); plt.close()
    plt.figure(figsize=(7,4)); plt.plot([x['epoch'] for x in history],[x['train_loss'] for x in history],label='Training'); plt.plot([x['epoch'] for x in history],[x['validation_loss'] for x in history],label='Validation'); plt.xlabel('Epoch'); plt.ylabel('BCE loss'); plt.legend(); plt.title('GNN training and validation loss'); save('training_validation_loss.png')
    curve=chart_data(labels,probabilities); plt.figure(figsize=(5,4)); plt.plot([x['false_positive_rate'] for x in curve['roc_curve']],[x['true_positive_rate'] for x in curve['roc_curve']]); plt.plot([0,1],[0,1],'--',color='gray'); plt.xlabel('False positive rate'); plt.ylabel('True positive rate'); plt.title('Held-out ROC curve'); save('roc_curve.png')
    plt.figure(figsize=(5,4)); plt.plot([x['recall'] for x in curve['precision_recall_curve']],[x['precision'] for x in curve['precision_recall_curve']]); plt.xlabel('Recall'); plt.ylabel('Precision'); plt.title('Held-out precision-recall curve'); save('precision_recall_curve.png')
    plt.figure(figsize=(4,4)); plt.imshow(metrics['confusion_matrix'],cmap='Blues'); plt.colorbar(); plt.xticks([0,1],['No link','Link']); plt.yticks([0,1],['No link','Link']); plt.xlabel('Predicted'); plt.ylabel('Actual'); plt.title('Held-out confusion matrix');
    for i,row in enumerate(metrics['confusion_matrix']):
        for j,value in enumerate(row): plt.text(j,i,str(value),ha='center',va='center')
    save('confusion_matrix.png')
    graph=nx.DiGraph(); graph.add_nodes_from(range(len(graph_info['node_mapping']))); graph.add_edges_from((x['source_id'],x['destination_id']) for x in graph_info['edges']); pos=nx.spring_layout(graph,seed=42); labels_by_id={value:key for key,value in graph_info['node_mapping'].items()}; plt.figure(figsize=(10,7)); nx.draw_networkx(graph,pos,labels=labels_by_id,node_size=220,font_size=6,arrowsize=8,node_color='#e65100',edge_color='#94a3b8'); plt.title('Project transport network (directed service connections)'); save('transport_network.png')
    plt.figure(figsize=(6,5)); plt.scatter([x['x'] for x in projection],[x['y'] for x in projection],color='#1a3a5c');
    for x in projection: plt.annotate(x['name'],(x['x'],x['y']),fontsize=6)
    plt.title('PCA projection of learned node embeddings'); plt.xlabel('PC1'); plt.ylabel('PC2'); save('node_embedding_pca.png')
    plt.figure(figsize=(7,4)); colors=['#198754' if y else '#dc3545' for y in labels]; plt.scatter(range(len(probabilities)),probabilities,c=colors); plt.axhline(.5,color='black',linestyle='--'); plt.xlabel('Held-out candidate edge'); plt.ylabel('Predicted link probability'); plt.title('Held-out positive (green) vs negative (red) edges'); save('positive_negative_prediction_comparison.png')
    return [str(path.name) for path in sorted(output.glob('*.png'))]
def network_chart_data(graph_information):
    mapping=graph_information['node_mapping']; labels=[None]*len(mapping)
    for name,index in mapping.items(): labels[index]=name
    return {'nodes':[{'id':i,'label':labels[i]} for i in range(len(labels))], 'edges':[{'source':x['source_id'],'target':x['destination_id']} for x in graph_information['edges']]}
