"""Track 12 - The Full Suite: compositing, video editing, Grease Pencil, Python."""

from ._common import *

TRACK = "The Full Suite"


# ---------------------------------------------------------------------------
# 12.1 Compositing
# ---------------------------------------------------------------------------

def _setup_comp(s):
    ensure_world(s, (0.01, 0.01, 0.015))
    set_engine(s)
    add_camera(s, loc=(0, -8, 1.5), rot=(math.radians(85), 0, 0))
    add_light(s, "Key", 'AREA', 300, loc=(3, -3, 4), rot=(0.7, 0, 0.8))
    add_mesh(s, "Floor", H.bm_plane, size=20, loc=(0, 0, -1), select=False)
    orb = add_mesh(s, "Orb", H.bm_uvsphere, radius=0.8, select=False)
    H.shade_smooth(orb)
    m = H.new_material("Glow", (1, 1, 1))
    p = H.principled(m)
    p.inputs["Emission Color"].default_value = (0.2, 0.6, 1.0, 1)
    p.inputs["Emission Strength"].default_value = 8
    H.assign_material(orb, m)


def _ctree(s):
    sc = s.scene
    t = getattr(sc, "compositing_node_group", None)
    if t is None and getattr(sc, "use_nodes", False):
        t = getattr(sc, "node_tree", None)
    return t


def _c_out(t):
    return H.first(H.nodes_of(t, 'NodeGroupOutput')) or H.first(H.nodes_of(t, 'CompositorNodeComposite'))


def _c_feeds(s, idname):
    t = _ctree(s)
    return bool(t and H.upstream_has(t, _c_out(t), idname, depth=10))


def solve_new_comp(s):
    if _ctree(s) is not None:
        return
    t = bpy.data.node_groups.new("Compositing", 'CompositorNodeTree')
    t.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = t.nodes.new('CompositorNodeRLayers')
    out = t.nodes.new('NodeGroupOutput')
    rl.location, out.location = (-300, 0), (300, 0)
    t.links.new(rl.outputs["Image"], out.inputs[0])
    s.scene.compositing_node_group = t


def _c_node(s, idname, loc):
    t = _ctree(s)
    n = H.first(H.nodes_of(t, idname))
    if n is None:
        n = t.nodes.new(idname)
        n.location = loc
    return n


def _insert(s, idname, loc):
    """Insert a node just before the output."""
    solve_new_comp(s)
    t = _ctree(s)
    out = _c_out(t)
    n = _c_node(s, idname, loc)
    src = out.inputs[0].links[0].from_socket if out.inputs[0].is_linked else \
        H.first(H.nodes_of(t, 'CompositorNodeRLayers')).outputs["Image"]
    if src.node != n:
        t.links.new(src, n.inputs[0])
        t.links.new(n.outputs[0], out.inputs[0])
    return n


def chk_glare_type(s):
    t = _ctree(s)
    g = H.first(H.nodes_of(t, 'CompositorNodeGlare')) if t else None
    if not g:
        return False
    ty = g.inputs.get("Type")
    if ty is not None:
        return ty.default_value in {"Bloom", "Fog Glow", 'BLOOM', 'FOG_GLOW'}
    return getattr(g, "glare_type", '') in {'BLOOM', 'FOG_GLOW'}


def solve_glare_type(s):
    g = _insert(s, 'CompositorNodeGlare', (0, 0))
    ty = g.inputs.get("Type")
    if ty is not None:
        ty.default_value = "Bloom"
    else:
        g.glare_type = 'BLOOM'


def chk_grade(s):
    return any(_c_feeds(s, i) for i in ('CompositorNodeColorBalance', 'CompositorNodeHueSat',
                                        'CompositorNodeCurveRGB', 'CompositorNodeBrightContrast'))


def chk_viewer(s):
    t = _ctree(s)
    v = H.first(H.nodes_of(t, 'CompositorNodeViewer')) if t else None
    return bool(v and v.inputs[0].is_linked)


def solve_viewer(s):
    solve_new_comp(s)
    t = _ctree(s)
    v = _c_node(s, 'CompositorNodeViewer', (300, -200))
    out = _c_out(t)
    src = out.inputs[0].links[0].from_socket if out.inputs[0].is_linked else None
    if src:
        t.links.new(src, v.inputs[0])


