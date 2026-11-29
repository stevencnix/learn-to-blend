"""Realism - the professional workflow for believable renders.

Realistic scenes are built from references and high-quality assets, then lit and graded with care. These
lessons teach that workflow with free assets: reading a reference, photographic PBR textures (Poly Haven,
CC0), kitbashing with a modular kit (Poly Haven, CC0), and people with MPFB (MakeHuman for Blender) and the
CC0 MakeHuman clothes packs. Downloads go through learn_to_blender.assets and need Blender's
"Allow Online Access" preference.
"""

import os

from ._common import *
from .. import assets as A

TRACK = "Year 4: Realism"
MPFB = "bl_ext.user_default.mpfb"


def _online_note():
    return "Needs internet and Edit > Preferences > System > Network > Allow Online Access."


def _stage(s, cam=(5, -7, 2.0), target=(0, 0, 1.0), floor=False):
    ensure_world(s, (0.05, 0.05, 0.06), 1.0)
    set_engine(s, 'CYCLES')
    add_light(s, "Key", 'AREA', 500, loc=(3, -4, 5), rot=H.look_at((3, -4, 5), target))
    add_camera(s, loc=cam, rot=H.look_at(cam, target))


# ===========================================================================
# R1 Reading a reference
# ===========================================================================

def _ref_empties(s):
    return [o for o in H.user_objects(s, 'EMPTY') if o.empty_display_type == 'IMAGE' and o.data]


def chk_ref_image(s):
    return bool(_ref_empties(s))


