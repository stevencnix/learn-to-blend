"""Track 9 - Curves & Procedural: Screw modifier, text & curves, Geometry Nodes."""

from ._common import *
from .t02_modeling import chk_subsurf, solve_subsurf, chk_smooth, solve_smooth
from .t03_modifiers import chk_mod, solve_mod, ref_mod, mod_order

TRACK = "Curves & Procedural"

PROFILE = [(0.0, 0.0), (0.55, 0.0), (0.56, 0.04), (0.08, 0.1), (0.05, 0.9), (0.2, 1.05), (0.45, 1.3),
           (0.55, 1.75), (0.5, 2.3)]


def _profile_bm(bm):
    vs = [bm.verts.new((x, 0, z)) for x, z in PROFILE]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))


# ---------------------------------------------------------------------------
# 9.1 Screw modifier - a wine glass
# ---------------------------------------------------------------------------

def _glass(s):
    return s.obj("glass", 'MESH')


def chk_plane(s):
    return bool(s.bind("glass", new_mesh_in_step(s, verts=4)))


def solve_plane(s):
    op(s, bpy.ops.mesh.primitive_plane_add, size=1)
    s.bind("glass", H.active(s))


def chk_single(s):
    g = _glass(s)
    return g and H.counts(g) == (1, 0, 0)


def solve_single(s):
    g = _glass(s)
    with H.edit_bm(s, g) as bm:
        bmesh.ops.pointmerge(bm, verts=bm.verts[:], merge_co=(0, 0, 0))


def chk_profile(s):
    g = _glass(s)
    if not g:
        return False
    v, e, f = H.counts(g)
    if v < 7 or f > 0 or e < v - 1:
        return False
    mn, mx = H.bounds(g, world=False)
    return (mx.x - mn.x) > 0.3 and (mx.z - mn.z) > 1.2


def solve_profile(s):
    g = _glass(s)
    with H.edit_bm(s, g) as bm:
        bmesh.ops.delete(bm, geom=bm.verts[:], context='VERTS')
        _profile_bm(bm)


def chk_screw(s):
    m = H.mod(_glass(s), 'SCREW')
    return bool(m and m.axis == 'Z' and abs(m.angle) > 6.2)


def chk_steps(s):
    m = H.mod(_glass(s), 'SCREW')
    return bool(m and m.steps >= 32 and m.render_steps >= 32 and m.use_merge_vertices)


def chk_glass_mat(s):
    p = H.principled(H.material(_glass(s)))
    return bool(p and p.inputs["Transmission Weight"].default_value > 0.9 and p.inputs["Roughness"].default_value < 0.15)


def solve_glass_mat(s):
    g = _glass(s)
    if H.material(g) is None:
        H.assign_material(g, H.new_material("Glass", (1, 1, 1), 0.0))
    p = H.principled(H.material(g))
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.0
    p.inputs["IOR"].default_value = 1.45


def _ref_profile(R):
    R.mesh("glass", _profile_bm)


def _ref_glass_mat(R):
    m = R.mat("glass", (0.9, 0.95, 1.0), 0.0)
    p = H.principled(m)
    p.inputs["Transmission Weight"].default_value = 1.0
    R.paint("glass", m)


