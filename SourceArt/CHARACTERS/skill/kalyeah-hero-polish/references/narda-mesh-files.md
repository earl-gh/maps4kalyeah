# Narda v45, new mesh

The look waits for the approval of the user. Not in the game. The Unity code, the FBX files and the lower detail levels still hold v42.

## Order

1. `arm.py`, `cut.py`, `handlow.py`, `hand.py`: a free (CC0) MakeHuman child arm, fitted to her joints, then an all quad arm and hand with loops at every joint.
2. `pair.py`: finds the quads of the artist again in the old triangles. `qk.py`, `wire.py`, `sl.py`: ring tools, wire pictures, true girths.
3. `legs.py`: hips, thighs, knees, calves and ankles from closed rings, sized by real children. The black shorts are thin cloth with a hem.
4. `skirt.py`: 76 columns, every row closed, with a hem that has thickness.
5. `head.py`: her own face, with new rings around the eyes and the mouth, true eyeballs, and lids that close for a blink.
6. `go2.sh`: `base.py` puts the parts together with bone weights (`vis.py` takes out what nobody can see), `cuts.py` sets the seams, `uv.py` (Blender) lays the pieces flat, `pack.py` fits them close together, `uvq.py` measures the sheet.
7. `go3.sh`: `ras.py`, `near.py`, `dens.py`, `paint.py`, `wr.py` paint the sheet and the creases. `pouch.py`, `bend.py`, `nk43.py` make the pouch, the joint shapes and the data file.
8. `lab.py`, then `../ready/colfit.py` and `../ready/hip.py`: point lists, leg spheres, and the lap shape.

## Numbers

| What | v43 | v44 | Target |
|---|---|---|---|
| Triangles | 15,000 | 14,986 | 15,000 |
| Quads | 79% | 97% | 90% |
| Surface on closed rings: arms, legs, skirt | 99.9%, 11%, 9% | 99.9%, 80%, 100% | 95% for arms and legs |
| Closed rings around each eye and the mouth | 0 | 5 and 5 | 3 |
| Pieces on the sheet | 644 | 55 and 3 boxes | 60 |
| Sheet used | | 69% | 75% |
| Mean stretch | | 1.20 | 1.20 |
| Pictures with a leg deeper than 1 cm in the cloth | not measured | 0% with the full lap shape, about 10% with the 60% that is used. These lie hidden in the folds | 0% |
| Views where the upper leg shows, 8 sides, 11 moves | not measured | about 1%, the knee under a raised hem in crouch and slide | |

The legs reach 80 percent because her own feet stay as they are. The hair has the most stretch (1.37).

## The lap

When a knee comes up, a real thigh flattens and tucks under the waist. `Fix_Hip` does the same: `depth.js` measures how far each point stands out of the cloth, `hip.py` turns that into one shape for each hip. The film uses 60 percent of it (`lap` in `narda.js`), the smallest amount that keeps the leg out of sight.

The mesh, texture and data files of Narda stay out of this public repo.

## v45: glasses, cotton shirt, pouch, skirt contact

The user asks for four changes after v44.

| Part | Change |
|---|---|
| Glasses | Frame 1.3 mm thick instead of 3, lens 2.4 cm high instead of 3.2. The frame is metal with a small light room as reflection. Two real lenses (12 triangles, own see-through material): nearly clear, brighter at a flat angle, with window lights that move when the head turns |
| Shirt | `base.py` lets the cloth out by 1.4 cm on average and 3.1 cm at most: it puffs over the rope, the hem and the sleeves are wide, the sleeves are 2 cm longer. `wr.py` draws fewer, wider and softer folds, and a thick stitched hem |
| Pouch | At the front right of the waist (46 degrees from the front), 14 percent smaller. The rope follows the looser shirt. The right arm steers round the pouch |
| Skirt | The front cloth floats because its ring keeps a wide gap over the knee and cannot come closer without letting the leg through. Now the ring sits close, and `drape()` in `narda.js` moves every cloth point that would be inside a leg outward until it lies on the leg. The cloth lies on the thigh and falls from the knee |
| Nose and mouth corners | The rough old paint round the nostrils is painted new by rule |

`drape()` needs only the leg spheres and the cloth's outward line, so a vertex shader can do it. Unity does not have it yet.

Triangles, v45: 16,720 for the body, the old limit of 15,000 is gone. Hands, wrist, front strands and glasses cost it. Hand scripts: `hsdf.py` (shape), `hpose.py` (hinges, limits, swelling), `hand45.py` (mesh), `fist45.py`, `thumbsolve.py`, `gripsolve.py` (poses on the real skin), `haudit.py`, `gaps.py`, `void.py` (checks), `poses.json` (result). `hairsub.py` rounds the front strands.

Triangles, v44: 14,986 for the body and 12 for the lenses. `hp.js` measures the hands against the pouch, `air.js` the gap between cloth and leg.

## The new slingshot in her hand

The model comes from the branch `claude/slingshot-polish`, folder `SourceArt/CHARACTERS/slingshot`. Put that folder in `../tir/SourceArt/CHARACTERS/`, make `../tirout`, then run `sling_build.py`, `gripsolve.py`, `nk43.py`. `gripsolve.py` closes the hand on the real wood: every pad within 1.5 mm, 1 skin point deeper than 1 mm (1.8 mm). It never cuts skirt, leg, body or head in the 11 clips. The bands do not move yet, because no skill is made yet: bone `sling_pouch` and shape `Pull` come with the shooting.

## After v45: new shirt, rope, hair and texture

- `tee.py` cuts and hangs the shirt. `rope.py` ties the waist rope on the cloth. `locks.py` and `strands.py` make the hair and its sheet.
- `mats.py` is the second paint pass, called by `paint.py`: plaid from the threads, sewn shirt, skin zones, clean feet and slippers, roughness for each material.
- `wr.py` also writes `ro.png`, the roughness map. `nk43.py` adds the rolled collar.
- In `../ready/`: `cloth.js` measures the run time cloth, `jb.js` its jolts.
- `base.py` also shapes the torso under the shirt and the wrist knob. `locks.py` adds the short hair at the nape.
- `../ready/chain.js` with `sumc.py` audits the joints from the wrist to the torso.
- Triangles now: 16,700 for the body, about 39,400 with hair and all items. There is no limit.
- Mesh, texture and data files of Narda stay out of this repo.
