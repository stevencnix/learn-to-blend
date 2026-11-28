"""Project: City Block - a night street of procedural buildings, built over six chapters.

Year 3 (Scenes & Worlds). Everything is original and procedural. The street runs along X. Buildings
are made by a Geometry Nodes generator that stacks hand-modelled floor modules: each building is a
plot with a "Floors" number, the way studios build cities from kits.

Layout (metres): road 60 x 7 m centred on the origin, 15 cm kerbs with 3 m pavements on both sides,
10 x 8 m building plots behind them (y = +/-10.5). The modular kit is modelled at y = 40.
"""

from ._common import *
from .p01_subway import ensure_coll, chk_coll_active, solve_coll, in_coll, _find_coll
from .t12_suite import solve_new_comp, chk_glare_type, solve_glare_type
from .y2_assets import _gn_get, _gn_set, _gn_input

TRACK = "Year 3: Project · City Block"
PROJECT = "City Block"

KERB = 0.15
FLOOR_H = 3.2
SPEC = {   # key: (size, centre)
    "road":      ((60, 7, 0), (0, 0, 0)),
    "walk_n":    ((60, 3, KERB), (0, 5, KERB / 2)),
    "walk_s":    ((60, 3, KERB), (0, -5, KERB / 2)),
    "plot":      ((10, 8, 0), (-22, 10.5, KERB)),
    "module":    ((10, 8, FLOOR_H), (0, 40, FLOOR_H / 2)),
    "roof":      ((10.4, 8.4, 0.5), (14, 40, 0.25)),
}
NAMES = {"road": "Road", "walk_n": "Pavement North", "walk_s": "Pavement South", "plot": "Plot",
         "module": "Floor Module", "roof": "Roof Module"}
PLOTS = [(-22, 10.5, 5), (-11, 10.5, 8), (0, 10.5, 4), (11, 10.5, 11), (22, 10.5, 6),
         (-16.5, -10.5, 7), (-5.5, -10.5, 3), (5.5, -10.5, 9), (16.5, -10.5, 5)]


def _aim(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def _node(t, idname, loc, key=None):
    for n in t.nodes:
        if n.bl_idname == idname and (key is None or n.get("ltb") == key):
            return n
    n = t.nodes.new(idname)
    n.location = loc
    if key:
        n["ltb"] = key
    return n


def _upstream(socket, depth=14):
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


def _find(s, key, tol=0.15, pos=0.6, exclude=()):
    size, centre = SPEC[key]
    centre = Vector(centre)
    for o in H.user_objects(s, 'MESH'):
        if o in exclude:
            continue
        mn, mx = H.bounds(o)
        d, c = mx - mn, (mn + mx) / 2
        if all(abs(d[i] - size[i]) <= max(tol * size[i], 0.06) for i in range(3)) and (c - centre).length <= pos:
            return o
    return None


def _applied(o):
    return all(abs(x - 1) < 1e-3 for x in o.scale)


def chk_box(key, coll):
    def chk(s):
        o = _find(s, key)
        if o is None or not _applied(o) or not in_coll(o, coll):
            return False
        s.bind(key, o)
        return True
    return chk


def make_box(s, key, coll, plane=False):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, coll)
    size, c = SPEC[key]
    if plane:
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


def _solve_box(key, coll, plane=False):
    return lambda s: make_box(s, key, coll, plane)


# ===========================================================================
# Chapter 1 - Street layout
# ===========================================================================

def setup_city(s):
    ensure_world(s, (0.3, 0.32, 0.36), 1.0)
    set_engine(s)
    s.scene.unit_settings.system = 'METRIC'
    s.scene.cursor.location = (0, 0, 0)
    add_light(s, "Work Light", 'SUN', 3.0, loc=(0, 0, 20), rot=(math.radians(45), 0, math.radians(35)))


