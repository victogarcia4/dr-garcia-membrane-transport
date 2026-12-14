"""Build the timed English master and study audio. KOKORO_DIR contains Kokoro v1 weights."""

from pathlib import Path
import os
import json
import numpy as np
import soundfile as sf
import subprocess
import imageio_ffmpeg
import hashlib
from kokoro_onnx import Kokoro

os.chdir(Path(__file__).resolve().parent)
Path("cache").mkdir(exist_ok=True)
model = Path(os.environ["KOKORO_DIR"])
k = Kokoro(str(model / "kokoro-v1.0.onnx"), str(model / "voices-v1.0.bin"))
voice = "af_heart"
assert voice in k.get_voices()
scenes = [
    [
        "Membrane transport",
        "Selective permeability",
        [
            "Oxygen and glucose are both outside a cell. Why can oxygen slip through the membrane while glucose needs help?",
            "Look between the two rows of phospholipid heads. The oily interior of this double layer makes the membrane selective.",
            "Follow each substance. What moves it, and does the cell spend energy?",
        ],
    ],
    [
        "Simple diffusion",
        "Passive transport",
        [
            "The paired red spheres represent oxygen molecules. There are more of them outside the cell than inside.",
            "Each molecule moves randomly. Oxygen can dissolve in the lipid layer and cross in either direction.",
            "More oxygen crosses from the crowded side to the less crowded side. That net movement is diffusion.",
            "At equilibrium, molecules still cross both ways. The rates balance, so there is no net movement.",
        ],
    ],
    [
        "Facilitated diffusion",
        "Passive transport",
        [
            "Glucose is polar. It does not readily cross the oily center of the membrane.",
            "Watch a glucose molecule bind to a carrier. The carrier changes shape and releases glucose on the other side.",
            "In this example, glucose moves down its concentration gradient. The carrier does not need ATP for this step.",
            "A channel provides another route. When open, it lets selected ions move down their electrochemical gradients.",
        ],
    ],
    [
        "Osmosis and tonicity",
        "Passive transport",
        [
            "Osmosis is the net movement of water across a selectively permeable membrane. At equal pressure, water moves toward the side with more solute that cannot cross.",
            "Compare three red blood cells. In the isotonic solution on the left, water enters and leaves at equal rates. The cell keeps its shape.",
            "In the middle, the outside solution is hypertonic. More water leaves than enters. The cell shrinks.",
            "On the right, the solution is hypotonic. Water enters faster than it leaves. The cell swells and may burst.",
        ],
    ],
    [
        "Filtration",
        "Passive transport",
        [
            "Now look at a filter in the kidney. What pushes water through this barrier?",
            "Blood pressure favors movement of fluid out of the tiny blood vessels. Opposing pressures reduce that flow.",
            "When the net pressure favors filtration, water and small solutes pass through together.",
            "Blood cells and most large proteins stay in the bloodstream. Pressure drives this movement, even without a concentration difference.",
        ],
    ],
    [
        "The sodium–potassium pump",
        "Active transport",
        [
            "Moving ions against their electrochemical gradients takes energy. Watch one cycle of the sodium potassium pump.",
            "Three sodium ions bind on the inside. Energy from ATP changes the shape of the pump.",
            "The pump opens outward and releases sodium. Two potassium ions then bind from outside.",
            "The pump returns to its inward facing shape and releases potassium. Count three sodium ions out and two potassium ions in for each ATP used.",
        ],
    ],
    [
        "Vesicles in and out",
        "Energy-dependent transport",
        [
            "On the left, the membrane wraps around material and pinches off inside the cell. This is endocytosis.",
            "Pinocytosis takes in fluid. Phagocytosis takes in large particles. In receptor mediated endocytosis, specific cargo binds to receptors.",
            "Now look to the right. A vesicle inside the cell fuses with the plasma membrane and releases its contents outside.",
            "This is exocytosis. Nerve cells use it to release chemical messengers.",
        ],
    ],
    [
        "Across the cell",
        "Transcytosis",
        [
            "What if a package must travel all the way across a cell?",
            "Endocytosis brings the cargo into a vesicle at one surface. The vesicle travels through the cytoplasm.",
            "At the opposite surface, exocytosis releases the cargo. Together these events form a route called transcytosis.",
            "To identify a transport process, ask what moves, which route it takes, and what drives the movement.",
        ],
    ],
]
experiments = [
    "Equal rates of crossing do not mean the molecules have stopped. Each oxygen molecule still moves randomly, but the number on each side stays roughly constant.",
    "A red blood cell in a hypertonic solution loses water overall. The solutes outside that cannot enter the cell draw water outward, so the cell shrinks.",
    "Without ATP, the sodium potassium pump stops cycling. Ions can still move through open channels. Over time, the gradients across the membrane weaken.",
]


def speak(s):
    s = s.replace("ATP", "A T P")
    file = Path("cache/" + hashlib.sha256((voice + s).encode()).hexdigest()[:14] + ".wav")
    if not file.exists():
        x, sr = k.create(s, voice=voice, lang="en-us", speed=1.02)
        assert sr == 24000
        x = x / max(0.01, np.max(abs(x))) * 0.83
        sf.write(file, x, sr)
    return sf.read(file, dtype="float32")[0]


def stamp(t):
    ms = round(t * 1000)
    return f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


parts = []
cues = []
chapters = []
n = 0


def add(x):
    global n
    parts.append(x)
    n += len(x)


def delay(t):
    add(np.zeros(int(24000 * t), np.float32))


for i, (title, loc, lines) in enumerate(scenes):
    chapter = dict(title=title, loc=loc, start=n / 24000, lines=[])
    delay(0.65 if i else 1)
    for s in lines:
        start = n / 24000
        x = speak(s)
        add(x)
        end = n / 24000
        print(round(start, 2), round(end - start, 1), s, flush=True)
        chapter["lines"].append([start, end, s])
        import textwrap

        chunks = textwrap.wrap(s, 39, break_long_words=False)
        if len(chunks) > 2:
            j = min(range(1, len(s)), key=lambda j: abs(j - len(s) / 2) if s[j] == " " else 999)
            chunks = [s[:j], s[j + 1 :]]
        else:
            chunks = [s]
        t = start
        for ix, a in enumerate(chunks):
            stop = end + 0.14 if ix == len(chunks) - 1 else start + (end - start) * len(a) / len(s)
            if len(a) > 41:
                mid = min([j for j, c in enumerate(a) if c == " "], key=lambda j: abs(j - len(a) / 2))
                a = a[:mid] + "\n" + a[mid + 1 :]
            cues.append(f"{stamp(t)} --> {stamp(stop)}\n" + a)
            t = stop
        delay(0.38)
    delay(0.52)
    chapter["end"] = n / 24000
    chapters.append(chapter)
delay(4)
sf.write("cache/voice.wav", np.concatenate(parts), 24000)
Path("cache/scenes.json").write_text(json.dumps(chapters, indent=2))
Path("../app/data.js").write_text(
    "const chapters=" + json.dumps(chapters) + ";\nconst cases=" + json.dumps(experiments) + ";\n"
)
Path("../app/media/English.vtt").write_text("WEBVTT\n\n" + "\n\n".join(cues) + "\n", encoding="utf8")
for i, s in enumerate(experiments):
    x = np.concatenate([np.r_[speak(a + "."), np.zeros(9000)] for a in s[:-1].split(". ")])
    sf.write(f"cache/case{i}.wav", x, 24000)
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-i",
            f"cache/case{i}.wav",
            f"../app/media/case{i}.mp3",
        ],
        check=True,
    )
