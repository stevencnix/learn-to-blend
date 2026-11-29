"""More depth for the thinner tracks (added at the end so lesson codes never change).

Each lesson sets its own track, so in the Learn panel and in course order it appears inside that track:
Lighting (an HDRI world, light types and soft shadows), Rigging (a mechanical desk-lamp rig), Sculpting
(forms and detail on a creature head) and Year 4: Realism (lighting an interior).
"""

import os

from mathutils import Matrix

from ._common import *
from .. import assets as A

TRACK = "Lighting, Camera & Rendering"
HDRI = "kloofendal_48d_partly_cloudy_puresky"


def _clear_world(s, color=(0.05, 0.05, 0.05), strength=1.0):
    """A plain background: any texture left plugged into it by another lesson is unplugged."""
    w = ensure_world(s, color, strength)
    if w.node_tree:
        for bg in H.nodes_of(w.node_tree, 'ShaderNodeBackground'):
            for link in list(bg.inputs["Color"].links):
                w.node_tree.links.remove(link)
            bg.inputs["Strength"].default_value = strength
    return w


def _bg(s):
    w = s.scene.world
    return H.first(H.nodes_of(w.node_tree, 'ShaderNodeBackground')) if w and w.node_tree else None


def _stage(s, cam=(6, -6, 3.2), target=(0, 0, 0.8)):
    """A floor, a glossy monkey and a matte sphere to show off the light."""
    floor = add_mesh(s, "Floor", lambda bm: H.bm_plane(bm, size=12.0))
    H.assign_material(floor, H.new_material("Floor Grey", (0.5, 0.5, 0.5), 0.6))
    op(s, bpy.ops.mesh.primitive_monkey_add, location=(-0.9, 0, 1.0))
    m = H.active(s)
    m.name = "Monkey"
    H.add_mod(m, 'SUBSURF', levels=2)
    H.shade_smooth(m)
    H.assign_material(m, H.new_material("Glossy Red", (0.6, 0.05, 0.04), 0.15))
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, radius=0.7, location=(1.2, 0.3, 0.7))
    sp = H.active(s)
    sp.name = "Ball"
    H.shade_smooth(sp)
    H.assign_material(sp, H.new_material("Matte White", (0.8, 0.8, 0.8), 0.8))
    add_camera(s, loc=cam, rot=H.look_at(cam, target))


# ===========================================================================
# Lighting with an HDRI
# ===========================================================================

def _setup_hdri(s):
    _clear_world(s, (0.05, 0.05, 0.05), 1.0)
    s.scene.render.film_transparent = False
    set_engine(s, 'CYCLES')
    _stage(s)


def _hdri_path():
    d = os.path.join(A.cache_dir(), HDRI)
    if os.path.isdir(d):
        for r, _, fs in os.walk(d):
            for f in fs:
                if f.endswith(".hdr"):
                    return os.path.join(r, f)
    return None


def chk_hdri_file(s):
    return _hdri_path() is not None


def get_hdri(s):
    A.hdri_file(HDRI, "1k")


def _env(s):
    bg = _bg(s)
    if not bg or not bg.inputs["Color"].is_linked:
        return None
    n = bg.inputs["Color"].links[0].from_node
    return n if n.bl_idname == 'ShaderNodeTexEnvironment' and n.image else None


def chk_env(s):
    return _env(s) is not None


def solve_env(s):
    w = s.scene.world
    t = w.node_tree
    env = H.node(t, 'ShaderNodeTexEnvironment', (-300, 300))
    env.image = bpy.data.images.load(A.hdri_file(HDRI, "1k"), check_existing=True)
    t.links.new(env.outputs["Color"], _bg(s).inputs["Color"])


def chk_rotate(s):
    env = _env(s)
    if not env or not env.inputs["Vector"].is_linked:
        return False
    for n in H.upstream_nodes(env.inputs["Vector"]):
        if n.bl_idname == 'ShaderNodeMapping' and abs(n.inputs["Rotation"].default_value[2]) > 0.05:
            return True
    return False


def solve_rotate(s):
    t = s.scene.world.node_tree
    env = _env(s)
    tc = H.node(t, 'ShaderNodeTexCoord', (-800, 300))
    mp = H.node(t, 'ShaderNodeMapping', (-600, 300))
    mp.inputs["Rotation"].default_value[2] = math.radians(120)
    t.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    t.links.new(mp.outputs["Vector"], env.inputs["Vector"])


def chk_strength(s):
    bg = _bg(s)
    return bool(bg and 0.2 <= bg.inputs["Strength"].default_value <= 3.0
                and abs(bg.inputs["Strength"].default_value - 1.0) > 0.05)


def chk_transparent(s):
    return s.scene.render.film_transparent


L_HDRI = Lesson(
    "light_hdri", "Lighting with an HDRI", 2,
    """An HDRI is a 360° photograph that stores real light levels, from the darkest shadow to the sun itself. Used
as the World, it lights your scene with real-world light and gives shiny things something to reflect. You'll
download a free one from Poly Haven, light a scene with it, turn the sun to where you want it, and hide the
background while keeping its light.""",
    online=True, track=TRACK, minutes=15, setup=_setup_hdri, workspace="Shading",
    goals=["What an HDRI is", "Environment Texture in the World", "Rotating an HDRI with Mapping",
           "World strength", "Transparent film"],
    steps=[
        Step("Download an HDRI", """Click below to download "Kloofendal 48d Partly Cloudy (Pure Sky)" from Poly Haven (CC0,
1K is plenty for lighting). On polyhaven.com you'll find hundreds more: studios, forests, cities, interiors.
This needs Edit > Preferences > System > Network > Allow Online Access.""",
             chk_hdri_file, actions=[("Download the HDRI", get_hdri)],
             copy=("Copy HDRI folder", lambda s: A.cache_dir(HDRI, "1k")), solve=get_hdri),
        Step("Light the world with it", """In the Shader Editor switch the type from Object to World. Add an Environment Texture
(Shift+A > Texture), click Open and pick the .hdr file, then plug its Color into the Background's Color. Look in
Rendered view (Z > Rendered): soft daylight from every direction, and real reflections on the monkey.""",
             chk_env, keys="Shader Editor: World · Shift A > Texture > Environment Texture · Open",
             solve=solve_env, hint="Node Wrangler users: select the Background and press Ctrl+T, then open the file."),
        Step("Turn the sun", """The sun is wherever it was in the photo. To move it, rotate the whole HDRI: add a Texture
Coordinate (Generated) → Mapping → the Environment Texture's Vector, then change the Mapping's Rotation Z until
the shadows fall the way you want.""",
             chk_rotate, keys="Texture Coordinate · Mapping · Rotation Z", solve=solve_rotate),
        Step("Set the brightness", """Change the Background's Strength to balance the HDRI against the rest of your lights:
around 0.5 for a moody scene, 1.5-2 for a bright one.""",
             chk_strength, menu="World > Background > Strength", solve=lambda s: setattr(
                 _bg(s).inputs["Strength"], "default_value", 1.5)),
        Step("Keep the light, hide the sky", """For product shots you often want the HDRI's light but not its picture behind the
object. Render Properties > Film > Transparent: the background renders transparent while the lighting stays.""",
             chk_transparent, menu="Render Properties > Film > Transparent",
             solve=lambda s: setattr(s.scene.render, "film_transparent", True)),
        Step("HDRI tips", """• An HDRI is the fastest way to realistic lighting; add a key light on top for drama
• Match the HDRI to the story: a forest HDRI for a forest scene, a studio HDRI for products
• Small, bright suns give hard shadows; overcast HDRIs give soft ones
• 1K-2K is enough for lighting; use 4K-8K only when the background is seen"""),
    ],
    outro="Real-world light in a few clicks. Combine it with the three-point lighting from L15 for full control.",
)