L_COMP = Lesson(
    "suite_compositing", "Compositing: Post-Processing", 3,
    """The Compositor processes rendered images with nodes - glows, colour grading, lens effects, mixing
passes - like a built-in Photoshop/Nuke. Add a bloom glow and a colour grade to a render of a glowing orb.""",
    track=TRACK, minutes=10, setup=_setup_comp, workspace="Compositing",
    goals=["Compositing workspace", "Compositor node trees", "Glare (bloom)", "Colour grading",
           "Viewer & backdrop"],
    steps=[
        Step("Open Compositing", "Click the 'Compositing' workspace tab (it's to the right of the other tabs; "
             "scroll the tab bar if needed).", lambda s: H.any_area(ui_type='CompositorNodeTree') is not None,
             interactive=True, solve=lambda s: bpy.ops.ltb.workspace(name="Compositing")),
        Step("New compositor tree", """In the compositor header click New. You get a Render Layers node (the
rendered image) connected to the output.""",
             lambda s: _ctree(s) is not None, menu="Compositor header > New", solve=solve_new_comp),
        Step("Add Glare", """Shift+A > Filter > Glare, dropped onto the link between Render Layers and the output.""",
             lambda s: _c_feeds(s, 'CompositorNodeGlare'), keys="Shift A > Filter > Glare",
             solve=lambda s: _insert(s, 'CompositorNodeGlare', (0, 0))),
        Step("Make it bloom", "On the Glare node set Type to Bloom (or Fog Glow) and raise Strength a bit. "
             "Bright parts of the image now bleed soft light.", chk_glare_type, solve=solve_glare_type),
        Step("Colour grade", """Add Shift+A > Color > Adjust > Color Balance after the Glare (or Hue/Saturation,
RGB Curves). Push the Gain slightly warm and Lift slightly cool for a cinematic grade.""",
             chk_grade, keys="Shift A > Color > Color Balance",
             solve=lambda s: _insert(s, 'CompositorNodeColorBalance', (200, 0))),
        Step("Preview with a Viewer", """Add Shift+A > Output > Viewer and connect the final image into it. With
the backdrop enabled (header 'Backdrop' button) the image shows behind the nodes. Press F12 to render -
the compositor runs on every render.""",
             chk_viewer, keys="Shift A > Output > Viewer · F12", solve=solve_viewer,
             tip="In the 3D viewport's Rendered mode, Viewport Shading > Compositor: Always previews compositing live."),
    ],
    outro="Compositing is where renders get their final polish - and where render passes come together.",
)


# ---------------------------------------------------------------------------
# 12.2 Video Sequencer
# ---------------------------------------------------------------------------

def _sed(s):
    return s.scene.sequence_editor


def _strips(s, type=None):
    sed = _sed(s)
    if not sed:
        return []
    return [x for x in sed.strips_all if type is None or x.type == type]


def _ensure_sed(s):
    return s.scene.sequence_editor or s.scene.sequence_editor_create()


def solve_color(s):
    _ensure_sed(s).strips.new_effect(name="Background", type='COLOR', channel=1, frame_start=1, length=25)
    st = _strips(s, 'COLOR')[0]
    st.color = (0.1, 0.2, 0.5)


def chk_text(s):
    return any(t.text.strip() and t.text != "Text" for t in _strips(s, 'TEXT'))


def solve_text(s):
    t = _strips(s, 'TEXT')
    t = t[0] if t else _ensure_sed(s).strips.new_effect(name="Title", type='TEXT', channel=2, frame_start=1, length=25)
    t.text = "My First Edit"


def chk_lengths(s):
    c, t = _strips(s, 'COLOR'), _strips(s, 'TEXT')
    if not c or not t:
        return False
    return abs(c[0].frame_final_end - t[0].frame_final_end) <= 1 and c[0].frame_final_duration >= 48


def solve_lengths(s):
    c, t = _strips(s, 'COLOR')[0], _strips(s, 'TEXT')[0]
    c.frame_final_duration = 120
    t.frame_final_start = c.frame_final_start
    t.frame_final_end = c.frame_final_end


def chk_fade(s):
    return any("blend_alpha" in fc.data_path for fc in H.fcurves(s.scene))


