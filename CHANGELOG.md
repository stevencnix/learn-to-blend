# Changelog

Lesson codes are stable: new lessons are only ever added at the end of the curriculum.

## Unreleased

### Added

- **Realism** (`L90`–`L93`): reading a reference, photographic PBR textures with Node Wrangler and a wet
  clear-coat, kitbashing Poly Haven's modular facade kit on a 3 m grid, and people with MPFB plus the CC0
  MakeHuman clothes packs.
- **Project: The Workshop** (`L94`–`L101`): the final project, an original bicycle-repair workshop in afternoon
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
