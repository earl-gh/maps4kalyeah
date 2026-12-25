# Narda: retopology study and plan

2026-12-23. Her model is not changed. The user approved a pilot on the right arm, see section 8. The rest of the plan waits for approval.
**Priority, set by the user: animation-ready and game-ready come first. A clean quad mesh is the way to get there, not the goal by itself.** Section 5 starts with the tests she must pass.
Sizes are at game scale, 1.30 m tall. The scripts are `work/topo*.py`. They only read her model.

## 1. Main result

**Most of her body is already a quad mesh that an export cut into triangles.** Join the triangles back in pairs and no point moves, so the shape stays exactly the same.

| Part | Triangles | Triangles that pair back into quads | Points where 4 edges meet | Decision |
|---|---|---|---|---|
| Skirt | 3,520 | 98% | 97% | Recover, then thin out |
| Arms and hands | 1,688 | 95% | 87% | Recover, repair the fingers |
| Legs and feet | 2,178 | 91% | 82% | Recover, repair the ankle |
| Headband | 599 | 89% | 84% | Rebuild, fewer faces |
| Head and neck | 2,592 | 86% | 74% | Recover, clean eyes and mouth |
| Shirt and hair, one piece | 3,201 | 65% | 52% | Part them at one shared point, rebuild both |
| Soles | 356 | 58% | 34% | Rebuild |
| Necklace cord | 164 | 33% | 18% | Rebuild |

The pairing is automatic, so these numbers are a best case. **A high pair number does not prove the artist's rows are back.** Cutting quads into triangles loses information, and no tool in the QuadGPT study gets the rows back perfectly, Blender included [R5]. Each part is judged by whether its rows run clean around the limb.

## 2. Do triangles make the animation hard?

Mostly no. A phone always draws triangles. **Build in quads, then cut to triangles once at the end.** Quads give clean rows, easy weights and easy LODs. Triangles are not better, they are only what the game draws.
- **Corrected:** an earlier version said the elbow keeps 107% of its section at 100 degrees and the knee 104%, so they do not collapse. That is not proven. The same bends give 77% to 124% (elbow) and 66% to 108% (knee) when only the reach or the way of measuring changes (`work/topo_bendcheck.py`). Nobody knows yet if her joints bend well.
- Sliding feet, the lifting skirt and first-frame jumps come from the motion, not from the mesh.
- The mesh does cause these faults:
  1. **Hair follows the wrong bones.** Corrected: hair and shirt are not welded along the back. They share one single point, and the shirt under the hair is whole. Below the neck, the head holds 0 to 1% of the hair and the shoulders and arms hold 66 to 75%. When she turns her head, the long hair stays behind.
  2. **No clean ring at the shoulder.** The test finds no closed line of edges around it. The flattest line at the elbow wobbles by 25 to 36% of the arm's width, at the wrist 16 to 18%, at the ankle 16%, at the knee 11%.
  3. **The hair tips are a tangle** of tiny crossing faces behind the shirt. This piece crosses itself 89 times.
- Without rings, points at the same place on a limb cannot share the same weight, so weight painting is slow and uneven.

### Second opinion on the joints

The map session has its own checker (`joint_check.py`, commit fc93fc4). It ran here on her original source file and on the polished test export. Neither is the same file as the one in the game, whose joint row counts are reported lower.
- **Right elbow at 100 degrees: 39 to 52% thickness kept, in both files and at every setting.** The first real suspect.
- Left elbow 31 to 70%, knees 45 to 60%, hips 45 to 59%. These move too much with the settings to trust.
- Wrist twist 78 to 82% and shoulder 74 to 80% are steady, with no fault flagged.
- The polished test export has 30 points with more than 4 bones. The original has none. Correct this before any export.
- No posed picture was looked at, so none of this is a verdict yet.

## 3. Other measurements

