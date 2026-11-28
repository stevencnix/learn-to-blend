"""Project: Natural World - a mountain lake valley, built over six chapters.

Year 3 (Scenes & Worlds). Everything is procedural and original: a displaced terrain shaped with
proportional editing, slope/height-based ground materials, a lake, a Geometry Nodes forest of two
hand-made tree types, a physical sky with haze, and a landscape shot.

Layout (metres): the terrain is a 60 x 60 m grid centred on the origin. The camera looks along +Y,
across the lake (centred at 0, -6) towards mountains rising at the back (Y > 10).
"""

from ._common import *
from .p01_subway import ensure_coll, chk_coll_active, solve_coll, in_coll, _find_coll

TRACK = "Year 3: Project · Natural World"
PROJECT = "Natural World"

SIZE = 60.0
SUBDIV = 120
LAKE = Vector((0.0, -4.0))
WATER_Z = -1.2
TREE_SPOT = (40.0, 0.0, 0.0)      # where the tree models are made (off the terrain)


def _aim(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def _node(t, idname, loc, key=None):
    """Reuse the node tagged `key` (or the only one of that type), else add it."""
    for n in t.nodes:
        if n.bl_idname == idname and (key is None or n.get("ltb") == key):
            return n
    n = t.nodes.new(idname)
    n.location = loc
    if key:
        n["ltb"] = key
    return n


def _out(n, name=None):
    return next(o for o in n.outputs if o.enabled and (name is None or o.name == name))


def _in(n, name):
    return next(i for i in n.inputs if i.enabled and i.name == name)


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


# ===========================================================================
# Chapter 1 - Terrain
# ===========================================================================

def setup_nature(s):
    ensure_world(s, (0.4, 0.5, 0.65), 1.0)
    set_engine(s)
    s.scene.unit_settings.system = 'METRIC'
    s.scene.cursor.location = (0, 0, 0)
    add_light(s, "Work Light", 'SUN', 3.0, loc=(0, 0, 20), rot=(math.radians(40), 0, math.radians(30)))


def _terrain(s):
    return s.obj("terrain", 'MESH')


def chk_grid(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        d = mx - mn
        if abs(d.x - SIZE) < 3 and abs(d.y - SIZE) < 3 and H.counts(o)[0] >= 6000:
            if in_coll(o, "Landscape"):
                s.bind("terrain", o)
                return True
    return False


def solve_grid(s):
    ensure_coll(s, "Landscape")
    op(s, bpy.ops.mesh.primitive_grid_add, x_subdivisions=SUBDIV, y_subdivisions=SUBDIV, size=SIZE)
    o = H.active(s)
    o.name = "Terrain"
    s.bind("terrain", o)


def chk_displace(s):
    m = H.mod(_terrain(s), 'DISPLACE')
    return bool(m and m.texture and m.texture.type == 'CLOUDS' and m.texture.noise_scale >= 4
                and 1.0 <= m.strength <= 3.5)


def solve_displace(s):
    t = _terrain(s)
    H.set_mode(s, t, 'OBJECT')
    m = H.mod(t, 'DISPLACE') or t.modifiers.new("Displace", 'DISPLACE')
    tex = m.texture or bpy.data.textures.new("Hills", 'CLOUDS')
    if tex.type != 'CLOUDS':
        tex.type = 'CLOUDS'
        tex = bpy.data.textures[tex.name]
    tex.noise_scale = 12.0
    m.texture = tex
    m.strength = 2.0


def _base_verts(ob):
    with H.read_bm(ob) as bm:
        mw = ob.matrix_world
        return [mw @ v.co for v in bm.verts]


def chk_mountains(s):
    t = _terrain(s)
    if not t:
        return False
    pts = _base_verts(t)
    back = [p.z for p in pts if p.y > 22]
    mid = [p.z for p in pts if abs(p.y) < 6 and abs(p.x) < 20]
    if not back or not mid:
        return False
    return sum(back) / len(back) > 5 and sum(mid) / len(mid) < 2


def _raise_back(bm, mw=None):
    for v in bm.verts:
        u = min(1.0, max(0.0, (v.co.y - 14.0) / 16.0))
        v.co.z += 14.0 * u * u * (3 - 2 * u)


PEAKS = [(-16.0, 7.0, 9.0), (6.0, 5.0, 8.0), (21.0, 4.0, 7.0)]   # (x, extra height, radius) on the ridge


def _add_peaks(bm):
    for x, h, r in PEAKS:
        for v in bm.verts:
            d = (Vector((v.co.x, v.co.y)) - Vector((x, SIZE / 2))).length
            u = max(0.0, 1.0 - d / r)
            v.co.z += h * u * u * (3 - 2 * u)


def chk_peaks(s):
    t = _terrain(s)
    if not t:
        return False
    ridge = [p.z for p in _base_verts(t) if p.y > SIZE / 2 - 0.5]
    if len(ridge) < 10:
        return False
    mean = sum(ridge) / len(ridge)
    var = sum((z - mean) ** 2 for z in ridge) / len(ridge)
    return max(ridge) > 17 and var ** 0.5 > 1.2


def _dig_lake(bm):
    for v in bm.verts:
        d = (Vector((v.co.x, v.co.y)) - LAKE).length
        u = max(0.0, 1.0 - d / 16.0)
        v.co.z -= 4.0 * u * u * (3 - 2 * u)


def _edit_terrain(fn):
    def solve(s):
        t = _terrain(s)
        with H.edit_bm(s, t) as bm:
            fn(bm)
        H.set_mode(s, t, 'OBJECT')
    return solve


def chk_lake(s):
    t = _terrain(s)
    if not t:
        return False
    pts = _base_verts(t)
    near = min(pts, key=lambda p: (Vector((p.x, p.y)) - LAKE).length)
    return near.z <= -2.5


def chk_smooth(s):
    t = _terrain(s)
    return bool(t and t.mode == 'OBJECT' and H.is_smooth(t))


L_TERRAIN = Lesson(
    "nature_1_terrain", "Nature 1 · Terrain", 3,
    """Welcome to Year 3: Scenes & Worlds. Over six chapters you'll build a mountain lake valley: terrain,
ground materials, water, a Geometry Nodes forest, a physical sky with haze, and a landscape render.
Natural scenes are made from big shapes first and small details last. You'll start with a 60 m grid,
add rolling hills with a Displace modifier, then shape mountains and a lake basin with proportional
editing.""",
    track=TRACK, project=PROJECT, chapter=1, minutes=20, setup=setup_nature,
    goals=["Grids with many subdivisions", "Displace modifier + Clouds texture",
           "Proportional editing (O) and its radius", "Big shapes first", "Smooth shading"],
    steps=[
        Step("The plan", """The valley is 60 x 60 m. You'll look along the Y axis (Numpad 1 is the front):

• a LAKE in the middle-front, around (0, -4)
• gentle hills around it
• steep MOUNTAINS rising to about 14 m along the back (Y > 14)

Start with the big shapes. Trees and details come later."""),
        Step("A Landscape collection", """Outliner > right-click > New Collection, rename it "Landscape"
and click it so it's active. New objects go into the active collection.""",
             chk_coll_active("Landscape"), menu="Outliner > right-click > New Collection",
             solve=solve_coll("Landscape")),
        Step("A 60 m grid", """Shift+A > Mesh > Grid. In Adjust Last Operation set X Subdivisions 120,
Y Subdivisions 120 and Size 60 m. A terrain needs lots of vertices to bend smoothly. Rename it "Terrain"
(F2).""",
             chk_grid, keys="Shift A > Mesh > Grid · F9 for the panel · F2 to rename", solve=solve_grid,
             hint="Bigger terrains need more subdivisions, but every extra vertex costs speed. 120 x 120 "
                  "is plenty for a 60 m valley."),
        Step("Rolling hills", """Properties > Modifiers > Add Modifier > Deform > Displace. Click New to
make a texture, then the small button to its right (Show texture in texture tab). Set Type to Clouds and
Size to 12, which gives hills about 12 m across. Back in the modifier, set Strength to 2.""",
             chk_displace, menu="Add Modifier > Deform > Displace · New · Texture tab: Clouds, Size 12",
             solve=solve_displace,
             tip="Displace moves every vertex along its normal by the texture's brightness. Small Size "
                 "gives bumpy ground, large Size gives rolling hills."),
        Step("Mountains at the back", """Tab into Edit Mode, vertex select (1). Alt+click an edge along
the back of the grid (Y = 30) to select the whole row. Press O to turn on proportional editing, then
G Z 14. While moving, scroll the mouse wheel until the circle reaches about 16 m into the grid, then click.
The back rises into a steep ridge that falls to the valley.""",
             chk_mountains, keys="Tab · 1 · Alt Click back row · O · G Z 14 · scroll to resize",
             solve=_edit_terrain(_raise_back),
             hint="If the whole terrain lifts, the radius is too big: scroll down. Ctrl+Z and try again."),
        Step("Peaks", """A ridge that's the same height everywhere looks man-made. Click one vertex on
the back edge, then G Z 6 with a smaller circle (about 8 m). Do it two or three times at different points
along the ridge, with different heights, so you get a skyline of peaks and saddles.""",
             chk_peaks, keys="Click a back-edge vertex · G Z 6 · scroll to resize · repeat",
             solve=_edit_terrain(_add_peaks),
             tip="Nature avoids repeats: vary the height, width and spacing of every peak."),
        Step("Dig the lake", """Still in Edit Mode, click a single vertex near (0, -4), just in front of
the middle. Press G Z -4 and scroll until the circle reaches about 16 m out. That hollow becomes the
lake basin.""",
             chk_lake, keys="Click a vertex · G Z -4 · scroll to resize", solve=_edit_terrain(_dig_lake),
             tip="Turn proportional editing off (O) when you're done. It stays on for every later move "
                 "otherwise."),
        Step("Smooth it", """Tab back to Object Mode and right-click > Shade Smooth. The faceted look
disappears.""",
             chk_smooth, keys="Tab · right-click > Shade Smooth",
             solve=lambda s: (H.set_mode(s, _terrain(s), 'OBJECT'), H.shade_smooth(_terrain(s)))),
        Step("Save the project", """Ctrl+S and save as natural_world.blend. Saving often is a good
habit. The next chapter continues in this scene.""", interactive=True),
    ],
    outro="Hills, mountains and a lake basin, made from one grid. Next: grass, rock and snow, placed "
          "by slope and height.",
)


# ===========================================================================
# Chapter 2 - Ground materials
# ===========================================================================

GRASS = (0.045, 0.11, 0.025)
GRASS2 = (0.09, 0.14, 0.03)
ROCK = (0.16, 0.145, 0.13)
SNOW = (0.85, 0.87, 0.9)


def _gtree(s):
    m = H.material(_terrain(s))
    return m.node_tree if m and m.node_tree else None


def _mixes(t):
    return [n for n in H.nodes_of(t, 'ShaderNodeMix') if n.data_type == 'RGBA'] if t else []


def _fed_by(n, socket_name, out_name):
    """Does input `socket_name` of n get a value from a SeparateXYZ fed by an output called `out_name`?"""
    for node, _ in _upstream(_in(n, socket_name)):
        if node.bl_idname == 'ShaderNodeSeparateXYZ':
            for l in node.inputs[0].links:
                if l.from_socket.name == out_name:
                    return True
    return False


def _slope_mix(t):
    return next((m for m in _mixes(t) if _fed_by(m, "Factor", "Normal")), None)


def _snow_mix(t):
    return next((m for m in _mixes(t) if _fed_by(m, "Factor", "Position")), None)


def _base_from(t, node):
    p = H.first(H.nodes_of(t, 'ShaderNodeBsdfPrincipled'))
    if not p or not p.inputs["Base Color"].is_linked:
        return False
    return node in [n for n, _ in _upstream(p.inputs["Base Color"])]


def chk_ground_mat(s):
    t = _gtree(s)
    p = next(iter(H.nodes_of(t, 'ShaderNodeBsdfPrincipled')), None) if t else None
    return bool(p and p.inputs["Roughness"].default_value >= 0.7)


def solve_ground_mat(s):
    t = _terrain(s)
    if H.material(t) is None:
        H.assign_material(t, H.new_material("Ground", ROCK, 0.9))
    H.principled(H.material(t)).inputs["Roughness"].default_value = 0.9


def chk_slope(s):
    t = _gtree(s)
    m = _slope_mix(t)
    return bool(m and _base_from(t, m))


def build_slope(t):
    p = H.first(H.nodes_of(t, 'ShaderNodeBsdfPrincipled'))
    geo = _node(t, 'ShaderNodeNewGeometry', (-1100, 300), "geo")
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-900, 300), "slope sep")
    ramp = _node(t, 'ShaderNodeValToRGB', (-700, 300), "slope ramp")
    el = ramp.color_ramp.elements
    el[0].position, el[-1].position = 0.82, 0.9
    mix = _node(t, 'ShaderNodeMix', (-400, 300), "slope mix")
    mix.data_type = 'RGBA'
    _in(mix, "A").default_value = (*ROCK, 1)
    _in(mix, "B").default_value = (*GRASS, 1)
    t.links.new(geo.outputs["Normal"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], _in(mix, "Factor"))
    if not _snow_mix(t):
        t.links.new(_out(mix), p.inputs["Base Color"])


