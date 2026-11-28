"""Track 5 - Lighting, Camera & Rendering."""

from ._common import *
from .t04_materials import _shading_is, _set_shading

TRACK = "Lighting, Camera & Rendering"


def _setup_stage(s, lights=False, cam_loc=(9, -9, 3), cam_rot=(1.45, 0, 0.78)):
    ensure_world(s, (0.0, 0.0, 0.0), 1.0)
    set_engine(s)
    floor = add_mesh(s, "Floor", H.bm_plane, size=20, select=False)
    H.assign_material(floor, H.new_material("Floor", (0.6, 0.6, 0.6), 0.6))
    op(s, bpy.ops.mesh.primitive_monkey_add, location=(0, 0, 1))
    m = H.active(s)
    m.name = "Hero"
    m.rotation_euler = (math.radians(-20), 0, 0)
    H.add_mod(m, 'SUBSURF', levels=2)
    H.shade_smooth(m)
    H.assign_material(m, H.new_material("Hero", (0.8, 0.45, 0.2), 0.35))
    s.bind("hero", m)
    if lights:
        add_light(s, "Key", 'AREA', 800, loc=(4, -3, 5), rot=(0.6, 0, 0.9))
        add_light(s, "Fill", 'AREA', 200, loc=(-4, -3, 2), rot=(1.2, 0, -0.9))
        ensure_world(s, (0.05, 0.06, 0.08), 1.0)
    add_camera(s, loc=cam_loc, rot=cam_rot)


def _lights(s):
    return H.user_objects(s, 'LIGHT')


def _key(s):
    return s.obj("key", 'LIGHT')


def chk_area(s):
    o = new_in_step(s, 'LIGHT', lambda o: o.data.type == 'AREA')
    return bool(s.bind("key", o))


def solve_area(s):
    ld = bpy.data.lights.new("Key", 'AREA')
    ld.energy = 10
    o = bpy.data.objects.new("Key", ld)
    s.scene.collection.objects.link(o)
    H.make_active(s, o)
    s.bind("key", o)


def _aim(o, target=Vector((0, 0, 1))):
    d = target - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def chk_key_placed(s):
    o = _key(s)
    if not o:
        return False
    pos = o.matrix_world.translation
    fwd = o.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    to_hero = (Vector((0, 0, 1)) - pos).normalized()
    return pos.z > 2 and (pos - Vector((0, 0, 1))).length > 2.5 and fwd.dot(to_hero) > 0.8


def solve_key_placed(s):
    o = _key(s)
    o.location = (4, -3, 5)
    _aim(o)


def _brightest(s, exclude=()):
    ls = [o for o in _lights(s) if o not in exclude]
    return max(ls, key=lambda o: o.data.energy) if ls else None


def chk_fill(s):
    k = _key(s)
    for o in _lights(s):
        if o == k:
            continue
        if k and o.data.energy < k.data.energy * 0.8 and (o.location.x * k.location.x) < 0:
            s.bind("fill", o)
            return True
    return False


def solve_fill(s):
    ld = bpy.data.lights.new("Fill", 'AREA')
    ld.energy = _key(s).data.energy * 0.3
    ld.size = 3
    o = bpy.data.objects.new("Fill", ld)
    s.scene.collection.objects.link(o)
    o.location = (-4, -3, 2.5)
    _aim(o)
    s.bind("fill", o)


def chk_rim(s):
    for o in _lights(s):
        if o.location.y > 1.5 and o.location.z > 1.0:
            s.bind("rim", o)
            return True
    return False


def solve_rim(s):
    ld = bpy.data.lights.new("Rim", 'SPOT')
    ld.energy = 1500
    o = bpy.data.objects.new("Rim", ld)
    s.scene.collection.objects.link(o)
    o.location = (1, 4, 3.5)
    _aim(o)
    s.bind("rim", o)


def chk_fill_cool(s):
    f = s.obj("fill", 'LIGHT')
    if not f:
        return False
    c = f.data.color
    if getattr(f.data, "use_temperature", False):
        return f.data.temperature > 7000
    return c[2] > c[0] + 0.1


def solve_fill_cool(s):
    f = s.obj("fill", 'LIGHT')
    if hasattr(f.data, "use_temperature"):
        f.data.use_temperature = False
    f.data.color = (0.6, 0.75, 1.0)


def _world_bg(s):
    w = s.scene.world
    if not w or not w.node_tree:
        return None
    return H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground'))


def chk_world(s):
    bg = _world_bg(s)
    if not bg:
        return False
    c = bg.inputs["Color"].default_value
    strength = bg.inputs["Strength"].default_value
    return max(c[:3]) * strength > 0.02 or bg.inputs["Color"].is_linked


