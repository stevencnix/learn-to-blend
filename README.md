<p align="center">
  <img src="assets/banner.svg" alt="Learn to Blender: interactive, step-by-step lessons inside Blender" width="100%">
</p>

<p align="center">
  <a href="https://www.blender.org/download/"><img alt="Blender 5.0+" src="https://img.shields.io/badge/Blender-5.0%2B-F5792A?logo=blender&logoColor=white"></a>
  <img alt="Extension" src="https://img.shields.io/badge/type-Blender%20extension-3B4252">
  <img alt="109 lessons" src="https://img.shields.io/badge/lessons-109-FF9E28">
  <img alt="989 steps" src="https://img.shields.io/badge/steps-989-FF9E28">
  <img alt="6 projects" src="https://img.shields.io/badge/projects-6-2E8B57">
  <img alt="Version 1.2.0" src="https://img.shields.io/badge/version-1.2.0-3B4252">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
</p>

<p align="center">
  <a href="#-features">Features</a> ·
  <a href="#-curriculum">Curriculum</a> ·
  <a href="#-project-subway-station">Subway</a> ·
  <a href="#-year-2-making-assets">Year 2</a> ·
  <a href="#%EF%B8%8F-year-3-project-natural-world">Year 3</a> ·
  <a href="#-graduate-specialisms">Graduate</a> ·
  <a href="#-detail-modeling">Detail</a> ·
  <a href="#-project-sci-fi-hangar">Hangar</a> ·
  <a href="#-install">Install</a> ·
  <a href="#-using-it">Using it</a> ·
  <a href="#%EF%B8%8F-lesson-codes">Lesson codes</a> ·
  <a href="#%EF%B8%8F-writing-lessons">Writing lessons</a> ·
  <a href="#%EF%B8%8F-development">Development</a>
</p>

---

Tutorials like the famous donut are great, but you keep pausing a video, switching windows and squinting
at someone else's screen. **Learn to Blender** puts the tutor inside Blender. The current instruction sits in
your viewport, the tutor checks your scene and moves on when you've done the step, and a reference model
shows what you're aiming for. 72 lessons take you from your first orbit around the viewport, through
four full projects, to graduate topics and a capstone scene of your own.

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
| 🧱 **Projects with checkpoints** | Five multi-chapter projects build one scene each. Start any chapter and the tutor rebuilds the earlier chapters for you. Open-ended challenges end with a checklist. |
| 📋 **Copy buttons** | Steps that need a file path or a block of code put it on your clipboard with one click. |
| 🏷️ **Lesson codes** | Every step has a short code such as **L2S4**, handy for notes and bug reports. |

<p align="center">
  <img src="assets/screenshot-ghost.png" alt="Ghost mode: the reference donut drawn as a wireframe over the learner's donut" width="100%">
  <br><sub><b>Ghost</b> mode in the donut project (<b>L11</b>): the reference is drawn as a wireframe over your model, so you can match its shape.</sub>
</p>

## 📚 Curriculum

109 lessons in 22 tracks, from your first orbit around the viewport to a capstone of your own, in five stages:

- **Year 1:** 32 core lessons, one tool at a time, then the Subway Station project
- **Year 2:** production asset skills, then detailed modelling (hard-surface, greebles, a human, a vehicle)
- **Year 3:** four scene projects: Natural World, City Block, Stylised World and the Sci-Fi Hangar
- **Year 4:** Realism (references, photo textures, kitbashing, people), then The Workshop, an original
  interior built in detail passes from free CC0 assets
- **Graduate:** standalone specialisms, ending with the Capstone, a scene of your own

The Learn panel lists the tracks in this order, and **Next** at the end of a lesson follows it. Lesson codes
(`L1`, `L2`, ...) record when a lesson was added, so a few appear out of numeric order (for example the Natural
World bonus chapters `L86`–`L87`, or `L102`–`L103` in Lighting); the codes never change, so your progress and notes stay valid.
Levels: 🟢 Beginner · 🔵 Novice · 🟣 Intermediate · 🟠 Advanced · 🔴 Expert

