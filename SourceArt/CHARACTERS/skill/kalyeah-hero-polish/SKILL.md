---
name: kalyeah-hero-polish
description: Polish a Kalyeah hero (Jumong, Inggo, Jopay, Oriang, Paeng, Kikay, Karding, Manoy, Tere, Pamela, Domeng, or Narda again) to a game-ready, animation-ready model with the finished movement and slingshot shooting, the way Narda was done. Use it whenever the user names one of these heroes or "the other characters" together with model, mesh, retopology, quads, hands, fingers, hair, skirt, cape, shirt, texture, rig, weights, bending, clipping, idle, run, jump, slide, crouch, shooting, reload, skill animation, a movement video or a character review, also when they only say "next character" or "do the same as Narda". Holds the user's decisions, the guide and studies, the motion code, checks, and a tool that puts any of the 12 heroes on the current motion in one command. Not for the map, the game scripts or the design doc.
---

# Polish a Kalyeah hero

Kalyeah is a third-person 5v5 phone game with 12 child heroes who play Filipino street games. Narda came first and took about 85 rounds of correction. Jumong and Inggo followed. This skill exists so the next heroes do not need those rounds again: most of the user's corrections were about taste and body logic, not about Narda, so they already apply to every hero.

Polish means the same child, made well. It is not a redesign.

**The rule that matters most: clean the hero's own surface, do not fit Narda's parts to him.** With Jumong (hero 2) the head, arms and clothes started from Narda's parts and were pushed towards him. Every round drifted further, and the user said so four times: "you are building a new model instead of just polishing the original". Narda's parts give only the edge flow (how the rings of quads run). The shape comes from the original mesh, the face from the character sheet. `references/match-original.md` has the method and the gate; read it before any mesh work.

## Read first

| When | File |
|---|---|
| Always, before any work | `references/user-direction.md`: what the user decided and what they hate |
| Always | `references/heroes.md`: the section of this hero |
| Before hair or clothes | `references/hair-cloth-library.md`: how VALORANT builds hair, how hair grows, folds, sewing, colors, what failed |
| Before head, body, clothes, hair, props | `references/match-original.md`: how to stay 1 to 1 with the original and the sheet |
| Before mesh, weights, UV, texture | `references/guide.md`: use its contents list, read the sections you need |
| Before any hand or grip | `references/hand-study.md` |
| Before touching bends or joints | `references/body-study.md`, and guide sections 9 and 10 |
| Before new moves or skill animation | `references/motion-study.md` |
| Before running or changing a script | `references/pipeline.md` |

`references/all-heroes-study.md` has the first study with all 36 skills. The three files `narda-motion-files.md`, `narda-mesh-files.md`, `gray-kid-files.md` explain single scripts. Older pages describe older stages: when two pages disagree, `user-direction.md` wins, then the newest date. If the repo has a newer `SourceArt/CHARACTERS/CHARACTER_GUIDE.md`, use that one.

Skill names, damage, ranges and times come only from the Kalyeah design doc (link in `user-direction.md`). Read it, never edit it. If it does not open, tell the user and do not fill the gap from memory.

One hero, one conversation: the user wants each next hero in a separate conversation, one at a time. State on 2026-12-26: Narda (1), Jumong (2) and Inggo (3) are polished and in review, Jopay (4) is next.

**Do these from the first day. Each one cost a round of correction on Inggo:**
1. The face is traced: sheet and model on top of each other (`trace.py`), never judged side by side. One clean jaw line from the front and from the side.
2. The body is complete and closed inside the clothes, before any cloth.
3. The top of the shoulder is not pressed down, and no skin bulges below the armpit.
4. Sewn parts that a player sees (pockets, cuffs, straps) are modeled with thickness and a real opening.
5. Loose parts (ribbon, strap, bag) never cut into face, ear, clothes, shoulder, arm or slingshot. Count real cuts, not only distances.
6. Glass is a solid clear body without any tint (`scripts/mesh/glass.js`).
7. The slingshot stays 2 cm or more from the face in guard, in every move and in the reload (`slingshot_gap.js`). `K.sl.num.il` moves the guard arm, `K.sl.num.fl` opens the elbow in a reload on the move.
8. The movement is the same as Narda's (step 10), checked before the first film.
9. The film shows all finished heroes side by side with the column of close cameras. One output, nothing else.
10. A change that touches how a hero moves, or that gives one hero something the others do not have, is told to the user before it goes in, with the reason.

