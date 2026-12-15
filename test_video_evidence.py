import unittest
from video_evidence import colorbar_row,clock_changes
class TestImage:
 def __init__(self,offset=0,black=False,ui=False,box=(0,0,640,360)):
  self.offset=offset;self.black=black;self.ui=ui;self.box=box
  self.size=(box[2]-box[0],box[3]-box[1])
 def getpixel(self,point):
  x,y=point;x+=self.box[0];y+=self.box[1]
  colors=[(190,190,190),(190,190,0),(0,190,190),(0,190,0),(190,0,190),(190,0,0),(0,0,190)]
  if self.black:return (0,0,0)
  if self.ui and 20<=x<=200 and 270<=y<=290:return (190,0,0)
  if 40+self.offset<=x<=60+self.offset and 306<=y<=330:return (255,255,255)
  return colors[min(6,int(x*7/640))] if y<=240 else (0,0,0)
 def crop(self,box):return TestImage(self.offset,self.black,self.ui,box)
 def getdata(self):return (self.getpixel((x,y)) for y in range(self.size[1]) for x in range(self.size[0]))
class VideoEvidenceTest(unittest.TestCase):
 def test_black_rejected(self):self.assertIsNone(colorbar_row(TestImage(black=True)))
 def test_bars_and_advancing_clock(self):
  images=[TestImage(i) for i in (0,30,60)]
  self.assertTrue(all(colorbar_row(x) is not None for x in images));self.assertTrue(all(n>80 for n in clock_changes(images)))
 def test_static_video_with_ui_animation_rejected(self):self.assertEqual(clock_changes([TestImage(),TestImage(ui=True)]),[0])
 def test_frozen_clock_rejected(self):self.assertEqual(clock_changes([TestImage(),TestImage(),TestImage()]),[0,0])
if __name__=='__main__':unittest.main()
