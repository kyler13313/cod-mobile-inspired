"""Quick shape check with Cycles, flat colours only.
/opt/bpy/bin/python art/preview.py out.png "airframe()" [camera x,y,z target x,y,z]      one or more props laid out in a row
"""
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

import props
import props_arctic
import props_lab
from mapkit import add_attributes, load_means
from modlib import merge, reset, to_object


def shoot(path, cam, aim, lens=40, size=(960, 540), spp=24, sky=0.9):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = spp
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x, sc.render.resolution_y = size
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = sky
    sc.world = w
    d = bpy.data.lights.new("s", "SUN")
    d.energy, d.angle = 3.0, 0.02
    o = bpy.data.objects.new("s", d)
    o.rotation_euler = Vector((0.5, 0.65, -0.75)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    c = bpy.data.cameras.new("c")
    c.lens = lens
    k = bpy.data.objects.new("c", c)
    k.location = cam
    k.rotation_euler = (Vector(aim) - Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(k)
    sc.camera = k
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def flat_material():
    m = bpy.data.materials.new("flat")
    m.use_nodes = True
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "alb"
    p = nt.nodes["Principled BSDF"]
    nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(a.outputs["Color"], p.inputs["Emission Color"])
    nt.links.new(a.outputs["Alpha"], p.inputs["Emission Strength"])
    p.inputs["Roughness"].default_value = 0.5
    return m


if __name__ == "__main__":
    out, what = sys.argv[1:3]
    reset()
    load_means()
    x, parts = 0.0, []
    items = [eval(w, {**vars(props), **vars(props_lab), **vars(props_arctic)}) for w in what.split(";")]
    for p in items:
        g = p.geo if hasattr(p, "geo") else p
        lo, hi = g.co[:, 0].min(), g.co[:, 0].max()
        parts.append(g.at((x - lo, 0, 0)))
        x += hi - lo + 0.4
    g = merge(parts + [props.plane(-20, x + 20, -20, 20, -0.001, "concrete_floor")])
    ob = to_object(g, "p", sharp=40)
    add_attributes(ob, g, np.ones(len(g.fs), np.float32))
    ob.data.materials.clear()
    ob.data.materials.append(flat_material())
    ob.data.polygons.foreach_set("material_index", np.zeros(len(ob.data.polygons), np.int32))
    v = [float(k) for a in sys.argv[3:5] for k in a.split(",")] if len(sys.argv) > 4 else [x * 0.35, -x * 0.95 - 1, x * 0.4 + 0.6, x / 2 - 0.2, 0, 0.7]
    shoot(out, v[:3], v[3:])
