"""Building blocks shared by lesson modules."""

import math

import bpy
import bmesh
from mathutils import Vector

from .. import helpers as H
from ..engine import Step, Lesson  # noqa: F401  (re-exported for lesson modules)

__all__ = ["H", "Step", "Lesson", "math", "bpy", "bmesh", "Vector",
           "default_scene", "add_mesh", "add_light", "add_camera", "link", "ensure_world",
           "op", "new_in_step", "new_mesh_in_step", "once", "set_engine"]


def link(s, ob):
    s.scene.collection.objects.link(ob)
    return ob


def add_mesh(s, name, fn, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), select=True, **kw):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    fn(bm, **kw)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    link(s, ob)
    if select:
        H.make_active(s, ob)
    return ob


def add_light(s, name="Light", type='POINT', energy=1000, loc=(4, 1, 6), rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, type)
    ld.energy = energy
    ob = bpy.data.objects.new(name, ld)
    ob.location, ob.rotation_euler = loc, rot
    return link(s, ob)


def add_camera(s, name="Camera", loc=(7.36, -6.93, 4.96), rot=(1.109, 0, 0.815)):
    cd = bpy.data.cameras.new(name)
    ob = bpy.data.objects.new(name, cd)
    ob.location, ob.rotation_euler = loc, rot
    link(s, ob)
    s.scene.camera = ob
    return ob


def ensure_world(s, color=(0.05, 0.05, 0.05), strength=1.0):
    w = s.scene.world
    if w is None:
        w = bpy.data.worlds.new("Lesson World")
        s.scene.world = w
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    bg = next((n for n in w.node_tree.nodes if n.bl_idname == 'ShaderNodeBackground'), None) if w.node_tree else None
    if bg:
        bg.inputs[0].default_value = (*color, 1)
        bg.inputs[1].default_value = strength
    return w


def set_engine(s, name='BLENDER_EEVEE'):
    try:
        s.scene.render.engine = name
    except TypeError:
        pass


def default_scene(s, cube=True):
    """Like Blender's startup file: a cube, a light and a camera."""
    ensure_world(s)
    set_engine(s)
    add_light(s)
    add_camera(s)
    if cube:
        return add_mesh(s, "Cube", H.bm_cube)
    return None


def op(s, fn, *args, **kw):
    """Run bpy.ops.<...> with a 3D viewport context override."""
    with s.override():
        return fn(*args, **kw)


def new_in_step(s, type=None, pred=None):
    for o in H.new_objects(s, type):
        if pred is None or pred(o):
            return o
    return None


def new_mesh_in_step(s, verts=None, pred=None):
    def p(o):
        if verts is not None and H.counts(o)[0] not in (verts if isinstance(verts, (set, tuple, list)) else (verts,)):
            return False
        return pred(o) if pred else True
    return new_in_step(s, 'MESH', p)


def once(s, key, value):
    """Store a baseline value once per step (in s.snap)."""
    if key not in s.snap:
        s.snap[key] = value
    return s.snap[key]