def solve_ref_image(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    img = bpy.data.images.new("Your Reference Photo", 800, 1000)
    e = bpy.data.objects.new("Reference", None)
    e.empty_display_type = 'IMAGE'
    e.data = img
    e.empty_display_size = 6
    e.location = (0, 6, 3)
    e.rotation_euler = (math.radians(90), 0, 0)
    s.scene.collection.objects.link(e)


def chk_camera_match(s):
    c = s.scene.camera
    r = s.scene.render
    return bool(c and r.resolution_y > r.resolution_x and c.data.lens <= 35 and
                1.0 <= c.matrix_world.translation.z <= 2.0)


def solve_camera_match(s):
    c = s.scene.camera
    r = s.scene.render
    r.resolution_x, r.resolution_y = 1080, 1350
    c.data.lens = 24
    c.location.z = 1.5


ANALYSIS = [
    ("Light sources: list every one and its colour (signs, windows, sky, the far end)", None),
    ("Value structure: where are the darkest darks and the brightest brights?", None),
    ("Atmosphere: how fog or haze separates near, middle and far", None),
    ("Materials: which surfaces are wet, rough, metallic or glowing?", None),
    ("Scale cues: people, doors, windows, signs: things of known size", None),
    ("Detail density: where it is busiest, and where the eye rests", None),
    ("Camera: how high it is, how wide the lens is, where the horizon sits", None),
]

L_REFERENCE = Lesson(
    "realism_reference", "Reading a Reference", 3,
    """Every convincing render starts from reference. Professionals work from photographs of real places,
not from imagination: the light, the clutter and the scale are already solved in a photo. You'll put a
reference image in the viewport, take it apart with a checklist, and match your camera to it.""",
    track=TRACK, minutes=15, setup=lambda s: _stage(s),
    goals=["Collecting reference photos", "Reference images in the viewport", "Analysing light, value and detail",
           "Matching camera height, lens and aspect"],
    steps=[
        Step("Collect references", """Find 3-5 photos of the kind of place you want to make: your own photos are
best, or free sources such as Unsplash and Pexels (check each licence before using a photo in your work). For
a workshop: real garages, bike shops and sheds, ideally with sun coming in. One photo sets the mood; the others
show details (how a bench is built, what hangs on the walls, where dust and grease collect)."""),
        Step("Put it in the viewport", """Shift+A > Image > Reference and pick your main photo. It appears as an
image you can place behind your work. Rotate it upright (R X 90) and move it out of the way. Show Me adds an
empty placeholder frame so you can carry on, but the lesson only works with a real photo.""",
             chk_ref_image, keys="Shift A > Image > Reference · R X 90", solve=solve_ref_image, mode='OBJECT'),
        Step("Take it apart", """Look at the reference for a few minutes and answer each question below. Write the
answers down if you like. This is what artists do before modelling anything, and it's the step beginners skip.""",
             checklist=ANALYSIS),
        Step("Match the camera", """Copy the photo's framing: Output Properties > Resolution to the photo's shape
(portrait 1080 x 1350 for a phone photo), a wide lens (24 mm is typical for a phone), and the camera at the
photographer's eye height, about 1.5 m.""",
             chk_camera_match, menu="Output > Resolution · Camera > Focal Length 24 · camera Z 1.5",
             solve=solve_camera_match),
        Step("Rules of realism", """• Every light has a source you could point to
• Nothing is perfect: wear, stains, dents, uneven spacing
• Real scale: build in metres, check against people and doors
• Detail goes where the camera looks; calm areas let the eye rest
• Values first: if it reads in black and white, the colours will work
• Air: fog, haze and depth of field separate near from far"""),
    ],
    outro="With a reference and its analysis, every later decision has an answer: look at the photo.",
)


# ===========================================================================
# R2 Photo textures (PBR)
# ===========================================================================

TEX = "worn_asphalt"


def _setup_pbr(s):
    _stage(s, cam=(4.5, -5.5, 2.5), target=(0, 0, 0.3))
    op(s, bpy.ops.mesh.primitive_plane_add, size=10)
    p = H.active(s)
    p.name = "Ground"
    s.bind("ground", p)


def chk_online(s):
    return A.online_ok()


def solve_online(s):
    try:
        bpy.context.preferences.system.use_online_access = True
    except Exception:
        pass


def _tex_on_disk():
    d = os.path.join(A.cache_dir(), TEX)
    if not os.path.isdir(d):
        return False
    files = [f for r, _, fs in os.walk(d) for f in fs]
    return any("_diff_" in f for f in files) and any("_rough_" in f for f in files)


def chk_downloaded(s):
    return _tex_on_disk()


def download_tex(s):
    A.texture_files(TEX, "2k")


def _tex_folder(s):
    return A.cache_dir(TEX, "2k")


def _gmat(s):
    return H.material(s.obj("ground", 'MESH'))


def chk_pbr(s):
    m = _gmat(s)
    p = H.principled(m)
    if not p:
        return False
    return ('ShaderNodeTexImage' in H.upstream_ids(p.inputs["Base Color"])
            and 'ShaderNodeTexImage' in H.upstream_ids(p.inputs["Roughness"])
            and 'ShaderNodeNormalMap' in H.upstream_ids(p.inputs["Normal"]))


def solve_pbr(s):
    import addon_utils
    try:
        addon_utils.enable("node_wrangler", default_set=True)
    except Exception:
        pass
    m = A.pbr_material("Asphalt", TEX, res="2k", scale=1.0, box=False)
    H.assign_material(s.obj("ground", 'MESH'), m)


def chk_scale(s):
    m = _gmat(s)
    if not m:
        return False
    for n in H.nodes_of(m.node_tree, 'ShaderNodeMapping'):
        sc = n.inputs["Scale"].default_value
        if max(sc[0], sc[1]) >= 2.0:
            return True
    return False


def solve_scale(s):
    m = _gmat(s)
    n = H.first(H.nodes_of(m.node_tree, 'ShaderNodeMapping'))
    n.inputs["Scale"].default_value = (10 / 3, 10 / 3, 1)


def chk_wet(s):
    p = H.principled(_gmat(s))
    return bool(p and p.inputs["Coat Weight"].is_linked and p.inputs["Coat Roughness"].default_value <= 0.1)


def solve_wet(s):
    m = _gmat(s)
    t = m.node_tree
    p = H.principled(m)
    nz = H.node(t, 'ShaderNodeTexNoise', (-900, -650), "puddles")
    nz.inputs["Scale"].default_value = 0.6
    nz.inputs["Detail"].default_value = 6.0
    ramp = H.node(t, 'ShaderNodeValToRGB', (-650, -650), "puddle ramp")
    el = ramp.color_ramp.elements
    el[0].position, el[-1].position = 0.42, 0.5
    tc = H.node(t, 'ShaderNodeTexCoord', (-1300, 0))
    t.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    t.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], p.inputs["Coat Weight"])
    p.inputs["Coat Roughness"].default_value = 0.0
    p.inputs["Coat IOR"].default_value = 1.33