L_LAYOUT = Lesson(
    "city_1_layout", "City 1 · Street Layout", 3,
    """Your second world: a city street at night, with buildings generated from a modular kit. Cities follow
standards (lane widths, kerb heights, pavement widths), so the blockout uses real ones: a 7 m two-lane
road, 15 cm kerbs, 3 m pavements, and 10 x 8 m plots where the buildings will stand.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=15, setup=setup_city,
    goals=["Real street dimensions", "Collections for a big scene", "Typed scales and moves",
           "Plots as placeholders for generated buildings"],
    steps=[
        Step("The plan", """The street runs along the X axis, 60 m long:

• ROAD: 7 m wide (two 3.5 m lanes), from Y -3.5 to 3.5
• PAVEMENTS: 3 m wide, 15 cm high (a standard kerb), on both sides
• PLOTS: 10 x 8 m footprints behind the pavements, where buildings will be generated

Type every number: G Y 5 Enter, not dragging."""),
        Step("A Street collection", """Outliner > right-click > New Collection, name it "Street" and
click it to make it active.""",
             chk_coll_active("Street"), menu="Outliner > right-click > New Collection", solve=solve_coll("Street")),
        Step("The road", """Shift+A > Mesh > Plane. S X 30, S Y 3.5 (the plane starts 2 m wide, so that
gives 60 x 7 m). Ctrl+A > Scale. Name it "Road".""",
             chk_box("road", "Street"), keys="Shift A > Plane · S X 30 · S Y 3.5 · Ctrl A > Scale",
             solve=_solve_box("road", "Street", plane=True), mode='OBJECT'),
        Step("The north pavement", """Shift+A > Mesh > Cube. S X 30, S Y 1.5, S Z 0.075 (60 x 3 m, 15 cm
high). Move it beside the road: G Y 5, G Z 0.075. Apply scale.""",
             chk_box("walk_n", "Street"), keys="Cube · S X 30 · S Y 1.5 · S Z 0.075 · G Y 5 · G Z 0.075 · Ctrl A",
             solve=_solve_box("walk_n", "Street"), mode='OBJECT'),
        Step("The south pavement", """Duplicate it to the other side: Shift+D, Y, -10, Enter.""",
             chk_box("walk_s", "Street"), keys="Shift D · Y · -10 · Enter",
             solve=_solve_box("walk_s", "Street"), mode='OBJECT'),
        Step("A building plot", """Shift+A > Mesh > Plane, S X 5, S Y 4 (10 x 8 m). Move it behind the
north pavement, level with its top: G X -22, G Y 10.5, G Z 0.15. Apply scale and name it "Plot".

A building will grow out of this plot in chapter 3.""",
             chk_box("plot", "Street"), keys="Plane · S X 5 · S Y 4 · G X -22 · G Y 10.5 · G Z 0.15 · Ctrl A",
             solve=_solve_box("plot", "Street", plane=True), mode='OBJECT'),
        Step("Save the project", """Ctrl+S and save as city_block.blend.""", interactive=True),
    ],
    outro="A street built to real standards. Next: the modular kit the buildings are made from.",
)


# ===========================================================================
# Chapter 2 - A modular kit
# ===========================================================================

def _module(s):
    return s.obj("module", 'MESH')


def _origin_at_base(o):
    mn, mx = H.bounds(o)
    loc = o.matrix_world.translation
    return abs(loc.z - mn.z) < 0.05 and abs(loc.x - (mn.x + mx.x) / 2) < 0.1 and abs(loc.y - (mn.y + mx.y) / 2) < 0.1


def chk_module(s):
    o = _find(s, "module", pos=1.0)
    if o is None or not _applied(o) or not in_coll(o, "Kit") or not _origin_at_base(o):
        return False
    s.bind("module", o)
    return True


def solve_module(s):
    o = make_box(s, "module", "Kit")
    s.scene.cursor.location = (0, 40, 0)
    op(s, bpy.ops.object.origin_set, type='ORIGIN_CURSOR')
    s.scene.cursor.location = (0, 0, 0)


def _recessed(o):
    """Faces on the long sides that sit 0.1-0.35 m behind the wall."""
    out = []
    with H.read_bm(o) as bm:
        for f in bm.faces:
            if abs(f.normal.y) > 0.9:
                y = abs(f.calc_center_median().y)
                if 3.65 <= y <= 3.9:
                    out.append((f.index, f.material_index))
    return out


def chk_windows(s):
    o = _module(s)
    return bool(o and o.mode == 'OBJECT' and len(_recessed(o)) >= 6)


def solve_windows(s):
    o = _module(s)
    with H.edit_bm(s, o) as bm:
        H.loop_cut(bm, 'x', cuts=3)
        sides = [f for f in bm.faces if abs(f.normal.y) > 0.9]
        bmesh.ops.inset_individual(bm, faces=sides, thickness=0.5, depth=-0.2)
    H.set_mode(s, o, 'OBJECT')


def _glass_ok(o):
    rec = _recessed(o)
    if len(rec) < 6 or len(o.material_slots) < 2:
        return False
    with H.read_bm(o) as bm:
        wall = {f.material_index for f in bm.faces if abs(f.normal.y) > 0.9 and abs(f.calc_center_median().y) > 3.95}
    glass = {mi for _, mi in rec}
    if len(glass) != 1 or glass & wall:
        return False
    m = o.material_slots[next(iter(glass))].material
    p = H.principled(m)
    return bool(p and p.inputs["Roughness"].default_value <= 0.2)


def chk_glass(s):
    o = _module(s)
    return bool(o and o.mode == 'OBJECT' and _glass_ok(o))


def _city_mats():
    wall = bpy.data.materials.get("Brick Wall") or H.new_material("Brick Wall", (0.32, 0.12, 0.08), 0.85)
    glass = bpy.data.materials.get("Window Glass") or H.new_material("Window Glass", (0.02, 0.025, 0.03), 0.05, 0.0)
    roof = bpy.data.materials.get("Roof") or H.new_material("Roof", (0.12, 0.12, 0.13), 0.8)
    return wall, glass, roof


def solve_glass(s):
    o = _module(s)
    H.set_mode(s, o, 'OBJECT')
    wall, glass, _ = _city_mats()
    o.data.materials.clear()
    o.data.materials.append(wall)
    o.data.materials.append(glass)
    rec = {i for i, _ in _recessed(o)}
    for p in o.data.polygons:
        p.material_index = 1 if p.index in rec else 0
    s.data["glass"] = glass.name


def chk_roof(s):
    o = _find(s, "roof", tol=0.2, pos=1.0)
    if o is None or not _applied(o) or not in_coll(o, "Kit") or not _origin_at_base(o):
        return False
    s.bind("roof", o)
    return True


def solve_roof(s):
    o = make_box(s, "roof", "Kit")
    s.scene.cursor.location = (14, 40, 0)
    op(s, bpy.ops.object.origin_set, type='ORIGIN_CURSOR')
    s.scene.cursor.location = (0, 0, 0)
    H.assign_material(o, _city_mats()[2])


L_KIT = Lesson(
    "city_2_kit", "City 2 · A Modular Building Kit", 3,
    """City buildings repeat: floor after floor of the same windows. So instead of modelling buildings,
artists model a kit of modules, here one floor and one roof, and stack them. You'll model a 10 x 8 x 3.2 m
floor with a row of recessed windows on both long sides, give the windows glass, and make a roof slab.
Each piece gets its origin at the base centre so it stacks cleanly.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=20,
    goals=["Module sizes that tile (3.2 m floors)", "Origins for stacking", "Loop cuts for window columns",
           "Individual inset with depth", "Material slots and Assign"],
    steps=[
        Step("A Kit collection", """Make a new collection "Kit" and make it active. The kit is built off to
the side at Y = 40, away from the street.""",
             chk_coll_active("Kit"), menu="Outliner > right-click > New Collection", solve=solve_coll("Kit")),
        Step("The floor block", """Put the 3D cursor at (0, 40, 0) (N panel > View > 3D Cursor). Add a cube,
S X 5, S Y 4, S Z 1.6 (10 x 8 x 3.2 m), then G Z 1.6 so it stands on the cursor. Apply scale, then
Object > Set Origin > Origin to 3D Cursor so the origin is at the base centre. Name it "Floor Module".""",
             chk_module, keys="Cursor (0,40,0) · Cube · S X 5 · S Y 4 · S Z 1.6 · G Z 1.6 · Ctrl A · Origin to 3D Cursor",
             solve=solve_module, mode='OBJECT',
             hint="3.2 m per floor is a typical floor-to-floor height (ceiling plus the floor slab)."),
        Step("Windows", """Tab into Edit Mode. Ctrl+R over one of the top edges that runs along X, scroll
to 3 cuts and click twice. That splits the long sides into 4 columns. Face select (3), select the 8 column
faces on the two long sides, press I, then I again (individual), type 0.5. Then Alt+E > Extrude Faces
Along Normals, -0.2: the windows sink 20 cm into the wall. Tab out.""",
             chk_windows, keys="Tab · Ctrl R (3 cuts) · 3 · select side faces · I I 0.5 · Alt E > Along Normals -0.2",
             solve=solve_windows),
        Step("Wall and glass", """In the Material tab make two slots: a "Brick Wall" material (dull
red-brown, Roughness 0.85) and "Window Glass" (very dark, Roughness 0.05). In Edit Mode select the 8 window
faces, pick the glass slot and click Assign. Tab out.""",
             chk_glass, menu="Material > + slot · New · Edit Mode: select windows · Assign",
             solve=solve_glass,
             hint="Select one window face, then Select > Select Similar > Normal and Coplanar to grab them faster."),
        Step("A roof slab", """With the cursor at (14, 40, 0) add a cube: S X 5.2, S Y 4.2, S Z 0.25,
G Z 0.25 (10.4 x 8.4 x 0.5 m, a little wider than the floor so it overhangs). Apply scale, Origin to 3D
Cursor, name it "Roof Module" and give it a dark grey material.""",
             chk_roof, keys="Cursor (14,40,0) · Cube · S X 5.2 · S Y 4.2 · S Z 0.25 · G Z 0.25 · Ctrl A · Origin to Cursor",
             solve=solve_roof, mode='OBJECT'),
    ],
    outro="Two modules with clean origins and real sizes. Next: a generator that stacks them into "
          "buildings of any height.",
)