def solve_world(s):
    bg = _world_bg(s)
    bg.inputs["Color"].default_value = (0.05, 0.07, 0.1, 1)
    bg.inputs["Strength"].default_value = 1.0


L_LIGHTS = Lesson(
    "render_lights", "Three-Point Lighting", 2,
    """Lighting makes or breaks a render. Using the classic three-point setup from photography - a key
light, a softer fill and a rim light from behind - you'll light a hero object, then add world light.""",
    track=TRACK, minutes=12, setup=_setup_stage,
    goals=["Rendered viewport", "Area, Point, Spot and Sun lights", "Power and size", "Light colour",
           "Key / fill / rim", "World lighting"],
    steps=[
        Step("Rendered view", """Press Z > Rendered. With no lights and a black world, the scene is black -
that's the starting point. (The camera view helps too: Numpad 0.)""",
             _shading_is('RENDERED'), keys="Z > Rendered", interactive=True, solve=_set_shading('RENDERED')),
        Step("Add an area light", "Shift+A > Light > Area. Area lights are soft, like a studio softbox.",
             chk_area, keys="Shift A > Light > Area", solve=solve_area),
        Step("Place the key light", """Move it up and to the front-right of the monkey (G, around X 4, Y -3,
Z 5) and aim it at the monkey. Easy aiming: with the light selected, drag the small yellow dot on its gizmo
(appears with the light selected) onto the monkey, or rotate with R.""",
             chk_key_placed, keys="G · R · drag the light's yellow target dot", solve=solve_key_placed,
             hint="The light shines along the dashed line out of its face. Its target gizmo snaps to surfaces."),
        Step("Key light power", """Open the Light properties (green bulb tab) and set Power to about 800 W. Also
try Size: a bigger light gives softer shadows.""",
             lambda s: _key(s) and _key(s).data.energy >= 300, menu="Properties > Light (green bulb) > Power",
             solve=lambda s: setattr(_key(s).data, "energy", 800)),
        Step("Add a fill light", """Shift+D the key light and move it to the other side (front-left, lower).
Lower its Power to about a quarter of the key. The fill softens the dark side without killing the shape.""",
             chk_fill, keys="Shift D · G · Power", solve=solve_fill),
        Step("Add a rim light", """Add a Spot (or Area) light BEHIND the monkey, above it, pointing at the back
of its head. A bright rim outlines the silhouette and separates it from the background.""",
             chk_rim, keys="Shift A > Light > Spot", solve=solve_rim),
        Step("Cool the fill", "Give the fill light a slightly blue Color. Warm key + cool fill is a classic "
             "cinematic look.", chk_fill_cool, menu="Light properties > Color", solve=solve_fill_cool),
        Step("World light", """Open the World properties (red globe tab). Set Color to a dark blue-grey with
Strength 1. The world lights everything from all directions, like the sky.

For realism, click the dot next to Color > Sky Texture or Environment Texture (an HDRI image).""",
             chk_world, menu="Properties > World > Surface > Color", solve=solve_world),
        Step("Light types recap", """• Point - a bare bulb, light in all directions
• Spot - a cone, with Spot Size and Blend
• Area - soft, rectangular or disk
• Sun - parallel light from infinitely far; Strength is in W/m² (try 3-5)

Shadows soften with light size (or Sun Angle). Emissive materials can also be lights."""),
    ],
    outro="Light your subjects deliberately: shape (key), softness (fill), separation (rim), mood (world).",
)


# ---------------------------------------------------------------------------
# 5.2 Camera & rendering
# ---------------------------------------------------------------------------

def _cam(s):
    return s.scene.camera


def chk_cam_view(s):
    _, _, rv = H.view3d(s)
    return bool(rv and rv.view_perspective == 'CAMERA')


def _snap_cam(s):
    c = _cam(s)
    if c:
        s.snap["cam"] = (tuple(c.location), tuple(c.rotation_euler))


def chk_cam_moved(s):
    c = _cam(s)
    b = s.snap.get("cam")
    if not c or not b:
        return False
    return (Vector(c.location) - Vector(b[0])).length > 0.2 or \
        (Vector(c.rotation_euler) - Vector(b[1])).length > 0.05


def solve_cam(s):
    c = _cam(s)
    c.location = (5.5, -6, 2.2)
    _aim(c, Vector((0, 0, 1)))


def chk_dof(s):
    c = _cam(s)
    d = c.data.dof
    return d.use_dof and (d.focus_object is not None or d.focus_distance > 0.1) and d.aperture_fstop <= 4


def solve_dof(s):
    d = _cam(s).data.dof
    d.use_dof = True
    d.focus_object = s.obj("hero")
    d.aperture_fstop = 1.4


def chk_portrait(s):
    r = s.scene.render
    return r.resolution_y > r.resolution_x