- LOD0: 14,999 triangles, 0 quads, 7,810 points, 17 separate pieces and one lone edge, 2 doubled faces. With the new glasses: 15,373.
- 33 open borders. Most are normal cloth openings. No edge joins three faces.
- 1,226 thin triangles (over 4 to 1), 173 very thin (over 10 to 1).
- About 1,910 faces are never seen in the rest pose. Many are legs under the skirt and must stay, because the skirt moves.
- The skirt is one single sheet with no thickness.
- UV: **1,625 scraps**, 524 of them a single triangle, 51% of the picture used. 751 scraps are in the shirt and hair. This causes seams and wasted memory.
- Fingers have between about 2 and 10 sides. Ring and little finger are the weakest.
- LOD1 and LOD2 are automatic cuts. Only 67% and 42% of their triangles pair up, so their joints are worse.
- Slingshot (3,496) and rope (912) are clean quads. Pouch (3,434) and stone (2,408) are mostly quads. The lighter versions made on the PC are automatic cuts to triangles.
- Two blink shapes exist (left and right eye). They must be kept.

## 4. Study

Marks: **[S]** the studio or engine maker says it. **[A]** an artist, forum or thesis says it. **[G]** my guess.
**[V]** I see it in the mesh lines of an online viewer.
**Limit:** the network blocks many of these sites, so I read most of them through search extracts. I read the Android page and the Arc System Works slides [S1] in full.

### What the sources say, part by part

| Part | Best practice | Source | For Narda |
|---|---|---|---|
| All joints | More polygons with smooth weights does **not** give a good bend on real-time models | [S1] | Few, well placed rings |
| Elbow, knee | No row of points exactly at the half-weight place, or the joint gets thin. Overlap is better than thin | [S1] | Rows on both sides of the joint, none exactly at the middle of the inside |
| Elbow, knee | V-shaped rows that open toward the stretch side bend softer and stay thick. Extra rows go on the stretch side, few on the squeeze side | [S1] | More rows on the outer elbow and front knee, few inside |
| Forearm | Twist bones follow the wrist by 20%, 50% and 80% | [S1] | Compare her twist bones with this |
| Order | Test many poses early, arms up included. Weights cannot repair a bone in the wrong place | [S1] | Bend test on the plain mesh, before UV and bake |
| Hair, clothes, extras | Separate pieces while working, joined at the end | [S1] | Hair leaves the shirt |
| Weights | Points with the same weight sit together in a ring | [S1] | Rings first, weights after |
| Elbow, knee | Two triangles at the hollow keep volume better than pure quads in a small test | [A1] | Triangles allowed there |
| Shoulder | Loops run from the chest over the shoulder. Too little at the armpit stretches, too much folds badly | [A1] | A real armhole ring on shirt and arm |
| Hips | V-shaped flow at the front, fewer points at the front and side, more behind | [A2] | Under-shorts follow this |
| Clothes over body | Cloth and body use the same rings and the same weights, or they cut through each other | [S1] [A3] | Sleeve matches arm, waist matches skirt top |
| Skirt | Even grid, diagonals in one direction, single sheet with two-sided shading, slight thickness at open edges | [A3] | Keep the grid, add a small folded hem |
| Hands | Two or three rings per main knuckle, clean flow from palm to fingers | [A4] | 8 sides per finger, 2 rings per knuckle |
| Face | Two or three rings around each eye, rings around the mouth out to nose and cheeks | [A5] | Keep the present layout, clean it |
| Hair | Big solid locks for the shape, or a cap plus sheets. See-through sheets cost phones more [G] | [A6] | Solid locks, no see-through |
| Hard props and glasses | Same outline as the detailed model, triangulate before baking, hard edges only where the UV is cut | [S2] [A7] | Keep outline, few hard edges |
| Every part | Each polygon helps the outline or the bend. Avoid long thin triangles. Cut to triangles yourself, so nothing changes later | [S2] | Final check for each LOD |
| LOD | Halve each level. Keep triangles above 10 pixels in area | [S3] | Section 5 budgets |
| LOD in Unity | The automatic Mesh LOD ignores weights and face shapes | [S4] | Make LODs by removing rings |

