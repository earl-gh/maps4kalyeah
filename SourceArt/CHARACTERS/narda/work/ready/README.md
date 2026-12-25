# Narda, ready for the current moves

Note: this page describes v42. The scripts `narda.js`, `page.py`, `cut.js` and `../pose_dummy/play/core.js` already hold the start of v43: live creases, own finger angles for the slingshot, a natural right arm in idle, a smoother camera in turns. They need the mesh of `../new_mesh/`. The C# files are still v42.

Narda does every current move of the motion code (`../pose_dummy/play/core.js`) on her own 114 bones, with 12 hair bones added after them (6 by `hair.py`, 6 more by `../new_mesh/nk43.py`): idle, combat jog, run, sudden stops, turns, crouch, crouch walk, knee slide, quick step back, idle jump, running jump. The original files stay untouched. Nothing here is in the game.

## What v45 changes

- **Hand.** New closed fist, grip and open hand, by the rules of `HAND_STUDY.md`. In jog, run, slide, quick step and crouch walk the free hand is the true closed fist (`core.js`, pose `fist`). `fj.js` finds the largest step of a finger joint.
- **Hair.** `Hair.step` in `narda.js` is a hanging chain in the world: fixed lengths, wind, a wall at the back. The first joint sits at the crown (`hair.py`), the three locks share two thirds of their swing (`hone`), and the upper part follows the lower part (`hcurve`, `hup`). So the hair leaves the head in one curve and never folds at the nape. `hm.js` measures the steps of the tips, `hs.js` the hair under the shirt.
- **Page.** Clear glass throws no shadow. The shadow map is finer.
- `unity/` still holds the version before v45. The port follows when the user approves the look.

## Was she ready before? No

| Fault | Before | Now |
| --- | --- | --- |
| Skirt | Solved once for each old clip, so it could not follow the new moves | `narda.js` moves it live from the legs |
| Leg against skirt | Knees come through on a hard landing | No knee or shin shows through in any close look at the worst pictures. The cuts that a counter still finds lie hidden under the cloth |
| Back hem in the run, highest over the ground | 72 cm, as high as the hip | About 40 cm, as high as the knee |
| Hem under the floor in a slide | Up to 4 cm | 0 |
| Hair | Tied to collar and arm bones, so it folded at the shoulders in a run | Three locks of two bones each. They follow head, neck and chest, lag, swing once and settle (7 cm at most) |
| Hair and shirt | One piece, joined at a point | Two pieces |
| Quads, LOD0 | 0 | 70 percent of the faces, 85 percent of the surface, no visible point moved |
| Doubled faces, lone edges | 2 and 1 | 0 and 0 |
| Triangles, LOD0 to LOD3 | 15,373 with the first new glasses | 14,999, 7,500, 3,489, 1,100 |
| Most bones on a point | 4 | 4, 4, 2, 2 |
| Hands and slingshot | Touch or enter the skirt in the jog | A search finds the smallest turn of shoulder and elbow that clears the real skirt, chest and head. Hands touch it in 0 to 2 percent of the pictures, the slingshot in 0 to 6 percent, for a moment |
| Knees and elbows at the deepest fold | Narrow | Four shapes give the lost volume back: `Fix_Knee_L`, `Fix_Knee_R`, `Fix_Elbow_L`, `Fix_Elbow_R` |
| Shirt | Art of a TV show | An own print: sun, Piko court, red stone, the word PIKO |
| Real speed at 1.30 m | 3.28 m/s jog, 5.40 m/s run | 3.80 m/s and 6.25 m/s, the same as the gray kid, with steps that are 7 percent quicker and 7 percent longer |
| Stand up from the knee slide | The left foot flew back and up for four pictures | The knee comes first, then the foot plants. The gray kid gets the same repair |

## How the skirt works

Eight panels of four bones hang from the waist. Spheres that wrap her real legs and feet lift each panel as far as needed, also between two panels. The floor lifts it too. When the leg goes away, the panel falls back with weight. Fixed limits keep it from going over the waist. The bones only turn, so no cloth stretches along its length.

In a long skirt a high knee or a kicked heel has to lift the hem. So Narda keeps the knee under the hip line (`K.knee`) and the free foot 40 cm below the hip (`K.heel`). The gray kid has neither limit.

