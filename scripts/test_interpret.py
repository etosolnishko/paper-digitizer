import unittest
from PIL import Image,ImageDraw
from interpret import detect

class Observations(unittest.TestCase):
    def setUp(self):
        self.im=Image.new('RGB',(240,240),'white')
        self.draw=ImageDraw.Draw(self.im)
        self.p=dict(panel=[0,0,240,240],kind='numeric',ticks=[20,120,220],tick_values=[0,10,20],step=1,colors=[[220,20,10]],radius=6,y=[20,120,220],values=[1,.5,0],exclude=[],tolerance=.005,series=['a'],shape='circle')
        self.draw.ellipse((64,64,76,76),fill=(220,20,10))

    def test_between_ticks(self):
        self.assertEqual(detect(self.im,self.p)['detected'],[5])

    def test_inset(self):
        self.draw.line((140,100,140,190,220,190),fill='black',width=2)
        self.draw.ellipse((164,154,176,166),fill=(220,20,10))
        with self.assertRaisesRegex(ValueError,'inset'):
            detect(self.im,self.p)
        self.p['exclude']=[[130,90,230,200]]
        self.assertEqual(detect(self.im,self.p)['detected'],[5])
