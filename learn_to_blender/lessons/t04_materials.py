"""Track 4 - Materials & Texturing."""

from ._common import *
from .t02_modeling import on_learner, chk_subsurf, solve_subsurf, solve_smooth

TRACK = "Materials & Texturing"


def _shading_is(t):
    return lambda s: H.shading_type(s) == t


def _set_shading(t):
    def solve(s):
        _, sp, _ = H.view3d(s)
        if sp:
            sp.shading.type = t
    return solve


def _setup_monkey(s, name="Suzanne", subsurf=True):
    ensure_world(s, (0.05, 0.05, 0.05))
    set_engine(s)
    add_light(s, "Key", 'AREA', 600, loc=(3, -3, 4), rot=(0.7, 0, 0.8))
    add_camera(s)
    floor = add_mesh(s, "Floor", H.bm_plane, size=12, loc=(0, 0, -1), select=False)
    s.bind("floor", floor)
    op(s, bpy.ops.mesh.primitive_monkey_add, location=(0, 0, 0))
    m = H.active(s)
    m.name = name
    if subsurf:
        H.add_mod(m, 'SUBSURF', levels=2)
        H.shade_smooth(m)
    s.bind("monkey", m)
    return m


def _ref_monkey(R, name="monkey"):
    R.mesh(name, lambda bm: bmesh.ops.create_monkey(bm))
    H.add_mod(R.obj(name), 'SUBSURF', levels=2)
    H.shade_smooth(R.obj(name))


def _mat(s, role="monkey", slot=0):
    return H.material(s.obj(role), slot)


def _ensure_mat(role, name="Material", **kw):
    def solve(s):
        ob = s.obj(role)
        if H.material(ob) is None:
            H.assign_material(ob, H.new_material(name, **kw))
    return solve


def _p(s, role="monkey"):
    return H.principled(_mat(s, role))


def _set_input(role, name, value):
    def solve(s):
        _ensure_mat(role)(s)
        p = _p(s, role)
        p.inputs[name].default_value = value
    return solve


# ---------------------------------------------------------------------------
# 4.1 Materials and the Principled BSDF
# ---------------------------------------------------------------------------

def chk_red(s):
    m = _mat(s)
    if not m:
        return False
    r, g, b = H.base_color(m)
    return r > 0.4 and g < 0.25 and b < 0.25


def chk_floor_metal(s):
    p = _p(s, "floor")
    return bool(p and p.inputs["Metallic"].default_value > 0.9 and _mat(s, "floor") != _mat(s))


def solve_floor_metal(s):
    f = s.obj("floor")
    if H.material(f) is None or H.material(f) == _mat(s):
        H.assign_material(f, H.new_material("Gold", (1.0, 0.7, 0.3), 0.3, 1.0))
    p = _p(s, "floor")
    p.inputs["Metallic"].default_value = 1.0


def chk_glow(s):
    for o in H.new_objects(s, 'MESH'):
        p = H.principled(H.material(o))
        if p is None:
            continue
        strength = p.inputs["Emission Strength"].default_value
        col = p.inputs["Emission Color"].default_value
        if strength > 0.5 and max(col[:3]) > 0.2:
            s.bind("lamp", o)
            return True
    return False


def solve_glow(s):
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, radius=0.3, location=(1.8, -0.5, -0.6))
    o = H.active(s)
    m = H.new_material("Glow", (1, 1, 1))
    p = H.principled(m)
    p.inputs["Emission Color"].default_value = (1.0, 0.5, 0.1, 1)
    p.inputs["Emission Strength"].default_value = 5.0
    H.assign_material(o, m)
    s.bind("lamp", o)


def chk_two_slots(s):
    ob = s.obj("monkey")
    if not ob or len(ob.material_slots) < 2 or ob.material_slots[1].material is None:
        return False
    if ob.material_slots[1].material == ob.material_slots[0].material:
        return False
    if ob.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(ob.data)
        return any(f.material_index == 1 for f in bm.faces)
    return any(p.material_index == 1 for p in ob.data.polygons)


