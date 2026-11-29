"""Project: Sci-Fi Hangar - a detailed environment built over eight chapters.

Puts the Detail Modeling techniques to work in one scene: panelled walls and I-beams, a landing pad
with radial lights, a dropship and a hover car, kitbashed greebles, refuelling hoses and pipes, crew
and cargo, practical lighting with god rays, and a cinematic hero shot. Everything is original and
built by code; the vehicle, crew, greeble and cable builders come from d_detail.py.

Layout (metres): hangar floor 30 x 20 m centred on the origin, walls 10 m high, a 14 x 7 m door in the
back wall (+Y) that opens onto a bright desert planet. The landing pad and dropship are at the centre,
nose towards the camera (-Y).
"""

from mathutils import Matrix

from ._common import *
from .p01_subway import ensure_coll, chk_coll_active, solve_coll, in_coll, _find_coll, chk_lens_fx, solve_lens_fx
from .t12_suite import solve_new_comp, chk_glare_type, solve_glare_type
from . import d_detail as D

TRACK = "Year 3: Project · Sci-Fi Hangar"
PROJECT = "Sci-Fi Hangar"

SPEC = {   # key: (size, centre)
    "floor":   ((30, 20, 0), (0, 0, 0)),
    "back":    ((30, 0.5, 10), (0, 10.25, 5)),
    "left":    ((0.5, 20, 10), (-15.25, 0, 5)),
    "right":   ((0.5, 20, 10), (15.25, 0, 5)),
    "ceiling": ((31, 21, 0.5), (0, 0, 10.25)),
    "door":    ((14, 1.5, 7), (0, 10.25, 3.5)),
}
NAMES = {"floor": "Hangar Floor", "back": "Back Wall", "left": "Left Wall", "right": "Right Wall",
         "ceiling": "Ceiling", "door": "Door Cutter"}
PAD_TOP = 0.2
CAM_LOC = (-8.5, -9.2, 1.6)        # chapter 1: eye level
CAM_TARGET = (0.5, 1.0, 2.6)
HERO_LOC = (-8.0, -8.8, 0.85)      # chapter 8: low, looking up at the ship
HERO_TARGET = (0.5, 1.0, 3.4)


def _find(s, key, tol=0.12, pos=0.6):
    size, centre = SPEC[key]
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d, c = mx - mn, (mn + mx) / 2
        if all(abs(d[i] - size[i]) <= max(tol * size[i], 0.08) for i in range(3)) and \
                (c - Vector(centre)).length <= pos:
            return o
    return None


def _applied(o):
    return all(abs(x - 1) < 1e-3 for x in o.scale)


def chk_box(key, coll="Structure"):
    def chk(s):
        o = _find(s, key)
        if o is None or not _applied(o) or not in_coll(o, coll):
            return False
        s.bind(key, o)
        return True
    return chk


def make_box(s, key, coll="Structure"):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, coll)
    size, c = SPEC[key]
    if size[2] == 0:
        op(s, bpy.ops.mesh.primitive_plane_add, size=1, location=c)
        o = H.active(s)
        o.scale = (size[0], size[1], 1)
    else:
        op(s, bpy.ops.mesh.primitive_cube_add, size=1, location=c)
        o = H.active(s)
        o.scale = size
    op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    o.name = NAMES[key]
    s.bind(key, o)
    return o


def _box(key, coll="Structure"):
    return lambda s: make_box(s, key, coll)


def _eval_bounds(s, o):
    """World-space bounds including modifiers (arrays, mirrors, instances)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _has_emission(o, min_strength=3.0):
    for sl in getattr(o, "material_slots", []):
        p = H.principled(sl.material)
        if p and p.inputs["Emission Strength"].default_value >= min_strength and \
                max(p.inputs["Emission Color"].default_value[:3]) > 0.2:
            return True
    return False


# ===========================================================================
# Chapter 1 - Blockout & scale
# ===========================================================================

def setup_hangar(s):
    ensure_world(s, (0.08, 0.08, 0.09), 1.0)
    set_engine(s)
    s.scene.unit_settings.system = 'METRIC'
    s.scene.cursor.location = (0, 0, 0)
    add_light(s, "Work Light", 'SUN', 2.5, loc=(0, 0, 20), rot=(math.radians(35), 0, math.radians(25)))


def solve_ceiling(s):
    o = make_box(s, "ceiling")
    o.hide_set(True, view_layer=s.view_layer)      # viewport only: it still renders
    o.hide_viewport = True                         # (also survives scene switches for checkpoints)


def chk_door(s):
    b = s.obj("back", 'MESH')
    if not b:
        return False
    for m in b.modifiers:
        if m.type == 'BOOLEAN' and m.operation == 'DIFFERENCE' and m.object:
            mn, mx = H.bounds(m.object)
            d = mx - mn
            if 10 <= d.x <= 18 and 5 <= d.z <= 9 and mn.z <= 0.05:
                return True
    return False


def solve_door(s):
    b = s.obj("back", 'MESH')
    c = make_box(s, "door")
    c.display_type = 'WIRE'
    c.hide_render = True
    m = b.modifiers.new("Door", 'BOOLEAN')
    m.operation, m.object, m.solver = 'DIFFERENCE', c, 'EXACT'


def _person_ok(o):
    mn, mx = H.bounds(o)
    d = mx - mn
    return 1.5 <= d.z <= 1.95 and abs(mn.z) < 0.25


def chk_scale_person(s):
    for o in H.user_objects(s, 'MESH'):
        if not _person_ok(o):
            continue
        mn, mx = H.bounds(o)
        if H.mod(o, 'SKIN') or max(mx.x - mn.x, mx.y - mn.y) < 0.9:
            return True
    return False


def solve_scale_person(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Crew", activate=False)
    D.make_human(s, "Crew Chief", loc=(-6.0, -1.6, 0), coll=coll, rot_z=math.radians(-120), material=_suit())


def _suit():
    return bpy.data.materials.get("Flight Suit") or H.new_material("Flight Suit", (0.75, 0.32, 0.06), 0.6)


def chk_camera(s):
    c = s.scene.camera
    if c is None or H.is_ref(c):
        return False
    loc = c.matrix_world.translation
    return abs(loc.x) < 14.5 and abs(loc.y) < 9.8 and 1.2 <= loc.z <= 2.0


def solve_camera(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = CAM_LOC
    c.rotation_euler = H.look_at(CAM_LOC, CAM_TARGET)
    c.data.lens = 24
    s.scene.camera = c


L_BLOCKOUT = Lesson(
    "hangar_1_blockout", "Hangar 1 · Blockout & Scale", 4,
    """The final environment project brings every detail technique together: a sci-fi hangar with panelled