L_GLASS = Lesson(
    "proc_screw", "Lathe a Wine Glass (Screw)", 3,
    """Many objects are 'turned' - glasses, vases, bottles, chess pieces. Draw half the silhouette as a line
of vertices and the Screw modifier spins it into a solid, like a lathe. Then Solidify, smooth and make it
glass.""",
    track=TRACK, minutes=12, setup=lambda s: default_scene(s, cube=False), ref_offset=(2.5, 0, 0),
    ref_label_z=2.8,
    goals=["Merge to a single vertex", "Extrude vertices to draw a profile", "Screw modifier",
           "Merge & steps", "Solidify + Subdivision", "Glass material"],
    steps=[
        Step("Add a plane", "Shift+A > Mesh > Plane. We only want one of its vertices.",
             chk_plane, keys="Shift A > Plane", solve=solve_plane),
        Step("Collapse to one vertex", "Tab into Edit Mode, A to select all, then M > At Center. Four vertices "
             "become one, at the origin.", chk_single, keys="Tab · A · M > At Center", solve=solve_single),
        Step("Draw the profile", """Go to Front view (Numpad 1). In vertex mode, with the vertex selected,
hold Ctrl and Right-click to the right to extrude a new vertex there; keep Ctrl+Right-clicking to trace HALF
the outline of a wine glass: foot, thin stem, then the bowl curving up and out. Use the reference for
proportions (about 2.3 m tall).

E then moving works too.""",
             chk_profile, keys="Numpad 1 · Ctrl Right Click (repeat)", solve=solve_profile, ref=_ref_profile,
             hint="Start at the centre of the foot, go outwards, back in to the stem, up, and out to the rim."),
        Step("Screw modifier", """Tab out. Add Modifier > Generate > Screw. The line spins 360° around Z into a
glass shape.""",
             chk_screw, menu="Add Modifier > Generate > Screw", solve=solve_mod("glass", 'SCREW', axis='Z'),
             ref=ref_mod("glass", 'SCREW', axis='Z')),
        Step("Clean it up", """In the Screw modifier raise Steps Viewport and Render to 32 for roundness, and
tick 'Merge' so the vertices on the axis are welded together (no hole at the centre).""",
             chk_steps, solve=solve_mod("glass", 'SCREW', steps=32, render_steps=32, use_merge_vertices=True),
             ref=ref_mod("glass", 'SCREW', steps=32, render_steps=32, use_merge_vertices=True)),
        Step("Give it thickness", "Add a Solidify modifier below the Screw: Thickness 0.02.",
             lambda s: mod_order("glass", 'SCREW', 'SOLIDIFY')(s),
             menu="Add Modifier > Generate > Solidify", solve=solve_mod("glass", 'SOLIDIFY', thickness=0.02),
             ref=ref_mod("glass", 'SOLIDIFY', thickness=0.02)),
        Step("Smooth it", """Press Ctrl+2 for a Subdivision Surface modifier. For smooth shading tick 'Smooth
Shading' inside the Screw modifier - right-click > Shade Smooth does nothing here, because the original mesh
is just a line with no faces.""",
             lambda s: chk_subsurf("glass", 1)(s) and H.mod(_glass(s), 'SCREW').use_smooth_shade,
             keys="Ctrl 2 · Screw > Smooth Shading",
             solve=lambda s: (solve_subsurf("glass", 2)(s), solve_mod("glass", 'SCREW', use_smooth_shade=True)(s)),
             ref=lambda R: (ref_mod("glass", 'SUBSURF', levels=2)(R),
                            ref_mod("glass", 'SCREW', use_smooth_shade=True)(R))),
        Step("Make it glass", """New material: Transmission Weight 1, Roughness 0, IOR 1.45. Glass looks best
in Rendered view with Cycles (or EEVEE with Raytracing enabled in Render properties).""",
             chk_glass_mat, menu="Material > Transmission > Weight", solve=solve_glass_mat, ref=_ref_glass_mat),
        Step("Edit the profile live", """Tab into Edit Mode and move a profile vertex - the glass updates
instantly because the Screw modifier is still live. Try making a vase or a bottle the same way.""",
             keys="Tab · G"),
    ],
    outro="Lathe modeling is one of the fastest techniques there is - perfect for props.",
)


# ---------------------------------------------------------------------------
# 9.2 Text and curves
# ---------------------------------------------------------------------------

def _text(s):
    return s.obj("text")


def chk_text_added(s):
    return bool(s.bind("text", new_in_step(s, 'FONT')))


def solve_text_added(s):
    op(s, bpy.ops.object.text_add, location=(0, 0, 0))
    s.bind("text", H.active(s))


def chk_text_edited(s):
    t = _text(s)
    return bool(t and t.type == 'FONT' and t.mode == 'OBJECT' and t.data.body.strip() and t.data.body != "Text")


def solve_text_edited(s):
    t = _text(s)
    H.set_mode(s, t, 'OBJECT')
    t.data.body = "Hello Blender"


def chk_pipe(s):
    o = new_in_step(s, 'CURVE')
    if o:
        s.bind("pipe", o)
    p = s.obj("pipe", 'CURVE')
    return bool(p and p.data.bevel_depth >= 0.03)


def solve_pipe(s):
    if s.obj("pipe", 'CURVE') is None or s.obj("pipe", 'CURVE') == _text(s):
        op(s, bpy.ops.curve.primitive_bezier_curve_add, location=(0, -2, 0))
        s.bind("pipe", H.active(s))
    s.obj("pipe").data.bevel_depth = 0.1


