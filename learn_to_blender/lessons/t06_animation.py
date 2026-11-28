"""Track 6 - Animation."""

from ._common import *

TRACK = "Animation"


def _ball(s):
    return s.obj("ball")


def _setup_ball(s):
    default_scene(s, cube=False)
    floor = add_mesh(s, "Floor", H.bm_plane, size=20, select=False)
    ball = add_mesh(s, "Ball", H.bm_uvsphere, loc=(0, 0, 3), radius=0.5)
    H.shade_smooth(ball)
    H.assign_material(ball, H.new_material("Ball", (0.9, 0.2, 0.1), 0.3))
    s.bind("ball", ball)
    s.scene.frame_start = 1
    s.scene.frame_end = 48
    s.scene.frame_current = 1


def _key_at(role, path, frame, value=None, index=None):
    def solve(s):
        ob = s.obj(role)
        s.scene.frame_set(frame)
        if value is not None:
            if index is None:
                setattr(ob, path, value)
            else:
                getattr(ob, path)[index] = value
        ob.keyframe_insert(path, frame=frame)
    return solve


def _z_at(s, frame):
    fc = H.fcurve(_ball(s), "location", 2)
    return fc.evaluate(frame) if fc else None


def chk_first_key(s):
    return 1 in H.keyed_frames(_ball(s), "location", 2)


def chk_bounce_keys(s):
    fr = H.keyed_frames(_ball(s), "location", 2)
    if not ({1, 12, 24} <= set(fr)):
        return False
    return _z_at(s, 12) < 0.7 and _z_at(s, 24) > 2.0 and _z_at(s, 1) > 2.0


def solve_bounce(s):
    for f, z in ((1, 3.0), (12, 0.5), (24, 3.0)):
        _key_at("ball", "location", f, z, 2)(s)
    s.scene.frame_set(1)


def chk_playing(s):
    win = s.window
    return bool(win and win.screen.is_animation_playing) or s.scene.frame_current > 5


def chk_graph(s):
    return H.any_area(type='GRAPH_EDITOR') is not None


def _open_graph(s):
    win = s.window
    if win is None:
        return
    areas = [a for a in win.screen.areas if a.type == 'DOPESHEET_EDITOR']
    if areas:
        areas[0].ui_type = 'FCURVES'


def _contact_key(s):
    fc = H.fcurve(_ball(s), "location", 2)
    if not fc:
        return None
    return next((k for k in fc.keyframe_points if round(k.co.x) == 12), None)


def chk_vector(s):
    k = _contact_key(s)
    return bool(k and (k.handle_left_type == 'VECTOR' or k.handle_right_type == 'VECTOR'
                       or k.interpolation == 'LINEAR'))


def solve_vector(s):
    k = _contact_key(s)
    k.handle_left_type = k.handle_right_type = 'VECTOR'
    H.fcurve(_ball(s), "location", 2).update()


def chk_squash(s):
    fr = H.keyed_frames(_ball(s), "scale", 2)
    fc = H.fcurve(_ball(s), "scale", 2)
    if len(fr) < 2 or not fc:
        return False
    return any(k.co.y < 0.9 for k in fc.keyframe_points) and any(k.co.y > 0.95 for k in fc.keyframe_points)


def solve_squash(s):
    b = _ball(s)
    for f, sc in ((1, (1, 1, 1)), (10, (1, 1, 1)), (12, (1.3, 1.3, 0.7)), (14, (1, 1, 1)), (24, (1, 1, 1))):
        s.scene.frame_set(f)
        b.scale = sc
        b.keyframe_insert("scale", frame=f)
    s.scene.frame_set(1)


def chk_cyclic(s):
    for fc in H.fcurves(_ball(s)):
        if fc.data_path == "location" and fc.array_index == 2:
            return any(m.type == 'CYCLES' for m in fc.modifiers)
    return False


