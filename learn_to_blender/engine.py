"""Lesson engine: data model, the running session, the step checker and the
reference-model builder."""

import json
import math
import os
import time
import traceback
from contextlib import contextmanager, nullcontext

import bpy
import bmesh
from mathutils import Vector

from . import helpers as H

LEVELS = {1: "Beginner", 2: "Novice", 3: "Intermediate", 4: "Advanced", 5: "Expert"}
LEVEL_ICONS = {1: 'STRIP_COLOR_04', 2: 'STRIP_COLOR_03', 3: 'STRIP_COLOR_02',
               4: 'STRIP_COLOR_01', 5: 'STRIP_COLOR_06'}
REF_COLL = "LTB Reference"

import re as _re
# "Shift A" used in the 3D viewport (not node-editor categories)
_VIEWPORT_ADD = _re.compile(
    r"Shift A(?!\s*>\s*(Texture|Converter|Vector|Input|Filter|Color|Output|Point|Instances|Geometry|Utilities))")
MODE_NAMES = {'OBJECT': "Object Mode", 'EDIT': "Edit Mode", 'SCULPT': "Sculpt Mode", 'POSE': "Pose Mode",
              'WEIGHT_PAINT': "Weight Paint Mode", 'VERTEX_PAINT': "Vertex Paint Mode",
              'TEXTURE_PAINT': "Texture Paint Mode", 'PAINT_GREASE_PENCIL': "Draw Mode",
              'EDIT_GPENCIL': "Edit Mode", 'SCULPT_GREASE_PENCIL': "Sculpt Mode"}
SESSION_KEY = "ltb_session"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

def _reflow(text):
    """Join hard-wrapped lines inside a paragraph so the UI can wrap to its own
    width. Blank lines, bullets, indented lines and code-ish lines are kept."""
    out = []
    for line in text.split("\n"):
        prev = out[-1] if out else ""
        if (line.strip() and prev.strip() and not line.startswith((" ", "\t", "•"))
                and not prev.rstrip().endswith(":") and not prev.startswith(("import ", " ", "•"))):
            out[-1] = prev.rstrip() + " " + line.strip()
        else:
            out.append(line)
    return "\n".join(out)


class Step:
    """One instruction.

    title   short imperative heading
    text    what to do and why (plain text, paragraphs separated by blank line)
    check   fn(session) -> bool; None makes it a reading step (press Next)
    keys    shortcut summary shown in the HUD, e.g. "Tab", "Ctrl R"
    menu    menu path alternative, e.g. "Add > Mesh > Cube"
    hint    extra help revealed on demand
    enter   fn(session) run when the step starts (baselines, setup)
    solve   fn(session) used by "Show Me" to perform the step
    ref     fn(RefBuilder) adds/changes the reference model for this step
    tip     a short "pro tip" shown under the instructions
    interactive  True if the step can only be satisfied by a human in the UI
                 (viewport navigation, etc.) - tests skip its check
    """

    def __init__(self, title, text, check=None, *, keys="", menu="", hint="",
                 enter=None, solve=None, ref=None, tip="", interactive=False, mode=None):
        self.mode = mode          # required object mode, e.g. 'OBJECT' (warns if not)
        self.title = title
        self.text = _reflow(text.strip())
        self.check = check
        self.keys = keys
        self.menu = menu
        self.hint = hint.strip()
        self.enter = enter
        self.solve = solve
        self.ref = ref
        self.tip = tip
        self.interactive = interactive


class Lesson:
    def __init__(self, id, title, level, summary, steps, *, track="", minutes=10,
                 setup=None, goals=(), outro="", ref_offset=(4.0, 0.0, 0.0),
                 ref_label_z=2.4, workspace=None):
        self.id = id
        self.title = title
        self.level = level
        self.summary = summary.strip()
        self.track = track
        self.minutes = minutes
        self.setup = setup
        self.goals = list(goals)
        self.outro = outro.strip()
        self.ref_offset = Vector(ref_offset)
        self.ref_label_z = ref_label_z
        self.workspace = workspace
        self.number = 0           # set by the lessons registry
        intro = Step(
            "About this lesson",
            self.summary + ("\n\nYou will learn:\n" + "\n".join("• " + g for g in self.goals) if self.goals else ""),
            hint="Every step checks your work automatically and moves on when it is done. "
                 "Stuck? Press Show Me and the tutor does the step for you.",
        )
        done = Step(
            "Lesson complete!",
            (self.outro or "Great work. Mark it done and pick the next lesson from the catalog."),
        )
        self.steps = [intro] + list(steps) + [done]
        for st in self.steps:
            # Shift+A in the 3D viewport only opens the full Add menu in Object Mode
            # with the mouse over the viewport - make that explicit and checkable.
            if st.mode is None and _VIEWPORT_ADD.search(st.keys):
                st.mode = 'OBJECT'
                if "viewport" not in st.keys.lower():
                    st.keys = "Mouse over 3D viewport, " + st.keys

    @property
    def has_reference(self):
        return any(st.ref for st in self.steps)


