"""FROSTLINE: a radar station on a polar shelf, before dawn. Three lanes between the west yard and the fuel depot in the east:
the snowfield with the great dish in the north, the station under its radome in the middle, the service road with garage and generators in the south.
Run: /opt/bpy/bin/python art/maps/frostline.py [--draft | --look out.png x,y,z x,y,z [lens]]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import modlib
import props as P
from fx import noise
from mapkit import *
from modlib import Geo, mat_id
from props import *
from props_arctic import *
from props_lab import bench, console, hood, nitrogen, pump, transformer

m = Map("frostline", "Frostline", sky=f"{GAME}/textures/sky_polar.webp", sky_power=1.15, sky_bake=2.1, bounds=(-37, 37, -25, 24), floors=[0.0, 1.0, 2.7, 4.7], snow=1.0, gain=1.2, pages=2, levels=5,
        moon=dict(aim=(-0.46, 0.36, -0.81), color=(0.64, 0.77, 1.0), power=0.30), env=dict(sky="polar", fog=(0.050, 0.078, 0.108), fog_density=0.009, glow=0.7, exposure=1.5, snowfall=0.8, ambience="arctic", glitter=(0.10, 0.42, 0.30)),
        areas=[(-37, 37, -25, 24, (52, 60, 68)), (-15, 13, -3, 8.2, (66, 72, 76)), (-13, 13, -20.5, -11, (62, 68, 70)), (18.6, 27.6, -0.5, 4.9, (62, 68, 70))])
rng = np.random.default_rng(23)
S0, SC, SR = 1.0, 4.2, 4.7  # station: floor, ceiling, roof deck
X0, X1, Y0, Y1 = -15.0, 13.0, -3.0, 8.2
GX0, GX1, GY0, GY1, GF, GH, GR, MZ = -13.0, 13.0, -20.5, -11.0, 0.05, 4.9, 6.4, 2.7  # garage: floor, eaves, ridge, loft
DX, DY = -0.7, 2.6  # middle of the radome
RED_, TRIM, SKIRT, CREAM, TEAL_ = "#8c3a26", "#c3c4ba", "#39444a", "#a8a491", "#4d6a6c"
A = lambda f, x, y, r=0, z=0.0, **k: m.put(f, (x, y, z), r, **k)

# ================================================================ snow
NA, NB = noise(512, 2.2, 90), noise(512, 1.7, 91)


def tex(a, u, v):
    u, v = u % 512, v % 512
    i, j = int(u), int(v)
    fu, fv, i2, j2 = u - i, v - j, (i + 1) % 512, (j + 1) % 512
    return (a[j, i] * (1 - fu) + a[j, i2] * fu) * (1 - fv) + (a[j2, i] * (1 - fu) + a[j2, i2] * fu) * fv


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def beside(x, y, a, b):
    """Distance from a point to a line segment."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(max(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0), 1)
    return math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


# cleared ground: rectangle, height, width of the slope around it
FLAT = [((-36, -19, -13, 7), 0.0, 3.0), ((-24, 36, -10.9, -5.4), 0.0, 1.6), ((-15, 13, -6.2, 8.2), -0.05, 0.9), ((-13, 13, -20.5, -11), -0.05, 0.8), ((15, 36, -14, 8), 0.0, 2.5), ((-14, 36, -24.6, -20), 0.0, 1.5),
        ((-20, -14, 1, 4.5), 0.0, 1.5), ((-13.2, -10.2, 8, 12.4), 0.0, 1.6), ((-2.2, 3.4, 8, 11), 0.0, 1.6), ((-1, 6.5, 13.0, 20.6), 0.0, 1.6), ((15.5, 27, 10.6, 20.6), 0.0, 2.2), ((-22, -13, -17, -11), 0.0, 2.0), ((12, 20, 0, 5), 0.0, 1.5)]
# wind-blown drifts: middle, half sizes, turn, height
DRIFT = [(-7.0, 9.0, 3.2, 1.1, 0, 0.85), (6.4, 9.2, 3.0, 1.2, 0, 0.95), (11.8, 9.3, 2.0, 1.1, 0, 0.7), (-15.9, 6.6, 1.0, 1.6, 0, 0.7), (-16.0, -1.6, 1.0, 1.5, 0, 0.75), (14.0, 6.6, 0.9, 1.6, 0, 0.6), (-4.0, -10.6, 2.6, 0.7, 0, 0.45), (-11.6, -10.5, 1.6, 0.7, 0, 0.5), (11.2, -10.5, 1.4, 0.7, 0, 0.5),
         (-13.9, -12.2, 0.9, 1.2, 0, 0.55), (13.9, -12.2, 0.9, 1.0, 0, 0.5), (-20.5, 15.2, 4.6, 1.2, 12, 0.9), (-10.0, 18.9, 4.2, 1.3, -16, 1.15), (9.8, 17.6, 1.3, 3.4, 12, 0.95), (13.2, 9.6, 3.2, 1.0, 20, 0.7), (-27.0, 11.2, 3.4, 1.2, 8, 0.9), (29.5, 14.5, 1.6, 4.0, 0, 1.1), (-5.5, 12.6, 2.4, 0.9, 24, 0.55), (31, -18.5, 3.5, 1.4, 20, 0.8), (-29, -18.5, 3.2, 1.3, -14, 0.9), (17.0, 22.4, 7.0, 1.3, 0, 0.9), (-27.0, 21.6, 7.0, 1.5, 6, 1.0)]


def H(x, y):
    """Height of the snow."""
    h = (tex(NA, x * 6, y * 6) - 0.28) * 1.15 + (tex(NB, (x * 0.92 + y * 0.39) * 7, (y * 0.92 - x * 0.39) * 24) - 0.5) * 0.34
    h += ease(21.0, 30.0, y) * 2.6
    for r, z, soft in FLAT:
        k = 1 - ease(0, soft, math.hypot(max(r[0] - x, 0, x - r[1]), max(r[2] - y, 0, y - r[3])))
        h += (z + (tex(NB, x * 31, y * 31) - 0.5) * 0.07 - h) * k
    for cx, cy, rx, ry, t, z in DRIFT:
        if abs(x - cx) < 9 and abs(y - cy) < 9:
            a = math.radians(t)
            u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), (y - cy) * math.cos(a) - (x - cx) * math.sin(a)
            h += z * math.exp(-((u / rx) ** 2 + (v / ry) ** 2)) * (0.85 + 0.3 * tex(NB, x * 20, y * 20))
    return h


# where boots and tracks have packed and soiled the snow: line, half width, strength
TRACK = [((-36, -8.0), (36, -8.0), 2.4, 1.0), ((-27, -8), (-27, 9), 2.0, 0.7), ((-18.5, 2.6), (-27, 2.6), 1.1, 0.8), ((16.4, 2.6), (34, 2.6), 1.4, 0.8), ((-11.6, 11.5), (2, 11.3), 0.9, 0.6), ((2, 11.3), (2.4, 14.5), 1.2, 0.7), ((2, 11.3), (17, 11.6), 0.9, 0.5), ((-11.6, 11.5), (-24, 13.4), 0.9, 0.6),
         ((24, -8), (24, 11.5), 2.0, 0.8), ((-14, -15.5), (-24, -11), 2.4, 1.0), ((14, -15.5), (24, -10), 2.4, 1.0), ((-22, -22.2), (30, -22.2), 0.8, 0.5), ((-2, -6), (-2, -8), 1.2, 0.8), ((11, -6), (11, -8), 1.0, 0.8), ((-30, -14), (-30, 14), 1.0, 0.5), ((31, -14), (31, 12), 1.0, 0.5)]


def soil(x, y):
    d = max(k * (1 - ease(w * 0.45, w * 1.25, beside(x, y, a, b))) for a, b, w, k in TRACK)
    d = min(1, d * (0.55 + 0.9 * tex(NB, x * 23 + 90, y * 23)))
    low = 0.94 + 0.06 * tex(NA, x * 11 + 200, y * 11)
    return tuple(low * (1 - d * k) for k in (0.46, 0.49, 0.53))


