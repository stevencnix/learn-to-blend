"""Bonus detail chapters for the Year 3 projects.

Natural World 7-8 (detailed trees; rocks & grass) and City Block 7-8 (facade detail; street life). They are
new chapters of the existing projects (same scene, same checkpoints), but registered last so that every
earlier lesson code stays the same. Everything is original and built by code, including the leaf texture.
"""

import random

import numpy as np
from mathutils import Matrix

from ._common import *
from .p01_subway import ensure_coll, in_coll, _find_coll
from . import d_detail as D
from . import p02_nature as N
from . import p03_city as C


# ===========================================================================
# Nature 7 - Detailed trees
# ===========================================================================

LAB = (40.0, -8.0, 0.0)     # where the detailed trees are built, off the terrain


def tree_skeleton(seed=1, height=6.0):
    """A branching tree as (verts [(co, radius)], edges). Deterministic for a seed."""
    rnd = random.Random(seed)
    verts, edges = [], []

    def add(co, r, parent=None):
        verts.append((Vector(co), r))
        i = len(verts) - 1
        if parent is not None:
            edges.append((parent, i))
        return i

    # trunk with a gentle wander
    trunk = [add((0, 0, 0), 0.24)]
    co = Vector((0, 0, 0))
    n = 7
    for k in range(1, n + 1):
        co = co + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), height / n))
        trunk.append(add(co, 0.24 * (1 - k / (n + 2)) + 0.025, trunk[-1]))

    def branch(start, direction, length, radius, depth):
        idx = start
        p = verts[start][0].copy()
        segs = 3 if depth == 0 else 2
        for k in range(segs):
            direction = (direction + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25),
                                             rnd.uniform(-0.05, 0.15)))).normalized()
            p = p + direction * (length / segs)
            r = max(0.02, radius * (1 - (k + 1) / (segs + 1)))
            idx = add(p, r, idx)
            if depth == 0 and k >= 1:
                for _ in range(2):
                    d = (direction + Vector((rnd.uniform(-0.9, 0.9), rnd.uniform(-0.9, 0.9), 0.25))).normalized()
                    branch(idx, d, length * 0.55, r * 0.7, 1)
        return idx

    for k in range(3, n):
        for _ in range(2 if k < n - 1 else 3):
            a = rnd.uniform(0, math.tau)
            d = Vector((math.cos(a), math.sin(a), rnd.uniform(0.15, 0.55))).normalized()
            branch(trunk[k], d, rnd.uniform(2.2, 3.2) * (1.15 - k / (n * 1.6)), verts[trunk[k]][1] * 0.6, 0)
    return verts, edges


def make_tree_mesh(name, seed):
    verts, edges = tree_skeleton(seed)
    me = bpy.data.meshes.new(name)
    me.from_pydata([v for v, _ in verts], edges, [])
    me.update()
    return me, [r for _, r in verts]


def _leaf_pixels(n=512, seed=3):
    """A cluster of leaves on a transparent card (RGBA), drawn by code."""
    rnd = random.Random(seed)
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n
    img = np.zeros((n, n, 4), np.float32)
    for _ in range(9):
        cx, cy = rnd.uniform(0.25, 0.75), rnd.uniform(0.25, 0.75)
        ang = rnd.uniform(0, math.tau)
        L, W = rnd.uniform(0.18, 0.26), rnd.uniform(0.07, 0.1)
        dx, dy = x - cx, y - cy
        u = dx * math.cos(ang) + dy * math.sin(ang)
        v = -dx * math.sin(ang) + dy * math.cos(ang)
        t = (u / L + 1) / 2                                  # 0 at stem, 1 at tip
        width = W * np.sin(np.clip(t, 0, 1) * math.pi) ** 0.8
        inside = (t > 0) & (t < 1) & (np.abs(v) < width)
        shade = 0.75 + 0.25 * rnd.random()
        g = np.array([0.08, 0.2, 0.04]) * shade
        col = g[None, None, :] + np.array([0.05, 0.08, 0.0])[None, None, :] * \
            (1 - np.abs(v) / (width + 1e-6))[..., None]
        vein = inside & (np.abs(v) < 0.004)
        img[inside, :3] = col[inside]
        img[vein, :3] = (0.14, 0.24, 0.08)
        img[inside, 3] = 1.0
    return img


def leaf_material():
    m = bpy.data.materials.get("Leaf Cluster")
    if m:
        return m
    img = bpy.data.images.get("LTB Leaf Cluster") or bpy.data.images.new("LTB Leaf Cluster", 512, 512, alpha=True)
    img.pixels.foreach_set(_leaf_pixels().ravel())
    img.pack()
    m = H.new_material("Leaf Cluster", (0.1, 0.25, 0.05), 0.55)
    t = m.node_tree
    p = H.principled(m)
    tex = H.node(t, 'ShaderNodeTexImage', (-500, 200))
    tex.image = img
    t.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    t.links.new(tex.outputs["Alpha"], p.inputs["Alpha"])
    p.inputs["Subsurface Weight"].default_value = 0.15
    return m


def bark_material():
    m = bpy.data.materials.get("Bark Detailed")
    if m:
        return m
    m = H.new_material("Bark Detailed", (0.07, 0.05, 0.035), 0.85)
    t = m.node_tree
    p = H.principled(m)
    tc = H.node(t, 'ShaderNodeTexCoord', (-1000, 0))
    mp = H.node(t, 'ShaderNodeMapping', (-800, 0))
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.2)          # stretched along the trunk
    nz = H.node(t, 'ShaderNodeTexNoise', (-600, 0))
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 10.0
    bump = H.node(t, 'ShaderNodeBump', (-300, -150))
    bump.inputs["Strength"].default_value = 0.6
    t.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    t.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def leaf_card(s, coll):
    o = bpy.data.objects.get("Leaf Card")
    if o and o.name in s.scene.objects:
        return o
    me = bpy.data.meshes.new("Leaf Card")
    bm = bmesh.new()
    H.bm_plane(bm, size=0.6)
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for i, li in enumerate(poly.loop_indices):
            me.uv_layers[0].data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    o = bpy.data.objects.new("Leaf Card", me)
    o.location = (LAB[0] - 4, LAB[1], 0)
    coll.objects.link(o)
    me.materials.append(leaf_material())
    return o


