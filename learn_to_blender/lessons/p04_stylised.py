"""Project: Stylised World - a toon island diorama, built over five chapters.

Year 3 (Scenes & Worlds). Not every world should look real. This project builds a small island with a
cottage in a cartoon style: chunky low-poly shapes, toon (cel) shading with Shader to RGB, inverted-hull
outlines, a gradient sky, banded toon water, metaball clouds and an orthographic "diorama" camera.
Everything is original and procedural. Toon shading needs EEVEE (Shader to RGB doesn't work in Cycles).

Layout (metres): rock 10 m across centred on the origin (z -1.5..1.5), grass cap on top (z 1.3..1.9),
cottage walls 3 x 3 x 2.4 m on the cap, a gable roof above, sea level at z 0.4.
"""

import random

from ._common import *
from .p01_subway import ensure_coll, chk_coll_active, solve_coll, in_coll

TRACK = "Year 3: Project · Stylised World"
PROJECT = "Stylised World"

SPEC = {   # key: (size, centre)
    "rock":  ((10, 10, 3), (0, 0, 0)),
    "cap":   ((10.6, 10.6, 0.6), (0, 0, 1.6)),
    "walls": ((3, 3, 2.4), (0, 0, 3.1)),
    "roof":  ((3.6, 3.6, 1.6), (0, 0, 5.1)),
}
NAMES = {"rock": "Island Rock", "cap": "Grass Cap", "walls": "Cottage", "roof": "Roof"}
SEA_Z = 0.4
COLOURS = {"cap": (0.25, 0.65, 0.2), "rock": (0.45, 0.38, 0.32), "walls": (0.95, 0.88, 0.7),
           "roof": (0.75, 0.2, 0.15)}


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


def _output(t):
    return next((n for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output), None) \
        or H.first(H.nodes_of(t, 'ShaderNodeOutputMaterial'))


def _surface_nodes(m):
    if not m or not m.node_tree:
        return []
    out = _output(m.node_tree)
    return [n for n, _ in _upstream(out.inputs["Surface"])] if out else []


def _find(s, key, tol=0.12, pos=0.4):
    size, centre = SPEC[key]
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d, c = mx - mn, (mn + mx) / 2
        if all(abs(d[i] - size[i]) <= max(tol * size[i], 0.08) for i in range(3)) and \
                (c - Vector(centre)).length <= pos:
            return o
    return None


def _obj(s, key):
    return s.obj(key, 'MESH')


# ===========================================================================
# Chapter 1 - Island & cottage
# ===========================================================================

def setup_island(s):
    ensure_world(s, (0.5, 0.65, 0.85), 1.0)
    set_engine(s, 'BLENDER_EEVEE')
    s.scene.cursor.location = (0, 0, 0)
    add_light(s, "Sun", 'SUN', 4.0, loc=(0, 0, 20), rot=(math.radians(50), 0, math.radians(-30)))


def chk_rock(s):
    o = _find(s, "rock")
    if o is None or H.counts(o)[0] > 60 or not in_coll(o, "Island"):
        return False
    s.bind("rock", o)
    return True