def ground(x0, x1, y0, y1, step, cuts=(), dz=0.0, color=True):
    """Snow surface in triangles, left out where buildings stand."""
    X, Y = np.linspace(x0, x1, round((x1 - x0) / step) + 1), np.linspace(y0, y1, round((y1 - y0) / step) + 1)
    co = np.array([(x, y, H(x, y) + dz) for y in Y for x in X], np.float32)
    n, li = len(X), []
    for j in range(len(Y) - 1):
        for i in range(n - 1):
            if any(c[0] <= X[i] and X[i + 1] <= c[1] and c[2] <= Y[j] and Y[j + 1] <= c[3] for c in cuts):
                continue
            a, b, c, d = j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i
            li += [a, b, c, a, c, d] if abs(co[a, 2] - co[c, 2]) < abs(co[b, 2] - co[d, 2]) else [a, b, d, b, c, d]
    li = np.array(li, np.int32)
    col = np.array([soil(x, y) if color else (0.97,) * 3 for y in Y for x in X], np.float32)
    return Geo(co, li, np.full(len(li) // 3, 3, np.int32), co[li, :2] / 3.0, np.full(len(li) // 3, mat_id("snow"), np.int32), col[li])


STATION_IN, GARAGE_IN, DISH_IN = (X0 + 0.1, X1 - 0.1, Y0 + 0.1, Y1 - 0.1), (GX0 + 0.1, GX1 - 0.1, GY0 + 0.1, GY1 - 0.1), (0.7, 4.3, 15.7, 19.3)
m.add(ground(-38, 38, -24.6, 26, 0.8, (STATION_IN, GARAGE_IN, DISH_IN)), dens=0.62, col="mesh", surf="snow")
# the land beyond the fences
for x0, x1, y0, y1 in ((-74, -37, -24, 46), (37, 74, -24, 46)):
    m.add(ground(x0, x1, y0, y1, 3.7, dz=-0.12, color=False), lit="vx", zone="far")


def G(f, x, y, r=0, dz=-0.04, **k):
    """Puts a prop on the snow."""
    m.put(f, (x, y, H(x, y) + dz), r, **k)


def crag(path, top, base=-0.8, seed=0, step=1.25, rows=8, lean=0.42, c="#4c5359", zone=None, col=True):
    """Rock face along a path, with the open side on its right. top(t) gives the height along it."""
    pts = [tuple(np.asarray(a) + (np.asarray(b) - a) * i / n) for a, b in zip(path, path[1:]) for n in [max(1, round(math.dist(a, b) / step))] for i in range(n)] + [path[-1]]
    run, rings = 0.0, []
    for i, p in enumerate(pts):
        q, r = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        d = np.subtract(r, q) / math.dist(q, r)
        n = np.array([-d[1], d[0]])
        run += math.dist(q, p) if i else 0
        hh = top(i / (len(pts) - 1)) * (0.72 + 0.56 * tex(NB, run * 9, seed * 37))
        ring = []
        for j in range(rows + 4):
            v = min(j / rows, 1)
            z = base + (hh - base) * v - max(0, j - rows) * 0.9
            off = (hh - base) * lean * v ** 1.5 + (tex(NB, run * 34 + seed * 91, v * 150 + seed * 13) - 0.5) * 2.1 + (tex(NA, run * 22, v * 60 + seed * 50) - 0.5) * 1.6 + max(0, j - rows) * 1.9
            w = p + n * (off if j else off * 0.5)
            ring.append((w[0], w[1], z + (tex(NB, run * 41, j * 47 + seed * 7) - 0.5) * 0.7 * (0 < v)))
        rings.append(ring)
    m.add(loft(rings, "rock", c=c, closed=False), lit="vx", zone=zone, col="mesh" if col else None, surf="concrete")


NORTH = [(-38.5, 19.8), (-31, 22.6), (-16, 22.9), (-4, 23.9), (8, 24.2), (18, 23.2), (30, 23.2), (38.5, 19.4)]
crag(NORTH, lambda t: 5.6 + 2.6 * math.sin(t * 9 + 1), seed=1)
crag([(-41.5, 19), (-38.5, 19.8)], lambda t: 4.5, seed=2); crag([(38.5, 19.4), (41.5, 18.6)], lambda t: 4.5, seed=3)
crag([(-44, -24.9), (44, -24.9)], lambda t: -0.25, base=-13.5, seed=4, step=2.6, rows=6, lean=-0.10, c="#3c4348", col=False)
for (a, b) in zip(NORTH, NORTH[1:]):  # nobody climbs out of the level
    u = np.subtract(b, a) / math.dist(a, b)
    m.solid((math.dist(a, b) + 0.6, 0.3, 16), ((a[0] + b[0]) / 2 - u[1] * 1.9, (a[1] + b[1]) / 2 + u[0] * 1.9, 7), math.degrees(math.atan2(u[1], u[0])), surf="void", show=False)
for x in (-36.6, 36.6):
    for a, b in ((-24.6, -9.9), (-3.9, 20.6)):
        m.fence((x, a), (x, b), -0.05, 2.7)
    m.solid((0.3, 46, 16), (x, -2, 8), surf="void", show=False)
m.solid((74, 0.3, 16), (0, -24.55, 8), surf="void", show=False)
# gates at both ends of the road
for s in (-1, 1):
    x = s * 36.6
    g = [cyl(0.11, 3.0, "paint", (x, y, 1.5), seg=12, c="#8f2a1e", bevel=0.01) for y in (-9.9, -3.9)] + [beam((x, -9.8, z), (x, -4.0, z), 0.05, 0.05, "paint", "#8f2a1e") for z in (0.25, 1.35, 2.45)] + [beam((x, y, 0.25), (x, y, 2.45), 0.05, 0.05, "paint", "#8f2a1e") for y in (-9.8, -8.35, -6.95, -6.85, -5.45, -4.0)]
    m.add(g, lit="vx")
    m.pane((x, -9.8), (x, -4.0), 0.25, 2.45, "chain", (0.42, 0.44, 0.45), 0.5, solid=True)
    m.decal("noentry", (x - s * 0.06, -7.7, 1.55), 0.55, n=(-s, 0, 0)); m.decal("t_keep", (x - s * 0.06, -6.0, 1.6), (1.0, 0.3), n=(-s, 0, 0))

# ================================================================ the cliff
m.add(railing([(-36.4, -23.9, 0.0), (36.4, -23.9, 0.0)], 1.1, "#b04a1e", 2.4, kick=False), lit="vx")
m.solid((73, 0.08, 1.1), (0, -23.9, 0.55), surf="metal", show=False)
for x in np.arange(-32, 33, 8.0):
    m.decal("warn", (x, -23.95 + 0.07, 0.0), 0.01)

# ================================================================ station: shell
hole = lambda a, b, z=S0, h=2.2: (a, b, z, z + h)
NH = [hole(2.6, 4.1), (5.6, 7.8, 2.0, 3.2), (10.7, 13.7, 1.95, 3.35), hole(16.2, 17.8), (24.6, 26.8, 2.0, 3.2)]
SH = [hole(1.3, 2.8), (4.0, 6.8, 1.95, 3.25), (9.4, 12.4, 1.95, 3.35), hole(14.2, 15.8)]
WH = [hole(4.85, 6.35), (1.4, 2.8, 2.0, 3.1), (8.2, 10.0, 2.0, 3.2)]
EH = [hole(4.85, 6.35), (1.2, 2.8, 2.0, 3.2), (8.0, 10.0, 2.0, 3.2)]


def facade(a, b, holes, gaps=()):
    """Outer wall a to b with the weather on its left: plinth, red cladding, white parapet, and the lining of the rooms."""
    m.wall(a, b, -0.6, S0 - 0.1, 0.25, ("paint", None, "paint"), holes, tint=T("paint", SKIRT))
    m.wall(a, b, S0 - 0.1, SR - 0.2, 0.25, ("panel", None, "paint"), holes, tint=T("panel", RED_))
    m.wall(a, b, SR - 0.2, SR + 0.95, 0.25, ("paint", "paint", "paint"), gaps, tint=T("paint", TRIM))
    m.add(modlib.wall(a, b, S0, S0 + 1.05, 0.25, (None, "plaster", None), holes, tint=T("plaster", TEAL_)))
    m.add(modlib.wall(a, b, S0 + 1.05, SC, 0.25, (None, "plaster", None), holes, tint=T("plaster", CREAM)))


facade((X0, Y1), (X1, Y1), NH)
facade((X1, Y0), (X0, Y0), SH, [(26.25, 27.65, SR, SR + 0.95)])
facade((X0, Y0), (X0, Y1), WH)
facade((X1, Y1), (X1, Y0), EH)
for x, y in ((X0, Y0), (X0, Y1), (X1, Y0), (X1, Y1)):  # rounded corner posts
    m.add(cyl(0.2, SR + 1.55, "paint", (x, y, (SR + 0.35) / 2), seg=16, c=TRIM), lit="vx")
for y, s in ((Y1, 1), (Y0, -1)):  # stiffening ribs and the drip edge
    for x in np.arange(X0 + 1.75, X1, 3.5):
        if all(abs(x - c) > w for c, w in ([(-11.65, 1.0), (-8.3, 1.3), (-2.8, 1.7), (2.0, 1.0), (10.7, 1.3)] if s > 0 else [(10.95, 1.0), (7.6, 1.6), (2.1, 1.7), (-2.0, 1.0)])):
            m.add(box((0.14, 0.09, SR - S0), "paint", (x, y + s * 0.16, (S0 + SR) / 2 - 0.15), c="#6f2d1e", bevel=0.01), lit="vx")
for x, y, r, w, z, h, nx, gl in ((-8.3, Y1, 180, 2.2, 2.0, 1.2, 2, True), (-2.8, Y1, 180, 3.0, 1.95, 1.4, 3, False), (10.7, Y1, 180, 2.2, 2.0, 1.2, 2, True), (7.6, Y0, 0, 2.8, 1.95, 1.3, 2, True), (2.1, Y0, 0, 3.0, 1.95, 1.4, 3, False),
                                (X0, -0.9, -90, 1.4, 2.0, 1.1, 1, True), (X0, 6.1, -90, 1.8, 2.0, 1.2, 2, False), (X1, 6.2, 90, 1.6, 2.0, 1.2, 1, True), (X1, -0.8, 90, 2.0, 2.0, 1.2, 2, False)):
    m.window(x, y, z, r, w, h, 0.25, nx, 1, glass=gl, dirt=0.6)
    lx, ly = m._spin(x, y, r, 0, -0.35)
    m.lamp((lx, ly, z + h / 2), "warm", 20, "area", aim=(*(np.subtract((lx, ly), (x, y))), -0.35), shape=(w, h), glow=0)
m.floor(X0, -5, Y0, Y1, S0, "floor_tile", tint=0.85)
m.floor(-5, 5, Y0, Y1, S0, "floor_tile", tint=T("floor_tile", "#4b595d"))
m.floor(5, X1, Y0, Y1, S0, "floor_tile", tint=0.85)
WELL = (5.26, 8.54, 4.1, 7.85)
m.floor(X0, X1, Y0, Y1, SC + 0.1, None, [WELL], t=0.1, under="ceiling_tile", under_tint=1.0)
m.floor(X0, X1, Y0, Y1, SR, "roofing", [WELL], tint=1.5, surf="snow")
for x0, x1, y0, y1 in ((X0, 5.2, Y0, Y1), (8.6, X1, Y0, Y1), (5.2, 8.6, Y0, 4.0)):
    m.solid((x1 - x0, y1 - y0, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, SC + 0.25), occ=True, show=False)
for a, b in (((5.26, 4.1), (5.26, 7.85)), ((8.54, 7.85), (8.54, 4.1)), ((5.26, 7.85), (8.54, 7.85)), ((8.54, 4.1), (5.26, 4.1))):
    m.add(modlib.wall(a, b, SC - 0.02, SR, 0.01, (None, "plaster", None), tint=0.8), lit="vx")


def porch(x, y, rot, side=0, w=1.9, c="#50595c"):
    """Steel landing outside a door, which faces its local -Y, with six steps straight out or to one side."""
    q = [m._spin(x, y, rot, a, b) for a, b in ((-w / 2, -0.13), (w / 2, -1.5))]
    m.grating(min(q[0][0], q[1][0]), max(q[0][0], q[1][0]), min(q[0][1], q[1][1]), max(q[0][1], q[1][1]), S0)
    for a in (-w / 2 + 0.08, w / 2 - 0.08):
        for b in (-0.25, -1.42):
            px, py = m._spin(x, y, rot, a, b)
            m.add(box((0.09, 0.09, 1.5), "paint", (px, py, S0 - 0.8), c=c, bevel=0), lit="vx")
    st = lambda lx, ly, r: m.stairs(*m._spin(x, y, rot, lx, ly), 0, rot + r, 6, S0 / 6, 0.28, w - 0.15 if not side else 1.3, closed=False, rails=(-1, 1))
    R3 = lambda *p: m.rail([(*m._spin(x, y, rot, a, b), S0) for a, b in p], kick=False)
    if side:
        st(side * (w / 2 + 1.68), -0.82, 90 * side)
        R3((side * (w / 2), -1.47), (-side * (w / 2 - 0.03), -1.47), (-side * (w / 2 - 0.03), -0.2))
    else:
        st(0, -1.5 - 1.68, 0)
        R3((-w / 2 + 0.03, -0.2), (-w / 2 + 0.03, -1.47)); R3((w / 2 - 0.03, -0.2), (w / 2 - 0.03, -1.47))
    bx, by = m._spin(x, y, rot, 0, -0.125)
    m.bulk(bx, by, S0 + 2.62, rot, 75, "warm")
    m.add(box((w + 0.3, 0.8, 0.07), "paint", (*m._spin(x, y, rot, 0, -0.5), S0 + 2.95), (8, 0, rot), c="#3d474b", bevel=0.01), lit="vx")


for x, y, r, side, leaf, win in ((-11.65, Y1, 180, 0, 100, True), (2.0, Y1, 180, 1, -102, True), (10.95, Y0, 0, 0, None, False), (-2.0, Y0, 0, 1, 98, True), (X0, 2.6, -90, 0, 104, False), (X1, 2.6, 90, 0, -96, False)):
    porch(x, y, r, side)
    m.door(x, y, S0, r, 1.5, 2.2, 0.25, leaf, "#4d5d60", window=win)

# stairs up the south side to the roof
m.stairs(-6.0, -3.88, 0, 90, 26, SR / 26, 0.28, 1.3, closed=False, rails=(-1, 1))
m.grating(-14.75, -13.28, -4.55, -3.12, SR)
m.rail([(-13.28, -4.52, SR), (-14.72, -4.52, SR), (-14.72, -3.15, SR)], kick=False)
m.add([box((0.12, 0.12, SR + 0.5), "paint", (x, y, SR / 2 - 0.3), c="#50595c", bevel=0.01) for x, y in ((-14.65, -4.45), (-13.35, -4.45), (-10.2, -4.48))] + [beam((-14.65, -4.45, 0.3), (-13.35, -4.45, 2.6), 0.06, 0.06, "paint", "#50595c"), beam((-13.35, -4.45, 2.4), (-14.65, -4.45, 4.5), 0.06, 0.06, "paint", "#50595c")], lit="vx")
m.solid((0.12, 0.12, SR), (-14.65, -4.45, SR / 2), surf="metal"); m.solid((0.12, 0.12, SR), (-13.35, -4.45, SR / 2), surf="metal")
m.bulk(-13.0, Y0 - 0.125, 2.4, 0, 45, "warm")

# ================================================================ station: rooms
d = lambda a, b: (a, b, S0, S0 + 2.15)


def part(a, b, holes=(), c=TEAL_, z1=SC):
    m.wall(a, b, S0, S0 + 1.05, 0.16, ("plaster",) * 3, holes, tint=T("plaster", c))
    m.wall(a, b, S0 + 1.05, z1, 0.16, ("plaster",) * 3, holes, tint=T("plaster", CREAM))


XI0, XI1, YI0, YI1 = X0 + 0.125, X1 - 0.125, Y0 + 0.125, Y1 - 0.125
part((XI0, 1.5), (-5, 1.5), [d(1.15, 2.45), d(7.0, 8.3)])  # boots -13.1, bunks -7.2
part((XI0, 3.7), (-5, 3.7), [d(0.6, 1.9), d(8.0, 9.3)])  # comms -13.6, -6.2
part((5, 1.5), (XI1, 1.5), [d(0.75, 2.05), d(5.6, 6.9)], "#6d5a3f")  # mess 6.4, 11.25
part((5, 3.7), (XI1, 3.7), [d(0.35, 1.65), d(5.6, 6.9)], "#4b5d73")  # stairs 6.0, lab 11.25
part((-11.4, YI0), (-11.4, 1.5), [d(1.6, 2.9)])  # boots to bunks, y -0.6
part((8.7, 3.7), (8.7, YI1), (), "#4b5d73")
WIDE = lambda y0: [(y0 - YI0, y0 - YI0 + 1.8, S0, S0 + 2.5)]
part((-5, YI0), (-5, YI1), WIDE(1.7), "#37474c")
part((5, YI0), (5, YI1), WIDE(1.7), "#37474c")
for x, y, r, w, h, leaf in ((-13.1, 1.5, 0, 1.3, 2.15, None), (-7.2, 1.5, 0, 1.3, 2.15, 96), (-13.6, 3.7, 180, 1.3, 2.15, None), (-6.2, 3.7, 180, 1.3, 2.15, -95), (6.4, 1.5, 0, 1.3, 2.15, None), (11.25, 1.5, 0, 1.3, 2.15, 95), (6.0, 3.7, 180, 1.3, 2.15, None), (11.25, 3.7, 180, 1.3, 2.15, 97),
                            (-11.4, -0.625, 90, 1.3, 2.15, None), (-5, 2.6, 90, 1.8, 2.5, None), (5, 2.6, 90, 1.8, 2.5, None)):
    m.door(x, y, S0, r, w, h, 0.16, leaf, "#55686b", window=True)


def work(x, y, r, z=S0, scr="screen_term", two=False):
    """Desk with lit screens, keyboard and chair."""
    A(desk(), x, y, r, z)
    for i in ((-0.32, 0.32) if two else (0.0,)):
        A(monitor(), *m._spin(x, y, r, i - 0.15, 0.16), r, z + 0.755)
        sx, sy = m._spin(x, y, r, i - 0.15, 0.16 - 0.0215)
        m.decal(scr, (sx, sy, z + 1.055), (0.50, 0.30), n=(math.sin(math.radians(r)), -math.cos(math.radians(r)), 0), glow=1.7)
    A(keyboard(), *m._spin(x, y, r, -0.1, -0.14), r, z + 0.755)
    A(chair(), *m._spin(x, y, r, -0.1 + rng.normal() * 0.1, -0.78), r + 180 + rng.normal() * 25, z)


def sign(t, x, y, z, n, w=1.3, glow=0.0):
    """Name plate: dark board with the lettering on it."""
    a = math.degrees(math.atan2(n[0], -n[1]))
    m.add(box((w, 0.03, w * 0.26), "paint", (x + n[0] * 0.015, y + n[1] * 0.015, z), (0, 0, a), c="#20292c", bevel=0.006), lit="vx")
    m.decal(t, (x + n[0] * 0.034, y + n[1] * 0.034, z), (w * 0.92, w * 0.212), n=(*n, 0), glow=glow)


def desk_screen(name, x, y, r, z, size, lean=0.0, glow=1.7):
    a = math.radians(r)
    m.decal(name, (x, y, z), size, n=(math.sin(a) * math.cos(lean), -math.cos(a) * math.cos(lean), math.sin(lean)), glow=glow)


# boot room
A(parkas(5, 3), -13.2, YI0 + 0.01, 180, S0); A(lockers(2, "#6a7c78", 4), -14.45, 0.55, 90, S0); A(case(1.0, 0.5, 0.4, SAND), -14.3, -2.1, 90, S0); A(extinguisher(), -11.52, 0.6, -90, S0 + 0.5)
m.add([box((1.5, 0.34, 0.05), "planks", (-13.2, -2.2, S0 + 0.46), c="#8a7352", bevel=0.01), *[box((0.05, 0.3, 0.45), "paint", (-13.2 + s * 0.62, -2.2, S0 + 0.225), c="#39464b", bevel=0) for s in (-1, 1)]], lit="vx"); m.solid((1.5, 0.34, 0.5), (-13.2, -2.2, S0 + 0.25), surf="wood")
m.batten(-13.2, -0.8, SC, 0, 46, "warm"); m.decal("puddle", (-13.4, -0.4, S0), 1.5, alpha=0.7); m.decal("grime", (-12.9, 0.7, S0), 1.6, 40, alpha=0.6)
# bunks
for x, r, c in ((-10.2, 0, OLIVE), (-7.6, 180, NAVY)):
    A(bunk(c), x, -2.35, r, S0)
A(bunk("#5d3a2c"), -5.65, -0.55, 90, S0); A(lockers(3, "#55666a", 2), -10.5, 1.17, 0, S0); A(table(1.2, 0.8), -8.1, -0.35, 8, S0); A(chair(), -8.9, -0.5, 84, S0); A(chair("#4a3a30"), -7.3, -0.2, -100, S0); A(case(0.9, 0.5, 0.4), -9.0, -2.5, 4, S0)
m.decal("poster1", (-9.1, YI0 + 0.012, S0 + 1.75), (0.7, 1.0), n=(0, 1, 0)); m.decal("poster3", (-6.4, YI0 + 0.012, S0 + 1.9), (0.6, 0.85), n=(0, 1, 0)); m.decal("calendar", (-5.1, 0.95, S0 + 1.6), (0.4, 0.5), n=(-1, 0, 0)); m.decal("papers", (-8.1, -0.3, S0 + 0.768), 0.5, 20)
m.batten(-8.2, -0.9, SC, 0, 52, "warm")
# west corridor
for x in (-13.0, -9.4, -6.2):
    m.batten(x, 2.6, SC, 0, 42, "fluor")
m.add([P.tray((XI0, 3.35, SC - 0.28), (-5.1, 3.35, SC - 0.28), 0.34, 6), piping([(XI0, 1.78, SC - 0.24), (-5.1, 1.78, SC - 0.24)], 0.06, "#8f2a1e"), piping([(XI0, 1.95, SC - 0.24), (-5.1, 1.95, SC - 0.24)], 0.045, "#5d6a6e")], lit="vx")
sign("t_bunk", -8.9, 1.59, S0 + 1.9, (0, 1)); sign("t_comms", -11.7, 3.61, S0 + 1.9, (0, -1)); m.decal("notes", (-10.6, 1.59, S0 + 1.5), (1.1, 0.75), n=(0, 1, 0)); m.decal("map", (-9.6, 3.61, S0 + 1.5), (1.3, 0.9), n=(0, -1, 0)); A(extinguisher(), -5.25, 1.62, 180, S0 + 0.5)
for x in np.arange(-14, -5.4, 2.2):
    m.decal("line_y", (x, 1.85, S0), (1.9, 0.07), alpha=0.6)
# comms
for i, x in enumerate((-11.0, -10.2, -9.4, -8.6)):
    A(rack(i + 3, "#39c8ff" if i % 2 else "#5dff9c"), x, 4.1, 180, S0)
work(-8.9, 7.55, 0, two=True, scr="screen_graph"); work(-6.0, 7.55, 0, scr="screen_radar"); A(console(1.7, "#3a464b", 6), -14.35, 6.1, 90, S0); work(-5.6, 5.3, -90)
desk_screen("screen_radar", -14.35 - 0.17 + 0.03, 6.1, 90, S0 + 1.19, (0.9, 0.36), math.radians(39)); A(shelf(1.5, seed=7), -14.5, 4.35, 90, S0); A(cabinet(0.8, 1.9, 0.45, "#5f6a66", 2), -10.2, 7.75, 0, S0)
m.decal("t_auth", (-13.7, YI1 - 0.012, S0 + 1.9), (0.9, 0.27), n=(0, -1, 0)); m.decal("board", (-7.45, YI1 - 0.012, S0 + 1.75), (0.95, 0.7), n=(0, -1, 0))
m.batten(-12.6, 6.0, SC, 0, 50, "fluor"); m.batten(-8.0, 5.9, SC, 0, 54, "fluor")
m.lamp((-9.8, 4.7, S0 + 1.3), (0.25, 0.75, 1.0), 9, "point", size=0.3, glow=0)
# mess
for x, r in ((7.0, 0), (9.6, 0)):
    A(table(2.0, 0.85), x, -0.55, r, S0)
    for s in (-1, 1):
        for k in (-0.55, 0.5):
            A(chair("#5d3a2c" if s > 0 else "#39464b"), x + k + rng.normal() * 0.06, -0.55 + s * 0.78, (0 if s > 0 else 180) + 180 + rng.normal() * 14, S0)
A(range_(), 5.5, -2.1 + 0.55, 90, S0)
A(vending(), 9.0, 1.05, 0, S0); A(cabinet(1.0, 1.9, 0.45, "#6a6a5c", 2), 7.95, 1.18, 0, S0); A(shelf(1.3, seed=12), 12.55, 0.2 - 2.0, -90, S0)
m.decal("poster2", (5.095, 0.4, S0 + 1.7), (0.7, 1.0), n=(1, 0, 0)); m.decal("calendar", (10.05, 1.41, S0 + 1.6), (0.4, 0.5), n=(0, -1, 0)); m.decal("puddle", (10.9, -2.0, S0), 1.3, 30, alpha=0.6)
m.batten(7.0, -0.7, SC, 0, 56, "warm"); m.batten(10.6, -0.7, SC, 0, 52, "warm")
# east corridor
for x in (6.8, 10.6):
    m.batten(x, 2.6, SC, 0, 42, "fluor")
m.add([P.tray((5.1, 3.35, SC - 0.28), (XI1, 3.35, SC - 0.28), 0.34, 6, 2), piping([(5.1, 1.78, SC - 0.24), (XI1, 1.78, SC - 0.24)], 0.06, "#8f2a1e")], lit="vx")
m.decal("t_lab", (9.7, 3.61, S0 + 1.9), (0.92, 0.28), n=(0, -1, 0)); m.decal("arrow", (8.0, 3.61, S0 + 1.9), (0.3, 0.3), 90, n=(0, -1, 0)); m.decal("t_exit", (XI1 - 0.01, 2.6, S0 + 2.42), (0.8, 0.24), n=(-1, 0, 0), glow=1.2); m.decal("t_exit", (XI0 + 0.01, 2.6, S0 + 2.42), (0.8, 0.24), n=(1, 0, 0), glow=1.2)
# laboratory
A(cores(1.7, 1), 9.35, 5.0, 90, S0); A(cores(1.7, 2), 9.35, 7.0, 90, S0); A(bench(1.9, 3), 12.45, 6.1, -90, S0); A(nitrogen(2.6), 12.35, 4.35, 0, S0); A(case(0.7, 0.5, 0.4, WHITE), 10.9, 7.55, 10, S0)
m.batten(11.0, 5.0, SC, 0, 42, "led"); m.batten(11.0, 7.0, SC, 0, 42, "led")
m.lamp((10.15, 6.0, S0 + 1.0), (0.55, 0.85, 1.0), 9, "point", size=0.4, glow=0)
# stairwell
m.stairs(5.98, 4.05, S0, 0, 10, 0.185, 0.28, 1.36, c="#6d7476", rails=(1,)); m.stairs(7.82, 6.85, S0 + 1.85, 180, 10, 0.185, 0.28, 1.36, c="#6d7476", rails=(1,))
m.add(box((3.44, 1.24, 0.16), "concrete", (6.9, 7.46, S0 + 1.77), c="#6d7476", bevel=0.01), lit="vx"); m.solid((3.44, 1.24, 0.16), (6.9, 7.46, S0 + 1.77), show=False)
m.add(box((3.3, 0.04, 1.85), "plaster", (6.9, 6.87, S0 + 0.92), c=CREAM, bevel=0), lit="vx"); m.solid((1.4, 0.05, 1.8), (7.9, 6.87, S0 + 0.9), show=False)
m.bulk(8.62, 7.3, S0 + 3.0, -90, 40, "warm"); m.batten(6.0, 4.6, SR + 2.36, 0, 30, "fluor")
m.decal("t_radar", (8.60, 5.0, S0 + 2.9), (1.2, 0.27), n=(-1, 0, 0)); m.decal("arrow", (8.60, 6.1, S0 + 2.9), (0.32, 0.32), 0, n=(-1, 0, 0))

# ---------------------------------------------------------------- radar control
A(plot(), DX, DY, 0, S0)
m.decal("screen_map", (DX, DY, S0 + 0.938), (1.55, 1.55), 0, glow=1.5)
m.lamp((DX, DY, S0 + 1.25), (0.35, 1.0, 0.85), 34, "point", size=0.5, glow=1.2)
for i, (x, y, r) in enumerate(((-3.7, 5.6, 42), (-1.9, 6.7, 14), (-3.7, -0.9, 138), (3.5, 5.4, -52), (3.2, -1.0, -140))):
    A(console(1.9, "#36434a", 10 + i), x, y, r, S0)
    px, py = m._spin(x, y, r, 0, 0.145)
    desk_screen(("screen_radar", "screen_graph", "screen_term", "screen_radar", "screen_alert")[i], px, py, r, S0 + 1.175, (1.2, 0.34), math.radians(38))
    m.lamp((*m._spin(x, y, r, 0, -0.35), S0 + 1.45), (0.35, 1.0, 0.75) if i != 4 else (1.0, 0.45, 0.2), 9, "point", size=0.25, glow=0)
    if i != 1:
        A(chair(), *m._spin(x, y, r, 0.1, -0.85), r + 180 + rng.normal() * 30, S0)
for y, sc in ((5.3, "screen_map"), (7.0, "screen_radar")):  # big displays on both walls
    m.add(box((0.06, 1.5, 1.0), "paint", (-4.88, y, S0 + 1.9), c="#14191b", bevel=0.02), lit="vx"); m.decal(sc, (-4.845, y, S0 + 1.9), (1.4, 0.9), n=(1, 0, 0), glow=1.6)
    m.lamp((-4.6, y, S0 + 1.9), (0.35, 1.0, 0.8), 12, "point", size=0.4, glow=0)
for i, y in enumerate((-2.35, -1.6, -0.85)):
    A(rack(i + 20, "#5dff9c"), 4.55, y, -90, S0)
for i, y in enumerate((-2.35, -1.6)):
    A(rack(i + 30, "#ffb54a"), -4.55, y, 90, S0)
A(cabinet(1.0, 2.0, 0.5, "#465459", 2), 4.6, 7.3, -90, S0); A(cabinet(1.0, 2.0, 0.5, "#465459", 2), 4.6, 6.2, -90, S0)
for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):  # columns that carry the radome
    x, y = DX + sx * 2.75, DY + sy * 2.9
    m.add([cyl(0.17, SC - S0, "paint", (x, y, (S0 + SC) / 2), seg=16, c="#5b676b"), cyl(0.27, 0.10, "paint", (x, y, S0 + 0.05), seg=16, c="#3f494d"), cyl(0.27, 0.10, "paint", (x, y, SC - 0.05), seg=16, c="#3f494d")], lit="vx"); m.solid((0.34, 0.34, SC - S0), (x, y, (S0 + SC) / 2), surf="metal")
m.add([duct([(-4.8, 4.4, SC - 0.3), (4.8, 4.4, SC - 0.3)], 0.5, 0.34), P.tray((-3.4, YI0, SC - 0.2), (-3.4, YI1, SC - 0.2), 0.4, 7, 4), P.tray((2.0, YI0, SC - 0.2), (2.0, YI1, SC - 0.2), 0.4, 7, 5)], lit="vx")
for x, y, p in ((-2.6, 0.2, 52), (-2.6, 7.3, 44), (3.0, 7.3, 50), (3.2, 0.9, 52), (0.2, -1.9, 48)):
    m.batten(x, y, SC, 0, p, (0.50, 0.96, 0.92))
sign("t_radar", -4.90, 0.5, S0 + 2.75, (1, 0), 1.6, 0.3); m.decal("t_exit", (2.0, YI1 - 0.012, S0 + 2.42), (0.8, 0.24), n=(0, -1, 0), glow=1.2); m.decal("t_exit", (-2.0, YI0 + 0.012, S0 + 2.42), (0.8, 0.24), n=(0, 1, 0), glow=1.2); m.decal("papers", (1.6, 4.3, S0), 1.1, 30); m.decal("papers", (-1.6, 0.0, S0), 0.9, 110)
m.decal("halcyon", (4.895, 4.6, S0 + 1.9), 0.9, n=(-1, 0, 0), alpha=0.8)

# ================================================================ roof and radome
skin, frame_ = radome(5.8, 1.8, 0.0, holes=((14, -6, 9), (200, -5, 9), (120, 38, 8)), doors=((90, 1.8, 2.3), (270, 1.8, 2.3)), glow=(1.6, 0.42), light="#ffcf96")
m.add(skin.at((DX, DY, SR)), lit="vx", col="mesh", surf="fabric")
m.add(frame_.at((DX, DY, SR)), lit="vx")
m.add(lathe([(5.40, 0.0), (5.62, 0.0), (5.62, 0.14), (5.40, 0.14)], "concrete", (DX, DY, SR), seg=40, c="#6d7476"), lit="vx")
m.add(cyl(5.42, 0.02, "treadplate", (DX, DY, SR + 0.006), seg=40), dens=1.0)
m.put(search(), (DX, DY, SR), 128)
for a in (38, 142, 218, 322):  # work lamps on the floor, turned to the skin
    ux, uy = math.sin(math.radians(a)), math.cos(math.radians(a))
    m.put(worklight(), (DX + ux * 2.9, DY + uy * 2.9, SR), 180 - a)
    m.lamp((DX + ux * 3.05, DY + uy * 3.05, SR + 0.62), "warm", 150, "spot", aim=(ux, uy, 0.75), angle=150, size=0.25, glow=0.9)
for a in range(0, 360, 45):  # light that comes through the skin
    r = 6.6
    m.lamp((DX + math.sin(math.radians(a)) * r, DY + math.cos(math.radians(a)) * r, SR + 1.9), "warm", 16, "point", size=0.5, glow=0)
for a in (25, 145, 265):  # bulbs on cables
    x, y = DX + math.sin(math.radians(a)) * 2.5, DY + math.cos(math.radians(a)) * 2.5
    m.add([cyl(0.008, 1.5, "rubber", (x, y, SR + 6.15), seg=6), cyl(0.035, 0.10, "rubber", (x, y, SR + 5.42), seg=10), lathe([(0.0, -0.09), (0.05, -0.07), (0.07, -0.02), (0.05, 0.04), (0.03, 0.06)], "smooth:glow=22", (x, y, SR + 5.32), seg=12, c="#ffdca8")], lit="vx")
    m.lamp((x - math.sin(math.radians(a)) * 0.25, y - math.cos(math.radians(a)) * 0.25, SR + 5.2), "warm", 110, "point", size=0.25, glow=1.4)
for s in (-1, 1):
    m.add([box((0.34, 0.08, 2.36), "paint", (DX + s * 5.52, DY + k * 0.93, SR + 1.18), c="#71797a", bevel=0.01) for k in (-1, 1)] + [box((0.34, 1.94, 0.08), "paint", (DX + s * 5.62, DY, SR + 2.34), c="#71797a", bevel=0.01)], lit="vx")
# head of the stairs
PZ = SR + 2.5
for a, b, hs in (((5.15, 3.72), (5.15, 7.95), ()), ((5.15, 7.95), (8.68, 7.95), ()), ((8.68, 7.95), (8.68, 3.72), ()), ((8.68, 3.72), (5.15, 3.72), [(0.15, 1.55, SR, SR + 2.15)])):
    m.wall(a, b, SR, PZ, 0.12, ("panel", None, "paint"), hs, tint=T("panel", RED_))
    m.add(modlib.wall(a, b, SR, PZ, 0.12, (None, "plaster", None), hs, tint=T("plaster", CREAM)))
m.door(7.83, 3.72, SR, 0, 1.4, 2.15, 0.12, 100, "#4d5d60")
m.add(box((3.85, 4.55, 0.16), "paint", (6.915, 5.835, PZ + 0.08), c=TRIM, bevel=0.03)); m.solid((3.85, 4.55, 0.16), (6.915, 5.835, PZ + 0.08), occ=True, show=False, surf="metal")
m.rail([(5.25, 4.1, SR), (7.08, 4.1, SR)], kick=False); m.bulk(7.0, 3.655, SR + 2.3, 0, 60, "warm")
# things on the roof
A(ac_unit(), -10.4, 7.0, 0, SR); A(ac_unit("#8b8a80"), -7.9, -1.9, 90, SR); A(ac_unit(), 11.2, 6.6, -90, SR); A(ac_unit("#8b8a80"), 10.2, 0.3, 0, SR); A(crate(1.0, 1.0, 0.9), -12.3, 3.2, 12, SR); A(case(1.1, 0.6, 0.5), 11.7, -2.1, 80, SR); A(blocks(2.2, 3, 2), 8.2, -1.9, 88, SR); A(blocks(2.0, 3, 3), -8.5, 2.9, 86, SR)
m.add([duct([(-14.0, 7.6, SR + 0.3), (-11.2, 7.6, SR + 0.3)], 0.5, 0.4), piping([(-13.6, -1.0, SR + 0.25), (-13.6, 5.5, SR + 0.25), (-10.9, 7.0, SR + 0.25)], 0.07, "#8f9698"), cyl(0.16, 1.5, "steel", (9.7, 7.5, SR + 0.75), seg=12, c="#8b9496"), cyl(0.24, 0.12, "steel", (9.7, 7.5, SR + 1.55), seg=12, c="#6d7476"), cyl(0.05, 5.5, "paint", (-13.9, 7.4, SR + 2.75), seg=8, c=TRIM),
       cyl(0.05, 4.6, "paint", (12.3, 7.4, SR + 2.3), seg=8, c=TRIM), *[rod((-14.6 + k * 0.2, 7.4, SR + 4.2 + k * 0.28), (-13.2 - k * 0.2, 7.4, SR + 4.2 + k * 0.28), 0.012, "steel") for k in range(4)], *[rod((12.3, 7.4 - 0.5 + k * 0.1, SR + 3.0 + k * 0.3), (12.3, 7.4 + 0.5 - k * 0.1, SR + 3.0 + k * 0.3), 0.012, "steel") for k in range(5)]], lit="vx")
m.add([lathe([(0.0, 0), (0.45, 0.07), (0.8, 0.24), (0.83, 0.24), (0.46, 0.03), (0.0, -0.05)], "paint", (0, 0, 0), (62, 0, 0), seg=24, c=BONE).at((11.9, 3.4, SR + 1.25), (0, 0, 40)), cyl(0.06, 1.2, "steel", (11.9, 3.4, SR + 0.6), seg=10), box((0.5, 0.5, 0.06), "steel", (11.9, 3.4, SR + 0.03), bevel=0)], lit="vx"); m.solid((0.4, 0.4, 1.6), (11.9, 3.4, SR + 0.8), surf="metal")
m.put(beacon("#ff3a20"), (-13.9, 7.4, SR + 5.5)); m.lamp((-13.9, 7.4, SR + 5.7), "red", 20, "point", glow=1.6, flicker=2.0)

# ================================================================ garage and generators
gs = lambda a, b, z0=GF, z1=2.35: (a, b, z0, z1)
GN = [gs(3.6, 5.1), (17.6, 21.2, GF, 2.95), (7.5, 11.5, 3.2, 4.3), (22.5, 25.0, 3.2, 4.3)]
GS = [gs(6.6, 8.1), (16.5, 19.5, 3.35, 4.45), (7.5, 10.5, 3.35, 4.45)]
GW, GE = [(2.6, 7.3, GF, 4.05)], [(2.2, 6.9, GF, 4.05)]
for a, b, hs in (((GX0, GY1), (GX1, GY1), GN), ((GX1, GY0), (GX0, GY0), GS), ((GX0, GY0), (GX0, GY1), GW), ((GX1, GY1), (GX1, GY0), GE)):
    m.wall(a, b, -0.5, 1.1, 0.25, ("concrete",) * 3, hs, tint=0.8)
    m.wall(a, b, 1.1, GH, 0.25, ("panel", None, "paint"), hs, tint=T("panel", "#4d6266"), surf="metal")
    m.add(modlib.wall(a, b, 1.1, GH, 0.25, (None, "panel", None), hs, tint=T("panel", "#7f8a86")))
m.floor(GX0, GX1, GY0, GY1, GF, "concrete_floor", tint=0.85)
GM = (GY0 + GY1) / 2
for s in (-1, 1):
    x = s * 13.0
    for o, mt, c, fl in ((0.125, "panel", "#4d6266", s > 0), (-0.125, "panel", "#7f8a86", s < 0)):
        q = [(x + s * o, GY0 - 0.12, GH), (x + s * o, GY1 + 0.12, GH), (x + s * o, GM, GR + 0.02)]
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in (q if fl else q[::-1])])
        m.add(modlib._emit(bm, mt, tint=T(mt, c)))
    # sliding doors, standing half open
    for y, dy in ((-18.9, -0.9), (-12.35, 0.55)):
        g = [box((0.10, 2.5, 4.05), "panel", (0, 0, 2.05), c="#8a3b28", bevel=0.01)] + [box((0.16, 0.10, 4.05), "paint", (0, yy, 2.05), c="#5b2a1e", bevel=0.01) for yy in (-1.2, 0, 1.2)] + [box((0.16, 2.5, 0.12), "paint", (0, 0, z), c="#5b2a1e", bevel=0.01) for z in (0.1, 2.05, 4.0)]
        m.add(merge(g).at((x + s * 0.27, y, 0)), lit="vx"); m.solid((0.16, 2.5, 4.05), (x + s * 0.27, y, 2.05), surf="metal", occ=True)
    m.add(beam((x + s * 0.28, -20.6, 4.2), (x + s * 0.28, -10.9, 4.2), 0.16, 0.18, "steel", "#4a5053"), lit="vx")
    m.decal("n1" if s < 0 else "n2", (x + s * 0.34, -12.35, 2.6), (1.0, 1.4), n=(s, 0, 0))
    m.decal("stripes", (x + s * 0.34, -18.9, 0.75), (1.4, 0.18), 90, (s, 0, 0))