def solve_cyclic(s):
    for fc in H.fcurves(_ball(s)):
        if not any(m.type == 'CYCLES' for m in fc.modifiers):
            fc.modifiers.new('CYCLES')


def chk_travel(s):
    fr = H.keyed_frames(_ball(s), "location", 0)
    fc = H.fcurve(_ball(s), "location", 0)
    return len(fr) >= 2 and fc and abs(fc.evaluate(fr[-1]) - fc.evaluate(fr[0])) > 2


def solve_travel(s):
    for f, x in ((1, -4.0), (48, 4.0)):
        _key_at("ball", "location", f, x, 0)(s)
    fc = H.fcurve(_ball(s), "location", 0)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'


L_BOUNCE = Lesson(
    "anim_bounce", "Keyframes: A Bouncing Ball", 2,
    """Animation in Blender means setting keyframes - values at moments in time - and letting Blender fill
in between. You'll animate a bouncing ball, refine its timing in the Graph Editor, add squash & stretch and
make it loop forever.""",
    track=TRACK, minutes=15, setup=_setup_ball,
    goals=["Timeline & frames", "Insert keyframes (I)", "Playback", "Graph Editor & F-curves",
           "Handle types", "Squash & stretch", "Cycles modifier"],
    steps=[
        Step("The Timeline", """At the bottom is the Timeline. The blue playhead shows the current frame
(1). Drag it, or use Left/Right arrow keys to step one frame. Start and End set the frame range (1-48 = 2
seconds at 24 fps).

Go to frame 1 now (Shift+Left jumps to the start).""", keys="Left / Right arrows · Shift Left"),
        Step("First keyframe", """Select the ball. Hover over the Location Z field in the Sidebar Item tab (N)
and press I - the field turns yellow: a keyframe at frame 1. (Pressing I over the viewport keys location,
rotation and scale at once.)""",
             chk_first_key, keys="I over a field  ·  I in viewport", solve=_key_at("ball", "location", 1, 3.0, 2)),
        Step("Key the bounce", """Go to frame 12, set Location Z to 0.5 (ball touching the floor) and press I
over the field. Then go to frame 24, set Z back to 3 and key it again. Fields turn green between keys
(animated) and yellow on a key.""",
             chk_bounce_keys, keys="frame 12: Z 0.5, I · frame 24: Z 3, I", solve=solve_bounce),
        Step("Play it", "Press Space to play (and Space again to stop). Set the Timeline End to 24 so it loops "
             "just one bounce.", lambda s: chk_playing(s) or s.scene.frame_end == 24,
             keys="Space  ·  Esc stops and returns", solve=lambda s: setattr(s.scene, "frame_end", 24)),
        Step("Open the Graph Editor", """Hover over the Timeline and press Ctrl+Space to maximise it, then
change its editor type (top-left icon) to Graph Editor. Press Home to frame the curves. The blue Z
location curve is a smooth wave - too floaty for a bounce.""",
             chk_graph, keys="Ctrl Space · editor type > Graph Editor · Home", interactive=True,
             solve=lambda s: _open_graph(s)),
        Step("Sharpen the impact", """In the Graph Editor click the keyframe at frame 12 (the bottom point) and
press V > Vector. The curve now hits the floor with a sharp point - the ball 'bounces' instead of easing.""",
             chk_vector, keys="Click key · V > Vector", menu="Key > Handle Type > Vector",
             solve=solve_vector,
             hint="Only the Z curve? Click 'Z Location' in the channel list on the left, or press Ctrl+Click "
                  "on the key itself."),
        Step("Squash & stretch", """Animate the ball's Scale: at frames 10 and 14 key scale 1, 1, 1 and at frame
12 key 1.3, 1.3, 0.7 (S Z 0.7 + I). The squash on impact gives it weight and cartoon appeal.""",
             chk_squash, keys="frame 12: scale 1.3 1.3 0.7, I", solve=solve_squash),
        Step("Loop it forever", """In the Graph Editor select the Z Location channel and use Channel >
Extrapolation Mode > Make Cyclic (Shift+E). This adds a Cycles modifier: the bounce repeats infinitely.
Set the End frame back to 48 and play.""",
             chk_cyclic, keys="Shift E > Make Cyclic", menu="Channel > Extrapolation Mode > Make Cyclic",
             solve=solve_cyclic),
        Step("Travel across", """Finally key Location X: -4 at frame 1 and 4 at frame 48. Select those keys in
the Graph Editor and press T > Linear so the ball moves at a constant speed while bouncing.""",
             chk_travel, keys="I on X · T > Linear", solve=solve_travel),
    ],
    outro="Timing (when) and spacing (how fast between keys) are the heart of animation - the Graph Editor "
          "is where you control both.",
)


