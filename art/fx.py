"""Small shared images: tiling noise, camouflage patterns, particles, bullet marks, sight and lamp glows.
Run: /opt/bpy/bin/python art/fx.py        -> game/assets/textures/{noise,camo0..2}.webp and game/assets/fx/*.webp
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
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


def puff(n, seed, hard=0.0):
    """A smoke billow: layered noise under a soft round mask."""
    x, y = grid(n)
    r = np.hypot(x, y)
    a = noise(n, 1.7, seed) * 0.65 + noise(n, 1.1, seed + 50) * 0.35
    m = 1 - smooth01(0.25, 0.98, r + (a - 0.5) * 0.55)
    return np.clip(m * (0.55 + 0.6 * a), 0, 1), a


def particles():
    fx = f"{GAME}/fx"
    # smoke: 2x2 sheet, lit from above so that it does not look like cotton
    n = 256
    sheet = np.zeros((n * 2, n * 2, 4))
    for i in range(4):
        a, t = puff(n, 20 + i)
        gy = np.gradient(ndi.gaussian_filter(a, 6))[0] * 22
        c = np.clip(0.62 + gy + (t - 0.5) * 0.25, 0.15, 1)
        r, k = divmod(i, 2)
        sheet[r * n:(r + 1) * n, k * n:(k + 1) * n] = np.dstack([c, c, c, a])
    save(f"{fx}/smoke.webp", sheet, "RGBA")
    # fire: same billows, coloured by density, 2x2
    for i in range(4):
        a, t = puff(n, 40 + i)
        h = np.clip(a * 1.5 - (1 - t) * 0.5, 0, 1)
        r, k = divmod(i, 2)
        sheet[r * n:(r + 1) * n, k * n:(k + 1) * n] = np.dstack([np.clip(h * 2.2, 0, 1), np.clip(h * 1.35 - 0.12, 0, 1), np.clip(h * 1.1 - 0.45, 0, 1), np.clip(a * 1.25, 0, 1)])
    save(f"{fx}/fire.webp", sheet, "RGBA")
    # muzzle flash: 2x2 stars seen from behind, each different
    x, y = grid(n)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    for i in range(4):
        k = rng.integers(3, 6)
        ph = rng.random() * 7
        arms = np.abs(np.cos(th * k / 2 + ph)) ** 9 * (0.55 + 0.45 * np.cos(th * 3 + ph * 2)) + np.abs(np.cos(th * (k + 2) / 2 + ph * 1.7)) ** 30 * 0.35
        reach = 0.20 + 0.72 * arms + (noise(n, 1.3, 70 + i) - 0.5) * 0.16
        f = np.clip(1 - r / np.maximum(reach, 0.05), 0, 1) ** 0.9 * (1 - smooth01(0.8, 1, r))
        core = np.exp(-(r / 0.16) ** 2)
        v = np.clip(f * 1.5 + core, 0, 1)
        q, c = divmod(i, 2)
        sheet[q * n:(q + 1) * n, c * n:(c + 1) * n] = np.dstack([np.clip(v * 1.9, 0, 1), np.clip(v * 1.5 - 0.08, 0, 1), np.clip(v * 1.45 - 0.42, 0, 1), np.clip(v * 1.35, 0, 1)])
    save(f"{fx}/flash.webp", sheet, "RGBA")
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
    # dark droplets for hits on flesh: 2x2
    for i in range(4):
        im = Image.new("L", (n * 2, n * 2), 0)
        d = ImageDraw.Draw(im)
        for _ in range(46):
            a, rr = rng.random() * 6.28, abs(rng.normal(0, 0.34))
            px, py = n + np.cos(a) * rr * n, n + np.sin(a) * rr * n
            w = (1 - min(rr, 0.95)) * rng.random() * 46 + 4
            d.ellipse((px - w, py - w * 0.8, px + w, py + w * 0.8), fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(5)).resize((n, n))) / 255.0
        m = smooth01(0.3, 0.7, m * (0.7 + 0.6 * noise(n, 1.4, 90 + i)))
        q, c = divmod(i, 2)
        sheet[q * n:(q + 1) * n, c * n:(c + 1) * n] = np.dstack([0.25 + 0.1 * m, 0.02 + 0 * m, 0.02 + 0 * m, m])
    save(f"{fx}/blood.webp", sheet, "RGBA")



def marks():
    """Bullet marks, 2x2: concrete, metal, wood, glass. Alpha blended; a dark pit, chipped rim and cracks."""
    n = 128
    sheet = np.zeros((n * 2, n * 2, 4))
    x, y = grid(n)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    for i in range(4):
        z = noise(n, 1.2, 110 + i)
        edge = r + (z - 0.5) * (0.45 if i != 1 else 0.10)
        pit = 1 - smooth01(0.10, 0.17, edge)
        rim = (1 - smooth01(0.30, 0.52, edge)) if i != 1 else (1 - smooth01(0.20, 0.27, edge))
        col = np.array([[0.62, 0.60, 0.57], [0.70, 0.71, 0.73], [0.55, 0.42, 0.28], [0.85, 0.9, 0.92]])[i]
        c = col[None, None] * (0.75 + 0.5 * z[..., None]) * (1 - pit[..., None] * 0.94)
        a = np.clip(rim * (0.75 if i != 3 else 0.35) + pit, 0, 1)
        if i in (0, 3):
            for _ in range(9 if i == 3 else 4):
                t = rng.random() * 6.28
                dist = np.abs(np.sin(th - t) * r + (z - 0.5) * 0.06)
                ray = (np.cos(th - t) > 0) * (1 - smooth01(0.0, 0.03, dist)) * (1 - smooth01(0.2, 0.9, r))
                a = np.maximum(a, ray * 0.8)
                if i == 0:
                    c = c * (1 - 0.7 * ray[..., None])
        q, k = divmod(i, 2)
        sheet[q * n:(q + 1) * n, k * n:(k + 1) * n] = np.dstack([c, a])
    save(f"{GAME}/fx/marks.webp", sheet, "RGBA", 95)


def scorch():
    """Soot where a grenade went off: thickest off the middle, thrown outwards in streaks, the ground shows through everywhere."""
    n = 256
    x, y = grid(n)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    z, fine = noise(n, 1.7, 140), noise(n, 0.9, 141)
    rays = sum(np.cos(k * th + rng.random() * 6.28) / k ** 0.6 for k in range(3, 46))
    rays = (rays - rays.min()) / (rays.max() - rays.min())
    reach = 0.42 + 0.50 * rays ** 1.5 + (z - 0.5) * 0.22
    a = (1 - smooth01(0.12, 1.0, r / reach)) * (0.55 + 0.75 * z) * (1 - 0.30 * (1 - smooth01(0.0, 0.16, r))) * (0.78 + 0.44 * fine)
    a = np.clip(a, 0, 0.88) * (1 - smooth01(0.90, 0.99, r))
    c = np.array([0.055, 0.050, 0.046]) * (0.5 + 1.4 * fine[..., None])
    save(f"{GAME}/fx/scorch.webp", np.dstack([c, a]), "RGBA", 95)


if __name__ == "__main__":
    save(f"{GAME}/textures/noise.webp", np.repeat(noise(256, 1.45, 1)[..., None], 3, 2), q=95)
    camo()
    particles()
    marks()
    scorch()
    print("ok")