def solve_two_slots(s):
    ob = s.obj("monkey")
    H.set_mode(s, ob, 'OBJECT')
    if len(ob.data.materials) < 2:
        ob.data.materials.append(H.new_material("Eyes", (0.02, 0.02, 0.02), 0.1))
    # Suzanne's eyes: the forward-most faces high on the head
    for p in ob.data.polygons:
        c = p.center
        p.material_index = 1 if (c.y < -0.6 and 0.05 < c.z < 0.5 and 0.2 < abs(c.x) < 0.65) else 0


def _ref_red(R):
    R.paint("monkey", R.mat("red", (0.8, 0.05, 0.05), 0.2))


def _ref_floor(R):
    R.mesh("floor", H.bm_plane, loc=(0, 0, -1), size=4)
    R.paint("floor", R.mat("gold", (1.0, 0.7, 0.3), 0.3, 1.0))


L_PBR = Lesson(
    "mat_principled", "Materials & the Principled BSDF", 1,
    """Materials define how a surface reacts to light. Blender's Principled BSDF is a single 'uber' shader
that can be plastic, metal, glass, skin or a glowing lamp - depending on a handful of sliders. You'll
create several materials and assign two to one object.""",
    track=TRACK, minutes=12, setup=_setup_monkey, ref_offset=(4, 0, 0), ref_label_z=1.6,
    goals=["Material Preview shading", "New material & naming", "Base Color, Roughness, Metallic",
           "Emission", "Multiple material slots"],
    steps=[
        Step("Material Preview", "Press Z and choose Material Preview (or the third sphere icon at the "
             "top-right of the viewport). Now you see materials, lit by a built-in studio HDRI.",
             _shading_is('MATERIAL'), keys="Z > Material Preview", interactive=True,
             solve=_set_shading('MATERIAL'), ref=_ref_monkey),
        Step("Create a material", """Select the monkey. In the Properties editor click the red-sphere
Material tab and press New. A material called 'Material' with a Principled BSDF appears.""",
             lambda s: _mat(s) is not None, menu="Properties > Material tab > New",
             solve=_ensure_mat("monkey")),
        Step("Name it", "Double-click the material name field and rename it to 'Red Plastic'. "
             "Good names matter once a file has dozens of materials.",
             lambda s: _mat(s) and not _mat(s).name.startswith("Material"),
             solve=lambda s: setattr(_mat(s), "name", "Red Plastic")),
        Step("Base Color", "Click the Base Color swatch and pick a strong red.",
             chk_red, menu="Material > Surface > Base Color", solve=_set_input("monkey", "Base Color", (0.8, 0.05, 0.05, 1)),
             ref=_ref_red),
        Step("Roughness", """Set Roughness to about 0.2. Low roughness = sharp, glossy reflections; high =
matte. Watch the highlights tighten on the monkey.""",
             lambda s: _p(s) and _p(s).inputs["Roughness"].default_value <= 0.3,
             solve=_set_input("monkey", "Roughness", 0.2)),
        Step("A gold floor", """Select the floor plane, give it its own New material, set Metallic to 1.0, a
warm yellow-orange Base Color and Roughness 0.3. Metals take their reflection colour from Base Color.""",
             chk_floor_metal, solve=solve_floor_metal, ref=_ref_floor,
             hint="If the floor turned red too, you re-used Red Plastic. Click the 'X' next to the material "
                  "name on the floor and press New instead."),
        Step("Something that glows", """Add a small UV Sphere next to the monkey, give it a New material and
open the Emission section: set Color to orange and Strength to 5. Emissive surfaces glow (and in Cycles
actually light the scene).""",
             chk_glow, menu="Material > Emission > Color / Strength", solve=solve_glow),
        Step("Two materials on one object", """Select the monkey and Tab into Edit Mode. In the Material tab
click '+' to add a second slot, then New for a black 'Eyes' material. Hover the mouse over one eye and press
L to select it (linked), do the same for the other, then click Assign.""",
             chk_two_slots, keys="Tab · + slot · New · L over eyes · Assign", solve=solve_two_slots),
        Step("Explore", """Back in Object Mode, try other Principled settings on the monkey:

• Transmission Weight 1 + Roughness 0 = glass (best in Rendered view / EEVEE raytracing or Cycles)
• Subsurface Weight for skin and wax
• Coat for car paint, Sheen for fabric

Ctrl+L > Link Materials copies the active object's materials to other selected objects."""),
    ],
    outro="Nearly every real-world material can be built from Principled BSDF sliders - next, drive those "
          "sliders with procedural textures.",
)


