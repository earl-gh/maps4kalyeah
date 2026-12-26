---
name: map-making
description: How to make a Kalyeah map from outline to playable web build - layout rules, greybox, finished art, Unity assembly and checks. Read before starting a new map or a new phase of one. Not for the HUD or characters.
---

# Making a map

Structure first, then five phases. Each ends with a check and a stop: show the user pictures and wait for a yes. Never start art on an unapproved outline.
BRANCH V10 (`SourceArt/BRANCH_V10`) is the finished example. Its plan is `Docs/BRANCH_V10_PLAN.md`.

## 0. Structure
Plan the streets as places and links before any detail. Offer the user two or three plans that differ in shape, not in names. Never start from another map's plan: the Blend draft did, and was BRANCH again.

Learned from all 13 VALORANT maps (minimaps measured, developer articles read):
- One question makes the map ("what if attackers could pinch from both sides?"), with one signature feature that serves it. Gunfights stay familiar.
- Each site: 2 direct ways in for Breakers on two different walls, plus one longer flank. More made the map look tangled. Keepers have their own door and arrive 3 to 6 s sooner.
- 5 to 7 big loops at the sketch, about 10 named places. Side rooms and cover add the rest later (VALORANT ends at 7 to 13). No long dead ends.
- Draw the sketch as a minimap of rooms and streets. A web of lines looks complicated even when it is not.
- Compare maps in seconds, not metres: our heroes are 1.3 m tall. VALORANT needs about 15 s from attackers to site and 15 s from site to site; BRANCH needs 9 and 10.
- No bare decks: from any place a player who is seen must reach safety within about 4 m. Bot win rates follow the bot rules more than the map; judge cover by this distance.
- Both teams can change site without crossing their own spawn. Turning back late must cost time, not the round.
- The neutral ground must be worth taking for both: it opens a flank, a second way in, or a berry bush.
- Ways in are wide enough for two, corners shallow, one angle to clear at a time. Riot widened doors and cut deep corners on Split because attackers could not get in.
- Every site has two or more plant spots, each defended from a different place.

## 1. Outline
`python3 .claude/skills/map-making/new_map.py NAME` makes `SourceArt/NAME` with BRANCH's outline as an example.

- Edit `layout.json` only: it is the single source of truth. Metres, x east, z north, y up. Replace every place, keep the keys.
- `plays` (name: site, five routes, wait) and `via` (route: points) drive the bots. No buy barriers: the game freezes players in the buy phase, so the minimap colors only the spawn rooms. `berries` lists the Berry Bushes.
- Put landmark shapes in `landmarks.py`, cameras in `key_views.json`.
- Centre the map on 0,0 and stay within 48 m each way, or the map picture cuts it off.

**Check:** `bash outline.sh` must end with `OUTLINE passed`: 54 rules, bots, minimap, greybox. Bots compare plays; they do not prove balance.

## 2. Greybox: Review 1
`blender -b build/greybox.blend -P render_views.py`, and again with `-- --top` for the view from above.

**Check:** look at every picture. Each has one subject, a clear way forward and no bare wall filling the view. **Show:** minimap, key views, bot table.

## 3. One finished corner: Review 2
Finish one corner to final quality before the rest. `new_map.py NAME --art` copies the art tools into `corner/`.

- Write your own `corner/build_corner.py`, which saves `build/corner.blend`. Read BRANCH's for the pattern; do not copy its buildings.
- Give every piece a card in `material_cards.json` with real photo references. A material not on the card stops the build.
- Order: shape in plain grey, then paint (`atelier.py`, `smart.py`), then signs, then light.
- Clear the names of BRANCH pieces from the lists at the top of the `check_*.py` files, and add your own.

**Check:** `SIDE=1 bash corner/gate.sh` must end with `GATE passed`.

## 4. Unity
Copy `BranchV10Corner.cs` and `BranchV10Review.cs` for the new map. Change the paths, lamps, sun, spawn, light probes, views and sweep starts. Point `check_visible.py` at the new review file and add the map to the workflow.

