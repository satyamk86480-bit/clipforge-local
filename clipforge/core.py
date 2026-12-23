"""Local highlight selection and vertical video export."""
from __future__ import annotations
from array import array
from dataclasses import asdict, dataclass
from pathlib import Path
import json
import math
import shutil
import subprocess
import sys
import tempfile

@dataclass(frozen=True)
class Clip:
    start: float
    end: float
    score: float
    reason: str

def tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"{name} is missing. Install FFmpeg and add it to PATH.")
    return found

def probe(path: Path) -> dict:
    p = subprocess.run([tool("ffprobe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"Could not read input video: {p.stderr.strip()[-1500:]}")
    obj = json.loads(p.stdout)
    if not any(s.get("codec_type") == "video" for s in obj["streams"]):
        raise ValueError("Input has no video stream.")
    duration = float(obj["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Could not determine positive video duration.")
    return {"duration": duration, "has_audio": any(s.get("codec_type") == "audio" for s in obj["streams"])}

def energy_profile(path: Path, duration: float, has_audio: bool) -> list[float]:
    """Return one-second audio RMS, normalized to 0–1. Never holds the full audio in RAM."""
    n = max(1, math.ceil(duration))
    if not has_audio:
        return [0.0] * n
    cmd = [tool("ffmpeg"), "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    values=[]
    with tempfile.TemporaryFile() as errors:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors)
        assert p.stdout is not None
        try:
            while True:
                buf = p.stdout.read(16000)
                if not buf:
                    break
                samples = array("h")
                samples.frombytes(buf[:len(buf)//2*2])
                if sys.byteorder != "little": samples.byteswap()
                values.append(math.sqrt(sum(x*x for x in samples) / max(1,len(samples))) / 32768)
        finally:
            p.stdout.close()
            rc=p.wait()
        if rc:
            errors.seek(0)
            raise RuntimeError(errors.read().decode(errors="replace")[-1500:])
    values = (values + [0.0]*n)[:n]
    ceiling = sorted(values)[int(.95 * (len(values)-1))]
    return [min(1.0,v/max(ceiling,.005)) for v in values]

def transcribe(path: Path, model: str = "base") -> list[dict]:
    """Optional local speech model. First run downloads selected model weights."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Install faster-whisper to enable AI transcription: pip install faster-whisper") from exc
    engine = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _ = engine.transcribe(str(path), vad_filter=True)
    return [{"start": float(x.start), "end": float(x.end), "text": x.text.strip()} for x in segments if x.text.strip()]

def select_clips(duration: float, energy: list[float], length: float=30, count: int=5,
                 transcript: list[dict] | None=None) -> list[Clip]:
    if not math.isfinite(duration) or not math.isfinite(length) or duration <= 0 or length <= 0 or count < 1:
        raise ValueError("Duration, clip length and count must be positive.")
    length = min(duration, length)
    max_start = duration-length
    step = max(1, int(length/5))
    starts = sorted(set([float(x) for x in range(0, int(max_start)+1, step)] + [max_start]))
    ranked=[]
    for start in starts:
        end=start+length
        samples=energy[int(start):max(int(start)+1, math.ceil(end))]
        mean=sum(samples)/max(1,len(samples))
        variation=(max(samples)-min(samples)) if samples else 0
        speech=sum(max(0.0,min(end,s["end"])-max(start,s["start"])) for s in (transcript or []))
        coverage=min(1., speech/length)
        score=.65*mean+.15*variation+.2*coverage if transcript else .78*mean+.22*variation
        reason=("Audio activity + AI speech coverage" if transcript else "Audio activity") if score > 0 else "Evenly spaced fallback"
        ranked.append(Clip(start,end,round(score,4),reason))
    # Greedy non-overlapping selection; chronological output for easy editing.
    selected=[]
    for c in sorted(ranked,key=lambda x:(-x.score,x.start)):
        if all(min(c.end,d.end)-max(c.start,d.start) <= .001 for d in selected):
            selected.append(c)
        if len(selected)==count:
            break
    if len(selected)<count:
        # Fill any possible gaps (greedy scores may have left fragmented space).
        for c in ranked:
            if c in selected: continue
            if all(min(c.end,d.end)-max(c.start,d.start) <= length*.1 for d in selected):
                selected.append(c)
            if len(selected)==count: break
    return sorted(selected,key=lambda x:x.start)

def stamp(s: float) -> str:
    ms=max(0,round(s*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"

def write_srt(path: Path, clip: Clip, transcript: list[dict]) -> None:
    blocks=[]
    for s in transcript:
        begin=max(clip.start,s["start"]); end=min(clip.end,s["end"])
        if end-begin < .1: continue
        blocks.append(f"{len(blocks)+1}\n{stamp(begin-clip.start)} --> {stamp(end-clip.start)}\n{s['text']}")
    path.write_text("\n\n".join(blocks)+"\n", encoding="utf-8")

def render(path: Path, clip: Clip, dest: Path, mode: str="blur", size: int=1080) -> None:
    if size not in (540,720,1080):
        raise ValueError("size must be 540, 720 or 1080")
    w,h=size,size*16//9
    if mode=="crop":
        vf=f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p"
        filters=["-vf",vf]
    elif mode=="blur":
        graph=(f"[0:v:0]split[bg][fg];[bg]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=25:2[back];"
               f"[fg]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2[front];"
               "[back][front]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[out]")
        filters=["-filter_complex",graph,"-map","[out]","-map","0:a:0?"]
    else: raise ValueError("mode must be blur or crop")
    cmd=[tool("ffmpeg"),"-hide_banner","-loglevel","error","-y","-ss",f"{clip.start:.6f}","-i",str(path),
         "-t",f"{clip.end-clip.start:.6f}","-filter_threads","2","-filter_complex_threads","2",*filters,
         "-c:v","libx264","-preset","veryfast","-crf","21","-c:a","aac","-b:a","128k","-movflags","+faststart","-threads","4",str(dest)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode:
        raise RuntimeError(f"FFmpeg export failed: {r.stderr[-1800:]}")

def process(source: Path, output: Path, *, count: int=5, length: float=30,
            mode: str="blur", size: int=1080, ai: bool=False, model: str="base", progress=None) -> list[dict]:
    source=source.resolve(); output=output.resolve()
    if not source.is_file(): raise FileNotFoundError(source)
    info=probe(source)
    if progress: progress("Analyzing video and audio…")
    energy=energy_profile(source,**info)
    transcript=transcribe(source,model) if ai and info["has_audio"] else []
    clips=select_clips(info["duration"],energy,length,count,transcript)
    output.mkdir(parents=True,exist_ok=True)
    results=[]
    for i,c in enumerate(clips,1):
        if progress: progress(f"Rendering {i}/{len(clips)}…")
        name=f"short_{i:02d}"
        dest=output/f"{name}.mp4"
        render(source,c,dest,mode,size)
        item={**asdict(c),"file":dest.name}
        if transcript:
            sub=output/f"{name}.srt"; write_srt(sub,c,transcript); item["subtitles"]=sub.name
        results.append(item)
    (output/"manifest.json").write_text(json.dumps({"source":source.name,"mode":mode,"size":size,"ai_transcription":bool(transcript),"clips":results},indent=2),encoding="utf-8")
    return results
