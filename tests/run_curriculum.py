"""Headless curriculum test.

Runs every lesson: for each step, checks that the step's check does NOT pass
before the solution, runs the tutor's "Show Me" solution, and checks that the
check then passes. Also builds the reference model at every step.

    flatpak run org.blender.Blender -b --factory-startup --python tests/run_curriculum.py -- [lesson_id ...]
"""

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("LTB_PROGRESS_DIR", os.path.join(ROOT, ".scratch", "progress"))

import bpy  # noqa: E402

import learn_to_blender as ltb  # noqa: E402

try:
    bpy.ops.preferences.addon_enable(module='cycles')
except Exception as e:
    print('cycles not available', e)

ltb.register()
from learn_to_blender import engine, lessons  # noqa: E402

# Optional: MPFB for the people lessons. LTB_MPFB_HOME points at an MPFB user-data folder with the CC0 packs.
if os.environ.get("LTB_MPFB_HOME"):
    import addon_utils
    try:
        addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
        bpy.context.preferences.addons["bl_ext.user_default.mpfb"].preferences.mpfb_user_data = \
            os.environ["LTB_MPFB_HOME"]
    except Exception as e:
        print("MPFB not available", e)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
only = set()
for a in argv:
    if a.startswith("-"):
        continue
    les, _ = lessons.by_code(a)
    only.add(les.id if les else a)

if "--list" in argv:
    for les in lessons.ALL:
        print(f"L{les.number:<3} {les.id:<22} {les.title}")
        for i, st in enumerate(les.steps):
            print(f"      {lessons.code(les, i):<8} {st.title}")
    raise SystemExit

if "--list-md" in argv:
    # Markdown for LESSONS.md, grouped by track. Lines are prefixed so build.sh can
    # separate them from Blender's own console output.
    def md(line=""):
        print("LTBMD:" + line)
    by_track = {}
    for les in lessons.ALL:
        by_track.setdefault(les.track, []).append(les)
    for tr in lessons.TRACKS:
        group = by_track.get(tr.name, [])
        if not group:
            continue
        nums = [l.number for l in group]
        runs, start = [], nums[0]
        for a, b in zip(nums, nums[1:] + [None]):
            if b != a + 1:
                runs.append(f"L{start}" if start == a else f"L{start}–L{a}")
                start = b
        span = ", ".join(runs)
        md(f"## {tr.number} · {tr.name} ({span})")
        md()
        md(tr.blurb)
        md()
        md("```text")
        for les in group:
            md(f"L{les.number:<3} {les.title}")
            for i, st in enumerate(les.steps):
                md(f"      {lessons.code(les, i):<8} {st.title}")
        md("```")
        md()
    raise SystemExit
verbose = "-v" in argv


def clean_scene():
    scn = bpy.context.scene
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(scn.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(scn.collection.children):
        scn.collection.children.unlink(c)
    for k in list(scn.keys()):
        del scn[k]
    ts = scn.tool_settings
    ts.use_snap = False
    ts.use_proportional_edit = False
    ts.transform_pivot_point = 'MEDIAN_POINT'
    scn.frame_current = 1
    if hasattr(scn, "compositing_node_group"):
        scn.compositing_node_group = None
    for ng in list(bpy.data.node_groups):
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)


problems = []
weak = []
total_steps = 0
for lesson in lessons.ALL:
    if only and lesson.id not in only:
        continue
    clean_scene()
    try:
        s = engine.start(lesson, bpy.context, new_scene=False)
    except Exception:
        problems.append((lesson.id, "start", traceback.format_exc()))
        continue
    for i in range(1, len(lesson.steps) - 1):
        s.goto(i)
        st = s.step
        total_steps += 1
        if s.ref_error:
            problems.append((lesson.id, f"{i} {st.title} [reference]", s.ref_error))
        if st.check is None:
            continue
        if st.interactive:
            if st.solve and verbose:
                print("  (interactive, skipped)", st.title)
            continue
        bpy.context.view_layer.update()
        pre = s.evaluate()
        if pre:
            weak.append((lesson.id, i, st.title))
        if st.solve is None and not st.checklist:   # manual checklists are ticked by Show Me
            problems.append((lesson.id, f"{i} {st.title}", "check step has no solve"))
            continue
        try:
            s.solve()
        except Exception:
            problems.append((lesson.id, f"{i} {st.title} [solve]", traceback.format_exc()))
            continue
        bpy.context.view_layer.update()
        ok = s.evaluate()
        if not ok:
            problems.append((lesson.id, f"{i} {st.title} [check failed after solve]", s.last_error or ""))
        elif verbose:
            print("  ok", lesson.id, i, st.title)
    # final reference
    s.ref_final = True
    engine.rebuild_reference(s)
    if s.ref_error:
        problems.append((lesson.id, "final reference", s.ref_error))
    engine.stop()
    print(f"[done] {lesson.id}")

print("\n==== SUMMARY ====")
print(f"lessons: {len([l for l in lessons.ALL if not only or l.id in only])}  steps: {total_steps}")
for w in weak:
    print("WEAK (passes before solve):", w)
for p in problems:
    print("PROBLEM:", p[0], "|", p[1])
    if p[2]:
        print("   ", p[2].strip().replace("\n", "\n    ")[-1200:])
print("RESULT:", "FAIL" if problems else "PASS")