# ---------------------------------------------------------------------------
# 4.2 Shader nodes & procedural textures
# ---------------------------------------------------------------------------

def _tree(s):
    m = _mat(s)
    return m.node_tree if m else None


def _add_node(s, idname, loc=(-400, 300)):
    t = _tree(s)
    n = H.first(H.nodes_of(t, idname))
    if n is None:
        n = t.nodes.new(idname)
        n.location = loc
    return n


def _link(s, a, out, b, inp):
    t = _tree(s)
    t.links.new(a.outputs[out], b.inputs[inp])


def _setup_nodes(s):
    m = _setup_monkey(s)
    H.assign_material(m, H.new_material("Procedural", (0.8, 0.8, 0.8), 0.5))


def chk_shader_editor(s):
    a = H.any_area(ui_type='ShaderNodeTree')
    return a is not None


def chk_node(idname):
    return lambda s: bool(H.nodes_of(_tree(s), idname))


def chk_noise_color(s):
    t = _tree(s)
    return H.is_linked(t, 'ShaderNodeTexNoise', 'ShaderNodeBsdfPrincipled', 'Base Color')


def solve_noise_color(s):
    n = _add_node(s, 'ShaderNodeTexNoise')
    _link(s, n, "Color", _p(s), "Base Color")


def chk_ramp(s):
    t = _tree(s)
    return H.is_linked(t, 'ShaderNodeTexNoise', 'ShaderNodeValToRGB') and \
        H.is_linked(t, 'ShaderNodeValToRGB', 'ShaderNodeBsdfPrincipled', 'Base Color')


def solve_ramp(s):
    n = _add_node(s, 'ShaderNodeTexNoise')
    r = _add_node(s, 'ShaderNodeValToRGB', (-250, 300))
    _link(s, n, "Fac", r, "Fac")
    _link(s, r, "Color", _p(s), "Base Color")


def chk_ramp_colors(s):
    r = H.first(H.nodes_of(_tree(s), 'ShaderNodeValToRGB'))
    if not r:
        return False
    for e in r.color_ramp.elements:
        c = e.color
        if max(c[:3]) - min(c[:3]) > 0.15:
            return True
    return False


def solve_ramp_colors(s):
    r = _add_node(s, 'ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].color = (0.05, 0.15, 0.4, 1)
    el[1].color = (0.9, 0.6, 0.2, 1)
    el[0].position = 0.4
    el[1].position = 0.6


def chk_noise_scale(s):
    n = H.first(H.nodes_of(_tree(s), 'ShaderNodeTexNoise'))
    return bool(n and abs(n.inputs["Scale"].default_value - 5.0) > 0.5)


def chk_bump(s):
    t = _tree(s)
    if not H.is_linked(t, 'ShaderNodeBump', 'ShaderNodeBsdfPrincipled', 'Normal'):
        return False
    b = H.first(H.nodes_of(t, 'ShaderNodeBump'))
    return b.inputs["Height"].is_linked


def solve_bump(s):
    n = _add_node(s, 'ShaderNodeTexNoise')
    b = _add_node(s, 'ShaderNodeBump', (-250, -100))
    b.inputs["Strength"].default_value = 0.3
    _link(s, n, "Fac", b, "Height")
    _link(s, b, "Normal", _p(s), "Normal")


def chk_mapping(s):
    t = _tree(s)
    return H.is_linked(t, 'ShaderNodeMapping', 'ShaderNodeTexNoise', 'Vector') and \
        H.is_linked(t, 'ShaderNodeTexCoord', 'ShaderNodeMapping', 'Vector')


def solve_mapping(s):
    n = _add_node(s, 'ShaderNodeTexNoise')
    m = _add_node(s, 'ShaderNodeMapping', (-600, 300))
    c = _add_node(s, 'ShaderNodeTexCoord', (-800, 300))
    _link(s, c, "Object", m, "Vector")
    _link(s, m, "Vector", n, "Vector")


def _ref_proc(R):
    _ref_monkey(R)
    m = R.mat("procedural")
    t = m.node_tree
    p = H.principled(m)
    n = t.nodes.new('ShaderNodeTexNoise')
    n.inputs["Scale"].default_value = 15
    r = t.nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].color, el[1].color = (0.05, 0.15, 0.4, 1), (0.9, 0.6, 0.2, 1)
    el[0].position, el[1].position = 0.4, 0.6
    b = t.nodes.new('ShaderNodeBump')
    b.inputs["Strength"].default_value = 0.3
    t.links.new(n.outputs["Fac"], r.inputs["Fac"])
    t.links.new(r.outputs["Color"], p.inputs["Base Color"])
    t.links.new(n.outputs["Fac"], b.inputs["Height"])
    t.links.new(b.outputs["Normal"], p.inputs["Normal"])
    R.paint("monkey", m)