## The order of work

Each step ends with a look at pictures and a check with numbers. Go on only when both agree.

1. **Connect the hero to the finished motion.** One command, a few seconds:
   `bash scripts/connect/connect.sh HERO.fbx ALBEDO.png work/HERO`
   It needs Blender, Node with Playwright, Python with numpy. All 12 heroes pass the joint checks. It gives a page in `work/HERO/site` and a list of faults. Then `node scripts/connect/look_hero.js work/HERO/site sheet.png 0:1:20 1:1.6:60 2:1.4:60 5:0.9:90 7:1.6:60 8:1.5:90` draws a sheet (move:second:angle). Now you see the hero in real moves before you change anything, and every later step can be compared with it.
   Skirt, cape, bag and hair bones only follow their parent here. The body can come through, so do not send pictures of such a hero yet.
2. **Audit like a stranger.** Measure (`scripts/measure`), look from eight sides, in the game view and close. Write the ten scores of guide section 17 and the worst faults, worst first. Compare with `heroes.md`, some faults are already known.
3. **Agree the direction with the user**, in one short message: what stays, what changes, brand or likeness questions. **The character sheets of all heroes are in characters4kalyeah, folder `sheets`** (study only). Ask the user for one only when it is missing or too small. The original 3D face is a rough copy of that sheet, so the sheet is the target for the face, the colors and every worn item. Look at each item on the sheet enlarged, front and back, before building it. Then work through without stopping for things the user has already decided.
4. **Body first:** true volumes, clean closed rings of quads, arms, legs, hands and feet. Take the edge flow from the shared parts, then pull every point onto the ORIGINAL surface with `scripts/match/stick.py` and run the likeness gate `scripts/match/like.py`: under 0.45 cm mean per part, or a stated reason. Measure the shoulder height against the original here (`sil.py`); it came out low on both heroes. The twelve get equal quality, not equal bodies.
   **The body is one closed surface, also inside the clothes [the user decided this]:** neck to chest, chest to arms, hands and fingers, belly to pelvis, pelvis to thighs, legs and feet. No floating parts for a player who looks into an opening. Pelvis and upper thighs are a smooth doll shape with plain painted undershorts, never bare skin. Close it with `hips.py`, prove it with `open.js`.
5. **Weights and bends** on a plain gray mesh. Check the top of the shoulder and the skin below the armpit with the arm hanging, at 90 degrees and at full pull: no pressed step beside the strap, no lump under the arm. The fix is the step `web` in `inggo.js`. No UV before the bends pass. All 16 twist bones need weight, they are empty on every old hero.
6. **Head, against the sheet:** same camera, same scale, sheet, original and new side by side (`ov.py`). Eye corners, lids, brows, nose, mouth and chin within 2 mm, then the sheet's own colors laid on through that camera (`refface.py`). Then rings round eyes and mouth, a blink that closes, eyes that turn, a left eye that shuts and brows that fold while aiming.
7. **Hands:** fist, grip and open hand on this child's own skin. This is where the user looks first.
8. **Clothes and hair** with one general rule each, never fixed case by case. Short hair is kept: clean the original hair to quads, no rebuild, no motion. Only long hair gets Narda's kind of motion. Reuse the live cloth and the hair from `scripts/motion/narda.js`.
9. **UV and texture** in the order of guide 13.9.
10. **Motion and shooting:** the shared moves stay the same. Give the hero a personality in the idle, in head and spine, and in the hand shape. Set the shooting numbers for this body, then check every move with a shot in it.
   **Same movement for every hero [the user decided this].** Every hero is 1.30 m tall in the game, but the motion code draws each one larger, and each one by a different amount. So a hero gets `K.speed=1.075`, `K.tempo=1.07` like Narda, and `K.size` = S / 149.6817, how much larger than Narda the code draws the hero. `core.js` scales every distance, speed and push with `K.size`: run, jump, gravity, slide and dash. All heroes then cover the same ground, jump the same height and step in the same rhythm. `make_hero.py` and `asm.py` set the three numbers. This is a correction of size, never a bonus for one hero. Never correct speed through the tempo of one hero: the heroes then drift out of step. Prove it with `node scripts/measure/real_speed.js core.js HERO.json ...`, `same_moves.js` (hips, spine and head 0 degrees apart) and `feet.js` (planted feet slip under 0.5 cm), all in `scripts/measure`. After a change of `core.js`, `samecore.js old new` must print 0 for Narda. Run the cloth and hand checks after it.
