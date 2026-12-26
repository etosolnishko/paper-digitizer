import unittest,json,tempfile,hashlib
from matching import match,Path
class Cases(unittest.TestCase):
 def test_match(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d)
   plan=dict(table=dict(figure=2,panel='A',units=['ms'],x_header='time'),labels=[0,1],series=['value'])
   for extra,status in [('', 'direct'),('0,9\n','panel')]:
    f=d/'data.csv';f.write_text('Fig 2A,ms\ntime,value\n0,2\n1,4\n'+extra)
    (d/'manifest.json').write_text(json.dumps(dict(doi='abc',files=[dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest())])))
    self.assertEqual(match(d,plan)['status'],status)
   f.write_text('changed')
   with self.assertRaises(ValueError):match(d,plan)