# roof
for s in (-1, 1):
    y0, z0 = GM - s * (GM - GY0 + 0.45), GH - 0.10
    for i in range(8):
        xa, xb = GX0 - 0.3 + i * 3.325, GX0 - 0.3 + (i + 1) * 3.325
        q = [(xa, y0, z0), (xb, y0, z0), (xb, GM, GR), (xa, GM, GR)]
        q = q if s > 0 else q[::-1]
        m.add([quad(*q, "roofing", c="#4c5658"), quad(*[(px, py, pz - 0.07) for px, py, pz in q[::-1]], "panel", c="#6f7a78")])
    L = GM - GY0 + 0.45
    m.solid((26.7, math.hypot(L, GR - z0), 0.1), (0, GM - s * L / 2, (z0 + GR) / 2 - 0.03), (math.degrees(math.atan2(GR - z0, L)) * s, 0, 0), surf="metal", occ=True, show=False)
for x in np.arange(-9.75, 10, 3.25):
    zr = lambda y: GH - 0.42 + (GR - GH + 0.10) * (1 - abs(y - GM) / (GM - GY0 + 0.45))  # underside of the purlins
    g = [beam((float(x), GM + s * 4.72, zr(GM + s * 4.72)), (float(x), GM, zr(GM)), 0.12, 0.2, "paint", "#4f5b5e") for s in (-1, 1)] + [beam((float(x), GM - 3.3, zr(GM - 3.3)), (float(x), GM + 3.3, zr(GM - 3.3)), 0.10, 0.12, "paint", "#4f5b5e")]
    for k in range(3):
        a, b = -2.2 + k * 1.1, -2.2 + (k + 1) * 1.1
        g += [beam((float(x), GM + s * a, zr(GM + a)), (float(x), GM + s * b, zr(GM - 3.3)), 0.05, 0.05, "paint", "#4f5b5e") for s in (-1, 1) if b <= 0.01] + [beam((float(x), GM + s * a, zr(GM + a)), (float(x), GM + s * a, zr(GM - 3.3)), 0.05, 0.05, "paint", "#4f5b5e") for s in (-1, 1) if k < 2]
    m.add(merge(g + [beam((float(x), GM, zr(GM)), (float(x), GM, zr(GM - 3.3)), 0.05, 0.05, "paint", "#4f5b5e")]), lit="vx")
    for y in (GY0 + 0.26, GY1 - 0.26):
        if all(abs(x - c) > w for c, w in (((-8.65, 1.0), (6.4, 2.1)) if y > GM else ((5.65, 1.0),))):
            m.add(girder((float(x), y, 0), (float(x), y, GH), 0.18, 0.2, c="#4f5b5e"), lit="vx"); m.solid((0.2, 0.22, GH), (float(x), y, GH / 2), surf="metal", show=False)
