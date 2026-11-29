"""Project: Subway Station - an eight-chapter environment build.

Everything here is original and procedural (no external models, textures or
images). Real-world dimensions are used for scale: standard-gauge track
(~1.4 m between rails), ~1 m platform height, 1.6 m eye height.

All chapters share one scene. Each chapter can also start from a "checkpoint"
built by replaying the earlier chapters' Show Me steps, so learners can jump in
anywhere. The same builder functions make both the learner's Show Me results
and the reference model, so they always match.
"""

from ._common import *
from mathutils import Matrix
from .t03_modifiers import _apply_scale
from .t04_materials import _shading_is, _set_shading
from .t12_suite import _ctree, _insert, solve_new_comp, chk_glare_type, solve_glare_type, _c_feeds

TRACK = "Year 1: Project · Subway Station"
PROJECT = "Subway Station"

# ---------------------------------------------------------------------------
# Layout (metres, world space). X runs along the platform; the track is at -Y.
# key: (size, centre)
# ---------------------------------------------------------------------------
SPEC = {
    "platform":   ((24, 4, 1), (0, 2, 0.5)),
    "trackbed":   ((24, 4, 0), (0, -2, 0)),
    "backwall":   ((24, 0.3, 5.5), (0, 4.15, 2.75)),
    "tunnelwall": ((24, 0.3, 5.5), (0, -4.15, 2.75)),
    "ceiling":    ((24, 8.6, 0.3), (0, 0, 5.65)),
    "person":     ((0.5, 0.3, 1.8), (-6, 2.5, 1.9)),
    "column":     ((0.6, 0.6, 4.5), (-9, 2, 3.25)),
    "strip":      ((24, 0.3, 0.01), (0, 0.2, 1.005)),
    "rail1":      ((24, 0.08, 0.16), (0, -1.3, 0.23)),
    "rail2":      ((24, 0.08, 0.16), (0, -2.7, 0.23)),
    "sleeper":    ((0.24, 2.6, 0.15), (-11.8, -2, 0.075)),
    "endwall":    ((0.3, 4, 5.5), (12.15, -2, 2.75)),
    "seat":       ((1.8, 0.44, 0.06), (0, -10, 0.45)),
    "leg":        ((0.06, 0.4, 0.42), (-0.75, -10, 0.21)),
    "board":      ((2, 0, 0.5), (3, -10, 1.5)),
    "fixture":    ((1.2, 0.2, 0.08), (-3, -10, 1.0)),
}
NAMES = {
    "platform": "Platform", "trackbed": "Track Bed", "backwall": "Back Wall", "tunnelwall": "Tunnel Wall",
    "ceiling": "Ceiling", "person": "Scale Person", "column": "Column", "strip": "Safety Strip",
    "rail1": "Rail L", "rail2": "Rail R", "sleeper": "Sleepers", "endwall": "End Wall",
    "seat": "Bench", "leg": "Bench Leg", "board": "Sign", "fixture": "Light Fixture", "panel": "Wall Panel",
    "cutter": "Tunnel Cutter", "cable": "Cable", "lights": "Ceiling Lights",
}
CAM_LOC = (-11.5, 3.2, 2.6)    # by the back wall, so the columns line up beside the view
CAM_ROT = (math.radians(90), 0, math.radians(-90))     # level, looking down +X
BENCH_SPOTS = [(-6, 3.3, 1.0), (0, 3.3, 1.0), (6, 3.3, 1.0)]
SIGN_SPOTS = [(-3, 3.97, 3.2), (9, 3.97, 3.2)]


# ---------------------------------------------------------------------------
# Makers: the same build code drives Show Me (learner) and the reference
# ---------------------------------------------------------------------------

def _plane_xy(bm, **kw):
    H.bm_plane(bm)


def _panel_bm(bm, **kw):
    """A 2 x 3 m vertical plane in X/Z facing -Y, origin at its centre."""
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x, 0.0, v.co.y * 1.5))
    bm.normal_update()


class LearnerMaker:
    def __init__(self, s, coll=None):
        self.s = s
        self.coll = coll

    def box(self, key, fn=None):
        size, c = SPEC[key]
        fn = fn or (_plane_xy if size[2] == 0 else H.bm_cube)
        ob = add_mesh(self.s, NAMES[key], fn, loc=c)
        if size[2] == 0:
            ob.scale = (size[0] / 2, size[1] / 2, 1)
        elif size[1] == 0:
            ob.scale = (size[0] / 2, 1, size[2] / 3)
        else:
            ob.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
        _apply_scale(ob)
        self.to_coll(ob)
        self.s.bind(key, ob)
        return ob

    def mesh(self, key, fn, loc=(0, 0, 0), **kw):
        ob = add_mesh(self.s, NAMES.get(key, key), fn, loc=loc, **kw)
        self.to_coll(ob)
        self.s.bind(key, ob)
        return ob

    def add(self, key, data, loc=(0, 0, 0)):
        ob = bpy.data.objects.new(NAMES.get(key, key), data)
        ob.location = loc
        self.s.scene.collection.objects.link(ob)
        self.to_coll(ob)
        self.s.bind(key, ob)
        return ob

    def to_coll(self, ob):
        if not self.coll:
            return
        coll = ensure_coll(self.s, self.coll, activate=False)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)

    def get(self, key):
        n = self.s.roles.get(key)
        return self.s.scene.objects.get(n) if n else None

    def mat(self, name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0):
        return bpy.data.materials.get(name) or H.new_material(name, color, rough, metal)


class RefMaker:
    def __init__(self, R):
        self.R = R

    def box(self, key, fn=None):
        size, c = SPEC[key]
        fn = fn or (_plane_xy if size[2] == 0 else H.bm_cube)
        if size[2] == 0:
            sc = (size[0] / 2, size[1] / 2, 1)
        elif size[1] == 0:
            sc = (size[0] / 2, 1, size[2] / 3)
        else:
            sc = (size[0] / 2, size[1] / 2, size[2] / 2)
        ob = self.R.mesh(key, fn, loc=c, scale=sc)
        _apply_scale(ob)
        return ob

    def mesh(self, key, fn, loc=(0, 0, 0), **kw):
        return self.R.mesh(key, fn, loc=loc, **kw)

    def add(self, key, data, loc=(0, 0, 0)):
        return self.R.add(key, data, loc=loc)

    def get(self, key):
        return self.R.obj(key)

    def mat(self, name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0):
        return self.R.mat(name, color, rough, metal)


def both(build):
    """Turn build(M) into (solve, ref) that run it for the learner and the reference."""
    def solve(s):
        ob = H.active(s)
        if ob is not None and ob.mode != 'OBJECT':
            H.set_mode(s, ob, 'OBJECT')
        build(LearnerMaker(s, s.data.get("coll")))
    def ref(R):
        build(RefMaker(R))
    return solve, ref


def step(title, text, check, build=None, **kw):
    """A Step whose Show Me and reference both come from build(M)."""
    if build is not None:
        solve, ref = both(build)
        kw.setdefault("solve", solve)
        kw.setdefault("ref", ref)
    return Step(title, text, check, **kw)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def ensure_coll(s, name, activate=True):
    """This scene's collection called `name` (never one borrowed from another scene)."""
    coll = _find_coll(s, name)
    if coll is None:
        coll = bpy.data.collections.new(name)      # Blender adds .001 if the name is taken
        s.scene.collection.children.link(coll)
    if activate:
        lc = s.view_layer.layer_collection.children.get(coll.name)
        if lc:
            s.view_layer.active_layer_collection = lc
    return coll


def _find_coll(s, name):
    for c in s.scene.collection.children_recursive:
        if c.name.lower().startswith(name.lower()):
            return c
    return None


def chk_coll_active(name):
    def chk(s):
        c = _find_coll(s, name)
        if c is None:
            return False
        s.data["coll"] = c.name
        return s.view_layer.active_layer_collection.collection == c
    return chk


def solve_coll(name):
    def solve(s):
        ensure_coll(s, name)
        s.data["coll"] = name
    return solve


def in_coll(o, name):
    return any(c.name.lower().startswith(name.lower()) for c in o.users_collection)


def scale_applied(o):
    return all(abs(x - 1) < 1e-3 for x in o.scale)


def find_box(s, key, tol=0.2, pos=0.35, exclude=()):
    size, centre = SPEC[key]
    centre = Vector(centre)
    for o in H.user_objects(s, 'MESH'):
        if o in exclude:
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        c = (mn + mx) / 2
        if all(abs(d[i] - size[i]) <= max(tol * size[i], 0.06) for i in range(3)) and (c - centre).length <= pos:
            return o
    return None


def chk_box(key, coll=None, applied=True):
    def chk(s):
        o = find_box(s, key)
        if o is None or (applied and not scale_applied(o)) or (coll and not in_coll(o, coll)):
            return False
        s.bind(key, o)
        return True
    return chk


def _obj(s, key):
    n = s.roles.get(key)
    return s.scene.objects.get(n) if n else None


