"""Detail Modeling - the techniques behind realistic, detailed models.

Standalone lessons: hard-surface panelling, greebles and kitbashing, a human base mesh, a vehicle
from blueprints, and cables & pipes. The builder functions here (panel, greebles, human skeleton,
hover car, cables) are also used by the Sci-Fi Hangar project, so Show Me results and reference
models match across lessons. Everything is original; the blueprints are drawn by code.
"""

import numpy as np
from mathutils import Matrix

from ._common import *
from .p01_subway import ensure_coll, in_coll

TRACK = "Year 2: Detail Modeling"


def _stage(s, cam, target, floor=10.0, energy=3.0, engine_name='BLENDER_EEVEE', world=(0.05, 0.05, 0.06)):
    ensure_world(s, world, 1.0)
    set_engine(s, engine_name)
    add_light(s, "Key", 'AREA', 150 * energy / 3, loc=(cam[0] * 0.6 - 2, cam[1] * 0.6, cam[2] + 2),
              rot=H.look_at((cam[0] * 0.6 - 2, cam[1] * 0.6, cam[2] + 2), target))
    add_light(s, "Rim", 'AREA', 120 * energy / 3, loc=(-cam[0], -cam[1], cam[2] + 1),
              rot=H.look_at((-cam[0], -cam[1], cam[2] + 1), target))
    add_camera(s, loc=cam, rot=H.look_at(cam, target))
    if floor:
        f = add_mesh(s, "Floor", H.bm_plane, size=floor, select=False)
        H.assign_material(f, bpy.data.materials.get("Detail Floor") or H.new_material("Detail Floor", (0.18, 0.18, 0.2), 0.6))


def metal(name, color, rough=0.35, metallic=1.0):
    return bpy.data.materials.get(name) or H.new_material(name, color, rough, metallic)


def emissive(name, color, strength):
    m = bpy.data.materials.get(name)
    if m is None:
        m = H.new_material(name, color, 0.3)
        p = H.principled(m)
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = strength
    return m


def glass(name="Canopy Glass"):
    m = bpy.data.materials.get(name)
    if m is None:
        m = H.new_material(name, (0.02, 0.03, 0.04), 0.03)
        p = H.principled(m)
        p.inputs["Coat Weight"].default_value = 1.0
    return m


# ===========================================================================
# D1 Hard-surface panelling
# ===========================================================================

PANEL = (2.0, 2.0, 0.4)
TOP = PANEL[2]


def panel_base(bm):
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * PANEL[0], v.co.y * PANEL[1], (v.co.z + 0.5) * PANEL[2]))


def _tops(bm, z, tol=0.004):
    return [f for f in bm.faces if f.normal.z > 0.9 and abs(f.calc_center_median().z - z) < tol]


def panel_cut(bm):
    H.loop_cut(bm, 'x', cuts=2)
    H.loop_cut(bm, 'y', cuts=2)


def panel_raise(bm):
    bmesh.ops.inset_individual(bm, faces=_tops(bm, TOP), thickness=0.02, depth=0.012)


def panel_hatch(bm):
    f = min(_tops(bm, TOP + 0.012), key=lambda f: f.calc_center_median().length)
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.1, depth=0.0)
    H.extrude_faces(bm, [f], (0, 0, 0.035))
    f = max(bm.faces, key=lambda f: (f.normal.z > 0.9, f.calc_center_median().z))
    bmesh.ops.inset_individual(bm, faces=[f], thickness=0.05, depth=0.0)
    H.extrude_faces(bm, [f], (0, 0, -0.025))      # sink a recess, leaving a flat rim


def panel_build(bm, upto=4):
    panel_base(bm)
    if upto >= 1:
        panel_cut(bm)
    if upto >= 2:
        panel_raise(bm)
    if upto >= 3:
        panel_hatch(bm)


def _setup_panel(s):
    _stage(s, cam=(2.4, -2.6, 2.2), target=(0, 0, 0.3), floor=8)
    o = add_mesh(s, "Hull Panel", panel_base)
    H.assign_material(o, metal("Hull Paint", (0.32, 0.35, 0.38), 0.45, 0.6))
    s.bind("panel", o)


def _panel(s):
    return s.obj("panel", 'MESH')


def _top_faces(o, z, tol=0.004):
    with H.read_bm(o) as bm:
        return len(_tops(bm, z, tol))


def chk_cut(s):
    o = _panel(s)
    return bool(o and _top_faces(o, TOP) >= 9)


def _edit(fn):
    def solve(s):
        o = _panel(s)
        with H.edit_bm(s, o) as bm:
            fn(bm)
        H.set_mode(s, o, 'OBJECT')
    return solve


def chk_raised(s):
    o = _panel(s)
    return bool(o and _top_faces(o, TOP + 0.012, 0.006) >= 8)


def chk_hatch(s):
    o = _panel(s)
    if not o:
        return False
    with H.read_bm(o) as bm:
        zs = [f.calc_center_median().z for f in bm.faces if f.normal.z > 0.9 and f.calc_center_median().length < 0.6]
    return bool(zs) and max(zs) > TOP + 0.035


def _bolt(s):
    p = _panel(s)
    for o in H.user_objects(s, 'MESH'):
        if o == p:
            continue
        mn, mx = H.bounds(o)
        if max(mx - mn) < 0.12:
            m = H.mod(o, 'MIRROR')
            if m and m.use_axis[0] and m.use_axis[1] and m.mirror_object == p:
                return o
    return None


def chk_bolts(s):
    return _bolt(s) is not None


def make_bolt(s, panel, loc):
    me = bpy.data.meshes.new("Bolt")
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.022, radius2=0.022, depth=0.016)
    bmesh.ops.translate(bm, vec=(0, 0, 0.008), verts=res["verts"])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Bolt", me)
    o.location = loc
    s.scene.collection.objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_axis = (True, True, False)
    m.mirror_object = panel
    H.assign_material(o, metal("Bolt Steel", (0.6, 0.6, 0.62), 0.3))
    return o