for y in (GM - 3.1, GM - 1.5, GM + 1.5, GM + 3.1):
    z = GH - 0.10 + (GR - GH + 0.10) * (1 - abs(y - GM) / (GM - GY0 + 0.45)) - 0.15
    m.add(beam((GX0, y, z), (GX1, y, z), 0.07, 0.12, "paint", "#4f5b5e"), lit="vx")
m.wall((1.5, GY0 + 0.12), (1.5, GY1 - 0.12), 0, GH, 0.18, ("panel", "panel", "paint"), [(5.48, 7.68, GF, 2.65), (0.28, 1.78, MZ, 4.75)], tint=T("panel", "#7f8a86"), surf="metal")
m.door(1.5, -13.8, GF, 90, 2.2, 2.6, 0.18, None)
m.door(-8.65, GY1, GF, 180, 1.5, 2.3, 0.25, 104, "#7c3328", window=True); m.door(5.65, GY0, GF, 0, 1.5, 2.3, 0.25, -100, "#7c3328")
for x, y, r, w in ((-3.5, GY1, 180, 4.0), (10.75, GY1, 180, 2.5), (-5.0, GY0, 0, 3.0), (4.0, GY0, 0, 3.0)):
    m.window(x, y, 3.2 if y > GM else 3.35, r, w, 1.1, 0.25, 4 if w > 3.5 else 3, 1, glass=y > GM, dirt=0.8)
