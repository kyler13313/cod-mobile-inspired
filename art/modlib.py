"""Polygon modelling toolkit on top of Blender's bmesh.

Everything returns a Geo (plain arrays), so finished props can be instanced, deformed and merged cheaply.
Hard-surface rule: real bevels + face-weighted normals. UVs are laid out in each part's own space at a fixed
texel density, so a rotated crate keeps its planks aligned.
"""
import math
import bpy  # must come before bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector

# Metres covered by one repeat of each tileable texture.
TILE = dict(concrete=2.0, concrete_floor=3.0, asphalt=3.0, paint=1.6, steel=1.5, rust=1.5, treadplate=1.0, brick=1.9, plaster=2.0,
            floor_tile=1.8, ceiling_tile=1.2, planks=1.2, canvas=0.6, rubber=1.0, dirt=3.0, snow=3.0, rock=3.0, panel=1.2, roofing=2.5)
MATS = []


def mat_id(name):
    if name not in MATS:
        MATS.append(name)
    return MATS.index(name)


def tile_of(name):
    return TILE.get(name.split(":")[0], 1.0)


class Geo:
    """co: vertices, li: loop vertex index, fs: face sizes, uv: per loop, fm: face material id, lc: per-loop tint."""

    def __init__(s, co, li, fs, uv, fm, lc):
        s.co, s.li, s.fs, s.uv, s.fm, s.lc = co, li, fs, uv, fm, lc

    def copy(s):
        return Geo(*(a.copy() for a in (s.co, s.li, s.fs, s.uv, s.fm, s.lc)))

    def at(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, tint=None):
        """A transformed copy. rot is XYZ degrees."""
        m = np.array(Matrix.LocRotScale(None, Matrix.Rotation(math.radians(rot[2]), 3, "Z") @ Matrix.Rotation(math.radians(rot[1]), 3, "Y")
                                        @ Matrix.Rotation(math.radians(rot[0]), 3, "X"), Vector([scale] * 3) if np.isscalar(scale) else Vector(scale)))[:3, :3]
        g = s.copy()
        g.co = (g.co @ m.T + np.asarray(loc, np.float32)).astype(np.float32)
        if np.linalg.det(m) < 0:
            g.flip()
        if tint is not None:
            g.lc = g.lc * np.asarray(tint, np.float32)
        return g

    def flip(s):
        starts = np.concatenate([[0], np.cumsum(s.fs)[:-1]])
        for a, n in zip(starts, s.fs):
            s.li[a:a + n] = s.li[a:a + n][::-1].copy()
            s.uv[a:a + n] = s.uv[a:a + n][::-1].copy()
            s.lc[a:a + n] = s.lc[a:a + n][::-1].copy()

    def map(s, f):
        """Deform vertices in place with f(Nx3) -> Nx3."""
        s.co = np.asarray(f(s.co), np.float32)
        return s

    @property
    def tris(s):
        return int((s.fs - 2).sum())


def merge(parts):
    parts = [p for p in _flat(parts) if p is not None and len(p.fs)]
    off = np.cumsum([0] + [len(p.co) for p in parts[:-1]])
    return Geo(np.concatenate([p.co for p in parts]), np.concatenate([p.li + o for p, o in zip(parts, off)]),
               *(np.concatenate([getattr(p, k) for p in parts]) for k in ("fs", "uv", "fm", "lc")))


def _flat(x):
    for p in x:
        if isinstance(p, (list, tuple)):
            yield from _flat(p)
        else:
            yield p


_rng = np.random.default_rng(7)


