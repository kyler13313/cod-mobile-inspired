"""COLDHARBOR: a joint logistics terminal at blue hour, just after rain. Three lanes between the landward gate (west) and the quay (east):
hangar in the north, container yard in the middle, two-storey operations building in the south.
Run: /opt/bpy/bin/python art/maps/coldharbor.py [--draft]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import props as P
from mapkit import *
from props import *

m = Map("coldharbor", "Coldharbor", sky=f"{GAME}/textures/sky_dusk.webp", sky_power=1.0, bounds=(-36, 34, -21, 26), floors=[0.0, 3.7], wet=1.0, gain=1.3, pages=2, levels=5,
        moon=dict(aim=(0.52, 0.30, -0.80), color=(0.62, 0.74, 1.0), power=0.10), env=dict(sky="dusk", fog=(0.10, 0.125, 0.16), fog_density=0.011, glow=0.7, exposure=1.55, rain=1.0),
        areas=[(-36, 34, -21, 26, (38, 45, 50)), (-16, 16, 8, 25, (52, 61, 67)), (-14, 14, -20, -7, (58, 67, 73))])
rng = np.random.default_rng(11)
EXT, INT, PAINTED = "#7b8082", "#a39f90", "#56686a"


def T2(mat, h):
    return P.T(mat, h)


# ================================================================ ground
m.floor(-36, -16, -21, 26, 0, "asphalt", tint=1.9)
m.floor(-16, -14, -21, -7, 0, "asphalt", tint=1.9)
m.floor(-16, 16, -7, 8, 0, "concrete_floor", tint=0.72)
m.floor(16, 33, -21, 26, 0, "concrete_floor", tint=0.85)
m.floor(14, 16, -21, -7, 0, "concrete_floor", tint=0.85)
m.floor(-16, 16, 8, 25, 0, "concrete_floor", tint=1.05)
m.floor(-14, 14, -20, -7, 0, "floor_tile", tint=0.9)
m.add(plane(-60, 33, -40, 45, -0.06, "asphalt", 1, 1), lit="vx", zone="far")
for x in (-16, 16):
    m.add(box((0.35, 15.0, 0.012), "steel", (x, 0.5, 0.004), c="#4b5053", bevel=0), lit="vx")
# crane rails and drains across the yard
for y in (-2.9, 3.9):
    m.add(box((31.6, 0.16, 0.02), "steel", (0, y, 0.006), c="#5d6265", bevel=0), lit="vx")
for x, y in ((-10, 0.5), (3, -4.7), (12, 2.5), (-24, 3), (-28, -12), (24, 4), (21, -12), (-20, 12)):
    m.decal("drain", (x, y, 0), 0.7)

# ================================================================ perimeter
def perimeter(a, b, h=3.3):
    """Precast wall with pilasters and wire on top; a to b keeps the yard on the right-hand side."""
    L = math.dist(a, b)
    u = np.subtract(b, a) / L
    n = np.array([u[1], -u[0]])
    m.wall(a, b, 0, h, 0.25, ("concrete", "concrete", "concrete"), tint=0.85)
    for k in np.arange(1.5, L, 3.0):
        p = np.asarray(a) + u * k + n * 0.16
        m.add(box((0.3, 0.12, h), "concrete", (*p, h / 2), (0, 0, math.degrees(math.atan2(u[1], u[0]))), bevel=0.02, tint=0.9, drop="-z"), lit="vx")
    m.add(P.fence_posts((*a, h - 0.05), (*b, h - 0.05), 0.5, 3.0), lit="vx")
    m.solid((L, 0.3, 10), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, h + 5), math.degrees(math.atan2(u[1], u[0])), surf="void", show=False)


perimeter((-36, -21), (-36, -3.2))
perimeter((-36, 4.2), (-36, 26))
perimeter((-36, 26), (-16, 26))
perimeter((-14, -21), (-36, -21))
perimeter((33, -21), (14, -21))
perimeter((16, 26), (33, 26))
# the gate
gate = [box((0.5, 0.5, 4.4), "concrete", (-36, y, 2.2), bevel=0.03, tint=0.9, drop="-z") for y in (-3.4, 4.4)]
gate += [beam((-36, -3.2, z), (-36, 4.2, z), 0.08, 0.10, "paint", "#3f5148") for z in (0.15, 1.6, 3.05)] + [box((0.05, 0.05, 3.0), "paint", (-36, y, 1.6), c="#3f5148", bevel=0) for y in np.arange(-3.1, 4.2, 0.22)]
gate += [box((0.18, 8.4, 0.9), "paint", (-36, 0.5, 4.75), c="#22292d", bevel=0.02)]
m.add(gate, lit="vx")
m.solid((0.2, 7.8, 9), (-36, 0.5, 4.5), surf="metal")
m.decal("t_cold", (-35.9, 0.5, 4.75), (3.9, 0.84), n=(1, 0, 0), alpha=0.95)
for y in (-2.0, 3.0):
    m.bulk(-35.85, y, 4.15, 90, 90, "led")
# guard hut
hut = [box((2.4, 2.0, 0.12), "concrete", (-34.0, 6.9, 0.06), bevel=0.01), box((2.7, 2.3, 0.14), "paint", (-34.0, 6.9, 2.62), c="#3d484c", bevel=0.03)]
for x0, y0, sx, sy in ((-35.15, 6.9, 0.08, 1.9), (-34.0, 7.85, 2.3, 0.08)):
    hut.append(box((sx, sy, 2.45), "panel", (x0, y0, 1.33), c="#8f9690", bevel=0))
hut += [box((2.3, 0.08, 1.0), "panel", (-34.0, 5.95, 0.6), c="#8f9690", bevel=0), box((0.08, 0.7, 2.45), "panel", (-32.85, 7.5, 1.33), c="#8f9690", bevel=0), box((0.08, 0.14, 2.45), "panel", (-32.85, 6.0, 1.33), c="#8f9690", bevel=0), box((0.08, 0.14, 1.5), "panel", (-35.1, 5.98, 1.8), c="#8f9690", bevel=0)]
m.add(hut, lit="vx")
m.pane((-35.1, 5.95), (-32.9, 5.95), 1.1, 2.55, dirt=0.4, solid=True)
m.put(desk(1.4, 0.6), (-34.3, 7.35, 0.12), 0)
m.put(monitor(), (-34.5, 7.4, 0.87), 0)
m.decal("screen_cctv", (-34.5, 7.37 - 0.025, 1.17), (0.5, 0.3), n=(0, -1, 0), glow=1.6)
for size, loc in (((0.08, 1.9, 2.5), (-35.15, 6.9, 1.3)), ((2.3, 0.08, 2.5), (-34, 7.85, 1.3)), ((2.3, 0.08, 1.0), (-34, 5.95, 0.6)), ((0.08, 0.7, 2.5), (-32.85, 7.5, 1.3)), ((2.7, 2.3, 0.14), (-34, 6.9, 2.62))):
    m.solid(size, loc, surf="metal")
m.batten(-34.0, 6.9, 2.53, 0, 20, "fluor")

# ================================================================ hangar
H0, H1 = 8.1, 9.3
band = lambda a, b, holes, lm, rm: (m.wall(a, b, 0, 1.3, 0.3, (lm[0], rm[0], "concrete"), holes, surf="concrete"), m.wall(a, b, 1.3, H0, 0.3, (lm[1], rm[1], "paint"), holes, surf="metal", tint=0.9))
sw = [(6.5, 8.7, 0, 2.45), (23.3, 25.5, 0, 2.45)] + [(s, s + 3.2, 4.7, 6.5) for s in (1.6, 10.4, 18.4, 27.2)]
band((-16, 8), (16, 8), sw, ("concrete", "panel"), ("concrete", "panel"))
band((-16, 8), (-16, 25), [(3, 14, 0, 6.3)], ("concrete", "panel"), ("concrete", "panel"))
band((16, 25), (16, 8), [(3, 14, 0, 6.3)], ("concrete", "panel"), ("concrete", "panel"))
band((16, 25), (-16, 25), [], ("concrete", "panel"), (None, None))
for x in (-12.8, -4.0, 4.0, 12.8):
    m.window(x, 8, 4.7, 0, 3.2, 1.8, 0.3, 4, 2, dirt=0.8)
for x, lf in ((-8.4, 105), (8.4, None)):
    m.door(x, 8, 0, 0, 2.2, 2.45, 0.3, lf, "#465a5e", both=True)
# sliding doors, half closed
for s in (-1, 1):
    for y, k in ((9.9, 0), (22.7, 1)):
        g = [box((0.12, 6.0, 6.2), "panel", (0, 0, 3.15), c="#6f8084", bevel=0.01)] + [box((0.2, 0.14, 6.2), "paint", (0, yy, 3.15), c="#4c5a5e", bevel=0.01) for yy in (-2.93, -1.46, 0, 1.46, 2.93)] + [box((0.2, 6.0, 0.16), "paint", (0, 0, z), c="#4c5a5e", bevel=0.01) for z in (0.14, 3.1, 6.2)]
        m.add(merge(g).at((s * 16.32, y + (0.9 if k == 0 else -0.3), 0)), lit="vx")
        m.solid((0.2, 6.0, 6.3), (s * 16.32, y + (0.9 if k == 0 else -0.3), 3.15), surf="metal", occ=True)
    m.add([beam((s * 16.34, 7.2, 6.5), (s * 16.34, 25.6, 6.5), 0.2, 0.22, "steel", "#4a5053")], lit="vx")
    m.decal("stripes", (s * 16.44, 13.75, 0.9), (1.6, 0.2), 90, (s, 0, 0))
    m.decal("stripes", (s * 16.44, 19.45, 0.9), (1.6, 0.2), 90, (s, 0, 0))
# steelwork
for i, x in enumerate(np.arange(-16, 16.1, 4)):
    xx = float(np.clip(x, -15.7, 15.7))
    m.add(truss(16.6, 0.75, 8, 0.95, "#55605f").at((xx, 16.5, 7.25), (0, 0, 90)), lit="vx")
    for y in (8.28, 24.72):
        if abs(x) < 15 or y > 10:
            m.add(girder((xx, y, 0), (xx, y, 7.3), 0.22, 0.24, c="#55605f"), lit="vx")
            m.solid((0.24, 0.26, 7.3), (xx, y, 3.65), surf="metal")
for y in np.arange(9.2, 24.5, 2.1):
    z = 8.0 + 0.95 * (1 - abs(y - 16.5) / 8.3)
    m.add(beam((-16, y, z + 0.05), (16, y, z + 0.05), 0.08, 0.14, "paint", "#55605f"), lit="vx")
# roof in strips; every other bay has a skylight
for s in (-1, 1):
    y0, y1, z0, z1 = 16.5 - s * 9.0, 16.5, H0 + 0.02, H1
    ya, yb = 16.5 - s * 6.4, 16.5 - s * 2.2
    at = lambda y: z0 + (z1 - z0) * (1 - abs(y - 16.5) / 9.0)
    for i in range(8):
        x = -16 + i * 4
        sky = i in (1, 3, 4, 6)
        for a, b in (((y0, ya), (yb, y1)) if sky else ((y0, y1),)):
            q = [(x, a, at(a)), (x + 4, a, at(a)), (x + 4, b, at(b)), (x, b, at(b))]
            q = q if s > 0 else q[::-1]
            m.add([quad(*q, "panel", c="#4c5658"), quad(*[(px, py, pz - 0.05) for px, py, pz in q[::-1]], "panel", c="#7d8684")])
        if sky:
            m.sheets.append(((x, ya, at(ya)), (x + 4, ya, at(ya)), (x + 4, yb, at(yb)), (x, yb, at(yb)), "glass", (0.45, 0.55, 0.6), 0.9))
            for k in range(5):
                m.add(beam((x + k, ya, at(ya)), (x + k, yb, at(yb)), 0.05, 0.06, "paint", "#4c5658"), lit="vx")
    ang = math.degrees(math.atan2(z1 - z0, 9.0)) * s
    m.solid((32.4, 9.05, 0.1), (0, 16.5 - s * 4.5, (z0 + z1) / 2), (ang, 0, 0), surf="metal", occ=True, show=False)
# catwalk along the north wall
m.grating(-15.6, 15.6, 23.3, 24.85, 3.6)
m.grating(-15.6, -14.2, 21.95, 23.3, 3.6)
m.grating(14.2, 15.6, 21.95, 23.3, 3.6)
for s in (-1, 1):
    m.stairs(s * 8.6, 22.62, 0, 90 if s < 0 else -90, 20, 0.18, 0.28, 1.34, closed=False, rails=(-1, 1))
m.rail([(-14.2, 23.3, 3.6), (14.2, 23.3, 3.6)])
for s in (-1, 1):
    m.rail([(s * 15.6, 23.3, 3.6), (s * 15.6, 21.95, 3.6), (s * 14.2, 21.95, 3.6)], solid=True)
for x in np.arange(-12, 12.1, 4):
    m.add([beam((x, 24.7, 3.5), (x, 23.35, 3.5), 0.1, 0.14, "paint", "#55605f"), beam((x, 24.6, 2.5), (x, 23.5, 3.45), 0.06, 0.06, "paint", "#55605f")], lit="vx")
# overhead crane with its hook
m.add([girder((-11.2, 8.6, 6.75), (-11.2, 24.4, 6.75), 0.3, 0.5, c="#b08a2a"), box((0.7, 0.9, 0.5), "paint", (-11.2, 13.2, 6.3), c="#8b6c1f", bevel=0.03), rod((-11.2, 13.2, 6.1), (-11.2, 13.2, 3.3), 0.012, "steel"), box((0.2, 0.14, 0.34), "paint", (-11.2, 13.2, 3.2), c="#b08a2a", bevel=0.03), lathe([(0.07, -0.02), (0.1, -0.02), (0.1, 0.02), (0.07, 0.02)], "steel", (-11.2, 13.2, 2.95), (90, 0, 0), seg=14)], lit="vx")
m.add([girder((-15.8, y, 6.45), (15.8, y, 6.45), 0.16, 0.24, c="#55605f") for y in (8.5, 24.5)], lit="vx")

# the landmark: a tilt-duct transport in for repairs
m.put(P.airframe(), (0, 16.3, 0), 0, surf := 1.0)
m.decal("star", (-2.6, 16.3 - 1.285, 2.15), 0.75, n=(0, -1, 0), alpha=0.9)
m.decal("air1", (-3.05, 16.3 - 1.285, 1.45), (0.85, 0.26), n=(0, -1, 0), alpha=0.9)
m.decal("star", (-2.4, 16.3 + 1.285, 2.15), 0.75, n=(0, 1, 0), alpha=0.9)
m.decal("air1", (3.0, 16.3 + 1.25, 2.0), (1.1, 0.33), n=(0, 1, 0), alpha=0.9)
m.decal("nostep", (-0.4, 16.3 - 2.4, 3.56), (0.8, 0.27), 0, (0, 0, 1), alpha=0.8)
m.lamp((-0.6, 16.3, 2.7), "red", 26, "point", size=0.05, glow=0.3)
m.add([box((0.3, 0.12, 0.03), "smooth:glow=5", (-0.6, 16.3, 2.86), c="#ff3b22", bevel=0)], lit="vx")
m.lamp((1.7, 16.3, 2.72), "warm", 30, "point", size=0.08, glow=0.3)  # so that the cabin is seen from the ramp
m.add([box((0.5, 0.14, 0.03), "smooth:glow=4", (1.7, 16.3, 2.87), c="#ffdcae", bevel=0)], lit="vx")
m.put(engine_stand(), (-2.6, 21.0), 24)
m.put(platform(), (-8.6, 15.0), 0)
m.put(scaffold(2.4, 1.2, 3.0), (3.2, 20.9), 0)
m.put(tool_cart(), (-5.0, 12.4), 200)
m.put(tool_cart(NAVY), (4.6, 12.1), 20)
m.put(tarp(2.6, 1.7, 1.3), (-12.3, 20.3), 80)
m.put(crate(1.2, 1.2, 1.1), (-13.2, 11.2), 8)
m.put(crate(1.0, 1.0, 0.9), (-12.0, 10.5), 30)
m.put(case(1.0, 0.55, 0.45), (-13.2, 11.2, 1.1), 15)
m.put(crate(1.3, 1.1, 1.1), (11.3, 11.3), -5)
m.put(crate(1.0, 1.0, 1.0), (12.6, 11.6), 12)
m.put(crate(0.9, 0.9, 0.8), (11.5, 11.3, 1.1), 20)
m.put(tarp(2.4, 1.6, 1.25, NAVY, 3), (11.6, 19.6), 95)
m.put(generator(), (7.9, 21.3), 180)
m.put(forklift(), (9.0, 14.2), 205)
for i, (x, c) in enumerate(((-13.9, NAVY), (-13.25, NAVY), (-13.6, RUST))):
    m.put(barrel(c), (x, 13.3 + (i == 2) * 0.62), i * 40)
for x, f, r in ((-6.4, workbench(2.2), 0), (-3.9, lockers(4), 0), (-1.6, shelf(1.8, seed=1), 0), (0.6, shelf(1.8, seed=2), 0), (3.1, workbench(2.4, seed=2), 0), (5.6, gas_bottles(4), 0), (7.2, cabinet(0.9), 0), (8.3, cabinet(0.9, doors=2), 0)):
    m.put(f, (x, 24.35), r)
for x, f in ((-13, lockers(3, seed=3)), (-10.6, cabinet(1.1, 1.9, 0.45, "#6a5a3a", 2)), (11.5, shelf(1.8, seed=5)), (13.6, shelf(1.8, seed=6))):
    m.put(f, (x, 24.3), 0)
for x, f, r in ((-3.0, workbench(2.0, seed=4), 180), (1.2, shelf(1.8, seed=8), 180), (4.8, lockers(3, seed=6), 180), (-5.4, gas_bottles(3), 180), (12.4, tyres(4, 2), 0), (13.5, tyres(3, 3), 0), (11.3, reel(), 20)):
    m.put(f, (x, 8.75 if r else 9.1), r)
m.add([duct([(-15, 9.6, 7.0), (15, 9.6, 7.0)], 0.6, 0.45), P.tray((-15, 24.2, 6.9), (15, 24.2, 6.9), 0.45, 7), piping([(-15.3, 24.6, 0.3), (-15.3, 24.6, 5.4), (15.2, 24.6, 5.4), (15.2, 24.6, 0.3)], 0.06, "#8a2f20"), piping([(-14.9, 24.65, 5.8), (14.9, 24.65, 5.8)], 0.05, "#5d6a6e")], lit="vx")
for x in (-10.5, -3.5, 3.5, 10.5):
    for y in (12.4, 20.6):
        m.bay(x, y, 7.4, 620 if (x, y) != (3.5, 20.6) else 300, "warm", 0.7)
for x in (-12, -4, 4, 12):
    m.batten(x, 24.0, 3.45, 0, 26, "fluor")
for x in (-9.9, 9.9):
    m.bulk(x, 7.85, 2.95, 0, 70, "sodium")
m.decal("t_hangar", (-12.7, 7.84, 3.3), (3.8, 0.87), n=(0, -1, 0))
m.decal("t_hangar", (-16.17, 23.6, 5.0), (2.4, 0.55), n=(-1, 0, 0))
m.decal("n2", (-16.45, 10.8, 3.4), (1.5, 2.1), n=(-1, 0, 0))
m.decal("n2", (16.45, 10.8, 3.4), (1.5, 2.1), n=(1, 0, 0))
m.decal("t_keep", (-10.6, 8.17, 2.0), (1.1, 0.33), n=(0, 1, 0))
for y in (10.2, 22.1):
    for x in np.arange(-15, 15, 3.0):
        m.decal("line_y", (x + 1.4, y, 0), (2.9, 0.14), alpha=0.85)
m.decal("site_a", (8.2, 16.6, 0), 2.6)
for n, x, y, s, r in (("oil1", -4.4, 18.6, 2.6, 0), ("oil2", 2.6, 13.2, 1.8, 40), ("oil1", 9.0, 14.4, 2.2, 100), ("crack1", -10, 17.8, 3.0, 0), ("crack2", 6.5, 10.4, 2.6, 60), ("tyre", -13, 16.4, (0.5, 3.5), 90), ("tyre", -13, 18.0, (0.5, 3.5), 90), ("papers", -6.2, 23.0, 1.2, 0), ("scorch", -12.6, 13.5, 1.8, 0), ("oil2", -1.5, 20.6, 1.6, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.85)
for x, z in ((-14, 7.5), (-6, 7.4), (2, 7.6), (10.6, 7.4)):
    m.decal("leak1", (x, 7.84, z - 1.0), (1.2, 2.4), n=(0, -1, 0), alpha=0.8)
for x in (-11, 7, 14):
    m.decal("leak2", (x, 24.83, 5.6), (1.0, 2.6), n=(0, -1, 0), alpha=0.7)

# ================================================================ container yard
def cont(x, y, z=0.0, rot=0, c=RUST, logo=None, code=None, opened=False, solid=True):
    m.put(container(c, opened), (x, y, z), rot, solid=solid)
    a = math.radians(rot)
    for s in (-1, 1):
        nx, ny = math.sin(a) * s, -math.cos(a) * s
        face = lambda lx, lz: (x + lx * math.cos(a) + nx * 1.222, y + lx * math.sin(a) + ny * 1.222, z + lz)
        if logo and not opened:
            m.decal(logo, face(-0.6 * s, 1.55), (2.9, 0.83), n=(nx, ny, 0), alpha=0.82)
        if code:
            m.decal(code, face(1.9 * s if not opened else -1.6 * s, 2.15), (1.1, 0.3), n=(nx, ny, 0), alpha=0.85)
    if code:
        m.decal(code, (x + math.cos(a) * 3.045 - math.sin(a) * 0.55, y + math.sin(a) * 3.045 + math.cos(a) * 0.55, z + 2.2), (0.85, 0.23), n=(math.cos(a), math.sin(a), 0), alpha=0.8)


cont(-9.4, 5.15, 0, 0, RUST, "c_hesper", "c_code2")
cont(-8.9, 5.1, 2.6, 3, NAVY, "c_north", "c_code1")
cont(-1.2, 5.0, 0, 0, GREEN, None, "c_code3", opened=True)
cont(9.7, 5.3, 0, 180, SLATE, "c_orrin", "c_code3")
cont(-8.3, -2.15, 0, 180, TEAL, "c_north", "c_code1")
cont(7.0, -2.0, 0, 0, ORANGE, "c_hesper", "c_code2")
cont(8.1, -2.05, 2.6, -2, SAND, "c_orrin", "c_code3")
m.put(crate(1.15, 1.15, 1.1), (-11.3, -4.1), 4)
m.put(crate(1.1, 1.1, 1.25), (2.8, 4.7), 6)
m.put(tarp(2.4, 1.6, 1.2), (-5.0, 1.55), 12)
m.put(jersey(), (2.7, 1.9), 84)
m.put(jersey(), (-1.4, -0.9), 6)
m.put(crate(1.1, 1.1, 1.0, seed=1), (6.3, 1.55), 18)
m.put(crate(0.9, 0.9, 0.8, seed=1), (7.35, 1.35), -8)
m.put(case(1.1, 0.6, 0.5, NAVY), (6.3, 1.55, 1.0), 30)
m.put(generator("#5d5f45"), (-13.6, 1.6), 88)
m.put(sandbags(2.4, 5), (13.9, 0.6), 92)
for x, y, c in ((11.9, 2.8, RUST), (12.5, 2.5, NAVY), (-3.3, -4.2, NAVY), (-3.9, -4.4, GREEN), (-3.5, -4.85, RUST)):
    m.put(barrel(c), (x, y), rng.random() * 360)
for i in range(5):
    m.put(pallet(), (2.2 + rng.normal() * 0.03, -4.3 + rng.normal() * 0.03, i * 0.145), 90 + rng.normal() * 3)
m.put(pallet(), (-12.6, 6.3, 0), 30)
m.put(cone(), (1.2, -2.2)); m.put(cone(), (-2.9, 2.4)); m.put(cone(), (3.9, 0.2))
m.put(dumpster(), (12.9, -4.6), 180)
# gantry crane, seen from everywhere
CR = "#a8832a"
for s in (-1, 1):
    for y0, y1 in ((-2.9, -0.5), (3.9, 1.5)):
        m.add([beam((s * 13.6, y0, 0.7), (s * 12.9, y1, 9.0), 0.42, 0.42, "paint", CR, 0.02), box((1.5, 0.5, 0.45), "paint", (s * 13.6, y0, 0.45), c="#3c4245", bevel=0.04)] + [cyl(0.24, 0.14, "steel", (s * 13.6 + dx, y0, 0.24), (90, 0, 0), seg=14) for dx in (-0.5, 0.5)], lit="vx")
        m.solid((1.5, 0.5, 0.75), (s * 13.6, y0, 0.37), surf="metal")
        m.solid((0.42, 0.42, 8.6), (s * 13.25, (y0 + y1) / 2, 4.85), (math.degrees(math.atan2(y0 - y1, 8.3)) * 1.0, 0, 0), surf="metal", show=False)
    m.add([beam((s * 13.25, -1.9, 4.2), (s * 13.25, 2.9, 4.2), 0.24, 0.30, "paint", CR, 0.01), beam((s * 12.9, -0.7, 9.1), (s * 12.9, 1.7, 9.1), 0.5, 0.5, "paint", CR, 0.02)], lit="vx")
m.add([girder((-16.5, y, 9.7), (16.5, y, 9.7), 0.42, 0.85, c=CR) for y in (-0.35, 1.35)] + [railing([(-16.4, 1.75, 10.1), (16.4, 1.75, 10.1)], c=CR, gap=2.0)], lit="vx")
m.add([box((1.9, 2.4, 0.75), "paint", (3.4, 0.5, 10.5), c="#3c4245", bevel=0.05), box((1.5, 1.4, 1.7), "panel", (6.2, 0.4, 8.4), c="#8f9690", bevel=0.04), box((1.52, 1.2, 0.8), "smooth", (6.2, 0.4, 8.55), c="#0c1215", bevel=0.02)] + [rod((3.4 + dx, 0.5 + dy, 10.2), (3.4 + dx, 0.5 + dy * 1.6, 7.9), 0.014, "steel") for dx in (-0.6, 0.6) for dy in (-0.7, 0.7)] + [box((1.3, 5.9, 0.22), "paint", (3.4, 0.5, 7.85), c=CR, bevel=0.02)], lit="vx")
m.put(container(RUST), (3.4, 0.5, 5.2), 90, solid=False)
m.solid((2.44, 6.06, 2.6), (3.4, 0.5, 6.5), surf="metal", show=False)
m.decal("c_north", (3.4 - 1.222, 0.9, 6.75), (2.9, 0.83), n=(-1, 0, 0), alpha=0.8)
m.decal("c_north", (3.4 + 1.222, 0.1, 6.75), (2.9, 0.83), n=(1, 0, 0), alpha=0.8)
for x, ax in ((-10.5, 0.15), (-3.4, -0.1), (9.4, 0.1)):
    m.beam_lamp(x, -0.62, 9.35, 0, (ax, -0.14, -1), 2300, "led", 105, cone=7.0)
m.beam_lamp(13.4, 1.62, 9.35, 180, (-0.15, 0.3, -1), 1300, "led", 100, cone=6.0)
m.put(light_tower(), (-4.2, -2.3), 125)  # lights the middle, where the hanging container takes the crane's light away
m.lamp((-3.95, -2.15, 4.5), "led", 620, "spot", aim=(0.80, 0.52, -0.62), angle=120, size=0.35, glow=1.5, cone=3.5)
m.decal("site_b", (0.3, 1.0, 0), 0.01)
for n, x, y, s, r in (("crack1", -6.5, 0.2, 3.2, 20), ("oil1", 0.6, 2.9, 2.2, 0), ("oil2", 10.5, 0.4, 2.0, 30), ("tyre", -14.2, -4.6, (0.5, 4), 88), ("tyre", -14.2, -6.1, (0.5, 4), 92), ("crack2", 4.3, -5.4, 3, 0), ("moss", -15.2, 7.2, 1.2, 0), ("moss", 15, 7.3, 1.4, 0), ("arrow", -14.6, 3.2, (0.7, 1.3), -90), ("bay", 10.9, -5.6, 2.2, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.8)
for x in np.arange(-15, 15.5, 3.0):
    m.decal("line", (x + 0.5, -4.35, 0), (1.9, 0.12), alpha=0.7)

# ================================================================ operations building
F2, CE = 3.7, 3.35
Z = [(0, CE), (F2, 7.2)]
nh = [(1.4, 3.4, 0.95, 2.35), (5.4, 7.4, 0.95, 2.35), (12.7, 15.3, 0, 2.5), (9.8, 11.8, 0.95, 2.35), (16.2, 18.2, 0.95, 2.35), (21.6, 24.4, 0.95, 2.35),
      (2.1, 3.2, F2, 5.85), (24.8, 25.9, F2, 5.85), (13.45, 14.55, F2, 5.85), (5.6, 8.8, 4.65, 6.3), (9.8, 12.8, 4.65, 6.3), (15.2, 18.2, 4.65, 6.3), (19.2, 22.4, 4.65, 6.3)]
m.wall((-14, -7), (14, -7), 0, 8.0, 0.3, ("concrete", "plaster", "concrete"), nh)
we = [(5.8, 7.2, 0, 2.4), (9.2, 11.4, 0.95, 2.35), (5.9, 7.1, 4.65, 6.15), (9.2, 11.4, 4.65, 6.15)]
m.wall((-14, -20), (-14, -7), 0, 8.0, 0.3, ("concrete", "plaster", "concrete"), we)
ee = [(5.8, 7.2, 0, 2.4), (1.6, 3.8, 0.95, 2.35), (5.9, 7.1, 4.65, 6.15), (1.6, 3.8, 4.65, 6.15)]
m.wall((14, -7), (14, -20), 0, 8.0, 0.3, ("concrete", "plaster", "concrete"), ee)
m.wall((14, -20), (-14, -20), 0, 8.0, 0.3, (None, "plaster", "concrete"), [(0.6, 2.4, 4.6, 6.2), (25.6, 27.4, 4.6, 6.2)])
for x, w, dirt, gl in ((-11.6, 2.0, 0.6, True), (-7.6, 2.0, 0.6, False), (-3.2, 2.0, 0.5, True), (3.2, 2.0, 0.5, True), (9.0, 2.8, 0.7, False)):
    m.window(x, -7, 0.95, 0, w, 1.4, 0.3, 2, 1, glass=gl, dirt=dirt)
for x, w in ((-6.8, 3.2), (-2.7, 3.0), (2.7, 3.0), (6.8, 3.2)):
    m.window(x, -7, 4.65, 0, w, 1.65, 0.3, 3, 1, glass=abs(x) > 3, dirt=0.35)
for s in (-1, 1):
    m.window(s * 14, -9.7, 0.95, 90, 2.2, 1.4, 0.3, 2, 1, glass=s < 0)
    m.window(s * 14, -9.7, 4.65, 90, 2.2, 1.5, 0.3, 2, 1)
    m.window(s * 14, -13.5, 4.65, 90, 1.2, 1.5, 0.3, 1, 1)
    m.window(s * 12.5, -20, 4.6, 0, 1.8, 1.6, 0.3, 2, 1)
    m.door(s * 14, -13.5, 0, 90, 1.4, 2.4, 0.3, 100 if s < 0 else -100, "#4d5d60", window=True)
    m.door(s * 11.35, -7, F2, 0, 1.1, 2.15, 0.3, 95 if s < 0 else None, "#4d5d60")
m.door(0, -7, 0, 0, 2.6, 2.5, 0.3, -98, "#3f5256", window=True, both=True)
m.door(0, -7, F2, 0, 1.1, 2.15, 0.3, None)

WAIN = lambda a, b, z0, z1, holes, lc=PAINTED, rc=PAINTED: (m.wall(a, b, z0, z0 + 1.15, 0.16, ("plaster", "plaster", "plaster"), holes, tint=T2("plaster", lc)), m.wall(a, b, z0 + 1.15, z1, 0.16, ("plaster", "plaster", "plaster"), holes, tint=0.9))
d = lambda a, b, z=0: (a, b, z, z + 2.15)
WAIN((-13.85, -12.4), (13.85, -12.4), 0, CE, [d(3.85, 4.95), (11.85, 15.85, 0, 2.7), d(22.75, 23.85)])
WAIN((-13.85, -14.6), (13.85, -14.6), 0, CE, [(0.05, 2.75, 0, 2.9), d(6.85, 7.95), d(14.05, 15.15), d(22.25, 23.35), (24.95, 27.65, 0, 2.9)])
WAIN((-5, -12.4), (-5, -7.15), 0, CE, [d(2.2, 3.3)])
WAIN((5, -12.4), (5, -7.15), 0, CE, [d(2.2, 3.3)], "#3e5468", PAINTED)
WAIN((-11, -19.85), (-11, -14.6), 0, 7.2, [])
WAIN((11, -19.85), (11, -14.6), 0, 7.2, [])
WAIN((-2.5, -19.85), (-2.5, -14.6), 0, CE, [d(1.7, 2.8)], "#54603f", PAINTED)
WAIN((-13.85, -12.4), (13.85, -12.4), F2, 7.2, [d(1.95, 3.05, F2), (7.85, 9.45, F2, F2 + 2.4), (18.25, 19.85, F2, F2 + 2.4), d(24.65, 25.75, F2)])
WAIN((-10.9, -14.6), (10.9, -14.6), F2, 7.2, [d(3.9, 5.0, F2), d(12.9, 14.0, F2), d(18.3, 19.4, F2)])
WAIN((-9, -12.4), (-9, -7.15), F2, 7.2, [d(2.8, 3.9, F2)])
WAIN((9, -12.4), (9, -7.15), F2, 7.2, [d(2.8, 3.9, F2)])
WAIN((0, -19.85), (0, -14.6), F2, 7.2, [d(1.9, 3.0, F2)], "#54603f", PAINTED)
for x, y, z, r, lf in ((-9.45, -12.4, 0, 0, 92), (9.45, -12.4, 0, 0, None), (-6.45, -14.6, 0, 0, -95), (0.75, -14.6, 0, 0, None), (8.95, -14.6, 0, 0, -88), (-5, -9.65, 0, 90, None), (5, -9.65, 0, 90, -96), (-2.5, -17.6, 0, 90, None),
                       (-11.35, -12.4, F2, 0, 90), (11.35, -12.4, F2, 0, None), (-6.45, -14.6, F2, 0, -92), (2.55, -14.6, F2, 0, None), (7.95, -14.6, F2, 0, -96), (-9, -9.05, F2, 90, None), (9, -9.05, F2, 90, 94), (0, -17.4, F2, 90, None)):
    m.door(x, y, z, r, 1.1, 2.15, 0.16, lf, ["#55666a", "#5f5240"][int(abs(x)) % 2])
# slabs with stairwells, roof
wells = [(-13.9, -11.08, -19.85, -15.2), (11.08, 13.9, -19.85, -15.2)]
m.floor(-13.85, 13.85, -19.85, -7.15, F2, "floor_tile", wells, t=F2 - CE, under="ceiling_tile", tint=0.85, under_tint=0.85)
m.floor(-13.85, 13.85, -19.85, -7.15, 7.5, "roofing", t=0.3, under="ceiling_tile", tint=1.4, under_tint=0.85)
m.solid((27.7, 12.7, 0.2), (0, -13.5, 7.35), occ=True, show=False)
m.solid((22, 12.7, 0.2), (0, -13.5, 3.52), occ=True, show=False)
m.add([box((28.5, 0.42, 0.10), "concrete", (0, y, 8.03), bevel=0.02) for y in (-7, -20)] + [box((0.42, 13.4, 0.10), "concrete", (x, -13.5, 8.03), bevel=0.02) for x in (-14, 14)], lit="vx")
for s in (-1, 1):
    x0, x1 = (-13.15, -11.77) if s < 0 else (13.15, 11.77)
    m.stairs(x0, -15.2, 0, 180, 10, 0.185, 0.28, 1.32, c="#7a7c78", rails=())
    m.floor(min(-13.85 * -s, 11.08 * s), max(13.85 * s, 11.08 * s) if s > 0 else -11.08, -19.85, -18.0, 1.85, "concrete_floor", t=0.2, under="plaster") if s > 0 else m.floor(-13.85, -11.08, -19.85, -18.0, 1.85, "concrete_floor", t=0.2, under="plaster")
    m.stairs(x1, -18.0, 1.85, 0, 10, 0.185, 0.28, 1.32, c="#7a7c78", rails=())
    m.add([quad((s * 13.85, -18.0, 1.65), (s * 11.08, -18.0, 1.65), (s * 11.08, -18.0, 1.85), (s * 13.85, -18.0, 1.85), "concrete") if s < 0 else quad((s * 11.08, -18.0, 1.65), (s * 13.85, -18.0, 1.65), (s * 13.85, -18.0, 1.85), (s * 11.08, -18.0, 1.85), "concrete")], lit="vx")
    xm = s * 12.46
    m.rail([(xm, -15.2, 0), (xm, -18.0, 1.85)], "#39464a", kick=False)
    m.rail([(xm, -18.0, 1.85), (xm, -15.2, 3.7)], "#39464a", kick=False)
    m.rail([(s * 13.85, -15.17, F2), (xm, -15.17, F2)], "#39464a")
    m.batten(s * 12.46, -18.9, 7.15, 0, 34)
    m.bulk(s * 12.46, -19.8, 3.0, 180, 30, "warm")
    m.decal("t_exit", (s * 12.46, -14.68, 3.1), (0.62, 0.27), n=(0, -1, 0) if False else (0, 1, 0), glow=1.2)
# balcony over the yard with steel stairs at both ends
m.grating(-12.9, 12.9, -6.85, -5.35, F2)
m.rail([(-12.9, -5.35, F2), (12.9, -5.35, F2)], "#39464a")
for s in (-1, 1):
    m.stairs(s * 18.1, -6.1, 0, 90 if s > 0 else -90, 20, 0.185, 0.26, 1.35, closed=False, rails=(-1, 1), rail_c="#39464a")
    for x in (3.2, 8.0, 12.6):
        m.add([beam((s * x, -5.45, 0), (s * x, -5.45, 3.6), 0.12, 0.12, "paint", "#39464a"), beam((s * x, -6.8, 3.5), (s * x, -5.4, 3.5), 0.1, 0.14, "paint", "#39464a"), box((0.3, 0.3, 0.03), "steel", (s * x, -5.45, 0.015), bevel=0)], lit="vx")
        m.solid((0.14, 0.14, 3.6), (s * x, -5.45, 1.8), surf="metal")
for x in (-9.5, -4.6, 5.6, 10.6):
    m.batten(x, -6.4, 3.52, 0, 30, "led")
m.decal("t_ops", (0, -6.84, 2.98), (3.4, 0.65), n=(0, 1, 0))
m.decal("star", (-13.0, -6.84, 2.9), 0.9, n=(0, 1, 0), alpha=0.8)
# rooftop plant
for x, y, r in ((-9, -16.5, 0), (-6.5, -16.5, 0), (4, -11, 90), (8.5, -17, 180)):
    m.put(ac_unit(), (x, y, 7.5), r)
m.add([duct([(-9, -15.6, 8.0), (-3, -15.6, 8.0), (-3, -11, 8.0)], 0.7, 0.6)] + [cyl(0.05, 5.5, "steel", (11, -18, 10.2), seg=8), box((0.5, 0.06, 0.9), "smooth", (11, -18.1, 11.5), c=WHITE, bevel=0.02), lathe([(0.0, 0), (0.35, 0.05), (0.65, 0.22), (0.68, 0.22), (0.36, 0.0), (0.0, -0.06)], "paint", (9.3, -18.5, 9.1), (60, 0, 30), seg=18, c=WHITE)], lit="vx")
m.put(beacon(), (11, -18, 12.95))
m.lamp((11, -18, 13.2), "red", 160, "point", glow=1.2, flicker=2.0)

# --- ground floor rooms
A = lambda f, x, y, r=0, z=0.0, **k: m.put(f, (x, y, z), r, **k)
def work(x, y, r, z=0.0, scr="screen_term", two=False):
    """Desk with computer and chair; the user sits on the local -Y side... screens face the chair."""
    A(desk(), x, y, r, z)
    for i in ((-0.32, 0.32) if two else (0.0,)):
        px, py = m._spin(x, y, r, i - 0.15, 0.16)
        A(monitor(), px, py, r, z + 0.755)
        sx, sy = m._spin(x, y, r, i - 0.15, 0.16 - 0.0215)
        a = math.radians(r)
        m.decal(scr, (sx, sy, z + 1.055), (0.50, 0.30), n=(math.sin(a), -math.cos(a), 0), glow=1.7)
    px, py = m._spin(x, y, r, -0.1, -0.14)
    A(keyboard(), px, py, r, z + 0.755)
    px, py = m._spin(x, y, r, -0.1 + rng.normal() * 0.12, -0.78)
    A(chair(), px, py, r + 180 + rng.normal() * 25, z)


# mess
for x, y, r in ((-11.6, -9.0, 0), (-7.7, -9.0, 0)):
    A(table(2.2, 0.9), x, y, r)
    for k in (-0.6, 0.6):
        for s in (-1, 1):
            A(chair("#6b3a24"), x + k + rng.normal() * 0.06, y + s * 0.78, 180 if s < 0 else rng.normal() * 14)
A(vending(), -13.2, -11.3, 90); A(lockers(3, seed=4), -6.6, -12.07, 180); A(shelf(1.6, seed=9), -12.0, -12.05, 180)
m.decal("poster3", (-5.1, -11.5, 1.75), (0.7, 1.0), n=(-1, 0, 0)); m.decal("calendar", (-5.1, -8.2, 1.7), (0.4, 0.56), n=(-1, 0, 0))
m.decal("t_mess", (-9.45, -12.5, 2.45), (0.8, 0.22), n=(0, -1, 0))
# lobby
for s in (-1, 1):
    m.add([box((1.9, 0.7, 1.05), "planks", (s * 3.3, -10.9, 0.53), c="#6c5436", bevel=0.015, drop="-z"), box((2.05, 0.85, 0.05), "smooth", (s * 3.3, -10.9, 1.08), c="#2c3134", bevel=0.01)], lit="vx")
    m.solid((2.0, 0.8, 1.1), (s * 3.3, -10.9, 0.55), surf="wood")
m.decal("halcyon", (0, -10.0, 0), 2.2, alpha=0.0)
m.decal("star", (0, -9.4, 0), 2.6, alpha=0.55)
m.decal("map", (4.9, -8.0, 1.75), (1.5, 1.05), n=(-1, 0, 0)); m.decal("poster1", (-4.9, -8.0, 1.75), (0.75, 1.07), n=(1, 0, 0))
m.decal("poster4", (-3.2, -7.16, 2.75), (0.01, 0.01), n=(0, -1, 0))
A(extinguisher(), 4.88, -11.4, -90, 0.9); m.decal("extinguisher", (4.9, -11.4, 1.75), 0.26, n=(-1, 0, 0))
# server room (site B)
for i, x in enumerate((5.55, 6.2, 6.85, 7.5, 8.15)):
    A(rack(i), x, -11.82, 180)
for i, x in enumerate((10.75, 11.4, 12.05, 12.7, 13.35)):
    A(rack(5 + i, "#5b8cff"), x, -11.82, 180)
for i, y in enumerate((-10.2, -9.55, -8.9)):
    A(rack(i + 3), 12.2, y, -90)
A(cabinet(1.0, 2.0, 0.5, "#4f5b60", 2), 6.3, -7.5, 0 + 0); A(cabinet(0.8), 13.45, -8.0, 90)
work(6.4, -9.2, 90, scr="screen_graph")
m.add([tray((5.4, -11.2, 2.75), (13.6, -11.2, 2.75), 0.5, 8), tray((12.3, -11.2, 2.75), (12.3, -7.6, 2.75), 0.4, 6)], lit="vx")
m.decal("site_b", (9.4, -9.6, 0), 2.3)
m.decal("t_server", (9.45, -12.5, 2.45), (1.1, 0.2), n=(0, -1, 0)); m.decal("volt", (5.1, -11.6, 1.7), (0.32, 0.29), n=(1, 0, 0))
# stores and briefing
for x, y, r in ((-10.6, -18.4, 90), (-10.6, -16.5, 90), (-7.6, -19.55, 0), (-5.6, -19.55, 0)):
    A(shelf(1.8, seed=int(abs(x * 7 + y))), x, y, r if r == 90 else 180) if r == 90 else A(shelf(1.8, seed=int(abs(x * 5))), x, y, 0)
for x, y, c, r in ((-8.0, -17.0, OLIVE, 10), (-6.9, -16.8, NAVY, 85), (-3.2, -19.0, OLIVE, 0), (-3.3, -15.4, NAVY, 92)):
    A(case(1.1, 0.6, 0.5, c), x, y, r)
A(case(1.1, 0.6, 0.5, SAND), -8.0, -17.0, 20, 0.5); A(crate(0.9, 0.9, 0.8), -4.4, -19.2, 6)
m.decal("t_store", (-6.45, -14.7, 2.45), (0.8, 0.22), n=(0, 1, 0))
A(table(3.4, 1.3), 4.4, -17.4, 0)
for k in range(4):
    for s in (-1, 1):
        A(chair(), 3.1 + k * 0.86 + rng.normal() * 0.05, -17.4 + s * 1.0, (180 if s < 0 else 0) + rng.normal() * 16)
m.decal("papers", (4.3, -17.4, 0.765), 1.0, 20); m.decal("map", (5.2, -17.3, 0.766), (0.9, 0.63), 8)
m.add([box((2.9, 0.06, 1.7), "smooth", (4.4, -19.8, 1.85), c="#15181a", bevel=0.01)], lit="vx")
m.decal("screen_map", (4.4, -19.76, 1.85), (2.75, 1.56), n=(0, 1, 0), glow=2.0)
m.decal("board", (10.9, -17.2, 1.75), (1.8, 1.2), n=(-1, 0, 0)); m.decal("notes", (-2.4, -16.0, 1.75), (1.3, 0.97), n=(1, 0, 0))
A(cabinet(0.9, 1.3, 0.45, "#6b7375"), 9.9, -19.5, 0 + 180 - 180); A(lockers(4, seed=8), 8.0, -19.55, 0)
m.decal("t_brief", (8.95, -14.5, 2.45), (1.1, 0.2), n=(0, 1, 0))
# corridors
m.add([piping([(-13.6, -12.75, 3.05), (13.6, -12.75, 3.05)], 0.055, "#8a2f20"), piping([(-13.6, -12.95, 3.1), (13.6, -12.95, 3.1)], 0.04, "#6b7678"), tray((-13.6, -14.2, 2.95), (13.6, -14.2, 2.95), 0.35, 6, 2)], lit="vx")
for x, r in ((-3.2, 0), (-12.2, 180)):
    pass
A(cabinet(0.7, 1.5, 0.3), -3.9, -12.66, 180 - 180); A(extinguisher(), 3.2, -12.5, 0, 0.9); m.decal("extinguisher", (3.2, -12.49, 1.75), 0.26, n=(0, -1, 0))
m.decal("t_auth", (6.3, -12.49, 1.8), (1.1, 0.33), n=(0, -1, 0)); m.decal("poster2", (-7.0, -12.49, 1.75), (0.7, 1.0), n=(0, -1, 0)); m.decal("crack1", (4.0, -14.51, 1.6), 1.8, n=(0, 1, 0), alpha=0.7)
for x, c, p in ((-11.5, "fluor", 34), (-5.0, "fluor", 34), (0.0, "fluor", 34), (5.5, "fluor", 20), (11.5, "fluor", 34)):
    m.batten(x, -13.5, CE, 0, p, c, flicker=1.0 if x == 5.5 else 0.0)
for x, y, c, p in ((-11.5, -9.7, "warm", 34), (-7.5, -9.7, "warm", 34), (-2.0, -9.6, "led", 34), (2.0, -9.6, "led", 34), (7.0, -9.6, "blue", 40), (11.0, -9.6, "blue", 40), (-8.5, -17.3, "fluor", 30), (-4.6, -17.3, "fluor", 22), (2.5, -17.3, "warm", 30), (7.5, -17.3, "warm", 30)):
    m.batten(x, y, CE, 0, p * 1.6, c)
# --- upper floor
for x in (-6.9, -4.6, 4.6, 6.9):
    work(x, -8.2, 180 - 180 + 0, F2, ("screen_radar", "screen_term", "screen_map", "screen_graph")[int(x) % 4], True)
for x in (-2.3, 2.3):
    work(x, -10.6, 180, F2, "screen_map", True)
m.add([box((0.08, 3.0, 1.7), "smooth", (-8.87, -10.9, F2 + 1.75), c="#15181a", bevel=0.01)], lit="vx") if False else None
m.decal("map", (3.0, -12.31, F2 + 1.75), (2.2, 1.54), n=(0, 1, 0)); m.decal("board", (-2.6, -12.31, F2 + 1.75), (1.9, 1.27), n=(0, 1, 0))
A(rack(21), 8.6, -11.9, 180, F2); A(rack(22), 7.95, -11.9, 180, F2); A(cabinet(0.9, 1.3, 0.45), -8.4, -12.05, 180, F2); A(cabinet(1.0, 1.2, 0.45), 0.0, -12.05, 180, F2)
for s in (-1, 1):
    work(s * 12.6, -11.0, 0, F2, "screen_cctv")
    A(lockers(2, seed=int(s) + 9), s * 10.0, -7.5, 0, F2); A(shelf(1.4, seed=int(s) + 14), s * 9.45, -11.4, 90 if s < 0 else -90, F2) if False else None
for x, y, r in ((-9.6, -19.3, 0), (-9.6, -16.6, 0), (-1.2, -19.3, 0), (-5.4, -19.3, 0)):
    A(bunk(OLIVE if x < -5.5 else "#57504a"), x, y, r, F2)
A(lockers(5, seed=2), -3.9, -14.95, 0, F2); A(table(1.4, 0.8), -5.0, -17.0, 0, F2); m.decal("poster3", (-0.1, -16.0, F2 + 1.7), (0.7, 1.0), n=(-1, 0, 0)); m.decal("poster1", (-10.9, -18.0, F2 + 1.9), (0.7, 1.0), n=(1, 0, 0))
A(table(3.0, 1.2), 5.4, -17.4, 0, F2)
for k in range(3):
    for s in (-1, 1):
        A(chair("#3a2f28"), 4.5 + k * 0.95, -17.4 + s * 0.95, (180 if s < 0 else 0) + rng.normal() * 18, F2)
A(shelf(1.8, seed=31), 9.5, -19.5, 0, F2); A(cabinet(1.0, 1.2, 0.45), 1.2, -19.5, 0, F2); m.decal("notes", (5.4, -19.74, F2 + 1.8), (2.0, 1.5), n=(0, 1, 0))
for x, y, c, p in ((-6.0, -10.0, "led", 30), (0, -10.0, "led", 24), (6.0, -10.0, "led", 30), (-11.5, -9.7, "warm", 26), (11.5, -9.7, "warm", 26), (-9.5, -13.5, "fluor", 30), (-1.5, -13.5, "fluor", 24), (7.0, -13.5, "fluor", 30), (-7.5, -17.3, "warm", 24), (-2.5, -17.3, "warm", 18), (3.0, -17.3, "warm", 26), (8.0, -17.3, "warm", 26)):
    m.batten(x, y, 7.2, 0, p * 2.0, c)
for s in (-1, 1):  # over the hangar doors, and the foot of each staircase
    m.beam_lamp(s * 16.5, 16.5, 7.35, 90 * s, (0.55 * s, 0, -1), 950, "warm", 125, cone=5.0)
    m.bulk(s * 13.8, -15.9, 2.35, 90 * -s, 40, "warm")
for x, y, z, n, s in ((-13.0, -12.49, F2 + 2.0, (0, -1, 0), 1.2), (8.5, -14.51, F2 + 1.5, (0, 1, 0), 1.6)):
    m.decal("leak3", (x, y, z), s, n=n, alpha=0.8)
for x, z in ((-12.4, 7.4), (-4.7, 7.5), (1.0, 7.4), (9.2, 7.6), (13.2, 7.2)):
    m.decal("leak1", (x, -6.84, z - 0.9), (1.1, 2.3), n=(0, 1, 0), alpha=0.8)
for y in (-9, -16, -18):
    for s in (-1, 1):
        m.decal("leak2", (s * 14.16, y, 6.5), (1.0, 2.6), n=(s, 0, 0), alpha=0.8)

# ================================================================ west apron (team 1)
m.put(truck(), (-23.2, -2.4), 6)
m.decal("plate", (-26.85, -2.78, 1.35), (0.01, 0.01), n=(-1, 0, 0))
cont(-20.6, 6.6, 0, 90, SLATE, "c_north", "c_code1")
cont(-20.9, 6.4, 2.6, 92, ORANGE, "c_hesper", "c_code2")
cont(-29.5, 20.6, 0, 8, NAVY, "c_orrin", "c_code3")
cont(-29.3, 23.4, 0, 0, RUST, "c_north", "c_code1")
m.decal("helipad", (-24.5, 15.8, 0), 7.0, 0, alpha=0.8)
for a, b, r in ((-19.0, 12.2, 0), (-31.2, 11.2, 50), (-27.8, 2.9, 90), (-27.9, -5.8, 80), (-18.6, -9.6, 0), (-31.0, -2.0, 90)):
    m.put(jersey(), (a, b), r)
m.put(sandbags(2.6, 5, seed=1), (-22.2, 2.4), 90); m.put(sandbags(2.2, 5, seed=2), (-18.4, 15.4), 75)
m.put(light_tower(), (-33.0, 13.6), 62)
m.lamp((-32.4, 13.3, 4.5), "led", 1500, "spot", aim=(0.75, -0.25, -0.62), angle=110, glow=2.0, cone=5)
m.put(generator("#5d5f45"), (-19.0, -16.8), 90); m.put(dumpster(), (-25.0, -19.6), 180); m.put(dumpster("#5a4630"), (-27.5, -19.6), 176)
for x, y, c in ((-15.2, -18.6, NAVY), (-15.3, -19.3, RUST), (-15.9, -19.1, GREEN)):
    m.put(barrel(c), (x, y), 30)
m.put(tarp(2.6, 1.7, 1.3, OLIVE, 5), (-29.0, -13.2), 20); m.put(crate(1.2, 1.2, 1.1, seed=3), (-22.4, -14.2), 14); m.put(crate(1.0, 1.0, 0.9, seed=3), (-21.2, -14.5), 40); m.put(case(1.0, 0.55, 0.45), (-22.4, -14.2, 1.1), 0)
m.put(reel(), (-33.6, -8.5), 80); m.put(reel(NAVY), (-33.8, -10.2), 95); m.put(tyres(5, 4), (-34.6, -14.4)); m.put(tyres(3, 5), (-33.7, -15.0))
m.put(cabinet(1.0, 1.7, 0.5, "#5c6a55", 2), (-14.45, -10.4), -90); m.put(ac_unit(), (-14.5, -17.4, 0.9), -90)
m.put(cone(), (-27.0, 5.2)); m.put(cone(), (-21.0, 0.3))
m.put(bollard(), (-16.9, 11.0)); m.put(bollard(), (-16.9, 22.3)); m.put(bollard(), (16.9, 11.0)); m.put(bollard(), (16.9, 22.3))
m.post(-34.6, 9.6, 60); m.post(-26.5, -20.2, 180); m.post(-17.0, -8.2, -115, 700); m.post(-27.5, 25.2, 0, 800)
m.bulk(-14.2, -12.3, 2.85, -90, 70, "sodium"); m.bulk(-16.2, 7.4 + 1.2, 3.2, -90, 50, "sodium") if False else None
m.decal("arrow", (-31.5, -1.6, 0), (0.9, 1.7), -90); m.decal("t_keep", (-16.17, 9.6, 1.9), (1.5, 0.45), n=(-1, 0, 0))
for n, x, y, s, r in (("tyre", -28.5, -8.0, (0.6, 5), 60), ("tyre", -27.2, -8.9, (0.6, 5), 60), ("oil1", -24.0, -4.6, 2.5, 0), ("crack1", -30.5, 6.6, 3.5, 0), ("crack2", -20.5, -11.5, 3.6, 30), ("crack1", -19.0, 20.8, 3.4, 80), ("moss", -35.2, 20, 1.8, 90), ("moss", -33, -20.3, 2.2, 0), ("oil2", -18.6, 9.3, 1.8, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.8)
for y in np.arange(-17, 25, 4.0):
    m.decal("leak1", (-35.86, y, 2.1), (1.1, 2.2), n=(1, 0, 0), alpha=0.75)
for k in range(6):
    m.decal("line", (-32.5 + k * 2.6, -11.0, 0), (4.4, 0.13), 90, alpha=0.7)

# ================================================================ quay (team 2)
m.add([box((0.9, 47, 0.28), "concrete", (33.0, 2.5, 0.05), bevel=0.04, tint=0.85), box((0.5, 47, 2.4), "concrete", (33.25, 2.5, -1.3), bevel=0, tint=0.6)], lit="vx")
m.solid((0.9, 47, 0.28), (33.0, 2.5, 0.05)); m.solid((0.3, 48, 14), (33.35, 2.5, 7), surf="void", show=False)
for y in (-16, -8, 0, 8, 16, 23):
    m.put(mooring(), (32.3, y))
    m.add(cyl(0.45, 1.7, "rubber", (33.75, y + 2.5, -0.35), seg=14), lit="vx")
cont(20.4, 6.8, 0, 90, TEAL, "c_orrin", "c_code3"); cont(20.43, 6.77, 2.6, 89.5, RUST, "c_hesper", "c_code2")
cont(27.0, 21.5, 0, -6, GREEN, "c_north", "c_code1"); cont(27.2, 24.2, 0, 0, SAND, "c_hesper", "c_code2")
cont(25.0, -4.3, 0, 12, NAVY, "c_orrin", "c_code3")
for a, b, r in ((19.2, 12.4, 0), (29.5, 10.9, -40), (27.6, 2.9, 90), (18.9, -9.4, 0), (30.2, -2.4, 88)):
    m.put(jersey(), (a, b), r)
m.put(sandbags(2.6, 5, seed=3), (22.3, 2.2), 90); m.put(sandbags(2.2, 5, seed=4), (18.6, 15.6), 102)
m.put(forklift("#a5552a"), (22.0, -13.2), 30); m.put(tarp(2.8, 1.8, 1.35, NAVY, 6), (28.4, -13.8), -15); m.put(crate(1.2, 1.2, 1.1, seed=4), (24.3, 15.2), 10); m.put(crate(1.0, 1.0, 1.0, seed=4), (25.5, 14.9), -14); m.put(crate(1.0, 1.0, 0.9, seed=5), (24.5, 15.2, 1.1), 24)
m.put(crate(1.3, 1.1, 1.1, seed=6), (18.4, -17.4), 4); m.put(crate(1.1, 1.1, 1.0, seed=6), (18.3, -18.9), 12); m.put(reel(RUST), (30.8, -18.6), 10); m.put(reel(), (29.3, -18.9), -6); m.put(spool_rope(), (31.6, -7.0)); m.put(spool_rope("#4f5b60"), (31.7, 9.2))
for x, y, c in ((15.2, -18.4, RUST), (15.3, -19.1, NAVY), (31.4, 14.3, GREEN), (31.1, 14.9, GREEN), (31.7, 15.0, RUST)):
    m.put(barrel(c), (x, y), 70)
for i in range(7):
    m.put(pallet(), (20.5 + rng.normal() * 0.04, -19.9 + rng.normal() * 0.03, i * 0.145), rng.normal() * 3)
m.put(ac_unit(), (14.5, -17.2, 0.9), 90); m.put(cabinet(1.0, 1.7, 0.5, "#5c6a55", 2), (14.45, -10.4), 90)
m.post(31.9, 5.2, -90, 850); m.post(31.9, 19.5, -90, 850); m.post(31.9, -11.5, -90, 850); m.post(17.0, -8.2, 115, 700); m.bulk(14.2, -12.3, 2.85, 90, 70, "sodium")
m.decal("t_pier", (30.4, 2.6, 0), (3.2, 1.33), 90, alpha=0.8); m.decal("t_hangar", (16.17, 23.6, 5.0), (2.4, 0.55), n=(1, 0, 0))
for n, x, y, s, r in (("tyre", 27.5, 7.2, (0.6, 5), 30), ("tyre", 28.8, 7.8, (0.6, 5), 30), ("oil1", 22.2, -12, 2.4, 0), ("crack1", 29, -8, 3.4, 0), ("crack2", 19.2, -3.2, 3.2, 110), ("crack1", 20.0, 20.4, 3.0, 0), ("oil2", 24.5, 9.2, 2.0, 0), ("moss", 32.0, -3.4, 1.4, 90)):
    m.decal(n, (x, y, 0), s, r, alpha=0.8)
for y in np.arange(-19, 25, 3.2):
    m.decal("stripes", (32.3, y, 0.0), (1.6, 0.2), 90, alpha=0.7)
    m.decal("line_y", (31.4, y + 1.5, 0), (2.6, 0.12), 90, alpha=0.7)

# ---- the ship alongside
SH = "#3d2826"
def hull():
    ys = np.array([-46, -42, -34, -20, 0, 20, 34, 42, 47.0])
    w = np.array([2.2, 4.4, 6.2, 6.6, 6.6, 6.6, 5.4, 3.0, 0.3])
    top = np.array([7.6, 7.4, 7.0, 6.8, 6.8, 6.9, 7.6, 8.6, 9.6])
    rings = [[(42.0 - ww, y, tp), (42.0 - ww, y, tp - 1.0), (42.0 - ww * 1.0, y, 1.2), (42.0 - ww * 0.97, y, -0.6), (42.0 - ww * 0.9, y, -2.5)] for y, ww, tp in zip(ys, w, top)]
    up = [r[:3] for r in rings]
    lo = [r[2:] for r in rings]
    return [loft(up, "paint", c="#39464e", closed=False), loft(lo, "rust", c=SH, closed=False)]


m.add(hull(), lit="vx", zone="far")
deck = [box((12.6, 80, 0.2), "paint", (42.0, -2, 5.75), c="#4d3a34", bevel=0)]
deck += [rod((35.55, y, 6.8), (35.55, y, 7.8), 0.025, "paint", WHITE, 5) for y in np.arange(-32, 32, 1.6)] + [rod((35.55, -33, z), (35.55, 33, z), 0.02, "paint", WHITE, 5) for z in (7.3, 7.8)]
# accommodation block
for k in range(5):
    w = 10.5 - k * 0.5
    deck.append(box((w, 11.5 - k * 1.1, 2.6), "paint", (42.0, -13.0, 7.1 + k * 2.7), c="#b9bbb2", bevel=0.05))
    deck.append(box((w + 1.1, 12.3 - k * 1.1, 0.14), "paint", (42.0, -13.0, 8.47 + k * 2.7), c="#8f928a", bevel=0))
    for i in range(7 - k):
        lit_ = rng.random() < 0.62
        y = -13.0 + (i - (6 - k) / 2) * 1.5
        if k < 4:
            deck.append(box((0.06, 0.55, 0.62), f"smooth:glow={3.5 if lit_ else 0}", (42.0 - w / 2 - 0.02, y, 7.25 + k * 2.7), c="#ffd9a0" if lit_ else "#0c1114", bevel=0))
deck += [box((0.06, 6.2, 1.0), "smooth:glow=0.8", (42.0 - 4.3, -13.0, 18.3), c="#bfe6ff", bevel=0), box((15.4, 2.2, 1.1), "paint", (42, -13, 17.1), c="#b9bbb2", bevel=0.04), box((2.6, 3.0, 5.0), "paint", (43.5, -16.5, 21.5), c="#7a2f22", bevel=0.2, seg=2), cyl(0.5, 1.2, "paint", (43.5, -16.5, 24.4), seg=12, c=DARK)]
deck += [cyl(0.16, 9.5, "paint", (41, -12, 24.2), seg=8, c=WHITE), box((0.2, 3.4, 0.25), "paint", (41, -12, 26.0), c=WHITE, bevel=0), box((0.3, 2.2, 0.3), "smooth", (41, -12, 27.4), c=WHITE, bevel=0.03)] + [beam((41, -12, 24.0 + k), (41, -10.4 - 0.0 * k, 20.4), 0.06, 0.06, "paint", WHITE) for k in (0, 2)]
# deck cargo and cranes
for i, y in enumerate((3.0, 9.4, 15.8, 22.2)):
    for j in range(3):
        for k in range(1 + (i * 2 + j) % 3):
            deck.append(box((2.44, 6.06, 2.59), "panel", (38.2 + j * 2.6, y, 7.2 + k * 2.6), c=[RUST, NAVY, GREEN, SAND, SLATE, ORANGE][(i * 3 + j + k * 2) % 6], bevel=0.03))
for y in (-2.5, 27.5):
    deck += [cyl(0.55, 9, "paint", (41, y, 10.5), seg=14, c="#9a8a42"), box((1.9, 1.9, 1.8), "paint", (41, y, 15.5), c="#9a8a42", bevel=0.1), beam((41, y + 0.6, 15.6), (38.5, y + 13, 21.5), 0.5, 0.7, "paint", "#9a8a42"), rod((38.5, y + 13, 21.4), (38.5, y + 13, 12.5), 0.03, "steel")]
m.add(deck, lit="vx", zone="far")
for y in (-18.5, -13, -7.5):
    m.lamp((36.2, y, 8.3), "warm", 420, "point", glow=1.0)
for y in (4, 14, 24):
    m.add(box((0.3, 0.3, 0.12), "smooth:glow=18", (36.0, y, 9.8), c="#fff0d0", bevel=0), lit="vx", zone="far"); m.lamp((35.9, y, 9.6), "warm", 900, "spot", aim=(-0.55, 0, -1), angle=130, glow=1.6)
m.lamp((38.4, 12.0, 21.0), "red", 90, "point", glow=1.4, flicker=2.0); m.lamp((41, -12, 29.2), "red", 90, "point", glow=1.6, flicker=2.0)
# gangway
m.add([beam((33.0, -3.5, 0.2), (35.6, -6.5, 6.4), 0.9, 0.08, "treadplate"), rod((32.7, -3.3, 1.2), (35.3, -6.3, 7.4), 0.02, "paint", WHITE), rod((33.3, -3.8, 1.2), (35.9, -6.8, 7.4), 0.02, "paint", WHITE)], lit="vx", zone="far")

# ---- the horizon
def block(x, y, sx, sy, h, c="#4a555b", win=0.0, mat="panel"):
    g = [box((sx, sy, h), mat, (x, y, h / 2), c=c, bevel=0.0)]
    if win:
        for side in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            span = sx if side[1] else sy
            for k in range(int(span / 3.2)):
                for lv in range(int(h / 3.6)):
                    if rng.random() < win:
                        u = (k + 0.5) * 3.2 - span / 2
                        px, py = (x + u, y + side[1] * (sy / 2 + 0.03)) if side[1] else (x + side[0] * (sx / 2 + 0.03), y + u)
                        g.append(box((1.5 if side[1] else 0.05, 0.05 if side[1] else 1.5, 1.0), "smooth:glow=2.5", (px, py, 2.2 + lv * 3.6), c=["#ffd6a0", "#cfe6ff", "#ffc27a"][int(rng.integers(3))], bevel=0))
    return g


far = block(-62, 30, 26, 34, 11, win=0.25) + block(-64, -22, 30, 26, 9, "#56605e", 0.2) + block(-8, 62, 60, 26, 12, "#454f55", 0.15) + block(-4, -58, 64, 30, 10, "#515b60", 0.2) + block(50, 78, 40, 20, 14, "#3f4a52", 0.2)
for i in range(5):
    x, y = -48 + i * 11.5, 44 + (i % 2) * 4
    far += [cyl(4.6, 8.5, "paint", (x, y, 4.25), seg=24, c="#8b9088"), cyl(4.7, 0.25, "paint", (x, y, 8.5), seg=24, c="#6a6f6a")]
for x, y, h in ((62, 52, 46), (88, 40, 50), (70, -60, 46)):  # quay cranes across the basin
    far += [beam((x + dx, y + dy, 0), (x + dx * 0.8, y + dy, h * 0.6), 1.0, 1.0, "paint", "#5f3a2c") for dx in (-7, 7) for dy in (-5, 5)] + [beam((x - 26, y, h * 0.62), (x + 30, y, h * 0.62), 1.6, 1.6, "paint", "#5f3a2c"), beam((x, y, h * 0.6), (x, y, h), 1.0, 1.0, "paint", "#5f3a2c"), rod((x, y, h), (x - 24, y, h * 0.63), 0.12, "steel"), rod((x, y, h), (x + 28, y, h * 0.63), 0.12, "steel")]
    for dx in (-22, 0, 26):
        m.lamp((x + dx, y, h * 0.62 - 1.2), "sodium", 1, "point", glow=3.0)
    m.lamp((x, y, h + 0.5), "red", 1, "point", glow=3.0, flicker=2.0)
bm = bmesh.new()  # hills behind the harbour
for side in range(1):
    pass
bm.free()
ridge = []
for k in range(60):
    a = math.radians(100 + k * 2.9)
    h = 20 + 14 * math.sin(k * 0.31) + 9 * math.sin(k * 0.83 + 1) + 5 * math.sin(k * 1.9)
    ridge.append((math.cos(a) * 230, math.sin(a) * 230, max(5, h)))
far += [quad((ridge[k][0], ridge[k][1], -3), (ridge[k + 1][0], ridge[k + 1][1], -3), (*ridge[k + 1][:2], ridge[k + 1][2]), (*ridge[k][:2], ridge[k][2]), "rock", c="#1b2226") for k in range(59)]
far += [quad((ridge[k + 1][0], ridge[k + 1][1], -3), (ridge[k][0], ridge[k][1], -3), (*ridge[k][:2], ridge[k][2]), (*ridge[k + 1][:2], ridge[k + 1][2]), "rock", c="#1b2226") for k in range(59)]
m.add(far, lit="vx", zone="far")
for k in range(26):
    a = math.radians(108 + k * 6.1)
    m.lamp((math.cos(a) * 222, math.sin(a) * 222, 3 + rng.random() * 11), "sodium" if k % 3 else "led", 1, "point", glow=2.2)

# ================================================================ gameplay
for s, x in ((1, -32.2), (2, 30.2)):
    yaw = -90 if s == 1 else 90
    for y in (-6.5, -4.2, 1.2, 3.4) if s == 1 else (-8.6, -5.2, 0.6, 4.4):
        m.mark("spawns", [x, y, 0, yaw, s])
    for dx, y in ((1.8, -8.6), (1.4, 9.4), (4.4, 12.6), (2.8, -16.0)):
        m.mark("spawns", [x + (dx if s == 1 else -dx), y, 0, yaw, s])
for x, y, z, yaw in ((-14, 18.5, 0, -90), (14, 17.6, 0, 90), (-4.8, 10.2, 0, 180), (7.0, 9.9, 0, 180), (13.2, 23.9, 3.6, 90), (-13.5, 23.9, 3.6, -90), (-12.5, 2.9, 0, -90), (11.8, -0.2, 0, 90), (0.2, 7.3, 0, 180), (-10, -5.4, 0, 0), (9.5, -4.6, 0, 0),
                     (-12.6, -10.4, 0, -90), (3.9, -8.3, 0, 90), (13.0, -7.9, 0, 90), (-9.0, -15.6, 0, 180), (7.0, -15.6, 0, 180), (-7.6, -11.2, F2, -90), (7.0, -11.0, F2, 90), (-6.2, -16.6, F2, 180), (8.5, -16.0, F2, 180), (-22.5, 21.6, 0, -135), (22.5, 21.2, 0, 135), (-20, -18.8, 0, -45), (23.5, -17.2, 0, 45), (-25.0, 8.6, 0, -90), (25.2, 11.6, 0, 90)):
    m.mark("spawns", [x, y, z, yaw, 0])
m.mark("flags", [-20.0, 0.3, 0], [0.4, 1.0, 0], [20.0, 0.3, 0])
m.mark("bombs", [8.2, 16.6, 0], [9.4, -9.6, 0])
m.mark("posts", [-6.4, -6.1, F2], [6.6, -6.1, F2], [-2.0, 24.0, 3.6], [6.0, 24.0, 3.6], [0.0, -9.0, F2], [-13.0, 15.6, 0], [13.0, 15.6, 0])
m.opt["reflect"] = [dict(pos=(0, 16.5, 4.2), size=(32, 17, 9.2), inside=True), dict(pos=(0, 0.5, 5.0), size=(33, 15, 14), inside=False), dict(pos=(-25, 2.5, 5), size=(22, 48, 16), inside=False), dict(pos=(24.5, 2.5, 5), size=(17, 48, 16), inside=False),
                    dict(pos=(-9.4, -9.7, 1.8), size=(9, 5.4, 3.5), inside=True), dict(pos=(0, -9.7, 1.8), size=(10, 5.4, 3.5), inside=True), dict(pos=(9.5, -9.7, 1.8), size=(9, 5.4, 3.5), inside=True), dict(pos=(0, -13.5, 1.8), size=(28, 2.3, 3.5), inside=True), dict(pos=(0, -17.3, 1.8), size=(22, 5.4, 3.5), inside=True), dict(pos=(0, -11, 5.5), size=(28, 8, 3.6), inside=True), dict(pos=(0, -17.3, 5.5), size=(22, 5.4, 3.6), inside=True)]
m.opt["env"]["water"] = [33.2, 420, -320, 320, -1.7]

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
        v = [float(k) for a in sys.argv[i + 2:i + 4] for k in a.split(",")]
        preview.shoot(sys.argv[i + 1], v[:3], v[3:], lens=float(sys.argv[i + 4]) if len(sys.argv) > i + 4 else 24, spp=12, sky=1.2)
    else:
        m.finish()
