"""Graduate: Specialisms.

Standalone advanced lessons: simulation nodes, a Rigify character, a walk cycle, Mantaflow fire and
liquid, render passes / view layers / light linking, game export (glTF, USD), writing an add-on, and an
open capstone judged by a checklist. All scenes are original and built by code. Rigify and the glTF
exporter ship with Blender.
"""

import os
import time

from ._common import *
from mathutils import Matrix
from .. import engine
from .p01_subway import ensure_coll, in_coll

TRACK = "Graduate: Specialisms"


def _aim(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def _stage(s, cam, target, floor=12.0, energy=3.0, engine_name='BLENDER_EEVEE'):
    ensure_world(s, (0.05, 0.05, 0.06), 1.0)
    set_engine(s, engine_name)
    add_light(s, "Sun", 'SUN', energy, loc=(0, 0, 10), rot=(math.radians(45), 0, math.radians(30)))
    add_camera(s, loc=cam, rot=_aim(cam, target))
    if floor:
        f = add_mesh(s, "Floor", H.bm_plane, size=floor, select=False)
        H.assign_material(f, bpy.data.materials.get("Grad Floor") or H.new_material("Grad Floor", (0.3, 0.3, 0.32), 0.7))


def _node(t, idname, loc, key=None):
    for n in t.nodes:
        if n.bl_idname == idname and (key is None or n.get("ltb") == key):
            return n
    n = t.nodes.new(idname)
    n.location = loc
    if key:
        n["ltb"] = key
    return n


def _upstream(socket, depth=16):
    out = []
    if depth <= 0:
        return out
    for l in socket.links:
        out.append((l.from_node, l.from_socket))
        for i in l.from_node.inputs:
            out += _upstream(i, depth - 1)
    return out


def _up_ids(socket):
    return {n.bl_idname for n, _ in _upstream(socket)}


def _in(n, name):
    return next(i for i in n.inputs if i.enabled and i.name == name)


def _out(n, name=None):
    return next(o for o in n.outputs if o.enabled and (name is None or o.name == name))


def _user_dir(*parts):
    try:
        d = os.path.dirname(engine._progress_path())
    except Exception:
        d = bpy.utils.user_resource('CONFIG')
    d = os.path.join(d, *parts)
    os.makedirs(d, exist_ok=True)
    return d


# ===========================================================================
# G1 Simulation nodes: falling snow
# ===========================================================================

def _setup_snow(s):
    _stage(s, cam=(14, -14, 7), target=(0, 0, 4), floor=20)
    def cloud_bm(bm):
        H.bm_plane(bm, size=16)
        bmesh.ops.translate(bm, vec=(0, 0, 10), verts=bm.verts)
    # origin stays at the world origin, so positions inside the nodes are world heights
    cloud = add_mesh(s, "Snow Cloud", cloud_bm)
    cloud.display_type = 'WIRE'
    s.bind("cloud", cloud)
    s.scene.frame_start, s.scene.frame_end = 1, 150


def _sgroup(s):
    m = H.mod(s.obj("cloud"), 'NODES')
    return m.node_group if m else None


def _sim(t):
    return (H.first(H.nodes_of(t, 'GeometryNodeSimulationInput')),
            H.first(H.nodes_of(t, 'GeometryNodeSimulationOutput'))) if t else (None, None)


def _gio(t):
    return H.first(H.nodes_of(t, 'NodeGroupInput')), H.first(H.nodes_of(t, 'NodeGroupOutput'))


def solve_snow_gn(s):
    c = s.obj("cloud")
    H.set_mode(s, H.active(s), 'OBJECT')
    m = H.mod(c, 'NODES') or c.modifiers.new("Snow", 'NODES')
    if m.node_group is None:
        g = bpy.data.node_groups.new("Snow", 'GeometryNodeTree')
        g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        i.location, o.location = (-1000, 0), (900, 0)
        g.links.new(i.outputs[0], o.inputs[0])
        m.node_group = g


def chk_zone(s):
    t = _sgroup(s)
    si, so = _sim(t)
    if not (si and so):
        return False
    _, go = _gio(t)
    sin = next((i for i in si.inputs if i.name == "Geometry"), None)
    return bool(sin and 'GeometryNodeDistributePointsOnFaces' in _up_ids(sin)
                and so in [n for n, _ in _upstream(go.inputs[0])])


def build_zone(s):
    t = _sgroup(s)
    gi, go = _gio(t)
    d = _node(t, 'GeometryNodeDistributePointsOnFaces', (-800, 0))
    _in(d, "Density").default_value = 3.0
    si, so = _sim(t)
    if not si:
        si = t.nodes.new('GeometryNodeSimulationInput')
        so = t.nodes.new('GeometryNodeSimulationOutput')
        si.pair_with_output(so)
        si.location, so.location = (-500, 0), (500, 0)
    t.links.new(gi.outputs[0], d.inputs["Mesh"])
    t.links.new(d.outputs["Points"], si.inputs["Geometry"])
    t.links.new(si.outputs["Geometry"], so.inputs["Geometry"])
    t.links.new(so.outputs["Geometry"], go.inputs[0])


def _setpos(t):
    si, so = _sim(t)
    if not so:
        return None
    for n, _ in _upstream(so.inputs["Geometry"]):
        if n.bl_idname == 'GeometryNodeSetPosition':
            return n
    return None


def chk_fall(s):
    t = _sgroup(s)
    sp = _setpos(t)
    if not sp or not sp.inputs["Offset"].is_linked:
        return False
    return any(sock.name == "Delta Time" for _, sock in _upstream(sp.inputs["Offset"]))


def build_fall(s):
    t = _sgroup(s)
    si, so = _sim(t)
    sp = _node(t, 'GeometryNodeSetPosition', (100, 0))
    comb = _node(t, 'ShaderNodeCombineXYZ', (-300, -300), "gravity")
    comb.inputs["Z"].default_value = -1.5
    add = _node(t, 'ShaderNodeVectorMath', (-100, -300), "wind")
    add.operation = 'ADD'
    sc = _node(t, 'ShaderNodeVectorMath', (-100, -500), "dt")
    sc.operation = 'SCALE'
    t.links.new(si.outputs["Geometry"], sp.inputs["Geometry"])
    t.links.new(sp.outputs["Geometry"], so.inputs["Geometry"])
    t.links.new(comb.outputs[0], add.inputs[0])
    t.links.new(add.outputs[0], sc.inputs[0])
    t.links.new(si.outputs["Delta Time"], sc.inputs["Scale"])
    t.links.new(sc.outputs[0], sp.inputs["Offset"])


def chk_drift(s):
    sp = _setpos(_sgroup(s))
    return bool(sp and 'ShaderNodeTexNoise' in _up_ids(sp.inputs["Offset"]))


def build_drift(s):
    t = _sgroup(s)
    add = next(n for n in t.nodes if n.get("ltb") == "wind")
    pos = _node(t, 'GeometryNodeInputPosition', (-900, -700))
    noise = _node(t, 'ShaderNodeTexNoise', (-700, -700))
    noise.inputs["Scale"].default_value = 0.4
    sub = _node(t, 'ShaderNodeVectorMath', (-500, -700), "centre")
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    t.links.new(pos.outputs[0], noise.inputs["Vector"])
    t.links.new(noise.outputs["Color"], sub.inputs[0])
    t.links.new(sub.outputs[0], add.inputs[1])


def chk_ground(s):
    sp = _setpos(_sgroup(s))
    return bool(sp and sp.inputs["Selection"].is_linked and 'FunctionNodeCompare' in _up_ids(sp.inputs["Selection"]))


def build_ground(s):
    t = _sgroup(s)
    sp = _setpos(t)
    pos = _node(t, 'GeometryNodeInputPosition', (-900, -700))
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-500, 300), "z")
    cmp = _node(t, 'FunctionNodeCompare', (-300, 300), "above")
    cmp.data_type = 'FLOAT'
    cmp.operation = 'GREATER_THAN'
    _in(cmp, "B").default_value = 0.03
    t.links.new(pos.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs["Z"], _in(cmp, "A"))
    t.links.new(cmp.outputs[0], sp.inputs["Selection"])