# ---------------------------------------------------------------------------
# 6.2 Constraints & paths: a camera fly-around
# ---------------------------------------------------------------------------

def _setup_fly(s):
    ensure_world(s, (0.05, 0.06, 0.08))
    set_engine(s)
    add_light(s, "Sun", 'SUN', 3, loc=(0, 0, 10), rot=(0.6, 0.2, 0))
    add_mesh(s, "Ground", H.bm_plane, size=30, select=False)
    for i, (x, y, h) in enumerate(((0, 0, 3), (2.5, 1, 1.5), (-2, 2, 2), (1, -2.5, 1))):
        add_mesh(s, f"Tower{i}", H.bm_cube, loc=(x, y, h / 2), scale=(0.6, 0.6, h / 2), select=False)
    cam = add_camera(s, loc=(10, -10, 4), rot=(1.3, 0, 0.8))
    s.bind("cam", cam)


def _cam(s):
    return s.obj("cam")


def _con(ob, type):
    return next((c for c in ob.constraints if c.type == type), None) if ob else None


def chk_empty(s):
    return bool(s.bind("target", new_in_step(s, 'EMPTY')))


def solve_empty(s):
    e = bpy.data.objects.new("Target", None)
    s.scene.collection.objects.link(e)
    e.location = (0, 0, 1.5)
    s.bind("target", e)


def chk_track(s):
    c = _con(_cam(s), 'TRACK_TO')
    return bool(c and c.target == s.obj("target", 'EMPTY'))


def solve_track(s):
    cam = _cam(s)
    c = _con(cam, 'TRACK_TO') or cam.constraints.new('TRACK_TO')
    c.target = s.obj("target", 'EMPTY')
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'


def _snap_target(s):
    t = s.obj("target", 'EMPTY')
    if t:
        s.snap["tloc"] = tuple(t.location)


def chk_target_moved(s):
    t = s.obj("target", 'EMPTY')
    b = s.snap.get("tloc")
    return bool(t and b and (Vector(t.location) - Vector(b)).length > 0.3)


def chk_circle(s):
    o = new_in_step(s, 'CURVE')
    if o and max(o.dimensions) > 6:
        s.bind("path", o)
        return True
    return False


def solve_circle(s):
    op(s, bpy.ops.curve.primitive_bezier_circle_add, radius=1, location=(0, 0, 4))
    o = H.active(s)
    o.scale = (8, 8, 8)
    s.bind("path", o)


def chk_follow(s):
    c = _con(_cam(s), 'FOLLOW_PATH')
    return bool(c and c.target == s.obj("path", 'CURVE'))


def solve_follow(s):
    cam = _cam(s)
    c = _con(cam, 'FOLLOW_PATH') or cam.constraints.new('FOLLOW_PATH')
    c.target = s.obj("path", 'CURVE')
    # Follow Path should be evaluated before Track To
    names = [x.type for x in cam.constraints]
    if names.index('FOLLOW_PATH') > 0:
        cam.constraints.move(names.index('FOLLOW_PATH'), 0)