def solve_bolts(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_bolt(s, _panel(s), (0.9, 0.9, TOP + 0.012))


def chk_bevel(s):
    b = H.mod(_panel(s), 'BEVEL')
    return bool(b and b.limit_method == 'ANGLE' and 0.002 <= b.width <= 0.015 and b.segments >= 2)


def add_hs_modifiers(o, width=0.006):
    b = H.mod(o, 'BEVEL') or o.modifiers.new("Bevel", 'BEVEL')
    b.limit_method = 'ANGLE'
    b.width, b.segments = width, 3
    w = H.mod(o, 'WEIGHTED_NORMAL') or o.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    w.keep_sharp = True
    H.shade_smooth(o)


def solve_bevel(s):
    o = _panel(s)
    b = H.mod(o, 'BEVEL') or o.modifiers.new("Bevel", 'BEVEL')
    b.limit_method = 'ANGLE'
    b.width, b.segments = 0.006, 3


def chk_weighted(s):
    o = _panel(s)
    if not o:
        return False
    mods = list(o.modifiers)
    b, w = H.mod(o, 'BEVEL'), H.mod(o, 'WEIGHTED_NORMAL')
    return bool(b and w and mods.index(w) > mods.index(b) and H.is_smooth(o))


def solve_weighted(s):
    add_hs_modifiers(_panel(s))


def chk_two_tone(s):
    o = _panel(s)
    if not o or o.mode != 'OBJECT' or len(o.material_slots) < 2:
        return False
    hatch = [p for p in o.data.polygons if p.normal.z > 0.9 and p.center.z > TOP + 0.02]
    return bool(hatch) and all(p.material_index >= 1 for p in hatch)


def paint_hatch(o):
    if len(o.material_slots) < 2:
        o.data.materials.append(metal("Hazard Orange", (0.8, 0.28, 0.03), 0.4, 0.2))
    for p in o.data.polygons:
        if p.center.length < 0.62 and p.center.z > TOP + 0.005:
            p.material_index = 1


def solve_two_tone(s):
    o = _panel(s)
    H.set_mode(s, o, 'OBJECT')
    paint_hatch(o)


def _ref_panel(R):
    R.mesh("panel", panel_build, upto=3)
    o = R.obj("panel")
    o.data.materials.append(R.mat("hull", (0.32, 0.35, 0.38), 0.45, 0.6))
    paint_hatch(o)
    add_hs_modifiers(o)


L_PANEL = Lesson(
    "detail_panel", "Hard-Surface Detail: A Sci-Fi Hull Panel", 4,
    """Spaceships, robots and machines look real because of their surface detail: panel seams, raised
hatches, bolts, and edges that catch the light. You'll turn a plain slab into a detailed hull panel with
loop cuts, individual insets, a hatch, mirrored bolts, and the Bevel + Weighted Normal combination that
makes hard surfaces read as solid metal.""",
    track=TRACK, minutes=20, setup=_setup_panel, ref_offset=(2.6, 0, 0), ref_label_z=0.9,
    goals=["Big, medium and small detail", "Panel seams with individual insets", "Raised and recessed hatches",
           "Mirroring details around another object", "Angle-limited Bevel", "Weighted Normal shading"],
    steps=[
        Step("Cut it into panels", """Select the Hull Panel and Tab into Edit Mode. Ctrl+R over an edge that
runs along X, scroll to 2 cuts and click twice. Do the same along Y. The top is now a 3 x 3 grid, the
"big" level of detail.""",
             chk_cut, keys="Tab · Ctrl R (2 cuts) along X · Ctrl R (2 cuts) along Y", solve=_edit(panel_cut),
             ref=_ref_panel),
        Step("Panel seams", """Face select (3), select the 9 top faces, press I twice (individual), type 0.02,
then without clicking hold Ctrl and drag (or type in the Adjust panel: Depth 0.012). Each plate rises a
little and leaves a thin seam between plates.""",
             chk_raised, keys="3 · select top faces · I I 0.02 · Adjust panel: Depth 0.012", solve=_edit(panel_raise),
             hint="Easier: after I I 0.02, open the Adjust Last Operation panel and set Depth to 0.012."),
        Step("A hatch", """Select the middle plate. I 0.1 (inset), E 0.035 (raise it), then I 0.05 and E -0.025 to sink
a recess into it. That's medium detail: a raised hatch with a lip.""",
             chk_hatch, keys="Middle face · I 0.1 · E 0.035 · I 0.05 · E -0.025", solve=_edit(panel_hatch)),
        Step("Bolts in every corner", """Tab out. Add a Cylinder (Vertices 6, Radius 0.022, Depth 0.016) and place
it on one corner plate near (0.9, 0.9, 0.412). Add a Mirror modifier, tick X and Y, and set Mirror Object to
the Hull Panel. One bolt becomes four, mirrored around the panel's centre. That's small detail.""",
             chk_bolts, keys="Cylinder · 6 verts · G to a corner · Mirror: X + Y, Mirror Object: panel",
             solve=solve_bolts, mode='OBJECT'),
        Step("Catch the light", """Select the panel and add a Bevel modifier: Limit Method Angle, Amount 0.006 m,
Segments 3. Real edges are never razor sharp: a tiny bevel catches a highlight and makes the shape read
as solid metal.""",
             chk_bevel, menu="Add Modifier > Generate > Bevel · Angle · 0.006 · 3 segments", solve=solve_bevel),
        Step("Clean shading", """Right-click > Shade Smooth, then add a Weighted Normal modifier below the
Bevel (tick Keep Sharp). Smooth shading on flat faces normally looks blotchy. Weighted Normal makes big
faces flat again while keeping the bevels smooth.""",
             chk_weighted, menu="Shade Smooth · Add Modifier > Normals > Weighted Normal", solve=solve_weighted),
        Step("Two-tone paint", """Add a second material slot, a safety orange. In Edit Mode select the hatch's
faces (hover and press L to select linked, or box-select) and Assign. Colour blocking separates the parts
and tells the eye what's important.""",
             chk_two_tone, menu="Material + slot · Edit Mode: select hatch · Assign", solve=solve_two_tone),
        Step("Hard-surface rules", """• Big, medium, small: large plates, a few medium features, lots of tiny
details, with calm areas in between so the eye can rest
• Bevel everything a little. Nothing in real life has a perfect edge
• Details should look like they do something: hinges, access hatches, bolts, vents
• Keep scale consistent: bolts are centimetres, panels are metres"""),
    ],
    outro="Seams, a hatch, bolts and good shading: the hard-surface toolkit. Next: lots of small details at "
          "once, with greebles.",
)


# ===========================================================================
# D2 Greebles & kitbashing
# ===========================================================================

def greeble_vent(bm):
    """A vent box: base plate, raised housing with five slats. Origin at the base, facing +Z."""
    H.bm_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.36, 0.22, 0.06), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, 0.03), verts=bm.verts)
    for i in range(5):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.3, 0.025, 0.04), verts=r["verts"])
        bmesh.ops.translate(bm, vec=(0, -0.08 + i * 0.04, 0.08), verts=r["verts"])


def greeble_pipes(bm):
    """Three pipes lying side by side with end clamps."""
    for i, r in enumerate((0.035, 0.05, 0.035)):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r, depth=0.6)
        rot = Matrix.Rotation(math.radians(90), 4, 'Y')
        bmesh.ops.transform(bm, matrix=rot, verts=res["verts"])
        bmesh.ops.translate(bm, vec=(0, -0.1 + i * 0.1, r), verts=res["verts"])
    for x in (-0.25, 0.25):
        c = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.05, 0.32, 0.07), verts=c["verts"])
        bmesh.ops.translate(bm, vec=(x, 0, 0.035), verts=c["verts"])


def greeble_box(bm):
    """A junction box with a round dial and a small antenna."""
    c = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.2, 0.16, 0.12), verts=c["verts"])
    bmesh.ops.translate(bm, vec=(0, 0, 0.06), verts=c["verts"])
    d = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.04, radius2=0.04, depth=0.02)
    bmesh.ops.translate(bm, vec=(0.03, 0, 0.13), verts=d["verts"])
    a = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.006, radius2=0.004, depth=0.12)
    bmesh.ops.translate(bm, vec=(-0.07, 0.05, 0.18), verts=a["verts"])


GREEBLES = (("Greeble Vent", greeble_vent), ("Greeble Pipes", greeble_pipes), ("Greeble Box", greeble_box))


def make_greebles(s, coll, at=(0, 6, 0)):
    mat = metal("Greeble Metal", (0.22, 0.23, 0.25), 0.4, 0.8)
    out = []
    for i, (name, fn) in enumerate(GREEBLES):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        fn(bm)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        o.location = (at[0] + i * 1.0, at[1], at[2])
        coll.objects.link(o)
        me.materials.append(mat)
        out.append(o)
    return out


def hull_bm(bm):
    H.bm_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(6, 0.5, 3), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, 1.5), verts=bm.verts)


