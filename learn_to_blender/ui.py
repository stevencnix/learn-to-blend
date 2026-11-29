"""Operators and sidebar panels (N panel > "Learn" tab)."""

import textwrap

import bpy
from bpy.props import StringProperty, BoolProperty, IntProperty

from . import assets, engine, lessons


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------

class LTB_OT_start(bpy.types.Operator):
    """Start this lesson in a fresh scene (your other scenes are left untouched)"""
    bl_idname = "ltb.start"
    bl_label = "Start Lesson"
    bl_options = {'REGISTER'}

    lesson_id: StringProperty()
    resume: BoolProperty(default=False)
    fresh: BoolProperty(default=False, description="Start this project chapter from a fresh checkpoint scene")

    def execute(self, context):
        lesson = lessons.by_id(self.lesson_id)
        if lesson is None:
            self.report({'ERROR'}, "Unknown lesson " + self.lesson_id)
            return {'CANCELLED'}
        idx = 0
        if self.resume:
            idx = min(engine.progress()["reached"].get(lesson.id, 0), len(lesson.steps) - 1)
            # replay setup-dependent steps from the start of the lesson if they need roles
            idx = 0 if idx < 2 else idx
        engine.start(lesson, context, new_scene=True, resume_index=0, fresh=self.fresh)
        if idx:
            s = engine.get()
            for i in range(1, idx):
                s.index = i
                st = s.step
                if st.solve and not st.interactive:
                    try:
                        s.enter()
                        s.solve()
                    except Exception as e:
                        print("Learn to Blender: resume replay failed at step", i, e)
                        break
            s.goto(idx)
        self.report({'INFO'}, f"Lesson started: {lesson.title}")
        return {'FINISHED'}


class LTB_OT_next(bpy.types.Operator):
    """Go to the next step"""
    bl_idname = "ltb.next"
    bl_label = "Next"

    def execute(self, context):
        s = engine.get()
        if s:
            s.next()
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_prev(bpy.types.Operator):
    """Go back one step (your scene is not changed)"""
    bl_idname = "ltb.prev"
    bl_label = "Back"

    def execute(self, context):
        s = engine.get()
        if s:
            s.prev()
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_skip(bpy.types.Operator):
    """Have the tutor do this step for you, then continue"""
    bl_idname = "ltb.skip"
    bl_label = "Skip Step"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        s = engine.get()
        if s is None:
            return {'CANCELLED'}
        try:
            s.solve()
        except Exception as e:
            self.report({'WARNING'}, f"Couldn't auto-complete: {_explain(s, e)}")
        s.next()
        engine.tag_redraw()
        return {'FINISHED'}


def _explain(s, e):
    """A learner-friendly reason for a failed Show Me: offline lessons say how to go online."""
    if isinstance(e, assets.OfflineError) or (s.lesson.online and not assets.online_ok()):
        return ("this lesson needs free assets from the internet. Turn on Edit > Preferences > System > Network > "
                "Allow Online Access, then try again.")
    return str(e)


class LTB_OT_open_network_prefs(bpy.types.Operator):
    """Open Preferences at the System section, where Allow Online Access is"""
    bl_idname = "ltb.open_network_prefs"
    bl_label = "Open Preferences"

    def execute(self, context):
        try:
            context.preferences.active_section = 'SYSTEM'
        except (AttributeError, TypeError):
            pass
        bpy.ops.screen.userpref_show('INVOKE_DEFAULT')
        return {'FINISHED'}


