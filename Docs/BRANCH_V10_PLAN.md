# BRANCH rework (V10): plan, version 2

## Context
BRANCH plays cramped and confusing, and looks like slop and Roblox instead of VALORANT. This plan fixes both for an Android 5v5 plant-and-defuse game set in Manila.

**Decided by you:** targeted rework (keep 5 lanes, 2 sites, landmarks) · buy-phase freeze, no barriers · Unity 6.7 LTS in the cloud · little mobile data · layout and greybox reviewed before final art · target 10/10.

**What version 2 changes**
- Tests the riskiest thing (Unity licence) first, not last
- Proves one finished area **inside Unity on Android** before the rest is built
- Fixes a camera rule that would have ruined big-ability aiming
- Adds a site-by-site plan, an asset list, phone budgets and bot tests
- Cuts the approvals to four clear reviews

Numbers marked * are starting values to tune by playing.

---

## 1. What is wrong today
Measured from the layout file, V9 collision script, textures and models. I have not seen the game running yet; phase 0 fixes that.

**Gameplay**
- About 40% of both Short routes is under 4 m wide, while the camera sits 2.4 m back
- A Short climbs 1.2 m then drops; B Short sinks 0.9 m then climbs. No tactical gain
- About 31% of ground space is attacker spawn and courtyard
- Mid stacks five blockers where one good corner would do
- The defender rear has sightlines of about 65 m; half of all sightlines in the combat area are under 6 m
- Four hideouts to clear, and lane dividers that look like plain walls

**Looks (about 4/10 against VALORANT)**

| Problem | Evidence | Fix |
|---|---|---|
| Streets stamped by code | 4 m pieces repeated, gaps plugged with fillers | Each street composed as a picture |
| Flat skyline | Setbacks 0–16 cm; main 1896 roofs all at 7.9 m | Setbacks 0.5–2 m, varied heights, sky gaps |
| Raw boxes as buildings | 58 box calls in the assembler | None visible |
| 1896 and 2026 look alike | Wall brightness 0.68 against 0.63–0.67 | Planned warm/cool and light/dark split |
| Props all look like one plastic | Same noise pattern, different tint | A true material for each |
| Fountain, church, kiosk share house stucco | Checked in the models | Locked material cards |
| Flat signs, clip-art jeepney, generic graffiti | Seen in the textures | Modelled in 3D, Filipino, hand-painted look |
| Tests passed, looks failed | 29 checks passed; own audit said "Reject/Hold" | Your eyes decide |

**Root cause:** scripts made the art decisions. In V10, scripts may build and measure, but every main view is composed on purpose, checked as a picture and corrected.

**Keep:** the era-fork idea, concept art, lane names, landmarks as subjects, good roof and wood trims, movement code, freeze logic in `BranchRoundManager.cs`.

---

## 2. Layout and strategy

| Area | New design | Purpose |
|---|---|---|
| A Long | 7 m wide, one bend, tranvia as cover | Long-range duel, safe slow entry |
| A Short / Imprenta | 5 m, one turn, level; link to Mid | Fast close-range entry |
| Mid | 9 m, one offset corner, clear stair to footbridge | Opens both sites; loud on metal |
| B Short / Karinderya | 5 m, street level, run-through eatery | Close-range entry, easy to smoke |
| B Long / Underpass | 7 m street; 4.5 m underpass | Main push plus slow flank |
| Defender rear | Two building masses break the runway | Safe rotation without sniping |
| Attacker spawn | Smaller; lane mouths move about 7 m south | Dead space becomes playable |
| Dividers | Real buildings 5–7 m deep | Landmarks instead of walls |

**A Site: open plaza, longer fights**
- Entries: Long, Short, Azotea (Heaven). Retakes: Estero, Azotea
- Plants: *safe* behind the fountain, *default* beside it, *open* toward Long
- Fountain blocks the middle, so no single defender sees every plant

**B Site: tighter, pillars and levels**
- Entries: Long, Short, Concourse (Heaven), Underpass. Retakes: LRT ramp, Concourse
- Plants: *safe* behind the kiosk, *default* by the LRT pier, *open* toward Long
- Underpass exit is audible and can be covered by one player

**Plays the map must support**

| Attack | Defender answer |
|---|---|
| Fast hit through Long and Short | Two delay with one smoke, fall back to Heaven or rear |
| Take Mid, then split a site | Contest Mid early or hold the footbridge |
| Default, then late group | Push one lane for information |
| Fake and rotate | Fast loud footbridge, or slow quiet rear |
| Underpass flank | Sound cue or one watcher |