L_PBR = Lesson(
    "realism_pbr", "Photo Textures (PBR)", 3,
    """Real surfaces have colour, roughness and bumps that vary everywhere. Photographic texture sets capture
all three from real materials. You'll download a free CC0 asphalt set from Poly Haven, wire it up with Node
Wrangler in one keystroke, set its real-world scale, and make it rain-wet with puddles.""",
    online=True, track=TRACK, minutes=20, setup=_setup_pbr, workspace="Shading",
    goals=["Allow Online Access", "PBR texture sets (colour, roughness, normal)", "Node Wrangler's Principled setup",
           "Real-world texture scale", "Wet surfaces with a clear coat"],
    steps=[
        Step("Allow downloads", """Edit > Preferences > System > Network: tick Allow Online Access. Blender only
contacts the internet when you allow it. The course downloads free CC0 assets from Poly Haven (polyhaven.com).""",
             chk_online, menu="Edit > Preferences > System > Network > Allow Online Access", solve=solve_online,
             interactive=True),
        Step("Download a texture set", """Click Download below to fetch the "Worn Asphalt" set (2K) from Poly Haven.
A PBR set is several images of the same surface: colour (diffuse), roughness, normal (bumps) and
displacement. Copy the folder path; you'll need it next.""",
             chk_downloaded, actions=[("Download Worn Asphalt (2K)", download_tex)],
             copy=("Copy texture folder", _tex_folder), solve=download_tex,
             tip="On polyhaven.com you can browse thousands of free textures, HDRIs and models, all CC0."),
        Step("One-key material", """Turn on Node Wrangler (Edit > Preferences > Add-ons, it comes with Blender). Select
the plane, give it a New material, then in the Shader Editor click the Principled BSDF and press
Ctrl+Shift+T. Paste the folder path, select the diff, rough and nor_gl images and click Principled Texture
Setup. Node Wrangler wires all of them, including the Normal Map node.""",
             chk_pbr, keys="Node Wrangler · select Principled BSDF · Ctrl Shift T", solve=solve_pbr,
             hint="Without Node Wrangler: add an Image Texture per map (colour in sRGB, the others Non-Color), "
                  "then Color → Base Color, rough → Roughness, nor_gl → Normal Map → Normal."),
        Step("Real-world scale", """This texture covers about 3 x 3 m of real road. The plane is 10 m, so the
texture must repeat about 3.3 times: on the Mapping node set Scale X and Y to 3.33. Wrong scale is the most
common reason textures look fake.""",
             chk_scale, menu="Mapping > Scale 3.33, 3.33", solve=solve_scale),
        Step("Make it wet", """Rain makes a thin, perfectly smooth layer of water. Add a Noise Texture (Object
coordinates, Scale 0.6) into a Color Ramp with stops at 0.42 and 0.5, and connect it to the BSDF's Coat Weight.
Set Coat Roughness 0 and Coat IOR 1.33 (water). Puddles now mirror the world while the dry asphalt stays rough.""",
             chk_wet, solve=solve_wet),
        Step("Texture tips", """• 2K is enough for most surfaces; use 4K only for close-ups
• ambientCG.com is another free CC0 library
• Displacement maps add real depth: plug into Material Output > Displacement with Adaptive Subdivision (Cycles)
• Break up repetition with a second texture at a different scale, mixed by noise"""),
    ],
    outro="Photographic textures at the right scale: the quickest single upgrade to realism.",
)


# ===========================================================================
# R3 Kitbashing with a modular kit
# ===========================================================================

KIT = "modular_urban_apartments_facade"


def _kit_meshes():
    lib = bpy.data.collections.get("Kit Library")
    return {o.data for o in lib.objects if o.type == 'MESH'} if lib else set()


def chk_kit(s):
    return len(_kit_meshes()) >= 50


def get_kit(s):
    lib = bpy.data.collections.get("Kit Library") or bpy.data.collections.new("Kit Library")
    if lib.name not in s.scene.collection.children:
        s.scene.collection.children.link(lib)
    if not lib.objects:
        A.model(KIT, lib)


def chk_snap(s):
    ts = s.scene.tool_settings
    return ts.use_snap and 'INCREMENT' in ts.snap_elements and ts.use_snap_grid_absolute


def solve_snap(s):
    ts = s.scene.tool_settings
    ts.use_snap = True
    ts.snap_elements = {'INCREMENT'}
    ts.use_snap_grid_absolute = True


