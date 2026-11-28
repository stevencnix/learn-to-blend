"""Track 1 - Foundations: the interface, navigation, objects and organisation."""

from ._common import *
from mathutils import Euler, Quaternion

TRACK = "Foundations"


# ---------------------------------------------------------------------------
# 1.1 Navigate the viewport
# ---------------------------------------------------------------------------

def _rv(s):
    return H.view3d(s)[2]


def _solve_orbit(s):
    rv = _rv(s)
    if rv:
        rv.view_rotation = Quaternion((0, 0, 1), math.radians(60)) @ rv.view_rotation


def _solve_zoom(s):
    rv = _rv(s)
    if rv:
        rv.view_distance *= 0.5


def _solve_pan(s):
    rv = _rv(s)
    if rv:
        rv.view_location = Vector(rv.view_location) + Vector((1.5, 0, 0.5))


def _set_view(s, euler):
    rv = _rv(s)
    if rv:
        rv.view_rotation = Euler(euler).to_quaternion()
        rv.view_perspective = 'ORTHO'


def _nudge_view(s):
    rv = _rv(s)
    cube = H.find_by_name(s, "cube")
    if rv and cube and (Vector(rv.view_location) - cube.location).length < 0.5:
        rv.view_location = Vector(rv.view_location) + Vector((3, 0, 1))


def _check_frame(s):
    rv = _rv(s)
    cube = H.find_by_name(s, "cube")
    return bool(rv and cube and (Vector(rv.view_location) - cube.matrix_world.translation).length < 0.25)


def _solve_frame(s):
    rv = _rv(s)
    cube = H.find_by_name(s, "cube")
    if rv and cube:
        rv.view_location = cube.matrix_world.translation
        rv.view_distance = 8


def _view_changed(key):
    def chk(s):
        v, b = H.view_snapshot(s), s.snap.get("view")
        return bool(v and b and v[key] != b[key])
    return chk


