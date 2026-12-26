import unittest,tempfile,json
from controller import start,release,Path,Image,ImageDraw

class Gate(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root=Path(d.name)
        self.src,self.plan,self.run,self.note=[root/k for k in ['data.png','plan','run','review']]
        im=Image.new('RGB',(120,120),'white')
        ImageDraw.Draw(im).line((5,50,115,50),fill='black',width=2)
        im.save(self.src)
        self.plan.write_text(json.dumps(dict(mode='ordered',labels=[1,2,3],x=[10,60,110],y=[10,60,110],values=[5,3,1],series=['A'],tolerance=.1)))
        token=start(self.src,self.plan,self.run)
        self.review=dict(digest=token,approve=True,reviewer='unit test',axes='ticks',legend='A',completeness='3 keys',overlay='line')
    def check_block(self):
        self.note.write_text(json.dumps(self.review))
        with self.assertRaises((ValueError,KeyError)):release(self.src,self.run,self.note)
        self.assertFalse((self.run/'coordinates.csv').exists())
        self.assertIn('blocked',(self.run/'events.jsonl').read_text())
    def test_unsigned(self):
        self.review.pop('reviewer');self.check_block()
    def test_digest(self):
        self.review['digest']='other';self.check_block()
    def test_reject(self):
        self.review['approve']=False;self.check_block()
    def test_source(self):
        Image.new('RGB',(120,120),'white').save(self.src);self.check_block()
    def test_overlay(self):
        Image.new('RGB',(120,120),'white').save(self.run/'overlay.png');self.check_block()
    def test_hold_all(self):
        self.review['hold']=[[x,'A'] for x in (1,2,3)];self.check_block()
    def test_release(self):
        self.review['hold']=[[2,'A']]
        self.note.write_text(json.dumps(self.review))
        release(self.src,self.run,self.note)
        self.assertIn('2,\n',(self.run/'coordinates.csv').read_text())
        with self.assertRaises(FileExistsError):release(self.src,self.run,self.note)
    def test_no_trace(self):
        (self.run/'events.jsonl').unlink()
        self.note.write_text(json.dumps(self.review))
        with self.assertRaises(FileNotFoundError):release(self.src,self.run,self.note)
        self.assertFalse((self.run/'coordinates.csv').exists())
    def test_conflict(self):
        from unittest.mock import patch
        import measure
        orig=measure.estimate
        def mismatch(data,x,degree,radius,skip=0):
            pos,err=orig(data,x,degree,radius,skip)
            return pos+(4 if radius in (3,9) else 0),err
        with patch('measure.estimate',mismatch):
            result=measure.measure(Image.open(self.src),json.loads(self.plan.read_bytes()))
        self.assertTrue(all(r['status']=='conflict' and r['value'] is None for r in result['rows']))
    def test_batch(self):
        from package import package
        import shutil
        self.note.write_text(json.dumps(self.review))
        release(self.src,self.run,self.note)
        root=self.run.parent
        (root/'jobs.json').write_text(json.dumps([dict(input='data.png',output='A.csv')]))
        d=root/'runs'/'A'
        shutil.copytree(self.run,d)
        package(root,root/'ok.zip')
        (d/'coordinates.csv').write_text('X,A\n1,999')
        with self.assertRaises(ValueError):package(root,root/'bad.zip')
    def test_bar(self):
        from measure import marks
        im=Image.new('RGB',(120,120),'white')
        draw=ImageDraw.Draw(im)
        for x in [10,60,110]:draw.rectangle((x-6,50,x+6,110),fill='black')
        plan=json.loads(self.plan.read_bytes())
        plan.update(half_width=5,groups=[dict(type='bar',rgb=[0,0,0],series=['A'])])
        self.assertEqual(sum(r['status']=='verified' for r in marks(im,plan)['rows']),3)
    def test_numeric(self):
        from cells import numeric
        self.assertEqual(numeric('−.50'),numeric('-0.5'))
        self.assertEqual(numeric('0'),0)
        for t in ['','1,000','2.3.4','1O','blank']:
            self.assertIsNone(numeric(t))
    def test_retry(self):
        from bars import bars
        im=Image.new('RGB',(120,120),'white')
        ImageDraw.Draw(im).rectangle((49,50,71,109),fill='blue')
        plan=dict(x=[60],labels=['a'],baseline=110,limit=10,y=[10,60,110],values=[10,5,0],groups=[dict(series=['A'],width=40,rgb=[0,0,255])],tolerance=.2)
        row=bars(im,plan)['rows'][0]
        self.assertEqual(row['retry'],'inner_flanks')
        self.assertAlmostEqual(row['value'],6)
        self.assertIsNone(bars(Image.new('RGB',im.size,'white'),plan)['rows'][0]['value'])