# ===========================================================================
# Light types and soft shadows
# ===========================================================================

def _setup_types(s):
    _clear_world(s, (0.01, 0.01, 0.012), 1.0)
    set_engine(s, 'CYCLES')
    _stage(s)


def _lights(s, kind):
    return [o for o in H.user_objects(s, 'LIGHT') if o.data.type == kind]


def chk_point(s):
    return bool(_lights(s, 'POINT'))


def solve_point(s):
    add_light(s, "Point", 'POINT', 400, loc=(2.5, -2.0, 2.5))


def chk_soft(s):
    return any(o.data.shadow_soft_size >= 0.5 for o in _lights(s, 'POINT'))


def chk_spot(s):
    return any(o.data.spot_size <= math.radians(50) and o.data.spot_blend >= 0.2 for o in _lights(s, 'SPOT'))


def solve_spot(s):
    L = add_light(s, "Spot", 'SPOT', 800, loc=(-3, -1.5, 4), rot=H.look_at((-3, -1.5, 4), (-0.9, 0, 0.8)))
    L.data.spot_size, L.data.spot_blend = math.radians(35), 0.4


def chk_sun(s):
    return any(1.0 <= o.data.energy <= 10 and o.data.angle >= math.radians(2) for o in _lights(s, 'SUN'))


def solve_sun(s):
    L = add_light(s, "Sun", 'SUN', 3.0, rot=(math.radians(50), 0, math.radians(30)))
    L.data.angle = math.radians(5)


def chk_colours(s):
    cols = [o.data.color for o in H.user_objects(s, 'LIGHT')]
    warm = any(c[0] - c[2] > 0.2 for c in cols)
    cool = any(c[2] - c[0] > 0.1 for c in cols)
    return warm and cool


def solve_colours(s):
    for o in H.user_objects(s, 'LIGHT'):
        if o.data.type == 'SUN':
            o.data.color = (1.0, 0.8, 0.6)
        elif o.data.type == 'SPOT':
            o.data.color = (0.7, 0.82, 1.0)


L_TYPES = Lesson(
    "light_types", "Light Types & Soft Shadows", 2,
    """Every light type has a job, and every light has a size. You'll add a point, a spot and a sun light, learn why
bigger lights give softer shadows, and use colour temperature: warm and cool light together, like the real
world.""",
    track=TRACK, minutes=15, setup=_setup_types,
    goals=["Point, Spot and Sun lights", "Light size and shadow softness", "Spot cone and blend",
           "Sun strength and angle", "Warm vs cool colour temperature"],
    steps=[
        Step("A point light", """Switch to Rendered view (Z > Rendered). Add a Point light (Shift+A > Light > Point) up and to
the right of the objects, Power about 400 W. It shines in every direction, like a bare bulb.""",
             chk_point, keys="Shift A > Light > Point · G", solve=solve_point, mode='OBJECT'),
        Step("Bigger light, softer shadow", """With the point light selected, raise its Radius (Light Properties) from 0.1 to
about 1 m. The shadows go soft at the edges. That's the most important rule of lighting: shadow softness depends
on the light's size as seen from the object, not on its power.""",
             chk_soft, menu="Light Properties > Radius 1", solve=lambda s: setattr(
                 _lights(s, 'POINT')[0].data, "shadow_soft_size", 1.0)),
        Step("A spot light", """Add a Spot light to the left, aimed at the monkey (rotate it, or add a Damped Track constraint
to the monkey). Spot Size about 35° and Blend 0.4 make a cone of light with a soft edge, like a stage light.""",
             chk_spot, menu="Light Properties > Spot Shape > Size 35° · Blend 0.4", solve=solve_spot, mode='OBJECT'),
        Step("The sun", """Add a Sun light. Its position doesn't matter, only its rotation: all its rays are parallel, like
the real sun. Strength is in W/m², so 3 is already bright. Set Angle to about 5° for slightly soft shadows (the
real sun is 0.5°).""",
             chk_sun, menu="Shift A > Light > Sun · Strength 3 · Angle 5°", solve=solve_sun, mode='OBJECT'),
        Step("Warm and cool", """Real light has a colour temperature: candles and sunsets are warm (about 2000-3000 K), daylight
neutral (5500 K), shade and sky cool (7000 K+). Make the sun warm (1.0, 0.8, 0.6) and the spot cool (0.7, 0.82,
1.0). The contrast between warm and cool light is what makes an image feel lit.""",
             chk_colours, menu="Light Properties > Color", solve=solve_colours,
             tip="In Cycles you can plug a Blackbody node into a light's Emission colour and type the temperature in Kelvin."),
        Step("Light types recap", """• Point: a bulb, light in all directions
• Spot: a cone, for lamps and stage lights
• Area: a soft panel, for windows and studio softboxes (L15)
• Sun: parallel rays from far away; strength in W/m²
• Size controls softness, power controls brightness, colour sets the mood"""),
    ],
    outro="You know every light type and the two settings that matter most: size and colour.",
)


# ===========================================================================
# Rigging: a mechanical desk lamp
# ===========================================================================

LAMP = {"Lamp Base": ((0, 0, 0.0), None), "Lower Arm": ((0, 0, 0.05), "Lower"), "Upper Arm": ((0, 0, 0.5), "Upper"),
        "Lamp Head": ((0, 0.35, 0.8), "Head")}


