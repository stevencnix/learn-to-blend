"""Curriculum registry. Tracks are ordered from beginner to expert."""

import importlib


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
]

_MODULES = [
    "t01_foundations", "t02_modeling", "t03_modifiers", "t04_materials", "t05_lighting",
    "t06_animation", "t07_rigging", "t08_sculpting", "t09_procedural", "t10_physics",
    "t11_advanced", "t12_suite",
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

_BY_ID = {l.id: l for l in ALL}


def by_id(lesson_id):
    return _BY_ID.get(lesson_id)


def next_after(lesson_id):
    ids = [l.id for l in ALL]
    try:
        i = ids.index(lesson_id)
    except ValueError:
        return None
    return ALL[i + 1] if i + 1 < len(ALL) else None
