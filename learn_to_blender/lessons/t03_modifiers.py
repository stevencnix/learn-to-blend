"""Track 3 - Modifiers: non-destructive modeling."""

from ._common import *
from .t02_modeling import (on_learner, on_ref, chk_subsurf, solve_subsurf,
                           solve_smooth)
from mathutils import Matrix

TRACK = "Modifiers"


def _apply_scale(ob):
    ob.data.transform(Matrix.Diagonal((*ob.scale, 1)))
    ob.scale = (1, 1, 1)


def chk_mod(role, type, **want):
    def chk(s):
        m = H.mod(s.obj(role), type)
        if not m:
            return False
        for k, v in want.items():
            if callable(v):
                if not v(getattr(m, k)):
                    return False
            elif getattr(m, k) != v:
                return False
        return True
    return chk


def solve_mod(role, type, **props):
    def solve(s):
        ob = s.obj(role)
        H.set_mode(s, ob, 'OBJECT')
        m = H.mod(ob, type) or ob.modifiers.new(type.title(), type)
        for k, v in props.items():
            setattr(m, k, v)
    return solve


def ref_mod(key, type, **props):
    def ref(R):
        m = H.mod(R.obj(key), type) or R.obj(key).modifiers.new(type.title(), type)
        for k, v in props.items():
            setattr(m, k, v)
    return ref


def mod_order(role, first, second):
    def chk(s):
        ob = s.obj(role)
        if not ob:
            return False
        names = [m.type for m in ob.modifiers]
        return first in names and second in names and names.index(first) < names.index(second)
    return chk


def move_mod_first(role, type):
    def solve(s):
        ob = s.obj(role)
        m = H.mod(ob, type)
        idx = list(ob.modifiers).index(m)
        ob.modifiers.move(idx, 0)
    return solve


# ---------------------------------------------------------------------------
# 3.1 The modifier stack - a cushion and a bowl
# ---------------------------------------------------------------------------

def _setup_cushion(s):
    cube = default_scene(s)
    cube.name = "Cushion"
    s.bind("cushion", cube)


def solve_flatten(s):
    ob = s.obj("cushion")
    H.set_mode(s, ob, 'OBJECT')
    ob.scale = (1.5, 1.5, 0.35)


def chk_flat_applied(s):
    ob = s.obj("cushion")
    return ob and all(abs(x - 1) < 1e-4 for x in ob.scale) and H.size(ob).z < H.size(ob).x * 0.5


def solve_flat_apply(s):
    ob = s.obj("cushion")
    if all(abs(x - 1) < 1e-4 for x in ob.scale):
        ob.scale = (1.5, 1.5, 0.35)
    _apply_scale(ob)


def chk_bowl(s):
    o = new_mesh_in_step(s, pred=lambda o: H.counts(o)[0] > 40)
    return bool(s.bind("bowl", o))


def solve_bowl(s):
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, location=(0, -3.5, 1))
    s.bind("bowl", H.active(s))


def b_cut_top(bm):
    top = [v for v in bm.verts if v.co.z > 0.001]
    bmesh.ops.delete(bm, geom=top, context='VERTS')


def chk_cut(s):
    ob = s.obj("bowl")
    if not ob:
        return False
    mn, mx = H.bounds(ob, world=False)
    return H.counts(ob)[0] > 20 and mx.z < 0.05 and mn.z < -0.8


def _ref_cushion(R):
    R.mesh("cushion", H.bm_cube, loc=(0, 0, 0.35), scale=(1.5, 1.5, 0.35))
    _apply_scale(R.obj("cushion"))
    R.paint("cushion", R.mat("fabric", (0.75, 0.3, 0.25), 0.8))