- Export, commit, push. GitHub assembles, bakes light and takes pictures. `[build]` adds the web build.
- Limits: 250,000 triangles in view, all shadows baked, 65% of the frame time. Read `phone-web` too.

**Check:** the review job passes and you have looked at its pictures. Every `50_sweep` picture must match: complete map left, game right.

## 5. Full map: Reviews 3 and 4
Repeat phase 3 lane by lane, then phase 4 for the whole map. Test on the user's phone before calling it done.

## Art rules
- Shape first: chunky, tapered, wide bevels. 70% calm, 20% architecture, 10% focal detail.
- Only cracks glow. Walls stay close in value, so heroes stand out.
- With every sign hidden it must still read as the Philippines. Real materials, correct Filipino and Spanish, invented brands.
- Clean is normal. Damage needs a place and a cause.
- Close every opening a player cannot use. Hanging things stay above 2.6 m.
- Curved things are one bent skin, never stacked boxes.
- Scripts build and measure. Your eyes decide: BRANCH once passed 29 checks and still looked wrong.

## Mistakes already paid for
| Seen | Cause | Rule |
|---|---|---|
| Faces missing at some angles | Unity's own detail levels halve the triangles, so half a pane goes missing. Also deleted backs and hidden parts | Use `LighterLevels.cs`: add the new map's folder to `OwnLevels` in `ModelImportRules.cs`. `check_backs`, `check_visible` and the Unity sweep must all pass |
| The dark foot of a wall fades from a few steps away | The simplifier saw the shape alone and dropped the points that hold the painted shade | It must weigh vertex colour too (`Dim` in `LighterLevels.cs`) |
| Grey stripes in a shutter, a gate that looks like bare concrete | The front was set behind the wall that carries it | Fronts stand before the wall (`corner/fronts.py`). `check_footprint` looks at each one and stops the gate if it is buried |
| Shops all look the same | One random kit for every bay | The trade on the board picks the front (`TRADE` in `fronts.py`), and a front may not return before two others |
| A shop, door or window cut off by the house next door | Bays were laid along the whole wall, also where a neighbour stands against it | `parts()` in `corner/surroundings.py` gives the free stretches, lay out on those only. `check_footprint` looks at each board and stops the gate if a neighbour crops it |
| One strip of a surface is missing | The clean-up of buried faces looked in too few directions | `buried()` in `corner/smart.py` looks again before it deletes |
| Large faces are black in a picture of `build/export.blend` | That file also holds the unsplit originals | Keep only the names in `V10_Visibility.json` before a render |
| A thing hangs in the air: a tank, a lantern, slats without a box | The clean-up dropped the hidden half of it, or a lathe was drawn from the top down and looked inward | Build it inside `K.whole()`. `check_floating.py` (needs scipy) stops the gate when a part does not reach the ground |
| Black spikes on a rounded shape | An outline was shrunk by more than its corner radius and folded | Shrink the plain outline first, then round it |
| Dark patches on simplified ground | A lighter level took its baked light from another stone | Name parts without baked light in `Scenery` or `Carved`; the rest must follow the light map |
| Flicker | Two faces in one place | `check_double` |
| Props sunk in walls or steps | Placed by number, never looked at | `check_clip`, `check_footprint` |
| Map unfinished from above | Camera higher than planned | Finish what is seen from 4.1 m over the floor |
| Chipped, dark small parts | Too few lightmap pixels | Light small carved parts with probes |
| Over an hour lost per build | One Unity licence, builds queue | Collect changes; never cancel while Unity runs |

## Tools
Blender 5.3.1 (`bpy==5.3.1` on Linux; pictures also need `libegl1`) and Python with numpy, scipy and Pillow. The repository is public: no secrets, no private details.

**Not proven yet:** the outline kit was tried on BRANCH's outline and on a moved, mirrored copy. The art tools were only loaded for a second map. The Unity sweep has not passed yet: on BRANCH no face is missing in the worst pictures, but 48 of 480 views differ in shade.