L_NAV = Lesson(
    "found_navigation", "Navigate the Viewport", 1,
    """Before modeling anything you need to move around the 3D world comfortably. In this lesson
you'll orbit, zoom and pan the viewport, jump to exact views, and change how the scene is drawn.

The instructions also appear in the bottom-left of the viewport, so you never need to look away.""",
    track=TRACK, minutes=6, setup=default_scene,
    goals=["Orbit, zoom and pan", "Front / top / side views from the numpad", "Perspective vs orthographic",
           "Frame selected objects", "Viewport shading modes"],
    steps=[
        Step("Orbit around", """Hold the MIDDLE mouse button (press the scroll wheel) and drag inside the
viewport. The view orbits around the scene.

No middle button? Drag the coloured axis gizmo in the top-right corner of the viewport instead.""",
             lambda s: H.view_rot_delta(s) > math.radians(30),
             keys="Middle Mouse drag", interactive=True, solve=_solve_orbit,
             hint="On a laptop: Edit > Preferences > Input > enable 'Emulate 3 Button Mouse', "
                  "then Alt + Left-drag orbits.",
             tip="Edit > Preferences > Navigation > 'Orbit Around Selection' makes orbiting feel more natural."),
        Step("Zoom in and out", "Roll the scroll wheel to zoom. Zoom in close to the cube, then back out a bit.",
             lambda s: s.snap.get("view") and abs(_rv(s).view_distance - s.snap["view"]["dist"]) > s.snap["view"]["dist"] * 0.3,
             keys="Scroll Wheel  (or Ctrl + Middle-drag)", interactive=True, solve=_solve_zoom,
             hint="You can also drag the magnifying-glass button under the axis gizmo."),
        Step("Pan the view", "Hold Shift and drag with the middle mouse button to slide the view sideways.",
             lambda s: s.snap.get("view") and (Vector(_rv(s).view_location) - Vector(s.snap["view"]["loc"])).length > 0.4,
             keys="Shift + Middle-drag", interactive=True, solve=_solve_pan,
             hint="Or drag the hand icon under the axis gizmo."),
        Step("Front view", """Press 1 on the NUMPAD for the Front view. You are now looking straight along
the Y axis, and Blender switches to an orthographic (flat, no perspective) view.

No numpad? Press the ` key (left of 1) for the view pie menu, or click the green -Y circle on the gizmo.""",
             lambda s: H.view_axis_is(s, 'FRONT'), keys="Numpad 1   ·   ` (backtick) pie",
             menu="View > Viewpoint > Front", interactive=True,
             solve=lambda s: _set_view(s, (math.radians(90), 0, 0))),
        Step("Top view", "Press Numpad 7 for the Top view - you're looking straight down the Z axis.",
             lambda s: H.view_axis_is(s, 'TOP'), keys="Numpad 7", menu="View > Viewpoint > Top",
             interactive=True, solve=lambda s: _set_view(s, (0, 0, 0)),
             tip="Ctrl + Numpad 1/3/7 gives the opposite views (back, left, bottom)."),
        Step("Right view", "Press Numpad 3 for the Right view.",
             lambda s: H.view_axis_is(s, 'RIGHT'), keys="Numpad 3", menu="View > Viewpoint > Right",
             interactive=True, solve=lambda s: _set_view(s, (math.radians(90), 0, math.radians(90)))),
        Step("Perspective / Orthographic", """Press Numpad 5 to toggle between perspective (things farther
away look smaller, like a camera) and orthographic (no distortion, great for precise modeling).""",
             _view_changed("persp"), keys="Numpad 5", menu="View > Perspective/Orthographic",
             interactive=True,
             solve=lambda s: setattr(_rv(s), "view_perspective",
                                     'PERSP' if _rv(s).view_perspective != 'PERSP' else 'ORTHO')),
        Step("Frame the selection", """Click the cube to select it (it gets an orange outline), then press
Numpad . (period) to zoom the view onto it. This is the fastest way to find what you are working on.""",
             _check_frame, keys="Left Click, then Numpad .", menu="View > Frame Selected",
             enter=_nudge_view, interactive=True, solve=_solve_frame,
             tip="Home frames everything in the scene."),
        Step("Viewport shading", """Press Z to open the shading pie and pick Wireframe, then try the
others. They are also the four sphere buttons in the top-right of the viewport header:
Wireframe, Solid, Material Preview and Rendered.""",
             _view_changed("shading"), keys="Z (pie)   ·   Shift + Z toggles wireframe",
             interactive=True,
             solve=lambda s: setattr(H.view3d(s)[1].shading, "type",
                                     'WIREFRAME' if H.shading_type(s) != 'WIREFRAME' else 'SOLID')),
        Step("Search anything with F3", """Can't remember where a command lives? Press F3 and type its
name - e.g. 'subdivide' - to find any operator. Menus also show each command's shortcut.

Ctrl + Space maximises the editor under the mouse; press it again to restore.""",
             keys="F3  ·  Ctrl Space"),
    ],
    outro="You can now move around any scene. These motions become muscle memory within a day or two - "
          "keep using the numpad views; they are what makes precise modeling easy.",
)


# ---------------------------------------------------------------------------
# 1.2 Select and transform
# ---------------------------------------------------------------------------

def _setup_transform(s):
    cube = default_scene(s)
    s.bind("cube", cube)
    cube.select_set(False)
    s.view_layer.objects.active = None


def _cube(s):
    return s.obj("cube", 'MESH')


def _snap_tf(s):
    c = _cube(s)
    if c:
        s.snap["loc"] = tuple(c.location)
        s.snap["rot"] = tuple(c.rotation_euler)
        s.snap["scale"] = tuple(c.scale)


def _moved(s, axes="xyz", others_fixed=False, dist=0.3):
    c = _cube(s)
    b = s.snap.get("loc")
    if not c or not b:
        return False
    d = Vector(c.location) - Vector(b)
    moved = sum(abs(d["xyz".index(a)]) for a in axes) > dist
    if others_fixed:
        for a in "xyz":
            if a not in axes and abs(d["xyz".index(a)]) > 1e-4:
                return False
    return moved


def _rot45(s):
    c = _cube(s)
    if not c:
        return False
    z = math.degrees(c.rotation_euler.z) % 90
    return abs(z - 45) < 1.0 and abs(c.rotation_euler.x) < 1e-3 and abs(c.rotation_euler.y) < 1e-3


def _scaled2(s):
    c = _cube(s)
    b = s.snap.get("scale")
    return bool(c and b and all(abs(c.scale[i] - 2 * b[i]) < 0.05 for i in range(3)))