def chk_flakes(s):
    t = _sgroup(s)
    if not t:
        return False
    _, go = _gio(t)
    for n, _ in _upstream(go.inputs[0]):
        if n.bl_idname == 'GeometryNodeInstanceOnPoints' and \
                'GeometryNodeMeshIcoSphere' in _up_ids(n.inputs["Instance"]):
            return True
    return False


def build_flakes(s):
    t = _sgroup(s)
    _, go = _gio(t)
    si, so = _sim(t)
    ico = _node(t, 'GeometryNodeMeshIcoSphere', (500, -300))
    ico.inputs["Radius"].default_value = 0.04
    ico.inputs["Subdivisions"].default_value = 1
    iop = _node(t, 'GeometryNodeInstanceOnPoints', (700, 0))
    sm = _node(t, 'GeometryNodeSetMaterial', (850, 0))
    mat = bpy.data.materials.get("Snow") or H.new_material("Snow", (0.95, 0.97, 1.0), 0.6)
    sm.inputs["Material"].default_value = mat
    t.links.new(so.outputs["Geometry"], iop.inputs["Points"])
    t.links.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    t.links.new(iop.outputs[0], sm.inputs["Geometry"])
    t.links.new(sm.outputs[0], go.inputs[0])
    go.location = (1050, 0)


L_SNOW = Lesson(
    "grad_simnodes", "Simulation Nodes: Falling Snow", 5,
    """Geometry Nodes can remember the previous frame: a Simulation Zone gets its own output from the frame
before, so you can build motion step by step. You'll scatter snowflakes on a cloud, make them fall under
gravity, drift in a breeze and settle on the ground, all in nodes. Particle systems, crowds and growth
effects are built the same way.""",
    track=TRACK, minutes=25, setup=_setup_snow,
    goals=["Simulation Zones", "Delta Time for frame-rate-independent motion", "Noise as wind",
           "Selections inside a simulation", "Instancing the results", "Baking simulations"],
    steps=[
        Step("Geometry Nodes on the cloud", """Select "Snow Cloud" (the wire square 10 m up; its origin is on the ground, so
heights in the nodes are real heights), open the
Geometry Nodes workspace and click New.""",
             lambda s: _sgroup(s) is not None, menu="Geometry Nodes workspace > New", solve=solve_snow_gn,
             mode='OBJECT'),
        Step("A Simulation Zone", """Add Distribute Points on Faces (Density 3) after the Group Input.
Then Shift+A > Simulation > Simulation Zone. Points → Simulation Input's Geometry, Simulation Output's
Geometry → Group Output. Leave Input → Output connected inside the zone for now.

On frame 1 the zone takes the points. On every later frame it takes its own result from the frame before.""",
             chk_zone, keys="Shift A > Simulation > Simulation Zone", solve=build_zone,
             hint="Go back to frame 1 (Shift+Left) to restart the simulation whenever you change something."),
        Step("Gravity", """Inside the zone add Set Position. For its Offset: Combine XYZ (Z -1.5, the fall speed in
m/s) → Vector Math Add (leave the second input for later) → Vector Math Scale, with the Simulation Input's
Delta Time → Scale. Delta Time is the seconds since the last frame, so the speed stays the same at any
frame rate. Press Space: the snow falls.""",
             chk_fall, solve=build_fall,
             tip="Always multiply speeds by Delta Time inside a simulation."),
        Step("A breeze", """Add Position → Noise Texture (Scale 0.4) → Vector Math Subtract (0.5, 0.5, 0.5) and
connect it to the Add node's second input. Noise is 0-1, so subtracting 0.5 makes it push both ways. Each
flake now drifts on its own wavy path.""",
             chk_drift, solve=build_drift),
        Step("Settle on the ground", """Flakes should stop when they land. Position → Separate XYZ → Compare
(Greater Than, B 0.03) → Set Position's Selection. Only flakes above the ground keep moving. The rest stay
where they landed.""",
             chk_ground, solve=build_ground),
        Step("Show the flakes", """After the Simulation Output add Instance on Points with an Ico Sphere
(Radius 0.04, Subdivisions 1) as the Instance, then Set Material with a white "Snow" material → Group
Output. Play the animation: snow falls, drifts and settles.""",
             chk_flakes, solve=build_flakes),
        Step("Bake it", """Simulations are calculated frame by frame, so jumping around the timeline is slow.
In the modifier panel open Bake and click Bake: Blender stores every frame, so scrubbing and rendering are
instant and the same every time. Bake before you render or share a file.""", interactive=True),
    ],
    outro="A frame-by-frame system built from nodes. Particles, crowds, growing ivy and erosion all use "
          "Simulation Zones.",
)


# ===========================================================================
# Characters: a mesh that fits Rigify's Basic Human meta-rig (shared by G2 and G3)
# ===========================================================================

# Basic Human meta-rig joint positions (left side; the right mirrors X)
BONES_L = {
    "upper_arm": ((0.195, 0.027, 1.585), (0.442, 0.089, 1.449), 0.055),
    "forearm":   ((0.442, 0.089, 1.449), (0.659, 0.049, 1.306), 0.045),
    "hand":      ((0.659, 0.049, 1.306), (0.75, 0.04, 1.24), 0.04),
    "thigh":     ((0.098, 0.012, 1.072), (0.098, -0.029, 0.537), 0.085),
    "shin":      ((0.098, -0.029, 0.537), (0.098, 0.016, 0.085), 0.065),
}


def _part(bm, build, matrix):
    """Build a piece in its own BMesh, transform it, and append it to bm."""
    tmp = bmesh.new()
    build(tmp)
    bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
    me = bpy.data.meshes.new("ltb tmp part")
    tmp.to_mesh(me)
    tmp.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def _vertical_cuts(bm, cuts):
    side = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > 0.9]
    if cuts and side:
        bmesh.ops.subdivide_edges(bm, edges=side, cuts=cuts, use_grid_fill=True)


def _limb(bm, head, tail, r, rings=5):
    head, tail = Vector(head), Vector(tail)
    v = tail - head

    def build(b):
        bmesh.ops.create_cone(b, cap_ends=True, segments=10, radius1=r, radius2=r * 0.85, depth=v.length)
        _vertical_cuts(b, rings)
    m = v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    m.translation = (head + tail) / 2
    _part(bm, build, m)


def _box(bm, centre, size, cuts=3):
    def build(b):
        bmesh.ops.create_cube(b, size=1.0)
        bmesh.ops.scale(b, vec=size, verts=b.verts)
        _vertical_cuts(b, cuts)
    _part(bm, build, Matrix.Translation(Vector(centre)))


def hero_bm(bm):
    _box(bm, (0, 0.03, 1.27), (0.36, 0.22, 0.62), cuts=5)          # torso and hips
    _box(bm, (0, 0.0, 1.62), (0.12, 0.12, 0.1), cuts=1)           # neck
    _box(bm, (0, -0.02, 1.82), (0.22, 0.24, 0.28), cuts=2)        # head
    for sx in (1, -1):
        for name, (h, tl, r) in BONES_L.items():
            _limb(bm, (h[0] * sx, h[1], h[2]), (tl[0] * sx, tl[1], tl[2]), r)
        _box(bm, (0.098 * sx, -0.05, 0.05), (0.12, 0.26, 0.1), cuts=1)  # foot
    bm.normal_update()


