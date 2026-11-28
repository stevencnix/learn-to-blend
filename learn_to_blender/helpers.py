"""Shared helpers for lesson checks, "Show Me" solutions and reference builders.

Everything here is written against plain data APIs (bpy.data / bmesh) where
possible so that checks can run from a timer and solutions can run headless.
"""

import math
from contextlib import contextmanager

import bpy
import bmesh
from mathutils import Vector, Matrix


# ---------------------------------------------------------------------------
# Generic
# ---------------------------------------------------------------------------

def is_ref(ob):
    """True for objects owned by the reference model / tutor."""
    try:
        return bool(ob.get("ltb_ref"))
    except ReferenceError:
        return False


def user_objects(s, type=None):
    """Objects in the lesson scene that belong to the learner."""
    out = []
    for ob in s.scene.objects:
        if is_ref(ob):
            continue
        if type and ob.type != type:
            continue
        out.append(ob)
    return out


def new_objects(s, type=None):
    """Learner objects created since the current step began."""
    before = s.snap.get("objects", set())
    return [o for o in user_objects(s, type) if o.name not in before]


def first(seq):
    for x in seq:
        return x
    return None


def active(s):
    vl = s.view_layer
    return vl.objects.active if vl else None


def selected(s):
    return [o for o in user_objects(s) if o.select_get(view_layer=s.view_layer)]


def mode(s):
    ob = active(s)
    return ob.mode if ob else 'OBJECT'


def find_by_name(s, *parts, type=None):
    parts = [p.lower() for p in parts]
    for o in user_objects(s, type):
        n = o.name.lower()
        if any(p in n for p in parts):
            return o
    return None


# ---------------------------------------------------------------------------
# Mode / selection management (used by solutions)
# ---------------------------------------------------------------------------

def make_active(s, ob, only=True):
    vl = s.view_layer
    if only:
        for o in s.scene.objects:
            try:
                o.select_set(False, view_layer=vl)
            except (RuntimeError, AttributeError):
                pass
    ob.hide_set(False)
    ob.select_set(True)
    vl.objects.active = ob


def set_mode(s, ob, m):
    """Put `ob` into mode `m` ('OBJECT', 'EDIT', 'SCULPT', 'POSE', ...)."""
    cur = active(s)
    if cur is not None and cur.mode != 'OBJECT' and (cur != ob or m == 'OBJECT'):
        with s.override():
            bpy.ops.object.mode_set(mode='OBJECT')
    if m == 'OBJECT':
        if ob is not None:
            make_active(s, ob)
        return
    make_active(s, ob)
    if ob.mode != m:
        with s.override():
            bpy.ops.object.mode_set(mode=m)


@contextmanager
def edit_bm(s, ob):
    """Enter edit mode on ob and yield its live BMesh; writes back on exit."""
    set_mode(s, ob, 'EDIT')
    bm = bmesh.from_edit_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    yield bm
    bm.normal_update()
    bmesh.update_edit_mesh(ob.data)


@contextmanager
def read_bm(ob):
    """Yield a read-only BMesh of ob's current mesh (edit-mode aware)."""
    if ob.mode == 'EDIT' and ob.type == 'MESH':
        bm = bmesh.from_edit_mesh(ob.data)
        yield bm
    else:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        try:
            yield bm
        finally:
            bm.free()


def counts(ob):
    """(verts, edges, faces) of a mesh object, live even in Edit Mode."""
    if ob is None or ob.type != 'MESH':
        return (0, 0, 0)
    if ob.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(ob.data)
        return (len(bm.verts), len(bm.edges), len(bm.faces))
    m = ob.data
    return (len(m.vertices), len(m.edges), len(m.polygons))


def select_mode(s):
    ts = s.scene.tool_settings
    v, e, f = ts.mesh_select_mode
    return 'VERT' if v and not (e or f) else 'EDGE' if e and not (v or f) else 'FACE' if f and not (v or e) else 'MIXED'


