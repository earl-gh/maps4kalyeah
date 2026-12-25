# Berry

The fruit of the berry bush. A soft, slightly sagging berry with a very thin glass skin. Inside there is only strong cyan light: a thick, dense glowing liquid with a bright pool low in the middle, and heavy currents that wind round it and drift. The skin has a few little cracks that run like the rift cracks. No light, particle or veil lies outside the outline.

The user asked for: a normal berry with no effects outside, alive and glowing inside, little cracks like the rift, soft, skin like very thin glass, very glowing cyan inside, magical, no violet, no darkness, cracks that do not make the skin look thick, no seeds, nothing like a universe, an inside like a liquid that does not clash with the cracks, a liquid that is thicker, denser and easy to see, a rounder body, larger and wider leaves. **The user approved this look as the default. It replaces the stone ammo completely. Not in the game yet.**

The scripts build all of it from nothing. No picture or model file lives in this public repo.

## Run

Needs Python with numpy, scipy, numba, Pillow and bpy 5.3, plus Node with Playwright and ffmpeg for pictures. `FOLDER` is any folder outside the repo.

| Script | Does |
|---|---|
| `shape.py` | The shape, the cracks, near and far version. Prints size and counts |
| `sheet.py FOLDER 1024` | Paint: `berry_c`, `berry_n`, `berry_e`, and the inside as a small cube `berry_i` |
| `pack.py FOLDER` | Mesh for the pictures. Run it before the next ones |
| `berry.frag` | The look, as a phone class shader (GLES 3). A draft for a Unity shader |
| `shot.js`, `film.py FOLDER` | Pictures and one slow turn, drawn with `berry.frag` |
| `export.py FOLDER` | `SM_Berry.fbx`, near and far. Reads it back and compares |
| `check.py FOLDER` | Back faces from 26 views, once with 12 faces left out on purpose, and the share of violet |

## Frame and anchor points

Centimeters. Zero is the middle of the body, **Z goes up along the stem**, -Y is the front with the largest crack. The FBX is in meters.

| Point | X, Y, Z |
|---|---|
| Middle of the body | 0, 0, 0 |
| Stem leaves the berry | 0, 0, 1.05 |
| End of the stem, where it hangs on the bush | 0.245, -0.03, 1.85 |
| Stem direction at the end | 0.59, 0, 0.81 |
| Flower end, lowest point | 0, 0, -1.18 |

- Body 2.52 by 2.56 wide, 2.30 tall. With the stem 3.08 tall. The berries that shape the pouch cloth are 2.3 to 2.7 wide.
- Grip hint: thumb and one or two fingers on the widest part, Z -0.3 to 0.2, about 2.5 apart. The leaves start above Z 0.7, so fingers do not touch them. Or thumb and finger on the stem, 0.15 thick.

## Budget

| Version | Triangles | Points on the graphics chip |
|---|---|---|
| Near | 10,376 | 5,356 |
| Far | 992 | 561 |

- All faces are quads before the cut to triangles. The columns follow the cracks.
- One material, opaque, one pass, five texture reads: three from the sheet, two from the cube. No transparency.
- Three 1024 pictures and a cube of 6 by 256. With ASTC 6x6 and mip levels this is about 2.1 MB, calculated, not measured.
- The top disc has 127 texture pixels for each cm. The widest crack is 0.083, the thinnest end 0.016, about 2 pixels at 1024. At 512 it falls to 1, under the 1.5 pixel rule, so 512 suits the far version only.
- At 1080 lines and a 60 degree view the body is about 24 pixels wide at 1 m, 12 at 2 m and 6 at 4 m. There it reads as a bright cyan dot with a green top. The cracks show from about 1 m and closer.

## How the inside works

The surface is opaque. For each pixel the shader bends the look into the berry and finds where it meets two shells inside, then reads the liquid there. The upper layer bends the lower one, the way the liquid under the bridge does. The two layers shift against each other when the berry turns, so the inside has depth. The bright heart is plain math: how close the look passes the middle. The two layers drift slowly and the light breathes by 10 percent with the rhythm of the rift, about one breath in 3 seconds.

