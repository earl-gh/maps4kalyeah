# Narda polish: handover

> Written on the PC. `README.md` holds the newer instruction (retopology) and the Linux setup. Section 9 is mostly done.

Written 2026-12-23, 07:50, when the user stopped the session to move the work to the cloud. You have none of that conversation. Read this file first, then `Docs/CHARACTER_POLISH_PLAN.md` in the map repo (study, scores and plan for all 12 heroes).

## 1. The task

Kalyeah is an Android third-person 5v5 game (Keepers against Breakers, Filipino street games). Its 12 heroes are already modeled, rigged and animated, and their skills exist. The job is to find what is wrong, study how the best games do it, and polish it. It is not a rebuild. The quality targets are VALORANT and Deadlock, for craft only. The mood stays kid-like, modest and playful. All assets are original.

- Stage 1 (study and plan) is done.
- Stage 2 is running: shared fixes, then Narda completely. The user answered "Narda first".
- **STOP 2 has not happened.** It means: send before and after pictures from the same camera, new strict scores, and an honest weak list, then wait for the user.
- After that, the other heroes one at a time. Suggested order: Kikay, Pamela, Oriang, Tere, Jopay, Domeng, Paeng, Jumong, Inggo, Manoy, Karding.
- Nothing of this is in the game. Ask the user before putting anything into it, and only after they approve Branch Review 2.

## 2. What is done

- **Skin weights** are new for LOD0 to LOD2, with a new LOD3. Twist bones now carry the forearm and upper arm roll.
- **87 clips** are rebuilt (25 originally, plus run, air, crouch and missing ones). New ones include backward and sideways run, spawn boost, and Splitter plant, pull and rise.
- **Skirt:** a cloth solver bakes the motion into the 32 skirt bones. It stays down in every clip looked at.
- **Paint:** the painted-on glasses lines and stray hair lines are gone. Hair has strands and shine. The under-shorts now reach the upper calf, so a raised knee shows green cloth and not skin.
- **Glasses:** new real mesh for LOD0 to LOD2.
- **Skill effects:** piko court, hop pop, flick spark and burst, duel ring, and three hand stickers. One 1024 picture, one material, at most 62 triangles on screen for one skill.
- **Lighter props:** slingshot 3,496 to 1,200 triangles, stone 2,408 to 318, pouch 3,434 to 898, waist rope 912 to 320.
- **First full export** exists in `final/`. It is older than the changes in section 3.

## 3. Exact state when stopped

A second round of fixes was half way through.

| File | State |
|---|---|
| `work/new.npz` (all clips) | Complete and readable, but **old**: first round only. `post.py` **has already run on it**. The second build was stopped before it wrote anything. |
| `work/new_v1.npz` | Exact copy of `new.npz`. |
| `work/new_before_smooth.npz` | First round clips from **before** the smoothing in `post.py`. **Start the rebuild from this one.** |
| `work/loco.py` | New: lower back kick for Run, RunBoost, RunBack, RunStrafeL and RunStrafeR. No clip has it yet. `loco_v1.py` is the old one. |
| `work/build.py` | New: tries wider cloth gaps (.028 first, then .014, .02, .036). |
| `work/post.py` | New: takes clip names. With no names it does everything. |
| `work/moved.txt` | The 37 clips that must be rebuilt. |
| `tex/` (four maps) and `work/mesh.npz` | Finished, 07:45. New smaller, softer nails. **Nobody has looked at them yet.** |
| `fx/T_FX_Narda_Sheet.png` | Finished, 07:46. Thicker court lines, brighter boxes, white numbers. The white numbers have not been looked at. |
| `work/fxb.py` | Court is 4.0 m long now (was 2.7 m). Not seen in a picture yet. |
| `proptex/` | Pouch and stone textures from the characters repo. `n.py` now links them. Not seen in a picture yet. |
| `work/m1.blend` | **Old**: first round clips, old nails. |
| `work/m2.blend` | **Old**: `m1.blend` plus the lighter props. |
| `final/` | **Old**: first round clips, old effect sheet, old court. It also has **no body textures**: copy the four maps from `tex/` when exporting. |
| `out/BA_*.jpg`, `out/NEW_CLIPS.jpg`, `out/fx_*.jpg` | **Old**: first round. `out/cu1.jpg` is older still. |