# ===========================================================================
# Chapter 3 - The building generator
# ===========================================================================

def _plot(s):
    return s.obj("plot", 'MESH')


def _bgroup(s):
    m = H.mod(_plot(s), 'NODES')
    return m.node_group if m else None


def _io(t):
    return H.first(H.nodes_of(t, 'NodeGroupInput')), H.first(H.nodes_of(t, 'NodeGroupOutput'))


def chk_gn(s):
    return _bgroup(s) is not None


def solve_gn(s):
    p = _plot(s)
    H.set_mode(s, H.active(s), 'OBJECT')
    m = H.mod(p, 'NODES') or p.modifiers.new("Building", 'NODES')
    if m.node_group is None:
        g = bpy.data.node_groups.new("Building", 'GeometryNodeTree')
        g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        i.location, o.location = (-900, 0), (700, 0)
        g.links.new(i.outputs[0], o.inputs[0])
        m.node_group = g


def _line(t):
    return H.first(H.nodes_of(t, 'GeometryNodeMeshLine')) if t else None


def chk_floors(s):
    t = _bgroup(s)
    ln = _line(t)
    if not ln or not ln.inputs["Count"].is_linked:
        return False
    l = ln.inputs["Count"].links[0]
    return (l.from_node.bl_idname == 'NodeGroupInput' and l.from_socket.name == "Floors"
            and abs(ln.inputs["Offset"].default_value[2] - FLOOR_H) < 0.05)


def _floors_socket(t):
    for it in t.interface.items_tree:
        if getattr(it, "in_out", "") == 'INPUT' and it.name == "Floors":
            return it
    it = t.interface.new_socket("Floors", in_out='INPUT', socket_type='NodeSocketInt')
    it.default_value = 4
    it.min_value = 1
    return it


def build_floors(s):
    t = _bgroup(s)
    _floors_socket(t)
    i, _ = _io(t)
    ln = _node(t, 'GeometryNodeMeshLine', (-500, 200))
    ln.mode = 'OFFSET'
    ln.inputs["Offset"].default_value = (0, 0, FLOOR_H)
    t.links.new(i.outputs["Floors"], ln.inputs["Count"])
    for m in [m for o in s.scene.objects for m in o.modifiers if m.type == 'NODES' and m.node_group == t]:
        if (_gn_get(m, "Floors") or 0) < 2:
            _gn_set(m, "Floors", 5)


def _iop(t):
    return H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints')) if t else None