def _lamp_part_bm(name):
    def fn(bm):
        if name == "Lamp Base":
            H.bm_cylinder(bm, radius=0.15, depth=0.05, segments=24)
            bmesh.ops.translate(bm, vec=(0, 0, 0.025), verts=bm.verts)
        elif name == "Lower Arm":
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.03, 0.03, 0.45), verts=r["verts"])
            bmesh.ops.translate(bm, vec=(0, 0, 0.225), verts=r["verts"])
        elif name == "Upper Arm":
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.03, 0.03, 0.46), verts=r["verts"])
            bmesh.ops.translate(bm, vec=(0, 0, 0.23), verts=r["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.atan2(-0.35, 0.3), 3, 'X'),
                             verts=r["verts"])
        else:
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.12, radius2=0.04, depth=0.2)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(60), 3, 'X'), verts=r["verts"])
            bmesh.ops.translate(bm, vec=(0, 0.06, -0.05), verts=r["verts"])
    return fn


def _setup_lamp(s):
    default_scene(s, cube=False)
    mat = H.new_material("Lamp Enamel", (0.1, 0.35, 0.5), 0.35)
    for name, (loc, _bone) in LAMP.items():
        o = add_mesh(s, name, _lamp_part_bm(name), loc=loc)
        H.assign_material(o, mat)
        s.bind(name, o)
    s.scene.cursor.location = (0, 0, 0)
    c = s.scene.camera
    if c:
        c.location = (2.0, -1.7, 1.0)
        c.rotation_euler = H.look_at(c.location, (0, 0.15, 0.4))


def _rig(s):
    return s.obj("rig", 'ARMATURE')


def chk_rig(s):
    a = new_in_step(s, 'ARMATURE')
    return bool(s.bind("rig", a))


def solve_rig(s):
    op(s, bpy.ops.object.armature_add, location=(0, 0, 0))
    s.bind("rig", H.active(s))


BONES = [("Lower", (0, 0, 0.05), (0, 0, 0.5), None), ("Upper", (0, 0, 0.5), (0, 0.35, 0.8), "Lower"),
         ("Head", (0, 0.35, 0.8), (0, 0.45, 0.7), "Upper")]


def chk_bones(s):
    a = _rig(s)
    if not a:
        return False
    bs = a.data.edit_bones if a.mode == 'EDIT' else a.data.bones
    return len(bs) >= 3 and max((b.tail if a.mode == 'EDIT' else b.tail_local).z for b in bs) > 0.6


def solve_bones(s):
    a = _rig(s)
    H.set_mode(s, a, 'EDIT')
    eb = a.data.edit_bones
    for b in list(eb):
        eb.remove(b)
    made = {}
    for name, head, tail, parent in BONES:
        b = eb.new(name)
        b.head, b.tail = head, tail
        if parent:
            b.parent = made[parent]
            b.use_connect = True
        made[name] = b
    H.set_mode(s, a, 'OBJECT')


def _parts(s):
    return [s.obj(n, 'MESH') for n in ("Lower Arm", "Upper Arm", "Lamp Head")]


def chk_bone_parents(s):
    a = _rig(s)
    parts = [p for p in _parts(s) if p]
    ok = [p for p in parts if p.parent == a and p.parent_type == 'BONE' and p.parent_bone]
    return a is not None and len(ok) >= 3 and len({p.parent_bone for p in ok}) >= 3


def solve_bone_parents(s):
    a = _rig(s)
    H.set_mode(s, a, 'OBJECT')
    names = [b.name for b in a.data.bones]
    for part, bone in zip(_parts(s), names[:3]):
        mw = part.matrix_world.copy()
        part.parent = a
        part.parent_type = 'BONE'
        part.parent_bone = bone
        bpy.context.view_layer.update()
        part.matrix_world = mw


def chk_posed(s):
    a = _rig(s)
    return bool(a and any(pb.matrix_basis.to_quaternion().angle > math.radians(15) for pb in a.pose.bones))


def solve_pose(s):
    a = _rig(s)
    pb = a.pose.bones[1]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler.x = math.radians(-30)


def chk_limit(s):
    a = _rig(s)
    return bool(a and any(c.type == 'LIMIT_ROTATION' and (c.use_limit_x or c.use_limit_y or c.use_limit_z)
                          for pb in a.pose.bones for c in pb.constraints))


def solve_limit(s):
    pb = _rig(s).pose.bones[0]
    c = pb.constraints.new('LIMIT_ROTATION')
    c.use_limit_x, c.min_x, c.max_x = True, math.radians(-45), math.radians(45)
    c.owner_space = 'LOCAL'


L_LAMP = Lesson(
    "rig_lamp", "Rig a Desk Lamp: Bone Parenting & Limits", 3,
    """Not everything bends like the tube in L19. Machines, robots and furniture are made of rigid parts that turn
at joints. Their rigs don't use weights at all: each part simply follows one bone. You'll rig a desk lamp this
way, pose it, and stop its joints from turning too far with a Limit Rotation constraint.""",
    track="Rigging", minutes=20, setup=_setup_lamp,
    goals=["Mechanical vs organic rigs", "Bones along the joints", "Bone parenting (Ctrl+P > Bone)",
           "Posing rigid parts", "Limit Rotation constraints"],
    steps=[
        Step("Add an armature", """Add an Armature at the lamp's base (Shift+A > Armature, with the 3D cursor at the origin).""",
             chk_rig, keys="Shift A > Armature", solve=solve_rig, mode='OBJECT'),
        Step("Bones at the joints", """Tab into Edit Mode and place the bones where the lamp turns: the first from the base up the
lower arm to the elbow (Z 0.5), then extrude (E) along the upper arm to where the head hangs (0, 0.35, 0.8), then a
short bone for the head. A bone's head is the pivot: put it exactly on each joint.""",
             chk_bones, keys="Tab · move tail · E extrude", solve=solve_bones),
        Step("Parent parts to bones", """In Object Mode, click the lower arm, Shift-click the armature, Tab into Pose Mode and
click the first bone, then Ctrl+P > Bone. Do the same for the upper arm (second bone) and the head (third bone).
Each part now follows exactly one bone: no weights, no bending.""",
             chk_bone_parents, keys="Select part · Shift select rig · Pose Mode · click bone · Ctrl P > Bone",
             solve=solve_bone_parents, mode='OBJECT'),
        Step("Pose the lamp", """Select the armature, Ctrl+Tab into Pose Mode, and rotate the bones (R X): bend the elbow,
tilt the head down. The parts swing around their joints like the real thing.""",
             chk_posed, keys="Ctrl Tab · click bone · R X", solve=solve_pose),
        Step("Limit the joints", """A real lamp can't fold through itself. On the first bone add a Limit Rotation constraint
(Bone Constraint Properties): tick Limit X, Min -45°, Max 45°, Owner space Local. Now try rotating it further.""",
             chk_limit, menu="Bone Constraints > Add > Limit Rotation", solve=solve_limit),
        Step("Two kinds of rig", """• Organic (L19): one mesh, bent by weighted bones: characters, tails, cloth
• Mechanical: separate rigid parts, each parented to one bone: robots, vehicles, lamps, doors
• Many rigs mix both: a robot with a rubber cable
• Limits and IK (L19) together make rigs that are hard to break"""),
    ],
    outro="A mechanical rig with real joint limits. The same method rigs robot arms, cranes and car suspensions.",
)


