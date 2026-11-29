"""Project: The Workshop - a detailed bicycle-repair workshop in afternoon sun, built in layered detail passes.

The project teaches how environment artists reach a high level of detail: plan the shot and its detail zones,
block it out, then build in passes (the room's big shapes, the hero workbench, the bicycle, small things and
story, surfaces and wear, light and air, and a final pass with a person, the camera and the learner's own
detail checklist). Photographic CC0 textures and scanned props come from Poly Haven (downloaded on demand by
learn_to_blender.assets); the person comes from MPFB with the CC0 MakeHuman packs; the room, workbench,
bicycle, repair stand and window are modelled in the lessons.

Layout (metres): the room is 8 m wide (x -4..4), 10 m deep (y 0..10) and 3.8 m high. A tall steel-framed window
in the left wall (y 2.6-6.8, z 1.15-3.2) lets the low afternoon sun in over the workbench, which runs along that
wall. A bicycle stands on a repair stand in front of the bench. The camera stands near the front-right corner and
looks diagonally across the room towards the bench, the bike and the pegboard on the back wall.
"""

import os

from mathutils import Matrix

from ._common import *
from .p01_subway import ensure_coll, chk_coll_active, solve_coll, chk_lens_fx
from .t12_suite import chk_glare_type
from . import d_detail as D
from .. import assets as A

TRACK = "Year 4: Project · The Workshop"
PROJECT = "Workshop"

ROOM_X, ROOM_Y, ROOM_Z = 4.0, 10.0, 3.8
WIN_Y = (2.6, 6.8)
WIN_Z = (1.15, 3.2)
CAM_LOC = (2.4, 0.8, 1.55)
CAM_TARGET = (-2.2, 6.6, 1.15)
BENCH_X = (-4.0, -2.7)            # workbench zone (object centres)
BENCH_Y = (2.8, 7.0)
BIKE_X = (-2.4, -0.4)             # bicycle zone
BIKE_Y = (3.6, 6.4)
PEG_Y = 9.9                       # pegboard on the back wall
SUN_DIR = Vector((0.86, 0.22, -0.46)).normalized()
WARM = (1.0, 0.72, 0.45)
TUNGSTEN = (1.0, 0.62, 0.32)


# ===========================================================================
# Small building blocks
# ===========================================================================

def _link(o, coll):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    return o


def _mesh_obj(name, fn, coll, loc=(0, 0, 0), rot=(0, 0, 0), mats=()):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    fn(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, rot
    coll.objects.link(o)
    for m in mats:
        me.materials.append(m)
    return o


def _box(bm, centre, size, mat=0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=r["verts"])
    bmesh.ops.translate(bm, vec=centre, verts=r["verts"])
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat
    return r


def _cyl(bm, centre, radius, depth, segments=16, mat=0, axis=None, radius2=None):
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
    if axis == 'X':
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=r["verts"])
    elif axis == 'Y':
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=r["verts"])
    bmesh.ops.translate(bm, vec=centre, verts=r["verts"])
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat
    return r


def _torus_x(bm, centre, major, minor, seg=48, ring=8, mat=0):
    """A torus whose axis is X (a wheel standing in the YZ plane)."""
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            rr = major + minor * math.cos(b)
            row.append(bm.verts.new((centre[0] + minor * math.sin(b), centre[1] + rr * math.cos(a),
                                     centre[2] + rr * math.sin(a))))
        verts.append(row)
    for i in range(seg):
        for j in range(ring):
            f = bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % ring],
                              verts[i][(j + 1) % ring]))
            f.material_index = mat


