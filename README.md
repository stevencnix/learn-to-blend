# Learn to Blender

Interactive, step-by-step Blender lessons that run **inside Blender**. You don't switch back and forth to a video.

* **Instructions in the viewport.** The current step, its shortcut keys and its menu path appear in a panel in the corner of the 3D viewport.
* **Automatic checking.** The tutor watches your scene. When you've done a step it shows ✓ Done! and moves to the next step.
* **Show Me.** If you're stuck, the tutor does the step on your own scene. Ctrl+Z undoes it so you can try yourself.
* **A reference model beside your work.** It shows what the model should look like after the current step, or the finished result. Show it next to yours (*Beside*) or as a wireframe on top of yours (*Ghost*).
* **Safe.** Each lesson runs in its own new scene, so your other work is never touched.
* **Progress is saved.** Completed lessons get a tick, and you can resume a lesson partway through.

## Curriculum (32 lessons, beginner → expert)

| # | Track | Lessons |
|---|-------|---------|
| 1 | Foundations | Navigate the Viewport · Select, Move, Rotate, Scale · Add, Duplicate & Organise (solar system) · 3D Cursor, Origins & Snapping (snowman) |
| 2 | Modeling Fundamentals | Edit Mode: a little house · Coffee mug · Selections & proportional editing (terrain) |
| 3 | Modifiers | The modifier stack · Mirror & Array (table, stairs) · Booleans (a die) · **Project: the interactive donut** |
| 4 | Materials & Texturing | Principled BSDF · Shader nodes & procedural textures · UV unwrapping & image textures |
| 5 | Lighting, Camera & Rendering | Three-point lighting · Camera & rendering (DOF, EEVEE vs Cycles) |
| 6 | Animation | Bouncing ball (keyframes, Graph Editor) · Constraints: camera fly-around |
| 7 | Rigging | Armatures: rig a bendy tube (auto weights, IK, weight paint) |
| 8 | Sculpting | Sculpting basics (remesh, brushes, masks, multires) |
| 9 | Curves & Procedural | Text & curves · Lathe a wine glass (Screw) · Geometry Nodes scatter |
| 10 | Physics & Simulation | Rigid bodies · Cloth tablecloth |
| 11 | Advanced & Expert Modeling | Hard-surface workflow · Creases & support loops · Retopology |
| 12 | The Full Suite | Compositing · Video Sequencer · Grease Pencil · Python scripting |

## Lesson codes

Every lesson and step has a short code, e.g. **L2S4** = lesson 2, step 4. It is shown in the viewport overlay, the Learn panel and the lesson catalog. See [LESSONS.md](LESSONS.md) for the full list (`tests/run.sh --list` prints it; `tests/run.sh L2` tests one lesson).

## Install

Clone https://github.com/stevencnix/learn-to-blend, then:

Requires Blender 5.0 or newer (tested on 5.3).

```bash
./build.sh install      # builds dist/learn_to_blender-1.0.0.zip and installs + enables it
```

Or install it by hand: *Edit › Preferences › Get Extensions › ▾ › Install from Disk…* and choose the zip in `dist/`.

## Use

1. In the 3D Viewport press **N** and open the **Learn** tab.
2. Expand a track and click a lesson.
3. Follow the panel in the bottom-left of the viewport. The sidebar panel has **Show Me**, **Skip**, **Back**, hints, the list of all steps and the reference-model controls.

The step panel also appears in the sidebar (N) of the Shader, Geometry Node, UV, Graph, Sequencer and Text editors, so lessons in other workspaces work the same way.

Settings are in *Preferences › Add-ons › Learn to Blender*: auto-advance, the delay before advancing, and the overlay's position, size and compact mode.

## Writing lessons

Lessons are plain Python in `learn_to_blender/lessons/tNN_*.py`. A lesson is a list of `Step`s:

```python
Step("Extrude the walls up",
     "Press E to extrude... type 1 and press Enter.",
     check=chk_extruded,                       # fn(session) -> bool, polled ~3x/second
     keys="E  1  Enter", menu="Mesh > Extrude > Extrude Faces",
     solve=on_learner("house", h_extrude_top),  # what "Show Me" does
     ref=on_ref("house", h_extrude_top))        # how the reference model changes
```

* `session.bind(role, obj)` and `session.obj(role)` track the learner's objects, even after they rename them.
* `enter=` records a starting state at the beginning of a step, so checks can look for changes.
* Steps with no `check` are reading steps; the learner presses Next.

## Tests

```bash
tests/run.sh            # headless: every step must fail before Show Me and pass after it
tests/run.sh model_mug -v
flatpak run org.blender.Blender --factory-startup --python tests/gui_smoke.py -- model_house:4   # screenshots
```

Steps that need real mouse or viewport interaction (for example orbiting) are marked `interactive=True`. The headless test skips them.

## License

MIT. See [LICENSE](LICENSE).
