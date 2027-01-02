"""The two factions' infantry and their first-person arms.
Run: /opt/bpy/bin/python art/soldier.py vesper|halcyon [--look] [--arms]"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(__file__))
from human import *
import bakelib as bl
from scipy.spatial import ConvexHull

OUT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "characters")
CACHE = os.path.join(os.path.dirname(__file__), ".cache")

# base, roughness, metallic, wear colour, wear, bump, bump scale, camo mask
CLOTH = {
    "camo_v": (((0.115, 0.130, 0.140), (0.060, 0.072, 0.082), (0.140, 0.154, 0.156), (0.030, 0.036, 0.042)), 0.88, 0.0, (0.25, 0.26, 0.26), 0.35, 0.5, 900, 0),
    "cord_v": ((0.072, 0.080, 0.086), 0.82, 0.0, (0.20, 0.21, 0.21), 0.55, 0.6, 1100, 0),
    "web_v": ((0.040, 0.045, 0.050), 0.86, 0.0, (0.14, 0.15, 0.15), 0.5, 0.7, 1400, 0),
    "shell_v": ((0.085, 0.096, 0.105), 0.62, 0.0, (0.24, 0.25, 0.26), 0.8, 0.25, 900, 0),
    "camo_h": (((0.078, 0.068, 0.056), (0.040, 0.036, 0.032), (0.105, 0.090, 0.068), (0.022, 0.020, 0.019)), 0.9, 0.0, (0.20, 0.18, 0.15), 0.35, 0.5, 900, 0),
    "cord_h": ((0.040, 0.037, 0.034), 0.80, 0.0, (0.15, 0.14, 0.12), 0.55, 0.6, 1100, 0),
    "web_h": ((0.026, 0.025, 0.024), 0.84, 0.0, (0.11, 0.10, 0.09), 0.5, 0.7, 1400, 0),
    "shell_h": ((0.050, 0.046, 0.042), 0.50, 0.0, (0.22, 0.20, 0.18), 0.9, 0.25, 900, 0),
    "knit": ((0.030, 0.032, 0.034), 0.92, 0.0, (0.07, 0.07, 0.07), 0.2, 0.9, 700, 0),
    "glove": ((0.036, 0.036, 0.037), 0.74, 0.0, (0.12, 0.12, 0.11), 0.5, 0.6, 900, 0),
    "glove_v": ((0.034, 0.039, 0.044), 0.84, 0.0, (0.11, 0.12, 0.13), 0.5, 0.7, 1300, 0),
    "glove_h": ((0.046, 0.034, 0.023), 0.84, 0.0, (0.14, 0.11, 0.08), 0.5, 0.7, 1300, 0),
    "palm_v": ((0.024, 0.026, 0.029), 0.54, 0.0, (0.11, 0.11, 0.12), 0.8, 0.6, 420, 0),
    "palm_h": ((0.022, 0.020, 0.019), 0.54, 0.0, (0.11, 0.10, 0.09), 0.8, 0.6, 420, 0),
    "guard_v": ((0.088, 0.096, 0.104), 0.44, 0.0, (0.20, 0.21, 0.22), 0.8, 0.12, 900, 0),
    "guard_h": ((0.120, 0.096, 0.064), 0.44, 0.0, (0.24, 0.21, 0.16), 0.8, 0.12, 900, 0),
    "leather": ((0.050, 0.038, 0.030), 0.55, 0.0, (0.17, 0.13, 0.10), 0.8, 0.5, 500, 0),
    "rust": ((0.30, 0.050, 0.026), 0.78, 0.0, (0.40, 0.14, 0.09), 0.5, 0.5, 1100, 0),
    "teal": ((0.13, 0.26, 0.32), 0.78, 0.0, (0.3, 0.4, 0.42), 0.4, 0.5, 1100, 0),
    "visor": ((0.012, 0.014, 0.018), 0.08, 0.6, (0.05, 0.05, 0.05), 0.0, 0.0, 100, 0),
    "amber": ((0.22, 0.060, 0.012), 0.07, 0.7, (0.3, 0.1, 0.03), 0.0, 0.0, 100, 0),
}


def man(heavy=0.55):
    return Human({"macrodetails/caucasian-male-young": 1.0, "macrodetails/universal-male-young-maxmuscle-averageweight": heavy})


def clothes(h, mat):
    """Jacket and trousers, simulated once and cached (the cache is only a speed-up)."""
    os.makedirs(CACHE, exist_ok=True)
    f = f"{CACHE}/fatigues.npz"
    if not os.path.exists(f):
        head, hands = h.w("head", "neck_01"), h.w("hand_*", "index*", "middle*", "ring*", "pinky*", "thumb*")
        legs, arms, z = h.w("thigh*", "calf*", "foot*", "ball*"), h.w("upperarm*", "lowerarm*"), h.co[:, 2]
        waist, ankle = h.j("spine_01")[2], h.j("foot_l")[2]
        soft = from_faces(relax(h.co, h.faces, 30, hold=(hands > 0.3) | (head > 0.3) | (legs > 0.5)), h.faces, mat)
        cl = lambda x: np.clip(x, 0, 1)
        pin = cl(cl((head - 0.15) * 3) + cl((hands - 0.2) * 3) + cl((waist - 0.13 - z) / 0.03))
        jac = garment(h, (head < 0.5) & (hands < 0.5) & (legs < 0.6) & (z > waist - 0.17) & ((arms > 0.5) | (z > waist - 0.17)), mat, loose=0.026 + 0.010 * (arms > 0.5), grow=0.12, frames=40, pin=pin, smooth=18, bend=0.8, colliders=soft)
        pin = cl(cl((z - waist) / 0.04) + cl((ankle + 0.075 - z) / 0.03))
        tro = garment(h, (z < waist + 0.05) & (hands < 0.01) & (arms < 0.01) & (z > ankle + 0.03), mat, loose=0.024 + 0.016 * cl((0.85 - z) / 0.2), grow=0.13, frames=40, pin=pin, smooth=18, bend=0.8, colliders=from_faces(relax(h.co, h.faces, 12), h.faces, mat))
        np.savez(f, **{k + n: getattr(g, n) for k, g in (("j", jac), ("t", tro)) for n in ("co", "li", "fs")})
    d = np.load(f)
    return [from_faces(d[k + "co"], np.split(d[k + "li"], np.cumsum(d[k + "fs"])[:-1]), mat) for k in "jt"]


def strap(wrap, a0, a1, z0, z1, h, d, mat, n=None, lift=0.0):
    """Band between two angles (degrees) that follows the body."""
    n = n or max(3, int(abs(a1 - a0) / 11))
    sec = [(-h / 2, 0), (-h / 2, d), (h / 2, d), (h / 2, 0)]
    closed = abs(a1 - a0) >= 359
    path = []
    A, F, R = np.array(wrap.axis), np.array(wrap.f), np.array(wrap.r)
    for i in range(n if closed else n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        z = z0 + (z1 - z0) * i / n
        path.append((t, z))
    co, faces = [], []
    for t, z in path:
        for dz, out in sec:
            co.append(np.array(wrap.a) + (F * math.cos(t) + R * math.sin(t)) * (float(wrap.radius(t, np.clip(z + dz, 0, wrap.len))) + out + lift) + A * (z + dz))
    m = len(path)
    for i in range(m if closed else m - 1):
        for k in range(3 if not closed else 3):
            a, b = i * 4 + k, ((i + 1) % m) * 4 + k
            faces.append([a, b, b + 1, a + 1])
    if not closed:
        faces += [[0, 1, 2, 3], [(m - 1) * 4 + k for k in (3, 2, 1, 0)]]
    g = from_faces(co, faces, mat)
    c = g.co[g.li[:4]]
    ctr = np.array(wrap.a) + A * path[0][1]
    f0 = faces[1]
    nrm = np.cross(g.co[f0[1]] - g.co[f0[0]], g.co[f0[2]] - g.co[f0[0]])
    if np.dot(nrm, g.co[f0].mean(0) - ctr) < 0:
        g.flip()
    return g


def plate(w, h, d, mat, c=0.05, bevel=0.008):
    """Plate-bag outline with cut upper corners, back face at y = 0."""
    o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - c * 1.3), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c * 1.3)]
    return densify(prism(o, d, mat, (0, d / 2, 0), axis="y", bevel=bevel, seg=2), 0.07)


def pouch(w, h, d, mat, flap=True, web="web_v"):
    p = [gear(w, h, d, mat, 0.007, 1)]
    if flap:
        p += [box((w * 1.04, d * 0.5, h * 0.32), mat, (0, d * 0.82, h * 0.33), bevel=0.005), box((w * 0.28, 0.006, h * 0.40), web, (0, d * 1.10, h * 0.16), bevel=0)]
    return merge(p)


def mag_pouch(mat, web):
    return merge([gear(0.072, 0.125, 0.032, mat, 0.006, 1), box((0.058, 0.023, 0.075), "polymer", (0, 0.017, 0.07), bevel=0.004), box((0.064, 0.029, 0.012), "polymer", (0, 0.017, 0.106), bevel=0.004), box((0.018, 0.004, 0.10), web, (0, 0.036, 0.01), bevel=0), box((0.074, 0.004, 0.018), web, (0, 0.034, -0.03), bevel=0)])


def head_dome(h, offset, elmin, mat, nt=32, ne=9, thick=0.012, inner="void", c=None):
    """Helmet shell fitted to the skull: convex hull of the head, smoothed, offset and cut along elmin(azimuth deg)."""
    pts = h.co[(h.w("head") > 0.5) & (h.co[:, 2] > h.j("head")[2] + 0.015)]
    hull = ConvexHull(pts)
    bvh = BVHTree.FromPolygons(pts.tolist(), hull.simplices.tolist())
    c = np.array([0, pts[:, 1].mean() + 0.006, h.j("head")[2] + 0.055]) if c is None else c
    az, K = np.linspace(0, 360, nt, endpoint=False), np.linspace(0, 1, ne)
    R = np.zeros((ne, nt))
    EL = np.zeros((ne, nt))
    for j, a in enumerate(az):
        lo = elmin(a if a <= 180 else a - 360)
        for i, k in enumerate(K):
            el = math.radians(lo + (88 - lo) * k)
            d = Vector((math.sin(math.radians(a)) * math.cos(el), -math.cos(math.radians(a)) * math.cos(el), math.sin(el)))
            hit = bvh.ray_cast(Vector(c) + d * 0.5, -d, 0.5)
            R[i, j], EL[i, j] = (hit[0] - Vector(c)).length if hit[0] else 0.1, el
    for _ in range(4):
        R = (2 * R + np.roll(R, 1, 1) + np.roll(R, -1, 1) + np.pad(R, ((1, 0), (0, 0)), "edge")[:-1] + np.pad(R, ((0, 1), (0, 0)), "edge")[1:]) / 6
    dirs = np.stack([np.sin(np.radians(az))[None] * np.cos(EL), -np.cos(np.radians(az))[None] * np.cos(EL), np.sin(EL)], -1)
    out = (c + dirs * (R + offset)[..., None]).reshape(-1, 3)
    ins = (c + dirs * (R + offset - thick)[..., None]).reshape(-1, 3)
    top = len(out)
    f = [[i * nt + j, i * nt + (j + 1) % nt, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j] for i in range(ne - 1) for j in range(nt)]
    f += [[(ne - 1) * nt + j, (ne - 1) * nt + (j + 1) % nt, top] for j in range(nt)]
    cap = c + np.array([0, 0, 1]) * (R[-1].mean() + offset)
    shell_ = from_faces(np.vstack([out, cap]), f, mat)
    rim = [[j, j + nt, (j + 1) % nt + nt, (j + 1) % nt] for j in range(nt)]
    edge = from_faces(np.vstack([out[:nt], ins[:nt]]), rim, mat)
    lining = from_faces(ins[: nt * 3], [[i * nt + j, (i + 1) * nt + j, (i + 1) * nt + (j + 1) % nt, i * nt + (j + 1) % nt] for i in range(2) for j in range(nt)], inner)
    at = lambda a, el, lift=0.0: c + np.array([math.sin(math.radians(a)) * math.cos(math.radians(el)), -math.cos(math.radians(a)) * math.cos(math.radians(el)), math.sin(math.radians(el))]) * (np.interp(el, np.degrees(EL[:, int(round(a / 360 * nt)) % nt]), R[:, int(round(a / 360 * nt)) % nt]) + offset + lift)
    return merge([shell_, edge, lining]), at


def hull_geo(pts, mat):
    c = ConvexHull(pts)
    ctr = pts.mean(0)
    f = [t if np.dot(np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]]), pts[t].mean(0) - ctr) > 0 else t[::-1] for t in c.simplices]
    return from_faces(pts, [list(map(int, t)) for t in f], mat)


def loft(w, mat):
    """Closed tube through a Wrap surface."""
    A, F, R = np.array(w.axis), np.array(w.f), np.array(w.r)
    t = 2 * math.pi * np.arange(w.nt) / w.nt
    co = [np.array(w.a) + A * (w.len * i / (w.nz - 1)) + (F * math.cos(a) + R * math.sin(a)) * w.R[i, k] for i in range(w.nz) for k, a in enumerate(t)]
    f = [[i * w.nt + k, i * w.nt + (k + 1) % w.nt, (i + 1) * w.nt + (k + 1) % w.nt, (i + 1) * w.nt + k] for i in range(w.nz - 1) for k in range(w.nt)]
    f += [list(range(w.nt))[::-1], list(range((w.nz - 1) * w.nt, w.nz * w.nt))]
    return from_faces(co, f, mat)


def solid_union(geos, voxel, smooth):
    """Fuse overlapping solids into one smooth skin (voxel remesh), for moulded or padded shapes."""
    ob = to_object(merge(geos), "u", weighted=False)
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = 0.5, smooth
    apply_mods(ob)
    g = mesh_geo(ob)
    bpy.data.objects.remove(ob)
    g.fm[:] = geos[0].fm[0]
    return g


def boots(h, sk, mat, sole="rubber"):
    for s in ("l", "r"):
        sg = 1 if s == "l" else -1
        m = (np.sign(h.co[:, 0]) == sg) & (h.co[:, 2] < 0.27)
        foot, _ = h.region(m & (h.co[:, 2] < 0.125), mat, 0.009, 0)
        calf, _ = h.region(m & (h.co[:, 2] > 0.05), mat, 0.013, 6)
        ft = Wrap([calf], (h.j("foot_" + s)[0], h.j("foot_" + s)[1] + 0.008, 0.085), (h.j("foot_" + s)[0] - sg * 0.012, h.j("foot_" + s)[1] + 0.006, 0.262), 0.25, 30, 12, 2)
        g = solid_union([hull_geo(foot.co, mat), loft(ft, mat)], 0.0055, 10)
        g.co[:, 2] = np.maximum(g.co[:, 2], 0.024)
        pts = g.co[g.co[:, 2] < 0.05][:, :2]
        hull = pts[ConvexHull(pts).vertices]
        c = hull.mean(0)
        hull = c + (hull - c) * 1.05
        hull = hull[np.r_[True, np.linalg.norm(np.diff(hull, axis=0), axis=1) > 0.006]]
        parts = [prism([tuple(p) for p in hull], 0.020, sole, (0, 0, 0.026), axis="z", bevel=0.004)]
        for keep in (hull[:, 1] < c[1] + 0.01, hull[:, 1] > c[1] + 0.045):  # forefoot and heel lugs, instep left clear
            seg = hull[keep]
            parts.append(prism([tuple(c + (p - c) * 0.97) for p in seg], 0.018, sole, (0, 0, 0.009), axis="z", bevel=0.003))
        low_g = decimate(g, 520)
        sk.add(low_g, "boot" + s, hi=g, only=["calf_" + s, "foot_" + s, "ball_" + s])
        sk.add(merge(parts), "sole" + s, only=["foot_" + s, "ball_" + s])
        w = Wrap([g], (h.j("foot_" + s)[0], h.j("foot_" + s)[1] - 0.005, 0.10), (h.j("foot_" + s)[0] - sg * 0.012, h.j("foot_" + s)[1] - 0.01, 0.27), 0.25, 36, 10, 1)
        laces = [strap(w, -26, 26, 0.018 + i * 0.024, 0.018 + i * 0.024, 0.007, 0.006, "web_v", 4) for i in range(6)]
        laces.append(strap(w, 0, 360, 0.160, 0.160, 0.018, 0.010, mat, 18))
        sk.add(merge(laces), "lace" + s, only=["calf_" + s, "foot_" + s])


def hands(h, sk, fac, tris):
    for s in ("l", "r"):
        hm = h.w("hand_" + s, *[f"{f}_0{i}_{s}" for f in ("index", "middle", "ring", "pinky", "thumb") for i in (1, 2, 3)])
        g, _ = h.region((hm > 0.35), "glove_v" if fac == "vesper" else "glove_h", 0.0022, 2)
        sk.add(decimate(g, tris), "glove" + s, hi=g, only=["hand_" + s, "lowerarm_" + s, "index*", "middle*", "ring*", "pinky*", "thumb*"])
        # knuckle guard and wrist strap, in the hand's own frame
        o, k = h.j("hand_" + s), h.j("middle_01_" + s)
        y = k - o
        y /= np.linalg.norm(y)
        x = h.j("index_01_" + s) - h.j("pinky_01_" + s)
        x -= y * x.dot(y)
        x /= np.linalg.norm(x)
        z = np.cross(x, y) * (-1 if s == "r" else 1)  # back of the hand
        frame = lambda g_, at: g_.map(lambda c: at + np.outer(c[:, 0], x) + np.outer(c[:, 1], y) + np.outer(c[:, 2], z))
        def guard(c, size, n):
            p = frame(box(size, "polymer", bevel=min(size) * 0.45, seg=2), c)
            if np.linalg.det(np.stack([x, y, z])) < 0:
                p.flip()
            return p
        sk.add(merge([guard(k - y * 0.006 + z * 0.0135, (0.078, 0.026, 0.008), 0), guard(o + y * 0.045 + z * 0.0165, (0.050, 0.036, 0.004), 0)]), "knuckle" + s, bones={"hand_" + s: 1})
        e = h.j("lowerarm_" + s)
        arm = h.region(h.w("lowerarm_" + s, "hand_" + s) > 0.5, "glove", 0.004)[0]
        w = Wrap([arm], o + (o - e) * -0.16, o + (o - e) * 0.06, 0.12, 24, 8, 1, front=tuple(z))
        sk.add(strap(w, 0, 360, 0.030, 0.030, 0.028, 0.004, "web_v" if fac == "vesper" else "web_h", 20), "cuff" + s, only=["hand_" + s, "lowerarm_" + s])


def torso_wrap(h):
    arms, head, legs = h.w("upperarm*", "lowerarm*", "hand*"), h.w("head"), h.w("thigh*", "calf*")
    g, _ = h.region((arms < 0.35) & (head < 0.5) & (legs < 0.55), "web_v", 0.030, 20)
    return Wrap([g], (0, 0.0, 0.90), (0, 0.0, 1.52), 0.5, 72, 40, 3), g


def vest(h, sk, fac):
    v = fac == "vesper"
    cord, web, acc = ("cord_v", "web_v", "teal") if v else ("cord_h", "web_h", "rust")
    w, torso = torso_wrap(h)
    Z = lambda z: z - 0.90
    solid = lambda g, n, z=1.2: sk.add(g, n, bones={"spine_03": 0.65, "spine_02": 0.35} if z > 1.12 else {"spine_01": 0.5, "pelvis": 0.5})
    front = [w(plate(0.27, 0.335, 0.034, cord), 0, Z(1.235)), w(plate(0.27, 0.36, 0.034, cord), 180, Z(1.245))]
    front += [w(gear(0.235, 0.006, 0.004, web), a, Z(z), lift=0.033) for a in (0, 180) for z in (1.30, 1.335)]
    for s in (-1, 1):
        front += [strap(w, s * 44, s * 136, Z(1.165), Z(1.165), 0.125, 0.016, cord, 8)] + [strap(w, s * 46, s * 134, Z(z), Z(z), 0.018, 0.005, web, 8, lift=0.0155) for z in (1.125, 1.165, 1.205)]
    for i, a in enumerate((-27, 0, 27)):
        front.append(w(mag_pouch(cord, web), a, Z(1.135), stiff=True, lift=0.030))
    front.append(w(pouch(0.17, 0.085, 0.022, cord, web=web), 0, Z(1.345), lift=0.030))
    front.append(w(box((0.052, 0.003, 0.03), acc, (0, 0.0015, 0), bevel=0.001), 9, Z(1.352), lift=0.057))
    side = 78
    radio = merge([gear(0.058, 0.155, 0.036, cord, 0.006), box((0.046, 0.026, 0.05), "polymer", (0, 0.018, 0.095), bevel=0.005, seg=2), cyl(0.006, 0.02, "darksteel", (0.012, 0.018, 0.127), seg=10, bevel=0.001), cyl(0.0035, 0.19, "polymer", (-0.014, 0.018, 0.21), seg=6)])
    front += [w(radio, side, Z(1.175), stiff=True, lift=0.012), w(pouch(0.10, 0.115, 0.048, cord, web=web), -side, Z(1.16), stiff=True, lift=0.012)]
    if v:
        pack = merge([box((0.225, 0.075, 0.33), cord, (0, 0.037, 0), bevel=0.022, seg=2, taper=(0.86, 0.8)), box((0.17, 0.035, 0.15), cord, (0, 0.082, -0.075), bevel=0.014, seg=2), box((0.20, 0.020, 0.07), cord, (0, 0.066, 0.125), (8, 0, 0), bevel=0.009, seg=2), *[box((0.018, 0.005, 0.27), web, (x, 0.078, 0.01), (4, 0, 0), bevel=0.0015) for x in (-0.096, 0.096)]])
        front.append(w(pack, 180, Z(1.235), stiff=True, lift=0.012))
    else:
        front += [w(box((0.13, 0.07, 0.30), cord, (0, 0.035, 0), bevel=0.02, seg=2), 180 + a, Z(1.22), stiff=True, lift=0.030) for a in (-24, 24)]
        front += [w(cyl(0.030, 0.25, "shell_h", (0, 0.10, 0), seg=14, bevel=0.01, bseg=2), 180 + a, Z(1.23), stiff=True, lift=0.030) for a in (-22, 22)]
    solid(merge(front), "vest")
    # shoulder straps follow the trapezius
    tb = BVHTree.FromPolygons(torso.co.tolist(), faces_of(torso))
    for s in (-1, 1):
        path = []
        for y in np.linspace(-0.125, 0.150, 11):
            x = s * (0.088 + 0.012 * math.cos(y * 12))
            hit = tb.ray_cast(Vector((x, y, 1.9)), Vector((0, 0, -1)))
            path.append((x, y, min(hit[0].z if hit[0] else 1.38, 1.50) - 0.004))
        path[0], path[-1] = (path[0][0], path[0][1] - 0.022, 1.375), (path[-1][0], path[-1][1] + 0.015, 1.37)
        sk.add(sweep(path, rect(0.056, 0.016, 0.005), cord, up=(0, 0, 1)), f"sstrap{s}", only=["spine_03", "clavicle*"])
        if not v:
            sh = h.j("upperarm_l" if s > 0 else "upperarm_r")
            pad = head_pad(sh, s, "shell_h")
            sk.add(pad, f"pauldron{s}", bones={"upperarm_l" if s > 0 else "upperarm_r": 0.75, "clavicle_l" if s > 0 else "clavicle_r": 0.25})
    belt = [strap(w, 0, 360, Z(0.985), Z(0.985), 0.045, 0.012, web, 36), w(box((0.052, 0.010, 0.042), "darksteel", (0, 0.005, 0), bevel=0.003), 0, Z(0.985), lift=0.012)]
    for a, ww, hh, dd in ((58, 0.085, 0.10, 0.045), (100, 0.10, 0.12, 0.055), (140, 0.075, 0.085, 0.04), (-62, 0.07, 0.10, 0.04), (-128, 0.11, 0.13, 0.05)):
        belt.append(w(pouch(ww, hh, dd, cord, web=web), a, Z(0.955), stiff=True, lift=0.006))
    belt += [w(merge([blob((0.05, 0.05, 0.062), "cord_v" if v else "shell_h", (0, 0.03, 0), e=(0.9, 0.85), seg=(12, 8)), cyl(0.009, 0.02, "darksteel", (0, 0.03, 0.036), seg=10)]), a, Z(0.955), stiff=True, lift=0.006) for a in (34, -38)]
    sk.add(merge(belt), "belt", bones={"pelvis": 0.8, "spine_01": 0.2})


def head_pad(sh, s, mat):
    """Curved shoulder plate."""
    g = densify(prism([(-0.085, -0.10), (0.085, -0.10), (0.075, 0.07), (0.04, 0.095), (-0.04, 0.095), (-0.075, 0.07)], 0.014, mat, axis="x", bevel=0.005, seg=1), 0.05)
    rib = box((0.006, 0.12, 0.012), mat, (0.010, 0, -0.03), bevel=0.003)
    g = merge([g, rib, rib.at((0, 0, -0.03))])

    def bend(c):
        t, r = c[:, 1] / 0.085, 0.085 + c[:, 0]
        up = np.clip((c[:, 2] - 0.03) / 0.07, 0, 1.3)
        x = np.cos(t) * r * np.cos(up * 0.9) + 0.0
        return np.stack([x - 0.010, np.sin(t) * r, c[:, 2] - 0.02 * up], 1)
    g.map(bend)
    g = g.at((0, 0, 0), (0, -36, 0))
    if s < 0:
        g.co[:, 0] *= -1
        g.flip()
    g.co += np.asarray(sh + np.array([s * 0.018, 0.004, -0.035]), np.float32)
    return g


def legs_gear(h, sk, fac):
    v = fac == "vesper"
    cord, web, hard = ("cord_v", "web_v", "shell_v") if v else ("cord_h", "web_h", "shell_h")
    jac, tro = clothes(h, "camo_v")
    for s in ("l", "r"):
        sg = 1 if s == "l" else -1
        keep = tro.co[:, 0] * sg > 0.0
        f = [x for x in faces_of(tro) if keep[x].all()]
        leg = from_faces(tro.co, f, "web_v")
        knee, hip, foot = h.j("calf_" + s), h.j("thigh_" + s), h.j("foot_" + s)
        k = Wrap([leg], knee + (hip - knee) * 0.30, knee + (foot - knee) * 0.30, 0.3, 48, 16, 2)
        mid = k.len / 2
        pad = merge([densify(prism([(-0.062, -0.05), (-0.035, -0.088), (0.035, -0.088), (0.062, -0.05), (0.062, 0.055), (0.035, 0.085), (-0.035, 0.085), (-0.062, 0.055)], 0.018, hard, (0, 0.009, 0), axis="y", bevel=0.006, seg=2), 0.05), densify(prism([(-0.040, -0.035), (-0.022, -0.06), (0.022, -0.06), (0.040, -0.035), (0.040, 0.035), (0.022, 0.055), (-0.022, 0.055), (-0.040, 0.035)], 0.012, "rubber" if v else hard, (0, 0.022, 0), axis="y", bevel=0.005, seg=2), 0.05)])
        pad.co[:, 2] *= -1  # wrap axis points down the leg
        pad.flip()
        sk.add(merge([k(pad, 0, mid, lift=0.002)]), "knee" + s, bones={"calf_" + s: 0.55, "thigh_" + s: 0.45})
        sk.add(merge([strap(k, 0, 360, mid - 0.055, mid - 0.055, 0.022, 0.005, web, 20), strap(k, 0, 360, mid + 0.060, mid + 0.060, 0.022, 0.005, web, 20)]), "kstrap" + s, only=["calf_" + s, "thigh_" + s])
        t = Wrap([leg], hip, knee, 0.3, 48, 20, 2)
        if s == "r":
            hol = merge([gear(0.070, 0.15, 0.036, "polymer", 0.008), box((0.040, 0.028, 0.085), "polymer", (0.012, 0.020, -0.105), (0, 18, 0), bevel=0.008, seg=2), box((0.016, 0.030, 0.045), "darksteel", (-0.022, 0.018, -0.088), bevel=0.003)])
            hol.co[:, 2] *= 1
            sk.add(merge([t(hol, -95, 0.145, stiff=True, lift=0.004), strap(t, 0, 360, 0.10, 0.10, 0.026, 0.005, web, 22), strap(t, 0, 360, 0.185, 0.185, 0.026, 0.005, web, 22)]), "holster", only=["thigh_r"])
        else:
            sk.add(merge([t(pouch(0.13, 0.16, 0.035, cord, web=web).at(rot=(0, 180, 0)), 92, 0.16, stiff=True, lift=0.002), strap(t, 0, 360, 0.13, 0.13, 0.022, 0.005, web, 22)]), "cargo", only=["thigh_l"])


def head_gear(h, sk, fac):
    v = fac == "vesper"
    cord, web, hard = ("cord_v", "web_v", "shell_v") if v else ("cord_h", "web_h", "shell_h")
    hw = h.w("head", "neck_01")
    g, _ = h.region(hw > 0.35, "knit", 0.0035, 4)
    g.co = relax(g.co, faces_of(g), 14, hold=np.zeros(len(g.co), bool)).astype(np.float32)
    sk.add(decimate(g, 640), "balaclava", hi=g, only=["head", "neck_01", "spine_03"])
    # gaiter: soft roll around the neck
    n0 = h.j("neck_01")
    nw = Wrap([g], n0 + np.array([0, -0.004, -0.03]), n0 + np.array([0, -0.022, 0.075]), 0.25, 36, 8, 2)
    sk.add(merge([strap(nw, 0, 360, z, z, 0.030, 0.012 - 0.002 * i, "knit" if v else cord, 22) for i, z in enumerate((0.012, 0.036, 0.060))]), "gaiter", only=["neck_01", "spine_03", "head"])
    top = h.j("head")[2]
    hx = Wrap([g], (0, h.j("head")[1] + 0.005, top - 0.045), (0, h.j("head")[1] + 0.005, top + 0.125), 0.25, 60, 24, 2)
    E = top + 0.045 - (top - 0.045)  # eye line inside the wrap
    parts = []
    if v:
        dome, at = head_dome(h, 0.021, lambda a: 20 if abs(a) < 48 else (20 + (abs(a) - 48) * 0.05 if abs(a) < 112 else max(-20, 23 - (abs(a) - 112) * 0.95)), hard)
        parts.append(dome)
        parts += [hx(densify(box((0.092, 0.012, 0.016), "polymer", (0, 0.006, 0), bevel=0.003), 0.03), s * 88, E + 0.070, lift=0.030) for s in (-1, 1)]
        parts += [hx(box((0.036, 0.016, 0.040), "polymer", (0, 0.008, 0), bevel=0.004, seg=2), 0, E + 0.062, stiff=True, lift=0.024), hx(box((0.020, 0.020, 0.014), "darksteel", (0, 0.022, 0.004), bevel=0.003), 0, E + 0.062, stiff=True, lift=0.024)]
        lens = densify(prism([(-0.072, -0.021), (-0.040, -0.026), (-0.010, -0.014), (0.010, -0.014), (0.040, -0.026), (0.072, -0.021), (0.074, 0.018), (-0.074, 0.018)], 0.005, "visor", (0, 0.0025, 0), axis="y", bevel=0.0015), 0.02)
        parts += [hx(lens, 0, E, lift=0.011), hx(densify(box((0.150, 0.007, 0.007), "polymer", (0, 0.0035, 0.021), bevel=0.002), 0.02), 0, E, lift=0.010), strap(hx, 62, 298, E + 0.004, E + 0.008, 0.016, 0.004, web, 20, lift=0.001)]
        for s in (-1, 1):
            parts.append(hx(merge([cyl(0.036, 0.030, cord, (0, 0.018, 0), (-90, 0, 0), seg=18, bevel=0.008, bseg=2), cyl(0.026, 0.010, "polymer", (0, 0.037, 0), (-90, 0, 0), seg=18, bevel=0.003), box((0.018, 0.006, 0.018), "teal", (0, 0.043, 0), bevel=0.002)]), s * 97, E - 0.012, stiff=True, lift=-0.004))
        m = [hx(box((0.001,) * 3, "polymer", bevel=0), a, E - z, stiff=True, lift=l).co.mean(0) for a, z, l in ((88, 0.03, 0.022), (60, 0.052, 0.020), (32, 0.060, 0.020), (14, 0.060, 0.018))]
        parts += [sweep([tuple(p) for p in m], circle(0.0028, 6), "polymer"), blob((0.022, 0.016, 0.014), "rubber", tuple(m[-1]), e=(0.8, 0.8), seg=(8, 6))]
        parts += [strap(hx, s * 20, s * 92, E - 0.078, E - 0.040, 0.012, 0.004, web, 8, lift=0.003) for s in (-1, 1)]
    else:
        dome, at = head_dome(h, 0.024, lambda a: 21 if abs(a) < 40 else max(-26, 21 - (abs(a) - 40) * 0.75), hard)
        parts.append(dome)
        brow = strap(hx, -62, 62, E + 0.040, E + 0.040, 0.016, 0.014, hard, 14, lift=0.022)
        parts += [brow, hx(box((0.045, 0.014, 0.05), hard, (0, 0.006, 0), bevel=0.005, seg=2), 0, E + 0.082, stiff=True, lift=0.020), hx(box((0.010, 0.006, 0.040), "rust", (0, 0.014, 0), bevel=0.002), 0, E + 0.082, stiff=True, lift=0.020)]
        visor = strap(hx, -58, 58, E + 0.004, E + 0.004, 0.048, 0.006, "amber", 16, lift=0.014)
        frame = merge([strap(hx, -62, 62, E + z, E + z, 0.008, 0.014, "rubber", 16, lift=0.010) for z in (-0.024, 0.030)] + [strap(hx, s * 56, s * 66, E + 0.003, E + 0.003, 0.055, 0.014, "rubber", 2, lift=0.009) for s in (-1, 1)])
        mask = hx(densify(prism([(-0.052, -0.045), (-0.030, -0.062), (0.030, -0.062), (0.052, -0.045), (0.056, 0.010), (0.022, 0.030), (-0.022, 0.030), (-0.056, 0.010)], 0.030, "rubber", (0, 0.012, 0), axis="y", bevel=0.010, seg=2), 0.03), 0, E - 0.055, lift=0.006)
        can = lambda: merge([cyl(0.030, 0.034, "shell_h", (0, 0, 0), seg=20, bevel=0.005, bseg=2), cyl(0.031, 0.006, "rust", (0, 0, 0.004), seg=20), cyl(0.022, 0.006, "darksteel", (0, 0, 0.018), seg=16, bevel=0.002), *[cyl(0.0025, 0.002, "void", (math.cos(a) * 0.013, math.sin(a) * 0.013, 0.0212), seg=6) for a in np.arange(6) * math.pi / 3]])
        c0 = hx(box((0.001,) * 3, "void", bevel=0), 0, E - 0.062, stiff=True, lift=0.034).co.mean(0)
        parts += [visor, frame, mask, merge([cyl(0.019, 0.020, "polymer", seg=16, bevel=0.004), cyl(0.013, 0.004, "void", (0, 0, 0.0105), seg=12)]).at(tuple(c0 + np.array([0, -0.006, -0.004])), (100, 0, 0))]
        for s in (-1, 1):
            p = hx(box((0.001,) * 3, "void", bevel=0), s * 36, E - 0.066, stiff=True, lift=0.030).co.mean(0)
            parts.append(can().at(tuple(p), (96, 0, s * 40)))
            parts.append(strap(hx, s * 32, s * 118, E - 0.045, E - 0.012, 0.016, 0.004, web, 8, lift=0.003))
    sk.add(merge(parts), "headgear", bones={"head": 1})


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def finer(geo, levels):
    """Catmull-Clark subdivision."""
    ob = to_object(geo, "f", weighted=False)
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = levels
    apply_mods(ob)
    g = mesh_geo(ob)
    bpy.data.objects.remove(ob)
    return g


def cut_plane(geo, at, n):
    """Keeps the side the plane's normal points away from."""
    import bmesh
    ob = to_object(geo, "c", weighted=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=Vector(at), plane_no=Vector(n), clear_outer=True)
    bm.to_mesh(ob.data)
    bm.free()
    g = mesh_geo(ob)
    bpy.data.objects.remove(ob)
    return g