def _setup_greebles(s):
    _stage(s, cam=(3.5, -7.5, 2.4), target=(0, 0, 1.4), floor=14)
    o = add_mesh(s, "Hull Wall", hull_bm)
    H.assign_material(o, metal("Hull Paint", (0.32, 0.35, 0.38), 0.45, 0.6))
    s.bind("hull", o)


def _greebles(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if in_coll(o, "Greebles"):
            mn, mx = H.bounds(o)
            if max(mx - mn) < 0.9 and abs(o.matrix_world.translation.z - mn.z) < 0.03:
                out.append(o)
    return out


def chk_greeble_coll(s):
    from .p01_subway import chk_coll_active
    return chk_coll_active("Greebles")(s)


def chk_greebles(s):
    return len(_greebles(s)) >= 3


def solve_greebles(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_greebles(s, ensure_coll(s, "Greebles"))


def _ggroup(s):
    m = H.mod(s.obj("hull"), 'NODES')
    return m.node_group if m else None


def _gio(t):
    return H.first(H.nodes_of(t, 'NodeGroupInput')), H.first(H.nodes_of(t, 'NodeGroupOutput'))


def new_gn(o, name):
    m = H.mod(o, 'NODES') or o.modifiers.new(name, 'NODES')
    if m.node_group is None:
        g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        i, out = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        i.location, out.location = (-900, 0), (700, 0)
        g.links.new(i.outputs[0], out.inputs[0])
        m.node_group = g
    return m.node_group


def build_scatter(t, coll, density=None, dist_min=0.45, scale=(0.7, 1.3), aligned=True, seed=0):
    """Poisson-scatter the collection's pieces over the input mesh, aligned to the surface."""
    gi, go = _gio(t)
    d = H.node(t, 'GeometryNodeDistributePointsOnFaces', (-500, 100))
    d.distribute_method = 'POISSON'
    H.sock_in(d, "Distance Min").default_value = dist_min
    H.sock_in(d, "Density Max").default_value = density or 30.0
    H.sock_in(d, "Seed").default_value = seed
    ci = H.node(t, 'GeometryNodeCollectionInfo', (-500, -250))
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    iop = H.node(t, 'GeometryNodeInstanceOnPoints', (-150, 100))
    iop.inputs["Pick Instance"].default_value = True
    r = H.node(t, 'FunctionNodeRandomValue', (-450, -500), "scale")
    r.data_type = 'FLOAT'
    H.sock_in(r, "Min").default_value, H.sock_in(r, "Max").default_value = scale
    j = H.node(t, 'GeometryNodeJoinGeometry', (300, 0))
    t.links.new(gi.outputs[0], d.inputs["Mesh"])
    t.links.new(d.outputs["Points"], iop.inputs["Points"])
    t.links.new(ci.outputs[0], iop.inputs["Instance"])
    if aligned:
        t.links.new(d.outputs["Rotation"], iop.inputs["Rotation"])
    t.links.new(H.sock_out(r), iop.inputs["Scale"])
    for l in list(j.inputs[0].links):
        t.links.remove(l)
    t.links.new(iop.outputs[0], j.inputs[0])
    t.links.new(gi.outputs[0], j.inputs[0])
    t.links.new(j.outputs[0], go.inputs[0])


def chk_scatter(s):
    t = _ggroup(s)
    if not t:
        return False
    _, go = _gio(t)
    iop = H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints'))
    d = H.first(H.nodes_of(t, 'GeometryNodeDistributePointsOnFaces'))
    return bool(iop and d and d.distribute_method == 'POISSON'
                and 'GeometryNodeCollectionInfo' in H.upstream_ids(iop.inputs["Instance"])
                and iop in H.upstream_nodes(go.inputs[0]) and 'NodeGroupInput' in
                {n.bl_idname for n in H.upstream_nodes(go.inputs[0])})


def solve_scatter(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    t = new_gn(s.obj("hull"), "Greebles")
    from .p01_subway import _find_coll
    build_scatter(t, _find_coll(s, "Greebles"), aligned=False)


def chk_aligned(s):
    t = _ggroup(s)
    iop = H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints')) if t else None
    if not iop or not iop.inputs["Rotation"].is_linked:
        return False
    up = H.upstream(iop.inputs["Rotation"])
    return any(sock.name == "Rotation" and n.bl_idname == 'GeometryNodeDistributePointsOnFaces' for n, sock in up) \
        or any(n.bl_idname == 'FunctionNodeAlignRotationToVector' for n, _ in up)


def solve_aligned(s):
    t = _ggroup(s)
    d = H.first(H.nodes_of(t, 'GeometryNodeDistributePointsOnFaces'))
    iop = H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints'))
    t.links.new(d.outputs["Rotation"], iop.inputs["Rotation"])


def chk_kit_hidden(s):
    lc = H.layer_collection(s.view_layer, "Greebles")
    return bool(lc and lc.exclude)


def solve_kit_hidden(s):
    H.layer_collection(s.view_layer, "Greebles").exclude = True


L_GREEBLES = Lesson(
    "detail_greebles", "Greebles & Kitbashing", 4,
    """Greebles are the small mechanical details (vents, pipes, boxes) that make big surfaces look complex
and huge. Artists build a kit of them once and reuse it everywhere, which is called kitbashing. You'll model
three greebles and scatter them over a hull wall with Geometry Nodes, spaced out and lying flat on every
face.""",
    track=TRACK, minutes=20, setup=_setup_greebles,
    goals=["Modelling a reusable kit", "Origins at the base, facing +Z", "Poisson-disk scattering",
           "Aligning instances to the surface", "Exclude the kit, keep the instances"],
    steps=[
        Step("A Greebles collection", """Make a new collection "Greebles" and click it so it's active.""",
             chk_greeble_coll, menu="Outliner > right-click > New Collection",
             solve=lambda s: ensure_coll(s, "Greebles")),
        Step("Model three greebles", """Off to the side (Y 6), model three small pieces, each under 90 cm:
• a vent: a flat box with five thin slats on top
• pipes: three cylinders lying side by side, with two clamps across them
• a junction box with a round dial and a thin antenna
Build each one lying flat with its origin on its base (Set Origin > Origin to 3D Cursor with the cursor on
the floor). They'll be placed on the wall by their origin, pointing their +Z out of the surface.""",
             chk_greebles, keys="Model · Origin to 3D Cursor (cursor on the floor)", solve=solve_greebles,
             mode='OBJECT',
             hint="Keep them simple but varied in shape. Variety in silhouette matters more than detail."),
        Step("Scatter them", """Select the Hull Wall, Geometry Nodes workspace > New. Add Distribute Points on
Faces and set it to Poisson Disk (Distance Min 0.45 m: no two pieces closer than that), Instance on Points
with Collection Info (Greebles, Separate Children, Reset Children; Pick Instance on Instance on Points), a
Random Value (0.7 to 1.3) into Scale, and Join Geometry with the Group Input so the wall stays.""",
             chk_scatter, menu="Distribute (Poisson Disk) · Instance on Points · Collection Info · Join",
             solve=solve_scatter),
        Step("Lie flat on every face", """The pieces all point up, even on the vertical wall. Connect Distribute
Points on Faces' Rotation output to Instance on Points' Rotation. Each piece now turns to face out of the
surface it sits on.""",
             chk_aligned, solve=solve_aligned,
             tip="Align Rotation to Vector does the same with any direction, e.g. to point details along a pipe."),
        Step("Hide the kit", """Untick the Greebles collection's checkbox in the Outliner. The originals at Y 6
vanish, while the scattered copies stay.""",
             chk_kit_hidden, keys="Outliner: untick Greebles", solve=solve_kit_hidden),
        Step("Kitbashing well", """• Fewer, bigger greebles in clusters look designed. An even sprinkle looks
like noise
• Leave clean "rest" areas around hatches and edges (use a Selection mask or a vertex group)
• Build kits in their own .blend, mark them as assets, and link them (Year 2: Link & Append)
• Realize Instances before exporting to a game engine"""),
    ],
    outro="A kit, scattered with rules: the shortcut to complex-looking surfaces. Next: modelling people.",
)


# ===========================================================================
# D3 Human base mesh (Skin modifier)
# ===========================================================================

# (name, position, skin radius, parent). Right side; Mirror makes the left.
SKELETON = [
    ("pelvis", (0, 0, 0.95), 0.15, None),
    ("belly", (0, 0.01, 1.1), 0.13, "pelvis"),
    ("chest", (0, 0, 1.3), 0.16, "belly"),
    ("neck", (0, 0.01, 1.5), 0.055, "chest"),
    ("head", (0, -0.01, 1.62), 0.1, "neck"),
    ("crown", (0, 0, 1.74), 0.075, "head"),
    ("shoulder", (0.19, 0.01, 1.43), 0.06, "chest"),
    ("elbow", (0.46, 0.02, 1.42), 0.045, "shoulder"),
    ("wrist", (0.7, 0.0, 1.42), 0.032, "elbow"),
    ("hand", (0.8, 0.0, 1.42), 0.04, "wrist"),
    ("hip", (0.1, 0, 0.9), 0.09, "pelvis"),
    ("knee", (0.11, -0.01, 0.5), 0.058, "hip"),
    ("ankle", (0.11, 0.02, 0.09), 0.042, "knee"),
    ("toe", (0.11, -0.13, 0.03), 0.035, "ankle"),
]
CENTRE = {"pelvis", "belly", "chest", "neck", "head", "crown"}


ARM = ("elbow", "wrist", "hand")


def human_skeleton_bm(bm, upto="all", pose="T", arm_angle=75.0):
    """Build the vertex skeleton (right half + centre line). Returns {name: vert}.

    pose "T" is the modelling T-pose; "idle" swings the arms down by arm_angle degrees."""
    vs = {}
    pivot = Vector(next(co for n, co, *_ in SKELETON if n == "shoulder"))
    rot = Matrix.Rotation(math.radians(arm_angle), 3, 'Y')
    for name, co, _r, parent in SKELETON:
        if upto == "spine" and name not in CENTRE:
            continue
        co = Vector(co)
        if pose == "idle" and name in ARM:
            co = pivot + rot @ (co - pivot)
        vs[name] = bm.verts.new(co)
        if parent and parent in vs:
            bm.edges.new((vs[parent], vs[name]))
    return vs


def set_skin_radii(o):
    """Skin radius per joint: by vertex order for built skeletons, else by nearest joint position."""
    me = o.data
    if not me.skin_vertices:
        me.skin_vertices.new()
    data = me.skin_vertices[0].data
    if len(me.vertices) == len(SKELETON):
        for d, (_, _, r, _) in zip(data, SKELETON):
            d.radius = (r, r * 0.85)
        return
    for v, d in zip(me.vertices, data):
        _, co, r, _ = min(SKELETON, key=lambda j: (Vector(j[1]) - v.co).length)
        if (Vector(co) - v.co).length < 0.12:
            d.radius = (r, r * 0.85)


def make_human(s, name="Person", loc=(0, 0, 0), coll=None, pose="T", rot_z=0.0, arm_angle=75.0, material=None):
    """A complete skin-modifier human (used by later lessons and projects)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    human_skeleton_bm(bm, pose=pose, arm_angle=arm_angle)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler.z = rot_z
    (coll or s.scene.collection).objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    o.modifiers.new("Skin", 'SKIN')
    set_skin_radii(o)
    sub = o.modifiers.new("Subdivision", 'SUBSURF')
    sub.levels = sub.render_levels = 2
    H.shade_smooth(o)
    if material:
        me.materials.append(material)
    return o


def _setup_human(s):
    _stage(s, cam=(2.2, -3.4, 1.3), target=(0.0, 0, 0.95), floor=8)
    # proportion guide: 8 head-heights of 21.9 cm (1.75 m figure)
    guide = add_mesh(s, "Height Guide", H.bm_cube, loc=(-0.9, 0.3, 0.875), select=False)
    guide.scale = (0.01, 0.01, 0.875)
    guide.display_type = 'WIRE'
    for i in range(1, 8):
        t = add_mesh(s, f"Head {i}", H.bm_cube, loc=(-0.9, 0.3, i * 0.219), select=False)
        t.scale = (0.06, 0.01, 0.004)
        t.parent = guide
        t.matrix_parent_inverse = guide.matrix_world.inverted()
        t.display_type = 'WIRE'


def _body(s):
    return s.obj("body", 'MESH')


def _vert_near(o, co, tol=0.09):
    with H.read_bm(o) as bm:
        return any((v.co - Vector(co)).length < tol for v in bm.verts)


def chk_single(s):
    for o in H.user_objects(s, 'MESH'):
        if H.counts(o)[0] >= 1 and H.counts(o)[2] == 0 and not o.name.startswith(("Height", "Head")):
            s.bind("body", o)
            return True
    return False


def solve_single(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    me = bpy.data.meshes.new("Body")
    bm = bmesh.new()
    bm.verts.new((0, 0, 0.95))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Body", me)
    s.scene.collection.objects.link(o)
    H.make_active(s, o)
    s.bind("body", o)


def _skeleton_ok(o, names):
    if not o:
        return False
    return all(_vert_near(o, co) for n, co, *_ in SKELETON if n in names)


def chk_spine(s):
    return _skeleton_ok(_body(s), CENTRE)


def _rebuild(s, upto):
    o = _body(s)
    with H.edit_bm(s, o) as bm:
        bm.clear()
        human_skeleton_bm(bm, upto)
    H.set_mode(s, o, 'OBJECT')


def chk_mirror(s):
    m = H.mod(_body(s), 'MIRROR')
    return bool(m and m.use_axis[0] and m.use_clip)


def solve_mirror(s):
    o = _body(s)
    m = H.mod(o, 'MIRROR') or o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True


def chk_limbs(s):
    return _skeleton_ok(_body(s), {n for n, *_ in SKELETON})


def chk_skin(s):
    o = _body(s)
    if not o or not H.mod(o, 'SKIN'):
        return False
    mods = list(o.modifiers)
    return mods.index(H.mod(o, 'SKIN')) > mods.index(H.mod(o, 'MIRROR')) if H.mod(o, 'MIRROR') else True


def solve_skin(s):
    o = _body(s)
    H.set_mode(s, o, 'OBJECT')
    if not H.mod(o, 'SKIN'):
        o.modifiers.new("Skin", 'SKIN')


def chk_radii(s):
    o = _body(s)
    if not o or o.mode != 'OBJECT' or not o.data.skin_vertices:
        return False
    rs = [d.radius[0] for d in o.data.skin_vertices[0].data]
    return bool(rs) and max(rs) / max(min(rs), 1e-4) > 2.5 and max(rs) < 0.3


def solve_radii(s):
    o = _body(s)
    H.set_mode(s, o, 'OBJECT')
    set_skin_radii(o)


def chk_smooth_body(s):
    o = _body(s)
    if not o:
        return False
    mods = list(o.modifiers)
    sk, sub = H.mod(o, 'SKIN'), H.mod(o, 'SUBSURF')
    return bool(sk and sub and mods.index(sub) > mods.index(sk) and sub.levels >= 1)


def solve_smooth_body(s):
    o = _body(s)
    sub = H.mod(o, 'SUBSURF') or o.modifiers.new("Subdivision", 'SUBSURF')
    sub.levels = sub.render_levels = 2
    H.shade_smooth(o)


def _ref_human(R):
    def fn(bm):
        human_skeleton_bm(bm)
    R.mesh("body", fn)
    o = R.obj("body")
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    o.modifiers.new("Skin", 'SKIN')
    set_skin_radii(o)
    o.modifiers.new("Subdivision", 'SUBSURF').levels = 2
    R.paint("body", R.mat("skin", (0.75, 0.55, 0.45), 0.5))


L_HUMAN = Lesson(
    "detail_human", "A Human Base Mesh with the Skin Modifier", 4,
    """People give a scene scale and life. Sculpting a human from a sphere is slow, so artists start from a
base mesh. The quickest way to make one is the Skin modifier: draw a stick figure out of vertices, then
Skin wraps it in a body with a thickness per joint. You'll build a 1.75 m figure with correct proportions
(8 heads tall) and smooth it into a mannequin you can sculpt, retopologise, rig or scatter as background
people.""",
    track=TRACK, minutes=25, setup=_setup_human, ref_offset=(1.6, 0, 0), ref_label_z=2.0,
    goals=["Human proportions (8 heads)", "Vertex skeletons with extrude", "Mirror with clipping",
           "Skin modifier and skin radii (Ctrl A)", "Subdivision for organic shapes"],
    steps=[
        Step("A single vertex", """Add a Plane, Tab into Edit Mode, press M > At Center. It becomes one
vertex. Move it to the pelvis: G Z 0.95. Name the object "Body". The wire guide on the left marks 8 head
heights of a 1.75 m person.""",
             chk_single, keys="Shift A > Plane · Tab · M > At Center · G Z 0.95", solve=solve_single,
             ref=_ref_human),
        Step("The spine", """Vertex select (1). Press E Z and type each step up from the pelvis: belly to
1.1 m, chest 1.3, neck 1.5, head centre 1.62, crown 1.74. Keep X at 0: this is the centre line.""",
             chk_spine, keys="E Z 0.15 · E Z 0.2 · E Z 0.2 · E Z 0.12 · E Z 0.12", solve=lambda s: _rebuild(s, "spine")),
        Step("Mirror it", """Tab out, add a Mirror modifier and tick Clipping. Now you only build the right
side, and centre vertices can't cross the middle.""",
             chk_mirror, menu="Add Modifier > Generate > Mirror · Clipping", solve=solve_mirror),
        Step("Arms and legs", """Back in Edit Mode, extrude the limbs from the right side (+X) in a T-pose:
• from the chest: shoulder (0.19, 1.43), elbow (0.46), wrist (0.7), hand (0.8), all at Z 1.42
• from the pelvis: hip (0.1, Z 0.9), knee (Z 0.5), ankle (Z 0.09), and a toe forward (Y -0.13, Z 0.03)
Select the parent vertex, press E, and move to the next joint. Use the N panel to type exact positions.""",
             chk_limbs, keys="Select joint · E · type position (N panel)", solve=lambda s: _rebuild(s, "all"),
             hint="The left side appears by itself, mirrored. Elbows and knees bend slightly, as real joints do."),
        Step("Skin it", """Tab out and add a Skin modifier below the Mirror. The stick figure becomes a
blocky body. Every vertex is now a joint with a size.""",
             chk_skin, menu="Add Modifier > Generate > Skin", solve=solve_skin),
        Step("Shape the body", """Tab into Edit Mode and use Ctrl+A (Skin Resize) on each joint: a wide
chest and pelvis (about 0.15 m), a thin neck, about 0.1 m for the head, tapering arms and legs (0.06 to
0.035 m), small hands and feet. Tab out to check.""",
             chk_radii, keys="Select joint · Ctrl A · drag (or type) · Tab", solve=solve_radii,
             tip="Ctrl+A in Edit Mode on a Skin mesh resizes the joint. In Object Mode it opens Apply instead."),
        Step("Smooth it", """Add a Subdivision Surface modifier (Levels 2) below the Skin and Shade Smooth.
The blocks melt into a smooth mannequin.""",
             chk_smooth_body, menu="Add Modifier > Generate > Subdivision Surface · Shade Smooth",
             solve=solve_smooth_body),
        Step("Where it goes next", """• Apply the modifiers (Object > Apply > Visual Geometry to Mesh) and sculpt
muscles, face and clothes folds (Track 8: Sculpting)
• Retopologise for animation (L28), later, rig it with Rigify (Graduate, L66)
• As-is it's a great background person: duplicate, pose with Proportional Editing, and scatter in
scenes. The Sci-Fi Hangar project does just that."""),
    ],
    outro="A correctly proportioned human from a handful of vertices. Base meshes like this start almost "
          "every character.",
)