def neon(name, color, strength=12.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = H.empty_material(name)
        t = m.node_tree
        em = t.nodes.new('ShaderNodeEmission')
        em.inputs["Color"].default_value = (*color, 1)
        em.inputs["Strength"].default_value = strength
        t.links.new(em.outputs[0], H.output_node(t).inputs["Surface"])
    return m


def mat(name, color, rough=0.5, metal=0.0):
    return bpy.data.materials.get(name) or H.new_material(name, color, rough, metal)


def _bb(o):
    """World-space (min, max) of an object's evaluated bounding box: cheap enough to call every tick."""
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _centre(o):
    mn, mx = _bb(o)
    return (mn + mx) / 2


def _dims(o):
    mn, mx = _bb(o)
    return mx - mn


def _in(o, xs, ys):
    c = _centre(o)
    return xs[0] <= c.x <= xs[1] and ys[0] <= c.y <= ys[1]


def _in_bench(o):
    return _in(o, BENCH_X, BENCH_Y)


def _in_bike(o):
    return _in(o, BIKE_X, BIKE_Y)


def _meshes(s, pred):
    return [o for o in H.user_objects(s, 'MESH') if pred(o)]


def _coll(s, name):
    return ensure_coll(s, name, activate=False)


def _textured(m, socket="Base Color"):
    p = H.principled(m) if m else None
    return bool(p and 'ShaderNodeTexImage' in H.upstream_ids(p.inputs[socket]))


def _volume_node(o):
    m = H.material(o)
    out = H.output_node(m.node_tree) if m and m.node_tree else None
    if out and out.inputs["Volume"].is_linked:
        return out.inputs["Volume"].links[0].from_node
    return None


def _ph_placed(s):
    """Scanned Poly Haven props placed in the scene (their root objects)."""
    return [o for o in H.user_objects(s, 'MESH') if o.get("ph_id")]


# ===========================================================================
# Pass 0: blockout and camera
# ===========================================================================

BLOCKOUT = [("Blockout Floor", (0, ROOM_Y / 2, -0.1), (2 * ROOM_X, ROOM_Y, 0.2)),
            ("Blockout Left Wall", (-ROOM_X - 0.125, ROOM_Y / 2, ROOM_Z / 2), (0.25, ROOM_Y, ROOM_Z)),
            ("Blockout Back Wall", (0, ROOM_Y + 0.125, ROOM_Z / 2), (2 * ROOM_X, 0.25, ROOM_Z)),
            ("Blockout Bench", (-3.6, 4.7, 0.46), (0.8, 3.4, 0.92)),
            ("Blockout Bike", (-1.4, 5.0, 0.85), (0.5, 1.75, 1.2))]


def build_blockout(s, coll, which=None):
    out = []
    for name, c, size in BLOCKOUT:
        if which is None or name in which:
            out.append(_mesh_obj(name, lambda bm, c=c, size=size: _box(bm, c, size), coll))
    return out


def is_floor(o):
    mn, mx = _bb(o)
    d = mx - mn
    return d.x >= 6 and d.y >= 8 and d.z < 0.6 and abs(mx.z) < 0.2


def is_left_wall(o):
    d, c = _dims(o), _centre(o)
    return c.x < -ROOM_X + 0.5 and d.y >= 8 and d.z >= 3 and d.x < 1


def is_back_wall(o):
    d, c = _dims(o), _centre(o)
    return c.y > ROOM_Y - 0.5 and d.x >= 6 and d.z >= 3 and d.y < 1


def is_bench_block(o):
    return _in_bench(o) and 0.7 <= _dims(o).z <= 1.1 and _dims(o).y >= 2


def is_bike_block(o):
    d = _dims(o)
    return _in_bike(o) and 0.8 <= d.z <= 1.5 and 1.3 <= d.y <= 2.2


BLOCK_TESTS = (is_floor, is_left_wall, is_back_wall, is_bench_block, is_bike_block)


def build_camera(s, dof=True):
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = CAM_LOC
    c.rotation_euler = H.look_at(CAM_LOC, CAM_TARGET)
    c.data.lens = 30
    c.data.dof.use_dof = dof
    c.data.dof.focus_distance = (Vector((-1.4, 5.0, 0.9)) - Vector(CAM_LOC)).length    # the bike
    c.data.dof.aperture_fstop = 4.0
    s.scene.camera = c
    r = s.scene.render
    r.resolution_x, r.resolution_y = 1920, 1080
    return c


def build_world(s, render=True):
    ensure_world(s, (0.05, 0.06, 0.08), 1.0)
    set_engine(s, 'CYCLES')
    vs = s.scene.view_settings
    vs.view_transform = 'AgX'
    vs.exposure = 0.8
    if not render:
        return
    cy = s.scene.cycles
    cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.use_denoising = 256, True, 0.02, True
    cy.max_bounces, cy.diffuse_bounces, cy.volume_bounces = 8, 4, 1


# ===========================================================================
# Pass 1: the room's big shapes
# ===========================================================================

def _room_mats():
    return {"wall": mat("Brick Wall", (0.7, 0.68, 0.64), 0.8),
            "floor": mat("Concrete Floor", (0.4, 0.39, 0.37), 0.7),
            "timber": mat("Timber", (0.25, 0.16, 0.09), 0.7),
            "steel": mat("Window Steel", (0.08, 0.1, 0.1), 0.45, 0.8),
            "door": mat("Door Paint", (0.12, 0.2, 0.16), 0.55)}


def build_shell(s, coll=None):
    """Floor, back, right and front walls and the ceiling, all with real thickness, and a back door."""
    coll = coll or _coll(s, "Room")
    m = _room_mats()
    out = [_mesh_obj("Floor", lambda bm: _box(bm, (0, ROOM_Y / 2, -0.1), (2 * ROOM_X + 0.5, ROOM_Y + 0.5, 0.2)),
                     coll, mats=[m["floor"]]),
           _mesh_obj("Back Wall", lambda bm: _box(bm, (0, ROOM_Y + 0.125, ROOM_Z / 2), (2 * ROOM_X + 0.5, 0.25, ROOM_Z)),
                     coll, mats=[m["wall"]]),
           _mesh_obj("Right Wall", lambda bm: _box(bm, (ROOM_X + 0.125, ROOM_Y / 2, ROOM_Z / 2), (0.25, ROOM_Y, ROOM_Z)),
                     coll, mats=[m["wall"]]),
           _mesh_obj("Front Wall", lambda bm: _box(bm, (0, -0.125, ROOM_Z / 2), (2 * ROOM_X + 0.5, 0.25, ROOM_Z)),
                     coll, mats=[m["wall"]]),
           _mesh_obj("Ceiling", lambda bm: _box(bm, (0, ROOM_Y / 2, ROOM_Z + 0.1), (2 * ROOM_X + 0.5, ROOM_Y + 0.5, 0.2)),
                     coll, mats=[m["timber"]])]
    door = _mesh_obj("Back Door", lambda bm: (_box(bm, (2.6, ROOM_Y - 0.02, 1.05), (1.0, 0.06, 2.1)),
                                              _box(bm, (2.25, ROOM_Y - 0.07, 1.0), (0.04, 0.05, 0.14))),
                     coll, mats=[m["door"]])
    return out + [door]


def build_left_wall(s, coll=None):
    """The left wall, with its window cut by a Boolean (Difference) with a hidden box."""
    coll = coll or _coll(s, "Room")
    m = _room_mats()
    wall = _mesh_obj("Left Wall", lambda bm: _box(bm, (-ROOM_X - 0.125, ROOM_Y / 2, ROOM_Z / 2), (0.25, ROOM_Y, ROOM_Z)),
                     coll, mats=[m["wall"]])
    cutter = _mesh_obj("Window Cutter", lambda bm: _box(bm, (-ROOM_X - 0.125, sum(WIN_Y) / 2, sum(WIN_Z) / 2),
                                                        (0.6, WIN_Y[1] - WIN_Y[0], WIN_Z[1] - WIN_Z[0])), coll)
    cutter.display_type = 'WIRE'
    cutter.hide_render = True
    b = wall.modifiers.new("Window", 'BOOLEAN')
    b.operation, b.object = 'DIFFERENCE', cutter
    return [wall, cutter]


def build_window(s, coll=None):
    """A steel factory window: frame and glazing bars, and panes of dusty glass (two of them broken out)."""
    coll = coll or _coll(s, "Room")
    m = _room_mats()
    x = -ROOM_X - 0.06
    y0, y1 = WIN_Y
    z0, z1 = WIN_Z

    def frame(bm):
        t = 0.06
        _box(bm, (x, (y0 + y1) / 2, z0 + t / 2), (0.1, y1 - y0, t))
        _box(bm, (x, (y0 + y1) / 2, z1 - t / 2), (0.1, y1 - y0, t))
        for k in range(7):                                       # 6 columns of panes
            _box(bm, (x, y0 + t / 2 + k * (y1 - y0 - t) / 6, (z0 + z1) / 2), (0.08, t if k in (0, 6) else 0.03, z1 - z0))
        for k in range(1, 4):                                    # 4 rows
            _box(bm, (x, (y0 + y1) / 2, z0 + k * (z1 - z0) / 4), (0.08, y1 - y0, 0.03))
        _box(bm, (x + 0.12, (y0 + y1) / 2, z0 - 0.03), (0.3, y1 - y0 + 0.1, 0.05), 1)   # sill

    def panes(bm):
        pw, ph = (y1 - y0) / 6, (z1 - z0) / 4
        for i in range(6):
            for j in range(4):
                if (i, j) in ((1, 3), (4, 0)):
                    continue                                     # broken panes let the sun straight in
                _box(bm, (x, y0 + (i + 0.5) * pw, z0 + (j + 0.5) * ph), (0.005, pw - 0.03, ph - 0.03))
    return [_mesh_obj("Window Frame", frame, coll, mats=[m["steel"], mat("Sill Concrete", (0.5, 0.5, 0.48), 0.8)]),
            _mesh_obj("Window Glass", panes, coll, mats=[window_glass()])]


def window_glass():
    """Dusty glass that still lets sunlight through: a mostly transparent Principled BSDF, dirtier at the edges."""
    m = bpy.data.materials.get("Dusty Glass")
    if m is None:
        m = H.new_material("Dusty Glass", (0.6, 0.62, 0.6), 0.15)
        t = m.node_tree
        p = H.principled(m)
        nz = H.node(t, 'ShaderNodeTexNoise', (-600, -200), "dust")
        nz.inputs["Scale"].default_value = 8.0
        mr = H.node(t, 'ShaderNodeMapRange', (-350, -200))
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.05, 0.35
        t.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        t.links.new(mr.outputs["Result"], p.inputs["Alpha"])
    return m


def build_beams(s, coll=None):
    coll = coll or _coll(s, "Room")
    tim = _room_mats()["timber"]

    def fn(bm):
        for k in range(6):
            _box(bm, (0, 0.9 + k * 1.65, ROOM_Z - 0.15), (2 * ROOM_X, 0.2, 0.3))
        _box(bm, (0, ROOM_Y / 2, ROOM_Z - 0.36), (0.18, ROOM_Y, 0.12))          # a purlin under the beams
    return [_mesh_obj("Ceiling Beams", fn, coll, mats=[tim])]


# ===========================================================================
# Pass 2: the hero workbench
# ===========================================================================

def _bench_mats():
    return {"top": mat("Bench Top", (0.3, 0.2, 0.12), 0.6),
            "frame": mat("Bench Frame", (0.12, 0.17, 0.2), 0.45, 0.6),
            "drawer": mat("Drawer Paint", (0.32, 0.34, 0.3), 0.5, 0.3),
            "handle": mat("Brass", (0.75, 0.55, 0.25), 0.3, 1.0)}


def bench_coll(s):
    return _coll(s, "Workbench")


def build_bench(s, coll=None):
    coll = coll or bench_coll(s)
    m = _bench_mats()

    def fn(bm):
        _box(bm, (-3.6, 4.7, 0.9), (0.8, 3.4, 0.05), 0)            # thick wooden top
        for x in (-3.95, -3.25):
            for y in (3.05, 6.35):
                _box(bm, (x, y, 0.44), (0.06, 0.06, 0.88), 1)      # steel legs
        for y in (3.05, 6.35):
            _box(bm, (-3.6, y, 0.15), (0.76, 0.05, 0.04), 1)       # stretchers
        _box(bm, (-3.6, 4.7, 0.18), (0.72, 3.3, 0.03), 0)          # lower shelf
        _box(bm, (-3.98, 4.7, 1.05), (0.03, 3.4, 0.25), 0)         # back board
    return [_mesh_obj("Workbench", fn, coll, mats=[m["top"], m["frame"]])]


def build_drawers(s, coll=None):
    """One drawer, then an Array modifier stacks three."""
    coll = coll or bench_coll(s)
    m = _bench_mats()

    def fn(bm):
        _box(bm, (0, 0, 0), (0.6, 0.55, 0.16), 0)
        _box(bm, (0.31, 0, 0.0), (0.02, 0.16, 0.025), 1)           # handle
    o = _mesh_obj("Drawer", fn, coll, loc=(-3.6, 5.95, 0.71), mats=[m["drawer"], m["handle"]])
    a = o.modifiers.new("Array", 'ARRAY')
    a.count = 3
    a.relative_offset_displace = (0, 0, -1.08)
    return [o]


def add_bench_bevels(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o.name.startswith(("Workbench", "Drawer")) and not H.mod(o, 'BEVEL'):
            b = o.modifiers.new("Bevel", 'BEVEL')
            b.width, b.segments, b.limit_method = 0.004, 2, 'ANGLE'
            out.append(o)
    return out


def pegboard_material():
    """Pegboard holes made in the shader: a grid of dots from the fractional part of the coordinates."""
    m = bpy.data.materials.get("Pegboard")
    if m is not None:
        return m
    m = H.new_material("Pegboard", (0.55, 0.42, 0.28), 0.7)
    t = m.node_tree
    p = H.principled(m)
    tc = H.node(t, 'ShaderNodeTexCoord', (-1300, 0))
    mp = H.node(t, 'ShaderNodeMapping', (-1100, 0))
    mp.inputs["Scale"].default_value = (40, 40, 40)                # 40 holes per metre: one every 2.5 cm
    t.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    fr = H.node(t, 'ShaderNodeVectorMath', (-900, 0), "fraction")
    fr.operation = 'FRACTION'
    sub = H.node(t, 'ShaderNodeVectorMath', (-720, 0), "centre")
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    t.links.new(mp.outputs["Vector"], fr.inputs[0])
    t.links.new(fr.outputs["Vector"], sub.inputs[0])
    # the board faces -Y, so the holes live in X and Z
    sep = H.node(t, 'ShaderNodeSeparateXYZ', (-560, 0))
    t.links.new(sub.outputs["Vector"], sep.inputs[0])
    comb = H.node(t, 'ShaderNodeCombineXYZ', (-420, 0))
    t.links.new(sep.outputs["X"], comb.inputs["X"])
    t.links.new(sep.outputs["Z"], comb.inputs["Y"])
    ln = H.node(t, 'ShaderNodeVectorMath', (-280, 0), "distance")
    ln.operation = 'LENGTH'
    t.links.new(comb.outputs[0], ln.inputs[0])
    hole = H.node(t, 'ShaderNodeMath', (-140, 0), "hole")
    hole.operation = 'LESS_THAN'
    hole.inputs[1].default_value = 0.17
    t.links.new(ln.outputs["Value"], hole.inputs[0])
    mix = H.node(t, 'ShaderNodeMix', (60, 150), "board / hole")
    mix.data_type = 'RGBA'
    H.sock_in(mix, "A").default_value = (0.55, 0.42, 0.28, 1)
    H.sock_in(mix, "B").default_value = (0.01, 0.01, 0.01, 1)
    t.links.new(hole.outputs[0], H.sock_in(mix, "Factor"))
    t.links.new(H.sock_out(mix), p.inputs["Base Color"])
    bump = H.node(t, 'ShaderNodeBump', (60, -150))
    bump.inputs["Strength"].default_value = 0.6
    bump.invert = True
    t.links.new(hole.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def build_pegboard(s, coll=None):
    coll = coll or bench_coll(s)
    return [_mesh_obj("Pegboard", lambda bm: _box(bm, (-2.9, PEG_Y + 0.07, 1.65), (2.0, 0.02, 1.2)), coll,
                      mats=[pegboard_material()])]


def is_pegboard(o):
    c, d = _centre(o), _dims(o)
    return c.y > ROOM_Y - 0.6 and c.x < -0.5 and 0.6 <= d.z <= 2.0 and d.x >= 1.0 and d.y < 0.15


# ===========================================================================
# Pass 3: the bicycle on its repair stand
# ===========================================================================

BX = -1.4                          # the bike stands in the YZ plane at x = BX
HUB_Z = 0.62                       # lifted off the floor by the stand
REAR = Vector((BX, 4.49, HUB_Z))
FRONT = Vector((BX, 5.51, HUB_Z))
BB = Vector((BX, 4.92, HUB_Z - 0.07))
SEAT_TOP = Vector((BX, 4.74, HUB_Z + 0.5))
HEAD_TOP = Vector((BX, 5.36, HUB_Z + 0.46))
HEAD_BOT = Vector((BX, 5.42, HUB_Z + 0.3))


def bike_coll(s):
    return _coll(s, "Bicycle")


def _bike_mats():
    return {"tyre": mat("Tyre Rubber", (0.02, 0.02, 0.02), 0.75),
            "rim": mat("Rim Alloy", (0.7, 0.7, 0.72), 0.25, 1.0),
            "spoke": mat("Spoke Steel", (0.8, 0.8, 0.82), 0.2, 1.0),
            "paint": mat("Frame Paint", (0.55, 0.06, 0.04), 0.3, 0.2),
            "black": mat("Black Plastic", (0.015, 0.015, 0.015), 0.5),
            "leather": mat("Saddle Leather", (0.18, 0.09, 0.04), 0.45)}


def build_wheel(s, hub, name="Wheel", coll=None):
    """Tyre, rim and hub, plus one spoke repeated round the hub by an Array with an Object Offset."""
    coll = coll or bike_coll(s)
    m = _bike_mats()

    def wheel(bm):
        _torus_x(bm, (0, 0, 0), 0.33, 0.018, 48, 8, 0)             # tyre
        _torus_x(bm, (0, 0, 0), 0.305, 0.009, 48, 6, 1)            # rim
        _cyl(bm, (0, 0, 0), 0.025, 0.1, 16, 1, 'X')                # hub
    w = _mesh_obj(name, wheel, coll, loc=hub, mats=[m["tyre"], m["rim"]])
    H.shade_smooth(w)
    pivot = bpy.data.objects.new(f"{name} Spoke Pivot", None)
    pivot.empty_display_size = 0.1
    coll.objects.link(pivot)
    pivot.parent = w
    pivot.rotation_euler = (math.radians(360 / 32), 0, 0)
    sp = _mesh_obj(f"{name} Spokes", lambda bm: _box(bm, (0, 0, 0.165), (0.003, 0.003, 0.28)), coll,
                   mats=[m["spoke"]])
    sp.parent = w
    arr = sp.modifiers.new("Spokes", 'ARRAY')
    arr.use_relative_offset, arr.use_object_offset = False, True
    arr.offset_object = pivot
    arr.count = 32
    return [w, pivot, sp]


def build_wheels(s):
    return build_wheel(s, REAR, "Rear Wheel") + build_wheel(s, FRONT, "Front Wheel")


def _tube_curve(name, segments, radius, mats, coll):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', radius, 3, True
    for a, b in segments:
        sp = cu.splines.new('POLY')
        sp.points.add(1)
        sp.points[0].co = (*a, 1)
        sp.points[1].co = (*b, 1)
    for m in mats:
        cu.materials.append(m)
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    return o


def build_frame(s, coll=None):
    """The diamond frame as straight tubes (a curve with Bevel Depth), plus the fork."""
    coll = coll or bike_coll(s)
    m = _bike_mats()
    frame = _tube_curve("Bike Frame", [(BB, SEAT_TOP), (BB, HEAD_BOT), (SEAT_TOP, HEAD_TOP), (HEAD_TOP, HEAD_BOT),
                                       (BB, REAR), (SEAT_TOP + Vector((0, 0, -0.04)), REAR)], 0.014, [m["paint"]], coll)
    fork = _tube_curve("Fork", [(HEAD_BOT + Vector((0.035, 0, 0)), FRONT + Vector((0.035, 0, 0))),
                                (HEAD_BOT + Vector((-0.035, 0, 0)), FRONT + Vector((-0.035, 0, 0)))],
                       0.011, [m["paint"]], coll)
    return [frame, fork]


def build_bike_parts(s, coll=None):
    """Saddle, seatpost, stem and handlebar, chainring, cranks, pedals and a chain."""
    coll = coll or bike_coll(s)
    m = _bike_mats()
    out = [_tube_curve("Seatpost and Stem", [(SEAT_TOP, SEAT_TOP + Vector((0, -0.03, 0.12))),
                                             (HEAD_TOP, HEAD_TOP + Vector((0, 0.02, 0.1)))],
                       0.012, [m["rim"]], coll),
           _tube_curve("Handlebar", [(HEAD_TOP + Vector((-0.22, 0.06, 0.1)), HEAD_TOP + Vector((0.22, 0.06, 0.1)))],
                       0.011, [m["black"]], coll)]
    st = SEAT_TOP + Vector((0, -0.04, 0.14))
    out.append(_mesh_obj("Saddle", lambda bm: (_box(bm, (0, 0, 0), (0.15, 0.27, 0.05), 0),
                                               _box(bm, (0, 0.13, -0.005), (0.06, 0.08, 0.04), 0)),
                         coll, loc=st, mats=[m["leather"]]))
    out.append(_mesh_obj("Chainring", lambda bm: _cyl(bm, (0, 0, 0), 0.1, 0.006, 40, 0, 'X'), coll,
                         loc=BB + Vector((0.05, 0, 0)), mats=[m["rim"]]))

    def cranks(bm):
        for side, ang in ((1, 0.35), (-1, 0.35 + math.pi)):
            end = Vector((0, 0.17 * math.cos(ang), -0.17 * math.sin(ang)))
            mid = end / 2
            r = _box(bm, (side * 0.07, mid.y, mid.z), (0.015, 0.03, 0.17))
            bmesh.ops.rotate(bm, cent=(side * 0.07, mid.y, mid.z), matrix=Matrix.Rotation(-ang + math.pi / 2, 3, 'X'),
                             verts=r["verts"])
            _box(bm, (side * 0.12, end.y, end.z), (0.09, 0.07, 0.02), 1)           # pedal
    out.append(_mesh_obj("Cranks", cranks, coll, loc=BB, mats=[m["rim"], m["black"]]))
    chain = _tube_curve("Chain", [(BB + Vector((0.05, 0, 0.1)), REAR + Vector((0.05, 0, 0.035))),
                                  (BB + Vector((0.05, 0, -0.1)), REAR + Vector((0.05, 0, -0.035)))],
                        0.004, [mat("Chain Oil", (0.05, 0.05, 0.05), 0.35, 1.0)], coll)
    out.append(chain)
    return out


def build_stand(s, coll=None):
    """A repair stand: tripod legs, a post, and an arm clamping the seat tube."""
    coll = coll or bike_coll(s)
    steel = mat("Stand Blue", (0.05, 0.15, 0.35), 0.4, 0.6)
    base = Vector((BX - 0.05, 4.1, 0))
    top = Vector((BX - 0.05, 4.1, 1.0))
    clamp = SEAT_TOP + Vector((-0.05, 0, -0.15))
    legs = [(base + Vector((0, 0, 0.35)), base + Vector((0.45 * math.cos(a), 0.45 * math.sin(a), 0)))
            for a in (math.radians(90), math.radians(210), math.radians(330))]
    o = _tube_curve("Repair Stand", [(base, top), (top, clamp)] + legs, 0.018, [steel], coll)
    return [o]


def is_bike_part(o):
    return _in_bike(o) and o.type in {'MESH', 'CURVE'}


# ===========================================================================
# Pass 4: small things and story
# ===========================================================================

TOP = 0.925                         # bench top height

BENCH_PROPS = [("bench_vice_01", (-3.55, 3.3, TOP), 90),
               ("small_oil_can_01", (-3.5, 4.2, TOP), 20), ("lubricant_spray", (-3.75, 4.35, TOP), 0),
               ("measuring_tape_01", (-3.35, 5.0, TOP), 40), ("cleaner_tin_01", (-3.8, 6.5, TOP), 0),
               ("retro_multimeter", (-3.45, 6.25, TOP), 70), ("can_rusted", (-3.85, 3.7, TOP), 0),
               ("Drill_01", (-3.3, 4.6, TOP), 40), ("garden_gloves_01", (-3.7, 5.0, TOP), -20)]
PEG_TOOLS = [("adjustable_wrench", (-3.6, PEG_Y, 1.7), (90, 0, 90)), ("combination_wrench", (-3.35, PEG_Y, 1.75), (90, 0, 90)),
             ("pliers", (-3.05, PEG_Y, 1.6), (90, 0, 0)), ("flathead_screwdriver", (-2.8, PEG_Y, 1.7), (90, 0, 0)),
             ("ratchet_wrench", (-2.5, PEG_Y, 1.75), (90, 0, 90)), ("cross_pein_hammer", (-2.15, PEG_Y, 1.6), (90, 0, 0)),
             ("screwdrivers_02", (-3.7, PEG_Y, 1.35), (90, 0, 90)), ("tongue_groove_pliers", (-3.25, PEG_Y, 1.35), (90, 0, 90)),
             ("pipe_wrench", (-2.25, PEG_Y, 2.0), (0, 0, 0)), ("handsaw_wood", (-2.75, PEG_Y, 2.1), (0, 0, 90))]

ROOM_PROPS = [("steel_frame_shelves_01", (0.6, 9.6, 0), 0), ("metal_tool_chest", (-1.4, 9.55, 0), 0),
              ("old_tyre", (1.9, 9.3, 0), 0), ("old_tyre", (1.9, 9.3, 0.2), 25), ("old_tyre", (2.5, 9.4, 0), 60),
              ("rusted_wheel_rim_01", (-0.5, 9.2, 0), 70), ("tire_pump", (-0.6, 4.2, 0), 30),
              ("cardboard_box_01", (1.2, 8.9, 0), 10), ("cardboard_box_01", (1.25, 8.9, 0.34), 35),
              ("metal_jerrycan", (-0.9, 9.5, 0), 5), ("wooden_crate_01", (2.6, 8.6, 0), 15),
              ("plastic_crate_01", (0.1, 8.9, 0), -10),
              ("hanging_industrial_lamp", (-3.0, 4.7, ROOM_Z - 0.3), 0), ("hanging_industrial_lamp", (-1.2, 5.2, ROOM_Z - 0.3), 0),
              ("wall_clock", (-0.5, PEG_Y + 0.05, 2.6), 0), ("wooden_stool_01", (-2.6, 3.9, 0), 20),
              ("korean_fire_extinguisher_01", (3.6, 9.7, 0), 180), ("wooden_broom", (-1.9, 9.75, 0.12), 10),
              ("power_box_01", (-0.15, PEG_Y + 0.02, 1.6), 0), ("metal_toolbox", (-0.3, 6.3, 0.05), 20),
              ("old_tyre", (1.9, 9.85, 2.6), (90, 0, 0))]
# the steel shelves (at x 0.6, y 9.6) have shelf tops at about 0.13, 0.64, 1.14, 1.65 and 2.13 m
SHELF_STOCK = [("plastic_crate_02", (0.4, 9.6, 0.13), 0), ("multi_cleaner_5_litre", (0.9, 9.6, 0.13), 10),
               ("cardboard_box_01", (0.4, 9.6, 0.64), 0, 0.7), ("oil_tin", (0.82, 9.6, 0.64), -15),
               ("all_purpose_cleaner", (1.0, 9.55, 0.64), 30), ("spray_paint_bottles", (0.22, 9.6, 1.14), 0),
               ("spray_paint_bottles_02", (0.38, 9.62, 1.14), 40), ("leather_cleaner_can", (0.55, 9.55, 1.14), 0),
               ("plastic_bottle_gallon", (0.88, 9.6, 1.14), -20), ("cardboard_box_01", (0.45, 9.6, 1.65), 8, 0.6),
               ("metal_toolbox", (0.9, 9.6, 1.70), -5), ("cardboard_box_01", (0.7, 9.6, 2.13), -6, 0.5)]


def _place_props(s, placements, coll):
    if not A.online_ok() and not all(os.path.isdir(os.path.join(A.cache_dir(), p[0])) for p in placements):
        raise A.OfflineError("Turn on Edit > Preferences > System > Network > Allow Online Access to download "
                             "the Poly Haven props.")
    out = []
    for item in placements:
        asset, loc = item[0], item[1]
        rot = item[2] if len(item) > 2 else 0
        scale = item[3] if len(item) > 3 else 1.0
        try:
            objs = A.model(asset, coll)
        except Exception as e:                       # offline: skip scanned props
            print("Learn to Blender: could not get", asset, e)
            continue
        for o in [o for o in objs if o.parent is None]:
            o.location = loc
            if isinstance(rot, tuple):
                o.rotation_euler = tuple(math.radians(a) for a in rot)
            else:
                o.rotation_euler = (0, 0, math.radians(rot))
            o.scale = (scale,) * 3
        out += objs
    return out


def desk_lamp_bm(bm):
    """An angle-poise lamp: weighted base, two arms and a cone shade, pointing down at the vice."""
    _cyl(bm, (0, 0, 0.015), 0.08, 0.03, 20)
    for a, b in (((0, 0, 0.03), (0.0, -0.12, 0.42)), ((0.0, -0.12, 0.42), (0.0, -0.4, 0.52))):
        a, b = Vector(a), Vector(b)
        r = _cyl(bm, (0, 0, 0), 0.008, (b - a).length, 8)
        q = Vector((0, 0, 1)).rotation_difference(b - a)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=r["verts"])
        bmesh.ops.translate(bm, vec=(a + b) / 2, verts=r["verts"])
    r = bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=0.09, radius2=0.03, depth=0.14)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-30), 3, 'X'), verts=r["verts"])
    bmesh.ops.translate(bm, vec=(0, -0.43, 0.46), verts=r["verts"])


