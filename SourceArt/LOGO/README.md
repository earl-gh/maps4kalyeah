# Kalyeah logo

An uppercase K made of three pieces. The middle piece is half of a slingshot: its handle and one fork arm. The upper stem and the leg complete the K. The idea and the drawing come from the user. **Not approved yet, and not in the game.**

The scripts build all of it from nothing. No picture, model or vector file of the logo lives in this public repo.

## New concept: the tsinelas mark

`mark.py` draws one compact symbol: a tsinelas (slipper) seen from above, toe down. Its strap is a Y, the letter that kalye and yeah share. The same strap is the fork of a slingshot, and a person with both arms up. It replaces the K below if the user approves it. **Not approved yet, and not in the game.** Run `python mark.py FOLDER`.

- 690 tall, 364 wide, mirrored on the middle line. Straight lines and circle arcs only, each arc touches the next.
- The strap is 66 wide everywhere. The sole beside its arms is 22 wide.
- Flat colors only: the sole in ink, the strap open or in the cyan of the rift berry.

## Run

Needs Python with numpy, scipy, numba, shapely and bpy 5.3. `FOLDER` is any folder outside the repo.

| Script | Does |
|---|---|
| `outline.py FOLDER` | `logo_flat.svg`, and `logo_grid.svg` with the grid and the guides. Prints gaps and balance |
| `solid.py` | The solid pieces. Prints their size |
| `render.py FOLDER A`, the same with `B`, `C`, `berry` | The paint of each piece. All can run at the same time |
| `render.py FOLDER OUT.png SIZE SAMPLES yaw,pitch` | The render on a transparent ground. `0,0` is the front, `-28,12` the angled view, `0,0,wood` has wood on all pieces |
| `broken.py FOLDER OUT.png SIZE SAMPLES` | The K broken open in the wood |
| `final.py FOLDER` | The four final pictures |

`DRAFT=1` makes the paint at half size. The paint stays in `FOLDER`: delete it there after a change. `wood.py`, `liquid.py` and `berry.osl` hold the look.

## Shape

- One grid step is 20 units. The logo is 36 steps tall and 25 wide.
- Only straight lines and circle arcs. The three large arcs share one center.
- Every upright stroke is 140 wide. The arm and the leg are 135.8, 3 percent thinner, because a slanted stroke of the same width looks heavier.
- The arm and the leg slant by the same 68 degrees, mirrored. The leg reaches one step further than the arm, so the K stands firmly.
- Every gap is 60. Every outer corner has a radius of 17.
- The drawing leans about 6 degrees to the right, its leg gets wider to the bottom, and its top pieces end at two heights. The user asked for an upright, balanced K with one stroke thickness, so all three are gone.

## The four pictures

1. Slingshot piece in wood, stem and leg as berry, cream ground.
2. The whole ground is wood. The K is broken open in it and shows the berry inside.
3. White on black.
4. Black on white.

## Look

- Slingshot piece: the guava branch of `SourceArt/CHARACTERS/slingshot`, on the branch `claude/slingshot-polish`. Same colors, flakes, knots, slits and fresh cuts, painted new for this shape. No rubber and no red patch.
- Stem and leg: the berry without its cracks, as the user asked, from the look in `SourceArt/CHARACTERS/berry`. `berry.osl` follows `berry.frag`. Other objects do not see the light of the liquid, so nothing glows outside the outline.
- Broken wood: the edge stays straight along the grain and splinters across it. Fresh cream wood shows where the bark jumped off, and short dark splits follow the grain. Shape, stroke and gaps are those of the flat logo.

The bpy package has no `oslquery`, so `render.py` writes the values into the shader text and compiles it. Blender prints an error about `oslquery`; the render is correct.
