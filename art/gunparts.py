"""Shared weapon components in millimetres: x = width, y = towards the muzzle, z = up. Original designs for game props; no internals."""
import math
import bpy
import numpy as np
from modlib import *


def from_object(ob):
    me = ob.data
    get = lambda c, attr, n, t: (lambda a: (c.foreach_get(attr, a), a)[1])(np.empty(n, t))
    names = [m.name for m in me.materials]
    fm = get(me.polygons, "material_index", len(me.polygons), np.int32)
    ids = np.array([mat_id(n) for n in names], np.int32)
    L = len(me.loops)
    return Geo(get(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3), get(me.loops, "vertex_index", L, np.int32),
               get(me.polygons, "loop_total", len(me.polygons), np.int32), np.zeros((L, 2), np.float32), ids[np.clip(fm, 0, len(ids) - 1)], np.ones((L, 3), np.float32))


def cut(geo, *cutters, op="DIFFERENCE"):
    a = to_object(geo, "a", weighted=False)
    b = to_object(merge(cutters), "b", weighted=False)
    m = a.modifiers.new("b", "BOOLEAN")
    m.operation, m.object, m.solver, m.material_mode = op, b, "EXACT", "TRANSFER"
    m.use_self = len(cutters) > 1  # overlapping cutters make the solver drop the whole part otherwise
    apply_mods(a)
    g = from_object(a)
    for o in (a, b):
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(d)
    return g


def octa(w, h, c):
    return rect(w, h, c)


def shift(pts, dx=0, dz=0):
    return [(x + dx, z + dz) for x, z in pts]


def bar(section, y0, y1, mat, z=0, x=0, bevel=0.0, seg=1, side_bevel=False):
    """Extrude an (x, z) section along the barrel axis. Bevels only the end rims unless side_bevel is set."""
    return prism(section, y1 - y0, mat, (x, (y0 + y1) / 2, z), axis="y", bevel=bevel, seg=seg, side_bevel=side_bevel)


def slab2(outline, w, mat, x=0, bevel=1.2, seg=2):
    """Extrude a (y, z) side silhouette across the width."""
    return prism(outline, w, mat, (x, 0, 0), axis="x", bevel=bevel, seg=seg)


def rod(r, y0, y1, mat, z=0, x=0, seg=20, bevel=0.6, r2=None, bseg=2):
    """Round bar along the barrel axis."""
    return cyl(r, y1 - y0, mat, (x, (y0 + y1) / 2, z), (-90, 0, 0), seg=seg, r2=r2, bevel=bevel, bseg=bseg)


def turned(prof, mat, z=0, x=0, seg=24):
    """Lathe a (radius, y) profile along the barrel axis."""
    return lathe(prof, mat, (x, 0, z), (-90, 0, 0), seg=seg)


def pin(y, z, r=2.6, w=30, mat="darksteel", slot=True):
    """Cross pin with visible, slightly proud, slotted heads on both sides."""
    out = [cyl(r, w + 1.4, mat, (0, y, z), (0, 90, 0), seg=12, bevel=0.5)]
    if slot:
        out += [box((0.5, r * 1.3, 0.7), "void", (s * (w / 2 + 0.55), y, z), (25, 0, 0), bevel=0) for s in (-1, 1)]
    return merge(out)


def rail(y0, y1, z, mat="gunmetal", pitch=10.0):
    tooth = [(-7.6, 0), (7.6, 0), (10.6, 2.9), (8.3, 5.4), (-8.3, 5.4), (-10.6, 2.9)]
    n = max(1, int((y1 - y0) / pitch))
    parts = [bar([(-7.6, -4), (7.6, -4), (7.6, 2.2), (-7.6, 2.2)], y0, y1, mat, z)]
    parts += [bar(tooth, y0 + i * pitch, y0 + i * pitch + 5.3, mat, z) for i in range(n)]
    return merge(parts)