| Track | Lessons |
|---|---|
| **1 · Foundations** | `L1` 🟢 Navigate the Viewport · `L2` 🟢 Select, Move, Rotate, Scale · `L3` 🟢 Add, Duplicate & Organise *(a solar system)* · `L4` 🔵 3D Cursor, Origins & Snapping *(a snowman)* |
| **2 · Modeling Fundamentals** | `L5` 🟢 Edit Mode: Build a Little House · `L6` 🔵 Model a Coffee Mug · `L7` 🔵 Selections & Proportional Editing *(terrain)* |
| **3 · Modifiers** | `L8` 🔵 The Modifier Stack · `L9` 🔵 Mirror & Array *(table and stairs)* · `L10` 🟣 Booleans: Carve a Die · `L11` 🔵 **Project: The Interactive Donut** |
| **4 · Materials & Texturing** | `L12` 🟢 Materials & the Principled BSDF · `L13` 🟣 Shader Nodes & Procedural Textures · `L14` 🟣 UV Unwrapping & Image Textures · `L107` 🟣 Procedural Wood Grain |
| **5 · Lighting, Camera & Rendering** | `L15` 🔵 Three-Point Lighting · `L16` 🔵 Camera & Rendering *(depth of field, EEVEE vs Cycles)* · `L102` 🔵 Lighting with an HDRI · `L103` 🔵 Light Types & Soft Shadows |
| **6 · Animation** | `L17` 🔵 Keyframes: A Bouncing Ball · `L18` 🟣 Constraints: A Camera Fly-Around · `L108` 🟣 A Swinging Pendulum: Loops in the Graph Editor |
| **7 · Rigging** | `L19` 🟣 Armatures: Rig a Bendy Tube *(auto weights, IK, weight paint)* · `L104` 🟣 Rig a Desk Lamp: Bone Parenting & Limits |
| **8 · Sculpting** | `L20` 🔵 Sculpting Basics *(remesh, brushes, masks, multires)* · `L105` 🟣 Sculpting Forms: A Horned Creature |
| **9 · Curves & Procedural** | `L21` 🔵 Text & Curves · `L22` 🟣 Lathe a Wine Glass *(Screw)* · `L23` 🟠 Geometry Nodes: Scatter Rocks |
| **10 · Physics & Simulation** | `L24` 🔵 Rigid Bodies: Topple a Tower · `L25` 🟣 Cloth: Drape a Tablecloth · `L109` 🟣 A Flag in the Wind |
| **11 · Advanced & Expert Modeling** | `L26` 🟠 Hard-Surface Workflow · `L27` 🟠 Creases & Support Loops · `L28` 🔴 Retopology Basics |
| **12 · The Full Suite** | `L29` 🟣 Compositing · `L30` 🔵 Video Sequencer · `L31` 🔵 Grease Pencil · `L32` 🟠 Python Scripting |
| **13 · Year 1: Project · Subway Station** | `L33` 🟣 Blockout & Scale · `L34` 🟣 Modular Tile Kit · `L35` 🟣 Track & Tunnel · `L36` 🟣 Props as Assets · `L37` 🟠 Surfaces & Grime · `L38` 🟠 Underground Lighting · `L39` 🟠 Set Dressing · `L40` 🟠 The Hero Shot |
| **14 · Year 2: Making Assets** | `L41` 🟣 Real-World Scale: A Coffee Mug · `L42` 🟠 Weathered Materials: A Rusty Barrel · `L43` 🟠 Trim Sheets & Decals · `L44` 🟠 Baking: High Poly to Low Poly · `L45` 🟣 Shape Keys & Drivers · `L46` 🟣 Hair & Fur · `L47` 🟣 Link, Append & Library Overrides |
| **15 · Year 2: Detail Modeling** | `L73` 🟠 Hard-Surface Detail: A Sci-Fi Hull Panel · `L74` 🟠 Greebles & Kitbashing · `L75` 🟠 A Human Base Mesh with the Skin Modifier · `L76` 🟠 A Vehicle from Blueprints: Hover Car · `L77` 🟣 Cables, Pipes & Hoses |
| **16 · Year 3: Project · Natural World** | `L48` 🟣 Terrain · `L49` 🟣 Grass, Rock & Snow · `L50` 🟣 The Lake · `L51` 🟠 A Geometry Nodes Forest · `L52` 🟠 Sky & Atmosphere · `L53` 🟠 The Landscape Shot · bonus: `L86` 🔴 Detailed Trees · `L87` 🟠 Rocks & Grass |
| **17 · Year 3: Project · City Block** | `L54` 🟣 Street Layout · `L55` 🟣 A Modular Building Kit · `L56` 🟠 The Building Generator · `L57` 🟣 Street Details · `L58` 🟠 Night Lighting · `L59` 🟠 The Street Shot · bonus: `L88` 🔴 Facade Detail · `L89` 🟠 Street Life |
| **18 · Year 3: Project · Stylised World** | `L60` 🟣 Island & Cottage · `L61` 🟠 Toon Shading · `L62` 🟠 Ink Outlines · `L63` 🟣 Sky, Sea & Clouds · `L64` 🟣 The Diorama Shot |
| **19 · Year 3: Project · Sci-Fi Hangar** | `L78` 🟠 Blockout & Scale · `L79` 🟠 Panelled Walls & Beams · `L80` 🟠 Floor, Landing Pad & Lights · `L81` 🔴 The Dropship · `L82` 🟠 Greebles, Cables & Pipes · `L83` 🟣 Crew & Cargo · `L84` 🔴 Lighting & Atmosphere · `L85` 🟠 The Hero Shot |
| **20 · Year 4: Realism** | `L90` 🟣 Reading a Reference · `L91` 🟣 Photo Textures (PBR) · `L92` 🟠 Kitbashing with a Modular Kit · `L93` 🟠 People with MPFB · `L106` 🟠 Lighting an Interior |
| **21 · Year 4: Project · The Workshop** | `L94` 🟠 Plan the Shot · `L95` 🟠 The Room · `L96` 🔴 The Workbench · `L97` 🔴 The Bicycle · `L98` 🔴 Small Things & Story · `L99` 🔴 Surfaces & Wear · `L100` 🔴 Light & Air · `L101` 🔴 Life, Camera & Your Detail Pass |
| **22 · Graduate: Specialisms** | `L65` 🔴 Simulation Nodes: Falling Snow · `L66` 🟠 Character Rig with Rigify · `L67` 🟠 A Walk Cycle · `L68` 🟠 Fire, Smoke & Liquid · `L69` 🔴 Render Passes, View Layers & Light Linking · `L70` 🟣 Game Export: glTF & USD · `L71` 🟠 Write Your Own Add-on · `L72` 🔴 **Capstone: Your Own Scene** |

