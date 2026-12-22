# Youngstars character polish: study and plan

Stage 1 only. Nothing in the game, the heroes or the design doc is changed. This plan waits for your approval.

- Pictures, scripts and test files are outside the repo, in the study folder `out` on the PC (not published). Picture names below point there.
- "Source files" means the newest heroes in the characters4kalyeah repo. "Game" means what is in this Unity project today.
- Everything here is checked in Blender, not in Unity. Section 12 lists what that leaves open.

## 1. The short version

The 12 heroes have good, different faces and real Filipino play in their skills. They do not reach VALORANT or Deadlock level yet. The average score is **5.1 out of 10**.

The five biggest problems:

1. **The game does not use the good files.** The game's Narda is an older model with no skirt bones. No slide, shooting, reload, knockout or skill animation is connected.
2. **Feet slide everywhere.** The source run is made for 2.5 to 3.0 m/s. The game runs at 5.2 m/s.
3. **Clothes break.** Narda's skirt flips above her waist for three frames in her blink skill, and her knee comes through in the jump. Karding's hip and knee cut through his cape.
4. **Kikay and Pamela almost vanish at 18 m.** Kikay is the hardest hero to see.
5. **Effects are uneven.** Some hide the enemy, some cannot be seen, and many share one recipe of ring, swoosh and dust lumps.

Most of this is fixed once and shared by all 12. The first full hero should be **Narda** (reason in section 10).

## 2. List A: what each hero has

Source files. Every hero has LOD0, LOD1 (half) and LOD2 (quarter), at most 4 bones per vertex, one body material, one rope and pouch material, and 2048 textures.

| Hero | Triangles LOD0 | Bones | Loose pieces | Cloth or hair bones | Skill clips |
|---|---|---|---|---|---|
| Narda | 14,997 | 114 | 18 | Skirt (33) | 25, with run, air and crouch versions |
| Jumong | 14,499 | 81 | 26 | None | 14, one while running |
| Inggo | 14,499 | 81 | 25 | None | 13 |
| Jopay | 14,998 | 84 | 56 | Bag (3) | 9 |
| Oriang | 14,995 | 109 | 18 | Skirt and bag (28) | 9 |
| Paeng | 9,919 | 81 | 16 | None | 9 |
| Kikay | 10,515 | 98 | 15 | Skirt (17) | 9 |
| Karding | 16,910 | 102 | 21 | Cape (21) | 18, with run, air and crouch versions for hiding |
| Manoy | 9,906 | 81 | 12 | None | 7 |
| Tere | 9,759 | 102 | 17 | Hair (21) | 9 |
| Pamela | 10,117 | 91 | 33 | Pigtails (10) | 9 |
| Domeng | 15,500 | 81 | 1 | None | 9 |

- Each hero also carries a waist rope (912), a Slingshot (3,496) and an ammo pouch (3,434).
- Skill clip counts leave out the clips for the enemy being hit.
- Weights come from a script (`skin_via_scaled_voxel_proxy`), not from hand painting. Most skill clips are also made by scripts.
- Twist bones exist on all 12 heroes, with zero weight.
- Shared clips per hero: idle, walk, run, strafe, crouch, jump, fall, land, slide, shoot, reload and knockout. These exist in the source files only.

## 3. List B: files against the design doc

All 36 skills have a prop, an animation, an effect and an icon in the source files. **None of the 36 is in Unity.** The game HUD shows three generic skill buttons, and the project has no skill icons.

