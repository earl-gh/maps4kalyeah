# Kalyeah logo

An uppercase K made of three pieces. The middle piece is half of a slingshot: its handle and one fork arm. The upper stem and the leg complete the K. The idea and the drawing come from the user. **Not approved yet, and not in the game.**

The scripts build all of it from nothing. No picture, model or vector file of the logo lives in this public repo.

## Cardboard version

`cardboard.py` renders the exact K + Y as thick blocks on one thick sheet of corrugated cardboard. Run `python cardboard.py FOLDER OUT.png SIZE SAMPLES [yaw,pitch]`. The ground is transparent. **Not approved yet, and not in the game.**

- The half slingshot has the guava wood of the slingshot. The K parts have the rift berry, with deeper sides and a pale round edge, so the depth reads.
- The sheet is two flat papers with a wave of paper between them, all modelled. It has two folds and a torn corner that shows the wave.
- Logo and cardboard are one scene in front of one plain camera, 19 degrees to the right and 22 degrees below. The outline of the logo itself is not changed.

`cardboard_ball.py` shows the same cardboard on a preview sphere, as in a material library: flat paper with a faint print of the wave, and one torn place that shows the wave. Run `python cardboard_ball.py OUT.png SIZE SAMPLES`.

`logo_ball.py` lays the K + Y round that sphere, with the same guava wood and rift berry. It reaches a third further upright than across, so that the top and bottom ends run over the horizon. The pieces lie low and follow the curve everywhere, as continents on a globe. The camera is in the middle, close and low, so the ball looks huge. `SPIN` turns the globe round X, Y and Z: 6, -6 and -6 degrees. Every crack starts underneath the logo, is widest at its edge and gets thinner. None branches off or starts out of sight. The cracks are few and thin, they stop before they reach another piece, and their glow is deeper than the berry parts, so that the logo reads first. They are real openings, and the liquid of the rift berry glows inside. The logo is pressed a little into the ball. Run `python logo_ball.py FOLDER OUT.png SIZE SAMPLES`. **Not approved yet, and not in the game.**

`globe_flat.py` draws the same globe from the same angle in pure black and white, as SVG and PNG. The pieces of the logo are solid, the globe is drawn with the lines of the cardboard, and the cracks are cut out of those lines. Run `python globe_flat.py FOLDER`. **Not approved yet, and not in the game.**

## Variants of the K + Y

`variants.py` draws eight variants of the K below, white on black, for the user to choose from: sharp, sharp slanted, sharp wide, sharp tall, friendly, friendly slanted, round, round wide. A second set of eight, `creative`, changes how the strokes move: curve, bowl, round curve, jump, bolt, gem, zig, heavy. A third set, `blade`, cuts every end at the angle of the shoulder. Run `python variants.py FOLDER`. **None is approved yet, and none is in the game.**

- Three strokes only, no added symbols. Each variant has one stroke width and one gap.
- Each stroke comes from its middle line, so slant and size do not change its width.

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

## Exact version

`EXACT` in `outline.py` is the strict vertical K. `outline.py FOLDER` writes `logo_flat_exact.svg` and `logo_grid_exact.svg`. **Not approved yet, and not in the game.**

- One grid step is 20. The K is 25 steps wide and 36 tall, measured on the visible edge.
- Stem and handle 7 steps, both gaps 3 steps, outer corners 1 step, inner corner half a step.
- Arm and leg slant by 68 degrees, mirrored, and end on the same line. The shoulder rises by 22, square to the leg.
- Arm and leg are 135.8 wide, 3 percent thinner than the stem, because slanted strokes look heavier.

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

`coin.py` strikes the K + Y on an old coin, with sharp corners in place of round ones: `error` is an even coin with fourteen corners and a rim of one width (the name is from an earlier version that had the mistakes of a mint machine), `round` is an old round medallion, `cut` is an uneven coin that is cut by hand with straight edges. The sides of the coin cut the ends of the K + Y, so that letters and coin belong together, and the half slingshot stands a little higher than the two parts of the K, all in the same color. The style is painted and graphic, not a photo of old metal: low relief with the letters under the height of the rim, round shoulders, large clean planes, three clear values (light gold field, deep gold letters and rim, bright edge), no noise. Nothing is added to the coin. Run `python coin.py error OUT.png SIZE SAMPLES`, or `python coin.py flat FOLDER` for pure black and white. **Not approved yet, and not in the game.**

## Wordmark

`wordmark.py` draws KALYEAH in the manner of a hand painted jeepney route board. The letters are drawn in the script, not taken from a font: strokes slim in the middle and flare at the ends, letters fill the board, and the K has the half slingshot of the coin. `python wordmark.py flat FOLDER` writes pure black and white, `python wordmark.py board OUT.png WIDTH SAMPLES` renders a first test in Blender.