L_STACK = Lesson(
    "mod_stack", "The Modifier Stack", 2,
    """Modifiers change an object's shape on the fly without touching the original mesh - you can tweak
or remove them any time. You'll make a soft cushion (Bevel + Subdivision) and a bowl (Solidify), and see
why the ORDER of modifiers matters.""",
    track=TRACK, minutes=12, setup=_setup_cushion, ref_offset=(5, 0, 0), ref_label_z=2.0,
    goals=["Properties editor > Modifiers", "Bevel modifier", "Subdivision Surface", "Stack order",
           "Solidify", "Apply vs keep live"],
    steps=[
        Step("Flatten the cube", "Select the cube and scale it: S Z 0.35 Enter, then S 1.5 Enter... or set "
             "Scale 1.5, 1.5, 0.35 in the Item tab.",
             lambda s: s.obj("cushion") and (s.obj("cushion").scale.z < 0.6 or H.size(s.obj("cushion")).z < 1.2),
             keys="S Z 0.35  ·  S 1.5", solve=solve_flatten, ref=_ref_cushion),
        Step("Apply scale", "Ctrl+A > Scale. (Remember: modifiers like Bevel measure in the object's own "
             "space, so unapplied scale makes them lopsided.)",
             chk_flat_applied, keys="Ctrl A > Scale", solve=solve_flat_apply),
        Step("Add a Bevel modifier", """Open the Properties editor (right side), click the blue wrench tab,
then Add Modifier > Generate > Bevel. Set Amount to 0.3 and Segments to 3.""",
             chk_mod("cushion", 'BEVEL', width=lambda w: w >= 0.15, segments=lambda n: n >= 2),
             menu="Properties > Modifiers (wrench) > Add Modifier > Generate > Bevel",
             solve=solve_mod("cushion", 'BEVEL', width=0.3, segments=3),
             ref=ref_mod("cushion", 'BEVEL', width=0.3, segments=3)),
        Step("Add Subdivision Surface", """Add Modifier > Generate > Subdivision Surface (or Ctrl+2). It
appears BELOW the bevel in the stack: modifiers run top to bottom, so the bevelled box gets smoothed.
Right-click > Shade Smooth too.""",
             lambda s: chk_subsurf("cushion", 2)(s) and H.is_smooth(s.obj("cushion")),
             keys="Ctrl 2  ·  Shade Smooth",
             solve=lambda s: (solve_subsurf("cushion", 2)(s), solve_smooth("cushion")(s)),
             ref=lambda R: (ref_mod("cushion", 'SUBSURF', levels=2)(R), H.shade_smooth(R.obj("cushion")))),
        Step("Swap the order", """Drag the Subdivision modifier above the Bevel by the grip (::::) on its
right edge, or use its dropdown (v) > Move to First. Notice the corners change - subdivide-then-bevel looks
different. Order matters!

Leave Subdivision first for this lesson.""",
             mod_order("cushion", 'SUBSURF', 'BEVEL'), menu="Modifier header dropdown > Move to First",
             solve=move_mod_first("cushion", 'SUBSURF')),
        Step("Add a sphere for the bowl", "Shift+A > Mesh > UV Sphere, and move it aside: G Y -3.5.",
             chk_bowl, keys="Shift A · G Y -3.5", solve=solve_bowl,
             ref=lambda R: R.mesh("bowl", H.bm_uvsphere, loc=(0, -3.5, 1))),
        Step("Cut off the top half", """Tab into Edit Mode, go to the Front view (Numpad 1) and press Alt+Z for
X-ray so you can select through the mesh. Box-select (drag) the top half of the vertices - above the middle
line - and press X > Vertices.""",
             chk_cut, keys="Tab · Numpad 1 · Alt Z · drag · X > Vertices",
             solve=on_learner("bowl", b_cut_top), ref=on_ref("bowl", b_cut_top),
             hint="Without X-ray, a box select only catches the vertices you can see."),
        Step("Solidify gives it thickness", """Tab out. Add Modifier > Generate > Solidify. Set Thickness to
0.08. The paper-thin half-sphere now has walls.""",
             chk_mod("bowl", 'SOLIDIFY', thickness=lambda t: abs(t) >= 0.03), keys="Tab",
             menu="Add Modifier > Generate > Solidify",
             solve=solve_mod("bowl", 'SOLIDIFY', thickness=0.08),
             ref=ref_mod("bowl", 'SOLIDIFY', thickness=0.08)),
        Step("Smooth the bowl", "Add a Subdivision Surface modifier (Ctrl+2) below Solidify and Shade Smooth.",
             lambda s: mod_order("bowl", 'SOLIDIFY', 'SUBSURF')(s) and H.is_smooth(s.obj("bowl")),
             keys="Ctrl 2 · Shade Smooth",
             solve=lambda s: (solve_subsurf("bowl", 2)(s), solve_smooth("bowl")(s)),
             ref=lambda R: (ref_mod("bowl", 'SUBSURF', levels=2)(R), H.shade_smooth(R.obj("bowl")))),
        Step("Apply or keep live", """Every modifier has a dropdown with Apply (Ctrl+A over the modifier):
that bakes it into the real mesh. Usually keep modifiers live as long as possible - you can change your
mind. The camera icon toggles a modifier in renders, the screen icon in the viewport.""",
             menu="Modifier dropdown (v) > Apply"),
    ],
    outro="You now think in stacks. Bevel + Subdivision + Solidify cover a huge amount of everyday modeling.",
)