def split_at(geo, fields, k, at=0.0):
    """Cuts the mesh where per-vertex field k crosses a value, so that two materials meet in a clean line."""
    import bmesh
    bm = bmesh.new()
    lay = [bm.verts.layers.float.new(f"f{i}") for i in range(len(fields))]
    vs = [bm.verts.new(c) for c in geo.co.tolist()]
    for i, f in enumerate(fields):
        for v, x in zip(vs, f):
            v[lay[i]] = float(x)
    for q in faces_of(geo):
        bm.faces.new([vs[i] for i in q])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    new = []
    for e in bm.edges[:]:
        a, b = (v[lay[k]] - at for v in e.verts)
        if a * b < 0 and 0.06 < a / (a - b) < 0.94:
            new.append(bmesh.utils.edge_split(e, e.verts[0], a / (a - b))[1])
            new[-1][lay[k]] = at
    bmesh.ops.connect_verts(bm, verts=new)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    g = from_faces([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], "glove")
    f = [np.array([v[l] for v in bm.verts]) for l in lay]
    bm.free()
    return g, f


def soften(x, faces, it):
    """Laplacian smoothing of a per-vertex value."""
    e = neighbours(faces, len(x))
    deg = np.bincount(e.ravel(), minlength=len(x))
    for _ in range(it):
        x = 0.5 * x + 0.5 * (np.bincount(e[:, 0], x[e[:, 1]], len(x)) + np.bincount(e[:, 1], x[e[:, 0]], len(x))) / np.maximum(deg, 1)
    return x


