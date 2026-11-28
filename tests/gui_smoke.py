"""GUI smoke test: opens Blender, starts lessons, screenshots the UI, quits.

Pass a .blend before --python to skip the splash screen; LTB_FRAME=<distance> frames work + reference;
LTB_CAMVIEW=1 looks through the camera, LTB_SHADING=MATERIAL|RENDERED sets shading, LTB_WAIT=<s> delays the shot.

    flatpak run org.blender.Blender --factory-startup --python tests/gui_smoke.py -- lesson_id [lesson_id...]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("LTB_PROGRESS_DIR", os.path.join(ROOT, ".scratch", "progress"))
OUT = os.path.join(ROOT, ".scratch", "shots")
os.makedirs(OUT, exist_ok=True)
import bpy
import learn_to_blender as ltb
ltb.register()
if os.environ.get("LTB_FRAME"):
    # Screenshot mode: scripts can't switch sidebar tabs, so show the Learn panels in the Item tab.
    from learn_to_blender import ui as _ui
    for c in _ui.classes:
        if getattr(c, "bl_space_type", None) == 'VIEW_3D' and hasattr(c, "bl_category"):
            bpy.utils.unregister_class(c)
            c.bl_category = "Item"
            c.bl_order = -10
            bpy.utils.register_class(c)
from learn_to_blender import engine

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
plan = []  # (lesson, step)
for a in argv or ["model_house:3"]:
    lid, _, st = a.partition(":")
    plan.append((lid, int(st or 1)))
errors = []


def ctx():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return win, area, region


def open_sidebar():
    win, area, region = ctx()
    area.spaces.active.show_region_ui = True
    ui = next(r for r in area.regions if r.type == 'UI')
    try:
        ui.active_panel_category = "Learn"
    except Exception as e:
        print("cannot set tab:", e)


def run():
    if not plan:
        bpy.ops.wm.quit_blender()
        return None
    lid, st = plan.pop(0)
    win, area, region = ctx()
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.ltb.start(lesson_id=lid)
        s = engine.get()
        for i in range(1, st):
            s.goto(i)
            try:
                with bpy.context.temp_override(window=win, area=area, region=region):
                    s.solve()
            except Exception as e:
                print("solve failed", e)
        s.goto(st)
    open_sidebar()
    if os.environ.get("LTB_FRAME"):
        with bpy.context.temp_override(window=win, area=area, region=region):
            bpy.ops.ltb.frame(target='BOTH')
            rv = area.spaces.active.region_3d
            rv.view_distance = float(os.environ["LTB_FRAME"])
            if os.environ.get("LTB_GHOST"):
                bpy.ops.ltb.ref(action='GHOST')
                bpy.ops.ltb.frame(target='WORK')
    sp = area.spaces.active
    if os.environ.get("LTB_SHADING"):
        sp.shading.type = os.environ["LTB_SHADING"]
    if os.environ.get("LTB_CAMVIEW"):
        sp.region_3d.view_perspective = 'CAMERA'
        sp.overlay.show_overlays = True
        with bpy.context.temp_override(window=win, area=area, region=region):
            bpy.ops.view3d.view_center_camera()
    bpy.app.timers.register(lambda: shot(lid, st), first_interval=float(os.environ.get("LTB_WAIT", "1.5")))
    return None


def shot(lid, st):
    win, area, region = ctx()
    path = os.path.join(OUT, f"{lid}_{st}.png")
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=path)
    print("SHOT", path)
    bpy.app.timers.register(run, first_interval=0.3)
    return None


bpy.app.timers.register(lambda: (open_sidebar(), run())[1], first_interval=2.0)