def build_bench_props(s, coll=None):
    coll = coll or _coll(s, "Props")
    lamp = _mesh_obj("Desk Lamp", desk_lamp_bm, coll, loc=(-3.85, 5.95, TOP), rot=(0, 0, math.radians(30)),
                     mats=[mat("Lamp Enamel", (0.05, 0.2, 0.15), 0.35, 0.3)])
    H.shade_smooth(lamp)
    return [lamp] + _place_props(s, BENCH_PROPS, coll)


def build_peg_tools(s, coll=None):
    return _place_props(s, PEG_TOOLS, coll or _coll(s, "Props"))


def build_room_props(s, coll=None):
    return _place_props(s, ROOM_PROPS + SHELF_STOCK, coll or _coll(s, "Props"))


def hex_nut_bm(bm):
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.008, radius2=0.008, depth=0.006)
    bmesh.ops.translate(bm, vec=(0, 0, 0.003), verts=r["verts"])


def build_parts_tray(s, coll=None):
    """A tray of nuts: Geometry Nodes scatters a hex nut over the tray's floor with random rotation."""
    coll = coll or _coll(s, "Props")
    steel = mat("Zinc", (0.6, 0.6, 0.58), 0.35, 1.0)
    nut = _mesh_obj("Hex Nut", hex_nut_bm, coll, mats=[steel])
    nut.hide_render = True
    nut.hide_viewport = True

    def tray(bm):
        _box(bm, (0, 0, 0.0025), (0.28, 0.2, 0.005))
        for (cx, cy, sx, sy) in ((0, 0.1, 0.28, 0.004), (0, -0.1, 0.28, 0.004), (0.14, 0, 0.004, 0.2), (-0.14, 0, 0.004, 0.2)):
            _box(bm, (cx, cy, 0.02), (sx, sy, 0.04))
    t_obj = _mesh_obj("Parts Tray", tray, coll, loc=(-3.4, 5.45, TOP), mats=[mat("Tray Steel", (0.3, 0.3, 0.3), 0.4, 0.9)])
    host = _mesh_obj("Tray Nuts", lambda bm: _box(bm, (0, 0, 0.006), (0.25, 0.17, 0.001)), coll, loc=t_obj.location)
    t = D.new_gn(host, "Scatter Nuts")
    gi, go = D._gio(t)
    dist = H.node(t, 'GeometryNodeDistributePointsOnFaces', (-500, 0))
    dist.inputs["Density"].default_value = 1500
    info = H.node(t, 'GeometryNodeObjectInfo', (-500, -300))
    info.inputs["Object"].default_value = nut
    info.inputs["As Instance"].default_value = True
    rv = H.node(t, 'FunctionNodeRandomValue', (-500, -150), "rotation")
    rv.data_type = 'FLOAT_VECTOR'
    H.sock_in(rv, "Max").default_value = (0.4, 0.4, 6.3)
    iop = H.node(t, 'GeometryNodeInstanceOnPoints', (-150, 0))
    for l in list(go.inputs[0].links):
        t.links.remove(l)
    t.links.new(gi.outputs[0], dist.inputs["Mesh"])
    t.links.new(dist.outputs["Points"], iop.inputs["Points"])
    t.links.new(info.outputs["Geometry"], iop.inputs["Instance"])
    t.links.new(H.sock_out(rv), iop.inputs["Rotation"])
    t.links.new(iop.outputs[0], go.inputs[0])
    return [nut, t_obj, host]