def chk_stack(s):
    t = _bgroup(s)
    iop, ln = _iop(t), _line(t)
    _, out = _io(t) if t else (None, None)
    if not (iop and ln and out):
        return False
    pts = [n for n, _ in _upstream(iop.inputs["Points"])]
    infos = [n for n, _ in _upstream(iop.inputs["Instance"]) if n.bl_idname == 'GeometryNodeObjectInfo']
    feeds = iop in [n for n, _ in _upstream(out.inputs[0])]
    return ln in pts and feeds and any(n.inputs["Object"].default_value == _module(s) for n in infos)


def build_stack(s):
    t = _bgroup(s)
    _, out = _io(t)
    ln = _line(t)
    info = _node(t, 'GeometryNodeObjectInfo', (-500, -100), "floor")
    info.inputs["Object"].default_value = _module(s)
    info.inputs["As Instance"].default_value = True
    iop = _node(t, 'GeometryNodeInstanceOnPoints', (-200, 150))
    t.links.new(ln.outputs[0], iop.inputs["Points"])
    t.links.new(info.outputs["Geometry"], iop.inputs["Instance"])
    if not H.nodes_of(t, 'GeometryNodeJoinGeometry'):
        t.links.new(iop.outputs[0], out.inputs[0])


def chk_roof_on_top(s):
    t = _bgroup(s)
    if not t:
        return False
    _, out = _io(t)
    up = _upstream(out.inputs[0])
    nodes = [n for n, _ in up]
    tr = next((n for n in nodes if n.bl_idname == 'GeometryNodeTransform'), None)
    if not tr or not tr.inputs["Translation"].is_linked:
        return False
    ids = _up_ids(tr.inputs["Translation"])
    roof_info = [n for n, _ in _upstream(tr.inputs["Geometry"]) if n.bl_idname == 'GeometryNodeObjectInfo'
                 and n.inputs["Object"].default_value == s.obj("roof")]
    return bool(roof_info) and 'ShaderNodeMath' in ids and _iop(t) in nodes and \
        any(n.bl_idname == 'GeometryNodeJoinGeometry' for n in nodes)


def build_roof_on_top(s):
    t = _bgroup(s)
    i, out = _io(t)
    iop = _iop(t)
    info = _node(t, 'GeometryNodeObjectInfo', (-500, -450), "roof")
    info.inputs["Object"].default_value = s.obj("roof")
    info.inputs["As Instance"].default_value = True
    mul = _node(t, 'ShaderNodeMath', (-500, -700), "height")
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = FLOOR_H
    comb = _node(t, 'ShaderNodeCombineXYZ', (-300, -700))
    tr = _node(t, 'GeometryNodeTransform', (-100, -450))
    join = _node(t, 'GeometryNodeJoinGeometry', (300, 0))
    t.links.new(i.outputs["Floors"], mul.inputs[0])
    t.links.new(mul.outputs[0], comb.inputs["Z"])
    t.links.new(comb.outputs[0], tr.inputs["Translation"])
    t.links.new(info.outputs["Geometry"], tr.inputs["Geometry"])
    for l in list(join.inputs[0].links):
        t.links.remove(l)
    t.links.new(iop.outputs[0], join.inputs[0])
    t.links.new(tr.outputs[0], join.inputs[0])
    t.links.new(join.outputs[0], out.inputs[0])


def _buildings(s):
    t = _bgroup(s)
    out = []
    if not t:
        return out
    for o in H.user_objects(s, 'MESH'):
        for m in o.modifiers:
            if m.type == 'NODES' and m.node_group == t:
                out.append((o, _gn_get(m, "Floors")))
    return out


def chk_street(s):
    b = _buildings(s)
    ys = [o.matrix_world.translation.y for o, _ in b]
    floors = {f for _, f in b if f}
    return len(b) >= 5 and len(floors) >= 3 and any(y > 6 for y in ys) and any(y < -6 for y in ys)


def solve_street(s):
    src = _plot(s)
    H.set_mode(s, H.active(s), 'OBJECT')
    have = {(round(o.location.x), round(o.location.y)) for o, _ in _buildings(s)}
    coll = src.users_collection[0]
    for x, y, floors in PLOTS:
        if (round(x), round(y)) in have:
            o = next(o for o, _ in _buildings(s) if (round(o.location.x), round(o.location.y)) == (round(x), round(y)))
        else:
            o = src.copy()
            coll.objects.link(o)
            o.location = (x, y, KERB)
        _gn_set(H.mod(o, 'NODES'), "Floors", floors)


def _kit_lc(s):
    c = _find_coll(s, "Kit")
    if not c:
        return None

    def walk(lc):
        if lc.collection == c:
            return lc
        for ch in lc.children:
            r = walk(ch)
            if r:
                return r
        return None
    return walk(s.view_layer.layer_collection)


def chk_kit_hidden(s):
    lc = _kit_lc(s)
    return bool(lc and lc.exclude)


def solve_kit_hidden(s):
    _kit_lc(s).exclude = True
    ensure_coll(s, "Street")


