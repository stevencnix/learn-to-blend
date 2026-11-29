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
    Track(4, "Materials & Texturing", "Principled BSDF, shader nodes, procedural textures and UV unwrapping."),
    Track(5, "Lighting, Camera & Rendering", "Light a scene, frame a shot and render it with EEVEE or Cycles."),
    Track(6, "Animation", "Keyframes, the Graph Editor, constraints and paths."),
    Track(7, "Rigging", "Armatures, skinning and posing."),
    Track(8, "Sculpting", "Shape digital clay with brushes, remeshing and symmetry."),
    Track(9, "Curves & Procedural", "Curves, text, the Screw modifier and Geometry Nodes."),
    Track(10, "Physics & Simulation", "Rigid bodies and cloth."),
    Track(11, "Advanced & Expert Modeling", "Hard-surface workflows, topology control and retopology."),
    Track(12, "The Full Suite", "Compositing, video editing, Grease Pencil and Python scripting."),
    Track(13, "Project: Subway Station", "An eight-chapter environment build: blockout, modular kit, track, "
          "props as assets, materials, lighting, set dressing and the final render - all in one scene."),
    Track(14, "Year 2: Making Assets", "Production asset skills: real-world scale, layered weathering, "
          "trim sheets & decals, baking, shape keys & drivers, hair, and linking from libraries."),
    Track(15, "Year 3: Project · Natural World", "A six-chapter mountain lake valley: terrain, slope and "
          "height materials, water, a Geometry Nodes forest, a physical sky with haze, and the final shot."),
    Track(16, "Year 3: Project · City Block", "A six-chapter night street: real street dimensions, a modular "
          "building kit, a Geometry Nodes building generator, street details, night lighting and the shot."),
    Track(17, "Year 3: Project · Stylised World", "A five-chapter toon island diorama: chunky modelling, "
          "cel shading with Shader to RGB, inverted-hull outlines, a stylised sky and sea, an orthographic shot."),
    Track(18, "Graduate: Specialisms", "Advanced, standalone topics: simulation nodes, Rigify characters, a walk "
          "cycle, Mantaflow, render passes and light linking, game export, writing add-ons, and a capstone."),
    Track(19, "Detail Modeling", "Realistic, detailed modelling: hard-surface panels, greebles and kitbashing, "
          "a human base mesh, a vehicle from blueprints, and cables & pipes."),
    Track(20, "Project: Sci-Fi Hangar", "An eight-chapter detailed environment: panelled walls, a landing pad, "
          "a dropship and hover car, kitbashed machinery, crew and cargo, god-ray lighting and a hero shot."),
    Track(21, "Realism", "The professional workflow for believable renders: reading a reference, photo "
          "textures (PBR), kitbashing a modular kit, and people with MPFB - all with free CC0 assets."),
    Track(22, "Project: The Workshop", "The final eight-chapter project: an original bicycle-repair workshop in "
          "afternoon sun, built in detail passes - plan and blockout, the room, a hero workbench and bicycle, small "
          "things and story, surfaces and wear, sunbeams through dusty air, and your own detail pass."),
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


def next_after(lesson_id):
    ids = [l.id for l in ALL]
    try:
        i = ids.index(lesson_id)
    except ValueError:
        return None
    return ALL[i + 1] if i + 1 < len(ALL) else None
