"""Video Editor agent: stock B-roll (Pexels) + voiceover + burned-in captions via FFmpeg."""
import os, random, subprocess
from pathlib import Path
import requests

W, H = 1080, 1920


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out.strip())


def pexels_clip(keywords, dest, min_len=4):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key},
                     params={"query": keywords, "orientation": "portrait", "per_page": 8}, timeout=30)
    if r.status_code != 200:
        return None
    vids = [v for v in r.json().get("videos", []) if v["duration"] >= min_len]
    if not vids:
        return None
    v = random.choice(vids[:5])
    files = sorted((f for f in v["video_files"] if f.get("width") and f["width"] <= 1080),
                   key=lambda f: -f["width"]) or v["video_files"]
    data = requests.get(files[0]["link"], timeout=120)
    Path(dest).write_bytes(data.content)
    return dest


def _ass_time(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def make_ass(scenes, durs, path, words_per_chunk=3, font="Nirmala UI"):
    """Captions: chunks of N words timed proportionally to characters inside each scene."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Italic,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: Default,{font},86,&H00FFFFFF,&H00000000,&H80000000,1,0,1,6,2,2,60,60,480

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    lines, t0 = [], 0.0
    for sc, d in zip(scenes, durs):
        words = sc["text"].split()
        chunks = [" ".join(words[i:i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)]
        total = sum(len(c) for c in chunks) or 1
        t = t0
        for c in chunks:
            dd = d * len(c) / total
            lines.append(f"Dialogue: 0,{_ass_time(t)},{_ass_time(t + dd)},Default,,0,0,0,,{c.upper()}")
            t += dd
        t0 += d
    Path(path).write_text(head + "\n".join(lines), encoding="utf-8")


def build(scenes, audio_path, out_path, workdir, font="Nirmala UI"):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    total = duration(audio_path) + 0.4
    chars = sum(len(s["text"]) for s in scenes)
    durs = [total * len(s["text"]) / chars for s in scenes]
    segs = []
    for i, (sc, d) in enumerate(zip(scenes, durs)):
        raw, seg = workdir / f"raw{i}.mp4", workdir / f"seg{i}.mp4"
        got = pexels_clip(sc["keywords"], raw)
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"zoompan=z='min(zoom+0.0006,1.15)':d=1:s={W}x{H}:fps=30,format=yuv420p") if not got else \
             f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,format=yuv420p"
        if got:
            run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(raw), "-t", f"{d:.2f}", "-vf", vf,
                 "-an", "-c:v", "libx264", "-preset", "veryfast", str(seg)])
        else:   # fallback: animated gradient background (no API key / no result)
            hue = (i * 47) % 360
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x1a1a2e:s={W}x{H}:r=30:d={d:.2f}",
                 "-vf", f"hue=h={hue}:s=2,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", str(seg)])
        segs.append(seg)
    lst = workdir / "list.txt"
    lst.write_text("".join(f"file '{s.resolve()}'\n" for s in segs))
    ass = workdir / "subs.ass"
    make_ass(scenes, durs, ass, font=font)
    # run inside workdir so the subtitles filter gets a plain relative path
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst.name,
         "-i", str(Path(audio_path).resolve()), "-vf", f"subtitles={ass.name}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "160k",
         "-shortest", "-movflags", "+faststart", str(Path(out_path).resolve())],
        check=True, cwd=workdir, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_path