# ===========================================================================
# Pass 5: surfaces and wear
# ===========================================================================

TEX = {"floor": ("garage_floor", 3.0), "wall": ("whitewashed_brick", 2.0), "wood": ("worn_planks", 2.0)}


def download_textures(s=None):
    for asset, _ in TEX.values():
        A.texture_files(asset, "2k")


def _textured_material(key, name, tint=None):
    asset, scale = TEX[key]
    return A.pbr_material(name, asset, res="2k", scale=scale, tint=tint)


def apply_textures(s):
    floor = _textured_material("floor", "Garage Floor")
    wall = _textured_material("wall", "Whitewashed Brick")
    wood = _textured_material("wood", "Worn Planks")
    for o in H.user_objects(s, 'MESH'):
        if is_floor(o) and o.active_material:
            H.assign_material(o, floor)
        elif o.name.startswith(("Left Wall", "Back Wall", "Right Wall", "Front Wall")):
            H.assign_material(o, wall)
        elif o.name.startswith(("Ceiling", "Workbench")):
            o.data.materials[0] = wood


def add_oil_stains(s):
    """Oil under the bike: a noise mask that darkens the floor and makes it glossier there."""
    m = bpy.data.materials.get("Garage Floor")
    if m is None or m.get("oily"):
        return m
    t = m.node_tree
    p = H.principled(m)
    tc = H.node(t, 'ShaderNodeTexCoord', (-1300, -700))
    nz = H.node(t, 'ShaderNodeTexNoise', (-1100, -700), "stains")
    nz.inputs["Scale"].default_value = 1.2
    nz.inputs["Detail"].default_value = 8
    ramp = H.node(t, 'ShaderNodeValToRGB', (-850, -700), "stain mask")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[-1].position = 0.58, 0.66
    t.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    t.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    src = p.inputs["Base Color"].links[0].from_socket
    mix = H.node(t, 'ShaderNodeMix', (-300, 300), "oil")
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    H.sock_in(mix, "B").default_value = (0.25, 0.23, 0.2, 1)
    t.links.new(src, H.sock_in(mix, "A"))
    t.links.new(ramp.outputs["Color"], H.sock_in(mix, "Factor"))
    t.links.new(H.sock_out(mix), p.inputs["Base Color"])
    t.links.new(ramp.outputs["Color"], p.inputs["Coat Weight"])
    p.inputs["Coat Roughness"].default_value = 0.15
    m["oily"] = True
    return m


def add_edge_wear(s):
    """Chipped paint on the bike frame: Pointiness finds the edges, noise breaks the mask up, steel shows through."""
    m = bpy.data.materials.get("Frame Paint")
    if m is None or m.get("worn"):
        return m
    t = m.node_tree
    p = H.principled(m)
    geo = H.node(t, 'ShaderNodeNewGeometry', (-1100, 200))
    ramp = H.node(t, 'ShaderNodeValToRGB', (-850, 200), "edge mask")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[-1].position = 0.5, 0.56
    nz = H.node(t, 'ShaderNodeTexNoise', (-1100, -100), "chips")
    nz.inputs["Scale"].default_value = 60.0
    mul = H.node(t, 'ShaderNodeMath', (-600, 150), "mask x noise")
    mul.operation, mul.use_clamp = 'MULTIPLY', True
    mix = H.node(t, 'ShaderNodeMix', (-350, 250), "paint / steel")
    mix.data_type = 'RGBA'
    H.sock_in(mix, "A").default_value = tuple(p.inputs["Base Color"].default_value)
    H.sock_in(mix, "B").default_value = (0.55, 0.55, 0.55, 1)
    t.links.new(geo.outputs["Pointiness"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], mul.inputs[0])
    t.links.new(nz.outputs["Fac"], mul.inputs[1])
    t.links.new(mul.outputs[0], H.sock_in(mix, "Factor"))
    t.links.new(H.sock_out(mix), p.inputs["Base Color"])
    t.links.new(mul.outputs[0], p.inputs["Metallic"])
    m["worn"] = True
    return m


def add_dust_layer(s):
    """Dust settles on upward faces: the normal's Z drives a pale, rough layer over the bench top."""
    m = bpy.data.materials.get("Worn Planks")
    if m is None or m.get("dusty"):
        return m
    t = m.node_tree
    p = H.principled(m)
    geo = H.node(t, 'ShaderNodeNewGeometry', (-1100, 500))
    sep = H.node(t, 'ShaderNodeSeparateXYZ', (-900, 500))
    t.links.new(geo.outputs["Normal"], sep.inputs[0])
    nz = H.node(t, 'ShaderNodeTexNoise', (-900, 650), "dust breakup")
    nz.inputs["Scale"].default_value = 15
    mul = H.node(t, 'ShaderNodeMath', (-700, 550), "up x noise")
    mul.operation, mul.use_clamp = 'MULTIPLY', True
    t.links.new(sep.outputs["Z"], mul.inputs[0])
    t.links.new(nz.outputs["Fac"], mul.inputs[1])
    pw = H.node(t, 'ShaderNodeMath', (-550, 550), "thin it")
    pw.operation, pw.inputs[1].default_value = 'POWER', 3.0
    t.links.new(mul.outputs[0], pw.inputs[0])
    src = p.inputs["Base Color"].links[0].from_socket
    mix = H.node(t, 'ShaderNodeMix', (-300, 500), "dust")
    mix.data_type = 'RGBA'
    H.sock_in(mix, "B").default_value = (0.55, 0.52, 0.48, 1)
    t.links.new(src, H.sock_in(mix, "A"))
    t.links.new(pw.outputs[0], H.sock_in(mix, "Factor"))
    t.links.new(H.sock_out(mix), p.inputs["Base Color"])
    m["dusty"] = True
    return m


# ===========================================================================
# Pass 6: light and air
# ===========================================================================

def build_sun(s, coll=None):
    coll = coll or _coll(s, "Lighting")
    L = add_light(s, "Afternoon Sun", 'SUN', 5.0, rot=H.look_at((0, 0, 0), SUN_DIR))
    L.data.color = WARM
    L.data.angle = math.radians(1.5)
    _link(L, coll)
    return [L]


