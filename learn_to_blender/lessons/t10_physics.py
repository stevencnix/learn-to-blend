"""Track 10 - Physics & Simulation."""

from ._common import *
from .t02_modeling import on_learner
from .t03_modifiers import _apply_scale, mod_order

TRACK = "Physics & Simulation"


# ---------------------------------------------------------------------------
# 10.1 Rigid bodies
# ---------------------------------------------------------------------------

def _setup_rb(s):
    default_scene(s, cube=False)
    g = add_mesh(s, "Ground", H.bm_plane, size=20, select=False)
    s.bind("ground", g)
    s.scene.frame_start, s.scene.frame_end, s.scene.frame_current = 1, 150, 1


def _blocks(s):
    return [o for o in H.user_objects(s, 'MESH')
            if H.counts(o)[0] == 8 and max(H.size(o)) < 1.0]


def chk_tower(s):
    return len(_blocks(s)) >= 5


def solve_tower(s):
    for i in range(6 - len(_blocks(s))):
        ob = add_mesh(s, f"Block{i}", H.bm_cube, loc=(0, 0, 0.3 + 0.6 * i), select=False)
        ob.scale = (0.3, 0.3, 0.3)
        _apply_scale(ob)


def _rb_type(o):
    return o.rigid_body.type if o.rigid_body else None


def _add_rb(s, objs, type):
    for o in objs:
        H.make_active(s, o)
        if o.rigid_body is None:
            op(s, bpy.ops.rigidbody.object_add, type=type)
        o.rigid_body.type = type


def chk_ball(s):
    for o in H.user_objects(s, 'MESH'):
        if H.counts(o)[0] > 40 and _rb_type(o) == 'ACTIVE' and o.rigid_body.mass >= 5:
            s.bind("ball", o)
            return True
    return False


def solve_ball(s):
    b = s.obj("ball", 'MESH')
    if b is None or H.counts(b)[0] <= 40:
        b = add_mesh(s, "Ball", H.bm_uvsphere, loc=(0.25, 0.1, 6), radius=0.6)
        s.bind("ball", b)
    _add_rb(s, [b], 'ACTIVE')
    b.rigid_body.mass = 20
    b.rigid_body.collision_shape = 'SPHERE'


def solve_play(s):
    for f in range(1, 41):
        s.scene.frame_set(f)


L_RB = Lesson(
    "phys_rigid", "Rigid Bodies: Topple a Tower", 2,
    """Rigid body physics simulates solid objects falling, colliding and tumbling. Build a tower of blocks,
make them physical, then drop a heavy ball on it.""",
    track=TRACK, minutes=10, setup=_setup_rb,
    goals=["Active vs Passive rigid bodies", "Mass & collision shapes", "Playing a simulation",
           "Caching / baking"],
    steps=[
        Step("Build a tower", """Add a cube, scale it to 0.3 (S 0.3) and lift it to sit on the ground (G Z 0.3).
Apply scale (Ctrl+A > Scale). Then Shift+D, Z, 0.6 to stack a copy on top - repeat until you have at least
five blocks.""",
             chk_tower, keys="Shift A > Cube · S 0.3 · Ctrl A · Shift D Z 0.6", solve=solve_tower,
             tip="After one Shift+D, Shift+R repeats the last action - instant stacking!"),
        Step("Make them Active rigid bodies", """Select all the blocks (click one, then Shift+click the others,
or box-select). Use Object > Rigid Body > Add Active. Active bodies are moved by the simulation.""",
             lambda s: _blocks(s) and all(_rb_type(o) == 'ACTIVE' for o in _blocks(s)),
             menu="Object > Rigid Body > Add Active  ·  or Physics tab > Rigid Body",
             solve=lambda s: _add_rb(s, _blocks(s), 'ACTIVE')),
        Step("Make the ground Passive", """Select the ground and Object > Rigid Body > Add Passive. Passive bodies
collide but never move.""",
             lambda s: _rb_type(s.obj("ground")) == 'PASSIVE', menu="Object > Rigid Body > Add Passive",
             solve=lambda s: _add_rb(s, [s.obj("ground")], 'PASSIVE')),
        Step("A heavy ball", """Add a UV Sphere high above the tower (G Z 6, slightly off-centre so it knocks
the tower over). Give it Add Active, then in the Physics tab set Mass to 20 kg and Shape to Sphere.""",
             chk_ball, menu="Physics tab > Rigid Body > Settings > Mass · Collisions > Shape",
             solve=solve_ball),
        Step("Play the simulation", """Go to frame 1 and press Space. The ball falls and topples the tower.
Always rewind to frame 1 before replaying - simulations compute frame by frame.""",
             lambda s: s.scene.frame_current > 30, keys="Shift Left · Space", solve=solve_play),
        Step("Bake and keep", """Scene properties > Rigid Body World > Cache > Bake stores the simulation so
scrubbing is instant and renders are consistent. Free Bake to change things again.

Object > Rigid Body > Apply Transformation freezes the current frame as the objects' real positions -
handy for 'dropping' rocks or props naturally into a scene."""),
    ],
    outro="Rigid bodies are great for destruction, dropping props and motion graphics.",
)


# ---------------------------------------------------------------------------
# 10.2 Cloth
# ---------------------------------------------------------------------------

