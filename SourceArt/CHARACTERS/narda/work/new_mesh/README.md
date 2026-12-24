# Narda, new mesh. Work in progress

Not finished, not approved, not in the game. The last finished version is v42 in `../ready/`.

## What the scripts do

1. `arm.py`, `cut.py`, `handlow.py`, `hand.py`: a free (CC0) MakeHuman child arm, fitted to her joints, then an all quad arm and hand with loops at every joint.
2. `leg.py`: calves, knees and ankles with the form of a real child leg.
3. `base.py`: puts all parts together with clean bone weights, narrow silver glasses, a rope necklace with one stone, new soles, and hair that stands off the shirt.
4. `uv.py` (Blender), `ras.py`, `near.py 0` to `3`, `dens.py`, `paint.py`, `wr.py`: 15,000 triangles, 79 percent quads, clean UV sheet, plain shirt, shorter black shorts, crease maps. `all.sh` runs these up to `paint.py`.
5. `pouch.py`: a closed cloth pouch on the waist rope.
6. `bend.py`, `nk43.py`: joint shapes, and the data file for the motion code.

`../ready/gripfit.js` finds the finger angles that close round the slingshot handle.

## Still open

- The leg still cuts the skirt in 14 percent of the checked pictures, most in the crouch. A knee shows for a moment in the idle jump.
- The right hand touches the skirt in 7 percent of the crouch pictures.
- Some hair points go under the collar in the run (about 9 of 683 on average).
- The creases on the back look too regular in idle.
- `unity/`, `ready.py`, the FBX files and the C# test still hold v42.

The mesh, texture and data files of Narda stay out of this public repo.