def chk_mod(key, type, **want):
    def chk(s):
        m = H.mod(_obj(s, key), type)
        if not m:
            return False
        for k, v in want.items():
            if not v(getattr(m, k)):
                return False
        return True
    return chk


def _curve_extent(o):
    pts = []
    for sp in o.data.splines:
        for p in list(sp.points) + list(sp.bezier_points):
            co = p.co
            pts.append(o.matrix_world @ Vector((co[0], co[1], co[2])))
    if not pts:
        return Vector(), Vector()
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _cables(s):
    out = []
    for o in H.user_objects(s, 'CURVE'):
        mn, mx = _curve_extent(o)
        if o.data.bevel_depth >= 0.01 and (mx.x - mn.x) >= 18 and mx.y < -2.5:
            out.append(o)
    return out


# ---------------------------------------------------------------------------
# Chapter 1 - Blockout
# ---------------------------------------------------------------------------

def setup_station(s):
    ensure_world(s, (0.05, 0.05, 0.055), 1.0)
    set_engine(s)
    s.scene.unit_settings.system = 'METRIC'
    s.scene.cursor.location = (0, 0, 0)


def b_platform(M):
    M.box("platform")


def b_trackbed(M):
    M.box("trackbed")


def b_backwall(M):
    M.box("backwall")


def b_tunnelwall(M):
    M.box("tunnelwall")


def b_ceiling(M):
    M.box("ceiling")


def b_person(M):
    M.box("person")


def b_clay(M):
    if isinstance(M, RefMaker):
        clay = M.mat("clay", (0.6, 0.6, 0.62), 0.8)
        for k in ("platform", "trackbed", "backwall", "tunnelwall", "ceiling", "person"):
            if M.get(k):
                M.R.paint(k, clay)


def _cam(s):
    return s.scene.camera


def chk_camera(s):
    c = _cam(s)
    if c is None:
        return False
    fwd = c.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    return (c.matrix_world.translation - Vector(CAM_LOC)).length < 0.6 and fwd.x > 0.9


def solve_camera(s):
    cam = _cam(s)
    if cam is None:
        cam = add_camera(s, loc=CAM_LOC, rot=CAM_ROT)
        LearnerMaker(s, s.data.get("coll")).to_coll(cam)
    cam.location, cam.rotation_euler = CAM_LOC, CAM_ROT
    s.scene.camera = cam
    s.bind("camera", cam)


def _save_dialog(s):
    with s.override():
        bpy.ops.wm.save_as_mainfile('INVOKE_DEFAULT')