| Hero | Skill | Animation | Effect | Against the doc |
|---|---|---|---|---|
| Narda | Hopscotch Blink | Broken: skirt, pops | Weak: flat shards | Matches |
| | Blindman's Flick | Pops, no wind-up | Pale ribbon | Matches |
| | ULT Rock Paper Duel | Skirt lifts | Weak: dark sci-fi arena | Mood does not match "kid-like" |
| Jumong | Sack Race Dash | Good, but pops | Good | Matches |
| | Jump Rope Snare | Good | Good | Matches |
| | ULT Leapfrog Slam | Good | Good, dust is lumpy | Showcase leaps 12.5 m, doc says 15 m |
| Inggo | Paper Plane Toss | Fair | Small at range | Icon has an old name |
| | Kite Glide | Left and right lean differ too much | Small at range | Matches |
| | ULT Kite Soar | Fair | Fair | Icon has an old name |
| Jopay | Water Rescue | Fair | Pool nearly invisible | Matches |
| | Water Splash | Stiff stance | Hides the enemy fully | Matches |
| | Pepper Tag | Fair | Fair | No frozen enemy clip |
| Oriang | Jackstone Scatter | Stiff stance | Good stones, faint ring | Matches |
| | Coconut Stilt Echo | Stiff stance | Nearly invisible | Matches |
| | ULT Heaven and Earth Return | Fair | Covers the lower half | Matches |
| Paeng | Spider Watch | Good | Good | Matches |
| | Can Knockdown | Fair | Good | Matches |
| | Playhouse Wall | Good | Good, dust fades out | Matches |
| Kikay | Pog Flash | Slow flip | Looks like an atom | Matches |
| | Paper Plane Scout | Stiff straight arms | Veil hides the enemy | Matches |
| | Chinese Garter Trap | Slow | Small snap | Matches |
| Karding | Beetle Scout | Slow launch, feet under floor | Good | Matches |
| | Hiding Spot | Good, body cuts cape | Good | Matches |
| | ULT Seeker's Count | Good | Good | Reveal looks about 3.6 s, doc says 3 s: recheck |
| Manoy | Tag Runner | Good | Good | Matches |
| | You're It | Fair | Thin ring | Matches |
| | Tire Roll Crash | Good | Good | Matches |
| Tere | Doctor Quack's Knot | Fair | Good | Matches |
| | Rubber Band Lullaby | Far too slow | Faint head icons | Matches |
| | Spinning Top Daze | Good | Heavy veil | Matches |
| Pamela | Marble Spill | Fair | Good | Matches |
| | Line Guard Ambush | Good | Wall good, line faint | Matches |
| | Paper Swan Boat | Slow launch | Wake nearly invisible | No stunned enemy clip |
| Domeng | Tug of War Hook | Good | Dust lumps | Matches |
| | Hobby Horse Charge | Pops, frozen hold | Dust lumps | Matches |
| | ULT Powder Puff | Good | Cloud is a smooth egg | Matches |

"Matches" means the idea and the size match once the effect is scaled to the doc size. Most effects are built at a 2 m radius and need scaling in Unity.

### Mechanics tab against the files

| Doc | Source files | Game today |
|---|---|---|
| Run, jump, crouch | Yes | Yes, shared clips that slide |
| Slide | Yes, five clips | Missing. A slide shows the crouch pose |
| Jump out of slide | Yes | Missing |
| Slingshot shot, pull-back, 3 s reload | Yes, reload is exactly 3.0 s | Missing. A script moves the arms |
| Spawn speed boost | **Missing** | Missing |
| Plant Splitter, 4 s | **Missing** | One shared plant and defuse loop |
| Pull Splitter, 7 s | **Missing** | Same shared loop |
| Knockout | Yes | Missing |

The game also has a general dash (`Anim_Dash.fbx`) and a low vault for every hero. The Mechanics tab names neither. **You decide if they stay.**

Text in the doc that looks odd (I change nothing there):
- Bebop's skill is called Grapple Arm on the Deadlock wiki, not Hook.
- 90 Caliber Net belongs to League of Legends, not VALORANT or Deadlock.

## 4. Study 1: scores

These scores are fixed before Study 2 begins. They judge the source files. The Unity versions score lower.

| Hero | Model | Face, hands | Materials | Clothing | Rig, skin | Animation | Skill anim | Skill effects | Readability | Average |
|---|---|---|---|---|---|---|---|---|---|---|
| Narda | 6 | 5 | 5 | 3 | 4 | 4 | 4 | 4 | 6 | 4.6 |
| Jumong | 6 | 5 | 5 | 5 | 4 | 4 | 6 | 7 | 5 | 5.2 |
| Inggo | 7 | 5 | 4 | 6 | 5 | 4 | 6 | 5 | 5 | 5.2 |
| Jopay | 6 | 6 | 5 | 5 | 4 | 4 | 5 | 3 | 6 | 4.9 |
| Oriang | 6 | 5 | 5 | 4 | 3 | 4 | 4 | 5 | 5 | 4.6 |
| Paeng | 6 | 7 | 6 | 5 | 3 | 4 | 6 | 7 | 5 | 5.4 |
| Kikay | 6 | 6 | 6 | 4 | 4 | 4 | 4 | 4 | 3 | 4.6 |
| Karding | 7 | 7 | 7 | 5 | 5 | 4 | 7 | 7 | 4 | 5.9 |
| Manoy | 6 | 6 | 6 | 4 | 4 | 4 | 6 | 6 | 5 | 5.2 |
| Tere | 5 | 5 | 5 | 4 | 5 | 4 | 5 | 5 | 6 | 4.9 |
| Pamela | 7 | 7 | 6 | 5 | 5 | 4 | 6 | 6 | 4 | 5.6 |
| Domeng | 7 | 6 | 5 | 4 | 3 | 4 | 6 | 4 | 7 | 5.1 |
| **Average** | 6.2 | 5.8 | 5.4 | 4.5 | 4.1 | 4.0 | 5.4 | 5.2 | 5.1 | 5.1 |