Every step of every lesson is listed in **[LESSONS.md](LESSONS.md)**.

## 🚇 Year 1 Project: Subway Station

<p align="center">
  <img src="assets/subway-render.jpg" alt="Cycles render of the finished subway station: tiled wall, green columns, benches, a fluorescent light and a red signal glowing in the tunnel mouth" width="100%">
  <br><sub>The finished station (<b>L40</b>), rendered in Cycles. Everything in it is built in the lessons.</sub>
</p>

An eight-chapter environment build that takes you through a real production pipeline, all in one scene:

| Chapter | You build | You learn |
|---|---|---|
| `L33` Blockout & Scale | Platform, track bed, walls, ceiling, a person for scale, an eye-level camera | Planning in real metres, collections, typed transforms |
| `L34` Modular Tile Kit | A 2 × 3 m tiled wall panel, columns, the yellow safety strip | Modular design, individual insets, corner origins, arrays |
| `L35` Track & Tunnel | Rails at real gauge, 34 sleepers, tunnel mouths, cables | Long arrays, booleans, mirroring across objects, curves |
| `L36` Props as Assets | Bench, station sign, light fixture | Apply & join, base origins, text to mesh, **Mark as Asset** |
| `L37` Surfaces & Grime | Floor tiles, glazed walls, steel, concrete, dirt | Brick textures, link materials, ambient-occlusion grime |
| `L38` Underground Lighting | Ceiling fixtures, strip light, red signal, haze | Motivated lighting, colour temperature, volumetrics, AgX |
| `L39` Set Dressing | Benches and signs placed from your library | The Asset Browser, surface snapping, a tidy production file |
| `L40` The Hero Shot | The final render | Wide lenses, level cameras, thirds, DOF, compositing |