# ---------------------------------------------------------------------------
# 3.2 Mirror & Array - a table and a staircase
# ---------------------------------------------------------------------------

def _setup_table(s):
    ensure_world(s)
    set_engine(s)
    add_light(s)
    add_camera(s, loc=(10, -12, 8), rot=(1.1, 0, 0.7))
    top = add_mesh(s, "Tabletop", H.bm_cube, loc=(0, 0, 1.5))
    top.scale = (2, 1.2, 0.08)
    _apply_scale(top)
    s.bind("top", top)


def chk_leg(s):
    o = new_mesh_in_step(s, verts=8)
    if o:
        s.bind("leg", o)
    return bool(o)


def solve_leg(s):
    op(s, bpy.ops.mesh.primitive_cube_add, size=2, location=(0, 0, 0.75))
    s.bind("leg", H.active(s))


def chk_leg_shape(s):
    o = s.obj("leg")
    if not o:
        return False
    d = o.dimensions
    return d.z > 1.0 and d.x < 0.4 and d.y < 0.4


def solve_leg_shape(s):
    o = s.obj("leg")
    H.set_mode(s, o, 'OBJECT')
    o.location = (0, 0, 0.75)
    o.scale = (0.08, 0.08, 0.72)
    _apply_scale(o)


def chk_leg_corner(s):
    o = s.obj("leg")
    if not o:
        return False
    mn, mx = H.bounds(o, world=True)
    c = (mn + mx) / 2
    return abs(c.x) > 1.2 and abs(c.y) > 0.6 and o.location.length < 0.8


def l_corner(bm):
    for v in bm.verts:
        v.co.x += 1.8
        v.co.y += 1.0


def chk_mirror(s):
    m = H.mod(s.obj("leg"), 'MIRROR')
    return bool(m and m.use_axis[0] and m.use_axis[1])


def _ref_table(R):
    t = R.mesh("top", H.bm_cube, loc=(0, 0, 1.5), scale=(2, 1.2, 0.08))
    _apply_scale(t)
    R.paint("top", R.mat("wood", (0.45, 0.25, 0.12), 0.6))


def _ref_leg(R):
    leg = R.mesh("leg", H.bm_cube, loc=(0, 0, 0.75), scale=(0.08, 0.08, 0.72))
    _apply_scale(leg)
    R.paint("leg", R.mat("wood"))


def _ref_leg_corner(R):
    with R.bm("leg") as bm:
        l_corner(bm)


def chk_step(s):
    o = new_mesh_in_step(s, verts=8, pred=lambda o: o not in (s.obj("leg"), s.obj("top")))
    return bool(s.bind("stairs", o))


def solve_step(s):
    op(s, bpy.ops.mesh.primitive_cube_add, size=2, location=(0, 5, 0.15))
    o = H.active(s)
    o.scale = (0.3, 1, 0.15)
    _apply_scale(o)
    s.bind("stairs", o)


def chk_array(s):
    m = H.mod(s.obj("stairs"), 'ARRAY')
    return bool(m and m.count >= 6 and m.use_relative_offset and m.relative_offset_displace[2] > 0.5
                and m.relative_offset_displace[0] > 0.5)


def _ref_stairs(R):
    o = R.mesh("stairs", H.bm_cube, loc=(0, 5, 0.15), scale=(0.3, 1, 0.15))
    _apply_scale(o)
    R.paint("stairs", R.mat("stone", (0.6, 0.6, 0.62), 0.8))


def _ref_array(R):
    m = R.obj("stairs").modifiers.new("Array", 'ARRAY')
    m.count = 10
    m.relative_offset_displace = (1, 0, 1)