def add_hero(s, name="Hero"):
    o = add_mesh(s, name, hero_bm)
    H.shade_smooth(o)
    H.assign_material(o, bpy.data.materials.get("Hero Skin") or H.new_material("Hero Skin", (0.25, 0.45, 0.75), 0.5))
    return o


def _rigify_on():
    import addon_utils
    return bool(addon_utils.check("rigify")[1]) and hasattr(bpy.ops.pose, "rigify_generate")


def _enable_rigify():
    import addon_utils
    if not _rigify_on():
        addon_utils.enable("rigify", default_set=True)


def _metarigs(s):
    return [o for o in H.user_objects(s, 'ARMATURE') if "thigh.L" in o.data.bones and "root" not in o.data.bones]


def _rigs(s):
    return [o for o in H.user_objects(s, 'ARMATURE') if all(b in o.data.bones for b in ("root", "torso", "foot_ik.L"))]


def _setup_hero(s):
    _stage(s, cam=(2.6, -4.2, 1.6), target=(0, 0, 1.0), floor=8)
    h = add_hero(s)
    s.bind("hero", h)
    H.make_active(s, h)


def chk_rigify(s):
    return _rigify_on()


def chk_metarig(s):
    m = _metarigs(s)
    if m:
        s.bind("metarig", m[0])
    return bool(m)


def solve_metarig(s):
    _enable_rigify()
    H.set_mode(s, H.active(s), 'OBJECT')
    s.scene.cursor.location = (0, 0, 0)
    op(s, bpy.ops.object.armature_basic_human_metarig_add)
    s.bind("metarig", H.active(s))


def chk_generated(s):
    r = _rigs(s)
    if r:
        s.bind("rig", r[0])
    return bool(r)


def solve_generate(s):
    mr = s.obj("metarig", 'ARMATURE') or _metarigs(s)[0]
    H.set_mode(s, H.active(s), 'OBJECT')
    H.make_active(s, mr)
    op(s, bpy.ops.pose.rigify_generate)
    s.bind("rig", _rigs(s)[0])


def chk_bound(s):
    h, r = s.obj("hero", 'MESH'), (_rigs(s) or [None])[0]
    if not h or not r:
        return False
    m = H.mod(h, 'ARMATURE')
    return bool(m and m.object == r and sum(1 for g in h.vertex_groups if g.name.startswith("DEF-")) >= 10)


def solve_bind(s):
    h, r = s.obj("hero", 'MESH'), _rigs(s)[0]
    H.set_mode(s, H.active(s), 'OBJECT')
    H.make_active(s, h)
    r.select_set(True)
    s.view_layer.objects.active = r
    op(s, bpy.ops.object.parent_set, type='ARMATURE_AUTO')


def chk_meta_hidden(s):
    m = s.obj("metarig")
    return bool(m and (m.hide_get(view_layer=s.view_layer) or m.hide_viewport))


def solve_meta_hidden(s):
    s.obj("metarig").hide_set(True, view_layer=s.view_layer)


def chk_crouch(s):
    r = (_rigs(s) or [None])[0]
    if not r:
        return False
    pb = r.pose.bones.get("torso")
    return bool(pb and pb.location.length > 0.12)


def _world_offset(pb, vec):
    """Pose-bone location that moves the bone by `vec` in armature space."""
    return pb.bone.matrix_local.to_3x3().inverted() @ Vector(vec)


def solve_crouch(s):
    r = _rigs(s)[0]
    H.make_active(s, r)
    H.set_mode(s, r, 'POSE')
    pb = r.pose.bones["torso"]
    pb.location = _world_offset(pb, (0, 0, -0.25))


L_RIGIFY = Lesson(
    "grad_rigify", "Character Rig with Rigify", 4,
    """Building a character rig by hand takes days. Rigify, which comes with Blender, generates a
professional rig with IK/FK limbs, a torso control and clean deform bones from a simple meta-rig. You'll
rig a blocky hero: add the meta-rig, generate the rig, bind the mesh and pose it.""",
    track=TRACK, minutes=20, setup=_setup_hero, ref_offset=(1.5, 0, 0),
    goals=["Enabling bundled add-ons", "Meta-rigs", "Generate Rig", "Binding to DEF bones",
           "Rig controls (torso, IK feet)"],
    steps=[
        Step("Turn on Rigify", """Edit > Preferences > Add-ons, search "Rigify" and tick it. It comes with
Blender but starts switched off.""",
             chk_rigify, menu="Edit > Preferences > Add-ons > Rigify", solve=lambda s: _enable_rigify()),
        Step("Add the meta-rig", """With the 3D cursor at the origin (Shift+C), Shift+A > Armature > Basic >
Basic Human (Meta-Rig). The meta-rig is a simple skeleton that marks where the joints are. Press Alt+Z
(X-ray) to see it inside the hero.""",
             chk_metarig, keys="Shift C · Shift A > Armature > Basic > Basic Human (Meta-Rig) · Alt Z",
             solve=solve_metarig, mode='OBJECT'),
        Step("Fit the bones", """For your own characters, Tab into the meta-rig's Edit Mode and move the
joints (shoulders, elbows, knees, ankles) into the middle of the limbs. Keep elbows and knees slightly
bent: that's how Rigify knows which way they bend. This hero was built to match the meta-rig, so it
already fits.""",
             tip="Use X-Axis Mirror (Edit Mode header) so you only adjust one side."),
        Step("Generate the rig", """Select the meta-rig, open Object Data (armature tab) > Rigify and click
Generate Rig. A new armature called "rig" appears, with coloured controls instead of plain bones.""",
             chk_generated, menu="Armature tab > Rigify > Generate Rig", solve=solve_generate, mode='OBJECT'),
        Step("Bind the hero", """Click the hero, Shift+click the generated rig (active), Ctrl+P > With
Automatic Weights. Rigify's deform bones (DEF-) get vertex groups. The controls move the DEF bones, and
the DEF bones move the mesh.""",
             chk_bound, keys="Click hero · Shift Click rig · Ctrl P > With Automatic Weights", solve=solve_bind,
             mode='OBJECT'),
        Step("Hide the meta-rig", """Select the meta-rig and press H. Keep it (you can re-generate after
editing it), but out of the way.""",
             chk_meta_hidden, keys="Click meta-rig · H", solve=solve_meta_hidden, mode='OBJECT'),
        Step("Pose: a crouch", """Select the rig, Ctrl+Tab for Pose Mode, click the big torso control
(the box around the hips) and press G Z -0.25. The body crouches while the feet stay planted: the legs are
IK, so the feet hold their place.""",
             chk_crouch, keys="Click rig · Ctrl Tab · click torso control · G Z -0.25", solve=solve_crouch),
        Step("Rig controls", """• N panel > Item (Pose Mode): Rig Main Properties: IK/FK switches, stretch,
follow settings
• Armature tab > Bone Collections: show or hide control groups
• The meta-rig has variants (quadruped, bird, shark) and Rigify can be extended with your own rig types
• Faces: use the full Human meta-rig, or the shape keys and drivers you learned in Year 2"""),
    ],
    outro="A production rig in minutes. Next: bring it to life with a walk cycle.",
)


# ===========================================================================
# G3 A walk cycle (on a generated Rigify rig)
# ===========================================================================

STRIDE = 0.3     # each foot reaches 30 cm forward / back


def _setup_walk(s):
    _setup_hero(s)
    _enable_rigify()
    h = s.obj("hero")
    s.scene.cursor.location = (0, 0, 0)
    op(s, bpy.ops.object.armature_basic_human_metarig_add)
    mr = H.active(s)
    s.bind("metarig", mr)
    op(s, bpy.ops.pose.rigify_generate)
    r = _rigs(s)[0]
    s.bind("rig", r)
    H.make_active(s, h)
    r.select_set(True)
    s.view_layer.objects.active = r
    op(s, bpy.ops.object.parent_set, type='ARMATURE_AUTO')
    mr.hide_set(True, view_layer=s.view_layer)
    s.scene.frame_start, s.scene.frame_end = 1, 24
    s.scene.frame_current = 1
    H.make_active(s, r)
    H.set_mode(s, r, 'POSE')