# ===========================================================================
# Sculpting: forms and detail on a creature head
# ===========================================================================

def _head(s):
    return s.obj("creature", 'MESH')


def _setup_creature(s):
    default_scene(s, cube=False)
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, radius=1.0, location=(0, 0, 1.2), segments=48, ring_count=24)
    h = H.active(s)
    h.name = "Creature"
    h.data.remesh_voxel_size = 0.04
    op(s, bpy.ops.object.voxel_remesh)
    h.data.use_mirror_x = True
    H.assign_material(h, H.new_material("Clay", (0.6, 0.45, 0.35), 0.6))
    s.bind("creature", h)
    c = s.scene.camera
    if c:
        c.location = (3.4, -4.4, 2.6)
        c.rotation_euler = H.look_at(c.location, (0, 0, 1.5))
    H.set_mode(s, h, 'SCULPT')


def _snap(s):
    h = _head(s)
    if h:
        s.snap["hash"] = H.geo_hash(h)
        s.snap["maxz"] = H.bounds(h, world=False)[1].z


def _changed(s):
    h = _head(s)
    return bool(h and "hash" in s.snap and H.geo_hash(h) != s.snap["hash"])


def _displace(s, fn):
    h = _head(s)
    mode = h.mode
    H.set_mode(s, h, 'OBJECT')
    for v in h.data.vertices:
        v.co += fn(v.co)
    h.data.update()
    H.set_mode(s, h, mode if mode != 'EDIT' else 'OBJECT')


def solve_clay(s):
    def f(co):                                                    # cheekbones
        d = min((co - Vector((sx * 0.55, -0.7, -0.15))).length for sx in (-1, 1))
        return Vector((0, -0.4, 0.2)).normalized() * 0.07 * max(0, 1 - d / 0.35)
    _displace(s, f)


def solve_horns(s):
    def f(co):
        d = min((co - Vector((sx * 0.45, 0.1, 0.85))).length for sx in (-1, 1))
        k = max(0, 1 - d / 0.3) ** 2
        return Vector((0.35 * (1 if co.x > 0 else -1), 0.2, 0.55)) * k
    _displace(s, f)


def solve_crease(s):
    def f(co):                                                    # a furrow across the brow
        if abs(co.z - 0.45) < 0.04 and co.y < -0.5:
            return Vector((0, 0.03, 0))
        return Vector()
    _displace(s, f)


def chk_horns(s):
    h = _head(s)
    return bool(h and H.bounds(h, world=False)[1].z > s.snap.get("maxz", 99) + 0.25)


def chk_face_sets(s):
    h = _head(s)
    a = h.data.attributes.get(".sculpt_face_set") if h else None
    if a is None:
        return False
    vals = [0] * len(a.data)
    a.data.foreach_get("value", vals)
    return len(set(vals)) >= 2


def solve_face_sets(s):
    h = _head(s)
    H.set_mode(s, h, 'OBJECT')
    me = h.data
    a = me.attributes.get(".sculpt_face_set") or me.attributes.new(".sculpt_face_set", 'INT', 'FACE')
    vals = [2 if p.center.z > 0.6 else (3 if p.center.y < -0.5 else 1) for p in me.polygons]
    a.data.foreach_set("value", vals)
    me.update()
    H.set_mode(s, h, 'SCULPT')


def chk_dyntopo(s):
    h = _head(s)
    return bool(h and h.use_dynamic_topology_sculpting)


def solve_dyntopo(s):
    h = _head(s)
    H.set_mode(s, h, 'SCULPT')
    with s.override():
        with bpy.context.temp_override(object=h, active_object=h):
            bpy.ops.sculpt.dynamic_topology_toggle()


L_FORMS = Lesson(
    "sculpt_forms", "Sculpting Forms: A Horned Creature", 3,
    """L20 introduced the main brushes. This lesson is about how sculptors actually work: build big forms with Clay
Strips, pull out shapes with Snake Hook, cut sharp lines with Crease, organise the model with Face Sets, and let
Dynamic Topology add detail only where you need it.""",
    track="Sculpting", minutes=25, setup=_setup_creature, workspace="Sculpting",
    goals=["Big forms first", "Clay Strips", "Snake Hook", "Crease", "Face Sets", "Dynamic Topology"],
    steps=[
        Step("Block in with Clay Strips", """Pick Clay Strips (it builds up flat layers of clay, like adding strips by hand).
With X symmetry already on, build cheekbones and a heavy brow in a few broad strokes. Stay big: no detail yet.""",
             _changed, keys="Clay Strips · F radius · Shift F strength", enter=_snap, solve=solve_clay),
        Step("Pull out horns with Snake Hook", """Snake Hook drags the surface out like taffy. With a medium radius, start on top of
the head and pull up and back in two or three strokes: horns. Pull at least a quarter of a metre higher than the
head.""", chk_horns, keys="Snake Hook · drag from the surface", enter=_snap, solve=solve_horns),
        Step("Cut lines with Crease", """Crease pinches the surface into a sharp line. Draw a furrow across the brow and lines around
where the eyes will go. Hold Ctrl for a ridge instead of a groove.""",
             _changed, keys="Crease · Ctrl inverts", enter=_snap, solve=solve_crease),
        Step("Organise with Face Sets", """Face Sets split the model into coloured regions you can hide, mask or isolate. Use the
Face Set brush (or Face Sets menu > Initialize by Loose Parts / Draw) to paint the horns as one set and the face as
another. Then Shift+H isolates the set under the mouse, and H hides it: sculpt between the horns without hitting
them.""",
             chk_face_sets, keys="Draw Face Sets brush · Shift H isolate · Alt W show all", solve=solve_face_sets),
        Step("Detail where you need it: Dynamic Topology", """Voxel remesh gives the same detail everywhere. Dynamic Topology
(Ctrl+D, or the Dyntopo panel in the header) adds triangles only where you stroke, so the tips of the horns can be
sharp while the rest stays light.""",
             chk_dyntopo, keys="Ctrl D", menu="Header > Dyntopo", solve=solve_dyntopo,
             tip="Dyntopo replaces the topology as you sculpt; it's for concept sculpting, not for meshes you'll animate."),
        Step("The sculptor's order", """• Silhouette first: check the model as a black shape (Matcap or Flat lighting)
• Primary forms (skull, horns) → secondary (cheeks, brow, muscles) → tertiary (wrinkles, pores)
• Turn the model constantly; look from the side and from below
• Use Face Sets and masks so one region at a time gets your attention"""),
    ],
    outro="Big forms, then shapes, then lines: the order every sculptor works in.",
)