`wordmark_styles.py` paints eight manners with their own letters and colors: rekta, cut_in, boxy, squeezed, playbill, slant, split and arch. Run `python wordmark_styles.py FOLDER WIDTH`.

`wordmark_3d.py` renders the same eight as thick letters in Blender: round edges, a dark side color, light wear, and a board with painted bands or rays and a riveted steel trim. The camera sits far under the word and looks straight at the board, so every letter shows its underside. Style 8 (`arch`) sits on one thick sheet of corrugated cardboard, with one wave of paper between two flat papers. It has an exclamation mark. Every letter has its own drawing with the same stroke, so the small letters are as thick as the big ones. K and the mark are the biggest and the size falls in one smooth curve to the Y. All share one straight middle line, so the top edge and the lower edge both curve in toward the Y. `arch_up` is the same word on one arc that rises in the middle, with both edges curved the same way. `locked` uses that arc too: neighbors share slanted edges with one narrow gap between them, the cuts are straight, and the cardboard is darker so the letters stand out. KAL is white stone and YEAH! is yellow gold stone. The sides start in a slightly darker color of the text and blend into the glowing rift berry as they go deeper, near the cardboard. The folds of the berry reach up into the stone color, so the blend has no straight line. At some edges the paper is folded round the edge, and three strips of tape hold it. The background is transparent. Run `python wordmark_3d.py NAME OUT.png WIDTH SAMPLES`. **None is chosen or approved yet, and none is in the game.**

## Flat wordmark

`wordmark_flat.py` draws KALYEAH! as one ink with no depth: a rising arc, letters locked with one narrow gap, every stem the same width, and A and H on one shared stem. `clean` has straight cuts, `cut` has a few nicks and small holes. Run `python wordmark_flat.py FOLDER` for SVG and PNG. **Not chosen or approved yet, and not in the game.**

`lockup.py` draws the flat logo with no arc: the word on a straight line, the mark, and both together. The K has half of a slingshot inside and the Y is the whole one, with the same curve and a handle that drops below the line. The mark is the old coin with that K cut out, and the coin ends every stroke. Run `python lockup.py FOLDER`. **Not chosen or approved yet, and not in the game.**

## Lettering

`lettering.py` replaces the block letters. No font: each stroke is one drawn curve with its own swelling width. Heavy strokes share one waist width, the ends flare, the two A letters differ, and all letters sit the same distance apart. Y is the whole slingshot and its handle ends in a tail. Run `python lettering.py FOLDER`. **Not chosen or approved yet, and not in the game.**

## The set of four

`logo_set.py` is the earlier set. It looked too close to other games, so `tirador.py` replaces it. The mark is the K + Y: stem and leg of a K, with half of a slingshot between them. It is also the K of the word, and the Y of the word is the same half with its mirror. All letters stand on one flat line and end at one height. Strokes are thick and thin on purpose: a stem is three times a bar. The script writes four versions: primary (coin and word), secondary (word), simplified (no mark at the end, wider cuts), submark (K + Y alone). Run `python logo_set.py FOLDER`. **Not chosen or approved yet, and not in the game.**

## Slingshot letters

`tirador.py` is an earlier try. `system.py` replaces it. Thick strokes are wood with soft carved corners. Thin strokes are rubber: tied around the fork in K and Y, strung between the legs of A and H. K holds half of a slingshot, Y is the whole one. All letters stand on one flat line. The painted version adds the block shade of a jeepney sign. Run `python tirador.py FOLDER` for the one ink files. **Not chosen or approved yet, and not in the game.**

## Built from the K + Y

`system.py` is the lighter version, and `block.py` builds on it. The word uses only what the K + Y mark has: one stem, one curve, one cut, and the angles of 10 and 68 degrees. K holds half of a slingshot, Y is the whole one, H and the last mark repeat the cut. No shade, no texture, no extra parts. Files: word, stacked, simple, mark. Run `python system.py FOLDER`. **Not chosen or approved yet, and not in the game.**

## The heavy block

`block.py` is the version before `street.py`. The word is one heavy mass, and the cut of the K + Y draws every letter. L, Y and E lock together: one cut runs round both arms of the slingshot. Files: word, stacked, small with wider cuts, mark. Run `python block.py FOLDER`. **Not chosen or approved yet, and not in the game.**

## Slingshot and street

`street.py` is the current logo. K keeps a straight back, and a thin cut runs round a whole slingshot inside it, so the mark has three pieces: slingshot, back, leg. Y is the slingshot again, and H has the same round fork. The two openings of A are the lane marks of a street: near one wide, far one thin. L and E follow the arms of the Y. Files: word, stacked, small with wider cuts, mark. Run `python street.py FOLDER`. **Not chosen or approved yet, and not in the game.**