def slot_cutter(y0, y1, h, depth, mat, at, rot):
    """Rounded slot (stadium) pushed through the surface at an (x, z) point with a roll angle."""
    r = h / 2
    pts = [(y1 - r + r * math.cos(a), r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 7)]
    pts += [(y0 + r - r * math.cos(a), -r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 7)]
    return prism(pts, depth, mat, axis="x").at((at[0], 0, at[1]), (0, rot, 0))


def handguard(y0, y1, z, w=46, h=56, c=13, mat="gunmetal", slots=6, slot_h=8.5, gap=8, sides=(0, 45, -45, 90), wall_t=3.2):
    body = bar(octa(w, h, c), y0, y1, mat, z, bevel=1.4, seg=2)
    cuts = [bar(octa(w - 2 * wall_t, h - 2 * wall_t, c - 1), y0 - 5, y1 + 5, "void", z)]
    pitch = (y1 - y0 - 2 * gap) / slots
    for i in range(slots):
        a, b = y0 + gap + i * pitch + gap / 2, y0 + gap + (i + 1) * pitch - gap / 2
        for ang in sides:
            for s in ((-1, 1) if ang != 90 else (1,)):
                if ang == 0:
                    at, rot = (s * w / 2, z), 0
                elif ang == 90:
                    at, rot = (0, z - h / 2), 90
                else:
                    k = 1 if ang > 0 else -1
                    at, rot = (s * (w / 2 - c / 2), z + k * (h / 2 - c / 2)), -s * k * 45
                cuts.append(slot_cutter(a, b, slot_h, 12, mat, at, rot))
    return cut(body, *cuts)


def curved_mag(y, z0, z1, depth, w, curve, mat="polymer", lean=0.0, ribs=5, window=True):
    """Box magazine that follows an arc. curve: how far forward the bottom swings (mm)."""
    n = 9
    t = np.linspace(0, 1, n)
    path = [(0, y + lean * k * (z0 - z1) + curve * k * k, z0 + (z1 - z0) * k) for k in t]
    sec = rect(depth, w, 3.2)
    parts = [sweep(path, sec, mat, up=(1, 0, 0))]
    for i in range(ribs):
        k = 0.30 + 0.56 * i / max(ribs - 1, 1)
        p = (0, y + lean * k * (z0 - z1) + curve * k * k, z0 + (z1 - z0) * k)
        ang = math.degrees(math.atan2(lean * (z0 - z1) + 2 * curve * k, z0 - z1))
        parts.append(box((w + 2.2, depth * 0.72, 3.4), mat, p, (ang, 0, 0), bevel=1.1))
    bx = path[-1]
    ang = math.degrees(math.atan2(lean * (z0 - z1) + 2 * curve, z0 - z1))
    parts.append(box((w + 6, depth + 7, 10), mat, (0, bx[1], bx[2] + 2), (ang, 0, 0), bevel=2.6, seg=2))
    parts.append(box((w * 0.5, 9, 2), "darksteel", (0, bx[1], bx[2] - 3.5), (ang, 0, 0), bevel=0.6))
    top = path[0]
    parts.append(box((w * 0.42, depth * 0.72, 7), "brass", (0, top[1] + 2, top[2] + 2), bevel=3.2, seg=2))
    if window:
        for s in (-1, 1):
            k = 0.45
            p = (s * (w / 2 + 0.1), y + lean * k * (z0 - z1) + curve * k * k - depth * 0.30, z0 + (z1 - z0) * k)
            parts.append(box((1.2, 5.0, abs(z1 - z0) * 0.5), "lens", p, (math.degrees(math.atan2(2 * curve * k, z0 - z1)), 0, 0), bevel=0.5))
    return merge(parts)