L_MIRROR = Lesson(
    "mod_mirror_array", "Mirror & Array: Table and Stairs", 2,
    """Model one table leg and let the Mirror modifier make the other three. Then build a whole staircase
from a single step with the Array modifier. Along the way you'll see why an object's ORIGIN is the centre
of mirroring.""",
    track=TRACK, minutes=12, setup=_setup_table, ref_offset=(7, 0, 0), ref_label_z=2.6,
    goals=["Model at the origin in Edit Mode", "Mirror on two axes", "Array with relative offset",
           "Modifier visibility toggles"],
    steps=[
        Step("Add a cube for a leg", "There's a tabletop already. Make sure the 3D cursor is at the world origin "
             "(Shift+C), then Shift+A > Mesh > Cube.",
             chk_leg, keys="Shift C · Shift A > Cube", solve=solve_leg, ref=_ref_table),
        Step("Shape the leg", "Make it a thin tall post: S Shift+Z 0.08 Enter (scale X and Y only), then "
             "S Z 0.72, and move it up so it touches the tabletop's underside (G Z ~0.75). Apply scale "
             "(Ctrl+A > Scale).",
             lambda s: chk_leg_shape(s) and all(abs(x - 1) < 1e-3 for x in s.obj("leg").scale),
             keys="S Shift Z 0.08 · S Z 0.72 · Ctrl A", solve=solve_leg_shape, ref=_ref_leg),
        Step("Move it to a corner - in Edit Mode", """Tab into Edit Mode, press A to select all, and move the
geometry to a corner under the tabletop: G X 1.8 Enter, G Y 1 Enter. Tab out.

Because you moved it in Edit Mode, the leg's ORIGIN stays at the centre of the table. Mirror uses that
origin as its mirror plane.""",
             lambda s: chk_leg_corner(s), keys="Tab · A · G X 1.8 · G Y 1 · Tab",
             solve=on_learner("leg", l_corner), ref=_ref_leg_corner,
             hint="If you moved it in Object Mode the orange origin dot moved too. Undo, or snap the origin back: "
                  "Shift+S > Cursor to World Origin, then Object > Set Origin > Origin to 3D Cursor."),
        Step("Mirror on X and Y", """In Object Mode add Modifier > Generate > Mirror. It mirrors on X - two legs.
In the modifier panel also click Y in 'Axis'. Four legs from one!""",
             chk_mirror, menu="Add Modifier > Generate > Mirror · Axis: X Y",
             solve=lambda s: (H.set_mode(s, s.obj("leg"), 'OBJECT'),
                              solve_mod("leg", 'MIRROR', use_axis=(True, True, False))(s)),
             ref=ref_mod("leg", 'MIRROR', use_axis=(True, True, False))),
        Step("Start a staircase", """Add a new cube (Shift+A > Cube), move it out of the way (G Y 5) and shape
one step: S X 0.3, S Z 0.15 (each followed by Enter). Apply scale.""",
             lambda s: chk_step(s) or (s.obj("stairs") and new_mesh_in_step(s, verts=8) is not None),
             keys="Shift A · G Y 5 · S X 0.3 · S Z 0.15 · Ctrl A", solve=solve_step, ref=_ref_stairs),
        Step("Array it into stairs", """Add Modifier > Generate > Array. Raise Count to 10. Under Relative
Offset set Factor X = 1 and Z = 1: each copy is shifted by one step's length forward and one step's height
up.""",
             chk_array, menu="Add Modifier > Generate > Array",
             solve=solve_mod("stairs", 'ARRAY', count=10, relative_offset_displace=(1, 0, 1)), ref=_ref_array,
             tip="'Relative' offset is measured in multiples of the object's size, 'Constant' in metres, "
                 "'Object' offset follows an Empty - rotate the Empty for a spiral staircase!"),
        Step("Toggle modifiers", """Each modifier header has icons: the monitor toggles it in the viewport,
the camera in renders, and the edit-mode triangle shows it while editing. Try hiding the Array for a
moment, then show it again.""",
             menu="Modifier header icons"),
    ],
    outro="Mirror and Array are huge time-savers: model a fraction, let modifiers repeat it.",
)


# ---------------------------------------------------------------------------
# 3.3 Booleans - a die
# ---------------------------------------------------------------------------

def _setup_die(s):
    cube = default_scene(s)
    cube.location = (0, 0, 1)
    cube.name = "Die"
    s.bind("die", cube)


def _die(s):
    return s.obj("die")