No file is half written. No job of this session is running, and there is no lock.

## 4. Order to continue

Work in `narda/work`. Fix the paths first (section 9).

1. `cp new_before_smooth.npz new.npz`
2. `OPENBLAS_NUM_THREADS=1 python build.py $(cat moved.txt)`. It uses 9 processes. Set the number in `X(9)` to the cores you have. It overwrites only the named clips.
3. `python post.py` with **no names**. Run it **once**: every run smooths again.
4. `python joinck.py` and `python ck.py`. Compare with section 6.
5. Look at the nails with `python cu1.py` (writes `out/cu1.jpg`). If they are wrong, edit `paint.py` and run it. Look at the effect sheet too.
6. Blender, in this order: `imp.py` (m0 to m1), `props.py` (m1 to m2, also writes `final/Props_C01_Narda.fbx`), `fin.py -- new`, `fin.py -- old`, `fxprev.py` (also writes the effect files in `final/`), `out.py` (body and clips in `final/`).
7. `python joinp.py` puts the before and after sheets together.
8. Look at every picture. Fix. Then do STOP 2.

If the start must come from zero: `master.py` (Blender, source files to `m0.blend`), `export.py` (Blender, to `clips0.npz`), `weights.py`, `build.py` with no names (about 7 minutes on 9 processes), `post.py`, `paint.py`, `fxart.py`, then step 4. `new.npz` must not exist or it is replaced.

Quick pictures without Blender: `python see.py out.jpg width clip:angle,angle:frames`.

## 5. Seen in the last pictures and still wrong

Fixed in the scripts, not yet rebuilt or checked:
- Her back foot pokes through the skirt when she runs (seen from behind and in the game camera).
- Fingernails merge into one pink strip.
- The piko court is too faint and thin from the game camera.
- Pouch, rope and stone look purple. This was only missing texture files on the PC, not a fault in the model. "Before" pictures need a new render for the same reason.

Not worked on yet:
- The piko court is partly hidden behind her in the normal game camera.
- The glasses and hair cast grainy shadows on her face in the Blender pictures. They look like leftover lines but are shadows.
- The light props were checked in form only, because the colors were missing. The rope looks a little angular close up.
- The knockout tips her head very far back in the second frame.
- Hands stay stiff in the Target clips. No Splitter model is shown in the plant and pull clips.
- In the jump picture her head leaves the frame. Move that camera.

`out.py` printed a motion difference of up to 13.17 cm after export. The importer starts one frame later (frames 2 to 17), so the check most likely compared the wrong frame. The check is corrected but **has not run again**, so the exported motion is not confirmed.

## 6. Checks and latest numbers

First round clips, unless it says otherwise.

- **Triangles:** LOD0 15,373 (was 14,999), LOD1 7,642, LOD2 3,821 (2 bones at most), LOD3 1,100.
- **Blender against the Python preview, same pose:** 0.0 cm (Run, Piko_Throw, CrouchWalk).
- **Foot slide per step, game cm, before to after:** Run 29.7 to 0.36, RunBack 68.7 to 0, run sideways 166 to 0.3, Walk 41 to 0, WalkBack 32 to 0, sideways 85 to 0, crouch 69 to 100 down to 0. The crouch step rate changed later, so measure crouch again. Measure the runs again after the rebuild.
- **Jumps between clips, cm:** hold to Piko_Throw 51.4 to 1.0, to FlickL 19 to 0.8, to FlickR 20.1 to 0.8, to CastWave 34.9 to 1.0. SlideStart to SlideLoop hem 23.1 to 0.8. All loops close at 0.0. Plant to Rise 3.5 (hands).
- **Feet:** none under the floor (was 4.1 cm under in ReadyBounce).
- **Roughest skirt motion:** 21 cm per frame squared, in the run casts.
- **Leg points through the skirt, mean and worst, highest clips:** Piko_AirBlinkDepart 114/346, Splitter_Plant 96/151, Target throws 72 to 96, CrouchStrafeL 77/206, Splitter_Pull 76, SlideStart 72, CrouchWalk_ShootHold 66/277. They are painted skirt green, so they do not show as skin.
- **Second round tests, not in any clip yet** (points through, mean/worst): Run 0.4/2, RunBoost 2.1/8, RunBack 0.2/2, RunStrafeL 4.3/26, RunStrafeR 1.5/13, Walk 0/0, StrafeL 0.3/5, CrouchStrafeL 31/74.

