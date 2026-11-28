"""Track 8 - Sculpting."""

from ._common import *

TRACK = "Sculpting"


def _head(s):
    return s.obj("head", 'MESH')


def chk_sphere(s):
    o = new_mesh_in_step(s, pred=lambda o: H.counts(o)[0] > 40)
    return bool(s.bind("head", o))


def solve_sphere(s):
    for o in list(H.user_objects(s, 'MESH')):
        if o.name.startswith("Cube"):
            bpy.data.objects.remove(o)
    op(s, bpy.ops.mesh.primitive_uv_sphere_add, location=(0, 0, 1))
    s.bind("head", H.active(s))


def chk_remeshed(s):
    return _head(s) and H.counts(_head(s))[0] > 4000


def solve_remesh(s):
    h = _head(s)
    h.data.remesh_voxel_size = 0.04
    H.set_mode(s, h, 'OBJECT')
    op(s, bpy.ops.object.voxel_remesh)
    H.set_mode(s, h, 'SCULPT')


def _snap_geo(s):
    h = _head(s)
    if h:
        s.snap["hash"] = H.geo_hash(h)
        mn, mx = H.bounds(h, world=False)
        s.snap["miny"] = mn.y
        s.snap["maxz"] = mx.z


def _changed(s):
    h = _head(s)
    return bool(h and "hash" in s.snap and H.geo_hash(h) != s.snap["hash"])


def _displace(s, fn):
    h = _head(s)
    mode = h.mode
    H.set_mode(s, h, 'OBJECT')
    me = h.data
    for v in me.vertices:
        v.co += fn(v.co)
    me.update()
    H.set_mode(s, h, mode if mode != 'EDIT' else 'OBJECT')


def solve_draw(s):
    def f(co):
        # two brow ridges
        d = min((co - Vector((sx * 0.35, -0.85, 0.35))).length for sx in (-1, 1))
        return Vector((0, -1, 0.3)).normalized() * (0.08 * max(0, 1 - d / 0.3))
    _displace(s, f)


def solve_grab(s):
    def f(co):
        d = (co - Vector((0, -1, 0))).length
        return Vector((0, -0.35, 0)) * max(0, 1 - d / 0.45) ** 2
    _displace(s, f)


def solve_smooth_brush(s):
    def f(co):
        return Vector((0, 0, 0.002)) if co.z > 0.9 else Vector()
    _displace(s, f)


def chk_mask(s):
    h = _head(s)
    a = h.data.attributes.get(".sculpt_mask") if h else None
    if a is None:
        return False
    vals = [0.0] * len(a.data)
    a.data.foreach_get("value", vals)
    return max(vals, default=0) > 0.5


def solve_mask(s):
    h = _head(s)
    mode = h.mode
    H.set_mode(s, h, 'OBJECT')
    a = h.data.attributes.get(".sculpt_mask") or h.data.attributes.new(".sculpt_mask", 'FLOAT', 'POINT')
    vals = [1.0 if v.co.z < -0.3 else 0.0 for v in h.data.vertices]
    a.data.foreach_set("value", vals)
    H.set_mode(s, h, 'SCULPT')


def chk_multires(s):
    m = H.mod(_head(s), 'MULTIRES')
    return bool(m and m.total_levels >= 1)


def solve_multires(s):
    h = _head(s)
    H.set_mode(s, h, 'OBJECT')
    m = H.mod(h, 'MULTIRES') or h.modifiers.new("Multires", 'MULTIRES')
    with s.override():
        with bpy.context.temp_override(object=h, active_object=h):
            bpy.ops.object.multires_subdivide(modifier=m.name, mode='CATMULL_CLARK')
    H.set_mode(s, h, 'SCULPT')


