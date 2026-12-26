import unittest
from aggregate import compute
class Extra(unittest.TestCase):
 def test_aggregation(self):
    p=dict(series=['Y'],labels=[1],calculation=dict(subject='id',stat='mean',evidence='example',x='x',value='v'))
    rows=[['id','x','v'],['a',1,1],['a',1,3],['b',1,8]]
    with self.assertRaises(ValueError):compute(rows,p)
    p['calculation']['within']='mean'
    self.assertEqual(compute(rows,p)['rows'],[[1,5]])
