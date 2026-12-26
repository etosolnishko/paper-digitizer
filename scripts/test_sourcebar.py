import unittest,tempfile,json
from pathlib import Path
from PIL import Image,ImageDraw
from controller import start,release
from sources import identify,find
from unittest.mock import patch
class Cases(unittest.TestCase):
 def test_doi(self):
    self.assertEqual(identify('https://doi.org/10.5555/abc.'),'10.5555/abc')
 def test_mismatch(self):
    with tempfile.TemporaryDirectory() as d, patch('sources.read',return_value=b'<article/>'):
        with self.assertRaisesRegex(ValueError,'DOI mismatch'):find('10.7554/eLife.12345',Path(d)/'src')
 def test_down(self):
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        im=Image.new('RGB',(100,200),'white')
        ImageDraw.Draw(im).rectangle((30,20,70,99),fill='red')
        im.save(d/'im.png')
        p=dict(mode='bars',series=['Y'],groups=[dict(width=40,rgb=[255,0,0],series=['Y'])],baseline=20,limit=180,x=[50],labels=[1],y=[20,100,180],values=[0,-1,-2],tolerance=.03)
        for i in [1,2]:
            dest=d/str(i)
            (d/'plan').write_text(json.dumps(p))
            start(d/'im.png',d/'plan',dest)
            if i==1:
                release(d/'im.png',dest,Path('auto'))
                self.assertTrue((dest/'coordinates.csv').exists())
            else:
                with self.assertRaises(ValueError):release(d/'im.png',dest,Path('auto'))
            p['tolerance']=.01