class LTB_OT_show_me(bpy.types.Operator):
    """Let the tutor perform this step on your scene so you can see the result.
Ctrl+Z undoes it if you want to try yourself"""
    bl_idname = "ltb.show_me"
    bl_label = "Show Me"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        s = engine.get()
        return s is not None and s.step.solve is not None

    def execute(self, context):
        s = engine.get()
        try:
            s.solve()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.report({'WARNING'}, f"Show Me failed: {_explain(s, e)}")
            return {'CANCELLED'}
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_tick(bpy.types.Operator):
    """Tick this item when you're happy with it"""
    bl_idname = "ltb.tick"
    bl_label = "Tick"
    index: IntProperty()

    def execute(self, context):
        s = engine.get()
        if s:
            s.tick(self.index)
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_fix_mode(bpy.types.Operator):
    """Switch to the mode this step needs"""
    bl_idname = "ltb.fix_mode"
    bl_label = "Fix Mode"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        from . import helpers as H
        s = engine.get()
        if s is None or not s.step.mode:
            return {'CANCELLED'}
        ob = H.active(s)
        if ob is not None:
            try:
                with s.override():
                    bpy.ops.object.mode_set(mode=s.step.mode)
            except Exception as e:
                self.report({'WARNING'}, f"Couldn't switch mode: {e}")
                return {'CANCELLED'}
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_restart_step(bpy.types.Operator):
    """Restart this step (re-records the starting point for its check)"""
    bl_idname = "ltb.restart_step"
    bl_label = "Restart Step"

    def execute(self, context):
        s = engine.get()
        if s:
            s.enter()
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_goto(bpy.types.Operator):
    """Jump to this step"""
    bl_idname = "ltb.goto"
    bl_label = "Go To Step"
    index: IntProperty()

    def execute(self, context):
        s = engine.get()
        if s:
            s.goto(self.index)
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_exit(bpy.types.Operator):
    """Leave the lesson. Your lesson scene stays, the reference model is removed"""
    bl_idname = "ltb.exit"
    bl_label = "Exit Lesson"

    def execute(self, context):
        engine.stop(keep_reference=False)
        return {'FINISHED'}


class LTB_OT_next_lesson(bpy.types.Operator):
    """Start the next lesson in the curriculum"""
    bl_idname = "ltb.next_lesson"
    bl_label = "Next Lesson"

    def execute(self, context):
        s = engine.get()
        if s is None:
            return {'CANCELLED'}
        nxt = lessons.next_after(s.lesson.id)
        if nxt is None:
            self.report({'INFO'}, "That was the last lesson - you finished the curriculum!")
            engine.stop()
            return {'FINISHED'}
        engine.start(nxt, context, new_scene=True)
        return {'FINISHED'}


class LTB_OT_toggle_hint(bpy.types.Operator):
    """Show or hide the hint for this step"""
    bl_idname = "ltb.toggle_hint"
    bl_label = "Hint"

    def execute(self, context):
        s = engine.get()
        if s:
            s.show_hint = not s.show_hint
        return {'FINISHED'}


class LTB_OT_copy_text(bpy.types.Operator):
    """Copy this to the clipboard (paste it with Ctrl V)"""
    bl_idname = "ltb.copy_text"
    bl_label = "Copy"

    text: bpy.props.StringProperty()

    def execute(self, context):
        context.window_manager.clipboard = self.text
        self.report({'INFO'}, f"Copied: {self.text}")
        return {'FINISHED'}


class LTB_OT_step_action(bpy.types.Operator):
    """Run this step's helper (for example, download the free assets it needs)"""
    bl_idname = "ltb.step_action"
    bl_label = "Step Action"
    bl_options = {'REGISTER', 'UNDO'}

    index: IntProperty()

    def execute(self, context):
        s = engine.get()
        if not s or self.index >= len(s.step.actions):
            return {'CANCELLED'}
        label, fn = s.step.actions[self.index]
        context.window.cursor_set('WAIT')
        try:
            with s.override():
                fn(s)
        except Exception as e:
            self.report({'ERROR'}, f"{label}: {_explain(s, e)}")
            return {'CANCELLED'}
        finally:
            context.window.cursor_set('DEFAULT')
        self.report({'INFO'}, f"Done: {label}")
        engine.tag_redraw()
        return {'FINISHED'}