def _tool_is(s, *names):
    win = s.window
    if win is None:
        return False
    t = win.workspace.tools.from_space_view3d_mode('OBJECT', create=False)
    return bool(t and t.idname in names)


def _set_tool(s, name):
    with s.override():
        bpy.ops.wm.tool_set_by_id(name=name)


L_TRANSFORM = Lesson(
    "found_transform", "Select, Move, Rotate, Scale", 1,
    """Everything in Blender is placed with three transforms: Location, Rotation and Scale. You'll learn
the single-key shortcuts that pros use (G, R, S), how to lock a move to one axis, how to type exact
numbers, and how to reset things.""",
    track=TRACK, minutes=8, setup=_setup_transform,
    goals=["Select with the mouse", "G / R / S", "Axis constraints and typed values",
           "The Sidebar Item tab", "Resetting transforms", "Transform tools and gizmos"],
    steps=[
        Step("Select the cube", "Left-click the cube. Selected objects are outlined in orange; "
             "the active (last selected) one is a lighter yellow-orange.",
             lambda s: _cube(s) and _cube(s).select_get(view_layer=s.view_layer) and H.active(s) == _cube(s),
             keys="Left Click   ·   A select all   ·   Alt A deselect",
             solve=lambda s: H.make_active(s, _cube(s))),
        Step("Grab (move) it", """With the mouse over the viewport press G and move the mouse - the cube
follows. Left-click (or Enter) to confirm, right-click (or Esc) to cancel. Move it at least a little.""",
             lambda s: _moved(s), keys="G, move mouse, Left Click", enter=_snap_tf,
             solve=lambda s: setattr(_cube(s), "location", Vector(_cube(s).location) + Vector((1.5, 0, 0)))),
        Step("Move along one axis", """Press G, then Z, and move the mouse: the cube can only slide up and
down. Now type 1 and press Enter to move exactly 1 unit (metre) up.

The same trick works with X and Y. Pressing Shift+Z instead locks Z and moves on X and Y.""",
             lambda s: _moved(s, "z", others_fixed=True, dist=0.2), keys="G  Z  1  Enter", enter=_snap_tf,
             solve=lambda s: setattr(_cube(s), "location", Vector(_cube(s).location) + Vector((0, 0, 1)))),
        Step("Rotate 45 degrees", "Press R, then Z, type 45 and press Enter to spin the cube 45° around "
             "the vertical axis.",
             _rot45, keys="R  Z  45  Enter", enter=_snap_tf,
             solve=lambda s: setattr(_cube(s), "rotation_euler", (0, 0, math.radians(45))),
             hint="Pressing R twice switches to free 'trackball' rotation. Hold Ctrl while moving the mouse to "
                  "snap in 5° steps."),
        Step("Scale it up", "Press S, type 2 and press Enter to double the cube's size.",
             _scaled2, keys="S  2  Enter", enter=_snap_tf,
             solve=lambda s: setattr(_cube(s), "scale", Vector(_cube(s).scale) * 2)),
        Step("Exact values in the Sidebar", """The Sidebar (N) has an 'Item' tab next to this 'Learn' tab.
Click it and set Location to X 0, Y 0, Z 1 by double-clicking each field and typing.

Tip: drag down over the three fields to edit them all at once. Come back to the Learn tab afterwards.""",
             lambda s: _cube(s) and (Vector(_cube(s).location) - Vector((0, 0, 1))).length < 1e-3,
             keys="N toggles the Sidebar", menu="Sidebar > Item > Transform",
             solve=lambda s: setattr(_cube(s), "location", (0, 0, 1))),
        Step("Reset rotation and scale", "Press Alt+R to clear rotation and Alt+S to clear scale. "
             "(Alt+G would clear location.)",
             lambda s: _cube(s) and all(abs(a) < 1e-4 for a in _cube(s).rotation_euler)
             and all(abs(a - 1) < 1e-4 for a in _cube(s).scale),
             keys="Alt R  ·  Alt S  ·  Alt G", menu="Object > Clear",
             solve=lambda s: (setattr(_cube(s), "rotation_euler", (0, 0, 0)), setattr(_cube(s), "scale", (1, 1, 1)))),
        Step("Use a transform tool", """Prefer handles? Press T to show the Toolbar on the left and click
the Move tool (four arrows) - a gizmo with arrows appears on the cube. Drag an arrow to move along that
axis.

Shortcut: Shift+Space opens the tool menu.""",
             lambda s: _tool_is(s, 'builtin.move', 'builtin.transform'),
             keys="T toolbar  ·  Shift Space", solve=lambda s: _set_tool(s, 'builtin.move')),
        Step("Back to the select tool", "Switch back to the Select Box tool (the arrow at the top of the "
             "toolbar), or press W to cycle selection tools.",
             lambda s: _tool_is(s, 'builtin.select_box', 'builtin.select', 'builtin.select_circle',
                                'builtin.select_lasso'),
             keys="W", solve=lambda s: _set_tool(s, 'builtin.select_box')),
        Step("Undo & redo", """Mistakes are free: Ctrl+Z undoes, Ctrl+Shift+Z redoes, and Edit > Undo
History jumps back several steps at once.

The shortcuts G/R/S + axis + number are the most important habit in Blender. Practice them on the cube
for a minute before moving on.""", keys="Ctrl Z  ·  Ctrl Shift Z"),
    ],
    outro="You can now place anything precisely. Next: adding objects and organising a scene.",
)