def solve_fade(s):
    t = _strips(s, 'TEXT')[0]
    a, b = t.frame_final_start, t.frame_final_end
    for f, v in ((a, 0.0), (a + 12, 1.0), (b - 12, 1.0), (b, 0.0)):
        t.blend_alpha = v
        t.keyframe_insert("blend_alpha", frame=f)


def _open_vse(s):
    win = s.window
    if not win:
        return
    a = next((a for a in win.screen.areas if a.type == 'DOPESHEET_EDITOR'), None) or \
        min((a for a in win.screen.areas if a.type != 'VIEW_3D'), key=lambda a: a.width * a.height, default=None)
    if a:
        a.ui_type = 'SEQUENCE_EDITOR'


L_VSE = Lesson(
    "suite_vse", "Video Editing: The Sequencer", 2,
    """Blender includes a full video editor (the Video Sequencer, VSE). Cut together strips of colour, text,
movies, images, sounds and 3D scenes on a multi-track timeline. You'll make a simple title card with fades.""",
    track=TRACK, minutes=10, setup=lambda s: (set_engine(s), setattr(s.scene, "frame_end", 120)),
    goals=["Opening the Sequencer", "Colour & text strips", "Channels and trimming", "Fades",
           "Rendering video"],
    steps=[
        Step("Open a Sequencer", """Hover over the Timeline at the bottom, press Ctrl+Space to enlarge it, and
change its editor type (top-left dropdown) to Video Sequencer. (File > New > Video Editing gives a full
editing layout.)""",
             lambda s: H.any_area(type='SEQUENCE_EDITOR') is not None, interactive=True, solve=_open_vse),
        Step("Add a colour background", "In the Sequencer: Add > Color. A coloured strip appears in channel 1. "
             "Pick its colour in the Sidebar (N) > Strip tab.", lambda s: bool(_strips(s, 'COLOR')),
             menu="Sequencer > Add > Color", solve=solve_color),
        Step("Add a title", """Add > Text. In the Sidebar's Effect Strip panel type your title in the Text field,
change size and position. Higher channels draw on top of lower ones.""",
             chk_text, menu="Sequencer > Add > Text", solve=solve_text),
        Step("Trim to length", """Drag the right handle (the end) of the colour strip to frame ~120, and the text
strip so it ends at the same frame. Or select a strip and set its Length in the Sidebar > Strip > Time.""",
             chk_lengths, keys="Drag strip ends · G moves strips", solve=solve_lengths),
        Step("Fade the title in and out", """Select the text strip and use Strip > Fade > Fade In and Out
(in Blender 4.x it's under Add > Fade). It keyframes the strip's Opacity at both ends.""",
             chk_fade, menu="Strip > Fade > Fade In and Out", solve=solve_fade),
        Step("Edit and render", """Essential editing keys: K cuts at the playhead, Shift+K hard-cuts, G moves,
Ctrl+G makes a meta-strip, Add > Movie/Sound/Image imports media, Add > Scene puts a 3D scene in the edit.

To export: Output properties > File Format: FFmpeg Video (Container MPEG-4, Codec H.264), then Render >
Render Animation (Ctrl+F12)."""),
    ],
    outro="Many people edit whole YouTube videos and short films right here.",
)


# ---------------------------------------------------------------------------
# 12.3 Grease Pencil
# ---------------------------------------------------------------------------

def _gp(s):
    return s.obj("gp", 'GREASEPENCIL')


def solve_gp(s):
    op(s, bpy.ops.object.grease_pencil_add, type='EMPTY', location=(0, 0, 0))
    s.bind("gp", H.active(s))


def _drawings(g):
    out = []
    for layer in g.data.layers:
        for fr in layer.frames:
            if fr.drawing:
                out.append(fr.drawing)
    return out


def _stroke_count(g):
    return sum(len(d.strokes) for d in _drawings(g)) if g else 0


def solve_strokes(s):
    g = _gp(s)
    mode = g.mode
    H.set_mode(s, g, 'OBJECT')
    layer = g.data.layers[0] if len(g.data.layers) else g.data.layers.new("Lines")
    fr = layer.current_frame() or (layer.frames[0] if len(layer.frames) else layer.frames.new(s.scene.frame_current))
    d = fr.drawing
    start = len(d.strokes)
    d.add_strokes([16, 16, 16])
    for k, st in enumerate(list(d.strokes)[start:]):
        for i, p in enumerate(st.points):
            t = i / 15
            p.position = (-1 + 2 * t, 0, 0.6 * k + 0.25 * math.sin(t * math.pi * 2 + k))
            p.radius = 0.02
    H.set_mode(s, g, mode if mode != 'EDIT' else 'OBJECT')