L_BLOCKOUT = Lesson(
    "subway_1_blockout", "Subway 1 · Blockout & Scale", 3,
    """Welcome to your first full environment: an underground subway station, built over eight chapters.
Real environment artists start with a BLOCKOUT: plain boxes at the right size, to get proportions and
composition right before any detail. You'll block out the platform, track bed, walls and ceiling in real
metres, add a person-sized box for scale and set up the camera.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=20, setup=setup_station,
    ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["Planning in real-world units", "Collections for organisation", "Typed transforms for exact sizes",
           "A scale reference", "Eye-level camera", "Saving a project"],
    steps=[
        Step("The plan", """The station is 24 m long (X from -12 to 12). Looking down the X axis:

• the PLATFORM is on the +Y side: 4 m wide, 1 m high
• the TRACK BED is on the -Y side, at floor level
• walls rise 5.5 m on both sides, with a ceiling on top

Everything uses exact numbers, so type them in (G X 5 Enter...) rather than dragging. The reference model
(Learn panel) shows each stage - try Ghost mode to see it on top of your work."""),
        Step("A Blockout collection", """In the Outliner (top right) right-click > New Collection. Double-click it
and name it 'Blockout'. Then CLICK it so it is highlighted: new objects go into the active collection.""",
             chk_coll_active("Blockout"), menu="Outliner > right-click > New Collection",
             solve=solve_coll("Blockout")),
        step("Platform", """Add a cube (Shift+A > Mesh > Cube). Make it 24 × 4 × 1 m: S X 12 Enter, S Y 2 Enter,
S Z 0.5 Enter (the cube starts 2 m wide). Move it into place: G Y 2 Enter, G Z 0.5 Enter. Finally Ctrl+A >
Scale to apply the scale.""",
             chk_box("platform", "Blockout"), b_platform, keys="Shift A > Cube · S X 12 · S Y 2 · S Z 0.5 · G Y 2 · G Z 0.5 · Ctrl A",
             hint="Check the result in the sidebar (N) > Item > Dimensions: 24 m, 4 m, 1 m."),
        step("Track bed", """Add a Plane, make it 24 × 4 m (S X 12, S Y 2) and move it to the track side: G Y -2.
Apply scale.""", chk_box("trackbed", "Blockout"), b_trackbed, keys="Shift A > Plane · S X 12 · S Y 2 · G Y -2 · Ctrl A"),
        step("Back wall", """Add a cube: S X 12, S Y 0.15, S Z 2.75 (24 m long, 0.3 m thick, 5.5 m tall). Move it
behind the platform: G Y 4.15, G Z 2.75. Apply scale.""",
             chk_box("backwall", "Blockout"), b_backwall, keys="S X 12 · S Y 0.15 · S Z 2.75 · G Y 4.15 · G Z 2.75 · Ctrl A"),
        step("Tunnel wall", """Duplicate the back wall (Shift+D), press Y and type -8.3, Enter. It lands on the
far side of the track at Y = -4.15.""",
             chk_box("tunnelwall", "Blockout"), b_tunnelwall, keys="Shift D  Y  -8.3  Enter"),
        step("Ceiling", """Add a cube: S X 12, S Y 4.3, S Z 0.15, then G Z 5.65 - a slab resting on both walls.
Apply scale. Hide it for now with H if it blocks your view (Alt+H brings it back).""",
             chk_box("ceiling", "Blockout"), b_ceiling, keys="S X 12 · S Y 4.3 · S Z 0.15 · G Z 5.65 · H hides"),
        step("A person for scale", """Add a cube and make it human-sized: S X 0.25, S Y 0.15, S Z 0.9 (0.5 × 0.3 ×
1.8 m). Stand it on the platform: G X -6, G Y 2.5, G Z 1.9. Apply scale and rename it 'Scale Person' (F2).

Professionals always keep a human-scale reference in a scene - it's the fastest way to spot wrong
proportions.""",
             chk_box("person", "Blockout"), lambda M: (b_person(M), b_clay(M)),
             keys="S X 0.25 · S Y 0.15 · S Z 0.9 · G X -6 · G Y 2.5 · G Z 1.9 · F2"),
        Step("An eye-level camera", """Add a camera (Shift+A > Camera). In the sidebar Item tab type Location
X -11.5, Y 3.2, Z 2.6 (near the back wall, 1.6 m above the platform: eye height) and Rotation X 90, Y 0,
Z -90 so it looks down the platform. Make it the scene camera: View > Cameras > Set Active Object as Camera (Ctrl+Numpad 0).""",
             chk_camera, keys="Shift A > Camera · N > Item · Ctrl Numpad 0", solve=solve_camera),
        Step("Look through it", "Press Numpad 0. That's your shot - already it reads as a station platform.",
             lambda s: H.view3d(s)[2] is not None and H.view3d(s)[2].view_perspective == 'CAMERA',
             keys="Numpad 0", interactive=True,
             solve=lambda s: setattr(H.view3d(s)[2], "view_perspective", 'CAMERA')),
        Step("Save the project", """This project spans several sessions, so save it: File > Save As (Shift+Ctrl+S),
call it subway_station.blend. Later chapters continue in this scene. Save often (Ctrl+S)!""",
             lambda s: bpy.data.is_saved, keys="Shift Ctrl S", interactive=True, solve=_save_dialog),
    ],
    outro="Blockout done. Chapter 2 replaces the plain walls with a reusable modular tile kit.",
)


# ---------------------------------------------------------------------------
# Chapter 2 - Modular kit
# ---------------------------------------------------------------------------

def _panel(s):
    return _obj(s, "panel")


def chk_panel_plane(s):
    for o in H.user_objects(s, 'MESH'):
        if not in_coll(o, "Kit"):
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        if abs(d.x - 2) < 0.15 and abs(d.z - 3) < 0.2 and d.y < 0.06 and scale_applied(o) \
                and all(abs(a) < 1e-3 for a in o.rotation_euler):
            s.bind("panel", o)
            return True
    return False


def b_panel(M):
    ob = M.mesh("panel", _panel_bm, loc=(0, 0, 1.5))
    return ob


def _on_panel(fn):
    """Run a bmesh edit on the panel: edit-mode for the learner, direct for the ref."""
    def build(M):
        if isinstance(M, RefMaker):
            with M.R.bm("panel") as bm:
                fn(bm)
        else:
            with H.edit_bm(M.s, M.get("panel")) as bm:
                fn(bm)
            H.set_mode(M.s, M.get("panel"), 'OBJECT')
    return build


def p_subdivide(bm):
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)


def p_tiles(bm):
    faces = bm.faces[:]
    bmesh.ops.inset_individual(bm, faces=faces, thickness=0.02, depth=0.0, use_even_offset=True)
    H.select_faces(bm, faces)


def p_raise(bm):
    tiles = [f for f in bm.faces if f.select] or \
        sorted(bm.faces, key=lambda f: -f.calc_area())[:16]
    for f in tiles:
        H.extrude_faces(bm, [f], (0, -0.02, 0))


def chk_panel_faces(n):
    return lambda s: _panel(s) is not None and H.counts(_panel(s))[2] >= n


def chk_tiles_raised(s):
    p = _panel(s)
    if not p:
        return False
    mn, mx = H.bounds(p, world=False)
    return (mx.y - mn.y) >= 0.01 and H.counts(p)[2] >= 80


def b_origin_corner(M):
    p = M.get("panel")
    if isinstance(M, LearnerMaker):
        H.set_mode(M.s, p, 'OBJECT')
    mn, _ = H.bounds(p, world=False)
    off = Vector((mn.x, 0, mn.z))
    p.data.transform(Matrix.Translation(-off))
    p.location = Vector(p.location) + off


def chk_origin_corner(s):
    p = _panel(s)
    if not p:
        return False
    mn, _ = H.bounds(p, world=False)
    return abs(mn.x) < 0.02 and abs(mn.z) < 0.02


def b_place_panel(M):
    M.get("panel").location = (-12, 3.99, 1.0)


def chk_panel_placed(s):
    p = _panel(s)
    return bool(p and (Vector(p.location) - Vector((-12, 3.99, 1.0))).length < 0.06)


def b_panel_array(M):
    p = M.get("panel")
    m = H.mod(p, 'ARRAY') or p.modifiers.new("Array", 'ARRAY')
    m.count = 12
    m.use_relative_offset = True
    m.relative_offset_displace = (1, 0, 0)


def _array_span(o, step_size):
    m = H.mod(o, 'ARRAY')
    if not m:
        return 0.0
    step = 0.0
    if m.use_relative_offset:
        step += m.relative_offset_displace[0] * step_size
    if m.use_constant_offset:
        step += m.constant_offset_displace[0]
    return m.count * abs(step)


def chk_panel_array(s):
    p = _panel(s)
    return bool(p and _array_span(p, 2.0) >= 23.5)


def b_column(M):
    c = M.box("column")
    H.add_mod(c, 'BEVEL', width=0.03, segments=2)


def chk_column(s):
    if not chk_box("column", "Kit")(s):
        return False
    return H.mod(_obj(s, "column"), 'BEVEL') is not None


def b_column_array(M):
    c = M.get("column")
    m = H.mod(c, 'ARRAY') or c.modifiers.new("Array", 'ARRAY')
    m.count = 4
    m.use_relative_offset = False
    m.use_constant_offset = True
    m.constant_offset_displace = (6, 0, 0)


def chk_column_array(s):
    c = _obj(s, "column")
    m = H.mod(c, 'ARRAY')
    if not m or m.count < 4:
        return False
    step = (m.constant_offset_displace[0] if m.use_constant_offset else 0) + \
        (m.relative_offset_displace[0] * 0.6 if m.use_relative_offset else 0)
    return 5.0 <= step <= 7.0


def b_strip(M):
    M.box("strip")


L_KIT = Lesson(
    "subway_2_kit", "Subway 2 · A Modular Tile Kit", 3,
    """Big environments are built from KITS: a few modular pieces made to exact sizes so they tile
seamlessly. You'll model a 2 × 3 m wall-tile panel, put its origin on a corner so it snaps neatly, repeat it
the length of the wall with Array, and add columns and the platform's yellow safety strip.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=25, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["Modular pieces on a metric grid", "Inset individual faces", "Origins on corners",
           "Array along a wall", "Constant-offset arrays", "Naming and collections"],
    steps=[
        Step("A Kit collection", "Make a new collection called 'Kit' and click it to make it active.",
             chk_coll_active("Kit"), menu="Outliner > right-click > New Collection", solve=solve_coll("Kit")),
        step("The wall panel", """Add a Plane. Stand it up: R X 90 Enter. Make it 3 m tall: S Z 1.5 Enter (it stays
2 m wide). Then Ctrl+A > All Transforms so rotation and scale are applied. Rename it 'Wall Panel'.""",
             chk_panel_plane, b_panel, keys="Shift A > Plane · R X 90 · S Z 1.5 · Ctrl A > All Transforms · F2"),
        step("Cut it into tiles", """Tab into Edit Mode, A to select all, right-click > Subdivide and set Number of
Cuts to 3. You get a 4 × 4 grid of tiles.""",
             chk_panel_faces(16), _on_panel(p_subdivide), keys="Tab · A · Right-click > Subdivide · Cuts 3"),
        step("Grout lines", """With all faces still selected (face mode, 3), press I, then I AGAIN to switch to
Individual inset, type 0.02 and Enter. Each tile gets its own thin border - the grout.""",
             chk_panel_faces(80), _on_panel(p_tiles), keys="3 · I  I  0.02  Enter",
             hint="If you get one big inset around the whole panel, you pressed I only once. Undo and try I I."),
        step("Raise the tiles", """The inner tile faces are still selected. Press E and type 0.02 so they stand
proud of the grout. Tab out.""",
             chk_tiles_raised, _on_panel(p_raise), keys="E  0.02  Enter · Tab"),
        step("Origin on the corner", """Modular pieces snap best when their origin is on a corner. Tab into Edit
Mode, vertex mode (1), click the bottom-left corner vertex, Shift+S > Cursor to Selected. Tab out, then
Object > Set Origin > Origin to 3D Cursor. Finally Shift+C resets the cursor.""",
             chk_origin_corner, b_origin_corner,
             keys="Tab · 1 · click corner · Shift S > Cursor to Selected · Tab · Set Origin > Origin to 3D Cursor"),
        step("Place it on the wall", """In the sidebar Item tab set the panel's Location to X -12, Y 3.99, Z 1. Its
corner now sits at the start of the platform, right against the back wall.""",
             chk_panel_placed, b_place_panel, keys="N > Item > Location"),
        step("Tile the whole wall", """Add an Array modifier to the panel: Count 12, Relative Offset X 1. Twelve
2 m panels = 24 m, exactly the platform length. That's why the kit uses round metric sizes.""",
             chk_panel_array, b_panel_array, menu="Add Modifier > Generate > Array"),
        step("A column", """Add a cube: S 0.3 Enter then S Z 2.25 Enter (0.6 × 0.6 × 4.5 m). Put it at X -9, Y 2,
Z 3.25 (standing on the platform, touching the ceiling). Apply scale, rename 'Column' and add a Bevel modifier
(Amount 0.03, Segments 2) to soften its edges.""",
             chk_column, b_column, keys="S 0.3 · S Z 2.25 · G X -9 G Y 2 G Z 3.25 · Ctrl A"),
        step("A row of columns", """Add an Array to the column: untick Relative Offset, tick Constant Offset and
set X to 6 m, Count 4. Columns at X -9, -3, 3 and 9 - evenly spaced in metres, not in column-widths.""",
             chk_column_array, b_column_array, menu="Array > Constant Offset"),
        step("The safety strip", """Every platform has a yellow edge line. Add a cube: S X 12, S Y 0.15, S Z 0.005,
then G Y 0.2 and G Z 1.005 so it lies on the platform, 20 cm from the edge. Apply scale, name it 'Safety Strip'.""",
             chk_box("strip", "Kit"), b_strip, keys="S X 12 · S Y 0.15 · S Z 0.005 · G Y 0.2 · G Z 1.005"),
    ],
    outro="Your kit tiles the station. Changing the one Wall Panel now updates all twelve - that's the payoff "
          "of modular design. Next: the track and tunnel.",
)


# ---------------------------------------------------------------------------
# Chapter 3 - Track & tunnel
# ---------------------------------------------------------------------------

def b_rail1(M):
    M.box("rail1")


def b_rail2(M):
    M.box("rail2")


def b_sleepers(M):
    o = M.box("sleeper")
    m = o.modifiers.new("Array", 'ARRAY')
    m.count = 34
    m.use_relative_offset = False
    m.use_constant_offset = True
    m.constant_offset_displace = (0.7, 0, 0)


def chk_sleepers(s):
    if not chk_box("sleeper", "Track")(s):
        return False
    return _array_span(_obj(s, "sleeper"), 0.24) >= 20


def b_endwall(M):
    M.box("endwall")


def b_cutter(M):
    ob = M.mesh("cutter", H.bm_cylinder, loc=(12.15, -2, 2.2), radius=1.8, depth=2.0, segments=32)
    ob.rotation_euler = (0, math.radians(90), 0)
    ob.display_type = 'WIRE'
    ob.hide_render = True


def chk_cutter(s):
    for o in H.user_objects(s, 'MESH'):
        if H.counts(o)[0] < 24 or o is _obj(s, "endwall"):
            continue
        mn, mx = H.bounds(o)
        c = (mn + mx) / 2
        if (c - Vector((12.15, -2, 2.2))).length < 0.5 and (mx.z - mn.z) > 2.8:
            s.bind("cutter", o)
            return True
    return False