class LTB_OT_ref(bpy.types.Operator):
    """Change how the reference model is shown"""
    bl_idname = "ltb.ref"
    bl_label = "Reference"
    bl_options = {'REGISTER', 'UNDO'}

    action: StringProperty()  # TOGGLE, SIDE, GHOST, FINAL, CURRENT, REBUILD

    def execute(self, context):
        s = engine.get()
        if s is None:
            return {'CANCELLED'}
        a = self.action
        if a == 'TOGGLE':
            s.ref_visible = not s.ref_visible
        elif a in {'SIDE', 'GHOST'}:
            s.ref_mode = a
        elif a == 'FINAL':
            s.ref_final = True
        elif a == 'CURRENT':
            s.ref_final = False
        engine.rebuild_reference(s)
        s.persist()
        return {'FINISHED'}


class LTB_OT_frame(bpy.types.Operator):
    """Point the viewport at the reference model or at your own work"""
    bl_idname = "ltb.frame"
    bl_label = "Frame"
    target: StringProperty(default='REF')  # REF or WORK or BOTH

    def execute(self, context):
        from . import helpers as H
        s = engine.get()
        if s is None:
            return {'CANCELLED'}
        area, sp, rv = H.view3d(s)
        if rv is None:
            return {'CANCELLED'}
        off = s.lesson.ref_offset if s.ref_mode == 'SIDE' else s.lesson.ref_offset * 0
        if self.target == 'REF':
            rv.view_location = off
        elif self.target == 'WORK':
            rv.view_location = (0, 0, 0)
        else:
            rv.view_location = off * 0.5
            rv.view_distance = max(rv.view_distance, off.length * 1.6 + 6)
        area.tag_redraw()
        return {'FINISHED'}


class LTB_OT_switch_workspace(bpy.types.Operator):
    """Switch to a workspace tab (if it exists in this file)"""
    bl_idname = "ltb.workspace"
    bl_label = "Go to Workspace"
    name: StringProperty()

    def execute(self, context):
        ws = bpy.data.workspaces.get(self.name)
        if ws is None:
            self.report({'WARNING'}, f"No '{self.name}' workspace in this file. Use the + next to the tabs to add it.")
            return {'CANCELLED'}
        context.window.workspace = ws
        return {'FINISHED'}


class LTB_OT_toggle_track(bpy.types.Operator):
    """Expand or collapse this track"""
    bl_idname = "ltb.toggle_track"
    bl_label = "Toggle Track"
    track: StringProperty()

    def execute(self, context):
        wm = context.window_manager
        opened = set(filter(None, wm.ltb_open_tracks.split("|")))
        opened ^= {self.track}
        wm.ltb_open_tracks = "|".join(sorted(opened))
        return {'FINISHED'}


class LTB_OT_reset_progress(bpy.types.Operator):
    """Forget which lessons you have completed"""
    bl_idname = "ltb.reset_progress"
    bl_label = "Reset Progress"

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        engine.reset_progress()
        return {'FINISHED'}


class LTB_OT_mark_done(bpy.types.Operator):
    """Mark a lesson as completed without doing it (e.g. you already know it)"""
    bl_idname = "ltb.mark_done"
    bl_label = "Mark Done"
    lesson_id: StringProperty()

    def execute(self, context):
        if engine.is_completed(self.lesson_id):
            engine.progress()["completed"].pop(self.lesson_id, None)
            engine.save_progress()
        else:
            engine.mark_completed(self.lesson_id)
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def wrap(layout, text, context, icon=None, scale=1.0, alert=False):
    width = context.region.width if context.region else 300
    chars = max(18, int(width / (7.0 * context.preferences.system.ui_scale)))
    col = layout.column(align=True)
    col.scale_y = 0.85 * scale
    col.alert = alert
    first = True
    for para in text.split("\n"):
        if not para.strip():
            col.separator(factor=0.6)
            continue
        for ln in textwrap.wrap(para, chars) or [""]:
            if first and icon:
                col.label(text=ln, icon=icon)
            else:
                col.label(text=ln)
            first = False
    return col