def _rig(s):
    return s.obj("rig", 'ARMATURE')


def _keys(rig, bone):
    out = {}
    for fc in H.fcurves(rig):
        if fc.data_path == f'pose.bones["{bone}"].location':
            for k in fc.keyframe_points:
                out.setdefault(round(k.co.x), {})[fc.array_index] = k.co.y
    return out


def _vec(d):
    return Vector((d.get(0, 0), d.get(1, 0), d.get(2, 0)))


def chk_contact(s):
    r = _rig(s)
    if not r:
        return False
    kl, kr = _keys(r, "foot_ik.L").get(1), _keys(r, "foot_ik.R").get(1)
    return bool(kl and kr and (_vec(kl) - _vec(kr)).length > 0.3)


def _key_feet(s, frame, left, right, lift_l=0.0, lift_r=0.0):
    r = _rig(s)
    s.scene.frame_set(frame)
    for name, y, z in (("foot_ik.L", left, lift_l), ("foot_ik.R", right, lift_r)):
        pb = r.pose.bones[name]
        pb.location = _world_offset(pb, (0, y, z))
        r.keyframe_insert(f'pose.bones["{name}"].location', frame=frame)


def solve_contact(s):
    _key_feet(s, 1, -STRIDE, STRIDE)


def chk_opposite(s):
    r = _rig(s)
    k = _keys(r, "foot_ik.L") if r else {}
    return 1 in k and 13 in k and (_vec(k[1]) - _vec(k[13])).length > 0.3


def solve_opposite(s):
    _key_feet(s, 13, STRIDE, -STRIDE)


def chk_loop_end(s):
    r = _rig(s)
    k = _keys(r, "foot_ik.L") if r else {}
    return 1 in k and 25 in k and (_vec(k[1]) - _vec(k[25])).length < 0.02


def solve_loop_end(s):
    _key_feet(s, 25, -STRIDE, STRIDE)
    s.scene.frame_end = 24


def chk_passing(s):
    r = _rig(s)
    kl, kr = (_keys(r, "foot_ik.L"), _keys(r, "foot_ik.R")) if r else ({}, {})
    return (7 in kl or 7 in kr) and (19 in kl or 19 in kr)


def solve_passing(s):
    _key_feet(s, 7, 0.0, 0.0, lift_r=0.15)
    _key_feet(s, 19, 0.0, 0.0, lift_l=0.15)


def chk_bob(s):
    r = _rig(s)
    return bool(r and len(_keys(r, "torso")) >= 4)


def solve_bob(s):
    r = _rig(s)
    pb = r.pose.bones["torso"]
    for f, z in ((1, -0.04), (7, 0.03), (13, -0.04), (19, 0.03), (25, -0.04)):
        s.scene.frame_set(f)
        pb.location = _world_offset(pb, (0, 0, z))
        r.keyframe_insert('pose.bones["torso"].location', frame=f)


def chk_cyclic(s):
    r = _rig(s)
    fcs = [fc for fc in H.fcurves(r) if 'foot_ik' in fc.data_path] if r else []
    return bool(fcs) and all(any(m.type == 'CYCLES' for m in fc.modifiers) for fc in fcs)


def solve_cyclic(s):
    for fc in H.fcurves(_rig(s)):
        if not any(m.type == 'CYCLES' for m in fc.modifiers):
            fc.modifiers.new('CYCLES')


L_WALK = Lesson(
    "grad_walk", "A Walk Cycle", 4,
    """A walk is a loop of four key poses per step: contact, down, passing, up. You'll animate a Rigify
character walking on the spot. Key the feet at contact and passing, bob the body, and loop it, at a
classic 12 frames per step (2 steps a second at 24 fps). The hero is already rigged for you.""",
    track=TRACK, minutes=25, setup=_setup_walk,
    goals=["Contact and passing poses", "Copy / paste flipped poses", "Keying IK controls", "Body bob",
           "Cyclic F-curves", "Timing in frames"],
    steps=[
        Step("Contact pose (frame 1)", """At frame 1, in Pose Mode: click the left foot control (foot_ik.L,
the box under the left foot) and G Y -0.3 (forward). Click the right one and G Y 0.3 (back). Select both
and press I to key them. Contact is the moment the front heel touches the ground.""",
             chk_contact, keys="Frame 1 · click foot_ik.L · G Y -0.3 · foot_ik.R · G Y 0.3 · I", solve=solve_contact,
             hint="The hero faces -Y, so forward is -Y. The foot controls are the boxes at the feet."),
        Step("The other contact (frame 13)", """Select both feet, Ctrl+C to copy the pose. Go to frame 13 and
press Ctrl+Shift+V: paste flipped. Left and right swap. Key both feet (I).""",
             chk_opposite, keys="Ctrl C · frame 13 · Ctrl Shift V · I", solve=solve_opposite),
        Step("Close the loop (frame 25)", """Go to frame 25 and paste the frame-1 pose normally (Ctrl+V), then
key. Set the scene End frame to 24, so frame 25 (the same as frame 1) is never shown twice and the loop is
seamless.""",
             chk_loop_end, keys="Frame 25 · Ctrl V · I · End 24", solve=solve_loop_end),
        Step("Passing poses (frames 7 and 19)", """Halfway between contacts the swinging foot passes the
standing one, lifted off the ground. At frame 7, bring both feet under the body (Y 0) and lift the right
foot (G Z 0.15). At frame 19 do the opposite (left foot lifted). Key the feet each time.""",
             chk_passing, keys="Frame 7: feet to Y 0 · lift right · I · Frame 19: lift left · I", solve=solve_passing),
        Step("Bob the body", """The body is lowest at contact and highest at passing. Click the torso control
and key its height: frames 1, 13 and 25 down a little (G Z -0.04), frames 7 and 19 up (G Z 0.03).""",
             chk_bob, keys="torso: frames 1/13/25 G Z -0.04 · 7/19 G Z 0.03 · I", solve=solve_bob,
             tip="Small numbers. Real bodies only bob a few centimetres."),
        Step("Loop it forever", """Open the Graph Editor, select all channels (A), then Channel > Extrapolation
Mode > Make Cyclic. The curves repeat forever. Press Space: your hero walks on the spot.""",
             chk_cyclic, menu="Graph Editor: A · Channel > Extrapolation Mode > Make Cyclic", solve=solve_cyclic),
        Step("Polish", """What makes a walk feel alive:
• Arms swing opposite to the legs (left leg forward, right arm forward)
• Hips rotate and tilt a little; shoulders counter-rotate
• Heels roll: the foot_ik control's Roll property (N panel) peels the foot off the ground
• To walk forward, key the root moving 2 x stride every 24 frames and the feet will stop sliding
• Change the personality with timing: 8 frames per step is a hurry, 16 is a stroll"""),
    ],
    outro="Contact, passing, bob and a loop: the base of every walk. Animation is mostly the polish that "
          "comes after this.",
)


# ===========================================================================
# G4 Mantaflow: fire, smoke and liquid
# ===========================================================================

def _setup_fluids(s):
    _stage(s, cam=(0, -11, 3.5), target=(0, 0, 1.5), floor=14, energy=2.0)
    log = add_mesh(s, "Log", H.bm_cylinder, loc=(-2.5, 0, 0.2), rot=(0, math.radians(90), 0),
                   radius=0.2, depth=1.2, segments=12)
    H.assign_material(log, H.new_material("Bark", (0.12, 0.07, 0.04), 0.9))
    blob = add_mesh(s, "Water Blob", H.bm_uvsphere, loc=(2.5, 0, 2.2), radius=0.4, select=False)
    s.bind("log", log)
    s.bind("blob", blob)
    H.make_active(s, log)