def b_tunnel_bool(M):
    w = M.get("endwall")
    m = H.mod(w, 'BOOLEAN') or w.modifiers.new("Tunnel", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = M.get("cutter")


def chk_tunnel_bool(s):
    m = H.mod(_obj(s, "endwall"), 'BOOLEAN')
    return bool(m and m.operation == 'DIFFERENCE' and m.object == _obj(s, "cutter")
                and _obj(s, "cutter").display_type in {'WIRE', 'BOUNDS'})


def b_mirror_end(M):
    w = M.get("endwall")
    m = H.mod(w, 'MIRROR') or w.modifiers.new("Mirror", 'MIRROR')
    m.use_axis = (True, False, False)
    m.mirror_object = M.get("platform")


def chk_mirror_end(s):
    w = _obj(s, "endwall")
    m = H.mod(w, 'MIRROR')
    return bool(m and m.use_axis[0] and m.mirror_object is not None and mod_order_obj(w, 'BOOLEAN', 'MIRROR'))


def mod_order_obj(o, a, b):
    names = [m.type for m in o.modifiers]
    return a in names and b in names and names.index(a) < names.index(b)


def _cable_curve(name, y, z):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(1)
    sp.points[0].co = (-12, 0, 0, 1)
    sp.points[1].co = (12, 0, 0, 1)
    cu.bevel_depth = 0.03
    cu.bevel_resolution = 2
    return cu


def b_cable(M):
    M.add("cable", _cable_curve("Cable", -3.9, 4.5), loc=(0, -3.9, 4.5))


def b_cable2(M):
    M.add("cable2", _cable_curve("Cable", -3.9, 4.3), loc=(0, -3.9, 4.3))


def _track_tidy(s):
    objs = [_obj(s, k) for k in ("rail1", "rail2", "sleeper", "endwall", "cutter")]
    return all(o is not None and in_coll(o, "Track") for o in objs)


def _solve_tidy_track(s):
    coll = ensure_coll(s, "Track", activate=False)
    for k in ("rail1", "rail2", "sleeper", "endwall", "cutter"):
        o = _obj(s, k)
        if o is not None and not in_coll(o, "Track"):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)


L_TRACK = Lesson(
    "subway_3_track", "Subway 3 · Track & Tunnel", 3,
    """Now the business end: two steel rails at real gauge, a long run of sleepers from a single Array,
tunnel mouths cut with a Boolean and mirrored to the far end, and cables running along the tunnel wall made
from curves.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=25, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["Precise placement with typed values", "Long arrays", "Boolean openings",
           "Mirroring across another object", "Curves as cables", "Challenge checklists"],
    steps=[
        Step("A Track collection", "New collection 'Track', and make it active.",
             chk_coll_active("Track"), solve=solve_coll("Track")),
        step("The first rail", """Add a cube: S X 12, S Y 0.04, S Z 0.08 (24 m × 8 cm × 16 cm). Move it to Y -1.3,
Z 0.23. Apply scale, rename 'Rail L'.""",
             chk_box("rail1", "Track"), b_rail1, keys="S X 12 · S Y 0.04 · S Z 0.08 · G Y -1.3 · G Z 0.23 · Ctrl A"),
        step("The second rail", """Shift+D the rail, press Y, type -1.4, Enter. Standard-gauge track has its rails
about 1.4 m apart. Rename it 'Rail R'.""",
             chk_box("rail2", "Track"), b_rail2, keys="Shift D  Y  -1.4  Enter"),
        step("Sleepers", """Add a cube: S X 0.12, S Y 1.3, S Z 0.075 and move it to X -11.8, Y -2, Z 0.075 - one
sleeper (railway tie) under both rails at the start of the track. Apply scale. Add an Array: untick Relative,
tick Constant Offset X 0.7, Count 34. One object, 34 sleepers.""",
             chk_sleepers, b_sleepers, keys="S X 0.12 · S Y 1.3 · S Z 0.075 · G X -11.8 G Y -2 G Z 0.075",
             menu="Add Modifier > Array > Constant Offset"),
        step("An end wall", """Add a cube: S X 0.15, S Y 2, S Z 2.75 and move it to X 12.15, Y -2, Z 2.75. It
closes off the track end of the station. Apply scale, rename 'End Wall'.""",
             chk_box("endwall", "Track"), b_endwall, keys="S X 0.15 · S Y 2 · S Z 2.75 · G X 12.15 G Y -2 G Z 2.75"),
        step("A tunnel cutter", """Add a Cylinder, R Y 90 (lie it along X), S 1.8, and move it to X 12.15, Y -2,
Z 2.2. In Object Properties > Viewport Display set Display As: Wire.""",
             lambda s: chk_cutter(s) and _obj(s, "cutter").display_type in {'WIRE', 'BOUNDS'}, b_cutter,
             keys="Shift A > Cylinder · R Y 90 · S 1.8 · G X 12.15 G Y -2 G Z 2.2"),
        step("Cut the tunnel mouth", "Select the End Wall and add a Boolean modifier: Difference, Object = Tunnel "
             "Cutter. A round tunnel opening appears.",
             chk_tunnel_bool, b_tunnel_bool, menu="Add Modifier > Generate > Boolean"),
        step("Mirror it to the other end", """Add a Mirror modifier to the End Wall, BELOW the Boolean. Keep Axis X
and set Mirror Object to the Platform. The wall and its tunnel are mirrored across the platform's centre to
X -12 - both ends done with one object.""",
             chk_mirror_end, b_mirror_end, menu="Add Modifier > Generate > Mirror > Mirror Object",
             tip="Mirror Object lets you mirror across any object's origin - here the platform's centre at X 0."),
        step("Cables on the tunnel wall", """Add Shift+A > Curve > Path (a straight 4 m curve). S X 6 makes it 24 m.
Move it to Y -3.9, Z 4.5. In the curve's Object Data tab > Geometry > Bevel set Depth 0.03: a cable.""",
             lambda s: len(_cables(s)) >= 1, b_cable, keys="Shift A > Curve > Path · S X 6 · G Y -3.9 G Z 4.5",
             menu="Curve properties > Geometry > Bevel > Depth"),
        Step("Challenge: finish the track", """Open-ended this time. Do the items below; the ones with round
markers are checked for you, the box is yours to judge.""",
             checklist=[("A second cable, 0.2 m below the first (Shift+D, Z -0.2)", lambda s: len(_cables(s)) >= 2),
                        ("Rails, sleepers, end wall and cutter all in the Track collection", _track_tidy),
                        ("Orbit around: both ends have an open tunnel mouth", None)],
             solve=lambda s: (both(b_cable2)[0](s), _solve_tidy_track(s)),
             ref=both(b_cable2)[1]),
    ],
    outro="The station now has a working track. Next: the props that make it feel inhabited.",
)


# ---------------------------------------------------------------------------
# Chapter 4 - Props as assets
# ---------------------------------------------------------------------------

def b_seat(M):
    M.box("seat")


def b_leg(M):
    leg = M.box("leg")
    m = leg.modifiers.new("Mirror", 'MIRROR')
    m.use_axis = (True, False, False)
    m.mirror_object = M.get("seat")


def chk_leg_mirror(s):
    if not chk_box("leg", "Props")(s):
        return False
    m = H.mod(_obj(s, "leg"), 'MIRROR')
    return bool(m and m.use_axis[0] and m.mirror_object == _obj(s, "seat"))


def b_apply_join(M):
    seat, leg = M.get("seat"), M.get("leg")
    if isinstance(M, RefMaker):
        # bake the mirror and merge the legs into the seat by hand
        bm = bmesh.new()
        bm.from_mesh(seat.data)
        for x in (-0.75, 0.75):
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale((x, 0, 0.21 - 0.45), None, (0.06, 0.4, 0.42)))
        bm.to_mesh(seat.data)
        bm.free()
        bpy.data.objects.remove(leg)
        return
    s = M.s
    H.make_active(s, leg)
    op(s, bpy.ops.object.modifier_apply, modifier=H.mod(leg, 'MIRROR').name)
    H.make_active(s, seat)
    leg.select_set(True)
    op(s, bpy.ops.object.join)
    seat.name = "Bench"
    s.bind("bench", seat)


def _bench(s):
    o = _obj(s, "bench") or _obj(s, "seat")
    return o if o is not None and o.name in s.scene.objects else None


def chk_joined_bench(s):
    o = None
    for c in H.user_objects(s, 'MESH'):
        if "bench" in c.name.lower() and "leg" not in c.name.lower() and H.counts(c)[0] >= 24:
            o = c
    if o is None:
        return False
    mn, mx = H.bounds(o)
    d = mx - mn
    if abs(d.x - 1.8) < 0.2 and d.z > 0.4 and not H.mod(o, 'MIRROR'):
        s.bind("bench", o)
        return True
    return False


def b_bench_origin(M):
    b = M.get("bench") if isinstance(M, LearnerMaker) else M.get("seat")
    mn, _ = H.bounds(b, world=False)
    off = Vector((0, 0, mn.z))
    b.data.transform(Matrix.Translation(-off))
    b.location = Vector(b.location) + off