# ---------------------------------------------------------------------------
# 1.3 Add, duplicate, parent, organise - a tiny solar system
# ---------------------------------------------------------------------------

def _uvs(s):
    return lambda bm: H.bm_uvsphere(bm)


def _add_sphere(s):
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, location=s.scene.cursor.location)
    return H.active(s)


def _sun(s):
    return s.obj("sun", 'MESH')


def _planet(s):
    return s.obj("planet", 'MESH')


def _moon(s):
    return s.obj("moon", 'MESH')


def _chk_new_sphere(role, extra=None):
    def chk(s):
        o = new_mesh_in_step(s, pred=lambda o: H.counts(o)[0] > 40 and abs(H.size(o).x - H.size(o).z) < 0.05 * max(1, H.size(o).x))
        if o and (extra is None or extra(s, o)):
            s.bind(role, o)
            return True
        return False
    return chk


def _max_dim(o):
    return max(o.dimensions) if o else 0


def _parent(child, parent):
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_world = mw


def _make_coll(s):
    coll = bpy.data.collections.new("Solar System")
    s.scene.collection.children.link(coll)
    for o in (_sun(s), _planet(s), _moon(s)):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)


def _coll_ok(s):
    objs = [o for o in (_sun(s), _planet(s), _moon(s)) if o]
    if len(objs) < 3:
        return False
    cols = set(objs[0].users_collection)
    for o in objs[1:]:
        cols &= set(o.users_collection)
    return any(c != s.scene.collection and c.name != "LTB Reference" for c in cols)


def _hide_cycle(s):
    objs = [o for o in (_sun(s), _planet(s), _moon(s)) if o]
    vl = s.view_layer
    hidden = any(not o.visible_get(view_layer=vl) for o in objs)
    if hidden:
        s.snap["was_hidden"] = True
        return False
    return bool(s.snap.get("was_hidden"))


def _solve_hide(s):
    s.snap["was_hidden"] = True
    for o in (_sun(s), _planet(s), _moon(s)):
        o.hide_set(False)


def _ref_sun(R):
    o = R.mesh("sun", H.bm_uvsphere, radius=2)
    R.paint("sun", R.mat("sun", (1.0, 0.55, 0.05), 0.4))


def _ref_planet(R):
    o = R.mesh("planet", H.bm_uvsphere, loc=(5, 0, 0), radius=0.4)
    R.paint("planet", R.mat("planet", (0.1, 0.35, 0.9)))


def _ref_moon(R):
    o = R.mesh("moon", H.bm_uvsphere, loc=(5.8, 0, 0), radius=0.16)
    R.paint("moon", R.mat("moon", (0.7, 0.7, 0.7)))