### Shipped games

| Game | Fact | What we take |
|---|---|---|
| Guilty Gear Xrd (Arc System Works) | About 40,000 triangles per fighter, no normal maps, normals edited by hand [S5] [S6] | Shape and normals carry the look |
| Dota 2 (Valve) | Budgets counted in triangles, 4 bones per point, triangulate before sending [S2] | Same rules |
| IDOLY PRIDE (phone) | 27,000 to 28,000 per character. All heads share one layout, point order and UV [S7] | **One shared head and hand layout for all 12 heroes** |
| Isekai Isekai (Colopl, phone) | Usually kept under 30,000 per character, 100 to 150 bones, face normals all point forward [S8] | Face normals set for clean light |
| Maga-tsu Wahrheit (phone, up to 100 players) | Armor 3,000, hair 600, face 300 [S9] | Shows what crowds need at LOD2 and LOD3 |

### VALORANT and Deadlock

I looked at fan uploads in the Sketchfab viewer with its mesh lines on. Nothing was downloaded or copied, and no picture of them is in this repo.
**How sure:** Riot and Valve publish no topology rules that I could find. The VALORANT uploads of Sage and Jett keep Unreal part names, and different uploads have nearly the same counts, so they are likely the real game meshes [G]. The Deadlock counts are less sure: some include a weapon, and some are fan edits.

| Game | Character | Triangles | Note |
|---|---|---|---|
| VALORANT (PC) | Neon, Sage, Jett, Killjoy, Omen | 19,952 / 19,831 / 21,517 / 22,086 / 22,774 | 3 to 4 material parts on Sage, Jett and Killjoy |
| Deadlock (PC) | Infernus, Shiv, Haze | 70,321 / 67,272 / 74,854 | Shiv and Haze include their weapons |
| **Narda (phone)** | goal | **about 14,150** | About two thirds of a VALORANT agent, for a smaller screen |

| What the lines show [V] | Where | For Narda |
|---|---|---|
| Triangles, but in neat rows. The rows run around the arms and legs, so the source was likely quads [G] | Both | Quads for work, triangles at export |
| Wide faces on the thigh, about 5 close rows at the knee | Killjoy | Take rows from the middle of limbs, spend them at joints |
| Close rows at the elbow, wide ones between | Sage sleeve, Jett arm | Same |
| Finger rows sit close at the knuckles | Jett | 2 rings per knuckle |
| Sleeve flows into the chest with slanted rows at the armpit | Sage, Jett | Slanted rows into the armhole ring |
| Hard parts hide the change from cloth to skin (shoulder pad, wrist band, boot cuff) | Killjoy, Sage, Jett | Shirt sleeve, headband and slipper straps do this job |
| Hair is thick solid locks, separate from clothes. A ponytail is one closed form with even rows to a clean tip | Sage, Jett, Killjoy | Agrees with cutting hair from shirt |
| Loose cloth is its own even grid over the legs. The legs go on below it | Sage robe | Agrees with the skirt grid and the kept legs |
| The face is the densest place, most of all the eyelids and lips. Clothes are plain | Both | Face keeps its points, cloth gives up points |
| Folds and seams are mostly painted, not modeled | VALORANT | Folds go in the bake, unless they change the outline |
| Even, dense grid everywhere, about three times the count | Deadlock | Not for a phone |
| A very coarse layer around the hips, much simpler than the body | Lady Geist | Maybe a cloth helper mesh or thin fabric [G] |

**Rigs:** the viewer does not show the bones, so I have not seen the weights or the skeletons.
- The part numbers in the files hint at about 110 bones for Infernus and Shiv [G]. Narda has 114.
- A Deadlock modding wiki says: at most 4 bones per point, never change the hero's own bones, hair and tails move on bone chains, and a simple one-sided helper mesh drives a detailed skirt or coat [A8].
- For Narda: her skeleton stays, and her skirt columns line up with the skirt bone chains, so each column follows its bones cleanly.