def chk_pip(s):
    o = new_mesh_in_step(s, pred=lambda o: o != _die(s) and H.counts(o)[0] > 40 and max(o.dimensions) < 1.0)
    if o and (o.matrix_world.translation - Vector((0, 0, 2))).length < 0.35:
        s.bind("pip", o)
        return True
    return False


def solve_pip(s):
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, radius=0.28, location=(0, 0, 2.0))
    s.bind("pip", H.active(s))


def chk_bool(s):
    m = H.mod(_die(s), 'BOOLEAN')
    return bool(m and m.operation == 'DIFFERENCE' and (m.object == s.obj("pip") or m.operand_type == 'COLLECTION'))


def solve_bool(s):
    H.set_mode(s, _die(s), 'OBJECT')
    m = H.mod(_die(s), 'BOOLEAN') or _die(s).modifiers.new("Boolean", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = s.obj("pip")


def chk_wire(s):
    p = s.obj("pip")
    return bool(p and p.display_type in {'WIRE', 'BOUNDS'})


def chk_more_pips(s):
    pips = [o for o in H.user_objects(s, 'MESH') if o != _die(s) and H.counts(o)[0] > 40 and max(o.dimensions) < 1.0]
    return len(pips) >= 3


def solve_more_pips(s):
    p = s.obj("pip")
    for loc in ((1.0, -0.4, 1.4), (1.0, 0.4, 0.6)):
        n = p.copy()
        s.scene.collection.objects.link(n)
        n.location = loc
    H.make_active(s, p)


def _cutters(s):
    return [o for o in H.user_objects(s, 'MESH') if o != _die(s) and max(o.dimensions) < 1.0]


def chk_cutter_coll(s):
    m = H.mod(_die(s), 'BOOLEAN')
    if not m or m.operand_type != 'COLLECTION' or m.collection is None:
        return False
    return len(m.collection.all_objects) >= 3


def solve_cutter_coll(s):
    coll = bpy.data.collections.get("Cutters") or bpy.data.collections.new("Cutters")
    if coll.name not in s.scene.collection.children:
        s.scene.collection.children.link(coll)
    for o in _cutters(s):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.display_type = 'WIRE'
    m = H.mod(_die(s), 'BOOLEAN')
    m.operand_type = 'COLLECTION'
    m.collection = coll


def _ref_die(R):
    R.mesh("die", H.bm_cube, loc=(0, 0, 1))
    R.paint("die", R.mat("die", (0.92, 0.9, 0.86), 0.3))


def _ref_pip(R):
    R.mesh("pip", H.bm_uvsphere, loc=(0, 0, 2.0), radius=0.28)
    R.hide("pip")


def _ref_bool(R):
    m = R.obj("die").modifiers.new("Boolean", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = R.obj("pip")


def _ref_more(R):
    coll = bpy.data.collections.get("REF Cutters") or bpy.data.collections.new("REF Cutters")
    if coll.name not in R.coll.children:
        R.coll.children.link(coll)
    for i, loc in enumerate(((1.0, -0.4, 1.4), (1.0, 0.4, 0.6))):
        o = R.mesh(f"pip{i}", H.bm_uvsphere, loc=loc, radius=0.28)
        R.hide(f"pip{i}")
    for k in ("pip", "pip0", "pip1"):
        o = R.obj(k)
        coll.objects.link(o)
    m = H.mod(R.obj("die"), 'BOOLEAN')
    m.operand_type = 'COLLECTION'
    m.collection = coll


def chk_bevel_after(s):
    ob = _die(s)
    m = H.mod(ob, 'BEVEL')
    return bool(m and mod_order("die", 'BOOLEAN', 'BEVEL')(s) and m.segments >= 3)


L_BOOL = Lesson(
    "mod_boolean", "Booleans: Carve a Die", 3,
    """Boolean modifiers cut one shape out of another (Difference), merge them (Union) or keep the overlap
(Intersect). You'll carve the pips of a die with spheres, manage several cutters with a collection, and
round everything off with a Bevel modifier.""",
    track=TRACK, minutes=14, setup=_setup_die, ref_offset=(4, 0, 0), ref_label_z=2.8,
    goals=["Boolean Difference", "Cutter objects and display types", "Collection operands",
           "Bevel after boolean", "Shade Auto Smooth"],
    steps=[
        Step("Make a pip cutter", """Add a UV Sphere and in Adjust Last Operation set Radius 0.28. Move it to
the centre of the top face so it half sinks in: G Z 2 Enter (the die's top is at Z = 2).""",
             chk_pip, keys="Shift A > UV Sphere · G Z 2", solve=solve_pip, ref=_ref_die),
        Step("Boolean Difference", """Select the die. Add Modifier > Generate > Boolean. Operation:
Difference, then use the eyedropper in the Object field to click the sphere (or pick it from the list).""",
             chk_bool, menu="Add Modifier > Generate > Boolean", solve=solve_bool,
             ref=lambda R: (_ref_pip(R), _ref_bool(R))),
        Step("Show the cutter as wire", """Select the sphere. In Object Properties (orange square tab) >
Viewport Display, set 'Display As' to Wire. Now you see the dimple it carves. (Hiding the cutter with H
works too, but wire lets you keep moving it.)""",
             chk_wire, menu="Object Properties > Viewport Display > Display As: Wire",
             solve=lambda s: setattr(s.obj("pip"), "display_type", 'WIRE')),
        Step("Duplicate cutters for another face", """Shift+D the sphere and move it to the right face
(X = 1). Make two pips there, diagonally, e.g. at Y -0.4 / Z 1.4 and Y 0.4 / Z 0.6. Only the first sphere
is cutting so far!""",
             chk_more_pips, keys="Shift D · G X / G Y / G Z", solve=solve_more_pips, ref=_ref_more),
        Step("Cut with a whole collection", """Select all three spheres, press M > New Collection 'Cutters'.
Then in the die's Boolean modifier switch Operand Type from Object to Collection and pick 'Cutters'. Any
object you add to that collection now cuts the die.""",
             chk_cutter_coll, keys="M > New Collection",
             menu="Boolean modifier > Operand Type: Collection", solve=solve_cutter_coll),
        Step("Bevel after the boolean", """On the die add a Bevel modifier BELOW the Boolean. Set Amount 0.1 and
Segments 4. The outer edges AND the pip rims are rounded because the bevel runs after the cut.""",
             chk_bevel_after, menu="Add Modifier > Generate > Bevel",
             solve=solve_mod("die", 'BEVEL', width=0.1, segments=4),
             ref=ref_mod("die", 'BEVEL', width=0.1, segments=4)),
        Step("Shade Auto Smooth", """Right-click the die > Shade Auto Smooth. Rounded edges look smooth while
flat faces stay crisp. (This adds a 'Smooth by Angle' modifier - keep it last.)""",
             lambda s: H.has_smooth_by_angle(_die(s)) or H.is_smooth(_die(s)),
             menu="Object > Shade Auto Smooth", solve=lambda s: _auto_smooth(s, _die(s)),
             ref=lambda R: H.shade_smooth(R.obj("die"))),
        Step("Finish the die", """On your own: add the remaining pips (3, 4, 5, 6 on the other faces) by
duplicating spheres into the Cutters collection. Opposite faces of a die always add up to seven.

Booleans are powerful but can make messy topology - fine for hard objects with bevels, risky for things
you want to subdivide or animate.""", keys="Shift D"),
    ],
    outro="Boolean + Bevel + Auto Smooth is the backbone of quick hard-surface modeling.",
)


def _auto_smooth(s, ob):
    H.set_mode(s, ob, 'OBJECT')
    try:
        op(s, bpy.ops.object.shade_auto_smooth)
    except Exception:
        H.shade_smooth(ob)


# ---------------------------------------------------------------------------
# 3.4 Donut project
# ---------------------------------------------------------------------------

def _donut(s):
    return s.obj("donut")


def _icing(s):
    return s.obj("icing")


def chk_torus(s):
    o = new_mesh_in_step(s, pred=lambda o: H.counts(o)[0] > 200 and H.size(o).z < H.size(o).x * 0.6)
    return bool(s.bind("donut", o))


def solve_torus(s):
    for o in list(H.user_objects(s, 'MESH')):
        if o.name.startswith("Cube"):
            bpy.data.objects.remove(o)
    op(s, bpy.ops.mesh.primitive_torus_add, major_radius=1.0, minor_radius=0.45, location=(0, 0, 0.45))
    s.bind("donut", H.active(s))


def _snap_height(s):
    o = _donut(s)
    if o:
        s.snap["height"] = o.dimensions.z


def chk_squashed(s):
    """Flatter than when the step started, still plump, and the scale applied (Scale reads 1, 1, 1)."""
    o = _donut(s)
    if not o or "height" not in s.snap:
        return False
    applied = all(abs(v - 1.0) < 1e-3 for v in o.scale)
    return applied and 0.45 <= o.dimensions.z <= s.snap["height"] * 0.92


def solve_squash(s):
    o = _donut(s)
    with H.edit_bm(s, o) as bm:
        for v in bm.verts:
            v.co.z *= 0.8


def d_lumps(bm):
    import random
    rnd = random.Random(7)
    for v in bm.verts:
        n = math.sin(v.co.x * 3.1 + 1) * math.cos(v.co.y * 2.7) * 0.03
        v.co += v.normal * (n + rnd.uniform(-0.01, 0.01))


def chk_lumpy(s):
    o = _donut(s)
    return o and H.geo_hash(o) != s.snap.get("hash") and s.scene.tool_settings.use_proportional_edit


def _snap_hash(role):
    def enter(s):
        o = s.obj(role)
        if o:
            s.snap["hash"] = H.geo_hash(o)
    return enter


def d_select_top(bm):
    H.deselect_all(bm)
    for f in bm.faces:
        f.select = f.calc_center_median().z > -0.02
    bm.select_flush(True)


def chk_top_half(s):
    o = _donut(s)
    if not o or o.mode != 'EDIT':
        return False
    bm = bmesh.from_edit_mesh(o.data)
    sel = [f for f in bm.faces if f.select]
    if len(sel) < len(bm.faces) * 0.3:
        return False
    return sum(f.calc_center_median().z > -0.1 for f in sel) > 0.9 * len(sel)


def chk_icing(s):
    o = new_mesh_in_step(s, pred=lambda o: o != _donut(s) and H.counts(o)[0] > 50)
    return bool(s.bind("icing", o))


def solve_icing(s):
    d = _donut(s)
    with H.edit_bm(s, d) as bm:
        if not any(f.select for f in bm.faces):
            d_select_top(bm)
    with s.override():
        bpy.ops.mesh.duplicate()
        bpy.ops.mesh.separate(type='SELECTED')
    H.set_mode(s, d, 'OBJECT')
    new = [o for o in H.new_objects(s, 'MESH') if o != d]
    s.bind("icing", new[0] if new else None)


def chk_icing_solid(s):
    ob = _icing(s)
    m = H.mod(ob, 'SOLIDIFY')
    if not m or abs(m.thickness) < 0.005:
        return False
    names = [x.type for x in ob.modifiers]
    return 'SUBSURF' not in names or names.index('SOLIDIFY') < names.index('SUBSURF')


def solve_icing_solid(s):
    ob = _icing(s)
    H.set_mode(s, ob, 'OBJECT')
    m = H.mod(ob, 'SOLIDIFY') or ob.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = 0.03
    m.offset = 1.0
    idx = list(ob.modifiers).index(m)
    ob.modifiers.move(idx, 0)


def chk_materials(s):
    d, i = _donut(s), _icing(s)
    md, mi = H.material(d), H.material(i)
    return bool(md and mi and md != mi)


def solve_materials(s):
    d, i = _donut(s), _icing(s)
    H.assign_material(d, H.new_material("Dough", (0.55, 0.3, 0.12), 0.6))
    H.assign_material(i, H.new_material("Icing", (0.95, 0.4, 0.6), 0.3))


def _ref_donut(R):
    R.mesh("donut", H.bm_torus, loc=(0, 0, 0.45), major=1.0, minor=0.45)
    R.paint("donut", R.mat("dough", (0.55, 0.3, 0.12), 0.6))


def _ref_donut_sub(R):
    H.add_mod(R.obj("donut"), 'SUBSURF', levels=2)
    H.shade_smooth(R.obj("donut"))


def _ref_icing(R):
    ob = R.mesh("icing", H.bm_torus, loc=(0, 0, 0.47), major=1.0, minor=0.455)
    with R.bm("icing") as bm:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -0.02], context='FACES')
    H.shade_smooth(ob)
    H.add_mod(ob, 'SUBSURF', levels=2)
    R.paint("icing", R.mat("icing", (0.95, 0.4, 0.6), 0.3))