7 means good with clear faults. Nothing scores 8 or more.

### Faults in every hero

| # | Fault | Proof | Real cause | Severity |
|---|---|---|---|---|
| A1 | Game model is old, so clothes cannot move | `GAME_Narda.jpg` | Newer export never imported. Only Narda is openable on this PC | Must |
| A2 | Feet slide | Run made for 2.5 to 3.0 m/s, game 5.2. Game Narda: run 2.3, silent walk 0.8 against 3.0, crouch walk 0.2 against 2.4 | Clips play at one speed and nothing links them to movement | Must |
| A3 | No slide, shoot, reload, knockout or skill states | Animator file | Never connected | Must |
| A4 | Feet sink into slopes and stairs | `SLOPES.jpg`: 7 to 10 cm uphill, up to 5.5 cm downhill, a full step on stairs | No foot placement exists | Must |
| A5 | Forearms and shoulders cannot twist cleanly | Zero weight on all twist bones | Weight script skipped them | Must |
| A6 | Nine heroes have standing casts only | Clip list | Run, air and crouch versions never made | Must |
| A7 | Hands look like mittens, few have nails | `HEROES_1.jpg` to `HEROES_3.jpg` | Generated meshes | Should |
| A8 | Same planted stance for most casts | `CLIPS_A.jpg` to `CLIPS_D.jpg` | Script-made clips | Should |
| A9 | One effect recipe: ring, swoosh, dust lumps | `FX_*.jpg` | Shared builder script, almost no textures, no particles | Should |
| A10 | Effect colors clash with game meaning | Oriang and Tere use Splitter purple. Jopay, Inggo and Pamela use Keepers blue | No color rule | Should |
| A11 | Weak shot kick | `SLING.jpg`: hands move only 1.8 to 2.1 m/s | One soft clip for all | Should |

### Faults per hero

| Hero | Fault | Clip and frame, or place | Cause | Severity |
|---|---|---|---|---|
| Narda | Skirt flips above the waist | Piko_BlinkDepart 4 to 6 (`NARDA_SKIRT.jpg`) | Skirt bones have no limit | Must |
| Narda | Skirt lifts high | Piko_Throw 10, CastWave 9 to 14 | Same | Must |
| Narda | Waist opens, knee comes through | Run, SlideLoop, Jump near 16 | Skirt bones do not follow the thighs. The waist edge is not tied to the shirt | Must |
| Narda | First frame jumps | Piko_Throw 15.0 m/s, PitikBulag_Equip 11.3, Piko_Equip 7.6 | Clip start does not match the hold pose | Must |
| Narda | Warped glasses, hair painted on skin | Face (`FAULTS_model.jpg`) | Generated mesh and texture | Must |
| Narda | Shirt shows the TV series Mulawin | Chest | Not an original asset | Must, your call |
| Jumong | Ear is a few flat triangles, towel letters are nonsense | Head, towel | Generated mesh and texture | Must |
| Jumong | First frame jumps | All four dashes 13.7 m/s, SlamImpact 3.1 | Clip start | Must |
| Inggo | Light and dark painted into skin and clothes | Whole body | Baked light in the color texture | Must |
| Jopay | Splash hides the enemy | 15% of the screen at 9 m | Solid sheet of water | Must |
| Jopay | Armpit stretches | Arms up | Weights | Should |
| Oriang | Necklace is a torn strip | Neck | Generated mesh | Must |
| Oriang | Echo cannot be seen | Color difference 0.10 to 0.11 on all backgrounds | Too thin, too clear | Must |
| Oriang | Armpit tears | Arms up | Weights | Must |
| Paeng | Arm comes apart at the shoulder | Arms up (`CLOSE.jpg`) | Separate pieces with different weights | Must |
| Kikay | Hardest to see, near and far | 18 m, brightness gap 0.06 to 0.11 (`FAR2.jpg`) | Pale pink top, pale grey skirt, pale legs | Must |
| Kikay | Scout veil hides the enemy | 18 to 23% of the screen | Solid dome | Must |
| Kikay | Arms go stiff like a scarecrow | Plane_Throw 13 to 24 | Script-made pose | Should |
| Karding | Body cuts through the cape | TaguTaguan_Wrap near 16 | Cape bones are not pushed out by the body | Must |
| Karding | Feet go under the floor | Skill1 clips 3.6 to 4.1 cm, reveal 2.9 cm | No ground check | Should |
| Karding | Head melts into brown walls | 18 m on Branch 1896 (`FAR.jpg`) | Brown on brown | Should |
| Manoy | "Coldwheels" shirt is close to a real toy brand | Chest | Brand risk | Must, your call |
| Manoy, Tere | Shorts are open tubes in a squat | Deep squat | No inside surface | Should |
| Tere | Cap strap is on the brim side, hair painted on the face | Head | Generated mesh and texture | Must |
| Tere | Rubber band flick has no snap | Goma_FlickCast, hand 2.5 m/s. Her top throw is 14.5 | Even timing | Must |
| Pamela | Second hardest to see | 18 m, brightness gap 0.08 to 0.13 | One flat pink from chest to thigh | Must |
| Pamela | Dark stain at the mouth corner | Face | Texture | Should |
| Domeng | Neck turn drags the mouth, armpit tears | Neck and arm poses | Whole body is one welded piece | Must |
| Domeng, Karding | First frame jumps | Kabayo_SlamImpact 4.1 m/s, RevealWalk 3.8 | Clip start | Should |
| Kikay | Pog Flash looks like an atom | `FX_C07_Kikay.jpg` | Crossed rings | Should |
| Domeng | Waist rope floats, white smears on the eyelids | Waist, eyes | Placement, texture | Should |