Not found: any triangle or topology rule from Riot, from Valve for Deadlock, from Epic for Fortnite, or from miHoYo for Genshin Impact.

### Links

- S1 https://www.docswell.com/s/ASW_Academy/56JDMV-GG-Skinning (read in full)
- S2 https://help.steampowered.com/en/faqs/view/5FB8-4078-8B2A-C52B
- S3 https://developer.android.com/games/optimize/geometry (read in full, based on Arm's work)
- S4 https://docs.unity3d.com/6000.2/Documentation/Manual/lod/mesh-lod-introduction.html
- S5 https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf
- S6 https://www.docswell.com/s/ASW_Academy/5D2VY6-GG-Modeling
- S7 https://cgworld.jp/feature/202107-idolypride.html
- S8 https://gamemakers.jp/article/2026_09_16_145061/
- S9 https://cgworld.jp/feature/201905-cgw250-hs3maga.html
- A1 https://www.diva-portal.org/smash/get/diva2:1218697/FULLTEXT01.pdf (student thesis, models of about 1,900 triangles)
- A2 https://note.com/hibikine_kage/n/n419eaf47d26c and other artists' notes in the same search
- A3 http://wiki.reallusion.com/Content_Dev:CC_Garment_Creation_Guide (Reallusion, a tool maker)
- A4 https://www.tripo3d.ai/blog/explore/smart-mesh-topology-for-hands-fingers-low-poly (weak source)
- A5 https://www.artstation.com/blogs/thundercloudstudio/y1Nyv/topology-for-low-poly-game-characters-essential-tips-and-tricks-part-1
- A6 https://80.lv/articles/setting-up-pretty-bun-hairstyle-with-gs-curvetools-for-maya and https://blenderartists.org/t/retopology-too-many-hair-strands-for-game-character/1528533
- A7 https://docs.marmoset.co/?p=1383 and https://polycount.com/discussion/238054/weighted-normals-mid-poly-workflow-clarification
- R1 https://arxiv.org/abs/2610.23986 (BlenderWorld), R2 https://arxiv.org/abs/2606.01057 (3DCodeBench), R3 https://arxiv.org/abs/2604.00799 (spatial inconsistencies), R4 https://arxiv.org/abs/2611.09017 (Frontier3DBench), R5 https://arxiv.org/abs/2509.21420 (QuadGPT), R6 https://arxiv.org/abs/2612.14255 (LCQRemesh). Key passages read, not every page
- A8 https://wiki.divineskins.gg/en/docs/deadlock/models/cloth (fan modding wiki)
- V https://sketchfab.com/models/ plus 72727d7366b44f65b18510f37dfe4e37 (Killjoy), 0cf3c77b11ee48f1956724c6def6203a (Sage), df5fa4b8b3a54b6c93f8cc2cfa5dcafd (Jett), e4d0e6d6a1d3415682c4da568f4a90de (Infernus), 6518366a185f40af862de7b4416bd566 (Shiv), 4bb49819729c4b7099586dff25ed764d (Haze), 0e5dad95ca524e018037c0c5a84762fb (Lady Geist, a fan edit)

### Why not a one-click quad tool

Tested on throwaway copies with Blender's QuadriFlow. It gives 100% quads but loses the shape: the arm is off by up to 3.5 cm, the skirt 3.1 cm, the legs 2.4 cm, the head 1.0 cm. It also does not know where the joints are. **Not used for the final mesh.**

## 5. Plan

### First gate: animation-ready

If a mesh choice looks clean but fails here, this gate wins.

| Test | Must pass |
|---|---|
| Elbow and knee at 60, 100 and 130 degrees | Better than the old mesh in thickness, crushed faces and self-crossing. No sharp dent in the picture |
| Arm up, forward and across the chest | Shirt and arm do not cut through each other, armpit does not collapse |
| Wrist twist 90 degrees | Forearm thickness not worse than the old mesh, no candy-wrapper look |
| Hip 100 degrees, deep crouch | Clean fold, under-shorts cover fully |
| Fist, slingshot grip and pull | Fingers keep their shape, hands still touch the props |
| Head turn 45 degrees, look up and down | Hair follows the head, shoulder cutting measured |
| Skirt in all clips | Leg check not worse than now in any clip |
| Both blink shapes | Eyes close fully, no gap |
| All 87 clips | Same motion, 0.00 cm at the bones. That proves only the bones, so the skin is checked too: no new fault against the old mesh |