def _placed(s, prefix):
    """Kit pieces placed in the scene (copies sharing a mesh with a Kit Library piece) whose name starts with prefix."""
    lib = bpy.data.collections.get("Kit Library")
    meshes = {o.data: o for o in lib.objects} if lib else {}
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o.data in meshes and not any(c.name.startswith("Kit Library") for c in o.users_collection):
            if meshes[o.data].name.split(".")[0].startswith(prefix):
                out.append(o)
    return out


def _on_grid(o):
    x, y, z = o.location
    return all(abs(v / 3 - round(v / 3)) < 0.02 for v in (x, z))


def chk_wall(s):
    walls = [o for o in _placed(s, "wall_") if _on_grid(o)]
    return len(walls) >= 6


def _kit(s):
    lib = bpy.data.collections.get("Kit Library")
    return {o.name.split(".")[0]: o for o in lib.objects} if lib else {}


def _copy(src, loc, coll):
    o = src.copy()
    o.location = loc
    o.rotation_euler = (0, 0, 0)
    coll.objects.link(o)
    return o


def solve_wall(s):
    if not _kit(s):
        get_kit(s)
    kit = _kit(s)
    coll = s.scene.collection
    names = ["wall_door_centered_small_01", "wall_window_offset_small_01", "wall_window_centered_small_01"]
    for c in range(3):
        for f in range(2):
            n = names[0] if f == 0 and c == 1 else (names[1] if (c + f) % 2 else names[2])
            if f == 0 and c != 1:
                n = "wall_standard_standard_01"
            _copy(kit[n], (c * 3.0, 0, f * 3.0), coll)


def chk_openings(s):
    walls = {(round(o.location.x, 2), round(o.location.z, 2)) for o in _placed(s, "wall_")}
    fills = [o for o in _placed(s, "window_") + _placed(s, "door_")
             if (round(o.location.x, 2), round(o.location.z, 2)) in walls]
    return len(fills) >= 3


def solve_openings(s):
    kit = _kit(s)
    for o in _placed(s, "wall_"):
        base = None
        for k, v in kit.items():
            if v.data == o.data:
                base = k
        if base and base != "wall_standard_standard_01":
            fill = base[len("wall_"):]
            if fill in kit:
                _copy(kit[fill], o.location.copy(), s.scene.collection)


def chk_trim(s):
    return len(_placed(s, "cornice_") + _placed(s, "crown_")) >= 2


def solve_trim(s):
    kit = _kit(s)
    for c in range(3):
        _copy(kit["cornice_standard_standard_01"], (c * 3.0, 0, 2.9), s.scene.collection)
        _copy(kit["crown_standard_standard_01"], (c * 3.0, 0, 6.0), s.scene.collection)


def chk_instance(s):
    for o in H.user_objects(s, 'EMPTY'):
        c = o.instance_collection
        if o.instance_type == 'COLLECTION' and c and any(ob.type == 'MESH' for ob in c.all_objects):
            return True
    return False