# ===========================================================================
# D4 Vehicle from blueprints: a hover car
# ===========================================================================

CAR_L, CAR_W = 4.4, 1.9
BELT_CUT = 0.75   # height of the horizontal loop added to the block
# Stations along the car (Y, nose at -Y): (y, roof z, belt z, belly z, body half width, roof half width)
CAR_STATIONS = [(-2.2, 0.56, 0.52, 0.4, 0.62, 0.5), (-1.35, 0.76, 0.7, 0.3, 0.9, 0.74),
                (-0.45, 1.2, 0.78, 0.28, 0.95, 0.62), (0.45, 1.25, 0.82, 0.28, 0.95, 0.6),
                (1.35, 1.0, 0.86, 0.3, 0.93, 0.7), (2.2, 0.9, 0.86, 0.4, 0.8, 0.72)]
ROOF, BELT, BELLY, HW, RW = 1, 2, 3, 4, 5


def _profile_at(y, idx):
    st = CAR_STATIONS
    for a, b in zip(st, st[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return a[idx] + (b[idx] - a[idx]) * t
    return None


def _blueprint_pixels(view, w=1024, h=512):
    """Side view (Y across, Z up) or top view (Y across, X up), drawn as a technical blueprint."""
    img = np.zeros((h, w, 4), np.float32)
    img[..., :3] = (0.06, 0.18, 0.38)
    img[..., 3] = 0.85
    ys = np.linspace(-2.75, 2.75, w)
    span = 2.75 if view == 'top' else 1.6
    zs = np.linspace(-span if view == 'top' else -0.2, span if view == 'top' else 2.55, h)
    grid = ((np.abs((ys[None, :] * 4) % 1) < 0.04) | (np.abs((zs[:, None] * 4) % 1) < 0.04))
    img[grid, :3] = (0.12, 0.28, 0.52)
    for xi, y in enumerate(ys):
        if view == 'side':
            top, bot, mid = _profile_at(y, ROOF), _profile_at(y, BELLY), _profile_at(y, BELT)
        else:
            hw, rw = _profile_at(y, HW), _profile_at(y, RW)
            top, bot, mid = (hw, -hw, rw) if hw is not None else (None, None, None)
        if top is None:
            continue
        col = (zs >= bot) & (zs <= top)
        img[col, xi, :3] = (0.2, 0.42, 0.7)
        edge = (np.abs(zs - top) < 0.012) | (np.abs(zs - bot) < 0.012) | (np.abs(np.abs(zs) - mid) < 0.008)
        img[edge, xi, :3] = (0.92, 0.96, 1.0)
    for y in [st[0] for st in CAR_STATIONS]:
        xi = int((y + 2.75) / 5.5 * (w - 1))
        img[:, max(0, xi - 1):xi + 1, :3] = (0.55, 0.7, 0.9)
    return img


def _blueprint_image(name, view):
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, 1024, 512, alpha=True)
    img.pixels.foreach_set(_blueprint_pixels(view).ravel())
    img.pack()
    return img


def _setup_car(s):
    _stage(s, cam=(5.0, -5.5, 2.6), target=(0, 0, 0.7), floor=14)
    side = bpy.data.objects.new("Blueprint Side", None)
    side.empty_display_type = 'IMAGE'
    side.data = _blueprint_image("LTB Blueprint Side", 'side')
    side.empty_display_size = 5.5
    side.rotation_euler = (math.radians(90), 0, math.radians(90))
    side.location = (-1.6, 0, 1.175)
    side.use_empty_image_alpha = True
    side.empty_image_side = 'FRONT'
    top = bpy.data.objects.new("Blueprint Top", None)
    top.empty_display_type = 'IMAGE'
    top.data = _blueprint_image("LTB Blueprint Top", 'top')
    top.empty_display_size = 5.5
    top.rotation_euler = (0, 0, math.radians(90))
    top.location = (0, 0, -0.01)
    top.use_empty_image_alpha = True
    for o in (side, top):
        o.hide_select = True
        o.hide_render = True
        s.scene.collection.objects.link(o)


def car_block_bm(bm):
    """A box the size of the car, with a loop at every station and one at the belt line."""
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 1.9, v.co.y * CAR_L, (v.co.z + 0.5) * 0.9 + 0.3))
    planes = [((0, y, 0), (0, 1, 0)) for y in [st[0] for st in CAR_STATIONS[1:-1]]]
    planes.append(((0, 0, BELT_CUT), (0, 0, 1)))
    for co, no in planes:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)