**Rules checked by `validate_layout.py`**
- Lanes at least 5 m, chokes 4.4 m, stairs 3.5 m; cover 0.85 m or at least 2.45 m
- Longest sightline 35 m, Mid 28 m, no spawn-to-site view
- Defenders arrive 3–4.5 s before attackers at sites and 1–2 s at Mid
- One 8.2 m smoke blocks one entrance; a site needs two or three
- Every strong angle has two counters; every holding spot has an exit
- Retake travel plus the 7 s defuse fits inside the 45 s timer
- Only two hideouts remain (A Hell, B Hell), each cleared from one angle
- Left-view and right-view players get equal chances across each site and lane

---

## 3. Cameras and controls

| View | Distance / FOV | Today |
|---|---|---|
| Hip fire | 2.4 m / 56° | Exists |
| Shoulder aim | 1.9 m* / 48°* | New |
| ADS | 1.5 m / 40° | Exists |
| Dynamic framing, small skill | up to 3.0 m* / 59°* | New |
| Dynamic framing, ultimate | up to 4.0 m* / 62°* | New |
| Map cast | Top-down 2D map, tap to place | New |

**Dynamic Camera Framing (Dynamic FOV):** anticipation (pull back, 0.35 s*) → aim → release (push-in and short shake) → recovery (0.25 s*). It gives awareness for AoE aiming and makes the move feel powerful. Opponents get their own telegraph: pose, glow, sound and danger area before impact.

**Corrected height rule:** the old plan kept this camera under 2.35 m. At 4 m back, that allows only about a 17° downward look, which is too flat to aim an AoE. Now:
- Small skills stay under 2.35 m
- Ultimates may rise to 3.2 m* (about 30° down)
- That can see over 2.45 m cover but not over buildings, so **enemies the hero can't see are hidden** until the hero has a real line of sight
- Under roofs and near walls it shortens smoothly

**Speed feel:** on dash or slide the character jumps slightly ahead, then the camera catches up. Dash up to 0.6 m* and +5° FOV*; slide up to 0.3 m* and +3°*; back in 0.20–0.25 s*. Aim never lags; walls still block the camera; aiming or casting cancels it.

**Shoulder side:** no HUD button and no Q/V swap keys. A Left / Right choice in Settings, saved, and changes made mid-round apply next round*.

**Map cast:** made from the same layout file; real ability size shown; upper/lower floor switch; invalid places rejected; confirm or cancel; the hero can still be hit.

**Comfort:** reduced camera motion and shake-off settings.

**Keyboard:** WASD move · left mouse fire/confirm · hold right mouse shoulder aim · V* ADS · Q/E/X skills · M* map cast · C or Ctrl crouch/slide · Space jump · Esc settings. Everything also works by touch, with thumb-sized buttons clear of notches.

---

## 4. Art direction
**VALORANT craft, Filipino content, true materials. Original assets only.**

**Craft**
- Shape first: chunky, tapered, wide clean bevels; strong in plain grey
- 70% calm, 20% architecture, 10% focal detail; nothing busy at player height
- Clear dark, middle and light groups; one focal point per view
- 1896: cream, terracotta, dark wood, warm light. 2026: cool concrete, blue steel, yellow accents
- Painted colour with believable light response: matte plaster, satin wood, worn metal edges, glowing capiz, wet drains
- Church tower guides to A, blue station canopy to B