def tris_(g):
    return np.array([(f[0], f[i], f[i + 1]) for f in faces_of(g) for i in range(1, len(f) - 1)])


def ring(w, sec, mat, n=40):
    """Closed band around a Wrap surface; sec lists (height, distance outwards) from one edge to the other, seen from outside."""
    t = 2 * math.pi * np.arange(n) / n
    A, F, R = np.array(w.axis), np.array(w.f), np.array(w.r)
    co = [np.array(w.a) + (F * math.cos(a) + R * math.sin(a)) * (float(w.radius(a, np.clip(z, 0, w.len))) + d) + A * z for z, d in sec for a in t]
    f = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(len(sec) - 1) for k in range(n)]
    g = from_faces(co, f, mat)
    c = np.array([g.co[q].mean(0) for q in f])
    nr = np.array([np.cross(g.co[q[1]] - g.co[q[0]], g.co[q[3]] - g.co[q[0]]) for q in f])
    k = len(f) // 2
    if np.dot(nr[k], c[k] - np.array(w.a) - A * np.dot(c[k] - np.array(w.a), A)) < 0:
        g.flip()
    return g


FINGERS = ("index", "middle", "ring", "pinky")


def fp_arms(h, sk, fac):
    """What the player sees all the time: gloves with leather palms, seams and moulded knuckles, and sleeves that gather at a hemmed cuff."""
    from fx import noise
    N1, N2 = noise(256, 1.6, 31), noise(256, 2.2, 32)
    tap = lambda a, u, v: a[(np.asarray(v) * 256).astype(int) % 256, (np.asarray(u) * 256).astype(int) % 256]
    v = fac == "vesper"
    guard = "guard_v" if v else "guard_h"
    camo, web, cord, palm, cloth, col = ("camo_v", "web_v", "cord_v", "palm_v", "glove_v", "teal") if v else ("camo_h", "web_h", "cord_h", "palm_h", "glove_h", "rust")
    jac, _ = clothes(h, camo)
    for s in ("l", "r"):
        o, e = h.j("hand_" + s), h.j("lowerarm_" + s)
        L = np.linalg.norm(o - e)
        A = (o - e) / L
        y = h.j("middle_01_" + s) - o
        y /= np.linalg.norm(y)
        x = h.j("index_01_" + s) - h.j("pinky_01_" + s)
        x -= y * x.dot(y)
        x /= np.linalg.norm(x)
        z = np.cross(x, y) * (-1 if s == "r" else 1)  # back of the hand
        # ---- glove
        t = (h.co - e) @ A / L
        hm = h.w("hand_" + s, *[f"{f}_0{i}_{s}" for f in (*FINGERS, "thumb") for i in (1, 2, 3)])
        g, _ = h.region((hm > 0.35) | ((h.w("lowerarm_" + s) > 0.2) & (t > 0.70)), cloth, 0.0026, 2)
        hi = finer(g, 3)
        n = vnormals(hi.co, tris_(hi))
        t1, t3, tt = h.j("thumb_01_" + s), h.j("thumb_03_" + s), h.j("thumb_03_" + s, "tail")
        ta = (tt - t1) / np.linalg.norm(tt - t1)
        pad = h.j("index_02_" + s) - t3
        pad = pad - ta * pad.dot(ta) - z * 0.35 * np.linalg.norm(pad)
        pad /= np.linalg.norm(pad)
        tw = ease(0.3, 0.8, sk.near(hi.co)[:, [i for i, b in enumerate(h.names) if b.startswith("thumb") and b.endswith(s)]].sum(1))
        inner = soften((1 - tw) * (-(n @ z) - 0.10) + tw * (n @ pad - 0.05), faces_of(hi), 30)
        caps = np.full(len(hi.co), -1.0)
        for f in ("index", "thumb"):  # rubber tips that still work a touch screen
            j, k = h.j(f"{f}_03_{s}"), h.j(f"{f}_03_{s}", "tail")
            ax = (k - j) / np.linalg.norm(k - j)
            caps = np.maximum(caps, np.minimum((hi.co - j) @ ax - 0.35 * np.linalg.norm(k - j), 0.030 - np.linalg.norm(hi.co - (j + k) / 2, axis=1)))
        hi, (inner, caps) = split_at(hi, (inner, caps), 0)
        hi, (inner, caps) = split_at(hi, (inner, caps), 1)
        fs = np.array(faces_of(hi))
        hi.fm[:] = np.where(caps[fs].mean(1) > 0, mat_id("rubber"), np.where(inner[fs].mean(1) > 0, mat_id(palm), mat_id(cloth)))
        n = vnormals(hi.co, fs)
        d = 0.0009 * np.exp(-(inner / 0.05) ** 2) * (caps < 0) + 0.0008 * (caps > 0) * ease(0, 0.0012, caps)  # seams
        for f in FINGERS:  # the textile creases over every joint
            for i in (2, 3):
                j, k = h.j(f"{f}_0{i}_{s}"), h.j(f"{f}_0{i}_{s}", "tail")
                ax = (k - j) / np.linalg.norm(k - j)
                u = (hi.co - j) @ ax
                near = np.linalg.norm(hi.co - j - np.outer(u, ax), axis=1) < 0.014
                d += near * ease(0.0, 0.5, n @ z) * np.cos(u / 0.0038 * 2 * math.pi) * np.exp(-(u / (0.20 * np.linalg.norm(k - j))) ** 2) * 0.0008
        hi.co = (hi.co + n * d[:, None]).astype(np.float32)
        only = ["hand_" + s, "lowerarm_" + s, "index*", "middle*", "ring*", "pinky*", "thumb*"]
        sk.add(decimate(finer(g, 1), 3400), "glove" + s, hi=hi, only=only)
        # ---- moulded knuckles, finger plates and ribs on the back of the hand
        frame = lambda g_, at, ax=y: (lambda a_, b_, c_: g_.map(lambda c: at + np.outer(c[:, 0], a_) + np.outer(c[:, 1], b_) + np.outer(c[:, 2], c_)))(*(lambda b_: (lambda c_: (np.cross(b_, c_), b_, c_))(z - b_ * z.dot(b_)))(ax / np.linalg.norm(ax)))
        k = [h.j(f"{f}_01_{s}") for f in FINGERS]
        domes = [frame(cyl(0.0098, 0.010, guard, seg=20, r2=0.0068, bevel=0.0028), q + z * 0.0105 - y * 0.002, h.j(f"{f}_02_{s}") - q) for f, q in zip(FINGERS, k)]
        bars = [sweep([tuple(a + z * 0.0085 - y * 0.006), tuple(b + z * 0.0085 - y * 0.006)], circle(0.0052, 12), guard) for a, b in zip(k, k[1:])]
        shell = solid_union([*domes, *bars], 0.0011, 3)
        sk.add(decimate(shell, 760), "knuckle" + s, hi=shell, bones={"hand_" + s: 1})
        for f in FINGERS:
            for i, size in ((1, (0.0130, 0.0210, 0.0042)), (2, (0.0112, 0.0125, 0.0036))):
                a, b = h.j(f"{f}_0{i}_{s}"), h.j(f"{f}_0{i + 1}_{s}")
                sk.add(frame(box(size, guard, bevel=0.0016, seg=3, taper=(0.82, 0.86)), a * 0.42 + b * 0.58 + z * (0.0098 if i == 1 else 0.0090), b - a), f"fp{f}{i}{s}", bones={f"{f}_0{i}_{s}": 1})
        bvh = BVHTree.FromPolygons(hi.co.tolist(), faces_of(hi))

        def drape(g_, at, up):  # lay a flat piece on the curved back of the hand
            p_ = at + np.outer(g_.co[:, 0], np.cross(y, z)) + np.outer(g_.co[:, 1], y)
            top = np.array([(bvh.ray_cast(Vector(q + z * 0.05), Vector(-z), 0.1)[0] or Vector(q)) for q in p_])
            return g_.map(lambda c: top + np.outer(c[:, 2] + up, z))
        ribs = [drape(densify(box((0.040 - 0.004 * i, 0.0052, 0.0034), guard, bevel=0.0014, seg=2), 0.008), o + y * (0.040 + 0.0085 * i), 0.0034) for i in range(3)]
        sk.add(merge([drape(densify(box((0.047, 0.032, 0.0026), cord, bevel=0.0009), 0.008), o + y * 0.0485, 0.0009), *ribs]), "back" + s, bones={"hand_" + s: 1})
        # ---- strap with pull tab
        w = Wrap([hi], o - A * 0.030, o + A * 0.018, 0.09, 40, 10, 2, front=tuple(z))
        sk.add(ring(w, [(0.008, -0.001), (0.0085, 0.0034), (0.0110, 0.0046), (0.0330, 0.0046), (0.0355, 0.0034), (0.036, -0.001)], web), "strap" + s, only=["hand_" + s, "lowerarm_" + s])
        side = 1 if x.dot(np.array(w.r)) > 0 else -1
        tab = [w(densify(gear(0.036, 0.0205, 0.0026, cord, 0.0010, 1), 0.010), side * 42, 0.022, lift=0.0048), w(densify(gear(0.009, 0.0205, 0.0030, col, 0.0010, 1), 0.010), side * 78, 0.022, lift=0.0050)]
        sk.add(merge(tab), "tab" + s, only=["hand_" + s, "lowerarm_" + s])
        # ---- sleeve
        end = L - 0.034
        up = h.j("upperarm_" + s)
        near = sk.near(jac.co)
        aw = near[:, [i for i, b in enumerate(h.names) if b in ("upperarm_" + s, "lowerarm_" + s, "hand_" + s)]].sum(1)
        f = [q for q in faces_of(jac) if (aw[q] > 0.72).all()]
        used = np.unique(np.concatenate(f))
        rm = np.zeros(len(jac.co), int)
        rm[used] = np.arange(len(used))
        sl = finer(cut_plane(from_faces(jac.co[used], [rm[q].tolist() for q in f], camo), e + A * (end - 0.004), A), 1)
        q = sl.co - e
        t = q @ A
        rad = q - np.outer(t, A)
        R = np.linalg.norm(rad, axis=1)
        a1, a2 = z, np.cross(A, z)
        phi = np.arctan2(rad @ a2, rad @ a1)
        u = phi / (2 * math.pi)
        fore = ease(-0.03, 0.03, t)
        k = ease(end - 0.075, end - 0.004, t)  # gathered by the elastic cuff
        goal = w.radius(np.arctan2(rad @ np.array(w.r), rad @ np.array(w.f)), 0.0) + 0.0075
        new = R * (1 - k) + goal * k
        crease = 0.5 + 0.5 * np.cos(2 * math.pi * (t / 0.040 + 0.42 * np.sin(phi + 0.7) + 1.8 * tap(N2, u, t * 2.1)))
        new += fore * (1 - k) * (0.0085 * crease ** 2.2 * (0.25 + 1.1 * tap(N2, u + 0.3, t * 1.7)) + 0.005 * (tap(N2, u * 2, t * 3.3) - 0.5))
        new += fore * ease(end - 0.13, end - 0.03, t) * (1 - ease(end - 0.02, end - 0.006, t)) * 0.0042 * np.abs(np.sin(6.5 * phi + 5 * tap(N1, u, t * 1.4))) ** 1.4
        sl.co = (e + np.outer(t, A) + rad * (new / np.maximum(R, 1e-6))[:, None]).astype(np.float32)
        ws = Wrap([sl], e + A * (end - 0.06), e + A * end, 0.14, 48, 12, 1, front=tuple(z))
        arm = ["upperarm_" + s, "lowerarm_" + s]
        sk.add(decimate(sl, 3200), "sleeve" + s, hi=sl, only=arm)
        b0 = 0.060 - 0.036
        sk.add(ring(ws, [(b0, -0.002), (b0 + 0.0006, 0.0022), (b0 + 0.0030, 0.0032), (0.0570, 0.0032), (0.0594, 0.0022), (0.0600, 0.0002), (0.0594, -0.0030), (0.0400, -0.0048)], cord, 48), "cuff" + s, only=arm)
        sk.add(ws(densify(gear(0.046, 0.020, 0.0028, web, 0.0010, 1), 0.010), side * 30, 0.042, lift=0.0034), "tabc" + s, only=arm)