# ===========================================================================
# Year 4: Realism - lighting an interior
# ===========================================================================

ROOM = (5.0, 6.0, 3.0)        # x, y, z (inside); the window is in the wall at x = -2.5


def _room_bm(bm):
    hx, hy, hz = ROOM[0] / 2, ROOM[1] / 2, ROOM[2]

    def box(c, size):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=r["verts"])
        bmesh.ops.translate(bm, vec=c, verts=r["verts"])
    box((0, 0, -0.1), (2 * hx + 0.4, 2 * hy + 0.4, 0.2))                    # floor
    box((0, 0, hz + 0.1), (2 * hx + 0.4, 2 * hy + 0.4, 0.2))                # ceiling
    box((hx + 0.1, 0, hz / 2), (0.2, 2 * hy + 0.4, hz))                     # right wall
    box((0, hy + 0.1, hz / 2), (2 * hx + 0.4, 0.2, hz))                     # back wall
    box((0, -hy - 0.1, hz / 2), (2 * hx + 0.4, 0.2, hz))                    # front wall
    # left wall around a window opening (y -1..1, z 0.9..2.3)
    x = -hx - 0.1
    box((x, (-hy - 1) / 2, hz / 2), (0.2, hy - 1, hz))
    box((x, (hy + 1) / 2, hz / 2), (0.2, hy - 1, hz))
    box((x, 0, 0.45), (0.2, 2, 0.9))
    box((x, 0, (hz + 2.3) / 2), (0.2, 2, hz - 2.3))


def _setup_interior(s):
    _clear_world(s, (0.0, 0.0, 0.0), 1.0)
    set_engine(s, 'CYCLES')
    s.scene.view_settings.exposure = 0.0
    try:
        s.scene.view_settings.use_white_balance = False
    except AttributeError:
        pass
    room = add_mesh(s, "Room", _room_bm)
    H.assign_material(room, H.new_material("Plaster", (0.75, 0.73, 0.7), 0.85))
    table = add_mesh(s, "Table", lambda bm: H.bm_cube(bm), loc=(-0.8, 0.4, 0.38), scale=(0.8, 0.5, 0.38))
    H.assign_material(table, H.new_material("Oak", (0.35, 0.22, 0.12), 0.5))
    op(s, bpy.ops.mesh.primitive_monkey_add, size=0.5, location=(-0.8, 0.4, 1.0), rotation=(0, 0, math.radians(-120)))
    H.shade_smooth(H.active(s))
    cam = (2.0, -2.6, 1.5)
    add_camera(s, loc=cam, rot=H.look_at(cam, (-1.5, 0.6, 1.0)))
    s.scene.cycles.samples = 128


def chk_sun_in(s):
    for o in _lights(s, 'SUN'):
        d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        if d.x > 0.4 and -0.8 < d.z < -0.15:
            return True
    return False


def solve_sun_in(s):
    d = Vector((0.8, 0.25, -0.55)).normalized()
    L = add_light(s, "Sun", 'SUN', 4.0, rot=H.look_at((0, 0, 0), d))
    L.data.color, L.data.angle = (1.0, 0.85, 0.7), math.radians(1)


def chk_sky(s):
    bg = _bg(s)
    return bool(bg and 'ShaderNodeTexSky' in H.upstream_ids(bg.inputs["Color"]))


def solve_sky(s):
    t = s.scene.world.node_tree
    sky = H.node(t, 'ShaderNodeTexSky', (-300, 300))
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except TypeError:
        pass
    sky.sun_elevation = math.radians(33)
    sky.sun_disc = False
    t.links.new(sky.outputs["Color"], _bg(s).inputs["Color"])


def _is_portal(light):
    for owner in (light, getattr(light, "cycles", None)):
        if owner is not None and getattr(owner, "is_portal", False):
            return True
    return False


def chk_portal(s):
    return any(_is_portal(o.data) and o.location.x < -ROOM[0] / 2 + 0.6 for o in _lights(s, 'AREA'))


def solve_portal(s):
    L = add_light(s, "Window Portal", 'AREA', 1, loc=(-ROOM[0] / 2 - 0.05, 0, 1.6),
                  rot=(0, math.radians(-90), 0))
    L.data.shape, L.data.size, L.data.size_y = 'RECTANGLE', 1.4, 2.0
    for owner in (L.data, getattr(L.data, "cycles", None)):
        if owner is not None and hasattr(owner, "is_portal"):
            owner.is_portal = True


def chk_exposure(s):
    return s.scene.view_settings.exposure >= 0.5


def chk_wb(s):
    return bool(getattr(s.scene.view_settings, "use_white_balance", False))


def solve_wb(s):
    vs = s.scene.view_settings
    vs.use_white_balance = True
    vs.white_balance_temperature = 6500


def chk_practical(s):
    hx, hy = ROOM[0] / 2, ROOM[1] / 2
    return any(abs(o.location.x) < hx and abs(o.location.y) < hy and o.data.color[0] - o.data.color[2] > 0.25
               for o in _lights(s, 'POINT') + _lights(s, 'SPOT'))


def solve_practical(s):
    L = add_light(s, "Table Lamp", 'POINT', 30, loc=(1.6, 2.4, 1.2))
    L.data.color, L.data.shadow_soft_size = (1.0, 0.6, 0.3), 0.15