L_NODES = Lesson(
    "mat_nodes", "Shader Nodes & Procedural Textures", 3,
    """Materials are really node graphs. You'll open the Shader Editor and build a procedural (no image
files!) material: a Noise Texture, recoloured with a Color Ramp, with bump for surface detail, and
controlled by texture coordinates.""",
    track=TRACK, minutes=15, setup=_setup_nodes, workspace="Shading", ref_offset=(4, 0, 0),
    ref_label_z=1.6,
    goals=["Shading workspace", "Add nodes (Shift A) and connect sockets", "Noise Texture",
           "Color Ramp", "Bump mapping", "Texture Coordinate & Mapping"],
    steps=[
        Step("Open the Shading workspace", """Click the 'Shading' tab at the top of the window. The lower half
shows the Shader Editor with the monkey's material: a Principled BSDF node wired into Material Output.
(This Learn panel is also in the Shader Editor's sidebar - press N there.)""",
             chk_shader_editor, interactive=True,
             solve=lambda s: bpy.ops.ltb.workspace(name="Shading"), ref=_ref_proc),
        Step("Add a Noise Texture", """Hover over the Shader Editor and press Shift+A > Texture > Noise Texture
(or Shift+A and start typing 'noise'). Click to drop it left of the Principled BSDF.""",
             chk_node('ShaderNodeTexNoise'), keys="Shift A > Texture > Noise Texture",
             solve=lambda s: _add_node(s, 'ShaderNodeTexNoise')),
        Step("Connect it", """Drag from the Noise Texture's yellow 'Color' output dot to the Principled BSDF's
'Base Color' input. The monkey turns rainbow-noisy.

Yellow sockets carry colours, grey ones numbers, purple ones vectors.""",
             chk_noise_color, keys="Drag socket to socket", solve=solve_noise_color),
        Step("Insert a Color Ramp", """Add Shift+A > Converter > Color Ramp. Wire Noise 'Fac' → Color Ramp
'Fac', and Color Ramp 'Color' → Base Color. Now the noise is black-and-white values mapped through the
ramp.""",
             chk_ramp, keys="Shift A > Converter > Color Ramp", solve=solve_ramp,
             tip="Drop a node onto an existing link and Blender inserts it automatically."),
        Step("Pick ramp colours", """Click the left stop of the ramp and choose a colour, then the right stop.
Drag the stops closer together for sharper bands.""",
             chk_ramp_colors, solve=solve_ramp_colors),
        Step("Change the scale", "On the Noise Texture set Scale to 15 for finer detail. Try Detail and "
             "Distortion too.", chk_noise_scale,
             solve=lambda s: setattr(_add_node(s, 'ShaderNodeTexNoise').inputs["Scale"], "default_value", 15.0)),
        Step("Add bump", """Add Shift+A > Vector > Bump. Wire Noise 'Fac' → Bump 'Height', and Bump 'Normal' →
Principled 'Normal'. Set Bump Strength to 0.3. The surface now looks bumpy without changing the geometry.""",
             chk_bump, keys="Shift A > Vector > Bump", solve=solve_bump),
        Step("Texture coordinates", """Add Shift+A > Input > Texture Coordinate and Shift+A > Vector > Mapping.
Wire Texture Coordinate 'Object' → Mapping 'Vector' → Noise 'Vector'. Now play with Mapping's Scale and
Rotation to stretch the pattern.""",
             chk_mapping, keys="Shift A > Input > Texture Coordinate · Vector > Mapping",
             solve=solve_mapping,
             tip="The free Node Wrangler extension adds Ctrl+T to do this in one keystroke."),
        Step("Node essentials", """Handy shortcuts in any node editor:

• Ctrl+Shift+Click a node (with Node Wrangler) previews it
• M mutes a node, Ctrl+X deletes it but keeps the link
• Ctrl+G groups nodes into a reusable node group, Tab enters it
• Home frames all nodes"""),
    ],
    outro="Procedural textures are infinitely detailed and need no UVs. Next you'll learn UVs anyway - "
          "for image textures and painting.",
)