def pistol_grip(y=0, z=16, length=104, rake=18, w=30, depth=46, mat="polymer", panel="grip"):
    """Raked grip with a palm swell, finger step and separate rubber panels."""
    r = math.tan(math.radians(rake))
    f = lambda k: depth * (0.50 + 0.04 * math.sin(k * 9))
    ks = np.linspace(0, 1, 9)
    front = [(y + f(k) - r * length * k + (3 if k < 0.08 else 0), z - length * k) for k in ks]
    back = [(y - depth * (0.50 + 0.13 * math.sin(k * math.pi)) - r * length * k + (7 * max(0, 0.12 - k) / 0.12), z - length * k) for k in ks]
    body = slab2(front + back[::-1], w, mat, bevel=8.5, seg=3)
    pan_f = [(p[0] - 7.5, p[1]) for p in front[2:8]]
    pan_b = [(p[0] + 7.5, p[1]) for p in back[2:8]]
    pan = slab2(pan_f + pan_b[::-1], w + 1.8, panel, bevel=1.6, seg=2)
    cap = box((w - 2, depth * 0.98, 5), mat, (0, y - r * length, z - length), (-4, 0, 0), bevel=2, seg=2)
    return merge([body, pan, cap])


def trigger_group(y=22, z=14, width=9, front=44, depth=34, mat="gunmetal"):
    guard = sweep(rounded([(0, front, z + 2), (0, front - 3, z - depth), (0, y - 30, z - depth - 1), (0, y - 36, z - 6)], 11, 5), rect(width, 3.2, 0.8), mat, up=(1, 0, 0))
    blade = sweep(rounded([(0, y - 8, z + 4), (0, y - 6, z - 8), (0, y - 10, z - 17), (0, y - 4, z - 25)], 9, 4), rect(3.6, 6.5, 0.9), "darksteel", up=(1, 0, 0))
    return merge([guard, blade])


def irons(y_rear, y_front, z, mat="gunmetal"):
    """Folding back-up sights; hidden in game when an optic is fitted."""
    out = []
    for y, front in ((y_rear, False), (y_front, True)):
        out.append(box((22, 20, 7), mat, (0, y, z + 3.5), bevel=1.4, seg=2))
        out.append(cyl(3.4, 25, "darksteel", (0, y - 5, z + 7), (0, 90, 0), seg=12, bevel=0.5))
        if front:
            out.append(box((9, 6, 30), mat, (0, y - 4, z + 18), bevel=1.2, taper=(0.72, 0.8)))
            for s in (-1, 1):
                out.append(sweep(rounded([(s * 4, y - 4, z + 18), (s * 9.5, y - 4, z + 27), (s * 8.5, y - 4, z + 41)], 5, 3), rect(5, 2.4, 0.5), mat, up=(0, 1, 0)))
            out.append(cyl(0.9, 9, "accent", (0, y - 4, z + 28.5), seg=8))
        else:
            out.append(box((11, 5, 18), mat, (0, y - 4, z + 14), bevel=1.2, taper=(0.8, 0.9)))
            ring = lathe([(4.2, -1.8), (7.6, -1.8), (7.6, 1.8), (4.2, 1.8), (4.2, -1.8)], mat, (0, y - 4, z + 33), (90, 0, 0), seg=20)
            out += [ring, box((5, 3.6, 9), mat, (0, y - 4, z + 23), bevel=0.8)]
            out.append(cyl(5, 5, "darksteel", (13, y - 4, z + 12), (0, 90, 0), seg=14, bevel=0.6))
    return merge(out)


def sling_loop(y, z, x=0, rot=0, r=9):
    a = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)[:-1]]
    return sweep([(0, p[0] * 1.5, p[1]) for p in a], circle(1.7, 6), "darksteel", loop=True, up=(1, 0, 0)).at((x, y, z), (0, 0, rot))


