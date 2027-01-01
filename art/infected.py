"""Halcyon's infected. Three everyday kinds share one skeleton and one texture set; the big ones have their own.
Run: /opt/bpy/bin/python art/infected.py infected|bloater|brute|zero [--look]"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(__file__))
from soldier import *
from scipy.ndimage import map_coordinates

MAC, EX = "macrodetails/", "expression/units/caucasian/"
GAPE = {EX + "mouth-open": 0.85, EX + "mouth-depression-retraction": 0.5, EX + "eyebrows-left-down": 0.9, EX + "eyebrows-right-down": 0.9, EX + "nose-compression": 0.6,
        EX + "eye-left-opened-up": 0.6, EX + "eye-right-opened-up": 0.6, EX + "neck-platysma": 0.8}
THIN = {MAC + "caucasian-male-old": 0.55, MAC + "caucasian-male-young": 0.45, MAC + "universal-male-old-minmuscle-minweight": 0.50, MAC + "universal-male-young-averagemuscle-minweight": 0.50,
        "hands/l-hand-fingers-length-incr": 0.7, "hands/r-hand-fingers-length-incr": 0.7, **GAPE}
FACES = [
    {"head/head-age-incr": 0.5, "cheek/l-cheek-volume-decr": 0.9, "cheek/r-cheek-volume-decr": 0.9},
    {"head/head-square": 0.7, "chin/chin-width-incr": 0.5, "asym/asym-jaw-1-l": 0.9, "nose/nose-compression-compress": 0.8},
    {"head/head-invertedtriangular": 0.8, "head/head-scale-vert-incr": 0.4, "cheek/l-cheek-volume-decr": 1.2, "cheek/r-cheek-volume-decr": 1.2, "eyes/l-eye-scale-incr": 0.5, "eyes/r-eye-scale-incr": 0.5, "nose/nose-flaring-incr": 0.8},
]
BODY = {
    "bloater": {MAC + "caucasian-male-old": 1.0, MAC + "universal-male-old-minmuscle-maxweight": 1.25, "stomach/stomach-pregnant-incr": 0.75, "neck/neck-double-incr": 0.9, "head/head-fat-incr": 0.6, "torso/torso-scale-depth-incr": 0.5,
                **{k: v * (1.0 if "mouth" in k else 0.5) for k, v in GAPE.items()}},
    "brute": {MAC + "caucasian-male-young": 1.0, MAC + "universal-male-young-maxmuscle-maxweight": 1.15, "torso/torso-vshape-incr": 1.2, "torso/torso-scale-horiz-incr": 0.9, "neck/neck-scale-horiz-incr": 1.0, "head/head-square": 1.0, "chin/chin-width-incr": 1.0,
              **{f"arms/{s}-{p}-muscle-incr": 1.0 for s in "lr" for p in ("upperarm", "lowerarm", "upperarm-shoulder")}, **{f"hands/{s}-hand-scale-incr": 1.0 for s in "lr"}, **GAPE},
    "zero": {MAC + "caucasian-male-old": 0.8, MAC + "caucasian-male-young": 0.2, MAC + "universal-male-young-maxmuscle-minweight": 1.0, MAC + "height/male-young-maxmuscle-minweight-maxheight": 0.9, "torso/torso-vshape-incr": 0.9,
             "stomach/stomach-tone-incr": 1.0, **{f"hands/{s}-hand-fingers-length-incr": 1.0 for s in "lr"}, **{f"hands/{s}-hand-scale-incr": 0.8 for s in "lr"}, **{f"arms/{s}-lowerarm-scale-vert-incr": 0.5 for s in "lr"}, **GAPE, "head/head-scale-vert-incr": 0.5},
}


# ---------------------------------------------------------------- materials

def blob_mask(t, pos, at, r, warp):
    """Soft-edged irregular spot around a point."""
    d = t.n("VectorMath", 1, _set=dict(operation="DISTANCE"), i0=pos, i1=at)
    return t.step(t.m("ADD", d, t.m("MULTIPLY", t.m("SUBTRACT", warp, 0.5), r * 1.5)), r, r * 0.55)


def flesh(seed=0, wounds=(), cracks=(), tone=(0.170, 0.160, 0.122), bruise=(0.120, 0.066, 0.078), ribs=(0, 0), heat=1.0, lumps=0.0):
    """Dead skin: pallor, bruises, dark veins, open wounds and, where the strain burns through, glowing cracks. Points in metres, in the modelling pose."""
    def build(mat, edge=0.002, ao_dist=0.04, **_):
        t = bl.Tree(mat)
        pos = t.n("TexCoord", 3)
        off = t.n("Mapping", Vector=pos, Location=(seed * 3.7, seed * 1.9, seed * 5.3))
        xyz = [t.n("SeparateXYZ", k, i0=pos) for k in range(3)]
        bev = t.n("Bevel", _set=dict(samples=4), Radius=edge)
        ao = t.n("AmbientOcclusion", 1, _set=dict(samples=8, only_local=False), Distance=ao_dist)
        big, mid, fine = t.noise(off, 5, 4), t.noise(off, 24, 6, 0.62), t.noise(off, 160, 6, 0.65)
        c = t.mix(tone, tuple(v * 1.30 for v in tone), t.step(mid, 0.40, 0.66))
        c = t.mix(c, bruise, t.m("MULTIPLY", t.step(big, 0.46, 0.64), 0.85))
        c = t.mix(c, (0.10, 0.105, 0.062), t.m("MULTIPLY", t.step(t.noise(off, 9, 5), 0.56, 0.70), 0.55))
        # hands and feet die first
        ends = t.m("MAXIMUM", t.step(t.m("ABSOLUTE", xyz[0]), 0.50, 0.74), t.step(xyz[2], 0.16, 0.02))
        c = t.mix(c, (0.045, 0.034, 0.033), t.m("MULTIPLY", ends, 0.72))
        # veins: ridges of a warped noise
        ridge = lambda scale, w, warp: t.step(t.m("ABSOLUTE", t.m("SUBTRACT", t.noise(off, scale, 3, 0.5, warp), 0.5)), w, 0.0)
        vein = t.m("MULTIPLY", ridge(11, 0.018, 1.3), t.step(t.noise(off, 4, 2), 0.44, 0.60), clamp=True)
        c = t.mix(c, (0.050, 0.030, 0.050), t.m("MULTIPLY", vein, 0.72))
        # wounds
        w = t.step(t.m("ADD", t.noise(off, 7, 5, 0.6), t.m("MULTIPLY", t.m("SUBTRACT", fine, 0.5), 0.16)), 0.655, 0.70)
        for p, r in wounds:
            w = t.m("MAXIMUM", w, blob_mask(t, pos, p, r, mid))
        rim = t.m("MULTIPLY", t.step(w, 0.0, 0.35), t.step(w, 1.0, 0.5))
        raw = t.mix((0.085, 0.009, 0.007), (0.20, 0.026, 0.018), t.step(fine, 0.42, 0.62))
        c = t.mix(c, raw, w)
        c = t.mix(c, (0.030, 0.012, 0.010), t.m("MULTIPLY", rim, 0.8))
        # the strain
        hot = None
        for p, r in cracks:
            b = blob_mask(t, pos, p, r, mid)
            hot = b if hot is None else t.m("MAXIMUM", hot, b)
        hot = hot if hot is not None else t.m("MULTIPLY", 0.0, 0.0)
        net = t.m("MAXIMUM", ridge(15, 0.016, 0.9), t.m("MULTIPLY", ridge(38, 0.022, 0.7), 0.7))
        crack = t.m("MULTIPLY", net, hot, clamp=True)
        halo = t.m("MULTIPLY", t.m("MULTIPLY", t.m("MAXIMUM", ridge(15, 0.075, 0.9), 0.0), hot), 0.35)
        c = t.mix(c, (0.022, 0.012, 0.010), t.m("MULTIPLY", hot, 0.72))
        glow = t.mix((0, 0, 0), (1.0, 0.24, 0.035), t.m("MULTIPLY", t.m("ADD", crack, t.m("MULTIPLY", halo, 0.30)), heat))
        # cavities and filth
        cav = t.step(ao, 0.80, 0.20)
        c = t.mix(c, (0.030, 0.020, 0.017), t.m("MULTIPLY", cav, 0.75))
        c = t.mix(c, (0.055, 0.042, 0.030), t.m("MULTIPLY", t.step(t.noise(off, 13, 8, 0.7), 0.56, 0.72), 0.5))
        rough = t.m("ADD", 0.50, t.m("MULTIPLY", t.m("SUBTRACT", fine, 0.5), 0.5))
        rough = t.m("SUBTRACT", rough, t.m("MULTIPLY", w, 0.26), clamp=True)
        # shape
        h1 = t.m("ADD", t.m("MULTIPLY", t.noise(t.n("Mapping", Vector=off, Scale=(1, 1, 2.6)), 42, 6, 0.6), 1.0), t.m("MULTIPLY", vein, 0.45))
        h1 = t.m("SUBTRACT", h1, t.m("MULTIPLY", w, 1.1))
        h1 = t.m("SUBTRACT", h1, t.m("MULTIPLY", crack, 0.9))
        n = t.n("Bump", Strength=1.0, Distance=0.0045, Normal=bev, Height=h1)
        if ribs[1] > ribs[0]:
            z0, z1 = ribs
            ax = t.m("ABSOLUTE", xyz[0])
            band = t.m("MULTIPLY", t.step(xyz[2], z0, z0 + 0.05), t.step(xyz[2], z1, z1 - 0.05))
            wave = t.m("SINE", t.m("MULTIPLY", t.m("SUBTRACT", xyz[2], t.m("MULTIPLY", ax, 0.55)), 2 * math.pi / 0.036))
            rib = t.m("MULTIPLY", t.m("MULTIPLY", wave, band), t.m("MULTIPLY", t.step(ax, 0.012, 0.05), t.step(ax, 0.20, 0.13)))
            spine = t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", xyz[2], 2 * math.pi / 0.038)), t.m("MULTIPLY", t.step(xyz[1], 0.05, 0.08), t.step(ax, 0.028, 0.008)))
            n = t.n("Bump", Strength=1.0, Distance=0.0075, Normal=n, Height=t.m("ADD", rib, spine))
        if lumps:
            n = t.n("Bump", Strength=1.0, Distance=lumps, Normal=n, Height=t.n("TexVoronoi", 0, _set=dict(feature="SMOOTH_F1"), Vector=off, Scale=30.0))
        n = t.n("Bump", Strength=0.7, Distance=0.0006, Normal=n, Height=t.noise(off, 700, 3, 0.6))
        return t, c, t.n("CombineColor", i0=t.step(ao, 0.0, 0.85), i1=rough, i2=0.0), n, t.m("MULTIPLY", 0.0, 0.0), glow
    return build


def rag(base, dark=0.55, blood=(), stripe=None, weave=1000, seed=0):
    """Filthy fabric with old blood."""
    def build(mat, edge=0.002, ao_dist=0.04, **_):
        t = bl.Tree(mat)
        pos = t.n("TexCoord", 3)
        off = t.n("Mapping", Vector=pos, Location=(seed * 2.1, seed * 4.3, seed * 0.7))
        bev = t.n("Bevel", _set=dict(samples=4), Radius=edge)
        ao = t.n("AmbientOcclusion", 1, _set=dict(samples=8, only_local=False), Distance=ao_dist)
        n1, n2, n3 = t.noise(off, 6, 6, 0.62), t.noise(off, 34, 8, 0.7), t.noise(off, 260, 5, 0.7)
        c = t.mix(tuple(v * 0.82 for v in base), tuple(min(1, v * 1.15) for v in base), t.step(n2, 0.35, 0.65))
        if stripe:
            col, z0, z1 = stripe
            z = t.n("SeparateXYZ", 2, i0=pos)
            c = t.mix(c, col, t.m("MULTIPLY", t.m("MULTIPLY", t.step(z, z0, z0 + 0.002), t.step(z, z1, z1 - 0.002)), t.step(n3, 0.30, 0.42)))
        dirt = t.step(t.m("ADD", t.m("MULTIPLY", n1, 0.6), t.m("MULTIPLY", n2, 0.4)), 0.42, 0.64)
        c = t.mix(c, tuple(v * (1 - dark) * 0.5 + 0.014 for v in (0.12, 0.095, 0.07)), t.m("MULTIPLY", dirt, dark))
        b = t.step(t.m("ADD", n1, t.m("MULTIPLY", t.m("SUBTRACT", n3, 0.5), 0.12)), 0.62, 0.66)
        for p, r in blood:
            b = t.m("MAXIMUM", b, blob_mask(t, pos, p, r, n2))
        c = t.mix(c, t.mix((0.070, 0.012, 0.009), (0.030, 0.008, 0.007), t.step(n3, 0.4, 0.6)), t.m("MULTIPLY", b, 0.90))
        c = t.mix(c, (0.022, 0.018, 0.015), t.m("MULTIPLY", t.step(ao, 0.75, 0.15), 0.7))
        r = t.m("SUBTRACT", t.m("ADD", 0.86, t.m("MULTIPLY", t.m("SUBTRACT", n2, 0.5), 0.2)), t.m("MULTIPLY", b, 0.24), clamp=True)
        n = t.n("Bump", Strength=0.9, Distance=0.0030, Normal=bev, Height=t.noise(t.n("Mapping", Vector=off, Scale=(1.6, 1.6, 1)), 26, 5, 0.55, 0.6))
        n = t.n("Bump", Strength=0.6, Distance=0.0005, Normal=n, Height=t.noise(off, weave, 2, 0.5))
        return t, c, t.n("CombineColor", i0=t.step(ao, 0.0, 0.85), i1=r, i2=0.0), n, t.m("MULTIPLY", 0.0, 0.0), t.mix((0, 0, 0), (0, 0, 0), 0.0)
    return build


def ember(power=1.0, core=(1.0, 0.36, 0.06)):
    def build(mat, **_):
        t = bl.Tree(mat)
        pos = t.n("TexCoord", 3)
        k = t.m("MULTIPLY", t.step(t.noise(pos, 90, 4), 0.30, 0.62), power)
        return t, t.mix((0.05, 0.012, 0.005), (0.12, 0.03, 0.008), 0.5), t.n("CombineColor", i0=1.0, i1=0.22, i2=0.0), t.n("NewGeometry", 1), t.m("MULTIPLY", 0.0, 0.0), t.mix((0.25 * power, 0.030 * power, 0.0), core, k)
    return build


NECK = ((0.045, -0.060, 1.44), 0.055)
MOUTH = ((0.0, -0.115, 1.20), 0.085)
SURF = {
    **CLOTH,
    "flesh0": flesh(0, [NECK, ((0.33, 0.01, 1.28), 0.05)], [((-0.05, -0.08, 1.47), 0.07), ((-0.02, 0.06, 1.58), 0.07)], ribs=(0, 0)),
    "flesh1": flesh(1, [((-0.05, -0.06, 1.45), 0.06), ((-0.40, 0.0, 1.20), 0.06)], [((0.42, 0.0, 1.17), 0.10), ((0.06, -0.06, 1.47), 0.05)], tone=(0.155, 0.142, 0.112)),
    "flesh2": flesh(2, [((0.10, -0.10, 1.05), 0.05)], [((0.0, -0.12, 1.24), 0.13), ((0.0, -0.07, 1.46), 0.07), ((0.03, 0.05, 1.62), 0.06), ((-0.45, 0.0, 1.15), 0.09)], tone=(0.190, 0.184, 0.152), ribs=(1.03, 1.36)),
    "scrub": rag((0.115, 0.185, 0.185), 0.60, [MOUTH, ((-0.08, -0.12, 1.05), 0.09)], seed=1),
    "scrubt": rag((0.100, 0.160, 0.160), 0.66, [((0.09, -0.08, 0.62), 0.07)], seed=2),
    "guard": rag((0.058, 0.062, 0.068), 0.50, [MOUTH], seed=3, weave=800),
    "guardt": rag((0.075, 0.068, 0.056), 0.60, [((-0.10, -0.08, 0.70), 0.09)], seed=4, weave=800),
    "gown": rag((0.30, 0.30, 0.285), 0.62, [((0.06, -0.08, 0.80), 0.12)], stripe=((0.30, 0.060, 0.020), 0.820, 0.850), seed=5),
    "wrap": rag((0.33, 0.31, 0.27), 0.58, [((0.0, -0.12, 1.1), 0.10)], seed=6, weave=600),
    "teeth": ((0.38, 0.32, 0.20), 0.40, 0.0, (0.30, 0.22, 0.12), 0.2, 0.2, 400, 0),
    "claw": ((0.050, 0.040, 0.032), 0.38, 0.0, (0.16, 0.13, 0.10), 0.5, 0.3, 700, 0),
    "tongue": ((0.11, 0.022, 0.022), 0.30, 0.0, (0.14, 0.03, 0.03), 0.2, 0.6, 500, 0),
    "eye": ember(1.0, (1.0, 0.52, 0.16)),
    "blister": ember(0.40, (1.0, 0.30, 0.05)),
    "core": ember(1.0, (1.0, 0.44, 0.10)),
    "plate": ((0.150, 0.155, 0.150), 0.46, 0.75, (0.34, 0.33, 0.31), 1.0, 0.25, 900, 0),
    "hazard": ((0.42, 0.155, 0.022), 0.55, 0.0, (0.11, 0.10, 0.09), 1.0, 0.25, 900, 0),
    "fleshb": flesh(7, [((0.0, -0.20, 1.00), 0.09)], [((0.12, -0.26, 1.12), 0.14), ((-0.15, -0.22, 0.98), 0.13), ((0.0, 0.22, 1.20), 0.16), ((0.0, -0.10, 1.46), 0.07)], tone=(0.180, 0.170, 0.108), bruise=(0.150, 0.062, 0.070), lumps=0.006),
    "fleshr": flesh(9, [((0.12, -0.15, 1.30), 0.07), ((0.45, 0.02, 1.25), 0.07)], [((-0.42, 0.0, 1.25), 0.24), ((-0.62, 0.0, 1.05), 0.20), ((-0.18, -0.10, 1.40), 0.12), ((0.0, 0.12, 1.25), 0.14)], tone=(0.150, 0.126, 0.108), bruise=(0.110, 0.050, 0.055), lumps=0.004),
    "fleshz": flesh(11, [], [((0.0, -0.10, 1.30), 0.20), ((0.0, 0.10, 1.35), 0.16), ((0.0, -0.06, 1.60), 0.10), ((0.45, 0.0, 1.30), 0.14), ((-0.45, 0.0, 1.30), 0.14), ((0.09, 0, 0.85), 0.10), ((-0.09, 0, 0.85), 0.10)], tone=(0.110, 0.104, 0.098), bruise=(0.060, 0.034, 0.038), ribs=(1.08, 1.46), heat=1.0),
}


# ---------------------------------------------------------------- shape helpers

class Noise:
    def __init__(s, seed, n=24):
        s.g, s.n = np.random.default_rng(seed).random((n, n, n)), n

    def __call__(s, co, scale):
        out = 0
        for k, a in ((1, 0.6), (2.1, 0.28), (4.3, 0.12)):
            out = out + a * map_coordinates(s.g, (np.asarray(co) * scale * k % s.n).T, order=1, mode="grid-wrap")
        return out


def tear(g, seed, scale, limit):
    """Remove faces where a noise beats the limit (a function of position, 0..1): ragged hems and holes."""
    f = faces_of(g)
    mid = np.array([g.co[x].mean(0) for x in f])
    v = Noise(seed)(mid, scale)
    edges = {}
    for i, x in enumerate(f):
        for a, b in zip(x, x[1:] + x[:1]):
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
    pair = np.array([e for e in edges.values() if len(e) == 2])

    def vote(x):  # average over neighbouring faces: no single-face holes and no pixel steps
        n, c = np.zeros(len(f)), np.zeros(len(f))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(n, pair[:, a], x[pair[:, b]])
            np.add.at(c, pair[:, a], 1)
        return (x + n) / (1 + c)
    lim = limit(mid)
    keep = (v < lim).astype(float)
    for _ in range(3):
        keep = (vote(keep) > 0.5).astype(float)
    f = [x for x, k in zip(f, keep) if k > 0.5]
    # drop crumbs: keep connected pieces that matter
    parent = np.arange(len(g.co))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for x in f:
        r = root(x[0])
        for i in x[1:]:
            parent[root(i)] = r
    who = np.array([root(x[0]) for x in f])
    ids, n = np.unique(who, return_counts=True)
    good = set(ids[n > max(60, 0.02 * len(f))])
    f = [x for x, w in zip(f, who) if w in good]
    used = np.unique(np.concatenate(f))
    m = np.zeros(len(g.co), int)
    m[used] = np.arange(len(used))
    f = [m[x].tolist() for x in f]
    co = np.asarray(g.co[used], np.float64)
    cnt = {}
    for x in f:
        for a, b in zip(x, x[1:] + x[:1]):
            k = (min(a, b), max(a, b))
            cnt[k] = cnt.get(k, 0) + 1
    rim = np.array([k for k, n in cnt.items() if n == 1])
    for _ in range(3):  # the cut runs along quad edges: smooth it, then fray it
        s_, n_ = np.zeros_like(co), np.zeros(len(co))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(s_, rim[:, a], co[rim[:, b]])
            np.add.at(n_, rim[:, a], 1)
        on = n_ > 0
        co[on] = co[on] * 0.4 + s_[on] / n_[on, None] * 0.6
    rng = np.random.default_rng(seed)
    on = np.unique(rim)
    co[on] += rng.normal(0, 0.0035, (len(on), 3)) + np.array([0, 0, -1.0]) * np.abs(rng.normal(0, 0.006, len(on)))[:, None]
    out = from_faces(co, f, "void")
    out.fm[:] = g.fm[0]
    return out


def dress(h, tag, mat_top, mat_leg, loose=0.018):
    """Loose top and trousers, simulated once per body and cached."""
    os.makedirs(CACHE, exist_ok=True)
    f = f"{CACHE}/rags_{tag}.npz"
    if not os.path.exists(f):
        head, hands_ = h.w("head", "neck_01"), h.w("hand_*", "index*", "middle*", "ring*", "pinky*", "thumb*")
        legs, arms, z = h.w("thigh*", "calf*", "foot*", "ball*"), h.w("upperarm*", "lowerarm*"), h.co[:, 2]
        waist, ankle = h.j("spine_01")[2], h.j("foot_l")[2]
        cl = lambda x: np.clip(x, 0, 1)
        skin = from_faces(relax(h.co, h.faces, 14, hold=(hands_ > 0.3) | (head > 0.3)), h.faces, mat_top)
        pin = cl(cl((head - 0.15) * 3) + cl((waist - 0.12 - z) / 0.03) * 0.6)
        top = garment(h, (head < 0.45) & (hands_ < 0.5) & (legs < 0.6) & (z > waist - 0.16), mat_top, loose=loose + 0.006 * (arms > 0.5), grow=0.10, frames=34, pin=pin, smooth=14, bend=0.5, colliders=skin)
        pin = cl(cl((z - waist) / 0.04))
        leg = garment(h, (z < waist + 0.05) & (hands_ < 0.01) & (arms < 0.01) & (z > ankle + 0.02), mat_leg, loose=loose + 0.010 * cl((0.85 - z) / 0.2), grow=0.11, frames=34, pin=pin, smooth=14, bend=0.5, colliders=skin)
        np.savez(f, **{k + n: getattr(g, n) for k, g in (("j", top), ("t", leg)) for n in ("co", "li", "fs")})
    d = np.load(f)
    return [from_faces(d[k + "co"], np.split(d[k + "li"], np.cumsum(d[k + "fs"])[:-1]), m) for k, m in (("j", mat_top), ("t", mat_leg))]


def skin(h, sk, mat, mask, name, tris, only=None, detail=1.0):
    g, _ = h.region(mask, mat)
    sub = to_object(g, "s", weighted=False)
    s = sub.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 1
    apply_mods(sub)
    hi = mesh_geo(sub)
    bpy.data.objects.remove(sub)
    sk.add(decimate(g, tris), name, hi=hi, only=only)


def head_parts(h, sk, eye="eye"):
    for s in "lr":
        e = h.part(f"{s}-eye", eye)
        sk.add(decimate(e, 60), "eye" + s, bones={"head": 1})
    teeth = merge([decimate(h.part("upper-teeth", "teeth"), 200), decimate(h.part("lower-teeth", "teeth"), 200)])
    sk.add(teeth, "teeth", bones={"head": 1})
    sk.add(decimate(h.part("tongue", "tongue"), 70), "tongue", bones={"head": 1})


def claws(h, sk, size=1.0, mat="claw"):
    for s in "lr":
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            a, b = h.j(f"{f}_03_{s}"), h.j(f"{f}_03_{s}", "tail")
            d = (b - a) / np.linalg.norm(b - a)
            L = np.linalg.norm(b - a)
            tip = h.co[(h.w(f"{f}_03_{s}") > 0.5)]
            r = 0.0052 * size
            e = a + d * max((tip - a).dot(d).max() - 0.006, L * 0.8)
            down = np.array([0, 0, -1.0]) - d * (-d[2])
            down /= max(np.linalg.norm(down), 1e-6)
            path = [e - d * 0.006 * size, e + d * 0.008 * size, e + d * 0.017 * size + down * 0.004 * size, e + d * 0.024 * size + down * 0.010 * size]
            rings, faces = [], []
            x = np.cross(d, down)
            for k, p in enumerate(path):
                rr = r * (1.0, 0.95, 0.62, 0.08)[k]
                rings += [p + x * math.cos(t) * rr + np.cross(x, d) * math.sin(t) * rr * 0.7 for t in np.arange(4) * 2 * math.pi / 4]
            for k in range(len(path) - 1):
                faces += [[k * 4 + i, k * 4 + (i + 1) % 4, (k + 1) * 4 + (i + 1) % 4, (k + 1) * 4 + i] for i in range(4)]
            g = from_faces(np.array(rings), faces, mat)
            c = g.co.mean(0)
            f0 = faces[0]
            if np.dot(np.cross(g.co[f0[1]] - g.co[f0[0]], g.co[f0[2]] - g.co[f0[0]]), g.co[f0].mean(0) - g.co[:4].mean(0)) < 0:
                g.flip()
            sk.add(g, f"claw{f}{s}", bones={f"{f}_03_{s}": 1})


# ---------------------------------------------------------------- the everyday three

def technician(h, sk):
    """Laboratory staff: scrubs in rags, one sleeve gone."""
    z, arms, x = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*"), h.co[:, 0]
    top, leg = dress(h, "thin", "scrub", "scrubt")
    el = abs(h.j("lowerarm_l")[0])
    hem = h.j("pelvis")[2] - 0.06
    top = tear(top, 3, 15, lambda p: np.where(np.abs(p[:, 0]) > 0.19, np.where(p[:, 0] > 0, np.clip((el * 0.86 - np.abs(p[:, 0])) / 0.07, 0, 1.2), np.clip((el * 1.35 - np.abs(p[:, 0])) / 0.10, 0, 1.2)), 0.35 + np.clip((p[:, 2] - hem) / 0.09, 0, 0.42)))
    leg = tear(leg, 4, 13, lambda p: np.where(p[:, 0] > 0, 0.30 + np.clip((p[:, 2] - 0.14) / 0.16, 0, 0.45), 0.30 + np.clip((p[:, 2] - 0.34) / 0.14, 0, 0.45)))
    skin(h, sk, "flesh0", (h.w("head", "neck_01") > 0.02) | (z > h.j("neck_01")[2] - 0.10) & (arms < 0.5), "head", 1500)
    skin(h, sk, "flesh0", (arms > 0.4), "arms", 1500)
    skin(h, sk, "flesh0", (z < 0.62) & (arms < 0.1), "legs", 620)
    sk.add(decimate(top, 1150), "top", hi=top)
    sk.add(decimate(leg, 1000), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    w, _ = torso_wrap(h)
    sk.add(w(merge([box((0.055, 0.003, 0.085), "polymer", (0, 0.002, 0), bevel=0.001), box((0.045, 0.001, 0.05), "teal", (0, 0.0042, -0.008), bevel=0), box((0.02, 0.006, 0.014), "darksteel", (0, 0.003, 0.046), bevel=0.001)]), 24, 1.24 - 0.90, stiff=True, lift=-0.004), "badge", bones={"spine_03": 1})


def guard(h, sk):
    """Facility security: shirt in tatters, belt, knee pads, boots still on."""
    z, arms = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*")
    top, leg = dress(h, "thin", "guard", "guardt")
    el = abs(h.j("lowerarm_l")[0])
    top = tear(top, 8, 12, lambda p: np.where(np.abs(p[:, 0]) > 0.19, np.where(p[:, 0] < 0, np.clip((el * 0.72 - np.abs(p[:, 0])) / 0.06, 0, 1.2), np.clip((el * 1.9 - np.abs(p[:, 0])) / 0.10, 0, 0.72)), 0.66 + 0.2 * (p[:, 2] > 1.3)))
    leg = tear(leg, 9, 16, lambda p: 0.74 + 0 * p[:, 2])
    skin(h, sk, "flesh1", (h.w("head", "neck_01") > 0.02) | (z > h.j("neck_01")[2] - 0.10) & (arms < 0.5), "head", 1500)
    skin(h, sk, "flesh1", (arms > 0.4), "arms", 1500)
    tor = (h.w("head") < 0.3) & (arms < 0.6) & (z > h.j("pelvis")[2]) & (z < h.j("neck_01")[2] - 0.02)
    skin(h, sk, "flesh1", tor, "torso", 420)
    skin(h, sk, "flesh1", (z > 0.25) & (z < 0.75) & (arms < 0.1), "knees", 260)
    sk.add(decimate(top, 1000), "top", hi=top)
    sk.add(decimate(leg, 1000), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    boots(h, sk, "leather")
    sk.parts = [q for q in sk.parts if not q[0].startswith("lace")]
    w, _ = torso_wrap(h)
    Z = h.j("pelvis")[2] + 0.02 - 0.90
    belt = [strap(w, 0, 360, max(Z, 0.03), max(Z, 0.03), 0.045, 0.010, "web_h", 24, lift=-0.012)]
    belt += [w(pouch(0.075, 0.09, 0.040, "cord_h", web="web_h"), a, max(Z, 0.03) - 0.02, stiff=True, lift=-0.010) for a in (58, -66, 140)]
    sk.add(merge(belt), "belt", bones={"pelvis": 0.8, "spine_01": 0.2})
    sh = h.j("upperarm_l")
    sk.add(head_pad(sh, 1, "shell_h"), "pauldron", bones={"upperarm_l": 0.75, "clavicle_l": 0.25})


def subject(h, sk):
    """Test subject: bare chest burning from inside, patient trousers, restraints and a monitoring collar."""
    z, arms = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*")
    _, leg = dress(h, "thin", "scrub", "gown")
    leg = tear(leg, 12, 14, lambda p: np.where(p[:, 0] < 0, 0.30 + np.clip((p[:, 2] - 0.20) / 0.18, 0, 0.42), 0.28 + np.clip((p[:, 2] - 0.48) / 0.12, 0, 0.44)))
    skin(h, sk, "flesh2", (arms < 0.5) & (z > h.j("neck_01")[2] - 0.05), "head", 1450)
    skin(h, sk, "flesh2", (arms > 0.3), "arms", 1500)
    skin(h, sk, "flesh2", (arms < 0.6) & (z > h.j("pelvis")[2] - 0.05) & (z < h.j("neck_01")[2] + 0.02), "torso", 900)
    skin(h, sk, "flesh2", (z < 0.72) & (arms < 0.1), "legs", 700)
    sk.add(decimate(leg, 950), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    n0 = h.j("neck_01")
    neck, _ = h.region(h.w("neck_01", "head", "spine_03") > 0.5, "wrap")
    nw = Wrap([neck], n0 + np.array([0, -0.004, -0.01]), n0 + np.array([0, -0.020, 0.07]), 0.25, 36, 8, 2)
    col = [strap(nw, 0, 360, 0.030, 0.030, 0.026, 0.007, "plate", 22, lift=0.004), nw(merge([box((0.045, 0.022, 0.034), "polymer", (0, 0.010, 0), bevel=0.003), box((0.012, 0.004, 0.006), "core", (0.010, 0.022, 0.006), bevel=0)]), 150, 0.030, stiff=True, lift=0.008)]
    sk.add(merge(col), "collar", bones={"neck_01": 0.7, "spine_03": 0.3})
    for s in "lr":
        o, e = h.j("hand_" + s), h.j("lowerarm_" + s)
        arm = h.region(h.w("lowerarm_" + s, "hand_" + s) > 0.5, "wrap", 0.002)[0]
        w = Wrap([arm], e + (o - e) * 0.55, o, 0.12, 24, 10, 1)
        sk.add(merge([strap(w, 0, 360, w.len * 0.72, w.len * 0.72, 0.040, 0.006, "leather", 18), strap(w, 0, 360, w.len * 0.25, w.len * 0.36, 0.030, 0.003, "wrap", 18), strap(w, 0, 360, w.len * 0.44, w.len * 0.36, 0.030, 0.004, "wrap", 18)]), "cuff" + s, only=["lowerarm_" + s, "hand_" + s])
    belly, _ = h.region((arms < 0.2) & (z > 0.90) & (z < 1.25), "wrap", 0.002, 4)
    w = Wrap([belly], (0, h.j("spine_01")[1], 0.93), (0, h.j("spine_02")[1], 1.20), 0.4, 48, 16, 2)
    sk.add(merge([strap(w, 0, 360, 0.105, 0.150, 0.055, 0.004, "wrap", 30, lift=0.001), strap(w, 0, 360, 0.165, 0.110, 0.050, 0.005, "wrap", 30, lift=0.002)]), "bandage", only=["spine*", "pelvis"])


# ---------------------------------------------------------------- the big ones

def swell(h, bone_from, bone_to, k, lo=0.0, hi=1.0):
    """Thicken a limb around its bone."""
    a, b = h.j(bone_from), h.j(bone_to)
    d = (b - a) / np.linalg.norm(b - a)
    t = ((h.co - a) @ d) / np.linalg.norm(b - a)
    ax = a + np.outer(t * np.linalg.norm(b - a), d)
    side = bone_from[-1]
    m = h.w(f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}", *[f"{f}*{side}" for f in ()]) * np.clip((t - lo + 0.25) / 0.25, 0, 1) * np.clip((hi + 0.25 - t) / 0.25, 0, 1)
    h.co = h.co + (h.co - ax) * (k * m)[:, None]


def bloater(h, sk):
    z, arms = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*")
    _, leg = dress(h, "bloater", "scrub", "gown", 0.012)
    leg = tear(leg, 21, 12, lambda p: 0.30 + np.clip((p[:, 2] - 0.40) / 0.16, 0, 0.45))
    skin(h, sk, "fleshb", (arms < 0.5) & (z > h.j("neck_01")[2] - 0.06), "head", 1500)
    skin(h, sk, "fleshb", arms > 0.3, "arms", 1600)
    skin(h, sk, "fleshb", (arms < 0.6) & (z > h.j("pelvis")[2] - 0.08) & (z < h.j("neck_01")[2] + 0.02), "torso", 1700)
    skin(h, sk, "fleshb", (z < 0.75) & (arms < 0.1), "legs", 800)
    sk.add(decimate(leg, 1000), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    rng, tree, parts = np.random.default_rng(5), h.bvh, []
    spots = [(-1, 0.02, 1.42, 0.055), (1, 0.05, 1.40, 0.048)]
    for i in range(24):  # blisters: on the belly, the back and the shoulders
        a = rng.uniform(0, 2 * math.pi)
        zz = rng.uniform(0.96, 1.48)
        d = Vector((math.sin(a), -math.cos(a), 0))
        hit = tree.ray_cast(Vector((0, 0, zz)) + d * 0.9, -d, 0.9)
        if hit[0] is None or abs(hit[0].x) > 0.26:
            continue
        r = rng.uniform(0.014, 0.042)
        p = np.array(hit[0]) + np.array(hit[1]) * r * 0.15
        parts.append(blob((r, r, r * 0.9), "blister" if rng.random() < 0.6 else "fleshb", tuple(p), e=(1, 1), seg=(8, 5)))
    sk.add(merge(parts), "blisters", only=["spine*", "pelvis", "clavicle*", "neck_01"])


def brute(h, sk):
    z, arms = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*")
    _, leg = dress(h, "brute", "guard", "guardt", 0.014)
    leg = tear(leg, 31, 12, lambda p: 0.72 + 0 * p[:, 0])
    skin(h, sk, "fleshr", (arms < 0.5) & (z > h.j("neck_01")[2] - 0.06), "head", 1400)
    skin(h, sk, "fleshr", arms > 0.3, "arms", 2200)
    skin(h, sk, "fleshr", (arms < 0.6) & (z > h.j("pelvis")[2] - 0.08) & (z < h.j("neck_01")[2] + 0.02), "torso", 1500)
    sk.add(decimate(leg, 1200), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    boots(h, sk, "leather")
    w, _ = torso_wrap(h)
    Z = lambda q: q - 0.90
    top = h.j("neck_01")[2]
    rivets = lambda g, pts: merge([g] + [cyl(0.008, 0.008, "darksteel", (x, 0.030, zz), (-90, 0, 0), seg=8, bevel=0.002) for x, zz in pts])
    chest = rivets(plate(0.40, 0.30, 0.026, "plate", c=0.07), [(-0.16, -0.12), (0.16, -0.12), (-0.11, 0.12), (0.11, 0.12)])
    back = rivets(plate(0.38, 0.34, 0.026, "plate", c=0.07), [(-0.15, -0.14), (0.15, -0.14), (-0.11, 0.14), (0.11, 0.14)])
    gear_ = [w(chest, 0, Z(top - 0.24), lift=0.022), w(back, 180, Z(top - 0.24), lift=0.012), w(densify(box((0.30, 0.004, 0.05), "hazard", (0, 0.030, -0.085), bevel=0.001), 0.06), 0, Z(top - 0.24), lift=0.022)]
    gear_ += [strap(w, s * 48, s * 132, Z(top - 0.30) + dz, Z(top - 0.30) + dz, 0.050, 0.010, "leather", 8, lift=0.004) for s in (-1, 1) for dz in (-0.05, 0.06)]
    gear_ += [w(merge([cyl(0.050, 0.34, "hazard", (x, 0.07, 0), seg=16, bevel=0.012, bseg=2) for x in (-0.065, 0.065)] + [box((0.25, 0.03, 0.03), "darksteel", (0, 0.03, zz), bevel=0.004) for zz in (-0.09, 0.09)] + [cyl(0.016, 0.05, "darksteel", (x, 0.07, 0.19), seg=10, bevel=0.003) for x in (-0.065, 0.065)]), 180, Z(top - 0.22), stiff=True, lift=0.036)]
    sk.add(merge(gear_), "harness", bones={"spine_03": 0.7, "spine_02": 0.3})
    belt = [strap(w, 0, 360, max(Z(h.j("pelvis")[2] + 0.03), 0.03), max(Z(h.j("pelvis")[2] + 0.03), 0.03), 0.075, 0.016, "leather", 28, lift=-0.010), w(box((0.10, 0.018, 0.085), "plate", (0, 0.009, 0), bevel=0.006), 0, max(Z(h.j("pelvis")[2] + 0.03), 0.03), stiff=True, lift=0.008)]
    sk.add(merge(belt), "belt", bones={"pelvis": 0.8, "spine_01": 0.2})
    # head cage and shoulder plate
    hd = h.j("head")
    pts = h.co[h.w("head") > 0.6]
    cy, hw, front, crown = pts[:, 1].mean(), pts[:, 0].max() + 0.022, pts[:, 1].min() - 0.028, pts[:, 2].max() + 0.018
    bars = [sweep([(s * hw, cy + 0.02, hd[2] - 0.02), (s * hw * 1.02, cy + 0.01, crown - 0.07), (s * hw * 0.66, cy + 0.01, crown - 0.01), (0, cy + 0.01, crown + 0.006)], rect(0.022, 0.008, 0.002), "plate", up=(0, 1, 0)) for s in (-1, 1)]
    bars += [sweep([(-hw, cy + 0.01, zz), (-hw * 0.72, front + 0.02, zz), (0, front, zz), (hw * 0.72, front + 0.02, zz), (hw, cy + 0.01, zz)], circle(0.006, 6), "darksteel") for zz in (hd[2] + 0.005, hd[2] + 0.095)]
    bars += [sweep([(x, front + abs(x) * 0.30, hd[2] - 0.015), (x, front + abs(x) * 0.30, hd[2] + 0.115)], circle(0.0055, 6), "darksteel") for x in (-0.045, 0.0, 0.045)]
    sk.add(merge(bars), "cage", bones={"head": 1})
    for s, side in ((1, "l"),):
        pad = head_pad(h.j("upperarm_" + side), s, "plate")
        c = pad.co.mean(0)
        pad.co = ((pad.co - c) * 1.38 + c + np.array([s * 0.004, 0, 0.020])).astype(np.float32)
        sk.add(pad, "pauldron" + side, bones={"upperarm_" + side: 0.7, "clavicle_" + side: 0.3})
    # bone spurs on the burning arm
    rng, a, b, spurs = np.random.default_rng(3), h.j("upperarm_r"), h.j("hand_r"), []
    for k in range(9):
        t = 0.06 + k * 0.10
        p = a + (b - a) * t
        hit = h.bvh.ray_cast(Vector(p) + Vector((0, 0, 0.5)), Vector((0, rng.uniform(-0.15, 0.15), -1)).normalized(), 0.6)
        if hit[0] is None:
            continue
        L = rng.uniform(0.05, 0.11) * (1.2 - t * 0.5)
        q = np.array(hit[0])
        spurs.append(sweep([tuple(q - np.array([0, 0, 0.012])), tuple(q + np.array([-0.012, 0.0, L * 0.55])), tuple(q + np.array([-0.035, 0.01, L]))], circle(0.011, 6), "claw", scale=[1.0, 0.7, 0.08]))
    sk.add(merge(spurs), "spurs", only=["upperarm_r", "lowerarm_r", "clavicle_r"])


def zero(h, sk):
    z, arms = h.co[:, 2], h.w("upperarm*", "lowerarm*", "hand*", "index*", "middle*", "ring*", "pinky*", "thumb*")
    _, leg = dress(h, "zero", "scrub", "wrap", 0.012)
    leg = tear(leg, 41, 11, lambda p: 0.26 + np.clip((p[:, 2] - 0.55) / 0.25, 0, 0.40))
    skin(h, sk, "fleshz", (arms < 0.5) & (z > h.j("neck_01")[2] - 0.06), "head", 1700)
    skin(h, sk, "fleshz", arms > 0.3, "arms", 2200)
    skin(h, sk, "fleshz", (arms < 0.6) & (z > h.j("pelvis")[2] - 0.08) & (z < h.j("neck_01")[2] + 0.02), "torso", 1600)
    skin(h, sk, "fleshz", (z < 0.95) & (arms < 0.1), "legs", 1300)
    sk.add(decimate(leg, 900), "leg", hi=leg, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
    w, _ = torso_wrap(h)
    Z = lambda q: q - 0.90
    top = h.j("neck_01")[2]
    # the containment frame: a ring behind the head, rods into the spine, a heart that will not stop burning
    hd = h.j("head")
    c = np.array([0, hd[1] + 0.115, hd[2] + 0.07])
    ring = [(0.20 * math.sin(a), 0.0, 0.20 * math.cos(a)) for a in np.linspace(math.radians(-140), math.radians(140), 23)]
    halo = [sweep([tuple(c + np.array(p)) for p in ring], rect(0.016, 0.020, 0.003), "plate", up=(0, 1, 0))]
    for k, a in enumerate(np.radians([-132, -96, -60, -30, 0, 30, 60, 96, 132])):
        d = np.array([math.sin(a), 0, math.cos(a)])
        L = (0.07, 0.10, 0.13, 0.10, 0.17, 0.10, 0.13, 0.10, 0.07)[k]
        halo.append(sweep([tuple(c + d * 0.195), tuple(c + d * (0.20 + L * 0.5) + np.array([0, 0.012, 0])), tuple(c + d * (0.20 + L) + np.array([0, 0.035, 0]))], circle(0.0085, 6), "plate", scale=[1, 0.7, 0.12]))
        halo.append(blob((0.010, 0.010, 0.010), "core", tuple(c + d * 0.20 + np.array([0, -0.014, 0])), e=(1, 1), seg=(8, 5)))
    halo += [sweep([tuple(c + np.array([s * 0.125, 0.0, -0.155])), (s * 0.07, hd[1] + 0.13, top - 0.02), (s * 0.05, hd[1] + 0.105, top - 0.16)], circle(0.009, 7), "darksteel") for s in (-1, 1)]
    sk.add(merge(halo), "halo", bones={"spine_03": 0.55, "neck_01": 0.45})
    heart = w(merge([cyl(0.062, 0.022, "plate", (0, 0.010, 0), (-90, 0, 0), seg=18, bevel=0.005, bseg=2), cyl(0.044, 0.018, "core", (0, 0.018, 0), (-90, 0, 0), seg=16, bevel=0.006, bseg=2), *[box((0.016, 0.016, 0.050), "darksteel", (math.cos(a) * 0.060, 0.016, math.sin(a) * 0.060), (0, 90 - math.degrees(a), 0), bevel=0.003) for a in np.arange(6) * math.pi / 3]]), 0, Z(top - 0.20), stiff=True, lift=-0.022)
    bands = [strap(w, s * 14, s * 176, Z(top - 0.20) + dz, Z(top - 0.20) + dz * 1.9, 0.020, 0.008, "plate", 14, lift=-0.027) for s in (-1, 1) for dz in (-0.045, 0.045)]
    sk.add(merge([heart, *bands]), "frame", bones={"spine_03": 0.7, "spine_02": 0.3})
    for s in "lr":
        sg = 1 if s == "l" else -1
        o, e, u = h.j("hand_" + s), h.j("lowerarm_" + s), h.j("upperarm_" + s)
        arm = h.region(h.w("lowerarm_" + s, "hand_" + s) > 0.5, "wrap", 0.002)[0]
        q = Wrap([arm], e + (o - e) * 0.10, o, 0.16, 24, 12, 1)
        sk.add(merge([strap(q, 0, 360, q.len * f, q.len * f, 0.024, 0.008, "plate", 18) for f in (0.30, 0.80)]), "shackle" + s, only=["lowerarm_" + s, "hand_" + s])
        # torn cables from the back to the forearm
        p0 = np.array([sg * 0.07, hd[1] + 0.11, top - 0.10])
        pts = [p0, p0 + np.array([sg * 0.10, 0.10, -0.10]), p0 + np.array([sg * 0.12, 0.13, -0.34]), p0 + np.array([sg * 0.07, 0.11, -0.55])]
        sk.add(sweep([tuple(p) for p in pts], circle(0.010, 6), "rubber"), "cable" + s, bones={"spine_03": 0.6, "spine_02": 0.4})


BIG = {"bloater": (bloater, 0.8), "brute": (brute, 1.5), "zero": (zero, 1.9)}


def build(name, look=False):
    t0 = time.time()
    reset()
    makers = [technician, guard, subject] if name == "infected" else [BIG[name][0]]
    base = Human(THIN if name == "infected" else BODY[name])
    if name != "infected":
        base.resize(1.78)
    if name == "brute":
        swell(base, "upperarm_r", "lowerarm_r", 0.38)
        swell(base, "lowerarm_r", "hand_r", 0.42)
        base.nrm = vnormals(base.co, base.tri)
        base.bvh = BVHTree.FromPolygons(base.co.tolist(), base.faces)
    men = []
    for i, make in enumerate(makers):
        h = Human({**THIN, **{k: v for k, v in FACES[i].items()}}) if name == "infected" else base
        h.bones = base.bones
        sk = Skinner(h)
        make(h, sk)
        head_parts(h, sk)
        claws(h, sk, 1.0 if name == "infected" else BIG[name][1])
        obs = sk.objects()
        for o, _, hi in obs:
            for q in (o, hi):
                if q is not None:
                    q.location.x = i * 3.0
        men.append((sk, obs))
        print(name, i, sum(len(p.vertices) - 2 for o, _, _ in obs for p in o.data.polygons), "tris", {o.name.split(".")[0]: sum(len(p.vertices) - 2 for p in o.data.polygons) for o, _, _ in obs} if look else "", f"{time.time() - t0:.0f}s", flush=True)
    every = [x for _, obs in men for x in obs]
    if look:
        P = os.environ.get("PREVIEW_DIR", "/tmp")
        bpy.context.view_layer.update()
        show = [hi or o for o, _, hi in every]
        for o, _, hi in every:
            o.hide_render = hi is not None
        n = len(men)
        for o in show:
            o.location.x = o.location.x / 3.0 * 1.15
        for k, y in (("f", -1), ("b", 1)) if "--back" in sys.argv else (("f", -1),):
            bl.look(show, f"{P}/look_{name}_{k}.jpg", surfaces=SURF, cam=((n - 1) * 0.575 - 0.9 * y * -1, y * (3.4 + 0.9 * (n - 1)), 1.5), look=((n - 1) * 0.575, 0, 0.95), fov=34 if n == 1 else 44, res=(640 if n == 1 else 1200, 850), samples=6, sun=4.0)
        bl.look(show, f"{P}/look_{name}_h.jpg", surfaces=SURF, cam=(0.35, -1.0, base.j("head")[2] + 0.12), look=(0, 0, base.j("head")[2] - 0.02), fov=34, res=(560, 560), samples=6, sun=4.0)
        return
    bl.unwrap([o for o, _, _ in every], margin=0.0014, angle=66)
    out = f"{OUT}/{name}"
    hi = {o: x for o, _, x in every if x is not None}
    bl.bake_set([o for o, _, _ in every], out, 2048, 512, surfaces=SURF, hi=hi, cage=0.016, edge=0.002, ao_dist=0.05)
    for x in hi.values():
        bpy.data.objects.remove(x)
    arm = men[0][0].armature()
    bodies = []
    for i, (sk, obs) in enumerate(men):
        for o, _, _ in obs:
            o.location.x = 0
            o.data.color_attributes.remove(o.data.color_attributes[0])
            o.data.materials.clear()
            o.data.materials.append(blender_mat("character"))
        bodies.append(sk.bind([(o, W) for o, W, _ in obs], arm, f"infected{i}" if name == "infected" else name))
    export_glb(out + ".glb", [arm, *bodies], vertex_color="NONE", export_skins=True, export_def_bones=False)
    print(name, "done", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    for a in [x for x in sys.argv[1:] if not x.startswith("--")] or ["infected", "bloater", "brute", "zero"]:
        build(a, "--look" in sys.argv)
