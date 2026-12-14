import numpy as np
import optics as gl
from math import pi, sin, cos

rng = np.random.default_rng(27)


def color(h):
    return np.array(list(bytes.fromhex(h))) / 255


gold = color("ffae39")
red = color("fd5141")
white = color("d4ecff")
blue = color("339ec9")
mint = color("39edc4")


def cloud(p, r, c, g=0):
    n = len(p)
    return np.column_stack((p, np.broadcast_to(r, n), np.broadcast_to(c, (n, 3)), np.broadcast_to(g, n)))


def sheet(p, c):
    a, b = p.shape[:2]
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    n /= np.maximum(1e-7, np.linalg.norm(n, axis=2)[:, :, None])
    ids = np.arange(a * b).reshape(a, b)[:-1, :-1].ravel()[:, None] + np.array([0, 1, b, b, 1, b + 1])
    return gl.Object(
        np.column_stack(
            (p.reshape(-1, 3), n.reshape(-1, 3), np.broadcast_to(c, p.shape).reshape(-1, 3))
        ),
        ids,
    )


def environment():
    objs = []
    # distant tangled cytoskeletal filaments and granular protein aggregates
    for i in range(32):
        t, a = np.meshgrid(np.linspace(-19, 19, 180), np.linspace(0, 2 * pi, 14))
        r = rng.uniform(0.05, 0.56)
        y = rng.uniform(-8, 8) + np.sin(t * 0.68 + i) * 0.5 + t * rng.normal() * 0.32
        z = rng.uniform(-13, -6) + np.cos(t * 0.5) * 0.57
        p = np.stack((t, y + np.sin(a) * r, z + np.cos(a) * r), -1)
        objs.append(sheet(p, color(["427381", "a05b58", "56b8ac"][i % 3])))
    arr = []
    for i in range(190):
        p = rng.normal(0, rng.uniform(0.12, 0.61), (80, 3)) + rng.uniform([-16, -9, -14], [16, 9, -5])
        arr.append(
            cloud(
                p,
                rng.uniform(0.045, 0.24, len(p)),
                color(["40899f", "6cabaf", "977ba9", "a67650"][i % 4]),
            )
        )
    objs.append(gl.Object(np.concatenate(arr)))
    return objs


dust = rng.uniform([-11, -6, -8], [11, 6, 8], (1550, 3))
dustdata = cloud(
    dust,
    rng.lognormal(-4.18, 0.51, len(dust)).clip(0, 0.047),
    rng.uniform(0.22, 0.85, (len(dust), 1)) * white,
    0.29,
)


def drift(t):
    dustdata[:, :3] = dust + 0.32 * np.sin(dust * 3 + t * 0.44) + 0.04 * np.cos(t * 1.6 + dust * 4)
    gl.show(dustdata)
