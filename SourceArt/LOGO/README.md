# Kalyeah logo

An uppercase K that is also a loaded slingshot. The stem and the arm are the two prongs of the fork, and a round rift berry sits ready between them. With the berry as a head, the same shape shows a child with both arms up. The middle piece is half of the slingshot: its handle and one fork arm. The idea and the drawing come from the user; the round berry and the steeper shoulder are a proposal. **Not approved yet, and not in the game.**

The scripts build all of it from nothing. No picture, model or vector file of the logo lives in this public repo.

## Run

Needs Python with numpy, scipy, numba, shapely and bpy 5.3. `FOLDER` is any folder outside the repo.

| Script | Does |
|---|---|
| `outline.py FOLDER` | `logo_flat.svg`, `logo_small.svg`, and `logo_grid.svg` with the grid and the guides. Prints gaps and balance |
| `solid.py` | The solid pieces. Prints their size |
| `render.py FOLDER A`, the same with `B`, `C`, `berry` | The paint of each piece. All can run at the same time |
| `render.py FOLDER OUT.png SIZE SAMPLES yaw,pitch` | The render on a transparent ground. `0,0` is the front, `-28,12` the angled view, `0,0,wood` has wood on all pieces but the round berry |
| `broken.py FOLDER OUT.png SIZE SAMPLES` | The K broken open in the wood |
| `final.py FOLDER` | The five final pictures |

`DRAFT=1` makes the paint at half size. The paint stays in `FOLDER`: delete it there after a change. `wood.py`, `liquid.py` and `berry.osl` hold the look.

## Shape

- One grid step is 20 units. The logo is 36 steps tall and 27 wide.
- Only straight lines and circle arcs. The three large arcs share one center.
- Every upright stroke is 140 wide. The arm and the leg are 135.8, 3 percent thinner, because a slanted stroke of the same width looks heavier.
- One family of angles: arm and leg slant by 68 degrees, mirrored, and the shoulder rises by 22, square to the leg.
- Every gap is 60. The berry keeps 44 to both prongs, because a round shape looks further away. Every outer corner has a radius of 17.
- `logo_small.svg` is for 32 pixels and less: wider gaps and a smaller berry.
- The drawing leans to the right, its leg gets wider to the bottom, and its top pieces end at two heights. The user asked for an upright, balanced K with one stroke thickness, so all three are gone.

## The five pictures

1. Slingshot piece in wood, stem and leg as berry, cream ground.
2. The whole ground is wood. The K is broken open in it and shows the berry inside.
3. White on black.
4. Black on white.
5. The K in wood, only the round berry glows, cream ground.

## Look

- Slingshot piece: the guava branch of `SourceArt/CHARACTERS/slingshot`, on the branch `claude/slingshot-polish`. Same colors, flakes, knots, slits and fresh cuts, painted new for this shape. No rubber and no red patch.
- Stem and leg: the berry without its cracks, as the user asked, from the look in `SourceArt/CHARACTERS/berry`. `berry.osl` follows `berry.frag`. Other objects do not see the light of the liquid, so nothing glows outside the outline.
- Broken wood: the edge stays straight along the grain and splinters across it. Fresh cream wood shows where the bark jumped off, and short dark splits follow the grain. Shape, stroke and gaps are those of the flat logo.

The bpy package has no `oslquery`, so `render.py` writes the values into the shader text and compiles it. Blender prints an error about `oslquery`; the render is correct.