### What is already good (protect these)

- Every face is a different child. Paeng, Pamela, Manoy and Karding read best.
- Jumong's sack race, rope and leapfrog, and Karding's hiding and counting, look like real street games.
- Paeng's web and cardboard fort, Pamela's marbles and wall, and Oriang's jackstones read at once.
- Elbows and knees bend fairly well. The icons are clear and consistent.

### Clothing, garment by garment

Good news from the weight check: the source skirts and cape are **not** copied from the body. They follow their own bones by 93 to 100%. The fault is that those bones ignore the legs.

| Garment | Problem | Best fix |
|---|---|---|
| Narda skirt | 33 bones, but clips move them without regard for the thighs | Keep the weights. Add leg blockers and an upper limit, then bake the motion into each clip |
| Narda waist | Skirt top follows pelvis and lower spine, and a gap opens in Run | Hand paint skirt top and shirt hem to the same bones. Tuck a hidden inner band under the shirt |
| Oriang layered skirt | Two layers, 28 extra bones with the bag, both move on their own | One motion for both layers, upper layer 2 to 3 frames late. Always a small gap between layers |
| Kikay skirt | Skirt and blouse are one piece, dark under-shorts show when she leans | Same blockers and limit. Keep the under-shorts, give them the skirt color |
| Karding bedsheet cape | 21 bones, not pushed out by hip and knee | Blockers for hip, thigh, calf and shoulder. Baked motion per clip, plus one light live layer on the hem for strong phones only |
| Tere hair, Pamela pigtails | Have bones | Baked motion. A cheap two-bone spring is optional on strong phones |
| Shorts (Manoy, Tere, others) | Open tubes in a squat | Add an inside surface and one more edge loop at the hem and crotch, hand painted weights |
| Shirts and tanks | Armpit tears (Oriang, Jumong, Jopay, Domeng) | Hand painted weights at the armpit, two more edge loops |
| Waist ropes | Float on Domeng, same white rope on all | Fit to each belly, follow pelvis and lower spine, vary color and knot |

Real live cloth is not recommended for any garment on 3 GB phones. Baked motion costs nothing extra and never surprises you.

## 5. Study 2: VALORANT and Deadlock

Marks: **[S]** the studio says it. **[V]** I see it myself in official art or clips. **[W]** a fan wiki says it. **[G]** my guess.

I watch these as still frames spread across each clip, so times are rough and I hear no sound.

### Characters

I compare 6 VALORANT agents (Jett, Killjoy, Neon, Gekko, Clove, Raze) and 4 Deadlock heroes (Haze, Abrams, Lady Geist, Ivy).