def add_leaves(s, tree, card):
    t = D.new_gn(tree, "Leaves")
    gi, go = D._gio(t)
    d = H.node(t, 'GeometryNodeDistributePointsOnFaces', (-500, 100))
    H.sock_in(d, "Density").default_value = 30.0
    pos = H.node(t, 'GeometryNodeInputPosition', (-1000, 300))
    sep = H.node(t, 'ShaderNodeSeparateXYZ', (-850, 300))
    cmp = H.node(t, 'FunctionNodeCompare', (-650, 300))
    cmp.data_type, cmp.operation = 'FLOAT', 'GREATER_THAN'
    H.sock_in(cmp, "B").default_value = 2.6
    info = H.node(t, 'GeometryNodeObjectInfo', (-500, -250))
    info.inputs["Object"].default_value = card
    info.inputs["As Instance"].default_value = True
    iop = H.node(t, 'GeometryNodeInstanceOnPoints', (-150, 100))
    rr = H.node(t, 'FunctionNodeRandomValue', (-450, -450), "rot")
    rr.data_type = 'FLOAT_VECTOR'
    H.sock_in(rr, "Max").default_value = (math.tau, math.tau, math.tau)
    rs = H.node(t, 'FunctionNodeRandomValue', (-450, -650), "scale")
    rs.data_type = 'FLOAT'
    H.sock_in(rs, "Min").default_value, H.sock_in(rs, "Max").default_value = 0.7, 1.4
    j = H.node(t, 'GeometryNodeJoinGeometry', (300, 0))
    t.links.new(gi.outputs[0], d.inputs["Mesh"])
    t.links.new(pos.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs["Z"], H.sock_in(cmp, "A"))
    t.links.new(cmp.outputs[0], d.inputs["Selection"])
    t.links.new(d.outputs["Points"], iop.inputs["Points"])
    t.links.new(info.outputs["Geometry"], iop.inputs["Instance"])
    t.links.new(H.sock_out(rr), iop.inputs["Rotation"])
    t.links.new(H.sock_out(rs), iop.inputs["Scale"])
    for l in list(j.inputs[0].links):
        t.links.remove(l)
    t.links.new(iop.outputs[0], j.inputs[0])
    t.links.new(gi.outputs[0], j.inputs[0])
    t.links.new(j.outputs[0], go.inputs[0])


def build_tree(s, name, seed, loc, coll, stage=4):
    me, radii = make_tree_mesh(name, seed)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    coll.objects.link(o)
    o.modifiers.new("Skin", 'SKIN')
    data = me.skin_vertices[0].data
    for d, r in zip(data, radii):
        d.radius = (r, r) if stage >= 2 else (0.25, 0.25)
    if stage >= 2:
        sub = o.modifiers.new("Subdivision", 'SUBSURF')
        sub.levels = sub.render_levels = 1
        H.shade_smooth(o)
        me.materials.append(bark_material())
    if stage >= 3:
        add_leaves(s, o, leaf_card(s, coll))
    return o