**Jump in anywhere.** Each chapter continues in your own project scene. If you start a chapter cold (or press
the ⟳ button next to it in the catalog), the tutor builds a **checkpoint** first: a scene with everything from the
earlier chapters done. Open-ended **challenge steps** end with a checklist. Some items are checked
automatically and others are yours to judge.

## 🧰 Year 2: Making Assets

<p align="center">
  <img src="assets/year2-assets.jpg" alt="Six finished Year 2 assets rendered in Cycles: a coffee mug and saucer, a rusty blue barrel, a utility crate with hazard-stripe trim and a warning decal, a detailed panel beside its baked low-poly copy, a green slime and a fluffy pink creature" width="100%">
  <br><sub>What you make in <b>L41–L46</b>, rendered in Cycles.</sub>
</p>

Seven standalone lessons, each one a professional technique applied to a real asset:

| Lesson | You make | You learn |
|---|---|---|
| `L41` Real-World Scale | An 8 × 10 cm mug and a saucer | Units, typed sizes (`4cm`, `5mm`), Apply Scale, bevels sized to the object, reference sizes |
| `L42` Weathered Materials | A rusty oil barrel | Mixing BSDFs, noise masks, sharpened Color Ramps, Pointiness edge wear, bump |
| `L43` Trim Sheets & Decals | A utility crate from one texture | Follow Active Quads, fitting UVs to trim strips, face-snapped decals, z-fighting |
| `L44` Baking | A 12-vertex box that shades like a detailed panel | Smart UV Project, Non-Color images, Selected to Active, cage extrusion, Normal Map |
| `L45` Shape Keys & Drivers | A squishy slime with a control | Basis and shape keys, Copy as New Driver, animating a control |
| `L46` Hair & Fur | A fluffy creature | Empty Hair, Generate / Frizz Hair Curves, Principled Hair BSDF, Curves Sculpt Mode |
| `L47` Link, Append & Overrides | A street lamp and traffic cone from a library file | Linking, library overrides, appending, asset library folders |

## 🔩 Year 2: Detail Modeling

<p align="center">
  <img src="assets/detail-modeling.jpg" alt="Five renders: a sci-fi hull panel with seams, an orange hatch and bolts; a wall covered in scattered greebles; a smooth human mannequin beside a height guide; a red hover car with a glass cabin, glowing headlights and hover pods; and a bundle of sagging cables over a pipe with clamp rings" width="100%">
  <br><sub>What you make in <b>L73–L77</b>, rendered in Cycles.</sub>
</p>

The techniques behind realistic, detailed models. The builders from these lessons also furnish the
upcoming Sci-Fi Hangar project.

| Lesson | You make | You learn |
|---|---|---|
| `L73` Hard-Surface Detail | A sci-fi hull panel | Big/medium/small detail, panel seams, hatches, mirrored bolts, Bevel + Weighted Normal |
| `L74` Greebles & Kitbashing | A wall covered in mechanical detail | A reusable kit, Poisson scattering, aligning instances to the surface |
| `L75` Human Base Mesh | A 1.75 m mannequin | 8-head proportions, vertex skeletons, Mirror, the Skin modifier, skin radii |
| `L76` Vehicle from Blueprints | A hover car | Reference blueprints, stations, profile and belt line, mirror modelling, material zones |
| `L77` Cables, Pipes & Hoses | Cable bundles and a clamped pipe | Bezier curves, Bevel Depth, sag, Array (Fit Curve) + Curve modifier |

## 🏔️ Year 3 Project: Natural World

<p align="center">
  <img src="assets/nature-render.jpg" alt="Cycles render of the finished mountain lake valley: a still lake in the foreground reflecting low-poly pine and broadleaf trees, green hills, and snow-capped peaks fading into haze" width="100%">
  <br><sub>The finished valley (<b>L53</b>), rendered in Cycles. Every tree is placed by Geometry Nodes.</sub>
</p>

