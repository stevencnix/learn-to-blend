"""Track 2 - Modeling Fundamentals: Edit Mode and the core mesh tools."""

from ._common import *

TRACK = "Modeling Fundamentals"


def on_learner(role, fn, mode='EDIT'):
    def solve(s):
        ob = s.obj(role, 'MESH')
        if mode == 'EDIT':
            with H.edit_bm(s, ob) as bm:
                fn(bm)
        else:
            fn(s, ob)
    return solve


def on_ref(key, fn):
    def ref(R):
        with R.bm(key) as bm:
            fn(bm)
    return ref


def in_edit(role):
    return lambda s: s.obj(role, 'MESH') is not None and s.obj(role, 'MESH').mode == 'EDIT'


def in_object(role):
    return lambda s: s.obj(role) is not None and s.obj(role).mode == 'OBJECT'


def sel_mode_is(m):
    def solve(s):
        s.scene.tool_settings.mesh_select_mode = (m == 'VERT', m == 'EDGE', m == 'FACE')
    return (lambda s: H.select_mode(s) == m), solve


def _tab(role, m):
    return lambda s: H.set_mode(s, s.obj(role), m)


# ---------------------------------------------------------------------------
# 2.1 Edit Mode essentials - a little house
# ---------------------------------------------------------------------------

def h_extrude_top(bm):
    top = H.top_face(bm)
    _, new = H.extrude_faces(bm, [top], (0, 0, 1))
    H.select_faces(bm, [f for f in bm.faces if f.calc_center_median().z > 1.99])


def h_ridge(bm):
    for v in bm.verts:
        if v.co.z > 1.99:
            v.co.y = 0.0


def h_merge(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.001)


def _front_wall(bm):
    c = [f for f in bm.faces if f.normal.y < -0.9 and f.calc_center_median().z < 1.0]
    return max(c, key=lambda f: f.calc_area()) if c else None


def h_inset_front(bm):
    f = _front_wall(bm)
    bmesh.ops.inset_region(bm, faces=[f], thickness=0.35, depth=0.0, use_even_offset=True)
    H.select_faces(bm, [f])


def h_push_window(bm):
    f = min((f for f in bm.faces if f.normal.y < -0.9), key=lambda f: f.calc_area())
    H.extrude_faces(bm, [f], (0, 0.2, 0))


def _roof_faces(bm):
    return [f for f in bm.faces if f.normal.z > 0.3 and abs(f.normal.y) > 0.3]


def h_chimney(bm):
    f = min(_roof_faces(bm), key=lambda f: f.calc_center_median().y)   # front roof, same side as the window
    bmesh.ops.inset_region(bm, faces=[f], thickness=0.3, depth=0.0, use_even_offset=True)
    H.scale_verts(bm, f.verts, (0.35, 1, 1))   # narrow it on X so the chimney is square
    H.extrude_faces(bm, [f], (0, 0, 0.7))


def _house_bm(s):
    return s.obj("house", 'MESH')


def chk_top_selected(s):
    ob = _house_bm(s)
    if not ob or ob.mode != 'EDIT':
        return False
    bm = bmesh.from_edit_mesh(ob.data)
    sel = [f for f in bm.faces if f.select]
    return len(sel) == 1 and sel[0].normal.z > 0.9


def solve_select_top(s):
    ob = _house_bm(s)
    s.scene.tool_settings.mesh_select_mode = (False, False, True)
    with H.edit_bm(s, ob) as bm:
        H.select_faces(bm, [H.top_face(bm)])


def chk_extruded(s):
    ob = _house_bm(s)
    return ob and H.counts(ob)[0] >= 12 and H.bounds(ob, world=False)[1].z > 1.5