def _curve_hash(c):
    return tuple(round(x, 3) for sp in c.data.splines for p in sp.bezier_points for x in (*p.co, *p.handle_left))


def _snap_curve(s):
    p = s.obj("pipe", 'CURVE')
    if p:
        s.snap["chash"] = _curve_hash(p)


def chk_curve_edit(s):
    p = s.obj("pipe", 'CURVE')
    return bool(p and _curve_hash(p) != s.snap.get("chash"))


def solve_curve_edit(s):
    p = s.obj("pipe", 'CURVE')
    bp = p.data.splines[0].bezier_points[-1]
    bp.co.z += 1.0
    bp.handle_left.z += 1.0
    bp.handle_right.z += 1.0


def chk_converted(s):
    t = _text(s)
    if t is not None and t.type == 'MESH':
        return True
    return any(o.type == 'MESH' and o.name.startswith("Text") for o in H.new_objects(s))


def solve_convert(s):
    t = _text(s)
    H.make_active(s, t)
    op(s, bpy.ops.object.convert, target='MESH')


L_TEXT = Lesson(
    "proc_text_curves", "Text & Curves", 2,
    """Text and curve objects are resolution-independent shapes that turn into 3D with a couple of
settings. You'll make 3D lettering, a bendy pipe from a Bezier curve and convert text to a mesh for
further modeling.""",
    track=TRACK, minutes=10, setup=lambda s: default_scene(s, cube=False),
    goals=["Text objects", "Extrude & bevel", "Alignment", "Bezier curves & handles", "Curve bevel (pipes)",
           "Convert to mesh"],
    steps=[
        Step("Add text", "Shift+A > Text. View it from the top (Numpad 7).", chk_text_added,
             keys="Shift A > Text · Numpad 7", solve=solve_text_added),
        Step("Type your own text", """Tab into edit mode, Backspace the word 'Text' and type something (your
name?). Tab to finish. Text Edit Mode works like a tiny word processor: Ctrl+A selects all, arrows move.""",
             chk_text_edited, keys="Tab · Backspace · type · Tab", solve=solve_text_edited),
        Step("Make it 3D", """Open the Object Data tab (the 'a' icon) > Geometry: set Extrude 0.1 for depth
and under Bevel set Depth 0.02 for rounded edges.""",
             lambda s: _text(s) and _text(s).type == 'FONT' and _text(s).data.extrude >= 0.05 and _text(s).data.bevel_depth > 0.0,
             menu="Properties > Text (a) > Geometry > Extrude · Bevel > Depth",
             solve=lambda s: (setattr(_text(s).data, "extrude", 0.1), setattr(_text(s).data, "bevel_depth", 0.02))),
        Step("Centre it", "In Paragraph > Alignment set Horizontal to Center. Fonts can be changed in the "
             "Font panel (load any .ttf/.otf).",
             lambda s: _text(s) and _text(s).type == 'FONT' and _text(s).data.align_x == 'CENTER',
             menu="Text properties > Paragraph > Alignment",
             solve=lambda s: setattr(_text(s).data, "align_x", 'CENTER')),
        Step("A pipe from a curve", """Shift+A > Curve > Bezier, move it below the text (G Y -2). In its Object
Data tab (curve icon) > Geometry > Bevel set Depth to 0.1: the curve becomes a round pipe.""",
             chk_pipe, keys="Shift A > Curve > Bezier", menu="Curve properties > Geometry > Bevel > Depth",
             solve=solve_pipe),
        Step("Shape the curve", """Tab into Edit Mode on the curve. Each control point has two handles: click a
point or a handle and move it (G) to bend the pipe. E extrudes a new point from an end; V changes handle
types.""",
             chk_curve_edit, keys="Tab · click point/handle · G · E · V", enter=_snap_curve,
             solve=solve_curve_edit),
        Step("Convert text to mesh", """Tab out, select the text and use Object > Convert > Mesh. It's now
regular geometry you can model - but no longer editable as text, so keep a copy if you might change the
wording.""",
             chk_converted, menu="Object > Convert > Mesh", solve=solve_convert),
    ],
    outro="Curves are great for cables, pipes, handles and logos. Taper and Bevel objects take them further.",
)


# ---------------------------------------------------------------------------
# 9.3 Geometry Nodes - scatter rocks
# ---------------------------------------------------------------------------