def chk_variation(s):
    m = _slope_mix(_gtree(s))
    return bool(m and ('ShaderNodeTexNoise' in _up_ids(_in(m, "B")) or 'ShaderNodeTexNoise' in _up_ids(_in(m, "A"))))


def build_variation(t):
    mix = _slope_mix(t)
    noise = _node(t, 'ShaderNodeTexNoise', (-1000, -50), "grass noise")
    noise.inputs["Scale"].default_value = 25.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = _node(t, 'ShaderNodeValToRGB', (-750, -50), "grass ramp")
    el = ramp.color_ramp.elements
    el[0].color, el[-1].color = (*GRASS, 1), (*GRASS2, 1)
    el[0].position, el[-1].position = 0.4, 0.65
    t.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], _in(mix, "B"))


def chk_snow(s):
    t = _gtree(s)
    sm, sl = _snow_mix(t), _slope_mix(t)
    return bool(sm and sl and sm != sl and _base_from(t, sm)
                and any(n == sl for n, _ in _upstream(_in(sm, "A"))))


def build_snow(t):
    p = H.first(H.nodes_of(t, 'ShaderNodeBsdfPrincipled'))
    slope = _slope_mix(t)
    geo = _node(t, 'ShaderNodeNewGeometry', (-1100, 300), "geo")
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-900, 650), "height sep")
    mr = _node(t, 'ShaderNodeMapRange', (-700, 650), "snow line")
    mr.inputs["From Min"].default_value = 6.5
    mr.inputs["From Max"].default_value = 8.5
    mix = _node(t, 'ShaderNodeMix', (-200, 450), "snow mix")
    mix.data_type = 'RGBA'
    _in(mix, "B").default_value = (*SNOW, 1)
    t.links.new(geo.outputs["Position"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], mr.inputs["Value"])
    t.links.new(mr.outputs["Result"], _in(mix, "Factor"))
    t.links.new(_out(slope), _in(mix, "A"))
    t.links.new(_out(mix), p.inputs["Base Color"])