11. **Film** one short video with labels: all finished heroes side by side at 1.30 m in the same moves, and one column of close cameras on the right, head to chest, one for each hero (`scripts/film/trio_page.py`, `film3.js`: add the new hero to the lists `H` and `HS`; four parts at the same time take about 20 minutes for 40 seconds), look at its frames, send it, ask one question.
12. **Write the lessons** into the repo guide the same day, and tell the user when this skill should be updated.

Unity files, lower detail levels and the phone test come after the user approves the look.

## Hair and cloth

The same way of working as `kalyeah-prop-craft`. It saves time: one check picture in less than a minute.

1. **Library first:** `references/hair-cloth-library.md`. Search only for what is missing there, and write it down. Judge VALORANT hair on official pictures of the in-game models, not on the painted portraits.
2. **Plan in five lines:** where the hair starts (crown, parting, hairline), the 3 to 7 masses and where each ends, the outline, the color, what moves. For cloth: the fabric, what holds it, what pulls it, the edges, the inside.
3. **Shape in gray**, then color. Hair is one sculpted solid, made like a prop: trace the sheet, sculpt, lay over the sheet, fill every bald place with real hair, net, unwrap, bake, paint, color the skin under it. The nine steps are in part 1b of the library, the kit is `hairsculpt.py`. The strips of `wearkit` are only for quick tests. Cloth: a fold only with a cause and as wide as the fabric allows.
4. **Look and check.** `look.js` makes one picture with all sides, close views, gray, net and back faces. Numbers come with it. The eye decides: the numbers do not see scales or a pumpkin by themselves.
5. **On the hero, in motion,** from behind and from the side as well. The player sees the back most.
6. Write what the user says into the library the same day.

```
cd scripts/wear; export THREE=<site of a hero>/three.min.js
pip install scikit-image trimesh pyfqmr xatlas numba
export HERO=<hero>.json SKIN=<skin picture>        # hair of a hero, about a minute
python3 example_sculpt.py /tmp/i && python3 example_sculpt.py /tmp/i paint && node hairshow.js /tmp/i /tmp/i.png
ITEMS=<items> PROPS=<items>/cloth,<items>/metal=1            # long wavy hair under a band: example_long.py, items first with the prop skill
python3 example_layered.py /tmp/j && python3 example_layered.py /tmp/j paint && node hairshow.js /tmp/j /tmp/j.png        # layers over and under a bandana
python3 headtrace.py /tmp/i_hi.pkl /tmp/head.png 123.3        # normal head over the hair, cm too much; last number: height of the chin
python3 putwear.py jum SITE_IN SITE_OUT /tmp/j                 # new hair, items (last argument for nar) and head skin on the moving hero
SITE=<three hero page> node wdump.js DUMP 0 4 8 && python3 wcheck.py DUMP jumong        # every eighth picture, four parts at once; FR=392,672 ONLY=1 for single pictures
SITE=<three hero page> node wclose.js out.jpg 1 392,672 130,180 -2 80                   # hero, pictures, angles, height, distance; both need shot.js and clips_pov.js (SHOT, CL)
python3 example_hair.py /tmp/h swept && node look.js /tmp/h /tmp/h.png
python3 example_cloth.py /tmp/c denim && node look.js /tmp/c /tmp/c.png
```

```python
from wearkit import *
s=Skull.of(scalp_points,middle);p=Wear(seed=5)
hair(p,s,'swept',part=(28,40),color=(46,42,42),parts=[(front_points,1.6)])   # parts: masses traced from the sheet
B=form(cuts_through_the_body);G=drape(B,40,6,'jersey',ease=1.16);G=clear(pull(G,at,to),B);p.cloth('shirt',G,'jersey',B)
p.save(OUT)
```

Hair that the user accepted is not rebuilt unless the user asks.

## How to work with this user