# roller door, half up
m.add([box((3.6, 0.05, 0.85), "steel", (6.4, GY1 + 0.02, 2.55), c="#7d8684", bevel=0), *[box((3.6, 0.07, 0.03), "steel", (6.4, GY1 + 0.02, 2.15 + k * 0.11), c="#5d6664", bevel=0) for k in range(8)], cyl(0.26, 3.7, "steel", (6.4, GY1 - 0.34, 3.18), (0, 90, 0), seg=16, c="#6d7476")], lit="vx"); m.solid((3.6, 0.1, 0.85), (6.4, GY1, 2.55), surf="metal", show=False)
# loft along the south wall, from the garage into the generator room
m.floor(-7.3, 7.3, GY0 + 0.13, -18.45, MZ, "treadplate", t=0.12, under="paint", under_tint=T("paint", "#4f5b5e"), surf="metal")
m.stairs(-11.5, -19.42, GF, -90, 15, (MZ - GF) / 15, 0.28, 1.4, closed=False, rails=(-1,)); m.stairs(11.5, -19.42, GF, 90, 15, (MZ - GF) / 15, 0.28, 1.4, closed=False, rails=(1,))
m.rail([(-7.3, -18.5, MZ), (7.3, -18.5, MZ)])
for x in (-7.1, -4.3, -1.4, 1.75, 4.55, 7.1):
    m.add([cyl(0.06, MZ - 0.1, "paint", (x, -18.55, MZ / 2), seg=10, c="#4f5b5e"), beam((x, GY0 + 0.15, MZ - 0.2), (x, -18.5, MZ - 0.2), 0.10, 0.16, "paint", "#4f5b5e")], lit="vx"); m.solid((0.12, 0.12, MZ), (x, -18.55, MZ / 2), surf="metal", show=False)
