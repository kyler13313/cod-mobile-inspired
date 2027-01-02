"""The prop kit every level draws from. Each function returns a Prop: geometry standing on z = 0 plus its collision boxes.
Fronts face -Y. Colours are given as the finished colour (c="#rrggbb"); the surface texture adds wear, and the level bakes the light.
"""
import math
from functools import lru_cache

import bpy  # noqa: F401  (must come before bmesh)
import bmesh
import numpy as np

import modlib
from mapkit import MEAN, Prop, hexc, load_means
from modlib import Geo, _emit, circle, mat_id, merge, rect, rounded

NAVY, OLIVE, SLATE, RUST, ORANGE, SAND = "#2c3c4c", "#4b5139", "#4a565e", "#75331f", "#b06026", "#8c7e62"
WHITE, YELLOW, DARK, GREEN, TEAL, GREY, RED = "#c6c6bd", "#c4972c", "#1f2326", "#31503f", "#2f5b5d", "#82888a", "#8f2a1e"


def T(mat, h):
    """Tint that gives a surface the wanted average colour."""
    load_means()
    return tuple(min(1.0, c / m) for c, m in zip(hexc(h), MEAN[mat.split(":")[0]]))


def _colored(f):
    def g(*a, c=None, **k):
        if c:
            k["tint"] = T(next(x for x in a if isinstance(x, str)), c)
        return f(*a, **k)
    return g


box, slab, prism, cyl, lathe, sweep, pipe, blob, plane = (_colored(getattr(modlib, n)) for n in "box slab prism cyl lathe sweep pipe blob plane".split())