L_INTERIOR = Lesson(
    "realism_interior", "Lighting an Interior", 4,
    """Interiors are lit mostly by light coming in through windows and bouncing around the room, which is the hardest
thing for a renderer and the thing beginners get most wrong. You'll light a room with sun and sky through one
window, help Cycles with a light portal, expose and white-balance like a photographer, and add a warm practical
lamp. This is the lighting used in The Workshop.""",
    track="Year 4: Realism", minutes=25, setup=_setup_interior,
    goals=["Sun through a window", "Sky as fill", "Light portals", "Exposure for interiors", "White balance",
           "Practical lights"],
    steps=[
        Step("Sun through the window", """Look through the camera in Rendered view: a black room. Add a Sun light whose rays come
in through the window on the left: pointing mostly along +X and down at about 30-35°. A bright patch of sun lands on
the floor and the table.""",
             chk_sun_in, keys="Shift A > Light > Sun · R to aim", solve=solve_sun_in, mode='OBJECT'),
        Step("The sky fills the room", """Outside, the sky lights everything that's in shadow. In the World, plug a Sky Texture into
the Background's Color. The room fills with soft light through the window: the shadow side of the monkey now has
detail.""", chk_sky, menu="World > Color > Sky Texture", solve=solve_sky),
        Step("A light portal", """Sky light through a small window is noisy, because Cycles has to find the opening by chance. Add an
Area light (Rectangle) exactly covering the window opening, facing into the room, and tick Portal. It adds no
light; it tells Cycles where the light comes from, so the noise drops.""",
             chk_portal, menu="Area light · Shape Rectangle · Light Properties > Portal", solve=solve_portal,
             mode='OBJECT'),
        Step("Expose like a camera", """A room is much darker than outdoors, and a photographer opens up the exposure to match. In
Render Properties > Color Management, raise Exposure to about 1 (try 0.5-1.5). Don't brighten the lights instead:
that would blow out the sunlit patch.""",
             chk_exposure, menu="Color Management > Exposure 1", solve=lambda s: setattr(
                 s.scene.view_settings, "exposure", 1.0)),
        Step("White balance", """Sky light is blue, so a lit room looks cold. Cameras fix that with white balance: in Color
Management turn on White Balance and set the Temperature to about 6500 K. Now white walls look white again.""",
             chk_wb, menu="Color Management > White Balance", solve=solve_wb),
        Step("A practical lamp", """Practical lights are lights you can see in the scene: lamps, bulbs, screens. Add a warm point
light (about 30 W, colour 1.0, 0.6, 0.3) in the far corner where a table lamp would be. A small warm pool against the
cool daylight makes the room feel lived in.""",
             chk_practical, solve=solve_practical, mode='OBJECT'),
        Step("Interior rules", """• Light comes in through openings: the window is the key light
• Bounces matter: keep Light Paths > Diffuse at 4 or more, and light-coloured walls
• Use portals on windows, expose the camera, then white balance
• Dark corners are good; they give depth"""),
    ],
    outro="Daylight, bounce, portal, exposure, white balance: the full recipe for interiors.",
)


# ===========================================================================
# Materials: procedural wood grain
# ===========================================================================

def _setup_plank(s):
    default_scene(s, cube=False)
    p = add_mesh(s, "Plank", H.bm_cube, scale=(1.0, 0.15, 0.025), loc=(0, 0, 0.5))
    s.bind("plank", p)
    c = s.scene.camera
    if c:
        c.location = (1.2, -1.6, 1.4)
        c.rotation_euler = H.look_at(c.location, (0.1, 0, 0.5))


def _wood(s):
    p = s.obj("plank", 'MESH')
    m = H.material(p) if p else None
    return m, (H.principled(m) if m else None)


def _wave(s):
    m, p = _wood(s)
    return H.first(H.nodes_of(m.node_tree, 'ShaderNodeTexWave')) if m and m.node_tree else None


def chk_wood_mat(s):
    return _wood(s)[1] is not None


def solve_wood_mat(s):
    H.assign_material(s.obj("plank", 'MESH'), H.new_material("Wood", (0.4, 0.22, 0.1), 0.5))


def chk_wave(s):
    _, p = _wood(s)
    return bool(p and 'ShaderNodeTexWave' in H.upstream_ids(p.inputs["Base Color"]))


def solve_wave(s):
    m, p = _wood(s)
    t = m.node_tree
    w = H.node(t, 'ShaderNodeTexWave', (-500, 300), "grain")
    w.wave_type = 'RINGS'
    w.inputs["Scale"].default_value = 3.0
    t.links.new(w.outputs["Color"], p.inputs["Base Color"])


def chk_stretch(s):
    w = _wave(s)
    if not w or not w.inputs["Vector"].is_linked:
        return False
    for n in H.upstream_nodes(w.inputs["Vector"]):
        if n.bl_idname == 'ShaderNodeMapping':
            sc = n.inputs["Scale"].default_value
            if max(sc) / max(1e-4, min(sc)) >= 3:
                return True
    return False


def solve_stretch(s):
    m, _ = _wood(s)
    t = m.node_tree
    tc = H.node(t, 'ShaderNodeTexCoord', (-1100, 300))
    mp = H.node(t, 'ShaderNodeMapping', (-900, 300))
    mp.inputs["Scale"].default_value = (0.15, 1.0, 1.0)
    t.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t.links.new(mp.outputs["Vector"], _wave(s).inputs["Vector"])


def chk_distort(s):
    w = _wave(s)
    return bool(w and w.inputs["Distortion"].default_value >= 3 and w.inputs["Detail"].default_value >= 2)


def solve_distort(s):
    w = _wave(s)
    w.inputs["Distortion"].default_value = 6.0
    w.inputs["Detail"].default_value = 4.0


def chk_ramp(s):
    _, p = _wood(s)
    ids = H.upstream_ids(p.inputs["Base Color"]) if p else []
    return 'ShaderNodeValToRGB' in ids and 'ShaderNodeTexWave' in ids


def solve_ramp(s):
    m, p = _wood(s)
    t = m.node_tree
    w = _wave(s)
    r = H.node(t, 'ShaderNodeValToRGB', (-250, 300), "wood colours")
    el = r.color_ramp.elements
    el[0].color, el[-1].color = (0.12, 0.05, 0.02, 1), (0.55, 0.32, 0.15, 1)
    t.links.new(w.outputs["Fac"], r.inputs["Fac"])
    t.links.new(r.outputs["Color"], p.inputs["Base Color"])


def chk_bump(s):
    _, p = _wood(s)
    ids = H.upstream_ids(p.inputs["Normal"]) if p else []
    return 'ShaderNodeBump' in ids and 'ShaderNodeTexWave' in ids


def solve_bump(s):
    m, p = _wood(s)
    t = m.node_tree
    b = H.node(t, 'ShaderNodeBump', (-250, -100))
    b.inputs["Strength"].default_value = 0.15
    t.links.new(_wave(s).outputs["Fac"], b.inputs["Height"])
    t.links.new(b.outputs["Normal"], p.inputs["Normal"])