def solve_portrait(s):
    r = s.scene.render
    r.resolution_x, r.resolution_y = 1080, 1350


def chk_cycles(s):
    return s.scene.render.engine == 'CYCLES'


def solve_cycles(s):
    try:
        s.scene.render.engine = 'CYCLES'
    except TypeError:
        pass


def chk_samples(s):
    c = getattr(s.scene, "cycles", None)
    return bool(c and c.samples <= 512 and c.use_denoising)


def solve_samples(s):
    c = s.scene.cycles
    c.samples = 128
    c.use_denoising = True


def chk_rendered(s):
    img = bpy.data.images.get("Render Result")
    return bool(img and img.has_data) or s.snap.get("rendered", False)


def _setup_cam(s):
    _setup_stage(s, lights=True)
    r = s.scene.render
    r.resolution_x, r.resolution_y = 1920, 1080
    try:
        r.engine = 'BLENDER_EEVEE'
    except TypeError:
        pass


def _solve_render(s):
    s.snap["rendered"] = True
    bpy.ops.render.render('INVOKE_DEFAULT')


L_CAMERA = Lesson(
    "render_camera", "Camera & Rendering", 2,
    """A render is a photo taken by the scene's active camera. You'll look through it, frame a shot,
choose a lens and depth of field, set the image size, compare EEVEE with Cycles and render a still.""",
    track=TRACK, minutes=14, setup=_setup_cam,
    goals=["Camera view (Numpad 0)", "Framing: Lock Camera to View / Align to View", "Focal length",
           "Depth of field", "Resolution", "EEVEE vs Cycles, samples & denoising", "F12 render"],
    steps=[
        Step("Look through the camera", "Hover over the viewport and press Numpad 0. The dark frame shows "
             "exactly what will be rendered.",
             chk_cam_view, keys="Numpad 0", menu="View > Cameras > Active Camera", interactive=True,
             solve=lambda s: setattr(H.view3d(s)[2], "view_perspective", 'CAMERA')),
        Step("Frame your shot", """Two good ways:

• Navigate to a nice view, then Ctrl+Alt+Numpad 0 snaps the camera to it.
• Or open Sidebar (N) > View tab, tick 'Lock Camera to View', then orbit/zoom while in camera view and
  the camera follows. Untick it afterwards!

Frame the monkey a bit closer than now.""",
             chk_cam_moved, keys="Ctrl Alt Numpad 0", menu="Sidebar > View > Lock Camera to View",
             enter=_snap_cam, solve=solve_cam),
        Step("Focal length", """Select the camera (click its frame in camera view, or in the Outliner). In the
Camera properties (green camera tab) set Focal Length to 85 mm. Long lenses flatten perspective - flattering
for portraits. Re-frame if needed.""",
             lambda s: _cam(s).data.lens >= 70, menu="Properties > Camera (green) > Lens > Focal Length",
             solve=lambda s: setattr(_cam(s).data, "lens", 85)),
        Step("Depth of field", """In the Camera properties enable Depth of Field, set Focus on Object to the
monkey ('Hero') and F-Stop to 1.4. Lower F-stop = blurrier background.""",
             chk_dof, menu="Camera > Depth of Field", solve=solve_dof),
        Step("Image size", """Open the Output properties (printer tab). Set Resolution to 1080 × 1350 - a
portrait (Instagram-style) frame. The camera frame updates.""",
             chk_portrait, menu="Properties > Output > Format > Resolution", solve=solve_portrait),
        Step("Switch to Cycles", """Open the Render properties (back-of-camera tab) and set Render Engine to
Cycles. EEVEE is a fast real-time engine; Cycles is a path tracer - slower, but physically accurate light
bounces, reflections and soft shadows. Look at Rendered viewport to compare.""",
             chk_cycles, menu="Properties > Render > Render Engine", solve=solve_cycles,
             tip="If you have a GPU, Edit > Preferences > System > Cycles Render Devices, then set Device: GPU Compute."),
        Step("Samples & denoising", """Under Render > Sampling > Render set Max Samples to 128 and make sure
Denoise is ticked. The denoiser cleans up the grain so you can use far fewer samples.""",
             chk_samples, menu="Render > Sampling > Render", solve=solve_samples),
        Step("Render!", """Press F12. A render window opens and the image builds up. When it's done use
Image > Save As (Shift+Alt+S) to save it. Esc or closing the window returns to Blender.

Animations render with Ctrl+F12 to the folder set in Output > Output.""",
             chk_rendered, keys="F12  ·  Image > Save As", interactive=True, solve=_solve_render),
    ],
    outro="You can now produce finished images. Good lighting + a long lens + shallow depth of field already "
          "looks professional.",
)


LESSONS = [L_LIGHTS, L_CAMERA]