def solve_instance(s):
    pieces = _placed(s, "")
    coll = bpy.data.collections.new("Building A")
    s.scene.collection.children.link(coll)
    for o in pieces:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    e = bpy.data.objects.new("Building A copy", None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = coll
    e.location = (9.0, 0, 0)
    s.scene.collection.objects.link(e)


L_KITBASH = Lesson(
    "realism_kitbash", "Kitbashing with a Modular Kit", 4,
    """Professional environments are rarely modelled from scratch. They are assembled from kits of
interchangeable parts that snap together on a grid, which is kitbashing. You'll download Poly Haven's free
modular apartment facade kit (CC0), snap 3 x 3 m wall modules into a building front, fill the openings with
windows and doors, add trim, and turn the result into a reusable building.""",
    online=True, track=TRACK, minutes=25, setup=lambda s: _stage(s, cam=(4.5, -11, 3.0), target=(4.5, 0, 3.0)),
    goals=["Modular kits and their grid", "Absolute grid snapping", "Linked duplicates (Alt D)",
           "Pieces that share an origin", "Collection instances for whole buildings"],
    steps=[
        Step("Get the kit", """Click below to download Poly Haven's "Modular Urban Apartments Facade" kit. Its 147
pieces arrive in a "Kit Library" collection: walls with openings, windows and doors that fit them, and trim
(bases, cornices, crowns). Look through them in the Outliner.""",
             chk_kit, actions=[("Download the facade kit", get_kit)], solve=get_kit, mode='OBJECT'),
        Step("Snap to the grid", """The kit is designed on a 3 m grid. Turn on snapping (magnet icon), set Snap To:
Increment and tick Absolute Grid Snap. Now moved pieces land exactly on whole metres.""",
             chk_snap, menu="Header: Snapping · Increment · Absolute Grid Snap", solve=solve_snap),
        Step("Build a wall", """Pick wall modules in the Outliner and Alt+D (a linked duplicate: shares the mesh, so a
hundred copies cost nothing) to place them side by side every 3 m (X 0, 3, 6) and stacked every 3 m (Z 0,
3): two floors, three bays. Use a door wall on the ground floor and window walls above.""",
             chk_wall, keys="Select piece · Alt D · X 3 · Z 3", solve=solve_wall, mode='OBJECT',
             hint="Each wall piece's origin is at its right-hand end, at floor level."),
        Step("Fill the openings", """Each opening has a matching window or door piece with the same name (without
"wall_") and the same origin. Alt+D it and snap it to exactly the same location as its wall: it fits the
hole. Windows bring frames, sills and glass.""",
             chk_openings, keys="Alt D the matching window · snap to the wall's origin", solve=solve_openings,
             mode='OBJECT'),
        Step("Trim", """Add a cornice between the floors and a crown along the top: horizontal lines are what make
a facade read as a real building.""",
             chk_trim, keys="Alt D cornice / crown · snap", solve=solve_trim, mode='OBJECT'),
        Step("A reusable building", """Select all the pieces, M > New Collection "Building A". Then Add > Collection
Instance > Building A to place another copy of the whole building elsewhere. Edit the collection and
every copy updates.""",
             chk_instance, menu="M > New Collection · Add > Collection Instance", solve=solve_instance,
             mode='OBJECT'),
        Step("Kitbashing well", """• Vary: never repeat the same three modules in a row; mix window types
• Mix kits: add fire escapes, ducts, AC units and pipes (Poly Haven has free ones) on top of facades
• Break the grid a little: step some buildings forward or back
• Detail where the camera looks: the ground floor and anything near the lens"""),
    ],
    outro="A building assembled from a kit in minutes. Whole cities in games and films are made this way.",
)


# ===========================================================================
# R4 People with MPFB
# ===========================================================================

def mpfb_installed():
    import importlib.util
    return importlib.util.find_spec(MPFB) is not None


def chk_mpfb(s):
    import addon_utils
    return mpfb_installed() and bool(addon_utils.check(MPFB)[1])


def solve_mpfb(s):
    import addon_utils
    if mpfb_installed():
        addon_utils.enable(MPFB, default_set=True)
    else:
        raise RuntimeError("Install MPFB from Edit > Preferences > Get Extensions first.")


def chk_packs(s):
    d = A.mpfb_data_dir()
    clothes = os.path.join(d, "clothes")
    return os.path.isdir(clothes) and len(os.listdir(clothes)) >= 10


def solve_packs(s):
    A.install_makehuman_packs()


def _humans(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if o.get("MPFB_HUM_is_human_project") or getattr(o, "MPFB_HUM_is_human_project", False):
            out.append(o)
    return out


def chk_human(s):
    hs = _humans(s)
    if hs:
        s.bind("human", hs[0])
    return bool(hs)


def solve_human(s):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    H.set_mode(s, H.active(s), 'OBJECT')
    h = HumanService.create_human()
    s.bind("human", h)


def _clothes(h):
    out = []
    for o in bpy.data.objects:
        if o.parent in (h, h.parent) and o != h and o.type == 'MESH':
            t = o.get("MPFB_GEN_object_type") or getattr(o, "MPFB_GEN_object_type", "")
            if str(t).lower() == "clothes" or o.name.startswith(h.name + "."):
                out.append(o)
    return out


def chk_dressed(s):
    h = s.obj("human", 'MESH')
    return bool(h and len(_clothes(h)) >= 2)


def solve_dressed(s):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    import glob
    h = s.obj("human", 'MESH')
    data = A.mpfb_data_dir()
    for name in ("male_casualsuit03", "shoes02"):
        f = glob.glob(f"{data}/clothes/{name}/*.mhclo")
        if f:
            HumanService.add_mhclo_asset(f[0], h, asset_type="Clothes", subdiv_levels=0, material_type="MAKESKIN")


def _rig(s):
    h = s.obj("human", 'MESH')
    return h.parent if h and h.parent and h.parent.type == 'ARMATURE' else None


def chk_rig(s):
    return _rig(s) is not None


def solve_rig(s):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    HumanService.add_builtin_rig(s.obj("human", 'MESH'), "default")


def chk_posed(s):
    r = _rig(s)
    if not r:
        return False
    for n in ("upperarm01.L", "upperarm01.R", "upperleg01.L"):
        pb = r.pose.bones.get(n)
        if pb and pb.matrix_basis.to_quaternion().angle > math.radians(15):
            return True
    return False


def solve_posed(s):
    from .p06_workshop import pose_walker
    r = _rig(s)
    s.view_layer.objects.active = r
    pose_walker(r, False, 0.3)


L_PEOPLE = Lesson(
    "realism_people", "People with MPFB", 4,
    """People make a scene feel alive and tell the viewer how big everything is. MPFB (MakeHuman for Blender) is a
free extension that builds realistic, rigged human bodies, and MakeHuman's CC0 asset packs dress them. You'll
install both, create a person, dress them, add a rig and pose them walking.""",
    online=True, track=TRACK, minutes=25, setup=lambda s: _stage(s, cam=(2.2, -3.6, 1.4), target=(0, 0, 0.95)),
    goals=["Installing extensions", "MakeHuman asset packs", "Creating a human with MPFB",
           "Clothes as fitted assets", "Adding a rig", "Posing for silhouettes"],
    steps=[
        Step("Install MPFB", """Edit > Preferences > Get Extensions, search "MPFB" and click Install. It adds an
MPFB tab to the 3D viewport's sidebar (N). It's free and open source.""",
             chk_mpfb, menu="Edit > Preferences > Get Extensions > MPFB > Install", solve=solve_mpfb,
             interactive=True, hint=_online_note()),
        Step("Clothes and hair", """MPFB needs asset packs for skins, hair and clothes. Click below to download the
free CC0 packs (system assets, shirts, pants, suits, hair: about 400 MB). Then in the MPFB tab > Apply assets
> Library Settings > Load pack from zip file, load each zip from the copied folder. (The Download button
installs them for you too.)""",
             chk_packs, actions=[("Download and install the CC0 packs", solve_packs)],
             copy=("Copy packs folder", lambda s: A.cache_dir("makehuman")), solve=solve_packs,
             hint=_online_note()),
        Step("Create a person", """MPFB tab > New human: set Gender, Age, Muscle, Weight, Height and Proportions with
the sliders, then click Create human. A realistic base body appears at the 3D cursor.""",
             chk_human, menu="MPFB > New human > Create human", solve=solve_human, mode='OBJECT'),
        Step("Dress them", """With the body selected: MPFB > Apply assets > Clothes library. Click a top or suit,
trousers and shoes. Clothes are fitted to the body automatically and follow it when it moves.""",
             chk_dressed, menu="MPFB > Apply assets > Clothes library", solve=solve_dressed),
        Step("Add a rig", """MPFB > Rigging > Add standard rig. The body and its clothes are now bound to a skeleton.""",
             chk_rig, menu="MPFB > Rigging > Add standard rig", solve=solve_rig),
        Step("A walking pose", """Select the rig, Ctrl+Tab for Pose Mode. Rotate the upper arms down beside the body
and swing one leg forward, the other back: a mid-stride walk. Silhouettes in fog are read from the pose
alone, so make it clear.""",
             chk_posed, keys="Click rig · Ctrl Tab · R on upperarm bones · R on upperleg bones", solve=solve_posed),
        Step("Crowds", """• Vary everyone: body sliders, clothes, colours, height, pose
• Duplicate finished people with Shift+D and re-pose them
• Far away, people are silhouettes: pose and outline matter more than faces
• Accessories tell stories: umbrellas in rain, bags, phones"""),
    ],
    outro="A dressed, rigged, posed human from free tools. Next: put everything together in the Workshop.",
)


LESSONS = [L_REFERENCE, L_PBR, L_KITBASH, L_PEOPLE]