def _tsolve(fn):
    def solve(s):
        fn(_gtree(s))
    return solve


L_GROUND = Lesson(
    "nature_2_ground", "Nature 2 · Grass, Rock & Snow", 3,
    """Real landscapes follow simple rules. Grass grows where the ground is flat, steep slopes show
bare rock, and snow stays above a certain height. You'll build one ground material that uses the terrain's
own shape to decide where each surface goes, so it keeps working as you reshape the land.""",
    track=TRACK, project=PROJECT, chapter=2, minutes=20, workspace="Shading",
    goals=["Geometry > Normal for slope", "Separate XYZ", "Color Ramps as thresholds", "Mix Color node",
           "Noise for natural variation", "Geometry > Position + Map Range for a snow line"],
    steps=[
        Step("A ground material", """Select the terrain, open the Shading workspace and click New to give
it a material. Name it "Ground" and set Roughness to 0.9, since soil and rock are rough. Switch the viewport
to Material Preview if it isn't already.""",
             chk_ground_mat, menu="Shading workspace > New · Roughness 0.9", solve=solve_ground_mat),
        Step("Grass on the flat, rock on the steep", """Build the slope mask:
Shift+A > Input > Geometry → Normal into Shift+A > Converter > Separate XYZ. Its Z is 1 on flat ground and
smaller on slopes. Feed Z into a Color Ramp with stops at about 0.82 (black) and 0.9 (white).

Then add Shift+A > Color > Mix Color: Color Ramp → Factor, A = rock grey-brown, B = grass green, Result
→ Base Color. Grass fills the valley, rock shows on the mountain faces.""",
             chk_slope, solve=_tsolve(build_slope),
             hint="Move the ramp's stops: further right means more rock, further left means grass climbs "
                  "steeper slopes."),
        Step("Natural variation", """Flat colour looks fake from far away. Add a Noise Texture (Scale 25,
Detail 6) into a second Color Ramp. Set its stops to two slightly different greens, then connect that ramp to
the Mix's B (grass) input. The grass now has patches of light and dark.""",
             chk_variation, solve=_tsolve(build_variation)),
        Step("A snow line", """Snow sits above a height. From the Geometry node take Position into a
second Separate XYZ, and send Z into Shift+A > Converter > Map Range with From Min 6.5 and From Max 8.5,
which fades the snow in between those heights. Add another Mix Color: Factor = Map Range Result,
A = the first Mix's Result, B = white. That Mix's Result goes to Base Color.""",
             chk_snow, solve=_tsolve(build_snow),
             tip="Combine height and slope for even better snow: steep rock stays bare even up high."),
    ],
    outro="One material that reacts to the terrain's shape. Reshape the mountains and the grass, rock "
          "and snow follow.",
)


# ===========================================================================
# Chapter 3 - The lake
# ===========================================================================

def _water(s):
    return s.obj("water", 'MESH')


def chk_water(s):
    t = _terrain(s)
    for o in H.user_objects(s, 'MESH'):
        if o == t:
            continue
        mn, mx = H.bounds(o)
        d = mx - mn
        c = (mn + mx) / 2
        if d.x >= 18 and d.y >= 18 and d.z < 0.05 and -2.2 <= c.z <= -0.6 and \
                (Vector((c.x, c.y)) - LAKE).length < 8:
            s.bind("water", o)
            return True
    return False