def chk_cam_zero(s):
    return _cam(s) and Vector(_cam(s).location).length < 0.01


def chk_animated_path(s):
    p = s.obj("path", 'CURVE')
    return bool(p and any(fc.data_path == "eval_time" for fc in H.fcurves(p.data)))


def solve_animate_path(s):
    p = s.obj("path", 'CURVE')
    cu = p.data
    cu.path_duration = 100
    cu.eval_time = 0
    cu.keyframe_insert("eval_time", frame=1)
    cu.eval_time = 100
    cu.keyframe_insert("eval_time", frame=100)


L_PATH = Lesson(
    "anim_constraints", "Constraints: A Camera Fly-Around", 3,
    """Constraints let objects follow rules instead of keyframes: always look at a target, ride along a
path, copy another object's rotation... You'll build a smooth orbiting camera move with just two
constraints and one click.""",
    track=TRACK, minutes=12, setup=_setup_fly,
    goals=["Empties as helpers", "Track To", "Bezier circle paths", "Follow Path & Animate Path",
           "Constraint order"],
    steps=[
        Step("Add a target Empty", """Add Shift+A > Empty > Plain Axes and lift it to the middle of the towers
(G Z 1.5). Empties don't render - they are handles for other things to use.""",
             chk_empty, keys="Shift A > Empty > Plain Axes", solve=solve_empty),
        Step("Track To constraint", """Select the camera. Open the Object Constraint properties (the tab with
two linked squares) > Add Object Constraint > Track To. Set Target to the Empty. Set Track Axis to -Z and
Up to Y (that's how cameras look). The camera now stares at the Empty.""",
             chk_track, menu="Properties > Object Constraints > Add > Track To", solve=solve_track,
             hint="If the camera points the wrong way, check Track Axis = -Z and Up = Y."),
        Step("Move the target", "Select the Empty and move it: the camera keeps it centred. Look through the "
             "camera (Numpad 0) to see.", chk_target_moved, keys="G", enter=_snap_target,
             solve=lambda s: setattr(s.obj("target", 'EMPTY'), "location",
                                     Vector(s.obj("target", 'EMPTY').location) + Vector((0, 0, 0.5)))),
        Step("Add a path", """Shift+A > Curve > Circle (a Bezier circle). Scale it big - S 8 - and lift it to Z 4.
This is the camera's orbit.""",
             chk_circle, keys="Shift A > Curve > Circle · S 8 · G Z 4", solve=solve_circle),
        Step("Follow Path", """Select the camera, Add Object Constraint > Follow Path, Target = the circle.
In the constraint list drag Follow Path ABOVE Track To (constraints, like modifiers, run top to bottom).""",
             chk_follow, menu="Object Constraints > Add > Follow Path", solve=solve_follow),
        Step("Clear the camera's location", """The camera now flies offset from the path by its own location.
Press Alt+G with the camera selected to clear its location - it snaps onto the circle.""",
             chk_cam_zero, keys="Alt G", solve=lambda s: setattr(_cam(s), "location", (0, 0, 0))),
        Step("Animate Path", """In the Follow Path constraint click 'Animate Path'. This keys the curve's
Evaluation Time so the camera travels around it. Press Space to play and Numpad 0 to watch the fly-around.""",
             chk_animated_path, menu="Follow Path > Animate Path", solve=solve_animate_path,
             tip="Path Animation > Frames on the curve's Object Data tab controls how long one lap takes."),
        Step("More constraints to know", """• Copy Location / Rotation / Scale - mirror another object's
transforms
• Child Of - temporary parenting that can be switched on and off (picking things up)
• Limit Distance / Limit Location - keep things in bounds
• Damped Track - a simpler Track To
• Inverse Kinematics - for rigs (next track)"""),
    ],
    outro="Constraints are the backbone of camera rigs and character rigs alike.",
)


LESSONS = [L_BOUNCE, L_PATH]