L_ADD = Lesson(
    "found_objects", "Add, Duplicate & Organise", 1,
    """Build a tiny solar system - a sun, a planet and a moon - to learn how to add objects, tweak them
with the Adjust Last Operation panel, rename, duplicate, parent objects so they move together, and keep
a scene tidy with collections.""",
    track=TRACK, minutes=12,
    setup=lambda s: (ensure_world(s), set_engine(s), add_light(s), add_camera(s, loc=(14, -20, 10), rot=(1.2, 0, 0.6))),
    ref_offset=(0, 9, 0), ref_label_z=3.2,
    goals=["Shift+A add menu", "Adjust Last Operation", "Rename (F2)", "Duplicate (Shift+D)",
           "Parenting (Ctrl+P)", "Collections (M)", "Hide/unhide (H / Alt+H)"],
    steps=[
        Step("Add a sphere", """Move the mouse over the 3D viewport (the big grid area - shortcuts go to
whichever area is under the mouse, not the one you last clicked). Make sure the header's mode dropdown says
Object Mode, then press Shift+A and choose Mesh > UV Sphere.

New objects appear at the 3D cursor (the red-white ring, at the world origin now). You can also use the
viewport header's Add menu.""",
             _chk_new_sphere("sun"), keys="Shift A", menu="Add > Mesh > UV Sphere",
             solve=lambda s: s.bind("sun", _add_sphere(s)), ref=_ref_sun),
        Step("Make it big (Adjust Last Operation)", """Look at the bottom-left of the viewport: a small
'Add UV Sphere' panel appeared. Expand it and set Radius to 2. This panel lets you adjust the operation
you just did - but only until you do something else.

(Scaling with S 2 works too.)""",
             lambda s: _max_dim(_sun(s)) > 3.5, keys="F9 reopens the last-operation panel",
             solve=lambda s: setattr(_sun(s), "scale", (2, 2, 2))),
        Step("Rename it 'Sun'", "With the sphere selected, press F2, type Sun and press Enter. "
             "You can also double-click its name in the Outliner (top right).",
             lambda s: _sun(s) and "sun" in _sun(s).name.lower(), keys="F2",
             solve=lambda s: setattr(_sun(s), "name", "Sun")),
        Step("Add a planet", """Add another UV Sphere (Shift+A). It appears inside the sun. Press G X 5
Enter to move it 5 m along X, then S 0.4 Enter to make it small.""",
             _chk_new_sphere("planet", lambda s, o: o != _sun(s) and o.location.x > 3 and _max_dim(o) < 1.2),
             keys="Shift A  ·  G X 5  ·  S 0.4",
             solve=lambda s: (s.bind("planet", _add_sphere(s)), setattr(_planet(s), "location", (5, 0, 0)),
                              setattr(_planet(s), "scale", (0.4, 0.4, 0.4))),
             ref=_ref_planet),
        Step("Rename it 'Planet'", "F2 again - call it Planet.",
             lambda s: _planet(s) and "planet" in _planet(s).name.lower(), keys="F2",
             solve=lambda s: setattr(_planet(s), "name", "Planet")),
        Step("Duplicate it as a moon", """With the planet selected press Shift+D. The copy is immediately
being moved - press X and move it a little to the side of the planet, click to confirm, then S 0.4 to
shrink it.""",
             _chk_new_sphere("moon", lambda s, o: _planet(s) and o != _planet(s) and o != _sun(s)
                             and 0.3 < (o.location - _planet(s).location).length < 3
                             and _max_dim(o) < _max_dim(_planet(s)) * 0.9),
             keys="Shift D, X, move, click · S 0.4",
             solve=lambda s: _solve_moon(s), ref=_ref_moon,
             tip="Alt+D makes a 'linked duplicate' that shares the mesh: edit one and both change."),
        Step("Parent the moon to the planet", """Click the moon, then Shift+click the planet (so the
planet is active, i.e. selected last). Press Ctrl+P > Object. Now the moon follows the planet.""",
             lambda s: _moon(s) and _planet(s) and _moon(s).parent == _planet(s),
             keys="Click, Shift Click, Ctrl P > Object", menu="Object > Parent > Object",
             solve=lambda s: _parent(_moon(s), _planet(s)),
             hint="Child first, parent last. A dashed line from the child to the parent shows the link. "
                  "Alt+P clears a parent."),
        Step("Parent the planet to the sun", "Same again: click the planet, Shift+click the sun, Ctrl+P > Object.",
             lambda s: _planet(s) and _sun(s) and _planet(s).parent == _sun(s),
             keys="Click, Shift Click, Ctrl P",
             solve=lambda s: _parent(_planet(s), _sun(s))),
        Step("Spin the system", "Select only the Sun and rotate it: R Z, move the mouse. "
             "The planet orbits and the moon tags along - that is the power of parenting.",
             lambda s: _sun(s) and abs(_sun(s).rotation_euler.z) > math.radians(10), keys="R  Z",
             solve=lambda s: setattr(_sun(s), "rotation_euler", (0, 0, math.radians(40)))),
        Step("Put them in a collection", """Collections are folders for objects. Select all three
(click one, Shift+click the others), press M and choose '+ New Collection', name it 'Solar System'.
Watch the Outliner update.""",
             _coll_ok, keys="M > New Collection", menu="Object > Collection > Move to Collection",
             solve=_make_coll),
        Step("Hide and reveal", """Press H to hide the selected objects, then Alt+H to unhide everything.
In the Outliner, the eye icon does the same per object or per collection.""",
             _hide_cycle, keys="H  ·  Alt H  ·  Shift H (hide others)", solve=_solve_hide),
        Step("Delete and join (reference)", """Two more essentials to remember:

• X (or Delete) deletes the selected objects.
• Ctrl+J joins selected meshes into the active one; P in Edit Mode separates them again.

Compare your scene with the reference behind it (Learn panel > Reference model > View Ref).""",
             keys="X  ·  Ctrl J"),
    ],
    outro="You built your first scene graph. Parenting and collections keep big projects manageable.",
)