def solve_rock(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Island")
    op(s, bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=5, depth=3, location=(0, 0, 0))
    o = H.active(s)
    o.name = NAMES["rock"]
    s.bind("rock", o)


def _radius_spread(o):
    with H.read_bm(o) as bm:
        rs = [math.hypot(v.co.x, v.co.y) for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
    if not rs:
        return 0
    m = sum(rs) / len(rs)
    mz = sum(abs(z) for z in zs) / len(zs)
    return max((sum((r - m) ** 2 for r in rs) / len(rs)) ** 0.5,
               (sum((abs(z) - mz) ** 2 for z in zs) / len(zs)) ** 0.5)


def chk_rough(s):
    o = _obj(s, "rock")
    return bool(o and o.mode == 'OBJECT' and _radius_spread(o) > 0.08)


def solve_rough(s):
    o = _obj(s, "rock")
    rnd = random.Random(7)
    with H.edit_bm(s, o) as bm:
        for v in bm.verts:
            v.co += Vector((rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45), rnd.uniform(-0.3, 0.3)))
    H.set_mode(s, o, 'OBJECT')


def chk_part(key, maxv=60):
    def chk(s):
        o = _find(s, key)
        if o is None or H.counts(o)[0] > maxv or not in_coll(o, "Island"):
            return False
        s.bind(key, o)
        return True
    return chk


def solve_cap(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Island")
    op(s, bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=5.3, depth=0.6, location=(0, 0, 1.6))
    o = H.active(s)
    o.name = NAMES["cap"]
    s.bind("cap", o)


def solve_walls(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Island")
    op(s, bpy.ops.mesh.primitive_cube_add, size=1, location=SPEC["walls"][1])
    o = H.active(s)
    o.scale = SPEC["walls"][0]
    op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    o.name = NAMES["walls"]
    s.bind("walls", o)


def _ridge(o):
    with H.read_bm(o) as bm:
        top = max(v.co.z for v in bm.verts)
        xs = [v.co.x for v in bm.verts if v.co.z > top - 0.01]
    return xs and max(xs) - min(xs) < 0.25


def chk_roof(s):
    o = _find(s, "roof")
    if o is None or not in_coll(o, "Island") or o.mode != 'OBJECT' or not _ridge(o):
        return False
    s.bind("roof", o)
    return True


def solve_roof(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Island")
    op(s, bpy.ops.mesh.primitive_cube_add, size=1, location=SPEC["roof"][1])
    o = H.active(s)
    o.scale = SPEC["roof"][0]
    op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    o.name = NAMES["roof"]
    with H.edit_bm(s, o) as bm:
        top = max(v.co.z for v in bm.verts)
        for v in bm.verts:
            if v.co.z > top - 0.01:
                v.co.x = 0.0
    H.set_mode(s, o, 'OBJECT')
    s.bind("roof", o)


PARTS = ("rock", "cap", "walls", "roof")


def chk_bevels(s):
    return sum(1 for k in PARTS if _obj(s, k) and H.mod(_obj(s, k), 'BEVEL')) >= 4


def solve_bevels(s):
    for k in PARTS:
        o = _obj(s, k)
        b = H.mod(o, 'BEVEL') or o.modifiers.new("Bevel", 'BEVEL')
        b.width, b.segments = 0.08, 2


L_ISLAND = Lesson(
    "toon_1_island", "Stylised 1 · Island & Cottage", 3,
    """The last Year 3 world is a stylised one: a little island with a cottage, in a cartoon style. Stylised
art still follows rules. Shapes are simple and chunky, edges are softly rounded like a toy, and nothing is
perfectly regular. You'll build the island and cottage from five primitives.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=15, setup=setup_island,
    goals=["Low-poly primitives with few sides", "Randomize for hand-made irregularity",
           "A gable roof from a cube", "Soft toy-like bevels", "Copy Modifiers (Ctrl L)"],
    steps=[
        Step("An Island collection", """Make a new collection "Island" and click it to make it active.""",
             chk_coll_active("Island"), menu="Outliner > right-click > New Collection", solve=solve_coll("Island")),
        Step("The rock", """Shift+A > Mesh > Cylinder. In Adjust Last Operation set Vertices 10, Radius
5 m, Depth 3 m. Ten sides is plenty: stylised art uses few, bold shapes. Name it "Island Rock".""",
             chk_rock, keys="Shift A > Mesh > Cylinder · Vertices 10 · Radius 5 · Depth 3", solve=solve_rock,
             mode='OBJECT'),
        Step("Rough it up", """A perfect cylinder looks machine-made. Tab into Edit Mode, press A, then
Mesh > Transform > Randomize with Amount about 0.4. Every vertex shifts a little and the rock looks
hand-made. Tab out.""",
             chk_rough, menu="Edit Mode: A · Mesh > Transform > Randomize · Amount 0.4", solve=solve_rough),
        Step("A grass cap", """Add another Cylinder: Vertices 10, Radius 5.3 m, Depth 0.6 m, Location Z
1.6 m. It sits on the rock and overhangs it slightly, like a thick layer of turf. Name it "Grass Cap".""",
             chk_part("cap"), keys="Cylinder · Vertices 10 · Radius 5.3 · Depth 0.6 · Z 1.6", solve=solve_cap,
             mode='OBJECT'),
        Step("Cottage walls", """Add a Cube: S 1.5, S Z 0.8 (3 x 3 x 2.4 m), G Z 3.1 so it stands on the
cap. Apply scale. Name it "Cottage".""",
             chk_part("walls"), keys="Cube · S 1.5 · S Z 0.8 · G Z 3.1 · Ctrl A", solve=solve_walls,
             mode='OBJECT'),
        Step("A gable roof", """Add a Cube: S 1.8, S Z 0.8, G Z 5.1. Apply scale. Tab into Edit Mode,
select only the top face and press S X 0. The top squeezes into a ridge, giving a classic gable roof.
Tab out and name it "Roof".""",
             chk_roof, keys="Cube · S 1.8 · S Z 0.8 · G Z 5.1 · Ctrl A · Tab · top face · S X 0",
             solve=solve_roof),
        Step("Soft edges", """Select the rock and add a Bevel modifier: Amount 0.08 m, Segments 2. Then
select the cap, cottage and roof, and the rock last (active), and press Ctrl+L > Copy Modifiers. All four
get the same soft, toy-like edges.""",
             chk_bevels, keys="Bevel on rock · select all four (rock last) · Ctrl L > Copy Modifiers",
             solve=solve_bevels, mode='OBJECT'),
        Step("Save the project", """Ctrl+S and save as stylised_world.blend.""", interactive=True),
    ],
    outro="A chunky island and cottage. Next: toon shading, the heart of the style.",
)


# ===========================================================================
# Chapter 2 - Toon shading
# ===========================================================================

TOON = "Toon"


def _mat(s, key):
    return H.material(_obj(s, key))


def _is_toon_chain(m):
    nodes = _surface_nodes(m)
    ids = {n.bl_idname for n in nodes}
    ramps = [n for n in nodes if n.bl_idname == 'ShaderNodeValToRGB']
    return 'ShaderNodeShaderToRGB' in ids and any(r.color_ramp.interpolation == 'CONSTANT' for r in ramps)


def chk_toon_ramp(s):
    return _is_toon_chain(_mat(s, "cap"))


def _fresh_material(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    t = m.node_tree
    for n in list(t.nodes):
        if n.bl_idname != 'ShaderNodeOutputMaterial':
            t.nodes.remove(n)
    return m


def build_chain(t, out_socket, colour=None):
    """Diffuse -> Shader to RGB -> constant Color Ramp (-> Multiply colour) -> out_socket."""
    d = _node(t, 'ShaderNodeBsdfDiffuse', (-800, 0), "diffuse")
    s2r = _node(t, 'ShaderNodeShaderToRGB', (-600, 0), "s2r")
    ramp = _node(t, 'ShaderNodeValToRGB', (-400, 0), "toon ramp")
    ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    el[0].color = (0.35, 0.35, 0.4, 1)
    el[-1].position = 0.7
    t.links.new(d.outputs[0], s2r.inputs[0])
    t.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    if colour is None:
        t.links.new(ramp.outputs["Color"], out_socket)
        return ramp
    mix = _node(t, 'ShaderNodeMix', (-150, 0), "tint")
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    fac = next(i for i in mix.inputs if i.enabled and i.name == "Factor")
    a = next(i for i in mix.inputs if i.enabled and i.name == "A")
    b = next(i for i in mix.inputs if i.enabled and i.name == "B")
    fac.default_value = 1.0
    if isinstance(colour, tuple):
        b.default_value = (*colour, 1)
    else:
        t.links.new(colour, b)
    t.links.new(ramp.outputs["Color"], a)
    t.links.new(next(o for o in mix.outputs if o.enabled), out_socket)
    return mix


def solve_toon_ramp(s):
    o = _obj(s, "cap")
    m = _mat(s, "cap")
    if m is None or not m.node_tree:
        m = _fresh_material("Toon Grass")
        H.assign_material(o, m)
    t = m.node_tree
    for n in list(t.nodes):
        if n.bl_idname == 'ShaderNodeBsdfPrincipled':
            t.nodes.remove(n)
    build_chain(t, _output(t).inputs["Surface"])


def _tint(m):
    for n in _surface_nodes(m):
        if n.bl_idname == 'ShaderNodeMix' and n.data_type == 'RGBA' and n.blend_type == 'MULTIPLY':
            return n
    return None


def chk_tint(s):
    m = _mat(s, "cap")
    mix = _tint(m)
    if not mix or not _is_toon_chain(m):
        return False
    b = next(i for i in mix.inputs if i.enabled and i.name == "B")
    r, g, bl = b.default_value[:3]
    return g > r and g > bl


def solve_tint(s):
    m = _mat(s, "cap")
    t = m.node_tree
    out = _output(t).inputs["Surface"]
    for l in list(out.links):
        t.links.remove(l)
    build_chain(t, out, COLOURS["cap"])


def _toon_group():
    for g in bpy.data.node_groups:
        if g.bl_idname == 'ShaderNodeTree' and any(n.bl_idname == 'ShaderNodeShaderToRGB' for n in g.nodes) and \
                any(getattr(i, "in_out", "") == 'INPUT' and i.name == "Color" for i in g.interface.items_tree):
            return g
    return None


def _group_node(m):
    for n in _surface_nodes(m):
        if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree == _toon_group():
            return n
    return None


def chk_group(s):
    return _group_node(_mat(s, "cap")) is not None


def make_toon_group():
    g = _toon_group()
    if g:
        return g
    g = bpy.data.node_groups.new(TOON, 'ShaderNodeTree')
    sock = g.interface.new_socket("Color", in_out='INPUT', socket_type='NodeSocketColor')
    sock.default_value = (0.8, 0.8, 0.8, 1)
    g.interface.new_socket("Shader", in_out='OUTPUT', socket_type='NodeSocketShader')
    gi, go = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    gi.location, go.location = (-1000, -200), (300, 0)
    em = g.nodes.new('ShaderNodeEmission')
    em.location = (100, 0)
    build_chain(g, em.inputs["Color"], gi.outputs["Color"])
    g.links.new(em.outputs[0], go.inputs[0])
    return g


def toon_material(name, colour):
    m = bpy.data.materials.get(name)
    if m is None or not _group_node(m):
        m = _fresh_material(name)
        t = m.node_tree
        gn = t.nodes.new('ShaderNodeGroup')
        gn.node_tree = make_toon_group()
        gn.location = (-200, 0)
        t.links.new(gn.outputs[0], _output(t).inputs["Surface"])
    _group_node(m).inputs["Color"].default_value = (*colour, 1)
    return m


def solve_group(s):
    m = _mat(s, "cap")
    if m:
        m.name = "Toon Grass"
    H.assign_material(_obj(s, "cap"), toon_material("Toon Grass", COLOURS["cap"]))


def chk_all_toon(s):
    cols = set()
    for k in PARTS:
        gn = _group_node(_mat(s, k))
        if not gn:
            return False
        cols.add(tuple(round(c, 2) for c in gn.inputs["Color"].default_value[:3]))
    return len(cols) >= 3


def solve_all_toon(s):
    names = {"cap": "Toon Grass", "rock": "Toon Rock", "walls": "Toon Walls", "roof": "Toon Roof"}
    for k in PARTS:
        H.assign_material(_obj(s, k), toon_material(names[k], COLOURS[k]))


L_TOON = Lesson(
    "toon_2_shading", "Stylised 2 · Toon Shading", 4,
    """Toon (cel) shading replaces smooth lighting with a few flat bands, light and shadow, like a cartoon.
EEVEE's Shader to RGB node turns lighting into a colour you can process. Squeeze it through a Constant
Color Ramp, tint it, then wrap it in a reusable node group so every object gets the same look.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=20, workspace="Shading",
    goals=["Shader to RGB (EEVEE only)", "Constant Color Ramps for hard light bands",
           "Multiply to tint", "Ctrl G node groups with exposed inputs", "One shader, many materials"],
    steps=[
        Step("Lighting as a colour", """Select the Grass Cap and give it a New material in the Shading
workspace. Delete the Principled BSDF. Add Shift+A > Shader > Diffuse BSDF → Shift+A > Converter >
Shader to RGB → Color Ramp, and plug the ramp's Color into Material Output > Surface.

Set the ramp's Interpolation to Constant and drag the white stop to about 0.7. Switch the viewport to
Rendered (Z > Rendered). Material Preview uses its own studio lights, but Rendered uses your sun, so the
shading snaps into two flat bands: lit and shadow.""",
             chk_toon_ramp, solve=solve_toon_ramp,
             hint="Shader to RGB only works in EEVEE. In Cycles the material renders black."),
        Step("Tint it green", """Add Shift+A > Color > Mix Color, set to Multiply with Factor 1. Ramp
Color → A, a grass green in B, Result → Surface. The bands are now light green and shadow green.""",
             chk_tint, solve=solve_tint,
             tip="Give the ramp's dark stop a slightly blue-grey colour. Cartoon shadows are rarely neutral."),
        Step("Make it reusable", """Box-select the Diffuse, Shader to RGB, Color Ramp and Mix nodes and
press Ctrl+G. Inside the group, drag the Mix's B socket to the Group Input's empty socket and rename the new
input "Color" (N > Group). Tab out. Name the group "Toon" (the field on the group node).""",
             chk_group, keys="Box select · Ctrl G · drag B to the empty socket · Tab", solve=solve_group,
             hint="If the group output is a colour, it still works: a colour plugged into Surface acts as "
                  "an emission shader."),
        Step("Toon everything", """Give the rock, cottage and roof their own materials. In each one,
delete the Principled BSDF and add Shift+A > Group > Toon → Surface, then pick a colour: warm brown rock,
cream walls, red roof. One group, four materials: change the group once and every object follows.""",
             chk_all_toon, keys="Material > New · Shift A > Group > Toon · set Color", solve=solve_all_toon),
    ],
    outro="Flat bands of colour instead of smooth light. That's the cartoon look. Next: ink outlines.",
)


# ===========================================================================
# Chapter 3 - Outlines
# ===========================================================================

def _is_outline_mat(m):
    if not m or not m.use_backface_culling or not getattr(m, "use_backface_culling_shadow", True):
        return False
    for n in _surface_nodes(m) or []:
        for i in n.inputs:
            if i.name in {"Color", "Base Color"} and not i.is_linked and hasattr(i, "default_value") \
                    and len(i.default_value) >= 3:
                return max(i.default_value[:3]) < 0.1
    return False


def _outline_mat():
    return next((m for m in bpy.data.materials if _is_outline_mat(m) and not m.name.startswith("REF ")), None)


def chk_outline_mat(s):
    return _outline_mat() is not None


def solve_outline_mat(s):
    m = _fresh_material("Outline")
    t = m.node_tree
    em = t.nodes.new('ShaderNodeEmission')
    em.inputs["Color"].default_value = (0.01, 0.01, 0.015, 1)
    t.links.new(em.outputs[0], _output(t).inputs["Surface"])
    m.use_backface_culling = True
    if hasattr(m, "use_backface_culling_shadow"):
        m.use_backface_culling_shadow = True
    m.diffuse_color = (0.01, 0.01, 0.015, 1)


def _outlined(o):
    if not o:
        return False
    sd = H.mod(o, 'SOLIDIFY')
    if not sd or not sd.use_flip_normals or sd.material_offset < 1:
        return False
    if not (0.01 <= abs(sd.thickness) <= 0.2 and sd.thickness * sd.offset > 0):
        return False
    slots = o.material_slots
    i = min(sd.material_offset, len(slots) - 1)
    return len(slots) >= 2 and _is_outline_mat(slots[i].material)


def _outline(o):
    om = _outline_mat()
    if om.name not in [sl.material.name for sl in o.material_slots if sl.material]:
        o.data.materials.append(om)
    idx = [sl.material for sl in o.material_slots].index(om)
    sd = H.mod(o, 'SOLIDIFY') or o.modifiers.new("Outline", 'SOLIDIFY')
    sd.thickness, sd.offset = 0.08, 1.0
    sd.use_flip_normals = True
    sd.use_rim = False
    sd.material_offset = idx


def chk_outline_cap(s):
    return _outlined(_obj(s, "cap"))


def solve_outline_cap(s):
    if not _outline_mat():
        solve_outline_mat(s)
    _outline(_obj(s, "cap"))


def chk_outline_all(s):
    return all(_outlined(_obj(s, k)) for k in PARTS)


def solve_outline_all(s):
    if not _outline_mat():
        solve_outline_mat(s)
    for k in PARTS:
        _outline(_obj(s, k))


L_OUTLINE = Lesson(
    "toon_3_outlines", "Stylised 3 · Ink Outlines", 4,
    """Cartoons have ink lines. The game-industry trick for outlines is the inverted hull: a slightly bigger,
inside-out copy of the mesh in black. With backface culling only its back faces show, peeking out around
the edges as a line. In Blender that's a Solidify modifier with flipped normals and a material offset.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=15,
    goals=["Backface culling", "Solidify: thickness, offset, flip normals", "Material Offset",
           "Inverted-hull outlines", "Other outline methods (Line Art, Freestyle)"],
    steps=[
        Step("An outline material", """Make a new material called "Outline": delete the Principled BSDF,
add an Emission node with a near-black colour → Surface. In its Settings tick Backface Culling for both
Camera and Shadow. Faces seen from behind become invisible (that's the trick), and the shell can't cast a
shadow over its own object.""",
             chk_outline_mat, menu="Material > New · Emission (black) · Settings > Backface Culling: Camera + Shadow",
             solve=solve_outline_mat),
        Step("Outline the grass cap", """Select the Grass Cap. In the Material tab press + to add a second
slot and pick Outline. Then add a Solidify modifier: Thickness 0.08 m, Offset 1, tick Flip (under
Normals), and set Material Offset to 1, so the shell uses slot 2. A black line appears around the cap.""",
             chk_outline_cap,
             menu="Material + slot: Outline · Add Modifier > Generate > Solidify · 0.08 · Offset 1 · Flip · Material Offset 1",
             solve=solve_outline_cap,
             hint="If the cap turns black, the shell isn't flipped or the material has no backface culling."),
        Step("Outline everything", """Do the same for the rock, cottage and roof: add the Outline slot, then
copy the Solidify modifier across (select them, the cap last, Ctrl+L > Copy Modifiers). Check each one's
Material Offset points at its Outline slot.""",
             chk_outline_all, keys="Add Outline slot to each · Ctrl L > Copy Modifiers", solve=solve_outline_all,
             mode='OBJECT'),
        Step("Other ways to draw lines", """• Line Art (Shift+A > Grease Pencil > Scene Line Art): real
drawn strokes, including creases and intersections
• Freestyle (Render Properties): lines calculated at render time, very configurable
• Compositor: edges detected from depth and normals
The inverted hull is fast and works in the viewport, which is why games use it."""),
    ],
    outro="Ink lines around every shape. Next: a sky, a sea and some clouds to match.",
)


# ===========================================================================
# Chapter 4 - Sky, sea & clouds
# ===========================================================================

def chk_sky(s):
    w = s.scene.world
    bg = H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground')) if w and w.node_tree else None
    if not bg or not bg.inputs["Color"].is_linked:
        return False
    ids = {n.bl_idname for n, _ in _upstream(bg.inputs["Color"])}
    return {'ShaderNodeValToRGB', 'ShaderNodeSeparateXYZ'} <= ids


def solve_sky(s):
    w = s.scene.world
    t = w.node_tree
    bg = H.first(H.nodes_of(t, 'ShaderNodeBackground'))
    tc = _node(t, 'ShaderNodeTexCoord', (-800, 300))
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-600, 300))
    ramp = _node(t, 'ShaderNodeValToRGB', (-400, 300), "sky")
    el = ramp.color_ramp.elements
    el[0].color, el[-1].color = (0.75, 0.88, 0.95, 1), (0.2, 0.45, 0.85, 1)
    el[0].position, el[-1].position = 0.0, 0.6
    t.links.new(tc.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


def _sea(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = mx - mn
        if d.x >= 30 and d.y >= 30 and d.z < 0.05 and abs(mn.z - SEA_Z) < 0.35:
            return o
    return None


def chk_sea(s):
    o = _sea(s)
    if o:
        s.bind("sea", o)
    return o is not None


def solve_sea(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    op(s, bpy.ops.mesh.primitive_plane_add, size=60, location=(0, 0, SEA_Z))
    o = H.active(s)
    o.name = "Sea"
    s.bind("sea", o)


def chk_sea_toon(s):
    m = H.material(_obj(s, "sea"))
    gn = _group_node(m)
    if not gn or not gn.inputs["Color"].is_linked:
        return False
    return 'ShaderNodeTexWave' in {n.bl_idname for n, _ in _upstream(gn.inputs["Color"])}


def solve_sea_toon(s):
    o = _obj(s, "sea")
    m = toon_material("Toon Sea", (0.15, 0.5, 0.8))
    t = m.node_tree
    gn = _group_node(m)
    wave = _node(t, 'ShaderNodeTexWave', (-800, 200))
    wave.wave_type = 'RINGS'
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 2.0
    ramp = _node(t, 'ShaderNodeValToRGB', (-550, 200), "bands")
    ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    el[0].color, el[-1].color = (0.12, 0.45, 0.78, 1), (0.35, 0.7, 0.9, 1)
    el[-1].position = 0.9
    t.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], gn.inputs["Color"])
    H.assign_material(o, m)


def _clouds(s):
    return [o for o in H.user_objects(s, 'META') if o.matrix_world.translation.z > 6]


def chk_clouds(s):
    return sum(len(o.data.elements) for o in _clouds(s)) >= 3


def solve_clouds(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    mb = bpy.data.metaballs.new("Cloud")
    mb.resolution = 0.4
    mb.render_resolution = 0.3
    for x, y, z, r in ((0, 0, 0, 1.6), (1.6, 0.3, -0.2, 1.3), (-1.5, -0.2, -0.3, 1.2), (0.6, -0.8, 0.4, 1.1)):
        e = mb.elements.new()
        e.co = (x, y, z)
        e.radius = r
    o = bpy.data.objects.new("Cloud", mb)
    o.location = (-4, -4, 7.5)
    ensure_coll(s, "Island").objects.link(o)
    H.make_active(s, o)
    s.bind("cloud", o)


def chk_cloud_toon(s):
    cs = _clouds(s)
    return bool(cs) and all(_group_node(H.material(o)) for o in cs)


def solve_cloud_toon(s):
    m = toon_material("Toon Cloud", (1.0, 1.0, 1.0))
    for o in _clouds(s):
        H.assign_material(o, m)


L_SKYSEA = Lesson(
    "toon_4_skysea", "Stylised 4 · Sky, Sea & Clouds", 3,
    """The surroundings need the same style. You'll paint the sky with a simple gradient, make a sea with
banded cartoon waves using the Toon group, and build fluffy clouds from metaballs, blobs that melt into
each other.""",
    track=TRACK, project=PROJECT, chapter=4, minutes=15,
    goals=["World gradients from Texture Coordinate", "Wave Texture bands", "Driving a group input with a texture",
           "Metaballs", "Reusing the Toon group"],
    steps=[
        Step("A gradient sky", """In the World's node tree (Shader Editor > World), add Texture Coordinate →
Separate XYZ, Generated → Vector. Z goes from 0 at the horizon to 1 overhead. Feed Z into a Color Ramp, pale
blue at 0, deep blue at about 0.6, and plug the ramp into Background > Color.""",
             chk_sky, menu="Shader Editor: World · Texture Coordinate > Separate XYZ > Color Ramp > Background",
             solve=solve_sky),
        Step("A sea", """Shift+A > Mesh > Plane, S 30 (60 x 60 m), G Z 0.4. The sea cuts across the rock,
leaving a band of cliff above the water.""",
             chk_sea, keys="Plane · S 30 · G Z 0.4", solve=solve_sea, mode='OBJECT'),
        Step("Cartoon waves", """Give the sea a material with the Toon group. Add a Wave Texture (Rings,
Scale 3, Distortion 2) → a Constant Color Ramp with two blues (light stop at 0.9 for thin crests) → the Toon group's Color. The sea gets
cartoon bands of light and dark water.""",
             chk_sea_toon, solve=solve_sea_toon,
             tip="Any texture can feed the group's Color. That's the point of exposing inputs."),
        Step("Metaball clouds", """Shift+A > Metaball > Ball. Move it up into the sky (G Z 7.5, G X -4, G Y -4).
Tab into Edit Mode and press Shift+A > Ball three more times, moving each one beside the first. Metaballs
in one object melt together into a single puffy shape. Tab out.""",
             chk_clouds, keys="Shift A > Metaball > Ball · Tab · Shift A > Ball (x3) · G", solve=solve_clouds,
             mode='OBJECT',
             hint="Lower the Resolution in the metaball's Object Data tab for a smoother surface."),
        Step("Toon clouds", """Give the cloud a material using the Toon group with a white Color. Its
shadow side picks up the ramp's blue-grey band, just like a cartoon cloud.""",
             chk_cloud_toon, solve=solve_cloud_toon),
    ],
    outro="Sky, sea and clouds in the same style. Last chapter: the diorama shot.",
)


# ===========================================================================
# Chapter 5 - The diorama shot
# ===========================================================================

CAM_LOC = (22.0, -22.0, 18.0)
CAM_TARGET = (0.0, 0.0, 2.0)


def chk_standard(s):
    return s.scene.view_settings.view_transform == 'Standard'


def solve_standard(s):
    s.scene.view_settings.view_transform = 'Standard'


def chk_ortho(s):
    c = s.scene.camera
    if c is None or H.is_ref(c) or c.data.type != 'ORTHO':
        return False
    fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return -0.8 <= fwd.z <= -0.35 and 12 <= c.data.ortho_scale <= 40


def solve_ortho(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = CAM_LOC
    c.rotation_euler = _aim(CAM_LOC, CAM_TARGET)
    c.data.type = 'ORTHO'
    c.data.ortho_scale = 17
    c.data.clip_end = 200
    s.scene.camera = c


def chk_square(s):
    r = s.scene.render
    return r.resolution_x == r.resolution_y and r.resolution_x >= 1000


def solve_square(s):
    r = s.scene.render
    r.resolution_x = r.resolution_y = 1440


L_DIORAMA = Lesson(
    "toon_5_diorama", "Stylised 5 · The Diorama Shot", 3,
    """Stylised scenes are often shown as dioramas: a tiny world seen from above with an orthographic
camera, where there's no perspective and parallel lines stay parallel, like an isometric game. You'll set
the colour management so toon colours stay true, frame an orthographic shot and render.""",
    track=TRACK, project=PROJECT, chapter=5, minutes=10,
    goals=["Standard vs AgX view transform", "Orthographic cameras and Ortho Scale",
           "Isometric-style angles", "Square formats for social posts"],
    steps=[
        Step("True colours", """AgX (the default view transform) makes lighting look photographic by
softening bright, saturated colours. Toon art wants exact colours. Render Properties > Color Management >
View Transform: Standard. The red roof and green grass pop.""",
             chk_standard, menu="Render > Color Management > View Transform: Standard", solve=solve_standard),
        Step("An orthographic camera", """Add a camera and set Lens > Type: Orthographic. Place it up and
to the side, looking down at about 35-45° (e.g. at X 22, Y -22, Z 18, aimed at the island; try Ctrl+Alt+
Numpad 0 from a matching view). Set Orthographic Scale to about 17 so the island fills the frame.""",
             chk_ortho, keys="Camera · Lens Type: Orthographic · Ortho Scale 17 · Numpad 0 to check",
             solve=solve_ortho,
             hint="Ortho Scale is the width of the view in metres. Smaller zooms in."),
        Step("A square frame", """Output Properties: set Resolution to 1440 x 1440. Dioramas suit a
square frame, which is also what most social feeds show.""",
             chk_square, menu="Output > Resolution X 1440 · Y 1440", solve=solve_square),
        Step("Render it", """Press F12 and save the image (Image > Save As). Year 3's third world is
finished.""", interactive=True),
        Step("Where to go next", """• Toon trees: the forest generator from Natural World with Toon materials
• Rim light: add Layer Weight > Fresnel to the Toon group for a bright edge
• Animated sea: drive the Wave Texture's Phase Offset with #frame/20 (type it into the field)
• Hand-drawn feel: a little Line Art on top of the inverted hull"""),
    ],
    outro="A finished toon diorama: the same 3D tools, with completely different art direction. That "
          "completes Year 3.",
)


LESSONS = [L_ISLAND, L_TOON, L_OUTLINE, L_SKYSEA, L_DIORAMA]