**Surfaces are painted in layers** (added at the user's request; order from published stylized texturing breakdowns, tools are our own):

- Fill, cavities, worn edges, hue drift, light gradient, painted shine. `corner/layers.py` does this for tiles; `corner/smart.py` does it for models from baked shade, bevels, height and facing.
- Shade moves towards wine on old materials and towards blue on new ones. It is never grey or black.
- Large walls and floors stay calm behind players. Small props and worn wood may be rich.
- Every variant exists for a reason in Manila, written beside it in `corner/atelier.py`.

**Openings are shut, and props fill recesses.** Doors, shutters, block walls, crates and sacks close every opening a player cannot use. Hanging boards stay above 2.6 m.

**Signs belong to their year, and many shops have none** (`corner/sign_specs.py`):
- 1896: most houses have no sign. The rest hang the thing they sell (watch, scissors, mortar, hat), carve a plank, limewash a wall or nail up an enamel plate. Never a printed look.
- 2026: mostly painted by brush, some tarpaulin, a few light boxes, station panels. Layouts differ: one word, a list of goods, a store name between sponsor panels, an arrow, a cardboard note. A second line is the exception.
- Small vendors have no board. Fonts are open licence and stay in `corner/fonts`; the game ships only painted sheets.

**Meshes are clean before they are dense.** Points of one stone are joined, bevels take their light direction from the large faces, buried faces are removed, and round things get enough sides to read as round.

**Both plant sites cover the rift** (`corner/bridge.py`, changed at the user's request): thick nailed metal panels, six cracks at random places, and nothing else. At round start the bridge is mostly whole, because breaking it is the goal of the breakers. Directly under the panels lies the rift, a bright liquid of 75% sky blue, 15% bluish cyan and 10% greenish cyan, never black. The panels meet without a gap, so it shows only in the cracks, and a clear light rises from them and fades within 0.4 m. The floor stays flat and solid.

**The seam between the years is a colour change only**: 1896 is warm with a slight vignette, 2026 is neutral. No blur and no fog.

**Clean is normal.** Damage needs a named place and a cause (`WORN` in `corner/assign_variants.py`): estero damp, the tyre shop, the old bodega. Roads are one sheet of asphalt, without joints.

**Curved things are curved** (`corner/sculpt.py`): bodies, cloth and posts are one bent skin, never stacked boxes.

**Light and shade follow VALORANT's published method** (added at the user's request, from Riot's "VALORANT Shaders and Gameplay Clarity" and "The Art of VALORANT Map Environments"):
- Every map shadow is baked, so all phones show the same fight; no moving shadows in play
- Heroes use Gradient Lambert: three painted tones, redder skin in shade, never black; baked samples only brighten or dim them within a set range
- Rim light favours upward-facing edges and grows with distance: neutral for friends, red for enemies
- Wall materials stay close in value; interiors are never too dark; baked lamps mark plant spots and common peeks
- Reflections come from a picture of the level itself

**Filipino identity:** with every sign hidden it must still read as Manila, not Italy, Spain or Mexico
- 1896: *bahay na bato*, sliding capiz, *ventanillas*, *calado*, *zaguan*, *azotea*, *estero*, Binondo's Filipino-Chinese touch
- 2026: LRT shade, jeepney, *karinderya*, *sari-sari*, *yero*, *trapal*, *rolap*, tangled wires, monobloc chairs, high *banderitas*
- Horse-drawn style tranvia, because electric trams came in 1905
- Invented names replace MMDA, DPWH, LRT-1, Meralco and Sarao; place names stay
- Correct Filipino and Spanish wording; church treated with respect; no poverty jokes

**Material truth (locked)**

| Model | Must be | Never |
|---|---|---|
| **Fountain** | Smooth carved **cream stone, marble-like** | Wood, terracotta, painted tile, Mexican look, stucco |
| House, lower | Volcanic-tuff *adobe* and brick, lime plaster | Mud brick |
| House, upper | Dark hardwood, capiz shell | Orange pine, clear glass |
| 1896 roof / paving | Clay *teja* / grey *piedra china* | Metal sheet / asphalt |
| Church | Lime-plastered masonry, carved stone, wood doors | Exposed concrete |
| Railings, lamps | Wrought or cast iron | Chrome |
| Tranvia | Painted wood body, iron frame | All-metal tram |
| LRT, footbridge | Concrete, painted steel | Stone, wood |
| Jeepney | Stainless and painted steel, vinyl, rubber | Wood |
| Shops | Concrete block, plaster, *yero*, plywood, *trapal* | Heritage stone |
| Site A/B plates | Brushed silver steel | Lavender concrete |

Each landmark gets a card with real photo references. The build fails if a model uses a material not on its card. If a historic fact can't be confirmed, I tell you.

**Signs:** real Blender objects with frame, thickness, brackets, bolts and raised or carved letters; painted lettering only where true to life. No stock fonts typed on boards, no cloned rust. Imprenta carved wood and gold; Botica mortar and pestle; Karinderya hand-painted metal; station lightbox.

**No uncanny patterns:** mixed building widths and heights, no identical neighbours, no visible repeat at 5, 15 or 30 m, props grouped as small stories, wear only where it has a cause.

**Sculpting:** you allowed me to use your PC and its Blender, working by hand and not only by code.
- Hand work in your Blender window (real brushes, looking at the screen, correcting) for the fountain, church carving, palms, cloth, chipped stone and sign lettering
- Cloud Blender for the greybox, exact building pieces, baking and test pictures
- Whichever gives the better picture wins, piece by piece

---

## 5. Asset list and phone budget
About 60 pieces, built in this order:

| Priority | Pieces |
|---|---|
| **1. Hero** | Fountain, church front, tranvia, jeepney, footbridge, LRT pier and canopy |
| **2. Streets** | 6 fronts for 1896, 6 for 2026, 4 corner buildings, 6 roof types |
| **3. Play** | 8 cover pieces, stairs, railings, underpass, 6 ground materials |
| **4. Life** | 10 signs, 12 small prop scenes, 4 plants, skyline |

If time or FPS runs short, cut from priority 4 upward, never from gameplay or heroes.

**Budget on Medium*:** aim for 200k triangles in view, up to 250k where the view needs it (the user's choice, December 2026): buildings 90k, landmarks 35k, cover and props 30k, ground 15k, plants 15k, skyline 5k, spare 10k. Target 60 FPS mid-range, at least 30 FPS low-end.

---

## 6. Phases and your four reviews

**Phase 0. Remove the unknowns**
- Clone `maps4kalyeah` and `characters4kalyeah` in the cloud, and on your PC once it is connected. The map repo's assets are about 500 MB, so on the PC first check for an existing copy and fetch only the files needed. The characters repo is read only; check hero size
- Your PC: work only inside the shared project folder; don't change other files or settings; ask before installing anything. Your PC has limited memory (docs say 7.7 GB), so one heavy program at a time
- **Unity login is not needed yet.** Blender and layout work start first; I ask for it when phase 1 is under way, before any final art
- Then test the Unity licence in GitHub Actions. You add your Unity email and password as **GitHub repository secrets**; never in chat. The tool offers a Personal option, but it is untested and two-step login may block it
- If it works: open a throwaway copy of today's map and take real "before" pictures
- If it fails: phase 1 continues, and we choose another way to run Unity before any final art

**Phase 1. Layout** → **Review 1**
- `branch_layout_spec_v3.json` as the single source of truth; `SourceArt/BRANCH_V10/` with `validate_layout.py`, `build_greybox.py`, `render_minimap.py`; relative paths only
- 10 key views set up in the greybox and judged in grey for shape and focal point
- Simple bots run every attack, hold and retake thousands of times to expose unfair routes. This finds bad geometry, not true balance
- You get: minimap, strategy sheet, before/after, key views in each camera, and a small private web page to walk the greybox (under 5 MB*)

**Phase 2. One finished corner, in the real game** → **Review 2**
- Imprenta, A Site entrance and the fountain: grey sculpt → materials → signs → light
- Brought into **Unity with the real phone shader**, not judged only in Blender. Small Android and web test builds with the measured size
- Hip, shoulder aim, ADS, shoulder setting and dash/slide camera working in it
- This decides style, quality, workflow and FPS. Nothing else is built until you like it

**Phase 3. Build the map** → **Review 3** (A side, Mid, then B side)
- Assets in priority order, each area composed for its key views
- Reuse helpers in `SourceArt/BRANCH_Latest/scripts_v3/` where useful
- New `BranchV10Assembler.cs` and `Map_BRANCH_V10.unity`; the old scene stays untouched
- Dynamic framing and map cast added, tested with a dummy AoE and the existing smoke

**Phase 4. Finish** → **Review 4**
- Lighting, sound placement, collisions, performance, Android APK and web build on GitHub Pages (public link)
- You playtest; I fix what you find

**Main code touched:** `DeadlockCameraRig.cs`, `BranchTouchInputRouter.cs`, `BranchMobileHudOverlay.cs`, `DeadlockHeroController.cs`.

**Safety:** work stays on `claude/tender-heisenberg-fh7v62` and is pushed after every phase and major piece, because this cloud machine is temporary. Unity 6.7 is a separate commit so it can be undone.

---

## 7. How quality is judged
Before you see a picture, I check it: any repeat, raw box, floating part, wrong material, stock font or missing focal point sends it back. I compare it with the concept art and VALORANT at the same distance, for quality only.

**You score each key view out of 10.** Under 8 is redone; 8–9 is improved while the budget allows; 10 is the target.

**Technical checks**
- Layout: all section 2 rules, run on the old map too
- Cameras: no wall clipping on any route; aim point fixed during framing; hidden enemies stay hidden; map taps within 0.25 m
- Shoulder setting and camera lag correct at 30 and 60 FPS, and from both sides
- Unity: no compile errors, collision and escape checks pass, all routes walkable
- Builds run; size reported before you download anything

**Only you can confirm:** how it feels, real phone FPS, and balance in real 5v5 matches.

## 8. Risks

| Risk | Answer |
|---|---|
| Unity licence blocked | Tested in phase 0, before art |
| Blender looks good, phone looks bad | Phase 2 proves it in Unity on Android |
| It becomes script-made slop again | Composed key views, grey-first, your score |
| Too much scope | Priority list; cut decoration first |
| Mobile data | Pictures by default; builds only at reviews |

## Not included
New characters, weapons or abilities, online multiplayer, other maps, merging to `main`, or opening a pull request.