@_colored
def sheet(xy, z0, z1, mat, nz=1, tint=1.0, back=False):
    """Bent sheet metal: a 2D path extruded upwards. Going +X it faces -Y."""
    bm = bmesh.new()
    run = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(xy, xy[1:])])])
    zs = np.linspace(z0, z1, nz + 1)
    vs = [[bm.verts.new((x, y, z)) for x, y in xy] for z in zs]
    uvs = {}
    for j in range(nz):
        for i in range(len(xy) - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            f = bm.faces.new([vs[a][b] for a, b in (q[::-1] if back else q)])
            for l, (a, b) in zip(f.loops, q[::-1] if back else q):
                uvs[l] = (run[b], zs[a])
    return _emit(bm, mat, uv=lambda f, l: uvs[l], tint=tint)


def waves(L, pitch=0.28, depth=0.036):
    """Trapezoid corrugation from -L/2 to L/2 as an (x, y) path."""
    n = max(1, round(L / pitch))
    p = L / n
    out = [(-L / 2, 0)]
    for i in range(n):
        x = -L / 2 + i * p
        out += [(x + p * 0.28, 0), (x + p * 0.42, depth), (x + p * 0.86, depth), (x + p, 0)]
    return out


@_colored
def loft(rings, mat, tint=1.0, skip=None, flip=False, closed=True, scale=1.0):
    """Skin over a row of 3D cross-sections with equal point counts. skip(i, j) leaves a hole."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    m = len(rings[0])
    R = np.array(rings, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R.mean(1), axis=0), axis=1))])
    gir = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(R[len(R) // 2], -1, 0) - R[len(R) // 2], axis=1))])
    uvs = {}
    for i in range(len(rings) - 1):
        for j in range(m if closed else m - 1):
            if skip and skip(i, j):
                continue
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if flip:
                q = q[::-1]
            pts, seen = [], set()
            for a, b in q:
                v = vs[a][b % m]
                if v not in seen:
                    seen.add(v)
                    pts.append((v, a, b))
            if len(pts) < 3 or len({tuple(np.round(v.co, 5)) for v, _, _ in pts}) < 3:
                continue
            f = bm.faces.new([v for v, _, _ in pts])
            for l, (_, a, b) in zip(f.loops, pts):
                uvs[l] = (run[a] * scale, gir[b] * scale)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    return _emit(bm, mat, uv=lambda f, l: uvs[l], tint=tint)


@_colored
def quad(a, b, c_, d, mat, tint=1.0):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in (a, b, c_, d)])
    return _emit(bm, mat, tint=tint)


def rod(a, b, r, mat, c=None, seg=6):
    return sweep([a, b], circle(r, seg), mat, c=c, up=(0, 0, 1) if abs(b[2] - a[2]) < 0.9 * math.dist(a, b) else (1, 0, 0), caps=False)


def beam(a, b, w, h, mat, c=None, bevel=0.0):
    return sweep([a, b], rect(w, h, bevel), mat, c=c, up=(0, 0, 1) if abs(b[2] - a[2]) < 0.9 * math.dist(a, b) else (0, 1, 0))


def rep(f, n):
    return [f(i) for i in range(n)]


# ---------------------------------------------------------------- freight

@lru_cache(None)
def container(c=RUST, opened=False, L=6.06):
    """Shipping container along X with its doors at +X."""
    W, H = 2.44, 2.59
    w = waves(L - 0.24)
    side = sheet(w, 0.16, H - 0.1, "paint", c=c, nz=3)
    g = [side.at((0, -W / 2 + 0.03, 0)), side.at((0, W / 2 - 0.03, 0), (0, 0, 180))]
    g += [box((0.13, 0.13, H - 0.24), "paint", (x, y, H / 2), c=c, bevel=0.015, axes="z") for x in (-L / 2 + 0.065, L / 2 - 0.065) for y in (-W / 2 + 0.065, W / 2 - 0.065)]
    g += [box((L - 0.3, 0.09, 0.15), "paint", (0, y, 0.10), c=c, bevel=0.012, axes="x") for y in (-W / 2 + 0.05, W / 2 - 0.05)]
    g += [box((L - 0.3, 0.07, 0.09), "paint", (0, y, H - 0.05), c=c, bevel=0.012, axes="x") for y in (-W / 2 + 0.05, W / 2 - 0.05)]
    g += [box((0.1, W - 0.24, 0.12), "paint", (x, 0, z), c=c, bevel=0.012, axes="y") for x in (-L / 2 + 0.06, L / 2 - 0.06) for z in (0.09, H - 0.06)]
    g += [box((0.18, 0.165, 0.122), "steel", (x, y, z), c="#3c3a38", bevel=0.012) for x in (-L / 2 + 0.09, L / 2 - 0.09) for y in (-W / 2 + 0.083, W / 2 - 0.083) for z in (0.061, H - 0.061)]
    r = [(-L / 2 + 0.1, 0)]
    n = 14
    for i in range(n):
        x = -L / 2 + 0.15 + i * (L - 0.3) / n
        r += [(x, 0), (x + 0.03, 0.016), (x + 0.30, 0.016), (x + 0.33, 0)]
    r.append((L / 2 - 0.1, 0))
    roof = sheet(r, -W / 2 + 0.06, W / 2 - 0.06, "paint", c=c, nz=2).at((0, 0, 0), (-90, 0, 0))
    g.append(roof.at((0, 0, H - 0.045)))
    if opened:
        g += [sheet(w, 0.16, H - 0.1, "paint", c="#6d6a60", nz=3, back=True).at((0, -W / 2 + 0.042, 0)), sheet(w, 0.16, H - 0.1, "paint", c="#6d6a60", nz=3, back=True).at((0, W / 2 - 0.042, 0), (0, 0, 180))]
        g += [plane(-L / 2 + 0.05, L / 2 - 0.05, -W / 2 + 0.08, W / 2 - 0.08, 0.165, "planks", 4, 2), plane(-L / 2 + 0.1, L / 2 - 0.1, -W / 2 + 0.06, W / 2 - 0.06, H - 0.1, "paint", 4, 2, c="#57554d", up=False)]
        # doors folded back against the sides
        for s in (-1, 1):
            g.append(box((1.16, 0.05, H - 0.3), "paint", (L / 2 - 0.62 if s > 0 else -L / 2 + 0.62, s * (W / 2 + 0.05), H / 2), c=c, bevel=0.01))
        solids = [((L, 0.12, H), (0, s * (W / 2 - 0.06), H / 2), 0) for s in (-1, 1)] + [((L, W, 0.12), (0, 0, H - 0.06), 0), ((L, W, 0.165), (0, 0, 0.083), 0)]
        # short ramps so nobody trips over the sill
        for s in (-1, 1):
            g.append(prism([(0, 0), (0.45, 0), (0, 0.16)], W - 0.5, "treadplate", axis="x").at((s * L / 2, 0, 0), (0, 0, -90 if s > 0 else 90)))
            solids.append(((0.5, W - 0.5, 0.02), (s * (L / 2 + 0.22), 0, 0.075), (0, s * 19.6, 0)))
        return Prop(g, solids)
    # stacked and hanging ones are seen from below
    g += [plane(-L / 2 + 0.1, L / 2 - 0.1, -W / 2 + 0.06, W / 2 - 0.06, 0.15, "planks", 6, 3, c="#4a4038", up=False)]
    g += [box((0.05, W - 0.16, 0.11), "paint", (x, 0, 0.095), c=c, bevel=0.0) for x in np.linspace(-L / 2 + 0.35, L / 2 - 0.35, 12)]
    g.append(box((0.02, W - 0.2, H - 0.16), "rubber", (L / 2 - 0.105, 0, H / 2), c="#15171a", bevel=0.0))  # the seal behind the doors
    back = sheet(waves(W - 0.26), 0.16, H - 0.1, "paint", c=c, nz=2).at((-L / 2 + 0.03, 0, 0), (0, 0, -90))
    g.append(back)
    for s in (-1, 1):
        g.append(box((0.05, W / 2 - 0.15, H - 0.3), "paint", (L / 2 - 0.07, s * (W / 4 - 0.055), H / 2), c=c, bevel=0.012))
        for k in (0.25, 0.75):
            y = s * (0.06 + k * (W / 2 - 0.22))
            g.append(cyl(0.019, H - 0.28, "steel", (L / 2 - 0.02, y, H / 2), seg=8))
            g += [box((0.05, 0.07, 0.05), "steel", (L / 2 - 0.02, y, z), bevel=0.006) for z in (0.24, 0.9, 1.7, H - 0.26)]
            g.append(box((0.03, 0.34, 0.035), "steel", (L / 2 + 0.005, y + s * 0.11, 1.05 + 0.18 * (k > 0.5)), bevel=0.006))
        g += [box((0.06, 0.05, 0.13), "paint", (L / 2 - 0.03, s * (W / 2 - 0.13), z), c=c, bevel=0.01) for z in (0.45, 1.0, 1.6, 2.15)]
    return Prop(g, [((L, W, H), (0, 0, H / 2), 0)])


@lru_cache(None)
def pallet():
    g = [box((1.2, 0.095, 0.022), "planks", (0, y, 0.133), bevel=0.003, tint=0.8 + 0.1 * (i % 3)) for i, y in enumerate(np.linspace(-0.35, 0.35, 7))]
    g += [box((0.1, 0.8, 0.022), "planks", (x, 0, 0.111), bevel=0.0) for x in (-0.55, 0, 0.55)]
    g += [box((0.1, 0.1, 0.09), "planks", (x, y, 0.055), bevel=0.0) for x in (-0.55, 0, 0.55) for y in (-0.35, 0, 0.35)]
    return Prop(g, [((1.2, 0.8, 0.145), (0, 0, 0.0725), 0)], "wood")


@lru_cache(None)
def crate(sx=1.1, sy=1.1, sz=1.0, c="#8a6f4c", seed=0):
    """Framed timber crate with a cross brace."""
    w, t = 0.11, 0.028
    g = [box((sx - 0.04, sy - 0.04, sz - 0.02), "planks", (0, 0, sz / 2), c=c, bevel=0.0, drop="-z")]
    for a, L, D in ((0, sx, sy), (90, sy, sx)):
        for s in (0, 180):
            f = [box((L, t, w), "planks", (0, -D / 2, z), c="#9a7d57", bevel=0.005) for z in (w / 2, sz - w / 2)]
            f += [box((w, t, sz - 2 * w), "planks", (x, -D / 2, sz / 2), c="#9a7d57", bevel=0.005) for x in (-L / 2 + w / 2, L / 2 - w / 2)]
            h, ln = sz - 2 * w, math.hypot(L - 2 * w, sz - 2 * w)
            f.append(box((ln, t * 0.8, w * 0.8), "planks", (0, -D / 2 + 0.003, sz / 2), (0, -math.degrees(math.atan2(h, L - 2 * w)), 0), c="#937651", bevel=0.004))
            g += [x.at((0, 0, 0), (0, 0, a + s)) for x in f]
    return Prop(g, [((sx, sy, sz), (0, 0, sz / 2), 0)], "wood")


@lru_cache(None)
def case(sx=1.0, sy=0.55, sz=0.45, c=OLIVE):
    """Ribbed transport case with latches."""
    g = [box((sx, sy, sz * 0.66), "smooth", (0, 0, sz * 0.33 + 0.02), c=c, bevel=0.03, seg=2, taper=(1.0, 1.0)), box((sx * 1.01, sy * 1.015, sz * 0.3), "smooth", (0, 0, sz * 0.83 + 0.02), c=c, bevel=0.035, seg=2)]
    g += [box((0.07, sy + 0.03, sz * 0.58), "smooth", (x, 0, sz * 0.34 + 0.02), c=c, bevel=0.012) for x in (-sx * 0.36, -sx * 0.12, sx * 0.12, sx * 0.36)]
    g += [box((0.07, 0.03, 0.11), "steel", (x, -sy / 2 - 0.012, sz * 0.68), bevel=0.006) for x in (-sx * 0.25, sx * 0.25)]
    g += [pipe([(s * sx / 2, -0.09, sz * 0.5), (s * (sx / 2 + 0.045), -0.09, sz * 0.5), (s * (sx / 2 + 0.045), 0.09, sz * 0.5), (s * sx / 2, 0.09, sz * 0.5)], 0.011, "smooth", 6, 0.03, 2, c=DARK) for s in (-1, 1)]
    return Prop(g, [((sx, sy, sz + 0.02), (0, 0, sz / 2 + 0.01), 0)])


@lru_cache(None)
def barrel(c=NAVY):
    r, h = 0.292, 0.88
    p = [(0, 0.012), (r - 0.02, 0.012), (r, 0), (r + 0.006, 0.012), (r, 0.03)]
    for z in (0.29, 0.58):
        p += [(r, z - 0.03), (r + 0.014, z - 0.01), (r + 0.014, z + 0.01), (r, z + 0.03)]
    p += [(r, h - 0.03), (r + 0.006, h - 0.012), (r, h), (r - 0.02, h - 0.012), (0, h - 0.012)]
    g = [lathe(p, "paint", seg=20, c=c), cyl(0.035, 0.02, "steel", (0.17, 0, h - 0.002), seg=10), cyl(0.02, 0.016, "steel", (-0.18, 0.05, h - 0.004), seg=8)]
    return Prop(g, [((0.52, 0.52, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def jersey(L=3.0, c="#8d8c84"):
    """Concrete road barrier."""
    sec = [(0.30, 0), (0.30, 0.07), (0.17, 0.33), (0.105, 0.82), (-0.105, 0.82), (-0.17, 0.33), (-0.30, 0.07), (-0.30, 0)]
    g = [prism(sec, L, "concrete", bevel=0.014, c=c)]
    g += [box((0.34, 0.62, 0.09), "concrete", (x, 0, 0.046), c="#3c3c3a", bevel=0.0) for x in (-L * 0.28, L * 0.28)]
    g += [pipe([(x, 0, 0.80), (x, 0, 0.89), (x + 0.12, 0, 0.89), (x + 0.12, 0, 0.80)], 0.011, "rust", 6, 0.03, 2) for x in (-L * 0.25, L * 0.25)]
    return Prop(g, [((L, 0.30, 0.82), (0, 0, 0.41), 0)], "concrete")


@lru_cache(None)
def sandbags(L=2.4, rows=4, thick=2, seed=0):
    """Stacked sandbags, offset like brickwork."""
    rng = np.random.default_rng(seed)
    g = []
    n = max(1, round(L / 0.56))
    for r in range(rows):
        for k in range(thick):
            off = 0.14 if (r + k) % 2 else -0.14
            for i in range(n):
                x = (i - (n - 1) / 2) * L / n + off * 0.9
                s = 0.66 + rng.random() * 0.2
                g.append(blob((0.60, 0.33, 0.185), "canvas", (x + rng.normal() * 0.015, (k - (thick - 1) / 2) * 0.28, 0.075 + r * 0.147), (rng.normal() * 3, rng.normal() * 3, rng.normal() * 5), e=(0.55, 0.62), seg=(10, 5), noise=0.018, seed=int(rng.integers(1e6)), c=["#8d8266", "#80775e", "#948a70"][int(rng.integers(3))]))
    h = rows * 0.147 + 0.03
    return Prop(g, [((L + 0.15, 0.3 * thick, h), (0, 0, h / 2), 0)], "dirt")


@lru_cache(None)
def cone():
    g = [box((0.3, 0.3, 0.03), "smooth", (0, 0, 0.015), c=DARK, bevel=0.008, drop="-z"), lathe([(0.115, 0.03), (0.075, 0.24)], "smooth", seg=14, c="#c0471c"), lathe([(0.0755, 0.24), (0.056, 0.36)], "smooth", seg=14, c=WHITE), lathe([(0.0562, 0.36), (0.03, 0.52), (0, 0.52)], "smooth", seg=14, c="#c0471c")]
    return Prop(g, [])


@lru_cache(None)
def tyres(n=4, seed=0):
    rng = np.random.default_rng(seed)
    p = [(0.30, 0.03), (0.44, 0.0), (0.50, 0.04), (0.515, 0.13), (0.50, 0.22), (0.44, 0.26), (0.30, 0.23), (0.27, 0.13), (0.30, 0.03)]
    g = [lathe(p, "rubber", (rng.normal() * 0.03, rng.normal() * 0.03, i * 0.25), (0, 0, rng.random() * 360), seg=18) for i in range(n)]
    return Prop(g, [((0.85, 0.85, n * 0.25), (0, 0, n * 0.125), 0)], "rubber")


@lru_cache(None)
def reel(c=ORANGE):
    """Wooden cable drum standing on its rim."""
    R = 0.62
    g = [lathe([(0, -0.02), (R, -0.02), (R, 0.02), (0, 0.02)], "planks", (0, y, R), (90, 0, 0), seg=24) for y in (-0.32, 0.32)]
    prof = [(0.28, -0.3)]
    for i in range(8):
        z = -0.3 + i * 0.075
        prof += [(0.44, z + 0.004), (0.465, z + 0.0375), (0.44, z + 0.071)]
    g.append(lathe(prof + [(0.28, 0.3)], "smooth", (0, 0, R), (90, 0, 0), seg=20, c=c))
    g += [cyl(0.05, 0.7, "steel", (0, 0, R), (90, 0, 0), seg=10)]
    return Prop(g, [((1.1, 0.7, 1.2), (0, 0, 0.62), 0)], "wood")


@lru_cache(None)
def tarp(L=2.6, W=1.7, H=1.35, c=OLIVE, seed=1):
    """Cargo under a lashed tarpaulin."""
    rng = np.random.default_rng(seed)
    ph = rng.random(6) * 6.3
    nx, ny = 22, 16
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1
            ex, ey = max(0, abs(u) - 0.66) / 0.34, max(0, abs(v) - 0.6) / 0.4
            x = math.copysign(min(abs(u) / 0.66, 1) * L / 2 + ex * 0.10, u)
            y = math.copysign(min(abs(v) / 0.6, 1) * W / 2 + ey * 0.10, v)
            drop = max(ex, ey)
            fold = (math.sin(x * 7 + ph[0]) * 0.5 + math.sin(y * 9 + ph[1]) * 0.5 + math.sin((x + y) * 13 + ph[2]) * 0.3)
            z = H + 0.05 * math.sin(x * 2.2 + ph[3]) * math.cos(y * 2.9 + ph[4]) - 0.03 * (abs(u) * 1.2) ** 3
            z = z * (1 - drop) + 0.02
            k = 1 + 0.045 * fold * min(1, drop * 2)
            vs.append(bm.verts.new((x * k, y * k, max(0.015, z + 0.02 * fold * (drop < 1)))))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            bm.faces.new((vs[a], vs[a + 1], vs[a + nx + 2], vs[a + nx + 1]))
    uv = {}
    for f in bm.faces:
        for l in f.loops:
            uv[l] = (l.vert.co.x + l.vert.co.z * (0.5 if abs(l.vert.co.x) > L / 2 else 0), l.vert.co.y + l.vert.co.z * 0.5)
    g = [_emit(bm, "canvas", uv=lambda f, l: uv[l], tint=T("canvas", c))]
    for x in (-L * 0.25, L * 0.25):
        g.append(sweep([(x, -W / 2 - 0.10, 0.05), (x, -W / 2 - 0.05, H * 0.9), (x, -W * 0.44, H + 0.05), (x, 0, H + 0.085), (x, W * 0.44, H + 0.05), (x, W / 2 + 0.05, H * 0.9), (x, W / 2 + 0.10, 0.05)], rect(0.05, 0.014), "smooth", c="#3a3c38"))
    return Prop(g, [((L + 0.05, W + 0.05, H), (0, 0, H / 2), 0)], "fabric")


@lru_cache(None)
def gas_bottles(n=3):
    cs = ("#49606c", "#7c3328", "#5c6a4c", "#8b8a80")
    g = []
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.27
        g += [lathe([(0, 0), (0.105, 0), (0.115, 0.02), (0.115, 1.22), (0.09, 1.34), (0.045, 1.39), (0.035, 1.46), (0, 1.46)], "paint", (x, 0, 0), seg=14, c=cs[i % 4]), cyl(0.05, 0.11, "steel", (x, 0, 1.49), seg=10)]
    w = n * 0.27 + 0.06
    g += [box((w, 0.03, 0.05), "steel", (0, 0.15, z), bevel=0.004) for z in (0.4, 1.1)] + [rod((-w / 2, -0.12, z), (w / 2, -0.12, z), 0.008, "steel") for z in (0.5, 1.05)]
    g += [box((0.04, 0.04, 1.3), "steel", (s * w / 2, 0.15, 0.65), bevel=0.004) for s in (-1, 1)]
    return Prop(g, [((w, 0.34, 1.5), (0, 0.02, 0.75), 0)])


# ---------------------------------------------------------------- services

@lru_cache(None)
def ac_unit(c="#7f8684"):
    """Roof or wall condenser with a fan."""
    g = [box((1.1, 0.5, 0.9), "paint", (0, 0, 0.52), c=c, bevel=0.018), box((0.06, 0.52, 0.07), "steel", (-0.4, 0, 0.035), bevel=0.004), box((0.06, 0.52, 0.07), "steel", (0.4, 0, 0.035), bevel=0.004)]
    g += [lathe([(0.37, -0.02), (0.40, 0), (0.40, 0.05), (0.37, 0.05), (0.36, 0)], "paint", (-0.14, -0.25, 0.54), (90, 0, 0), seg=20, c=DARK), cyl(0.36, 0.01, "smooth", (-0.14, -0.252, 0.54), (90, 0, 0), seg=20, c="#0d0e0f")]
    g += [lathe([(r - 0.006, 0), (r + 0.006, 0), (r + 0.006, 0.012), (r - 0.006, 0.012)], "steel", (-0.14, -0.285, 0.54), (90, 0, 0), seg=18) for r in (0.1, 0.19, 0.28)]
    g += [box((0.72, 0.014, 0.018), "steel", (-0.14, -0.285, 0.54), (0, a, 0), bevel=0) for a in (0, 60, 120)]
    g += [box((0.24, 0.012, 0.03), "paint", (0.40, -0.255, 0.3 + i * 0.07), (25, 0, 0), c=c, bevel=0) for i in range(8)]
    g.append(pipe([(0.55, 0.1, 0.3), (0.68, 0.1, 0.3), (0.68, 0.1, 0.0)], 0.02, "rubber", 6, 0.05, 3))
    return Prop(g, [((1.1, 0.5, 0.97), (0, 0, 0.485), 0)])


def duct(path, w=0.45, h=0.35, c="#8b9192"):
    """Square air duct with flanged joints; path in metres."""
    g = [sweep(rounded(path, w * 0.7, 3) if len(path) > 2 else path, rect(w, h, 0.01), "steel", c=c)]
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        for k in range(1, int(L / 1.5) + 1):
            p = a + (b - a) * k * 1.5 / L
            if min(np.linalg.norm(p - a), np.linalg.norm(p - b)) > w * 0.7:
                u = (b - a) / L
                g.append(sweep([p - u * 0.018, p + u * 0.018], rect(w + 0.05, h + 0.05), "steel", c=c))
    return merge(g)


def piping(path, r=0.07, c="#6e7476", mat="paint", flange=2.0, seg=10, bend=None):
    """Round pipe with flanges at regular distances."""
    g = [pipe(path, r, mat, seg, bend or r * 2.4, 4, c=c)]
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        for k in range(1, int(L / flange) + 1):
            p = a + (b - a) * (k - 0.5) * flange / L
            u = (b - a) / L
            g.append(sweep([p - u * 0.022, p + u * 0.022], circle(r * 1.42, seg), mat, c=c))
    return merge(g)


def tray(a, b, w=0.4, cables=5, seed=0):
    """Ladder cable tray with sagging cables between two points at the same height."""
    rng = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    u = (b - a) / L
    n = np.array([-u[1], u[0], 0])
    g = [sweep([a + n * s * w / 2, b + n * s * w / 2], rect(0.018, 0.07), "steel") for s in (-1, 1)]
    g += [sweep([a + u * x - n * w / 2, a + u * x + n * w / 2], rect(0.03, 0.012), "steel", caps=False) for x in np.arange(0.15, L, 0.45)]
    for i in range(cables):
        off = (i - (cables - 1) / 2) * w * 0.8 / max(cables - 1, 1)
        r = 0.011 + rng.random() * 0.012
        pts = [a + u * L * t + n * (off + rng.normal() * 0.014) + np.array([0, 0, 0.016 + r + rng.random() * 0.012]) for t in np.linspace(0, 1, max(2, int(L / 1.0)))]
        g.append(sweep(pts, circle(r, 5), "rubber", caps=False, c=["#15171a", "#15171a", "#57221a", "#263845"][int(rng.integers(4))]))
    return merge(g)


@lru_cache(None)
def cabinet(w=0.8, h=1.9, d=0.45, c="#69726f", doors=1):
    """Electrical cabinet with hinges, handle, vent slots and plinth."""
    g = [box((w, d, h - 0.08), "paint", (0, 0, h / 2 + 0.04), c=c, bevel=0.012), box((w - 0.06, d - 0.05, 0.08), "smooth", (0, 0, 0.04), c=DARK, bevel=0)]
    dw = w / doors
    for i in range(doors):
        x = -w / 2 + dw * (i + 0.5)
        g += [box((dw - 0.03, 0.022, h - 0.16), "paint", (x, -d / 2 - 0.008, h / 2 + 0.04), c=c, bevel=0.008), box((0.03, 0.035, 0.16), "steel", (x + dw * 0.38, -d / 2 - 0.03, h * 0.55), bevel=0.008)]
        g += [box((0.02, 0.03, 0.09), "steel", (x - dw / 2 + 0.018, -d / 2 - 0.015, z), bevel=0.003) for z in (h * 0.2, h * 0.85)]
        g += [box((dw * 0.6, 0.02, 0.012), "smooth", (x, -d / 2 - 0.016, h * 0.14 + k * 0.03), c="#101214", bevel=0) for k in range(5)]
    return Prop(g, [((w, d, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def rack(seed=0, lit="#39c8ff"):
    """Server rack with blades, status lights and cables."""
    rng = np.random.default_rng(seed)
    w, d, h = 0.62, 0.9, 2.05
    g = [box((w, d, h), "smooth", (0, 0, h / 2), c="#17191c", bevel=0.012, drop="-z")]
    z = 0.12
    while z < h - 0.16:
        u = [0.045, 0.045, 0.09, 0.135][int(rng.integers(4))]
        g.append(box((w - 0.09, 0.02, u - 0.008), "smooth", (0, -d / 2 - 0.006, z + u / 2), c=["#2b3034", "#3b4146", "#212528"][int(rng.integers(3))], bevel=0.003))
        for k in range(int(rng.integers(2, 7))):
            col, gl = (("#37ff8a", 5), (lit, 5), ("#ffab3d", 4))[int(rng.integers(3))]
            g.append(box((0.011, 0.006, 0.007), f"smooth:glow={gl}", (-w / 2 + 0.08 + k * 0.022, -d / 2 - 0.018, z + u / 2), c=col, bevel=0))
        if u > 0.08:
            g += [box((0.028, 0.012, u - 0.03), "steel", (w * (0.05 + k * 0.055), -d / 2 - 0.016, z + u / 2), c="#50565a", bevel=0) for k in range(6)]
        z += u
    g += [box((0.03, 0.03, h - 0.1), "steel", (s * (w / 2 - 0.022), -d / 2 - 0.012, h / 2), c="#3a3f43", bevel=0.003) for s in (-1, 1)]
    return Prop(g, [((w, d, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def generator(c="#6e6a3c"):
    """Skid-mounted diesel generator."""
    g = [box((2.3, 1.0, 0.95), "paint", (0, 0, 0.72), c=c, bevel=0.035, seg=2), box((2.5, 1.06, 0.12), "steel", (0, 0, 0.14), c="#33373a", bevel=0.01)]
    g += [box((2.42, 0.14, 0.10), "steel", (0, s * 0.42, 0.05), c="#2a2d30", bevel=0.0) for s in (-1, 1)]
    g += [box((0.62, 0.02, 0.62), "paint", (x, -0.505, 0.74), c=c, bevel=0.008) for x in (-0.76, 0.0, 0.76)]
    g += [box((0.5, 0.03, 0.02), "smooth", (x, -0.52, 0.56 + k * 0.05), (30, 0, 0), c="#14171a", bevel=0) for x in (-0.76, 0.76) for k in range(8)]
    g += [cyl(0.055, 0.5, "rust", (0.8, 0.2, 1.42), seg=12), cyl(0.07, 0.22, "rust", (0.8, 0.2, 1.34), seg=12), box((0.13, 0.13, 0.015), "rust", (0.8, 0.2, 1.68), (0, 25, 0), bevel=0)]
    g += [box((0.34, 0.03, 0.24), "smooth", (0, -0.52, 0.82), c="#1b1e21", bevel=0.006), box((0.13, 0.008, 0.07), "smooth:glow=2.2", (-0.06, -0.538, 0.86), c="#58e6b0", bevel=0)]
    g += [cyl(0.016, 0.02, "smooth:glow=5", (0.10, -0.54, 0.86), (90, 0, 0), seg=8, c="#ff5a3a"), box((0.12, 0.2, 0.06), "steel", (-0.9, 0, 1.22), bevel=0.01)]
    return Prop(g, [((2.45, 1.06, 1.22), (0, 0, 0.61), 0)])


@lru_cache(None)
def light_tower(c="#b08a2a"):
    """Trailer-mounted floodlight mast. Lamps sit at 4.6 m facing -Y."""
    g = [box((1.5, 0.9, 0.6), "paint", (0, 0, 0.72), c=c, bevel=0.03, seg=2), box((1.9, 0.07, 0.08), "steel", (0, -0.36, 0.38), c="#2c2f32", bevel=0.005), box((1.9, 0.07, 0.08), "steel", (0, 0.36, 0.38), c="#2c2f32", bevel=0.005), beam((0.9, 0, 0.38), (1.9, 0, 0.34), 0.07, 0.07, "steel", "#2c2f32")]
    for s in (-1, 1):
        g += [lathe([(0.0, -0.09), (0.17, -0.09), (0.18, -0.07), (0.30, -0.1), (0.33, -0.05), (0.33, 0.05), (0.30, 0.1), (0.18, 0.07), (0.17, 0.09), (0, 0.09)], "rubber", (0, s * 0.56, 0.33), (90, 0, 0), seg=18)]
        g += [beam((s * 0.7, -0.45, 0.4), (s * 0.95, -0.95, 0.04), 0.05, 0.05, "steel"), beam((s * 0.7, 0.45, 0.4), (s * 0.95, 0.95, 0.04), 0.05, 0.05, "steel")]
        g += [cyl(0.09, 0.03, "steel", (s * 0.95, y, 0.02), seg=10) for y in (-0.95, 0.95)]
    g += [box((0.13, 0.13, 2.4), "steel", (-0.3, 0, 2.1), bevel=0.01, axes="z"), box((0.10, 0.10, 2.2), "steel", (-0.3, 0, 3.4), bevel=0.01, axes="z"), beam((-1.05, 0, 4.5), (0.45, 0, 4.5), 0.07, 0.07, "steel")]
    for x in (-0.95, -0.52, -0.08, 0.35):
        g += [box((0.36, 0.15, 0.28), "smooth", (x, -0.10, 4.6), (-28, 0, 0), c="#24282b", bevel=0.012), box((0.31, 0.01, 0.23), "smooth:glow=22", (x, -0.172, 4.56), (-28, 0, 0), c="#eef4ff", bevel=0)]
    g += [box((0.5, 0.012, 0.03), "smooth", (0.3, -0.455, 0.6 + k * 0.05), c="#141618", bevel=0) for k in range(7)]
    return Prop(g, [((1.9, 1.15, 1.02), (0, 0, 0.51), 0), ((0.14, 0.14, 3.5), (-0.3, 0, 2.75), 0)])


@lru_cache(None)
def post_lamp(h=6.2, arm=1.5, color="#ffb057", glow=26):
    """Street lamp: the head hangs at (0, -arm, h)."""
    g = [lathe([(0, 0), (0.17, 0), (0.17, 0.05), (0.10, 0.10), (0.085, 1.1), (0.055, h - 0.3), (0.05, h)], "steel", seg=12, c="#5b6164"), box((0.14, 0.05, 0.3), "steel", (0, -0.08, 0.7), c="#4b5154", bevel=0.008)]
    g += [pipe([(0, 0, h - 0.1), (0, 0, h + 0.3), (0, -arm + 0.2, h + 0.18)], 0.035, "steel", 8, 0.5, 6, c="#5b6164")]
    g += [box((0.26, 0.62, 0.12), "smooth", (0, -arm, h + 0.14), (4, 0, 0), c="#3b4043", bevel=0.03, seg=2, taper=(0.6, 0.85)), box((0.19, 0.46, 0.02), f"smooth:glow={glow}", (0, -arm, h + 0.072), (4, 0, 0), c=color, bevel=0)]
    return Prop(g, [((0.22, 0.22, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def bulkhead(color="#ffd9a0", glow=14):
    """Caged wall lamp; the wall is at y = 0."""
    g = [lathe([(0, 0), (0.13, 0), (0.135, 0.03), (0.105, 0.05), (0, 0.05)], "paint", (0, 0, 0), (90, 0, 0), seg=14, c="#3c4244"), lathe([(0.095, 0.05), (0.09, 0.10), (0.055, 0.135), (0, 0.145)], f"smooth:glow={glow}", (0, 0, 0), (90, 0, 0), seg=14, c=color)]
    g += [sweep([(math.cos(a) * 0.115, -0.05, math.sin(a) * 0.115), (math.cos(a) * 0.105, -0.12, math.sin(a) * 0.105), (0, -0.165, 0)], circle(0.006, 4), "steel", caps=False, up=(0.3, 0.2, 1)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
    return Prop(g)


@lru_cache(None)
def tube(L=1.25, color="#e4fff2", glow=16, n=2):
    """Fluorescent batten, hanging with its face down; top at z = 0."""
    g = [box((L + 0.06, 0.20, 0.055), "smooth", (0, 0, -0.03), c="#b9bcb8", bevel=0.01, taper=(1, 0.6))]
    g += [cyl(0.014, L - 0.06, f"smooth:glow={glow}", (0, (i - (n - 1) / 2) * 0.10, -0.072), (0, 90, 0), seg=6, c=color, caps=False) for i in range(n)]
    g += [box((0.03, 0.17, 0.05), "smooth", (s * L / 2, 0, -0.07), c="#8e918e", bevel=0.005) for s in (-1, 1)]
    return Prop(g)


@lru_cache(None)
def highbay(color="#fff0d2", glow=22, drop=0.8):
    """Industrial bell lamp on a rod; fixed at z = 0."""
    g = [cyl(0.012, drop, "steel", (0, 0, -drop / 2), seg=6), cyl(0.085, 0.22, "paint", (0, 0, -drop - 0.10), seg=12, c="#4a4f51", bevel=0.012)]
    g += [lathe([(0.27, -0.24), (0.265, -0.22), (0.17, -0.08), (0.08, 0)], "paint", (0, 0, -drop - 0.2), seg=18, c="#4a4f51"), lathe([(0.0, -0.13), (0.16, -0.14), (0.255, -0.235)], f"smooth:glow={glow}", (0, 0, -drop - 0.2), seg=18, c=color).at((0, 0, 0))]
    g[-1].flip()
    return Prop(g)


@lru_cache(None)
def flood(color="#e9f2ff", glow=24):
    """Wall or mast floodlight looking along -Y and down."""
    g = [box((0.5, 0.16, 0.36), "smooth", (0, -0.16, 0), (-35, 0, 0), c="#2a2e31", bevel=0.015), box((0.44, 0.012, 0.30), f"smooth:glow={glow}", (0, -0.232, -0.048), (-35, 0, 0), c=color, bevel=0)]
    g += [box((0.46, 0.02, 0.02), "smooth", (0, -0.07 - 0.0 * k, 0.10 - k * 0.05), (-35, 0, 0), c="#1a1d1f", bevel=0) for k in range(4)]
    g += [pipe([(s * 0.27, 0.02, 0), (s * 0.27, -0.16, 0)], 0.014, "steel", 6) for s in (-1, 1)] + [box((0.6, 0.03, 0.06), "steel", (0, 0.015, 0), bevel=0.005)]
    return Prop(g)


@lru_cache(None)
def beacon(color="#ff4a28"):
    g = [cyl(0.07, 0.05, "smooth", (0, 0, 0.025), seg=12, c=DARK, bevel=0.008), lathe([(0.055, 0.05), (0.055, 0.11), (0.035, 0.15), (0, 0.16)], "smooth:glow=20", seg=12, c=color)]
    return Prop(g)


# ---------------------------------------------------------------- rooms

@lru_cache(None)
def desk(w=1.5, d=0.72, c="#9a9482"):
    g = [box((w, d, 0.035), "smooth", (0, 0, 0.735), c=c, bevel=0.008), box((w - 0.1, 0.02, 0.38), "paint", (0, d / 2 - 0.06, 0.52), c="#4e5557", bevel=0.004)]
    g += [box((0.045, d - 0.08, 0.70), "paint", (s * (w / 2 - 0.05), 0, 0.36), c="#4e5557", bevel=0.006) for s in (-1, 1)]
    g += [box((0.42, d - 0.12, 0.58), "paint", (w / 2 - 0.30, 0, 0.42), c="#5b6365", bevel=0.008)]
    g += [box((0.39, 0.018, 0.17), "paint", (w / 2 - 0.30, -d / 2 + 0.055, 0.23 + k * 0.185), c="#6b7375", bevel=0.006) for k in range(3)] + [box((0.13, 0.025, 0.016), "steel", (w / 2 - 0.30, -d / 2 + 0.036, 0.28 + k * 0.185), bevel=0.003) for k in range(3)]
    return Prop(g, [((w, d, 0.75), (0, 0, 0.375), 0)], "wood")


@lru_cache(None)
def monitor(w=0.54, h=0.33):
    """Screen face is at y = -0.03, centred 0.30 above the desk; put a screen decal on it."""
    g = [box((w, 0.035, h), "smooth", (0, 0, 0.30), c="#17191b", bevel=0.008), box((0.2, 0.03, 0.2), "smooth", (0, 0.03, 0.22), c="#202326", bevel=0.01), box((0.24, 0.17, 0.014), "smooth", (0, 0.02, 0.007), c="#202326", bevel=0.005)]
    return Prop(g)


@lru_cache(None)
def keyboard():
    g = [box((0.42, 0.14, 0.02), "smooth", (0, 0, 0.012), (3, 0, 0), c="#24272a", bevel=0.005)]
    g += [box((0.37, 0.018, 0.008), "smooth", (0, -0.045 + k * 0.023, 0.025 + k * 0.001), c="#3b3f43", bevel=0.002) for k in range(5)]
    g += [blob((0.06, 0.10, 0.035), "smooth", (0.29, 0, 0.012), seg=(8, 4), c="#24272a")]
    return Prop(g)


@lru_cache(None)
def chair(c="#2b3338"):
    g = [box((0.46, 0.44, 0.07), "canvas", (0, 0, 0.47), c=c, bevel=0.03, seg=2), box((0.42, 0.06, 0.48), "canvas", (0, 0.23, 0.80), (-8, 0, 0), c=c, bevel=0.028, seg=2), box((0.06, 0.03, 0.34), "smooth", (0, 0.24, 0.56), (-8, 0, 0), c=DARK, bevel=0.005), cyl(0.026, 0.3, "steel", (0, 0, 0.29), seg=8)]
    for k in range(5):
        a = k * 72 + 18
        g += [box((0.3, 0.045, 0.03), "smooth", (0.15, 0, 0.10), (0, 5, 0), c=DARK, bevel=0.006).at((0, 0, 0), (0, 0, a)), cyl(0.028, 0.03, "rubber", (0.29, 0, 0.03), (90, 0, 0), seg=8).at((0, 0, 0), (0, 0, a))]
    return Prop(g, [((0.48, 0.48, 0.5), (0, 0, 0.25), 0)], "fabric")


@lru_cache(None)
def lockers(n=3, c="#55666a", seed=0):
    rng = np.random.default_rng(seed)
    w, d, h = 0.38, 0.5, 1.85
    g = []
    for i in range(n):
        x = (i - (n - 1) / 2) * w
        g += [box((w - 0.004, d, h), "paint", (x, 0, h / 2), c=c, bevel=0.004, drop="-z")]
        a = -35 if rng.random() < 0.2 else 0
        door = [box((w - 0.03, 0.02, h - 0.1), "paint", (w / 2 - 0.015, 0, h / 2), c=c, bevel=0.006), box((0.02, 0.03, 0.12), "steel", (w - 0.07, -0.02, h * 0.55), bevel=0.004)] + [box((w * 0.5, 0.008, 0.012), "smooth", (w / 2, -0.012, h * 0.84 + k * 0.032), c="#0f1113", bevel=0) for k in range(4)]
        g += [p.at((x - w / 2 + 0.01, -d / 2 - 0.012, 0), (0, 0, a)) for p in door]
        if a:
            g.append(box((w - 0.05, 0.01, h - 0.14), "smooth", (x, -d / 2 - 0.002, h / 2), c="#0c0d0e", bevel=0))
    return Prop(g, [((w * n, d, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def shelf(w=1.8, d=0.5, h=2.0, seed=0, stock=True):
    """Steel shelving loaded with boxes and cans."""
    rng = np.random.default_rng(seed)
    g = [box((0.04, 0.04, h), "paint", (x, y, h / 2), c="#39484f", bevel=0.0) for x in (-w / 2 + 0.02, w / 2 - 0.02) for y in (-d / 2 + 0.02, d / 2 - 0.02)]
    lv = [0.12, 0.62, 1.12, 1.62]
    g += [box((w - 0.02, d - 0.02, 0.035), "paint", (0, 0, z), c="#566269", bevel=0.004) for z in lv] + [beam((-w / 2, d / 2, 0.15), (w / 2, d / 2, h - 0.1), 0.01, 0.03, "steel"), beam((w / 2, d / 2, 0.15), (-w / 2, d / 2, h - 0.1), 0.01, 0.03, "steel")]
    for z in lv if stock else ():
        x = -w / 2 + 0.08
        while x < w / 2 - 0.15:
            k = rng.random()
            bw = rng.uniform(0.16, 0.42)
            if x + bw > w / 2 - 0.05:
                break
            if k < 0.62:
                bh = rng.uniform(0.14, 0.36)
                g.append(box((bw, d * rng.uniform(0.6, 0.85), bh), ["smooth", "canvas", "paint"][int(rng.integers(3))], (x + bw / 2, rng.normal() * 0.02, z + 0.018 + bh / 2), (0, 0, rng.normal() * 3), c=["#7b6848", "#4b5139", "#55616a", "#6d3524", "#8b8778", "#2b3135"][int(rng.integers(6))], bevel=0.008))
            elif k < 0.86:
                r = rng.uniform(0.07, 0.11)
                hh = rng.uniform(0.16, 0.26)
                g.append(cyl(r, hh, "paint", (x + r, 0, z + 0.018 + hh / 2), seg=12, c=["#8b8a80", "#7c3328", "#365058", "#a5832c"][int(rng.integers(4))], bevel=0.008))
                bw = r * 2
            x += bw + rng.uniform(0.02, 0.12)
    return Prop(g, [((w, d, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def workbench(w=2.2, c="#4d5a5f", seed=0):
    rng = np.random.default_rng(seed)
    d = 0.75
    g = [box((w, d, 0.06), "planks", (0, 0, 0.89), bevel=0.008)]
    g += [box((0.07, 0.07, 0.86), "paint", (x, y, 0.43), c=c, bevel=0.006) for x in (-w / 2 + 0.06, w / 2 - 0.06) for y in (-d / 2 + 0.06, d / 2 - 0.06)]
    g += [box((w - 0.16, d - 0.12, 0.03), "paint", (0, 0, 0.22), c=c, bevel=0.004), box((0.55, d - 0.1, 0.42), "paint", (w / 2 - 0.4, 0, 0.64), c=c, bevel=0.008)]
    g += [box((0.5, 0.02, 0.18), "paint", (w / 2 - 0.4, -d / 2 + 0.04, 0.54 + k * 0.2), c=RED, bevel=0.006) for k in range(2)] + [box((0.2, 0.03, 0.018), "steel", (w / 2 - 0.4, -d / 2 + 0.02, 0.59 + k * 0.2), bevel=0.004) for k in range(2)]
    g += [box((w, 0.03, 0.7), "paint", (0, d / 2 - 0.02, 1.27), c="#5e6a6e", bevel=0.006)]
    for k in range(9):  # tools on the board
        x = -w / 2 + 0.16 + k * (w - 0.3) / 8
        L = rng.uniform(0.16, 0.34)
        g += [box((0.022, 0.014, L), "steel", (x, d / 2 - 0.045, 1.5 - L / 2), (0, rng.normal() * 3, 0), bevel=0.003), box((0.06, 0.018, 0.05), ["steel", "smooth"][k % 2], (x, d / 2 - 0.047, 1.5 - (L if k % 3 else 0)), c="#8d3222" if k % 2 else None, bevel=0.005)]
    g += [box((0.16, 0.22, 0.12), "paint", (-w / 2 + 0.28, -d / 2 + 0.16, 0.98), c="#375061", bevel=0.01), cyl(0.014, 0.3, "steel", (-w / 2 + 0.28, -d / 2 + 0.02, 0.99), (0, 90, 0), seg=6), box((0.14, 0.06, 0.07), "steel", (-w / 2 + 0.28, -d / 2 + 0.02, 1.06), bevel=0.01)]
    g += [cyl(0.055, 0.14, "paint", (0.1 + i * 0.16, 0.16, 0.99), seg=12, c=["#a5832c", "#7c3328", "#8b8a80"][i], bevel=0.006) for i in range(3)]
    return Prop(g, [((w, d, 0.92), (0, 0, 0.46), 0), ((w, 0.05, 0.75), (0, d / 2 - 0.03, 1.27), 0)], "wood")


@lru_cache(None)
def tool_cart(c=RED):
    g = [box((0.72, 0.46, 0.78), "paint", (0, 0, 0.52), c=c, bevel=0.015), box((0.74, 0.48, 0.03), "rubber", (0, 0, 0.925), bevel=0.005)]
    g += [box((0.66, 0.018, 0.1), "paint", (0, -0.235, 0.21 + k * 0.125), c=c, bevel=0.006) for k in range(6)] + [box((0.6, 0.022, 0.014), "steel", (0, -0.25, 0.25 + k * 0.125), bevel=0.003) for k in range(6)]
    g += [cyl(0.055, 0.035, "rubber", (x, y, 0.06), (90, 0, 0), seg=12) for x in (-0.28, 0.28) for y in (-0.17, 0.17)] + [pipe([(0.36, -0.18, 0.86), (0.46, -0.18, 0.9), (0.46, 0.18, 0.9), (0.36, 0.18, 0.86)], 0.013, "steel", 6, 0.04, 2)]
    return Prop(g, [((0.72, 0.46, 0.94), (0, 0, 0.47), 0)])


@lru_cache(None)
def table(w=2.6, d=1.1, c="#6a6558"):
    g = [box((w, d, 0.045), "planks", (0, 0, 0.74), c=c, bevel=0.01)] + [box((0.07, 0.07, 0.72), "steel", (x, y, 0.36), c="#33383b", bevel=0.005) for x in (-w / 2 + 0.12, w / 2 - 0.12) for y in (-d / 2 + 0.12, d / 2 - 0.12)]
    g += [box((w - 0.24, 0.04, 0.06), "steel", (0, y, 0.69), c="#33383b", bevel=0) for y in (-d / 2 + 0.12, d / 2 - 0.12)]
    return Prop(g, [((w, d, 0.76), (0, 0, 0.38), 0)], "wood")


@lru_cache(None)
def bunk(c=OLIVE):
    g = [box((0.05, 0.05, 1.75), "paint", (x, y, 0.875), c="#5c6568", bevel=0.004) for x in (-0.97, 0.97) for y in (-0.42, 0.42)]
    for z in (0.42, 1.28):
        g += [box((1.94, 0.04, 0.06), "paint", (0, y, z), c="#5c6568", bevel=0.004) for y in (-0.42, 0.42)] + [box((1.86, 0.80, 0.13), "canvas", (0, 0, z + 0.07), c=c, bevel=0.05, seg=2), blob((0.34, 0.62, 0.13), "canvas", (-0.74, 0, z + 0.17), e=(0.5, 0.5), seg=(12, 6), c="#a7a491"), box((0.9, 0.84, 0.06), "canvas", (0.45, 0, z + 0.14), c="#4c5661", bevel=0.025, seg=2)]
    g += [cyl(0.014, 0.8, "steel", (0.99, 0, 0.6 + k * 0.28), (90, 0, 0), seg=6) for k in range(3)]
    return Prop(g, [((2.0, 0.9, 0.62), (0, 0, 0.31), 0), ((2.0, 0.9, 0.24), (0, 0, 1.38), 0)], "fabric")


@lru_cache(None)
def extinguisher():
    return Prop([lathe([(0, 0.02), (0.07, 0.02), (0.075, 0.04), (0.075, 0.4), (0.05, 0.47), (0.02, 0.5), (0, 0.5)], "paint", (0, -0.1, 0), seg=12, c="#9d2318"), box((0.1, 0.03, 0.03), "smooth", (0.01, -0.1, 0.52), c=DARK, bevel=0.005), pipe([(0.02, -0.1, 0.5), (0.12, -0.1, 0.46), (0.1, -0.1, 0.2)], 0.011, "rubber", 6, 0.05, 3), box((0.2, 0.01, 0.2), "steel", (0, -0.005, 0.3), bevel=0)])


@lru_cache(None)
def vending(c="#26516a", glow="#9fdcff"):
    """Supply dispenser with a lit front."""
    g = [box((0.95, 0.75, 1.9), "paint", (0, 0, 0.95), c=c, bevel=0.03, seg=2), box((0.62, 0.02, 1.15), "smooth:glow=2.4", (-0.11, -0.38, 1.15), c=glow, bevel=0), box((0.66, 0.03, 0.05), "steel", (-0.11, -0.385, 1.75), bevel=0.005), box((0.5, 0.05, 0.16), "smooth", (-0.11, -0.37, 0.34), c=DARK, bevel=0.01)]
    g += [box((0.6, 0.06, 0.02), "steel", (-0.11, -0.36, 0.72 + k * 0.25), bevel=0) for k in range(5)] + [cyl(0.032, 0.11, "smooth", (-0.36 + i * 0.1, -0.35, 0.79 + k * 0.25), seg=8, c=["#b0482a", "#3d7d8c", "#b59a3b"][(i + k) % 3]) for i in range(6) for k in range(4)]
    g += [box((0.16, 0.02, 0.3), "smooth", (0.34, -0.385, 1.2), c=DARK, bevel=0.004), box((0.1, 0.01, 0.06), "smooth:glow=5", (0.34, -0.398, 1.28), c="#ffb54a", bevel=0)]
    return Prop(g, [((0.95, 0.78, 1.9), (0, 0, 0.95), 0)])


# ---------------------------------------------------------------- building parts

def door_frame(w, h, t, c="#4a5154"):
    """Steel frame around an opening in a wall along X; centred at x = 0."""
    g = [box((0.07, t + 0.06, h + 0.035), "paint", (s * (w / 2 + 0.0), 0, (h + 0.035) / 2), c=c, bevel=0.008, drop="-z") for s in (-1, 1)]
    return merge(g + [box((w - 0.07, t + 0.06, 0.07), "paint", (0, 0, h), c=c, bevel=0.008)])


def door_leaf(w=0.95, h=2.1, c="#55666a", window=False):
    """Hinged at x = 0, extends to +x; face towards -y."""
    g = [box((w, 0.045, h), "paint", (w / 2, 0, h / 2 + 0.01), c=c, bevel=0.006), box((w * 0.78, 0.055, 0.28), "steel", (w / 2, 0, 0.2), bevel=0.004)]
    g += [pipe([(w - 0.09, s * 0.02, 1.0), (w - 0.09, s * 0.075, 1.0), (w - 0.21, s * 0.075, 1.0)], 0.011, "steel", 6, 0.02, 2) for s in (-1, 1)]
    if window:
        g.append(box((w * 0.34, 0.052, 0.5), "smooth:glow=0.25", (w * 0.55, 0, h * 0.74), c="#b9d4dc", bevel=0))
    return merge(g)


def window_frame(w, h, t=0.2, nx=2, nz=1, c="#39424a"):
    """Frame and mullions for an opening w x h; bottom centre at the origin."""
    b = 0.06
    g = [box((w, t * 0.7, b), "paint", (0, 0, z), c=c, bevel=0.006) for z in (b / 2, h - b / 2)] + [box((b, t * 0.7, h - 2 * b), "paint", (x, 0, h / 2), c=c, bevel=0.006) for x in (-w / 2 + b / 2, w / 2 - b / 2)]
    g += [box((0.045, t * 0.5, h - 2 * b), "paint", (-w / 2 + w * i / nx, 0, h / 2), c=c, bevel=0.004) for i in range(1, nx)] + [box((w - 2 * b, t * 0.5, 0.045), "paint", (0, 0, h * i / nz), c=c, bevel=0.004) for i in range(1, nz)]
    return merge(g + [box((w + 0.1, t + 0.1, 0.05), "concrete", (0, -0.02, -0.025), bevel=0.008)])


def railing(path, h=1.05, c="#a5832c", gap=1.3, kick=True):
    """Tubular guard rail along a path of (x, y, z) floor points."""
    g = []
    up = np.array([0, 0, 1.0])
    for a, b in zip(path, path[1:]):
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm((b - a)[:2])
        n = max(1, round(L / gap))
        g += [rod(a + (b - a) * i / n, a + (b - a) * i / n + up * h, 0.019, "paint", c, 6) for i in range(n + 1)]
        g += [rod(a + up * z, b + up * z, 0.021 if z == h else 0.014, "paint", c, 6) for z in (h, h * 0.55)]
        if kick:
            g.append(beam(a + up * 0.07, b + up * 0.07, 0.008, 0.12, "paint", c))
    return merge(g)


def ladder(h, c="#a5832c"):
    return merge([rod((s * 0.22, 0, 0), (s * 0.22, 0, h), 0.02, "paint", c, 6) for s in (-1, 1)] + [rod((-0.22, 0, z), (0.22, 0, z), 0.013, "paint", c, 6) for z in np.arange(0.25, h, 0.3)])


def steps(n, rise, run, w, mat="concrete", c=None, closed=True, nose=True):
    """Stairs climbing along +Y from the origin."""
    g = []
    for i in range(n):
        if closed:
            g.append(box((w, run + 0.02, rise), mat, (0, run * (i + 0.5), rise * (i + 0.5)), c=c, bevel=0.008, drop="-z,+y"))
            if nose:
                g.append(box((w - 0.04, 0.045, 0.006), "treadplate", (0, run * i + 0.02, rise * (i + 1) + 0.001), bevel=0))
        else:
            g.append(box((w, run + 0.03, 0.04), "treadplate", (0, run * (i + 0.5), rise * (i + 1) - 0.02), bevel=0.004))
    L, H = n * run, n * rise
    if closed:
        g.append(prism([(0, 0), (L, 0), (L, H)], w - 0.01, mat, c=c, side_bevel=False))
    else:
        g += [beam((s * w / 2, -0.05, 0.02), (s * w / 2, L, H - 0.02), 0.05, 0.24, "paint", "#47525a") for s in (-1, 1)]
    return merge(g)


def girder(a, b, w=0.16, h=0.24, mat="paint", c="#54433a"):
    """I-beam."""
    t, f = 0.014, 0.02
    sec = [(w / 2, -h / 2), (w / 2, -h / 2 + f), (t, -h / 2 + f), (t, h / 2 - f), (w / 2, h / 2 - f), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, h / 2 - f), (-t, h / 2 - f), (-t, -h / 2 + f), (-w / 2, -h / 2 + f), (-w / 2, -h / 2)]
    return sweep([a, b], sec, mat, c=c, up=(0, 0, 1) if abs(b[2] - a[2]) < 0.9 * math.dist(a, b) else (0, 1, 0))


def truss(L, h=1.0, n=10, rise=0.0, c="#4a545a"):
    """Roof truss along X: flat bottom chord, top chord rising by `rise` to the middle."""
    top = lambda x: h + rise * (1 - abs(x) / (L / 2))
    xs = np.linspace(-L / 2, L / 2, n + 1)
    g = [beam((xs[i], 0, top(xs[i])), (xs[i + 1], 0, top(xs[i + 1])), 0.10, 0.10, "paint", c) for i in range(n)] + [beam((-L / 2, 0, 0), (L / 2, 0, 0), 0.10, 0.10, "paint", c)]
    for i in range(n):
        g += [beam((xs[i], 0, 0), (xs[i], 0, top(xs[i])), 0.05, 0.05, "paint", c), beam((xs[i], 0, 0 if i % 2 else top(xs[i])), (xs[i + 1], 0, top(xs[i + 1]) if i % 2 else 0), 0.05, 0.05, "paint", c)]
    return merge(g + [beam((L / 2, 0, 0), (L / 2, 0, h), 0.05, 0.05, "paint", c)])


def fence_posts(a, b, h=2.5, gap=2.5, c="#6e7577", barb=True):
    """Posts, rails and barbed wire of a chain-link fence. The mesh itself is a transparent pane added by the level."""
    a, b = np.array((*a, 0.0)[:3], float), np.array((*b, 0.0)[:3], float)
    L = np.linalg.norm(b - a)
    n = max(1, round(L / gap))
    u = (b - a) / L
    nrm = np.array([-u[1], u[0], 0])
    up = np.array([0, 0, 1.0])
    g = [rod(a + up * z, b + up * z, 0.018, "steel", c, 6) for z in (0.06, h)]
    for i in range(n + 1):
        p = a + u * L * i / n
        g.append(rod(p, p + up * h, 0.032, "steel", c, 8))
        if barb:
            g.append(beam(p + up * h, p + up * (h + 0.38) + nrm * 0.28, 0.04, 0.03, "steel", c))
    if barb:
        g += [rod(a + up * (h + 0.38 * k) + nrm * 0.28 * k, b + up * (h + 0.38 * k) + nrm * 0.28 * k, 0.006, "steel", c, 3) for k in (0.33, 0.66, 1.0)]
    return merge(g)


# ---------------------------------------------------------------- machines

def wheel(r=0.5, w=0.32, hub="#4a5045"):
    """Axle along Y."""
    p = [(r * 0.5, -w * 0.42), (r * 0.86, -w * 0.5), (r * 0.97, -w * 0.40), (r, -w * 0.25), (r, w * 0.25), (r * 0.97, w * 0.40), (r * 0.86, w * 0.5), (r * 0.5, w * 0.42)]
    g = [lathe(p, "rubber", (0, 0, 0), (90, 0, 0), seg=22)]
    n = 18
    g += [box((0.07, w * 0.9, 0.03), "rubber", (0, 0, r + 0.004), bevel=0.0).at((0, 0, 0), (0, i * 360 / n, 0)) for i in range(n)]
    for s in (-1, 1):
        g.append(lathe([(0, 0.05), (r * 0.16, 0.05), (r * 0.18, 0.0), (r * 0.36, -0.03), (r * 0.44, 0.03), (r * 0.52, 0.03), (r * 0.54, -0.02)][::-1], "paint", (0, s * w * 0.40, 0), (90 if s < 0 else -90, 0, 0), seg=18, c=hub))
        g += [cyl(0.018, 0.03, "steel", (math.cos(a) * r * 0.27, s * (w * 0.41), math.sin(a) * r * 0.27), (90, 0, 0), seg=6) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
    return merge(g)


@lru_cache(None)
def truck(c="#4a503a"):
    """Six-wheel cargo truck, nose at -X, canvas-covered bed. An original design."""
    dk = "#23272a"
    g = [beam((-3.3, y, 0.86), (3.4, y, 0.86), 0.12, 0.22, "paint", dk) for y in (-0.45, 0.45)]
    W = wheel(0.53, 0.36, "#44493a")
    for x in (-2.35, 1.35, 2.55):
        g += [W.at((x, s * 1.0, 0.53)) for s in (-1, 1)] + [cyl(0.09, 1.9, "paint", (x, 0, 0.53), (90, 0, 0), seg=10, c=dk), cyl(0.2, 0.34, "paint", (x, 0, 0.53), (90, 0, 0), seg=12, c=dk, bevel=0.05)]
    # cab: one outline extruded, then windows and doors laid on top
    cab = [(-3.45, 0.95), (-3.45, 1.55), (-3.36, 1.68), (-3.05, 2.62), (-2.9, 2.74), (-1.52, 2.74), (-1.45, 2.66), (-1.45, 0.95)]
    g.append(prism(cab, 2.28, "paint", axis="y", bevel=0.045, seg=2, c=c).at((0, 0, 0)))
    g += [box((0.03, 1.0, 0.72), "smooth", (-3.235, s * 0.52, 2.13), (0, 18.3, 0), c="#0b1013", bevel=0.01) for s in (-1, 1)]
    for s in (-1, 1):
        g += [box((1.15, 0.03, 1.45), "paint", (-2.25, s * 1.145, 1.72), c=c, bevel=0.012), prism([(-2.74, 2.0), (-1.78, 2.0), (-1.78, 2.5), (-2.58, 2.5)], 0.02, "smooth", axis="y", c="#0b1013").at((0, s * 1.165, 0)), box((0.16, 0.05, 0.04), "smooth", (-1.86, s * 1.17, 1.72), c=dk, bevel=0.008)]
        g += [pipe([(-3.0, s * 1.14, 2.2), (-3.12, s * 1.36, 2.2), (-3.12, s * 1.36, 2.35)], 0.014, "steel", 6, 0.05, 2), box((0.05, 0.20, 0.36), "smooth", (-3.12, s * 1.36, 2.45), c=dk, bevel=0.015)]
        g += [box((0.36, 0.42, 0.05), "treadplate", (-2.1 - 0.0, s * 1.02, z), bevel=0.006) for z in (0.55,)]
        # wheel arches
        g.append(sweep([(-2.35 + math.cos(a) * 0.68, s * 1.0, 0.56 + math.sin(a) * 0.68) for a in np.linspace(math.pi * 0.98, 0.02, 9)], rect(0.03, 0.44), "paint", c=c, up=(0, 1, 0.01)) if s > 0 else sweep([(-2.35 + math.cos(a) * 0.68, s * 1.0, 0.56 + math.sin(a) * 0.68) for a in np.linspace(0.02, math.pi * 0.98, 9)], rect(0.03, 0.44), "paint", c=c, up=(0, 1, 0.01)))
        g += [cyl(0.115, 0.05, "smooth", (-3.47, s * 0.82, 1.28), (0, 90, 0), seg=14, c="#c9d2d6", bevel=0.01), lathe([(0.115, -0.03), (0.14, -0.03), (0.14, 0.04), (0.115, 0.04)], "paint", (-3.47, s * 0.82, 1.28), (0, 90, 0), seg=14, c=dk)]
        g.append(box((0.04, 0.16, 0.08), "smooth", (-3.475, s * 1.02, 1.30), c="#c06a1c", bevel=0.006))
    g += [box((0.05, 0.95, 0.5), "paint", (-3.47, 0, 1.35), c=dk, bevel=0.01)] + [box((0.03, 0.9, 0.035), "paint", (-3.50, 0, 1.16 + k * 0.085), c=c, bevel=0.004) for k in range(5)]
    g += [box((0.24, 2.36, 0.30), "paint", (-3.52, 0, 0.86), c=dk, bevel=0.03, seg=2), box((0.05, 0.3, 0.14), "steel", (-3.66, -0.5, 0.86), bevel=0.01), box((0.05, 0.3, 0.14), "steel", (-3.66, 0.5, 0.86), bevel=0.01)]
    # bed
    g += [box((4.7, 2.36, 0.10), "planks", (1.1, 0, 1.12), bevel=0.0), box((4.74, 2.4, 0.08), "paint", (1.1, 0, 1.04), c=c, bevel=0.01)]
    for s in (-1, 1):
        g += [box((4.7, 0.05, 0.5), "paint", (1.1, s * 1.18, 1.42), c=c, bevel=0.01)] + [box((0.07, 0.04, 0.5), "paint", (-1.15 + k * 0.75, s * 1.22, 1.42), c=c, bevel=0.008) for k in range(7)]
        g.append(box((0.9, 0.42, 0.42), "paint", (-0.5, s * 0.9, 0.72), c=dk, bevel=0.03, seg=2) if s < 0 else cyl(0.26, 0.95, "paint", (-0.5, s * 0.88, 0.70), (0, 90, 0), seg=16, c="#5d635f", bevel=0.03, bseg=2))
    g += [box((0.05, 2.3, 0.5), "paint", (x, 0, 1.42), c=c, bevel=0.01) for x in (-1.23, 3.43)]
    hoop = lambda x, k=1.0: [(x, y * k, z) for y, z in [(-1.17, 1.66), (-1.17, 2.5), (-1.08, 2.72), (-0.86, 2.86), (0, 2.94), (0.86, 2.86), (1.08, 2.72), (1.17, 2.5), (1.17, 1.66)]]
    rng = np.random.default_rng(4)
    rings = []
    for i, x in enumerate(np.linspace(-1.22, 3.42, 15)):
        sag = 0.035 * (1 - abs((i % 3) - 0) * 0.0) if i % 3 else 0.0
        rings.append([(px, y * (1 - sag * 0.6) + rng.normal() * 0.004, z - sag * (z > 2.6)) for px, y, z in hoop(x)])
    g.append(loft(rings, "canvas", c="#4a4e3b", closed=False))
    for x in (-1.22, 3.42):
        pts = [(y, z) for _, y, z in hoop(0)]
        g.append(prism(pts, 0.02, "canvas", (x, 0, 0), c="#40442f"))
    g += [cyl(0.045, 0.5, "rust", (-1.33, 1.0, 2.9), seg=10), cyl(0.07, 0.9, "steel", (-1.33, 1.0, 2.2), seg=10, c="#55595a")]
    g += [box((0.05, 0.28, 0.10), "smooth", (3.47, s * 0.95, 1.0), c="#7c1f16", bevel=0.008) for s in (-1, 1)]
    return Prop(g, [((2.15, 2.3, 1.9), (-2.45, 0, 1.85), 0), ((6.9, 2.3, 0.6), (0, 0, 0.75), 0), ((4.75, 2.42, 1.95), (1.1, 0, 2.0), 0)])


@lru_cache(None)
def forklift(c="#b98a24"):
    dk = "#24282b"
    g = [prism([(-0.95, 0.28), (-0.95, 1.0), (-0.8, 1.14), (0.15, 1.14), (0.35, 0.72), (0.95, 0.66), (0.95, 0.28)], 1.02, "paint", axis="y", bevel=0.05, seg=2, c=c)]
    g += [wheel(0.29, 0.2, "#3c4144").at((-0.68, s * 0.46, 0.29)) for s in (-1, 1)] + [wheel(0.34, 0.24, "#3c4144").at((0.68, s * 0.50, 0.34)) for s in (-1, 1)]
    g += [box((0.46, 0.5, 0.12), "rubber", (-0.25, 0, 1.2), bevel=0.04, seg=2), box((0.12, 0.48, 0.5), "rubber", (-0.50, 0, 1.45), (0, -8, 0), bevel=0.04, seg=2)]
    g += [pipe([(x0, s * 0.46, 1.05), (x1, s * 0.46, 2.15)], 0.028, "paint", 8, c=dk) for s in (-1, 1) for x0, x1 in ((-0.78, -0.66), (0.42, 0.30))] + [box((1.1, 1.0, 0.05), "paint", (-0.18, 0, 2.17), c=dk, bevel=0.015)] + [box((1.0, 0.04, 0.03), "paint", (-0.18, y, 2.21), c=dk, bevel=0) for y in (-0.3, 0, 0.3)]
    g += [pipe([(0.45, 0, 0.9), (0.18, 0, 1.38)], 0.025, "paint", 8, c=dk), lathe([(0.14, -0.012), (0.165, -0.012), (0.165, 0.012), (0.14, 0.012)], "rubber", (0.17, 0, 1.40), (0, -30, 0), seg=16)]
    g += [box((0.08, 0.10, 2.3), "steel", (1.02, s * 0.32, 1.2), c="#3e4347", bevel=0.006) for s in (-1, 1)] + [box((0.07, 0.74, 0.08), "steel", (1.02, 0, z), c="#3e4347", bevel=0.005) for z in (0.3, 1.3, 2.3)] + [cyl(0.03, 1.9, "steel", (1.0, 0, 1.15), seg=8)]
    g += [box((0.05, 0.9, 0.09), "steel", (1.09, 0, z), c="#33383b", bevel=0.006) for z in (0.22, 0.56)] + [box((1.05, 0.11, 0.035), "steel", (1.62, s * 0.26, 0.12), c="#55595b", bevel=0.006) for s in (-1, 1)] + [box((0.045, 0.11, 0.5), "steel", (1.12, s * 0.26, 0.36), c="#55595b", bevel=0.006) for s in (-1, 1)]
    g += [cyl(0.06, 0.05, "smooth:glow=3", (0.42, s * 0.40, 1.98), (0, 90, 0), seg=10, c="#fff2cf") for s in (-1, 1)] + [beacon("#ff8a1f").geo.at((-0.55, 0, 2.2), 0 and 0 or (0, 0, 0), 0.8)]
    return Prop(g, [((1.9, 1.05, 1.15), (0, 0, 0.6), 0), ((0.14, 0.9, 2.35), (1.05, 0, 1.18), 0), ((1.15, 1.0, 0.1), (-0.18, 0, 2.18), 0)])


def airframe(c="#5a6468", removed=True):
    """The Vesper's tilt-duct transport under maintenance: nose towards -X, 13 m long, 14 m wide, open at the rear ramp and the -Y door."""
    dk, mid = "#262b2e", "#495256"
    # half widths and heights along the body: x, half width, bottom, top, corner power
    S = [(-6.3, 0.30, 1.05, 1.45, 0.9), (-6.05, 0.62, 0.86, 1.78, 0.85), (-5.5, 0.95, 0.70, 2.12, 0.75), (-4.7, 1.14, 0.60, 2.62, 0.62), (-4.0, 1.22, 0.56, 2.95, 0.52), (-3.2, 1.26, 0.55, 3.06, 0.46), (-1.7, 1.27, 0.55, 3.08, 0.44), (-0.6, 1.27, 0.55, 3.08, 0.44), (0.6, 1.27, 0.55, 3.08, 0.44), (1.7, 1.27, 0.55, 3.08, 0.44), (2.6, 1.26, 0.55, 3.08, 0.44), (3.6, 1.20, 0.75, 3.06, 0.46), (4.6, 1.02, 1.35, 3.02, 0.5), (5.6, 0.70, 2.02, 2.96, 0.55), (6.4, 0.38, 2.42, 2.90, 0.6)]
    M = 28

    def ring(x, w, lo, hi, p, k=1.0):
        out = []
        for j in range(M):
            a = 2 * math.pi * (j + 0.5) / M
            s, co = math.sin(a), math.cos(a)
            out.append((x, math.copysign(abs(co) ** p, co) * w * k, (lo + hi) / 2 + math.copysign(abs(s) ** p, s) * (hi - lo) / 2 * k))
        return out
    rings = [ring(*s) for s in S]
    mid_z = lambda i, j: (rings[i][j][2] + rings[i + 1][j][2] + rings[i][(j + 1) % M][2]) / 3
    mid_y = lambda i, j: (rings[i][j][1] + rings[i + 1][j][1] + rings[i][(j + 1) % M][1]) / 3
    door = lambda i, j: i in (6, 7) and mid_y(i, j) < -1.0 and 0.75 < mid_z(i, j) < 2.6
    ramp = lambda i, j: i >= 10 and mid_z(i, j) < rings[i][0][2] + 0.0 and mid_z(i, j) < (S[i][2] + S[i][3]) / 2 - 0.02 and i < 13
    glass = lambda i, j: i in (2, 3) and mid_z(i, j) > (1.55 if i == 2 else 1.95)
    g = [loft(rings, "paint", c=c, flip=True, skip=lambda i, j: door(i, j) or ramp(i, j) or glass(i, j)), prism([(y, z) for _, y, z in rings[0]], 0.01, "paint", (-6.3, 0, 0), c=dk), prism([(y, z) for _, y, z in rings[-1]], 0.01, "paint", (6.4, 0, 0), c=dk)]
    g.append(loft([[(x - 0.004, y * 1.006, (z - 1.8) * 1.006 + 1.8) for x, y, z in r] for r in rings[2:5]], "smooth", c="#0a0f12", flip=True, skip=lambda i, j: not glass(i + 2, j)))
    inner = [ring(s[0], s[1] - 0.10, s[2] + 0.1, s[3] - 0.10, s[4]) for s in S[4:]]
    g.append(loft(inner, "panel", c="#5b605c", skip=lambda i, j: door(i + 4, j) or ramp(i + 4, j)))
    g += [prism([(y, z) for _, y, z in inner[k]], 0.02, "panel", (S[4 + k][0] - 0.02 * (k < 0), 0, 0), c="#4c524f") for k in (0, -1)]
    # the cut edge of the skin around door and ramp, closed between outer and inner sheet
    cut = lambda i, j: door(i, j % M) or ramp(i, j % M)
    for i in range(4, len(S) - 1):
        for j in range(M):
            for e, o in ((((i, j), (i, j + 1)), (i - 1, j)), (((i, j), (i + 1, j)), (i, j - 1))):
                if cut(i, j) != cut(*o):
                    q = [(rings if k else inner)[a - (0 if k else 4)][b % M] for k, (a, b) in ((1, e[0]), (1, e[1]), (0, e[1]), (0, e[0]))]
                    g += [quad(*q, "paint", c=dk), quad(*q[::-1], "paint", c=dk)]
    g += [plane(-4.0, 2.6, -1.1, 1.1, 0.80, "treadplate", 6, 2), box((6.6, 2.1, 0.1), "paint", (-0.7, 0, 0.74), c=dk, bevel=0)]
    # door edge, ribs and seats inside
    for x in (-1.72, 0.62):
        g.append(box((0.08, 0.16, 1.9), "paint", (x, -1.22, 1.68), c=dk, bevel=0.01))
    g += [box((2.34, 0.16, 0.08), "paint", (-0.55, -1.20, 2.66), c=dk, bevel=0.01), box((2.34, 0.2, 0.08), "paint", (-0.55, -1.20, 0.76), c=dk, bevel=0.01)]
    for x in np.arange(-3.4, 2.5, 0.95):
        g.append(sweep([(x, y * 0.985, z) for _, y, z in ring(x, 1.16, 0.66, 2.97, 0.44)[1:13]], rect(0.06, 0.05), "paint", c="#6a716c", up=(1, 0, 0)))
    for i in range(6):
        x = -3.3 + i * 0.95
        g += [box((0.5, 0.42, 0.06), "canvas", (x, 0.82, 1.22), c="#6e3a22", bevel=0.02), box((0.5, 0.06, 0.6), "canvas", (x, 1.05, 1.55), (-4, 0, 0), c="#6e3a22", bevel=0.02)]
    g.append(box((5.6, 0.05, 0.04), "steel", (-0.9, 0.62, 1.20), bevel=0))
    # ramp
    g += [prism([(0, 0), (2.45, -0.72), (2.45, -0.66), (0.05, 0.08)], 1.9, "treadplate", (2.6, 0, 0.74), axis="y", bevel=0.0)]
    g += [rod((3.3, s * 0.95, 0.72), (3.9, s * 0.98, 2.1), 0.022, "steel") for s in (-1, 1)]
    # wing, tail
    wing = lambda y0, y1, x0, x1, z, k: [(x0, y0, z), (x1, y0, z)]
    foil = [(0.0, 0.0), (0.06, 0.10), (0.22, 0.17), (0.5, 0.17), (0.8, 0.09), (1.0, 0.0), (0.8, -0.03), (0.4, -0.06), (0.1, -0.05)]
    sec = lambda y, x0, ch, z: [(x0 + a * ch, y, z + b * ch) for a, b in foil]
    g.append(loft([sec(-3.1, -1.1, 1.9, 3.12), sec(-1.2, -1.45, 2.5, 3.10), sec(1.2, -1.45, 2.5, 3.10), sec(3.1, -1.1, 1.9, 3.12)], "paint", c=c, flip=True))
    g.append(prism([(-1.6, 3.0), (-1.1, 3.38), (0.9, 3.42), (1.6, 3.0)], 2.2, "paint", axis="y", bevel=0.08, seg=2, c=c))
    g.append(loft([sec(-2.3, 5.2, 1.0, 3.5), sec(0, 5.0, 1.5, 3.5), sec(2.3, 5.2, 1.0, 3.5)], "paint", c=c, flip=True))
    g += [prism([(x, z) for x, _, z in sec(0, 5.2, 1.0, 3.5)], 0.01, "paint", (0, s * 2.3, 0), axis="y", c=c) for s in (-1, 1)]
    for s in (-1, 1):
        g.append(prism([(5.0, 2.7), (6.1, 2.9), (6.75, 4.6), (6.1, 4.6)], 0.10, "paint", (0, s * 2.2, 0), axis="y", bevel=0.03, c=c))
    g.append(beam((6.2, 0, 2.8), (5.9, 0, 3.5), 0.12, 0.9, "paint", c, 0.03))
    # ducted rotors
    def rotor(y, whole):
        q = []
        R = 1.5
        q.append(lathe([(R, -0.34), (R + 0.10, -0.38), (R + 0.24, -0.22), (R + 0.26, 0.10), (R + 0.16, 0.36), (R + 0.02, 0.38), (R - 0.02, 0.30), (R - 0.03, -0.25), (R, -0.34)], "paint", seg=40, c=c))
        q.append(lathe([(0, -0.5), (0.16, -0.48), (0.28, -0.34), (0.30, 0.15), (0.22, 0.42), (0.08, 0.55), (0, 0.56)], "paint", seg=20, c=mid))
        q += [box((R * 2, 0.07, 0.22), "paint", (0, 0, -0.18), (0, 0, a), c=mid, bevel=0.02) for a in (20, 110)]
        for b in range(5 if whole else 3):
            blade = [[(r, -w / 2, math.tan(t) * -w / 2), (r, 0, 0.018), (r, w / 2, math.tan(t) * w / 2), (r, 0, -0.018)] for r, w, t in ((0.26, 0.16, 0.6), (0.6, 0.26, 0.45), (1.0, 0.24, 0.3), (1.43, 0.17, 0.2))]
            q.append(loft(blade, "smooth", c="#1c2022").at((0, 0, 0.16), (0, 0, b * 72 + 11)))
        return merge(q).at((-0.2, y, 3.0))
    g += [rotor(-5.2, True), rotor(5.2, False)]
    g += [box((2.1, 0.62, 0.46), "paint", (-0.15, s * 3.25, 3.2), c=mid, bevel=0.16, seg=3) for s in (-1, 1)]
    # engine intakes, gear, aerials, panels
    for s in (-1, 1):
        g += [lathe([(0.16, 0.0), (0.27, 0.0), (0.33, 0.12), (0.34, 0.9), (0.26, 1.7), (0.20, 1.75), (0.16, 1.5)], "paint", (-1.25, s * 0.78, 3.42), (0, 90, 0), seg=18, c=mid), cyl(0.2, 0.02, "smooth", (-1.1, s * 0.78, 3.42), (0, 90, 0), seg=16, c="#050606")]
        g += [wheel(0.34, 0.2, "#6a7174").at((1.7, s * 1.45, 0.34)), beam((1.7, s * 1.30, 0.36), (1.4, s * 1.12, 1.0), 0.1, 0.12, "steel"), prism([(0.7, 0.55), (2.4, 0.55), (2.1, 1.15), (0.9, 1.15)], 0.42, "paint", (0, s * 1.34, 0), axis="y", bevel=0.07, seg=2, c=c)]
        g += [box((0.5, 0.012, 0.42), "paint", (x, s * 1.272, 1.9), c=c, bevel=0.003) for x in ((-2.9, 1.9) if s > 0 else (1.3, 2.2))]
    g += [wheel(0.27, 0.14, "#6a7174").at((-4.55, s * 0.14, 0.27)) for s in (-1, 1)] + [cyl(0.05, 0.6, "steel", (-4.55, 0, 0.55), seg=10)]
    g += [rod((-2.6, 0, 3.05), (-2.75, 0, 3.55), 0.012, "smooth", DARK), box((0.34, 0.06, 0.26), "smooth", (0.4, 0, 3.5), c=DARK, bevel=0.02), blob((0.5, 0.5, 0.42), "smooth", (-5.6, 0, 0.66), seg=(16, 8), c="#14181a")]
    g += [cyl(0.05, 0.3, "smooth", (-5.75, 0, 0.6), (0, 90, 0), seg=10, c="#0a0c0d")]
    solids = [((1.9, 2.2, 2.4), (-4.9, 0, 1.75), 0), ((0.1, 2.4, 2.4), (-4.05, 0, 1.8), 0), ((6.7, 0.12, 2.5), (-0.7, 1.21, 1.8), 0), ((2.35, 0.12, 2.5), (-2.9, -1.21, 1.8), 0), ((2.0, 0.12, 2.5), (1.62, -1.21, 1.8), 0),
              ((2.35, 0.12, 0.4), (-0.55, -1.21, 2.85), 0), ((8.6, 2.4, 0.22), (0.0, 0, 3.02), 0), ((6.6, 2.4, 0.2), (-0.7, 0, 0.70), 0), ((2.6, 1.9, 0.06), (3.85, 0, 0.40), (0, 16.3, 0)),
              ((2.2, 6.8, 0.4), (-0.2, 0, 3.2), 0), ((0.9, 0.5, 0.9), (1.7, -1.42, 0.5), 0), ((0.9, 0.5, 0.9), (1.7, 1.42, 0.5), 0), ((3.2, 3.2, 0.75), (-0.2, -5.2, 3.0), 0), ((3.2, 3.2, 0.75), (-0.2, 5.2, 3.0), 0), ((1.6, 1.0, 0.5), (4.6, 0, 2.5), 0), ((0.5, 0.35, 0.6), (-4.55, 0, 0.3), 0), ((5.6, 0.45, 0.5), (-0.9, 0.9, 1.05), 0)]
    return Prop(g, solids)


@lru_cache(None)
def engine_stand():
    """A removed turbine on its wheeled cradle."""
    g = [lathe([(0, -0.95), (0.16, -0.95), (0.26, -0.86), (0.30, -0.5), (0.30, -0.1), (0.38, 0.0), (0.38, 0.35), (0.30, 0.45), (0.30, 0.7), (0.36, 0.95), (0.33, 1.0), (0.30, 0.9), (0, 0.88)], "steel", (0, 0, 1.0), (0, 90, 0), seg=22, c="#70757a")]
    g += [lathe([(0.315, -0.03), (0.335, -0.03), (0.335, 0.03), (0.315, 0.03)], "rust", (x, 0, 1.0), (0, 90, 0), seg=20) for x in (-0.42, -0.2, 0.55)]
    g += [pipe([(-0.6, -0.27, 1.12), (-0.2, -0.33, 1.2), (0.1, -0.40, 1.12), (0.5, -0.33, 1.1)], 0.018, "steel", 6, 0.1, 3, c="#a5703c"), pipe([(-0.5, -0.24, 0.86), (0.0, -0.39, 0.84), (0.6, -0.30, 0.9)], 0.014, "rubber", 6, 0.1, 3), box((0.3, 0.16, 0.2), "smooth", (0.1, -0.40, 0.95), c="#33383b", bevel=0.01), box((0.24, 0.14, 0.14), "smooth", (-0.2, 0.34, 0.9), c="#8d6a24", bevel=0.01)]
    for x in (-0.55, 0.45):
        g += [beam((x, -0.42, 0.18), (x, -0.26, 0.82), 0.06, 0.06, "paint", "#a5832c"), beam((x, 0.42, 0.18), (x, 0.26, 0.82), 0.06, 0.06, "paint", "#a5832c"), beam((x, -0.45, 0.18), (x, 0.45, 0.18), 0.07, 0.07, "paint", "#a5832c")]
    g += [beam((-0.95, s * 0.42, 0.18), (0.95, s * 0.42, 0.18), 0.07, 0.07, "paint", "#a5832c") for s in (-1, 1)] + [cyl(0.08, 0.05, "rubber", (x, y, 0.08), (90, 0, 0), seg=12) for x in (-0.85, 0.85) for y in (-0.42, 0.42)]
    return Prop(g, [((2.0, 0.9, 1.38), (0, 0, 0.69), 0)])


@lru_cache(None)
def platform(w=2.2, d=1.2, h=1.9, c="#a5832c"):
    """Wheeled maintenance platform: stairs climb along +X to the deck."""
    n = 8
    run = 0.24
    L = n * run
    g = [steps(n, h / n, run, d - 0.1, closed=False).at((-w / 2 - L, 0, 0), (0, 0, -90)), box((w, d, 0.06), "treadplate", (0, 0, h - 0.03), bevel=0.005)]
    g += [beam((x, y, 0.1), (x, y, h), 0.06, 0.06, "paint", c) for x in (-w / 2 + 0.05, w / 2 - 0.05) for y in (-d / 2 + 0.05, d / 2 - 0.05)] + [beam((-w / 2 + 0.05, s * (d / 2 - 0.05), 0.2), (w / 2 - 0.05, s * (d / 2 - 0.05), h - 0.1), 0.04, 0.04, "paint", c) for s in (-1, 1)]
    g += [railing([(-w / 2, d / 2 - 0.03, h), (w / 2 - 0.03, d / 2 - 0.03, h), (w / 2 - 0.03, -d / 2 + 0.03, h)], c=c), cyl(0.09, 0.05, "rubber", (w / 2 - 0.1, d / 2, 0.09), (90, 0, 0), seg=12), cyl(0.09, 0.05, "rubber", (w / 2 - 0.1, -d / 2, 0.09), (90, 0, 0), seg=12)]
    a = math.degrees(math.atan2(h, L))
    return Prop(g, [((w, d, 0.08), (0, 0, h - 0.04), 0), ((math.hypot(L, h) + 0.1, d - 0.1, 0.06), (-w / 2 - L / 2 - run * 0.4, 0, h / 2 - 0.02), (0, -a, 0)), ((w, 0.05, 1.0), (0, d / 2 - 0.03, h + 0.5), 0), ((0.05, d, 1.0), (w / 2 - 0.03, 0, h + 0.5), 0)])


@lru_cache(None)
def scaffold(w=2.4, d=1.2, h=4.0, c="#8b9192"):
    """Tube scaffold with a plank deck half way and on top."""
    g = []
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            g += [rod((x, y, 0), (x, y, h + 0.9), 0.024, "steel", c, 6), cyl(0.07, 0.02, "steel", (x, y, 0.01), seg=8)]
        g += [rod((x, -d / 2, z), (x, d / 2, z), 0.02, "steel", c, 6) for z in np.arange(0.5, h + 0.9, 0.5)]
    for y in (-d / 2, d / 2):
        g += [rod((-w / 2, y, z), (w / 2, y, z), 0.02, "steel", c, 6) for z in (h / 2, h, h + 0.9)] + [rod((-w / 2, y, 0.3), (w / 2, y, h / 2), 0.016, "steel", c, 6), rod((w / 2, y, h / 2), (-w / 2, y, h), 0.016, "steel", c, 6)]
    g += [box((w + 0.1, 0.27, 0.04), "planks", (0, -d / 2 + 0.16 + k * 0.29, z + 0.04), bevel=0.004, tint=0.8 + 0.07 * k) for z in (h / 2, h) for k in range(4)]
    return Prop(g, [((w, d, 0.08), (0, 0, z + 0.02), 0) for z in (h / 2, h)] + [((0.08, d, h), (x, 0, h / 2), 0) for x in (-w / 2, w / 2)])


@lru_cache(None)
def dumpster(c="#35544a"):
    g = [prism([(-0.75, 0.15), (-0.85, 1.15), (0.65, 1.35), (0.75, 0.15)], 2.1, "paint", bevel=0.02, c=c).at((0, 0, 0)), box((2.14, 1.56, 0.05), "smooth", (0, -0.10, 1.28), (7.5, 0, 0), c="#16191b", bevel=0.012)]
    g += [box((0.08, 0.06, 1.0), "paint", (x, -0.82, 0.66), (5.5, 0, 0), c=c, bevel=0.01) for x in (-0.95, -0.32, 0.32, 0.95)] + [cyl(0.08, 0.06, "rubber", (x, y, 0.08), (0, 90, 0), seg=10) for x in (-0.85, 0.85) for y in (-0.55, 0.55)]
    g += [cyl(0.035, 0.3, "steel", (s * 1.15, 0, 0.9), (0, 90, 0), seg=8) for s in (-1, 1)]
    return Prop(g, [((2.1, 1.55, 1.3), (0, 0, 0.65), 0)])


@lru_cache(None)
def bollard(c="#b38a2b"):
    return Prop([lathe([(0, 0), (0.085, 0), (0.085, 0.85), (0.06, 0.92), (0, 0.94)], "paint", seg=14, c=c), lathe([(0.0865, 0.55), (0.0865, 0.68)], "smooth", seg=14, c=DARK)], [((0.16, 0.16, 0.92), (0, 0, 0.46), 0)])


@lru_cache(None)
def mooring(c="#2a2d30"):
    return Prop([lathe([(0, 0), (0.26, 0), (0.26, 0.05), (0.15, 0.10), (0.13, 0.32), (0.22, 0.40), (0.24, 0.47), (0.17, 0.54), (0, 0.55)], "paint", seg=18, c=c)], [((0.36, 0.36, 0.55), (0, 0, 0.27), 0)])


@lru_cache(None)
def spool_rope(c="#8d8060"):
    return Prop([lathe([(0.16 + 0.02 * (i % 2), 0.03 + i * 0.045) for i in range(6)] + [(0.34, 0.25), (0.36, 0.16), (0.36, 0.06), (0.30, 0.0)][::1], "canvas", seg=16, c=c)], [])