**The test must be tested first.** A measure counts only if it changes by less than 5% when its settings change, and if it catches a joint that I break on purpose. Until then no joint number is reported as a pass.
**The old mesh is the opponent.** A new part that is not better in this gate is thrown away and the old part stays, even if its lines look cleaner.

### Second gate: game-ready

| Test | Must pass |
|---|---|
| Triangles | No limit since 2026-12-24, see the guide 8.2. The old plan was LOD0 15,000 |
| Bones | Same 114, same names and order. At most 4 per point, weights add up to 1 |
| Materials | Not more than now. Each extra one costs the phone a draw |
| Textures | 2048 at most, saved from a 4096 bake |
| Triangle cut | Fixed once, the same in the bake, Blender and Unity |
| Triangles in view | The whole scene has 250,000 on Medium and the map uses most of it. Ten heroes at LOD0 would be 150,000, before shadows. So only the player's own hero is LOD0 |
| LOD distance, first guess | LOD0 to 4 m, LOD1 to 8 m, LOD2 to 18 m, LOD3 beyond. To be tuned on a real phone |
| LOD2 | 2 bones per point at most, as now |
| LOD change | Outline and joints hold in the run and crouch poses, not only at rest |
| Export | FBX read back in: 0.00 cm difference, both blink shapes and all clips there |
| Unity and a real phone | **Cannot be tested here.** Stays open until the approved import into the game |

### Third gate: clean mesh

The quad, ring and shape checks at the end of this section.

### Budget

| Part | LOD0 now | LOD0 goal | Method |
|---|---|---|---|
| Head, neck | 2,592 | 2,400 | Join pairs, fix eye and mouth rings, keep both blink shapes |
| Hair | about 2,200 | 2,600 | Cut from the shirt, new solid locks over the old shape |
| Shirt | about 1,000 | 1,100 | New clean grid, armhole ring, hem, sleeve edge |
| Skirt | 3,520 | 2,300 | Join pairs, remove rows that add nothing, keep folds and hem line, small folded hem |
| Arms, hands | 1,688 | 1,900 | Join pairs, rings at elbow and wrist, 8-sided fingers |
| Legs, feet, under-shorts | 2,178 | 1,900 | Join pairs, rings at hip, knee, ankle. Kept under the skirt |
| Glasses | 510 | 500 | Keep the new shape |
| Headband, slippers, necklace, eyes, teeth | about 1,700 | 1,450 | Rebuild simple parts in quads |
| **Total** | **15,373** | **about 14,150** | Limit 15,000 |

LOD1 7,500 or less, LOD2 3,500 or less, LOD3 1,200 or less, each made by removing whole rings. **Enemies are mostly seen as LOD1 to LOD3**, so those get the same pose tests and pictures as LOD0. Props: slingshot 1,200, pouch 900, stone 320, rope 320, made again as quads.

**Order of work**
1. Build a joint test that passes its own test. Run the first gate on her present mesh, so every later result has a number to beat.
   **Then a pilot: right arm, sleeve and shoulder only.** Results in section 8. Show old and new side by side to the user, without saying which is which. If the new one does not win, stop and change the method before touching the rest.