def _setup_scatter(s):
    ensure_world(s, (0.1, 0.12, 0.15))
    set_engine(s)
    add_light(s, "Sun", 'SUN', 3, loc=(0, 0, 8), rot=(0.7, 0.2, 0.3))
    add_camera(s, loc=(12, -12, 8), rot=(1.1, 0, 0.785))
    ground = add_mesh(s, "Ground", H.bm_plane, size=10, subdiv=9)
    H.assign_material(ground, H.new_material("Grass", (0.2, 0.4, 0.12), 0.9))
    rock = add_mesh(s, "Rock", H.bm_icosphere, loc=(8, 0, 0.5), radius=0.4, subdiv=1, select=False)
    rock.scale = (1.0, 0.8, 0.6)
    H.assign_material(rock, H.new_material("Rock", (0.4, 0.38, 0.35), 0.8))
    s.bind("ground", ground)
    s.bind("rock", rock)
    H.make_active(s, ground)


def _gn(s):
    m = H.mod(s.obj("ground"), 'NODES')
    return m.node_group if m else None


def _out_node(t):
    return H.first(H.nodes_of(t, 'NodeGroupOutput'))


def _in_node(t):
    return H.first(H.nodes_of(t, 'NodeGroupInput'))


def _feeds_output(s, idname):
    t = _gn(s)
    return bool(t and H.upstream_has(t, _out_node(t), idname, depth=12))


def _gnode(t, idname, loc):
    n = H.first(H.nodes_of(t, idname))
    if n is None:
        n = t.nodes.new(idname)
        n.location = loc
    return n


def _enabled_out(n, name=None):
    return next(o for o in n.outputs if o.enabled and (name is None or o.name == name))


def solve_new_gn(s):
    g = s.obj("ground")
    H.set_mode(s, g, 'OBJECT')
    m = H.mod(g, 'NODES') or g.modifiers.new("GeometryNodes", 'NODES')
    if m.node_group is None:
        t = bpy.data.node_groups.new("Scatter", 'GeometryNodeTree')
        t.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        t.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        i = t.nodes.new('NodeGroupInput')
        o = t.nodes.new('NodeGroupOutput')
        i.location, o.location = (-600, 0), (600, 0)
        t.links.new(i.outputs[0], o.inputs[0])
        m.node_group = t


def _build_upto(s, stage):
    """Construct the scatter tree up to `stage` (1 distribute, 2 instance, 3 join, 4 scale, 5 rot)."""
    solve_new_gn(s)
    t = _gn(s)
    i, o = _in_node(t), _out_node(t)
    d = _gnode(t, 'GeometryNodeDistributePointsOnFaces', (-350, 0))
    t.links.new(i.outputs[0], d.inputs["Mesh"])
    last = d.outputs["Points"]
    if stage >= 2:
        p = _gnode(t, 'GeometryNodeInstanceOnPoints', (-100, 0))
        info = _gnode(t, 'GeometryNodeObjectInfo', (-350, -250))
        info.inputs["Object"].default_value = s.obj("rock")
        info.inputs["As Instance"].default_value = True
        t.links.new(d.outputs["Points"], p.inputs["Points"])
        t.links.new(info.outputs["Geometry"], p.inputs["Instance"])
        last = p.outputs["Instances"]
    if stage >= 3:
        j = _gnode(t, 'GeometryNodeJoinGeometry', (250, 0))
        t.links.new(last, j.inputs[0])
        t.links.new(i.outputs[0], j.inputs[0])
        last = j.outputs[0]
    if stage >= 4:
        r = _gnode(t, 'FunctionNodeRandomValue', (-350, -450))
        r.data_type = 'FLOAT'
        ins = [x for x in r.inputs if x.enabled]
        ins[0].default_value, ins[1].default_value = 0.3, 1.2
        t.links.new(_enabled_out(r), p.inputs["Scale"])
    if stage >= 5:
        rr = [n for n in H.nodes_of(t, 'FunctionNodeRandomValue') if n.data_type == 'FLOAT_VECTOR']
        rr = rr[0] if rr else t.nodes.new('FunctionNodeRandomValue')
        rr.data_type = 'FLOAT_VECTOR'
        rr.location = (-350, -650)
        ins = [x for x in rr.inputs if x.enabled]
        ins[0].default_value = (0, 0, 0)
        ins[1].default_value = (6.283, 6.283, 6.283)
        t.links.new(_enabled_out(rr), p.inputs["Rotation"])
    t.links.new(last, o.inputs[0])