A(crate(0.8, 0.7, 0.8), -5.2, -20.02, 4, MZ); A(crate(0.7, 0.7, 0.6, seed=1), 3.2, -20.02, -6, MZ); A(barrel(RUST), 6.6, -20.05, 0, MZ); A(case(1.0, 0.45, 0.45, SAND), 0.2, -20.1, 0, MZ)
# garage
A(snowcat(SIGNAL, False), -6.0, -15.0, 0, GF)
A(workbench(2.4, seed=5), -6.6, GY0 + 0.55, 180, GF); A(shelf(1.8, seed=14), -4.1, GY0 + 0.45, 180, GF); A(lockers(4, "#8a3b28", 5), -1.9, GY0 + 0.45, 180, GF); A(tool_cart(), -3.5, -17.6, 190, GF); A(tool_cart(NAVY), -9.9, -12.3, 20, GF); A(gas_bottles(4), 0.9, -17.3, -90, GF); A(engine_stand(), -11.0, -17.0, 40, GF)
A(barrel(NAVY), -12.4, -11.7, 0, GF); A(barrel(RUST), -11.75, -11.75, 50, GF); A(tyres(3, 1), 0.9, -11.8, 0, GF); A(cabinet(1.0, 1.9, 0.45, "#6a5a3a", 2), -5.6, GY1 - 0.42, 0, GF); A(workbench(2.2, seed=8), -3.4, GY1 - 0.55, 0, GF); A(crate(1.1, 1.0, 1.0), 0.7, -16.0, 4, GF)
m.add([girder((-6.0, GY0 + 0.4, 5.0), (-6.0, GY1 - 0.4, 5.0), 0.22, 0.34, c="#b08a2a"), box((0.5, 0.6, 0.4), "paint", (-6.0, -14.2, 4.65), c="#8b6c1f", bevel=0.03), rod((-6.0, -14.2, 4.5), (-6.0, -14.2, 3.9), 0.012, "steel"), lathe([(0.09, -0.02), (0.13, -0.02), (0.13, 0.02), (0.09, 0.02), (0.09, -0.02)], "steel", (-6.0, -14.2, 3.8), (90, 0, 0), seg=12)], lit="vx")
m.add([beam((-9.2, y, GF + 0.01), (-2.6, y, GF + 0.01), 0.3, 0.015, "steel", "#5d6265") for y in (-16.02, -13.98)], lit="vx")
for n, x, y, s, r in (("oil1", -6.5, -12.9, 2.0, 0), ("oil2", -2.0, -15.2, 1.5, 40), ("oil1", -11.0, -14.4, 2.2, 90), ("tyre", -11.5, -15.9, (0.6, 3.2), 90), ("tyre", -11.5, -13.9, (0.6, 3.2), 90), ("crack1", -2.5, -12.6, 2.4, 10), ("papers", -4.8, -19.4, 0.9, 0), ("grime", -8.4, -18.0, 2.0, 0)):
    m.decal(n, (x, y, GF), s, r, alpha=0.85)
for x, y in ((-9.9, -13.2), (-2.6, -13.2), (-6.2, -17.2)):
    m.bay(x, y, 5.45, 560, "warm", 0.6)
for x in (-6.4, -2.0):
    m.batten(x, -19.6, MZ - 0.13, 0, 26, "fluor")
m.bulk(-12.85, -19.6, 3.6, 90, 40, "sodium")
# generators
for y, r in ((-16.6, 0), (-13.2, 0)):
    A(generator("#55644a"), 7.0 if y < -15 else 10.6, y, r, GF)
A(transformer(), 11.6, -16.9, -90, GF)
for i, y in enumerate((-12.0, -15.6, -16.5)):
    A(cabinet(0.85, 2.0, 0.5, "#5f6f78", 2 if i % 2 else 1), 1.95, y, 90, GF)
A(console(2.0, "#3b4a50", 31), 3.4, -11.7, 0, GF); desk_screen("gauges", 3.4, -11.7 + 0.145, 0, GF + 1.175, (1.3, 0.34), math.radians(38), 0.9)
A(pump(), 4.2, -19.6, 180, GF); A(barrel(OLIVE), 7.7, -19.9, 0, GF); A(barrel(OLIVE), 8.3, -20.05, 30, GF); A(extinguisher(), 1.65, -17.4, 90, GF + 0.5)
m.add([cyl(0.62, 1.7, "paint", (2.6, -19.6, GF + 0.95), seg=24, c="#8f2a1e", bevel=0.05), piping([(2.6, -19.0, 0.6), (2.6, -17.8, 0.6), (6.0, -17.8, 0.35)], 0.04, "#8f2a1e")], lit="vx"); m.solid((1.1, 1.1, 1.8), (2.6, -19.6, 0.9), surf="metal")
m.add([pipe([(7.0, -16.3, 1.7), (7.0, -16.3, 4.2), (7.0, -13.0, 4.2), (7.0, GY1 - 0.2, 4.2)], 0.12, "rust", 12, 0.3, 4), pipe([(10.6, -13.0, 1.7), (10.6, -13.0, 4.45), (10.6, GY1 - 0.2, 4.45)], 0.12, "rust", 12, 0.3, 4), P.tray((1.7, -14.9, 3.3), (12.8, -14.9, 3.3), 0.4, 7, 8), duct([(3.0, GY1 - 0.5, 4.0), (12.5, GY1 - 0.5, 4.0)], 0.6, 0.45),
       piping([(1.7, GY0 + 0.3, 4.55), (12.7, GY0 + 0.3, 4.55)], 0.07, "#5d6a6e")], lit="vx")
for x, y, p, c in ((4.6, -14.0, 80, "fluor"), (9.0, -14.9, 84, "fluor"), (11.0, -18.2, 56, "fluor"), (4.4, -19.5, 34, "fluor")):
    z = MZ - 0.13 if y < -18.5 else 4.3
    m.batten(x, y, z, 0, p, c)
    if z > 4:
        m.add([rod((x + k, y, z), (x + k, y, 5.3), 0.008, "steel") for k in (-0.45, 0.45)], lit="vx")
m.bulk(1.6, -18.2, 3.9, 90, 26, "red"); m.bulk(12.85, -14.0 + 2.0, 3.3, -90, 40, "red")
m.decal("volt", (11.6, -16.0, GF), 0.9); m.decal("t_gen", (1.605, -12.2, 3.1), (1.5, 0.35), n=(1, 0, 0)); m.decal("t_garage", (1.395, -12.2, 3.1), (1.5, 0.35), n=(-1, 0, 0)); m.decal("flam", (2.6, -18.97, 1.15), 0.34, n=(0, 1, 0)); m.decal("site_b", (7.6, -14.9, GF), 2.2)
for n, x, y, s in (("oil1", 8.9, -17.9, 1.8), ("puddle", 4.6, -16.9, 1.5), ("crack2", 10.4, -14.9, 2.2), ("grime", 5.4, -12.8, 2.0)):
    m.decal(n, (x, y, GF), s, rng.random() * 360, alpha=0.8)
# outside the garage
sign("t_garage", -6.3, GY1 + 0.125, 2.7, (0, 1), 2.4); sign("t_gen", 10.4, GY1 + 0.125, 2.6, (0, 1), 2.2)
for x, p in ((-10.4, 60), (3.9, 60)):
    m.bulk(x, GY1 + 0.125, 2.75, 180, p, "sodium")
for x in (-1.2, 9.4):
    m.beam_lamp(x, GY1 + 0.16, 4.5, 180, (0.05, 0.85, -1), 900, "sodium", 110, cone=4.0)
m.bulk(5.65, GY0 - 0.125, 2.72, 0, 60, "warm"); m.bulk(-6.9, GY0 - 0.125, 2.6, 0, 45, "warm")
for x in (-12.0, -0.6, 2.6, 12.0):
    m.decal("leak1" if x < 1 else "leak2", (x, GY1 + 0.128, 3.9), (0.9, 1.9), n=(0, 1, 0), alpha=0.7)

# ================================================================ service road
def cont(x, y, z=None, rot=0, c=RUST, logo=None, code=None, opened=False):
    z = H(x, y) - 0.05 if z is None else z
    m.put(container(c, opened), (x, y, z), rot)
    a = math.radians(rot)
    for s in (-1, 1):
        nx, ny = math.sin(a) * s, -math.cos(a) * s
        face = lambda lx, lz: (x + lx * math.cos(a) + nx * 1.222, y + lx * math.sin(a) + ny * 1.222, z + lz)
        if logo and not opened:
            m.decal(logo, face(-0.6 * s, 1.55), (2.9, 0.83), n=(nx, ny, 0), alpha=0.82)
        if code:
            m.decal(code, face(1.9 * s, 2.15), (1.1, 0.3), n=(nx, ny, 0), alpha=0.85)


