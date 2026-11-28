"""Learn to Blender - interactive, step-by-step lessons that run inside Blender.

Open the 3D Viewport sidebar (N) and pick the "Learn" tab.
"""

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from . import engine, overlay, ui, lessons  # noqa: F401  (lessons: load the curriculum at enable time)


class LTB_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    auto_advance: BoolProperty(
        name="Auto-advance", default=True,
        description="Move to the next step automatically when a step's check passes")
    advance_delay: FloatProperty(
        name="Advance delay", default=1.2, min=0.0, max=5.0, subtype='TIME_ABSOLUTE', unit='TIME_ABSOLUTE',
        description="Seconds to show the 'Done!' message before moving on")
    hud_scale: FloatProperty(name="Overlay size", default=1.0, min=0.6, max=2.0)
    hud_compact: BoolProperty(
        name="Compact overlay", default=False,
        description="Only show the first paragraph of each instruction in the viewport")
    hud_position: EnumProperty(
        name="Overlay position", default='BOTTOM_LEFT',
        items=[('BOTTOM_LEFT', "Bottom Left", ""), ('TOP_LEFT', "Top Left", ""),
               ('BOTTOM_RIGHT', "Bottom Right", ""), ('TOP_RIGHT', "Top Right", "")])

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "auto_advance")
        sub = col.row()
        sub.active = self.auto_advance
        sub.prop(self, "advance_delay")
        col.separator()
        col.prop(self, "hud_position")
        col.prop(self, "hud_scale")
        col.prop(self, "hud_compact")
        col.separator()
        col.label(text="Open the 3D Viewport sidebar (N) > Learn tab to begin.", icon='INFO')


@persistent
def _on_load_pre(*_):
    engine.SESSION = None


@persistent
def _on_load_post(*_):
    engine.restore_from_file()


def register():
    bpy.utils.register_class(LTB_Preferences)
    bpy.types.WindowManager.ltb_show_hud = BoolProperty(
        name="Viewport Instructions", default=True,
        description="Show the current instruction inside the 3D Viewport")
    bpy.types.WindowManager.ltb_open_tracks = StringProperty(default="Foundations")
    ui.register()
    overlay.register()
    bpy.app.handlers.load_pre.append(_on_load_pre)
    bpy.app.handlers.load_post.append(_on_load_post)
    engine.ensure_timer()


def unregister():
    engine.stop(keep_reference=True)
    if bpy.app.timers.is_registered(engine.tick):
        bpy.app.timers.unregister(engine.tick)
    for lst, fn in ((bpy.app.handlers.load_pre, _on_load_pre), (bpy.app.handlers.load_post, _on_load_post)):
        if fn in lst:
            lst.remove(fn)
    overlay.unregister()
    ui.unregister()
    del bpy.types.WindowManager.ltb_show_hud
    del bpy.types.WindowManager.ltb_open_tracks
    bpy.utils.unregister_class(LTB_Preferences)