def car_shape(bm):
    """Move every vertex onto the blueprint: roof, belt line or belly, at the right width."""
    for v in bm.verts:
        st = min(CAR_STATIONS, key=lambda st: abs(st[0] - v.co.y))
        side = 1 if v.co.x > 0 else -1
        if v.co.z > 0.95:                  # roof
            v.co.z, v.co.x = st[ROOF], side * st[RW]
        elif v.co.z > 0.6:                 # belt line: the widest point
            v.co.z, v.co.x = st[BELT], side * st[HW]
        else:                              # belly, tucked under
            v.co.z, v.co.x = st[BELLY], side * st[HW] * 0.86


def car_half(bm):
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)


def _car(s):
    return s.obj("car", 'MESH')


def chk_block(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = mx - mn
        if abs(d.y - CAR_L) < 0.3 and 1.6 < d.x < 2.1 and H.counts(o)[0] >= 30 and all(abs(x - 1) < 1e-3 for x in o.scale):
            s.bind("car", o)
            return True
    return False


def solve_block(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = add_mesh(s, "Hover Car", car_block_bm)
    s.bind("car", o)


def _top_profile_err(o):
    with H.read_bm(o) as bm:
        mw = o.matrix_world
        pts = [mw @ v.co for v in bm.verts]
    err = 0.0
    for st in CAR_STATIONS:
        ring = [p for p in pts if abs(p.y - st[0]) < 0.12]
        if not ring:
            return 9.0
        err = max(err, abs(max(p.z for p in ring) - st[ROOF]), abs(min(p.z for p in ring) - st[BELLY]))
    return err


def chk_profile(s):
    o = _car(s)
    return bool(o and o.mode == 'OBJECT' and _top_profile_err(o) < 0.12)


def _car_edit(fn):
    def solve(s):
        o = _car(s)
        with H.edit_bm(s, o) as bm:
            fn(bm)
        H.set_mode(s, o, 'OBJECT')
    return solve


def chk_car_mirror(s):
    o = _car(s)
    m = H.mod(o, 'MIRROR') if o else None
    if not m or not m.use_axis[0] or o.mode != 'OBJECT':
        return False
    return min(v.co.x for v in o.data.vertices) > -0.01


def solve_car_mirror(s):
    _car_edit(car_half)(s)
    o = _car(s)
    m = H.mod(o, 'MIRROR') or o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True


def car_canopy_faces(o):
    """The greenhouse: faces above the belt line over the cabin (roof, windscreen, side windows)."""
    return [p for p in o.data.polygons if p.center.z > 0.85 and -1.0 < p.center.y < 1.0]


def chk_canopy(s):
    o = _car(s)
    if not o or o.mode != 'OBJECT' or len(o.material_slots) < 2:
        return False
    faces = car_canopy_faces(o)
    if not faces:
        return False
    gi = faces[0].material_index
    m = o.material_slots[gi].material
    p = H.principled(m)
    return gi >= 1 and all(f.material_index == gi for f in faces) and bool(p and p.inputs["Roughness"].default_value <= 0.15)


def paint_car(o):
    o.data.materials.clear()
    o.data.materials.append(metal("Car Paint", (0.55, 0.06, 0.04), 0.25, 0.6))
    o.data.materials.append(glass())
    for p in car_canopy_faces(o):
        p.material_index = 1


def solve_canopy(s):
    o = _car(s)
    H.set_mode(s, o, 'OBJECT')
    paint_car(o)


def _pods(s):
    car = _car(s)
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o == car:
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        c = (mn + mx) / 2
        if 0.25 < max(d) < 1.4 and mn.z < 0.45 and c.z < 0.6:
            m = H.mod(o, 'MIRROR')
            if m and (m.use_axis[0] or m.use_axis[1]):
                out.append(o)
    return out


def chk_pods(s):
    return bool(_pods(s))


def make_pod(s, car, coll=None):
    me = bpy.data.meshes.new("Hover Pod")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.26, radius2=0.2, depth=0.22)
    bot = [f for f in bm.faces if f.normal.z < -0.9]
    bmesh.ops.inset_individual(bm, faces=bot, thickness=0.05, depth=0.06)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Hover Pod", me)
    o.parent = car
    o.location = (0.82, -1.35, 0.25)
    (coll or s.scene.collection).objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_axis = (True, True, False)
    m.mirror_object = car
    me.materials.append(metal("Pod Metal", (0.15, 0.15, 0.17), 0.35))
    me.materials.append(emissive("Thruster Glow", (0.3, 0.7, 1.0), 25))
    for p in me.polygons:
        if p.normal.z < -0.9 and math.hypot(p.center.x, p.center.y) < 0.15:
            p.material_index = 1
    H.shade_smooth(o)
    return o


def solve_pods(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_pod(s, _car(s))


def chk_car_smooth(s):
    o = _car(s)
    sub = H.mod(o, 'SUBSURF') if o else None
    return bool(sub and sub.levels >= 1 and H.is_smooth(o))


def smooth_car(o):
    b = H.mod(o, 'BEVEL') or o.modifiers.new("Bevel", 'BEVEL')
    b.limit_method, b.width, b.segments = 'ANGLE', 0.03, 2
    sub = H.mod(o, 'SUBSURF') or o.modifiers.new("Subdivision", 'SUBSURF')
    sub.levels = sub.render_levels = 2
    H.shade_smooth(o)


def solve_car_smooth(s):
    smooth_car(_car(s))


def chk_lights(s):
    car = _car(s)
    for o in [car] + list(car.children if car else []):
        for sl in o.material_slots:
            p = H.principled(sl.material)
            if p and p.inputs["Emission Strength"].default_value >= 5 and o == car:
                return True
    return False


def add_headlights(o):
    if not any(sl.material and sl.material.name.startswith("Headlight") for sl in o.material_slots):
        o.data.materials.append(emissive("Headlight", (1.0, 0.95, 0.85), 30))
    idx = next(i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith("Headlight"))
    for p in o.data.polygons:
        if p.normal.y < -0.6 and p.center.z > 0.38:
            p.material_index = idx
    if not any(sl.material and sl.material.name.startswith("Tail Light") for sl in o.material_slots):
        o.data.materials.append(emissive("Tail Light", (1.0, 0.05, 0.03), 15))
    tidx = next(i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith("Tail Light"))
    for p in o.data.polygons:
        if p.normal.y > 0.6 and p.center.z > 0.45:
            p.material_index = tidx


def solve_lights(s):
    o = _car(s)
    H.set_mode(s, o, 'OBJECT')
    add_headlights(o)


def build_hover_car(s, name="Hover Car", loc=(0, 0, 0), coll=None):
    """The finished hover car (used by the Sci-Fi Hangar project)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    car_block_bm(bm)
    car_shape(bm)
    car_half(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    (coll or s.scene.collection).objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    paint_car(o)
    add_headlights(o)
    smooth_car(o)
    make_pod(s, o, coll)
    return o


def _ref_car(R):
    def fn(bm):
        car_block_bm(bm)
        car_shape(bm)
    R.mesh("car", fn)
    o = R.obj("car")
    paint_car(o)
    add_headlights(o)
    smooth_car(o)


L_CAR = Lesson(
    "detail_vehicle", "A Vehicle from Blueprints: Hover Car", 4,
    """Vehicles are modelled to blueprints: side and top drawings placed in the viewport as a guide. This
lesson drew a set for a sporty hover car. You'll block out the body with a loop at every blueprint
station, shape the profile, mirror it, add a glass canopy, hover pods and lights, and smooth it with
Subdivision Surface.""",
    track=TRACK, minutes=30, setup=_setup_car, ref_offset=(3.2, 0, 0), ref_label_z=1.8,
    goals=["Reference images (blueprints)", "Box modelling to stations", "Shaping in orthographic views",
           "Mirror modelling", "Material zones (paint, glass, lights)", "Subdivision with bevels"],
    steps=[
        Step("Read the blueprints", """Two blueprints are set up: a side view (press Numpad 3) and a top view
(Numpad 7). The light vertical lines are stations, the places you'll put an edge loop. The car is 4.4 m
long (along Y, nose at -Y) and 1.9 m wide.""",
             tip="For your own vehicles: Shift+A > Image > Reference, and align one image per view."),
        Step("Block it out", """Add a Cube and scale it to the blueprint's outline: S X 0.95, S Y 2.2, S Z 0.45,
G Z 0.75. Apply scale. In Edit Mode add a loop at each of the four inner stations (Ctrl+R across the
car, then slide it onto the line in side view), plus one horizontal loop around the middle: the belt
line, where the windows start.""",
             chk_block, keys="Cube · S X 0.95 · S Y 2.2 · S Z 0.45 · G Z 0.75 · Ctrl A · Ctrl R ×5",
             solve=solve_block, mode='OBJECT', ref=_ref_car),
        Step("Shape the profile", """In side view (Numpad 3, X-ray on with Alt+Z) move each station's three
rows of vertices onto the blueprint: top to the roof line, middle to the belt line, bottom to the belly.
Then in top view (Numpad 7) set the widths: the belt line is the widest point, the roof is narrower
(the cabin "tumblehome") and the belly tucks in. The nose and tail are narrowest.""",
             chk_profile, keys="Numpad 3 · Alt Z · select loop top · G Z · Numpad 7 · S X",
             solve=_car_edit(car_shape),
             hint="Each station's roof and belly heights must be within about 12 cm of the blueprint."),
        Step("Mirror it", """Delete the left half: in Edit Mode select the vertices with negative X (front
view, box-select the left half) and X > Vertices, keeping the centre loop. Tab out and add a Mirror
modifier with Clipping. From now on you only model one side.""",
             chk_car_mirror, keys="Numpad 1 · box-select left half · X > Vertices · Mirror (Clipping)",
             solve=solve_car_mirror),
        Step("Paint and glass", """Give the car a red paint material, then add a second slot, "Canopy Glass"
(very dark, Roughness 0.03, Coat 1). In Edit Mode select the cabin faces above the belt line (roof,
windscreen and side windows) and Assign the glass.""",
             chk_canopy, menu="Material: paint + glass slot · Edit Mode: select cabin faces · Assign",
             solve=solve_canopy),
        Step("Hover pods", """Add a Cylinder (24 sides, radius 0.26, depth 0.22) under the front corner at (0.82,
-1.35, 0.25). Inset the bottom face and push it in for the thruster. Give the inner face a glowing blue
material. Add a Mirror modifier on X and Y with Mirror Object = the car: four pods from one.""",
             chk_pods, keys="Cylinder · Inset bottom · Mirror X + Y around the car", solve=solve_pods,
             mode='OBJECT'),
        Step("Smooth bodywork", """Add a Bevel modifier (Angle, 0.03 m, 2 segments) and then a Subdivision
Surface (Levels 2) to the car, and Shade Smooth. The bevel acts as support loops, keeping the edges
crisp while the panels go smooth and curvy.""",
             chk_car_smooth, menu="Bevel (Angle 0.03) · Subdivision Surface 2 · Shade Smooth",
             solve=solve_car_smooth),
        Step("Headlights", """Add a third material, "Headlight": white with Emission Strength 30. Select the
nose faces and Assign. Do the same with a red "Tail Light" on the back.""",
             chk_lights, menu="Material + slot: Headlight · Emission 30 · Assign to the nose",
             solve=solve_lights),
        Step("Polish ideas", """• Panel lines: select edge loops, Bevel them small, then extrude inward (like
the hull panel)
• Wheels arches, mirrors, spoiler: extrude from the body, then Subdivision does the curves
• A driver: a Skin-modifier person (previous lesson) sitting in the cabin
• Decals: number plates and stripes as image planes (Year 2: Trim Sheets & Decals)"""),
    ],
    outro="Blueprints, stations, mirror and subdivision: that's how cars, ships and planes are modelled.",
)


# ===========================================================================
# D5 Cables, pipes & hoses
# ===========================================================================

BOX_A = Vector((-2.0, 0.0, 2.2))
BOX_B = Vector((2.0, 0.0, 1.6))


def _setup_cables(s):
    _stage(s, cam=(0.5, -6.5, 1.8), target=(0, 0, 1.5), floor=10)
    wall = add_mesh(s, "Wall", H.bm_cube, loc=(0, 0.35, 1.5), scale=(3.5, 0.1, 1.5), select=False)
    H.assign_material(wall, metal("Hull Paint", (0.32, 0.35, 0.38), 0.45, 0.6))
    for name, p in (("Junction A", BOX_A), ("Junction B", BOX_B)):
        b = add_mesh(s, name, H.bm_cube, loc=(p.x, 0.15, p.z), scale=(0.18, 0.1, 0.18), select=False)
        H.assign_material(b, metal("Junction", (0.7, 0.55, 0.1), 0.4, 0.3))
    s.scene.cursor.location = (0, 0, 0)


def _curve_pts(o):
    mw = o.matrix_world
    pts = []
    for sp in o.data.splines:
        if sp.type == 'BEZIER':
            pts += [mw @ p.co for p in sp.bezier_points]
        else:
            pts += [mw @ Vector(p.co[:3]) for p in sp.points]
    return pts


def _cables(s):
    out = []
    for o in H.user_objects(s, 'CURVE'):
        pts = _curve_pts(o)
        if len(pts) >= 2:
            a, b = pts[0], pts[-1]
            ok = ((a - BOX_A).length < 0.35 and (b - BOX_B).length < 0.35) or \
                 ((a - BOX_B).length < 0.35 and (b - BOX_A).length < 0.35)
            if ok:
                out.append(o)
    return out


def chk_cable(s):
    cs = _cables(s)
    if cs:
        s.bind("cable", cs[0])
    return bool(cs)


def make_cable(s, a, b, sag=0.6, radius=0.025, offset=(0, 0, 0), name="Cable", coll=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(2)
    a, b, off = Vector(a), Vector(b), Vector(offset)
    mid = (a + b) / 2 + Vector((0, -0.05, -sag))
    for p, co in zip(sp.bezier_points, (a + off, mid + off, b + off)):
        p.co = co
        p.handle_left_type = p.handle_right_type = 'AUTO'
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu)
    (coll or s.scene.collection).objects.link(o)
    o.data.materials.append(bpy.data.materials.get("Cable Rubber") or H.new_material("Cable Rubber", (0.02, 0.02, 0.022), 0.6))
    return o


def solve_cable(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = make_cable(s, BOX_A + Vector((0, -0.05, 0)), BOX_B + Vector((0, -0.05, 0)), radius=0.0)
    s.bind("cable", o)


def chk_thick(s):
    o = s.obj("cable", 'CURVE')
    return bool(o and 0.01 <= o.data.bevel_depth <= 0.08 and o.data.bevel_resolution >= 2)


def solve_thick(s):
    o = s.obj("cable", 'CURVE')
    o.data.bevel_depth, o.data.bevel_resolution = 0.025, 4


def chk_bundle(s):
    return sum(1 for o in _cables(s) if o.data.bevel_depth >= 0.005) >= 3


def solve_bundle(s):
    for i, (dz, sag) in enumerate(((0.06, 0.55), (-0.06, 0.7))):
        make_cable(s, BOX_A + Vector((0, -0.05, dz)), BOX_B + Vector((0, -0.05, dz)), sag=sag,
                   radius=0.018, name=f"Cable {i + 2}")


def _pipe(s):
    for o in H.user_objects(s, 'CURVE'):
        if o not in _cables(s) and o.data.bevel_depth >= 0.03:
            return o
    return None


def _rings(s):
    for o in H.user_objects(s, 'MESH'):
        a, c = H.mod(o, 'ARRAY'), H.mod(o, 'CURVE')
        if a and c and a.fit_type == 'FIT_CURVE' and a.curve and c.object == a.curve:
            return o
    return None


def chk_pipe(s):
    return _rings(s) is not None


def make_pipe(s, start, end, radius=0.06, rings=True, coll=None):
    cu = bpy.data.curves.new("Pipe", 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(1)
    sp.points[0].co = (*start, 1)
    sp.points[1].co = (*end, 1)
    cu.bevel_depth, cu.bevel_resolution = radius, 6
    pipe = bpy.data.objects.new("Pipe", cu)
    (coll or s.scene.collection).objects.link(pipe)
    pipe.data.materials.append(metal("Pipe Steel", (0.5, 0.5, 0.52), 0.3))
    if not rings:
        return pipe
    me = bpy.data.meshes.new("Pipe Ring")
    bm = bmesh.new()
    H.bm_torus(bm, major=radius + 0.012, minor=0.014, seg=24, ring=8)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bm.to_mesh(me)
    bm.free()
    ring = bpy.data.objects.new("Pipe Rings", me)
    ring.location = Vector(start)
    (coll or s.scene.collection).objects.link(ring)
    a = ring.modifiers.new("Array", 'ARRAY')
    a.fit_type = 'FIT_CURVE'
    a.curve = pipe
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (0.6, 0, 0)
    c = ring.modifiers.new("Curve", 'CURVE')
    c.object = pipe
    c.deform_axis = 'POS_X'
    ring.location = (0, 0, 0)
    me.materials.append(metal("Pipe Steel", (0.5, 0.5, 0.52), 0.3))
    H.shade_smooth(ring)
    return pipe


def solve_pipe(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    make_pipe(s, (-3.2, 0.1, 0.4), (3.2, 0.1, 0.4))


L_CABLES = Lesson(
    "detail_cables", "Cables, Pipes & Hoses", 3,
    """Nothing says "real machine" like cables and pipes: they show where power and fluids go. Curves are
the tool. A curve with Bevel Depth becomes a tube you can reshape at any time. You'll hang a sagging cable
between two junction boxes, bundle it with more cables, and run a pipe with clamp rings spaced along it
automatically.""",
    track=TRACK, minutes=15, setup=_setup_cables,
    goals=["Bezier curves", "Bevel Depth for tubes", "Sagging cables with handles", "Bundles",
           "Array (Fit Curve) + Curve modifier for repeating details"],
    steps=[
        Step("Hang a cable", """Shift+A > Curve > Bezier. Tab into Edit Mode and move the first point to the left
junction box (about X -2, Z 2.2) and the last to the right one (X 2, Z 1.6). Select the segment and right-click
> Subdivide to get a middle point, then pull it down (G Z -0.6) for a natural sag.""",
             chk_cable, keys="Shift A > Curve > Bezier · Tab · G each end · Subdivide · G Z -0.6",
             solve=solve_cable, mode='OBJECT',
             hint="Snapping to the boxes (Snap To: Face) makes the ends land exactly on them."),
        Step("Give it thickness", """Tab out. Object Data (curve tab) > Geometry > Bevel: Depth 0.025 m,
Resolution 4, and tick Fill Caps. The line becomes a round cable 5 cm thick.""",
             chk_thick, menu="Curve tab > Geometry > Bevel > Depth 0.025 · Resolution 4 · Fill Caps",
             solve=solve_thick),
        Step("A bundle", """Duplicate the cable twice (Shift+D) and move each copy's points a little (5-6 cm) so
they hang side by side with slightly different sags. Real cables are never identical.""",
             chk_bundle, keys="Shift D · Tab · nudge the points", solve=solve_bundle),
        Step("A pipe with clamps", """Add a straight pipe along the bottom of the wall: a Curve > Path, Bevel
Depth 0.06. Then model one clamp ring (a Torus, Major 0.07, Minor 0.014, rotated to wrap the pipe) and give it
an Array modifier (Fit Type: Fit Curve, Curve: the pipe, Constant Offset 0.6 m) and a Curve modifier (the pipe).
Rings now repeat along the pipe and follow its shape, even when you bend it.""",
             chk_pipe, menu="Torus · Array: Fit Curve + Constant Offset · Curve modifier: the pipe",
             solve=solve_pipe, mode='OBJECT'),
        Step("More cable tricks", """• Hanging physics: Cloth or Soft Body on a mesh cable for real slack
• Geometry Nodes: Curve to Mesh with a custom profile makes flat ribbon cables and cable trays
• Taper Object on the curve thins hoses toward a nozzle
• Bundles: put cables in a collection and scatter clips along them with the same Array + Curve trick"""),
    ],
    outro="Cables and pipes for any machine. Next, put every technique together in the Sci-Fi Hangar project.",
)


LESSONS = [L_PANEL, L_GREEBLES, L_HUMAN, L_CAR, L_CABLES]
