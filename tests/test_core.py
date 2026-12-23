import unittest
from pathlib import Path
import tempfile
from clipforge.core import select_clips, stamp, write_srt, Clip

class CoreTests(unittest.TestCase):
    def test_short_input(self):
        clips=select_clips(8,[0]*8,30,5)
        self.assertEqual([(x.start,x.end) for x in clips],[(0,8)])
    def test_detect_activity(self):
        clips=select_clips(60,[.01]*30+[.9]*20+[.01]*10,10,1)
        self.assertGreaterEqual(clips[0].start,28)
        self.assertLessEqual(clips[0].end,50)
    def test_nonoverlap(self):
        clips=select_clips(80,[.3]*80,20,4)
        self.assertEqual(len(clips),4)
        self.assertTrue(all(a.end<=b.start for a,b in zip(clips,clips[1:])))
    def test_subtitles_clamped(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"captions.srt"
            write_srt(p,Clip(10,20,1,"test"),[{"start":9,"end":12,"text":"नमस्ते"},{"start":19,"end":25,"text":"Hello"}])
            self.assertIn("00:00:00,000 --> 00:00:02,000",p.read_text())
            self.assertIn("00:00:09,000 --> 00:00:10,000",p.read_text())
    def test_timestamp(self):
        self.assertEqual(stamp(3661.2),"01:01:01,200")
    def test_invalid(self):
        with self.assertRaises(ValueError): select_clips(0,[],10,1)
if __name__=="__main__": unittest.main()
