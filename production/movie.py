import os
import sys
import json
import time
import subprocess
import imageio_ffmpeg
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageOps
from models import *

os.chdir(Path(__file__).resolve().parent)
sc = json.loads(Path("cache/scenes.json").read_text())
preview = "render" not in sys.argv
W = 960 if preview and "bench" not in sys.argv else 1920
H = W * 9 // 16
fps = 24
gl.init(W, H)

env = environment()


def step(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def drawgroup(group, *args):
    for o in group:
        o.draw(*args)


def atom(p, r, c, g=0):
    if r > 0.001:
        atoms.append([*p, r, *c, g])


def link(a, b, r, c, g=0):
    p = np.array(a)
    q = np.array(b)
    gl.show(cloud(np.linspace(p, q, max(3, int(np.linalg.norm(p - q) * 1.6 / r) + 1)), r, c, g))


violet = color("b188ed")
orange = color("ff9138")
water = color("57cdff")
lipid = color("2a8a9d")


def bilayer(t, start=-8, end=8, gaps=()):
    x, z = np.meshgrid(np.arange(start, end, 0.315), np.arange(0, -2, -0.34))
    ok = np.ones_like(x, dtype=bool)
    for gap in gaps:
        ok &= abs(x - gap) > 1.04
    x = x[ok]
    z = z[ok]
    y = 0.065 * np.sin(t * 0.65 + x * 0.97 + z * 0.47)
    for sign in (-1, 1):
        gl.show(cloud(np.c_[x, y + 0.62 * sign, z], 0.155, mint, 0.07))
        for dir in (-1, 1):
            for j in range(6):
                gl.show(
                    cloud(
                        np.c_[
                            x + dir * 0.077 + 0.03 * np.sin(j * 0.81 + x * 3 + t),
                            y + sign * (0.47 - 0.077 * j),
                            z,
                        ],
                        0.063,
                        lipid,
                    )
                )


def oxygen(x, y, t):
    for d in (-1, 1):
        atom((x + 0.11 * d * cos(t), y + 0.11 * d * sin(t), 0.85), 0.136, red, 0.24)


def carrier(t, x, gate, c):
    # Gate changes which side of the membrane can reach the central binding site.
    for side in (-1, 1):
        for row in range(5):
            for j in range(12):
                h = j / 5.5 - 1
                r = 0.58 + 0.22 * h * h + 0.36 * h * gate + 0.04 * cos(row + j + t)
                if x != 2.7 and abs(h) > 0.7:
                    r -= 0.19
                atom(
                    (
                        x + side * (r + row * 0.105),
                        h * 1.06,
                        0.19 + 0.17 * sin(j * 2 + row) + 0.15 * cos(t + j),
                    ),
                    0.223,
                    c * (1 - 0.084 * row),
                    0.045,
                )


def glucose(x, y, t):
    for j in range(6):
        a = j * pi / 3 + t
        atom((x + 0.18 * cos(a), y + 0.18 * sin(a), 0.89 + 0.04 * cos(2 * a)), 0.129, orange, 0.25)


def rbc(x, y, scale, t, shrink=0, swell=0):
    a, b = np.meshgrid(np.linspace(0, 2 * pi, 117), np.linspace(-pi / 2, pi / 2, 63))
    r = np.cos(b)
    ridge = shrink * (0.095 * np.cos(13 * a) * r**4 * np.cos(7 * b) + 0.035 * np.sin(9 * a + 3 * b))
    z = np.sin(b) * ((0.18 + 1.12 * r * r) * (1 - swell) + swell * 0.98)
    p = np.stack((r * np.cos(a), r * np.sin(a), z), -1) * (1 + ridge[..., None])
    obj = sheet(p, color("e82842"))
    obj.draw((x, y, 0), scale, gl.rot(0.17, 0.59 + 0.21 * cos(0.45 * t), 0.18 * sin(0.48 * t)))
    obj.release()


def parcel(x, y, t):
    for j in range(7):
        atom(
            (x + 0.19 * cos(j * 2.4 + t) * sin(j), y + 0.19 * sin(j * 2.4 + t), 0.46 + 0.09 * sin(j)),
            0.149,
            gold,
            0.22,
        )


def wall(x, y, side, p, t, extent):
    # Cross section of a pit. Its rim closes into a free sphere as p reaches one.
    a = step(p)
    neck = step((p - 0.47) / 0.53)
    half = 0.89 * (1 - neck)
    depth = 1.44 * a + max(0, p - 1) * 1.05
    for sign in (-1, 1):
        pts = np.linspace(x + sign * half, x + sign * extent, int((extent - half) / 0.123) + 1)
        gl.show(cloud(np.c_[pts, pts * 0 + y, np.zeros_like(pts)], 0.102, mint, 0.13))
        gl.show(cloud(np.c_[pts, pts * 0 + y - 0.14 * side, np.zeros_like(pts)], 0.087, lipid))
    angle = np.linspace(-pi, pi, 57)
    r = 0.72
    X = x + np.sin(angle) * r
    Y = y + side * (depth + r * np.cos(angle))
    if p < 1:
        X = (x + np.linspace(-0.89, 0.89, len(angle))) * (1 - a) + X * a
        Y = y + a * (Y - y)
        X += np.linspace(-1, 1, len(angle)) * (half - 0.89 * (1 - a))
        Y -= side * (depth - r) * a * (np.abs(angle) / pi) ** 8
    gl.show(cloud(np.c_[X, Y, np.zeros_like(X)], 0.1, mint, 0.13))
    gl.show(cloud(np.c_[X, Y, np.zeros_like(X) - 0.17], 0.114, lipid))


def transport(k, t, v, line, cue):
    if k == 0:
        bilayer(t, 0.15, 9, [4])
        carrier(t, 4, cos(t * 0.6), violet)
        glucose(4, 1.67 * cos(t * 0.6), t * 0.45)
        for i in range(6):
            oxygen(0.67 + i * 0.403, 1.84 * sin(0.69 * t + i * 1.7), t + i)
    elif k == 1:
        bilayer(t)
        for i in range(24):
            x = -6.7 + (i % 12) * 1.2 + 0.25 * sin(1.56 * t + i) + 0.18 * cos(t * 3 + i * 2)
            y = 1.36 + 0.67 * (i // 12) + 0.24 * sin(t * 1.47 + i * 4) + 0.09 * sin(4 * t + i)
            if i in [0, 6, 14, 20]:
                y = -y
            elif i in [1, 3, 5, 7, 9, 11, 16, 22]:
                y *= 1 - 2 * step((v - 0.18 - 0.054 * [1, 3, 5, 7, 9, 11, 16, 22].index(i)) / 0.16)
            if i in [1, 2, 3, 4, 5, 8] and v > 0.76:
                y *= cos(21 * (v - 0.76))
            oxygen(x, y, t * 1.6 + i)
    elif k == 2:
        bilayer(t, gaps=(-2.7, 2.7))
        p = cue(1, 0.14, 0.94)
        carrier(t, -2.7, cos(pi * p), violet)
        carrier(t, 2.7, 0, blue)
        glucose(-2.7, 1.92 * cos(pi * p), t * 0.45)
        for j in range(5):
            glucose(-6.3 + j * 1.18, 1.72 + 0.33 * sin(t + j), j + t * 0.35)
        for j in range(5):
            u = step((cue(3) - j * 0.135) / 0.38)
            atom((2.7 + (j - 2) * 0.12, 1.86 - 3.8 * u + 0.21 * sin(j + t), 0.79), 0.145, gold, 0.24)
    elif k == 3:
        for j, x in enumerate([-4.8, 0, 4.8]):
            loss = cue(2) if j == 1 else 0
            gain = cue(3) if j == 2 else 0
            size = 1.34 - 0.37 * loss + 0.22 * gain
            rbc(x, 0, size, t + j, loss, gain)
            for m in range(16):
                a = 2 * pi * m / 16 + 0.028 * t
                outgoing = m % 2 == 0 if j == 0 or line <= j else (m % 4 != 0 if j == 1 else m % 4 == 0)
                u = (t * 0.38 + m * 0.381) % 1
                if not outgoing:
                    u = 1 - u
                r = size * (0.68 + u * 0.81)
                atom((x + r * cos(a), r * sin(a) * 0.88, 1.57), 0.084, water, 0.45)
    elif k == 4:
        for j in range(9):
            x = (j - 4) * 1.84
            for i in range(11):
                for h in [-0.22, 0, 0.22]:
                    atom((x - 0.6 + i * 0.12, h, 0), 0.155, mint, 0.08)
        for j in range(8):
            x = (j - 3.5) * 1.84
            for m in range(5):
                u = (t * 0.27 + 0.2 * m + j * 0.15) % 1
                atom(
                    (x + 0.091 * sin(j + t + m), 2.35 - 4.5 * u, 0.3),
                    0.106 if m else 0.14,
                    water if m else gold,
                    0.21,
                )
        for j in range(4):
            rbc(-5.3 + j * 3.4 + 0.45 * sin(t * 0.45 + j), 1.53 + 0.15 * sin(t + j), 0.64, t + j)
        for j in range(4):
            x = -4 + j * 3.4
            for m in range(18):
                atom(
                    (x + 0.32 * cos(m * 2.4), 0.87 + 0.21 * sin(t + m), 0.36 + 0.12 * cos(m * 3)),
                    0.18,
                    violet,
                )
    elif k == 5:
        bilayer(t, gaps=(0,))
        gate = -1 + 2 * cue(1, 0.5, 1) - 2 * cue(3, 0, 0.45)
        carrier(t, 0, gate, violet)
        for j in range(3):
            a = cue(1, 0, 0.45)
            b = cue(2, 0, 0.42)
            atom(
                (
                    (j - 1) * (0.29 + 2 * (1 - a + b)),
                    -1.87 * (1 - a) + 1.96 * b + 0.1 * cos(j + t),
                    0.76,
                ),
                0.202,
                orange,
                0.24,
            )
        for j in range(2):
            a = cue(2, 0.46, 0.96)
            b = cue(3, 0.17, 0.56)
            atom(
                (
                    (j - 0.5) * (0.5 + 3 * (1 - a + b)),
                    1.62 * (1 - a) - 1.83 * b + 0.12 * sin(j + t),
                    0.76,
                ),
                0.22,
                water,
                0.24,
            )
        for j in range(9):
            x = (3.3 + (j % 5) * 0.72) * (1 if j % 2 else -1)
            atom((x, 1.47 + 0.53 * sin(t * 0.52 + j * 3), 0.27), 0.158, orange, 0.12)
            atom((-x, -1.51 + 0.48 * cos(t * 0.52 + j * 3), 0.27), 0.158, water, 0.12)
    elif k == 6:
        for j, x in enumerate([-3.74, 3.74]):
            p = 1.24 * cue(0, 0, 0.98) if j == 0 else 1.24 * (1 - cue(2, 0.18, 0.87))
            wall(x, 0.34, -1, p, t, 3.74)
            parcel(x, 0.34 + 0.95 * (1 - step(p)) - 1.44 * step(p) - max(0, p - 1) * 1.05, t)
    else:
        a = cue(1, 0, 0.51)
        b = cue(1, 0.51, 1)
        c = cue(2, 0, 0.61)
        x = -3.6 + 7.2 * b
        if b == 0:
            wall(-3.6, 1.27, -1, a, t, 13)
        else:
            link((-8, 1.27, 0), (8, 1.27, 0), 0.1, mint, 0.11)
        if b == 1:
            wall(3.6, -1.27, 1, 1 - c, t, 13)
        else:
            link((-8, -1.27, 0), (8, -1.27, 0), 0.1, mint, 0.11)
        if 0 < b < 1:
            # The ring moves with its cargo between surfaces.
            theta = np.linspace(0, 2 * pi, 55)
            gl.show(
                cloud(
                    np.c_[
                        x + 0.72 * np.cos(theta),
                        -0.17 + 0.34 * b + 0.72 * np.sin(theta),
                        np.zeros_like(theta),
                    ],
                    0.11,
                    mint,
                    0.13,
                )
            )
        parcel(
            x,
            1.27 + 0.91 * (1 - step(a)) - 1.44 * step(a) + 0.34 * b - 1.44 * step(c) - 0.91 * step(c),
            t,
        )


def frame(t):
    global atoms
    atoms = []
    k = next((i for i, c in enumerate(sc) if t < c["end"]), 8)
    c = sc[min(k, 7)]
    u = t - c["start"]
    v = u / (c["end"] - c["start"])
    line = sum(t >= l[0] for l in c["lines"][1:])

    def cue(i, a=0, b=1):
        x, y, _ = c["lines"][i]
        return step(((t - x) / (y - x) - a) / (b - a))

    gl.begin()
    dark = 0
    if k < 8:
        drift(t)
        drawgroup(
            env,
            (0.4 * sin(t * 0.25), 0.38 * cos(t * 0.28), 0),
            1,
            gl.rot(0.08 * sin(t * 0.18), 0.07 * cos(t * 0.25)),
        )
    dark = 0.95 if k == 0 else 0
    if k < 8:
        transport(k, u, v, line, cue)
    gl.show(atoms)
    label(k, line)
    fade = (
        step(min(u, c["end"] - t) / 0.35) if k < 8 else step(min(t - c["end"], c["end"] + 4 - t) / 0.48)
    )
    return gl.end(0.25, 0.65, fade, dark)


last = None


def label(k, line):
    global last
    if last == (k, line):
        return
    last = k, line
    im = Image.new("RGBA", (1920, 1080))
    d = ImageDraw.Draw(im)

    def txt(x, y, s, size=46, col="#ffffff", bold=True, anchor="lm"):
        f = ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size)
        d.text(
            (x + 2, y + 3),
            s,
            font=f,
            fill="#071827",
            anchor=anchor,
            stroke_width=3,
            stroke_fill="#071827",
        )
        d.text((x, y), s, font=f, fill=col, anchor=anchor)

    def tag(x, y, s, col="#ffffff", size=34):
        f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size)
        width = d.textlength(s, font=f) + 44
        d.rounded_rectangle((x - width / 2, y - 33, x + width / 2, y + 33), 14, "#071827ed")
        txt(x, y - 2, s, size, col, True, "mm")

    teal = "#83f6de"
    tan = "#ffd288"
    if k == 8:
        im.paste("#05233e", (0, 0, 1920, 1080))
        logo = Image.open("../app/assets/lsc-north-harris.png").convert("RGBA")
        logo.thumbnail((290, 220))
        d.rectangle(
            (960 - logo.width // 2 - 52, 108, 960 + logo.width // 2 + 52, 212 + logo.height), "white"
        )
        im.alpha_composite(logo, (960 - logo.width // 2, 160))
        pic = ImageOps.fit(
            Image.open("../app/assets/author-victor-garcia.png").convert("RGB"),
            (161, 161),
            centering=(0.5, 0.25),
        )
        mask = Image.new("L", pic.size)
        ImageDraw.Draw(mask).ellipse((0, 0, 160, 160), 255)
        d.ellipse((389, 527, 561, 699), "#C7EAFB")
        im.paste(pic, (395, 533), mask)
        txt(590, 498, "CREATED BY", 30, tan)
        txt(590, 574, "Dr. Victor Garcia Martinez, MSN-FNP, RN", 50)
        txt(590, 651, "Associate Professor", 41, teal, False)
        txt(590, 710, "Lone Star College-North Harris", 41, "white", False)
        txt(
            960,
            926,
            "Narration   /   Kokoro · af_heart       •       Original 3D teaching models",
            31,
            "#C7EAFB",
            False,
            "mm",
        )
    elif k == 0:
        d.rectangle((108, 329, 196, 336), teal)
        txt(108, 391, "CHAPTER 03   /   CELLS", 34, teal)
        txt(102, 511, "Membrane transport", 84)
        txt(108, 633, "What can cross?", 48, tan, False)
    else:
        txt(84, 77, f"0{k + 1}   /   " + sc[k]["loc"].upper(), 30, teal)
        txt(80, 148, sc[k]["title"], 61)
        tag(
            960,
            874,
            [
                [],
                [
                    "More oxygen outside",
                    "Oxygen crosses both ways",
                    "Net movement   •   higher to lower concentration",
                    "Equilibrium   •   equal rates in both directions",
                ],
                [
                    "Glucose needs a route through the membrane",
                    "A carrier binds glucose and changes shape",
                    "Down the gradient   •   no ATP needed",
                    "An open channel lets selected ions cross",
                ],
                [
                    "Osmosis   •   net movement of water",
                    "Isotonic   •   no net change in water",
                    "Hypertonic   •   water leaves and the cell shrinks",
                    "Hypotonic   •   water enters and the cell swells",
                ],
                [
                    "Kidney filtration barrier",
                    "Opposing pressures affect filtration",
                    "Water and small solutes move together",
                    "Blood cells and most large proteins stay behind",
                ],
                [
                    "Against electrochemical gradients",
                    "Three sodium ions bind   •   ATP powers the pump",
                    "Sodium exits   •   two potassium ions bind",
                    "One ATP   •   three sodium out, two potassium in",
                ],
                [
                    "Endocytosis   •   membrane pinches inward",
                    "Fluid, particles or specific cargo",
                    "Exocytosis   •   vesicle fuses with the surface",
                    "A nerve cell can release neurotransmitters",
                ],
                [
                    "Two surfaces of one cell",
                    "Uptake and vesicle movement",
                    "Release at the opposite surface",
                    "Cargo   •   route   •   driving force",
                ],
            ][k][line],
            tan,
            35,
        )
        if k in (1, 2, 5):
            tag(1690, 275, "Outside", teal, 31)
            tag(1690, 755, "Inside", teal, 31)
        if k == 1:
            tag(1570, 109, "Oxygen   /   red pairs", size=31)
        if k == 2:
            tag(636, 238, "Carrier", tan)
            tag(1284, 238, "Channel", teal)
        if k == 3:
            for j, s in enumerate(["Isotonic", "Hypertonic", "Hypotonic"]):
                tag(384 + j * 576, 241, s, teal if line != j + 1 else tan)
            tag(1580, 107, "Water   /   blue", size=31)
        if k == 4:
            tag(1630, 108, "Blood", size=32)
            tag(1570, 770, "Filtrate", size=31)
        if k == 5:
            tag(1280, 103, "Na⁺   /   sodium", "#ffb373", 31)
            tag(1645, 103, "K⁺   /   potassium", "#8ce5ff", 31)
        if k == 6:
            tag(511, 244, "Endocytosis", teal if line >= 2 else tan)
            tag(1408, 244, "Exocytosis", teal if line < 2 else tan)
        if k == 7:
            tag(1430, 277, "First surface", teal)
            tag(495, 781, "Opposite surface", teal)
    if W != 1920:
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    gl.overlay.write(im.tobytes())


def still(t):
    im = (
        Image.frombytes("RGBA", (W, H), frame(t))
        .transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        .convert("RGB")
    )
    im.save(f"cache/test{t}.jpg", quality=92)


if __name__ == "__main__":
    start = time.time()
    if preview:
        for i, c in enumerate(sc):
            for j, (a, b, _) in enumerate(c["lines"]):
                still(round(a + 0.72 * (b - a), 2))
        still(round(sc[-1]["end"] + 2, 2))
        if "bench" in sys.argv:
            for j in range(90):
                frame([2, 19, 99][j // 30] + (j % 30) / 24)
        print(time.time() - start)
    else:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        total = round((sc[-1]["end"] + 4) * fps)
        pipe = subprocess.Popen(
            [
                exe,
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgba",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-vf",
                "vflip,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "16",
                "-threads",
                "5",
                "cache/clean.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(total):
            pipe.stdin.write(frame(i / fps))
            if i % 96 == 0:
                print(i, total, round(time.time() - start, 1), flush=True)
        pipe.stdin.close()
        assert pipe.wait() == 0