def patches(h, sk, fac):
    for s in ("l", "r"):
        a, b = h.j("upperarm_" + s), h.j("lowerarm_" + s)
        jac, _ = clothes(h, "camo_v")
        arm_v = np.linalg.norm(np.cross(jac.co - a, (b - a) / np.linalg.norm(b - a)), axis=1) < 0.13
        x = jac.co[:, 0] * (1 if s == "l" else -1)
        f = [q for q in faces_of(jac) if (arm_v[q] & (x[q] > abs(a[0]) - 0.02)).all()]
        w = Wrap([from_faces(jac.co, f, "web_v")], a + (b - a) * 0.15, b, 0.22, 30, 10, 1, front=(1 if s == "l" else -1, 0, 0))
        col = "teal" if fac == "vesper" else "rust"
        p = [w(densify(gear(0.062, 0.062, 0.004, col, 0.001), 0.02), 0, 0.07, lift=0.001)] if fac == "vesper" else [strap(w, 0, 360, 0.085, 0.085, 0.045, 0.005, col, 18, lift=0.001)]
        sk.add(merge(p), "patch" + s, only=["upperarm_" + s, "lowerarm_" + s])


def build(fac, look=False, arms=False):
    t0 = time.time()
    reset()
    h = man()
    sk = Skinner(h)
    camo = "camo_v" if fac == "vesper" else "camo_h"
    jac, tro = clothes(h, camo)
    if arms:
        fp_arms(h, sk, fac)
        patches(h, sk, fac)
    else:
        sk.add(decimate(jac, 2200), "jacket", hi=jac)
        sk.add(decimate(tro, 1900), "trousers", hi=tro, only=["pelvis", "spine_01", "thigh*", "calf*", "foot*"])
        hands(h, sk, fac, 620)
        boots(h, sk, "leather")
        vest(h, sk, fac)
        legs_gear(h, sk, fac)
        head_gear(h, sk, fac)
        patches(h, sk, fac)
    name = fac + ("_arms" if arms else "")
    obs = sk.objects()
    tris = sum(len(p.vertices) - 2 for o, _, _ in obs for p in o.data.polygons)
    print(name, tris, "tris", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o, _, _ in obs} if look else "", f"{time.time() - t0:.0f}s", flush=True)
    P = os.environ.get("PREVIEW_DIR", "/tmp")
    if look:
        show = [hi or o for o, _, hi in obs]
        for o, _, hi in obs:
            o.hide_render = hi is not None
        views = [("f", (-1.25, -3.1, 1.45)), ("b", (1.6, 2.9, 1.5))] if not arms else [("f", (0.0, 1.2, 1.9))]
        for k, cam in views:
            bl.look(show, f"{P}/look_{name}_{k}.jpg", surfaces=CLOTH, cam=cam, look=(0, 0, 0.92 if not arms else 1.2), fov=34, res=(760, 1060), samples=10)
        return
    bl.unwrap([o for o, _, _ in obs], margin=0.0016, angle=66)
    os.makedirs(OUT, exist_ok=True)
    out = f"{OUT}/{name}"
    hi = {o: x for o, _, x in obs if x is not None}
    bl.bake_set([o for o, _, _ in obs], out, 2048, 512 if not arms else 1024, surfaces=CLOTH, hi=hi, cage=0.014, edge=0.002, ao_dist=0.05 if not arms else 0.03)
    for x in hi.values():
        bpy.data.objects.remove(x)
    arm = sk.armature()
    for o, _, _ in obs:
        o.data.color_attributes.remove(o.data.color_attributes[0])
        o.data.materials.clear()
        o.data.materials.append(blender_mat("character"))
    body = sk.bind([(o, W) for o, W, _ in obs], arm, "body")
    export_glb(out + ".glb", [arm, body], vertex_color="NONE", export_skins=True, export_def_bones=False)
    print(name, "done", f"{time.time() - t0:.0f}s", flush=True)
    return body


if __name__ == "__main__":
    for a in [x for x in sys.argv[1:] if not x.startswith("--")] or ["vesper", "halcyon"]:
        build(a, "--look" in sys.argv, "--arms" in sys.argv)