# ---------------------------------------------------------------------------
# Progress persistence
# ---------------------------------------------------------------------------

def _progress_path():
    d = os.environ.get("LTB_PROGRESS_DIR")
    if not d:
        try:
            d = bpy.utils.extension_path_user(__package__, create=True)
        except Exception:
            d = os.path.join(bpy.utils.user_resource('CONFIG'), "learn_to_blender")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "progress.json")


_progress = None


def progress():
    global _progress
    if _progress is None:
        try:
            with open(_progress_path(), "r", encoding="utf-8") as f:
                _progress = json.load(f)
        except Exception:
            _progress = {}
        _progress.setdefault("completed", {})
        _progress.setdefault("reached", {})
    return _progress


def save_progress():
    try:
        with open(_progress_path(), "w", encoding="utf-8") as f:
            json.dump(progress(), f, indent=1)
    except Exception as e:  # never break the UI for this
        print("Learn to Blender: could not save progress:", e)


def mark_reached(lesson_id, index):
    p = progress()["reached"]
    if index > p.get(lesson_id, 0):
        p[lesson_id] = index
        save_progress()


def mark_completed(lesson_id):
    progress()["completed"][lesson_id] = time.strftime("%Y-%m-%d %H:%M")
    save_progress()


def is_completed(lesson_id):
    return lesson_id in progress()["completed"]


def reset_progress():
    global _progress
    _progress = {"completed": {}, "reached": {}}
    save_progress()


# ---------------------------------------------------------------------------
# Reference builder
# ---------------------------------------------------------------------------