def draw_catalog(layout, context):
    wm = context.window_manager
    prog = engine.progress()
    done = len([l for l in lessons.ALL if l.id in prog["completed"]])
    total = len(lessons.ALL)

    head = layout.column(align=True)
    head.label(text="Learn Blender, step by step", icon='HELP')
    head.progress(factor=done / max(1, total), type='BAR', text=f"{done} / {total} lessons complete")

    s = engine.get()
    if s is not None:
        layout.label(text="A lesson is running in another scene.", icon='INFO')

    opened = set(filter(None, wm.ltb_open_tracks.split("|")))
    for track in lessons.TRACKS:
        tl = [l for l in lessons.ALL if l.track == track.name]
        if not tl:
            continue
        tdone = sum(1 for l in tl if l.id in prog["completed"])
        box = layout.box()
        row = box.row(align=True)
        is_open = track.name in opened
        row.operator("ltb.toggle_track", text="", icon='DOWNARROW_HLT' if is_open else 'RIGHTARROW',
                     emboss=False).track = track.name
        row.operator("ltb.toggle_track", text=f"{track.number}. {track.name}", emboss=False).track = track.name
        row.label(text=f"{tdone}/{len(tl)}", icon='CHECKMARK' if tdone == len(tl) else 'NONE')
        if not is_open:
            continue
        if track.blurb:
            wrap(box, track.blurb, context, scale=0.9)
        for l in tl:
            r = box.row(align=True)
            complete = l.id in prog["completed"]
            reached = prog["reached"].get(l.id, 0)
            icon = 'CHECKBOX_HLT' if complete else engine.LEVEL_ICONS.get(l.level, 'DOT')
            op = r.operator("ltb.start", text=f"L{l.number}  {l.title}", icon=icon)
            op.lesson_id = l.id
            op.resume = False
            if not complete and 1 < reached < len(l.steps) - 1:
                op2 = r.operator("ltb.start", text="", icon='PLAY')
                op2.lesson_id = l.id
                op2.resume = True
            if l.project and l.chapter > 1:
                op3 = r.operator("ltb.start", text="", icon='FILE_REFRESH')
                op3.lesson_id = l.id
                op3.fresh = True
            sub = box.row()
            sub.scale_y = 0.7
            sub.label(text=f"     {engine.LEVELS[l.level]} · ~{l.minutes} min · {len(l.steps) - 2} steps")
    layout.separator()
    layout.label(text="Project chapters continue in your project scene;", icon='FILE_REFRESH')
    layout.label(text="the refresh button starts one from a fresh checkpoint.")
    layout.label(text="Level colours:", icon='INFO')
    grid = layout.grid_flow(columns=2, align=True)
    for lv, name in engine.LEVELS.items():
        grid.label(text=name, icon=engine.LEVEL_ICONS[lv])
    layout.operator("ltb.reset_progress", icon='TRASH')


