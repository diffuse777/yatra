"""Deterministic scientific checks for the route NSGA-II primitives."""
import unittest
from .network_builder import TransportGraph
from .objective_functions import evaluate_route
from .nsga2_optimizer import NSGA2Optimizer
from .pareto_analysis import dominates, fast_non_dominated_sort, crowding_distance
from .route_validation import route_is_valid
from .compromise_selector import select_compromise

def graph():
    g = TransportGraph()
    for a, b, t, d, c, crowd in [('A','B',10,8,20,60),('B','D',10,8,20,60),('A','C',16,12,10,20),('C','D',16,12,10,20)]:
        g.add_edge(a,b,time_minutes=t,distance_km=d,cost=c,congestion=crowd,service_number='test',operator='test',provenance={x:'SYNTHETIC DEMO DATA' for x in ('time','distance','cost','congestion')})
    return g

class NSGA2Tests(unittest.TestCase):
    def test_objectives_and_validity(self):
        g = graph(); self.assertTrue(route_is_valid(g, ['A','B','D'], 'A', 'D', 4)); self.assertFalse(route_is_valid(g, ['A','B','A','D'], 'A', 'D', 4))
        self.assertEqual(evaluate_route(g, ['A','B','D'])['cost_inr'], 40)
    def test_dominance_sort_and_crowding(self):
        a,b,c = ({'objectives':(1,1,1,1)}, {'objectives':(2,2,2,2)}, {'objectives':(1,3,1,1)})
        self.assertTrue(dominates(a,b)); fronts=fast_non_dominated_sort([a,b,c]); self.assertIn(a, fronts[0]); self.assertNotIn(b, fronts[0]); crowding_distance(fronts[0]); self.assertIn('crowding_distance', a)
    def test_reproducible_valid_pareto_and_compromise(self):
        one = NSGA2Optimizer(graph(), 'A', 'D', {'population_size':12,'generations':4,'random_seed':7}).run()
        two = NSGA2Optimizer(graph(), 'A', 'D', {'population_size':12,'generations':4,'random_seed':7}).run()
        self.assertEqual([x['route'] for x in one['pareto']], [x['route'] for x in two['pareto']])
        self.assertTrue(all(route_is_valid(graph(), x['route'], 'A', 'D', 8) for x in one['pareto']))
        best, _ = select_compromise(one['pareto']); self.assertIn(best, one['pareto'])

if __name__ == '__main__': unittest.main()