def solve_gp_mat(s):
    g = _gp(s)
    m = bpy.data.materials.new("Red Ink")
    bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = (0.9, 0.1, 0.1, 1)
    g.data.materials.append(m)


def _frames(g):
    return {fr.frame_number for layer in g.data.layers for fr in layer.frames} if g else set()


def solve_frame(s):
    g = _gp(s)
    layer = g.data.layers[0]
    f = max(_frames(g)) + 10
    layer.frames.new(f)
    s.scene.frame_set(f)


L_GP = Lesson(
    "suite_grease_pencil", "Grease Pencil: Draw in 3D", 2,
    """Grease Pencil is a 2D drawing and animation system living inside 3D space - storyboards, 2D
animation, notes and stylised strokes. Draw strokes, use materials and layers, and make a two-frame
flipbook animation.""",
    track=TRACK, minutes=10, setup=lambda s: default_scene(s, cube=False),
    goals=["Grease Pencil objects", "Draw Mode", "Stroke materials", "Layers", "Frame-by-frame drawing"],
    steps=[
        Step("Add a Grease Pencil object", "Shift+A > Grease Pencil > Blank. Look at it from the front "
             "(Numpad 1) - strokes are drawn on the view plane by default.",
             lambda s: bool(s.bind("gp", new_in_step(s, 'GREASEPENCIL'))), keys="Shift A > Grease Pencil > Blank · Numpad 1",
             solve=solve_gp),
        Step("Enter Draw Mode", "With it selected, switch to Draw Mode (mode dropdown, or Ctrl+Tab).",
             lambda s: _gp(s) and _gp(s).mode == 'PAINT_GREASE_PENCIL', keys="Ctrl Tab",
             solve=lambda s: H.set_mode(s, _gp(s), 'PAINT_GREASE_PENCIL')),
        Step("Draw!", """Click and drag in the viewport to draw strokes - draw at least three (a little
character, a tree, your name...). F changes the brush size, Shift+F the strength; E is the eraser, Ctrl+Z
undoes a stroke.""",
             lambda s: _stroke_count(_gp(s)) >= 3, keys="Drag · F size · E eraser", solve=solve_strokes),
        Step("A new colour", """In the Material tab click '+' then New to add another stroke material and pick a
colour. Click the material in the list to draw with it.""",
             lambda s: _gp(s) and len(_gp(s).data.materials) >= 2, menu="Properties > Material > + > New",
             solve=solve_gp_mat),
        Step("Use layers", "In the Object Data tab (stroke icon) > Layers click '+' to add a layer. Draw colour "
             "or shading on its own layer, like in a 2D paint app.",
             lambda s: _gp(s) and len(_gp(s).data.layers) >= 2, menu="Properties > Grease Pencil data > Layers > +",
             solve=lambda s: _gp(s).data.layers.new("Color")),
        Step("Frame-by-frame animation", """Move the playhead to frame 10 and draw again: a new drawing keyframe
is created (see the Dope Sheet > Grease Pencil mode). Scrub between frames 1 and 10 to flip between your
drawings. Turn on Onion Skinning in the viewport Overlays to see neighbouring frames.""",
             lambda s: len(_frames(_gp(s))) >= 2, keys="Right arrow ×9 · draw", solve=solve_frame),
        Step("Going further", """• Edit Mode (Tab) edits strokes' points; Sculpt Mode pushes them around
• Modifiers like Line Art draw outlines of 3D objects automatically
• Shift+A > Grease Pencil > Scene Line Art makes a comic/anime outline of the whole scene"""),
    ],
    outro="Grease Pencil turns Blender into a 2D animation studio - and pairs beautifully with 3D.",
)


# ---------------------------------------------------------------------------
# 12.4 Python scripting
# ---------------------------------------------------------------------------