def _ref_icing_solid(R):
    ob = R.obj("icing")
    m = ob.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = 0.03
    m.offset = 1.0
    ob.modifiers.move(len(ob.modifiers) - 1, 0)


L_DONUT = Lesson(
    "mod_donut", "Project: The Interactive Donut", 2,
    """The famous beginner project - but you never leave Blender. Model a donut from a torus, make it
lumpy with proportional editing, separate the icing as its own object, give it thickness with Solidify and
add simple materials.""",
    track=TRACK, minutes=20, setup=default_scene, ref_offset=(3.5, 0, 0), ref_label_z=1.6,
    goals=["Torus settings", "Subdivision + Shade Smooth", "Proportional editing for organic shapes",
           "Duplicate & Separate (P)", "Solidify order", "Basic materials"],
    steps=[
        Step("Swap the cube for a torus", """Delete the cube (X). Shift+A > Mesh > Torus. In Adjust Last
Operation set Minor Radius to 0.45 for a fat donut. Lift it: G Z 0.45.""",
             chk_torus, keys="X · Shift A > Torus · G Z 0.45", solve=solve_torus, ref=_ref_donut),
        Step("Squash it a little", "Real donuts are a little flatter than a perfect ring. Scale it on Z only "
             "(S Z 0.8), then apply the scale with Ctrl+A > Scale, so the Item tab shows Scale 1, 1, 1. Unapplied "
             "scale makes modifiers and bevels behave strangely, so get in the habit now.",
             chk_squashed, keys="S Z 0.8 · Ctrl A > Scale", enter=_snap_height, solve=solve_squash),
        Step("Subdivide and smooth", "Ctrl+2 for a Subdivision Surface modifier, then right-click > Shade Smooth.",
             lambda s: chk_subsurf("donut", 1)(s) and H.is_smooth(_donut(s)), keys="Ctrl 2 · Shade Smooth",
             solve=lambda s: (solve_subsurf("donut", 2)(s), solve_smooth("donut")(s)), ref=_ref_donut_sub),
        Step("Make it lumpy", """Real donuts aren't perfect. Tab into Edit Mode, turn on Proportional
Editing (O), click a vertex and nudge it with G (scroll to shrink the influence). Do this in a few spots.""",
             chk_lumpy, keys="Tab · O · click · G · scroll", enter=_snap_hash("donut"),
             solve=lambda s: (setattr(s.scene.tool_settings, "use_proportional_edit", True),
                              on_learner("donut", d_lumps)(s)),
             tip="Subtle is better. Turn proportional editing off again afterwards (O)."),
        Step("Select the top half", """Still in Edit Mode: press O to turn proportional editing off. Go to Front
view (Numpad 1), enable X-ray (Alt+Z) and box-select the top half of the donut.""",
             chk_top_half, keys="O · Numpad 1 · Alt Z · drag",
             solve=lambda s: (setattr(s.scene.tool_settings, "use_proportional_edit", False),
                              on_learner("donut", d_select_top)(s))),
        Step("Separate the icing", """Shift+D to duplicate the faces, then RIGHT-CLICK to cancel the move (the
copy stays in place). Press P > Selection to split the copy into its own object. Tab out - you now have a
second object in the Outliner.""",
             chk_icing, keys="Shift D · Right Click · P > Selection · Tab", solve=solve_icing, ref=_ref_icing),
        Step("Thicken the icing", """Select only the icing. Add a Solidify modifier (thickness ~0.03) and drag
it ABOVE the Subdivision modifier the icing inherited, so the thickness is smoothed too.""",
             chk_icing_solid, menu="Add Modifier > Generate > Solidify · Move to First",
             solve=solve_icing_solid, ref=_ref_icing_solid,
             hint="If the icing sinks into the dough, set the Solidify Offset to 1 (grow outward)."),
        Step("Colour it in", """Select the donut, open the Material tab (red sphere), click New and pick a
brown Base Color. Then select the icing, New, and choose pink. Press Z > Material Preview to see them.""",
             chk_materials, menu="Properties > Material > New > Base Color", solve=solve_materials),
        Step("What next?", """Sprinkles come later in the Geometry Nodes lesson, and lighting/rendering in the
Lighting track - you can return to this donut then.

Save your work: Ctrl+S.""", keys="Ctrl S"),
    ],
    outro="Your donut is done - without a single video pause.",
)


LESSONS = [L_STACK, L_MIRROR, L_BOOL, L_DONUT]