def bounds(ob, world=True):
    """(min Vector, max Vector) of mesh verts, live in Edit Mode."""
    with read_bm(ob) as bm:
        mw = ob.matrix_world if world else Matrix.Identity(4)
        pts = [mw @ v.co for v in bm.verts]
    if not pts:
        z = Vector((0, 0, 0))
        return z, z
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def size(ob):
    mn, mx = bounds(ob, world=False)
    d = mx - mn
    return Vector((d.x * abs(ob.scale.x), d.y * abs(ob.scale.y), d.z * abs(ob.scale.z)))


def geo_hash(ob):
    """Cheap fingerprint of vertex positions (to detect "has it been edited?")."""
    with read_bm(ob) as bm:
        t = 0.0
        for i, v in enumerate(bm.verts):
            t += (v.co.x * 1.3 + v.co.y * 2.7 + v.co.z * 3.1) * ((i % 97) + 1)
        return round(t, 4), len(bm.verts)


def top_face(bm):
    return max(bm.faces, key=lambda f: (f.calc_center_median().z, f.normal.z))


def extrude_faces(bm, faces, vec):
    res = bmesh.ops.extrude_face_region(bm, geom=list(faces))
    verts = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector(vec), verts=verts)
    bmesh.ops.delete(bm, geom=list(faces), context='FACES_ONLY')
    new_faces = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    return verts, new_faces


def scale_verts(bm, verts, factor, center=None):
    verts = list(verts)
    if center is None:
        center = sum((v.co for v in verts), Vector()) / max(1, len(verts))
    f = Vector(factor) if not isinstance(factor, (int, float)) else Vector((factor,) * 3)
    for v in verts:
        d = v.co - center
        v.co = center + Vector((d.x * f.x, d.y * f.y, d.z * f.z))


def loop_cut(bm, axis, cuts=1):
    """Cut every edge that runs along `axis` (a simple loop-cut for boxy meshes)."""
    i = "xyz".index(axis)
    edges = []
    for e in bm.edges:
        d = (e.verts[1].co - e.verts[0].co)
        if d.length > 1e-6 and abs(d.normalized()[i]) > 0.99:
            edges.append(e)
    if edges:
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
    return len(edges)


def deselect_all(bm):
    for f in bm.faces:
        f.select = False
    for e in bm.edges:
        e.select = False
    for v in bm.verts:
        v.select = False


def select_faces(bm, faces):
    deselect_all(bm)
    for f in faces:
        f.select = True


# ---------------------------------------------------------------------------
# Primitive builders (bmesh, no operators)
# ---------------------------------------------------------------------------

def bm_cube(bm, size=2.0):
    bmesh.ops.create_cube(bm, size=size)


def bm_cylinder(bm, radius=1.0, depth=2.0, segments=32, cap=True):
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)


def bm_cone(bm, r1=1.0, r2=0.0, depth=2.0, segments=32):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=r1, radius2=r2, depth=depth)


def bm_uvsphere(bm, radius=1.0, u=32, v=16):
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=radius)


def bm_icosphere(bm, radius=1.0, subdiv=2):
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)


def bm_plane(bm, size=2.0, subdiv=0):
    bmesh.ops.create_grid(bm, x_segments=subdiv + 1, y_segments=subdiv + 1, size=size / 2)


def bm_torus(bm, major=1.0, minor=0.25, seg=48, ring=12):
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            rr = major + minor * math.cos(b)
            row.append(bm.verts.new((rr * ca, rr * sa, minor * math.sin(b))))
        rows.append(row)
    for i in range(seg):
        for j in range(ring):
            a, b = rows[i][j], rows[(i + 1) % seg][j]
            c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
            bm.faces.new((a, b, c, d))
    bm.normal_update()


def mesh_object(name, bm_fn, collection, **kw):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm_fn(bm, **kw)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def shade_smooth(ob, smooth=True):
    if ob.type == 'MESH':
        ob.data.shade_smooth() if smooth else ob.data.shade_flat()


def is_smooth(ob):
    if ob.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(ob.data)
        fs = bm.faces
        return len(fs) > 0 and sum(f.smooth for f in fs) > 0.9 * len(fs)
    p = ob.data.polygons
    return len(p) > 0 and sum(f.use_smooth for f in p) > 0.9 * len(p)


# ---------------------------------------------------------------------------
# Modifiers
# ---------------------------------------------------------------------------

def mod(ob, type):
    if ob is None:
        return None
    for m in ob.modifiers:
        if m.type == type:
            return m
    return None