2. Recover the quads on skirt, arms, legs and head. No point moves. Prove it: 0.00 cm difference.
3. Part hair from shirt at their one shared point. Rebuild hair, shirt, headband, slippers, necklace.
4. Add the joint rings and repair the fingers. Take rows from the middle of the limbs to pay for them.
5. New weights, ring by ring. Sleeve and arm, waist and skirt share the same cuts and weights. Hair follows the head, and its tips blend to the upper back. There are no hair bones, and none are added.
6. Make `mesh.npz` again and correct `weights.py` and the skirt solver for the new point order. The skirt test needs this.
7. **Bend and skirt test on the plain grey mesh. If a joint fails, go back to step 4.** No UV or bake before this passes.
8. New UVs: from 1,625 scraps to 60 or fewer, over 70% of the picture used, more pixels for the face.
9. Bake color, normal and shade from the old model.
10. LOD1 to LOD3, and correct `paint.py`.
11. Run all three gates on the finished model.
12. Show her new mesh to the user and stop.

**How the shape is kept and checked**
- Old and new surface, both directions: average under 0.05 cm, worst under 0.3 cm. Face worst under 0.1 cm. New hair is judged by its outline, with the worst place reported.
- Outline from 8 cameras: at least 99% the same.
- About 95% quads on LOD0, as a sign and not a goal. A mesh can be all quads and still bend badly.
- No doubled faces, no lone edges, no hole that is not a cloth opening. Closed rings at shoulder, elbow, wrist, hip, knee, ankle and knuckles. Closed does not mean flat: they may be V-shaped at elbow and knee and slanted at the armpit.
- The same extreme poses, before and after. All 87 clips on the five backgrounds, with modest pictures only.
- The same 114 bones, names and order.

## 6. Risks

| Risk | Answer |
|---|---|
| Face changes a little | The face keeps its points. Rebuild only broken spots |
| Baked picture gets blurry | Bake at 4096, save at 2048, compare close up |
| Old seams and stains are baked in again | Repaint those places after the bake |
| Skirt solver acts differently | Do this before the second clip round. Run the same leg check before and after |
| Hair cuts through the shoulders when it follows the head | Blend at the tips, test head turns of 45 degrees. Some clipping can stay without hair bones |

**Weak without hand sculpting:** fine locks at the hair tips, natural finger shapes and nails, soft cloth folds on the shirt, and a stronger smile or eyelid shape. I build these with code and measure them. A character artist does them better.

**Not checked:** Unity, a real phone, and the look of the hair in motion.
The shirt still shows the Mulawin art. The bake keeps it unless the user chooses a new design first.

## 7. Where AI like me fails

The builder of this model is an AI that writes code. This section is against myself. The studies test other tasks and mostly other models, so they are a warning and not a measure of this job.

### What studies show

| Failure | Evidence |
|---|---|
| **Looks right from one camera, wrong in 3D** | The best AI met every requirement in only 42% of 223 Blender tasks. Agents lean on 2D shortcuts and struggle with contact and turning what they see into real fixes [R1] |
| **Checks the wrong thing and calls it a pass** | An AI had to build 150 mm wooden legs. It built 102 mm, measured leg plus wheel, and reported 150.0 mm as correct [R1] |
| **Weak eyes** | Finding the object that breaks 3D between two photos: people 85%, the best tested AI under 35%, chance 8% [R3] |
| **Bad anatomy** | A lion cub got finger-like paws and bent eyes, and the AI did not repair them [R1] |
| **Loose or floating parts** | The main fault left once the code runs [R2] |
| **Moving parts hit each other** | Single actions score 83 of 100, clear movement between parts only 21 [R4] |
| **Rows ignore movement** | The best of three automatic tools finds 36% of the artist's loops. Flat lids and lips get none unless the shape hints at it. Artists still need hours per model [R6] |

### What I got wrong on Narda

1. **I reported a joint number that proves nothing** (section 2). It is the same mistake as the 150 mm legs.
2. I first called a still picture in the VALORANT viewer a loaded 3D model.
3. My first mirror test used a guessed offset and gave a false fault of 0.52 cm.
4. The plan had pass marks of 90% and 85%. I made them up. They had no source.
5. The plan asked for flat rings and also for V-shaped rows. Both cannot be true.
6. The plan tested the skirt before the skirt solver could run on the new mesh.
7. The plan put nearly all care into LOD0 and forgot the 250,000 triangle limit for the scene. Enemies are seen in the lower LODs.
8. I looked at only 3 VALORANT agents up close and used them to agree with what I already wanted. I did not see their weights or bones.
9. Most artist sources are search extracts, some are weak blogs or company pages.

