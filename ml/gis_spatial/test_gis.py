import unittest
from .coordinate_validator import validate_points
from .spatial_analysis import haversine_km, density, accessibility

class GISTests(unittest.TestCase):
 def test_coordinate_validation(self):
  result=validate_points([{'id':'a','latitude':9.5,'longitude':77.6},{'id':'b','latitude':None,'longitude':None},{'id':'c','latitude':100,'longitude':1}]); self.assertEqual(result['report']['valid_coordinates'],1); self.assertEqual(result['report']['missing_coordinates'],1); self.assertEqual(result['report']['invalid_coordinates'],1)
 def test_spatial_math_synthetic(self):
  self.assertGreater(haversine_km((9,77),(10,77)),100); self.assertEqual(density([{'latitude':9.5,'longitude':77.6}])[0]['point_count'],1)
  result=accessibility([{'id':'stop:a','kind':'bus_stop','latitude':9.5,'longitude':77.6}],2); self.assertEqual(result['status'],'completed')
if __name__=='__main__': unittest.main()