- They read on a phone, in English, sometimes writing Tagalog. Answer in short, plain English. Lead with the result.
- They want a video, not a page to play with. No slow motion, no montage at the end, a label on every part.
- **Fix a weak thing you know about. Do not list it for later.** A list of known faults at the end annoys them, and they are right: they then have to ask twice. Say honestly what is not checked.
- The newest message wins over older ones. Before every step, compare it with `user-direction.md`.
- When they criticise one part, look for the same fault in every other part and every other move, and fix the rule behind it.
- Their eye beats your numbers. If a number says fine and the picture looks wrong, the check is wrong. Repair the check, and break something on purpose to prove that it can fail.
- Cloth shows its thickness by its folds. Cotton has few folds, 4 to 7 cm wide. Many narrow ones read as silk or foil, wherever they come from: paint, shape or motion. Openings need many points around and real cloth motion. See 18.1 in the guide.
- Judge your own work hard and without comfort, also not falsely modest. After three tries on one part change the method, not the numbers.
- Research means reading real pages, marking what a studio says, what a picture shows and what is a guess, and copying nothing.

## Limits that protect people and the project

- **The heroes are children.** Modest and fully clothed in every picture, and look at each picture before you send it. If a skirt lifts, describe it in words and send nothing. The old clips have this fault: never render these from the original files for sending: Slide, SlideLoop, Jump, Knockout, Piko_BlinkDepart, Piko_Throw, Ult_BatoPik_CastWave, Ult_BatoPik_RunCastWave, CrouchWalk.
- **Both repos are public.** In maps4kalyeah: scripts and text only, no pictures, textures, meshes or blend files. Models and textures of polished heroes and props live in characters4kalyeah, branch `character-polish`, in the `polish` folders. The user allowed that for Narda, Jumong and the three props: ask once before the first push of another hero. Never touch its `main` or the original files. Look at every texture for TV or brand art first. No secrets, no private details, no names of people from file paths. On 2026-12-26 the user also allowed Inggo: `characters/C03_Inggo/polish`. Each further hero needs an own yes.
- Work on copies. Originals, skeleton names and bone order stay, because every clip and the game code depend on them.
- Character work only: not the map, not game scripts, not the build, nothing under `Assets`. Nothing goes into the game before the user approves Branch Review 2 and says so.
- Push only to the branch the user names. No pull request and no merge until asked. In characters4kalyeah only the branch `character-polish`. Never use repos or folders named kalyeah or kalyeah-2.
- No brand, TV or game art on clothes and things. Ask the user when an old design looks like one.
- Reference photos and clips from the user are for study only and stay private.

## What is in this skill