def draw_step(layout, context, compact=False):
    s = engine.get()
    st = s.step
    lesson = s.lesson

    col = layout.column(align=True)
    row = col.row()
    row.label(text=lesson.title, icon=engine.LEVEL_ICONS.get(lesson.level, 'DOT'))
    row.operator("ltb.exit", text="", icon='X', emboss=False)
    col.progress(factor=s.index / max(1, s.total - 1), type='BAR',
                 text=f"{s.code}  ·  Step {s.index + 1} of {s.total}")

    if lesson.online and not assets.online_ok():
        warn = layout.box()
        warn.alert = True
        wrap(warn, "This lesson downloads free CC0 assets. Turn on Allow Online Access in Preferences > System > "
                   "Network, or Show Me can't fetch them.", context, icon='ERROR')
        warn.operator("ltb.open_network_prefs", icon='PREFERENCES')

    box = layout.box()
    head = box.row()
    head.label(text=st.title, icon='CHECKMARK' if s.passed else ('TEXT' if st.check is None else 'RADIOBUT_OFF'))
    wrap(box, st.text, context)
    if st.keys or st.menu:
        kb = box.column(align=True)
        if st.keys:
            wrap(kb, st.keys, context, icon='KEYINGSET')
        if st.menu:
            wrap(kb, st.menu, context, icon='COLLAPSEMENU')
    if st.checklist:
        cb = box.box()
        cb.label(text="Checklist", icon='CHECKBOX_HLT')
        for i, (label, done, manual) in enumerate(s.checklist_state()):
            row = cb.row()
            if manual:
                row.operator("ltb.tick", text=label, icon='CHECKBOX_HLT' if done else 'CHECKBOX_DEHLT',
                             emboss=False).index = i
            else:
                row.label(text=label, icon='CHECKMARK' if done else 'RADIOBUT_OFF')
        cb.label(text="Ticked boxes are yours to judge; the others are checked for you.", icon='INFO')
    for i, (label, _fn) in enumerate(st.actions):
        box.operator("ltb.step_action", text=label, icon='IMPORT').index = i
    if st.copy:
        label, fn = st.copy
        try:
            text = fn(s)
        except Exception:
            text = ""
        if text:
            box.operator("ltb.copy_text", text=label, icon='COPYDOWN').text = text
    if st.tip:
        tb = box.box()
        wrap(tb, "Pro tip: " + st.tip, context, icon='LIGHT', scale=0.95)

    if s.passed:
        box.label(text="Done!" + (" Moving on…" if s.advance_at else ""), icon='CHECKMARK')
    elif st.check is not None:
        box.label(text="Waiting for you…", icon='TIME')

    warn = s.warning()
    if warn:
        wb = box.box()
        wrap(wb, warn, context, icon='ERROR', alert=True)
        wb.operator("ltb.fix_mode", text=f"Back to {engine.MODE_NAMES.get(st.mode, st.mode.title())}",
                    icon='OBJECT_DATAMODE')

    if st.hint:
        hr = box.row()
        hr.operator("ltb.toggle_hint", text="Hide Hint" if s.show_hint else "Show Hint",
                    icon='HIDE_OFF' if s.show_hint else 'QUESTION')
        if s.show_hint:
            wrap(box, st.hint, context, scale=0.95)

    nav = layout.row(align=True)
    nav.scale_y = 1.3
    nav.enabled = True
    sub = nav.row(align=True)
    sub.enabled = s.index > 0
    sub.operator("ltb.prev", text="", icon='TRIA_LEFT')
    if st.solve:
        nav.operator("ltb.show_me", icon='PLAY')
    if s.index < s.total - 1:
        if st.check is None or s.passed:
            nav.operator("ltb.next", text="Next", icon='TRIA_RIGHT')
        else:
            nav.operator("ltb.skip", text="Skip", icon='FF')
    else:
        nav.operator("ltb.next_lesson", text="Next Lesson", icon='FORWARD')

    if lesson.workspace and s.index == 1 and context.workspace and context.workspace.name != lesson.workspace:
        layout.operator("ltb.workspace", text=f"Open {lesson.workspace} workspace",
                        icon='WORKSPACE').name = lesson.workspace

    if s.last_error and context.preferences.view.show_developer_ui:
        eb = layout.box()
        wrap(eb, "Check error (developer):\n" + s.last_error[-400:], context, alert=True, scale=0.8)

    if compact:
        return

    if lesson.has_reference:
        rb = layout.box()
        r = rb.row(align=True)
        r.label(text="Reference model", icon='MESH_MONKEY')
        r.operator("ltb.ref", text="", icon='HIDE_OFF' if s.ref_visible else 'HIDE_ON',
                   emboss=False).action = 'TOGGLE'
        if s.ref_visible:
            r = rb.row(align=True)
            r.operator("ltb.ref", text="Beside", depress=s.ref_mode == 'SIDE').action = 'SIDE'
            r.operator("ltb.ref", text="Ghost", depress=s.ref_mode == 'GHOST').action = 'GHOST'
            r = rb.row(align=True)
            r.operator("ltb.ref", text="This Step", depress=not s.ref_final).action = 'CURRENT'
            r.operator("ltb.ref", text="Finished", depress=s.ref_final).action = 'FINAL'
            r = rb.row(align=True)
            r.operator("ltb.frame", text="View Ref", icon='ZOOM_SELECTED').target = 'REF'
            r.operator("ltb.frame", text="View Mine", icon='ZOOM_SELECTED').target = 'WORK'
            r.operator("ltb.frame", text="", icon='ZOOM_ALL').target = 'BOTH'
        if s.ref_error and context.preferences.view.show_developer_ui:
            wrap(rb, s.ref_error[-300:], context, alert=True, scale=0.8)