def _solve_moon(s):
    p = _planet(s)
    H.make_active(s, p)
    m = p.copy()
    m.data = p.data.copy()
    s.scene.collection.objects.link(m)
    m.location = p.location + Vector((0.8, 0, 0))
    m.scale = Vector(p.scale) * 0.4
    s.bind("moon", m)
    H.make_active(s, m)


# ---------------------------------------------------------------------------
# 1.4 The 3D cursor, origins, pivots and snapping - a snowman
# ---------------------------------------------------------------------------

def _cursor(s):
    return s.scene.cursor


def _sphere_at(s, z, r, role):
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, radius=1, location=(0, 0, z))
    o = H.active(s)
    o.scale = (r, r, r)
    s.bind(role, o)
    return o


def _join_ok(s):
    meshes = H.user_objects(s, 'MESH')
    return len(meshes) <= s.snap.get("n_mesh", 99) - 2 and any(
        H.counts(o)[0] >= s.snap.get("vsum", 1) for o in meshes)


def _join_enter(s):
    meshes = H.user_objects(s, 'MESH')
    s.snap["n_mesh"] = len(meshes)
    s.snap["vsum"] = sum(H.counts(o)[0] for o in (s.obj("body"), s.obj("middle"), s.obj("head")) if o)


def _solve_join(s):
    objs = [o for o in (s.obj("body"), s.obj("middle"), s.obj("head")) if o]
    H.set_mode(s, objs[0], 'OBJECT')
    for o in objs:
        o.select_set(True)
    s.view_layer.objects.active = objs[0]
    op(s, bpy.ops.object.join)
    s.bind("snowman", H.active(s))


