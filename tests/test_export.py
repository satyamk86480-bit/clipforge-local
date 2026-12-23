import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from clipforge.core import process

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class ExportTests(unittest.TestCase):
    def test_real_video(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder); source=p/"test.mp4"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i","testsrc2=size=320x180:rate=24:duration=3","-c:v","libx264","-pix_fmt","yuv420p",str(source)],check=True)
            for mode in ("blur","crop"):
                out=p/mode
                result=process(source,out,count=1,length=2,size=540,mode=mode)
                self.assertEqual(len(result),1)
                data=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,r_frame_rate,codec_name","-of","json",str(out/result[0]["file"])],text=True))["streams"][0]
                self.assertEqual((data["width"],data["height"],data["r_frame_rate"],data["codec_name"]),(540,960,"30/1","h264"))
if __name__=="__main__": unittest.main()