def mods(ob, type=None):
    return [m for m in ob.modifiers if type is None or m.type == type] if ob else []


def add_mod(ob, type, name=None, **props):
    m = ob.modifiers.new(name or type.title(), type)
    for k, v in props.items():
        setattr(m, k, v)
    return m


def has_smooth_by_angle(ob):
    for m in ob.modifiers:
        if m.type == 'NODES' and m.node_group and "Smooth by Angle" in m.node_group.name:
            return True
    return False


# ---------------------------------------------------------------------------
# Materials & nodes
# ---------------------------------------------------------------------------

def material(ob, slot=0):
    if ob is None or not ob.material_slots or len(ob.material_slots) <= slot:
        return None
    return ob.material_slots[slot].material


def nodes_of(tree, idname):
    return [n for n in tree.nodes if n.bl_idname == idname] if tree else []


def principled(mat):
    if mat is None or mat.node_tree is None:
        return None
    return first(nodes_of(mat.node_tree, 'ShaderNodeBsdfPrincipled'))


def is_linked(tree, from_idname, to_idname=None, to_socket=None):
    """True if some link goes from a node of type from_idname to to_idname[socket]."""
    if tree is None:
        return False
    for l in tree.links:
        if l.from_node.bl_idname != from_idname:
            continue
        if to_idname and l.to_node.bl_idname != to_idname:
            continue
        if to_socket and l.to_socket.name != to_socket:
            continue
        return True
    return False


def upstream_has(tree, node, idname, depth=8):
    """Does any node feeding into `node` (recursively) have bl_idname idname?"""
    if node is None or depth <= 0:
        return False
    for s in node.inputs:
        for l in s.links:
            if l.from_node.bl_idname == idname or upstream_has(tree, l.from_node, idname, depth - 1):
                return True
    return False


def upstream(socket, depth=16):
    """Every (node, output socket) feeding `socket`, recursively, nearest first."""
    out = []
    if depth <= 0:
        return out
    for l in socket.links:
        out.append((l.from_node, l.from_socket))
        for i in l.from_node.inputs:
            out += upstream(i, depth - 1)
    return out


def upstream_nodes(socket, depth=16):
    return [n for n, _ in upstream(socket, depth)]


def upstream_ids(socket, depth=16):
    return {n.bl_idname for n, _ in upstream(socket, depth)}


def node(tree, idname, loc=(0, 0), key=None):
    """Reuse the node tagged `key` (or, without a key, the first of that type), else add one.

    Show Me solutions use this so running a solve twice doesn't pile up duplicate nodes."""
    for n in tree.nodes:
        if n.bl_idname == idname and (key is None or n.get("ltb") == key):
            return n
    n = tree.nodes.new(idname)
    n.location = loc
    if key:
        n["ltb"] = key
    return n


def sock_in(node, name):
    """The enabled input called `name` (nodes like Mix hide sockets of other data types)."""
    return next(i for i in node.inputs if i.enabled and i.name == name)


def sock_out(node, name=None):
    return next(o for o in node.outputs if o.enabled and (name is None or o.name == name))


def output_node(tree):
    """The active Material Output node."""
    if tree is None:
        return None
    return next((n for n in tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output),
                None) or first(nodes_of(tree, 'ShaderNodeOutputMaterial'))


def material_tree(ob, slot=0):
    m = material(ob, slot)
    return m.node_tree if m and m.node_tree else None


def empty_material(name):
    """A node material with only a Material Output (for emission, volume and custom shaders)."""
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    t = m.node_tree
    for n in list(t.nodes):
        if n.bl_idname != 'ShaderNodeOutputMaterial':
            t.nodes.remove(n)
    return m


def new_material(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    p = principled(m)
    if p:
        p.inputs["Base Color"].default_value = (*color[:3], 1.0)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color[:3], 1.0)
    return m


def assign_material(ob, mat):
    if ob.data.materials:
        ob.data.materials[0] = mat
    else:
        ob.data.materials.append(mat)


def base_color(mat):
    p = principled(mat)
    if p is None:
        return mat.diffuse_color[:3] if mat else (0, 0, 0)
    return tuple(p.inputs["Base Color"].default_value)[:3]


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------