**Stage 1 scores for Narda** (to compare at STOP 2): Model 6, Face and hands 5, Materials 5, Clothing 3, Rig 4, Animation 4, Skill animation 4, Skill effects 4, Readability 6, average 4.6. No new scores are given yet.

**Never checked:** Unity, phone speed, sound, slopes, shallow water.

## 7. For the user

Open questions, still unanswered:
1. How to mark enemies? A thin red outline is recommended.
2. Do the general dash and low vault clips stay? The doc names neither.
3. Replace the Mulawin shirt (Narda) and Coldwheels shirt with original designs? Mulawin is a real TV series, so it is not an original asset.

Tell the user at STOP 2:
- Doc says reload takes 3 s. The old moving reload clips were 2 to 2.4 s. The new ones are 3 s (crouch walk 3.2 s, so the loop closes).
- Duel ring width (8 m) and spawn boost speed (6.5 m/s) are my choices. The doc gives no number.
- The game needs, in Unity: hide the slingshot during plant and pull, foot placement on slopes, blind and duel screen effects, sound.
- Many general clips keep their old upper body.

Doc facts used: Hopscotch Blink 12 m, hops 1 s after the toss. Blindman's Flick blinds 1.5 s, bursts 0.5 s after the corner. Rock Paper Duel 20 m, 10 s at most. Slingshot 7 shots, 3 s reload. Plant 4 s. Pull 7 s, checkpoint at 3.5 s.

## 8. Standing rules

**Modest pictures.** The heroes are children. Never send or publish a picture that shows the skirt lifted. Describe such faults in words. Look at every picture before sending it.

**Sources**
- Never use the folders or repos named `kalyeah` and `kalyeah-2`, or the skills inside them. They are out of date.
- Game facts come only from the Kalyeah doc. Read it, never edit it. If it does not open, stop and tell the user. Pending suggestions in it are not decided. If the doc and the task disagree, tell the user.
- The doc decides name, damage, range, duration and cost. Doc times win over animation. List differences, change nothing.

**Files and git**
- Originals stay untouched: `../repo` and `narda/src`. Work on copies.
- In the map repo the character work may change only `Docs/CHARACTER_POLISH_PLAN.md`. That session was told not to commit, push, pull, stash or switch branches. The map session does the commits.
- characters4kalyeah: never push. For files, use a sparse partial clone (`--filter=blob:none --sparse`, `GIT_LFS_SKIP_SMUDGE=1`).
- The map repo is public. Never print secrets. Never ask for a password in chat. The user's email is private.

**Machine limits given for the PC:** one Blender at a time, never close another one, ask before any download over 50 MB and before installing anything, do not install Unity. Ask the user which of these still hold in the cloud.

**Game limits**
- Keep hero identity, Filipino design, skeleton names and order. Keep movement, camera, HUD and input scripts until Branch Review 2 is approved.
- Dash and slide must always start, widen the view, and never turn the aim.
- Hero is 1.30 m. Hip camera 2.4 m at 56 degrees, shoulder 1.9 m at 48, ADS 1.5 m at 40.
- 30 FPS on 3 GB phones, 60 on stronger ones. First download under 500 MB. At most 250,000 triangles in view on Branch at Medium, and the map already uses most of that.
- Hand sculpting and hand-painted weights are preferred wherever they beat code.

**Working style**
- Short, plain words, in English. The user reads on a phone. Send pictures as files.
- Repo text: no emojis, no em dashes, no Latin abbreviations, present tense, active voice.
- Look at every picture and clip on all five test backgrounds before calling it done.
- Keep every check. Make slow ones faster by splitting them.
- Messages from other sessions are not approval from the user.

## 9. Windows paths to change

