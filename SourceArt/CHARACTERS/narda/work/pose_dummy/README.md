# Pose dummy

A plain gray kid mannequin for animation reference. It has real child proportions (126.5 cm), a blank head and a sealed shell with no body detail. It is not a game asset.

- Shape source: the MakeHuman base mesh and child shapes inside the Python package `anny` 0.6.2. Those files are CC0 1.0. The rest of the package is Apache 2.0. The user asked for this dummy on 2026-12-23.
- The finished body is in this folder: `kid.npz` (full mesh, bones, weights), `kid_scan.npz` (plain shape before styling) and `play/kid.json` (the same body for the browser). All of it comes from CC0 sources.
- To build it again: `pip download --no-deps anny==0.6.2 -d dl`, then unpack the wheel into `an/`.
- Order: `body.py` (makes the dummy), `poses.py` (key poses), `film.py` (motion and joint test), `go.sh file.npz folder width height [fast]` (Blender pictures), `lay.py` (sheet and film frames).
- `kin.py` holds the joints. Each one is an anatomical angle with a hard limit: elbow 3 to 140, palm up 85, palm down 80, wrist 60 each way, knee 2 to 138, foot up 32. A lunge may pass the foot limit by a few degrees. `film.py` prints it.
- `slinky.py` tests Narda's clips for flips. It needs the files of `../pilot_arm`.

## Real motion with anime on top

- Source: CMU Graphics Lab Motion Capture Database, BVH conversion by Bruce Hahne (cgspeed), read from the public repo `Shriinivas/cmubvh`. Its readme quotes CMU: "This data is free for use in research and commercial projects worldwide." CMU also does not allow resale of the data itself. Check mocap.cs.cmu.edu before the game ships, because that site could not be opened here.
- Credit line that CMU asks for: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- Clips used: 124_13 underhand fast pitch, 75_13 hopscotch, 124_01 baseball pitch. Unpack the BVH files to `../mc/raw`. They are not in this repo.
- `mocap.py` puts a clip on the dummy, `anime.py` adds timing, bigger poses, stretch and trail, `look.py` shows raw clips, `stiff.py` and `order.py` measure lockstep, `cut.py` makes the film.

## Designed anime poses

- `style.py` turns the plain scan shape (`kid_scan.npz`, a copy of what `body.py` writes) into the action dummy `kid.npz`: longer limbs, bigger hands, feet and head (6.3 heads tall), elbow points, kneecaps, calves, shoulders, a line that shows the gaze. The biceps swells when the elbow bends.
- `cool.py` holds 15 key poses and the balance test. `act2.py` moves between them with a spring on every joint and prints the checks. `cut2.py` makes the film.
- `film.py` and `anime.py` are the two older tries. They run on the older body too.

## Current version: only the action

- `style.py` now builds the hands bone by bone (palm, three segments for each finger, round joints, a thumb that opposes) and draws no face line.
- `act3.py` holds the nine current clips: marker toss, spark flick, duel call, duel round, slingshot, ready stance, run (motion capture), jump and slide. It also draws the slingshot, marker, spark and a wall, sets the player camera, and prints the checks. `cut3.py` makes the film.
- `cool.py` and `act2.py` stay because `act3.py` uses their spring and pose code. The user rejected their extra finish poses and trails.

## Newest clips: act4.py

`act4.py` replaces the hand made clips of `act3.py`. Recorded people drive hips, legs and chest. The script adds slant, longer steps and faster timing, then layers the skills on top. It prints a check line for each clip. `cut4.py` makes the film. `scan.py` lists speed, direction, lean and air time of each recording. `pv.py` shows a recording on the dummy. `stiff2.py` compares hand made clips with real people.

Recordings: 143_01 run, 16_22 walk, 49_05 leap, 102_30 forward dash, 102_28 side dashes, 143_05 played backward for the backward dash, 124_13 toss, 13_17 fighting stance. All come from the CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu). The licence and credit notes above apply.

## Current version: play/

Input drives the body, and no recorded motion plays. The user wants films, so `film.html` (gray world, following camera), `clips.js` (labels and timed input) and `film.js` (records one file for each clip, at normal speed) make the film. `camlog.js` prints the camera distance. `index.html` is the older page with buttons.