| Topic | VALORANT | Deadlock | What we take |
|---|---|---|---|
| Outline shape | A unique silhouette is a major goal, so you know who it is from far away [S1] | Every hero has one huge shape: Abrams' coat, Ivy's wings, Geist's fur collar [V8] | One big shape per child: cape, skirt, cap, pigtails, belly |
| Color groups | Two or three flat areas and one accent. Killjoy: yellow jacket, green cap, dark legs [V7] | Haze: orange top, near-black legs. Abrams: one blue coat [V8] | Bright top, darker lower half, one accent |
| Value | Characters are brightened far away so they stand out from the world [S2] | Coats and skirts get darker toward the hem [V8] | Same brightening. Never pale from head to toe |
| Materials | Painted highlights, few textures, soft light ramp that never goes black [S2] | Broad painted planes, little small detail [V8] | Big calm areas, detail only at face and chest |
| Joints and folds | Clean angular shapes [S3] | Folds sit at elbow, waist and knee, drawn as few big shapes [V8] | Few big folds, none painted as noise |
| Clothing motion | Not published | Abrams' coat moves late as one heavy shape [V9] | One heavy cloth shape, 2 to 4 frames late |
| Weight | Not published | Haze's dash changes her whole outline into a tuck, then lands in a crouch [V10] | Strong key poses first, details later |

How each stays the same person on every map:
- **VALORANT:** characters have their own light setup, a rim on enemies (red) and allies (blue), and stronger rim far away. Riot avoids moving shadows in play areas, so weak PCs do not miss information [S2].
- **Valve:** I find no Deadlock article on this. Valve's older Team Fortress 2 paper says: strong silhouettes, light rim instead of dark outlines, shadows go cool and not black, little fine detail [S4]. Valve's 2008 talk shows the highest contrast at the chest and a dark-feet to light-chest fade [S5]. These are not statements about Deadlock.

### Skills named in the doc

| Kit skill | Reference | What it does well | How ours stays different and Filipino |
|---|---|---|---|
| Hopscotch Blink | Yoru Gatecrash | Dark jagged edge around a bright blue core. Leaves small marks behind [V1] | Chalk squares draw themselves on the ground. Chalk dust, no shards |
| Blindman's Flick | Phoenix Curveball | Small bright ring in the hand, warning ring at the burst point, starburst, then slow fade [V1] | Two fingers flick a small spark. Victim sees a child's hands cover the eyes |
| Rock Paper Duel | Iso Kill Contract | Ground pattern warns first, then one-color arena [V1] | Bright schoolyard arena with a chalk circle and giant hand signs |
| Sack Race Dash | Jett Tailwind | Thin white arcs at the screen edge, center stays clean [V1] | Sack flaps and dust puffs. Center of the screen stays clean |
| Jump Rope Snare | McGinnis Spectral Wall | Line grows outward, can be burst early [W1] | Rope swings in a full turning arc before the snap |
| Leapfrog Slam | Abrams Seismic Impact | Leap, then 9 m impact [W1] | Two-hand leapfrog push, rubber slipper print on landing |
| Paper Plane Toss | Caitlyn 90 Caliber Net | 0.15 s cast, throws her back [W2] | Paper folds, paper scraps |
| Kite Glide, Kite Soar | Doc names none | | Bamboo and paper kite, tail trails late |
| Water Rescue, Heaven and Earth Return | Sage Resurrection | Body first shows as a glowing shape, then turns solid over about 2 s [V1] | Water ripples lift the friend. Oriang: chalk sky and ground |
| Water Splash, Pepper Tag | Doc names none | | Dipper splash in clear arcs. Chili-red tag print |
| Jackstone Scatter | Sage Slow Orb | Spreads from the hit point, hugs the floor, breaks apart at the end [V1] | Metal jacks bounce and settle, chalk rim |
| Coconut Stilt Echo | Doc names none | | Two clear "clop" rings from two shells |
| Spider Watch | Killjoy Alarmbot | Not watched | Matchbox spider and web |
| Can Knockdown | Raze Blast Pack | Small object with one clear light [V1] | Slipper hits a can, can rattles before it bursts |
| Playhouse Wall | Sage Barrier Orb | Not watched | Cardboard and blanket fort |
| Pog Flash | Phoenix Curveball (closest; doc names none) | See above | Two printed pogs flip and slap |
| Paper Plane Scout | Fade Haunt | Not watched | Plane circles, thin line shows the area |
| Garter Trap | Cypher Trapwire | Not watched | Stretchy garter between two posts |
| Beetle Scout | Sova Owl Drone | Thin screen marks, center clear [V1] | Beetle on a string, string shows the owner |
| Hiding Spot | Doc names none | | Bedsheet game, already strong |
| Seeker's Count | Sova Recon Bolt | Not watched | Counting against a post, already strong |
| Tag Runner | Fade Prowler | Dark body, one bright core, ring on hit [V1] | A small tin racer |
| You're It | Doc names none | | Hand print on the next hits |
| Tire Roll Crash | Doc names none | | Real tire wobble and rubber marks |
| Quack's Knot | Fade Seize | Not watched | Children in a hand chain |
| Rubber Band Lullaby | Haze Sleep Dagger | Has its own cast and fly-by sounds [W1] | Rubber band stretch and snap |
| Spinning Top Daze | Gekko Dizzy | One clear color, creature has a face [V1] | Wooden top wobbles before it falls |
| Marble Spill | Doc names none | | Glass marbles, each with a swirl |
| Line Guard Ambush | Vyse Shear | Cannot be broken, lasts only briefly [S1]. Clip not watched | Chalk line becomes festival cloth |
| Paper Swan Boat | Skye Trailblazer | Creature grows above the hand first, target gets a red edge [V1] | Folded paper swan on a thin water trail |
| Tug of War Hook | Bebop Grapple Arm | 30 m, grabs the first one hit [W1] | Real rope, heels dig in |
| Hobby Horse Charge | Abrams Shoulder Charge | Body lights up, one bubble at the start, few white streaks, mark on the ground [V9] | Coconut-leaf horse, hoof puffs |
| Powder Puff | Viper's Pit | Inside is one color, enemies glow red [V1] | Baby powder: soft white, never poison green |