def chk_instances(s):
    t = _gn(s)
    if not t:
        return False
    for n in H.nodes_of(t, 'GeometryNodeInstanceOnPoints'):
        inst = n.inputs["Instance"]
        if inst.is_linked and _feeds_output(s, 'GeometryNodeInstanceOnPoints'):
            return True
    return False


def chk_join(s):
    t = _gn(s)
    if not t or not _feeds_output(s, 'GeometryNodeJoinGeometry'):
        return False
    j = H.first(H.nodes_of(t, 'GeometryNodeJoinGeometry'))
    srcs = {l.from_node.bl_idname for l in j.inputs[0].links}
    return 'NodeGroupInput' in srcs and len(j.inputs[0].links) >= 2


def chk_link_to(sock):
    def chk(s):
        t = _gn(s)
        return bool(t and any(l.to_node.bl_idname == 'GeometryNodeInstanceOnPoints' and l.to_socket.name == sock
                              for l in t.links))
    return chk


def chk_density(s):
    t = _gn(s)
    d = H.first(H.nodes_of(t, 'GeometryNodeDistributePointsOnFaces')) if t else None
    return bool(d and (d.inputs["Density"].is_linked or abs(d.inputs["Density"].default_value - 10) > 0.01
                       or d.inputs["Seed"].default_value != 0))


def chk_exposed(s):
    t = _gn(s)
    if not t:
        return False
    ins = [i for i in t.interface.items_tree if getattr(i, "in_out", None) == 'INPUT' and i.socket_type != 'NodeSocketGeometry']
    return len(ins) >= 1


def solve_expose(s):
    _build_upto(s, 5)
    t = _gn(s)
    if not chk_exposed(s):
        t.interface.new_socket("Density", in_out='INPUT', socket_type='NodeSocketFloat')
    d = H.first(H.nodes_of(t, 'GeometryNodeDistributePointsOnFaces'))
    i = _in_node(t)
    sock = next(x for x in i.outputs if x.name == "Density")
    t.links.new(sock, d.inputs["Density"])


def _ref_scatter(R):
    g = R.mesh("ground", H.bm_plane, size=10, subdiv=9)
    R.paint("ground", R.mat("grass", (0.2, 0.4, 0.12), 0.9))
    rock = R.mesh("rock", H.bm_icosphere, loc=(0, 0, -50), radius=0.4, subdiv=1)
    rock.scale = (1.0, 0.8, 0.6)
    rock.hide_viewport = True
    R.paint("rock", R.mat("rock", (0.4, 0.38, 0.35), 0.8))
    t = bpy.data.node_groups.new("REF Scatter", 'GeometryNodeTree')
    t.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, o = t.nodes.new('NodeGroupInput'), t.nodes.new('NodeGroupOutput')
    d = t.nodes.new('GeometryNodeDistributePointsOnFaces')
    d.inputs["Density"].default_value = 2.0
    p = t.nodes.new('GeometryNodeInstanceOnPoints')
    info = t.nodes.new('GeometryNodeObjectInfo')
    info.inputs["Object"].default_value = rock
    info.inputs["As Instance"].default_value = True
    info.transform_space = 'ORIGINAL'
    j = t.nodes.new('GeometryNodeJoinGeometry')
    r = t.nodes.new('FunctionNodeRandomValue')
    ins = [x for x in r.inputs if x.enabled]
    ins[0].default_value, ins[1].default_value = 0.3, 1.2
    rr = t.nodes.new('FunctionNodeRandomValue')
    rr.data_type = 'FLOAT_VECTOR'
    ins = [x for x in rr.inputs if x.enabled]
    ins[1].default_value = (6.283, 6.283, 6.283)
    t.links.new(i.outputs[0], d.inputs["Mesh"])
    t.links.new(d.outputs["Points"], p.inputs["Points"])
    t.links.new(info.outputs["Geometry"], p.inputs["Instance"])
    t.links.new(_enabled_out(r), p.inputs["Scale"])
    t.links.new(_enabled_out(rr), p.inputs["Rotation"])
    t.links.new(p.outputs["Instances"], j.inputs[0])
    t.links.new(i.outputs[0], j.inputs[0])
    t.links.new(j.outputs[0], o.inputs[0])
    m = g.modifiers.new("GeometryNodes", 'NODES')
    m.node_group = t