def build_sky(s):
    w = s.scene.world
    t = w.node_tree
    bg = H.first(H.nodes_of(t, 'ShaderNodeBackground'))
    sky = H.node(t, 'ShaderNodeTexSky', (-300, 300))
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except TypeError:
        pass
    sky.sun_elevation = math.asin(-SUN_DIR.z)
    sky.sun_rotation = math.atan2(-SUN_DIR.x, -SUN_DIR.y)
    sky.sun_disc = False
    t.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.8
    return sky


def build_practicals(s, coll=None):
    """Tungsten bulbs in the hanging lamps and a spot in the desk lamp."""
    coll = coll or _coll(s, "Lighting")
    out = []
    for i, (x, y) in enumerate(((-3.0, 4.7), (-1.2, 5.2))):
        L = add_light(s, f"Hanging Bulb {i + 1}", 'POINT', 60, loc=(x, y, ROOM_Z - 0.95))
        L.data.color, L.data.shadow_soft_size = TUNGSTEN, 0.04
        out.append(_link(L, coll))
    spot = add_light(s, "Desk Lamp", 'SPOT', 40, loc=(-3.6, 5.6, 1.45), rot=H.look_at((-3.6, 5.6, 1.45), (-3.45, 5.1, TOP)))
    spot.data.color, spot.data.spot_size, spot.data.spot_blend = TUNGSTEN, math.radians(70), 0.4
    out.append(_link(spot, coll))
    return out


def build_dust_air(s, coll=None, density=0.02):
    """The room filled with faintly dusty air, so the sun through the window shows as beams."""
    coll = coll or _coll(s, "Lighting")
    o = _mesh_obj("Dusty Air", lambda bm: _box(bm, (0, ROOM_Y / 2, ROOM_Z / 2), (2 * ROOM_X - 0.02, ROOM_Y - 0.02, ROOM_Z - 0.02)),
                  coll)
    o.display_type = 'BOUNDS'
    m = H.empty_material("Dusty Air")
    t = m.node_tree
    v = t.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs["Density"].default_value = density
    v.inputs["Anisotropy"].default_value = 0.5
    v.inputs["Color"].default_value = (1.0, 0.95, 0.88, 1)
    t.links.new(v.outputs[0], H.output_node(t).inputs["Volume"])
    o.data.materials.append(m)
    return [o]


def build_dust_motes(s, coll=None, count=2500):
    """Floating dust specks: Geometry Nodes points in the air, instancing a tiny sphere."""
    coll = coll or _coll(s, "Lighting")
    speck = _mesh_obj("Dust Speck", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0012), coll,
                      mats=[mat("Dust", (0.9, 0.88, 0.85), 0.9)])
    speck.hide_render = True
    speck.hide_viewport = True
    host = _mesh_obj("Dust Motes", lambda bm: None, coll)
    t = D.new_gn(host, "Dust Motes")
    gi, go = D._gio(t)
    pts = H.node(t, 'GeometryNodePoints', (-500, 0))
    pts.inputs["Count"].default_value = count
    rv = H.node(t, 'FunctionNodeRandomValue', (-800, -100), "pos")
    rv.data_type = 'FLOAT_VECTOR'
    H.sock_in(rv, "Min").default_value = (-3.8, 2.5, 0.6)
    H.sock_in(rv, "Max").default_value = (0.5, 7.0, 3.2)
    t.links.new(H.sock_out(rv), pts.inputs["Position"])
    info = H.node(t, 'GeometryNodeObjectInfo', (-500, -300))
    info.inputs["Object"].default_value = speck
    info.inputs["As Instance"].default_value = True
    iop = H.node(t, 'GeometryNodeInstanceOnPoints', (-150, 0))
    t.links.new(pts.outputs[0], iop.inputs["Points"])
    t.links.new(info.outputs["Geometry"], iop.inputs["Instance"])
    for l in list(go.inputs[0].links):
        t.links.remove(l)
    t.links.new(iop.outputs[0], go.inputs[0])
    return [speck, host]


# ===========================================================================
# Pass 7: the mechanic, the camera, the grade
# ===========================================================================

MPFB_MOD = "bl_ext.user_default.mpfb"


def mpfb_available():
    import importlib.util
    return importlib.util.find_spec(MPFB_MOD) is not None