class RefBuilder:
    """Builds the reference model inside the 'LTB Reference' collection.

    Step ref functions receive this object and add or modify objects by key.
    All objects are parented to a root empty so the whole reference can sit
    beside the learner's work ("side") or on top of it as a wireframe ("ghost").
    """

    def __init__(self, session):
        self.s = session
        self.scene = session.scene
        self.coll = self._collection()
        self.keys = {}
        self.root = None

    def _collection(self):
        coll = bpy.data.collections.get(REF_COLL)
        if coll is None:
            coll = bpy.data.collections.new(REF_COLL)
        if coll.name not in self.scene.collection.children:
            self.scene.collection.children.link(coll)
        return coll

    def clear(self):
        meshes, curves, mats, other = set(), set(), set(), []
        for ob in list(self.coll.all_objects):
            data = ob.data
            if data is not None:
                if isinstance(data, bpy.types.Mesh):
                    meshes.add(data.name)
                elif isinstance(data, bpy.types.Curve):
                    curves.add(data.name)
                else:
                    other.append(data)
            for slot in ob.material_slots:
                if slot.material and slot.material.name.startswith("REF "):
                    mats.add(slot.material.name)
            bpy.data.objects.remove(ob, do_unlink=True)
        for n in meshes:
            me = bpy.data.meshes.get(n)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
        for n in curves:
            cu = bpy.data.curves.get(n)
            if cu and cu.users == 0:
                bpy.data.curves.remove(cu)
        for n in mats:
            m = bpy.data.materials.get(n)
            if m and m.users == 0:
                bpy.data.materials.remove(m)
        for ng in list(bpy.data.node_groups):
            if ng.name.startswith("REF ") and ng.users == 0:
                bpy.data.node_groups.remove(ng)

    # -- creation ----------------------------------------------------------
    def _own(self, key, ob):
        ob["ltb_ref"] = True
        ob.hide_select = True
        if ob.name not in self.coll.objects:
            self.coll.objects.link(ob)
        if self.root is not None and ob is not self.root and ob.parent is None:
            ob.parent = self.root
        self.keys[key] = ob.name
        return ob

    def ensure_root(self):
        if self.root is None:
            r = bpy.data.objects.new("REF Root", None)
            r.empty_display_size = 0.2
            r.empty_display_type = 'PLAIN_AXES'
            self.root = None
            self._own("__root__", r)
            self.root = r
        return self.root

    def mesh(self, key, fn, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), **kw):
        """Create a mesh object from a bmesh-filling function."""
        self.ensure_root()
        ob = H.mesh_object("REF " + key, fn, self.coll, **kw)
        ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
        return self._own(key, ob)

    def obj(self, key):
        n = self.keys.get(key)
        return bpy.data.objects.get(n) if n else None

    def add(self, key, data, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        """Wrap any datablock (curve, armature, None for empty) into an object."""
        self.ensure_root()
        ob = bpy.data.objects.new("REF " + key, data)
        self.coll.objects.link(ob)
        ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
        return self._own(key, ob)

    @contextmanager
    def bm(self, key):
        """Edit an existing reference mesh with bmesh."""
        ob = self.obj(key)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        yield bm
        bm.normal_update()
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()

    def mat(self, name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0):
        n = "REF " + name
        m = bpy.data.materials.get(n)
        if m is None:
            m = H.new_material(n, color, rough, metal)
        return m

    def paint(self, key, mat):
        ob = self.obj(key)
        if ob is not None and ob.data is not None:
            ob.data.materials.clear()
            ob.data.materials.append(mat)

    def hide(self, key, wire=True):
        ob = self.obj(key)
        if ob is None:
            return
        if wire:
            ob.display_type = 'WIRE'
            ob.hide_render = True
        else:
            ob.hide_viewport = True

    def label(self, text, z):
        cu = bpy.data.curves.new("REF Label", 'FONT')
        cu.body = text
        cu.align_x = 'CENTER'
        cu.size = 0.35
        ob = self.add("__label__", cu, loc=(0, 0, z), rot=(math.radians(90), 0, 0))
        ob.hide_render = True
        ob.color = (1.0, 0.6, 0.1, 1.0)
        return ob

    # -- placement ---------------------------------------------------------
    def place(self, mode, offset, label_z):
        root = self.ensure_root()
        if mode == 'GHOST':
            root.location = (0, 0, 0)
            for ob in self.coll.all_objects:
                if ob is root:
                    continue
                if ob.type in {'MESH', 'CURVE', 'FONT', 'SURFACE', 'ARMATURE'}:
                    ob.display_type = 'WIRE'
                    ob.show_in_front = True
        else:
            root.location = offset
            if "__label__" not in self.keys:
                self.label("REFERENCE", label_z)


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------

class Session:
    def __init__(self, lesson, scene):
        self.lesson = lesson
        self.scene_name = scene.name
        self.index = 0
        self.roles = {}
        self.uids = {}
        self.data = {}
        self.snap = {}
        self.passed = False
        self.passed_at = 0.0
        self.advance_at = 0.0
        self.show_hint = False
        self.last_error = ""
        self.ref_visible = True
        self.ref_mode = 'SIDE'        # or 'GHOST'
        self.ref_final = False
        self.ref_error = ""
        self.completed_steps = set()
        self.started = time.time()

    # -- context helpers ---------------------------------------------------
    @property
    def scene(self):
        return bpy.data.scenes.get(self.scene_name) or bpy.context.scene

    @property
    def view_layer(self):
        win = self.window
        if win is not None and win.scene == self.scene:
            return win.view_layer
        return self.scene.view_layers[0]

    @property
    def window(self):
        wm = bpy.context.window_manager
        if wm is None:
            return None
        for w in wm.windows:
            if w.scene.name == self.scene_name:
                return w
        return wm.windows[0] if len(wm.windows) else None

    @property
    def code(self):
        return f"L{self.lesson.number}S{self.index + 1}"

    @property
    def step(self):
        return self.lesson.steps[self.index]

    @property
    def total(self):
        return len(self.lesson.steps)

    def override(self):
        """Context override with a 3D viewport, so operators work from timers."""
        win = self.window
        if win is None:
            return nullcontext()
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                region = next((r for r in area.regions if r.type == 'WINDOW'), None)
                return bpy.context.temp_override(window=win, area=area, region=region,
                                                 scene=self.scene, view_layer=win.view_layer)
        return bpy.context.temp_override(window=win)

    # -- roles: names for the learner's objects ----------------------------
    def bind(self, role, ob):
        if ob is not None:
            self.roles[role] = ob.name
            self.uids[role] = ob.session_uid
        return ob

    def obj(self, role, type=None):
        """The learner's object bound to `role` (survives renames)."""
        uid = self.uids.get(role)
        scn = self.scene
        if uid is not None:
            for ob in scn.objects:
                if ob.session_uid == uid:
                    self.roles[role] = ob.name
                    return ob
        n = self.roles.get(role)
        ob = scn.objects.get(n) if n else None
        if ob is not None:
            self.uids[role] = ob.session_uid
            return ob
        # Fallback: the active object of the right type
        act = H.active(self)
        if act is not None and not H.is_ref(act) and (type is None or act.type == type):
            return act
        return None

    # -- flow ----------------------------------------------------------------
    def enter(self):
        self.passed = False
        self.advance_at = 0.0
        self.show_hint = False
        self.last_error = ""
        self.snap = {"objects": {o.name for o in H.user_objects(self)}}
        try:
            v = H.view_snapshot(self)
            if v:
                self.snap["view"] = v
        except Exception:
            pass
        st = self.step
        if st.enter:
            try:
                st.enter(self)
            except Exception:
                self.last_error = traceback.format_exc(limit=2)
                traceback.print_exc()
        mark_reached(self.lesson.id, self.index)
        self.persist()
        rebuild_reference(self)

    def goto(self, index):
        index = max(0, min(index, self.total - 1))
        self.index = index
        self.enter()
        if index == self.total - 1:
            mark_completed(self.lesson.id)

    def next(self):
        self.completed_steps.add(self.index)
        self.goto(self.index + 1)

    def prev(self):
        self.goto(self.index - 1)

    def warning(self):
        """A live problem with the learner's setup for this step, or ''."""
        st = self.step
        if not st.mode or self.passed:
            return ""
        try:
            cur = H.mode(self)
        except Exception:
            return ""
        if cur == st.mode:
            return ""
        name = MODE_NAMES.get(cur, cur.replace("_", " ").title())
        want = MODE_NAMES.get(st.mode, st.mode.title())
        how = "press Tab" if cur == 'EDIT' else "pick it in the mode dropdown at the top-left of the viewport"
        return (f"You're in {name} - this step needs {want}: {how} "
                f"(or click 'Back to {want}' in the Learn panel).")

    def evaluate(self):
        st = self.step
        if st.check is None:
            return None
        try:
            ok = bool(st.check(self))
            self.last_error = ""
            return ok
        except ReferenceError:
            return False
        except Exception:
            err = traceback.format_exc(limit=3)
            if err != self.last_error:
                print("Learn to Blender check error:\n", err)
            self.last_error = err
            return False

    def solve(self):
        st = self.step
        if st.solve is None:
            return False
        st.solve(self)
        return True

    # -- persistence in the .blend ----------------------------------------
    def persist(self):
        try:
            self.scene[SESSION_KEY] = json.dumps({
                "lesson": self.lesson.id, "index": self.index, "roles": self.roles,
                "data": _jsonable(self.data), "ref_mode": self.ref_mode,
                "ref_visible": self.ref_visible,
            })
        except Exception:
            pass


def _jsonable(d):
    out = {}
    for k, v in d.items():
        try:
            json.dumps(v)
            out[k] = v
        except TypeError:
            pass
    return out


SESSION = None


def get():
    return SESSION


# ---------------------------------------------------------------------------
# Reference (re)building
# ---------------------------------------------------------------------------

def rebuild_reference(s):
    if s is None:
        return
    lesson = s.lesson
    if not lesson.has_reference:
        return
    try:
        R = RefBuilder(s)
        R.clear()
        if not s.ref_visible:
            return
        upto = len(lesson.steps) - 1 if s.ref_final else s.index
        built = False
        for st in lesson.steps[:upto + 1]:
            if st.ref:
                st.ref(R)
                built = True
        if built:
            R.place(s.ref_mode, lesson.ref_offset, lesson.ref_label_z)
        s.ref_error = ""
    except Exception:
        s.ref_error = traceback.format_exc(limit=3)
        traceback.print_exc()


def remove_reference(scene=None):
    coll = bpy.data.collections.get(REF_COLL)
    if coll is None:
        return
    for ob in list(coll.all_objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
        elif isinstance(data, bpy.types.Curve) and data.users == 0:
            bpy.data.curves.remove(data)
    for m in list(bpy.data.materials):
        if m.name.startswith("REF ") and m.users == 0:
            bpy.data.materials.remove(m)
    bpy.data.collections.remove(coll)


# ---------------------------------------------------------------------------
# Starting / stopping
# ---------------------------------------------------------------------------

def start(lesson, context=None, new_scene=True, resume_index=0):
    """Begin `lesson`. Creates a fresh scene so the learner's work is safe."""
    global SESSION
    stop(keep_reference=False)
    context = context or bpy.context
    win = getattr(context, "window", None)
    if new_scene and win is not None:
        if context.object and context.object.mode != 'OBJECT':
            try:
                bpy.ops.object.mode_set(mode='OBJECT')
            except Exception:
                pass
        scn = bpy.data.scenes.new("Lesson · " + lesson.title)
        win.scene = scn
    else:
        scn = context.scene
    SESSION = Session(lesson, scn)
    if lesson.setup:
        try:
            lesson.setup(SESSION)
        except Exception:
            traceback.print_exc()
    SESSION.goto(resume_index)
    ensure_timer()
    tag_redraw()
    return SESSION


def stop(keep_reference=False):
    global SESSION
    s = SESSION
    if s is not None:
        try:
            if not keep_reference:
                remove_reference()
            if SESSION_KEY in s.scene:
                del s.scene[SESSION_KEY]
        except Exception:
            pass
    SESSION = None
    tag_redraw()


def restore_from_file():
    """After loading a .blend: resume a lesson stored in the active scene."""
    global SESSION
    from . import lessons
    try:
        win = bpy.context.window_manager.windows[0]
        scn = win.scene
    except Exception:
        scn = bpy.context.scene
    raw = scn.get(SESSION_KEY) if scn else None
    if not raw:
        SESSION = None
        return
    try:
        d = json.loads(raw)
        lesson = lessons.by_id(d["lesson"])
        if lesson is None:
            return
        s = Session(lesson, scn)
        s.roles = d.get("roles", {})
        s.data = d.get("data", {})
        s.ref_mode = d.get("ref_mode", 'SIDE')
        s.ref_visible = d.get("ref_visible", True)
        SESSION = s
        s.index = min(d.get("index", 0), s.total - 1)
        s.enter()
        ensure_timer()
    except Exception:
        traceback.print_exc()


# ---------------------------------------------------------------------------
# Timer: watches the scene and ticks steps off
# ---------------------------------------------------------------------------

def prefs():
    try:
        return bpy.context.preferences.addons[__package__].preferences
    except Exception:
        return None


_INTERACTIVE_PREFIXES = (
    "TRANSFORM_OT", "MESH_OT", "OBJECT_OT", "VIEW3D_OT", "SCULPT_OT", "PAINT_OT", "ARMATURE_OT",
    "POSE_OT", "CURVE_OT", "NODE_OT", "UV_OT", "IMAGE_OT", "SEQUENCER_OT", "GRAPH_OT", "ACTION_OT",
    "GREASE_PENCIL_OT", "GPENCIL_OT", "FONT_OT", "SCREEN_OT_animation_play", "ANIM_OT",
)


def user_is_busy():
    """True while the learner is in the middle of an interactive operation
    (dragging a move, extruding, sculpting a stroke, orbiting...). Values seen
    mid-operation are temporary, so steps must not be judged or advanced then."""
    wm = bpy.context.window_manager
    if wm is None:
        return False
    for win in wm.windows:
        try:
            ops = win.modal_operators
        except AttributeError:
            return False
        for op in ops:
            if op.bl_idname.startswith(_INTERACTIVE_PREFIXES) and op.bl_idname != "SCREEN_OT_animation_play":
                return True
    return False


def tick():
    s = SESSION
    if s is None:
        return 0.5
    try:
        if user_is_busy():
            # Hold any pending advance until the operation is confirmed/cancelled.
            if s.advance_at:
                s.advance_at = max(s.advance_at, time.time() + 0.4)
            return 0.2
        now = time.time()
        if s.advance_at and now >= s.advance_at:
            s.advance_at = 0.0
            s.next()
            tag_redraw()
            return 0.3
        if not s.passed:
            res = s.evaluate()
            if res:
                s.passed = True
                s.passed_at = now
                p = prefs()
                auto = True if p is None else p.auto_advance
                if auto and s.index < s.total - 1:
                    s.advance_at = now + (p.advance_delay if p else 1.2)
                tag_redraw()
    except Exception:
        traceback.print_exc()
    return 0.3


def ensure_timer():
    if not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=0.3, persistent=True)


def tag_redraw():
    wm = bpy.context.window_manager
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            area.tag_redraw()