def _emit(bm, mat, uv=None, tint=1.0, jitter=True):
    """bmesh -> Geo. uv(face, loop) overrides the default box projection."""
    bm.normal_update()
    bm.verts.index_update()
    t = tile_of(mat)
    off = _rng.random(2) * 7 if jitter else (0, 0)
    li, fs, uvs = [], [], []
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        fs.append(len(f.loops))
        for l in f.loops:
            li.append(l.vert.index)
            if uv:
                u, v = uv(f, l)
            else:
                c = l.vert.co
                u, v = (c.y * (1 if n.x > 0 else -1), c.z) if a == 0 else (c.x * (-1 if n.y > 0 else 1), c.z) if a == 1 else (c.x, c.y)
            uvs.append((u / t + off[0], v / t + off[1]))
    co = np.array([v.co for v in bm.verts], np.float32).reshape(-1, 3)
    bm.free()
    L = len(li)
    shade = np.full((L, 3), 1.0, np.float32) * np.asarray(tint, np.float32)
    return Geo(co, np.array(li, np.int32), np.array(fs, np.int32), np.array(uvs, np.float32).reshape(-1, 2),
               np.full(len(fs), mat_id(mat), np.int32), shade)


def _bevel(bm, edges, w, seg=1, profile=0.5):
    if w > 0 and edges:
        bmesh.ops.bevel(bm, geom=edges, offset=w, offset_type="OFFSET", segments=seg, profile=profile, affect="EDGES", clamp_overlap=True)


def box(size, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.01, seg=1, drop="", tint=1.0, taper=(1, 1), axes="xyz"):
    """Bevelled box centred on loc. drop removes hidden faces, e.g. "-z". taper shrinks the top. axes limits which edges get bevelled."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        k = taper if v.co.z > 0 else (1, 1)
        v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2]))
    bm.normal_update()
    if bevel:
        bevel = min(bevel, min(size) * 0.49)
        ed = [e for e in bm.edges if "xyz"[max(range(3), key=lambda i: abs((e.verts[0].co - e.verts[1].co)[i]))] in axes]
        _bevel(bm, ed, bevel, seg)
    if drop:
        sides = drop.split(",")
        bm.normal_update()
        kill = [f for f in bm.faces for d in sides if f.normal["xyz".index(d[1])] * (1 if d[0] == "+" else -1) > 0.95]
        bmesh.ops.delete(bm, geom=list(set(kill)), context="FACES")
    return _emit(bm, mat, tint=tint).at(loc, rot)


def slab(x0, x1, y0, y1, z0, z1, mat, **k):
    """Box given by its extents."""
    return box((x1 - x0, y1 - y0, z1 - z0), mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), **k)


def prism(pts, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, seg=1, tint=1.0, axis="x", caps=True, side_bevel=True):
    """Extrude a closed 2D outline symmetrically about its plane. axis x: pts are (y, z). y: (x, z). z: (x, y)."""
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    pts = list(pts) if area > 0 else list(pts)[::-1]
    put = dict(x=lambda a, b, d: (d, a, b), y=lambda a, b, d: (a, -d, b), z=lambda a, b, d: (a, b, d))[axis]
    bm = bmesh.new()
    lo = [bm.verts.new(put(a, b, -depth / 2)) for a, b in pts]
    hi = [bm.verts.new(put(a, b, depth / 2)) for a, b in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    if caps:
        bm.faces.new(hi)
        bm.faces.new(lo[::-1])
    bm.normal_update()
    if bevel:
        keep = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.6 and (side_bevel or any(len(f.verts) == n and n != 4 for f in e.link_faces))]
        _bevel(bm, keep, bevel, seg)
    return _emit(bm, mat, tint=tint).at(loc, rot)


def cyl(r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, r2=None, bevel=0.0, bseg=1, caps=True, tint=1.0):
    """Cylinder along local Z, centred on loc."""
    r2 = r if r2 is None else r2
    prof = [(0, -h / 2)] if caps else []
    for rr, z, s in ((r, -h / 2, 1), (r2, h / 2, -1)):
        if bevel:
            arc = [(rr - bevel + bevel * math.sin(a), z + s * (bevel - bevel * math.cos(a))) for a in np.linspace(0, math.pi / 2, bseg + 1)]
            prof += arc if s > 0 else arc[::-1]
        else:
            prof.append((rr, z))
    if caps:
        prof.append((0, h / 2))
    return lathe(prof, mat, seg=seg, tint=tint).at(loc, rot)


def turning(pts):
    """Twice the area of a 2D outline: positive when it runs counter-clockwise."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, [*pts[1:], pts[0]]))