L_GEN = Lesson(
    "city_3_generator", "City 3 · The Building Generator", 4,
    """Now the clever part. A Geometry Nodes generator on the plot stacks floor modules on top of each other
and caps them with the roof. The number of floors is an input on the modifier, so one node setup makes
buildings of any height. Duplicate the plot, change one number, and you have a different building.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=25,
    goals=["Group inputs exposed on the modifier", "Mesh Line as a row of points",
           "Object Info + Instance on Points", "Math to place the roof", "One node group, many objects"],
    steps=[
        Step("Geometry Nodes on the plot", """Select the Plot, open the Geometry Nodes workspace and click
New. Name the node group "Building". The Group Input and Output just pass the plane through for now.""",
             chk_gn, menu="Geometry Nodes workspace > New", solve=solve_gn, mode='OBJECT'),
        Step("A Floors input", """Add Shift+A > Mesh > Mesh Line. Set Offset to X 0, Y 0, Z 3.2: one point per
floor, 3.2 m apart. Now drag from the Group Input's empty socket to the Mesh Line's Count. That makes a
new input. Rename it "Floors" (N panel in the node editor > Group tab). It appears on the modifier: set it to 5.""",
             chk_floors, keys="Shift A > Mesh > Mesh Line · drag empty socket → Count · rename Floors",
             solve=build_floors,
             tip="Exposed inputs are how you make tools other people can use without opening the nodes."),
        Step("Stack the floors", """Add Object Info (pick Floor Module, tick As Instance) and Instance on
Points. Mesh Line → Points, Object Info Geometry → Instance, Instances → Group Output. Five floors stand on
the plot. Change Floors on the modifier and the building grows and shrinks.""",
             chk_stack, solve=build_stack),
        Step("A roof on top", """The roof must sit at Floors x 3.2 m. Add a second Object Info (Roof Module, As
Instance), a Transform Geometry node, a Math node (Multiply, 3.2) and a Combine XYZ:
Floors → Multiply → Combine XYZ Z → Transform Translation, Roof Object Info Geometry → Transform Geometry.
Then a Join Geometry: floors + transformed roof → Group Output.""",
             chk_roof_on_top, solve=build_roof_on_top,
             hint="Exposed inputs can be used in several places: drag another link from the same Floors socket."),
        Step("A street of buildings", """Select the plot and Shift+D to copy it to the other plots: along
the north side at X -11, 0, 11, 22 (Y 10.5), and along the south side (Y -10.5). Copies share the same
node group, but each has its own Floors value: give them different heights, between 3 and 11 floors.""",
             chk_street, keys="Shift D · X 11 · Enter · change Floors on the modifier", solve=solve_street,
             mode='OBJECT',
             hint="You need at least 5 buildings, on both sides of the street, with 3 or more different heights."),
        Step("Hide the kit", """In the Outliner untick the Kit collection's checkbox. The generators
still read the modules, but the originals at Y = 40 disappear.""",
             chk_kit_hidden, keys="Outliner: untick Kit", solve=solve_kit_hidden),
        Step("Ideas for more variety", """• Add a second floor module (different windows) and a Random
Value → Switch to pick between them per floor
• A ground-floor "shop" module with big windows, placed only at floor 0
• A Width input that changes the plot and stretches the modules
Studios build whole cities this way: a few kits, lots of generated buildings."""),
    ],
    outro="One node group and a handful of numbers make a whole street. Change the kit and every building "
          "updates.",
)


# ===========================================================================
# Chapter 4 - Street details
# ===========================================================================

def _dashes(s):
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if not a or a.count < 8:
            continue
        mn, mx = H.bounds(o)
        d, c = mx - mn, (mn + mx) / 2
        step_ok = (a.use_constant_offset and 4 <= a.constant_offset_displace[0] <= 8) or \
                  (a.use_relative_offset and a.relative_offset_displace[0] >= 1.5)
        if 1.5 <= d.x <= 4 and 0.08 <= d.y <= 0.3 and abs(c.y) < 0.4 and step_ok:
            return o
    return None


def chk_dashes(s):
    o = _dashes(s)
    if o:
        s.bind("dashes", o)
    return o is not None


def solve_dashes(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Details")
    op(s, bpy.ops.mesh.primitive_plane_add, size=1, location=(-28.5, 0, 0.005))
    o = H.active(s)
    o.scale = (3, 0.15, 1)
    op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    o.name = "Centre Line"
    a = o.modifiers.new("Array", 'ARRAY')
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (6, 0, 0)
    a.count = 10
    H.assign_material(o, bpy.data.materials.get("Road Paint") or H.new_material("Road Paint", (0.8, 0.8, 0.75), 0.6))
    s.bind("dashes", o)


def _lamp_ok(o, side):
    mn, mx = H.bounds(o)
    loc = o.matrix_world.translation
    return (4.0 <= mx.z - mn.z <= 6.5 and abs(mn.z - KERB) < 0.12 and abs(loc.z - mn.z) < 0.1
            and 3.4 <= loc.y * side <= 6.6)


def _lamps(s, side):
    return [o for o in H.user_objects(s, 'MESH') if _lamp_ok(o, side)]


def chk_lamp(s):
    ls = _lamps(s, 1)
    if ls:
        s.bind("lamp", ls[0])
    return bool(ls)


def _lamp_mats():
    pole = bpy.data.materials.get("Lamp Pole") or H.new_material("Lamp Pole", (0.04, 0.045, 0.05), 0.5, 0.8)
    light = bpy.data.materials.get("Lamp Light") or H.new_material("Lamp Light", (1.0, 0.9, 0.75), 0.3)
    return pole, light


def solve_lamp(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Details")
    pole_m, light_m = _lamp_mats()
    me = bpy.data.meshes.new("Street Lamp")
    bm = bmesh.new()
    pole = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.09, radius2=0.07, depth=5.0)
    bmesh.ops.translate(bm, vec=(0, 0, 2.5), verts=pole["verts"])
    arm = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.08, 1.3, 0.08), verts=arm["verts"])
    bmesh.ops.translate(bm, vec=(0, -0.6, 4.95), verts=arm["verts"])
    head = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.3, 0.55, 0.12), verts=head["verts"])
    bmesh.ops.translate(bm, vec=(0, -1.25, 4.88), verts=head["verts"])
    hv = set(head["verts"])
    for f in bm.faces:
        f.material_index = 1 if f.verts[0] in hv else 0
    bm.to_mesh(me)
    bm.free()
    me.materials.append(pole_m)
    me.materials.append(light_m)
    o = bpy.data.objects.new("Street Lamp", me)
    o.location = (-25, 4.2, KERB)
    ensure_coll(s, "Details").objects.link(o)
    H.make_active(s, o)
    s.bind("lamp", o)


def _arrayed(o):
    a = H.mod(o, 'ARRAY') if o else None
    return bool(a and a.count >= 4 and ((a.use_constant_offset and 8 <= abs(a.constant_offset_displace[0]) <= 16)
                                         or (a.use_relative_offset and abs(a.relative_offset_displace[0]) >= 4)))


def chk_lamp_row(s):
    return any(_arrayed(o) for o in _lamps(s, 1))


def solve_lamp_row(s):
    o = s.obj("lamp")
    a = H.mod(o, 'ARRAY') or o.modifiers.new("Array", 'ARRAY')
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (12.5, 0, 0)
    a.count = 5


def chk_lamp_south(s):
    return any(_arrayed(o) for o in _lamps(s, -1))


def solve_lamp_south(s):
    src = s.obj("lamp")
    H.set_mode(s, H.active(s), 'OBJECT')
    o = src.copy()
    src.users_collection[0].objects.link(o)
    o.location = (src.location.x + 50, -src.location.y, src.location.z)
    o.rotation_euler.z = math.radians(180)
    s.bind("lamp_s", o)


L_DETAILS = Lesson(
    "city_4_details", "City 4 · Street Details", 3,
    """Small repeated details make a street look real: road markings, street lamps at regular spacing.
You'll make the dashed centre line and a row of street lamps with Array modifiers, so each is one object
with one setting to tweak.""",
    track=TRACK, project=PROJECT, chapter=4, minutes=15,
    goals=["Constant-offset arrays", "Real spacing (dashes, lamp posts)", "Modelling a lamp to scale",
           "Rotating a copy to face the other way"],
    steps=[
        Step("A Details collection", """Make a new collection "Details" and make it active.""",
             chk_coll_active("Details"), solve=solve_coll("Details")),
        Step("Dashed centre line", """Add a Plane at X -28.5, Y 0, Z 0.005 (just above the road to avoid
flicker). S X 1.5, S Y 0.075 gives a 3 m x 15 cm dash. Apply scale. Add an Array modifier: untick Relative
Offset, tick Constant Offset with Distance X 6 m, Count 10. Give it an off-white "Road Paint" material.""",
             chk_dashes, keys="Plane · S X 1.5 · S Y 0.075 · Ctrl A · Array: Constant Offset X 6, Count 10",
             solve=solve_dashes, mode='OBJECT',
             tip="Real dashes are often 3 m long with 6-9 m gaps. Real numbers make it look right."),
        Step("A street lamp", """Model a lamp at the kerb of the north pavement (cursor at X -25, Y 4.2,
Z 0.15):
• a Cylinder pole, radius 0.09, 5 m tall, standing on the pavement
• a thin cube arm reaching about 1.3 m out over the road (-Y) at the top
• a flat box head at the end of the arm
Join them, set the origin to the 3D cursor (the base), and give the head its own "Lamp Light" material.""",
             chk_lamp, keys="Cylinder + cubes · Ctrl J · Origin to 3D Cursor", solve=solve_lamp, mode='OBJECT',
             hint="The lamp should be 4-6.5 m tall, standing on the pavement (its lowest point at Z 0.15)."),
        Step("A row of lamps", """Add an Array to the lamp: Constant Offset X 12.5 m, Count 5. Street lamps are
usually 25-40 m apart. This street is short, so they're a bit closer.""",
             chk_lamp_row, menu="Add Modifier > Generate > Array · Constant Offset X 12.5 · Count 5",
             solve=solve_lamp_row),
        Step("Lamps on the other side", """Shift+D the lamp row, move it to the south pavement (Y -4.2)
and shift it along X so the lamps alternate with the north side. Rotate it R Z 180 so the arms reach over
the road.""",
             chk_lamp_south, keys="Shift D · Y -8.4 · R Z 180 · G X", solve=solve_lamp_south, mode='OBJECT'),
    ],
    outro="Markings and lamps in rhythm along the street. Next: night falls.",
)


