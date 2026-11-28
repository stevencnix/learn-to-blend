"""Track 7 - Rigging."""

from ._common import *
from mathutils import Quaternion

TRACK = "Rigging"


def _tube_bm(bm):
    H.bm_cylinder(bm, radius=0.3, depth=4.0, segments=16)
    edges = [e for e in bm.edges if abs((e.verts[1].co - e.verts[0].co).normalized().z) > 0.99]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=15, use_grid_fill=True)
    bmesh.ops.translate(bm, vec=(0, 0, 2.0), verts=bm.verts)


def _setup_tube(s):
    default_scene(s, cube=False)
    tube = add_mesh(s, "Tube", _tube_bm)
    H.add_mod(tube, 'SUBSURF', levels=1)
    H.shade_smooth(tube)
    H.assign_material(tube, H.new_material("Tube", (0.3, 0.7, 0.4), 0.4))
    s.bind("tube", tube)
    s.scene.cursor.location = (0, 0, 0)


def _arm(s):
    return s.obj("arm", 'ARMATURE')


def _tube(s):
    return s.obj("tube", 'MESH')


def chk_arm(s):
    return bool(s.bind("arm", new_in_step(s, 'ARMATURE')))


def solve_arm(s):
    op(s, bpy.ops.object.armature_add, location=(0, 0, 0))
    s.bind("arm", H.active(s))


def _bones(a):
    return a.data.edit_bones if a.mode == 'EDIT' else a.data.bones


def chk_chain(s):
    a = _arm(s)
    if not a:
        return False
    bs = _bones(a)
    if len(bs) < 3:
        return False
    tops = [(b.tail if a.mode == 'EDIT' else b.tail_local).z for b in bs]
    return max(tops) > 3.4


def solve_chain(s):
    a = _arm(s)
    H.set_mode(s, a, 'EDIT')
    eb = a.data.edit_bones
    b0 = eb[0]
    b0.head, b0.tail = (0, 0, 0), (0, 0, 1.33)
    prev = b0
    for i, z in enumerate((2.66, 4.0)):
        b = eb.new(f"Bone.{i + 1:03d}")
        b.head, b.tail = prev.tail, (0, 0, z)
        b.parent = prev
        b.use_connect = True
        prev = b


def chk_auto_weights(s):
    t, a = _tube(s), _arm(s)
    if not t or not a:
        return False
    m = H.mod(t, 'ARMATURE')
    return bool(m and m.object == a and len(t.vertex_groups) >= 3)


def solve_auto_weights(s):
    t, a = _tube(s), _arm(s)
    H.set_mode(s, a, 'OBJECT')
    H.make_active(s, t)
    a.select_set(True)
    s.view_layer.objects.active = a
    op(s, bpy.ops.object.parent_set, type='ARMATURE_AUTO')


def _pose_angle(a):
    if not a or not a.pose:
        return 0
    return max((pb.matrix_basis.to_quaternion().angle for pb in a.pose.bones), default=0)


def solve_pose(s):
    a = _arm(s)
    H.set_mode(s, a, 'POSE')
    pb = a.pose.bones[1]
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(45))


def chk_ik(s):
    a = _arm(s)
    if not a or not a.pose:
        return False
    for pb in a.pose.bones:
        for c in pb.constraints:
            if c.type == 'IK' and c.target is not None:
                return True
    return False


def solve_ik(s):
    a = _arm(s)
    H.set_mode(s, a, 'OBJECT')
    e = bpy.data.objects.new("IK Target", None)
    s.scene.collection.objects.link(e)
    e.location = (1.5, 0, 3.2)
    e.empty_display_type = 'SPHERE'
    e.empty_display_size = 0.3
    pb = a.pose.bones[-1]
    c = next((c for c in pb.constraints if c.type == 'IK'), None) or pb.constraints.new('IK')
    c.target = e
    c.chain_count = 3
    H.set_mode(s, a, 'POSE')


