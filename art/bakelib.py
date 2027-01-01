"""Unwrap a model and bake layered procedural materials (edge wear, grime, markings) into one PBR texture set."""
import math
import os
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from modlib import select

FONT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "fonts", "BarlowCondensed-SemiBold.ttf")

# name: base colour, roughness, metallic, wear colour, wear amount, bump strength, bump scale (1/m), paintable by camos
SURFACES = {
    "gunmetal": ((0.045, 0.048, 0.053), 0.42, 0.85, (0.42, 0.42, 0.43), 0.75, 0.10, 2500, 1),
    "polymer": ((0.038, 0.039, 0.041), 0.62, 0.0, (0.13, 0.13, 0.13), 0.45, 0.35, 1800, 1),
    "fde": ((0.215, 0.160, 0.088), 0.60, 0.0, (0.36, 0.29, 0.19), 0.45, 0.30, 1800, 1),
    "olive": ((0.105, 0.115, 0.07), 0.60, 0.0, (0.25, 0.25, 0.20), 0.45, 0.30, 1800, 1),
    "grey": ((0.20, 0.21, 0.22), 0.55, 0.0, (0.45, 0.45, 0.45), 0.45, 0.25, 1800, 1),
    "grip": ((0.025, 0.025, 0.026), 0.80, 0.0, (0.07, 0.07, 0.07), 0.35, 1.0, 900, 0),
    "steel": ((0.36, 0.36, 0.37), 0.30, 1.0, (0.62, 0.62, 0.62), 0.5, 0.08, 3000, 0),
    "darksteel": ((0.075, 0.073, 0.072), 0.34, 1.0, (0.48, 0.47, 0.46), 0.8, 0.10, 3000, 0),
    "brass": ((0.62, 0.41, 0.17), 0.28, 1.0, (0.80, 0.62, 0.35), 0.4, 0.05, 2000, 0),
    "copper": ((0.50, 0.24, 0.14), 0.33, 1.0, (0.72, 0.45, 0.30), 0.4, 0.05, 2000, 0),
    "rubber": ((0.022, 0.022, 0.022), 0.88, 0.0, (0.06, 0.06, 0.06), 0.3, 0.7, 700, 0),
    "wood": ((0.16, 0.075, 0.035), 0.42, 0.0, (0.34, 0.21, 0.12), 0.5, 0.25, 300, 1),
    "accent": ((0.52, 0.125, 0.022), 0.50, 0.0, (0.10, 0.10, 0.10), 0.7, 0.2, 1800, 0),
    "void": ((0.004, 0.004, 0.004), 0.9, 0.0, (0.004, 0.004, 0.004), 0.0, 0.0, 100, 0),
    "lens": ((0.02, 0.03, 0.045), 0.04, 0.9, (0.05, 0.05, 0.06), 0.0, 0.0, 100, 0),
}


