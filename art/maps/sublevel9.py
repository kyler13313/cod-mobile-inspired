"""SUBLEVEL 9: a sealed Halcyon research floor 300 m below ground, for the Zombies mode. Six rooms form two loops around a reactor hall:

    CRYO   | REACTOR HALL | POWER        start -> ward -> cryo -> hall      (west loop)
    WARD   | ARRIVAL      | LABORATORY   start -> lab -> power -> hall      (east loop), plus a costly blast door straight from start to hall

The control room lies above the arrival lobby and looks into the hall; a gallery with two staircases leads to it.
Run: /opt/bpy/bin/python art/maps/sublevel9.py [--draft | --look out.png cam aim lens]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import props as P
from decals import RECT
from mapkit import *
from props import *
from props_lab import *

m = Map("sublevel9", "Sublevel 9", sky=None, sky_power=0.0, bounds=(-33, 33, -21, 22.5), floors=[0.0, 4.3], wet=0.0, gain=1.3, pages=2, levels=5, moon=None,
        env=dict(fog=(0.030, 0.045, 0.055), fog_density=0.020, glow=0.85, exposure=1.95, contrast=1.08, saturation=1.05, haze=1.25, ambience="facility"),
        areas=[(-33, 33, -21, 22.5, (26, 33, 37)), (-13, 13, -20, -3, (54, 62, 66)), (-32, -13.4, -20, 3.3, (47, 60, 54)), (-32, -13.4, 3.7, 21.5, (42, 58, 72)), (13.4, 32, -20, 4.3, (52, 63, 64)), (13.4, 32, 4.7, 21.5, (64, 58, 46)), (-13, 13, -2.5, 21.5, (40, 52, 66))])
rng = np.random.default_rng(9)
A = lambda f, x, y, r=0, z=0.0, **k: m.put(f, (x, y, z), r, **k)
CE = dict(start=3.9, ward=3.5, cryo=4.6, lab=3.5, power=6.0, hall=9.0)
F2, C2 = 4.3, 7.6  # control room floor and ceiling
CEILING = 0.3


def sign(name, pos, h, n, glow=0.0, rot=0.0, alpha=1.0):
    u0, v0, u1, v1 = RECT[name]
    m.decal(name, pos, (h * (u1 - u0) / (v1 - v0), h), rot, n=n, glow=glow, alpha=alpha)


def face(a, b, z0, left, bands, holes=(), t=0.4):
    """Dresses one side of a wall: bands from the floor up, each (top, material, colour)."""
    z = z0
    for top, mat, c in bands:
        m.add(wall(a, b, z, top, t, (mat, None, None) if left else (None, mat, None), holes, tint=P.T(mat, c)))
        z = top


def core(a, b, z0, z1, holes=(), t=0.4, edge="concrete"):
    """The body of a wall: collision, occlusion and the reveals of its openings."""
    m.wall(a, b, z0, z1, t, (None, None, edge), holes, tint=0.8)


START = [(0.14, "smooth", "#1c2224"), (1.18, "panel", "#41565a"), (1.28, "paint", "#b0682f"), (3.9, "plaster", "#a3a59c")]
WARD = [(0.14, "smooth", "#1f2a26"), (1.9, "floor_tile", "#7d958a"), (1.98, "paint", "#3f5a50"), (3.5, "plaster", "#98a092")]
CRYO = [(0.14, "smooth", "#161d22"), (2.6, "panel", "#7c939e"), (2.7, "paint", "#2d5f86"), (4.6, "concrete", "#74808a")]
LAB = [(0.14, "smooth", "#20282a"), (1.05, "panel", "#5c7274"), (1.13, "paint", "#3c8f8a"), (3.5, "panel", "#b4bab6")]
POWER = [(0.9, "concrete", "#5e5d55"), (1.02, "paint", "#b8862d"), (6.0, "concrete", "#85837a")]
HALL = [(1.3, "concrete", "#4f585c"), (1.42, "paint", "#b8862d"), (F2, "concrete", "#7b8488"), (9.0, "panel", "#59666c")]
CTRL = [(F2 + 0.14, "smooth", "#14191b"), (F2 + 1.0, "panel", "#37464b"), (C2, "plaster", "#6c7674")]

# ================================================================ shell
DW, DH = 1.2, 2.6  # half width and height of a shutter opening
hole = lambda c, z=0.0, w=DW, h=DH: (c - w, c + w, z, z + h)
# between arrival and hall, with the control room's windows and doors above
mid = [hole(13.2)] + [hole(13.2 + s * 6.5, F2, 0.85, 2.45) for s in (-1, 1)] + [(8.4, 18.0, F2 + 0.95, F2 + 2.7)]
core((-13.2, -2.75), (13.2, -2.75), 0, 9.0, mid)
face((-13.2, -2.75), (13.2, -2.75), 0, True, HALL, mid)
face((-13.2, -2.75), (13.2, -2.75), 0, False, START, mid)
m.add(wall((-9.1, -2.75), (9.1, -2.75), F2, C2, 0.4, (None, "plaster", None), [(a - 4.1, b - 4.1, c, d) for a, b, c, d in mid[1:]], tint=P.T("plaster", "#6c7674")))
# long walls west and east of the middle block
for s in (-1, 1):
    x, L = s * 13.2, s < 0
    doors = [hole(8.2), hole(33.2)]  # measured from y = -20.2: y -12 and y 13
    core((x, -20.2), (x, 21.7), 0, 9.0, doors)
    a, b, c = (x, -20.2), (x, -2.75), (x, 21.7)
    face(a, b, 0, not L, START, [doors[0]])
    face(b, c, 0, not L, HALL, [hole(15.75)])
    y1 = 3.5 if L else 4.5
    face(a, (x, y1), 0, L, WARD if L else LAB, [doors[0]])
    face((x, y1), c, 0, L, CRYO if L else POWER, [hole(13 - y1)])
core((-32.2, 3.5), (-13.2, 3.5), 0, 4.6, [hole(10.2)])
face((-32.2, 3.5), (-13.2, 3.5), 0, True, CRYO, [hole(10.2)])
face((-32.2, 3.5), (-13.2, 3.5), 0, False, WARD, [hole(10.2)])
core((13.2, 4.5), (32.2, 4.5), 0, 6.0, [hole(9.8)])
face((13.2, 4.5), (32.2, 4.5), 0, True, POWER, [hole(9.8)])
face((13.2, 4.5), (32.2, 4.5), 0, False, LAB, [hole(9.8)])
# outer walls
for a, b, left, bands in (((-32.2, -20.2), (-13.2, -20.2), True, WARD), ((-13.2, -20.2), (13.2, -20.2), True, START), ((13.2, -20.2), (32.2, -20.2), True, LAB), ((-32.2, 21.7), (-13.2, 21.7), False, CRYO), ((-13.2, 21.7), (13.2, 21.7), False, HALL), ((13.2, 21.7), (32.2, 21.7), False, POWER),
                          ((-32.2, -20.2), (-32.2, 3.5), False, WARD), ((-32.2, 3.5), (-32.2, 21.7), False, CRYO), ((32.2, -20.2), (32.2, 4.5), True, LAB), ((32.2, 4.5), (32.2, 21.7), True, POWER)):
    core(a, b, 0, bands[-1][0])
    face(a, b, 0, left, bands)
# floors and ceilings
for x0, x1, y0, y1, mat, c, ceil, cm, cc in ((-13.2, 13.2, -20.2, -2.75, "floor_tile", "#6c6f6a", CE["start"], "ceiling_tile", "#8b8f8a"), (-32.2, -13.2, -20.2, 3.5, "floor_tile", "#7e877d", CE["ward"], "ceiling_tile", "#878d84"), (-32.2, -13.2, 3.5, 21.7, "concrete_floor", "#5d6a72", CE["cryo"], "concrete", "#4d565c"),
                                                     (13.2, 32.2, -20.2, 4.5, "smooth", "#6f7877", CE["lab"], "ceiling_tile", "#969b97"), (13.2, 32.2, 4.5, 21.7, "concrete_floor", "#6b675c", CE["power"], "concrete", "#55554f"), (-13.2, 13.2, -2.75, 21.7, "concrete_floor", "#59636a", CE["hall"], "concrete", "#434c51")):
    m.floor(x0, x1, y0, y1, 0, mat, tint=P.T(mat, c))
    m.floor(x0, x1, y0, y1, ceil + CEILING, None, t=CEILING, under=cm, under_tint=P.T(cm, cc))
    m.solid((x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, ceil + 0.15), occ=True, show=False)
# shutter portals: armoured frame, hazard threshold, warning lamps, signs
for x, y, r, here, there in ((-13.2, -12, 90, "t_ward", "t_lift"), (13.2, -12, 90, "t_lift", "t_lab"), (-22, 3.5, 0, "t_cryo", "t_ward"), (23, 4.5, 0, "t_power", "t_lab"), (-13.2, 13, 90, "t_cryo", "t_reactor"), (13.2, 13, 90, "t_reactor", "t_power"), (0, -2.75, 0, "t_reactor", "t_lift")):
    A(frame(), x, y, r)
    u = np.array([0.0, -1.0]) if r == 0 else np.array([1.0, 0.0])  # towards -y, or towards +x
    for k, name in ((1, here), (-1, there)):
        n = (*(u * k), 0)
        p = np.array([x, y]) + u * k * 0.215
        sign(name, (*p, 2.98), 0.34, n, glow=0.35)
        for o in (-1.62, 1.62):
            q = p + np.array([-u[1], u[0]]) * o
            m.decal("stripes", (*q, 1.3), (2.2, 0.2), 90, n=n, alpha=0.9)
        q = np.array([x, y]) + u * k * 0.62
        m.decal("stripes", (*q, 0.0), (2.6, 0.24), 0 if r == 0 else 90, alpha=0.75)

# ================================================================ arrival
for s in (-1, 1):
    A(lift(), s * 4.3, -19.97, 180)
    m.bulk(s * 4.3, -19.98, 3.35, 180, 46, "warm")
sign("t_nine", (0, -19.98, 2.35), 0.95, (0, 1, 0), glow=0.5)
m.decal("halcyon", (0, -19.98, 1.35), 0.85, n=(0, 1, 0), alpha=0.9)
m.decal("halcyon", (0, -16.4, 0), 3.4, alpha=0.35)
A(counter(3.6, 1.7), 0, -13.3, 180)
for x, sc in ((-0.9, "screen_cctv"), (0.9, "screen_alert")):
    A(monitor(), x, -12.72, 180, 1.11, solid=False)
    m.decal(sc, (x, -12.72 + 0.0215, 1.41), (0.50, 0.30), n=(0, 1, 0), glow=1.9)
A(chair(), 0.5, -14.0, 200); A(chair(), -1.0, -14.1, 120)
for x in (-6.4, 6.4):
    for y in (-8.4, -15.4):
        m.add([box((0.58, 0.58, 3.9), "concrete", (x, y, 1.95), bevel=0.03, drop="-z", c="#7b817f"), box((0.64, 0.64, 1.15), "panel", (x, y, 0.58), bevel=0.02, drop="-z", c="#41565a"), box((0.645, 0.645, 0.09), "paint", (x, y, 1.20), bevel=0.01, c="#b0682f")], lit="vx")
        m.solid((0.64, 0.64, 3.9), (x, y, 1.95), occ=True)
# decontamination passage in front of the blast door
for s in (-1, 1):
    m.wall((s * 1.95, -8.4), (s * 1.95, -5.0), 0, 0.95, 0.12, ("panel", "panel", "smooth"), tint=P.T("panel", "#5c7274"))
    m.pane((s * 1.95, -8.4), (s * 1.95, -5.0), 0.95, 2.6, tint=(0.45, 0.62, 0.6), dirt=0.55, solid=True)
    m.add([box((0.1, 0.1, 2.7), "paint", (s * 1.95, y, 1.35), c="#39474b", bevel=0.008, drop="-z") for y in (-8.4, -6.7, -5.0)] + [box((0.1, 3.5, 0.1), "paint", (s * 1.95, -6.7, 2.65), c="#39474b", bevel=0.008)], lit="vx")
for y in (-8.2, -5.2):
    A(decon(3.76, 2.7), 0, y)
sign("t_quar", (0, -8.37, 2.9), 0.32, (0, -1, 0), glow=0.5)
m.decal("drain", (0, -6.7, 0), 0.7)
m.lamp((0, -6.7, 2.5), "teal", 24, "area", shape=(2.6, 0.3), glow=0)
# security booth, north-east corner
bw = [(0.5, 3.9, 1.05, 2.45)]
m.wall((8.4, -9.4), (8.4, -2.95), 0, 3.9, 0.16, ("panel", "panel", "smooth"), [(0.5, 3.9, 1.05, 2.45), (4.4, 6.0, 0, 2.4)], tint=P.T("panel", "#65777a"))
m.wall((8.4, -9.4), (13.0, -9.4), 0, 3.9, 0.16, ("panel", "panel", "smooth"), [(0.7, 3.9, 1.05, 2.45)], tint=P.T("panel", "#65777a"))
m.add(box((0.2, 0.2, 3.9), "paint", (8.4, -9.4, 1.95), c="#39474b", bevel=0.012, drop="-z"), lit="vx")
m.window(8.4, -7.2, 1.05, 90, 3.4, 1.4, 0.16, 3, 1, dirt=0.5)
m.window(10.7, -9.4, 1.05, 0, 3.2, 1.4, 0.16, 3, 1, dirt=0.5)
m.door(8.4, -4.2, 0, 90, 1.6, 2.4, 0.16, None)
sign("t_auth", (8.3, -5.5, 2.75), 0.3, (-1, 0, 0))
A(desk(1.7, 0.7), 10.6, -8.75, 180)
for x, sc in ((10.2, "screen_cctv"), (10.95, "screen_map")):
    A(monitor(), x, -8.85, 180, 0.755)
    m.decal(sc, (x, -8.85 + 0.0215, 1.055), (0.50, 0.30), n=(0, 1, 0), glow=1.9)
A(keyboard(), 10.5, -8.6, 180, 0.755); A(chair(), 10.4, -7.8, 15); A(lockers(3, "#4b5c60", 2), 10.0, -3.2, 0); A(cabinet(0.9, 1.9, 0.45, "#55666a", 2), 11.6, -3.18, 0)
# cloakroom along the west wall, waiting area in the south-east
for y, sd in ((-4.3, 5), (-6.3, 3)):
    A(lockers(4, "#54686b", sd), -12.72, y, 90)
A(seats(3), -9.4, -4.0, 0); A(seats(4), 11.9, -16.4, -90); A(seats(4), 9.2, -19.55, 180)
A(vending(), 12.5, -19.0, -90); A(vending("#31503f"), 12.5, -14.5, -90)
A(extinguisher(), -12.95, -9.3, 90, 0.9); m.decal("extinguisher", (-12.98, -9.3, 1.75), 0.26, n=(1, 0, 0))
m.decal("poster2", (-12.98, -14.6, 1.95), (0.75, 1.07), n=(1, 0, 0)); m.decal("poster4", (12.98, -9.95, 1.95), (0.75, 1.07), n=(-1, 0, 0)); m.decal("map", (-7.6, -19.98, 1.9), (1.5, 1.05), n=(0, 1, 0))
for x, y, r, sd in ((-8.3, -10.4, 20, 1), (-9.7, -10.9, 12, 2), (-8.9, -12.3, 100, 3)):
    A(bodybag(sd), x, y, r)
for x, y, r, c in ((3.4, -17.9, 20, NAVY), (4.5, -17.4, -40, "#5a3a2a"), (-2.9, -9.9, 70, OLIVE)):
    A(case(0.75, 0.45, 0.35, c), x, y, r)
A(crate(1.0, 1.0, 0.9), -11.9, -19.0, 6); A(case(1.0, 0.55, 0.45), -11.9, -19.0, 20, 0.9)
A(jersey(), 3.7, -10.3, 62); A(sandbags(2.0, 3, seed=7), -3.6, -10.9, -25)
for n, x, y, s, r in (("splat", -8.6, -11.4, 2.6, 0), ("splat2", 1.2, -10.2, 1.8, 40), ("splat", 9.9, -6.0, 1.8, 90), ("papers", 1.8, -15.6, 1.6, 0), ("papers", -4.9, -7.0, 1.4, 60), ("crack1", 7.6, -11.0, 2.4, 20), ("crack2", -5.0, -17.6, 2.6, 0), ("scorch", 0.3, -3.7, 1.6, 0), ("grime", -11.5, -12.0, 2.6, 0), ("grime", 11.4, -12.0, 2.6, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.85)
for x, y, n in ((-9.5, -19.98, (0, 1, 0)), (12.98, -16.0, (-1, 0, 0)), (-12.98, -8.0, (1, 0, 0))):
    m.decal("leak1", (x, y, 2.9), (1.1, 2.0), n=n, alpha=0.8)
m.add([piping([(-12.7, -19.7, 3.72), (-12.7, -3.3, 3.72)], 0.07, "#8a3a26"), piping([(-12.45, -19.7, 3.75), (-12.45, -3.3, 3.75)], 0.05, "#6b7678"), tray((12.6, -19.6, 3.6), (12.6, -9.6, 3.6), 0.4, 6), duct([(-9.6, -10.0, 3.62), (-4.0, -10.0, 3.62), (-4.0, -4.0, 3.62)], 0.6, 0.35)], lit="vx")
for i, (x, y) in enumerate(((-9.5, -17), (-3.2, -17), (3.2, -17), (9.5, -17), (-9.5, -12), (-3.2, -11.6), (3.2, -11.6), (9.5, -12), (-9.5, -6), (-4.6, -6.0), (5.4, -6), (10.7, -6))):
    on = i not in (0, 5, 7, 9)
    m.batten(x, y, 3.9, 0, 88 if on else 0, "warm" if i in (1, 2) else "fluor", on=on, flicker=1.0 if i in (3, 8) else 0.0)
m.bulk(-12.98, -12 + 2.0, 2.6, 90, 26, "red"); m.bulk(12.98, -12 - 2.0, 2.6, -90, 26, "red"); m.bulk(2.35, -2.97, 2.9, 0, 30, "red"); m.bulk(-2.35, -2.97, 2.9, 0, 30, "red")

# ================================================================ containment ward
cells = [-20.0, -16.7, -13.4, -10.1, -6.8, -3.5]
for i, y in enumerate(cells[1:]):
    m.wall((-32.0, y), (-28.6, y), 0, 3.5, 0.2, ("concrete", "concrete", "concrete"), tint=P.T("concrete", "#7b857d"))
for i in range(5):
    yc, open_ = (cells[i] + cells[i + 1]) / 2, i in (0, 2, 4)
    A(bars(3.1, 3.5, 0.13, (0.45, 1.6) if open_ else None), -28.6, yc, 90)
    m.add([box((0.3, 0.2, 3.5), "concrete", (-28.6, y, 1.75), bevel=0.01, drop="-z", c="#6b746d") for y in (cells[i] + 0.1,)], lit="vx")
    sign("t_contain", (-28.53, yc - 0.75, 2.6), 0.2, (1, 0, 0)) if not open_ else None
    m.decal(f"n{i + 1}", (-28.42, cells[i] + 0.1, 2.0), (0.28, 0.4), n=(1, 0, 0), alpha=0.9)
    if open_:
        m.decal("splat", (-29.6, yc, 0), 2.2, i * 50, alpha=0.9)
        m.add([box((1.5, 0.05, 2.5), "paint", (-28.0, yc + 1.5, 0.05), (90, 0, 8 + i * 3), c="#4a5552", bevel=0.01)], lit="vx") if i == 2 else None
    else:
        A(bunk("#6d6a5c"), -31.3, yc, 90); m.decal("splat2", (-31.98, yc, 1.5), 1.1, n=(1, 0, 0), alpha=0.9)
    m.lamp((-30.3, yc, 3.3), "red" if open_ else "fluor", 16 if open_ else 20, "point", glow=0.4)
    m.add([box((0.34, 0.34, 0.08), "smooth", (-30.3, yc, 3.46), c="#30383a", bevel=0.01), box((0.24, 0.24, 0.02), f"smooth:glow={8 if open_ else 12}", (-30.3, yc, 3.41), c="#ff4a30" if open_ else "#e4fff2", bevel=0)], lit="vx")
# treatment bays: beds with their heads to the east wall
for i, y in enumerate((-18.3, -15.9, -8.6, -6.2, -3.8)):
    A(gurney(messy=i % 2), -14.75, y, rng.normal() * 3); A(iv(), -14.1, y + 0.62, i * 50)
    if i != 1:
        A(folding(seed=i), -15.0, y + 1.2, 0)
    m.decal("socket" if i % 2 else "panel", (-13.42, y, 1.5), (0.5, 0.35), n=(-1, 0, 0))
for x, y, r, k in ((-18.9, -17.4, 70, 1), (-24.2, -12.4, 15, 0), (-19.0, -2.3, 95, 1)):
    A(gurney("#8a7f6f" if k else "#7f8f88", k), x, y, r)
A(counter(3.4, 1.8, "#5a7068"), -21.4, -7.6, 0)
for x, sc in ((-22.3, "screen_bio"), (-20.6, "screen_graph")):
    A(monitor(), x, -8.12, 0 + 180, 1.11, solid=False)
    m.decal(sc, (x, -8.12 + 0.0215, 1.41), (0.50, 0.30), n=(0, 1, 0), glow=1.9)
A(chair("#3a4a44"), -21.2, -6.9, 30); A(cabinet(1.1, 1.8, 0.45, "#8b9690", 2), -20.0, 3.05, 0); A(shelf(1.8, seed=41), -25.9, -19.7, 180); A(lockers(3, "#6a7d74", 6), -18.5, -19.72, 180); A(cabinet(0.9, 1.1, 0.5, "#a3aaa2", 2), -16.6, -19.7, 180)
# theatre in the north-west corner
for a, b, h in (((-26.0, -3.4), (-26.0, -0.9), None), ((-26.0, 1.6), (-26.0, 3.3), None)):
    m.wall(a, b, 0, 1.0, 0.14, ("panel", "panel", "smooth"), tint=P.T("panel", "#7f9188"))
    m.pane(a, b, 1.0, 3.0, tint=(0.45, 0.6, 0.55), dirt=0.8, solid=True)
    m.add([box((0.12, 0.12, 3.5), "paint", (*p, 1.75), c="#42524b", bevel=0.01, drop="-z") for p in (a, b)] + [box((0.14, abs(b[1] - a[1]), 0.5), "panel", (-26.0, (a[1] + b[1]) / 2, 3.25), c="#7f9188", bevel=0.0)], lit="vx")
A(restraint(), -30.2, 2.0, 0); A(surgical(), -29.0, -0.6, 0, 3.5, solid=False); A(gurney("#77807a", 1), -28.7, -0.9, 82); A(iv(), -29.6, -1.9); A(cabinet(0.9, 1.0, 0.5, "#a3aaa2", 2), -31.6, -1.6, 90); A(labware(4, 0.9), -31.6, -1.6, 90, 1.0, solid=False)
m.lamp((-29.0, -0.6, 2.25), "led", 130, "spot", angle=130, size=0.3, glow=1.2, cone=1.9)
m.decal("splat", (-29.2, -0.4, 0), 2.8, 20, alpha=0.95); m.decal("splat2", (-30.1, 1.0, 0), 2.0, 130, alpha=0.95); m.decal("bio", (-25.92, -2.2, 0.62), 0.34, n=(1, 0, 0))
sign("t_ward", (-22.0 + 4.3, 3.28, 2.95), 0.3, (0, -1, 0))
for n, x, y, s, r in (("splat", -23.6, -13.2, 2.4, 0), ("splat2", -18.2, -16.2, 1.7, 70), ("splat2", -25.2, -7.4, 1.5, 0), ("papers", -19.5, -5.6, 1.5, 30), ("crack1", -24.5, -2.6, 2.8, 0), ("crack2", -19.8, -11.5, 2.6, 90), ("grime", -15.5, -12.0, 2.6, 0), ("grime", -26.9, -17.0, 2.6, 0), ("drain", -24.0, -9.6, 0.6, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.85)
for y in np.arange(-18.5, 2.6, 2.1):
    m.decal("line", (-26.9, y, 0), (1.7, 0.10), 90, tint=(0.5, 0.9, 0.7), alpha=0.6)
for x, y, n in ((-13.42, -1.6, (-1, 0, 0)), (-21.0, -19.98, (0, 1, 0)), (-17.0, 3.28, (0, -1, 0))):
    m.decal("leak1", (x, y, 2.6), (1.1, 1.8), n=n, alpha=0.85)
m.add([piping([(-27.6, -19.8, 3.3), (-27.6, 3.1, 3.3)], 0.06, "#7d8a8c"), piping([(-27.35, -19.8, 3.35), (-27.35, 3.1, 3.35)], 0.045, "#8a3a26"), duct([(-16.8, -19.8, 3.28), (-16.8, 3.0, 3.28)], 0.5, 0.32, "#7f8886")], lit="vx")
for i, (x, y) in enumerate(((-24.6, -17.5), (-19.5, -17.5), (-24.6, -12.5), (-18.6, -12.0), (-24.2, -6.6), (-18.6, -6.6), (-23.6, -0.6), (-18.0, -0.2))):
    on = i not in (2, 5)
    m.batten(x, y, 3.5, 90 if i % 2 else 0, 76 if on else 0, "fluor", on=on, flicker=1.0 if i in (1, 6) else 0.0)
m.bulk(-22 + 2.1, 3.28, 2.7, 0, 24, "red"); m.bulk(-13.42, -12 + 2.0, 2.6, -90, 24, "red")

# ================================================================ cryo store
def pods(x0, x1, y, r, step=1.16, gaps=(), seed=0):
    for i, x in enumerate(np.arange(x0, x1 + 0.01, step)):
        if i in gaps:
            continue
        o = (i * 7 + seed) % 5 == 0
        A(cryo(o, i + seed), x, y, r)
        if not o and i % 2 == seed % 2:
            m.lamp((*m._spin(x, y, r, 0, -0.95), 1.5), (0.35, 0.72, 1.0), 9, "point", glow=0)


pods(-31.1, -14.5, 21.0, 0, gaps=(5, 6, 7), seed=1)
pods(-28.6, -18.0, 15.7, 0, seed=2); pods(-28.6, -18.0, 16.6, 180, seed=3)
pods(-28.6, -19.0, 9.3, 0, gaps=(), seed=4); pods(-28.6, -19.0, 10.2, 180, seed=6)
for x0, x1, y in ((-29.25, -17.4, 16.15), (-29.25, -18.5, 9.75)):
    m.add([box((x1 - x0, 0.5, 0.5), "panel", ((x0 + x1) / 2, y, 2.95), c="#55656d", bevel=0.02), box((x1 - x0 + 0.1, 1.95, 0.05), "steel", ((x0 + x1) / 2, y, 0.02), c="#3b474d", bevel=0.005)] + [box((x1 - x0 - 0.4, 0.012, 0.03), "smooth:glow=7", ((x0 + x1) / 2, y + s * 0.985, 0.045), c="#59b9ff", bevel=0) for s in (-1, 1)], lit="vx")
    for s in (-1, 1):
        m.lamp(((x0 + x1) / 2, y + s * 1.05, 0.12), "blue", 20, "area", aim=(0, s, 0.15), shape=(x1 - x0 - 0.5, 0.1), glow=0)
for x in (-18.9, -17.1, -15.3):
    A(nitrogen(), x, 4.75, 180)
A(nitrogen(), -31.0, 5.0, 90); A(console(1.8, "#33474f", 3), -25.9, 4.5, 180); m.decal("screen_graph", (-25.9, 4.5 + 0.42 - 0.30, 1.19), (1.1, 0.36), n=(0, 0.78, 0.63), glow=1.9)
A(rack(31, "#59b9ff"), -14.0, 8.2, -90); A(rack(32, "#59b9ff"), -14.0, 7.5, -90); A(case(1.0, 0.55, 0.45, "#5c7280"), -16.2, 17.6, 100); A(gurney("#7b8c96", 1), -17.1, 12.4, 60)
m.decal("volt", (-13.42, 9.2, 1.7), 0.32, n=(-1, 0, 0)); sign("t_cryo", (-31.98, 13.2, 3.1), 0.5, (1, 0, 0), glow=0.3)
for n, x, y, s, r in (("splat", -24.2, 12.6, 2.2, 0), ("splat2", -15.6, 15.2, 1.8, 30), ("crack1", -30.4, 13.5, 2.6, 90), ("puddle", -22.0, 7.0, 2.8, 0), ("puddle", -16.5, 9.4, 2.2, 80), ("papers", -25.0, 6.2, 1.2, 0), ("arrow", -22.0, 5.9, (0.6, 1.1), 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.8)
m.add([piping([(-31.6, y, z), (-13.8, y, z)], rr, c) for y, z, rr, c in ((7.2, 4.15, 0.13, "#9db3bd"), (7.6, 4.2, 0.09, "#9db3bd"), (13.2, 4.15, 0.16, "#9db3bd"), (13.7, 4.2, 0.08, "#8a3a26"), (18.8, 4.15, 0.13, "#9db3bd"))] + [tray((-30, 12.4, 4.0), (-14, 12.4, 4.0), 0.5, 7)], lit="vx")
m.add([beam((x, 3.8, 4.45), (x, 21.4, 4.45), 0.24, 0.3, "concrete", "#59636a") for x in (-28, -23.5, -19, -15.5)], lit="vx")
for i, (x, y) in enumerate(((-26, 7.0), (-20, 7.0), (-16, 11.0), (-26, 13.0), (-20.5, 13.0), (-30.6, 10.0), (-25, 18.8), (-18.5, 18.8), (-30.6, 17.5))):
    on = i not in (4, 5)
    m.batten(x, y, 4.3, 0, 74 if on else 0, "blue" if i % 3 else "led", on=on, flicker=1.0 if i == 7 else 0.0)
m.bulk(-22 - 2.1, 3.72, 3.3, 180, 24, "red"); m.bulk(-13.42, 13 - 2.0, 3.2, -90, 24, "red")

# ================================================================ laboratory
GX, GY = 22.4, -8.6  # glass walls of the clean room
def glazed(a, b, tint=(0.5, 0.66, 0.66)):
    d = np.subtract(b, a)
    L = math.hypot(*d)
    m.wall(a, b, 0, 0.9, 0.14, ("panel", "panel", "smooth"), tint=P.T("panel", "#8fa09e"))
    m.pane(a, b, 0.9, 2.9, tint=tint, dirt=0.35, solid=True)
    r = math.degrees(math.atan2(d[1], d[0]))
    n = max(1, round(L / 1.6))
    m.add([box((0.09, 0.12, 3.5), "paint", (a[0] + d[0] * i / n, a[1] + d[1] * i / n, 1.75), (0, 0, r), c="#3f4d50", bevel=0.008, drop="-z") for i in range(n + 1)] + [box((L, 0.14, 0.6), "panel", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 3.2), (0, 0, r), c="#8fa09e", bevel=0.0), box((L, 0.15, 0.06), "paint", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 2.9), (0, 0, r), c="#3c8f8a", bevel=0.0)], lit="vx")


glazed((GX, -19.9), (GX, -15.0)); glazed((GX, -13.0), (GX, GY)); glazed((GX, GY), (27.0, GY)); glazed((29.0, GY), (31.95, GY))
sign("t_lab", (GX - 0.09, -11.0, 3.2), 0.3, (-1, 0, 0), glow=0.3); m.decal("bio", (GX - 0.09, -12.6, 0.5), 0.36, n=(-1, 0, 0))
for i, y in enumerate((-18.6, -16.2, -13.8, -11.4)):
    A(specimen(body=i != 2), 31.0, y, -90)
    for k in range(10):
        a0, a1 = (math.radians(k * 36 + q) for q in (0, 36))
        m.sheets.append(((31.0 + math.cos(a0) * 0.46, y + math.sin(a0) * 0.46, 0.54), (31.0 + math.cos(a1) * 0.46, y + math.sin(a1) * 0.46, 0.54), (31.0 + math.cos(a1) * 0.46, y + math.sin(a1) * 0.46, 2.0), (31.0 + math.cos(a0) * 0.46, y + math.sin(a0) * 0.46, 2.0), "glass", (0.35, 0.75, 0.5), 0.25))
    m.lamp((30.25, y, 1.3), "green", 26, "point", size=0.3, glow=1.1)
A(bench(2.6, 1), 26.2, -17.0, 90); A(bench(2.6, 2), 26.4, -12.1, 90); A(console(1.6, "#55676a", 5), 23.3, -18.9, 90 + 90); m.decal("screen_bio", (23.3, -18.9 + 0.12, 1.19), (1.0, 0.36), n=(0, 0.78, 0.63), glow=1.9)
for x, y, sd in ((17.6, -5.6, 3), (17.6, -1.2, 4), (26.4, -5.2, 5), (26.4, -0.9, 6)):
    A(bench(3.0, sd), x, y, 0)
for i, y in enumerate((-6.7, -5.0, -3.3)):
    A(hood(i), 31.55, y, -90)
    m.lamp((31.1, y, 1.9), "fluor", 9, "area", shape=(0.3, 1.1), glow=0)
# offices on the way in
for x, y, r, sc in ((18.2, -18.9, 180, "screen_graph"), (20.9, -18.9, 180, "screen_bio")):
    A(desk(), x, y, r)
    px, py = m._spin(x, y, r, -0.15, 0.16)
    A(monitor(), px, py, r, 0.755)
    m.decal(sc, (px, py + 0.0215, 1.055), (0.50, 0.30), n=(0, 1, 0), glow=1.8)
    A(keyboard(), *m._spin(x, y, r, -0.1, -0.14), r, 0.755); A(chair(), *m._spin(x, y, r, 0, -0.8), rng.normal() * 30)
A(shelf(1.8, seed=51), 15.2, -19.7, 180)
A(rack(41, "#69ffb0"), 13.9, -16.9, 90); A(rack(42, "#69ffb0"), 13.9, -16.2, 90); A(rack(43, "#69ffb0"), 13.9, -15.5, 90); A(cabinet(1.1, 1.3, 0.45, "#9aa5a2", 2), 19.4, 4.0, 0); A(gurney("#8fa09e"), 20.6, -8.0, 12); A(crate(1.0, 1.0, 0.9, seed=4), 28.0, 3.6, 4); A(case(1.0, 0.55, 0.45, TEAL), 28.0, 3.6, 30, 0.9); A(shelf(1.8, seed=52), 31.65, 0.6, -90)
m.decal("board", (13.42, 0.6, 1.8), (2.0, 1.33), n=(1, 0, 0)); m.decal("notes", (13.42, 2.5, 1.8), (1.0, 0.75), n=(1, 0, 0)); m.decal("warn", (GX - 0.09, -17.2, 0.5), 0.34, n=(-1, 0, 0)); m.decal("firstaid", (16.2, 4.28, 1.8), 0.3, n=(0, -1, 0))
for n, x, y, s, r in (("splat", 24.4, -14.4, 2.4, 0), ("splat2", 20.4, -3.4, 1.8, 60), ("splat", 29.4, -2.4, 1.6, 100), ("papers", 19.4, -16.9, 1.6, 0), ("papers", 22.0, 1.4, 1.3, 90), ("crack2", 15.4, -9.0, 2.4, 0), ("scorch", 22.6, -6.2, 1.8, 0), ("grime", 15.6, -12.0, 2.6, 0), ("cross", 23.0, 2.9, 1.2, 0), ("drain", 24.3, -10.2, 0.6, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.8)
m.add([duct([(13.8, 2.2, 3.25), (31.8, 2.2, 3.25)], 0.6, 0.36, "#a2a9a8"), duct([(20.0, -19.8, 3.25), (20.0, 2.0, 3.25)], 0.45, 0.34, "#a2a9a8"), tray((14.2, -19.6, 3.15), (14.2, 4.0, 3.15), 0.4, 6)], lit="vx")
for i, (x, y) in enumerate(((16.6, -17.6), (18.4, -12.6), (25.0, -18.2), (29.0, -18.2), (25.0, -13.6), (29.0, -11.2), (17.0, -7.6), (17.6, -3.2), (23.6, -6.4), (28.6, -4.6), (23.2, 0.4), (28.8, 0.2), (16.4, 1.4))):
    on = i not in (1, 5, 7, 11)
    m.batten(x, y, 3.5, 90 if i % 2 else 0, 56 if on else 0, "led" if i % 3 else "teal", on=on, flicker=1.0 if i in (6, 9) else 0.0)
m.bulk(13.42, -12 - 2.0, 2.6, 90, 24, "red"); m.bulk(23 + 2.1, 4.28, 2.7, 0, 24, "red")

# ================================================================ power station
for y in (8.0, 11.6, 15.2):
    A(transformer(), 30.5, y, -90)
    m.add([beam((31.4, y + o, 5.2), (30.8, y + o, 2.85), 0.03, 0.03, "rubber") for o in (-0.5, -0.1, 0.3)], lit="vx")
m.fence((28.4, 5.0), (28.4, 10.0), 0, 2.4, barb=False); m.fence((28.4, 12.2), (28.4, 17.4), 0, 2.4, barb=False); m.fence((28.4, 17.4), (32.0, 17.4), 0, 2.4, barb=False)
m.decal("volt", (28.36, 7.6, 1.6), 0.42, n=(-1, 0, 0)); m.decal("t_keep", (28.36, 14.6, 1.6), (1.1, 0.33), n=(-1, 0, 0))
A(generator("#7a6a34"), 20.2, 16.4, 0); A(generator("#7a6a34"), 20.2, 12.6, 180); A(pump(), 17.4, 7.2, 0); A(pump("#6e3c22"), 17.4, 9.4, 0)
for i in range(9):
    if i not in (7,):
        A(cabinet(1.0, 2.2, 0.55, ["#59666a", "#4d5a5e"][i % 2], 2), 15.2 + i * 1.06, 21.15, 0)
        m.decal("volt", (15.2 + i * 1.06, 21.15 - 0.30, 1.75), 0.2, n=(0, -1, 0)) if i % 3 == 0 else None
m.decal("gauges", (18.4, 20.85, 1.5), (0.5, 0.3), n=(0, -1, 0)); m.decal("gauges", (20.5, 20.85, 1.5), (0.5, 0.3), n=(0, -1, 0))
sign("t_power", (22.62, 21.48, 2.9), 0.36, (0, -1, 0), glow=0.4)
for x, y, c in ((15.0, 15.4, RUST), (14.4, 15.7, NAVY), (14.5, 15.0, RUST), (27.2, 20.5, GREEN)):
    A(barrel(c), x, y, rng.random() * 360)
A(crate(1.2, 1.2, 1.1, seed=2), 25.1, 15.0, 12); A(crate(0.9, 0.9, 0.8, seed=2), 25.1, 15.0, 30, 1.1); A(reel(), 25.6, 7.6, 20); A(tool_cart(), 23.0, 14.4, 100); A(gas_bottles(4), 31.4, 19.4, -90); A(shelf(1.8, seed=61), 29.2, 21.2, 0)
m.add([piping([(13.6, y, z), (31.8, y, z)], rr, c) for y, z, rr, c in ((6.2, 5.3, 0.20, "#7d8a8c"), (6.9, 5.45, 0.12, "#8a3a26"), (18.9, 5.3, 0.16, "#7d8a8c"))] + [tray((14, 20.0, 5.0), (31, 20.0, 5.0), 0.6, 9), tray((29.6, 5.0, 5.2), (29.6, 21.0, 5.2), 0.6, 9, 3), duct([(14.0, 11.0, 5.4), (27.5, 11.0, 5.4)], 0.8, 0.6)], lit="vx")
m.add([beam((x, 4.7, 5.85), (x, 21.5, 5.85), 0.3, 0.36, "concrete", "#5c5b54") for x in (17.5, 22.0, 26.5)], lit="vx")
for x, y in ((18.0, 14.5), (26.6, 11.5)):
    m.add([box((0.55, 0.55, 6.0), "concrete", (x, y, 3.0), bevel=0.03, drop="-z", c="#77756b"), box((0.565, 0.565, 0.5), "paint", (x, y, 1.1), c="#b8862d", bevel=0.01)], lit="vx")
    m.solid((0.57, 0.57, 6.0), (x, y, 3.0), occ=True)
for n, x, y, s, r in (("oil1", 19.0, 14.2, 2.6, 0), ("oil2", 17.5, 8.5, 2.2, 40), ("splat", 23.8, 9.6, 2.4, 0), ("crack1", 24.4, 17.2, 2.8, 0), ("scorch", 27.0, 15.6, 2.0, 0), ("splat2", 15.6, 12.9, 1.8, 90), ("drain", 21.4, 9.2, 0.7, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.85)
for x in np.arange(15.5, 28, 2.4):
    m.decal("line_y", (x, 19.9, 0), (2.2, 0.12), alpha=0.8)
for i, (x, y) in enumerate(((16.2, 17.0), (23.5, 17.4), (16.0, 11.4), (24.0, 11.4), (20.5, 7.2), (30.2, 12.5))):
    m.bay(x, y, 6.0, 520 if i != 1 else 240, "sodium" if i != 5 else "warm", 0.5)
m.bulk(23 - 2.1, 4.72, 3.0, 180, 30, "red"); m.bulk(13.42, 13 + 2.0, 3.0, 90, 30, "red"); m.batten(23.0, 20.3, 3.2, 0, 44, "fluor"); m.bulk(31.98, 6.0, 2.6, -90, 50, "warm"); m.bulk(17.0, 4.72, 2.6, 180, 50, "warm"); m.bulk(31.98, 18.6, 2.6, -90, 50, "warm")
m.add([rod((22.6, 20.3, 3.2), (22.6, 20.3, 6.0), 0.01, "steel"), rod((23.4, 20.3, 3.2), (23.4, 20.3, 6.0), 0.01, "steel")], lit="vx")

# ================================================================ reactor hall
RX, RY = 0.0, 9.5
m.put(reactor(CE["hall"]), (RX, RY, 0), 0)
for k in range(16):
    a = math.radians(11.25 + k * 22.5)
    c, s = math.cos(a), math.sin(a)
    m.lamp((RX + c * 1.45, RY + s * 1.45, 3.2 if k % 2 else 2.0), (0.16, 0.50, 1.0), 210, "point", size=0.05, glow=2.2 if k % 4 == 0 else 0)
m.lamp((RX, RY, 5.95), (0.16, 0.50, 1.0), 1, "point", glow=5.0)
for r0, n, al in ((3.55, 36, 0.8), (6.2, 64, 0.5)):
    for k in range(n):
        a = 2 * math.pi * k / n
        m.decal("line_y" if r0 < 4 else "line", (RX + math.cos(a) * r0, RY + math.sin(a) * r0, 0), (2 * math.pi * r0 / n * 1.02, 0.14), math.degrees(a) + 90, alpha=al)
for k in range(8):
    a = math.radians(k * 45 + 22.5)
    m.decal("radiation", (RX + math.cos(a) * 4.9, RY + math.sin(a) * 4.9, 0), 0.9, k * 45 - 67.5, alpha=0.55)
# coolant mains from the column into the walls
for s in (-1, 1):
    m.add([pipe([(s * 1.0, RY, 7.35), (s * 9.6, RY, 7.35), (s * 13.1, RY, 7.35)], 0.26, "paint", 14, 1.0, 6, c="#6f7c80"), *[cyl(0.36, 0.07, "steel", (s * x, RY, 7.35), (0, 90, 0), seg=16, c="#4b565b") for x in (1.9, 5.0, 8.1)], cyl(0.40, 0.10, "steel", (s * 12.95, RY, 7.35), (0, 90, 0), seg=16, c="#4b565b"), pipe([(s * 12.66, RY, 0.0), (s * 12.66, RY, 3.7), (s * 13.1, RY, 3.7)], 0.16, "paint", 12, 0.3, 4, c="#6f7c80"), cyl(0.24, 0.06, "steel", (s * 12.66, RY, 2.4), seg=14, c="#4b565b"), cyl(0.24, 0.06, "steel", (s * 12.66, RY, 0.5), seg=14, c="#4b565b")], lit="vx")
    m.add([lathe([(0.34, -0.03), (0.40, -0.03), (0.40, 0.03), (0.34, 0.03), (0.34, -0.03)], "paint", (s * 12.36, RY, 1.35), (0, 90, 0), seg=18, c="#8f2a1e"), *[rod((s * 12.36, RY - math.cos(q) * 0.36, 1.35 - math.sin(q) * 0.36), (s * 12.36, RY + math.cos(q) * 0.36, 1.35 + math.sin(q) * 0.36), 0.018, "paint", "#8f2a1e") for q in (0.4, 1.45, 2.5)]], lit="vx")
    m.solid((0.7, 0.72, 3.9), (s * 12.66, RY, 1.95), surf="metal")
# roof steel and pilasters
for y in (1.9, 6.7, 12.3, 17.1):
    m.add(truss(26.2, 0.9, 10, 0, "#4b565b").at((0, y, 7.95)), lit="vx")
for s in (-1, 1):
    for y in (-0.4, 4.4, 17.2, 21.2):
        m.add(box((0.34, 0.62, 9.0), "concrete", (s * 12.86, y, 4.5), bevel=0.03, drop="-z", c="#69757a"), lit="vx")
        m.solid((0.34, 0.62, 9.0), (s * 12.86, y, 4.5), show=False)
for x in (-8.8, -3.9, 3.9, 8.8):
    m.add(box((0.62, 0.34, 9.0), "concrete", (x, 21.36, 4.5), bevel=0.03, drop="-z", c="#69757a"), lit="vx")
m.add([girder((-12.9, 15.0, 7.5), (12.9, 15.0, 7.5), 0.3, 0.5, c="#a8832a"), box((0.9, 1.0, 0.6), "paint", (5.4, 15.0, 7.1), c="#3c4245", bevel=0.03), rod((5.4, 15.0, 6.8), (5.4, 15.0, 4.4), 0.014, "steel"), box((0.24, 0.16, 0.38), "paint", (5.4, 15.0, 4.25), c="#a8832a", bevel=0.03)], lit="vx")
# gallery, stairs, railings
GW, GE = 11.0, 12.96  # inner edge of the side galleries, and their north end where the stairs begin
m.grating(-13.0, 13.0, -2.55, -0.35, F2)
for s in (-1, 1):
    m.grating(min(s * 13.0, s * GW), max(s * 13.0, s * GW), -0.35, GE, F2)
    m.stairs(s * 12.0, GE + 24 * 0.26, 0, 180, 24, F2 / 24, 0.26, 1.9, closed=False, rails=(-1,) if s < 0 else (1,), rail_c="#a5832c")
    m.add([beam((s * 12.9, y, F2 - 0.1), (s * GW, y, F2 - 0.1), 0.12, 0.16, "paint", "#4b565b") for y in (3.0, 6.4, 9.8, GE - 0.1)] + [beam((s * 12.7, y, F2 - 1.5), (s * 11.3, y, F2 - 0.18), 0.07, 0.07, "paint", "#4b565b") for y in (3.0, 6.4, GE - 0.1)] + [beam((s * GW, -0.35, 0), (s * GW, -0.35, F2), 0.16, 0.16, "paint", "#4b565b")], lit="vx")
    m.solid((0.18, 0.18, F2), (s * GW, -0.35, F2 / 2), surf="metal")
m.rail([(-GW, GE, F2), (-GW, -0.35, F2), (GW, -0.35, F2), (GW, GE, F2)])
m.add([beam((x, -2.5, F2 - 0.1), (x, -0.35, F2 - 0.1), 0.12, 0.16, "paint", "#4b565b") for x in (-8.5, -4.2, 0, 4.2, 8.5)] + [beam((x, -2.5, F2 - 1.3), (x, -0.6, F2 - 0.18), 0.07, 0.07, "paint", "#4b565b") for x in (-8.5, -4.2, 4.2, 8.5)], lit="vx")
# the vessel of Subject Zero and the hall's furniture
m.put(chamber(), (0, 19.4, 0), 0)
m.lamp((0, 17.6, 2.3), (1.0, 0.42, 0.12), 130, "point", size=0.4, glow=2.0)
m.decal("splat", (0.4, 16.6, 0), 2.6, 30, alpha=0.8); m.decal("crack1", (-0.4, 15.6, 0), 3.0, 0, alpha=0.9); sign("t_contain", (0, 21.48, 5.2), 0.55, (0, -1, 0), glow=0.5); sign("t_reactor", (0, -2.53, 3.55), 0.42, (0, 1, 0), glow=0.4)
for s in (-1, 1):
    A(console(2.0, "#37464b", int(s) + 4), s * 5.3, 4.3, 180 + s * 38 + 180)
    c, q = math.radians(s * 38), 0.12
    m.decal("screen_graph" if s < 0 else "screen_alert", (s * 5.3 + math.sin(c) * -q, 4.3 + math.cos(c) * q, 1.19), (1.2, 0.36), math.degrees(0), n=(math.sin(c) * 0.78, -math.cos(c) * 0.78, 0.63), glow=1.9)
A(rubble(3, 2.0, 1.3), 11.9, 16.3, 90); m.decal("scorch", (10.6, 16.4, 0), 2.6, 0, alpha=0.8); m.decal("crack2", (9.6, 17.2, 0), 3.0, 40, alpha=0.9)
A(crate(1.3, 1.1, 1.1), -8.6, 14.6, 8); A(crate(1.0, 1.0, 1.0), -7.3, 15.0, -14); A(crate(0.9, 0.9, 0.8, seed=1), -8.5, 14.6, 30, 1.1); A(case(1.1, 0.6, 0.5, NAVY), 8.2, 5.0, 25); A(crate(1.1, 1.1, 1.0, seed=3), 8.4, 6.6, 4); A(barrel(NAVY), 9.4, 6.0, 10); A(barrel(RUST), 9.3, 6.9, 80)
A(jersey(), -6.4, 1.3, 14); A(sandbags(2.4, 4, seed=8), 5.6, 1.1, -12); A(tarp(2.4, 1.6, 1.2, SLATE, 4), -9.6, 4.6, 80); A(light_tower(), 7.4, 15.3, 150); m.lamp((6.95, 14.6, 4.45), "led", 420, "spot", aim=(-0.55, -0.55, -0.6), angle=110, glow=1.6, cone=3.5)
A(pump("#6e3c22"), -8.4, 9.5, 90); A(cabinet(1.0, 2.0, 0.5, "#4d5a5e", 2), -12.6, 3.0, 90); A(cabinet(1.0, 2.0, 0.5, "#4d5a5e", 2), 12.6, 3.0, -90); A(lockers(3, "#4b5c60", 9), 12.65, 6.0, -90)
for n, x, y, s, r in (("splat", -5.6, 12.6, 2.6, 0), ("splat2", 4.6, 12.0, 2.0, 50), ("oil1", -8.0, 11.2, 2.4, 0), ("oil2", 7.6, 9.0, 2.2, 0), ("crack1", 7.2, 1.6, 3.0, 0), ("splat", 9.2, 11.6, 2.0, 120), ("papers", -4.0, 3.0, 1.4, 0), ("grime", -11.6, 13.0, 2.6, 0), ("grime", 11.6, 13.0, 2.6, 0), ("crack2", -10.2, 17.4, 2.8, 0)):
    m.decal(n, (x, y, 0), s, r, alpha=0.85)
for x, z in ((-11, 8.2), (-6.4, 8.4), (6.2, 8.1), (11.2, 8.4)):
    m.decal("leak1", (x, 21.48, z - 1.4), (1.3, 2.8), n=(0, -1, 0), alpha=0.8)
for s in (-1, 1):
    for y in (1.6, 7.6, 18.9):
        m.decal("leak2", (s * 12.98, y, 6.6), (1.2, 2.8), n=(-s, 0, 0), alpha=0.8)
    m.bay(s * 7.2, 3.4, 9.0, 520, "led", 0.9); m.bay(s * 7.2, 17.4, 9.0, 420 if s < 0 else 160, "led", 0.9)
    m.batten(s * 12.0, 6.0, F2 - 0.16, 90, 42, "warm"); m.batten(s * 8.0, -1.5, F2 - 0.16, 0, 42, "warm"); m.batten(s * 3.0, -1.5, F2 - 0.16, 0, 42, "warm"); m.bulk(s * 12.98, 13 - 2.0, 3.0, -90 * s, 34, "red"); m.bulk(s * 12.98, 20.2, 2.4, -90 * s, 60, "warm")
    A(beacon("#ff4a28"), s * GW, -0.35, 0, F2 + 1.08); m.lamp((s * GW, -0.35, F2 + 1.34), "red", 4, "point", glow=0.9, flicker=2.0)

# ================================================================ control room
m.floor(-9.1, 9.1, -10.2, -2.75, F2, "rubber", tint=P.T("rubber", "#596266"))
m.floor(-9.1, 9.1, -10.2, -2.75, C2 + CEILING, None, t=CEILING, under="ceiling_tile", under_tint=P.T("ceiling_tile", "#565d5c"))
m.solid((18.2, 7.4, 0.2), (0, -6.5, 4.1), occ=True, show=False); m.solid((18.2, 7.4, 0.2), (0, -6.5, C2 + 0.15), occ=True, show=False)
for a, b in (((-9.1, -10.2), (-9.1, -2.75)), ((-9.1, -10.2), (9.1, -10.2)), ((9.1, -10.2), (9.1, -2.75))):
    left = a[1] == b[1] or a[0] > 0
    core(a, b, F2, C2, t=0.3)
    face(a, b, F2, left, CTRL, t=0.3)
m.window(0, -2.75, F2 + 0.95, 0, 9.6, 1.75, 0.4, 6, 1, dirt=0.25)
for s in (-1, 1):
    m.door(s * 6.5, -2.75, F2, 0, 1.7, 2.45, 0.4, None)
    sign("t_control", (s * 6.5, -2.53, F2 + 2.72), 0.3, (0, 1, 0), glow=0.4)
for i, x in enumerate((-3.4, 0.0, 3.4)):
    A(console(2.6, "#2f3d42", 10 + i), x, -4.05, 0, F2)
    m.decal(("screen_graph", "screen_alert", "screen_radar")[i], (x, -4.05 - 0.12, F2 + 1.19), (1.5, 0.36), n=(0, -0.78, 0.63), glow=1.9)
    A(chair(), x + rng.normal() * 0.2, -5.3, rng.normal() * 30, F2)
for x in (-4.6, 4.6):
    A(desk(1.7, 0.75), x, -7.5, 0, F2)
    for o, sc in ((-0.45, "screen_cctv"), (0.3, "screen_term")):
        A(monitor(), x + o, -7.4, 0, F2 + 0.755); m.decal(sc, (x + o, -7.4 - 0.0215, F2 + 1.055), (0.50, 0.30), n=(0, -1, 0), glow=1.9)
    A(keyboard(), x - 0.1, -7.65, 0, F2 + 0.755); A(chair(), x, -8.3, 170, F2)
m.add([box((3.3, 0.08, 1.9), "smooth", (0, -9.98, F2 + 1.95), c="#101416", bevel=0.01), *[box((1.5, 0.07, 1.0), "smooth", (s * 2.6, -9.99, F2 + 1.95), c="#101416", bevel=0.01) for s in (-1, 1)]], lit="vx")
m.decal("screen_map", (0, -9.935, F2 + 1.95), (3.1, 1.75), n=(0, 1, 0), glow=2.0); m.decal("screen_bio", (-2.6, -9.95, F2 + 1.95), (1.4, 0.9), n=(0, 1, 0), glow=1.8); m.decal("screen_alert", (2.6, -9.95, F2 + 1.95), (1.4, 0.9), n=(0, 1, 0), glow=1.8)
for i in range(4):
    A(rack(70 + i), -8.45, -9.4 + i * 0.66, 90, F2)
A(cabinet(1.0, 1.2, 0.45, "#4b585c", 2), 5.6, -9.75, 180, F2); m.decal("splat", (-1.6, -6.4, F2), 2.2, 0, alpha=0.9); m.decal("papers", (2.2, -6.5, F2), 1.3, 40); m.decal("t_nine", (8.93, -6.0, F2 + 2.2), (2.2, 0.55), n=(-1, 0, 0), glow=0.3)
for i, (x, y) in enumerate(((-5.6, -5.0), (0.0, -6.2), (5.6, -5.0), (-4.6, -8.9), (4.6, -8.9))):
    m.batten(x, y, C2, 0, 78 if i != 2 else 0, "teal" if i % 2 else "led", on=i != 2)
m.lamp((0, -9.4, F2 + 1.95), (0.3, 0.75, 0.9), 34, "area", aim=(0, 1, 0), shape=(3.0, 1.7), glow=0)

# ================================================================ rules: zones, spawns, purchases, the secret
for z, *b in (("start", -13.2, 13.2, -20.2, -2.75, -1, 4.2), ("ward", -32.2, -13.2, -20.2, 3.5, -1, 5), ("cryo", -32.2, -13.2, 3.5, 21.7, -1, 5), ("lab", 13.2, 32.2, -20.2, 4.5, -1, 5), ("power", 13.2, 32.2, 4.5, 21.7, -1, 7), ("reactor", -13.2, 13.2, -2.75, 21.7, -1, 9), ("reactor", -9.1, 9.1, -10.2, -2.75, 4.25, 8)):
    m.mark("zones", [z, *b])
for i in range(8):
    m.mark("spawns", [-5.25 + i * 1.5, -17.6 - 0.9 * (i % 2), 0, 0, 1])
holes = dict(start=[(-10.4, -14.9), (10.5, -11.6), (-9.0, -5.9), (4.9, -5.2), (7.9, -17.6)], ward=[(-30.5, -18.35), (-30.5, -11.75), (-30.5, -5.15), (-20.6, -14.9), (-23.4, 1.2), (-16.9, -10.6)],
             cryo=[(-24.6, 12.9), (-30.4, 18.9), (-16.0, 19.0), (-30.3, 7.6), (-16.1, 7.2)], lab=[(16.3, -15.0), (28.4, -14.6), (15.3, 2.4), (22.0, -3.3), (29.6, 1.9), (24.5, -10.3)],
             power=[(16.4, 19.3), (25.7, 18.9), (22.6, 9.2), (15.2, 5.9), (30.6, 20.3)], reactor=[(-9.6, 18.6), (8.3, 18.4), (-9.0, 1.2), (9.0, 2.6), (4.6, 17.0), (-5.0, 16.9)])
for z, spots in holes.items():
    for i, (x, y) in enumerate(spots):
        A(breach(i + len(z)), x, y, i * 70, solid=False)
        m.decal("crack1" if i % 2 else "crack2", (x, y, 0), 3.0, i * 55, alpha=0.9)
        m.mark("zspawns", [x, y, 0, math.degrees(math.atan2(x - RX, RY - y)) if abs(x) > 1 else 0, z, "floor"])
U = lambda **k: m.mark("uses", k)
for id_, x, y, yaw, cost, text, zs in (("d_ward", -13.2, -12, 90, 750, "Containment ward", ["ward"]), ("d_lab", 13.2, -12, 90, 750, "Laboratory", ["lab"]), ("d_cryo", -22, 3.5, 0, 1000, "Cryo store", ["cryo"]), ("d_power", 23, 4.5, 0, 1000, "Power station", ["power"]),
                                       ("d_west", -13.2, 13, 90, 1250, "Reactor hall", ["reactor", "cryo"]), ("d_east", 13.2, 13, 90, 1250, "Reactor hall", ["reactor", "power"]), ("d_mid", 0, -2.75, 0, 2000, "Reactor blast door", ["reactor"])):
    U(id=id_, kind="door", pos=[x, y, 0], at=[x, y, 0], yaw=yaw, r=2.4, cost=cost, text=text, zones=zs)


def near(x, y, yaw, d):
    """Where someone stands to use a thing that faces its local -Y."""
    return m._spin(x, y, yaw, 0, -d)


for id_, w, x, y, yaw, z in (("w1", "sable", -9.6, -19.95, 180, 0), ("w2", "breaker", 12.95, -6.4, -90, 0), ("w3", "pike", -13.45, -1.0, -90, 0), ("w4", "corvid", 13.45, -6.6, 90, 0), ("w5", "kestrel", -31.95, 15.6, 90, 0), ("w6", "bulwark", 13.45, 17.4, 90, 0), ("w7", "tessera", -6.3, 21.45, 0, 0), ("w8", "meridian", -8.9, -5.2, 90, F2)):
    U(id=id_, kind="wall", weapon=w, pos=[*near(x, y, yaw, 1.0), z], at=[x, y, z + 1.42], yaw=yaw)
    m.lamp((*near(x, y, yaw, 0.7), z + 2.3), "warm", 14, "spot", aim=(*(np.array([x, y]) - near(x, y, yaw, 1.0)), -1.2), angle=75, glow=0)
for id_, k, x, y, yaw in (("p1", "second_wind", -12.6, -17.0, 90), ("p2", "longstride", -22.6, -19.6, 180), ("p3", "quickhand", 30.0, 3.9, 0), ("p4", "doublet", -31.55, 11.6, 90), ("p5", "stoic", 6.5, 21.05, 0)):
    U(id=id_, kind="perk", perk=k, pos=[*near(x, y, yaw, 1.15), 0], at=[x, y, 0], yaw=yaw)
    m.solid((1.0, 0.76, 2.06), (x, y, 1.03), yaw, surf="metal")
for id_, x, y, yaw, z in (("b1", -17.4, 2.9, 0, 0), ("b2", -23.7, 20.9, 0, 0), ("b3", 16.9, -19.5, 180, 0), ("b4", 20.0, 5.2, 180, 0), ("b5", 8.9, -2.05, 180, 0), ("b6", 7.9, -9.6, 180, F2)):
    U(id=id_, kind="box", pos=[*near(x, y, yaw, 1.0), z], at=[x, y, z], yaw=yaw)
    m.solid((1.66, 0.76, 0.75), (x, y, z + 0.37), yaw, surf="metal")
U(id="pw", kind="power", pos=[22.62, 20.3, 0], at=[22.62, 21.36, 0], yaw=0, r=1.7)
U(id="term", kind="terminal", pos=[0, 4.3, 0], at=[0, 5.4, 0], yaw=0, r=2.0, release=[0, 16.6, 0])
m.solid((1.6, 0.76, 1.5), (0, 5.4, 0.75), 0, surf="metal")
for i, (x, y, z, px, py) in enumerate(((-1.45, -13.0, 1.11, -2.3, -12.0), (-20.0, -8.1, 1.11, -19.2, -9.1), (-26.6, 4.5, 1.33, -26.6, 5.6), (26.3, -11.2, 0.93, 25.0, -11.2), (18.2, -5.2, 0.93, 18.2, -4.1), (25.1, 15.0, 1.9, 24.0, 15.6), (-7.3, 15.0, 1.0, -6.3, 15.6), (-4.0, -7.5, F2 + 0.76, -4.0, -6.4), (30.4, 11.6 - 1.7, 0.0, 29.5, 9.9))):
    z0 = F2 if z > 4 else 0
    U(id=f"c{i}", kind="core", pos=[px, py, z0], at=[x, y, z], yaw=i * 40, r=1.6)
for i, (x, y) in enumerate(((-25.4, -15.6), (-15.2, 16.9), (21.4, -10.6), (26.0, 9.4))):
    U(id=f"y{i}", kind="pylon", pos=[x, y, 0], at=[x, y, 0], yaw=0)
    m.solid((0.9, 0.9, 1.6), (x, y, 0.8), 0, surf="metal")
    m.decal("radiation", (x, y - 1.3, 0), 0.8, alpha=0.6)
m.opt["reflect"] = [dict(pos=(0, 9.5, 4.5), size=(26.4, 24.4, 9.1), inside=True, eye=(0, -6.2, -1.6)), dict(pos=(0, -11.5, 1.95), size=(26.4, 17.4, 4.1), inside=True, eye=(-4.5, 1.0, 0)), dict(pos=(-22.7, -8.3, 1.75), size=(19, 23.7, 3.7), inside=True), dict(pos=(-22.7, 12.6, 2.3), size=(19, 18.2, 4.8), inside=True, eye=(0, 0.4, 0)),
                    dict(pos=(22.7, -7.8, 1.75), size=(19, 24.7, 3.7), inside=True, eye=(-1.0, 0, 0)), dict(pos=(22.7, 13.1, 3.0), size=(19, 17.2, 6.2), inside=True, eye=(1.5, -2, 0)), dict(pos=(0, -6.5, 5.95), size=(18.4, 7.5, 3.5), inside=True)]

if __name__ == "__main__":
    if "--look" in sys.argv:
        from preview import flat_material, shoot
        i = sys.argv.index("--look")
        cam, aim = ([float(x) for x in sys.argv[i + k].split(",")] for k in (2, 3))
        obs, *thin = m.finish(look=True)
        fm = flat_material()
        for o in [*obs, *[t for t in thin if t]]:
            o.data.materials.clear()
            o.data.materials.append(fm)
            o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        shoot(sys.argv[i + 1], cam, aim, lens=float(sys.argv[i + 4]) if len(sys.argv) > i + 4 else 24, size=(1280, 720), spp=24, sky=0.0)
    else:
        m.finish()