def draw_outline(layout, context):
    s = engine.get()
    col = layout.column(align=True)
    for i, st in enumerate(s.lesson.steps):
        if i == s.index:
            icon = 'TRIA_RIGHT'
        elif i < s.index or i in s.completed_steps:
            icon = 'CHECKMARK'
        else:
            icon = 'DOT'
        op = col.operator("ltb.goto", text=f"S{i + 1}. {st.title}", icon=icon, emboss=i == s.index,
                          depress=i == s.index)
        op.index = i


# ---------------------------------------------------------------------------
# Panels (generated for several editors so lessons follow you around)
# ---------------------------------------------------------------------------

def _in_lesson_scene(context):
    s = engine.get()
    return s is not None and context.scene and context.scene.name == s.scene_name


class _Base:
    bl_region_type = 'UI'
    bl_category = "Learn"


def _make_panels(space, full):
    sid = space.lower()

    class Catalog(_Base, bpy.types.Panel):
        bl_space_type = space
        bl_idname = f"LTB_PT_{sid}_catalog"
        bl_label = "Lessons"

        @classmethod
        def poll(cls, context):
            return not _in_lesson_scene(context)

        def draw(self, context):
            draw_catalog(self.layout, context)

    class StepPanel(_Base, bpy.types.Panel):
        bl_space_type = space
        bl_idname = f"LTB_PT_{sid}_step"
        bl_label = "Current Step"

        @classmethod
        def poll(cls, context):
            return _in_lesson_scene(context)

        def draw_header_preset(self, context):
            self.layout.prop(context.window_manager, "ltb_show_hud", text="", icon='OVERLAY')

        def draw(self, context):
            draw_step(self.layout, context, compact=not full)

    class Outline(_Base, bpy.types.Panel):
        bl_space_type = space
        bl_idname = f"LTB_PT_{sid}_outline"
        bl_label = "All Steps"
        bl_options = {'DEFAULT_CLOSED'}

        @classmethod
        def poll(cls, context):
            return _in_lesson_scene(context)

        def draw(self, context):
            draw_outline(self.layout, context)

    for c in (Catalog, StepPanel, Outline):
        c.__name__ = c.bl_idname
    return [Catalog, StepPanel, Outline] if full else [StepPanel, Outline]


classes = [
    LTB_OT_start, LTB_OT_next, LTB_OT_prev, LTB_OT_skip, LTB_OT_show_me, LTB_OT_restart_step, LTB_OT_fix_mode, LTB_OT_tick,
    LTB_OT_goto, LTB_OT_exit, LTB_OT_next_lesson, LTB_OT_toggle_hint, LTB_OT_ref, LTB_OT_frame,
    LTB_OT_switch_workspace, LTB_OT_copy_text, LTB_OT_step_action, LTB_OT_open_network_prefs, LTB_OT_toggle_track, LTB_OT_reset_progress, LTB_OT_mark_done,
]
classes += _make_panels('VIEW_3D', True)
for _sp in ('NODE_EDITOR', 'IMAGE_EDITOR', 'SEQUENCE_EDITOR', 'TEXT_EDITOR', 'GRAPH_EDITOR',
            'DOPESHEET_EDITOR'):
    classes += _make_panels(_sp, False)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