class Tree:
    """Small helper so shader graphs read like maths."""

    def __init__(s, mat):
        mat.use_nodes = True
        s.t = mat.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new("ShaderNodeOutputMaterial")

    def n(s, kind, out=0, _set=None, **ins):
        nd = s.t.nodes.new("ShaderNode" + kind)
        for k, v in (_set or {}).items():
            setattr(nd, k, v)
        for k, v in ins.items():
            sock = nd.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else nd.inputs[k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, sock)
            else:
                sock.default_value = v
        return nd.outputs[out]

    def m(s, op, a, b=0.0, c=None, clamp=False):
        k = dict(i0=a, i1=b)
        if c is not None:
            k["i2"] = c
        return s.n("Math", _set=dict(operation=op, use_clamp=clamp), **k)

    def step(s, x, a, b):
        return s.n("MapRange", _set=dict(interpolation_type="SMOOTHSTEP"), Value=x, From_Min=a, From_Max=b)

    def mix(s, a, b, f):
        col = lambda v: (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return s.n("Mix", 2, _set=dict(data_type="RGBA"), i0=f, i6=col(a), i7=col(b))

    def noise(s, vec, scale, detail=6.0, rough=0.6, dist=0.0):
        return s.n("TexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)


def surface(mat, spec, decal=None, edge=0.0009, ao_dist=0.012, wear=1.0, grime=1.0):
    """Builds the graph and returns the sockets every bake pass draws from."""
    base, rough, metal, wcol, wamt, bump, bscale, paintable = spec
    t = Tree(mat)
    pos = t.n("TexCoord", 3)
    geo = t.n("NewGeometry", 3)  # true normal
    bev = t.n("Bevel", _set=dict(samples=6), Radius=edge)
    dot = t.n("VectorMath", 1, _set=dict(operation="DOT_PRODUCT"), i0=bev, i1=geo)
    ao = t.n("AmbientOcclusion", 1, _set=dict(samples=6, only_local=False), Distance=ao_dist)
    n1, n2, n3 = t.noise(pos, 22), t.noise(pos, 130, 8, 0.7), t.noise(pos, 480, 4)
    brk = t.m("ADD", t.m("MULTIPLY", n1, 0.55), t.m("MULTIPLY", n2, 0.45))
    edgem = t.step(t.m("SUBTRACT", 1.0, dot), 0.015, 0.16)
    worn = t.m("MULTIPLY", t.m("MULTIPLY", edgem, t.step(brk, 0.60 - 0.22 * wamt, 0.66)), min(1.0, wamt * wear), clamp=True)
    sc = t.m("ABSOLUTE", t.m("SUBTRACT", t.noise(t.n("Mapping", Vector=pos, Scale=(30, 9, 60)), 6, 3, 0.5, 2.2), 0.5))
    scr = t.m("MULTIPLY", t.step(sc, 0.006, 0.0), t.step(n1, 0.52, 0.70), clamp=True)
    cav = t.step(ao, 0.75, 0.15)
    dirt = t.m("MULTIPLY", cav, t.step(n2, 0.30, 0.62), clamp=True)
    if isinstance(base[0], tuple):  # printed pattern: blotches of each further colour over the first
        c = base[0]
        for i, col in enumerate(base[1:]):
            blot = t.noise(t.n("Mapping", Vector=pos, Location=(3.1 * i, 1.7 * i, 0), Scale=(1, 1, 1.9)), 7.5 + 4 * i, 3, 0.55, 0.9)
            c = t.mix(c, col, t.step(blot, 0.545, 0.565))
        c = t.mix(c, tuple(v * 0.62 for v in base[0]), t.m("MULTIPLY", t.step(n1, 0.52, 0.75), 0.55))
    else:
        c = t.mix(tuple(v * 0.80 for v in base), tuple(min(1, v * 1.28) for v in base), t.step(n1, 0.3, 0.7))
    if mat.name.startswith("wood"):
        ring = t.noise(t.n("Mapping", Vector=pos, Scale=(60, 5, 60)), 3.0, 8, 0.6, 1.2)
        c = t.mix((0.045, 0.02, 0.01), (0.25, 0.125, 0.06), t.step(ring, 0.33, 0.68))
    r = t.m("ADD", rough, t.m("MULTIPLY", t.m("SUBTRACT", n2, 0.5), 0.34))
    mt = metal
    if decal:
        img, (y0, y1, z0, z1) = decal
        sep = t.n("SeparateXYZ", 1, i0=pos), t.n("SeparateXYZ", 2, i0=pos)
        side = t.n("SeparateXYZ", 0, i0=geo)
        u0 = t.n("MapRange", Value=sep[0], From_Min=y0, From_Max=y1)
        u = t.m("ADD", t.m("MULTIPLY", u0, t.m("SIGN", side)), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, t.m("SIGN", side)), 0.5))
        v = t.n("MapRange", Value=sep[1], From_Min=z0, From_Max=z1)
        half = t.m("ADD", t.m("MULTIPLY", v, 0.5), t.m("MULTIPLY", t.m("ADD", t.m("SIGN", side), 1.0), 0.25))
        im = t.n("TexImage", _set=dict(image=img, extension="CLIP"), Vector=t.n("CombineXYZ", i0=u, i1=half))
        mask = t.m("MULTIPLY", im, t.step(t.m("ABSOLUTE", side), 0.9, 0.97), clamp=True)
        mask = t.m("MULTIPLY", mask, t.step(n2, 0.30, 0.42), clamp=True)
        inside = t.m("MULTIPLY", t.m("LESS_THAN", t.m("ABSOLUTE", t.m("SUBTRACT", u0, 0.5)), 0.5), t.m("LESS_THAN", t.m("ABSOLUTE", t.m("SUBTRACT", v, 0.5)), 0.5))
        c = t.mix(c, (0.55, 0.54, 0.50), t.m("MULTIPLY", t.m("MULTIPLY", mask, inside), 0.85))
    c = t.mix(c, wcol, t.m("ADD", worn, t.m("MULTIPLY", scr, 0.35), clamp=True))
    c = t.mix(c, (0.075, 0.062, 0.048), t.m("MULTIPLY", dirt, 0.55 * grime))
    r = t.m("SUBTRACT", t.m("ADD", r, t.m("MULTIPLY", dirt, 0.25)), t.m("MULTIPLY", worn, 0.10), clamp=True)
    if metal < 0.5 and wamt > 0.6:
        mt = worn
    bn = bev
    if bump:
        bn = t.n("Bump", Strength=bump, Distance=0.0004, Normal=bev, Height=t.m("SUBTRACT", t.noise(pos, bscale, 2, 0.5), t.m("MULTIPLY", scr, 0.6)))
    aom = t.step(ao, 0.0, 0.85)
    return t, c, t.n("CombineColor", i0=aom, i1=r, i2=mt), bn, t.m("MULTIPLY", float(paintable), t.m("SUBTRACT", 1.0, t.m("MULTIPLY", worn, 0.9)), clamp=True)


