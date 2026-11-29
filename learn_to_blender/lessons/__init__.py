"""Curriculum registry. Tracks are ordered from beginner to expert."""

import importlib
import re


class Track:
    def __init__(self, number, name, blurb):
        self.number = number
        self.name = name
        self.blurb = blurb


TRACKS = [
    Track(1, "Foundations", "Find your way around: navigation, transforms, adding and organising objects."),
    Track(2, "Modeling Fundamentals", "Edit Mode and the core mesh tools: extrude, inset, loop cut, proportional editing."),
    Track(3, "Modifiers", "Non-destructive modeling with the modifier stack. Includes the donut project."),
    Track(4, "Materials & Texturing", "Principled BSDF, shader nodes, procedural textures (including wood "
          "grain from scratch) and UV unwrapping."),
    Track(5, "Lighting, Camera & Rendering", "Light a scene, frame a shot and render it with EEVEE or Cycles: "
          "three-point lighting, the camera, HDRI worlds, and every light type."),
    Track(6, "Animation", "Keyframes, the Graph Editor, constraints and paths, and seamless loops."),
    Track(7, "Rigging", "Armatures, skinning and posing: an organic rig with weights and IK, and a mechanical rig "
          "with bone parenting and joint limits."),
    Track(8, "Sculpting", "Shape digital clay: the main brushes, remeshing and symmetry, then forms with Clay "
          "Strips, Snake Hook, Crease, Face Sets and Dynamic Topology."),
    Track(9, "Curves & Procedural", "Curves, text, the Screw modifier and Geometry Nodes."),
    Track(10, "Physics & Simulation", "Rigid bodies, cloth, and cloth in the wind with force fields."),
    Track(11, "Advanced & Expert Modeling", "Hard-surface workflows, topology control and retopology."),
    Track(12, "The Full Suite", "Compositing, video editing, Grease Pencil and Python scripting."),
    Track(13, "Year 1: Project · Subway Station", "An eight-chapter environment build: blockout, modular kit, "
          "track, props as assets, materials, lighting, set dressing and the final render - all in one scene."),
    Track(14, "Year 2: Making Assets", "Production asset skills: real-world scale, layered weathering, "
          "trim sheets & decals, baking, shape keys & drivers, hair, and linking from libraries."),
    Track(15, "Year 2: Detail Modeling", "Realistic, detailed modelling: hard-surface panels, greebles and "
          "kitbashing, a human base mesh, a vehicle from blueprints, and cables & pipes."),
    Track(16, "Year 3: Project · Natural World", "An eight-chapter mountain lake valley: terrain, slope and "
          "height materials, water, a Geometry Nodes forest, a physical sky with haze, the landscape shot, then "
          "detailed branching trees, rocks and grass."),
    Track(17, "Year 3: Project · City Block", "An eight-chapter night street: real street dimensions, a modular "
          "building kit, a Geometry Nodes building generator, street details, night lighting, the shot, then "
          "facade detail and street life."),
    Track(18, "Year 3: Project · Stylised World", "A five-chapter toon island diorama: chunky modelling, "
          "cel shading with Shader to RGB, inverted-hull outlines, a stylised sky and sea, an orthographic shot."),
    Track(19, "Year 3: Project · Sci-Fi Hangar", "An eight-chapter detailed environment: panelled walls, a landing "
          "pad, a dropship and hover car, kitbashed machinery, crew and cargo, god-ray lighting and a hero shot."),
    Track(20, "Year 4: Realism", "The professional workflow for believable renders: reading a reference, photo "
          "textures (PBR), kitbashing a modular kit, people with MPFB, and lighting an interior - all with free "
          "CC0 assets."),
    Track(21, "Year 4: Project · The Workshop", "An eight-chapter, original bicycle-repair workshop in afternoon "
          "sun, built in detail passes: plan and blockout, the room, a hero workbench and bicycle, small things and "
          "story, surfaces and wear, sunbeams through dusty air, and your own detail pass."),
    Track(22, "Graduate: Specialisms", "Advanced, standalone topics: simulation nodes, Rigify characters, a walk "
          "cycle, Mantaflow, render passes and light linking, game export, writing add-ons, and finally the "
          "capstone: a scene of your own."),
]

_MODULES = [
    "t01_foundations", "t02_modeling", "t03_modifiers", "t04_materials", "t05_lighting",
    "t06_animation", "t07_rigging", "t08_sculpting", "t09_procedural", "t10_physics",
    "t11_advanced", "t12_suite",
    "p01_subway",
    "y2_assets",
    "p02_nature",
    "p03_city",
    "p04_stylised",
    "g_graduate",
    "d_detail",
    "p05_hangar",
    "x_upgrades",
    "r_realism",
    "p06_workshop",
    "x_more",
]

ALL = []
for _m in _MODULES:
    try:
        mod = importlib.import_module("." + _m, __name__)
    except ModuleNotFoundError as e:
        if e.name and e.name.endswith(_m):
            continue
        raise
    for _l in mod.LESSONS:
        _l.track = _l.track or mod.TRACK
        ALL.append(_l)

for _i, _l in enumerate(ALL):
    _l.number = _i + 1          # L<number> in lesson codes like L2S4

_BY_ID = {l.id: l for l in ALL}


def code(lesson, step_index=None):
    """Short reference code: 'L2' for a lesson, 'L2S4' for its 4th step (as displayed)."""
    c = f"L{lesson.number}"
    return c if step_index is None else f"{c}S{step_index + 1}"


def by_code(text):
    """Parse 'l2s4' / 'L2 S4' / 'L2' -> (lesson, step_index or None); (None, None) if invalid."""
    m = re.fullmatch(r"\s*l\s*(\d+)\s*(?:s\s*(\d+))?\s*", text, re.I)
    if not m:
        return None, None
    n = int(m.group(1))
    if not 1 <= n <= len(ALL):
        return None, None
    lesson = ALL[n - 1]
    if m.group(2) is None:
        return lesson, None
    i = int(m.group(2)) - 1
    return (lesson, i) if 0 <= i < len(lesson.steps) else (None, None)


def by_id(lesson_id):
    return _BY_ID.get(lesson_id)


def learning_order():
    """Every lesson in the order a learner should take them: track by track, chapters in order.

    Lesson numbers only record when a lesson was added (so codes never change); this is the course order."""
    names = [tr.name for tr in TRACKS]
    rank = {n: i for i, n in enumerate(names)}
    return sorted(ALL, key=lambda l: (rank.get(l.track, len(names)), l.chapter or 0, l.number))


def next_after(lesson_id):
    order = learning_order()
    ids = [l.id for l in order]
    try:
        i = ids.index(lesson_id)
    except ValueError:
        return None
    return order[i + 1] if i + 1 < len(order) else None