def _detailed_trees(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if H.mod(o, 'SKIN') and not o.name.startswith(("Crew", "Person", "Body")):
            mn, mx = H.bounds(o)
            if 3.5 <= mx.z - mn.z <= 10 and sum(1 for v in o.data.vertices) >= 20:
                out.append(o)
    return out


def _tips(o):
    n = {}
    for e in o.data.edges:
        for v in e.vertices:
            n[v] = n.get(v, 0) + 1
    return sum(1 for c in n.values() if c == 1)


def chk_skeleton(s):
    for o in _detailed_trees(s):
        if _tips(o) >= 6:
            s.bind("dtree", o)
            return True
    return False


def solve_skeleton(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Tree Lab")
    o = build_tree(s, "Oak", 7, LAB, coll, stage=1)
    s.bind("dtree", o)


def _dtree(s):
    return s.obj("dtree", 'MESH')


def chk_bark(s):
    o = _dtree(s)
    if not o or not o.data.skin_vertices or not H.mod(o, 'SUBSURF'):
        return False
    rs = [d.radius[0] for d in o.data.skin_vertices[0].data]
    p = H.principled(H.material(o))
    return max(rs) / max(min(rs), 1e-4) > 4 and bool(p and p.inputs["Normal"].is_linked)


def solve_bark(s):
    o = _dtree(s)
    H.set_mode(s, o, 'OBJECT')
    _, radii = tree_skeleton(7) if len(o.data.vertices) == len(tree_skeleton(7)[0]) else (None, None)
    data = o.data.skin_vertices[0].data
    if radii:
        for d, (_, r) in zip(data, tree_skeleton(7)[0]):
            d.radius = (r, r)
    else:
        top = max(v.co.z for v in o.data.vertices) or 1
        for d, v in zip(data, o.data.vertices):
            r = max(0.02, 0.3 * (1 - v.co.z / top) ** 1.5)
            d.radius = (r, r)
    sub = H.mod(o, 'SUBSURF') or o.modifiers.new("Subdivision", 'SUBSURF')
    sub.levels = sub.render_levels = 1
    H.shade_smooth(o)
    H.assign_material(o, bark_material())


def chk_leaves(s):
    o = _dtree(s)
    m = H.mod(o, 'NODES') if o else None
    t = m.node_group if m else None
    if not t:
        return False
    iop = H.first(H.nodes_of(t, 'GeometryNodeInstanceOnPoints'))
    if not iop:
        return False
    for n in H.upstream_nodes(iop.inputs["Instance"]):
        if n.bl_idname == 'GeometryNodeObjectInfo' and n.inputs["Object"].default_value:
            card = n.inputs["Object"].default_value
            p = H.principled(H.material(card))
            if p and p.inputs["Alpha"].is_linked:
                return True
    return False


def solve_leaves(s):
    o = _dtree(s)
    add_leaves(s, o, leaf_card(s, _find_coll(s, "Tree Lab") or ensure_coll(s, "Tree Lab", activate=False)))


def chk_planted(s):
    trees = [o for o in H.user_objects(s, 'MESH') if in_coll(o, "Trees")]
    return bool(trees) and all(H.mod(o, 'SKIN') for o in trees) and len(trees) >= 2


def solve_planted(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    trees_coll = _find_coll(s, "Trees")
    lab = _find_coll(s, "Tree Lab")
    for o in [o for o in trees_coll.objects if not H.mod(o, 'SKIN')]:
        bpy.data.objects.remove(o, do_unlink=True)
    first = _dtree(s)
    if first and first.name not in trees_coll.objects:
        for c in list(first.users_collection):
            c.objects.unlink(first)
        trees_coll.objects.link(first)
        first.location = (N.TREE_SPOT[0], N.TREE_SPOT[1], 0)
    if len([o for o in trees_coll.objects if H.mod(o, 'SKIN')]) < 2:
        build_tree(s, "Ash", 21, (N.TREE_SPOT[0], N.TREE_SPOT[1] + 8, 0), trees_coll)
    if lab:
        lc = H.layer_collection(s.view_layer, "Tree Lab")
        if lc:
            lc.exclude = True


L_TREES = Lesson(
    "nature_7_trees", "Nature 7 · Detailed Trees", 5,
    """Bonus chapter. The low-poly forest was a good start, but real trees branch, taper and carry thousands
of leaves. You'll grow a tree from a branching skeleton with the Skin modifier (like the human base mesh in
L75), give it tapering limbs and textured bark, cover it in leaf-cluster cards with Geometry Nodes, and
swap it into the forest. Every tree in the valley updates.""",
    track=N.TRACK, project=N.PROJECT, chapter=7, minutes=35,
    goals=["Branching skeletons with the Skin modifier", "Tapering skin radii", "Stretched-noise bark",
           "Leaf cards with alpha", "Scattering leaves on branches", "Swapping assets in a scatter"],
    steps=[
        Step("A branching skeleton", """Make a collection "Tree Lab" (active) and work beside the terrain at X 40,
Y -8. Start a single vertex (a Plane merged to its centre, as in L75) and extrude a slightly wandering trunk
about 6 m tall (E Z, a little sideways each time). From vertices along the upper trunk extrude branches
outwards and upwards, and from those, smaller twigs. Aim for at least 6 branch tips. Add a Skin modifier.""",
             chk_skeleton, keys="Single vertex · E (trunk) · E from trunk verts (branches) · Skin modifier",
             solve=solve_skeleton, mode='OBJECT',
             hint="Irregular is good: no two branches at the same angle or length. Look at a real tree for reference."),
        Step("Taper and bark", """In Edit Mode use Ctrl+A to size the joints: about 0.3 m at the base of the trunk,
thinning to 2-3 cm at the twig tips. Add a Subdivision Surface (Level 1) and Shade Smooth. Give it a "Bark"
material: dark brown, Roughness 0.85, with a Noise Texture (Detail 10) mapped with Mapping Scale (6, 6,
1.2), stretched along the trunk, into a Bump node → Normal.""",
             chk_bark, keys="Ctrl A on joints · Subdivision 1 · bark: Noise (stretched) → Bump",
             solve=solve_bark),
        Step("Leaves", """Leaves are cards: a 60 cm plane with a picture of a leaf cluster and a transparent
background. Show Me makes the "Leaf Card" with a leaf texture drawn for this course (Alpha → the BSDF's
Alpha). Then on the tree add Geometry Nodes: Distribute Points on Faces (Density 30), only above 2.6 m
(Position → Separate Z → Compare), Instance on Points with Object Info (Leaf Card, As Instance), random
Rotation (Vector, 0-6.283) and random Scale (0.7-1.4), joined with the tree.""",
             chk_leaves, solve=solve_leaves,
             tip="For your own leaf cards, photograph leaves on a white sheet (or use CC0 textures, see CREDITS.md)."),
        Step("Plant the new forest", """Delete the two low-poly trees from the Trees collection and move your detailed
tree into it (M > Trees), at X 40, Y 0. Make a second, different tree (duplicate and reshape some branches,
or Show Me) so the forest has variety. The Geometry Nodes forest from chapter 4 now scatters detailed trees
over the valley. Exclude the Tree Lab collection.""",
             chk_planted, keys="Delete old trees · M > Trees · Shift D + reshape · exclude Tree Lab",
             solve=solve_planted, mode='OBJECT',
             hint="Rendering hundreds of leafy trees is slower. Lower the leaf density, or the forest density, if needed."),
    ],
    outro="A valley of branching, leafy trees, from one skeleton technique and a scatter you already had.",
)


# ===========================================================================
# Nature 8 - Rocks & grass
# ===========================================================================

def rock_material():
    m = bpy.data.materials.get("Rock Detailed")
    if m:
        return m
    m = H.new_material("Rock Detailed", (0.3, 0.28, 0.26), 0.8)
    t = m.node_tree
    p = H.principled(m)
    nz = H.node(t, 'ShaderNodeTexNoise', (-700, 100))
    nz.inputs["Scale"].default_value = 4.0
    nz.inputs["Detail"].default_value = 12.0
    ramp = H.node(t, 'ShaderNodeValToRGB', (-450, 200))
    el = ramp.color_ramp.elements
    el[0].color, el[-1].color = (0.05, 0.045, 0.04, 1), (0.2, 0.19, 0.17, 1)
    bump = H.node(t, 'ShaderNodeBump', (-300, -150))
    bump.inputs["Strength"].default_value = 0.5
    t.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    t.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def build_rock(s, name, loc, scale_v, coll):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.6)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.scale = (1.0, 0.85, 0.65)
    coll.objects.link(o)
    v = bpy.data.textures.new(name + " Voronoi", 'VORONOI')
    v.noise_scale = scale_v
    d1 = o.modifiers.new("Chunks", 'DISPLACE')
    d1.texture, d1.strength, d1.mid_level = v, 0.35, 0.6
    c = bpy.data.textures.new(name + " Clouds", 'CLOUDS')
    c.noise_scale = 0.12
    d2 = o.modifiers.new("Grain", 'DISPLACE')
    d2.texture, d2.strength = c, 0.06
    H.shade_smooth(o)
    me.materials.append(rock_material())
    return o


def _rocks(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        ds = [m for m in o.modifiers if m.type == 'DISPLACE' and m.texture]
        if len(ds) >= 2 and any(m.texture.type == 'VORONOI' for m in ds) and in_coll(o, "Rocks"):
            out.append(o)
    return out


def chk_rocks(s):
    return len(_rocks(s)) >= 3


def solve_rocks(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Rocks")
    for i, sc in enumerate((0.45, 0.6, 0.8)):
        build_rock(s, f"Rock {i + 1}", (LAB[0] + i * 2.0, LAB[1] - 6, 0.3), sc, coll)


def _extra_iop(s, coll_name=None, obj_pred=None):
    t = N._gtn(s)
    if not t:
        return None
    _, go = N._io(t)
    for iop in H.nodes_of(t, 'GeometryNodeInstanceOnPoints'):
        if iop not in H.upstream_nodes(go.inputs[0]):
            continue
        for n in H.upstream_nodes(iop.inputs["Instance"]):
            if coll_name and n.bl_idname == 'GeometryNodeCollectionInfo':
                c = n.inputs["Collection"].default_value
                if c and c.name.lower().startswith(coll_name.lower()):
                    return iop
            if obj_pred and n.bl_idname == 'GeometryNodeObjectInfo':
                ob = n.inputs["Object"].default_value
                if ob and obj_pred(ob):
                    return iop
    return None


def chk_rock_scatter(s):
    return _extra_iop(s, coll_name="Rocks") is not None


def _add_layer(t, key, instance_socket_fn, density, dist_min=None, selection=None, scale=(0.6, 1.4), yz_only=False,
               y=0):
    """Another scatter layer joined into the forest group: Distribute → Instance on Points → Join."""
    gi, go = N._io(t)
    j = next(l.from_node for l in go.inputs[0].links)
    d = H.node(t, 'GeometryNodeDistributePointsOnFaces', (-500, y), key + " dist")
    if dist_min:
        d.distribute_method = 'POISSON'
        H.sock_in(d, "Distance Min").default_value = dist_min
        H.sock_in(d, "Density Max").default_value = density
    else:
        H.sock_in(d, "Density").default_value = density
    H.sock_in(d, "Seed").default_value = 7
    iop = H.node(t, 'GeometryNodeInstanceOnPoints', (-150, y), key + " iop")
    rr = H.node(t, 'FunctionNodeRandomValue', (-450, y - 250), key + " rot")
    rr.data_type = 'FLOAT_VECTOR'
    H.sock_in(rr, "Max").default_value = (0.25, 0.25, math.tau) if yz_only else (math.tau, math.tau, math.tau)
    if yz_only:
        H.sock_in(rr, "Min").default_value = (-0.25, -0.25, 0)
    rs = H.node(t, 'FunctionNodeRandomValue', (-450, y - 450), key + " scale")
    rs.data_type = 'FLOAT'
    H.sock_in(rs, "Min").default_value, H.sock_in(rs, "Max").default_value = scale
    t.links.new(gi.outputs[0], d.inputs["Mesh"])
    if selection is not None:
        t.links.new(selection, d.inputs["Selection"])
    t.links.new(d.outputs["Points"], iop.inputs["Points"])
    t.links.new(instance_socket_fn(t), iop.inputs["Instance"])
    t.links.new(H.sock_out(rr), iop.inputs["Rotation"])
    t.links.new(H.sock_out(rs), iop.inputs["Scale"])
    t.links.new(iop.outputs[0], j.inputs[0])


def solve_rock_scatter(s):
    t = N._gtn(s)
    rocks = _find_coll(s, "Rocks")

    def inst(t):
        ci = H.node(t, 'GeometryNodeCollectionInfo', (-500, -1200), "rocks info")
        ci.inputs["Collection"].default_value = rocks
        ci.inputs["Separate Children"].default_value = True
        ci.inputs["Reset Children"].default_value = True
        return ci.outputs[0]
    sel = None
    for n in t.nodes:
        if n.bl_idname == 'FunctionNodeBooleanMath' and n.get("ltb") == "and2":
            sel = n.outputs[0]
    _add_layer(t, "rocks", inst, density=0.05, dist_min=4.0, selection=sel, scale=(0.4, 1.6), y=-1000)
    iop = next(n for n in t.nodes if n.get("ltb") == "rocks iop")
    iop.inputs["Pick Instance"].default_value = True
    lc = H.layer_collection(s.view_layer, "Rocks")
    if lc:
        lc.exclude = True


def grass_clump_bm(bm, blades=14, seed=5):
    rnd = random.Random(seed)
    for _ in range(blades):
        a = rnd.uniform(0, math.tau)
        r = rnd.uniform(0, 0.06)
        base = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        h = rnd.uniform(0.25, 0.5)
        lean = Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(0.05, 0.18)
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.012
        pts = []
        for k in range(4):
            f = k / 3
            c = base + lean * f * f + Vector((0, 0, h * f))
            w = 1 - f * 0.95
            pts.append((c - side * w, c + side * w))
        vs = [(bm.verts.new(p[0]), bm.verts.new(p[1])) for p in pts]
        for k in range(3):
            bm.faces.new((vs[k][0], vs[k][1], vs[k + 1][1], vs[k + 1][0]))


def grass_material():
    m = bpy.data.materials.get("Grass Blades")
    if m:
        return m
    m = H.new_material("Grass Blades", (0.08, 0.2, 0.04), 0.5)
    t = m.node_tree
    p = H.principled(m)
    sep = H.node(t, 'ShaderNodeSeparateXYZ', (-600, 100))
    ramp = H.node(t, 'ShaderNodeValToRGB', (-400, 100))
    el = ramp.color_ramp.elements
    el[0].color, el[-1].color = (0.03, 0.08, 0.02, 1), (0.16, 0.28, 0.06, 1)
    el[-1].position = 0.4
    tc = H.node(t, 'ShaderNodeTexCoord', (-1000, 100))
    t.links.new(tc.outputs["Object"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Subsurface Weight"].default_value = 0.1
    return m


def _is_grass(o):
    mn, mx = H.bounds(o)
    return o.type == 'MESH' and 0.15 <= mx.z - mn.z <= 0.8 and len(o.data.polygons) >= 10 and \
        max(mx.x - mn.x, mx.y - mn.y) < 0.8


def chk_grass(s):
    return _extra_iop(s, obj_pred=_is_grass) is not None


def solve_grass(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = _find_coll(s, "Rocks") or ensure_coll(s, "Rocks", activate=False)
    g = bpy.data.objects.get("Grass Clump")
    if g is None:
        me = bpy.data.meshes.new("Grass Clump")
        bm = bmesh.new()
        grass_clump_bm(bm)
        bm.to_mesh(me)
        bm.free()
        g = bpy.data.objects.new("Grass Clump", me)
        g.location = (LAB[0] + 8, LAB[1] - 6, 0)
        coll.objects.link(g)
        me.materials.append(grass_material())
    t = N._gtn(s)
    sel = None
    for n in t.nodes:
        if n.bl_idname == 'FunctionNodeBooleanMath' and n.get("ltb") == "and2":
            sel = n.outputs[0]
    if sel is None:
        b = next((n for n in H.nodes_of(t, 'FunctionNodeBooleanMath')), None)
        sel = b.outputs[0] if b else None

    def inst(t):
        info = H.node(t, 'GeometryNodeObjectInfo', (-500, -2000), "grass info")
        info.inputs["Object"].default_value = g
        info.inputs["As Instance"].default_value = True
        return info.outputs["Geometry"]
    _add_layer(t, "grass", inst, density=10.0, selection=sel, scale=(0.6, 1.5), yz_only=True, y=-1800)


L_GROUND_DETAIL = Lesson(
    "nature_8_ground", "Nature 8 · Rocks & Grass", 4,
    """Bonus chapter. Close to the camera, bare ground gives the scale away. You'll model rocks with layered
displacement (big Voronoi chunks plus fine Clouds grain), scatter them with Poisson spacing, and cover the
meadows in grass. Each tuft is a handful of modelled blades, instanced tens of thousands of times with the
same masks as the forest.""",
    track=N.TRACK, project=N.PROJECT, chapter=8, minutes=30,
    goals=["Stacked Displace modifiers", "Voronoi for rocky chunks", "Scatter layers in one node tree",
           "Modelling a grass tuft", "Re-using masks", "Instancing at scale"],
    steps=[
        Step("Three rocks", """Make a "Rocks" collection (active). Add an Icosphere (Subdivisions 4, Radius 0.6),
squash it (S Z 0.65), Shade Smooth, and add two Displace modifiers: the first with a Voronoi texture
(Size about 0.5, Strength 0.35, Midlevel 0.6) for big flat-faced chunks, the second with Clouds (Size 0.12,
Strength 0.06) for grain. Give it a rock material with Noise colour and bump. Make three, each with a
different Voronoi Size.""",
             chk_rocks, keys="Icosphere (4) · S Z 0.65 · Displace (Voronoi) · Displace (Clouds) · Shift D ×2",
             solve=solve_rocks, mode='OBJECT'),
        Step("Scatter the rocks", """In the terrain's Forest node tree add a second layer: another Distribute Points on
Faces (Poisson, Distance Min 4 m, Density Max 0.05) from the Group Input, Instance on Points with Collection
Info (Rocks, Separate Children, Reset Children, Pick Instance), random rotation and scale (0.4-1.6), using
the forest's Selection so rocks stay in the valley,
and plug it into the existing Join Geometry. Exclude the Rocks collection.""",
             chk_rock_scatter, solve=solve_rock_scatter,
             tip="Big rocks half-buried look natural. Lower the instances a little with Translate Instances."),
        Step("Grass", """Model a grass tuft: 12-15 thin blades, each a narrow strip of 3 quads that tapers to a
point and leans outward (Show Me builds one). Give it a material darker at the roots and lighter at the
tips (Texture Coordinate Object Z → Color Ramp). Add a third layer to the forest tree: Distribute
(Density 10) using the same Selection as the trees (slope, water, tree line) → Instance on Points (Object
Info: the tuft) with random Z rotation and scale → Join. Look at the meadow from the camera.""",
             chk_grass, solve=solve_grass,
             hint="Start with Density 2 while you work. Raise it for the final render."),
    ],
    outro="Rocks, grass, leafy trees, a lake and mountains: a detailed, believable valley.",
)


# ===========================================================================
# City 7 - Facade detail
# ===========================================================================

def _module(s):
    return C._module(s)


def chk_kit_shown(s):
    lc = H.layer_collection(s.view_layer, "Kit")
    return bool(lc and not lc.exclude)


def solve_kit_shown(s):
    H.layer_collection(s.view_layer, "Kit").exclude = False


def frame_material():
    return bpy.data.materials.get("Window Frame") or H.new_material("Window Frame", (0.75, 0.74, 0.7), 0.4)


def chk_frames(s):
    o = _module(s)
    if not o or o.mode != 'OBJECT' or len(o.material_slots) < 3:
        return False
    fi = next((i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith("Window Frame")),
              None)
    return fi is not None and sum(1 for p in o.data.polygons if p.material_index == fi) >= 16


def add_frames(o):
    if not any(sl.material and sl.material.name.startswith("Window Frame") for sl in o.material_slots):
        o.data.materials.append(frame_material())
    fi = next(i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith("Window Frame"))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    glass = [f for f in bm.faces if f.material_index == 1 and abs(f.normal.y) > 0.9]
    res = bmesh.ops.inset_individual(bm, faces=glass, thickness=0.07, depth=0.0)
    for f in res["faces"]:
        f.material_index = fi
    for f in glass:
        n = f.normal.copy()
        for v in f.verts:
            v.co -= n * 0.04
    # mullion: a thin vertical bar across each window
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def solve_frames(s):
    o = _module(s)
    H.set_mode(s, o, 'OBJECT')
    add_frames(o)


def _cornice_ok(o):
    mn, mx = H.bounds(o, world=False)
    return (mx.x - mn.x) >= 10.2 and (mx.y - mn.y) >= 8.2


def chk_cornice(s):
    o = _module(s)
    return bool(o and o.mode == 'OBJECT' and _cornice_ok(o))


def add_cornice(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(10.35, 8.35, 0.16), verts=r["verts"])
    bmesh.ops.translate(bm, vec=(0, 0, C.FLOOR_H - 0.08), verts=r["verts"])
    if not any(sl.material and sl.material.name.startswith("Window Frame") for sl in o.material_slots):
        o.data.materials.append(frame_material())
    fi = next(i for i, sl in enumerate(o.material_slots) if sl.material and sl.material.name.startswith("Window Frame"))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = fi
    bm.to_mesh(o.data)
    bm.free()


def solve_cornice(s):
    o = _module(s)
    H.set_mode(s, o, 'OBJECT')
    add_cornice(o)


def _module_b(s):
    m = _module(s)
    for o in H.user_objects(s, 'MESH'):
        if o == m or not in_coll(o, "Kit"):
            continue
        mn, mx = H.bounds(o, world=False)
        if 9.6 <= (mx.y - mn.y) <= 12 and 9.8 <= (mx.x - mn.x) <= 11 and 3.0 <= (mx.z - mn.z) <= 3.6:
            return o
    return None


def chk_balconies(s):
    return _module_b(s) is not None


def add_balconies(bm, slab_mat, rail_mat):
    for side in (-1, 1):
        for x in (-3.75, -1.25, 1.25, 3.75):
            if (x, side) in ((-1.25, 1), (3.75, -1)):
                continue                       # not every window gets a balcony
            y0 = side * 4.0
            slab = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(2.0, 1.1, 0.12), verts=slab["verts"])
            bmesh.ops.translate(bm, vec=(x, y0 + side * 0.55, 0.06), verts=slab["verts"])
            for f in {f for v in slab["verts"] for f in v.link_faces}:
                f.material_index = slab_mat
            rail = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(2.0, 0.05, 0.05), verts=rail["verts"])
            bmesh.ops.translate(bm, vec=(x, y0 + side * 1.08, 1.0), verts=rail["verts"])
            parts = [rail]
            for k in range(9):
                post = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(0.025, 0.025, 0.88), verts=post["verts"])
                bmesh.ops.translate(bm, vec=(x - 0.95 + k * 0.2375, y0 + side * 1.08, 0.56), verts=post["verts"])
                parts.append(post)
            for p in parts:
                for f in {f for v in p["verts"] for f in v.link_faces}:
                    f.material_index = rail_mat


def solve_balconies(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    src = _module(s)
    b = src.copy()
    b.data = src.data.copy()
    b.name = b.data.name = "Floor Module B"
    src.users_collection[0].objects.link(b)
    b.location = (src.location.x - 14, src.location.y, src.location.z)
    if not any(sl.material and sl.material.name.startswith("Balcony Rail") for sl in b.material_slots):
        b.data.materials.append(D.metal("Balcony Rail", (0.05, 0.05, 0.055), 0.4, 0.9))
    fi = next(i for i, sl in enumerate(b.material_slots) if sl.material and sl.material.name.startswith("Window Frame"))
    ri = next(i for i, sl in enumerate(b.material_slots) if sl.material and sl.material.name.startswith("Balcony Rail"))
    bm = bmesh.new()
    bm.from_mesh(b.data)
    add_balconies(bm, fi, ri)
    bm.to_mesh(b.data)
    bm.free()


def _floors_coll(s):
    return _find_coll(s, "Floors")


def chk_random_floors(s):
    t = C._bgroup(s)
    iop = C._iop(t) if t else None
    if not iop or not iop.inputs["Pick Instance"].default_value:
        return False
    ci = [n for n in H.upstream_nodes(iop.inputs["Instance"]) if n.bl_idname == 'GeometryNodeCollectionInfo']
    if not ci or not ci[0].inputs["Collection"].default_value or \
            not ci[0].inputs["Collection"].default_value.name.lower().startswith("floors"):
        return False
    up = H.upstream(iop.inputs["Instance Index"])
    if not any(n.bl_idname == 'FunctionNodeRandomValue' for n, _ in up):
        return False
    r = next(n for n, _ in up if n.bl_idname == 'FunctionNodeRandomValue')
    seed = H.sock_in(r, "Seed")
    return seed.is_linked and seed.links[0].from_node.bl_idname == 'NodeGroupInput'


def solve_random_floors(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    kit = _find_coll(s, "Kit")
    floors = _floors_coll(s)
    if floors is None:
        floors = bpy.data.collections.new("Floors")
        kit.children.link(floors)
    for o in (_module(s), _module_b(s)):
        if o and o.name not in floors.objects:
            floors.objects.link(o)
    t = C._bgroup(s)
    gi, _ = C._io(t)
    iop = C._iop(t)
    seed_sock = next((it for it in t.interface.items_tree if getattr(it, "in_out", "") == 'INPUT' and it.name == "Seed"),
                     None)
    if seed_sock is None:
        seed_sock = t.interface.new_socket("Seed", in_out='INPUT', socket_type='NodeSocketInt')
    ci = H.node(t, 'GeometryNodeCollectionInfo', (-500, -100), "floors info")
    ci.inputs["Collection"].default_value = floors
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    r = H.node(t, 'FunctionNodeRandomValue', (-500, 350), "floor pick")
    r.data_type = 'INT'
    H.sock_in(r, "Min").default_value, H.sock_in(r, "Max").default_value = 0, 1
    t.links.new(ci.outputs[0], iop.inputs["Instance"])
    t.links.new(H.sock_out(r), iop.inputs["Instance Index"])
    t.links.new(gi.outputs["Seed"], H.sock_in(r, "Seed"))
    iop.inputs["Pick Instance"].default_value = True
    for i, (o, _) in enumerate(C._buildings(s)):
        H.gn_set(H.mod(o, 'NODES'), "Seed", i * 7 + 3)


def shop_bm(bm):
    """A ground-floor shop: big glass front on both long sides, an awning, a sign board."""
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 10.0, v.co.y * 8.0, (v.co.z + 0.5) * C.FLOOR_H))
    fronts = [f for f in bm.faces if abs(f.normal.y) > 0.9]
    bmesh.ops.inset_individual(bm, faces=fronts, thickness=0.35, depth=-0.15)
    for f in fronts:
        f.material_index = 1
    for side in (-1, 1):
        aw = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(8.0, 1.4, 0.08), verts=aw["verts"])
        for v in aw["verts"]:
            v.co.z -= (v.co.y * side) * 0.35        # slope down, away from the wall
        bmesh.ops.translate(bm, vec=(0, side * 4.7, 2.75), verts=aw["verts"])
        for f in {f for v in aw["verts"] for f in v.link_faces}:
            f.material_index = 2
        sign = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(4.0, 0.12, 0.5), verts=sign["verts"])
        bmesh.ops.translate(bm, vec=(0, side * 4.06, 2.95), verts=sign["verts"])
        for f in {f for v in sign["verts"] for f in v.link_faces}:
            f.material_index = 3


def _shop(s):
    for o in H.user_objects(s, 'MESH'):
        if in_coll(o, "Kit") and _has_emission(o):
            mn, mx = H.bounds(o, world=False)
            if 2.8 <= mx.z - mn.z <= 3.8 and (mx.x - mn.x) >= 9:
                return o
    return None


def _has_emission(o):
    for sl in o.material_slots:
        p = H.principled(sl.material)
        if p and p.inputs["Emission Strength"].default_value >= 2:
            return True
    return False


def chk_shop(s):
    t = C._bgroup(s)
    shop = _shop(s)
    if not t or not shop:
        return False
    ln = C._line(t)
    if not ln or abs(ln.inputs["Start Location"].default_value[2] - C.FLOOR_H) > 0.05:
        return False
    return any(n.bl_idname == 'GeometryNodeObjectInfo' and n.inputs["Object"].default_value == shop for n in t.nodes)


def solve_shop(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    shop = _shop(s)
    if shop is None:
        me = bpy.data.meshes.new("Shop Module")
        bm = bmesh.new()
        shop_bm(bm)
        bm.to_mesh(me)
        bm.free()
        wall, glass, _ = C._city_mats()
        me.materials.append(D.metal("Shop Front", (0.08, 0.08, 0.09), 0.4, 0.6))
        me.materials.append(glass)
        me.materials.append(H.new_material("Awning", (0.55, 0.08, 0.06), 0.7))
        me.materials.append(D.emissive("Shop Sign", (1.0, 0.45, 0.15), 8))
        shop = bpy.data.objects.new("Shop Module", me)
        shop.location = (28, 40, 0)
        _find_coll(s, "Kit").objects.link(shop)
    t = C._bgroup(s)
    _, out = C._io(t)
    ln = C._line(t)
    ln.inputs["Start Location"].default_value = (0, 0, C.FLOOR_H)
    gi, _ = C._io(t)
    sub = H.node(t, 'ShaderNodeMath', (-700, 250), "floors minus one")
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = 1
    t.links.new(gi.outputs["Floors"], sub.inputs[0])
    t.links.new(sub.outputs[0], ln.inputs["Count"])
    info = H.node(t, 'GeometryNodeObjectInfo', (-200, -900), "shop")
    info.inputs["Object"].default_value = shop
    info.inputs["As Instance"].default_value = True
    join = H.first(H.nodes_of(t, 'GeometryNodeJoinGeometry'))
    t.links.new(info.outputs["Geometry"], join.inputs[0])


def chk_kit_hidden_again(s):
    lc = H.layer_collection(s.view_layer, "Kit")
    return bool(lc and lc.exclude) and _shop(s) is not None


def solve_kit_hidden_again(s):
    H.layer_collection(s.view_layer, "Kit").exclude = True


L_FACADES = Lesson(
    "city_7_facades", "City 7 · Facade Detail", 5,
    """Bonus chapter. Real buildings are full of detail: window frames, ledges between floors, balconies,
shopfronts on the ground floor. You'll add all of these to the kit and teach the generator to mix two floor
styles at random and put a shop at street level. Every building on the street gets them at once.""",
    track=C.TRACK, project=C.PROJECT, chapter=7, minutes=35,
    goals=["Window frames with insets", "Cornices and ledges", "A second module variant",
           "Random module per floor (Pick Instance + Instance Index)", "A per-building Seed input",
           "A special ground floor"],
    steps=[
        Step("Show the kit", """In the Outliner tick the Kit collection's checkbox again so you can edit the
modules at Y 40.""", chk_kit_shown, keys="Outliner: tick Kit", solve=solve_kit_shown),
        Step("Window frames", """Select the Floor Module, Tab, and select the 8 glass faces (Select > Select
Linked by Material, or click one and Shift+G > Material). Inset them 0.07 m (I, individual): the outer
ring is the frame. Assign a light "Window Frame" material to the new ring faces, then push the glass back
4 cm (G along the normal: G Y with the face selected, or Alt+S -0.04).""",
             chk_frames, keys="Tab · select glass · I I 0.07 · assign Window Frame to the ring · push glass back",
             solve=solve_frames),
        Step("A cornice", """Every floor gets a ledge: add a box 10.35 x 8.35 x 0.16 m at the top of the module
(Z 3.12), wider than the walls so it sticks out, and join it into the module (or model it in Edit Mode).
Give it the frame material. Stacked floors now read as separate storeys.""",
             chk_cornice, keys="Edit Mode: Shift A > Cube · S to 10.35 x 8.35 x 0.16 · G Z 3.12",
             solve=solve_cornice),
        Step("A balcony variant", """Duplicate the module (Shift+D, X -14) and rename it "Floor Module B". In Edit
Mode add balconies outside some windows on both long sides: a slab (2 x 1.1 x 0.12 m) and a railing (a top
rail plus thin posts, Array helps). Skip a couple of windows: irregularity looks real.""",
             chk_balconies, keys="Shift D · X -14 · Edit Mode: slabs + railings", solve=solve_balconies,
             mode='OBJECT'),
        Step("Mix the floors at random", """Make a collection "Floors" inside Kit holding both modules. In the
Building node tree replace the floor Object Info with Collection Info (Floors, Separate Children, Reset
Children), tick Pick Instance, and add Random Value (Integer, 0 to 1) → Instance Index. Every building
would get the same pattern, so expose a new "Seed" group input → Random Value's Seed, and give each
building a different Seed on its modifier.""",
             chk_random_floors, solve=solve_random_floors,
             hint="Integer Random Value: Min 0, Max 1 picks the first or second child of the collection."),
        Step("Shops at street level", """Model a "Shop Module" (10 x 8 x 3.2 m) with a big recessed glass front on
both long sides, a sloping awning and a glowing sign. Put it in Kit. In the node tree: Mesh Line Start
Location Z 3.2 and Count = Floors - 1 (Math Subtract), so the upper floors start one storey up, then Object
Info (Shop Module, As Instance) → the Join. The roof is still at Floors x 3.2.""",
             chk_shop, solve=solve_shop),
        Step("Hide the kit again", """Untick the Kit collection. Look down the street: frames, ledges, balconies
and shops on every building.""",
             chk_kit_hidden_again, keys="Outliner: untick Kit", solve=solve_kit_hidden_again),
    ],
    outro="Detailed facades on every building, from three modules and a couple of numbers.",
)


# ===========================================================================
# City 8 - Street life
# ===========================================================================

# Sedan stations (y, roof, belt, belly, body half width, roof half width); built along Y, nose at -Y
SEDAN = [(-2.25, 0.72, 0.7, 0.34, 0.8, 0.7), (-1.45, 0.92, 0.86, 0.3, 0.88, 0.8),
         (-0.55, 1.42, 0.92, 0.3, 0.88, 0.66), (0.6, 1.44, 0.95, 0.3, 0.88, 0.66),
         (1.5, 1.04, 0.95, 0.32, 0.88, 0.8), (2.25, 0.95, 0.93, 0.38, 0.84, 0.76)]
CAR_COLOURS = [(0.55, 0.05, 0.04), (0.04, 0.12, 0.35), (0.7, 0.7, 0.72), (0.03, 0.03, 0.035), (0.12, 0.3, 0.16)]
CARS = [(-18, -2.55, 90), (-9, -2.55, 90), (6, -2.55, 90), (-14, 2.55, -90), (2, 2.55, -90), (15, 2.55, -90)]


def sedan_bm(bm):
    H.bm_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 1.8, v.co.y * 4.5, (v.co.z + 0.5) * 1.15 + 0.3))
    planes = [((0, st[0], 0), (0, 1, 0)) for st in SEDAN[1:-1]] + [((0, 0, 0.75), (0, 0, 1))]
    for co, no in planes:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    for v in bm.verts:
        st = min(SEDAN, key=lambda st: abs(st[0] - v.co.y))
        side = 1 if v.co.x > 0 else -1
        if v.co.z > 1.0:
            v.co.z, v.co.x = st[1], side * st[5]
        elif v.co.z > 0.6:
            v.co.z, v.co.x = st[2], side * st[4]
        else:
            v.co.z, v.co.x = st[3], side * st[4] * 0.92
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)