def unwrap(obs, margin=0.0025, angle=62):
    select(*obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def stretch_report(ob):
    """Texel density spread over the surface: (5th, 50th, 95th percentile) relative to the median."""
    me = ob.data
    me.calc_loop_triangles()
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    lt = np.array([t.loops for t in me.loop_triangles])
    vt = np.array([t.vertices for t in me.loop_triangles])
    co = np.array([v.co for v in me.vertices])
    a3 = np.linalg.norm(np.cross(co[vt[:, 1]] - co[vt[:, 0]], co[vt[:, 2]] - co[vt[:, 0]]), axis=1)
    d1, d2 = uv[lt[:, 1]] - uv[lt[:, 0]], uv[lt[:, 2]] - uv[lt[:, 0]]
    a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    ok = a3 > 1e-9
    den = np.sqrt(a2[ok] / a3[ok])
    o = np.argsort(den)
    w = np.cumsum(a3[ok][o]) / a3[ok].sum()
    q = [den[o][np.searchsorted(w, p)] for p in (0.05, 0.5, 0.95)]
    return [round(float(x / q[1]), 2) for x in q], round(float(a2.sum() / 2), 2)


def cycles(samples, denoise=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = denoise
    sc.cycles.max_bounces = 6
    return sc


def bake_image(obs, name, size, kind, samples, margin=8, alpha=False, non_color=True, hi=None, cage=0.02):
    img = bpy.data.images.new(name, size, size, alpha=alpha, float_buffer=True, is_data=non_color)
    hi = hi or {}
    for m in {s.material for o in [*obs, *hi.values()] for s in o.material_slots}:
        nd = m.node_tree.nodes.new("ShaderNodeTexImage")
        nd.image = img
        m.node_tree.nodes.active = nd
    cycles(samples, False)
    b = bpy.context.scene.render.bake
    b.margin, b.margin_type, b.use_clear = margin, "EXTEND", False
    for h in hi.values():
        h.hide_render = True
    for o in obs:
        src = hi.get(o)
        if src:
            src.hide_render, o.hide_render = False, False
            select(o, src)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 2.5)
            src.hide_render = True
        else:
            select(o)
            bpy.ops.object.bake(type=kind)
    a = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(size, size, 4)[::-1]


def text_image(marks, box, px=9):
    """Marking sheet for a weapon. marks: (side, y mm, z mm of the top of the text, height mm, text); box: (y0, y1, z0, z1) mm.
    Top half is the right side of the gun, bottom half the left (mirrored so it reads correctly)."""
    y0, y1, z0, z1 = box
    w, h = int((y1 - y0) * px), int((z1 - z0) * px)
    im = Image.new("L", (w, h * 2), 0)
    d = ImageDraw.Draw(im)
    for side, y, z, mm, txt in marks:
        u = (y - y0) if side == "r" else (y1 - y)
        d.text((u * px, (z1 - z) * px + (0 if side == "r" else h)), txt, fill=255, font=ImageFont.truetype(FONT, int(mm * px * 1.35)))
    a = np.asarray(im, np.float32)[::-1] / 255
    img = bpy.data.images.new("marks", w, h * 2, float_buffer=True, is_data=True)
    img.pixels.foreach_set(np.repeat(a[..., None], 4, 2).ravel())
    return img


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def write(path, a, size=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size:  # band by band: Pillow would multiply the colours by alpha, which is zero wherever no camouflage goes
        im = Image.merge(im.mode, [b.resize((size, size), Image.LANCZOS) for b in im.split()])
    im.save(path, quality=95, method=5, exact=True)


def graphs_for(obs, decal=None, surfaces=None, **kw):
    table = {**SURFACES, **(surfaces or {})}
    mats = {s.material for o in obs for s in o.material_slots}
    out = {}
    for m in mats:
        spec = table[m.name.split(":")[0].split(".")[0]]
        out[m] = spec(m, **kw) if callable(spec) else surface(m, spec, decal, **kw)  # a function builds its own graph
    return out


def look(obs, path, decal=None, surfaces=None, **view):
    """Quick inspection render straight from the procedural graphs, without baking."""
    for g in graphs_for(obs, decal, surfaces).values():
        t = g[0]
        sep = [t.n("SeparateColor", k, i0=g[2]) for k in range(3)]
        lit = dict(Emission_Color=g[5], Emission_Strength=6.0) if len(g) > 5 else {}
        t.t.links.new(t.n("BsdfPrincipled", Base_Color=t.mix((0, 0, 0), g[1], sep[0]), Roughness=sep[1], Metallic=sep[2], Normal=g[3], **lit), t.out.inputs[0])
    preview(obs, path, **view)


def bake_set(obs, out, size=2048, lo=512, decal=None, surfaces=None, spp=(6, 8, 8), hi=None, cage=0.02, **kw):
    """Bake albedo (alpha = camo mask), ORM and normal maps for objects that share one atlas."""
    graphs = graphs_for([*obs, *(hi or {}).values()], decal, surfaces, **kw)
    far = dict(hi=hi, cage=cage)

    def wire(socket):
        for m, g in graphs.items():
            t = g[0]
            t.t.links.new(t.n("Emission", Color=socket(g)), t.out.inputs[0])
    wire(lambda g: g[1])
    col = bake_image(obs, "c", size, "EMIT", spp[0], **far)
    wire(lambda g: g[2])
    orm = bake_image(obs, "o", size, "EMIT", spp[1], **far)
    wire(lambda g: g[4])
    msk = bake_image(obs, "m", size // 2, "EMIT", 2, **far)
    if any(len(g) > 5 for g in graphs.values()):  # surfaces that shine by themselves
        wire(lambda g: g[5] if len(g) > 5 else (0, 0, 0, 1))
        write(f"{out}_glow.webp", srgb(bake_image(obs, "g", size // 2, "EMIT", 4, **far)[..., :3]))
    for m, g in graphs.items():
        g[0].t.links.new(g[0].n("BsdfDiffuse", Normal=g[3]), g[0].out.inputs[0])
    nrm = bake_image(obs, "n", size, "NORMAL", spp[2], **far)
    mk = np.asarray(Image.fromarray(msk[..., 0]).resize((size, size), Image.BILINEAR))
    for sfx, s in (("", None), ("_lo", lo)):
        if s is None or lo:
            write(f"{out}{sfx}_albedo.webp", np.concatenate([srgb(col[..., :3]), mk[..., None]], -1), s)
            write(f"{out}{sfx}_orm.webp", orm[..., :3], s)
            write(f"{out}{sfx}_normal.webp", nrm[..., :3], s)


def preview(obs, path, tex=None, cam=(-0.55, 0.16, 0.14), look=(0, 0.1, 0.02), fov=30, res=(1500, 640), samples=24, sun=9.0, world=(0.10, 0.11, 0.125)):
    """Three-point lit render for inspection, using the baked maps if given."""
    sc = cycles(samples)
    if tex:
        m = bpy.data.materials.new("preview")
        t = Tree(m)
        load = lambda s, c: t.n("TexImage", _set=dict(image=_img(f"{tex}_{s}.webp", c)))
        orm = load("orm", "Non-Color")
        sep = [t.n("SeparateColor", k, i0=orm) for k in range(3)]
        b = t.n("BsdfPrincipled", Base_Color=t.mix((0, 0, 0), load("albedo", "sRGB"), sep[0]), Roughness=sep[1], Metallic=sep[2],
                Normal=t.n("NormalMap", Color=load("normal", "Non-Color")))
        t.t.links.new(b, t.out.inputs[0])
        for o in obs:
            for s in o.material_slots:
                s.material = m
    from mathutils import Vector
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1
    sc.world = w
    span = max(max(o.dimensions) for o in obs)
    made = []
    for loc, e, s, c in (((-1.1, 0.6, 1.3), 34, 0.8, (1, 0.96, 0.9)), ((1.2, -0.8, 0.9), 20, 0.5, (0.6, 0.75, 1)), ((-0.9, -1.2, 0.2), 12, 1.2, (1, 0.8, 0.6))):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size, l.color = e * sun / 3 * span ** 2, s * span, c
        o = bpy.data.objects.new("l", l)
        o.location = Vector(loc) * span + Vector(look)
        o.rotation_euler = (Vector(look) - o.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
        made.append(o)
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    c.data.angle = math.radians(fov)
    c.location = cam
    c.data.clip_start = 0.01
    c.rotation_euler = (Vector(look) - c.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c)
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = path
    sc.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True)
    for o in made + [c]:
        bpy.data.objects.remove(o)


def _img(path, space):
    i = bpy.data.images.load(path, check_existing=True)
    i.colorspace_settings.name = space
    return i
