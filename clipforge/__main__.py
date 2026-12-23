import argparse
from pathlib import Path
import sys
from .core import process

def main():
    p=argparse.ArgumentParser(description="Create vertical Shorts from a local video.")
    p.add_argument("video",type=Path)
    p.add_argument("--output","-o",type=Path,default=Path("output"))
    p.add_argument("--count",type=int,default=5)
    p.add_argument("--length",type=float,default=30)
    p.add_argument("--mode",choices=["blur","crop"],default="blur")
    p.add_argument("--size",type=int,choices=[540,720,1080],default=1080)
    p.add_argument("--ai",action="store_true",help="Use optional local Whisper model for speech-aware ranking and SRT captions.")
    p.add_argument("--model",default="base")
    args=p.parse_args()
    if not 1<=args.count<=50 or not 1<=args.length<=180:
        p.error("count must be 1–50 and length 1–180 seconds")
    try:
        clips=process(args.video,args.output,count=args.count,length=args.length,mode=args.mode,size=args.size,ai=args.ai,model=args.model,progress=print)
        print(f"Exported {len(clips)} clip(s) to {args.output}.")
    except (ValueError, OSError, RuntimeError) as e:
        print(f"Error: {e}",file=sys.stderr);return 1
    return 0
if __name__=="__main__":
    raise SystemExit(main())