L_RIG = Lesson(
    "rig_tube", "Armatures: Rig a Bendy Tube", 3,
    """An armature is a skeleton of bones that deforms a mesh. You'll build a three-bone chain inside a
tube, bind the mesh with automatic weights, pose it, add Inverse Kinematics and look at the weights that
make it bend.""",
    track=TRACK, minutes=15, setup=_setup_tube,
    goals=["Add an armature", "Extrude bones (E)", "Bones In Front", "Parent with Automatic Weights",
           "Pose Mode", "Inverse Kinematics", "Weight Paint Mode"],
    steps=[
        Step("Add an armature", """Make sure the 3D cursor is at the origin (Shift+C) - the bottom of the tube.
Shift+A > Armature. A single bone appears inside the tube. Press Alt+Z (X-ray) or Numpad 1 to see it.""",
             chk_arm, keys="Shift A > Armature", solve=solve_arm),
        Step("Build a bone chain", """With the armature selected Tab into Edit Mode. Click the bone's tip (the
small ball at the top) and press G Z to slide it to about Z 1.33. Then press E, Z, 1.33 to extrude a
connected bone - and again, to reach the top of the tube (Z 4). Three bones in a chain.""",
             chk_chain, keys="Tab · click tip · G Z · E Z 1.33 (twice)", solve=solve_chain),
        Step("Bones in front", """Tab out. In the Armature properties (running-figure tab) > Viewport Display
tick 'In Front' so the bones are always visible through the mesh.""",
             lambda s: _arm(s) and _arm(s).show_in_front and _arm(s).mode == 'OBJECT',
             menu="Properties > Object Data (armature) > Viewport Display > In Front",
             solve=lambda s: (setattr(_arm(s), "show_in_front", True), H.set_mode(s, _arm(s), 'OBJECT'))),
        Step("Bind with automatic weights", """In Object Mode click the tube, then Shift+click the armature (the
armature must be active - selected last). Ctrl+P > With Automatic Weights. Blender creates a vertex group
per bone and an Armature modifier on the tube.""",
             chk_auto_weights, keys="Click tube · Shift Click bones · Ctrl P > With Automatic Weights",
             solve=solve_auto_weights),
        Step("Enter Pose Mode", "Select just the armature and press Ctrl+Tab (or pick Pose Mode in the mode "
             "dropdown). Bones turn blue-ish when selected in Pose Mode.",
             lambda s: _arm(s) and _arm(s).mode == 'POSE', keys="Ctrl Tab",
             solve=lambda s: H.set_mode(s, _arm(s), 'POSE')),
        Step("Pose it", "Click the middle bone and rotate it: R X 45. The tube bends smoothly. Try the top bone "
             "too. Alt+R resets a bone's rotation.",
             lambda s: _pose_angle(_arm(s)) > math.radians(20), keys="Click bone · R X 45 · Alt R resets",
             solve=solve_pose),
        Step("Add Inverse Kinematics", """Rotating bones one by one is Forward Kinematics. IK is the reverse:
move the end and the chain follows. Tab to Object Mode, add an Empty near the top of the tube, then select
the armature, go back to Pose Mode, select the TOP bone and in the Bone Constraint tab (bone + link icon)
add Inverse Kinematics with Target = the Empty and Chain Length 3. Move the Empty and watch the tube follow.""",
             chk_ik, menu="Properties > Bone Constraints > Add > Inverse Kinematics", solve=solve_ik),
        Step("See the weights", """Click the tube (in Object Mode) and switch the mode to Weight Paint. Pick a
vertex group in the Object Data tab > Vertex Groups: red = fully follows that bone, blue = not at all.
You can paint weights here with the brush to fix bad deformations.""",
             lambda s: _tube(s) and _tube(s).mode == 'WEIGHT_PAINT',
             menu="Mode dropdown > Weight Paint", solve=lambda s: H.set_mode(s, _tube(s), 'WEIGHT_PAINT')),
        Step("Rigging essentials", """• Name bones clearly (e.g. upper_arm.L) - .L/.R suffixes let Blender
mirror poses and weights
• Rest Position (Armature tab) shows the unposed mesh
• Shift+Ctrl+C adds constraints in Pose Mode
• The free Rigify add-on generates full human/animal rigs from a meta-rig"""),
    ],
    outro="You've rigged and posed your first deforming mesh. Every character rig is this, multiplied.",
)


LESSONS = [L_RIG]
