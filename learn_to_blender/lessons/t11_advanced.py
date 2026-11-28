"""Track 11 - Advanced & Expert Modeling."""

from ._common import *
from .t02_modeling import on_learner, on_ref, chk_subsurf, solve_subsurf
from .t03_modifiers import _apply_scale, mod_order, solve_mod, ref_mod, _auto_smooth

TRACK = "Advanced & Expert Modeling"


# ---------------------------------------------------------------------------
# 11.1 Hard-surface workflow
# ---------------------------------------------------------------------------

def _setup_hs(s):
    c = default_scene(s)
    c.name = "Panel"
    s.bind("panel", c)


def _panel(s):
    return s.obj("panel", 'MESH')


def chk_base(s):
    p = _panel(s)
    if not p:
        return False
    sz = H.size(p)
    return all(abs(x - 1) < 1e-4 for x in p.scale) and sz.x >= 3.5 and sz.z <= 1.0


def solve_base(s):
    p = _panel(s)
    H.set_mode(s, p, 'OBJECT')
    if all(abs(x - 1) < 1e-4 for x in p.scale) and H.size(p).x < 3.5:
        p.scale = (2, 1, 0.3)
    _apply_scale(p)


def _cutter_pred(s, kind):
    def p(o):
        if o == _panel(s):
            return False
        v = H.counts(o)[0]
        if kind == 'box' and v != 8:
            return False
        if kind == 'cyl' and v < 12:
            return False
        mn, mx = H.bounds(o)
        # it must poke through the panel's top surface (z = 0.3)
        return mn.z < 0.3 < mx.z
    return p


def chk_slot_cutter(s):
    return bool(s.bind("slot", new_mesh_in_step(s, pred=_cutter_pred(s, 'box'))))


def solve_slot_cutter(s):
    ob = add_mesh(s, "SlotCutter", H.bm_cube, loc=(-0.6, 0, 0.3))
    ob.scale = (1.0, 0.12, 0.15)
    _apply_scale(ob)
    s.bind("slot", ob)


def _bools(s):
    return H.mods(_panel(s), 'BOOLEAN')


def chk_slot_bool(s):
    return any(m.operation == 'DIFFERENCE' and m.object == s.obj("slot") for m in _bools(s))


