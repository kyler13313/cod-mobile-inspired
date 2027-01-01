"""Painted skies, used both by the light bake and as the sky in the game.
Run: /opt/bpy/bin/python art/sky.py      -> game/assets/textures/sky_{dusk,polar}.webp (equirectangular; stored as sRGB, scaled by the level)
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from fx import noise

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "assets", "textures")
W, H = 2048, 1024


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def directions():
    """The middle of the picture looks north, east is to the right."""
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, 1 - (np.arange(H) + 0.5) / H)
    az, el = (u - 0.5) * 2 * np.pi, (v - 0.5) * np.pi
    return np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)  # east, north, up


def clouds(x, y, z, seed, scale, shift=(0, 0)):
    """Tiling noise seen on a flat layer overhead."""
    n = noise(2048, 1.75, seed) * 0.8 + noise(2048, 1.2, seed + 1) * 0.2
    k = scale / (np.maximum(z, 0.0) + 0.10)
    return ndi.map_coordinates(n, [(y * k + shift[0]) * 2048 % 2048, (x * k + shift[1]) * 2048 % 2048], order=1, mode="wrap")


def dusk():
    """Blue hour after rain: cold overhead, a last copper band in the west under broken cloud."""
    x, y, z = directions()
    col = lambda *c: np.array(c, float)
    el = np.maximum(z, 0)[..., None]
    t = smooth(0, 0.75, el) ** 0.6
    sky = col(0.15, 0.22, 0.34) * (1 - t) + col(0.022, 0.045, 0.105) * t
    west = np.clip(-x * 0.96 + y * 0.28, 0, 1)[..., None]
    sky += west ** 3 * np.exp(-el * 7.5) * col(1.15, 0.50, 0.20) + west ** 1.5 * np.exp(-el * 3.0) * col(0.22, 0.16, 0.17)
    c = clouds(x, y, z, 51, 0.085)
    d = clouds(x, y, z, 51, 0.085, (0.006, 0.016))
    m = (smooth(0.36, 0.72, c) * smooth(0.0, 0.10, z))[..., None]
    shade = np.clip(0.5 + (c - d) * 7, 0, 1)[..., None]
    cloud = col(0.030, 0.044, 0.074) * (1 - shade) + col(0.075, 0.100, 0.150) * shade
    cloud = cloud + west ** 2 * np.exp(-el * 3.2) * col(0.95, 0.36, 0.16) * (0.25 + 0.75 * shade)
    sky = sky * (1 - m * 0.93) + cloud * m * 0.93
    return ground(sky, z, col(0.10, 0.13, 0.18) * 0.5)


def polar():
    """Clear arctic night: stars and a faint green aurora."""
    x, y, z = directions()
    col = lambda *c: np.array(c, float)
    el = np.maximum(z, 0)[..., None]
    t = smooth(0, 0.6, el) ** 0.6
    sky = col(0.055, 0.085, 0.13) * (1 - t) + col(0.010, 0.018, 0.042) * t
    az = np.arctan2(x, y)
    bend = noise(2048, 2.2, 61)
    a = np.zeros((H, W))
    for k, (e0, wd, amp) in enumerate(((0.34, 0.16, 1.0), (0.52, 0.2, 0.6), (0.24, 0.1, 0.5))):
        row = bend[(k * 311) % 2048]
        idx = ((az / (2 * np.pi) + 0.5) * 2047).astype(int)
        base = e0 + (row[idx] - 0.5) * 0.34
        rays = 0.45 + 0.55 * ndi.gaussian_filter1d(np.random.default_rng(k).random(2048), 1.6, mode="wrap")[idx] * 1.6
        up = np.arcsin(np.clip(z, -1, 1)) - base
        a += amp * np.where(up > 0, np.exp(-up / wd), np.exp(up / 0.025)) * rays * smooth(-0.3, 0.7, np.cos(az - 0.4 + k * 0.5))
    a = a[..., None]
    sky = sky + a * col(0.05, 0.28, 0.15) + a ** 2 * col(0.05, 0.02, 0.10)
    r = np.random.default_rng(5)
    star = np.zeros((H, W))
    n = 2600
    sv = np.arcsin(r.random(n))
    star[((0.5 - sv / np.pi) * H).astype(int), (r.random(n) * W).astype(int)] = r.random(n) ** 6 * 5 + 0.15
    sky += ndi.gaussian_filter(star, 0.55)[..., None] * 1.6 * smooth(0.05, 0.3, el) * col(0.9, 0.95, 1.0)
    c = clouds(x, y, z, 71, 0.06)
    m = (smooth(0.58, 0.9, c) * smooth(0.0, 0.08, z))[..., None] * 0.8
    sky = sky * (1 - m) + col(0.030, 0.042, 0.060) * m
    return ground(sky, z, col(0.10, 0.13, 0.17) * 0.6)


def ground(sky, z, c):
    k = smooth(-0.06, 0.0, z)[..., None]
    return sky * k + c * (1 - k)


def save(name, a):
    a = np.clip(a, 0, 1)
    s = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)
    s = s * 255 + np.random.default_rng(1).triangular(-0.9, 0, 0.9, s.shape)  # dither against banding
    Image.fromarray(np.clip(s + 0.5, 0, 255).astype(np.uint8)).save(f"{OUT}/sky_{name}.webp", quality=95, method=4)
    print(name, "mean", sky_mean(a))


def sky_mean(a):
    w = np.cos((np.arange(H) + 0.5) / H * np.pi - np.pi / 2)[:, None, None]
    return np.round((a * w)[: H // 2].sum((0, 1)) / (w[: H // 2].sum() * W), 3)


if __name__ == "__main__":
    save("dusk", dusk())
    save("polar", polar())