walls, a dropship on a landing pad, kitbashed machinery, crew and cargo, and dramatic light through the
hangar door. Like every big scene, it starts as a blockout at real size: a 30 x 20 m hall, 10 m high,
with a door opening onto an alien planet.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=20, setup=setup_hangar,
    goals=["Planning a large interior", "Typed sizes for a blockout", "Boolean openings",
           "A person for scale", "An eye-level camera early"],
    steps=[
        Step("The plan", """The hangar floor is 30 m (X) by 20 m (Y), with walls 10 m high. The back wall (+Y) has
a 14 x 7 m door. The dropship will sit on a landing pad in the middle, nose towards the camera (-Y).

Collections keep a scene like this manageable: Structure, Ship, Crew, Dressing and Lighting."""),
        Step("A Structure collection", """Make a collection "Structure" and click it to make it active.""",
             chk_coll_active("Structure"), menu="Outliner > right-click > New Collection",
             solve=solve_coll("Structure")),
        Step("The floor", """Add a Plane: S X 15, S Y 10 (30 x 20 m). Apply scale, name it "Hangar Floor".""",
             chk_box("floor"), keys="Plane · S X 15 · S Y 10 · Ctrl A", solve=_box("floor"), mode='OBJECT'),
        Step("The back wall", """Add a Cube: S X 15, S Y 0.25, S Z 5, then G Y 10.25, G Z 5 (30 m long, 50 cm
thick, 10 m tall). Apply scale.""",
             chk_box("back"), keys="Cube · S X 15 · S Y 0.25 · S Z 5 · G Y 10.25 · G Z 5 · Ctrl A",
             solve=_box("back"), mode='OBJECT'),
        Step("Side walls", """Add a Cube: S X 0.25, S Y 10, S Z 5, then G X -15.25, G Z 5 for the left wall. Apply
scale. Duplicate it to X +15.25 for the right wall (Shift+D, X 30.5).""",
             lambda s: chk_box("left")(s) and chk_box("right")(s),
             keys="Cube · S X 0.25 · S Y 10 · S Z 5 · G X -15.25 · G Z 5 · Ctrl A · Shift D X 30.5",
             solve=lambda s: (make_box(s, "left"), make_box(s, "right")), mode='OBJECT'),
        Step("The ceiling", """Add a Cube: S X 15.5, S Y 10.5, S Z 0.25, G Z 10.25. Apply scale. Hide it (H) while
you work: H only hides it in the viewport, it still renders. Alt+H brings it back (if Show Me hid it,
use its monitor icon in the Outliner).""",
             chk_box("ceiling"), keys="Cube · S X 15.5 · S Y 10.5 · S Z 0.25 · G Z 10.25 · Ctrl A · H",
             solve=solve_ceiling, mode='OBJECT'),
        Step("Cut the hangar door", """Add a Cube for the opening: S X 7, S Y 0.75, S Z 3.5, then G Y 10.25,
G Z 3.5 (a 14 x 7 m door, a bit thicker than the wall). Apply scale and set it to Display As: Wire. Select
the back wall and add a Boolean modifier: Difference, Object = the cutter.""",
             chk_door, keys="Cube · S X 7 · S Y 0.75 · S Z 3.5 · G Y 10.25 · G Z 3.5 · Boolean: Difference",
             solve=solve_door, mode='OBJECT',
             hint="Untick the cutter's camera icon in the Outliner too, so it never renders."),
        Step("A person for scale", """Bring in the mannequin from L75: File > Append > your L75 .blend > Object >
Body (or Show Me makes one). Put it near the front left of the pad area. With a person in view, every
size decision gets easier: the door suddenly looks huge, as it should.""",
             chk_scale_person, keys="File > Append > Object", solve=solve_scale_person, mode='OBJECT',
             hint="Any 1.6-1.9 m tall object works for now, even a thin box."),
        Step("An eye-level camera", """Add a camera at the front left corner at eye height (Z 1.5), looking across the
hangar to the door: place the view, then Ctrl+Alt+Numpad 0. Set Focal Length to 24 mm. Checking through the
camera from the start keeps the work focused on what will be seen.""",
             chk_camera, keys="Navigate · Ctrl Alt Numpad 0 · Focal Length 24", solve=solve_camera, mode='OBJECT'),
        Step("Save the project", """Ctrl+S and save as scifi_hangar.blend.""", interactive=True),
    ],
    outro="A blocked-out hangar at real scale, a door, a person and a camera. Next: walls with real detail.",
)


# ===========================================================================
# Chapter 2 - Panelled walls & beams
# ===========================================================================

PANEL = 3.333


def wall_panel_bm(bm):
    """A 3.33 x 3.33 m wall module, 25 cm thick, face up (+Z): six raised plates, a vent and a hatch."""
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * PANEL, v.co.y * PANEL, (v.co.z + 0.5) * 0.25))
    H.loop_cut(bm, 'x', cuts=2)
    H.loop_cut(bm, 'y', cuts=1)
    tops = [f for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().z > 0.24]
    bmesh.ops.inset_individual(bm, faces=tops, thickness=0.035, depth=0.025)
    plates = sorted([f for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().z > 0.26],
                    key=lambda f: (round(f.calc_center_median().x, 1), round(f.calc_center_median().y, 1)))
    if len(plates) >= 6:
        vent, hatch = plates[1], plates[4]
        bmesh.ops.inset_individual(bm, faces=[vent], thickness=0.18, depth=0.0)
        H.extrude_faces(bm, [vent], (0, 0, -0.06))
        bmesh.ops.inset_individual(bm, faces=[hatch], thickness=0.25, depth=0.0)
        H.extrude_faces(bm, [hatch], (0, 0, 0.05))


def _hs(o, width=0.012):
    D.add_hs_modifiers(o, width)


