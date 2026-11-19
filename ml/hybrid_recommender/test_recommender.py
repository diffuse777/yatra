import unittest
from .hybrid_fusion import fuse
from .content_based import content_score
from .context_engine import eligible
class RecommenderTests(unittest.TestCase):
 def test_fusion_renormalizes_active_components(self):
  score,weights=fuse({'content':.5,'context':1},{'content':.4,'context':.6,'collaborative':0},['content','context']);self.assertEqual(score,.8);self.assertEqual(sum(weights.values()),1)
 def test_context_filtering_and_content(self):
  item={'origin':'A','destination':'B','bus_type':'AC','status':'available','fare':100};self.assertTrue(eligible(item,{'origin':'A','destination':'B','maximum_budget':120}));self.assertFalse(eligible(item,{'origin':'A','destination':'C'}));self.assertGreater(content_score(item,{'origin':'A','destination':'B'}),.9)
if __name__=='__main__':unittest.main()