def solve_water(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Landscape")
    op(s, bpy.ops.mesh.primitive_plane_add, size=30, location=(LAKE.x, LAKE.y, WATER_Z))
    o = H.active(s)
    o.name = "Lake"
    s.bind("water", o)


def _wp(s):
    return H.principled(H.material(_water(s)))


def chk_water_mat(s):
    p = _wp(s)
    if not p:
        return False
    return (p.inputs["Transmission Weight"].default_value >= 0.9 and p.inputs["Roughness"].default_value <= 0.15
            and 1.3 <= p.inputs["IOR"].default_value <= 1.36)


def solve_water_mat(s):
    w = _water(s)
    if H.material(w) is None:
        H.assign_material(w, H.new_material("Water", (0.6, 0.75, 0.75), 0.05))
    p = _wp(s)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.05
    p.inputs["IOR"].default_value = 1.33


def chk_ripples(s):
    p = _wp(s)
    if not p or not p.inputs["Normal"].is_linked:
        return False
    b = p.inputs["Normal"].links[0].from_node
    return b.bl_idname == 'ShaderNodeBump' and b.inputs["Height"].is_linked and \
        b.inputs["Strength"].default_value <= 0.5


def solve_ripples(s):
    m = H.material(_water(s))
    t = m.node_tree
    p = _wp(s)
    n = _node(t, 'ShaderNodeTexNoise', (-700, -300), "ripples")
    n.inputs["Scale"].default_value = 60.0
    n.inputs["Detail"].default_value = 4.0
    b = _node(t, 'ShaderNodeBump', (-400, -300), "bump")
    b.inputs["Strength"].default_value = 0.08
    t.links.new(n.outputs["Fac"], b.inputs["Height"])
    t.links.new(b.outputs["Normal"], p.inputs["Normal"])


def chk_water_render(s):
    m = H.material(_water(s))
    return bool(m and getattr(m, "use_raytrace_refraction", True) and s.scene.eevee.use_raytracing)


def solve_water_render(s):
    s.scene.eevee.use_raytracing = True
    m = H.material(_water(s))
    if hasattr(m, "use_raytrace_refraction"):
        m.use_raytrace_refraction = True


L_LAKE = Lesson(
    "nature_3_lake", "Nature 3 · The Lake", 3,
    """Water is mostly reflection and refraction, and it's almost never perfectly still. You'll fill the basin
with a flat plane, make it clear like glass with the right index of refraction, add small ripples with a
bump map, and switch on the raytracing EEVEE needs to show it.""",
    track=TRACK, project=PROJECT, chapter=3, minutes=12,
    goals=["A water level plane", "Transmission and IOR 1.33", "Ripples with Noise + Bump",
           "EEVEE raytracing for refraction"],
    steps=[
        Step("Fill the lake", """Shift+A > Mesh > Plane, then S 15 (30 x 30 m). Move it over the basin and
down to water level: G Y -4, then G Z -1.2. The terrain hides the parts of the plane outside the
basin, so the shoreline appears by itself.""",
             chk_water, keys="Shift A > Mesh > Plane · S 15 · G Y -4 · G Z -1.2", solve=solve_water,
             mode='OBJECT',
             hint="Tiny ponds appearing elsewhere? Lower the water a little, or dig the basin deeper."),
        Step("Clear water", """Give the plane a New material named "Water": Roughness 0.05, Transmission
Weight 1 (it lets light through) and IOR 1.33, the real index of refraction of water. Keep Base Color a
pale blue-green, which tints what you see through it.""",
             chk_water_mat, menu="Material > New · Roughness 0.05 · Transmission 1 · IOR 1.33",
             solve=solve_water_mat),
        Step("Ripples", """In the Shader Editor add a Noise Texture (Scale 60) and a Bump node (Strength
about 0.08). Connect Noise Fac to Bump Height and Bump Normal to the BSDF's Normal. The surface now
breaks up reflections the way a light breeze does.""",
             chk_ripples, solve=solve_ripples,
             tip="Keep ripples subtle. Too much bump makes water look like frosted glass."),
        Step("See through it in EEVEE", """EEVEE needs raytracing to show refraction. Render Properties >
Raytracing: tick it on. In the water material's Settings, make sure Raytraced Transmission is ticked.
(Cycles always traces refraction, so it needs neither.)""",
             chk_water_render,
             menu="Properties > Render > Raytracing · Material > Settings > Raytraced Transmission",
             solve=solve_water_render),
    ],
    outro="A clear, rippled lake that reflects the sky. Next: a whole forest from two trees.",
)


# ===========================================================================
# Chapter 4 - A Geometry Nodes forest
# ===========================================================================

def _tree_ok(o):
    mn, mx = H.bounds(o)
    d = mx - mn
    loc = o.matrix_world.translation
    return (2.5 < d.z < 8 and 0.8 < max(d.x, d.y) < 5 and abs(loc.z - mn.z) < 0.3
            and abs(loc.x - (mn.x + mx.x) / 2) < 0.6 and abs(loc.y - (mn.y + mx.y) / 2) < 0.6)


def _trees(s):
    return [o for o in H.user_objects(s, 'MESH') if in_coll(o, "Trees") and _tree_ok(o)]


def _tree_mats():
    bark = bpy.data.materials.get("Bark") or H.new_material("Bark", (0.12, 0.07, 0.04), 0.9)
    pine = bpy.data.materials.get("Pine Needles") or H.new_material("Pine Needles", (0.02, 0.07, 0.03), 0.8)
    leaf = bpy.data.materials.get("Leaves") or H.new_material("Leaves", (0.07, 0.16, 0.03), 0.7)
    return bark, pine, leaf


def _make_tree(s, name, canopy, loc):
    bark, pine, leaf = _tree_mats()
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    trunk = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.2, radius2=0.14, depth=1.8)
    bmesh.ops.translate(bm, vec=(0, 0, 0.9), verts=trunk["verts"])
    if canopy == "pine":
        top = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=1.3, radius2=0.0, depth=4.2)
        bmesh.ops.translate(bm, vec=(0, 0, 3.1), verts=top["verts"])
    else:
        top = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.6)
        bmesh.ops.scale(bm, vec=(1, 1, 0.85), verts=top["verts"])
        bmesh.ops.translate(bm, vec=(0, 0, 3.0), verts=top["verts"])
    top_set = set(top["verts"])
    for f in bm.faces:
        f.material_index = 1 if f.verts[0] in top_set else 0
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bark)
    me.materials.append(pine if canopy == "pine" else leaf)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    ensure_coll(s, "Trees").objects.link(o)
    return o


def chk_pine(s):
    return len(_trees(s)) >= 1


