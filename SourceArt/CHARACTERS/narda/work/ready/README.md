# Narda, ready for the current moves

Narda does every current move of the motion code (`../pose_dummy/play/core.js`) on her own 114 bones: idle, combat jog, run, sudden stops, turns, crouch, crouch walk, knee slide, quick step back, idle jump, running jump. The original files stay untouched. Nothing here is in the game.

## Was she ready before? No

| Fault | Before | Now |
| --- | --- | --- |
| Skirt | Solved once for each old clip, so it could not follow the new moves | `narda.js` moves it live from the legs |
| Leg points that show through the skirt, mean of all moves | 41 with a plain cloth solver | 1 to 2 of about 1,400, most at a hard landing (up to 89 points for a moment) |
| Hair | Tied to collar and arm bones, so it folded at the shoulders in a run | Follows head, neck and upper spine |
| Hair and shirt | One piece, joined at a point | Two pieces |
| Quads, LOD0 | 0 | 70 percent of the faces, 85 percent of the surface, no visible point moved |
| Doubled faces, lone edges | 2 and 1 | 0 and 0 |
| Triangles, LOD0 to LOD3 | 15,373 with the first new glasses | 14,999, 7,500, 3,489, 1,100 |
| Most bones on a point | 4 | 4, 4, 2, 2 |
| Hands | Sink into the skirt | The arms open to the side by up to 18 degrees, slowly, so there is no jitter |

## How the skirt works

Eight panels of four bones hang from the waist. Spheres that wrap her real legs and feet lift each panel as far as needed, also between two panels. The floor lifts it too. When the leg goes away, the panel falls back with weight. Fixed limits keep it from going over the waist. The bones only turn, so no cloth stretches along its length.

The same rules must be written again in C# for the game. Until then, the baked clips carry the skirt motion.

## Files and order

1. `labs.py`, `nexp.py`, `fix.py`: read `m0.blend`, write the point lists and the fixed weights.
2. `nk.py`, `colfit.py`: her joints in the words of the motion code, and the leg spheres.
3. `bake.js`: 15 moves as data, 30 frames a second, in place. Loops close at 0.0 cm.
4. `ready.py`, `fbx.py`, `back.py`: the Blender file, the FBX files, and a check that reads them back (0.001 cm).
5. `nexp.py -- ready`, `nk.py fix.npz narda.json ready`: the final mesh for the film. Keep the leg spheres from the mesh before the thinning.
6. Checks: `pk.sh` (skirt), `arm.js` (hands), `vol.js` (joint width), `samek.js` (the gray kid still moves the same: 0 cm).

`fix.npz`, `narda.json`, the blend, the FBX files and all pictures stay out of this public repo.

## Weak points

- Unity and a phone are not tested.
- The knee keeps 36 to 51 percent and the elbow 62 to 66 percent of its narrowest width at the deepest fold. The skirt hides most of the knee. The rest of the arm keeps 91 to 100 percent.
- The slingshot or the right hand still touches or enters the skirt for parts of the jog.
- A high knee lifts the front hem, and a kicked heel lifts the back hem. The leggings below the knee cover her.
- The hair has no bones of its own, so it bends but does not swing.
- LOD1 to LOD3 are triangles. LOD2 and LOD3 have no blink.
- The shirt still shows the Mulawin art.
- In the game she is 1.30 m tall. The motion code draws her larger, so at the same step rate the world speeds are about 13 percent lower.