cont(4.0, -7.3, None, 2, TEAL, "c_hesper", "c_code1")
G(sled(), -9.6, -8.3, 14); A(barrel(RUST), -9.2, -8.1, 0, H(-9.2, -8.1) + 0.40, solid=False); A(barrel(NAVY), -9.9, -8.45, 40, H(-9.9, -8.45) + 0.40, solid=False); m.solid((2.2, 1.0, 1.2), (-9.5, -8.25, 0.85), 14, surf="metal")
G(snowmobile(), -16.4, -9.2, 152); G(snowmobile("#8f2a1e"), -17.9, -7.0, 128); G(crate(1.15, 1.15, 1.05), -4.6, -9.6, 12); G(crate(1.0, 1.0, 0.9, seed=1), -3.5, -9.9, -6); G(crate(0.85, 0.85, 0.8, seed=1), 8.2, -5.9, 20); G(tarp(2.4, 1.6, 1.2), 12.3, -8.9, 84); G(blocks(2.6, 3, 1), 15.4, -6.2, 74); G(blocks(2.6, 4, 4), -12.9, -6.6, 96); G(reel(), -0.9, -9.9, 30)
# heated pipes cross the road to the station
for y in (-9.7, -5.6):
    G(trestle(3.7, 1.3), 8.4, y, 0, -0.02)
    m.add(beam((7.7, y, 3.68), (9.1, y, 3.68), 0.14, 0.14, "paint", "#5c5142"), lit="vx")
m.add([pipe([(8.4 + k, GY1 + 0.1, 3.95), (8.4 + k, Y0 - 0.1, 3.95)], r, mt, 14, c=c) for k, r, mt, c in ((-0.42, 0.20, "canvas", "#a9ada8"), (0.02, 0.15, "canvas", "#a9ada8"), (0.38, 0.09, "paint", "#8f2a1e"))] + [cyl(0.215, 0.05, "steel", (7.98, y, 3.95), (90, 0, 0), seg=14, c="#7a7f7f") for y in np.arange(-10.2, -3.4, 1.35)], lit="vx")
m.solid((1.1, 7.9, 0.4), (8.4, -7.0, 3.95), surf="metal", show=False)

# ================================================================ the north field
G(dish(), 2.5, 17.5, -30, -0.05)
m.decal("site_a", (1.9, 14.0, H(1.9, 14.0) + 0.02), 0.01)
m.beam_lamp(-2.6, 14.6, 1.0, 130, (0.75, 0.42, 0.62), 1500, "led", 62, cone=4.0); m.beam_lamp(4.6, 13.2, 0.9, 190, (-0.25, 0.68, 0.72), 1200, "led", 60, cone=3.5)
for x, y in ((-2.6, 14.6), (4.6, 13.2)):
    m.add([rod((x, y, -0.2), (x, y, 0.95), 0.04, "steel"), box((0.5, 0.5, 0.2), "concrete", (x, y, 0.0), bevel=0.02)], lit="vx")
G(cabinet(1.2, 1.5, 0.6, "#69726f", 2), 5.6, 15.0, -38); G(reel(), -1.5, 15.9, 70); G(crate(1.2, 1.1, 1.1), 7.4, 15.4, 24); G(crate(1.0, 1.0, 0.9, seed=1), 8.2, 14.3, 60); G(case(1.1, 0.6, 0.5), 7.4, 15.4, 50, 1.06)
m.add(piping([(5.3, 14.6, 0.12), (4.4, 12.2, 0.10), (3.9, 8.6, 0.12)], 0.05, "#23282a"), lit="vx")
G(snowcat("#9aa19c", True), -9.3, 14.3, 18); G(blocks(2.6, 3, 7), -4.2, 15.9, 62); G(blocks(3.2, 3, 8), 8.3, 11.6, -12); G(blocks(2.6, 4, 9), 12.6, 15.9, 82); G(blocks(2.6, 3, 11), -15.4, 11.9, -58)
for i, (x, y, s) in enumerate(((-12.6, 20.3, 1.5), (-6.9, 21.0, 1.25), (-4.9, 18.9, 0.8), (11.6, 20.6, 1.5), (7.9, 20.9, 1.0), (-31.8, 16.6, 1.5), (-29.6, 18.6, 1.0), (31.5, 18.3, 1.6), (29.2, 20.4, 1.1), (15.0, 18.2, 0.7), (-24.0, 21.3, 1.2), (-30.8, -19.6, 1.4), (30.6, -20.4, 1.3))):
    g = rock((2.3 * s, 1.7 * s, 1.35 * s), 40 + i).at((x, y, H(x, y) - 0.1))
    m.add(g, lit="vx", col="mesh"); m.solid((1.5 * s, 1.1 * s, 1.0 * s), (x, y, H(x, y) + 0.3 * s), i * 50, occ=s > 1.3)
# research camp
for x, y, r, c in ((-21.6, 18.0, 160, "#b0531f"), (-17.4, 19.6, 190, "#a84c1c"), (-25.4, 17.4, 120, "#8f4420")):
    G(tent(c), x, y, r, -0.02)
    m.lamp((*m._spin(x, y, r, 0, -1.75), H(x, y) + 0.8), (1.0, 0.52, 0.2), 26, "point", size=0.3, glow=0.8)
G(sled(), -19.6, 15.9, 70); G(crate(0.9, 0.9, 0.8), -19.5, 15.7, 20, 0.40); G(case(1.0, 0.55, 0.45, ORANGE), -23.6, 19.2, 30); G(case(0.9, 0.5, 0.4), -19.5, 20.6, 100); G(weather(), -27.9, 15.4, 20); G(barrel(RUST), -22.9, 15.4); G(folding_ := table(1.2, 0.7), -18.9, 17.6, 40)
for x, y, r in ((-31.4, 13.2, 20), (-34.2, 16.8, -10)):
    G(turbine(), x, y, r)
for x, y in ((-15.2, 13.9), (-9.0, 11.9), (-5.2, 11.0), (6.0, 12.3), (11.4, 12.9), (15.2, 11.1), (-20.5, 12.4), (-25.5, 13.2)):
    G(marker(), x, y, rng.random() * 360); m.lamp((x, y, H(x, y) + 1.83), (1.0, 0.6, 0.2), 2.0, "point", size=0.05, glow=0.5)
# fuel depot
for y in (18.3, 13.6):
    G(tank(), 21.6, y, 0)
m.decal("flam", (21.6, 13.6 - 1.46, 2.0), 0.8, n=(0, -1, 0)); m.decal("star", (19.4, 13.6 - 1.455, 2.05), 0.9, n=(0, -1, 0), alpha=0.8); m.decal("n1", (23.9, 13.6 - 1.46, 2.0), (0.7, 1.0), n=(0, -1, 0)); m.decal("n2", (23.9, 18.3 - 1.46, 2.0), (0.7, 1.0), n=(0, -1, 0))
G(pump(), 16.9, 15.6, 90); G(barrel(RUST), 27.2, 12.4); G(barrel(RUST), 27.9, 12.7, 50); G(barrel(NAVY), 27.5, 13.05, 90); G(extinguisher(), 17.2, 12.7, 0, 0.0)

# ================================================================ yards
# store: a half-round hut one can walk through
NX0, NX1, NY, NR = 18.6, 27.6, 2.2, 2.7
arc = lambda x, r: [(x, NY + r * math.cos(t), r * math.sin(t) - 0.02) for t in np.linspace(0, math.pi, 17)]
ends = np.linspace(NX0, NX1, 7)
m.add([loft([arc(x, NR) for x in ends], "panel", c="#566068", closed=False, flip=True), loft([arc(x, NR - 0.07) for x in ends], "panel", c="#8b8f84", closed=False)], col="mesh", surf="metal")
m.add([sweep(arc(float(x), NR + 0.01), rect(0.05, 0.07), "paint", c="#414b50", up=(1, 0, 0)) for x in np.arange(NX0, NX1 + 0.1, 0.9)] + [sweep(arc(float(x), NR - 0.12), rect(0.07, 0.07), "paint", c="#5d5a4a", up=(1, 0, 0)) for x in np.arange(NX0 + 0.45, NX1, 1.8)], lit="vx")
m.floor(NX0, NX1, NY - NR + 0.1, NY + NR - 0.1, 0.08, "planks", tint=0.8, surf="wood")
for x in (NX0 + 0.03, NX1 - 0.03):
    for s in (-1, 1):  # end walls beside the openings
        pts = [(NY + s * 1.0, 0), *[(NY + s * NR * 0.985 * math.cos(t), NR * 0.985 * math.sin(t)) for t in np.linspace(0, math.acos(1.0 / (NR * 0.985)), 8)]]
        m.add(prism(pts if s > 0 else pts[::-1], 0.08, "planks", (x, 0, 0), axis="x", c="#7c3328"), lit="vx", col="mesh", surf="wood")
    top = math.acos(1.0 / (NR * 0.985))
    m.add(prism([(NY + 1.0, 2.26), *[(NY + NR * 0.985 * math.cos(t), NR * 0.985 * math.sin(t)) for t in np.linspace(top, math.pi - top, 6)], (NY - 1.0, 2.26)], 0.08, "planks", (x, 0, 0), axis="x", c="#7c3328"), lit="vx", col="mesh", surf="wood"); m.door(x, NY, 0.08, 90, 2.0, 2.2, 0.1, None)
for i, x in enumerate((20.0, 22.0, 24.2, 26.2)):
    A(shelf(1.7, seed=20 + i), x, NY + 1.72, 0, 0.08)
    if i != 1:
        A(shelf(1.7, seed=30 + i), x, NY - 1.72, 180, 0.08)
A(crate(1.0, 0.9, 0.9), 22.1, NY - 1.5, 5, 0.08); A(crate(0.7, 0.7, 0.6, seed=1), 22.1, NY - 1.55, 30, 0.98)
for x in (20.6, 25.4):
    m.batten(x, NY, NR - 0.16, 0, 34, "warm")
m.bulk(NX0 - 0.02, NY, 2.5, -90, 50, "warm"); m.bulk(NX1 + 0.02, NY, 2.5, 90, 50, "warm")
m.decal("n3", (NX0 - 0.03, NY + 1.55, 1.3), (0.6, 0.85), n=(-1, 0, 0)); m.decal("n3", (NX1 + 0.03, NY - 1.55, 1.3), (0.6, 0.85), n=(1, 0, 0))
# east
cont(20.6, -6.6, None, 92, NAVY, "c_north", "c_code2"); cont(28.2, -11.6, None, 8, RUST, "c_orrin", "c_code3"); cont(28.6, -11.5, 2.55, 2, SAND, "c_north", "c_code1")
G(truck(), 21.0, -16.4, 14); G(forklift(), 30.3, -4.6, 160); G(crate(1.2, 1.1, 1.0), 25.3, -7.0, 15); G(crate(1.0, 1.0, 0.9, seed=1), 26.4, -7.5, 40); G(crate(0.9, 0.9, 0.8, seed=1), 25.3, -7.0, 30, 0.96); G(blocks(3.2, 3, 12), 30.2, 7.2, 8); G(blocks(2.6, 3, 13), 16.2, 7.6, 64); G(tarp(2.6, 1.7, 1.3, NAVY, 3), 31.6, 11.6, 20); G(jersey(), 27.5, -1.8, 90); G(barrel(NAVY), 17.2, -11.9); G(barrel(RUST), 17.8, -11.6, 30); G(crate(1.1, 1.1, 1.0), 32.0, 1.2, 6)
# west
cont(-23.6, -6.4, None, 88, GREEN, "c_orrin", "c_code2"); cont(-20.6, -14.6, None, 10, RUST, "c_hesper", "c_code3"); G(mast(), -22.6, 3.4, -30, -0.1); G(snowcat(SIGNAL, True), -29.4, -14.8, 168)
G(crate(1.2, 1.2, 1.1), -26.6, -1.4, 20); G(crate(1.0, 1.0, 0.9, seed=1), -27.6, -0.7, 50); G(tarp(2.5, 1.6, 1.25), -29.6, 7.4, 100); G(blocks(3.2, 3, 14), -27.6, 4.9, 84); G(blocks(2.6, 3, 15), -18.6, 7.4, 20); G(jersey(), -19.9, -2.4, 84); G(barrel(NAVY), -21.0, 0.2); G(barrel(NAVY), -21.6, 0.35, 30); G(reel(), -25.0, 9.2, 20); G(crate(1.0, 1.0, 1.0), -32.0, -2.2, -8); G(dumpster(), -15.9, -17.8, 90)
for a in (60, 180, 300):  # anchors of the mast
    x, y = -22.6 + 9.5 * math.cos(math.radians(a)), 3.4 + 9.5 * math.sin(math.radians(a))
    m.add(box((0.5, 0.5, 0.5), "concrete", (x, y, H(x, y) + 0.05), (0, 0, a), bevel=0.03), lit="vx"); m.solid((0.5, 0.5, 0.4), (x, y, H(x, y) + 0.1), a)
