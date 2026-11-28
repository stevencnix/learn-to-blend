<p align="center">
  <img src="assets/banner.svg" alt="Learn to Blender: interactive, step-by-step lessons inside Blender" width="100%">
</p>

<p align="center">
  <a href="https://www.blender.org/download/"><img alt="Blender 5.0+" src="https://img.shields.io/badge/Blender-5.0%2B-F5792A?logo=blender&logoColor=white"></a>
  <img alt="Extension" src="https://img.shields.io/badge/type-Blender%20extension-3B4252">
  <img alt="32 lessons" src="https://img.shields.io/badge/lessons-32-FF9E28">
  <img alt="334 steps" src="https://img.shields.io/badge/steps-334-FF9E28">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
</p>

<p align="center">
  <a href="#-features">Features</a> ·
  <a href="#-curriculum">Curriculum</a> ·
  <a href="#-install">Install</a> ·
  <a href="#-using-it">Using it</a> ·
  <a href="#-lesson-codes">Lesson codes</a> ·
  <a href="#-writing-lessons">Writing lessons</a> ·
  <a href="#-development">Development</a>
</p>

---

Tutorials like the famous donut are great, but you keep pausing a video, switching windows and squinting
at someone else's screen. **Learn to Blender** puts the tutor inside Blender. The current instruction sits in
your viewport, the tutor checks your scene and moves on when you've done the step, and a reference model
shows what you're aiming for.

<p align="center">
  <img src="assets/screenshot-beside.png" alt="A lesson in progress: instructions in the viewport, the Learn panel in the sidebar, and the reference house beside the learner's" width="100%">
  <br><sub>Building the house in <b>L5</b>: the instruction overlay (bottom left), the Learn panel (right) and the reference model beside your own.</sub>
</p>

## ✨ Features

| | |
|---|---|
| 🧭 **Instructions in the viewport** | Each step's instructions, shortcut keys and menu path are drawn in a corner of the 3D viewport, with a progress bar. |
| ✅ **Automatic checking** | The tutor reads your scene a few times a second. When you've extruded the face, added the modifier or keyed the frame, it shows **✓ Done!** and moves on. It waits until a move or drag is confirmed before judging. |
| ▶️ **Show Me** | Stuck? The tutor does the step on your own scene. `Ctrl Z` undoes it if you'd rather try yourself. |
| 🏠 **Reference model** | Shows the target for the current step (or the finished result) **beside** your work, or as a wireframe **ghost** on top of it. |
| ⚠️ **Live warnings** | If a step needs Object Mode and you're in Edit Mode, the tutor says so and offers a one-click fix. |
| 🛟 **Safe by design** | Every lesson runs in its own new scene. Your other work is never touched. |
| 💾 **Progress** | Completed lessons get a tick and you can resume a lesson partway through. A lesson in progress is saved with your `.blend`. |
| 🏷️ **Lesson codes** | Every step has a short code such as **L2S4**, handy for notes and bug reports. |

<p align="center">
  <img src="assets/screenshot-ghost.png" alt="Ghost mode: the reference donut drawn as a wireframe over the learner's donut" width="100%">
  <br><sub><b>Ghost</b> mode in the donut project (<b>L11</b>): the reference is drawn as a wireframe over your model, so you can match its shape.</sub>
</p>

## 📚 Curriculum

32 lessons in 12 tracks, from your first orbit around the viewport to retopology and Python.
Levels: 🟢 Beginner · 🔵 Novice · 🟣 Intermediate · 🟠 Advanced · 🔴 Expert

| Track | Lessons |
|---|---|
| **1 · Foundations** | `L1` 🟢 Navigate the Viewport · `L2` 🟢 Select, Move, Rotate, Scale · `L3` 🟢 Add, Duplicate & Organise *(a solar system)* · `L4` 🔵 3D Cursor, Origins & Snapping *(a snowman)* |
| **2 · Modeling Fundamentals** | `L5` 🟢 Edit Mode: Build a Little House · `L6` 🔵 Model a Coffee Mug · `L7` 🔵 Selections & Proportional Editing *(terrain)* |
| **3 · Modifiers** | `L8` 🔵 The Modifier Stack · `L9` 🔵 Mirror & Array *(table and stairs)* · `L10` 🟣 Booleans: Carve a Die · `L11` 🔵 **Project: The Interactive Donut** |
| **4 · Materials & Texturing** | `L12` 🟢 Materials & the Principled BSDF · `L13` 🟣 Shader Nodes & Procedural Textures · `L14` 🟣 UV Unwrapping & Image Textures |
| **5 · Lighting, Camera & Rendering** | `L15` 🔵 Three-Point Lighting · `L16` 🔵 Camera & Rendering *(depth of field, EEVEE vs Cycles)* |
| **6 · Animation** | `L17` 🔵 Keyframes: A Bouncing Ball · `L18` 🟣 Constraints: A Camera Fly-Around |
| **7 · Rigging** | `L19` 🟣 Armatures: Rig a Bendy Tube *(auto weights, IK, weight paint)* |
| **8 · Sculpting** | `L20` 🔵 Sculpting Basics *(remesh, brushes, masks, multires)* |
| **9 · Curves & Procedural** | `L21` 🔵 Text & Curves · `L22` 🟣 Lathe a Wine Glass *(Screw)* · `L23` 🟠 Geometry Nodes: Scatter Rocks |
| **10 · Physics & Simulation** | `L24` 🔵 Rigid Bodies: Topple a Tower · `L25` 🟣 Cloth: Drape a Tablecloth |
| **11 · Advanced & Expert Modeling** | `L26` 🟠 Hard-Surface Workflow · `L27` 🟠 Creases & Support Loops · `L28` 🔴 Retopology Basics |
| **12 · The Full Suite** | `L29` 🟣 Compositing · `L30` 🔵 Video Sequencer · `L31` 🔵 Grease Pencil · `L32` 🟠 Python Scripting |