For Unity: the shader works in object space, so view and light go into object space first. The alpha of `berry_c` and `berry_e` is data: turn "Alpha is Transparency" off, or the light in the cracks gets lost when the picture is made smaller. `berry_n` and all alpha channels are linear, the colors are sRGB. The window that mirrors in the skin is drawn by the shader and follows the main light.

## Why the skin looks thin

The first version had a groove 0.06 deep with a dark band beside it, and that read as a thick wall. Now a crack is only 0.011 deep, a third narrower, with no dark band and only a faint clear hairline at the edge. Light leaks out of it. Keep it so: a dark line or a second outline makes the film look thick again.

The liquid looks thick because each current has light on its upper side and a deeper cyan on its lower side. This is paint in the cube, so it adds no cost. The currents stay wider and softer than the cracks.

## Study

[S] the page says it. [V] seen in a picture. [M] measured here. [G] guess.

**Cracks**
- V10 rift cracks: a star that starts at a heart, legs that bend left and right, uneven width by 1.25 and 0.8, a thin end at 12 percent, forks at 0.55 of the width, a torn lip. [M, read in `bridge.py` of the map]
- Cherries split at the stem bowl, at the flower end and on the cheek. [S, extract] [Frontiers](https://www.frontiersin.org/articles/10.3389/fsufs.2025.1534778/full), [Oregon State](https://extension.oregonstate.edu/catalog/pub/em-9227-understanding-preventing-sweet-cherry-fruit-cracking) So the stem bowl is the heart of the star here, and one small crack sits at the cheek and one at the flower end.
- Splits are long wounds, shallow in the skin or deep into the flesh. [S, extract] [paper](https://core.ac.uk/download/301294329.pdf) Rain makes ripe berries swell until the skin gives. [S, extract] [USDA](https://www.ars.usda.gov/news-events/news/research-news/2011/factors-in-berry-splitting-in-blueberries-examined/)

**Skin and light**
- Fruit skin scatters light more than the flesh. [S, extract] [apple study](https://strathprints.strath.ac.uk/id/eprint/13725) The user wants glass, so the skin here is clearer than real skin.
- Green grapes: clear body, crisp highlight, light gathers on the far side. [V] [Shine Muscat scan](https://sketchfab.com/3d-models/none-af514ae1105f4aa5b0496a79e42a0fee)
- Cherry: a soft bowl at the stem, a stem that gets wider at its end. [V] [Bing cherry scan](https://sketchfab.com/3d-models/none-450fb6a057fd4ce4a416c714a5676fdf)

**VALORANT, habits only**
- The makers call the orb of Sage "a gem-like power-source" and use parallax "to make it look like there's a flowing, floating, cloudy core inside". [S] [Riot](https://playvalorant.com/en-us/news/dev/artists-engineers-and-the-tech-behind-spline/) The page gives no colors. Only the idea of depth is used here, no shape, symbol or picture.

**The old berry**, `SH_Env_RiftBerry_V7`, judged from its shader text only: the light sits on the rim, so it looks like a glow round the berry and not in it. The body is one flat magenta. It has no cracks and no depth.

Chosen here and not asked by the user: the green stem and five leaves, the brown flower scar, the place and number of cracks, the slow drift.

The berry has no pattern, so it borrows none from an indigenous people.

## Not done

- Not tested in Unity or on a phone. The pictures come from the shader in a browser without a graphics chip.
- No Unity shader yet. `berry.frag` is the draft.
- Not in a hand and not on a bush.
- 1 back face pixel stays in 26 near views, 0 in the far ones, against 1,607 with 12 faces missing.
- A crack in front of the bright heart is hard to see, because both are almost white. This shows at the flower end, and at the front crack when you look down from above.
- No photo of a split berry was open from here, only text. The shape of the torn edge is a guess. [G]