def _fluid(o):
    return next((m for m in (o.modifiers if o else []) if m.type == 'FLUID'), None)


def _domains(s, kind):
    out = []
    for o in H.user_objects(s, 'MESH'):
        m = _fluid(o)
        if m and m.fluid_type == 'DOMAIN' and m.domain_settings.domain_type == kind:
            out.append(o)
    return out


def chk_smoke(s):
    m = _fluid(s.obj("log"))
    return bool(m and m.fluid_type == 'FLOW' and _domains(s, 'GAS'))


def solve_smoke(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    H.make_active(s, s.obj("log"))
    op(s, bpy.ops.object.quick_smoke)
    H.make_active(s, s.obj("log"))


def chk_fire(s):
    m = _fluid(s.obj("log"))
    return bool(m and m.fluid_type == 'FLOW' and m.flow_settings.flow_type in {'FIRE', 'BOTH'})


def solve_fire(s):
    _fluid(s.obj("log")).flow_settings.flow_type = 'BOTH'


def chk_gas_res(s):
    d = _domains(s, 'GAS')
    return bool(d and _fluid(d[0]).domain_settings.resolution_max >= 64)


def solve_gas_res(s):
    _fluid(_domains(s, 'GAS')[0]).domain_settings.resolution_max = 64


def _volume(o):
    m = H.material(o)
    return H.first(H.nodes_of(m.node_tree, 'ShaderNodeVolumePrincipled')) if m and m.node_tree else None


def chk_flame_shader(s):
    d = _domains(s, 'GAS')
    v = _volume(d[0]) if d else None
    return bool(v and v.inputs["Blackbody Intensity"].default_value >= 0.5)


def solve_flame_shader(s):
    d = _domains(s, 'GAS')[0]
    v = _volume(d)
    if v is None:
        m = bpy.data.materials.new("Smoke Domain Material")
        try:
            m.use_nodes = True
        except AttributeError:
            pass
        t = m.node_tree
        for n in list(t.nodes):
            if n.bl_idname != 'ShaderNodeOutputMaterial':
                t.nodes.remove(n)
        v = t.nodes.new('ShaderNodeVolumePrincipled')
        out = H.first(H.nodes_of(t, 'ShaderNodeOutputMaterial'))
        t.links.new(v.outputs[0], out.inputs["Volume"])
        H.assign_material(d, m)
    v.inputs["Blackbody Intensity"].default_value = 1.0


def chk_liquid(s):
    m = _fluid(s.obj("blob"))
    return bool(m and m.fluid_type == 'FLOW' and _domains(s, 'LIQUID'))


def solve_liquid(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    H.make_active(s, s.obj("blob"))
    op(s, bpy.ops.object.quick_liquid)


def chk_liquid_res(s):
    d = _domains(s, 'LIQUID')
    return bool(d and _fluid(d[0]).domain_settings.resolution_max >= 64)


def solve_liquid_res(s):
    _fluid(_domains(s, 'LIQUID')[0]).domain_settings.resolution_max = 64


L_FLUIDS = Lesson(
    "grad_fluids", "Fire, Smoke & Liquid (Mantaflow)", 4,
    """Blender's Mantaflow simulates gas (smoke and fire) and liquid inside a box called the domain.
Objects inside are flows (sources), effectors (obstacles) or both. You'll light a log on fire with Quick
Smoke, tune the resolution and the flame shader, then drop a blob of water with Quick Liquid.""",
    track=TRACK, minutes=25, setup=_setup_fluids,
    goals=["Domains, flows and effectors", "Quick Effects", "Fire + Smoke flows", "Resolution and cost",
           "Blackbody flames", "Liquid domains", "Baking caches"],
    steps=[
        Step("Quick Smoke", """Select the log and choose Object > Quick Effects > Quick Smoke. Blender adds a
Smoke Domain box around it and makes the log a flow source. Play (Space) from frame 1: grey smoke rises
from the log.""",
             chk_smoke, menu="Object > Quick Effects > Quick Smoke", solve=solve_smoke, mode='OBJECT'),
        Step("Make it fire", """Select the log. Physics tab > Fluid > Settings: Flow Type: Fire + Smoke.
Restart at frame 1 and play again: flames now rise from the log, with smoke above them.""",
             chk_fire, menu="Physics > Fluid (log) > Flow Type: Fire + Smoke", solve=solve_fire),
        Step("More detail", """Select the domain. Physics > Settings > Resolution Divisions: 64. The domain
is split into a 3D grid, and more divisions mean finer swirls but much slower simulation (doubling the
resolution makes it about 8x slower). 32 is good for testing, 128+ for final shots.""",
             chk_gas_res, menu="Domain > Physics > Resolution Divisions 64", solve=solve_gas_res),
        Step("Glowing flames", """The domain's material uses a Principled Volume. Set its Blackbody
Intensity to 1: the simulated temperature now glows like a real flame, from deep red to yellow.""",
             chk_flame_shader, menu="Domain material > Principled Volume > Blackbody Intensity 1",
             solve=solve_flame_shader, tip="Volumes look much better in Cycles."),
        Step("A splash of water", """Select the Water Blob and choose Object > Quick Effects > Quick Liquid.
A Liquid Domain appears. Play from frame 1: the blob falls and splashes inside its domain.""",
             chk_liquid, menu="Object > Quick Effects > Quick Liquid", solve=solve_liquid, mode='OBJECT',
             hint="Liquids stay inside the domain. Scale the domain (in Object Mode) to give it room."),
        Step("Liquid detail", """Select the Liquid Domain and set Resolution Divisions to 64. Liquid also has
a Mesh option (Physics > Mesh) that builds a smooth surface for rendering.""",
             chk_liquid_res, menu="Liquid Domain > Physics > Resolution Divisions 64", solve=solve_liquid_res),
        Step("Bake before you render", """Simulations are cached frame by frame. For final work set the
domain's Cache Type to All (or Modular) and click Bake Data (and Bake Mesh for liquids). Baked
simulations play back and render without recalculating. Always save the .blend before a long bake: the
cache is stored next to the file."""),
    ],
    outro="Fire, smoke and liquid from a few clicks plus the settings that matter. The rest is "
          "resolution, patience and baking.",
)


# ===========================================================================
# G5 Render passes, view layers & light linking
# ===========================================================================

def _setup_passes(s):
    _stage(s, cam=(0, -6.5, 1.8), target=(0, 0, 0.9), floor=20, energy=0.5, engine_name='CYCLES')
    hero = ensure_coll(s, "Hero", activate=False)
    setc = ensure_coll(s, "Set", activate=False)
    ped = add_mesh(s, "Pedestal", H.bm_cylinder, loc=(0, 0, 0.4), radius=0.6, depth=0.8, select=False)
    back = add_mesh(s, "Backdrop", H.bm_cube, loc=(0, 3, 1.5), scale=(4, 0.1, 1.5), select=False)
    orb = add_mesh(s, "Orb", H.bm_uvsphere, loc=(0, 0, 1.3), radius=0.45, select=False)
    H.shade_smooth(orb)
    H.assign_material(orb, H.new_material("Orb Red", (0.6, 0.05, 0.04), 0.25))
    H.assign_material(ped, H.new_material("Pedestal Grey", (0.4, 0.4, 0.42), 0.6))
    H.assign_material(back, H.new_material("Backdrop Blue", (0.1, 0.15, 0.25), 0.8))
    for o, c in ((orb, hero), (ped, setc), (back, setc)):
        for uc in list(o.users_collection):
            uc.objects.unlink(o)
        c.objects.link(o)
    key = add_light(s, "Key Light", 'AREA', 300, loc=(-2.5, -2.5, 3), rot=_aim((-2.5, -2.5, 3), (0, 0, 1)))
    rim = add_light(s, "Rim Light", 'SPOT', 500, loc=(1.8, 2.2, 2.6), rot=_aim((1.8, 2.2, 2.6), (0, 0, 1.2)))
    s.bind("orb", orb)
    s.bind("pedestal", ped)
    s.bind("rim", rim)
    s.scene.world.mist_settings.start, s.scene.world.mist_settings.depth = 5, 25


def chk_passes(s):
    vl = s.view_layer
    return vl.use_pass_mist and vl.use_pass_cryptomatte_object


def solve_passes(s):
    s.view_layer.use_pass_mist = True
    s.view_layer.use_pass_cryptomatte_object = True


def chk_mist_range(s):
    ms = s.scene.world.mist_settings
    return ms.depth <= 15


def solve_mist_range(s):
    ms = s.scene.world.mist_settings
    ms.start, ms.depth = 4.0, 10.0


def chk_link(s):
    rim, orb, ped = s.obj("rim"), s.obj("orb"), s.obj("pedestal")
    c = rim.light_linking.receiver_collection if rim else None
    return bool(c and orb.name in c.all_objects and ped.name not in c.all_objects)


def solve_link(s):
    rim = s.obj("rim")
    c = rim.light_linking.receiver_collection
    if c is None:
        c = bpy.data.collections.new("Rim Receivers")
        rim.light_linking.receiver_collection = c
    orb = s.obj("orb")
    if orb.name not in c.objects:
        c.objects.link(orb)


def chk_exr(s):
    im = s.scene.render.image_settings
    return getattr(im, "media_type", "") == 'MULTI_LAYER_IMAGE' or im.file_format == 'OPEN_EXR_MULTILAYER'


def solve_exr(s):
    im = s.scene.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = 'MULTI_LAYER_IMAGE'
    else:
        im.file_format = 'OPEN_EXR_MULTILAYER'


def _layer_coll(vl, name):
    def walk(lc):
        if lc.collection.name.lower().startswith(name.lower()):
            return lc
        for ch in lc.children:
            r = walk(ch)
            if r:
                return r
        return None
    return walk(vl.layer_collection)


def chk_view_layer(s):
    for vl in s.scene.view_layers:
        if vl == s.scene.view_layers[0]:
            continue
        lc = _layer_coll(vl, "Hero")
        if lc and lc.holdout:
            return True
    return False


def solve_view_layer(s):
    vl = next((v for v in s.scene.view_layers if v.name.startswith("Background")), None) or \
        s.scene.view_layers.new("Background")
    _layer_coll(vl, "Hero").holdout = True


def _ctree(s):
    return getattr(s.scene, "compositing_node_group", None)


def chk_mist_comp(s):
    t = _ctree(s)
    return bool(t and any(l.from_socket.name == "Mist" for l in t.links))


def solve_mist_comp(s):
    if _ctree(s) is None:
        t = bpy.data.node_groups.new("Compositing", 'CompositorNodeTree')
        t.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = t.nodes.new('CompositorNodeRLayers')
        o = t.nodes.new('NodeGroupOutput')
        rl.location, o.location = (-400, 0), (400, 0)
        t.links.new(rl.outputs["Image"], o.inputs[0])
        s.scene.compositing_node_group = t
    t = _ctree(s)
    rl = H.first(H.nodes_of(t, 'CompositorNodeRLayers'))
    out = H.first(H.nodes_of(t, 'NodeGroupOutput'))
    mix = _node(t, 'ShaderNodeMix', (100, 0), "fog")
    mix.data_type = 'RGBA'
    _in(mix, "B").default_value = (0.55, 0.62, 0.75, 1)
    t.links.new(rl.outputs["Mist"], _in(mix, "Factor"))
    t.links.new(rl.outputs["Image"], _in(mix, "A"))
    t.links.new(_out(mix), out.inputs[0])


L_PASSES = Lesson(
    "grad_passes", "Render Passes, View Layers & Light Linking", 5,
    """Film and product work rarely ship the raw render. Studios render separate passes (depth, mist,
object masks) and layers, then combine them in compositing so they can change things without
re-rendering. You'll set up passes, use light linking so the rim light only touches the hero, save
everything to a multilayer EXR, split the render into view layers and use the mist pass in the
compositor.""",
    track=TRACK, minutes=20, setup=_setup_passes,
    goals=["Mist and Cryptomatte passes", "Mist range", "Light linking", "Multilayer EXR",
           "View layers and holdouts", "Compositing with passes"],
    steps=[
        Step("Turn on passes", """View Layer Properties (the stacked-images tab) > Passes: tick Data > Mist and
Cryptomatte > Object. Each pass is an extra image saved with the render: distance as fog, and a mask for
every object.""",
             chk_passes, menu="View Layer > Passes > Mist · Cryptomatte > Object", solve=solve_passes),
        Step("Set the mist range", """World Properties > Mist Pass: Start 4 m, Depth 10 m. The mist pass
goes from black at 4 m to white at 14 m from the camera, matched to this small scene.""",
             chk_mist_range, menu="World > Mist Pass > Start 4 · Depth 10", solve=solve_mist_range),
        Step("Light linking", """The Rim Light should only outline the orb, not the pedestal. Select the Rim
Light, Object Properties > Shading > Light Linking > Receivers: click New, then drag the Orb from the
Outliner into the list. Now the rim light only lights the orb.""",
             chk_link, menu="Rim Light > Object > Shading > Light Linking > Receivers: New + Orb",
             solve=solve_link,
             tip="Shadow Linking (just below) does the same for which objects cast shadows."),
        Step("Multilayer EXR", """Output Properties > Output: set Media Type to Multi-Layer EXR. One file holds
every pass and view layer, in full 32-bit float.""",
             chk_exr, menu="Output > Media Type: Multi-Layer EXR", solve=solve_exr),
        Step("A background view layer", """Top right of the window, next to the View Layer name, click the
New View Layer button and name it "Background". In this layer, in the Outliner, right-click the Hero
collection > Set Holdout. This layer renders the set with a hole where the orb is, so the orb and the
background can be graded separately.""",
             chk_view_layer, menu="View Layer > New · Outliner: Hero > right-click > Set Holdout",
             solve=solve_view_layer),
        Step("Fog from the mist pass", """In Compositing (New), add a Mix Color node: Render Layers Image → A,
a pale blue-grey → B, and the Render Layers Mist output → Factor. Mix → output. Distant things fade
into fog, all after rendering.""",
             chk_mist_comp, solve=solve_mist_comp),
    ],
    outro="Passes, layers, linking and EXRs. The compositing side of a render is now yours to control.",
)


# ===========================================================================
# G6 Game export: glTF & USD
# ===========================================================================

def _export_dir():
    return _user_dir("exports")


def _setup_export(s):
    _stage(s, cam=(4, -4, 3), target=(0, 0, 0.5), floor=0)
    c = add_mesh(s, "crate final v2", H.bm_cube, loc=(0, 0, 0.5))
    c.scale = (0.5, 0.5, 0.5)
    c.rotation_euler = (0, 0, math.radians(15))
    b = c.modifiers.new("Bevel", 'BEVEL')
    b.width, b.segments = 0.04, 2
    H.assign_material(c, H.new_material("Crate Wood", (0.35, 0.2, 0.08), 0.7))
    s.bind("crate", c)
    s.data["t0"] = time.time()


def chk_applied(s):
    c = s.obj("crate")
    return bool(c and all(abs(x - 1) < 1e-3 for x in c.scale) and all(abs(r) < 1e-4 for r in c.rotation_euler))


def solve_applied(s):
    c = s.obj("crate")
    H.set_mode(s, H.active(s), 'OBJECT')
    H.make_active(s, c)
    op(s, bpy.ops.object.transform_apply, location=False, rotation=True, scale=True)


def chk_named(s):
    c = s.obj("crate")
    return bool(c and c.name.startswith("SM_") and " " not in c.name)


def solve_named(s):
    s.obj("crate").name = "SM_Crate"


def _fresh(path, s):
    return os.path.exists(path) and os.path.getmtime(path) >= s.data.get("t0", 0) - 1


def _exported(s, ext):
    d = _export_dir()
    return any(f.lower().endswith(ext) and _fresh(os.path.join(d, f), s) for f in os.listdir(d))


def chk_gltf(s):
    return _exported(s, ".glb") or _exported(s, ".gltf")


def solve_gltf(s):
    c = s.obj("crate")
    H.make_active(s, c)
    op(s, bpy.ops.export_scene.gltf, filepath=os.path.join(_export_dir(), "SM_Crate.glb"),
       export_format='GLB', use_selection=True, export_apply=True)


def chk_usd(s):
    return any(_exported(s, e) for e in (".usd", ".usdc", ".usda", ".usdz"))


def solve_usd(s):
    c = s.obj("crate")
    H.make_active(s, c)
    op(s, bpy.ops.wm.usd_export, filepath=os.path.join(_export_dir(), "SM_Crate.usdc"), selected_objects_only=True)


L_EXPORT = Lesson(
    "grad_export", "Game Export: glTF & USD", 3,
    """Assets made in Blender often end up in game engines (Godot, Unity, Unreal) or other programs.
Clean exports need applied transforms, sensible names and the right format: glTF for real-time and the web,
USD for film and big pipelines. You'll prepare a crate and export it both ways.""",
    track=TRACK, minutes=12, setup=_setup_export,
    goals=["Applying rotation and scale", "Naming conventions (SM_ for static meshes)",
           "glTF 2.0 (.glb) export", "USD export", "Modifiers and materials in exports"],
    steps=[
        Step("Apply transforms", """The crate was scaled and rotated in Object Mode. Game engines read that
as a transform on top of the mesh, which causes odd physics and lighting. Select it and Ctrl+A > Rotation &
Scale.""",
             chk_applied, keys="Click crate · Ctrl A > Rotation & Scale", solve=solve_applied, mode='OBJECT'),
        Step("Name it properly", """Rename it "SM_Crate" (F2). SM_ means static mesh (SK_ for skinned
meshes). Spaces and "final v2" in names break scripts and engine import rules.""",
             chk_named, keys="F2 · SM_Crate", solve=solve_named),
        Step("Export glTF", """With the crate selected: File > Export > glTF 2.0. Format: glTF Binary (.glb),
Include > Selected Objects, Data > Mesh > Apply Modifiers on. Save it as SM_Crate.glb in the exports folder
(Copy folder path below, then paste it into the file browser's path field).""",
             chk_gltf, menu="File > Export > glTF 2.0 · .glb · Selected Objects · Apply Modifiers",
             solve=solve_gltf, copy=("Copy folder path", lambda s: _export_dir()),
             tip="glTF stores materials as PBR (Base Color, Metallic, Roughness, Normal), which most engines read directly."),
        Step("Export USD", """File > Export > Universal Scene Description, tick Selected Only, and save it as
SM_Crate.usdc in the same folder. USD is used by film studios and tools like Houdini, Omniverse and
Apple's Reality Composer. It can hold whole scenes, layers and variants.""",
             chk_usd, menu="File > Export > Universal Scene Description · Selected Only",
             solve=solve_usd, copy=("Copy folder path", lambda s: _export_dir())),
        Step("Export checklist", """• Scale: Blender metres become engine units. Check a 1 m cube imports at 1 m
• Origin: put it where the asset should pivot and snap (usually the base centre)
• Normals: Mesh > Normals > Recalculate Outside (Shift+N) before exporting
• Collisions: Unreal reads UCX_ meshes, Godot reads -col suffixes
• Textures: bake procedural materials to images first (Year 2: Baking)"""),
    ],
    outro="Clean, named, applied and exported. Your assets can now leave Blender.",
)


# ===========================================================================
# G7 Writing an add-on
# ===========================================================================

ADDON_CODE = '''import bpy
import math


class OBJECT_OT_ring_maker(bpy.types.Operator):
    """Make a ring of cubes around the 3D cursor"""
    bl_idname = "object.ring_maker"
    bl_label = "Ring Maker"
    bl_options = {'REGISTER', 'UNDO'}

    count: bpy.props.IntProperty(name="Count", default=12, min=3, max=100)
    radius: bpy.props.FloatProperty(name="Radius", default=3.0, min=0.1, unit='LENGTH')

    def execute(self, context):
        centre = context.scene.cursor.location
        for i in range(self.count):
            a = i / self.count * math.tau
            loc = (centre.x + math.cos(a) * self.radius, centre.y + math.sin(a) * self.radius, centre.z)
            bpy.ops.mesh.primitive_cube_add(size=0.5, location=loc)
            context.active_object.name = "Ring"
        return {'FINISHED'}


def menu(self, context):
    self.layout.operator(OBJECT_OT_ring_maker.bl_idname, icon='MESH_CIRCLE')


def register():
    bpy.utils.register_class(OBJECT_OT_ring_maker)
    bpy.types.VIEW3D_MT_mesh_add.append(menu)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu)
    bpy.utils.unregister_class(OBJECT_OT_ring_maker)


if __name__ == "__main__":
    # Running it again replaces the old version
    if hasattr(bpy.types, "OBJECT_OT_ring_maker"):
        try:
            unregister()
        except Exception:
            pass
    register()
'''

MANIFEST = '''schema_version = "1.0.0"
id = "ring_maker"
version = "1.0.0"
name = "Ring Maker"
tagline = "Make a ring of cubes around the 3D cursor"
maintainer = "Your Name"
type = "add-on"
blender_version_min = "4.2.0"
license = ["SPDX:GPL-3.0-or-later"]
'''


def _setup_addon(s):
    _stage(s, cam=(8, -8, 6), target=(0, 0, 0), floor=12)


def chk_text(s):
    return any("ring_maker" in t.as_string() and "register_class" in t.as_string() for t in bpy.data.texts)


def solve_text(s):
    t = bpy.data.texts.get("ring_maker.py") or bpy.data.texts.new("ring_maker.py")
    t.clear()
    t.write(ADDON_CODE)


def chk_registered(s):
    return hasattr(bpy.types, "OBJECT_OT_ring_maker")


def solve_registered(s):
    if not chk_text(s):
        solve_text(s)
    t = next(t for t in bpy.data.texts if "ring_maker" in t.as_string())
    exec(compile(t.as_string(), t.name, 'exec'), {"__name__": "__main__"})


def chk_ring(s):
    return sum(1 for o in H.user_objects(s, 'MESH') if o.name.startswith("Ring")) >= 3


def solve_ring(s):
    if not chk_registered(s):
        solve_registered(s)
    H.set_mode(s, H.active(s), 'OBJECT')
    op(s, bpy.ops.object.ring_maker, count=12, radius=3.0)


L_ADDON = Lesson(
    "grad_addon", "Write Your Own Add-on", 4,
    """Everything in Blender's interface is Python, and you can add your own tools. You'll write a
small add-on: an operator with settings (a ring of cubes around the cursor), a menu entry, and the
manifest file that makes it an installable extension. This extension is written the same way.""",
    track=TRACK, minutes=20, setup=_setup_addon, workspace="Scripting",
    goals=["Operators (bl_idname, execute)", "Properties and the redo panel", "Registering classes",
           "Adding to menus", "Extensions and blender_manifest.toml"],
    steps=[
        Step("Open the Scripting workspace", """Click the Scripting tab. In the Text Editor click New and name
the text "ring_maker.py" (Text > Rename, or the name field).""",
             lambda s: H.any_area(ui_type='TEXT_EDITOR') is not None, interactive=True,
             solve=lambda s: bpy.ops.ltb.workspace(name="Scripting")),
        Step("Write the operator", """Click Copy add-on code below and paste it into the text (Ctrl+V with
the mouse over the Text Editor). Read it top to bottom:
• the class is an Operator: bl_idname is its Python name, bl_label its menu name
• count and radius are properties, shown in the redo panel after it runs
• execute() does the work and returns FINISHED
• register() adds the class and a menu entry, and unregister() removes them""",
             chk_text, copy=("Copy add-on code", lambda s: ADDON_CODE), solve=solve_text),
        Step("Run it", """Press Alt+P (or the play button) to run the script. Nothing visible happens yet:
the operator is now registered and Blender knows about Ring Maker.""",
             chk_registered, keys="Mouse over Text Editor · Alt P", solve=solve_registered,
             hint="Errors appear in the Info editor and in the system console (Window > Toggle System Console on Windows)."),
        Step("Use your tool", """Back in the 3D viewport, Shift+A > Mesh: Ring Maker is at the bottom of the
menu. Click it: a ring of cubes appears. Open the redo panel (bottom left) and change Count and Radius.
Your properties work like any built-in tool's.""",
             chk_ring, keys="Shift A > Mesh > Ring Maker · F9 redo panel", solve=solve_ring, mode='OBJECT'),
        Step("Make it an extension", """To share it: make a folder with ring_maker.py renamed to __init__.py,
plus a blender_manifest.toml (Copy manifest below). Zip the folder and install it with Edit > Preferences
> Get Extensions > ⌄ > Install from Disk. From Blender 4.2 on, extensions.blender.org hosts
add-ons packaged this way.""",
             copy=("Copy manifest", lambda s: MANIFEST)),
        Step("Where to learn more", """• Python Tooltips (Preferences > Interface) show the Python path of
any button
• Edit > Operator Search finds operators. Right-click a button > Copy Python Command
• The Info editor logs every action as Python
• Templates: Text Editor > Templates > Python has operator, panel and menu examples
• API reference: docs.blender.org/api/current"""),
    ],
    outro="You've extended Blender with your own tool. Every add-on, including this tutor, starts like "
          "this.",
)


# ===========================================================================
# G8 Capstone
# ===========================================================================

def _setup_capstone(s):
    ensure_world(s, (0.05, 0.05, 0.06), 1.0)
    set_engine(s)


def _mine(s):
    return [o for o in H.user_objects(s) if not H.is_ref(o)]


def c_meshes(s):
    return sum(1 for o in _mine(s) if o.type in {'MESH', 'CURVE', 'FONT', 'META', 'CURVES'}) >= 8


def c_materials(s):
    mats = {sl.material.name for o in _mine(s) for sl in getattr(o, "material_slots", []) if sl.material}
    return len(mats) >= 4


def c_stack(s):
    return any(len(o.modifiers) >= 2 for o in _mine(s))


def c_procedural(s):
    return any(m.type == 'NODES' for o in _mine(s) for m in o.modifiers)


def c_camera(s):
    return s.scene.camera is not None and not H.is_ref(s.scene.camera)


def c_light(s):
    lights = sum(1 for o in _mine(s) if o.type == 'LIGHT')
    w = s.scene.world
    textured = bool(w and w.node_tree and any(n.bl_idname in {'ShaderNodeTexSky', 'ShaderNodeTexEnvironment',
                                                              'ShaderNodeValToRGB'} for n in w.node_tree.nodes))
    return lights >= 2 or (lights >= 1 and textured)


def c_animated(s):
    return any(H.fcurves(o) for o in _mine(s)) or any(H.fcurves(o.data) for o in _mine(s) if o.data)


def c_render(s):
    r = s.scene.render
    return r.resolution_x >= 1920 and r.resolution_percentage == 100


def solve_capstone(s):
    """Show Me: a tiny scene that ticks every automatic box (so the test can check the checklist)."""
    H.set_mode(s, H.active(s), 'OBJECT')
    mats = [H.new_material(f"Capstone {i}", c, 0.5) for i, c in enumerate(
        [(0.8, 0.2, 0.1), (0.1, 0.5, 0.2), (0.2, 0.3, 0.8), (0.8, 0.7, 0.2)])]
    for i in range(8):
        o = add_mesh(s, f"Block {i}", H.bm_cube, loc=(i * 1.5 - 5, 0, 0.5), size=1.0, select=False)
        H.assign_material(o, mats[i % 4])
    o = s.scene.objects["Block 0"]
    H.add_mod(o, 'BEVEL', width=0.05)
    H.add_mod(o, 'SUBSURF', levels=1)
    g = s.scene.objects["Block 1"].modifiers.new("GN", 'NODES')
    t = bpy.data.node_groups.new("Capstone GN", 'GeometryNodeTree')
    t.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, out = t.nodes.new('NodeGroupInput'), t.nodes.new('NodeGroupOutput')
    t.links.new(i.outputs[0], out.inputs[0])
    g.node_group = t
    if s.scene.camera is None:
        add_camera(s)
    for n in ("Capstone Key", "Capstone Fill"):
        add_light(s, n, 'AREA', 300)
    b = s.scene.objects["Block 2"]
    b.keyframe_insert("location", frame=1)
    b.location.z += 1
    b.keyframe_insert("location", frame=24)
    r = s.scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    for idx, (label, fn) in enumerate(s.step.checklist):
        if fn is None:
            s.tick(idx, True)


L_CAPSTONE = Lesson(
    "grad_capstone", "Capstone: Your Own Scene", 5,
    """The final project is yours: design and build a complete scene of your own, using everything from
the course. There are no step-by-step instructions. The checklist below shows what a finished,
portfolio-ready scene needs. The tutor ticks the technical items as your scene meets them, and you
judge the artistic ones honestly.""",
    track=TRACK, minutes=240, setup=_setup_capstone,
    goals=["Planning a scene from a brief", "Combining modelling, materials, lighting and animation",
           "Procedural and non-destructive workflows", "Finishing and presenting work"],
    steps=[
        Step("The brief", """Pick one idea, or your own:
• A wizard's study at night: candles, books, a bubbling potion (fire sim, emission, clutter)
• A tiny shop on a city corner (the City Block kit plus props, signage and night lighting)
• A creature in its habitat (sculpt, rig it with Rigify, a short idle animation, scattered plants)
• A product ad: a hero object, studio lighting, light linking, passes, a turntable

Plan first: collect 5-10 reference images, sketch the camera framing and block it out in grey before
any detail."""),
        Step("Build your scene", """Work through it like the projects: blockout, assets, materials, lighting,
camera, render. Use the Learn catalog to revisit any lesson. When the checklist is complete you're done.""",
             checklist=[
                 ("At least 8 objects you made", c_meshes),
                 ("At least 4 different materials", c_materials),
                 ("A modifier stack (an object with 2+ modifiers)", c_stack),
                 ("Something procedural (a Geometry Nodes modifier)", c_procedural),
                 ("A scene camera", c_camera),
                 ("Considered lighting (2+ lights, or a light and a sky/HDRI world)", c_light),
                 ("Something animated", c_animated),
                 ("Full HD render settings (1920 wide, 100%)", c_render),
                 ("A clear focal point: the eye goes to one place first", None),
                 ("Consistent scale: everything matches real-world size", None),
                 ("Final image rendered and saved", None),
                 ("Shown to someone and acted on their feedback", None),
             ],
             solve=solve_capstone),
    ],
    outro="Congratulations: you've completed the whole Learn to Blender curriculum, from your first "
          "orbit around the viewport to your own finished scene. Keep making things.",
)


LESSONS = [L_SNOW, L_RIGIFY, L_WALK, L_FLUIDS, L_PASSES, L_EXPORT, L_ADDON, L_CAPSTONE]