**Why these feel good [V, G]:** one clear shape per moment, bright core with darker edge, a warning before harm, and an ending that breaks apart. The middle of the screen stays clean.

### What I cannot find

- Riot does not publish animation timing rules, foot placement, or color numbers for agents.
- Valve publishes nothing I can find on Deadlock character art, effects or animation. I find no confirmed portfolio of a Deadlock effects artist.
- Both studios' sound rules for skills. I note where the wiki lists sounds, but I do not listen to them.
- Seven VALORANT clips are not watched, to stay under your 50 MB limit: Barrier Orb, Trapwire, Alarmbot, Haunt, Seize, Recon Bolt and Shear (57 MB).

### Links

- S1 https://playvalorant.com/en-us/news/dev/vyse-adapt-or-die
- S2 https://www.riotgames.com/en/news/valorant-shaders-and-gameplay-clarity
- S3 https://inverse.com/gaming/valorant-art-style-interview-moby-francke
- S4 https://cdn.cloudflare.steamstatic.com/apps/valve/2007/NPAR07_IllustrativeRenderingInTeamFortress2.pdf
- S5 https://cdn.fastly.steamstatic.com/apps/valve/2008/GameFest08_ArtInSource.pdf
- V1 official ability clips on https://playvalorant.com/en-us/agents/ (pages: yoru, phoenix, iso, jett, sage, raze, fade, gekko, viper, sova, skye)
- V7 agent art on the same site (jett, killjoy, neon, gekko, clove, raze)
- V8 reference sheets on https://deadlock.wiki/Haze/Gallery , https://deadlock.wiki/Abrams/Gallery , https://deadlock.wiki/Lady_Geist/Gallery , https://deadlock.wiki/Ivy/Gallery
- V9 https://deadlock.wiki/File:Abramschargecancel.mp4
- V10 https://deadlock.wiki/File:Dash_Jump.mp4
- W1 https://deadlock.wiki/McGinnis , https://deadlock.wiki/Abrams , https://deadlock.wiki/Haze , https://deadlock.wiki/Bebop , https://deadlock.wiki/File:Haze_sleep_dagger_cast.mp3
- W2 https://wiki.leagueoflegends.com/en-us/Caitlyn
- Foot matching: https://history.siggraph.org/wp-content/uploads/2022/06/2021-Talks-Heuvel_The-Right-Foot-in-the-Wrong-Place.pdf
- Unity advice on bones and materials: https://docs.unity3d.com/2020.2/Documentation/Manual/ModelingOptimizedCharacters.html

## 6. Fault, reference, fix, check

"Score" is the score before, from section 4.