L_WOOD = Lesson(
    "mat_wood", "Procedural Wood Grain", 3,
    """Procedural textures are made from maths, not photos, so they never repeat and work at any size. You'll build
wood from scratch: rings from a Wave texture, stretched along the grain, wobbled by distortion, coloured with a
ramp and given a touch of bump. The same recipe makes marble, rust, fabric and more.""",
    track="Materials & Texturing", minutes=15, setup=_setup_plank, workspace="Shading",
    goals=["Wave texture rings", "Mapping to stretch a pattern", "Distortion and detail", "Color Ramp",
           "Bump from the same pattern"],
    steps=[
        Step("A material", """Select the plank and give it a New material.""", chk_wood_mat,
             menu="Material Properties > New", solve=solve_wood_mat),
        Step("Rings", """In the Shader Editor add a Wave Texture, set Wave Type to Rings, and plug its Color into Base Color.
You see bullseye rings: the growth rings of a tree, seen end-on.""",
             chk_wave, keys="Shift A > Texture > Wave Texture · Rings", solve=solve_wave),
        Step("Along the grain", """A plank is cut along the trunk, so the rings are stretched. Add a Texture Coordinate (Object) →
Mapping → the Wave's Vector, and set the Mapping's Scale X to about 0.15: the rings become long grain lines.""",
             chk_stretch, keys="Texture Coordinate · Mapping · Scale X 0.15", solve=solve_stretch),
        Step("Make it irregular", """Perfect rings look fake. Raise the Wave's Distortion to about 6 and Detail to 4: the grain
wobbles and knots, like real wood.""", chk_distort, menu="Wave Texture > Distortion 6 · Detail 4",
             solve=solve_distort),
        Step("Wood colours", """Plug the Wave's Fac into a Color Ramp, set its ends to a dark and a light brown, and plug the
ramp into Base Color. The ramp decides the colours; the texture only decides where they go.""",
             chk_ramp, keys="Color Ramp between Wave Fac and Base Color", solve=solve_ramp),
        Step("A little bump", """Plug the same Wave Fac into a Bump node (Strength about 0.15) and its Normal into the BSDF's
Normal. The grain catches the light.""", chk_bump, solve=solve_bump),
        Step("One recipe, many materials", """• Marble: Wave (Bands) + strong distortion + a white-grey ramp
• Rust: two Noise textures, one masking the other, orange-brown ramp, rough
• Fabric: a Brick or Checker texture at tiny scale, with bump
• Vary roughness with the same ramp to make dark grain duller"""),
    ],
    outro="Wood from nothing but maths. Procedural or photo textures: now you can choose.",
)


# ===========================================================================
# Animation: a pendulum in the Graph Editor
# ===========================================================================

def _setup_pendulum(s):
    default_scene(s, cube=False)

    def fn(bm):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.03, 0.03, 2.0), verts=r["verts"])
        bmesh.ops.translate(bm, vec=(0, 0, -1.0), verts=r["verts"])
        r = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.25)
        bmesh.ops.translate(bm, vec=(0, 0, -2.1), verts=r["verts"])
    p = add_mesh(s, "Pendulum", fn, loc=(0, 0, 3.0))
    H.shade_smooth(p)
    H.assign_material(p, H.new_material("Brass", (0.8, 0.6, 0.25), 0.25, 1.0))
    s.bind("pendulum", p)
    s.scene.frame_start, s.scene.frame_end, s.scene.frame_current = 1, 250, 1


def _swing(s):
    p = s.obj("pendulum", 'MESH')
    return H.fcurve(p, "rotation_euler", 1) if p else None


def chk_swing(s):
    fc = _swing(s)
    if not fc or len(fc.keyframe_points) < 2:
        return False
    vals = [k.co[1] for k in fc.keyframe_points]
    return min(vals) < -0.3 and max(vals) > 0.3


def solve_swing(s):
    p = s.obj("pendulum", 'MESH')
    for f, a in ((1, 40), (25, -40)):
        p.rotation_euler.y = math.radians(a)
        p.keyframe_insert("rotation_euler", index=1, frame=f)


def chk_back(s):
    fc = _swing(s)
    if not fc or len(fc.keyframe_points) < 3:
        return False
    k = sorted(fc.keyframe_points, key=lambda k: k.co[0])
    return abs(k[0].co[1] - k[-1].co[1]) < 0.02 and k[-1].co[0] > k[0].co[0]


def solve_back(s):
    p = s.obj("pendulum", 'MESH')
    p.rotation_euler.y = math.radians(40)
    p.keyframe_insert("rotation_euler", index=1, frame=49)


def chk_cycles(s):
    fc = _swing(s)
    return bool(fc and any(m.type == 'CYCLES' for m in fc.modifiers))


def solve_cycles(s):
    _swing(s).modifiers.new('CYCLES')


def chk_loop_range(s):
    fc = _swing(s)
    if not fc or len(fc.keyframe_points) < 2:
        return False
    k = sorted(fc.keyframe_points, key=lambda k: k.co[0])
    return s.scene.frame_end == int(round(k[-1].co[0])) - 1 and s.scene.frame_start == int(round(k[0].co[0]))


def solve_loop_range(s):
    k = sorted(_swing(s).keyframe_points, key=lambda k: k.co[0])
    s.scene.frame_start, s.scene.frame_end = int(round(k[0].co[0])), int(round(k[-1].co[0])) - 1


L_PENDULUM = Lesson(
    "anim_pendulum", "A Swinging Pendulum: Loops in the Graph Editor", 3,
    """A pendulum swings forever, slowing at each end and fastest at the bottom. You'll key one swing, make it return,
loop it endlessly with a Cycles modifier, and set the frame range so the loop is seamless. Along the way the
Graph Editor shows you why it moves so naturally.""",
    track="Animation", minutes=15, setup=_setup_pendulum,
    goals=["Rotation keyframes", "Easing in the Graph Editor", "The Cycles modifier", "Seamless loop ranges"],
    steps=[
        Step("One swing", """The pendulum's origin is at the pivot, so rotating it swings it. At frame 1 set Rotation Y to 40 and
press I over the field to key it. At frame 25 set -40 and key again.""",
             chk_swing, keys="Frame 1: Rotation Y 40 · I · Frame 25: -40 · I", solve=solve_swing, mode='OBJECT'),
        Step("And back", """At frame 49 set Rotation Y back to 40 and key it. Play (Space): one full swing there and back.""",
             chk_back, keys="Frame 49 · Rotation Y 40 · I", solve=solve_back, mode='OBJECT'),
        Step("Read the curve", """Open the Graph Editor (Shift+F6, or change an editor's type) and press Home. The curve is a smooth
wave: flat at the keys (the pendulum slows and stops), steep between them (it's fastest at the bottom). That
easing comes free with Bezier interpolation, and it's exactly how a real pendulum moves."""),
        Step("Swing forever", """In the Graph Editor's sidebar (N) > Modifiers, add Cycles to the curve. The keys now repeat
forever before and after, without copying anything.""",
             chk_cycles, menu="Graph Editor > N > Modifiers > Add Modifier > Cycles", solve=solve_cycles),
        Step("A seamless loop", """Frame 49 is the same pose as frame 1. For a loop that doesn't stutter, set the scene's End frame
to 48, one before it, so frame 1 follows straight after frame 48.""",
             chk_loop_range, menu="Timeline > Start 1 · End 48", solve=solve_loop_range),
        Step("Timing is everything", """• Fewer frames between keys = faster; more = slower and heavier
• Real pendulums: a 1 m pendulum takes about 2 s for a full swing (48 frames at 24 fps)
• Graph Editor: V changes handle types, T changes interpolation (Linear makes it robotic)
• Cycles works for anything that repeats: wheels, fans, breathing, walk cycles"""),
    ],
    outro="A natural, endless loop from three keys and one modifier.",
)