def screw(x, y, z, r=2.6, axis="x", mat="darksteel"):
    rot = dict(x=(0, 90 if x >= 0 else -90, 0), z=(0, 0, 0), y=(-90, 0, 0))[axis]
    head = cyl(r, 1.6, mat, seg=12, bevel=0.5)
    hexa = cyl(r * 0.52, 0.5, "void", (0, 0, 0.75), seg=6)
    return merge([head, hexa]).at((x, y, z), rot)


def muzzle_brake(y, z, r=11.5, length=54, ports=3, mat="darksteel", style="brake"):
    prof = [(0, y), (r * 0.8, y), (r, y + 2), (r, y + 8), (r * 0.84, y + 9.5), (r * 0.84, y + 12), (r, y + 13.5), (r, y + length - 3), (r - 2.2, y + length), (4.6, y + length), (4.6, y + length - 16), (0, y + length - 16)]
    body = turned(prof, mat, z, seg=24)
    cuts = []
    span = (length - 24) / ports
    for i in range(ports):
        a = y + 17 + i * span
        if style == "brake":
            cuts.append(box((r * 3, span * 0.5, r * 0.9), "void", (0, a + span * 0.25, z + 1), (14, 0, 0), bevel=0))
        else:
            cuts += [slot_cutter(y + 18, y + length - 6, 3.6, r * 1.2, "void", (math.cos(t) * r, z + math.sin(t) * r), -math.degrees(t)) for t in np.arange(6) * math.pi / 3]
            break
    return cut(body, *cuts)


def ejection_port(y0, y1, z, x, h=17):
    """Recessed port with a bolt face behind it, on the right side only. Returns (cutter, insert)."""
    c = (y0 + y1) / 2
    cutter = box((14, y1 - y0, h), "void", (x, c, z), bevel=3.5, axes="x", seg=2)
    bolt = merge([box((6, y1 - y0 - 3, h - 2), "steel", (x - 5.5, c, z), bevel=2, seg=2), cyl(4.5, 2, "darksteel", (x - 2.6, c + 12, z), (0, 90, 0), seg=12, bevel=0.6),
                  box((1.2, 3, h - 5), "void", (x - 2.4, c - 10, z), bevel=0)])
    lid = merge([box((2.2, y1 - y0 - 2, h * 0.8), "gunmetal", (x + 4.2, c, z - h / 2 - 4), (0, -28, 0), bevel=0.8),
                 cyl(1.8, y1 - y0 + 4, "darksteel", (x + 1.2, c, z - h / 2 - 0.5), (90, 0, 0), seg=8)])
    return cutter, bolt, lid


def grooves(y0, y1, n, z, x, h, lean=0, mat="void", w=2.0, proud=0.15):
    """Row of finger serrations on both sides."""
    return merge([box((1.0, w, h), mat, (s * (x + proud - 0.5), y, z), (lean, 0, 0), bevel=0.3) for y in np.linspace(y0, y1, n) for s in (-1, 1)])


def holes(y0, y1, n, z, r, w, rows=(0,)):
    """Through-drilled lightening holes for cut()."""
    return [cyl(r, w, "void", (0, y, z + dz), (0, 90, 0), seg=12) for y in np.linspace(y0, y1, n) for dz in rows]


def fluted(r, y0, y1, z, mat="darksteel", flutes=6, depth=2.2, seg=24):
    """Barrel with milled flutes."""
    b = rod(r, y0, y1, mat, z, seg=seg, bevel=1)
    return cut(b, *[slot_cutter(y0 + 14, y1 - 14, r * 0.55, depth * 2, mat, (math.cos(t) * r, z + math.sin(t) * r), -math.degrees(t)) for t in np.arange(flutes) * 2 * math.pi / flutes])


def shell(y, z, x, r=9.6, h=58, mat="accent"):
    """Shotgun cartridge standing upright."""
    return merge([cyl(r, h * 0.74, mat, (x, y, z + h * 0.12), seg=14, bevel=1.4), cyl(r + 0.5, h * 0.26, "brass", (x, y, z - h * 0.37), seg=14, bevel=0.8)])