def wheel_bm(bm):
    tyre = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.34, radius2=0.34, depth=0.24)
    bmesh.ops.rotate(bm, verts=tyre["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    caps = [f for f in bm.faces if abs(f.normal.x) > 0.9]
    bmesh.ops.inset_individual(bm, faces=caps, thickness=0.12, depth=-0.03)
    for f in caps:
        f.material_index = 1
    bmesh.ops.translate(bm, vec=(0.8, -1.45, 0.34), verts=bm.verts)


def build_sedan(s, name, loc, rot_z, colour, coll):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    sedan_bm(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler.z = loc, math.radians(rot_z)
    coll.objects.link(o)
    m = o.modifiers.new("Mirror", 'MIRROR')
    m.use_clip = True
    me.materials.append(H.new_material(name + " Paint", colour, 0.25, 0.6))
    me.materials.append(D.glass("Car Glass"))
    me.materials.append(D.emissive("Car Headlight", (1.0, 0.95, 0.85), 8))
    me.materials.append(D.emissive("Car Tail Light", (1.0, 0.05, 0.03), 6))
    for p in me.polygons:
        if p.center.z > 0.95 and -1.4 < p.center.y < 1.5:
            p.material_index = 1
        elif p.normal.y < -0.6 and p.center.z > 0.4:
            p.material_index = 2
        elif p.normal.y > 0.6 and p.center.z > 0.5:
            p.material_index = 3
    D.smooth_car(o)
    wme = bpy.data.meshes.get("Car Wheel")
    if wme is None:
        wme = bpy.data.meshes.new("Car Wheel")
        bm = bmesh.new()
        wheel_bm(bm)
        bm.to_mesh(wme)
        bm.free()
        wme.materials.append(H.new_material("Tyre Rubber", (0.02, 0.02, 0.02), 0.8))
        wme.materials.append(D.metal("Hub Metal", (0.6, 0.6, 0.62), 0.25))
        for p in wme.polygons:
            p.use_smooth = True
    w = bpy.data.objects.new(name + " Wheels", wme)
    w.parent = o
    coll.objects.link(w)
    wm = w.modifiers.new("Mirror", 'MIRROR')
    wm.use_axis = (True, True, False)
    wm.mirror_object = o
    return o


def _cars(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if not (H.mod(o, 'MIRROR') and H.mod(o, 'SUBSURF')):
            continue
        mn, mx = H.bounds(o)
        length = max(mx.x - mn.x, mx.y - mn.y)
        c = (mn + mx) / 2
        if 3.8 <= length <= 5.2 and 1.0 <= abs(c.y) <= 3.4 and mn.z < 0.6:
            out.append(o)
    return out


def chk_cars(s):
    return len(_cars(s)) >= 4


def solve_cars(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Street Life", activate=False)
    for i, (x, y, rz) in enumerate(CARS):
        build_sedan(s, f"Car {i + 1}", (x, y, 0), rz, CAR_COLOURS[i % len(CAR_COLOURS)], coll)


def chk_crossing(s):
    for o in H.user_objects(s, 'MESH'):
        a = H.mod(o, 'ARRAY')
        if not a or a.count < 5:
            continue
        step_y = (a.use_constant_offset and abs(a.constant_offset_displace[1]) >= 0.6) or \
                 (a.use_relative_offset and abs(a.relative_offset_displace[1]) >= 1.2)
        mn, mx = H.bounds(o)
        if step_y and mx.z < 0.05 and (mx.x - mn.x) >= 2.0:
            return True
    return False


def solve_crossing(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Street Life", activate=False)
    o = add_mesh(s, "Zebra Crossing", H.bm_plane, loc=(-4.0, -3.0, 0.006), size=1.0, select=False)
    o.scale = (3.0, 0.5, 1)
    H.make_active(s, o)
    op(s, bpy.ops.object.transform_apply, location=False, rotation=False, scale=True)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    a = o.modifiers.new("Array", 'ARRAY')
    a.use_relative_offset, a.use_constant_offset = False, True
    a.constant_offset_displace = (0, 1.0, 0)
    a.count = 7
    H.assign_material(o, bpy.data.materials.get("Road Paint") or H.new_material("Road Paint", (0.8, 0.8, 0.75), 0.6))


def bench_bm(bm):
    seat = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(1.8, 0.45, 0.06), verts=seat["verts"])
    bmesh.ops.translate(bm, vec=(0, 0, 0.45), verts=seat["verts"])
    back = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(1.8, 0.05, 0.4), verts=back["verts"])
    bmesh.ops.translate(bm, vec=(0, 0.22, 0.72), verts=back["verts"])
    for x in (-0.75, 0.75):
        leg = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.06, 0.45, 0.45), verts=leg["verts"])
        bmesh.ops.translate(bm, vec=(x, 0, 0.225), verts=leg["verts"])


def bin_bm(bm):
    b = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.25, radius2=0.28, depth=0.9)
    bmesh.ops.translate(bm, vec=(0, 0, 0.45), verts=b["verts"])
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.inset_individual(bm, faces=top, thickness=0.03, depth=-0.6)


def bollard_bm(bm):
    b = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.09, radius2=0.08, depth=0.9)
    bmesh.ops.translate(bm, vec=(0, 0, 0.45), verts=b["verts"])