| Fault | What VALORANT or Deadlock does | My fix | How it is checked | Score |
|---|---|---|---|---|
| Sliding feet (A2) | Not published. Known method: match step length to speed | Make run, walk and crouch at true game speed. Play speed follows real speed | Planted foot moves under 2 cm per step | Animation 4.0 |
| Feet in slopes (A4) | Not published | Light foot placement, two legs, near heroes only | Under 2 cm error on 20 degrees and stairs | Animation 4.0 |
| Missing states (A3) | Every action has its own clear pose | Connect slide, shoot, reload, knockout, skills | Every state seen in Unity | Animation 4.0 |
| No twist (A5), armpits, Paeng's shoulder, Domeng's neck | Clean folds at joints (Deadlock) | Hand paint weights, half of the twist on twist bones, more loops at the armpit | Same extreme poses, before and after | Rig 4.1 |
| Skirt and cape | Coat moves late as one heavy shape (Deadlock) | Blockers, limits, baked motion | Every frame of every clip: no skin through cloth, hem never above mid-thigh | Clothing 4.5 |
| First frame jumps | Not published | Start each clip on the hold pose | No hand step over 3 m/s at frame 1 | Skill anim 5.4 |
| Slow or stiff casts | Clear pose change of the whole body (Deadlock) | Wind-up 4 to 8 frames, release 2 to 3 frames, follow-through 8 to 12 | Hand speed peaks at release, over 6 m/s for throws | Skill anim 5.4 |
| Standing casts only (A6) | Agents cast while moving | Upper body layer for run, air and crouch. Full body only for skills that stop you | Cast while running: legs keep running | Skill anim 5.4 |
| Kikay and Pamela vanish | Bright top, dark legs (both games) | Kikay: deeper pink top, darker skirt and shoes. Pamela: keep pink, darker shorts, stronger sash. Identity stays | Brightness gap over 0.15 on all 5 backgrounds at 18 m | Readability 5.1 |
| Painted light, stained faces, torn parts | Few textures, painted planes (both) | Repaint by hand, rebuild ears, glasses, cap, necklace | Close-up from 4 sides, no light in the color map | Materials 5.4, face 5.8 |
| Mitten hands | Hands carry the skill (VALORANT) | One shared child hand, resized per hero, with nails | Fist, point, pinch and grip poses | Face, hands 5.8 |
| Effects hide enemies | Center stays clean (Tailwind). Only smoke hides | Hollow middle, solid only at the edge. Powder Puff may hide, the doc wants it | Enemy at least 70% visible | Effects 5.2 |
| Effects too faint | Bright core, dark edge (VALORANT) | Same two-tone rule | Color difference over 0.25 on all 5 backgrounds | Effects 5.2 |
| Same recipe, plain dust | One idea per skill | One hand-painted sheet each: chalk, paper, water, dust, powder | Name the skill from one frame without color | Effects 5.2 |

**Where the two games differ**
- VALORANT is cleaner and flatter. Deadlock is painterly with heavier shapes. For a small phone screen, use VALORANT's clean value groups and calm effects.
- For body motion and cloth, use Deadlock. It is also third person, so its poses are made to be seen from behind.
- One style for all: **clean VALORANT-like color, Deadlock-like poses and cloth, and the materials of Filipino street games.**

## 7. Shared standard (proposed, needs your approval)

Art Direction is still "To be designed" in the doc, so this is only a proposal. It works for every map and future hero.

**Heroes**
- 1.30 m tall. Known from the outline alone at 18 m.
- Three color areas at most, plus one accent. Lightest and most detailed at the chest and face, darkest at the legs.
- No light, shadow, dirt or map color painted into a hero.
- No real brands, shows or logos. Text on clothes is real Filipino or English, or none.
- Clothes stay modest in every frame.

**Clothing**
- Cloth bones only where cloth hangs free. Blockers for legs and hips. Two layers never touch.
- Hem moves 2 to 4 frames after the hip.

**Skill animation**
- Wind-up, release, hit, recovery, back to run. The street game is clear from the pose alone.
- Dash and slide always start, widen the view and never turn the aim.

**Skill effects**
- Bright core, darker edge, one main shape, one hand-made material.
- The edge on the ground is the true danger area from the doc.
- Appear in 0.1 to 0.2 s, hold for the doc time, break apart in 0.3 to 0.5 s.
- Splitter purple is never used for skills. Cyan is avoided because the Bridges cracks use it.
- Team shows in a thin rim only, so the skill keeps its own colors.

### Enemy or teammate: options tested

Color difference at 18 m, average of all 5 backgrounds (`MARK.jpg`). Higher is easier to see.

| Option | Kikay | Karding | Note |
|---|---|---|---|
| Nothing | 0.22 | 0.33 | |
| Red rim light (VALORANT way) | 0.25 | 0.34 | Makes both **worse** on Fiesta |
| Full red tint | 0.27 | 0.33 | Spoils the hero's colors |
| **Thin red outline** | **0.34** | **0.41** | Best on every background |