def chk_bench_origin(s):
    b = _bench(s)
    if not b:
        return False
    mn, _ = H.bounds(b, world=False)
    return abs(mn.z) < 0.01


def _text_mesh(M, body, loc, size):
    cu = bpy.data.curves.new("Sign Text", 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    return cu


def b_board(M):
    M.box("board", fn=lambda bm, **kw: _board_bm(bm))
    b = M.get("board")
    H.assign_material(b, M.mat("Sign Blue", (0.02, 0.08, 0.35), 0.4))


def _board_bm(bm):
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x, 0.0, v.co.y * 1.5))
    bm.normal_update()


def chk_board(s):
    for o in H.user_objects(s, 'MESH'):
        if not in_coll(o, "Props") or o is _bench(s):
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        c = (mn + mx) / 2
        if abs(d.x - 2) < 0.25 and abs(d.z - 0.5) < 0.12 and d.y < 0.05 and (c - Vector(SPEC["board"][1])).length < 0.5:
            s.bind("board", o)
            return True
    return False


def b_sign_text(M):
    board = M.get("board")
    cu = _text_mesh(M, "CENTRAL", None, 0.32)
    if isinstance(M, RefMaker):
        t = M.add("text", cu, loc=(3, -10.01, 1.5))
        t.rotation_euler = (math.radians(90), 0, 0)
        t.data.materials.append(M.mat("Sign White", (0.95, 0.95, 0.95), 0.3))
        return
    s = M.s
    t = M.add("text", cu, loc=(3, -10.01, 1.5))
    t.rotation_euler = (math.radians(90), 0, 0)
    t.data.materials.append(M.mat("Sign White", (0.95, 0.95, 0.95), 0.3))
    s.view_layer.update()
    H.make_active(s, t)
    op(s, bpy.ops.object.convert, target='MESH')
    t = H.active(s)
    H.make_active(s, board)
    t.select_set(True)
    op(s, bpy.ops.object.join)
    board.name = "Sign"


def chk_sign_joined(s):
    b = _obj(s, "board")
    return bool(b and b.type == 'MESH' and H.counts(b)[0] > 40 and
                not any(o.type == 'FONT' for o in H.user_objects(s)))


def b_fixture(M):
    f = M.box("fixture")
    m = M.mat("Fluorescent", (1, 1, 1), 0.3)
    p = H.principled(m)
    p.inputs["Emission Color"].default_value = (0.9, 0.95, 1.0, 1)
    p.inputs["Emission Strength"].default_value = 6.0
    H.assign_material(f, m)


def _emission(o):
    p = H.principled(H.material(o))
    if p is None:
        return 0.0
    c = p.inputs["Emission Color"].default_value
    return p.inputs["Emission Strength"].default_value * max(c[:3])


def chk_fixture(s):
    if not chk_box("fixture", "Props")(s):
        return False
    return _emission(_obj(s, "fixture")) >= 3


def _asset_objs(s):
    return [_bench(s), _obj(s, "board"), _obj(s, "fixture")]


def chk_assets(s):
    objs = _asset_objs(s)
    return all(o is not None and o.asset_data is not None for o in objs)


def solve_assets(s):
    for o in _asset_objs(s):
        if o is not None and o.asset_data is None:
            o.asset_mark()
            try:
                o.asset_generate_preview()
            except Exception:
                pass


def setup_props_cursor(s):
    s.scene.cursor.location = (0, -10, 0)


L_PROPS = Lesson(
    "subway_4_props", "Subway 4 · Props as Assets", 3,
    """A station needs furniture. You'll build three props away from the station - a bench, a station-name
sign and a fluorescent light fixture - with sensible origins, then mark them as ASSETS so you can drag them
into the scene from the Asset Browser, like a professional prop library.""",
    track=TRACK, project=PROJECT, chapter=4, minutes=25, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["A separate workspace area for props", "Mirror then apply", "Join (Ctrl J)", "Origins at the base",
           "Text to mesh", "Emissive materials", "Mark as Asset"],
    steps=[
        Step("A Props collection", "New collection 'Props', make it active.", chk_coll_active("Props"),
             solve=solve_coll("Props")),
        Step("A prop workbench", """Build props away from the station: in the sidebar View tab set 3D Cursor
Location to X 0, Y -10, Z 0 (behind the tunnel wall). New objects appear there.""",
             lambda s: (Vector(s.scene.cursor.location) - Vector((0, -10, 0))).length < 0.05,
             menu="Sidebar > View > 3D Cursor > Location", solve=setup_props_cursor),
        step("Bench seat", """Add a cube: S X 0.9, S Y 0.22, S Z 0.03, then G Z 0.45 - a 1.8 m seat at sitting
height. Apply scale. Rename it 'Bench'.""",
             chk_box("seat", "Props"), b_seat, keys="S X 0.9 · S Y 0.22 · S Z 0.03 · G Z 0.45 · Ctrl A · F2"),
        step("One leg, mirrored", """Add a cube: S X 0.03, S Y 0.2, S Z 0.21, move it to X -0.75 and Z 0.21 (Y stays
-10). Apply scale. Add a Mirror modifier with Mirror Object = Bench: the second leg appears.""",
             chk_leg_mirror, b_leg, keys="S X 0.03 · S Y 0.2 · S Z 0.21 · G X -0.75 · G Z 0.21",
             menu="Add Modifier > Mirror > Mirror Object: Bench"),
        step("Apply and join", """Joining keeps only the ACTIVE object's modifiers, so first make the mirror
real: hover the leg's Mirror modifier and press Ctrl+A (Apply). Then click the leg, Shift+click the Bench
(active) and Ctrl+J.""",
             chk_joined_bench, b_apply_join, keys="Ctrl A over modifier · click leg · Shift click Bench · Ctrl J"),
        step("Origin at the base", """Props should drop onto floors cleanly, so put the origin at the bottom: the
3D cursor is at the bench's foot (0, -10, 0), so Object > Set Origin > Origin to 3D Cursor.""",
             chk_bench_origin, b_bench_origin, menu="Object > Set Origin > Origin to 3D Cursor"),
        step("Sign board", """Add a Plane, R X 90, S X 1 is already 2 m - make it 0.5 m tall with S Z 0.25.
Move it to X 3, Z 1.5. Apply all transforms (Ctrl+A > All Transforms). Give it a dark blue material.""",
             chk_board, b_board, keys="Shift A > Plane · R X 90 · S Z 0.25 · G X 3 · G Z 1.5 · Ctrl A"),
        step("The station name", """Add a Text object, R X 90, type CENTRAL in Edit Mode (Tab), set Size 0.32 and
both alignments to Center. Place it just in front of the board (X 3, Y -10.01, Z 1.5) and give it a white
material. Then Object > Convert > Mesh, and join it into the board (board active, Ctrl+J).""",
             chk_sign_joined, b_sign_text, keys="Shift A > Text · Tab · type · Convert > Mesh · Ctrl J"),
        step("Light fixture", """Add a cube: S X 0.6, S Y 0.1, S Z 0.04, move it to X -3, Z 1. Apply scale,
name it 'Light Fixture' and give it a material with Emission Strength 6 and a cool white Emission Color.""",
             chk_fixture, b_fixture, keys="S X 0.6 · S Y 0.1 · S Z 0.04 · G X -3 · G Z 1",
             menu="Material > Emission > Color / Strength"),
        Step("Mark them as assets", """Select the Bench, the Sign and the Light Fixture and use Object > Asset >
Mark as Asset (or right-click them in the Outliner > Mark as Asset). Blender makes a thumbnail for each.
They're now in this file's asset library.""",
             chk_assets, menu="Object > Asset > Mark as Asset", solve=solve_assets,
             tip="Save props in their own .blend inside a folder registered in Preferences > File Paths > Asset "
                 "Libraries, and they're available in every project."),
        Step("Reset the cursor", "Shift+C puts the 3D cursor back at the world origin.",
             lambda s: Vector(s.scene.cursor.location).length < 0.01, keys="Shift C",
             solve=lambda s: setattr(s.scene.cursor, "location", (0, 0, 0))),
    ],
    outro="Three reusable props in your library. Next chapter gives the whole station real materials.",
)


# ---------------------------------------------------------------------------
# Chapter 5 - Materials
# ---------------------------------------------------------------------------

def _mat_of(s, key):
    return H.material(_obj(s, key))


def _set_mat(M, key, name, color, rough=0.5, metal=0.0):
    o = M.get(key)
    if o is None:
        return None
    m = M.mat(name, color, rough, metal)
    H.assign_material(o, m)
    return m


def b_floor_tiles(M):
    m = _set_mat(M, "platform", "Floor Tiles", (0.55, 0.55, 0.52), 0.45)
    t = m.node_tree
    if not H.nodes_of(t, 'ShaderNodeTexBrick'):
        b = t.nodes.new('ShaderNodeTexBrick')
        b.location = (-450, 300)
        b.offset = 0.0
        b.inputs["Color1"].default_value = (0.62, 0.62, 0.6, 1)
        b.inputs["Color2"].default_value = (0.5, 0.5, 0.48, 1)
        b.inputs["Mortar"].default_value = (0.2, 0.2, 0.2, 1)
        b.inputs["Scale"].default_value = 8.0
        t.links.new(b.outputs["Color"], H.principled(m).inputs["Base Color"])