def _turn_bone(rig, name, target_dir):
    """Rotate a pose bone (in armature space) so it points along target_dir."""
    pb = rig.pose.bones.get(name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    head = pb.head.copy()
    cur = (pb.tail - pb.head).normalized()
    q = cur.rotation_difference(Vector(target_dir).normalized())
    pb.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def pose_walker(rig, umbrella=False, stride=0.25):
    """Arms down (or the right arm raised) and a walking stride (used by the People with MPFB lesson)."""
    _turn_bone(rig, "upperarm01.L", (0.18, 0.05, -1))
    _turn_bone(rig, "lowerarm01.L", (0.12, -0.12, -1))
    if umbrella:
        _turn_bone(rig, "upperarm01.R", (-0.25, -0.45, -0.75))
        _turn_bone(rig, "lowerarm01.R", (0.15, -0.35, 1))
    else:
        _turn_bone(rig, "upperarm01.R", (-0.18, -0.05, -1))
        _turn_bone(rig, "lowerarm01.R", (-0.12, -0.15, -1))
    _turn_bone(rig, "upperleg01.L", (0.02, -stride, -1))
    _turn_bone(rig, "upperleg01.R", (-0.02, stride * 0.8, -1))
    _turn_bone(rig, "lowerleg01.R", (0, 0.35, -1))


def pose_worker(rig):
    """Both forearms forward onto the bench, weight on one leg (the rig faces -Y)."""
    _turn_bone(rig, "upperarm01.L", (0.15, -0.45, -1))
    _turn_bone(rig, "lowerarm01.L", (-0.1, -1, -0.25))
    _turn_bone(rig, "upperarm01.R", (-0.15, -0.45, -1))
    _turn_bone(rig, "lowerarm01.R", (0.1, -1, -0.2))
    _turn_bone(rig, "upperleg01.L", (0.06, 0.05, -1))


def build_mechanic(s, coll=None):
    coll = coll or _coll(s, "People")
    loc, rz = (-2.75, 6.1, 0), math.radians(-90)             # at the bench, facing the window
    if not mpfb_available():
        p = D.make_human(s, "Mechanic", loc=loc, coll=coll, pose="idle", rot_z=rz, arm_angle=60,
                         material=mat("Overalls", (0.1, 0.14, 0.22), 0.8))
        return [p]
    import addon_utils
    import glob
    addon_utils.enable(MPFB_MOD, default_set=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    macro = {"gender": 0.0, "age": 0.55, "muscle": 0.55, "weight": 0.5, "proportions": 0.6, "height": 0.55,
             "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.2, "caucasian": 0.5, "african": 0.3}}
    h = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(h, "default")
    data = A.mpfb_data_dir()
    for name in ("female_casualsuit02", "shoes05"):
        f = glob.glob(f"{data}/clothes/{name}/*.mhclo")
        if f:
            try:
                HumanService.add_mhclo_asset(f[0], h, asset_type="Clothes", subdiv_levels=0, material_type="MAKESKIN")
            except Exception as e:
                print("Learn to Blender: clothes", name, e)
    hairs = sorted(glob.glob(f"{data}/hair/*/*.mhclo"))
    if hairs:
        try:
            HumanService.add_mhclo_asset(hairs[len(hairs) // 3], h, asset_type="Hair", subdiv_levels=0,
                                         material_type="MAKESKIN")
        except Exception as e:
            print("Learn to Blender: hair", e)
    bpy.context.view_layer.objects.active = rig
    pose_worker(rig)
    rig.location, rig.rotation_euler.z = loc, rz
    for o in [rig] + list(rig.children_recursive):
        _link(o, coll)
    return [rig]


def white_balance(s, kelvin=7000):
    """Treat the cool window light as white, as a camera would indoors (Color Management > White Balance)."""
    vs = s.scene.view_settings
    try:
        vs.use_white_balance = True
        vs.white_balance_temperature = kelvin
    except AttributeError:
        pass


def build_comp(s):
    from .t12_suite import solve_new_comp, _insert, _ctree
    white_balance(s)
    solve_new_comp(s)
    g = _insert(s, 'CompositorNodeGlare', (0, 0))
    if g.inputs.get("Type") is not None:
        g.inputs["Type"].default_value = "Fog Glow"
    for name, val in (("Size", 6), ("Strength", 0.3), ("Threshold", 2.0)):
        if g.inputs.get(name) is not None:
            try:
                g.inputs[name].default_value = val
            except (TypeError, ValueError):
                pass
    _insert(s, 'CompositorNodeColorBalance', (120, 0))
    ld = _insert(s, 'CompositorNodeLensdist', (250, 0))
    if ld.inputs.get("Dispersion") is not None:
        ld.inputs["Dispersion"].default_value = 0.008
    return _ctree(s)


def build_all(s):
    """The whole scene in one go (the end state of every Show Me): a starting point for the detail pass."""
    build_world(s)
    build_shell(s)
    build_left_wall(s)
    build_window(s)
    build_beams(s)
    build_bench(s)
    build_drawers(s)
    add_bench_bevels(s)
    build_pegboard(s)
    build_wheels(s)
    build_frame(s)
    build_bike_parts(s)
    build_stand(s)
    build_bench_props(s)
    build_peg_tools(s)
    build_parts_tray(s)
    build_room_props(s)
    download_textures(s)
    apply_textures(s)
    add_oil_stains(s)
    add_edge_wear(s)
    add_dust_layer(s)
    build_sun(s)
    build_sky(s)
    build_practicals(s)
    build_dust_air(s)
    build_dust_motes(s)
    build_mechanic(s)
    build_camera(s)
    build_comp(s)


# ===========================================================================
# Lessons
# ===========================================================================

def setup_workshop(s):
    build_world(s, render=False)
    w = s.scene.world
    if w and w.node_tree:                     # start from a plain background, not a sky left by another lesson
        for n in H.nodes_of(w.node_tree, 'ShaderNodeBackground'):
            for link in list(n.inputs["Color"].links):
                w.node_tree.links.remove(link)
    s.scene.unit_settings.system = 'METRIC'
    s.scene.cursor.location = (0, 0, 0)


def chk_block(*tests):
    def chk(s):
        objs = H.user_objects(s, 'MESH')
        return all(any(t(o) for o in objs) for t in tests)
    return chk


def chk_cam(s):
    c = s.scene.camera
    if c is None:
        return False
    r = s.scene.render
    loc = c.matrix_world.translation
    fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return (r.resolution_x > r.resolution_y and 24 <= c.data.lens <= 40 and 1.3 <= loc.z <= 1.8
            and abs(loc.x) < ROOM_X and 0 < loc.y < ROOM_Y and fwd.y > 0.4)


ZONES = [
    ("Hero zone: the workbench and the bicycle. Most of your time goes here.", None),
    ("Supporting zone: the pegboard, the shelves and the window", None),
    ("Background: the far wall and corners, kept simple so the eye rests", None),
    ("Each zone written down with what it needs (for example: bench = tools in use, wear, a story)", None),
]


L1 = Lesson(
    "workshop_1_plan", "The Workshop 1 · Plan the Shot", 4,
    """Year 4's project is a detailed interior of your own: a bicycle-repair workshop in low afternoon sun. Realistic
detail doesn't come from modelling everything at once. Professionals plan the shot, decide where the detail goes,
and then build in passes: the room's big shapes, the hero pieces, small things and story, surfaces and wear,
light and air, and a final pass. Each chapter is one pass. Show Me always gives you a working version; the
final detail pass is yours.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=25, setup=setup_workshop,
    goals=["A reference board", "Detail zones and a detail budget", "An interior blockout in real metres",
           "A camera composed on the hero"],
    steps=[
        Step("A reference board", """In "Reading a Reference" (L90) you analysed one photo. A big scene needs a board: 10-20
photos of real workshops, garages and bike shops, each chosen for one thing (how a bench is built, what hangs on a
pegboard, how sunlight falls through a dusty window, where grease and dust collect). Your own photos are best;
Unsplash and Pexels are free (check each licence). Keep the board open next to Blender."""),
        Step("Plan your detail zones", """Detail is a budget. Spend it where the camera looks. Tick each zone when you've
written down what it needs.""", checklist=ZONES),
        Step("A Structure collection", """Make a collection "Structure" and click it to make it active.""",
             chk_coll_active("Structure"), solve=solve_coll("Structure")),
        Step("Floor and walls", """The room is 8 x 10 m and 3.8 m high, with its floor at Z 0 and the camera's side at
Y 0. Block out the floor (8 x 10 m, centred at Y 5), the left wall (X -4) and the back wall (Y 10) as boxes
25 cm thick.""",
             chk_block(is_floor, is_left_wall, is_back_wall), keys="Cube · S · G",
             solve=lambda s: build_blockout(s, _coll(s, "Structure"), ("Blockout Floor", "Blockout Left Wall",
                                                                       "Blockout Back Wall")), mode='OBJECT'),
        Step("The hero blocks", """Two more boxes: the workbench along the left wall (0.8 x 3.4 m, 0.92 m high, centred
at X -3.6, Y 4.7) and the bicycle on its stand in front of it (about 0.5 x 1.75 x 1.2 m, centred at X -1.4,
Y 5).""",
             chk_block(is_bench_block, is_bike_block),
             solve=lambda s: build_blockout(s, _coll(s, "Structure"), ("Blockout Bench", "Blockout Bike")),
             mode='OBJECT'),
        Step("Compose on the hero", """Add a camera at eye height (1.55 m) near the front-right corner (about X 2.4, Y 0.8),
looking diagonally across the room to the bench and bike. Lens 30 mm, Output 1920 x 1080. Look through it
(Numpad 0) from now on.""",
             chk_cam, keys="Add camera · Numpad 0 · Lens 30 · 1920 x 1080",
             solve=lambda s: build_camera(s, dof=False), mode='OBJECT',
             hint="Put the bike on a third line, and let the bench and the window lead the eye to it."),
        Step("Save the project", """Ctrl+S and save as workshop.blend.""", interactive=True),
    ],
    outro="A plan and a blockout. Every later pass is judged from this camera.",
)


# ---- chapter 2: the room ---------------------------------------------------------

def _has_material(o):
    return bool(o.active_material)


def chk_shell(s):
    objs = [o for o in H.user_objects(s, 'MESH') if _has_material(o)]
    return any(is_floor(o) for o in objs) and any(is_back_wall(o) for o in objs) and \
        sum(1 for o in objs if _dims(o).z >= 3 and min(_dims(o).x, _dims(o).y) < 1) >= 3


def chk_window_hole(s):
    """A textured left wall that a ray through the window's centre passes straight through."""
    dg = bpy.context.evaluated_depsgraph_get()
    origin = Vector((-ROOM_X + 1.0, sum(WIN_Y) / 2 + 0.35, sum(WIN_Z) / 2 + 0.25))
    for o in H.user_objects(s, 'MESH'):
        if not (_has_material(o) and is_left_wall(o)):
            continue
        inv = o.matrix_world.inverted()
        hit, *_ = o.ray_cast(inv @ origin, (inv.to_3x3() @ Vector((-1, 0, 0))).normalized(), distance=2.0,
                             depsgraph=dg)
        if not hit:
            return True
    return False


def chk_window(s):
    def frame(o):
        mn, mx = _bb(o)
        d = mx - mn
        return _has_material(o) and (mn.x + mx.x) / 2 < -ROOM_X + 0.4 and mn.z > 0.9 and mx.z < 3.5 and d.y >= 3 and d.z >= 1.5
    return len(_meshes(s, frame)) >= 1


def chk_beams(s):
    return bool(_meshes(s, lambda o: _has_material(o) and 3.0 <= _bb(o)[0].z < ROOM_Z - 0.05 and _dims(o).x >= 7))


def _blockouts(s):
    return [o for o in H.user_objects(s, 'MESH') if not o.active_material and any(t(o) for t in BLOCK_TESTS)]


def chk_blockout_hidden(s):
    return all(o.hide_render for o in _blockouts(s))


def solve_hide_blockout(s):
    for o in _blockouts(s):
        o.hide_render = True
        o.hide_set(True, view_layer=s.view_layer)


L2 = Lesson(
    "workshop_2_room", "The Workshop 2 · Pass 1: The Room", 4,
    """The first pass builds the room's big shapes, and nothing smaller: walls with real thickness, a window cut with a
Boolean, a steel factory window with glazing bars, timber ceiling beams and a door. Judge only the shapes and the
proportions.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=35,
    goals=["Walls with thickness", "Boolean openings", "Repeating bars with simple parts",
           "Glass that lets sunlight through", "Silhouette and proportion checks"],
    steps=[
        Step("The shell", """Floor, back, right and front walls and a ceiling, each a box with real thickness (walls 25 cm,
floor and ceiling 20 cm) and its own simple material. Thin, single-sided walls leak light and look like
cardboard.""", chk_shell, solve=build_shell, mode='OBJECT',
             hint="The left wall comes next, with its window."),
        Step("Cut the window", """Now the left wall (X -4), with a big window over the bench: about 4.2 m long (Y 2.6-6.8) and 2 m tall
(Z 1.15-3.2). Add a box there as a cutter, give the wall a Boolean modifier (Difference) with that box, and set
the cutter to display as Wire and hide it from renders (as in "Booleans: Carve a Die").""",
             chk_window_hole, keys="Cube cutter · Boolean (Difference) · Display As Wire",
             solve=build_left_wall, mode='OBJECT'),
        Step("A steel factory window", """Fill the opening: a steel frame with glazing bars (6 panes across, 4 up), a concrete
sill, and panes of dusty glass. For the glass, use a Principled BSDF with low Alpha (about 0.1-0.3, more where a
Noise texture says it's dirty), not Transmission: low alpha lets sunlight through to make beams later. Leave a
pane or two out, broken.""", chk_window, solve=build_window, mode='OBJECT'),
        Step("Ceiling beams", """Old workshops show their structure: six timber beams across the room under the ceiling, and a
purlin running along it.""", chk_beams, solve=build_beams, mode='OBJECT'),
        Step("Hide the blockout", """Hide the grey blocks for render and viewport (camera and eye icons in the Outliner).""",
             chk_blockout_hidden, keys="Outliner: eye + camera icons", solve=solve_hide_blockout, mode='OBJECT'),
        Step("The proportion check", """Look through the camera in Solid view. Does the room feel the right size (a person is
1.7 m; the bench should come up to their hip)? Is the window big enough to light the room? Fix big shapes now:
it's cheap here and expensive later."""),
    ],
    outro="The room stands. From here on, everything is added inside it.",
)


# ---- chapter 3: the workbench -------------------------------------------------------

def _bench_meshes(s):
    return [o for o in H.user_objects(s, 'MESH') if _has_material(o) and _in_bench(o)]


def chk_bench(s):
    return any(_dims(o).y >= 2.5 and 0.85 <= _bb(o)[1].z <= 1.3 and _dims(o).z >= 0.7 and _bb(o)[0].z < 0.1
               for o in _bench_meshes(s))


def chk_drawers(s):
    if any((a := H.mod(o, 'ARRAY')) and a.count >= 3 for o in _bench_meshes(s)):
        return True
    small = [o for o in _bench_meshes(s) if 0.1 <= _dims(o).z <= 0.25 and 0.3 <= max(_dims(o).x, _dims(o).y) <= 0.8]
    return len(small) >= 3


def chk_bench_bevels(s):
    return sum(1 for o in _bench_meshes(s) if H.mod(o, 'BEVEL')) >= 2


def chk_pegboard(s):
    for o in H.user_objects(s, 'MESH'):
        if is_pegboard(o) and o.active_material and o.active_material.node_tree:
            ids = {n.bl_idname for n in o.active_material.node_tree.nodes}
            if 'ShaderNodeTexCoord' in ids and ('ShaderNodeMath' in ids or 'ShaderNodeVectorMath' in ids):
                return True
    return False


L3 = Lesson(
    "workshop_3_bench", "The Workshop 3 · Pass 2: The Hero Workbench", 5,
    """The workbench is half of the hero, so it gets the most care. You'll build its primary forms (top, legs, shelf,
back board), add drawers with an Array, bevel every edge so it catches the light, and hang a pegboard whose
hundreds of holes cost no geometry at all: they're made in the shader.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=40,
    goals=["Primary vs secondary forms", "Arrays for repeated parts", "Bevels that catch light",
           "Detail in the shader instead of geometry"],
    steps=[
        Step("A Workbench collection", """Make a collection "Workbench" and make it active.""",
             chk_coll_active("Workbench"), solve=solve_coll("Workbench")),
        Step("The bench", """Along the left wall under the window (X -4 to -3.2, Y 3-6.4): a thick wooden top at 0.9 m, four
steel legs, stretchers, a lower shelf and a back board. Model it as one object.""",
             chk_bench, solve=build_bench, mode='OBJECT'),
        Step("Drawers with an Array", """Model one drawer under the top at the right-hand end (a box about 0.6 x 0.55 x 0.16 m
with a brass handle), then add an Array modifier: Count 3, Relative Offset Z -1.08, so three drawers stack with a
small gap.""", chk_drawers, keys="Add Modifier > Array · Count 3 · Relative Offset 0, 0, -1.08",
             solve=build_drawers, mode='OBJECT'),
        Step("Bevel everything", """Add a Bevel modifier (4 mm, 2 segments, Limit Method: Angle) to the bench and the
drawers. Every edge now catches a line of light, and the bench stops looking like a game asset from 2005.""",
             chk_bench_bevels, solve=add_bench_bevels, mode='OBJECT'),
        Step("A pegboard in the shader", """On the back wall to the left (X -3.9 to -1.9, Z 1.05-2.25) put a thin board. Its holes
are made in its material: Texture Coordinate (Object) → Mapping (Scale 40) → Vector Math Fraction → subtract 0.5
→ length of the X and Z parts → Math Less Than 0.17. That gives a dot every 2.5 cm: use it to mix the board colour
with black and to drive a Bump. Hundreds of holes, no geometry.""",
             chk_pegboard, keys="Texture Coordinate · Mapping · Vector Math (Fraction, Subtract, Length) · Less Than",
             solve=build_pegboard, mode='OBJECT'),
    ],
    outro="The bench and pegboard are ready for the tools. Next: the other half of the hero.",
)


# ---- chapter 4: the bicycle ----------------------------------------------------------

def chk_spokes(s):
    n = 0
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if a and a.use_object_offset and a.offset_object and a.count >= 16:
            n += 1
    return n


def chk_one_wheel(s):
    return chk_spokes(s) >= 1


def chk_two_wheels(s):
    return chk_spokes(s) >= 2


def chk_frame(s):
    for o in H.user_objects(s, 'CURVE'):
        if _in_bike(o) and 0.008 <= o.data.bevel_depth <= 0.03 and len(o.data.splines) >= 4:
            return True
    return False


def chk_parts(s):
    return sum(1 for o in s.scene.objects if is_bike_part(o) and _bb(o)[0].z > 0.2) >= 9


def chk_stand(s):
    def stand(o):
        mn, mx = _bb(o)
        return _in(o, (BIKE_X[0] - 0.4, BIKE_X[1]), (3.4, 6.4)) and mn.z < 0.05 and (mx - mn).z >= 0.9
    return any(stand(o) for o in s.scene.objects if o.type in {'MESH', 'CURVE'})


L4 = Lesson(
    "workshop_4_bike", "The Workshop 4 · Pass 3: The Hero Bicycle", 5,
    """The bicycle is the other half of the hero, and a great modelling exercise: it's made of a few repeated ideas.
Spokes are one spoke repeated round the hub by an Array; tubes are curves with a bevel; the second wheel is the
first one again. Work from photos of a real bike, and keep the proportions right (wheel base about 1 m, 700 mm
wheels).""",
    track=TRACK, project=PROJECT, chapter=4, minutes=50,
    goals=["Arrays with an Object Offset", "Tubes from curves", "Re-using parts", "Modelling from reference photos"],
    steps=[
        Step("A Bicycle collection", """Make a collection "Bicycle" and make it active.""",
             chk_coll_active("Bicycle"), solve=solve_coll("Bicycle")),
        Step("One wheel", """At X -1.4, Y 4.49, Z 0.62 (the stand lifts the bike off the floor): a tyre (torus, radius 33 cm,
thickness 3.6 cm, turned to stand up in the YZ plane), a thinner rim and a hub. Then one spoke from the hub to the
rim, and an Empty at the hub, parented to the wheel and rotated 11.25° (360 / 32) around X. Give the spoke an
Array: turn off Relative Offset, turn on Object Offset with the Empty, Count 32. The Empty's rotation is applied
once per copy, so the spokes fan out all the way round.""",
             chk_one_wheel, keys="Torus · R Y 90 · spoke · Empty · Array (Object Offset, Count 32)",
             solve=lambda s: build_wheel(s, REAR, "Rear Wheel"), mode='OBJECT'),
        Step("The second wheel", """Duplicate the wheel, its spokes and its Empty together (select all three, Shift+D) and move
them 1.02 m forward to Y 5.51.""", chk_two_wheels, keys="Select wheel + spokes + empty · Shift D · Y 1.02",
             solve=lambda s: build_wheel(s, FRONT, "Front Wheel"), mode='OBJECT'),
        Step("The frame", """The classic diamond frame is straight tubes between a few points: bottom bracket, seat-tube top,
head tube top and bottom, and the rear hub. Draw them as a curve (one spline per tube) with Bevel Depth 1.4 cm and
a red paint material, plus a two-bladed fork down to the front hub.""",
             chk_frame, keys="Curve · Edit Mode: one spline per tube · Bevel Depth 0.014", solve=build_frame,
             mode='OBJECT'),
        Step("Saddle, bars and drivetrain", """The parts that make it read as a bike: a seatpost and saddle, a stem and handlebar,
a chainring, cranks with pedals, and the chain (two thin curves from the chainring to the rear hub).""",
             chk_parts, solve=build_bike_parts, mode='OBJECT'),
        Step("The repair stand", """A stand holds the bike up: three legs spreading from a post, the post up to about 1 m, and
an arm that clamps the seat tube. Tubes again: one curve with bevelled splines in a blue paint.""",
             chk_stand, solve=build_stand, mode='OBJECT'),
    ],
    outro="A bicycle from a handful of ideas: arrays, curves and re-use.",
)


# ---- chapter 5: small things and story ---------------------------------------------------

def chk_bench_props(s):
    return sum(1 for o in _ph_placed(s) if _in_bench(o) and _bb(o)[0].z > 0.8) >= 5


def chk_peg_tools(s):
    return sum(1 for o in _ph_placed(s) if _centre(o).y > ROOM_Y - 0.6 and _centre(o).x < -1.5 and 1.0 < _centre(o).z < 2.4) >= 4


def chk_tray(s):
    for o in H.user_objects(s, 'MESH'):
        m = H.mod(o, 'NODES')
        if m and m.node_group and H.nodes_of(m.node_group, 'GeometryNodeDistributePointsOnFaces') and \
                H.nodes_of(m.node_group, 'GeometryNodeInstanceOnPoints') and _in_bench(o):
            return True
    return False


def chk_room_props(s):
    return sum(1 for o in _ph_placed(s) if not _in_bench(o) and _centre(o).y < ROOM_Y - 0.6) >= 6


STORY = [
    ("What is being repaired right now? Tools and parts out on the bench that match the job on the bike", None),
    ("Who works here? Something personal: a mug, a radio, a jacket on a hook, a photo", None),
    ("How long has the shop been here? Old and new things side by side", None),
    ("Is it tidy or chaotic? Decide, and make every shelf agree", None),
]


L5 = Lesson(
    "workshop_5_props", "The Workshop 5 · Pass 4: Small Things & Story", 5,
    """Tertiary detail is what makes people believe a place is real: the things someone uses every day. You'll put
scanned tools and supplies on the bench and pegboard, scatter a tray of nuts with Geometry Nodes, furnish the
room, and then check that it all tells one story.""",
    online=True, track=TRACK, project=PROJECT, chapter=5, minutes=45,
    goals=["Scanned props", "Placing things where hands put them", "Scattering small parts with Geometry Nodes",
           "Environmental storytelling"],
    steps=[
        Step("On the bench", """Download and place at least five Poly Haven props on the bench: a bench vice, a desk lamp, an oil
can, a spray can, a tape measure, a cleaner tin, a multimeter. Put the things in use near the vice and the bike,
and older things at the back.""",
             chk_bench_props, actions=[("Download and place bench props", build_bench_props)],
             solve=build_bench_props, mode='OBJECT'),
        Step("Tools on the pegboard", """Hang at least four tools on the pegboard: wrenches, pliers, a screwdriver, a ratchet, a
hammer. Rotate them flat against the board, grouped by type, with a gap where one is missing (it's on the
bench).""", chk_peg_tools, actions=[("Download and hang tools", build_peg_tools)], solve=build_peg_tools,
             mode='OBJECT'),
        Step("A tray of nuts", """Model a small steel tray and a hex nut (a 6-sided cylinder). Then on a flat plane in the tray,
add Geometry Nodes: Distribute Points on Faces (high density) → Instance on Points with the nut (Object Info, As
Instance) and a Random Value rotation. Hundreds of nuts, one modifier.""",
             chk_tray, keys="Geometry Nodes · Distribute Points on Faces · Instance on Points · Random Value",
             solve=build_parts_tray, mode='OBJECT'),
        Step("Furnish the room", """At least six props around the room: steel shelves on the back wall, stocked shelf by shelf
(crates, cleaners, oil, spray cans, boxes), a tool chest, old tyres (one hung on the wall) and a wheel rim, a pump,
boxes and a crate, a jerrycan, a stool, a fire extinguisher by the door, a fuse box, a broom, hanging lamps over the
bench and bike, a clock.""", chk_room_props, actions=[("Download and place room props", build_room_props)],
             solve=build_room_props, mode='OBJECT'),
        Step("Tell a story", """Look through the camera and add whatever's missing until you can answer each question.""",
             checklist=STORY),
    ],
    outro="The workshop is furnished, and it says something about whoever works there.",
)


# ---- chapter 6: surfaces and wear --------------------------------------------------------

def _tex_downloaded(s):
    for asset, _ in TEX.values():
        d = os.path.join(A.cache_dir(), asset)
        if not (os.path.isdir(d) and any("_diff_" in f for _, _, fs in os.walk(d) for f in fs)):
            return False
    return True


def chk_textured(s):
    floor = any(is_floor(o) and _textured(o.active_material) for o in H.user_objects(s, 'MESH'))
    wall = any(is_back_wall(o) and _textured(o.active_material) for o in H.user_objects(s, 'MESH'))
    return floor and wall


def chk_oil(s):
    for o in H.user_objects(s, 'MESH'):
        if is_floor(o) and o.active_material:
            p = H.principled(o.active_material)
            if p and 'ShaderNodeTexNoise' in H.upstream_ids(p.inputs["Base Color"]):
                return True
    return False


def chk_wear(s):
    for o in s.scene.objects:
        if o.type in {'MESH', 'CURVE'} and _in_bike(o):
            for sl in o.material_slots:
                p = H.principled(sl.material) if sl.material else None
                if p and ({'ShaderNodeNewGeometry', 'ShaderNodeAmbientOcclusion'} &
                          set(H.upstream_ids(p.inputs["Base Color"]))):
                    return True
    return False


def chk_dust(s):
    for o in _bench_meshes(s):
        for sl in o.material_slots:
            p = H.principled(sl.material) if sl.material else None
            if p and 'ShaderNodeNewGeometry' in H.upstream_ids(p.inputs["Base Color"]):
                return True
    return False


L6 = Lesson(
    "workshop_6_surfaces", "The Workshop 6 · Pass 5: Surfaces & Wear", 5,
    """Clean, uniform surfaces are the biggest giveaway of CG. This pass gives the room photographic materials, then
adds the marks of use: oil stains under the bike, chipped paint on its frame, and dust settling on the bench.""",
    online=True, track=TRACK, project=PROJECT, chapter=6, minutes=40,
    goals=["Photo textures at real scale", "Masks from noise", "Edge wear from Pointiness",
           "Dust from the surface normal", "The rules of wear"],
    steps=[
        Step("Download the textures", """Download three Poly Haven texture sets: Garage Floor, Whitewashed Brick and Worn Planks.""",
             _tex_downloaded, actions=[("Download the textures", download_textures)], solve=download_textures),
        Step("Photographic materials", """Give the floor the garage-floor set (about 3 m per repeat), the walls the whitewashed brick
(2 m), and the bench top and ceiling the worn planks: Node Wrangler's Ctrl+Shift+T, Box projection on Object
coordinates, as in "Photo Textures".""", chk_textured, solve=apply_textures),
        Step("Oil under the bike", """In the floor material: a large Noise → Color Ramp (narrow, around 0.6) gives blotches.
Use them to multiply the floor colour darker and to add a glossy Coat: fresh oil stains under the bike and the
bench.""", chk_oil, solve=add_oil_stains),
        Step("Chipped paint", """On the bike's paint: Geometry > Pointiness → Color Ramp (0.50 → 0.56) finds the edges; multiply
it by a fine Noise to break it into chips; use it to mix the red paint with bare steel and to turn Metallic up
there. Pointiness works in Cycles.""", chk_wear, solve=add_edge_wear),
        Step("Dust on the bench", """Dust settles on surfaces that face up. In the planks material: Geometry > Normal →
Separate XYZ, take Z (1 on top, 0 on the sides), multiply by a noise and raise it to a power to thin it, then use
it to mix in a pale grey. The top of the bench gets dusty; its sides don't.""",
             chk_dust, keys="Geometry > Normal · Separate XYZ · Z × Noise · Power · Mix", solve=add_dust_layer),
        Step("Where wear goes", """Wear and dirt follow rules. Use them for the rest of the room in your own time:
• Hands: the vice handle, drawer pulls, the bench edge: polished or worn through
• Feet: a worn path on the floor between the door, the bench and the bike
• Gravity: drips under the oil cans, dust on top of every shelf and box
• Light: the side of the room facing the window is faded"""),
    ],
    outro="Every surface now tells you about age and use.",
)


# ---- chapter 7: light and air -------------------------------------------------------------

def chk_sun(s):
    for o in H.user_objects(s, 'LIGHT'):
        if o.data.type == 'SUN':
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            if d.x > 0.4 and -0.7 < d.z < -0.15 and o.data.color[0] > o.data.color[2]:
                return True
    return False


def chk_sky(s):
    w = s.scene.world
    if not (w and w.node_tree):
        return False
    return any('ShaderNodeTexSky' in H.upstream_ids(bg.inputs["Color"])
               for bg in H.nodes_of(w.node_tree, 'ShaderNodeBackground'))


def chk_practicals(s):
    bulbs = [o for o in H.user_objects(s, 'LIGHT') if o.data.type == 'POINT' and o.location.z > 2.0
             and o.data.color[0] - o.data.color[2] > 0.3]
    spots = [o for o in H.user_objects(s, 'LIGHT') if o.data.type == 'SPOT'
             and BENCH_X[0] <= o.location.x <= BENCH_X[1] and BENCH_Y[0] <= o.location.y <= BENCH_Y[1]]
    return bool(bulbs) and bool(spots)


def _air(s):
    for o in H.user_objects(s, 'MESH'):
        v = _volume_node(o)
        if v is not None:
            d = _dims(o)
            if d.x >= 6 and d.y >= 8 and d.z >= 3:
                return o, v
    return None, None


def chk_air(s):
    _, v = _air(s)
    return bool(v and v.inputs.get("Density") and 0.005 <= v.inputs["Density"].default_value <= 0.1)


def chk_motes(s):
    for o in H.user_objects(s, 'MESH'):
        m = H.mod(o, 'NODES')
        if m and m.node_group and H.nodes_of(m.node_group, 'GeometryNodePoints') and \
                H.nodes_of(m.node_group, 'GeometryNodeInstanceOnPoints'):
            return True
    return False


L7 = Lesson(
    "workshop_7_light", "The Workshop 7 · Pass 6: Light & Air", 5,
    """Light is what makes an interior feel real. The low afternoon sun comes through the window and cuts beams
through dusty air; the sky fills the room with a soft cool light; tungsten bulbs and the desk lamp add warm pools.
Every light has a source you can see. It's the recipe from "Lighting an Interior" (L106), at full scale.""",
    online=True, track=TRACK, project=PROJECT, chapter=7, minutes=40,
    goals=["Sun and sky together", "Practical lights", "Volumetric light beams", "Dust motes",
           "Warm against cool"],
    steps=[
        Step("The afternoon sun", """Add a Sun light shining in through the window: coming from the left (outside the window),
low, about 25-30° above the horizon, warm (1.0, 0.72, 0.45), Strength around 5. Look in Rendered view: the window
bars cast a grid of light across the bench, the bike and the floor.""",
             chk_sun, keys="Add > Light > Sun · rotate · Color · Strength 5", solve=build_sun, mode='OBJECT'),
        Step("The sky", """In the World: a Sky Texture into the Background. It fills the room
with soft, slightly cool light through the window, which is what shadows look like indoors. Around 0.8 is a good
start; raise the scene's Exposure (Color Management) if the room still feels dark.""",
             chk_sky, menu="World > Color: Sky Texture · Strength 0.8", solve=build_sky),
        Step("Practical lights", """Put a warm Point light (about 60 W, colour 1.0, 0.62, 0.32) inside each hanging lamp, and a
Spot light in the desk lamp aimed at the vice. Small, warm pools against the cool fill.""",
             chk_practicals, solve=build_practicals, mode='OBJECT'),
        Step("Dusty air", """A box filling the room with a Principled Volume (Density about 0.02, Anisotropy 0.5). The sun now
shows as beams through the window. Try a few densities in test renders: the beams should be clear, but the back
wall shouldn't fade.""", chk_air, solve=build_dust_air, mode='OBJECT',
             hint="Render Region (Ctrl+B in camera view) makes these test renders much faster."),
        Step("Dust motes", """Geometry Nodes on an empty mesh: Points (a few thousand) at random positions in the air near the
window → Instance on Points with a tiny ico sphere. In the beams they sparkle like real dust.""",
             chk_motes, solve=build_dust_motes, mode='OBJECT'),
    ],
    outro="Sunbeams, cool fill, warm practicals: the room has atmosphere.",
)


# ---- chapter 8: the mechanic, the camera, your detail pass -------------------------------------

def chk_person(s):
    return any(o.get("MPFB_HUM_is_human_project") or getattr(o, "MPFB_HUM_is_human_project", False) or H.mod(o, 'SKIN')
               for o in H.user_objects(s, 'MESH'))


def chk_dof(s):
    c = s.scene.camera
    return bool(c and c.data.dof.use_dof and c.data.dof.aperture_fstop <= 5.6 and 3 <= c.data.dof.focus_distance <= 10)


def chk_grade(s):
    from .t12_suite import _ctree
    t = _ctree(s)
    return bool(t and H.nodes_of(t, 'CompositorNodeColorBalance')) and chk_glare_type(s) and chk_lens_fx(s)


def chk_render_settings(s):
    cy = s.scene.cycles
    return cy.use_denoising and cy.use_adaptive_sampling and 128 <= cy.samples <= 1024 and cy.volume_bounces >= 1 \
        and cy.diffuse_bounces >= 3


def solve_render_settings(s):
    cy = s.scene.cycles
    cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.use_denoising = 256, True, 0.02, True
    cy.max_bounces, cy.diffuse_bounces, cy.volume_bounces = 8, 4, 1


DETAIL_PASS = [
    ("Three scales on the hero: big shape, parts, tiny things (check the bench at 100% zoom)", None),
    ("No perfect repetition: vary the tools, the boxes, the tyres", None),
    ("Wear where hands and time touch: handles, edges, the floor path", None),
    ("A story you can read: the job in progress, the person who works here", None),
    ("Light: sun, cool fill, warm practicals, and real darkness in the corners", None),
    ("Foreground: something close to the lens at one edge, softly out of focus", None),
    ("The squint test: half-close your eyes, and the bike and bench are what you see first", None),
    ("Side by side with your reference board: fix the biggest difference, render, repeat", None),
]


L8 = Lesson(
    "workshop_8_final", "The Workshop 8 · Pass 7: Life, Camera & Your Detail Pass", 5,
    """The last pass puts someone to work at the bench, focuses the camera, grades the image, and then hands over to you.
The difference between a good scene and a great one is the final detail pass: render, compare, fix the biggest
problem, and repeat, many times. Show Me has given you a complete starting point; the finished image is yours.""",
    online=True, track=TRACK, project=PROJECT, chapter=8, minutes=120,
    goals=["A person who belongs in the scene", "Depth of field on the hero", "Glare, colour balance and lens",
           "Interior render settings", "A disciplined detail pass"],
    steps=[
        Step("The mechanic", """Create a person with MPFB (as in "People with MPFB"): work clothes, a rig, and a pose leaning on
the bench with both forearms forward. Stand them at the end of the bench, facing the window, so they don't hide
the bike.""", chk_person, solve=build_mechanic, mode='OBJECT',
             hint="Without MPFB, Show Me falls back to the Skin-modifier base mesh from L75."),
        Step("Focus on the hero", """Camera > Depth of Field: on, focus on the bike (about 6.6 m: use the eyedropper), F-Stop 4.
The pegboard and the far corner soften a little.""",
             chk_dof, menu="Camera > Depth of Field · Focus on the bike · F-Stop 4", solve=lambda s: build_camera(s)),
        Step("The grade", """First, white balance: in Color Management turn on White Balance and set the temperature to about
7000 K, so the cool sky light reads as white, like a camera indoors. Then in the Compositor: Glare (Fog Glow, high
threshold) so the window and bulbs bloom, Color Balance for warm highlights and slightly cool shadows, and Lens
Distortion with a little Dispersion.""",
             chk_grade, solve=build_comp),
        Step("Interior render settings", """Interiors need light to bounce: Cycles Light Paths with Total 8, Diffuse 4, Volume 1;
256 samples, Noise Threshold 0.02, Denoise on.""", chk_render_settings, solve=solve_render_settings),
        Step("Your detail pass", """Now the real work. Render, put it beside your reference board, and go through this list,
re-rendering often (50% is fine). Tick each item only when you're honestly happy with it. Expect this to take
longer than all the other chapters together.""", checklist=DETAIL_PASS),
        Step("Render the final", """F12 at 100%, then Image > Save As. Share it and ask for critique. Fresh eyes see what you no
longer can.""", interactive=True),
    ],
    outro="You planned a shot, built a room, modelled a hero bench and bicycle, told a story with props, wore it in, "
          "lit it with sun and dust, and finished it with your own detail pass. That's how professional environments "
          "are made.",
)


LESSONS = [L1, L2, L3, L4, L5, L6, L7, L8]