# ---------------------------------------------------------------------------
# 4.3 UV unwrapping & image textures
# ---------------------------------------------------------------------------

def _setup_uv(s):
    cube = default_scene(s)
    cube.name = "Crate"
    s.bind("crate", cube)


def chk_uv_editor(s):
    a = H.any_area(ui_type='UV')
    return a is not None


def _seams(ob):
    if ob.mode == 'EDIT':
        bm = bmesh.from_edit_mesh(ob.data)
        return sum(e.seam for e in bm.edges)
    return sum(e.use_seam for e in ob.data.edges)


def solve_seams(s):
    ob = s.obj("crate")
    with H.edit_bm(s, ob) as bm:
        # Classic cube cross: the 4 top edges except one, plus 3 vertical edges
        top = [e for e in bm.edges if all(v.co.z > 0.9 for v in e.verts)]
        vert = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.5]
        bottom = [e for e in bm.edges if all(v.co.z < -0.9 for v in e.verts)]
        for e in top[:3] + vert[:1] + bottom[:3]:
            e.seam = True


def _uv_spread(ob):
    with H.read_bm(ob) as bm:
        uv = bm.loops.layers.uv.active
        if uv is None:
            return 0.0
        us = [l[uv].uv for f in bm.faces for l in f.loops]
        if not us:
            return 0.0
        xs = [u.x for u in us]
        ys = [u.y for u in us]
        # distinct islands spread out (not all faces stacked on the same square)
        return (max(xs) - min(xs)) * (max(ys) - min(ys)), len({(round(u.x, 3), round(u.y, 3)) for u in us})


def chk_unwrapped(s):
    ob = s.obj("crate")
    r = _uv_spread(ob)
    return isinstance(r, tuple) and r[0] > 0.05 and r[1] > 8


def solve_unwrap(s):
    ob = s.obj("crate")
    H.set_mode(s, ob, 'EDIT')
    with s.override():
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.02)


def chk_grid_image(s):
    return any(getattr(i, "generated_type", 'BLANK') in {"UV_GRID", "COLOR_GRID"} and i.source == "GENERATED" and not i.name.startswith("REF ")
               for i in bpy.data.images)


def solve_grid_image(s):
    img = bpy.data.images.new("UV Grid", 1024, 1024)
    img.generated_type = 'COLOR_GRID'
    s.data["image"] = img.name


def chk_image_material(s):
    m = H.material(s.obj("crate"))
    if not m or not m.node_tree:
        return False
    for n in H.nodes_of(m.node_tree, 'ShaderNodeTexImage'):
        if n.image and n.outputs["Color"].is_linked:
            return True
    return False