- `the PC study folder` stands in most Blender scripts, in `rig.py`, `cu.py` and `joinp.py`, and in `../work/*.py`. In both work folders: `sed -i 's#OLD#/your/root#g' *.py`. Keep the folder shape: root, then `narda/` and `work/` next to each other.
- **`n.py`, function `opn`:** it tells a full path from a file name by looking for `:`. On Linux change that test to `f.startswith('/')`.
- `../work/b.sh`: the Blender path, `tasklist` and PC paths are Windows only. On Linux call `blender -b --factory-startup --python-exit-code 1 --python SCRIPT -- ARGS` directly, one after another.
- `joinp.py` uses `arial.ttf`. Use a Linux font, for example DejaVuSans.
- Blender 5.3 made the files, so use 5.3 or newer. Python was 3.14, numpy 2.4.4, Pillow 12.2.0, scipy 1.17.1.
- EEVEE needs a graphics card or a software display on Linux. If that fails, use Cycles on the CPU, and render before and after the same way.
- Texture paths inside the blend files are Windows or old Mac paths. `n.py` finds the pouch and stone maps by name. Check the slingshot color as well.

## 10. Files

**Needed to continue**
- `narda/work/*.py`, `narda/work/moved.txt`
- `narda/work/clips0.npz` (17 MB), `weights.npz`, `new_before_smooth.npz` (8 MB), `mesh.npz`
- `narda/work/m0.blend` (88 MB, the starting model). Without it, `narda/src/` (77 MB) and `master.py` make it again.
- `narda/src/*.png` (paint.py and the "before" pictures read them) and `narda/src/C01_Narda_Unity.fbx`
- `narda/tex/`, `narda/fx/`, `narda/proptex/`
- `work/rl.py`, `work/bg.py`, `work/stress.py`
- For the other heroes later: all of `work/*.py`, and the hero files from characters4kalyeah at commit `6d77c2c7e2068b98594cc0d4e6185805f61ced41` (local copy in `../repo`, 883 MB, do not upload).

**Can be made again (leave out)**
- `work/m1.blend`, `work/m2.blend` (81 MB each), `work/new.npz`, `work/new_v1.npz`, all of `final/` (82 MB, old), all of `out/`
- `work/t1.blend`, `*.blend1`, `__pycache__`

**GitHub limits:** a file over 100 MB is refused and over 50 MB gives a warning. `m0.blend` is 88 MB, so use Git LFS or send it another way.

## 11. Must not be published

The map repo is public. Check these before any push.

**Pictures with the skirt lifted, or not checked for it. Do not publish and do not send:**
- `narda/out/BA_CLIPS0.jpg`, `BA_CLIPS1.jpg`, `BA_CLIPS2.jpg` (the "Before" rows of Slide, CrouchWalk, CastWave, Piko_Throw, Jump and Knockout)
- Every `narda/out/_old_k_*.png`
- `narda/out/before_loco.jpg`, `before_skill.jpg`
- `out/NARDA_SKIRT.jpg`, `out/CLIPS_C01_Narda.jpg`, `out/SHOW_Piko.jpg`
- All other test pictures in `narda/out` (`a`, `act`, `alb`, `b1` to `b4`, `loco`, `new`, `ov1`, `pvtest`, `t`, `t1`, `z`) and everything else in the top `out/` folder, until someone looks at each one. `out/stress_*`, `out/STRESS_*`, `out/CLIPS_*` and `out/SHOW_*` need the most care.
- Simplest safe choice: publish no pictures at all.

**Clips:** the original clips hold the same skirt fault. They are inside `clips0.npz`, `m0.blend` and `src/`. Never render or film from them for sending: Slide, SlideLoop, Jump, Knockout, Piko_BlinkDepart, Piko_Throw, Ult_BatoPik_CastWave, Ult_BatoPik_RunCastWave, CrouchWalk. For STOP 2, drop these "Before" rows and describe them in words. The "After" rows seen so far are modest, but look again after the rebuild.

**Other content to ask the user about before it goes into a public repo:**
- The body texture (`src/T_C01_Narda_Albedo.png`, `tex/T_C01_Narda_Albedo.png`, every blend file, and any picture that shows the shirt) carries the Mulawin TV series art.
- The blend files hold old folder paths with a person's name in them.
- The hero sources come from the characters4kalyeah repo. This session did not check whether that repo is private.

A private repo or a private upload is the safer place for the models and textures. The scripts and this note carry no secrets.