def solve_pine(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    o = _make_tree(s, "Pine", "pine", TREE_SPOT)
    s.bind("pine", o)


def chk_broadleaf(s):
    return len(_trees(s)) >= 2


def solve_broadleaf(s):
    o = _make_tree(s, "Broadleaf", "round", (TREE_SPOT[0], TREE_SPOT[1] + 6, 0))
    s.bind("broadleaf", o)


def _gtn(s):
    m = H.mod(_terrain(s), 'NODES')
    return m.node_group if m else None


def chk_gn(s):
    t = _terrain(s)
    if not t:
        return False
    mods = list(t.modifiers)
    g = H.mod(t, 'NODES')
    d = H.mod(t, 'DISPLACE')
    return bool(g and g.node_group and d and mods.index(g) > mods.index(d))


def solve_gn(s):
    t = _terrain(s)
    H.set_mode(s, t, 'OBJECT')
    m = H.mod(t, 'NODES') or t.modifiers.new("Forest", 'NODES')
    if m.node_group is None:
        g = bpy.data.node_groups.new("Forest", 'GeometryNodeTree')
        g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        i.location, o.location = (-900, 0), (700, 0)
        g.links.new(i.outputs[0], o.inputs[0])
        m.node_group = g


def _io(t):
    return H.first(H.nodes_of(t, 'NodeGroupInput')), H.first(H.nodes_of(t, 'NodeGroupOutput'))


def _iop(t):
    return H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints')) if t else None


def _dist(t):
    return H.first(H.nodes_of(t, 'GeometryNodeDistributePointsOnFaces')) if t else None


def _cinfo(t):
    iop = _iop(t)
    if not iop:
        return None
    for n, _ in _upstream(iop.inputs["Instance"]):
        if n.bl_idname == 'GeometryNodeCollectionInfo':
            return n
    return None


def chk_plant(s):
    t = _gtn(s)
    if not t:
        return False
    i, o = _io(t)
    iop, ci, d = _iop(t), _cinfo(t), _dist(t)
    if not (iop and ci and d and o):
        return False
    coll = ci.inputs["Collection"].default_value
    if not coll or not coll.name.lower().startswith("trees"):
        return False
    up = _upstream(o.inputs[0])
    nodes = [n for n, _ in up]
    joined = any(n.bl_idname == 'GeometryNodeJoinGeometry' for n in nodes)
    return iop in nodes and joined and i in nodes and d in [n for n, _ in _upstream(iop.inputs["Points"])]


def build_plant(s):
    solve_gn(s)
    t = _gtn(s)
    i, o = _io(t)
    d = _node(t, 'GeometryNodeDistributePointsOnFaces', (-500, 100))
    _in(d, "Density").default_value = 0.03
    ci = _node(t, 'GeometryNodeCollectionInfo', (-500, -250))
    ci.inputs["Collection"].default_value = _find_coll(s, "Trees")
    iop = _node(t, 'GeometryNodeInstanceOnPoints', (-150, 100))
    j = _node(t, 'GeometryNodeJoinGeometry', (400, 0))
    t.links.new(i.outputs[0], d.inputs["Mesh"])
    t.links.new(d.outputs["Points"], iop.inputs["Points"])
    t.links.new(ci.outputs[0], iop.inputs["Instance"])
    for l in list(j.inputs[0].links):
        t.links.remove(l)
    t.links.new(iop.outputs[0], j.inputs[0])
    t.links.new(i.outputs[0], j.inputs[0])
    t.links.new(j.outputs[0], o.inputs[0])


def chk_species(s):
    t = _gtn(s)
    iop, ci = _iop(t), _cinfo(t)
    return bool(iop and ci and iop.inputs["Pick Instance"].default_value
                and ci.inputs["Separate Children"].default_value and ci.inputs["Reset Children"].default_value)


def build_species(s):
    t = _gtn(s)
    _iop(t).inputs["Pick Instance"].default_value = True
    ci = _cinfo(t)
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True


def chk_variety(s):
    iop = _iop(_gtn(s))
    return bool(iop and 'FunctionNodeRandomValue' in _up_ids(iop.inputs["Scale"])
                and 'FunctionNodeRandomValue' in _up_ids(iop.inputs["Rotation"]))


def build_variety(s):
    t = _gtn(s)
    iop = _iop(t)
    r = _node(t, 'FunctionNodeRandomValue', (-450, -500), "scale")
    r.data_type = 'FLOAT'
    _in(r, "Min").default_value, _in(r, "Max").default_value = 0.6, 1.4
    rr = _node(t, 'FunctionNodeRandomValue', (-450, -700), "rot")
    rr.data_type = 'FLOAT_VECTOR'
    _in(rr, "Min").default_value = (0, 0, 0)
    _in(rr, "Max").default_value = (0, 0, math.tau)
    t.links.new(_out(r), iop.inputs["Scale"])
    t.links.new(_out(rr), iop.inputs["Rotation"])


def _sel_ids(s):
    d = _dist(_gtn(s))
    return _up_ids(d.inputs["Selection"]) if d else set()


def chk_slope_mask(s):
    ids = _sel_ids(s)
    return 'GeometryNodeInputNormal' in ids and 'FunctionNodeCompare' in ids


def _cmp(t, key, loc, b):
    c = _node(t, 'FunctionNodeCompare', loc, key)
    c.data_type = 'FLOAT'
    c.operation = 'GREATER_THAN'
    _in(c, "B").default_value = b
    return c


def build_slope_mask(s):
    t = _gtn(s)
    d = _dist(t)
    nrm = _node(t, 'GeometryNodeInputNormal', (-1300, 400))
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-1100, 400), "normal sep")
    c = _cmp(t, "slope", (-900, 400), 0.85)
    t.links.new(nrm.outputs["Normal"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], _in(c, "A"))
    if "FunctionNodeBooleanMath" not in _sel_ids(s):
        t.links.new(c.outputs[0], d.inputs["Selection"])


def chk_water_mask(s):
    ids = _sel_ids(s)
    return {'GeometryNodeInputNormal', 'GeometryNodeInputPosition', 'FunctionNodeBooleanMath'} <= ids


def build_water_mask(s):
    t = _gtn(s)
    d = _dist(t)
    pos = _node(t, 'GeometryNodeInputPosition', (-1300, 650))
    sep = _node(t, 'ShaderNodeSeparateXYZ', (-1100, 650), "pos sep")
    c = _cmp(t, "dry", (-900, 650), WATER_Z + 0.3)
    b = _node(t, 'FunctionNodeBooleanMath', (-700, 500))
    b.operation = 'AND'
    t.links.new(pos.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs["Z"], _in(c, "A"))
    slope = next(n for n in t.nodes if n.get("ltb") == "slope") if any(n.get("ltb") == "slope" for n in t.nodes) \
        else next(n for n in H.nodes_of(t, 'FunctionNodeCompare') if n != c)
    t.links.new(slope.outputs[0], b.inputs[0])
    t.links.new(c.outputs[0], b.inputs[1])
    t.links.new(b.outputs[0], d.inputs["Selection"])