def solve_image_material(s):
    ob = s.obj("crate")
    m = H.material(ob)
    if m is None:
        m = H.new_material("Crate")
        H.assign_material(ob, m)
    t = m.node_tree
    n = H.first(H.nodes_of(t, 'ShaderNodeTexImage')) or t.nodes.new('ShaderNodeTexImage')
    n.location = (-350, 300)
    img = next((i for i in bpy.data.images if getattr(i, "generated_type", '') in {'UV_GRID', 'COLOR_GRID'}
                and i.source == "GENERATED" and not i.name.startswith("REF ")), None)
    if img is None:
        solve_grid_image(s)
        img = bpy.data.images[s.data["image"]]
    n.image = img
    t.links.new(n.outputs["Color"], H.principled(m).inputs["Base Color"])


def _ref_crate(R):
    R.mesh("crate", H.bm_cube)
    m = R.mat("grid")
    t = m.node_tree
    img = bpy.data.images.get("REF Grid") or bpy.data.images.new("REF Grid", 512, 512)
    img.generated_type = 'COLOR_GRID'
    n = t.nodes.new('ShaderNodeTexImage')
    n.image = img
    t.links.new(n.outputs["Color"], H.principled(m).inputs["Base Color"])
    ob = R.obj("crate")
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    # simple per-face full-square UVs so the grid shows on every side
    for poly in me.polygons:
        for i, li in enumerate(poly.loop_indices):
            uv.data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    R.paint("crate", m)


L_UV = Lesson(
    "mat_uv", "UV Unwrapping & Image Textures", 3,
    """To put an image on a 3D surface Blender needs a UV map: a flattened version of the mesh, like the
cardboard net of a box. You'll mark seams, unwrap a cube, check the result with a test grid and wire an
image into a material.""",
    track=TRACK, minutes=14, setup=_setup_uv, workspace="UV Editing", ref_offset=(4, 0, 0),
    goals=["UV Editing workspace", "Mark seams", "Unwrap", "Test grid images", "Image Texture node",
           "Smart UV Project"],
    steps=[
        Step("Open UV Editing", """Click the 'UV Editing' workspace tab. On the left is the UV Editor, on the
right a 3D viewport already in Edit Mode.""",
             chk_uv_editor, interactive=True, solve=lambda s: bpy.ops.ltb.workspace(name="UV Editing"),
             ref=_ref_crate),
        Step("Mark seams", """In the 3D viewport switch to edge select (2). Select edges where the 'box net'
should be cut - e.g. three edges around the top, one vertical edge and three around the bottom - then press
Ctrl+E (Edge menu) > Mark Seam. Seams turn red.""",
             lambda s: s.obj("crate") and _seams(s.obj("crate")) >= 3, keys="2 · Shift Click edges · Ctrl E > Mark Seam",
             solve=solve_seams,
             hint="Think about how you'd cut a cardboard box so it lies flat in one piece."),
        Step("Unwrap", """Press A to select all, then U > Unwrap. The UV Editor shows the unfolded cube as a
cross shape.""",
             chk_unwrapped, keys="A · U > Unwrap", menu="UV > Unwrap", solve=solve_unwrap),
        Step("Create a test grid", """In the UV Editor header click New (or Image > New). Set Generated Type to
Color Grid and click OK. The grid appears behind your UVs.""",
             chk_grid_image, menu="UV Editor > Image > New > Generated Type: Color Grid",
             solve=solve_grid_image),
        Step("Use it in a material", """Give the cube a New material (Material tab). Then in a Shader Editor
(Shading workspace) add Shift+A > Texture > Image Texture, pick the grid image in its dropdown and wire its
Color into Base Color.

Shortcut: in the Material tab, click the small dot next to Base Color > Image Texture.""",
             chk_image_material, solve=solve_image_material),
        Step("Check for stretching", """Switch the viewport to Material Preview (Z). Squares on the grid should
look square and equally sized on every face. Stretched or tiny squares mean the UVs need work.

Other unwrap methods in the U menu: Smart UV Project (automatic, no seams - great for hard objects),
Cube/Cylinder/Sphere Projection, and Follow Active Quads."""),
    ],
    outro="Seams + Unwrap + test grid is the professional loop. Next track: lighting and rendering.",
)


LESSONS = [L_PBR, L_NODES, L_UV]