# ===========================================================================
# Chapter 5 - Night lighting
# ===========================================================================

def chk_cycles(s):
    return s.scene.render.engine == 'CYCLES'


def chk_night(s):
    w = s.scene.world
    bg = H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground')) if w and w.node_tree else None
    if not bg or bg.inputs["Color"].is_linked:
        return False
    r, g, b = bg.inputs["Color"].default_value[:3]
    lum = (0.2 * r + 0.7 * g + 0.1 * b) * bg.inputs["Strength"].default_value
    return lum < 0.03 and b > r


def solve_night(s):
    w = s.scene.world
    bg = H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground'))
    for l in list(bg.inputs["Color"].links):
        w.node_tree.links.remove(l)
    bg.inputs["Color"].default_value = (0.006, 0.01, 0.03, 1)
    bg.inputs["Strength"].default_value = 1.0


def _moon(s):
    return next((o for o in H.user_objects(s, 'LIGHT') if o.data.type == 'SUN'), None)


def chk_moon(s):
    o = _moon(s)
    if not o:
        return False
    c = o.data.color
    return o.data.energy <= 0.5 and c[2] > c[0] + 0.05


def solve_moon(s):
    o = _moon(s)
    if o is None:
        o = add_light(s, "Moon", 'SUN', 0.15)
    o.name = "Moon"
    o.data.energy = 0.15
    o.data.color = (0.6, 0.7, 1.0)