L_CURSOR = Lesson(
    "found_cursor", "3D Cursor, Origins & Snapping", 2,
    """Stack a snowman to master the tools that control WHERE things happen: the 3D cursor (where new
objects appear), object origins (the orange dot each object rotates and scales around), the pivot point
setting and snapping.""",
    track=TRACK, minutes=12, setup=lambda s: default_scene(s, cube=False),
    goals=["Place and reset the 3D cursor", "Precise placement", "Snapping",
           "Object origins", "Pivot point", "Join objects"],
    steps=[
        Step("Place the 3D cursor", "Shift+Right-click anywhere on the grid. The 3D cursor jumps there. "
             "New objects will appear at this spot.",
             lambda s: Vector(_cursor(s).location).length > 0.2, keys="Shift Right Click",
             solve=lambda s: setattr(_cursor(s), "location", (2, 1, 0))),
        Step("Reset the cursor", "Press Shift+S to open the snap pie and choose 'Cursor to World Origin' "
             "(or press Shift+C, which also frames the whole scene).",
             lambda s: Vector(_cursor(s).location).length < 1e-4, keys="Shift S  ·  Shift C",
             menu="Object > Snap > Cursor to World Origin",
             solve=lambda s: setattr(_cursor(s), "location", (0, 0, 0))),
        Step("Add the body", """Add a UV Sphere (Shift+A > Mesh > UV Sphere), then lift it so it rests on
the ground: G Z 1 Enter.""",
             _chk_new_sphere("body", lambda s, o: abs(o.location.z - 1) < 0.05),
             keys="Shift A · G Z 1", solve=lambda s: _sphere_at(s, 1, 1, "body"),
             ref=lambda R: R.mesh("body", H.bm_uvsphere, loc=(0, 0, 1))),
        Step("Add the middle", """Duplicate the body (Shift+D), then press Z and type 1.4 to move it up,
Enter. Scale it down with S 0.7.""",
             _chk_new_sphere("middle", lambda s, o: o != s.obj("body") and 2.0 < o.location.z < 2.8 and _max_dim(o) < 1.6),
             keys="Shift D  Z 1.4  ·  S 0.7",
             solve=lambda s: _sphere_at(s, 2.4, 0.7, "middle"),
             ref=lambda R: R.mesh("middle", H.bm_uvsphere, loc=(0, 0, 2.4), radius=0.7)),
        Step("Turn on snapping", """Click the magnet icon in the viewport header (top middle) or press
Shift+Tab. Open the dropdown next to it and set 'Snap To' to Face. With snapping on, moved objects stick
to surfaces.""",
             lambda s: s.scene.tool_settings.use_snap, keys="Shift Tab",
             solve=lambda s: setattr(s.scene.tool_settings, "use_snap", True),
             tip="Hold Ctrl while moving to snap temporarily without the magnet."),
        Step("Add the head", """Add one more UV Sphere, scale it to 0.45 (S 0.45) and move it up to sit on
the middle (around Z 3.4). Snapping to Face will help it land on the surface - or just type G Z 3.4.""",
             _chk_new_sphere("head", lambda s, o: o not in (s.obj("body"), s.obj("middle")) and 3.0 < o.location.z < 4.0 and _max_dim(o) < 1.1),
             keys="Shift A · S 0.45 · G Z 3.4",
             solve=lambda s: _sphere_at(s, 3.4, 0.45, "head"),
             ref=lambda R: R.mesh("head", H.bm_uvsphere, loc=(0, 0, 3.4), radius=0.45)),
        Step("Snapping off again", "Toggle the magnet off (Shift+Tab) so normal moves are free again.",
             lambda s: not s.scene.tool_settings.use_snap, keys="Shift Tab",
             solve=lambda s: setattr(s.scene.tool_settings, "use_snap", False)),
        Step("Pivot point: 3D cursor", """The pivot point decides what rotation and scale happen around.
Press . (period, not numpad) to open the Pivot pie and choose 3D Cursor. Now select the head and rotate
it (R Y 30): it swings around the cursor at the ground, not around its own centre. Undo (Ctrl+Z) the
rotation afterwards if you like.""",
             lambda s: s.scene.tool_settings.transform_pivot_point == 'CURSOR', keys=". (period) pie",
             menu="Header > Transform Pivot Point",
             solve=lambda s: setattr(s.scene.tool_settings, "transform_pivot_point", 'CURSOR')),
        Step("Pivot back to Median", "Set the pivot back to Median Point - the default.",
             lambda s: s.scene.tool_settings.transform_pivot_point == 'MEDIAN_POINT', keys=". pie > Median Point",
             solve=lambda s: setattr(s.scene.tool_settings, "transform_pivot_point", 'MEDIAN_POINT')),
        Step("Join into one snowman", """Select all three spheres (click, Shift+click, Shift+click) and press
Ctrl+J to join them into a single object. The active (last clicked) object keeps its name and origin.""",
             _join_ok, keys="Ctrl J", menu="Object > Join", enter=_join_enter, solve=_solve_join),
        Step("Origin to geometry", """The snowman's origin (orange dot) is wherever the active sphere's was.
Use Object > Set Origin > Origin to Geometry to move it to the middle of the mesh.

Origins matter: they are the handle you move, rotate and scale an object with.""",
             menu="Object > Set Origin > Origin to Geometry   (right-click menu too)"),
    ],
    outro="You can now control exactly where things go. That's the foundation - next up: real modeling in Edit Mode.",
)


LESSONS = [L_NAV, L_TRANSFORM, L_ADD, L_CURSOR]