## Unity code

`unity/` holds the same rules in C#. It is not under `Assets`, so it is not in the game.

- `NardaMotion.cs`: skirt, pouch, hair, arms and joint shapes as plain math. It uses no memory after the start. Slow pictures are cut in steps, so the skirt at 30 pictures a second stays within 0.2 cm of 60 on average.
- `NardaLiveParts.cs`: the component for the top object of the hero. It works after the Animator, on LOD0 and LOD1 only, and only on screen. It checks the rig at the start. When joints do not sit where they should, it says so and leaves the baked clips alone.
- `NardaClips.cs`: the ground speed of each moving clip, so that the feet stay where they land at any speed.
- `NardaRigData.cs`: the numbers of the rig, written by `gen.js`.

`unity_test/` runs that code outside Unity. `node ref.js 0 1 2 3 4 5 6 8 9 10` writes 2,448 pictures of the motion code, then `dotnet run -c Release -- ../ref.bin 1` in `unity_test/test` compares: the hem differs by 0.003 cm at most. With `rig` in place of `1`, the whole component runs on a stand-in for the Unity classes, on a turned, moved and scaled hero: 0.8 degrees and 0.4 cm at most.

## Files and order

1. `labs.py`, `nexp.py`, `fix.py`: read `m0.blend`, write the point lists and the fixed weights.
2. `nk.py`, `colfit.py`: her joints in the words of the motion code, and the leg spheres.
3. `bend.py`, `hair.py`, `shirt.py`: joint shapes, hair bones, shirt print.
4. `bake.js`: 15 moves as data, 30 frames a second, in place. Loops close at 0.0 cm.
5. `ready.py`, `fbx.py`, `back.py`: the Blender file, the FBX files, and a check that reads them back (0.001 cm).
6. `nexp.py -- ready`, `nk.py fix.npz narda.json ready`: the final mesh for the film. Keep the leg spheres from the mesh before the thinning.
7. Checks: `pc.sh` and `cut.js` (skirt against legs, hands, slingshot), `bk.js` (back hem), `fl.js` (floor), `jolt.js` (hands without jitter), `hj.js` (hair), `slip.js` (planted feet), `kn.js` (knee height), `vol.js` (joint width), `samek.js` (the gray kid against an older `core.js`: 0 cm, except the repaired stand up).

`fix.npz`, `narda.json`, the blend, the FBX files and all pictures stay out of this public repo.

## Not tested

Unity and a phone. This machine has neither. The C# code compiles and gives the same numbers, but the first run in the Unity editor and the time it takes on a phone are still to be seen.

LOD1 to LOD3 are plain triangles, and LOD2 and LOD3 have no blink, on purpose: they are only seen from far away.

- `cu3.js`: close-ups for looking. Replays a move once, draws only the wanted frames. `CL=./cmix.js node cu3.js out.png clip frame:bone:angle:dist ...`
- `shaud.js`: height of the shoulder joint and the shoulder skin against the rest pose, for each move.
- `strain.js`: longest thread, jerk and time of the skirt cloth.
- `cu4.js`: the same close-ups for late frames of a long move. Simulates without drawing first, so it is faster.
- `snap.js`: single frames exactly as the film shows them.
- `dig.js`: where the finger tips are against the opening of the waist pouch during the reload.
- `el.js`: angle of the left elbow while she aims.
- `pa.js`: height of the pull hand against the nose, elbow against the hand, bend of the wrist, for each shot.
- `roll.js`, `tm.js`: bend of the elbow and roll of upper arm and forearm, frame by frame and the worst values of each take. `roll_l.js` is the same for the bow arm.
- `lw.js`: bend of the left wrist at full draw. `ln.js`: lean of hips, chest and head at each shot. `sp.js`: skin that comes through the shirt at the shoulders.
- `rk.js old new`: how far the right arm, head and spine differ between two versions of `core.js`.
- `hv.js`: how high each part of the hair floats, for three different lots.
- `../new_mesh/clean.py`: takes stray stitch marks off the body of the shirt.

The float of the hair is drawn by lot. `hsd` in `narda.js` sets the start of the lot, so that tests and film parts repeat exactly. Set it to 0 in the game, then each start is different.
