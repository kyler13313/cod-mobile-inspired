"""Tileable PBR texture synthesis. Every map wraps, because all noise is periodic."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

N = 1024
OUT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "textures")


def unit(a, lo=0.5, hi=99.5):
    """Stretch to 0..1 between two percentiles."""
    p, q = np.percentile(a, [lo, hi])
    return np.clip((a - p) / (q - p + 1e-9), 0, 1).astype(np.float32)


def step(a, e0, e1):
    t = np.clip((a - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if np.ndim(a) == 3 or np.ndim(b) == 3 or np.size(a) == 3 or np.size(b) == 3:
        t = np.asarray(t)[..., None]
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


def fbm(seed, beta=2.0, lo=1, hi=None, sx=1.0, sy=1.0, n=None):
    """Noise with a 1/f^beta spectrum between two frequencies. sx, sy > 1 stretch the features along that axis."""
    n = n or N
    hi = hi or n / 2
    w = np.random.default_rng(seed).standard_normal((n, n))
    f = np.fft.rfft2(w)
    fy = np.fft.fftfreq(n)[:, None] * n * sy
    fx = np.fft.rfftfreq(n)[None] * n * sx
    r = np.hypot(fx, fy)
    r[0, 0] = 1
    amp = r ** (-beta / 2) * (r >= lo) * (r <= hi)
    amp[0, 0] = 0
    return unit(np.fft.irfft2(f * amp, s=(n, n)))


def cells(seed, count, k=2, aspect=1.0, n=None):
    """Worley noise. Returns the k nearest distances in pixels and the nearest cell's id."""
    n = n or N
    pts = np.random.default_rng(seed).random((count, 2)) * [n, n / aspect]
    tree = cKDTree(pts, boxsize=[n, n / aspect])
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    d, i = tree.query(np.stack([x.ravel(), y.ravel() / aspect], 1), k=k, workers=1)
    return d.reshape(n, n, k).astype(np.float32), i[:, 0].reshape(n, n), len(pts)


def per_cell(ids, count, seed):
    return np.random.default_rng(seed).random(count).astype(np.float32)[ids]


def warp(a, seed, amount, beta=2.5, lo=2, hi=64):
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    dx, dy = fbm(seed, beta, lo, hi) - 0.5, fbm(seed + 1, beta, lo, hi) - 0.5
    return ndi.map_coordinates(a, [y + dy * amount, x + dx * amount], order=1, mode="grid-wrap")


def blur(a, s):
    return ndi.gaussian_filter(a, s, mode="wrap")


def lines(seed, count, length, width=1.0, angle=None, spread=np.pi, curve=0.0):
    """Anti-aliased random scratches that wrap around the edges."""
    rng = np.random.default_rng(seed)
    a = np.zeros((N, N), np.float32)
    for _ in range(count):
        p = rng.random(2) * N
        t = (angle if angle is not None else 0) + (rng.random() - 0.5) * spread
        bend = (rng.random() - 0.5) * curve
        v = rng.random() * 0.7 + 0.3
        steps = int(length * (0.3 + rng.random()))
        s = np.arange(steps)
        ang = t + bend * s / max(steps, 1)
        xs, ys = p[0] + np.cumsum(np.cos(ang)), p[1] + np.cumsum(np.sin(ang))
        fade = np.sin(np.pi * s / max(steps, 1)) ** 0.5 * v
        ix, iy = np.round(xs).astype(int) % N, np.round(ys).astype(int) % N
        a[iy, ix] = np.maximum(a[iy, ix], fade)
    return np.clip(blur(a, width * 0.5) * (1 + width), 0, 1) if width > 0 else a


def normal(h, strength):
    """Height in 0..1 to an OpenGL (Y up) normal map, which is what Godot expects."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx * nz, dy * nz, nz], -1) * 0.5 + 0.5


def cavity(h, radius, gain):
    """Ambient occlusion estimate: how far a point sits below its surroundings."""
    return np.clip(1 - np.maximum(blur(h, radius) - h, 0) * gain, 0, 1)


def save(name, albedo, height, rough, metal=0.0, bump=4.0, ao=None, alpha=None, size=None):
    os.makedirs(OUT, exist_ok=True)
    shape = height.shape
    full = lambda v: np.broadcast_to(np.asarray(v, np.float32), shape)
    ao = cavity(height, 6, 3.0) if ao is None else ao
    orm = np.stack([full(ao), np.clip(full(rough), 0.03, 1), full(metal)], -1)
    albedo = np.broadcast_to(albedo, shape + (3,))
    if alpha is not None:
        albedo = np.concatenate([albedo, full(alpha)[..., None]], -1)
    for suffix, img in (("albedo", albedo), ("normal", normal(height, bump)), ("orm", orm)):
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        if size:
            im = im.resize((size, size), Image.LANCZOS)
        im.save(os.path.join(OUT, f"{name}_{suffix}.webp"), quality=95, method=4, exact=True)
