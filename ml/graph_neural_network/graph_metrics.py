"""Graph and held-out link-prediction metrics calculated from actual outputs."""
from __future__ import annotations
import math

def graph_statistics(nodes, edges):
    n = len(nodes); degree = [0] * n; neighbours = [set() for _ in range(n)]
    for e in edges:
        a, b = e['source_id'], e['destination_id']; degree[a] += 1; degree[b] += 1; neighbours[a].add(b); neighbours[b].add(a)
    visited, components = set(), 0
    for start in range(n):
        if start not in visited:
            components += 1; stack=[start]; visited.add(start)
            while stack:
                current=stack.pop()
                for target in neighbours[current]:
                    if target not in visited: visited.add(target); stack.append(target)
    triangles=triples=0
    for i, ns in enumerate(neighbours):
        k=len(ns); triples += k*(k-1)/2
        for a in ns:
            for b in ns:
                if a < b and b in neighbours[a]: triangles += 1
    return {'total_nodes': n, 'total_unique_directed_edges': len(edges), 'connected_components_undirected': components,
            'average_node_degree': round(sum(degree)/n, 4) if n else 0, 'maximum_node_degree': max(degree, default=0),
            'minimum_node_degree': min(degree, default=0), 'density_directed': round(len(edges)/(n*(n-1)), 6) if n > 1 else 0,
            'isolated_nodes': [nodes[i] for i,x in enumerate(degree) if x == 0],
            'average_clustering_coefficient_undirected': round((triangles*3/triples) if triples else 0, 6),
            'node_degree': [{'node_id':i,'name':nodes[i],'degree':degree[i]} for i in range(n)]}

def _rank_auc(labels, scores):
    pos=[s for y,s in zip(labels,scores) if y==1]; neg=[s for y,s in zip(labels,scores) if y==0]
    if not pos or not neg: return None
    wins=sum(1 if p>n else .5 if p==n else 0 for p in pos for n in neg)
    return wins/(len(pos)*len(neg))

def average_precision(labels, scores):
    positives=sum(labels)
    if not positives: return None
    ranked=sorted(zip(scores,labels), reverse=True); hits=0; total=0
    for rank,(_,label) in enumerate(ranked,1):
        if label: hits+=1; total += hits/rank
    return total/positives

def link_metrics(labels, probabilities):
    predicted=[1 if x >= .5 else 0 for x in probabilities]; tp=sum(y==1 and p==1 for y,p in zip(labels,predicted)); tn=sum(y==0 and p==0 for y,p in zip(labels,predicted)); fp=sum(y==0 and p==1 for y,p in zip(labels,predicted)); fn=sum(y==1 and p==0 for y,p in zip(labels,predicted))
    precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
    return {'roc_auc': round(_rank_auc(labels, probabilities),6), 'average_precision': round(average_precision(labels, probabilities),6), 'accuracy': round(sum(y==p for y,p in zip(labels,predicted))/len(labels),6), 'precision':round(precision,6), 'recall':round(recall,6), 'f1':round(2*precision*recall/(precision+recall),6) if precision+recall else 0, 'confusion_matrix': [[tn, fp], [fn, tp]], 'threshold': .5}