m.lamp((-22.6, 3.4, 24.2), "red", 1, "point", glow=3.0, flicker=2.0); m.lamp((-22.6, 3.4, 12.4), "red", 1, "point", glow=1.6)
for x, y, r, p in ((-28.4, -10.9, 180, 800), (-19.0, 9.3, 0, 750), (17.6, -11.4, 180, 800), (30.6, -1.0, 90, 800), (16.0, 10.3, 0, 750), (-33.6, 6.0, -90, 700), (29.0, 17.3, 0, 700)):
    m.post(x, y, r, p, color="sodium" if y < -10 else (1.0, 0.80, 0.56), z=H(x, y) - 0.1)
# the station's name on its west and east ends
for x, y, n in ((X0 - 0.13, -0.9, -1), (X1 + 0.13, 6.2, 1)):
    sign("t_frost", x, y, 3.85, (n, 0), 2.3, 0.35)
    m.lamp((x + n * 0.5, y, 4.35), "warm", 10, "spot", aim=(-n * 0.5, 0, -0.5), angle=130, size=0.1, glow=0)
for x, y, r in ((-29, -8.9, 90), (-17, -6.6, 92), (18, -9.0, 88), (33, -6.7, 90), (-13.0, -8.9, 90), (13.5, -6.9, 91)):
    for k in (-1.03, 1.03):
        m.decal("tyre", (x, y + k, H(x, y + k) + 0.005), (0.6, 4.2), r, tint=(0.55, 0.58, 0.62), alpha=0.5)

# ================================================================ beyond: mountains, sea ice, a ship
AZ, RR = np.linspace(-112, 112, 72), [57, 60, 76, 96, 124, 160, 210]
rings = []
for i, a in enumerate(AZ):
    s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
    low = ease(0, 16, 112 - abs(a))  # both ends of the range run out into the sea
    hi = 20 + 26 * tex(NB, i * 9.0, 40) + 20 * tex(NA, i * 21.0, 260) + 8 * math.cos(math.radians(a))
    rings.append([(s * r, c * r, -16.0 if k == 0 else -16.0 + (14.0 + hi * f * (0.75 + 0.5 * tex(NB, i * 37.0, k * 71 + 11))) * low) for k, (r, f) in enumerate(zip(RR, (0.0, 0.0, 0.10, 0.34, 0.72, 1.0, 0.55)))])
m.add(loft(rings, "rock", c="#56616a", closed=False), lit="vx", zone="far")
from scipy.spatial import Voronoi
pr = np.random.default_rng(8)
pts = np.stack([pr.uniform(-260, 260, 420), -25 - pr.random(420) ** 1.5 * 330], 1)
vor = Voronoi(np.concatenate([pts, [(-900, 0), (900, 0), (0, 900), (0, -1500)]]))
floes = []
for k in range(len(pts)):
    reg = vor.regions[vor.point_region[k]]
    if -1 in reg or not reg:
        continue
    q = vor.vertices[reg]
    c0 = q.mean(0)
    if np.abs(q - c0).max() > 60:
        continue
    q = c0 + (q - c0) * pr.uniform(0.80, 0.96)
    q = q[np.argsort(np.arctan2(*(q - c0).T[::-1]))]
    if len(q) > 2 and q[:, 1].max() < -25.5:
        z = -12.0 + pr.uniform(0.15, 0.5)
        floes.append(prism([tuple(p) for p in q], 0.9, "snow", (0, 0, z - 0.45), axis="z", c="#b9c6d2" if pr.random() < 0.7 else "#9fb0bf"))
m.add(floes, lit="vx", zone="far")
m.opt["env"]["water"] = [-420, 420, -420, -24.9, -12.0]
ship = [prism([(-34, 0), (-38, 7), (36, 7), (32, 0)], 11, "paint", axis="y", c="#6b2a1e"), box((16, 9.5, 11), "paint", (-20, 0, 12.5), c="#9aa09a", bevel=0), box((10, 9, 4), "paint", (-19, 0, 20), c="#9aa09a", bevel=0), cyl(1.6, 7, "paint", (-25, 0, 23), seg=12, c="#8f2a1e"), rod((18, 0, 7), (18, 0, 26), 0.5, "paint", "#a5832c"), rod((18, 0, 24), (2, 0, 15), 0.4, "paint", "#a5832c")] + [box((0.9, 9.7, 0.9), "smooth:glow=3", (-26.5 + k * 2.1, 0, 10 + lv * 3.2), c="#ffd6a0", bevel=0) for k in range(7) for lv in range(3) if (k * 3 + lv) % 4]
m.add(merge(ship).at((62, -150, -12.8), (0, 0, 24)), lit="vx", zone="far")
for dx, dz, c in ((-19, 24, "led"), (18, 27, "warm"), (-36, 9, "led"), (34, 9, "green"), (-12, 14, "warm"), (-26, 14, "warm")):
    m.lamp((62 + dx * 0.91, -150 + dx * 0.41, -12.8 + dz), c, 1, "point", glow=2.6)
for k in range(9):  # lights of the ice runway
    for s in (-1, 1):
        m.lamp((-46 - k * 9, -6.9 + s * 5, 0.3), (0.35, 0.55, 1.0) if k else (0.3, 1.0, 0.4), 1, "point", glow=0.8)

# ================================================================ gameplay
gz = lambda x, y: H(x, y) + 0.03
for s in (1, 2):
    k = -1 if s == 1 else 1
    yaw = -90 if s == 1 else 90
    for x, y in ((33.2, -9.3), (34.0, -6.6), (33.2, -3.9), (34.0, -0.6), (33.4, 4.6), (34.2, 8.4), (32.8, -14.6), (33.8, 13.0) if s == 2 else (34.0, 10.6)):
        m.mark("spawns", [k * x, y, gz(k * x, y), yaw, s])
for x, y, z, yaw in ((-23.6, 15.9, None, -90), (-13.6, 17.6, None, -90), (-7.2, 19.0, None, -90), (6.6, 19.0, None, 90), (14.2, 13.2, None, 90), (28.6, 16.0, None, 90), (24.4, 11.2, None, 90), (-27.6, 13.4, None, -90), (-20.6, -4.6, None, -90), (-26.2, -18.0, None, -45), (-17.0, -20.6, None, -45), (-9.0, -22.2, None, -90), (5.5, -22.2, None, 90), (17.0, -20.8, None, 45), (27.0, -17.6, None, 45), (16.0, -9.2, None, 90),
                     (31.0, 9.2, None, 90), (-11.6, -12.6, GF, -90), (-1.2, -17.6, GF, 0), (12.0, -12.0, GF, 90), (4.9, -17.6, GF, 0), (-14.0, 5.4, S0, -90), (-9.7, -0.9, S0, 0), (4.1, 4.3, S0, 90), (-4.1, 3.9, S0, -90), (12.2, 7.4, S0, 180), (9.9, -2.3, S0, 0), (-12.0, 5.4, SR, -90), (11.4, 1.6, SR, 90), (24.0, 2.2, 0.08, 90), (-4.0, -7.4, None, 0), (-15.8, 9.6, None, -90)):
    m.mark("spawns", [x, y, gz(x, y) if z is None else z, yaw, 0])
m.mark("flags", [-20.2, 10.2, gz(-20.2, 10.2)], [DX, DY + 2.0, S0], [17.6, -7.6, gz(17.6, -7.6)])
m.mark("bombs", [0.2, 13.8, gz(0.2, 13.8)], [7.6, -14.9, GF])
m.mark("posts", [-11.5, 4.0, SR], [9.0, 1.6, SR], [DX + 1.0, DY + 3.6, SR], [-3.5, -19.3, MZ], [5.0, -19.3, MZ], [-9.0, 6.6, S0], [1.6, -1.9, S0], [-16.6, 16.6, gz(-16.6, 16.6)], [13.8, 15.8, gz(13.8, 15.8)])
m.opt["reflect"] = [dict(pos=(0, 2.6, 2.6), size=(10, 11.2, 3.3), inside=True, eye=(1.5, -2.2, 0)), dict(pos=(-10, 2.6, 2.6), size=(10.2, 11.2, 3.3), inside=True), dict(pos=(9, 2.6, 2.6), size=(8.2, 11.2, 3.3), inside=True), dict(pos=(-5.75, GM, 3.0), size=(14.5, 9.5, 6.4), inside=True, eye=(4.0, 2.6, 0)), dict(pos=(7.25, GM, 3.0), size=(11.5, 9.5, 6.4), inside=True),
                    dict(pos=(DX, DY, SR + 2.6), size=(11.4, 11.4, 5.8), inside=True, eye=(0, -3.4, -0.9)), dict(pos=(0, 16, 6), size=(70, 15, 16), inside=False, eye=(-5, -3, -3)), dict(pos=(0, -7.2, 5), size=(72, 7.5, 12), inside=False, eye=(-6, 0, -2.5))]

if __name__ == "__main__":
    if "--look" in sys.argv:
        import preview
        i = sys.argv.index("--look")
        obs, *thin = m.finish(look=True)
        mat = preview.flat_material()
        for o in obs + [t for t in thin if t]:
            o.data.materials.clear()
            o.data.materials.append(mat)
            o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
            if o in thin:
                o.hide_render = True
        for o in bpy.context.scene.objects:
            if o.type == "LIGHT":
                o.hide_render = True
        for k in range(i + 1, len(sys.argv), 4):  # several views: out.png cam aim lens, repeated
            v = [float(q) for a in sys.argv[k + 1:k + 3] for q in a.split(",")]
            preview.shoot(sys.argv[k], v[:3], v[3:], lens=float(sys.argv[k + 3]), spp=10, sky=1.0)
    else:
        m.finish()