def chk_treeline(s):
    d = _dist(_gtn(s))
    if not d:
        return False
    cmps = [n for n, _ in _upstream(d.inputs["Selection"]) if n.bl_idname == 'FunctionNodeCompare']
    return len(set(cmps)) >= 3 and any(c.operation == 'LESS_THAN' for c in cmps)


def build_treeline(s):
    t = _gtn(s)
    d = _dist(t)
    pos_sep = next(n for n in t.nodes if n.get("ltb") == "pos sep") if any(n.get("ltb") == "pos sep" for n in t.nodes) \
        else None
    if pos_sep is None:
        build_water_mask(s)
        pos_sep = next(n for n in t.nodes if n.get("ltb") == "pos sep")
    c = _node(t, 'FunctionNodeCompare', (-900, 850), "treeline")
    c.data_type = 'FLOAT'
    c.operation = 'LESS_THAN'
    _in(c, "B").default_value = 6.0
    t.links.new(pos_sep.outputs["Z"], _in(c, "A"))
    prev = d.inputs["Selection"].links[0].from_socket
    b = _node(t, 'FunctionNodeBooleanMath', (-500, 700), "and2")
    b.operation = 'AND'
    t.links.new(prev, b.inputs[0])
    t.links.new(c.outputs[0], b.inputs[1])
    t.links.new(b.outputs[0], d.inputs["Selection"])


def _trees_lc(s):
    c = _find_coll(s, "Trees")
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


def chk_trees_hidden(s):
    lc = _trees_lc(s)
    return bool(lc and (lc.exclude or (lc.hide_viewport and lc.collection.hide_render)))


def solve_trees_hidden(s):
    lc = _trees_lc(s)
    lc.exclude = True
    ensure_coll(s, "Landscape")


L_FOREST = Lesson(
    "nature_4_forest", "Nature 4 · A Geometry Nodes Forest", 4,
    """Nobody places hundreds of trees by hand. You'll model two simple trees, a pine and a broadleaf,
then use Geometry Nodes to scatter them over the terrain: mixed species, random size and rotation, and
only where trees would really grow, on gentle slopes and above the water line.""",
    track=TRACK, project=PROJECT, chapter=4, minutes=25,
    goals=["Low-poly trees with the origin at the base", "Collection Info + Pick Instance",
           "Random Value for scale and rotation", "Selections from Normal and Position",
           "Compare and Boolean Math", "Excluding a source collection"],
    steps=[
        Step("A Trees collection", """In the Outliner make a new collection called "Trees" and click it
so it's active. The tree models live here, away from the terrain.""",
             chk_coll_active("Trees"), menu="Outliner > right-click > New Collection",
             solve=solve_coll("Trees")),
        Step("A pine tree", """Work off to the side: put the 3D cursor at X 40 (N panel > View > 3D
Cursor). Then:
• Shift+A > Mesh > Cylinder (Vertices 8, Radius 0.2, Depth 1.8), G Z 0.9 for the trunk
• Shift+A > Mesh > Cone (Vertices 8, Radius1 1.3, Depth 4.2), G Z 3.1 for the needles
Select both and Ctrl+J. Then Object > Set Origin > Origin to 3D Cursor, so the origin is at the base of
the trunk. Trees are planted by their origin.""",
             chk_pine, keys="Cursor at X 40 · Shift A Cylinder + Cone · Ctrl J · Set Origin > Origin to 3D Cursor",
             solve=solve_pine, mode='OBJECT',
             hint="Give the trunk a brown material and the cone a dark green one before joining. Joined "
                  "objects keep each part's material."),
        Step("A broadleaf tree", """Make a second tree beside it (cursor at X 40, Y 6): the same trunk
with an Icosphere (Radius 1.6) at Z 3 for a round crown, slightly squashed with S Z 0.85. Join it and set
its origin to the cursor at the base.""",
             chk_broadleaf, keys="Cursor at X 40 Y 6 · Cylinder + Icosphere · Ctrl J · Origin to 3D Cursor",
             solve=solve_broadleaf, mode='OBJECT'),
        Step("Geometry Nodes on the terrain", """Select the terrain. Open the Geometry Nodes workspace and
click New. The modifier goes below Displace, so it works on the displaced hills. Check the order in the
Modifiers tab.""",
             chk_gn, menu="Geometry Nodes workspace > New", solve=solve_gn, mode='OBJECT'),
        Step("Plant the forest", """In the node editor:
• Distribute Points on Faces: Group Input → Mesh, Density 0.03 (3 trees per 100 m²)
• Instance on Points: Points from Distribute
• Collection Info: drag the Trees collection from the Outliner onto its field, Instances → Instance
• Join Geometry: Instance on Points AND Group Input → Join → Group Output, so you keep the terrain""",
             chk_plant, solve=build_plant,
             hint="If the terrain vanishes, the Group Input isn't connected to the Join Geometry."),
        Step("Mix the species", """Right now each point gets the whole collection (both trees together).
Tick Separate Children and Reset Children on Collection Info, and Pick Instance on Instance on Points.
Each point now gets one tree, picked at random, standing at its own origin.""",
             chk_species, solve=build_species),
        Step("Natural variety", """Add two Random Value nodes. One set to Float, Min 0.6, Max 1.4 → Scale.
One set to Vector, Max Z 6.283 (a full turn in radians) → Rotation. No two trees are the same size or
face the same way now.""",
             chk_variety, solve=build_variety),
        Step("No trees on cliffs", """Trees don't grow on steep rock. Add Normal → Separate XYZ → Compare
(Float, Greater Than, B 0.85), and Compare's Result → the Selection input of Distribute Points on Faces. Only
flat-ish ground gets points.""",
             chk_slope_mask, solve=build_slope_mask),
        Step("No trees in the lake", """Add Position → Separate XYZ → a second Compare (Greater Than,
B -0.9) for "above the water". Combine both Compares with Boolean Math set to And, and connect And →
Selection. Trees now stop at the shore.""",
             chk_water_mask, solve=build_water_mask),
        Step("A tree line", """High up it's too cold for trees. Add a third Compare: Position's Z
(reuse the same Separate XYZ) Less Than 6. Combine it with another Boolean Math (And) that takes the
previous And as its first input. Above 6 m, only rock and snow.""",
             chk_treeline, solve=build_treeline),
        Step("Hide the originals", """The two model trees at X 40 still show. In the Outliner untick the
checkbox next to the Trees collection (Exclude from View Layer). Collection Info still reads it.""",
             chk_trees_hidden, keys="Outliner: untick the Trees checkbox", solve=solve_trees_hidden),
    ],
    outro="Hundreds of trees in sensible places, and you can still edit two models and a few numbers. "
          "Change a tree and the whole forest updates.",
)