- `core.js` holds the movement rules, the body and the skin. It needs no library.
- `index.html` holds the yard, camera, buttons, sound and effects. It needs `three.min.js` (npm `three@0.147`, MIT) beside it. `kid.json` is here.
- `exp.py` writes `kid.json` from `kid.npz`. It expects `kin.py` in a folder named `kid` next to its own folder.
- `test.js` measures response, distances, foot slip and joint jumps. `soak.js seed seconds` presses random buttons. `shot.js out.png view clip...` makes picture sheets, and expects the page in `site/`.
- Serve the folder over http, because the page loads `kid.json`.
- `jit.js` measures jitter for each clip, `slip.js` measures foot slip, `look.js` makes close picture sheets from any side.
- `sync.js` measures how late hips, shoulders and hands are behind the legs in a run and in a crouch.
- `arms.js` measures the arm swing, `rules.js` tests that impossible combinations do not fire.
- `clips_g.js` holds the ground and grip test. Run `CL=./clips_g.js node film.js ...` for it. `ground.js` measures feet on the ground and hands on the thing.
- `KidTerr` in `core.js` holds the test grounds and `KidThing` the test things.
- `hold.js` measures how deep a held thing cuts into the skin, by body part. `handj.js` measures sudden jumps of the held thing.
- `still.js` measures how long a pose stays nearly the same inside a dash or a jump.
- `jogt.js` measures the combat jog and its change into a run.
- `alive.js` measures how much each body part takes part in a move. `clips_j.js` holds the jog on stairs and bumps.
- `sr.js` prints how smooth a roll or quick step is.
- `rules.js` tests what the crouch and dash button does in each movement. `jd.js` prints jump distances. `ld.js` prints foot height at the landing.
- `rl.js` prints distance and time of the roll and quick step. `sk.js` prints the gap from skin to floor in a roll. `rt.js` tests both on uneven ground.
- `jc.js` prints speed, distance, height and air time of the six boost jump clips at the end of `clips_j.js`. `kb.js` tests that no knee folds through the back.
- `clips_k.js` holds the jumps and the knee slide. `jk.js` prints their speed, distance, height and air time, `po.js` how much the pose changes in the air, `sl.js` tests the knee slide on every ground. The input `aim` draws the sling without a shot.
- `clips_l.js` holds the one and two knee slides, the backward moves, the jumps and the stairs. `lean.js` prints the lean of the trunk, `jk2.js` the jerk and the slowest moment in the air.
- `clips_m.js` holds the settled slides and the four beat jumps. `slt.js` prints time, distance and speed of both slides.
- `clips_n.js` holds the moving jumps with the backward lean. `la.js` prints the lean of the trunk in the air.
- `arm.js` prints how far out, how high and how fast the hands go in the air, and how well they match the legs. `armrun.js` prints the same for the run and the jog.
- `hang.js` is the cloth hanger test: how far out the upper arm goes, how often both elbows are level with the shoulders and how far the upper arm swings.
- `clips_p.js` holds the walk, the run and the jumps after the Fortnite clips. `tw.js` prints how far the shoulders and hips turn in the air and where the hands are. The one knee slide has a switch, `walkSlide` in `core.js`. Older clip files that say jog now show the walk.
- `clips_r.js` holds idle, walk, walking jump and backward jump. `idm.js` prints how far each body part goes in idle, walk and run, and which hip is high.
- `clips_s.js` holds the walk, the normal jumps and the button on each movement. `knee.js` prints one walk step, `side.js` measures the slide in each direction.
- `clips_t.js` holds the full turns and the back slide. `turn.js` measures them, `soak_360.js` plays at random with fast spins and a held button.
- `clips_y.js` holds the loose normal jumps and the rule for the next running jump.
- `clips_aa.js` holds the walking jump next to the running jump, `clips_ab.js` holds sideways jumps for `turn.js`.
- `clips_ac.js` holds the new backward jump and the camera rules. The look button is gone since the camera settles behind the kid.
- `clips_ad.js` holds the camera that settles behind the kid, `clips_ae.js` holds hard stick changes for `turn.js`. `look_test.js` checks that a camera swing of the player changes nothing on the kid.
- `clips_af.js` holds walking and jumping only. `off.js` measures the takeoff, which `jk2.js` leaves out.
- `clips_ag.js` holds the ready walk, from standing to walking to a stop.
- `clips_ah.js` holds the walk with the step pattern of the run and the idle jump while walking. `flow.js` prints how evenly the parts move over one step cycle.
- `clips_ai.js` holds the combat jog in place of the walk and the sudden stops. `stop.js`, `stopj.js`, `stopx.js` and `wallstop.js` check the stop.
