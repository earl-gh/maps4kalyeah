# Tirador: the slingshot model

Freshly cut guava branch, black inner tube strips, red leather patch. The user asked for this look: improvised, not a thick polished toy, not so thin that it snaps, painted in a VALORANT-like way. Not approved for the game yet.

The scripts build all of it from nothing. No picture or model file lives in this public repo.

## Run

Needs Python with numpy, scipy, Pillow and bpy 5.2.

| Script | Does |
|---|---|
| `shape.py` | The shape. Prints size and triangle count |
| `sheet.py OUT.png 1024` | UV sheet, paint, and the soft relief `OUT_n.png` |
| `rig.py` | Pouch bone and Pull shape, with checks: straight bands, wood does not move, strength, grip thickness |
| `export.py FOLDER` | `slingshot.npz`, `SM_Tirador.fbx`, two pictures. Reads the FBX back and compares |
| `holes.py` | Looks for back faces from 48 views. `holes.py plant` removes six faces on purpose and must find them |
| `show.py`, `film.py` | Pictures and film frames on gray |

## Frame and anchor points

Centimeters. X goes across the fork, **+Y looks to the shooter**, Z goes up the handle. This is the same place and direction as the old model: `p_sling_co` times 149.68, turned into its own axes from the handle and the two ties. The FBX is in meters.

| Point | X, Y, Z |
|---|---|
| Grip center | -0.06, -0.09, 1.11 |
| Grip direction, up | -0.071, 0.008, 0.997 |
| Tie of the band, +X arm | 6.72, 2.54, 17.23 |
| Tie of the band, -X arm | -7.20, 2.50, 16.05 |
| Tip, +X arm | 7.15, 1.10, 19.20 |
| Tip, -X arm | -7.50, 1.15, 17.90 |
| Pouch center at rest | -0.35, 4.35, 8.10 |
| Pouch center, reference pull | 0, 42, 15 |

Pouch frame: X along the patch, Z its height, -Y to the target. The stone sits on the -Y side, center 1.05 in front of the pouch center.

## What changes for the hand

- **The grip is thinner: 2.4 to 2.6 thick.** The old model is 3.6 to 4.6 thick, and the hand solver uses 2.84. So the finger angles need a new fit, `gripfit.js` with radius 1.2.
- The grip zone from Z -3 to 5 has no knot. It is round within 0.2 at the lowest end and within 0.07 above that.
- The bottom sits at Z -4.3, the old one at -2.7. The top sits at 19.2, the old one at 18.7.

## Moving it

- Bones: `sling_root` and `sling_pouch`. The draw hand holds `sling_pouch`.
- Shape `Pull`: 0 at rest, 1 when the bands are tight. Bring it to 1 in the first third of the draw. It makes the bands straight and thin and closes the patch round the stone.
- At the reference pull the bones and the shape give the exact pulled model (0.0 difference). For another direction the bands stay close to straight; test it with the real draw hand.
- Bands: 10.7 and 10.4 at rest, 36.4 at the reference pull, 3.4 to 3.5 times longer.

## Budget

2,666 triangles, before 3,496. All quads before the cut to triangles. The wood has 16 sides, because the user looks at the tips in close-ups. This is the version for the own hero and the hero menu. The guide asks 700 to 1,200 for items on a normal hero, so other players need a lighter version.

UV: 25 islands, 80 percent used, 46 texture pixels for each cm at 1024. Twin parts share a place. The narrowest painted edge is 0.045 wide, about 2 pixels at 1024. At 512 it falls under the 1.5 pixel rule, so 1024 is the size to use.

## Study

[S] the page says it. [V] seen in a picture. [M] measured here. [G] guess.

**Guava**
- Bark thin, smooth, copper colored, flakes off over a greenish layer. [S, read in a search extract] [Kew](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:600841-1/general-information), [NTBG](https://ntbg.org/database/plants/detail/Psidium-guajava)
- A scan of a guava trunk shows tan to copper skin, sage patches, cream where a flake just fell, crisp flat edges. [V] [Sketchfab](https://sketchfab.com/3d-models/none-a85c601e909f47d0af58a88935557c5a)
- The thin green ring at a fresh cut, and the exact cream of the wood: general knowledge of green wood, no guava photo found. [G]
- Young twigs are green, so the cut twig stubs are greener. [S, extract] same pages

**Tirador**
- A Cebuano page describes a guava fork, rubber, string and a piece of old shoe leather for the stone. [S, extract] [Bisdak Words](https://bisdakwords.com/tirador/)
- Bands lie in a loop round the arm just under the tip and are tied; at the patch the band goes through a hole and is tied back on itself. [V] [child's slingshot](https://sketchfab.com/3d-models/a-soviet-kids-slingshot-1c455496136f451bb885fff00bcf0020), [gulti](https://sketchfab.com/3d-models/slingshot-gulti-1872655839d74dc0ac2a656db63177cf), [estilingue](https://sketchfab.com/3d-models/estilingue-d22c59aa719a4b58833ba6a5dcdc0fc7)
- No photo of a real Filipino tirador was open from here. Wikimedia is blocked in this environment.

**Strength**
- 45 N on each band gives 3.3 and 4.2 MPa in the arms and 8.2 MPa in the handle. [M] The 45 N is a high guess for a child. [G]
- Green Douglas fir breaks at 7,700 psi, about 53 MPa. [S, extract] [Oklahoma State](https://extension.okstate.edu/fact-sheets/strength-properties-of-wood-for-practical-applications) No number for green guava found.

**VALORANT, habits only**
- One clear visual marker for each weapon, readable in first and third person. [S] [Riot](https://playvalorant.com/en-us/news/dev/how-the-valorant-arsenal-was-built/) Ours: the uneven fork, black loops, red patch.
- Official pictures of a weapon with wood, black metal and red parts: two or three close values in flat planes along the length, quiet middle, thin light edge, no soft noise. [V]
- An outside artist who aims at this style: color changes stay in one range, never pure black or white. [S] [80.lv](https://80.lv/articles/creating-sova-from-valorant-with-blender-zbrush-marvelous-designer)

## Not done

- Not in Narda's hand yet. The Narda work fits it.
- Not tested in Unity or on a phone.
- No lighter versions for other players yet.
