"""Small shared images: tiling noise, camouflage patterns, sparks, lamp glows, blob shadow. Everything that burns, smokes or bleeds: vfx.py
Run: /opt/bpy/bin/python art/fx.py        -> game/assets/textures/{noise,camo0..2}.webp and game/assets/fx/*.webp
"""
import os

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..", "game", "assets")
rng = np.random.default_rng(9)


def noise(n, beta, seed=0, lo=0):
    """Tiling fractal noise by shaping white noise in the frequency domain, equalised to a flat histogram."""
    r = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n
    f[0, 0] = 1
    amp = f ** -beta
    amp[f < lo] = 0
    z = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) * amp).real
    rank = np.empty(n * n)
    rank[np.argsort(z.ravel())] = np.linspace(0, 1, n * n)
    return rank.reshape(n, n)


def smooth01(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(path, arr, mode=None, q=92):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), mode).save(path, quality=q, method=4)


def grid(n):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    return x, y


def camo():
    n = 512
    # 0: fractured shards; 1: soft organic; 2: drifting lines
    pts = rng.random((90, 2)) * n
    lv = rng.random(90)
    y, x = np.mgrid[0:n, 0:n]
    wob = (noise(n, 1.6, 3) - 0.5) * 14
    d = np.stack([np.hypot((x - p[0] + wob + n / 2) % n - n / 2, ((y - p[1] + wob.T + n / 2) % n - n / 2) * 1.8) for p in pts])
    shard = lv[d.argmin(0)]
    save(f"{GAME}/textures/camo0.webp", np.repeat(shard[..., None], 3, 2), q=95)
    o = noise(n, 1.9, 5) * 0.8 + noise(n, 1.1, 6) * 0.2
    save(f"{GAME}/textures/camo1.webp", np.repeat(smooth01(0.1, 0.9, o)[..., None], 3, 2), q=95)
    flow = noise(n, 2.3, 7)
    bands = (flow * 7) % 1
    line = np.where(bands > 0.86, 0.5, np.where(noise(n, 1.5, 8) > 0.55, 0.8, 0.1))
    im = Image.fromarray((line * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)).convert("RGB")
    im.save(f"{GAME}/textures/camo2.webp", quality=95)


def particles():
    fx = f"{GAME}/fx"
    n = 256
    x, y = grid(n)
    r = np.hypot(x, y)
    # soft glow with a faint horizontal streak, for lamps
    g = np.exp(-(r / 0.16) ** 1.1) * 0.8 + np.exp(-(r / 0.05) ** 2) + np.exp(-np.abs(y) * 60) * np.exp(-np.abs(x) * 2.2) * 0.35
    g *= 1 - smooth01(0.72, 1, r)
    save(f"{fx}/glow.webp", np.dstack([g, g, g]))
    # spark, drop, leaf of ash
    s = np.exp(-(np.abs(y) * 9) ** 1.4) * (1 - smooth01(0.1, 1, np.abs(x)))
    save(f"{fx}/spark.webp", np.dstack([s, s, s]))
    # round blob shadow
    b = np.exp(-(r * 1.75) ** 2.4)
    save(f"{fx}/blob.webp", np.dstack([b * 0, b * 0, b * 0, b * (1 - smooth01(0.85, 1, r))]), "RGBA")


if __name__ == "__main__":
    save(f"{GAME}/textures/noise.webp", np.repeat(noise(256, 1.45, 1)[..., None], 3, 2), q=95)
    camo()
    particles()
    print("ok")