def chk_lamp_glow(s):
    m = bpy.data.materials.get("Lamp Light")
    for o in H.user_objects(s, 'MESH'):
        if _lamp_ok(o, 1) or _lamp_ok(o, -1):
            for sl in o.material_slots:
                p = H.principled(sl.material)
                if p and p.inputs["Emission Strength"].default_value >= 5 and \
                        max(p.inputs["Emission Color"].default_value[:3]) > 0.5:
                    return True
    return False


def solve_lamp_glow(s):
    m = _lamp_mats()[1]
    p = H.principled(m)
    p.inputs["Emission Color"].default_value = (1.0, 0.75, 0.45, 1)
    p.inputs["Emission Strength"].default_value = 30.0


def _glass(s):
    o = _module(s)
    if o is None or len(o.material_slots) < 2:
        return None
    return o.material_slots[1].material


def chk_windows_lit(s):
    p = H.principled(_glass(s))
    if not p or not p.inputs["Emission Strength"].is_linked:
        return False
    c = p.inputs["Emission Color"].default_value
    return 'ShaderNodeObjectInfo' in _up_ids(p.inputs["Emission Strength"]) and c[0] > c[2]


def solve_windows_lit(s):
    m = _glass(s)
    t = m.node_tree
    p = H.principled(m)
    p.inputs["Emission Color"].default_value = (1.0, 0.7, 0.4, 1)
    info = _node(t, 'ShaderNodeObjectInfo', (-800, -200))
    ramp = _node(t, 'ShaderNodeValToRGB', (-600, -200))
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[-1].position = 0.55
    mul = _node(t, 'ShaderNodeMath', (-300, -200))
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1.2
    t.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], mul.inputs[0])
    t.links.new(mul.outputs[0], p.inputs["Emission Strength"])


def chk_pavement(s):
    for k in ("walk_n", "walk_s"):
        o = s.obj(k)
        m = H.material(o) if o else None
        if not m:
            return False
        r, g, b = H.base_color(m)
        if max(r, g, b) > 0.4 or min(r, g, b) < 0.05:
            return False
    return True


def solve_pavement(s):
    m = bpy.data.materials.get("Pavement Concrete") or H.new_material("Pavement Concrete", (0.17, 0.165, 0.16), 0.75)
    p = H.principled(m)
    p.inputs["Base Color"].default_value = (0.17, 0.165, 0.16, 1)
    for k in ("walk_n", "walk_s"):
        H.assign_material(s.obj(k), m)


def chk_wet(s):
    road = s.obj("road")
    p = H.principled(H.material(road)) if road else None
    if not p or not p.inputs["Roughness"].is_linked:
        return False
    r, g, b = p.inputs["Base Color"].default_value[:3]
    return 'ShaderNodeTexNoise' in _up_ids(p.inputs["Roughness"]) and max(r, g, b) < 0.15


def solve_wet(s):
    road = s.obj("road")
    if H.material(road) is None:
        H.assign_material(road, H.new_material("Wet Asphalt", (0.03, 0.03, 0.032), 0.4))
    m = H.material(road)
    t = m.node_tree
    p = H.principled(m)
    p.inputs["Base Color"].default_value = (0.03, 0.03, 0.032, 1)
    n = _node(t, 'ShaderNodeTexNoise', (-800, 0), "puddles")
    n.inputs["Scale"].default_value = 10.0
    n.inputs["Detail"].default_value = 4.0
    r = _node(t, 'ShaderNodeValToRGB', (-550, 0), "puddle ramp")
    el = r.color_ramp.elements
    el[0].position, el[-1].position = 0.45, 0.55
    el[0].color, el[-1].color = (0.05, 0.05, 0.05, 1), (0.55, 0.55, 0.55, 1)
    t.links.new(n.outputs["Fac"], r.inputs["Fac"])
    t.links.new(r.outputs["Color"], p.inputs["Roughness"])


