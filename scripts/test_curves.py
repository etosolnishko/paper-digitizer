import json, tempfile, unittest
from pathlib import Path
from PIL import Image, ImageDraw
from controller import start, release

class TestCurves(unittest.TestCase):
    def test_crossing_and_review(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            im=Image.new('RGB',(121,121),'white')
            colors=[[220,0,0],[0,0,200]]
            for i,c in enumerate(colors):
                ImageDraw.Draw(im).line((10,10+100*i,110,110-100*i),fill=tuple(c),width=5)
            im.save(d/'s.png')
            plan=dict(mode='curves',labels=[0,1,2],x=[30,60,90],y=[10,60,110],values=[10,5,0],series=['a','b'],tolerance=.3,groups=[dict(rgb=c,series=[n]) for n,c in zip('ab',colors)])
            (d/'plan').write_text(json.dumps(plan))
            token=start(d/'s.png',d/'plan',d/'run')
            rows=json.loads((d/'run/measurements.json').read_text())['rows']
            self.assertAlmostEqual(rows[0]['value'],8,delta=.2)
            self.assertAlmostEqual(rows[3]['value'],2,delta=.2)
            review=dict(digest=token,reviewer='test',axes='test',legend='test',completeness='test',overlay='test',approve=True)
            (d/'review').write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError,'AI review'):
                release(d/'s.png',d/'run',d/'review')