GRID_SCRIPT = '''import bpy

# Make a 3 x 3 grid of cubes
for x in range(3):
    for y in range(3):
        bpy.ops.mesh.primitive_cube_add(size=0.8, location=(x * 2, y * 2 + 4, 0))
        bpy.context.object.name = f"Grid_{x}_{y}"
'''


def _new_cubes(s, near=None):
    out = []
    for o in H.new_objects(s, 'MESH'):
        if H.counts(o)[0] == 8:
            out.append(o)
    return out


def chk_console_cube(s):
    for o in _new_cubes(s):
        if abs(o.location.z - 3) < 0.01:
            s.bind("pycube", o)
            return True
    return False


def solve_console_cube(s):
    op(s, bpy.ops.mesh.primitive_cube_add, location=(0, 0, 3))
    s.bind("pycube", H.active(s))


def solve_grid(s):
    txt = bpy.data.texts.get("grid.py") or bpy.data.texts.new("grid.py")
    txt.from_string(GRID_SCRIPT)
    with s.override():
        exec(compile(GRID_SCRIPT, "grid.py", "exec"), {"bpy": bpy, "__name__": "__main__"})


L_PY = Lesson(
    "suite_python", "Python Scripting", 4,
    """Almost everything in Blender can be done from Python - the language its own UI is written in.
You'll run commands in the Python Console, change data directly, and write and run a script that builds a
grid of cubes.""",
    track=TRACK, minutes=12, setup=lambda s: default_scene(s, cube=False), workspace="Scripting",
    goals=["Scripting workspace", "Python Console", "bpy.ops vs bpy.data", "Text Editor & Run Script",
           "Python tooltips"],
    steps=[
        Step("Open Scripting", """Click the 'Scripting' workspace tab. You get a Python Console (bottom-left),
a Text Editor (middle) and an Info log (bottom-right) that prints the Python for everything you click.""",
             lambda s: H.any_area(type='CONSOLE') is not None, interactive=True,
             solve=lambda s: bpy.ops.ltb.workspace(name="Scripting")),
        Step("Run a command", """Click in the Python Console and type:

bpy.ops.mesh.primitive_cube_add(location=(0, 0, 3))

and press Enter. A cube appears 3 m up. That's exactly what Shift+A > Cube does. (Ctrl+Space in the
console autocompletes.)""",
             chk_console_cube, keys="type · Enter · Ctrl Space autocompletes", solve=solve_console_cube),
        Step("Change data directly", """Now type:

C.object.location.x = 2

C is a shortcut for bpy.context: the active object moves. bpy.data gives you everything in the file, e.g.
bpy.data.objects['Camera'].""",
             lambda s: s.obj("pycube") and abs(s.obj("pycube").location.x - 2) < 0.01,
             keys="C.object.location.x = 2", solve=lambda s: setattr(s.obj("pycube").location, "x", 2.0)),
        Step("Write a script", """In the Text Editor click New, then type (or paste) this script:

import bpy
for x in range(3):
    for y in range(3):
        bpy.ops.mesh.primitive_cube_add(size=0.8, location=(x * 2, y * 2 + 4, 0))

Run it with the ▶ button in the header (or Alt+P with the mouse over the text).""",
             lambda s: len(_new_cubes(s)) >= 9, keys="New · type · Alt P", solve=solve_grid,
             hint="Python is indentation-sensitive: the inner lines must be indented with spaces."),
        Step("Python tooltips", """Edit > Preferences > Interface > Display: tick 'Python Tooltips'. Hovering any
button or field now shows its Python path. Right-click a field > Copy Data Path copies it.""",
             lambda s: bpy.context.preferences.view.show_tooltips_python,
             menu="Edit > Preferences > Interface > Python Tooltips",
             solve=lambda s: setattr(bpy.context.preferences.view, "show_tooltips_python", True)),
        Step("Where to go next", """• The Info editor shows the code of what you click - copy it into scripts.
• Help > Python API Reference opens the full docs.
• Templates (Text Editor > Templates > Python) contain ready-made operators, panels and add-ons.
• This very tutor is a Python add-on - its lessons live in learn_to_blender/lessons/ if you want to write
  your own!"""),
    ],
    outro="With Python you can automate anything, build tools and write add-ons. You've completed the tour!",
)


LESSONS = [L_COMP, L_VSE, L_GP, L_PY]