L_NIGHT = Lesson(
    "city_5_night", "City 5 · Night Lighting", 4,
    """At night the city lights itself: street lamps, lit windows, and their reflections on a wet road.
You'll darken the sky, turn the sun into a faint moon, make the lamps glow, light a random mix of
windows with one trick (Object Info > Random), and wet the road so it reflects everything.""",
    track=TRACK, project=PROJECT, chapter=5, minutes=20,
    goals=["Night sky and moonlight", "Emissive materials as light sources (Cycles light tree)",
           "Object Info > Random for per-instance variation", "Wet asphalt with a roughness mask"],
    steps=[
        Step("Switch to Cycles", """Night scenes light themselves with glowing materials. Cycles lets them
light the scene for real. Render Properties > Render Engine: Cycles, then Rendered view.""",
             chk_cycles, menu="Properties > Render > Render Engine: Cycles", solve=lambda s: set_engine(s, 'CYCLES')),
        Step("Night falls", """World Properties > Surface: set Color to a very dark blue (about R 0.006,
G 0.01, B 0.03). The night sky is never black. Its deep blue gives the shadows their colour.""",
             chk_night, menu="World > Surface > Color", solve=solve_night),
        Step("Moonlight", """Select the Work Light (a Sun), rename it "Moon", set Strength to 0.15 and its
colour to a pale blue. Moonlight is about a million times dimmer than sunlight, so here it just gives a
cool outline to the rooftops.""",
             chk_moon, menu="Light > Strength 0.15 · Color pale blue", solve=solve_moon),
        Step("Lamps on", """In the "Lamp Light" material set Emission Color to warm orange and Emission
Strength to about 30. Cycles' light tree treats glowing surfaces as real lights, so the lamps light the
pavement without any lamp objects.""",
             chk_lamp_glow, menu="Material Lamp Light > Emission Color · Strength 30", solve=solve_lamp_glow),
        Step("Some windows lit", """In the Window Glass material (on the Floor Module) set Emission Color to
warm yellow. Then: Shift+A > Input > Object Info, Random → Color Ramp (Interpolation: Constant, white
stop at 0.55) → Math Multiply 1.2 → Emission Strength.

Random gives every instance (every floor of every building) its own number, so the ramp switches some
floors on and leaves others dark.""",
             chk_windows_lit, solve=solve_windows_lit,
             tip="Object Info > Random is the standard trick for variety across instances and particles."),
        Step("Concrete pavements", """Give the north pavement a "Pavement Concrete" material: mid-dark grey (about
0.17), Roughness 0.75. Then select the south pavement, then Shift+click the north one (active) and press
Ctrl+L > Link Materials to share it.""",
             chk_pavement, keys="Material > New · select both (north last) · Ctrl L > Link Materials",
             solve=solve_pavement, mode='OBJECT'),
        Step("A wet road", """Give the Road a material: almost black Base Color. For Roughness use a Noise
Texture (Scale 10) → Color Ramp with stops at 0.45 (dark) and 0.55 (light grey). Dark areas are smooth
puddles that mirror the lamps, light areas are rough asphalt.""",
             chk_wet, solve=solve_wet),
    ],
    outro="Lamps, windows and puddles light the street. Last chapter: the shot.",
)


# ===========================================================================
# Chapter 6 - The street shot
# ===========================================================================

CAM_LOC = (-27.0, -1.6, 1.4)
CAM_TARGET = (0.0, 2.0, 4.5)


def chk_camera(s):
    c = s.scene.camera
    if c is None or H.is_ref(c):
        return False
    loc = c.matrix_world.translation
    fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return abs(loc.y) < 4 and 0.4 < loc.z < 2.5 and abs(fwd.x) > 0.75 and 18 <= c.data.lens <= 40


def solve_camera(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = CAM_LOC
    c.rotation_euler = _aim(CAM_LOC, CAM_TARGET)
    c.data.lens = 24
    s.scene.camera = c


def chk_samples(s):
    cy = s.scene.cycles
    return cy.use_adaptive_sampling and cy.adaptive_threshold >= 0.015 and 200 <= cy.samples <= 512 and cy.use_denoising


def solve_samples(s):
    cy = s.scene.cycles
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.samples = 256
    cy.use_denoising = True
    r = s.scene.render
    r.resolution_x, r.resolution_y = 1920, 1080


L_SHOT = Lesson(
    "city_6_shot", "City 6 · The Street Shot", 4,
    """A low camera in the middle of the street, wide lens, looking down the row of buildings. The lamps
lead the eye into the distance and the wet road doubles every light. You'll frame it, set up the render,
add a soft glow in the compositor and render.""",
    track=TRACK, project=PROJECT, chapter=6, minutes=15,
    goals=["Low, wide street-level cameras", "Leading lines", "Noise threshold for night renders",
           "Bloom glare in the compositor"],
    steps=[
        Step("Find the shot", """Stand in the street at the west end, about 1.4 m up, looking east along the
road (+X), tilted slightly up at the buildings. Ctrl+Alt+Numpad 0 snaps a camera to your view. Use a wide
24 mm lens: the converging lines of kerbs, dashes and lamps pull the eye down the street.""",
             chk_camera, keys="Navigate · Ctrl Alt Numpad 0 · Focal Length 24", solve=solve_camera,
             hint="The camera should be in the road (Y between -4 and 4), 0.4-2.5 m high, looking along X."),
        Step("Render settings", """Night renders are noisy. Render Properties > Sampling: Noise Threshold
0.02, Max Samples 256, Denoise on. Output: 1920 x 1080.""",
             chk_samples, menu="Render > Sampling: Noise Threshold 0.02 · 256 · Denoise", solve=solve_samples),
        Step("A glow around the lights", """Open the Compositing workspace, click New, and add Shift+A >
Filter > Glare between Render Layers and the output. Set Type to Bloom. Bright lamps and windows get a
soft halo, like a real camera lens at night.""",
             chk_glare_type, menu="Compositor > New · Shift A > Filter > Glare · Type: Bloom",
             solve=lambda s: (solve_new_comp(s), solve_glare_type(s))),
        Step("Render it", """F12, then Image > Save As. Your city is finished.""", interactive=True),
        Step("Where to go next", """• Add a second floor module and a Switch node so buildings mix two styles
• Cars: a simple box model, arrayed along a curve with a Curve modifier
• Rain: a particle-like Geometry Nodes setup of thin streaks, plus Fog Glow in the compositor
• Neon signs: Text objects with emission on the shop fronts"""),
    ],
    outro="A generated night street, lit by its own lamps and windows. Next in Year 3: a Stylised World.",
)


LESSONS = [L_LAYOUT, L_KIT, L_GEN, L_DETAILS, L_NIGHT, L_SHOT]