A six-chapter world build in one scene, with checkpoints so you can start at any chapter:

| Chapter | You build | You learn |
|---|---|---|
| `L48` Terrain | A 60 m valley: hills, a mountain ridge with peaks, a lake basin | Displace + Clouds texture, proportional editing, big shapes first |
| `L49` Grass, Rock & Snow | One ground material driven by the terrain's shape | Slope masks from Normal, Mix Color, noise variation, a snow line from Position |
| `L50` The Lake | Clear, rippled water | Transmission and IOR, bump ripples, EEVEE raytracing |
| `L51` A Geometry Nodes Forest | Two tree models scattered over the valley | Collection Info, Pick Instance, random scale and rotation, masks from slope, water and tree line |
| `L52` Sky & Atmosphere | A low sun, a physical sky, haze | Sun lamps, Sky Texture, Principled Volume |
| `L53` The Landscape Shot | The final render | Eye-level framing, thirds, adaptive sampling, denoising, exposure |

## 🌃 Year 3 Project: City Block

<p align="center">
  <img src="assets/city-render.jpg" alt="Cycles render of the finished night street: brick buildings of different heights with randomly lit windows, rows of glowing street lamps, and a wet road reflecting the lights" width="100%">
  <br><sub>The finished street (<b>L59</b>), rendered in Cycles. Every building comes from one Geometry Nodes generator.</sub>
</p>

| Chapter | You build | You learn |
|---|---|---|
| `L54` Street Layout | A 60 m road, kerbs, pavements, a building plot | Real street dimensions, collections, typed transforms |
| `L55` A Modular Building Kit | A 3.2 m floor module with recessed windows, a roof slab | Modules that stack, origins, individual insets, material slots |
| `L56` The Building Generator | Nine buildings from one node group | Exposed group inputs, Mesh Line, Instance on Points, Math, shared node groups |
| `L57` Street Details | Dashed centre line, two rows of street lamps | Constant-offset arrays, real spacing |
| `L58` Night Lighting | Night sky, moonlight, glowing lamps, randomly lit windows, wet asphalt | Emission as light (light tree), Object Info > Random, roughness masks |
| `L59` The Street Shot | The final render | Low wide cameras, leading lines, Bloom glare |

## 🏝️ Year 3 Project: Stylised World

<p align="center">
  <img src="assets/stylised-render.jpg" alt="EEVEE render of the toon island diorama: a low-poly green island with a cream cottage and red gable roof, flat cel shading with black ink outlines, banded cartoon sea and a puffy white cloud, seen from an orthographic camera" width="70%">
  <br><sub>The finished diorama (<b>L64</b>), rendered in EEVEE with an orthographic camera.</sub>
</p>

| Chapter | You build | You learn |
|---|---|---|
| `L60` Island & Cottage | A chunky island, a cottage with a gable roof | Low-poly primitives, Randomize, soft bevels, Copy Modifiers |
| `L61` Toon Shading | A reusable "Toon" node group on every object | Shader to RGB, Constant Color Ramps, Multiply tints, Ctrl G groups |
| `L62` Ink Outlines | Black outlines around every shape | The inverted hull: Solidify, Flip, Material Offset, backface culling |
| `L63` Sky, Sea & Clouds | A gradient sky, banded toon sea, a metaball cloud | World gradients, Wave Texture bands, metaballs |
| `L64` The Diorama Shot | A square orthographic render | Standard vs AgX, orthographic cameras, Ortho Scale |

## 🚀 Year 3 Project: Sci-Fi Hangar

<p align="center">
  <img src="assets/hangar-render.jpg" alt="Cycles render of the sci-fi hangar: a white dropship with swept wings and engines on a landing pad ringed by cyan lights, fuel hoses running to it, crew in orange flight suits, panelled dark walls covered in machinery, ceiling beams with light strips, and warm hazy sunlight pouring through the hangar door" width="100%">
  <br><sub>The finished hangar (<b>L85</b>), rendered in Cycles. The panels, ship, crew, greebles and hoses all come from the Detail Modeling techniques.</sub>
</p>

An eight-chapter detailed environment that puts the Detail Modeling lessons to work:

| Chapter | You build | You learn |
|---|---|---|
| `L78` Blockout & Scale | A 30 x 20 x 10 m hangar, a door cut with a Boolean, a person, an eye-level camera | Planning big interiors, Boolean openings, scale references |
| `L79` Panelled Walls & Beams | A detailed wall module tiled over both walls, a dark shell, I-beams | Modules that tile, two-way arrays, mirroring around an object |
| `L80` Floor, Landing Pad & Lights | Steel floor plates, a pad with a hazard ring, 16 guide lights | Brick Texture plates, material zones, radial arrays |
| `L81` The Dropship | A 10 m ship with swept wings, engines and landing gear, plus a parked hover car | Re-using a technique at scale, parts mirrored around a body |
| `L82` Greebles, Cables & Pipes | Machinery on the back wall, refuelling hoses, wall pipes | Re-using a kit, hoses that connect things, clamped pipes |
| `L83` Crew & Cargo | Crates and a posed crew | Linked duplicates, posing a base mesh, placing people |
| `L84` Lighting & Atmosphere | Sunlight through the door, light strips, spotlights, haze | Motivated lighting, god rays, warm vs cool |
| `L85` The Hero Shot | The final render | Low heroic angles, depth of field, glare, lens distortion |

## 📷 Year 4: Realism & Project: The Workshop

<p align="center">
  <img src="assets/workshop-render.jpg" alt="Cycles render of the Workshop: a brick workshop with a large steel-framed window on the left, low sunlight falling across a concrete floor in a grid of window shadows through dusty air, a long workbench with a vice, desk lamp and tools, a red bicycle clamped on a blue repair stand, a mechanic at the bench, two hanging industrial lamps, a pegboard with tools, a fuse box and a wall clock on the back wall, and steel shelves stocked with crates, cans and boxes" width="100%">
  <br><sub>The Workshop as Show Me builds it across all eight chapters (<b>L94–L101</b>), rendered in Cycles. It's a starting point; the last chapter is your own detail pass.</sub>
</p>

