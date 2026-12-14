from pathlib import Path
import os
import subprocess
import imageio_ffmpeg
import json
import shutil

os.chdir(Path(__file__).resolve().parent)
exe = imageio_ffmpeg.get_ffmpeg_exe()


def ff(*args):
    subprocess.run([exe, "-loglevel", "error", "-y", *args], check=True)


sc = json.loads(Path("cache/scenes.json").read_text())
chap = ";FFMETADATA1\ntitle=Membrane Transport\nartist=Dr. Victor Garcia Martinez, MSN-FNP, RN\n"
for c in sc + [dict(start=sc[-1]["end"], end=sc[-1]["end"] + 4, title="Credits")]:
    chap += f"""[CHAPTER]
TIMEBASE=1/1000
START={round(c["start"] * 1000)}
END={round(c["end"] * 1000)}
title={c["title"]}
"""
Path("cache/chapters.txt").write_text(chap, encoding="utf8")
Path("../Video").mkdir(exist_ok=True)
dst = "../Video/Membrane Transport.mp4"
vtt = "../app/media/English.vtt"
shutil.copy(vtt, "../Video/Membrane Transport.en.vtt")
ff(
    "-i",
    "cache/clean.mp4",
    "-i",
    "cache/voice.wav",
    "-i",
    vtt,
    "-f",
    "ffmetadata",
    "-i",
    "cache/chapters.txt",
    "-map",
    "0:v",
    "-map",
    "1:a",
    "-map",
    "2:s",
    "-map_chapters",
    "3",
    "-map_metadata",
    "3",
    "-c:v",
    "copy",
    "-af",
    "loudnorm=I=-17:LRA=9:TP=-1.8",
    "-ar",
    "48000",
    "-c:a",
    "aac",
    "-b:a",
    "128k",
    "-metadata:s:a:0",
    "language=eng",
    "-c:s",
    "mov_text",
    "-metadata:s:s:0",
    "language=eng",
    "-disposition:s:0",
    "0",
    "-movflags",
    "+faststart",
    dst,
)
print("Master ready", Path(dst).stat().st_size, flush=True)
for chapter, name, fraction in zip(
    sc,
    ["cover", "oxygen", "carrier", "tonicity", "filter", "pump", "vesicles", "across"],
    [0.37, 0.55, 0.38, 0.95, 0.6, 0.46, 0.48, 0.402],
):
    t = chapter["start"] + fraction * (chapter["end"] - chapter["start"])
    ff(
        "-ss",
        str(t),
        "-i",
        dst,
        "-vframes",
        "1",
        "-vf",
        "scale=1280:720",
        "-q:v",
        "2",
        "../app/media/" + name + ".jpg",
    )
ff(
    "-i",
    dst,
    "-map",
    "0:v:0",
    "-map",
    "0:a:0",
    "-map_chapters",
    "-1",
    "-vf",
    "scale=1280:720:flags=lanczos",
    "-c:v",
    "libx264",
    "-crf",
    "20",
    "-maxrate",
    "2200k",
    "-bufsize",
    "3800k",
    "-g",
    "48",
    "-preset",
    "veryfast",
    "-threads",
    "6",
    "-c:a",
    "copy",
    "-movflags",
    "+faststart",
    "../app/media/membrane-transport.mp4",
)
print("Web ready", Path("../app/media/membrane-transport.mp4").stat().st_size, flush=True)