def _setup_cloth(s):
    default_scene(s, cube=False)
    s.scene.frame_start, s.scene.frame_end, s.scene.frame_current = 1, 80, 1

    def table(bm):
        bmesh.ops.create_cube(bm, size=1, matrix=__import__("mathutils").Matrix.LocRotScale(
            (0, 0, 1.0), None, (2.0, 1.2, 0.08)))
        for x in (-0.9, 0.9):
            for y in (-0.5, 0.5):
                bmesh.ops.create_cube(bm, size=1, matrix=__import__("mathutils").Matrix.LocRotScale(
                    (x, y, 0.48), None, (0.08, 0.08, 0.96)))
    t = add_mesh(s, "Table", table, select=False)
    H.assign_material(t, H.new_material("Wood", (0.4, 0.22, 0.1), 0.6))
    cl = add_mesh(s, "Cloth", H.bm_plane, loc=(0, 0, 1.6), size=3.0)
    H.assign_material(cl, H.new_material("Cloth", (0.8, 0.1, 0.15), 0.8))
    s.bind("table", t)
    s.bind("cloth", cl)


def _cloth(s):
    return s.obj("cloth", 'MESH')


def c_subdiv(bm):
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=24, use_grid_fill=True)


def solve_cloth_mod(s):
    c = _cloth(s)
    H.set_mode(s, c, 'OBJECT')
    if not H.mod(c, 'CLOTH'):
        c.modifiers.new("Cloth", 'CLOTH')


def solve_collision(s):
    t = s.obj("table")
    if not H.mod(t, 'COLLISION'):
        t.modifiers.new("Collision", 'COLLISION')


def chk_self(s):
    m = H.mod(_cloth(s), 'CLOTH')
    return bool(m and m.collision_settings.use_self_collision)


def solve_finish(s):
    c = _cloth(s)
    for t, kw in (('SOLIDIFY', dict(thickness=0.01)), ('SUBSURF', dict(levels=1))):
        if not H.mod(c, t):
            H.add_mod(c, t, **kw)
    H.shade_smooth(c)


L_CLOTH = Lesson(
    "phys_cloth", "Cloth: Drape a Tablecloth", 3,
    """Cloth simulation makes meshes behave like fabric. Drop a tablecloth onto a table, prevent it passing
through itself, and finish it with thickness and smoothing in the right modifier order.""",
    track=TRACK, minutes=12, setup=_setup_cloth,
    goals=["Resolution for simulation", "Cloth & Collision physics", "Self collision",
           "Modifier order after simulation", "Pinning & baking"],
    steps=[
        Step("Give the cloth resolution", """A cloth can only fold where it has vertices. Select the red plane,
Tab into Edit Mode, A, right-click > Subdivide and set Number of Cuts to about 24. Tab out.""",
             lambda s: _cloth(s) and H.counts(_cloth(s))[0] >= 300 and _cloth(s).mode == 'OBJECT',
             keys="Tab · A · Right-click > Subdivide · Tab",
             solve=lambda s: (on_learner("cloth", c_subdiv)(s), H.set_mode(s, _cloth(s), 'OBJECT'))),
        Step("Add Cloth physics", "With the plane selected open the Physics tab (orbit icon) and click Cloth.",
             lambda s: H.mod(_cloth(s), 'CLOTH') is not None, menu="Properties > Physics > Cloth",
             solve=solve_cloth_mod),
        Step("Make the table solid", "Select the table and click Collision in the Physics tab. Without this "
             "the cloth falls straight through.",
             lambda s: H.mod(s.obj("table"), 'COLLISION') is not None, menu="Physics > Collision",
             solve=solve_collision),
        Step("Self collision", "Select the cloth again. In Cloth > Collisions tick Self Collisions so the "
             "fabric doesn't pass through itself when it folds.",
             chk_self, menu="Physics > Cloth > Collisions > Self Collisions",
             solve=lambda s: setattr(H.mod(_cloth(s), 'CLOTH').collision_settings, "use_self_collision", True)),
        Step("Drop it", "Rewind to frame 1 and press Space. The cloth drapes over the table. Stop around frame "
             "40-60 when it looks nice.", lambda s: s.scene.frame_current > 30, keys="Shift Left · Space",
             solve=lambda s: [s.scene.frame_set(f) for f in range(1, 36)]),
        Step("Thickness and smoothness", """In the modifier stack, add Solidify (Thickness 0.01) and
Subdivision Surface (level 1) BELOW the Cloth modifier, then Shade Smooth. Below = applied after the
simulation, so the sim stays fast.""",
             lambda s: mod_order("cloth", 'CLOTH', 'SOLIDIFY')(s) and mod_order("cloth", 'CLOTH', 'SUBSURF')(s),
             menu="Add Modifier > Solidify · Subdivision Surface", solve=solve_finish),
        Step("Pinning and baking", """• Pinning: create a vertex group of vertices that must not move (e.g. a
flag's edge) and choose it under Cloth > Shape > Pin Group.
• Cache: Physics > Cloth > Cache > Bake to store the result.
• Pressure (Cloth > Pressure) inflates closed meshes into pillows and balloons."""),
    ],
    outro="Cloth + collision + modifiers after the sim: that workflow covers curtains, flags, clothes and pillows.",
)


LESSONS = [L_RB, L_CLOTH]
