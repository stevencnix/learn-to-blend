# Changelog

Lesson codes are stable: new lessons are only ever added at the end of the curriculum.

## 1.2.0 (2026-11-28)

Detail Modeling, the Sci-Fi Hangar, Realism and The Workshop, deeper core tracks, and the whole course in
learning order: 109 lessons in 22 tracks.

### Added

- **Realism** (`L90`–`L93`): reading a reference, photographic PBR textures with Node Wrangler and a wet
  clear-coat, kitbashing Poly Haven's modular facade kit on a 3 m grid, and people with MPFB plus the CC0
  MakeHuman clothes packs.
- **Project: The Workshop** (`L94`–`L101`): Year 4's project, an original bicycle-repair workshop in afternoon
  sun, built in detail passes: planning detail zones and a blockout; the room with thick walls, a Boolean-cut
  factory window and ceiling beams; a hero workbench (Array drawers, bevels, a pegboard whose holes are made in
  the shader); a bicycle (spokes from an Array with an Object Offset, curve tubes) on a repair stand; scanned
  tools and supplies and a Geometry Nodes tray of nuts; photo textures with oil stains, chipped paint from
  Pointiness and dust from the surface normal; sun, sky, practical lights, sunbeams through dusty air and dust
  motes; then a mechanic made with MPFB, white balance, a grade and the learner's own detail pass. Show Me
  gives a working starting point; the final detail is the learner's.
- **Download buttons in steps** (`Step.actions`): lessons can fetch free CC0 assets (Poly Haven, MakeHuman
  packs) on request. Downloads only happen with Blender's *Allow Online Access* on, and are cached.
- **Detail Modeling** (`L73`–`L77`): hard-surface panelling, greebles & kitbashing, a human base mesh with the
  Skin modifier, a hover car from code-drawn blueprints, and cables & pipes.
- **Project: Sci-Fi Hangar** (`L78`–`L85`): a detailed eight-chapter environment with panelled walls, a landing
  pad with radial lights, a dropship and hover car, kitbashed machinery, hoses and pipes, crew and cargo,
  god-ray lighting and a cinematic hero shot.
- **Bonus chapters** for Year 3 (registered at the end so codes stay stable): Natural World 7-8 (`L86`–`L87`:
  branching Skin-modifier trees with leaf cards, displaced rocks, a grass layer) and City Block 7-8
  (`L88`–`L89`: window frames, cornices, balconies, random floor modules, shops; cars, a crossing, street
  furniture, a traffic light, pedestrians).

- **More depth in the thinnest tracks** (`L102`–`L106`, placed inside their tracks): Lighting with an HDRI
  (a free Poly Haven HDRI, rotated with Mapping, transparent film) and Light Types & Soft Shadows (light size,
  spot cone and blend, sun angle, warm vs cool) in Lighting; Rig a Desk Lamp (a mechanical rig with bone
  parenting and Limit Rotation) in Rigging; Sculpting Forms: A Horned Creature (Clay Strips, Snake Hook, Crease,
  Face Sets, Dynamic Topology) in Sculpting; and Lighting an Interior (sun and sky through a window, a light
  portal, exposure, white balance, a practical lamp) in Realism, which prepares for The Workshop.

- **More lessons for the thin tracks** (`L107`–`L109`): Procedural Wood Grain (Materials), A Swinging Pendulum:
  Loops in the Graph Editor (Animation), and A Flag in the Wind (Physics: pinning, wind field, gusts).
- **Offline help.** Lessons that download assets show a warning with an Open Preferences button when Allow
  Online Access is off, and Show Me explains the cause instead of showing a raw error.
- **A richer Workshop starting point**: stocked shelves, more tools on the pegboard, a fuse box, toolbox,
  extinguisher, broom and a tyre on the wall.

### Changed

- **Course order.** Tracks are grouped into years and listed in the order to learn them: Detail Modeling moved
  into Year 2, the Sci-Fi Hangar into Year 3, Realism and The Workshop form Year 4, and the Graduate specialisms
  come last so the Capstone is the final lesson. Lesson codes are unchanged.
- **Next follows the course.** The Next button at the end of a lesson now goes to the next lesson in course
  order (for example Natural World 6 → Natural World 7 bonus chapter), not the next lesson number.
- Two steps that passed before the learner did anything now ask for real work: the donut is squashed and its
  scale applied (`L11S3`), and the subway camera is reframed with Shift Y (`L40S3`).
- Overlapping lessons now point at each other: the Year 2 mug (`L41`) builds on `L6`, the Workshop's reference
  board builds on `L90`, and its lighting chapter on `L106`.
- Track blurbs updated (Natural World and City Block have eight chapters); The Workshop's passes are numbered
  1-7; forward references to Graduate lessons are labelled.

## 1.1.0 (2026-11-28)

The full curriculum: 72 lessons in 18 tracks.

### Added

- **Subway Station project** (`L33`–`L40`): an eight-chapter environment build in one scene.
- **Year 2: Making Assets** (`L41`–`L47`): real-world scale, weathered materials, trim sheets & decals,
  baking, shape keys & drivers, hair & fur, linking and library overrides.
- **Year 3 projects**: Natural World (`L48`–`L53`), City Block (`L54`–`L59`) and Stylised World (`L60`–`L64`).
- **Graduate: Specialisms** (`L65`–`L72`): simulation nodes, Rigify, a walk cycle, Mantaflow fire and liquid,
  render passes / view layers / light linking, glTF & USD export, writing an add-on, and a capstone.
- Multi-chapter **projects with checkpoints**: start any chapter and the earlier chapters are rebuilt for you.
- **Checklist** steps for open-ended challenges (auto-checked items plus items the learner ticks).
- **Copy buttons** on steps that need a file path or a block of code.
- Short **lesson/step codes** (`L2S4`) in the overlay, panel and catalog, plus `LESSONS.md` grouped by track.
- `CREDITS.md` with attributions and the rules for third-party content.

### Changed

- Reference labels scale with the size of the model (small props get small labels).
- Shared node, material and Geometry Nodes helpers moved into `helpers.py` (`H.node`, `H.upstream`,
  `H.sock_in`, `H.gn_get`, …), replacing per-module copies.
- `LESSONS.md` is grouped by track, with each track's description.

### Fixed

- `L5S10`: the chimney is built on the front roof slope.
- `L11S3`: "Show Me" for the donut's thickness only stretches flat donuts.

## 1.0.0 (2026-11-28)

- First release: 32 lessons in 12 tracks, from navigating the viewport to Python scripting, including the
  interactive donut project.
- Steps are never judged while a move, extrude or other interactive operation is still running (fixed a
  step that advanced mid-drag).
- Mode warnings with a one-click "Back to Object Mode" fix for steps that use `Shift A` in the viewport.
- Viewport overlay, Learn panels in every editor's sidebar, automatic checking, Show Me, reference models
  (beside or ghost), progress saving, preferences.
- Headless curriculum test and GUI screenshot test.
