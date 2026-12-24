# Critique for Review 2

Two rounds. The first is below as it was written. The second, at the end, scores the map again after the fixes.

Judged on the Unity pictures of commit 7b28586 (the phone shader, Medium tier) and on the Blender views of the current build.
The measure is a shipped VALORANT map, not a student project.

## Score: 5 out of 10

| Area | Score | Why |
|---|---|---|
| Blockout and sight lines | 7 | Lanes, heights and covers follow the approved layout. The camera never enters a wall. |
| Architecture models, 1896 | 7 | Dressed stone, balusters, sliding capiz and tiled roofs hold up close. |
| Architecture models, 2026 | 4 | Grey piers, grey shutters, grey blocks. Correct parts, no character. |
| Colour and value | 4 | 1896 shade is brown mud. 2026 has no colour of its own. |
| Light | 4 | One sun and flat fill. Lamps do not look lit. The rift hardly glows. |
| Plants | 3 | Bare walls everywhere. VALORANT softens almost every hard edge with a climber, a pot or a tuft. |
| Sky and skyline | 3 | Empty sky, plain boxes at the horizon. |
| Truth of place | 5 | Theatre bills of 1896 hang on walls of 2026. |
| Finish | 4 | One black hero, a rainbow edge that stayed on, sacks inside walls. |
| Phone cost | 3 | 111,000 to 692,000 triangles in view against a budget of 200,000. The hidden-part data was empty. |

## What the VALORANT study shows

Seen in the artists' own pictures of Ascent, Haven, Sunset and Pearl, and in Riot's articles. Pictures were studied, never copied.

| What they do | Seen in | Our gap | Fix |
|---|---|---|---|
| Large calm walls; detail gathers at corners, bases and openings | Ascent, Sunset | Wood boards are striped and noisy | Lower the contrast inside the wood |
| Every wall has a colour, near its neighbour in value | Sunset | 2026 is grey | A paint per building, a darker painted base, coloured shutters |
| Climbers and pots spill over wall tops | Ascent, Sunset, Pearl | None | Bougainvillea and cadena de amor on terraces and yard walls |
| Lanterns and strips are visibly lit, even by day | Sunset, Pearl | Panes look unlit | Lit panes, light tubes under eaves, baked pools of light |
| Shade is violet and open, never brown | Sunset | Brown and dark | More sky fill, a stronger bounce, a cooler shade |
| A painted sky with large pink and blue clouds, and birds | Sunset | Empty | An own painted sky, warm to the west and clear to the east, and birds |
| The backdrop has the same shape language as the map, softened by haze | Ascent, Haven | Boxes | Skyline rebuilt with floors, balconies, tiles, cranes |
| The strange element is the brightest, purest colour | Haven, Sunset | Dull rift | A deep, moving cyan void, lit joints, light on nearby stone |
| Players stand out first | Riot, Shaders and Gameplay Clarity | One hero was black | Light probes checked in the review at every hero position |
| Cost is set by textures and draw calls, then checked | Riot, The Art of VALORANT Map Environments | Over budget | Unseen faces removed, own visibility table, budget as a failing check |

Sources: Riot, The Art of VALORANT Map Environments; Riot, VALORANT Shaders and Gameplay Clarity; ArtStation pages of Lydia Zanotti
(Ascent, Haven), Sabrina Echouafni (Sunset) and Josh H (Pearl). Riot does not publish polygon counts or texture recipes, so none are claimed here.

# Second round, after the fixes

Judged on the Blender views of this build. The Unity judgement follows.

## Score: 7 out of 10

| Area | Before | After | What changed | What still separates it from VALORANT |
|---|---|---|---|---|
| Blockout and sight lines | 7 | 7 | Nothing: the layout is approved. All 54 layout rules pass. | Only real matches can prove the balance. |
| Architecture models, 1896 | 7 | 8 | Blank side walls got boards and box windows. A stone pier stands where two houses meet. | Few unique landmark pieces beside the church and the fountain. |
| Architecture models, 2026 | 4 | 7 | Paint per building, painted bases, awnings, shutters, an unfinished block house, a lot for sale, a tiled station deck with a yellow guide path. | Shop fronts share one kit of parts. |
| Colour and value | 4 | 7 | Violet shade, a warm 1896, a neutral 2026, sky blue in the rift. | Some long walls still sit in one middle tone. |
| Light | 4 | 6 | Lit lamps and tubes, a strong rift that lights the stone near it. | Large shaded streets stay quiet. |
| Plants | 3 | 7 | Five tree species from photographs, climbers, grass at the walls, fallen petals. | Leaves do not move much. |
| Sky and skyline | 3 | 7 | Painted sky, birds, towers, cranes, masts, a dome, all with real openings. | The far towers repeat. |
| Truth of place | 5 | 8 | Signs by period and trade, both kinds of street post with adverts, a full fishball cart, a corrected jeepney. | No Filipino sign painter has judged it. |
| Finish | 4 | 8 | 613 loose parts, 37 plants and 30 props checked: none cuts into another model. | The check reads shapes, not taste. |
| Phone cost | 3 | 6 | Unseen parts are hidden by an own table. The Unity count follows. | Never measured on a phone. |

## Found and fixed in the second round

| Weakness | Fix |
|---|---|
| Straps crossed the lettering of the long shop boards, and a carved hat hid one | Short cramps on the rim, the carving hangs beside the board |
| Dark blank walls above the roofs of lower neighbours | Boards, posts and a box window with shell panes |
| Neighbouring houses changed colour on a bare line | A stone pier with a base and a cap |
| Light beside the cracks ended in a blunt cut | It narrows with the crack and ends in a point |
| Seam light was cut off at the stalls | It sinks before it meets them |
| Large squares of one stone had no scale | Narrow bands in a second stone |
| The station deck was one grey sheet, and its stairs were bare | Large tiles, a yellow guide path, station colours that climb with the steps |
| Walls met the ground in a clean line | Small grass at the foot, petals under what drops them |

## In Unity, commit fff20b3

- Heaviest view: 212,087 triangles of a budget of 250,000. The web build is 126 MB. Not measured on a phone.
- Walk through the map, 480 views: no whole face was missing in the 12 worst pictures (looked at). 48 views still differ (135 before).
  In those pictures it is faint shade: about 15 of 255 on the wall under the Mid deck, less on the ticket booth foot. The check still fails, and stays as strict.
- Fix with the next batch: lighter levels take the mean shade where two faces meet, so a step in shade there gets lost.