- `scripts/connect`: any hero onto the motion. General, tested on all 12.
- `scripts/measure`: measuring scripts for all heroes.
- `scripts/wear`: the kit for hair and cloth. `wearkit.py` (streams, masses, folds, stitches, paint, checks), two examples, `look.js`, `test_checks.py` (planted faults that the checks must find).
- `scripts/match`: staying 1 to 1 with the original and the sheet. Also Jumong's cloth, bandana, towel and paint code as the second worked example.
- **Plan, research, references, then apply [U].** Before each new kind of work look in the guide, `references/` and the skill `kalyeah-prop-craft` first. Search again only for what is missing, and write the result back at once.
- **Change only the named part [U].** An accepted face stays a file of its own. A request about eyes or brows never moves nose, jaw or skin. After two rejected tries go back to the accepted version. Read "A liked face stays" in guide 18.2.
- **No mark where parts join [U].** Neck, arms and legs meet the torso without a visible ring, from the first day on: `net.py`, `under.py`, `seamfix.py`, check `seam.py` and `scripts/measure/seam.js`.
- `scripts/look/armpit.js`: the armpit between two folds, soft creases, skin that stretches and springs back. `lidkeep.py`: the lid shuts, the brow stays. `clean.py`: the even spacing of one head for another, a trial that the user has not accepted. `scripts/measure/facenear.js` and `facesl_j.js`: where and when the slingshot comes near the face. `wire.py`: the nets of several faces in one picture.
- Props (slingshot, pouch, berry, goggles): the skill `kalyeah-prop-craft`.
- `scripts/look`: the look of face, skin and light for a finished hero, and the goggles. `go.sh` runs all from the clean source: `profile.py` (depth of the face), `skin.py` (one even skin), `tone.js` (three soft tones of light), `shoulder.py`, `goggles.py` with `goggles.js` (carved wood and tied rubber, the example for every small prop on a hero). Run it after the face lines, then `crunch.py` check, then look at 0, 30, 60 and 90 degrees and in the close cameras of the film. A picture that is fine only in the measuring camera is not fine.
- `scripts/film`: the page with all heroes in one world and the film of it. It only reads the pages of the heroes.
- `inggo/work` in the characters folder: the third worked example: one net for the upper body, hair lock by lock with a scalp, goggles, sando, folded denim pants, slippers. `scripts/mesh/meshq.py` is the mesh gate for every hero: run it before the paint. Read guide section 18.2 first.
- `scripts/motion`: the motion code `core.js`, Narda's live parts `narda.js`, film and all checks.
- `scripts/motion/drape.js`: real cloth for hems and openings. Call `.fine('jum')` or `.fine('nar')` on the hero before the first step and give a new hero its own entry in `SET`. The newest version, with stiff denim and a rolled cuff, is `inggo/work/drape.js`: start a new hero from that one. `berry.js` is the ammo of every hero.
- `scripts/measure/shoulder_check.js` (summary) with `shoulder_measure.js` (frame by frame): both arms against human limits. `reload_start.js`: does the reload begin at the real hand, out of eleven moves. Run all three on every new hero, his arms are longer or shorter. `towel_check.js`: free cloth against the shirt, stretch and jerk.
- `scripts/measure/slingshot_gap.js`: the slingshot against the head in idle, moves and reload. About 3 cm or more on every hero, a big head needs `K.sl.num.il`.
- `scripts/match/crop.py`, `grid.py` and `hcam.js`: sheet and model at the same ruler, for any hero. Start with these on the first day, before any work on the face. `trace.py` holds the traced numbers of Inggo: keep the method, trace new numbers for each hero.
- `scripts/match/faceall.sh` with `lines.py`, `facefit.py`, `facepaint.py` and `look.sh`: a new face for a hero that is already finished, only from his page data. `lines.py` holds the traced numbers of Narda and Jumong. For a new hero: crop the sheet, trace the lines with `grid.py`, add an entry in `lines.py`, run, look at 0, 45 and 90 degrees, then half shut and shut (`LID=.5`, `LID=1`), then the full pull (`AIM=20`).
- `scripts/match/facejum.sh` with `roots.py` and `see.sh`: the same for a hero whose body and clothes changed since. Only head, blink, eyes and paint go into the page data of today. Keep the accepted face in an own folder first. `see.sh` puts sheet, model, both on top of each other and two side views in one picture.
- `scripts/match/facematch.sh N 0.8` with `score.py`, `rest.js`, `headbone.py` and `two.sh`: silhouette matching. One round fits, paints, builds, renders and scores 20 parts of the face against the sheet, then writes the correction for the next round. Repeat until the overlay is green, then do the side, blink and aim views. Guide 18.2 has the causes that are not in the lines. Do this for every hero before the user sees the face.
- `scripts/match/trace.py` with `hcam.js` and `hcmp.sh`: the sheet traced in dots, the face moved and painted onto the lines, and the picture of both on top of each other. Do this for every hero before the user sees the face.
- `scripts/measure/rib.js`: how far a ribbon goes into the head, and how much it swings. `ribx.js` and `ribs.js`: real cuts of a ribbon through clothes, body, slingshot and hand. `ribj.js`: stretch and jumps of the ribbon. `scripts/match/jaw.py` and `gray.sh`: jaw line in cuts and without paint. `facesl.js`: slingshot against the face.
- `scripts/mesh/hips.py` and `scripts/mesh/pocket.py`: the closed body inside the clothes, and pockets as their own cloth.
- `scripts/measure/shoulder.js` and `scripts/measure/open.js`: the shoulder line in motion, and open edges of the body. Known on 2026-12-26: Inggo is closed. Jumong is closed between chest and arms, and open at the thighs and the soles. Narda is open between chest and arms, at the waist, the neck and the soles.
- `scripts/mesh/face_dump.js`, `crunch.py`, `frown_wide.py`: the crunch between the eyes while aiming, for every hero. A texture bake empties it, so run it last and use `check`.
- `scripts/measure/cloth_check.js`, `skin_out.js`, `layers_off.js`: cloth against the body in all clips, skin that comes out of the shorts, and the same pose with one crease layer after another switched off.
- `scripts/mesh`: how Narda's mesh, hands, shirt, rope, hair and texture are built. Written for her numbers: read them as worked examples and adapt.
- `scripts/setup.sh`: rebuilds Narda's complete work folder to look, compare or copy from.
- `assets/kit`: the gray kid, a free child body, and Narda's finished parts and data. Private.

If this session runs in a fresh container, copy the result of a hero somewhere that lasts before you stop: send the user a private zip. A container disappears. After the user agrees, the hero also goes to characters4kalyeah, branch `character-polish`.