# ===========================================================================
# Physics: a flag in the wind
# ===========================================================================

def _setup_flag(s):
    default_scene(s, cube=False)
    pole = add_mesh(s, "Pole", lambda bm: (H.bm_cylinder(bm, radius=0.04, depth=4.0, segments=16),
                                           bmesh.ops.translate(bm, vec=(0, 0, 2.0), verts=bm.verts)))
    H.assign_material(pole, H.new_material("Pole Metal", (0.6, 0.6, 0.62), 0.3, 1.0))

    def flag_bm(bm):
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=16, size=0.5)
        bmesh.ops.scale(bm, vec=(1.5, 1.0, 1.0), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0.79, 0, 3.4), verts=bm.verts)
    f = add_mesh(s, "Flag", flag_bm)
    H.shade_smooth(f)
    H.assign_material(f, H.new_material("Flag Red", (0.7, 0.05, 0.05), 0.7))
    s.bind("flag", f)
    s.scene.frame_start, s.scene.frame_end, s.scene.frame_current = 1, 120, 1
    c = s.scene.camera
    if c:
        c.location = (2.5, -6.5, 3.0)
        c.rotation_euler = H.look_at(c.location, (0.8, 0, 3.0))


def _flag(s):
    return s.obj("flag", 'MESH')


def chk_cloth(s):
    return bool(H.mod(_flag(s), 'CLOTH'))


def solve_cloth(s):
    _flag(s).modifiers.new("Cloth", 'CLOTH')


def chk_pinned(s):
    f = _flag(s)
    m = H.mod(f, 'CLOTH')
    g = f.vertex_groups.get(m.settings.vertex_group_mass) if m and m.settings.vertex_group_mass else None
    if not g:
        return False
    xs = [v.co.x for v in f.data.vertices if any(e.group == g.index and e.weight > 0.5 for e in v.groups)]
    return bool(xs) and max(xs) < min(v.co.x for v in f.data.vertices) + 0.15


def solve_pin(s):
    f = _flag(s)
    g = f.vertex_groups.get("Pin") or f.vertex_groups.new(name="Pin")
    minx = min(v.co.x for v in f.data.vertices)
    g.add([v.index for v in f.data.vertices if v.co.x < minx + 0.01], 1.0, 'REPLACE')
    H.mod(f, 'CLOTH').settings.vertex_group_mass = g.name


def _winds(s):
    return [o for o in s.scene.objects if o.field and o.field.type == 'WIND']


def chk_wind(s):
    return any(o.field.strength >= 300 for o in _winds(s))


def solve_wind(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    op(s, bpy.ops.object.effector_add, type='WIND', location=(-2.0, -0.8, 3.0),
       rotation=(0, math.radians(90), math.radians(20)))
    H.active(s).field.strength = 1000.0


def chk_light(s):
    m = H.mod(_flag(s), 'CLOTH')
    return bool(m and m.settings.mass <= 0.2)


def chk_gusts(s):
    return any(o.field.noise > 0.2 for o in _winds(s))


def solve_gusts(s):
    for o in _winds(s):
        o.field.noise = 1.5


L_FLAG = Lesson(
    "phys_flag", "A Flag in the Wind", 3,
    """Cloth that hangs (L25) is only half the story; cloth that moves is the rest. You'll make a flag into cloth, pin its
edge to the pole with a vertex group, blow it with a wind force field, make the fabric lighter, and add gusts so it
never moves the same way twice.""",
    track="Physics & Simulation", minutes=15, setup=_setup_flag,
    goals=["Cloth simulation", "Pinning with a vertex group", "Force fields: Wind", "Mass and fabric",
           "Noise for natural motion"],
    steps=[
        Step("Make it cloth", """Select the flag and add Cloth in Physics Properties. Press Space to play: it falls straight
down. It needs holding on to.""", chk_cloth, menu="Physics Properties > Cloth", solve=solve_cloth,
             mode='OBJECT'),
        Step("Pin it to the pole", """Tab into Edit Mode, select the column of vertices next to the pole, and in Object Data
Properties > Vertex Groups click + and Assign (call it "Pin"). Back in Physics > Cloth > Shape, set Pin Group to Pin.
Rewind (Shift+Left) and play: the flag hangs from the pole.""",
             chk_pinned, keys="Tab · select edge column · Vertex Groups + · Assign", menu="Cloth > Shape > Pin Group",
             solve=solve_pin),
        Step("Wind", """Add a Force Field > Wind (Shift+A), put it on the other side of the pole, and rotate it so its arrow points
along the flag (+X), then turn it about 20° (R Z 20) so it hits the fabric at an angle: wind pushes on the cloth's
faces, so wind exactly edge-on barely moves it. Set Strength to about 1000: cloth needs far stronger wind than
the default (try 1 first to see). Play: the flag lifts and streams out.""",
             chk_wind, keys="Shift A > Force Field > Wind · R Y 90 · R Z 20 · Strength 1000", solve=solve_wind, mode='OBJECT'),
        Step("Lighter fabric", """Flag nylon is light. In Cloth > Physical Properties set Vertex Mass to about 0.15 kg (default
0.3): the flag responds to the wind more quickly.""", chk_light, menu="Cloth > Vertex Mass 0.15",
             solve=lambda s: setattr(H.mod(_flag(s), 'CLOTH').settings, "mass", 0.15)),
        Step("Gusts", """Real wind isn't steady. On the wind field set Noise to about 1.5: the flag snaps and ripples
irregularly.""", chk_gusts, menu="Force Field > Noise 1.5", solve=solve_gusts),
        Step("Simulation tips", """• Bake it (Cloth > Cache > Bake) before rendering, so every render matches
• More Quality Steps if fast cloth passes through itself
• Pinned groups can use partial weights for a soft edge
• The same setup makes curtains, sails, capes and washing on a line"""),
    ],
    outro="Cloth, pins, wind and noise: the toolkit for anything fabric that moves.",
)


LESSONS = [L_HDRI, L_TYPES, L_LAMP, L_FORMS, L_INTERIOR, L_WOOD, L_PENDULUM, L_FLAG]