Every step of every lesson is listed in **[LESSONS.md](LESSONS.md)**.

## 📦 Install

> **Requires Blender 5.0 or newer** (tested on 5.3). Works with the regular and the Flatpak builds.

```bash
git clone https://github.com/stevencnix/learn-to-blend.git
cd learn-to-blend
./build.sh install      # builds dist/learn_to_blender-<version>.zip, installs it and enables it
```

<details>
<summary><b>Install by hand instead</b></summary>

1. Run `./build.sh` (or zip the `learn_to_blender/` folder yourself).
2. In Blender: **Edit › Preferences › Get Extensions › ⌄ › Install from Disk…**
3. Choose the zip from `dist/`.

</details>

Restart Blender after installing or updating.

## 🎓 Using it

1. In the 3D Viewport press **`N`** to open the sidebar and click the **Learn** tab.
2. Expand a track and click a lesson. It opens in a fresh scene.
3. Follow the panel in the bottom-left of the viewport.

| In the Learn panel | What it does |
|---|---|
| **Show Me** | The tutor does the current step on your scene (`Ctrl Z` undoes it). |
| **Skip** / **Next** | Skip a step, or continue after a reading step. |
| **◀** | Go back a step. Your scene isn't changed. |
| **Show Hint** | Extra help for tricky steps. |
| **Beside / Ghost** | Show the reference model next to your work, or as a wireframe over it. |
| **This Step / Finished** | Show the reference as it should look now, or the final result. |
| **View Ref / View Mine** | Point the viewport at the reference or at your own work. |
| **All Steps** | Jump to any step of the lesson. |

The step panel also appears in the sidebar (`N`) of the Shader, Geometry Node, UV, Graph, Dope Sheet,
Sequencer and Text editors, so lessons in other workspaces work the same way.

<details>
<summary><b>⚙️ Settings</b> (Preferences › Add-ons › Learn to Blender)</summary>

| Setting | Default | |
|---|---|---|
| Auto-advance | On | Move to the next step automatically when a check passes |
| Advance delay | 1.2 s | How long **✓ Done!** stays up before moving on |
| Overlay position | Bottom Left | Any corner of the viewport |
| Overlay size | 1.0 | Scale of the viewport instructions |
| Compact overlay | Off | Show only the first paragraph of each step in the viewport |

</details>

## 🏷️ Lesson codes

Every lesson and step has a short code: **`L2S4`** is lesson 2, step 4. Codes appear in the viewport
overlay, the Learn panel and the lesson catalog, and are case-insensitive (`l2s4` works too).

```text
L2S4   ·   SELECT, MOVE, ROTATE, SCALE   ·   STEP 4 / 12
```

[LESSONS.md](LESSONS.md) lists every code. New lessons are only added at the end of the curriculum, so
existing codes never change.

## ✍️ Writing lessons

Lessons are plain Python in [`learn_to_blender/lessons/`](learn_to_blender/lessons). A lesson is a list of steps:

```python
Step("Extrude the walls up",
     "Press E to extrude. Type 1 and press Enter to make the walls 1 m taller.",
     check=chk_extruded,                        # fn(session) -> bool, polled ~3x per second
     keys="E  1  Enter", menu="Mesh > Extrude > Extrude Faces",
     solve=on_learner("house", h_extrude_top),  # what "Show Me" does
     ref=on_ref("house", h_extrude_top))        # how the reference model changes
```

- `session.bind(role, obj)` and `session.obj(role)` track the learner's objects, even after they rename them.
- `enter=` records a starting state when a step begins, so checks can look for changes.
- A step with no `check` is a reading step: the learner presses **Next**.
- Steps that use `Shift A` in the viewport automatically warn when the learner isn't in Object Mode.

## 🛠️ Development

```text
learn_to_blender/
├── blender_manifest.toml   extension manifest
├── engine.py               lessons, sessions, checking, reference builder
├── overlay.py              instructions drawn in the viewport
├── ui.py                   sidebar panels and operators
├── helpers.py              scene queries, bmesh and node helpers
└── lessons/                t01_foundations.py … t12_suite.py
tests/
├── run.sh                  headless curriculum test
└── gui_smoke.py            opens Blender, plays lessons, takes screenshots
```

```bash
tests/run.sh                 # every lesson: each check must fail before Show Me and pass after it
tests/run.sh L11 -v          # one lesson, verbose
tests/run.sh --list          # print every lesson/step code
./build.sh install           # rebuild, regenerate LESSONS.md, reinstall
```

The headless test plays all 32 lessons and checks the reference model at every step. Steps that need a real
mouse or viewport (orbiting, switching workspaces, rendering) are marked `interactive=True` and skipped
there. `tests/gui_smoke.py` covers them with screenshots of a live session.

## 📄 License

[MIT](LICENSE) © 2026 Steven Nix