Realistic detail comes from a method, not from modelling everything at once: plan the shot, decide where the
detail goes, then build in passes from the room's big shapes down to the dust in the air. The Realism track
teaches the core skills (references, photo textures, kitbashing, people), and the Workshop project puts them
together in an original scene: a bicycle-repair workshop in low afternoon sun, with the workbench and a bike on
its repair stand as the hero. All assets are free and CC0: download buttons in the lessons fetch them from
[Poly Haven](https://polyhaven.com) and the [MakeHuman](https://www.makehumancommunity.org/) community, and
people are made with the free [MPFB](https://extensions.blender.org/add-ons/mpfb/) extension.

> Downloads need **Edit › Preferences › System › Network › Allow Online Access**. Assets are cached, so each
> one downloads only once. See [CREDITS.md](CREDITS.md) for every asset and its author.

| Chapter (pass) | You build | You learn |
|---|---|---|
| `L94` Plan the Shot | A reference board, detail zones, an interior blockout, a camera composed on the hero | Detail budgets, composition, real-world scale |
| `L95` The Room | Thick walls, a window cut with a Boolean, a steel factory window, ceiling beams | Booleans, glass that lets sun through, proportion checks |
| `L96` The Workbench | Bench, drawers with an Array, bevels, a pegboard | Primary vs secondary forms, detail made in the shader |
| `L97` The Bicycle | Wheels with arrayed spokes, a curve-tube frame, drivetrain, a repair stand | Object-offset arrays, tubes from curves, re-use |
| `L98` Small Things & Story | Scanned tools and supplies, a Geometry Nodes tray of nuts, furniture | Placement, scattering, environmental storytelling |
| `L99` Surfaces & Wear | Photo-textured floor, walls and wood, oil stains, chipped paint, dust | Noise masks, Pointiness wear, dust from normals |
| `L100` Light & Air | Low sun through the window, sky fill, tungsten practicals, sunbeams, dust motes | Sun and sky, volumetric beams, warm vs cool |
| `L101` Life, Camera & Your Detail Pass | A mechanic, depth of field, white balance, a grade, the final render | Placing a person, interior render settings, a detail pass |

Show Me gives you a working starting point at each step. The finished image depends on your own detail pass
against your reference board, as it does for professional artists.

## 🎓 Graduate: Specialisms

<p align="center">
  <img src="assets/graduate.jpg" alt="Three renders: a Rigify-rigged blocky hero crouching with feet planted, the same hero at the passing pose of a walk cycle, and snowflakes from a Simulation Zone drifting down onto the ground" width="100%">
  <br><sub>A Rigify crouch (<b>L66</b>), the passing pose of the walk cycle (<b>L67</b>) and simulation-node snow (<b>L65</b>).</sub>
</p>

| Lesson | You learn |
|---|---|
| `L65` Simulation Nodes | Simulation Zones, Delta Time, noise wind, selections, instancing, baking |
| `L66` Rigify | Bundled add-ons, meta-rigs, Generate Rig, binding to DEF bones, rig controls |
| `L67` A Walk Cycle | Contact and passing poses, flipped pose paste, body bob, cyclic F-curves |
| `L68` Fire, Smoke & Liquid | Mantaflow domains and flows, Quick Effects, resolution, blackbody flames, baking |
| `L69` Passes & Light Linking | Mist and Cryptomatte, light linking, multi-layer EXR, view layers and holdouts, compositing |
| `L70` Game Export | Applying transforms, naming, glTF (.glb) and USD export |
| `L71` Write Your Own Add-on | Operators, properties, registration, menus, extension manifests |
| `L72` Capstone | Your own scene, judged by a checklist of technical and artistic goals |

## 🗺️ Roadmap

The goal was a complete Blender education, from first steps to graduate-level specialisms. Every stage
below is now built.

| Stage | Lessons and projects |
|---|---|
| ✅ **Year 1: Foundations to expert tools** | `L1`–`L32` (plus `L102`–`L105` and `L107`–`L109`: HDRIs, light types, a mechanical rig, sculpting forms, procedural wood, a looping pendulum, a flag in the wind), then the Subway Station project (`L33`–`L40`) |
| ✅ **Year 2: Assets and detail** | Making Assets (`L41`–`L47`): scale, weathering, trim sheets & decals, baking, shape keys & drivers, hair, linking · Detail Modeling (`L73`–`L77`): hard-surface panels, greebles, human base mesh, vehicle, cables |
| ✅ **Year 3: Scenes & worlds** | **Natural World** (`L48`–`L53`, `L86`–`L87`) · **City Block** (`L54`–`L59`, `L88`–`L89`) · **Stylised World** (`L60`–`L64`) · **Sci-Fi Hangar** (`L78`–`L85`) |
| ✅ **Year 4: Realism** | Realism (`L90`–`L93`, `L106`): references, photo textures, kitbashing, people with MPFB, interior lighting · **The Workshop** (`L94`–`L101`): an original interior built in detail passes |
| ✅ **Graduate: Specialisms** | `L65`–`L72`: simulation nodes, Rigify, walk cycle, Mantaflow, passes & light linking, game export, add-ons, ending with the **Capstone** |
| 💡 **Ideas for later** | Sculpting a character head · cloth for clothing · Grease Pencil 2D animation · camera tracking · more projects |

New lessons are always added at the end, so existing lesson codes never change.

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

Restart Blender after installing or updating. Lessons **L66–L67** switch on Blender's bundled **Rigify**
add-on (it ships with Blender but starts switched off).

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
- `checklist=[(label, fn_or_None), ...]` makes a challenge step: `fn` items are checked automatically, `None`
  items are ticked by the learner.
- `copy=("Copy path", fn)` adds a panel button that puts `fn(session)` on the clipboard (e.g. a file path to
  paste into a file browser).
- `Lesson(..., project="Name", chapter=n)` makes a multi-chapter project. Chapters share one scene, and
  starting a chapter cold rebuilds a checkpoint by replaying earlier chapters' Show Me steps.
- Reference models are built by `ref=` functions that receive a `RefBuilder` (`R.mesh`, `R.bm`, `R.paint`,
  `R.hide`). Lessons without any `ref=` simply have no reference.

Shared building blocks live in [`helpers.py`](learn_to_blender/helpers.py) (imported as `H` by every lesson):

| Helper | Use |
|---|---|
| `H.user_objects`, `H.bounds`, `H.counts`, `H.read_bm`, `H.edit_bm` | Read or edit the learner's meshes, live in Edit Mode too |
| `H.node(tree, idname, loc, key)` | Find-or-add a node, so running Show Me twice never duplicates nodes |
| `H.upstream(socket)`, `H.upstream_ids(socket)` | What feeds a socket: the core of every node-tree check |
| `H.sock_in`, `H.sock_out` | Enabled sockets by name (Mix and Random Value hide sockets per data type) |
| `H.output_node`, `H.empty_material`, `H.new_material`, `H.principled` | Material set-up and checks |
| `H.gn_get`, `H.gn_set` | Geometry Nodes modifier inputs (Blender 5 keeps them on `mod.properties.inputs`) |
| `H.look_at`, `H.layer_collection`, `H.fcurves`, `H.keyed_frames` | Cameras and lights, view-layer flags, animation |

Tips for checks that hold up:

- A check must **fail before** Show Me and **pass after** it. The test enforces both, so a check that's
  already true at the start of a step is reported as `WEAK`.
- The headless test runs every lesson in one scene, one after another. Don't rely on defaults: unlink old
  world nodes, set every value you check, and give materials unique names.
- Check what the learner can see (positions, sizes, links), not how they got there, so any reasonable method
  passes.

## 🛠️ Development

```text
learn_to_blender/
├── blender_manifest.toml   extension manifest
├── __init__.py             preferences, registration, file-load handlers
├── engine.py               Step / Lesson / Session, checking timer, reference builder, project checkpoints
├── overlay.py              instructions drawn in the viewport
├── ui.py                   sidebar panels and operators
├── helpers.py              scene, bmesh, node, material and animation helpers
└── lessons/
    ├── __init__.py         track list and lesson registry (order = lesson codes)
    ├── _common.py          imports and scene set-up shared by lesson modules
    ├── t01_…t12_*.py       core tracks (L1–L32)
    ├── p01_subway.py       Subway Station project (L33–L40)
    ├── y2_assets.py        Year 2: Making Assets (L41–L47)
    ├── p02_nature.py       Natural World (L48–L53)
    ├── p03_city.py         City Block (L54–L59)
    ├── p04_stylised.py     Stylised World (L60–L64)
    └── g_graduate.py       Graduate: Specialisms (L65–L72)
tests/
├── run.sh                  headless curriculum test
├── run_curriculum.py       the test itself (also prints the lesson list)
└── gui_smoke.py            opens Blender, plays lessons, takes screenshots
```

```bash
tests/run.sh                 # every lesson: each check must fail before Show Me and pass after it
tests/run.sh L51 -v          # one lesson (by code or id), verbose
tests/run.sh --list          # print every lesson/step code
./build.sh install           # regenerate LESSONS.md, build the zip, reinstall
ruff check learn_to_blender tests --select F --ignore F403,F405   # lint
```

The headless test plays all 72 lessons (550 checked steps, a few minutes) and rebuilds the reference model
at every step. Steps that need a real mouse or viewport (orbiting, switching workspaces, rendering) are
marked `interactive=True` and skipped there. `tests/gui_smoke.py` covers them with screenshots of a live
session:

```bash
blender --factory-startup --python tests/gui_smoke.py -- nature_4_forest:9   # lesson id : step
# LTB_FRAME=<distance>  frame the work and reference   LTB_SHADING=MATERIAL|RENDERED
# LTB_CAMVIEW=1         look through the camera        LTB_WAIT=<seconds> before the shot
```

With the Flatpak build, pass **absolute** paths to `--python` and `.blend` files, and keep files Blender must
read inside the project folder: the Flatpak sandbox has its own `/tmp`.

See **[CHANGELOG.md](CHANGELOG.md)** for what changed in each version.

## 📄 License & credits

[MIT](LICENSE) © 2026 Steven Nix

All lessons, reference models and images are original. Inspirations, trademarks and the rules for adding
third-party assets are in **[CREDITS.md](CREDITS.md)**.