**My recommendation:** a thin outline on enemies only, about 1.5 pixels, with a soft blue rim and name tag on teammates. Keep the enemy color the same for both teams, because Keepers teal would blend with the cyan cracks. Add a second outline color for color-blind players. The outline never shows through walls unless a reveal skill says so. This stays your decision.

## 8. Budgets for 10 players

The map already uses most of the 250,000 triangles at Medium. If all ten heroes, Slingshots and pouches show at full detail, they cost about **205,000**. That cannot fit.

| Distance | Hero | Slingshot and pouch | Bones |
|---|---|---|---|
| Own hero, under 4 m | 15,000 | 1,500 | up to 115 |
| 4 to 9 m | 7,500 | 700 | up to 115 |
| 9 to 18 m (93 to 48 pixels tall) | 3,500 | 250 | 60, no fingers |
| Over 18 m | 1,200 (new LOD3) | none | 35 |

- Usual worst view: your hero, two near, four middle, three far = about **51,000**. Goal: never over 60,000. The map team must confirm that room.
- Outline: draws the hero again, so it uses the next lower detail level. Up to about 20,000 more, enemies only. Count it in the test.
- Textures: 1024 for each body on 3 GB phones, 2048 only for your own hero on strong phones. One material per hero.
- Weights: 4 bones per vertex. The two lowest quality levels use 2, so each hero is checked at 2 as well.
- One skill effect: up to 1,500 triangles, 40 particles, 2 materials, one 512 texture. ULT: 3,000, 80 and 3.
- Overdraw: never more than 3 see-through layers, and never a full-screen see-through sheet.

These are starting numbers. Only a test on a real 3 GB phone proves them.

## 9. Work order

**A. Shared fixes, once for all 12**
1. Match skeletons and import settings on copies. List any name change first.
2. Shared child hand, twist weights, cloth blockers and limits.
3. Run, walk and crouch at true speed. Slide, jump out of slide, shoot, reload, knockout checked.
4. New clips: plant 4 s, pull 7 s with a clear moment at 3.5 s, spawn boost.
5. Effect kit: five painted sheets, edge ring, start and end timing, team rim.
6. Light Slingshot and pouch, LOD3.

**B. One example hero, complete.** Then STOP 2 with before and after pictures from the same cameras, new strict scores and an honest list of weak points.

**C. The other 11, one at a time.** My suggested order: Kikay, Pamela, Oriang, Tere, Jopay, Domeng, Paeng, Jumong, Inggo, Manoy, Karding.

**D. Into the game.** Only after Branch Review 2 is approved, and only when you say so.

**Needs hand work, not scripts:** armpit, shoulder, neck and waist weights; hands; ears, glasses, cap, necklace; faces and clothes repainting; key poses of all 36 skills; chalk, paper, water, dust and powder paintings.

## 10. Which hero first

I recommend **Narda**. She has the hardest clothing, the fault that breaks the modest rule, the most complete set of clips, and she is the hero I can compare with the game today. Her skirt fix is reused for Oriang and Kikay.

The other good choice is **Kikay**, the hardest hero to see, with the lowest readability score.

## 11. What could break gameplay

- New run speed clips can change how starts and stops feel. The movement script itself stays the same.
- Skill clips must not delay the moment the skill happens. Doc times win over animation.
- Changing the skeleton breaks all 144 Unity clips. Avoid it unless you approve a list.
- Darker or larger outlines, capes and skirts must not change the hit area.
- Foot placement and outline cost time on 3 GB phones. Both need an off switch.

## 12. Not checked, or not certain

- Anything in Unity: real materials, light, animation blending, frame rate, memory. All pictures come from Blender.
- 11 of the 12 Unity models. Their files are only pointers on this PC. I judge the source files instead.
- Contact with shallow water, and all sound.
- Foot sliding is measured on Narda, Oriang and Karding only. The backward run has too few samples to trust.
- Slingshot clips are checked on Narda, Pamela and Domeng only.
- Material shine in the clip pictures comes from my stand-in textures. I judge materials from `HEROES_*.jpg` only.
- Jopay's, Oriang's and Inggo's effects are rebuilt from the repo's own scripts, because their review files (45.6 MB) are not downloaded.

## 13. Your decisions

1. Which hero first: Narda or Kikay?
2. Is this plan and the shared standard approved?
3. Enemy marking: thin red outline?
4. Do the general dash and vault clips stay?
5. Replace the Mulawin and Coldwheels shirts with original designs?