def lathe(prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, tint=1.0, arc=360.0):
    """Revolve (radius, z) points, listed bottom to top for an outside surface, around local Z."""
    if (max(prof[0][0], prof[-1][0]) < 1e-6 or math.dist(prof[0], prof[-1]) < 1e-9) and turning(prof) < 0:
        prof = prof[::-1]  # a solid faces outwards whichever way it was listed
    bm = bmesh.new()
    closed = arc >= 360
    cols = seg if closed else seg + 1
    rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))] * cols)
        else:
            rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in (math.radians(arc) * i / seg for i in range(cols))])
    run = np.concatenate([[0], np.cumsum([math.dist(prof[i], prof[i + 1]) for i in range(len(prof) - 1)])])
    rmax = max(p[0] for p in prof)
    uvs = {}
    for j in range(len(prof) - 1):
        for i in range(seg):
            k = (i + 1) % cols if closed else i + 1
            q = [(rings[j][i], i, j), (rings[j][k], i + 1, j), (rings[j + 1][k], i + 1, j + 1), (rings[j + 1][i], i, j + 1)]
            seen, vs = set(), []
            for v, a, b in q:
                if v not in seen:
                    seen.add(v)
                    vs.append((v, a, b))
            if len(vs) < 3:
                continue
            f = bm.faces.new([v for v, _, _ in vs])
            flat = abs(prof[j][1] - prof[j + 1][1]) < 1e-5
            for l, (v, a, b) in zip(f.loops, vs):
                uvs[l] = (v.co.x, v.co.y) if flat else (a / seg * math.radians(arc) * rmax, run[b] + prof[0][1])
    return _emit(bm, mat, uv=lambda f, l: uvs[l], tint=tint).at(loc, rot)


def rounded(path, radius, n=4):
    """Replace the corners of a polyline with arcs."""
    path = [Vector(p) for p in path]
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        u, v = (a - b), (c - b)
        r = min(radius, u.length * 0.49, v.length * 0.49)
        p, q = b + u.normalized() * r, b + v.normalized() * r
        out += [(p * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + q * t) * t for t in (i / n for i in range(n + 1))]
    return out + [path[-1]]


def sweep(path, section, mat, closed_section=True, caps=True, tint=1.0, up=(0, 0, 1), loop=False, scale=None):
    """Sweep a 2D (side, up) section along a 3D path with a stable frame."""
    path = [Vector(p) for p in path]
    if closed_section and turning(section) > 0:
        section = section[::-1]  # the faces below point outwards only for a clockwise section
    bm = bmesh.new()
    n, rings, run = len(path), [], [0.0]
    for i, p in enumerate(path):
        a, b = path[i - 1] if (i or loop) else p, path[(i + 1) % n] if (i < n - 1 or loop) else p
        t = (b - a).normalized()
        side = t.cross(Vector(up))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        u = side.cross(t)
        k = scale[i] if scale is not None else 1.0
        rings.append([bm.verts.new(p + side * (s * k) + u * (h * k)) for s, h in section])
        if i:
            run.append(run[-1] + (p - path[i - 1]).length)
    m = len(section)
    girth = np.concatenate([[0], np.cumsum([math.dist(section[i], section[(i + 1) % m]) for i in range(m)])])
    uvs = {}
    for j in range(n if loop else n - 1):
        for i in range(m if closed_section else m - 1):
            vs = [rings[j][i], rings[j][(i + 1) % m], rings[(j + 1) % n][(i + 1) % m], rings[(j + 1) % n][i]]
            f = bm.faces.new(vs)
            r1 = run[j + 1] if j + 1 < n else run[-1] + (path[0] - path[-1]).length
            for l, uv in zip(f.loops, ((girth[i], run[j]), (girth[i + 1], run[j]), (girth[i + 1], r1), (girth[i], r1))):
                uvs[l] = uv
    if caps and closed_section and not loop:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            f = bm.faces.new(ring[::-1] if rev else ring)
            for l, k in zip(f.loops, range(m - 1, -1, -1) if rev else range(m)):
                uvs[l] = section[k]
    bm.normal_update()
    return _emit(bm, mat, uv=lambda f, l: uvs[l], tint=tint)