### Against VALORANT

| VALORANT has | I have |
|---|---|
| Artists who sculpt by hand and judge by eye | Code, numbers and still pictures |
| Riggers and animators who test and send work back | No second person. I check my own work |
| The game running on real machines | No Unity and no phone here |
| Years of art direction for the whole cast | One hero at a time |

**I cannot promise VALORANT quality, and a pass in my tests does not mean it.** An honest goal: the same good habits, and a Narda that moves better than now.

| Part | How far to trust me |
|---|---|
| Counting, export, names, LOD limits, skirt grid | Good, a computer can check it |
| Elbow, knee, wrist, weights, UV, bake | Medium, only with a tested test and the user's eye |
| Shoulder, armpit, hips | Low to medium, the most likely place to fail |
| Fingers, eyelids, mouth, hair shape | Low. Best done or repaired by a character artist |

### Rules from this

1. Test the test: break something on purpose, and the check must catch it.
2. Say what a number does not prove, next to the number.
3. Judge in motion and from at least 8 sides, never from one good picture.
4. Small pilot before the whole body.
5. Old against new without labels. The user decides, not me.
6. At most three tries on one part. Then keep the old part and say that it needs an artist.
7. Do not touch the face points unless a test shows a fault there.
8. No "done" before Unity and a real phone. Until then the word is "ready to test".

## 8. Pilot: right arm, sleeve and shoulder

Work on copies only. Her model is not changed. The user has not chosen yet.

**Round 1 failed.** The user saw it at once: the new arm bent "like a hollow straw", with no volume inside, and the old one was better. The cause was my own score. It rewarded a smooth curve and punished extra volume, so it pushed the weights toward a bent tube. The numbers said "better" while the eye said "worse".

**What changed.** A new test (`work/pilot_arm/body.py`) measures the flesh between the bone and the skin on every side, at 1.5, 3, 4.5 and 6 cm from the joint. It ranks the old arm above the failed one, as the user did, and it catches weights that are broken on purpose. The new weights keep both arm parts solid up to the joint.

| Front of the forearm, thickness kept at 100 degrees | 1.5 cm | 3 cm | 4.5 cm | 6 cm |
|---|---|---|---|---|
| Old | 30% | 58% | 70% | 84% |
| Round 1, rejected | 5% | 29% | 58% | 86% |
| Round 2 | 55% | 87% | 99% | 99% |

- Round 2 gives up a little on the upper arm next to the fold: 65% against 84% at 1.5 cm, 91% against 97% at 3 cm.
- Shape at rest: average difference 0.05 cm, worst 0.2 cm. 194 triangles become 220, built as quads. At most 4 bones per point.
- In 522 frames of the 87 clips the stretch at the elbow is about equal to the old arm (37.0 against 36.5). Skin crosses skin inside the fold more often (5.4 against 3.8 faces on average). That is the price of full flesh in a closed fold.
- (Round 2) The elbow tip has a sharp edge at 130 degrees, seen up close from behind.
- The elbow bone sits about 1.5 cm in front of the middle of the arm. The bones may not change, so the weights can only soften this.

**Round 3.** The user saw that the upper arm gets thinner than the forearm. `BODY_STUDY.md` holds the study of real bodies and the new numbers. The upper arm now keeps 98 to 100% of its front beside the fold. The user has not chosen yet.

**The sleeve did not win.** After three tries the new sleeve was creased at the armpit or lumpy at the hem. The old sleeve stays. It is only about 4 cm long under the arm and about 20 cm over the shoulder, so it needs to be made together with the whole shirt, not as a patch.

Not done: UV, bake, normals of the game file, LODs, Unity, a real phone. All pictures are plain clay.

**Rule added:** a score is only a helper. Before it steers anything, it must agree with the user's eye on two examples.