def chk_floor_tiles(s):
    m = _mat_of(s, "platform")
    return bool(m and m.node_tree and H.upstream_has(m.node_tree, H.principled(m), 'ShaderNodeTexBrick'))


def b_wall_tiles(M):
    _set_mat(M, "panel", "Ceramic Tiles", (0.92, 0.93, 0.9), 0.15)


def chk_wall_tiles(s):
    p = H.principled(_mat_of(s, "panel"))
    if p is None:
        return False
    c = p.inputs["Base Color"].default_value
    return p.inputs["Roughness"].default_value <= 0.3 and sum(c[:3]) / 3 > 0.6


def b_column_paint(M):
    _set_mat(M, "column", "Column Paint", (0.05, 0.22, 0.14), 0.4)


def chk_column_paint(s):
    m = _mat_of(s, "column")
    return bool(m and m not in (_mat_of(s, "panel"), _mat_of(s, "platform")))


def b_strip_paint(M):
    _set_mat(M, "strip", "Safety Yellow", (0.95, 0.7, 0.02), 0.5)


def chk_strip_yellow(s):
    m = _mat_of(s, "strip")
    if not m:
        return False
    r, g, b = H.base_color(m)
    return r > 0.6 and g > 0.4 and b < 0.3


def b_steel(M):
    m = _set_mat(M, "rail1", "Rail Steel", (0.6, 0.6, 0.62), 0.35, 1.0)
    if M.get("rail2") is not None:
        H.assign_material(M.get("rail2"), m)


def chk_steel(s):
    a, b = _mat_of(s, "rail1"), _mat_of(s, "rail2")
    p = H.principled(a)
    return bool(a and a == b and p and p.inputs["Metallic"].default_value >= 0.9)


def b_concrete(M):
    m = M.mat("Concrete", (0.42, 0.41, 0.39), 0.85)
    t = m.node_tree
    p = H.principled(m)
    if not H.nodes_of(t, 'ShaderNodeTexNoise'):
        n = t.nodes.new('ShaderNodeTexNoise')
        n.location = (-650, 0)
        n.inputs["Scale"].default_value = 12.0
        bump = t.nodes.new('ShaderNodeBump')
        bump.location = (-300, -250)
        bump.inputs["Strength"].default_value = 0.15
        t.links.new(n.outputs["Fac"], bump.inputs["Height"])
        t.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    for k in ("trackbed", "sleeper", "backwall", "tunnelwall", "ceiling", "endwall"):
        if M.get(k) is not None:
            H.assign_material(M.get(k), m)


def chk_concrete(s):
    m = _mat_of(s, "trackbed")
    if not m or not m.node_tree:
        return False
    p = H.principled(m)
    return H.upstream_has(m.node_tree, p, 'ShaderNodeTexNoise') and p.inputs["Roughness"].default_value >= 0.6 \
        and _mat_of(s, "sleeper") == m


def b_grime(M):
    m = M.get("platform") and H.material(M.get("platform"))
    if m is None:
        return
    t = m.node_tree
    p = H.principled(m)
    if H.nodes_of(t, 'ShaderNodeAmbientOcclusion'):
        return
    brick = H.first(H.nodes_of(t, 'ShaderNodeTexBrick'))
    ao = t.nodes.new('ShaderNodeAmbientOcclusion')
    ao.location = (-650, -100)
    ramp = t.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-450, -100)
    ramp.color_ramp.elements[0].position = 0.4
    ramp.color_ramp.elements[0].color = (0.25, 0.2, 0.15, 1)
    mix = t.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.location = (-200, 200)
    ins = [i for i in mix.inputs if i.enabled]   # Factor, A, B
    ins[0].default_value = 1.0
    t.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    if brick:
        t.links.new(brick.outputs["Color"], ins[1])
    t.links.new(ramp.outputs["Color"], ins[2])
    out = next(o for o in mix.outputs if o.enabled)
    t.links.new(out, p.inputs["Base Color"])


def chk_grime(s):
    m = _mat_of(s, "platform")
    return bool(m and m.node_tree and H.upstream_has(m.node_tree, H.principled(m), 'ShaderNodeAmbientOcclusion'))


L_MATERIALS = Lesson(
    "subway_5_materials", "Subway 5 · Surfaces & Grime", 4,
    """Materials sell the location. You'll give the station tiled floors, glossy ceramic walls, painted
columns, steel rails and rough concrete - then add grime that collects in corners using Ambient Occlusion,
the trick that makes CG look lived-in.""",
    track=TRACK, project=PROJECT, chapter=5, minutes=25, workspace="Shading", ref_offset=(0, 22, 0),
    ref_label_z=7.0,
    goals=["Brick Texture as floor tiles", "Glossy vs rough surfaces", "Metals", "Link Materials (Ctrl L)",
           "Procedural concrete with bump", "Ambient-occlusion grime"],
    steps=[
        Step("Material Preview", "Press Z > Material Preview so you can see materials as you make them. The "
             "Shading workspace tab gives you a Shader Editor too.", _shading_is('MATERIAL'),
             keys="Z > Material Preview", interactive=True, solve=_set_shading('MATERIAL')),
        step("Floor tiles", """Select the Platform and give it a New material called 'Floor Tiles'. In the Shader
Editor add Shift+A > Texture > Brick Texture and wire its Color into Base Color. Set Offset to 0 (square
grid, not bricks), Scale about 8, and pick two similar greys plus a dark mortar.""",
             chk_floor_tiles, b_floor_tiles, keys="Shift A > Texture > Brick Texture"),
        step("Ceramic wall tiles", """Select the Wall Panel and make a 'Ceramic Tiles' material: an off-white Base
Color and Roughness about 0.15 for that glazed shine. All twelve array copies update at once.""",
             chk_wall_tiles, b_wall_tiles),
        step("Painted columns", "Give the Column a 'Column Paint' material - a deep green or the colour of your "
             "favourite transit line, Roughness 0.4.", chk_column_paint, b_column_paint),
        step("Safety yellow", "Give the Safety Strip a strong yellow material.", chk_strip_yellow, b_strip_paint),
        step("Steel rails", """Give Rail L a 'Rail Steel' material: Metallic 1, Roughness 0.35, light grey. Then
select Rail R, Shift+click Rail L (active) and Ctrl+L > Link Materials to copy it across.""",
             chk_steel, b_steel, keys="Ctrl L > Link Materials"),
        step("Concrete everywhere else", """Make a 'Concrete' material for the Track Bed: grey, Roughness 0.85, with
a Noise Texture (Scale 12) → Bump (Strength 0.15) → Normal for a rough surface. Link it (Ctrl+L) to the
sleepers, walls, ceiling and end wall.""",
             chk_concrete, b_concrete, keys="Shift A > Noise Texture · Bump · Ctrl L > Link Materials"),
        step("Grime in the corners", """Back on 'Floor Tiles': add Input > Ambient Occlusion, Converter > Color
Ramp and Color > Mix Color (set to Multiply). Wire AO 'AO' → Ramp → Mix B, Brick Color → Mix A, and Mix
Result → Base Color. Darken the ramp's left stop to a dirty brown: corners and edges now look grimy.""",
             chk_grime, b_grime, keys="Shift A > Ambient Occlusion · Color Ramp · Mix Color (Multiply)",
             tip="AO looks best in Cycles. The same trick with a Noise mask gives patchy dirt."),
    ],
    outro="The station has believable surfaces. Next: light it so it feels underground.",
)


# ---------------------------------------------------------------------------
# Chapter 6 - Lighting
# ---------------------------------------------------------------------------

def _world_bg(s):
    w = s.scene.world
    return H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground')) if w and w.node_tree else None


def chk_dark_world(s):
    bg = _world_bg(s)
    if not bg:
        return False
    c = bg.inputs["Color"].default_value
    return max(c[:3]) * bg.inputs["Strength"].default_value <= 0.02


def solve_dark_world(s):
    bg = _world_bg(s)
    bg.inputs["Color"].default_value = (0.01, 0.01, 0.012, 1)
    bg.inputs["Strength"].default_value = 1.0


def b_ceiling_lights(M):
    src = M.get("fixture")
    if isinstance(M, RefMaker):
        o = M.R.mesh("lights", H.bm_cube, loc=(-9, 1.0, 5.44), scale=(0.6, 0.1, 0.04))
        _apply_scale(o)
        mat = H.material(src) if src else None
        if mat:
            H.assign_material(o, mat)
    else:
        o = src.copy()
        M.s.scene.collection.objects.link(o)
        M.to_coll(o)
        o.location = (-9, 1.0, 5.44)
        o.name = "Ceiling Lights"
        if o.asset_data is not None:
            o.asset_clear()       # a copy of an asset is a plain scene object
        M.s.bind("lights", o)
    m = o.modifiers.new("Array", 'ARRAY')
    m.count = 6
    m.use_relative_offset = False
    m.use_constant_offset = True
    m.constant_offset_displace = (3.6, 0, 0)


