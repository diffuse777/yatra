"""Dependency-light validation for graph construction and leakage-safe dataset rules."""
import unittest
from .feature_engineering import node_features, fit_standardizer, transform
from .graph_dataset import split_edges, graph_tensor_inputs
from .graph_metrics import graph_statistics, link_metrics

def edges():
    return [{'source_id':0,'destination_id':1,'service_count':1,'scheduled_minutes_mean':10}, {'source_id':1,'destination_id':2,'service_count':2,'scheduled_minutes_mean':15}, {'source_id':2,'destination_id':3,'service_count':1,'scheduled_minutes_mean':20}, {'source_id':3,'destination_id':0,'service_count':1,'scheduled_minutes_mean':12}, {'source_id':0,'destination_id':2,'service_count':1,'scheduled_minutes_mean':30}, {'source_id':1,'destination_id':3,'service_count':1,'scheduled_minutes_mean':22}]

class GNNGraphTests(unittest.TestCase):
    def test_split_excludes_held_out_from_adjacency(self):
        parts=split_edges(edges(),4,42); tensors=graph_tensor_inputs(parts,4,42)
        train=set(tensors['adjacency_edges']); held={(x['source_id'],x['destination_id']) for x in parts['validation']+parts['test']}
        self.assertTrue(train.isdisjoint(held)); self.assertEqual(len(tensors['test']['pairs']),len(parts['test'])*2)
    def test_features_scaling_and_metrics(self):
        rows=node_features(4,edges()); scaler=fit_standardizer(rows,[0,1,2]); self.assertEqual(len(transform(rows,scaler)),4)
        metrics=link_metrics([1,0,1,0],[.9,.2,.7,.4]); self.assertEqual(metrics['roc_auc'],1.0)
    def test_graph_statistics(self):
        stats=graph_statistics(['A','B','C','D'],edges()); self.assertEqual(stats['total_nodes'],4); self.assertEqual(stats['total_unique_directed_edges'],6)

if __name__ == '__main__': unittest.main()