# ===========================================================================
# Chapter 5 - Sky & atmosphere
# ===========================================================================

def _sun(s):
    for o in H.user_objects(s, 'LIGHT'):
        if o.data.type == 'SUN' and o.name != "Work Light":
            return o
    return None


def _elev(o):
    d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return math.degrees(math.asin(max(-1, min(1, -d.z))))


def chk_sun(s):
    o = _sun(s)
    return bool(o and 2 <= o.data.energy <= 8 and 8 <= _elev(o) <= 45)


SUN_ROT = (math.radians(68), 0, math.radians(-55))


def solve_sun(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    wl = s.scene.objects.get("Work Light")
    if wl:
        bpy.data.objects.remove(wl, do_unlink=True)
    o = _sun(s)
    if o is None:
        op(s, bpy.ops.object.light_add, type='SUN', location=(0, 0, 25))
        o = H.active(s)
        o.name = "Sun"
    o.data.energy = 4.0
    o.data.angle = math.radians(1.0)
    o.rotation_euler = SUN_ROT


def chk_work_light(s):
    return s.scene.objects.get("Work Light") is None


def _wtree(s):
    w = s.scene.world
    return w.node_tree if w and w.node_tree else None


def chk_sky(s):
    t = _wtree(s)
    if not t:
        return False
    for bg in H.nodes_of(t, 'ShaderNodeBackground'):
        if bg.inputs["Color"].is_linked and bg.inputs["Color"].links[0].from_node.bl_idname == 'ShaderNodeTexSky':
            sky = bg.inputs["Color"].links[0].from_node
            return 8 <= math.degrees(sky.sun_elevation) <= 45 and not sky.sun_disc
    return False


def solve_sky(s):
    w = s.scene.world or bpy.data.worlds.new("Sky")
    s.scene.world = w
    try:
        w.use_nodes = True
    except AttributeError:
        pass
    t = w.node_tree
    bg = H.first(H.nodes_of(t, 'ShaderNodeBackground'))
    sky = _node(t, 'ShaderNodeTexSky', (-300, 300))
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(22)
    sky.sun_rotation = math.radians(145)
    sky.sun_disc = False
    t.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.3


def chk_cycles(s):
    return s.scene.render.engine == 'CYCLES'


def _haze(s):
    for o in H.user_objects(s, 'MESH'):
        m = H.material(o)
        if not m or not m.node_tree:
            continue
        out = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
        if out and out.inputs["Volume"].is_linked and not out.inputs["Surface"].is_linked:
            return o, out.inputs["Volume"].links[0].from_node
    return None, None


def chk_haze_box(s):
    o, v = _haze(s)
    if not o:
        return False
    mn, mx = H.bounds(o)
    d = mx - mn
    return d.x >= 50 and d.y >= 50 and d.z >= 10


def solve_haze(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    ensure_coll(s, "Landscape")
    o, _ = _haze(s)
    if o is None:
        o = add_mesh(s, "Haze", H.bm_cube, loc=(0, 0, 8))
        o.scale = (35, 35, 12)
        op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
        o.display_type = 'BOUNDS'
        m = bpy.data.materials.new("Haze")
        try:
            m.use_nodes = True
        except AttributeError:
            pass
        t = m.node_tree
        for n in list(t.nodes):
            if n.bl_idname != 'ShaderNodeOutputMaterial':
                t.nodes.remove(n)
        out = H.first(H.nodes_of(t, 'ShaderNodeOutputMaterial'))
        v = t.nodes.new('ShaderNodeVolumePrincipled')
        v.location = (-300, 0)
        t.links.new(v.outputs[0], out.inputs["Volume"])
        H.assign_material(o, m)


def solve_haze_density(s):
    if _haze(s)[0] is None:
        solve_haze(s)
    _, v = _haze(s)
    v.inputs["Density"].default_value = 0.006
    v.inputs["Anisotropy"].default_value = 0.4


def chk_haze_density(s):
    _, v = _haze(s)
    return bool(v and v.bl_idname in {'ShaderNodeVolumePrincipled', 'ShaderNodeVolumeScatter'}
                and 0.001 <= v.inputs["Density"].default_value <= 0.05
                and v.inputs["Anisotropy"].default_value >= 0.2)


L_SKY = Lesson(
    "nature_5_sky", "Nature 5 · Sky & Atmosphere", 4,
    """Light sets the mood. You'll replace the plain grey world with a physically based sky, add a low
afternoon sun to match it, and fill the valley with a thin haze. In real air, distant mountains fade into
haze, and that's what makes a landscape feel big.""",
    track=TRACK, project=PROJECT, chapter=5, minutes=15,
    goals=["Sun lamps: strength and angle", "Sky Texture (multiple scattering)", "Matching sky and sun",
           "Cycles for landscapes", "Volumetric haze with Principled Volume"],
    steps=[
        Step("A low sun", """Delete the "Work Light". Then Shift+A > Light > Sun, Strength 4. Rotate it
so it's low in the sky, about 20° above the horizon: R X 68, then R Z -55. Low sun throws long shadows
and warm side light, which suits a landscape.""",
             lambda s: chk_sun(s) and chk_work_light(s),
             keys="Select Work Light · X · Shift A > Light > Sun · R X 68 · R Z -55", solve=solve_sun,
             mode='OBJECT',
             tip="Only a sun lamp's rotation matters. Its position doesn't change the light."),
        Step("A physical sky", """World Properties > Surface > Color: click the dot and choose Sky
Texture. Set Sun Elevation to about 22° to match the lamp, untick Sun Disc (the lamp is your sun), and
set Strength to 0.3. A real sky is very bright, and the lamp does the main lighting.""",
             chk_sky, menu="World > Surface > Color: Sky Texture · Sun Elevation 22 · Sun Disc off · Strength 0.3",
             solve=solve_sky,
             hint="Sun Rotation turns the sky's bright side. Point it the same way as the lamp (about 145°) "
                  "so the glow is where the light comes from."),
        Step("Switch to Cycles", """Landscapes benefit from Cycles' accurate bounce light and volumes.
Render Properties > Render Engine: Cycles. Look in Rendered view (Z > Rendered) to see the sky.""",
             chk_cycles, menu="Properties > Render > Render Engine: Cycles",
             solve=lambda s: set_engine(s, 'CYCLES')),
        Step("A box of air", """Add a cube that covers the whole valley: S 35, then S Z 0.35 (70 x 70 x
24 m), G Z 8. Apply scale. Give it a New material, then in the Shader Editor delete the Principled BSDF and
connect Shift+A > Shader > Principled Volume to the Material Output's Volume input, not Surface.
Set Viewport Display > Display As: Bounds so it doesn't block your view.""",
             chk_haze_box, keys="Shift A > Cube · S 35 · S Z 0.35 · G Z 8 · Ctrl A", solve=solve_haze,
             mode='OBJECT'),
        Step("Thin it out", """A Principled Volume's default Density of 1 is like thick smoke. Set Density
to about 0.006 and Anisotropy to 0.4, so light scatters forward and the air glows towards the sun.
Distant mountains now fade softly.""",
             chk_haze_density, menu="Principled Volume > Density 0.006 · Anisotropy 0.4",
             solve=solve_haze_density,
             tip="Volumes are slow to render. Raise Density only a little at a time."),
    ],
    outro="A sky, a sun that matches it, and air with depth. Last chapter: find the shot and render it.",
)


# ===========================================================================
# Chapter 6 - The landscape shot
# ===========================================================================

CAM_LOC = (1.5, -12.0, 0.6)
CAM_TARGET = (-1.0, 14.0, 4.0)


def chk_camera(s):
    c = s.scene.camera
    if c is None or H.is_ref(c):
        return False
    loc = c.matrix_world.translation
    fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    return (abs(loc.x) < 28 and loc.y < -8 and 0.3 < loc.z < 8 and fwd.y > 0.75 and abs(fwd.z) < 0.35
            and 20 <= c.data.lens <= 50)


def solve_camera(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    c = s.scene.camera
    if c is None or c.name not in s.scene.objects:
        c = add_camera(s, "Camera")
    c.location = CAM_LOC
    c.rotation_euler = _aim(CAM_LOC, CAM_TARGET)
    c.data.lens = 32
    s.scene.camera = c


def chk_output(s):
    r, cy = s.scene.render, s.scene.cycles
    return (r.resolution_x >= 1600 and abs(r.resolution_x / r.resolution_y - 16 / 9) < 0.02
            and 32 <= cy.samples <= 512 and cy.use_denoising and cy.use_adaptive_sampling
            and cy.adaptive_threshold >= 0.015)


def solve_output(s):
    r = s.scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    s.scene.cycles.samples = 128
    s.scene.cycles.use_denoising = True
    s.scene.cycles.use_adaptive_sampling = True
    s.scene.cycles.adaptive_threshold = 0.02


def chk_exposure(s):
    vs = s.scene.view_settings
    return vs.view_transform == 'AgX' and abs(vs.exposure) > 0.05


def solve_exposure(s):
    vs = s.scene.view_settings
    vs.view_transform = 'AgX'
    vs.exposure = 0.3


L_SHOT = Lesson(
    "nature_6_shot", "Nature 6 · The Landscape Shot", 4,
    """Time to show the world off. Landscape shots are usually taken from near eye height, looking across
something in the foreground (the lake) towards something big in the back (the mountains). You'll place
the camera, set up the render and the exposure, and render the final image.""",
    track=TRACK, project=PROJECT, chapter=6, minutes=15,
    goals=["Eye-level landscape cameras", "Focal length for landscapes", "Rule of thirds",
           "Cycles samples and denoising", "Exposure in colour management", "Rendering and saving"],
    steps=[
        Step("Find the shot", """Fly the viewport to the front edge of the lake, about 1 m above the
water, looking across it at the mountains. Trees don't grow in the lake, so the view is clear from there. Shift+` starts fly/walk navigation, or orbit and zoom normally. Add a camera
and press Ctrl+Alt+Numpad 0 to move it to your view. Set the Focal Length to about 32 mm, wide enough
for a landscape without distorting it.""",
             chk_camera, keys="Navigate · Ctrl Alt Numpad 0 · Camera > Lens > Focal Length 32",
             solve=solve_camera,
             hint="The camera should be near the front of the lake (Y about -12), low over the water, "
                  "looking towards +Y."),
        Step("Compose with thirds", """Look through the camera (Numpad 0). Turn on Camera > Viewport
Display > Composition Guides > Thirds. Put the horizon (where the mountains meet the sky) near the top
third line, and let the lake and shoreline lead the eye in from the bottom. Tilt slightly if needed, but
keep the horizon level."""),
        Step("Render settings", """Output Properties: Resolution 1920 x 1080. Render Properties > Sampling
> Render: Noise Threshold 0.02, Max Samples 128, Denoise ticked. Noise Threshold stops working on a pixel
once it's clean enough (sky pixels finish fast, foliage takes longer), and the denoiser removes what's left.
Together they make renders several times faster.""",
             chk_output, menu="Output > 1920 x 1080 · Render > Sampling: Noise Threshold 0.02, 128, Denoise",
             solve=solve_output),
        Step("Expose it", """Render Properties > Color Management: keep View Transform on AgX, which handles
bright skies gracefully, and nudge Exposure up or down (about +0.3) until the grass reads as mid-tone and
the snow isn't blown out. Exposure works like a camera's: it brightens or darkens the whole image.""",
             chk_exposure, menu="Render > Color Management > Exposure", solve=solve_exposure),
        Step("Render it", """Press F12. The render window builds the image tile by tile. When it's done,
Image > Save As and save it as a PNG. Your first world is finished.""", interactive=True),
        Step("Where to go next", """Ideas to push this scene further:
• Rocks: scatter a few icospheres with Displace along the shore with Geometry Nodes
• Grass: a third tree-like instance, very small and dense, only on flat ground
• A path: a curve with a Shrinkwrap modifier onto the terrain
• Weather: a cloud layer with a big, thin volume box and a noise texture driving Density"""),
    ],
    outro="Terrain, materials, water, forest, sky and atmosphere, built procedurally and rendered. This is "
          "the core of environment art, and the next projects build on it.",
)


LESSONS = [L_TERRAIN, L_GROUND, L_LAKE, L_FOREST, L_SKY, L_SHOT]