def circle(r, seg=10, sy=1.0):
    return [(r * math.cos(2 * math.pi * i / seg), sy * r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


def rect(w, h, b=0.0):
    w, h = w / 2, h / 2
    if not b:
        return [(w, -h), (w, h), (-w, h), (-w, -h)]
    return [(w - b, -h), (w, -h + b), (w, h - b), (w - b, h), (-w + b, h), (-w, h - b), (-w, -h + b), (-w + b, -h)]


def pipe(path, r, mat, seg=10, bend=0.1, n=4, up=(0, 0, 1), **k):
    return sweep(rounded(path, bend, n) if len(path) > 2 else path, circle(r, seg), mat, up=up, **k)


def wall(p0, p1, z0, z1, t, mats, holes=(), cap=True, ends=True, tint=1.0):
    """Wall from p0 to p1 (2D) with real rectangular openings (s0, s1, z0, z1), s measured along the wall.
    mats = (left face, right face, reveals/caps). Faces share vertices, so there are no T-junctions or overlaps."""
    d = np.subtract(p1, p0).astype(float)
    L = float(np.hypot(*d))
    d /= L
    nrm = np.array([-d[1], d[0]])
    S = sorted({0.0, L, *(float(x) for h in holes for x in h[:2] if 0 < x < L)})
    Z = sorted({z0, z1, *(float(x) for h in holes for x in h[2:] if z0 < x < z1)})
    solid = lambda s, z: not any(h[0] - 1e-6 < s < h[1] + 1e-6 and h[2] - 1e-6 < z < h[3] + 1e-6 for h in holes)
    fill = [[solid((S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2) for j in range(len(Z) - 1)] for i in range(len(S) - 1)]
    out = []
    for side, mat in ((1, mats[0]), (-1, mats[1])):
        if mat is None:
            continue
        bm = bmesh.new()
        vs = {}
        V = lambda i, j: vs.setdefault((i, j), bm.verts.new((*(np.asarray(p0) + d * S[i] + nrm * side * t / 2), Z[j])) if (i, j) not in vs else vs[(i, j)])
        for i, col in enumerate(fill):
            for j, on in enumerate(col):
                if on:
                    q = [V(i, j), V(i, j + 1), V(i + 1, j + 1), V(i + 1, j)]
                    bm.faces.new(q if side > 0 else q[::-1])
        s_of = lambda c: float(np.dot(np.array(c[:2]) - p0, d))
        out.append(_emit(bm, mat, uv=lambda f, l: (s_of(l.vert.co) * -side, l.vert.co.z), tint=tint))
    bm = bmesh.new()
    P = lambda s, z, k: bm.verts.new((*(np.asarray(p0) + d * s + nrm * k * t / 2), z))

    def strip(a, b, flip):
        q = [P(*a, 1), P(*a, -1), P(*b, -1), P(*b, 1)]
        bm.faces.new(q[::-1] if flip else q)
    ok = lambda i, j: 0 <= i < len(fill) and 0 <= j < len(Z) - 1 and fill[i][j]
    for i in range(len(S)):
        for j in range(len(Z) - 1):
            a, b = ok(i - 1, j), ok(i, j)
            if a != b and (ends or 0 < i < len(S) - 1):
                strip((S[i], Z[j]), (S[i], Z[j + 1]), not b)
    for j in range(len(Z)):
        for i in range(len(S) - 1):
            a, b = ok(i, j - 1), ok(i, j)
            if a != b and (0 < j < len(Z) - 1 or (cap and j)):
                strip((S[i], Z[j]), (S[i + 1], Z[j]), b)
    if bm.faces and mats[2]:
        out.append(_emit(bm, mats[2], tint=tint))
    else:
        bm.free()
    return merge(out)


def plane(x0, x1, y0, y1, z, mat, nx=1, ny=1, f=None, tint=1.0, up=True):
    """Horizontal grid, optionally displaced by f(x, y)."""
    bm = bmesh.new()
    vs = [[bm.verts.new((x, y, z + (f(x, y) if f else 0))) for x in np.linspace(x0, x1, nx + 1)] for y in np.linspace(y0, y1, ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = (vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])
            bm.faces.new(q if up else q[::-1])
    return _emit(bm, mat, tint=tint, jitter=False)


def blob(size, mat, loc=(0, 0, 0), rot=(0, 0, 0), e=(0.5, 0.35), seg=(14, 8), noise=0.0, seed=0, tint=1.0):
    """Superellipsoid: sandbags, cushions, rounded castings. Lower e is boxier."""
    g = lathe([(math.cos(a), math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, seg[1] + 1)], mat, seg=seg[0], tint=tint)
    c = g.co
    r = np.hypot(c[:, 0], c[:, 1])
    th, ph = np.arctan2(c[:, 1], c[:, 0]), np.arctan2(c[:, 2], r)
    p = lambda v, k: np.sign(v) * np.abs(v) ** k
    g.co = np.stack([p(np.cos(ph), e[1]) * p(np.cos(th), e[0]), p(np.cos(ph), e[1]) * p(np.sin(th), e[0]), p(np.sin(ph), e[1])], 1) * np.asarray(size) / 2
    if noise:
        rng = np.random.default_rng(seed)
        k, ph0 = rng.normal(size=(5, 3)) * 2.2 / max(size), rng.random(5) * 6
        g.co += (np.sin(g.co @ k.T * 2 + ph0).sum(1, keepdims=True) * noise / 3) * (g.co / (np.linalg.norm(g.co, axis=1, keepdims=True) + 1e-6))
    g.co = g.co.astype(np.float32)
    return g.at(loc, rot)


# ---------------------------------------------------------------- Blender objects

def to_object(geo, name, sharp=50.0, weighted=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(geo.co))
    me.vertices.foreach_set("co", geo.co.ravel())
    me.loops.add(len(geo.li))
    me.loops.foreach_set("vertex_index", geo.li)
    me.polygons.add(len(geo.fs))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(geo.fs)[:-1]]).astype(np.int32))
    used = np.unique(geo.fm)
    for u in used:
        me.materials.append(blender_mat(MATS[u]))
    me.polygons.foreach_set("material_index", np.searchsorted(used, geo.fm).astype(np.int32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", geo.uv.ravel())
    col = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    col.data.foreach_set("color_srgb", np.concatenate([np.clip(geo.lc, 0, 1), np.ones((len(geo.lc), 1), np.float32)], 1).ravel())
    me.update(calc_edges=True)
    me.validate()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if weighted:
        m = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
        m.keep_sharp, m.weight, m.mode = True, 80, "FACE_AREA_WITH_ANGLE"
        apply_mods(ob)
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def blender_mat(name):
    """One Blender material per name. "paint:olive" means the paint texture set in the olive variant; Godot maps the same names."""
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def select(*obs):
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    if obs:
        bpy.context.view_layer.objects.active = obs[0]


def export_glb(path, obs, **k):
    select(*obs)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
                              export_materials=k.pop("materials", "PLACEHOLDER"), export_vertex_color=k.pop("vertex_color", "ACTIVE"),
                              export_animations=k.pop("animations", False), export_extras=True, **k)