def fcurves(id_data):
    """All F-curves of an ID's action (works with layered actions in 4.4+)."""
    ad = getattr(id_data, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and not getattr(act, "is_action_layered", False):
        return list(act.fcurves)
    out = []
    slot = getattr(ad, "action_slot", None)
    for layer in act.layers:
        for strip in layer.strips:
            try:
                if slot is not None:
                    cb = strip.channelbag(slot)
                    if cb:
                        out.extend(cb.fcurves)
                else:
                    for cb in strip.channelbags:
                        out.extend(cb.fcurves)
            except Exception:
                pass
    return out


def keyed_frames(id_data, path, index=None):
    frames = set()
    for fc in fcurves(id_data):
        if fc.data_path == path and (index is None or fc.array_index == index):
            for k in fc.keyframe_points:
                frames.add(round(k.co.x))
    return sorted(frames)


def fcurve(id_data, path, index=0):
    for fc in fcurves(id_data):
        if fc.data_path == path and fc.array_index == index:
            return fc
    return None


# ---------------------------------------------------------------------------
# Viewport (navigation lessons)
# ---------------------------------------------------------------------------

def view3d(s):
    """(area, space, region_3d) of the largest 3D viewport, or (None,)*3."""
    best = None
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                if best is None or area.width * area.height > best.width * best.height:
                    best = area
    if best is None:
        return None, None, None
    sp = best.spaces.active
    return best, sp, sp.region_3d


def view_snapshot(s):
    _, sp, rv = view3d(s)
    if rv is None:
        return None
    return dict(rot=tuple(rv.view_rotation), dist=rv.view_distance,
                loc=tuple(rv.view_location), persp=rv.view_perspective,
                shading=sp.shading.type)


def view_rot_delta(s):
    _, _, rv = view3d(s)
    b = s.snap.get("view")
    if rv is None or not b:
        return 0.0
    from mathutils import Quaternion
    return Quaternion(b["rot"]).rotation_difference(rv.view_rotation).angle


def view_axis_is(s, axis):
    """Is the viewport looking along a canonical axis? axis in FRONT, TOP, RIGHT..."""
    _, _, rv = view3d(s)
    if rv is None:
        return False
    d = rv.view_rotation @ Vector((0, 0, -1))  # view direction
    want = {'FRONT': (0, 1, 0), 'BACK': (0, -1, 0), 'RIGHT': (-1, 0, 0),
            'LEFT': (1, 0, 0), 'TOP': (0, 0, -1), 'BOTTOM': (0, 0, 1)}[axis]
    return d.dot(Vector(want)) > 0.995


def gn_input_id(mod, name):
    """Identifier of a Geometry Nodes modifier input, looked up by its display name."""
    for it in mod.node_group.interface.items_tree:
        if getattr(it, "in_out", "") == 'INPUT' and it.name == name:
            return it.identifier
    return None


def gn_get(mod, name):
    """Value of a Geometry Nodes modifier input (Blender 5 stores these on mod.properties.inputs)."""
    idn = gn_input_id(mod, name)
    sock = getattr(mod.properties.inputs, idn, None) if idn else None
    return sock.value if sock is not None else None


def gn_set(mod, name, value):
    idn = gn_input_id(mod, name)
    sock = getattr(mod.properties.inputs, idn, None) if idn else None
    if sock is not None:
        sock.value = value


def look_at(loc, target):
    """Euler rotation that points a camera or light at `loc` towards `target`."""
    return (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def layer_collection(view_layer, name):
    """The LayerCollection (exclude/holdout/hide flags) of the first collection whose name starts with `name`."""
    def walk(lc):
        if lc.collection.name.lower().startswith(name.lower()):
            return lc
        for ch in lc.children:
            r = walk(ch)
            if r:
                return r
        return None
    for ch in view_layer.layer_collection.children:
        r = walk(ch)
        if r:
            return r
    return None


def any_area(ui_type=None, type=None):
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if type and a.type == type:
                return a
            if ui_type and getattr(a, "ui_type", None) == ui_type:
                return a
    return None


def shading_type(s):
    _, sp, _ = view3d(s)
    return sp.shading.type if sp else None