def make_wall_panels(s, coll):
    me = bpy.data.meshes.new("Wall Panel")
    bm = bmesh.new()
    wall_panel_bm(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Wall Panel", me)
    coll.objects.link(o)
    o.rotation_euler = (0, math.radians(90), 0)
    o.location = (-15.0, -10 + PANEL / 2, PANEL / 2)
    me.materials.append(D.metal("Hangar Panel", (0.13, 0.14, 0.15), 0.5, 0.7))
    _hs(o)
    return o


def _arrays(o, along, up):
    a = o.modifiers.new("Along", 'ARRAY')
    a.count, a.relative_offset_displace = along, (0, 1, 0)
    b = o.modifiers.new("Up", 'ARRAY')
    b.count, b.relative_offset_displace = up, (-1, 0, 0)


def _panels(s):
    for o in H.user_objects(s, 'MESH'):
        if H.mod(o, 'ARRAY') and H.counts(o)[2] >= 20:
            return o
    return None


def chk_module(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = sorted(mx - mn)
        if H.counts(o)[2] >= 20 and 0.2 <= d[0] <= 0.45 and 3.0 <= d[1] <= 3.6 and 3.0 <= d[2] <= 3.6 \
                and H.mod(o, 'BEVEL') and mn.x <= -14.6:
            s.bind("panel", o)
            return True
    return False


def solve_module(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = make_wall_panels(s, ensure_coll(s, "Structure"))
    s.bind("panel", o)


def chk_tiled(s):
    o = s.obj("panel", 'MESH')
    if not o or not H.mod(o, 'ARRAY'):
        return False
    mn, mx = _eval_bounds(s, o)
    return (mx.y - mn.y) >= 18 and (mx.z - mn.z) >= 9


def solve_tiled(s):
    o = s.obj("panel", 'MESH')
    for m in [m for m in o.modifiers if m.type == 'ARRAY']:
        o.modifiers.remove(m)
    _arrays(o, 6, 3)


def chk_both_walls(s):
    o = s.obj("panel", 'MESH')
    m = H.mod(o, 'MIRROR') if o else None
    if not m or not m.use_axis[0]:
        return False
    mn, mx = _eval_bounds(s, o)
    return mn.x < -14 and mx.x > 14


def solve_both_walls(s):
    o = s.obj("panel", 'MESH')
    m = H.mod(o, 'MIRROR') or o.modifiers.new("Mirror", 'MIRROR')
    m.use_axis = (True, False, False)
    m.mirror_object = s.obj("floor", 'MESH')


STRUCT = ("back", "left", "right", "ceiling")


def chk_structure_mat(s):
    for k in STRUCT:
        o = s.obj(k, 'MESH')
        m = H.material(o) if o else None
        if not m or max(H.base_color(m)) > 0.15:
            return False
    return True


def solve_structure_mat(s):
    m = bpy.data.materials.get("Hangar Structure") or D.metal("Hangar Structure", (0.05, 0.052, 0.058), 0.7, 0.4)
    for k in STRUCT:
        H.assign_material(s.obj(k, 'MESH'), m)


def beam_bm(bm):
    """An I-beam 20 m long (Y), 0.8 m deep, 0.4 m wide."""
    H.bm_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.4, 20.0, 0.8), verts=bm.verts)
    sides = [f for f in bm.faces if abs(f.normal.x) > 0.9]
    bmesh.ops.inset_individual(bm, faces=sides, thickness=0.12, depth=-0.14)


def _beams(s):
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if not a:
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        if d.y >= 18 and 0.4 <= d.z <= 1.3 and d.x <= 0.8 and mx.z > 8.5:
            emn, emx = _eval_bounds(s, o)
            if emx.x - emn.x >= 20:
                return o
    return None


def chk_beams(s):
    return _beams(s) is not None


def make_beams(s, coll):
    me = bpy.data.meshes.new("Ceiling Beam")
    bm = bmesh.new()
    beam_bm(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Ceiling Beams", me)
    o.location = (-13.0, 0, 9.6)
    coll.objects.link(o)
    a = o.modifiers.new("Array", 'ARRAY')
    a.use_relative_offset, a.use_constant_offset = False, True
    a.constant_offset_displace = (3.714, 0, 0)
    a.count = 8
    me.materials.append(D.metal("Beam Steel", (0.08, 0.08, 0.09), 0.5, 0.9))
    _hs(o, 0.01)
    return o


def solve_beams(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_beams(s, ensure_coll(s, "Structure"))


L_WALLS = Lesson(
    "hangar_2_walls", "Hangar 2 · Panelled Walls & Beams", 4,
    """Huge flat walls look fake. Real hangars are clad in repeating panels with seams, vents and hatches, and
held up by steel beams. You'll model one detailed 3.33 m wall module (using the hull-panel techniques from
L73), tile it across a whole wall with two Array modifiers, mirror it to the other side, and add I-beams
across the ceiling.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=25,
    goals=["Designing a module that tiles", "Two-direction arrays", "Mirror around another object",
           "I-beams from an inset", "Detail at architectural scale"],
    steps=[
        Step("A wall module", """Model a 3.33 x 3.33 m panel, 25 cm thick, lying flat first: a cube scaled to size,
2 loop cuts one way and 1 the other (6 plates), individual inset with depth so the plates rise, a recessed
vent in one plate and a raised hatch in another. Add Bevel (0.012 m, Angle) and Weighted Normal, and Shade
Smooth (L73). Then stand it against the left wall: R Y 90, and move it to X -15, Y -8.33, Z 1.67.""",
             chk_module, keys="Cube · Ctrl R · I I + depth · Bevel + Weighted Normal · R Y 90 · G",
             solve=solve_module, mode='OBJECT',
             hint="The panel's face must touch the left wall's inner face at X -15 and fill one 3.33 m square."),
        Step("Tile the wall", """Add an Array modifier: Count 6, Relative Offset Y 1, which runs the panel 20 m along
the wall. Add a second Array: Count 3, Relative Offset X -1. The panel is rotated, so its local X points
down and -1 stacks it upwards to 10 m.""",
             chk_tiled, menu="Array: Count 6, Offset Y 1 · Array: Count 3, Offset X -1", solve=solve_tiled),
        Step("Both walls", """Add a Mirror modifier: Axis X, Mirror Object = the Hangar Floor (it sits at the world
origin). The whole panelled wall appears on the right side too, from one module.""",
             chk_both_walls, menu="Add Modifier > Mirror · X · Mirror Object: Hangar Floor", solve=solve_both_walls),
        Step("Dark structure", """Give the back wall, both side walls and the ceiling one shared material, "Hangar
Structure": a very dark gunmetal (about 0.05), Roughness 0.7. Select them all with the back wall last and
Ctrl+L > Link Materials. A dark shell makes lights, the bright door and the hero stand out.""",
             chk_structure_mat, keys="Material on back wall · select all four (back wall last) · Ctrl L > Link Materials",
             solve=solve_structure_mat, mode='OBJECT'),
        Step("Ceiling beams", """Make an I-beam: a cube 0.4 x 20 x 0.8 m (S X 0.2, S Y 10, S Z 0.4), apply scale,
select the two long side faces (±X), Inset (I) 0.12 with Depth -0.14: the sides sink in and leave the top
and bottom flanges. Place it at X -13, Z 9.6 and add an Array: Constant Offset X 3.714 m, Count 8.""",
             chk_beams, keys="Cube · scale · Inset sides (depth -0.14) · G X -13 Z 9.6 · Array (constant X 3.714, 8)",
             solve=solve_beams, mode='OBJECT'),
        Step("Detail at scale", """Look through the camera (Numpad 0). From eye level the panels read as walls of
a real building: the seams and vents catch light, and the repetition gives scale. Detail is most effective
where it shows the size of things: a 3 m panel tells you the wall is 10 m high."""),
    ],
    outro="One module, two arrays and a mirror clad the whole hangar. Next: the floor and the landing pad.",
)


# ===========================================================================
# Chapter 3 - Floor, landing pad & lights
# ===========================================================================

def chk_grating(s):
    f = s.obj("floor", 'MESH')
    p = H.principled(H.material(f)) if f else None
    if not p:
        return False
    ids = H.upstream_ids(p.inputs["Base Color"]) | H.upstream_ids(p.inputs["Normal"])
    return 'ShaderNodeTexBrick' in ids


def floor_material():
    m = bpy.data.materials.get("Floor Plates")
    if m and 'ShaderNodeTexBrick' in H.upstream_ids(H.principled(m).inputs["Base Color"]):
        return m
    m = H.new_material("Floor Plates", (0.2, 0.2, 0.22), 0.55, 0.8)
    t = m.node_tree
    p = H.principled(m)
    tc = H.node(t, 'ShaderNodeTexCoord', (-1100, 200))
    mp = H.node(t, 'ShaderNodeMapping', (-900, 200))
    mp.inputs["Scale"].default_value = (0.5, 0.5, 0.5)
    br = H.node(t, 'ShaderNodeTexBrick', (-650, 200))
    br.offset = 0.0
    br.inputs["Color1"].default_value = (0.2, 0.2, 0.22, 1)
    br.inputs["Color2"].default_value = (0.16, 0.16, 0.18, 1)
    br.inputs["Mortar"].default_value = (0.03, 0.03, 0.035, 1)
    br.inputs["Mortar Size"].default_value = 0.01
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    bump = H.node(t, 'ShaderNodeBump', (-300, -150))
    bump.inputs["Strength"].default_value = 0.4
    t.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    t.links.new(br.outputs["Color"], p.inputs["Base Color"])
    t.links.new(br.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def solve_grating(s):
    H.assign_material(s.obj("floor", 'MESH'), floor_material())


def pad_bm(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=5.0, radius2=5.0, depth=PAD_TOP)
    bmesh.ops.translate(bm, vec=(0, 0, PAD_TOP / 2), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.inset_individual(bm, faces=top, thickness=0.6, depth=0.0)
    bmesh.ops.inset_individual(bm, faces=top, thickness=0.08, depth=-0.02)


def _pad(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = mx - mn
        if 9.2 <= d.x <= 10.8 and 9.2 <= d.y <= 10.8 and 0.08 <= d.z <= 0.45 and abs((mn + mx).x / 2) < 1:
            return o
    return None


def chk_pad(s):
    o = _pad(s)
    if o:
        s.bind("pad", o)
    return o is not None


def solve_pad(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = add_mesh(s, "Landing Pad", pad_bm)
    o.data.materials.append(D.metal("Pad Metal", (0.12, 0.12, 0.13), 0.45, 0.8))
    _hs(o, 0.01)
    s.bind("pad", o)


def chk_hazard(s):
    o = s.obj("pad", 'MESH')
    if not o or len(o.material_slots) < 2:
        return False
    ring = [p for p in o.data.polygons if p.normal.z > 0.9 and math.hypot(p.center.x, p.center.y) > 4.5]
    if not ring:
        return False
    m = o.material_slots[ring[0].material_index].material
    r, g, b = H.base_color(m)
    return ring[0].material_index >= 1 and r > 0.4 and g > 0.25 and b < 0.15


def paint_pad(o):
    if len(o.material_slots) < 2:
        o.data.materials.append(D.metal("Hazard Yellow", (0.85, 0.55, 0.03), 0.5, 0.2))
    for p in o.data.polygons:
        if p.normal.z > 0.9 and math.hypot(p.center.x, p.center.y) > 4.45:
            p.material_index = 1


def solve_hazard(s):
    o = s.obj("pad", 'MESH')
    H.set_mode(s, o, 'OBJECT')
    paint_pad(o)


def _pad_lights(s):
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if a and a.use_object_offset and a.offset_object and a.count >= 8:
            step = abs(a.offset_object.rotation_euler.z)
            if abs(step * a.count - math.tau) < 0.2 and _has_emission(o, 2):
                return o
    return None


def chk_pad_lights(s):
    return _pad_lights(s) is not None


def make_pad_lights(s, coll, count=16):
    piv = bpy.data.objects.new("Pad Light Pivot", None)
    piv.empty_display_type = 'ARROWS'
    piv.location = (0, 0, PAD_TOP)
    piv.rotation_euler.z = math.tau / count
    coll.objects.link(piv)
    me = bpy.data.meshes.new("Pad Light")
    bm = bmesh.new()
    H.bm_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.12, 0.35, 0.05), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(4.72, 0, 0.025), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Pad Lights", me)
    o.location = (0, 0, PAD_TOP)
    coll.objects.link(o)
    a = o.modifiers.new("Radial", 'ARRAY')
    a.use_relative_offset = False
    a.use_object_offset = True
    a.offset_object = piv
    a.count = count
    me.materials.append(D.emissive("Pad Light Cyan", (0.2, 0.85, 1.0), 12))
    return o


def solve_pad_lights(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_pad_lights(s, ensure_coll(s, "Structure"))


L_PAD = Lesson(
    "hangar_3_pad", "Hangar 3 · Floor, Landing Pad & Lights", 4,
    """The floor is half of what the camera sees. You'll give it a steel-plate material, build a bevelled
landing pad with a yellow hazard ring, and circle it with 16 guide lights using a radial array: an Array
modifier that steps around an empty instead of along a line.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=20,
    goals=["Procedural floor plates (Brick Texture)", "Object-space texture mapping", "Insets on a cylinder",
           "Material zones", "Radial arrays with an Object Offset empty"],
    steps=[
        Step("Steel floor plates", """Give the floor a material "Floor Plates" (dark grey, Metallic 0.8,
Roughness 0.55). In the Shader Editor add Texture Coordinate (Object) → Mapping (Scale 0.5) → Brick Texture
(Offset 0, Brick Width 1, Row Height 1, thin dark Mortar). Brick Color → Base Color and Brick Fac → a Bump
node → Normal. The floor becomes 2 m steel plates with dark seams.""",
             chk_grating, solve=solve_grating,
             tip="Object coordinates keep the plates 2 m wide wherever the floor is, regardless of UVs."),
        Step("The landing pad", """Add a Cylinder: 64 vertices, Radius 5 m, Depth 0.2 m, then G Z 0.1. In Edit Mode
select the top face: Inset 0.6 (the outer ring), then Inset 0.08 with Depth -0.02 for a groove. Add Bevel
(0.01, Angle) and Weighted Normal and Shade Smooth.""",
             chk_pad, keys="Cylinder (64, r 5, d 0.2) · G Z 0.1 · I 0.6 · I 0.08 (depth -0.02) · Bevel + WN",
             solve=solve_pad, mode='OBJECT'),
        Step("Hazard ring", """Give the pad a dark metal material, add a second slot in hazard yellow, select the
outer ring's top faces (beyond 4.5 m from the centre) and Assign.""",
             chk_hazard, menu="Material + slot (yellow) · Edit Mode: select ring · Assign", solve=solve_hazard),
        Step("Radial guide lights", """Add an Empty (Arrows) at the pad's centre (Z 0.2) and rotate it R Z 22.5,
which is 360° / 16. Add a small cube light (0.12 x 0.35 x 0.05 m) on the ring at X 4.72, with its origin at the
pad's centre (cursor at the centre, Set Origin > Origin to 3D Cursor) and a glowing cyan material. Give it an
Array: untick Relative Offset, tick Object Offset = the empty, Count 16. The light steps around the pad.""",
             chk_pad_lights, keys="Empty · R Z 22.5 · light cube at X 4.72 · Origin to Cursor · Array: Object Offset",
             solve=solve_pad_lights, mode='OBJECT',
             hint="Each copy is transformed by the empty's rotation relative to the object's origin, so the origin "
                  "must be at the centre of the circle."),
    ],
    outro="Steel plates, a pad with a hazard ring and a circle of lights. Next: the star of the scene.",
)


# ===========================================================================
# Chapter 4 - The dropship (and a parked hover car)
# ===========================================================================

SHIP_SCALE = (2.1, 2.3, 1.8)
SHIP_LIFT = 0.95


def ship_body_bm(bm):
    D.car_block_bm(bm)
    D.car_shape(bm)
    D.car_half(bm)
    for v in bm.verts:
        v.co = Vector((v.co.x * SHIP_SCALE[0], v.co.y * SHIP_SCALE[1], v.co.z * SHIP_SCALE[2] + SHIP_LIFT))


def _ship_canopy(o):
    belt = 0.85 * SHIP_SCALE[2] + SHIP_LIFT
    return [p for p in o.data.polygons if p.center.z > belt and -4.6 < p.center.y < -0.6]


def paint_ship(o):
    o.data.materials.clear()
    o.data.materials.append(D.metal("Ship Hull", (0.62, 0.63, 0.6), 0.4, 0.5))
    o.data.materials.append(D.glass("Cockpit Glass"))
    o.data.materials.append(D.emissive("Ship Lights", (1.0, 0.95, 0.85), 25))
    for p in _ship_canopy(o):
        p.material_index = 1
    for p in o.data.polygons:
        if p.normal.y < -0.6 and p.center.z < 2.3:
            p.material_index = 2


def _ship(s):
    return s.obj("ship", 'MESH')


def chk_fuselage(s):
    for o in H.user_objects(s, 'MESH'):
        if not in_coll(o, "Ship"):
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        if 8 <= d.y <= 12.5 and d.x >= 1.5 and mn.z >= 0.8 and H.mod(o, 'MIRROR'):
            s.bind("ship", o)
            return True
    return False


def solve_fuselage(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Ship")
    me = bpy.data.meshes.new("Dropship")
    bm = bmesh.new()
    ship_body_bm(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Dropship", me)
    o.location = (0, 0, PAD_TOP)
    coll.objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    paint_ship(o)
    D.smooth_car(o)
    H.make_active(s, o)
    s.bind("ship", o)


def _ship_parts(s, pred):
    ship = _ship(s)
    if not ship:
        return []
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o == ship:
            continue
        m = H.mod(o, 'MIRROR')
        if m and m.use_axis[0] and (m.mirror_object == ship or o.parent == ship) and pred(o):
            out.append(o)
    return out


def _local_bounds(s, o):
    ship = _ship(s)
    inv = ship.matrix_world.inverted()
    mn, mx = H.bounds(o)
    a, b = inv @ mn, inv @ mx
    return Vector(map(min, a, b)), Vector(map(max, a, b))


def chk_wings(s):
    def is_wing(o):
        mn, mx = _local_bounds(s, o)
        return mx.x >= 5.0 and (mx.z - mn.z) < 1.0 and (mx.y - mn.y) > 1.5
    return bool(_ship_parts(s, is_wing))


def wing_bm(bm):
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((v.co.x + 0.5) * 4.8 + 1.4, v.co.y * 3.0 + 0.6, v.co.z * 0.28 + 2.0))
    for v in bm.verts:
        if v.co.x > 5:
            v.co.y = (v.co.y - 0.6) * 0.45 + 2.0
            v.co.z += 0.3
            v.co.z = 2.3 + (v.co.z - 2.3) * 0.5


def _part(s, name, fn, mats, coll=None):
    ship = _ship(s)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    fn(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    (coll or ship.users_collection[0]).objects.link(o)
    o.parent = ship
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.mirror_object = ship
    for mt in mats:
        me.materials.append(mt)
    return o


def solve_wings(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = _part(s, "Wing", wing_bm, [D.metal("Ship Hull", (0.62, 0.63, 0.6), 0.4, 0.5),
                                   D.metal("Ship Livery", (0.75, 0.22, 0.05), 0.4, 0.3)])
    for p in o.data.polygons:
        if p.center.x > 5.2:
            p.material_index = 1
    _hs(o, 0.02)


def engine_bm(bm):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.62, radius2=0.5, depth=3.2)
    bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
    back = [f for f in bm.faces if f.normal.y > 0.9]
    bmesh.ops.inset_individual(bm, faces=back, thickness=0.1, depth=-0.3)
    bmesh.ops.translate(bm, vec=(2.75, 2.6, 2.35), verts=bm.verts)


def chk_engines(s):
    def is_engine(o):
        mn, mx = _local_bounds(s, o)
        return (mx.y - mn.y) > 1.5 and mn.x > 1.0 and _has_emission(o, 3)
    return bool(_ship_parts(s, is_engine))


def solve_engines(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = _part(s, "Engine", engine_bm, [D.metal("Engine Metal", (0.2, 0.2, 0.22), 0.35, 0.9),
                                       D.emissive("Engine Glow", (0.35, 0.65, 1.0), 40)])
    for p in o.data.polygons:
        if p.normal.y > 0.9 and math.hypot(p.center.x - 2.75, p.center.z - 2.35) < 0.45:
            p.material_index = 1
    _hs(o, 0.015)


def gear_bm(bm):
    strut = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.12, radius2=0.1, depth=1.4)
    bmesh.ops.translate(bm, vec=(1.4, -3.0, 0.75), verts=strut["verts"])
    foot = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.38, radius2=0.32, depth=0.1)
    bmesh.ops.translate(bm, vec=(1.4, -3.0, 0.05), verts=foot["verts"])


def chk_gear(s):
    def is_gear(o):
        mn, mx = H.bounds(o)
        m = H.mod(o, 'MIRROR')
        return mn.z <= PAD_TOP + 0.15 and (mx.z - mn.z) > 0.8 and m.use_axis[1]
    return bool(_ship_parts(s, is_gear))


def solve_gear(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = _part(s, "Landing Gear", gear_bm, [D.metal("Gear Metal", (0.3, 0.3, 0.32), 0.3, 1.0)])
    o.modifiers["Mirror"].use_axis = (True, True, False)
    H.shade_smooth(o)


def _hover_car(s):
    for o in H.user_objects(s, 'MESH'):
        if o == _ship(s) or o.parent == _ship(s):
            continue
        mn, mx = H.bounds(o)
        length = max(mx.x - mn.x, mx.y - mn.y)
        if 3.8 <= length <= 5.2 and (mx.z - mn.z) < 1.5 and H.mod(o, 'SUBSURF') and H.mod(o, 'MIRROR'):
            return o
    return None


def chk_car(s):
    return _hover_car(s) is not None


def solve_car(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Ship", activate=False)
    car = D.build_hover_car(s, "Hover Car", loc=(-9.0, 3.2, 0), coll=coll)
    car.rotation_euler.z = math.radians(25)


L_SHIP = Lesson(
    "hangar_4_ship", "Hangar 4 · The Dropship", 5,
    """The hero of the scene is a 10-metre dropship. Its fuselage uses the blueprint-and-stations method from
L76, scaled up, and the detail comes from parts: swept wings with a coloured livery, two engines with
glowing nozzles, and landing gear. Every part is modelled once and mirrored around the ship. A hover car
parked to the side gives a second vehicle and a sense of scale.""",
    track=TRACK, project=PROJECT, chapter=4, minutes=40,
    goals=["Re-using a technique at a new scale", "Parts parented and mirrored around a body",
           "Swept, tapered wings", "Engines with insets and glow", "Landing gear", "Vehicles for scale"],
    steps=[
        Step("The fuselage", """Make a "Ship" collection (active). Build the body exactly like the hover car in L76
(block with stations and a belt line, shape it, mirror, Bevel + Subdivision, paint/glass/light zones),
but about 10 m long, 4 m wide and sitting 1 m up on its landing gear. Quickest: append your L76 car
(File > Append) and scale it S Y 2.3, S X 2.1, S Z 1.8, apply, and raise it. Place it on the pad, nose -Y.""",
             chk_fuselage, keys="File > Append · scale · Ctrl A · G Z", solve=solve_fuselage, mode='OBJECT',
             hint="The body must be in the Ship collection, 8-12 m long, its lowest point at least 0.8 m up, with "
                  "a Mirror modifier."),
        Step("Swept wings", """Model one wing as a flat box from the fuselage side (X 1.4) out to X 6.2, 3 m deep and
0.28 m thick. Select the tip vertices: move them back (G Y 1.4), shrink the chord (S Y 0.45) and lift them a
little (dihedral). Parent it to the ship (Ctrl+P) and add Mirror: X, Mirror Object = the ship. Paint the
tips with an orange livery material.""",
             chk_wings, keys="Cube · scale · tip verts: G Y, S Y, G Z · Ctrl P · Mirror around ship",
             solve=solve_wings, mode='OBJECT'),
        Step("Engines", """Add a Cylinder (24 sides) along Y beside the fuselage (rotate R X 90): radius 0.6, 3.2 m
long, at X 2.75, Y 2.6 (towards the back), Z 2.35. Inset the rear face 0.1 with Depth -0.3 for the nozzle,
and give that face a glowing blue material. Parent to the ship and mirror on X.""",
             chk_engines, keys="Cylinder · R X 90 · Inset rear (depth -0.3) · glow material · Mirror",
             solve=solve_engines, mode='OBJECT'),
        Step("Landing gear", """Model one leg: a strut cylinder (radius 0.12) from the pad up into the belly, with a
round foot pad at the bottom, at X 1.4, Y -3. Parent to the ship and Mirror on X and Y: four legs, front
and back.""",
             chk_gear, keys="Cylinder strut + foot · Ctrl P · Mirror X + Y", solve=solve_gear, mode='OBJECT'),
        Step("A parked hover car", """Append the hover car from L76 (or Show Me) and park it to the left of the
pad, angled towards the camera (about X -9, Y 3.2, R Z 25). Two vehicles of different sizes make the
dropship look as big as it is.""",
             chk_car, keys="File > Append · G · R Z 25", solve=solve_car, mode='OBJECT'),
    ],
    outro="A dropship with wings, engines and gear, and a car beside it. Next: machinery and cables.",
)


# ===========================================================================
# Chapter 5 - Greebles, cables & pipes
# ===========================================================================

def chk_kit(s):
    return sum(1 for o in H.user_objects(s, 'MESH') if in_coll(o, "Greebles")) >= 3


def solve_kit(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Greebles", activate=False)
    D.make_greebles(s, coll, at=(0, 30, 0))


def _back_group(s):
    b = s.obj("back", 'MESH')
    m = H.mod(b, 'NODES') if b else None
    return m.node_group if m else None


def chk_back_greebles(s):
    t = _back_group(s)
    if not t:
        return False
    iop = H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints'))
    go = H.first(H.nodes_of(t, 'NodeGroupOutput'))
    return bool(iop and iop.inputs["Rotation"].is_linked and iop in H.upstream_nodes(go.inputs[0])
                and 'GeometryNodeCollectionInfo' in H.upstream_ids(iop.inputs["Instance"]))


def solve_back_greebles(s):
    t = D.new_gn(s.obj("back", 'MESH'), "Wall Greebles")
    D.build_scatter(t, _find_coll(s, "Greebles"), density=6.0, dist_min=0.7, scale=(1.0, 2.2))
    lc = H.layer_collection(s.view_layer, "Greebles")
    if lc:
        lc.exclude = True


def _hoses(s):
    ship = _ship(s)
    if not ship:
        return []
    c = ship.matrix_world.translation
    out = []
    for o in H.user_objects(s, 'CURVE'):
        if o.data.bevel_depth < 0.02:
            continue
        pts = D._curve_pts(o)
        if len(pts) < 2:
            continue
        ends = (pts[0], pts[-1])
        near_wall = any(abs(p.x) > 13.5 for p in ends)
        near_ship = any(math.hypot(p.x - c.x, p.y - c.y) < 4.5 for p in ends)
        if near_wall and near_ship:
            out.append(o)
    return out


def chk_hoses(s):
    return len(_hoses(s)) >= 3


def solve_hoses(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Dressing", activate=False)
    for i in range(3):
        D.make_cable(s, (-14.7, 0.6 + i * 0.35, 1.1 + i * 0.08), (-1.9, 0.4 + i * 0.3, 2.3 - i * 0.05),
                     sag=1.0 + i * 0.25, radius=0.05 if i == 0 else 0.035, name=f"Fuel Hose {i + 1}", coll=coll)


def _wall_pipes(s):
    return [o for o in H.user_objects(s, 'CURVE')
            if o.data.bevel_depth >= 0.05 and len(D._curve_pts(o)) >= 2
            and all(abs(p.x) > 13.5 for p in D._curve_pts(o))
            and abs(D._curve_pts(o)[0].y - D._curve_pts(o)[-1].y) > 12]


def chk_pipes(s):
    return len(_wall_pipes(s)) >= 2


def solve_pipes(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Dressing", activate=False)
    for x in (-14.55, 14.55):
        D.make_pipe(s, (x, -9.6, 0.55), (x, 9.6, 0.55), radius=0.1, coll=coll)


L_MACHINERY = Lesson(
    "hangar_5_machinery", "Hangar 5 · Greebles, Cables & Pipes", 4,
    """A working hangar is full of machinery: equipment on the walls, fuel hoses snaking to the ship, pipes
along the floor. You'll bring in the greeble kit from L74 and scatter it over the back wall, run
refuelling hoses from the wall to the dropship, and lay pipes with clamp rings along both side walls.""",
    track=TRACK, project=PROJECT, chapter=5, minutes=25,
    goals=["Re-using a kit in a new scene", "Scattering on a wall with a cut-out", "Hoses that connect real things",
           "Pipes with repeating clamps", "Telling a story with detail"],
    steps=[
        Step("Bring in the greebles", """Append the three greebles from your L74 file into a collection called
"Greebles" (or Show Me). Keep them away from the hangar, e.g. at Y 30.""",
             chk_kit, keys="File > Append > Object (3 greebles) · M > new collection Greebles", solve=solve_kit,
             mode='OBJECT'),
        Step("Machinery on the back wall", """Select the Back Wall and add a Geometry Nodes scatter exactly like L74:
Poisson Distribute (Distance Min 0.7 m), Instance on Points with the Greebles collection, Distribute's
Rotation → Rotation, Scale 1-2.2 (bigger pieces suit a big wall), Join with the wall. The door cut-out
stays clear, because Distribute only uses the wall's remaining faces. Then exclude the Greebles collection.""",
             chk_back_greebles, menu="Geometry Nodes: Distribute (Poisson) · Instance on Points · Join",
             solve=solve_back_greebles),
        Step("Refuelling hoses", """Run three hoses (Bezier curves, Bevel 0.035-0.05 m) from the left wall
(about X -14.7, Z 1.1) to the side of the dropship (about X -1.9, Z 2.3). Give each a different sag so
they drape over the floor. Hoses show the ship is being serviced, a small story.""",
             chk_hoses, keys="Curve > Bezier · G ends · Subdivide · G Z · Bevel Depth", solve=solve_hoses,
             mode='OBJECT'),
        Step("Pipes along the walls", """Make two pipes (Curve > Path, Bevel 0.1 m) running the full length of each
side wall at X ±14.55, Z 0.55, with clamp rings using Array (Fit Curve) + Curve modifier (L77).""",
             chk_pipes, keys="Curve > Path · Bevel 0.1 · ring: Array (Fit Curve) + Curve", solve=solve_pipes,
             mode='OBJECT'),
    ],
    outro="Machinery, hoses and pipes: the hangar now looks like it does something. Next: the crew.",
)


# ===========================================================================
# Chapter 6 - Crew & cargo
# ===========================================================================

def crate_bm(bm, size=1.2):
    H.bm_cube(bm, size=size)
    bmesh.ops.translate(bm, vec=(0, 0, size / 2), verts=bm.verts)
    faces = list(bm.faces)
    bmesh.ops.inset_individual(bm, faces=faces, thickness=0.09, depth=-0.035)


def _crates(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = mx - mn
        if all(0.8 <= x <= 1.6 for x in d) and H.counts(o)[2] >= 18:
            out.append(o)
    return out


def chk_crates(s):
    return len(_crates(s)) >= 5


CRATE_SPOTS = [(9.5, -6.5, 0, 0.1), (10.8, -6.2, 0, -0.15), (10.1, -6.4, 1.2, 0.3), (-11.5, 5.5, 0, 0.2),
               (-11.6, 6.8, 0, -0.1), (11.0, 6.0, 0, 0.05)]


def solve_crates(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Dressing", activate=False)
    me = bpy.data.meshes.new("Cargo Crate")
    bm = bmesh.new()
    crate_bm(bm)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(D.metal("Crate Olive", (0.2, 0.24, 0.12), 0.6, 0.3))
    for i, (x, y, z, r) in enumerate(CRATE_SPOTS):
        o = bpy.data.objects.new(f"Crate {i + 1}", me)
        o.location, o.rotation_euler.z = (x, y, z), r
        coll.objects.link(o)
        D.add_hs_modifiers(o, 0.015)


def _crew(s):
    return [o for o in H.user_objects(s, 'MESH') if H.mod(o, 'SKIN') and 1.5 <= (H.bounds(o)[1] - H.bounds(o)[0]).z <= 1.95]


def _posed(o):
    with H.read_bm(o) as bm:
        far = [v for v in bm.verts if abs(v.co.x) > 0.6]
    return not far


def chk_posed(s):
    return any(_posed(o) for o in _crew(s))


def solve_posed(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Crew", activate=False)
    for o in list(_crew(s)):
        if not _posed(o):
            bpy.data.objects.remove(o, do_unlink=True)
    if not _crew(s):
        D.make_human(s, "Crew Chief", loc=(-6.0, -1.6, 0), coll=coll, pose="idle", rot_z=math.radians(-120),
                     material=_suit())


CREW_SPOTS = [(2.2, -6.3, 170, 70), (5.2, -5.6, 150, 80), (-2.4, 5.6, -40, 60), (7.0, 1.8, 100, 75)]


def chk_crew(s):
    return len(_crew(s)) >= 4


def solve_crew(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Crew", activate=False)
    have = len(_crew(s))
    for x, y, rz, arm in CREW_SPOTS[: max(0, 4 - have)]:
        D.make_human(s, "Crew", loc=(x, y, 0), coll=coll, pose="idle", rot_z=math.radians(rz), arm_angle=arm,
                     material=_suit())


L_CREW = Lesson(
    "hangar_6_crew", "Hangar 6 · Crew & Cargo", 3,
    """People and props bring a scene to life and give everything a size. You'll make cargo crates and stack
them in the corners, then pose the mannequin from L75 and place a small crew around the ship. Background
people don't need faces: a good silhouette and a believable pose are enough.""",
    track=TRACK, project=PROJECT, chapter=6, minutes=20,
    goals=["Props with inset panels", "Linked duplicates (Alt D) for repeats", "Posing a base mesh in Edit Mode",
           "Placing people to tell a story"],
    steps=[
        Step("Cargo crates", """Model a 1.2 m crate: a Cube, Inset every face individually (select all, I I 0.09, Depth
-0.035) for framed panels, Bevel + Weighted Normal, an olive material. Then place at least five around the
corners with Alt+D (linked duplicates share one mesh) and stack some, rotated a little so they look
handled.""",
             chk_crates, keys="Cube · A · I I 0.09 (depth -0.035) · Alt D · G · R Z", solve=solve_crates,
             mode='OBJECT'),
        Step("Pose a crew member", """Append the L75 mannequin into a "Crew" collection. In Edit Mode select the arm
vertices (elbow, wrist, hand) and rotate them down around the shoulder: set the Pivot to the 3D Cursor,
snap the cursor to the shoulder vertex (Shift+S > Cursor to Selected), then R Y about 75. The Mirror makes
both arms follow. Give it an orange flight-suit material.""",
             chk_posed, keys="Select arm verts · cursor to shoulder · Pivot: 3D Cursor · R Y 75", solve=solve_posed,
             mode='OBJECT'),
        Step("A crew around the ship", """Place at least four crew members around the dropship with Shift+D (copies
you can re-pose individually) and turn them towards the ship or each other: two at the nose, one by the
engines, one walking to the hover car. Vary the arm angles a little: no two people stand exactly alike.""",
             chk_crew, keys="Shift D · G · R Z · Edit Mode: tweak arms", solve=solve_crew, mode='OBJECT'),
    ],
    outro="Crates in the corners and a crew at work. Next: light, haze and atmosphere.",
)


# ===========================================================================
# Chapter 7 - Lighting & atmosphere
# ===========================================================================

def chk_cycles_dark(s):
    w = s.scene.world
    bg = H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground')) if w and w.node_tree else None
    if not bg or bg.inputs["Color"].is_linked:
        return False
    c = bg.inputs["Color"].default_value
    return s.scene.render.engine == 'CYCLES' and (0.2 * c[0] + 0.7 * c[1] + 0.1 * c[2]) * \
        bg.inputs["Strength"].default_value < 0.02


def solve_cycles_dark(s):
    set_engine(s, 'CYCLES')
    w = s.scene.world
    bg = H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground'))
    for l in list(bg.inputs["Color"].links):
        w.node_tree.links.remove(l)
    bg.inputs["Color"].default_value = (0.004, 0.005, 0.008, 1)
    wl = s.scene.objects.get("Work Light")
    if wl:
        bpy.data.objects.remove(wl, do_unlink=True)


def _outside(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        if mn.y > 10.4 and (mx.x - mn.x) >= 14 and (mx.z - mn.z) >= 7 and _has_emission(o, 0.5):
            return o
    return None


def _sun(s):
    for o in H.user_objects(s, 'LIGHT'):
        if o.data.type == 'SUN' and o.name != "Work Light":
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            if d.y < -0.4 and -0.8 < d.z < -0.1 and o.data.energy >= 3:
                return o
    return None


def chk_outside(s):
    return _outside(s) is not None and _sun(s) is not None


SUN_ROT = (math.radians(62), 0, math.radians(172))


def solve_outside(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Lighting", activate=False)
    if _outside(s) is None:
        o = add_mesh(s, "Planet Outside", H.bm_plane, loc=(0, 16, 6), rot=(math.radians(90), 0, 0),
                     size=1.0, select=False)
        o.scale = (40, 16, 1)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.data.materials.append(D.emissive("Desert Sky", (1.0, 0.68, 0.4), 1.2))
    if _sun(s) is None:
        sun = add_light(s, "Planet Sun", 'SUN', 4.0, loc=(0, 20, 12), rot=SUN_ROT)
        sun.data.color = (1.0, 0.8, 0.6)
        sun.data.angle = math.radians(0.6)
        for c in list(sun.users_collection):
            c.objects.unlink(sun)
        coll.objects.link(sun)


def _strips(s):
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if a and a.count >= 4 and _has_emission(o, 5):
            mn, mx = H.bounds(o)
            if mn.z > 8.0:
                return o
    return None


def chk_strips(s):
    return _strips(s) is not None


def solve_strips(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Lighting", activate=False)
    me = bpy.data.meshes.new("Ceiling Strip")
    bm = bmesh.new()
    H.bm_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.25, 18.0, 0.08), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Ceiling Strips", me)
    o.location = (-11.14, 0, 9.15)
    coll.objects.link(o)
    a = o.modifiers.new("Array", 'ARRAY')
    a.use_relative_offset, a.use_constant_offset = False, True
    a.constant_offset_displace = (3.714, 0, 0)
    a.count = 7
    me.materials.append(D.emissive("Strip Light", (0.85, 0.92, 1.0), 5))


def _spots(s):
    out = []
    for o in H.user_objects(s, 'LIGHT'):
        if o.data.type == 'SPOT' and o.matrix_world.translation.z > 5:
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            if d.z < -0.5:
                out.append(o)
    return out


def chk_spots(s):
    return len(_spots(s)) >= 2


def solve_spots(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Lighting", activate=False)
    for i, (x, y) in enumerate(((-4.5, -4.0), (4.5, -2.0), (0.0, 5.0))):
        loc = (x, y, 9.0)
        sp = add_light(s, f"Ship Spot {i + 1}", 'SPOT', 3000, loc=loc, rot=H.look_at(loc, (0, 0, 2)))
        sp.data.spot_size = math.radians(45)
        sp.data.spot_blend = 0.4
        sp.data.color = (1.0, 0.95, 0.88)
        for c in list(sp.users_collection):
            c.objects.unlink(sp)
        coll.objects.link(sp)


def _haze(s):
    for o in H.user_objects(s, 'MESH'):
        m = H.material(o)
        if not m or not m.node_tree:
            continue
        out = H.output_node(m.node_tree)
        if out and out.inputs["Volume"].is_linked and not out.inputs["Surface"].is_linked:
            mn, mx = H.bounds(o)
            d = mx - mn
            if d.x >= 25 and d.y >= 18 and d.z >= 8:
                return o, out.inputs["Volume"].links[0].from_node
    return None, None


def chk_haze(s):
    o, v = _haze(s)
    return bool(v and 0.002 <= v.inputs["Density"].default_value <= 0.04)


def solve_haze(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o, v = _haze(s)
    if o is None:
        coll = ensure_coll(s, "Lighting", activate=False)
        o = add_mesh(s, "Hangar Haze", H.bm_cube, loc=(0, 1, 5), select=False)
        o.scale = (14.9, 11.5, 4.95)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        H.make_active(s, o)
        op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
        o.display_type = 'BOUNDS'
        m = H.empty_material("Hangar Haze")
        t = m.node_tree
        v = t.nodes.new('ShaderNodeVolumePrincipled')
        t.links.new(v.outputs[0], H.output_node(t).inputs["Volume"])
        H.assign_material(o, m)
    v.inputs["Density"].default_value = 0.004
    v.inputs["Anisotropy"].default_value = 0.6


L_LIGHTS = Lesson(
    "hangar_7_lights", "Hangar 7 · Lighting & Atmosphere", 5,
    """Lighting turns a model into a place. Interior lighting is motivated: every light has a believable
source. You'll darken the world, let a bright alien sun pour in through the hangar door, add ceiling light
strips and spotlights on the ship, then fill the air with haze so the sunlight becomes visible shafts
(god rays).""",
    track=TRACK, project=PROJECT, chapter=7, minutes=25,
    goals=["Motivated lighting", "A bright exterior through an opening", "Emissive strips vs spot lights",
           "Volumetric haze and god rays", "Contrast: warm outside, cool inside"],
    steps=[
        Step("Cycles and darkness", """Switch to Cycles. Delete the Work Light and set the World colour to almost black
(about 0.004, 0.005, 0.008). Start from darkness and add light only where there is a reason for it.""",
             chk_cycles_dark, menu="Render: Cycles · delete Work Light · World Color near black",
             solve=solve_cycles_dark),
        Step("The planet outside", """Make a "Lighting" collection. Behind the door (Y 16) add a big Plane standing up
(R X 90, 40 x 16 m) with a warm glowing material (Emission 1.2, orange): the bright desert sky. Add a
Sun (Strength 4, warm colour) shining in through the door and down at about 30° (R X 62, R Z 172).""",
             chk_outside, keys="Plane · R X 90 · emissive · Sun · R X 62 · R Z 172", solve=solve_outside,
             mode='OBJECT'),
        Step("Ceiling light strips", """Add a thin box 0.25 x 18 m just under the first ceiling beam (X -11.14, Z 9.15)
with a cool white emissive material (Strength 5), and an Array matching the beams (Constant Offset X
3.714, Count 7). Long strip lights are typical in hangars and light the floor evenly.""",
             chk_strips, keys="Cube · scale · emissive · Array (constant X 3.714, 7)", solve=solve_strips,
             mode='OBJECT'),
        Step("Spotlights on the ship", """Add two or three Spot lights high up (Z 9), aimed at the dropship (Power about
3000 W, Size 45°, Blend 0.4). They pick the hero out of the room and give its edges highlights.""",
             chk_spots, keys="Shift A > Light > Spot · G Z 9 · aim at the ship", solve=solve_spots, mode='OBJECT'),
        Step("Haze and god rays", """Add a box filling the hangar (about 30 x 23 x 10 m) with a Principled Volume
material (Volume, not Surface), Density 0.004, Anisotropy 0.6, displayed as Bounds. In Rendered view the
sunlight from the door becomes visible shafts, and the spotlights show as cones.""",
             chk_haze, keys="Cube · scale · Principled Volume → Volume · Density 0.004", solve=solve_haze,
             mode='OBJECT', tip="Volumes are slow. Lower the samples while you adjust, then raise them for the final."),
    ],
    outro="Warm sunlight through the door, cool light inside, and air you can see. Last: the hero shot.",
)


# ===========================================================================
# Chapter 8 - The hero shot
# ===========================================================================

def chk_hero_cam(s):
    c, ship = s.scene.camera, _ship(s)
    if c is None or ship is None:
        return False
    loc = c.matrix_world.translation
    fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    to_ship = (ship.matrix_world.translation + Vector((0, 0, 2)) - loc).normalized()
    return 0.3 <= loc.z <= 1.2 and fwd.z > 0.02 and fwd.dot(to_ship) > 0.85 and 18 <= c.data.lens <= 35


def solve_hero_cam(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = HERO_LOC
    c.rotation_euler = H.look_at(HERO_LOC, HERO_TARGET)
    c.data.lens = 24
    s.scene.camera = c


def chk_dof(s):
    c, ship = s.scene.camera, _ship(s)
    if not c or not ship or not c.data.dof.use_dof or c.data.dof.aperture_fstop > 4.0:
        return False
    if c.data.dof.focus_object in (ship,) or (c.data.dof.focus_object and c.data.dof.focus_object.parent == ship):
        return True
    dist = (ship.matrix_world.translation - c.matrix_world.translation).length
    return abs(c.data.dof.focus_distance - dist) < 3


def solve_dof(s):
    c = s.scene.camera
    c.data.dof.use_dof = True
    c.data.dof.focus_object = _ship(s)
    c.data.dof.aperture_fstop = 2.8


def chk_render_set(s):
    cy, r = s.scene.cycles, s.scene.render
    return cy.use_denoising and cy.use_adaptive_sampling and cy.adaptive_threshold >= 0.015 and \
        r.resolution_x >= 1920 and 300 <= cy.samples <= 1024


def solve_render_set(s):
    cy, r = s.scene.cycles, s.scene.render
    cy.use_denoising, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.samples = True, True, 0.02, 384
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100


L_HERO = Lesson(
    "hangar_8_hero", "Hangar 8 · The Hero Shot", 4,
    """The final image: a low, wide camera, the dropship sharp against hazy sunlight, crew and machinery
framing it, and lens effects that make it look filmed. Low cameras make big things look heroic, and depth
of field tells the eye where to look.""",
    track=TRACK, project=PROJECT, chapter=8, minutes=20,
    goals=["Low camera angles for scale", "Depth of field on the hero", "Glow and lens distortion",
           "Final render settings"],
    steps=[
        Step("A heroic angle", """Drop the camera low (about 0.85 m, below eye level) at the front left, with a wide
24 mm lens, tilted to look up slightly at the dropship with the bright door behind it. Keep the crew and hover car in the foreground to
frame the ship and show scale.""",
             chk_hero_cam, keys="Numpad 0 · G Z down · R X to tilt up · Focal Length 24", solve=solve_hero_cam,
             hint="The camera must point at the ship (within about 30°), 0.3-1.2 m high, looking slightly up."),
        Step("Focus on the ship", """Camera properties > Depth of Field: on, Focus Object = the Dropship, F-Stop 2.8.
The crew in front and the back wall soften slightly, and the ship is pin-sharp.""",
             chk_dof, menu="Camera > Depth of Field · Focus Object: Dropship · F-Stop 2.8", solve=solve_dof),
        Step("Glow", """Compositing: New, then add a Glare node (Type: Fog Glow or Bloom). The door, engines and light
strips bloom like real bright lights in a lens.""",
             chk_glare_type, menu="Compositor > New · Shift A > Filter > Glare", solve=lambda s: (solve_new_comp(s),
                                                                                              solve_glare_type(s))),
        Step("Lens character", """Add a Lens Distortion node after the Glare with Dispersion about 0.02 for slight
colour fringing at the edges, like a real cinema lens. Subtle!""",
             chk_lens_fx, keys="Shift A > Transform > Lens Distortion", solve=solve_lens_fx),
        Step("Render settings", """Render Properties: Noise Threshold 0.02, Max Samples about 384 (volumes need more),
Denoise on. Output: 1920 x 1080.""",
             chk_render_set, menu="Render > Sampling · Output > 1920 x 1080", solve=solve_render_set),
        Step("Render it", """F12, then Image > Save As. That's a portfolio piece: a detailed environment with a hero
vehicle, people, machinery and cinematic light.""", interactive=True),
        Step("Push it further", """• Panel lines on the dropship (bevel edge loops, extrude inward) and decals (L43)
• Weathering on the hull: edge wear and grime (L42), dirt under the engines
• Animate: engines spooling up (emission), the crew walking (Graduate: A Walk Cycle, L67), a camera push-in
• Swap the planet outside for a starfield and a docking-bay force field"""),
    ],
    outro="The Sci-Fi Hangar is finished: blockout, modular detail, vehicles, kitbash, people, light and "
          "atmosphere in one scene. That's environment art.",
)


LESSONS = [L_BLOCKOUT, L_WALLS, L_PAD, L_SHIP, L_MACHINERY, L_CREW, L_LIGHTS, L_HERO]