L_SCULPT = Lesson(
    "sculpt_basics", "Sculpting Basics", 2,
    """Sculpt Mode treats a mesh like digital clay. You'll give a sphere enough resolution with Voxel
Remesh, then shape it with the main brushes - Draw, Grab and Smooth - using symmetry, masks and finally a
Multiresolution modifier for fine detail.""",
    track=TRACK, minutes=15, setup=default_scene, workspace="Sculpting",
    goals=["Sculpt Mode", "Voxel Remesh", "Symmetry", "Brush radius & strength (F, Shift F)",
           "Draw / Grab / Smooth", "Masking", "Multires"],
    steps=[
        Step("Start with a sphere", "Delete the cube and add a UV Sphere (Shift+A > Mesh > UV Sphere). This "
             "will be a creature's head.", chk_sphere, keys="X · Shift A > UV Sphere", solve=solve_sphere),
        Step("Enter Sculpt Mode", """With the sphere selected switch to Sculpt Mode from the mode dropdown in
the header (or click the 'Sculpting' workspace tab - it switches modes for you).""",
             lambda s: _head(s) and _head(s).mode == 'SCULPT', menu="Header > Mode > Sculpt Mode",
             solve=lambda s: H.set_mode(s, _head(s), 'SCULPT')),
        Step("Give it resolution: Voxel Remesh", """A UV sphere has too few vertices to sculpt. In the header
open the 'Remesh' dropdown, set Voxel Size to 0.04 and click Remesh (shortcut: R to set size by dragging,
Ctrl+R to remesh). The mesh becomes an even grid of tiny quads.""",
             chk_remeshed, keys="R (size) · Ctrl R (remesh)", menu="Header > Remesh > Voxel Size / Remesh",
             solve=solve_remesh,
             hint="Smaller voxel size = more detail but heavier. Statistics overlay shows the vertex count."),
        Step("Turn on X symmetry", "In the header, enable the X button next to the butterfly icon (mirror). "
             "Everything you sculpt on one side happens on the other.",
             lambda s: _head(s) and _head(s).data.use_mirror_x, menu="Header > Symmetry: X",
             solve=lambda s: setattr(_head(s).data, "use_mirror_x", True)),
        Step("Draw brow ridges", """The Draw brush is active by default (or pick it in the toolbar / asset
shelf). Press F and move the mouse to set the brush radius, Shift+F for strength. Paint strokes across the
upper front of the head to build brow ridges. Hold Ctrl while stroking to carve in instead.""",
             _changed, keys="F radius · Shift F strength · Ctrl inverts", enter=_snap_geo, solve=solve_draw),
        Step("Pull out a snout with Grab", """Switch to the Grab brush (G while hovering in Sculpt Mode, or from
the brush list). Make the radius big (F), then click-drag on the front of the head and pull forward toward
-Y (look from the side, Numpad 3).""",
             lambda s: _head(s) and H.bounds(_head(s), world=False)[0].y < s.snap.get("miny", 0) - 0.12,
             keys="G (Grab) · F · drag", enter=_snap_geo, solve=solve_grab),
        Step("Smooth it", """Hold Shift while stroking with any brush to smooth temporarily. Smooth out any lumpy
areas from the grab.""", _changed, keys="Shift + stroke", enter=_snap_geo, solve=solve_smooth_brush),
        Step("Mask an area", """Masks protect parts from sculpting. Pick the Mask brush (M) and paint over the
neck/bottom area - it turns dark. Now sculpting there does nothing. Alt+M clears the mask; Ctrl+I inverts it.""",
             chk_mask, keys="M brush · Alt M clear · Ctrl I invert", solve=solve_mask),
        Step("Multiresolution for detail", """Clear the mask (Alt+M). For fine detail (wrinkles, pores), add a
Multiresolution modifier (wrench tab) and click Subdivide once or twice. You sculpt on the high levels and
can still drop back to the low-res shape.""",
             chk_multires, menu="Add Modifier > Generate > Multiresolution > Subdivide",
             solve=solve_multires,
             tip="Remesh = re-flow the whole surface (blocking out). Multires = layered detail on a fixed base. "
                 "Dyntopo (Ctrl+D) adds detail only where you stroke."),
        Step("Brushes to explore", """• Clay Strips - build up forms fast (the go-to blocking brush)
• Crease - sharp lines and folds
• Inflate - puff areas out
• Snake Hook - pull out horns and tentacles
• Flatten / Scrape - planes and hard areas

Sculpting is a feel thing - spend ten minutes just playing."""),
    ],
    outro="Big shapes first (Remesh + Grab/Clay), detail last (Multires). That order will save you hours.",
)


LESSONS = [L_SCULPT]