def solve_slot_bool(s):
    p = _panel(s)
    H.set_mode(s, p, 'OBJECT')
    m = p.modifiers.new("Slot", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = s.obj("slot")
    m.solver = 'EXACT'


def chk_hole(s):
    o = s.obj("hole") if s.roles.get("hole") else None
    if o is None:
        o = new_mesh_in_step(s, pred=_cutter_pred(s, 'cyl'))
        s.bind("hole", o)
    if o is None:
        return False
    return any(m.object == o and m.operation == 'DIFFERENCE' for m in _bools(s)) and o.display_type in {'WIRE', 'BOUNDS'}


def solve_hole(s):
    ob = add_mesh(s, "HoleCutter", H.bm_cylinder, loc=(1.3, 0, 0.3), radius=0.25, depth=0.6, segments=32)
    ob.display_type = 'WIRE'
    s.bind("hole", ob)
    p = _panel(s)
    m = p.modifiers.new("Hole", 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = ob


def chk_bevel(s):
    p = _panel(s)
    b = H.mod(p, 'BEVEL')
    if not b or b.limit_method != 'ANGLE' or b.segments < 2:
        return False
    names = [m.type for m in p.modifiers]
    last_bool = max(i for i, n in enumerate(names) if n == 'BOOLEAN') if 'BOOLEAN' in names else -1
    return names.index('BEVEL') > last_bool


def chk_wn(s):
    p = _panel(s)
    if not p or not H.mod(p, 'WEIGHTED_NORMAL'):
        return False
    names = [m.type for m in p.modifiers]
    return names.index('WEIGHTED_NORMAL') > names.index('BEVEL') if 'BEVEL' in names else True


def solve_wn(s):
    p = _panel(s)
    m = H.mod(p, 'WEIGHTED_NORMAL') or p.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    m.keep_sharp = True
    # keep it below the bevel, but above any Smooth by Angle modifier
    names = [x.type for x in p.modifiers]
    idx = names.index('WEIGHTED_NORMAL')
    target = names.index('BEVEL') + 1 if 'BEVEL' in names else idx
    if idx < target:
        p.modifiers.move(idx, target - 1 if target > idx else target)


def _ref_panel(R):
    o = R.mesh("panel", H.bm_cube, scale=(2, 1, 0.3))
    _apply_scale(o)
    R.paint("panel", R.mat("metal", (0.55, 0.57, 0.6), 0.35, 1.0))


def _ref_slot(R):
    o = R.mesh("slot", H.bm_cube, loc=(-0.6, 0, 0.3), scale=(1.0, 0.12, 0.15))
    _apply_scale(o)
    R.hide("slot")
    m = R.obj("panel").modifiers.new("Slot", 'BOOLEAN')
    m.operation, m.object = 'DIFFERENCE', o


def _ref_hole(R):
    o = R.mesh("hole", H.bm_cylinder, loc=(1.3, 0, 0.3), radius=0.25, depth=0.6, segments=32)
    R.hide("hole")
    m = R.obj("panel").modifiers.new("Hole", 'BOOLEAN')
    m.operation, m.object = 'DIFFERENCE', o


L_HS = Lesson(
    "adv_hardsurface", "Hard-Surface Workflow", 4,
    """Professional hard-surface modeling is mostly non-destructive: a simple base, boolean cutters, an
angle-limited bevel that rounds every cut edge, then shading fixes with Auto Smooth and Weighted Normals.
You'll build a machined metal panel with a slot and a hole.""",
    track=TRACK, minutes=15, setup=_setup_hs, ref_offset=(0, 4, 0), ref_label_z=1.4,
    goals=["Applied scale for consistent bevels", "Boolean cutters", "Bevel limit by Angle",
           "Modifier order", "Auto Smooth", "Weighted Normal"],
    steps=[
        Step("Block the base", "Scale the cube into a slab: S X 2, then S Z 0.3, then Ctrl+A > Scale.",
             chk_base, keys="S X 2 · S Z 0.3 · Ctrl A > Scale", solve=solve_base, ref=_ref_panel),
        Step("Slot cutter", """Add a cube and shape it into a long thin bar (about 2 × 0.24 × 0.3) that pokes
through the TOP surface of the panel (top is at Z 0.3), on the left half. Apply its scale.""",
             chk_slot_cutter, keys="Shift A > Cube · S · G · Ctrl A", solve=solve_slot_cutter),
        Step("Cut the slot", """Select the panel, add a Boolean modifier (Difference) with the bar as Object.
Then select the bar and set Object Properties > Viewport Display > Display As: Wire.

Pro shortcut: the free 'Bool Tool' extension does this with Ctrl+Numpad -.""",
             lambda s: chk_slot_bool(s) and s.obj("slot").display_type in {'WIRE', 'BOUNDS'},
             menu="Add Modifier > Generate > Boolean", solve=lambda s: (solve_slot_bool(s),
                                                                         setattr(s.obj("slot"), "display_type", 'WIRE')),
             ref=_ref_slot),
        Step("A round hole", """Add a Cylinder (radius 0.25), place it through the right part of the panel, set it
to display as Wire, and add a second Boolean on the panel with the cylinder as its Object.""",
             chk_hole, keys="Shift A > Cylinder", solve=solve_hole, ref=_ref_hole),
        Step("Bevel everything - by angle", """Add a Bevel modifier BELOW both booleans: Amount 0.03, Segments
3, Limit Method: Angle (30°). Every sharp edge, including the new cut edges, gets a small realistic bevel -
real objects never have perfectly sharp edges.""",
             chk_bevel, menu="Add Modifier > Generate > Bevel > Limit Method: Angle",
             solve=solve_mod("panel", 'BEVEL', width=0.03, segments=3, limit_method='ANGLE'),
             ref=ref_mod("panel", 'BEVEL', width=0.03, segments=3, limit_method='ANGLE')),
        Step("Auto Smooth", "Right-click > Shade Auto Smooth on the panel.",
             lambda s: H.has_smooth_by_angle(_panel(s)) or H.is_smooth(_panel(s)),
             menu="Object > Shade Auto Smooth", solve=lambda s: _auto_smooth(s, _panel(s)),
             ref=lambda R: H.shade_smooth(R.obj("panel"))),
        Step("Weighted Normals", """Big flat faces next to bevels can still show dark gradients. Add a Weighted
Normal modifier below the Bevel (tick Keep Sharp): it makes large faces' normals dominate so flat areas
shade perfectly flat.""",
             chk_wn, menu="Add Modifier > Normals > Weighted Normal", solve=solve_wn,
             ref=ref_mod("panel", 'WEIGHTED_NORMAL', keep_sharp=True),
             tip="Alternatively the Bevel modifier's Shading > Harden Normals option does the same job."),
        Step("Iterate freely", """Move or scale the cutters - the slot and hole update live, with bevels. That's
the power of keeping it non-destructive. When finished, you could apply the modifiers (Ctrl+A over each)
for export, but keep a copy of the live version."""),
    ],
    outro="Base + cutters + angle bevel + normals fixes is the modern hard-surface pipeline.",
)


# ---------------------------------------------------------------------------
# 11.2 Subdivision control: creases and support loops
# ---------------------------------------------------------------------------

def _setup_sub(s):
    c = default_scene(s)
    c.name = "Block"
    s.bind("block", c)


def _block(s):
    return s.obj("block", 'MESH')


def _creased(ob):
    if ob.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(ob.data)
        lay = bm.edges.layers.float.get("crease_edge")
        return sum(1 for e in bm.edges if lay and e[lay] > 0.9)
    a = ob.data.attributes.get("crease_edge")
    if not a:
        return 0
    vals = [0.0] * len(a.data)
    a.data.foreach_get("value", vals)
    return sum(1 for v in vals if v > 0.9)


def b_crease_top(bm):
    lay = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    for e in bm.edges:
        if all(v.co.z > 0.99 for v in e.verts):
            e[lay] = 1.0


def b_support_loop(bm):
    edges = [e for e in bm.edges if abs((e.verts[1].co - e.verts[0].co).normalized().z) > 0.99]
    res = bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if -0.95 < v.co.z < 0.95:
            v.co.z = -0.85


def chk_support(s):
    b = _block(s)
    if not b:
        return False
    with H.read_bm(b) as bm:
        return len(bm.verts) >= s.snap.get("verts", 8) + 4 and any(-0.97 < v.co.z < -0.55 for v in bm.verts)


def _snap_v(s):
    if _block(s):
        s.snap["verts"] = H.counts(_block(s))[0]


def _stats_on(s):
    _, sp, _ = H.view3d(s)
    return bool(sp and sp.overlay.show_stats)


L_SUB = Lesson(
    "adv_subd_control", "Subdivision Control: Creases & Support Loops", 4,
    """Subdivision surfaces round everything. Controlling WHERE they stay sharp is the core skill of
subdivision modeling. Compare the two tools: edge creases (a weight on edges) and support loops (extra
geometry next to an edge).""",
    track=TRACK, minutes=10, setup=_setup_sub, ref_offset=(4, 0, 0),
    goals=["Subdivision as a blob", "Edge crease (Shift E)", "Support loops", "Statistics overlay",
           "Good topology habits"],
    steps=[
        Step("Subdivide the cube", "Select the cube and press Ctrl+2. It becomes a rounded blob.",
             chk_subsurf("block", 2), keys="Ctrl 2", solve=solve_subsurf("block", 2),
             ref=lambda R: (R.mesh("block", H.bm_cube), H.add_mod(R.obj("block"), 'SUBSURF', levels=2))),
        Step("Crease the top edges", """Tab into Edit Mode, edge mode (2), and select the four edges around the
top face (click one, Shift+click the others - or select the top face in face mode then switch to edge mode).
Press Shift+E, type 1, Enter. The top becomes sharp; creased edges are drawn magenta.""",
             lambda s: _block(s) and _creased(_block(s)) >= 4, keys="Tab · 2 · Shift Click · Shift E 1",
             solve=on_learner("block", b_crease_top), ref=on_ref("block", b_crease_top)),
        Step("Support loop at the bottom", """Now keep the bottom crisp the 'real geometry' way: Ctrl+R over a
vertical edge, click, then slide the new loop down close to the bottom edge and click. The closer the loop,
the tighter the corner.""",
             chk_support, keys="Ctrl R · click · slide · click", enter=_snap_v,
             solve=on_learner("block", b_support_loop), ref=on_ref("block", b_support_loop)),
        Step("Turn on statistics", "Viewport header > Overlays dropdown (two overlapping circles) > tick "
             "Statistics. Vertex/face counts appear in the top-left - keep an eye on them as models grow.",
             _stats_on, menu="Overlays > Statistics", interactive=True,
             solve=lambda s: setattr(H.view3d(s)[1].overlay, "show_stats", True)),
        Step("Creases vs loops", """• Creases: no extra geometry, quick to change, but exported meshes and some
engines ignore them.
• Support loops: real geometry, predictable everywhere (games, sculpting, other apps), but heavier and slower
to edit.
• Bevel modifier with Harden Normals is a third route for hard objects."""),
        Step("Topology habits", """• Use quads (4-sided faces) on anything that will subdivide or deform.
• Avoid long thin triangles and n-gons (5+ sides) on curved areas - they pinch.
• Poles (vertices with 3 or 5+ edges) are fine on flat areas, risky on curves.
• Select > Select All by Trait > Faces by Sides finds n-gons; Alt+J converts triangles to quads.
• Edge flow should follow the form (and, for characters, the muscles)."""),
    ],
    outro="Mastering where geometry goes - topology - is what separates intermediate from expert modelers.",
)


# ---------------------------------------------------------------------------
# 11.3 Retopology
# ---------------------------------------------------------------------------

def _blob_bm(bm):
    H.bm_icosphere(bm, radius=1.0, subdiv=5)
    for v in bm.verts:
        c = v.co
        n = 0.12 * math.sin(c.x * 4) * math.cos(c.y * 3) + 0.08 * math.sin(c.z * 5 + c.x * 2)
        v.co = c * (1 + n)


def _setup_retopo(s):
    default_scene(s, cube=False)
    hp = add_mesh(s, "HighPoly", _blob_bm, loc=(0, 0, 1.2), select=False)
    H.shade_smooth(hp)
    H.assign_material(hp, H.new_material("Clay", (0.75, 0.6, 0.5), 0.6))
    s.bind("high", hp)


def _low(s):
    return s.obj("low", 'MESH')


def chk_low(s):
    o = new_mesh_in_step(s, verts=4)
    return bool(s.bind("low", o))


def solve_low(s):
    op(s, bpy.ops.mesh.primitive_plane_add, size=0.6, location=(0, -1.3, 1.2))
    o = H.active(s)
    o.rotation_euler = (math.radians(90), 0, 0)
    o.name = "LowPoly"
    s.bind("low", o)


def chk_snap(s):
    ts = s.scene.tool_settings
    return ts.use_snap and bool({'FACE_PROJECT', 'FACE_NEAREST'} & set(ts.snap_elements))


def solve_snap(s):
    ts = s.scene.tool_settings
    ts.use_snap = True
    ts.snap_elements = {'FACE_PROJECT'}
    try:
        ts.use_snap_project = True
    except AttributeError:
        pass


def chk_shrink(s):
    m = H.mod(_low(s), 'SHRINKWRAP')
    return bool(m and m.target == s.obj("high") and mod_order("low", 'MIRROR', 'SHRINKWRAP')(s))


def solve_shrink(s):
    lo = _low(s)
    m = H.mod(lo, 'SHRINKWRAP') or lo.modifiers.new("Shrinkwrap", 'SHRINKWRAP')
    m.target = s.obj("high")
    m.wrap_method = 'PROJECT'
    m.use_negative_direction = True
    m.wrap_mode = 'ABOVE_SURFACE'
    m.offset = 0.01


def chk_mirror_clip(s):
    lo = _low(s)
    m = H.mod(lo, 'MIRROR')
    if not (m and m.use_clip):
        return False
    return H.mod(lo, 'SHRINKWRAP') is None or mod_order("low", 'MIRROR', 'SHRINKWRAP')(s)


def solve_mirror_clip(s):
    lo = _low(s)
    m = H.mod(lo, 'MIRROR') or lo.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    idx = list(lo.modifiers).index(m)
    lo.modifiers.move(idx, 0)


def l_grow(bm):
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    for v in bm.verts:
        v.co.x *= 2.5
        v.co.y *= 2.5


L_RETOPO = Lesson(
    "adv_retopo", "Retopology Basics", 5,
    """Sculpts and scans have millions of messy triangles. Retopology rebuilds a clean, light, quad mesh on
top of them - needed for animation, games and UVs. You'll set up the classic retopo toolkit: face-projected
snapping, In Front display, Mirror with clipping and Shrinkwrap.""",
    track=TRACK, minutes=15, setup=_setup_retopo,
    goals=["Face Project snapping", "In Front display", "Mirror with clipping", "Shrinkwrap",
           "Extruding a patch over a surface", "Poly Build tool"],
    steps=[
        Step("A starting plane", """Add a Plane (Shift+A), rotate it R X 90 to face the front, scale it small and
place it just in front of the blob's surface (around Y -1.3, Z 1.2).""",
             chk_low, keys="Shift A > Plane · R X 90 · S · G", solve=solve_low),
        Step("See it through the sculpt", "Object Properties > Viewport Display > tick In Front, so the new "
             "mesh is always drawn over the high-poly.",
             lambda s: _low(s) and _low(s).show_in_front, menu="Object Properties > Viewport Display > In Front",
             solve=lambda s: setattr(_low(s), "show_in_front", True)),
        Step("Snap to the surface", """Enable snapping (Shift+Tab). In the snapping dropdown set Snap To: Face
Project and tick 'Project Individual Elements' (Snap Target for each moved vertex). Now every vertex you move
sticks to the high-poly surface.""",
             chk_snap, keys="Shift Tab", menu="Header > Snapping > Face Project", solve=solve_snap),
        Step("Mirror with clipping", """Add a Mirror modifier to the plane and tick Clipping, so vertices on the
centre line stay there - you only retopologise half. Put it FIRST in the stack.""",
             chk_mirror_clip, menu="Add Modifier > Mirror > Clipping", solve=solve_mirror_clip),
        Step("Shrinkwrap", """Add a Shrinkwrap modifier below Mirror with Target: HighPoly. It pulls the whole
low-poly onto the surface, even between vertices.""",
             chk_shrink, menu="Add Modifier > Deform > Shrinkwrap", solve=solve_shrink),
        Step("Grow the patch", """Tab into Edit Mode. Select an edge on the border and Extrude (E) - with Face
Project snapping the new edge crawls along the surface. Build a patch of quads that follows the blob's form.
(Show Me subdivides your plane instead.)""",
             lambda s: _low(s) and H.counts(_low(s))[0] >= 20, keys="Tab · 2 · E (repeat)",
             solve=on_learner("low", l_grow),
             hint="Ctrl+Right-click extrudes towards the mouse. Keep faces evenly sized and square-ish."),
        Step("The Poly Build tool", """In Edit Mode, the toolbar's Poly Build tool is made for this:
• Ctrl+click adds a vertex/face from the selected edge
• Shift+click deletes
• drag a vertex to move it (snapped)

For huge jobs, Blender's Remesh modifier (Quad mode) or the QuadriFlow remesher (Object Data > Remesh >
QuadriFlow) give an automatic starting point. Finally Multires' Reshape / Data Transfer can project details
back onto the clean mesh."""),
    ],
    outro="Retopology is patient work, but it turns a sculpt into a production asset.",
)


LESSONS = [L_HS, L_SUB, L_RETOPO]