def chk_ceiling_lights(s):
    for o in H.user_objects(s, 'MESH'):
        m = H.mod(o, 'ARRAY')
        if m and m.count >= 4 and _emission(o) >= 3 and o.matrix_world.translation.z > 4.5 \
                and 0 <= o.matrix_world.translation.y <= 4:
            s.bind("lights", o)
            return True
    return False


def _strip_light(s):
    for o in H.user_objects(s, 'LIGHT'):
        d = o.data
        if d.type == 'AREA' and d.shape in {'RECTANGLE', 'ELLIPSE'} and max(d.size, d.size_y) >= 15 \
                and o.matrix_world.translation.z > 4.5:
            return o
    return None


def solve_strip_light(s):
    ld = bpy.data.lights.new("Platform Strip", 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = 20, 0.4
    ld.energy = 500
    o = bpy.data.objects.new("Platform Strip", ld)
    s.scene.collection.objects.link(o)
    LearnerMaker(s, s.data.get("coll")).to_coll(o)
    o.location = (0, 1.0, 5.3)
    s.bind("striplight", o)


def chk_cool(s):
    o = _strip_light(s)
    if not o:
        return False
    d = o.data
    if getattr(d, "use_temperature", False):
        return d.temperature >= 4500
    return d.color[2] > d.color[0] + 0.03


def solve_cool(s):
    d = _strip_light(s).data
    if hasattr(d, "use_temperature"):
        d.use_temperature = True
        d.temperature = 5500
    d.color = (0.85, 0.92, 1.0)


def chk_signal(s):
    for o in H.user_objects(s, 'LIGHT'):
        c = o.data.color
        if c[0] > 0.7 and c[1] < 0.35 and abs(o.matrix_world.translation.x) > 9 and o.matrix_world.translation.y < 0:
            return True
    return False


def solve_signal(s):
    ld = bpy.data.lights.new("Signal", 'POINT')
    ld.color = (1.0, 0.08, 0.05)
    ld.energy = 60
    ld.shadow_soft_size = 0.05
    o = bpy.data.objects.new("Signal", ld)
    s.scene.collection.objects.link(o)
    LearnerMaker(s, s.data.get("coll")).to_coll(o)
    o.location = (11.5, -3.6, 3.0)


def chk_haze(s):
    w = s.scene.world
    if not w or not w.node_tree:
        return False
    out = H.first(H.nodes_of(w.node_tree, 'ShaderNodeOutputWorld'))
    vol = out.inputs["Volume"] if out else None
    if not vol or not vol.is_linked:
        return False
    n = vol.links[0].from_node
    d = n.inputs.get("Density")
    return d is None or 0.0005 <= d.default_value <= 0.1


def solve_haze(s):
    t = s.scene.world.node_tree
    out = H.first(H.nodes_of(t, 'ShaderNodeOutputWorld'))
    v = H.first(H.nodes_of(t, 'ShaderNodeVolumePrincipled')) or t.nodes.new('ShaderNodeVolumePrincipled')
    v.location = (0, -250)
    v.inputs["Density"].default_value = 0.01
    t.links.new(v.outputs[0], out.inputs["Volume"])


def chk_look(s):
    v = s.scene.view_settings
    return v.view_transform in {'AgX', 'Filmic'} and "Contrast" in v.look


def solve_look(s):
    v = s.scene.view_settings
    v.view_transform = 'AgX'
    try:
        v.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass


L_LIGHT = Lesson(
    "subway_6_lighting", "Subway 6 · Underground Lighting", 4,
    """Underground spaces are lit only by what's built into them. You'll kill the daylight, line the ceiling
with glowing fixtures, add a long strip light for the platform, a red signal deep in the tunnel and a touch
of haze - then set the colour management for a cinematic look.""",
    track=TRACK, project=PROJECT, chapter=6, minutes=25, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["Rendered view & Cycles", "Motivated lighting", "Emissive meshes vs lights",
           "Area-light strips", "Colour temperature", "Volumetric haze", "AgX & looks"],
    steps=[
        Step("A Lighting collection", "New collection 'Lighting', make it active - lights and fixtures go here.",
             chk_coll_active("Lighting"), solve=solve_coll("Lighting")),
        Step("Switch to Cycles", """Render properties > Render Engine: Cycles (and Device: GPU Compute if you have
a GPU). Cycles lets glowing meshes light the scene, which this chapter relies on. Press Z > Rendered to watch.""",
             lambda s: s.scene.render.engine == 'CYCLES', menu="Properties > Render > Render Engine",
             solve=lambda s: setattr(s.scene.render, "engine", 'CYCLES')),
        Step("No daylight underground", "In World properties set the Color to almost black (or Strength 0).",
             chk_dark_world, menu="Properties > World > Color / Strength", solve=solve_dark_world),
        step("Ceiling fixtures", """Shift+D the Light Fixture prop and type its new Location in the sidebar: X -9,
Y 1, Z 5.44 - just under the ceiling, above the platform edge where passengers wait. Press M and move it to the Lighting collection, rename it 'Ceiling
Lights', and right-click it in the Outliner > Clear Asset (copies of assets stay marked otherwise). Add an
Array: Constant Offset X 3.6, Count 6 - a row of glowing tubes along the platform.""",
             chk_ceiling_lights, b_ceiling_lights, keys="Shift D · N > Item > Location",
             menu="Add Modifier > Array > Constant Offset"),
        Step("A strip light for the platform", """Emissive tubes look right but light the scene slowly. Add an
Area light: Shape Rectangle, Size X 20, Size Y 0.4, Power 500 W, at X 0, Y 1, Z 5.3 (it shines down).""",
             lambda s: _strip_light(s) is not None, keys="Shift A > Light > Area",
             menu="Light properties > Shape / Size / Power", solve=solve_strip_light),
        Step("Fluorescent colour", """Fluorescent tubes are cool white. In the strip light's properties enable
Temperature and set about 5500 K (or pick a faintly blue Color).""",
             chk_cool, menu="Light properties > Temperature", solve=solve_cool),
        Step("A red signal", """Add a Point light with a red Color, Power ~60 W, at X 11.5, Y -3.6, Z 3 - a signal
lamp in the tunnel mouth. Small coloured accents lead the eye through a scene.""",
             chk_signal, keys="Shift A > Light > Point", solve=solve_signal),
        Step("Haze", """In World properties > Volume, click the socket button and choose Principled Volume. Set
Density to about 0.01. Light now scatters through the air: visible beams and depth fading.""",
             chk_haze, menu="World > Volume > Principled Volume > Density", solve=solve_haze,
             tip="Volumes are expensive: keep density tiny. 0.002-0.02 is plenty for a large interior."),
        Step("Colour management", """Render properties > Color Management: View Transform AgX, Look 'Medium High
Contrast'. AgX handles bright lights gracefully; the look adds punch.""",
             chk_look, menu="Render > Color Management > View / Look", solve=solve_look),
    ],
    outro="The station now has mood. Next: dress it with your prop library.",
)


# ---------------------------------------------------------------------------
# Chapter 7 - Set dressing
# ---------------------------------------------------------------------------

def _bench_like(s, o):
    b = _bench(s)
    if b is None or o.type != 'MESH':
        return False
    return o.data == b.data or H.counts(o) == H.counts(b)


def _benches_on_platform(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o is _bench(s) or not _bench_like(s, o):
            continue
        mn, mx = H.bounds(o)
        if abs(mn.z - 1.0) < 0.08 and 0.2 < (mn.y + mx.y) / 2 < 3.9 and -12 < (mn.x + mx.x) / 2 < 12:
            out.append(o)
    return out


def _signs_on_wall(s):
    sign = _obj(s, "board")
    out = []
    for o in H.user_objects(s, 'MESH'):
        if sign is None or o is sign or o.type != 'MESH':
            continue
        if not (o.data == sign.data or H.counts(o) == H.counts(sign)):
            continue
        mn, mx = H.bounds(o)
        if (mn.y + mx.y) / 2 > 3.5 and 2.0 < (mn.z + mx.z) / 2 < 5.0:
            out.append(o)
    return out


def b_benches(M):
    src = M.get("bench") if isinstance(M, LearnerMaker) else M.get("seat")
    for i, loc in enumerate(BENCH_SPOTS):
        if isinstance(M, RefMaker):
            o = M.R.add(f"bench{i}", src.data, loc=loc)
        else:
            o = bpy.data.objects.new("Bench", src.data)
            M.s.scene.collection.objects.link(o)
            M.to_coll(o)
            o.location = loc


def b_signs(M):
    src = M.get("board")
    for i, loc in enumerate(SIGN_SPOTS):
        if isinstance(M, RefMaker):
            M.R.add(f"sign{i}", src.data, loc=loc)
        else:
            o = bpy.data.objects.new("Sign", src.data)
            M.s.scene.collection.objects.link(o)
            M.to_coll(o)
            o.location = loc


def _person_gone(s):
    p = _obj(s, "person")
    return p is None or not p.visible_get(view_layer=s.view_layer)


def _no_loose(s):
    return not any(o.type == 'MESH' and not H.is_ref(o) for o in s.scene.collection.objects)


def _solve_dressing(s):
    p = _obj(s, "person")
    if p is not None:
        p.hide_set(True)
        p.hide_render = True
    loose = [o for o in s.scene.collection.objects if o.type == 'MESH' and not H.is_ref(o)]
    if loose:
        coll = ensure_coll(s, "Dressing", activate=False)
        for o in loose:
            s.scene.collection.objects.unlink(o)
            coll.objects.link(o)


def _open_assets(s):
    win = s.window
    if not win:
        return
    a = next((a for a in win.screen.areas if a.type == 'DOPESHEET_EDITOR'), None)
    if a:
        a.ui_type = 'ASSETS'


L_DRESSING = Lesson(
    "subway_7_dressing", "Subway 7 · Set Dressing", 4,
    """Set dressing is placing props so a space tells a story. You'll open the Asset Browser, drag your bench
and sign assets into the station (they snap onto surfaces), and tidy the scene like a production file.""",
    track=TRACK, project=PROJECT, chapter=7, minutes=20, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["The Asset Browser", "Drag-and-drop placement with surface snapping", "Linked duplicates (Alt D)",
           "Rhythm and spacing", "A tidy production file"],
    steps=[
        Step("A Dressing collection", "New collection 'Dressing', make it active.", chk_coll_active("Dressing"),
             solve=solve_coll("Dressing")),
        Step("Open the Asset Browser", """Change the Timeline at the bottom into an Asset Browser (editor-type menu,
top-left of the Timeline) and enlarge it a little. In its left column pick 'Current File' - your three props
are there.""",
             lambda s: H.any_area(ui_type='ASSETS') is not None, interactive=True, solve=_open_assets),
        step("Benches between the columns", """Drag the Bench from the Asset Browser onto the platform, near the back
wall, between columns. Repeat for at least three benches (e.g. X -6, 0 and 6, Y 3.3). They land on the
surface under the mouse; nudge with G.""",
             lambda s: len(_benches_on_platform(s)) >= 3, b_benches, keys="Drag from Asset Browser · G",
             tip="Alt+D duplicates share one mesh: edit one bench and all of them change."),
        step("Signs on the wall", """Drag the Sign onto the back wall twice, around Z 3.2 so people can read it over
the crowd (e.g. X -3 and X 9).""",
             lambda s: len(_signs_on_wall(s)) >= 2, b_signs, keys="Drag from Asset Browser"),
        Step("Challenge: production-ready", """Finish the dressing. Round markers are checked for you; the box is
your call.""",
             checklist=[("At least 3 benches on the platform", lambda s: len(_benches_on_platform(s)) >= 3),
                        ("At least 2 signs on the back wall", lambda s: len(_signs_on_wall(s)) >= 2),
                        ("The Scale Person is hidden or deleted", _person_gone),
                        ("No loose meshes in the Scene Collection (everything in a collection)", _no_loose),
                        ("Look through the camera: nothing floats or sinks into the floor", None)],
             solve=_solve_dressing),
    ],
    outro="The station feels inhabited. Final chapter: the hero shot.",
)


# ---------------------------------------------------------------------------
# Chapter 8 - Camera, render & composite
# ---------------------------------------------------------------------------

def chk_wide(s):
    return _cam(s) is not None and _cam(s).data.lens <= 28


def chk_level(s):
    """Level (rotation X 90, Y 0) and reframed with lens shift instead of tilting."""
    c = _cam(s)
    return c is not None and abs(c.rotation_euler.x - math.radians(90)) < math.radians(2) \
        and abs(c.rotation_euler.y) < math.radians(1) and 0.02 <= abs(c.data.shift_y) <= 0.4


def solve_level(s):
    c = _cam(s)
    c.rotation_euler.x = math.radians(90)
    c.rotation_euler.y = 0
    c.data.shift_y = 0.1


def chk_dof(s):
    c = _cam(s)
    d = c.data.dof if c else None
    return bool(d and d.use_dof and d.focus_object is not None and d.aperture_fstop <= 5.6)


def solve_dof(s):
    d = _cam(s).data.dof
    d.use_dof = True
    benches = _benches_on_platform(s)
    d.focus_object = benches[0] if benches else _obj(s, "column")
    d.aperture_fstop = 2.8


def chk_output(s):
    r = s.scene.render
    c = getattr(s.scene, "cycles", None)
    ok = r.resolution_x == 1920 and r.resolution_y == 1080 and r.resolution_percentage == 100
    if r.engine == 'CYCLES' and c:
        ok = ok and c.samples <= 512 and c.use_denoising
    return ok


def solve_output(s):
    r = s.scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    c = getattr(s.scene, "cycles", None)
    if c:
        c.samples = 256
        c.use_denoising = True


def chk_lens_fx(s):
    t = _ctree(s)
    if not t or not _c_feeds(s, 'CompositorNodeLensdist'):
        return False
    n = H.first(H.nodes_of(t, 'CompositorNodeLensdist'))
    d = n.inputs.get("Dispersion")
    return d is not None and d.default_value > 0


def solve_lens_fx(s):
    n = _insert(s, 'CompositorNodeLensdist', (250, 0))
    n.inputs["Dispersion"].default_value = 0.02


L_RENDER = Lesson(
    "subway_8_render", "Subway 8 · The Hero Shot", 4,
    """Time for the portfolio image. You'll compose a classic one-point-perspective platform shot with a
wide lens and level camera, use composition guides, add shallow focus, set the output, and finish in the
compositor with glow and subtle lens fringing.""",
    track=TRACK, project=PROJECT, chapter=8, minutes=20, ref_offset=(0, 22, 0), ref_label_z=7.0,
    goals=["Wide lenses for interiors", "Level cameras & shift instead of tilt", "Rule of thirds",
           "Depth of field", "Output settings", "Glare & lens distortion"],
    steps=[
        Step("A wide lens", "Select the camera; in Camera properties set Focal Length to 24 mm. Interiors need "
             "wide lenses to show the space.", chk_wide, menu="Camera properties > Lens > Focal Length",
             solve=lambda s: setattr(_cam(s).data, "lens", 24)),
        Step("Keep it level", """Vertical lines should stay vertical. Make sure the camera's Rotation is X 90, Y 0
(only Z turns it). Then reframe up a little with Camera > Shift Y instead of tilting: set it to 0.1. Shift moves
the frame without bending the verticals, like an architectural photographer's lens.""",
             chk_level, menu="N > Item > Rotation · Camera > Shift Y", solve=solve_level),
        Step("Composition guides", "Camera properties > Viewport Display > Composition Guides: tick Thirds. In "
             "camera view (Numpad 0), place the vanishing point or a bench near a third line.",
             lambda s: _cam(s) is not None and _cam(s).data.show_composition_thirds,
             menu="Camera > Viewport Display > Composition Guides > Thirds",
             solve=lambda s: setattr(_cam(s).data, "show_composition_thirds", True)),
        Step("Focus on a bench", """Enable Depth of Field, Focus on Object: one of the benches, F-Stop 2.8. The far
end of the platform softens, pulling the eye to your focus.""",
             chk_dof, menu="Camera > Depth of Field", solve=solve_dof),
        Step("Output settings", """Output properties: 1920 × 1080 at 100%. Render properties: Max Samples 256 with
Denoise on.""", chk_output, menu="Output > Format · Render > Sampling", solve=solve_output),
        Step("Glow on the lights", """In the Compositing workspace click New, then add a Glare node (Type: Fog Glow
or Bloom) between Render Layers and the output.""",
             chk_glare_type, menu="Compositor > New · Shift A > Filter > Glare",
             solve=lambda s: (solve_new_comp(s), solve_glare_type(s))),
        Step("Lens fringing", """Add Shift+A > Transform > Lens Distortion after the Glare and set Dispersion to
about 0.02 for a hint of real-lens colour fringing at the edges. Subtle!""",
             chk_lens_fx, keys="Shift A > Lens Distortion", solve=solve_lens_fx),
        Step("Render it", """Press F12. When it finishes, Image > Save As - that's a portfolio piece. Compare it with
the reference, and save the .blend.""",
             lambda s: bool(bpy.data.images.get("Render Result") and bpy.data.images["Render Result"].has_data),
             keys="F12 · Shift Alt S", interactive=True,
             solve=lambda s: bpy.ops.render.render('INVOKE_DEFAULT')),
    ],
    outro="You built a complete environment: blockout, kit, track, props, materials, lighting, dressing and a "
          "finished render. That's the real production pipeline. Try a variation - a different line colour, an "
          "abandoned station, a train arriving - using the same file.",
)


LESSONS = [L_BLOCKOUT, L_KIT, L_TRACK, L_PROPS, L_MATERIALS, L_LIGHT, L_DRESSING, L_RENDER]