L_GN = Lesson(
    "proc_geonodes", "Geometry Nodes: Scatter Rocks", 4,
    """Geometry Nodes build and change geometry with a node graph - procedurally, so every parameter stays
editable. You'll scatter randomly sized and rotated rocks over the ground, then expose a parameter to the
modifier panel like a real tool.""",
    track=TRACK, minutes=18, setup=_setup_scatter, workspace="Geometry Nodes", ref_offset=(12, 0, 0),
    ref_label_z=2.0,
    goals=["Geometry Nodes workspace & modifier", "Distribute Points on Faces", "Instance on Points",
           "Object Info", "Join Geometry", "Random Value fields", "Group inputs"],
    steps=[
        Step("Open Geometry Nodes", "Click the 'Geometry Nodes' workspace tab. The ground plane should be "
             "selected.", lambda s: H.any_area(ui_type='GeometryNodeTree') is not None, interactive=True,
             solve=lambda s: bpy.ops.ltb.workspace(name="Geometry Nodes"), ref=_ref_scatter),
        Step("New node tree", """In the Geometry Node Editor header click New. A Geometry Nodes modifier is added
to the ground, with Group Input → Group Output: geometry in, geometry out, unchanged.""",
             lambda s: _gn(s) is not None, menu="Node editor header > New", solve=solve_new_gn),
        Step("Distribute points", """Shift+A > Point > Distribute Points on Faces (or search 'distribute'). Drop
it ON the link between Group Input and Group Output - it auto-connects. The ground disappears and you see
points scattered over where it was.""",
             lambda s: _feeds_output(s, 'GeometryNodeDistributePointsOnFaces'),
             keys="Shift A > Point > Distribute Points on Faces", solve=lambda s: _build_upto(s, 1)),
        Step("Instance rocks on the points", """Add Shift+A > Instances > Instance on Points after the distribute
node (drop it on the link). Then drag the 'Rock' object from the Outliner INTO the node editor - that makes an
Object Info node. Wire its Geometry → Instance on Points 'Instance'. Rocks everywhere!""",
             chk_instances, keys="Shift A > Instances > Instance on Points · drag Rock from Outliner",
             solve=lambda s: _build_upto(s, 2),
             hint="Any geometry works as the instance - try an Ico Sphere node (Shift+A > Mesh > Primitives)."),
        Step("Bring the ground back", """Add Shift+A > Geometry > Join Geometry before the Group Output. Plug the
instances into it AND drag a second link from Group Input's Geometry into the same Join socket (it accepts
many). Now you have ground plus rocks.""",
             chk_join, keys="Shift A > Geometry > Join Geometry", solve=lambda s: _build_upto(s, 3)),
        Step("Random sizes", """Add Shift+A > Utilities > Random Value (Float). Set Min 0.3, Max 1.2 and wire
its Value into Instance on Points 'Scale'. Each rock gets its own size - a 'field' evaluated per point.""",
             chk_link_to("Scale"), keys="Shift A > Utilities > Random Value", solve=lambda s: _build_upto(s, 4)),
        Step("Random rotation", """Add another Random Value, switch its type to Vector, Max 6.28 on all axes
(6.28 radians = 360°), and wire it into 'Rotation'.""",
             chk_link_to("Rotation"), solve=lambda s: _build_upto(s, 5)),
        Step("Tune the density", "On Distribute Points on Faces lower Density to about 2 and try different "
             "Seed values for new random layouts.", chk_density,
             solve=lambda s: setattr(H.first(H.nodes_of(_gn(s), 'GeometryNodeDistributePointsOnFaces')).inputs["Density"],
                                     "default_value", 2.0)),
        Step("Expose it as a tool", """Drag from the Group Input node's empty socket (the hollow circle) to the
Density input. A 'Density' input appears on the modifier in the Properties editor - your node tree is now a
reusable tool anyone can tweak without opening the nodes.""",
             chk_exposed, keys="Drag from Group Input's empty socket", solve=solve_expose),
    ],
    outro="Scatter is the 'hello world' of Geometry Nodes. The same idea grows forests, cities and sprinkles "
          "on donuts.",
)


LESSONS = [L_TEXT, L_GLASS, L_GN]