def chk_ridge(s):
    ob = _house_bm(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        mz = max(v.co.z for v in bm.verts)
        top = [v for v in bm.verts if v.co.z > mz - 0.01]
        return mz > 1.5 and all(abs(v.co.y) < 0.03 for v in top)


def chk_merged(s):
    ob = _house_bm(s)
    return ob and H.counts(ob)[0] == 10


def chk_inset(s):
    ob = _house_bm(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        front = [f for f in bm.faces if f.normal.y < -0.9]
        return len(front) >= 5 and min(f.calc_area() for f in front) < 2.0


def chk_window_pushed(s):
    ob = _house_bm(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        return any(f.normal.y < -0.9 and f.calc_center_median().y > -0.95 for f in bm.faces)


def chk_chimney(s):
    ob = _house_bm(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        return len(bm.verts) >= 18 and max(v.co.z for v in bm.verts) > 2.1


def _ref_house(R):
    R.mesh("house", H.bm_cube)
    R.paint("house", R.mat("walls", (0.85, 0.75, 0.6)))


def _setup_house(s):
    cube = default_scene(s)
    cube.name = "House"
    s.bind("house", cube)


chk_face_mode, solve_face_mode = sel_mode_is('FACE')

L_HOUSE = Lesson(
    "model_house", "Edit Mode: Build a Little House", 1,
    """Object Mode moves whole objects; Edit Mode changes their shape - the vertices, edges and faces.
Starting from the default cube you'll build a little house with a pitched roof, a window and a chimney,
using the three most used modeling tools: Extrude, Inset and Merge.""",
    track=TRACK, minutes=15, setup=_setup_house, ref_offset=(5, 0, 0), ref_label_z=3.6,
    goals=["Tab into Edit Mode", "Vertex / Edge / Face select", "Extrude (E)", "Scale on one axis",
           "Merge by Distance", "Inset (I)"],
    steps=[
        Step("Enter Edit Mode", "Select the cube and press Tab. You now see its vertices, edges and faces. "
             "Tab again goes back to Object Mode.",
             in_edit("house"), keys="Tab", menu="Header > Mode dropdown > Edit Mode",
             solve=_tab("house", 'EDIT'), ref=_ref_house),
        Step("Face select mode", "Press 3 (top row, not numpad) for Face select mode. "
             "1 is vertex mode and 2 is edge mode - also the three icons next to the mode dropdown.",
             chk_face_mode, keys="1 vertex · 2 edge · 3 face", solve=solve_face_mode),
        Step("Select the top face", "Click the top face of the cube. Only it should be selected (orange). "
             "If you get more, click empty space first or press Alt+A to deselect all.",
             chk_top_selected, keys="Left Click  ·  Alt A deselect", solve=solve_select_top),
        Step("Extrude the walls up", """Press E to extrude. A new copy of the face is pulled out along its
normal. Type 1 and press Enter to make the walls 1 m taller.""",
             chk_extruded, keys="E  1  Enter", menu="Mesh > Extrude > Extrude Faces",
             solve=on_learner("house", h_extrude_top), ref=on_ref("house", h_extrude_top),
             hint="If you right-clicked while extruding, the new face still exists but sits on top of the old "
                  "one. Undo with Ctrl+Z and try again.",
             tip="An extrude cancelled with right-click leaves duplicate geometry behind - a classic beginner trap."),
        Step("Pinch it into a roof", """With the new top face still selected press S, then Y, then 0 and
Enter. Scaling to zero on Y squashes the face into a line - the ridge of a roof.""",
             chk_ridge, keys="S  Y  0  Enter", solve=on_learner("house", h_ridge),
             ref=on_ref("house", h_ridge)),
        Step("Merge the doubled vertices", """The ridge now has pairs of vertices on top of each other.
Press A to select everything, then M > By Distance. The status bar reports 'Removed 2 vertices'.""",
             chk_merged, keys="A, then M > By Distance", menu="Mesh > Clean Up > Merge by Distance",
             solve=on_learner("house", h_merge), ref=on_ref("house", h_merge),
             tip="Overlay > Statistics shows vertex counts in the viewport - handy for spotting doubles."),
        Step("Inset a window", """Orbit to see the front (Numpad 1). Click the front wall face, press I and
move the mouse inward, then click. Inset makes a smaller face inside the selected one, ringed by new faces.""",
             chk_inset, keys="Numpad 1 · Click face · I", menu="Mesh > Face > Inset Faces",
             solve=on_learner("house", h_inset_front), ref=on_ref("house", h_inset_front),
             hint="Press I twice to toggle individual insets when several faces are selected."),
        Step("Push the window in", "With the inner face selected, press E and move the mouse to push it "
             "into the wall a little (or type -0.2). That gives the window depth.",
             chk_window_pushed, keys="E  -0.2  Enter", solve=on_learner("house", h_push_window),
             ref=on_ref("house", h_push_window)),
        Step("Add a chimney", """Select the front roof face (above the window). Inset it (I 0.3 Enter), then narrow the
inner face on X so it's roughly square (S X 0.35 Enter). Finally extrude it straight up: E, then Z to lock
to the vertical axis, 0.7, Enter.""",
             chk_chimney, keys="I 0.3  ·  S X 0.35  ·  E Z 0.7", solve=on_learner("house", h_chimney),
             ref=on_ref("house", h_chimney)),
        Step("Back to Object Mode", "Press Tab to leave Edit Mode and admire your house.",
             in_object("house"), keys="Tab", solve=_tab("house", 'OBJECT')),
    ],
    outro="Extrude, Inset and Merge build an astonishing amount of geometry. Next you'll add loop cuts and "
          "smooth shading by modeling a mug.",
)


# ---------------------------------------------------------------------------
# 2.2 A coffee mug: cylinder, inset, extrude, loop cuts, smoothing, handle
# ---------------------------------------------------------------------------

def _mug(s):
    return s.obj("mug", 'MESH')


def chk_no_cube(s):
    return not any(o.name.startswith("Cube") for o in H.user_objects(s, 'MESH'))


def solve_delete_cube(s):
    for o in list(H.user_objects(s, 'MESH')):
        if o.name.startswith("Cube"):
            bpy.data.objects.remove(o)


def chk_cylinder(s):
    o = new_mesh_in_step(s, pred=lambda o: (H.counts(o)[2] == H.counts(o)[0] // 2 + 2) and H.counts(o)[0] >= 16)
    return bool(s.bind("mug", o))


def solve_cylinder(s):
    op(s, bpy.ops.mesh.primitive_cylinder_add, vertices=32, location=(0, 0, 1))
    s.bind("mug", H.active(s))


def m_select_top(bm):
    H.select_faces(bm, [H.top_face(bm)])


def m_inset(bm):
    t = H.top_face(bm)
    bmesh.ops.inset_region(bm, faces=[t], thickness=0.1, depth=0.0, use_even_offset=True)
    H.select_faces(bm, [t])


def m_hollow(bm):
    t = H.top_face(bm)
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    H.extrude_faces(bm, [t], (0, 0, -(zmax - zmin) * 0.85))


def m_loops(bm):
    # two horizontal cuts: near the top rim and near the bottom
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    outer_r = max(Vector((v.co.x, v.co.y)).length for v in bm.verts)
    vert_edges = [e for e in bm.edges
                  if abs((e.verts[1].co - e.verts[0].co).normalized().z) > 0.99
                  and Vector((e.verts[0].co.x, e.verts[0].co.y)).length > outer_r * 0.98]
    bmesh.ops.subdivide_edges(bm, edges=vert_edges, cuts=2, use_grid_fill=True)
    h = zmax - zmin
    for v in bm.verts:
        if Vector((v.co.x, v.co.y)).length > outer_r * 0.98 and zmin + 0.01 < v.co.z < zmax - 0.01:
            v.co.z = zmax - 0.08 * h if v.co.z > (zmin + zmax) / 2 else zmin + 0.08 * h


def chk_top_sel(role):
    def chk(s):
        ob = s.obj(role, 'MESH')
        if not ob or ob.mode != 'EDIT':
            return False
        bm = bmesh.from_edit_mesh(ob.data)
        sel = [f for f in bm.faces if f.select]
        return len(sel) == 1 and sel[0].normal.z > 0.9
    return chk


def chk_mug_inset(s):
    ob = _mug(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        ups = [f for f in bm.faces if f.normal.z > 0.9]
        return len(ups) >= 1 + 16 and s.snap["faces"] < len(bm.faces)


def chk_hollow(s):
    ob = _mug(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        zmax = max(v.co.z for v in bm.verts)
        zmin = min(v.co.z for v in bm.verts)
        inner = [f for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().z < zmin + (zmax - zmin) * 0.5]
        return bool(inner)


def chk_loops(s):
    ob = _mug(s)
    return ob and H.counts(ob)[0] >= s.snap.get("verts", 0) + 32


def chk_subsurf(role, level=1):
    def chk(s):
        m = H.mod(s.obj(role, 'MESH'), 'SUBSURF')
        return bool(m and m.levels >= level)
    return chk


def solve_subsurf(role, level=2):
    def solve(s):
        ob = s.obj(role, 'MESH')
        m = H.mod(ob, 'SUBSURF') or ob.modifiers.new("Subdivision", 'SUBSURF')
        m.levels = level
        m.render_levels = max(level, 2)
    return solve


def chk_smooth(role):
    return lambda s: s.obj(role, 'MESH') is not None and H.is_smooth(s.obj(role, 'MESH'))


def solve_smooth(role):
    def solve(s):
        ob = s.obj(role, 'MESH')
        H.set_mode(s, ob, 'OBJECT')
        H.shade_smooth(ob)
    return solve


def chk_handle(s):
    def p(o):
        if o == _mug(s) or H.counts(o)[0] < 100:
            return False
        mn, mx = H.bounds(o, world=True)
        d = mx - mn
        return d.z > min(d.x, d.y) * 1.5 and Vector((o.location.x, o.location.y)).length > 0.6
    o = new_mesh_in_step(s, pred=p)
    return bool(s.bind("handle", o))


def solve_handle(s):
    H.set_mode(s, _mug(s), 'OBJECT')
    op(s, bpy.ops.mesh.primitive_torus_add, major_radius=0.5, minor_radius=0.1,
       location=(1.0, 0, 1.0))
    h = H.active(s)
    h.rotation_euler = (math.radians(90), 0, 0)
    s.bind("handle", h)


def chk_joined(s):
    m = _mug(s)
    names = {o.name for o in H.user_objects(s)}
    return bool(m and s.roles.get("handle") not in names and H.counts(m)[0] >= s.snap.get("verts", 0) + 100)


def solve_join(s):
    m, h = _mug(s), s.obj("handle")
    H.set_mode(s, m, 'OBJECT')
    h.select_set(True)
    m.select_set(True)
    s.view_layer.objects.active = m
    op(s, bpy.ops.object.join)


def _snap_counts(s):
    ob = _mug(s)
    if ob:
        v, e, f = H.counts(ob)
        s.snap.update(verts=v, faces=f)


def _ref_mug(R):
    R.mesh("mug", H.bm_cylinder, loc=(0, 0, 1), segments=32)
    R.paint("mug", R.mat("mug", (0.15, 0.4, 0.75), 0.25))


def _ref_handle(R):
    R.mesh("handle", H.bm_torus, loc=(1.0, 0, 1.0), rot=(math.radians(90), 0, 0), major=0.5, minor=0.1, seg=32, ring=10)
    R.paint("handle", R.mat("mug"))
    H.shade_smooth(R.obj("handle"))
    H.add_mod(R.obj("handle"), 'SUBSURF', levels=1)


def _ref_mug_sub(R):
    H.add_mod(R.obj("mug"), 'SUBSURF', levels=2)


L_MUG = Lesson(
    "model_mug", "Model a Coffee Mug", 2,
    """A mug is the perfect second model: one cylinder, an inset and an extrude make it hollow, a
Subdivision Surface modifier makes it smooth, and loop cuts keep the rim crisp. A torus becomes the handle.""",
    track=TRACK, minutes=15, setup=default_scene, ref_offset=(4, 0, 0),
    goals=["Delete objects", "Cylinder primitive", "Hollow a shape with Inset + Extrude",
           "Subdivision Surface", "Loop Cut (Ctrl R)", "Shade Smooth", "Join (Ctrl J)"],
    steps=[
        Step("Delete the cube", "Click the default cube and press X > Delete (or the Delete key).",
             chk_no_cube, keys="X  ·  Delete", solve=solve_delete_cube),
        Step("Add a cylinder", """Shift+A > Mesh > Cylinder. Lift it to sit on the grid: G Z 1 Enter.

Tip: in the Adjust Last Operation panel (bottom-left) you could change the vertex count; 32 is fine.""",
             chk_cylinder, keys="Shift A  ·  G Z 1", menu="Add > Mesh > Cylinder",
             solve=solve_cylinder, ref=_ref_mug),
        Step("Select the top face", "Tab into Edit Mode, press 3 for face mode and click the top face.",
             chk_top_sel("mug"), keys="Tab  ·  3  ·  Click",
             solve=on_learner("mug", m_select_top)),
        Step("Inset the rim", "Press I and move the mouse slightly inward (or type 0.1) to make the "
             "thickness of the mug wall. Click to confirm.",
             chk_mug_inset, keys="I  0.1  Enter", enter=_snap_counts,
             solve=on_learner("mug", m_inset), ref=on_ref("mug", m_inset)),
        Step("Hollow it out", """Press E and move the mouse DOWN to push the inner face into the mug, leaving
a bottom of a few centimetres (or type -1.7). Orbit around to look inside.""",
             chk_hollow, keys="E  -1.7  Enter", solve=on_learner("mug", m_hollow),
             ref=on_ref("mug", m_hollow),
             tip="Alt+Z toggles X-ray so you can see through the walls."),
        Step("Make it smooth", """Tab back to Object Mode and press Ctrl+2. That adds a Subdivision Surface
modifier with 2 levels (look in the wrench tab of the Properties editor). The mug becomes soft - too soft.
Loop cuts will fix that.""",
             chk_subsurf("mug"), keys="Tab · Ctrl 2", menu="Properties > Modifiers > Add Modifier > Generate > Subdivision Surface",
             solve=solve_subsurf("mug"), ref=_ref_mug_sub),
        Step("Shade Smooth", "Right-click the mug in Object Mode and choose Shade Smooth so the facets "
             "disappear.", chk_smooth("mug"), menu="Object > Shade Smooth (right-click menu)",
             solve=solve_smooth("mug"),
             ref=lambda R: H.shade_smooth(R.obj("mug"))),
        Step("Loop cuts hold the shape", """Tab into Edit Mode. Press Ctrl+R and hover over a VERTICAL edge
on the outside wall - a yellow ring preview appears horizontally around the mug. Scroll the wheel to get 2
cuts, click, then slide the cuts toward the top and bottom and click again.

The closer an edge loop is to a corner, the sharper that corner stays under subdivision.""",
             chk_loops, keys="Ctrl R · scroll for more cuts · click · slide · click",
             menu="Edge > Loop Cut and Slide", enter=_snap_counts,
             solve=on_learner("mug", m_loops), ref=on_ref("mug", m_loops),
             hint="Right-click during the slide keeps the cut exactly in the middle."),
        Step("Add a handle", """Tab to Object Mode. Shift+A > Mesh > Torus. In the Adjust Last Operation
panel set Major Radius 0.5, Minor Radius 0.1. Then rotate it R X 90 and move it G X 1 so half of it pokes
out of the mug's side.""",
             chk_handle, keys="Shift A > Torus · R X 90 · G X 1", solve=solve_handle, ref=_ref_handle),
        Step("Smooth the handle", "Give the handle Ctrl+1 and Shade Smooth too.",
             lambda s: chk_subsurf("handle")(s) and chk_smooth("handle")(s), keys="Ctrl 1 · right-click > Shade Smooth",
             solve=lambda s: (solve_subsurf("handle", 1)(s), solve_smooth("handle")(s))),
        Step("Join them", "Click the handle, Shift+click the mug (mug active), and press Ctrl+J to join "
             "them into one object.", chk_joined, keys="Ctrl J", enter=_snap_counts, solve=solve_join),
    ],
    outro="Inset + extrude to hollow, subdivision for smoothness, loop cuts for control: that's the core of "
          "subdivision modeling. Many products are modeled exactly like this.",
)


# ---------------------------------------------------------------------------
# 2.3 Selection power tools + proportional editing - a hilly terrain
# ---------------------------------------------------------------------------

def _terrain(s):
    return s.obj("terrain", 'MESH')


def chk_plane(s):
    o = new_mesh_in_step(s, pred=lambda o: H.counts(o)[2] >= 1 and H.size(o).z < 1e-4 and H.size(o).x > 1)
    return bool(s.bind("terrain", o))


def solve_plane(s):
    op(s, bpy.ops.mesh.primitive_plane_add, size=2)
    s.bind("terrain", H.active(s))


def solve_scale_plane(s):
    ob = _terrain(s)
    H.set_mode(s, ob, 'OBJECT')
    ob.scale = (5, 5, 5)


def chk_applied(s):
    ob = _terrain(s)
    return ob and all(abs(x - 1) < 1e-4 for x in ob.scale) and H.size(ob).x > 8


def solve_apply(s):
    ob = _terrain(s)
    H.set_mode(s, ob, 'OBJECT')
    from mathutils import Matrix
    ob.data.transform(Matrix.Diagonal((*ob.scale, 1)))
    ob.scale = (1, 1, 1)


def t_subdivide(bm):
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=15, use_grid_fill=True)


def chk_subdiv(s):
    ob = _terrain(s)
    return ob and H.counts(ob)[0] >= 150


def t_hill(bm):
    import random
    rnd = random.Random(3)
    for cx, cy, h, r in ((1.5, 1.0, 1.6, 2.5), (-2.5, -1.5, 0.9, 2.0)):
        for v in bm.verts:
            d = math.hypot(v.co.x - cx, v.co.y - cy)
            if d < r:
                v.co.z += h * (0.5 + 0.5 * math.cos(math.pi * d / r))


def chk_hill(s):
    ob = _terrain(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        raised = [v for v in bm.verts if v.co.z > 0.05]
        return len(raised) >= 6 and max(v.co.z for v in bm.verts) > 0.4


def chk_proportional(s):
    return s.scene.tool_settings.use_proportional_edit


def chk_loop_selected(s):
    ob = _terrain(s)
    if not ob or ob.mode != 'EDIT':
        return False
    bm = bmesh.from_edit_mesh(ob.data)
    sel = [v for v in bm.verts if v.select]
    if len(sel) < 10:
        return False
    xs = {round(v.co.x, 3) for v in sel}
    ys = {round(v.co.y, 3) for v in sel}
    return len(xs) == 1 or len(ys) == 1


def t_select_loop(bm):
    H.deselect_all(bm)
    xs = sorted({round(v.co.x, 4) for v in bm.verts})
    mid = xs[len(xs) // 2]
    for v in bm.verts:
        v.select = abs(v.co.x - mid) < 1e-3
    bm.select_flush(True)


def t_river(bm):
    sel = [v for v in bm.verts if v.select] or bm.verts[:]
    x0 = sel[0].co.x
    for v in bm.verts:
        d = abs(v.co.x - x0)
        if d < 1.2:
            v.co.z -= 0.4 * (0.5 + 0.5 * math.cos(math.pi * d / 1.2))


def chk_river(s):
    ob = _terrain(s)
    if not ob:
        return False
    with H.read_bm(ob) as bm:
        return min(v.co.z for v in bm.verts) < -0.15


def chk_knife(s):
    ob = _terrain(s)
    return ob and H.counts(ob)[0] > s.snap.get("verts", 10 ** 9)


def t_knife(bm):
    # stand-in for a knife cut: bisect along a diagonal
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=Vector((1, 1, 0)).normalized())


def _snap_verts(s):
    ob = _terrain(s)
    if ob:
        s.snap["verts"] = H.counts(ob)[0]


def _ref_terrain(R):
    R.mesh("terrain", H.bm_plane, size=10)
    R.paint("terrain", R.mat("grass", (0.25, 0.5, 0.15), 0.9))


chk_vert_mode, solve_vert_mode = sel_mode_is('VERT')

L_TERRAIN = Lesson(
    "model_terrain", "Selections & Proportional Editing", 2,
    """Sculpt a hilly landscape with a river valley out of a plain grid. Along the way you'll learn to
apply scale (very important!), subdivide, select whole edge loops, and use Proportional Editing - which
moves nearby geometry smoothly with the selection.""",
    track=TRACK, minutes=12, setup=lambda s: default_scene(s, cube=False), ref_offset=(12, 0, 0),
    ref_label_z=2.5,
    goals=["Apply Scale (Ctrl A)", "Subdivide", "Proportional Editing (O)", "Alt+click edge loops",
           "Select More/Less, Linked", "Knife (K)"],
    steps=[
        Step("Add a plane", "Shift+A > Mesh > Plane.", chk_plane, keys="Shift A",
             menu="Add > Mesh > Plane", solve=solve_plane, ref=_ref_terrain),
        Step("Scale it in Object Mode", "Press S 5 Enter to make the plane 10 m wide.",
             lambda s: _terrain(s) and _terrain(s).scale.x > 4, keys="S 5", solve=solve_scale_plane),
        Step("Apply the scale", """Press Ctrl+A > Scale. The plane stays the same size but its scale goes back
to 1.0 (check the Item tab in the sidebar). Modifiers, bevels and physics all behave badly on objects with
unapplied scale - make this a habit.""",
             chk_applied, keys="Ctrl A > Scale", menu="Object > Apply > Scale", solve=solve_apply),
        Step("Subdivide", """Tab into Edit Mode, press A to select all, then right-click > Subdivide. In the
Adjust Last Operation panel set Number of Cuts to 15.""",
             chk_subdiv, keys="Tab · A · Right-click > Subdivide", menu="Edge > Subdivide",
             solve=on_learner("terrain", t_subdivide), ref=on_ref("terrain", t_subdivide)),
        Step("Vertex select mode", "Press 1 for vertex select mode.", chk_vert_mode, keys="1",
             solve=solve_vert_mode),
        Step("Turn on Proportional Editing", """Press O (or click the target-circle icon in the header).
Now moving a vertex also drags its neighbours, fading out with distance.""",
             chk_proportional, keys="O", solve=lambda s: setattr(s.scene.tool_settings, "use_proportional_edit", True)),
        Step("Raise some hills", """Click a single vertex, press G Z and move the mouse up. While moving,
ROLL THE SCROLL WHEEL to grow or shrink the circle of influence. Click to confirm. Make two or three hills.""",
             chk_hill, keys="Click vertex · G Z · scroll wheel = radius", solve=on_learner("terrain", t_hill),
             ref=on_ref("terrain", t_hill),
             hint="If the whole plane moves, the influence circle is too big - scroll the other way. "
                  "Different falloffs (Smooth, Sphere, Random...) live in the dropdown next to the O icon."),
        Step("Select an edge loop", """Alt+click an edge to select its whole loop running across the terrain.
Hold Shift+Alt to add more loops. (In vertex mode, Alt+click near the middle of an edge.)""",
             chk_loop_selected, keys="Alt Click  ·  Shift Alt Click", solve=on_learner("terrain", t_select_loop),
             tip="Ctrl + Numpad +/- grows and shrinks a selection; L selects everything linked under the mouse."),
        Step("Carve a river valley", "With the loop selected (proportional editing still on), G Z and move "
             "down to dig a valley. Scroll to make it wide.",
             chk_river, keys="G Z, move down, scroll", solve=on_learner("terrain", t_river),
             ref=on_ref("terrain", t_river)),
        Step("Try the Knife", """Press K for the Knife. Click to place points across the mesh, then press
Enter to cut. Every click makes new vertices where the knife crosses edges.

Turn proportional editing back off (O) when you're done - forgetting it is a common surprise later.""",
             chk_knife, keys="K · clicks · Enter", enter=_snap_verts, solve=on_learner("terrain", t_knife)),
        Step("Shade and finish", "Tab out of Edit Mode and right-click > Shade Smooth. Your terrain is done.",
             lambda s: in_object("terrain")(s) and H.is_smooth(_terrain(s)), keys="Tab · Shade Smooth",
             solve=solve_smooth("terrain"), ref=lambda R: H.shade_smooth(R.obj("terrain"))),
    ],
    outro="Proportional editing is a 'soft' way of modeling - perfect for organic shapes like landscapes, "
          "cloth folds and characters' silhouettes.",
)


LESSONS = [L_HOUSE, L_MUG, L_TERRAIN]