PROP_SPOTS = [("Bench", bench_bm, (-12, 5.6, 0.15), 0), ("Bench", bench_bm, (8, -5.6, 0.15), 180),
              ("Bin", bin_bm, (-9.5, 3.9, 0.15), 0), ("Bin", bin_bm, (12.5, -3.9, 0.15), 0),
              ("Bollard", bollard_bm, (-5.2, 3.75, 0.15), 0), ("Bollard", bollard_bm, (-2.8, 3.75, 0.15), 0),
              ("Bollard", bollard_bm, (-5.2, -3.75, 0.15), 0), ("Bollard", bollard_bm, (-2.8, -3.75, 0.15), 0)]


def _props(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        if 0.35 <= mx.z - mn.z <= 1.3 and abs(mn.z - C.KERB) < 0.1 and 3.4 <= abs((mn.y + mx.y) / 2) <= 6.6 \
                and not H.mod(o, 'SKIN'):
            out.append(o)
    return out


def chk_props(s):
    return len(_props(s)) >= 6


def solve_props(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Street Life", activate=False)
    mat = D.metal("Street Furniture", (0.08, 0.1, 0.09), 0.5, 0.7)
    for name, fn, loc, rz in PROP_SPOTS:
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        fn(bm)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        o.location, o.rotation_euler.z = loc, math.radians(rz)
        coll.objects.link(o)


def traffic_light_bm(bm):
    pole = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.07, radius2=0.06, depth=3.2)
    bmesh.ops.translate(bm, vec=(0, 0, 1.6), verts=pole["verts"])
    head = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.32, 0.3, 0.9), verts=head["verts"])
    bmesh.ops.translate(bm, vec=(0, 0, 3.5), verts=head["verts"])
    for i, z in enumerate((3.78, 3.5, 3.22)):
        lamp = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.09, radius2=0.09, depth=0.04)
        bmesh.ops.rotate(bm, verts=lamp["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
        bmesh.ops.translate(bm, vec=(0, -0.16, z), verts=lamp["verts"])
        for f in {f for v in lamp["verts"] for f in v.link_faces}:
            f.material_index = 1 + i


def _traffic_light(s):
    for o in H.user_objects(s, 'MESH'):
        mn, mx = H.bounds(o)
        if 3.0 <= mx.z - mn.z <= 5.0 and max(mx.x - mn.x, mx.y - mn.y) < 0.8 and \
                any(sl.material and H.principled(sl.material) and
                    H.principled(sl.material).inputs["Emission Strength"].default_value >= 3 for sl in o.material_slots):
            return o
    return None


def chk_traffic_light(s):
    return _traffic_light(s) is not None


def solve_traffic_light(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Street Life", activate=False)
    me = bpy.data.meshes.new("Traffic Light")
    bm = bmesh.new()
    traffic_light_bm(bm)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(D.metal("Signal Pole", (0.05, 0.05, 0.05), 0.5, 0.8))
    me.materials.append(D.emissive("Signal Red", (1.0, 0.04, 0.02), 15))
    me.materials.append(H.new_material("Signal Off", (0.05, 0.04, 0.0), 0.3))
    me.materials.append(H.new_material("Signal Off Green", (0.0, 0.05, 0.02), 0.3))
    o = bpy.data.objects.new("Traffic Light", me)
    o.location = (-1.8, 3.75, C.KERB)
    coll.objects.link(o)


PEOPLE = [(-16, 4.6, -90, 70), (-15.2, 4.9, 100, 65), (-7, -4.8, 0, 80), (-3.5, 5.2, 180, 75), (4, -5.3, 20, 72),
          (9.5, 4.4, -120, 78), (13, -4.6, 60, 70), (18, 5.0, 150, 74)]
COATS = [(0.35, 0.06, 0.05), (0.06, 0.08, 0.2), (0.25, 0.22, 0.18), (0.05, 0.05, 0.05), (0.4, 0.3, 0.08)]


def _pedestrians(s):
    out = []
    for o in H.user_objects(s, 'MESH'):
        if H.mod(o, 'SKIN'):
            mn, mx = H.bounds(o)
            if 1.5 <= mx.z - mn.z <= 1.95 and 3.4 <= abs((mn.y + mx.y) / 2) <= 6.8:
                out.append(o)
    return out


def chk_pedestrians(s):
    return len(_pedestrians(s)) >= 6


def solve_pedestrians(s):
    H.set_mode(s, H.active(s), 'OBJECT')
    coll = ensure_coll(s, "Street Life", activate=False)
    for i, (x, y, rz, arm) in enumerate(PEOPLE):
        col = COATS[i % len(COATS)]
        mat = bpy.data.materials.get(f"Coat {i % len(COATS)}") or H.new_material(f"Coat {i % len(COATS)}", col, 0.7)
        D.make_human(s, "Pedestrian", loc=(x, y, C.KERB), coll=coll, pose="idle", rot_z=math.radians(rz),
                     arm_angle=arm, material=mat)


L_STREET_LIFE = Lesson(
    "city_8_streetlife", "City 8 · Street Life", 4,
    """Bonus chapter. A street without cars and people looks like an architectural model. You'll park cars
along the kerbs (a sedan built with the blueprint-station method, with real wheels), paint a zebra
crossing, place benches, bins and bollards, put up a traffic light, and fill the pavements with people.""",
    track=C.TRACK, project=C.PROJECT, chapter=8, minutes=35,
    goals=["A road car from stations, with wheels", "Colour variations", "Road markings with arrays",
           "Street furniture at real sizes", "Populating a scene with people"],
    steps=[
        Step("Parked cars", """Make a "Street Life" collection. Build a 4.5 m sedan like the hover car (L76): a block
with stations and a belt line, shaped to a bonnet, cabin and boot, mirrored, with glass, head and tail
lights, Bevel and Subdivision. Add wheels: a 0.34 m radius cylinder (24 sides) turned sideways with an inset
hub, parented to the car and mirrored on X and Y. Park at least four along the kerbs (Y ±2.55), facing the
traffic direction, in different colours.""",
             chk_cars, keys="Station block · shape · Mirror · wheels (Mirror X+Y) · Shift D · new paint",
             solve=solve_cars, mode='OBJECT',
             hint="Copy each car with Shift D and give each copy its own paint material, so the colours differ."),
        Step("A zebra crossing", """Add a white stripe at X -4, Y -3, just above the road (Z 0.006): a plane 3 m long
and 0.5 m wide (apply scale). Array it across the road: Constant Offset Y 1 m, Count 7.""",
             chk_crossing, keys="Plane · S X 1.5 · S Y 0.25 · Ctrl A · Array: Constant Y 1, Count 7",
             solve=solve_crossing, mode='OBJECT'),
        Step("Street furniture", """Model and place on the pavements at least six props at real sizes: benches
(seat at 45 cm), litter bins (90 cm), and bollards (90 cm) at both ends of the crossing. They sit on the
pavement (Z 0.15).""",
             chk_props, keys="Model · G to the pavement (Z 0.15) · Alt D for repeats", solve=solve_props,
             mode='OBJECT'),
        Step("A traffic light", """Model a traffic light beside the crossing: a 3.2 m pole and a box head with three
round lamps (red at the top). Give the red lamp a glowing material and the others dark ones, as if the light
is on red.""",
             chk_traffic_light, keys="Cylinder pole · box head · 3 lamps · red emission", solve=solve_traffic_light,
             mode='OBJECT'),
        Step("People", """Append the L75 mannequin and pose its arms down (in Edit Mode, select each arm and rotate it
around the shoulder). Place at least six
people on the pavements: a pair chatting, someone waiting at the crossing, others walking. Give them
different coat colours. Shift+D copies can each be re-posed.""",
             chk_pedestrians, keys="Append · pose arms · Shift D · R Z · new coat material", solve=solve_pedestrians,
             mode='OBJECT'),
        Step("Render the street again", """Render the street shot from chapter 6 again (F12). With cars,
furniture, a crossing and people, the same street now feels lived in. That's the value of
"set dressing".""", interactive=True),
    ],
    outro="Cars, crossings, benches and people: a city street that looks lived in.",
)


LESSONS = [L_TREES, L_GROUND_DETAIL, L_FACADES, L_STREET_LIFE]
