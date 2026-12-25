# Character polish: start here

**Guide for all 12 heroes: `CHARACTER_GUIDE.md`.** Read it before any mesh, UV, texture or weight work. It is a living page: change it when a test or the user shows something better.

The work stops on 2026-12-23, at the user's request, to continue in the cloud. Nothing here is in the game yet.
Read in this order: this page, `HANDOFF.md` (exact state, checks, rules), `Docs/CHARACTER_POLISH_PLAN.md` (study, scores, plan).

## New instruction from the user, 2026-12-23

> fix the retopology of the characters. please, it should be quad with clean mesh, start with narda, maybe the triangles is what makes the animation complicated. aside from your own knowledge, do your own deep research and case study about best retopology for any instance including clothing and props to not destroy the model

What this means for the work:

1. **Research comes first.** A deep study with sources of good retopology for faces, hands, shoulders, hips, knees, skirts, capes, hair, shoes and hard props, plus case studies from shipped games. Mark what a studio says, what is visible and what is a guess. Study only, never copy.
2. **Narda is first**, then the other heroes. Body, clothing, hair, glasses, slingshot, pouch, stone and rope each get a clean quad mesh, with edge loops that follow the joints and the folds.
3. **The shape must not change.** Compare the new surface with the old one by distance and by outline from the same cameras. Keep the face, the Filipino design and the modest clothing. Work on copies.
4. **A new mesh needs more than new faces:** new UVs, textures baked again from the old model, new skin weights, and new LOD0 to LOD3. The skeleton stays the same, so the 87 clips stay usable. The skirt solver, `weights.py`, `paint.py` and `mesh.npz` depend on the old vertex order and must be made again.
5. **Order:** do this before the second round of clip fixes in `HANDOFF.md` section 4, because the skirt motion is solved against the old mesh. Keep the finished script changes (`loco.py`, `build.py`, `post.py`).
6. **Tell the user plainly:** a phone always draws triangles, and Unity splits quads on import. Clean quads help weights, bending and editing. They do not fix clip faults such as sliding feet, which come from the motion.
7. **Checks:** share of quads, no loose or doubled parts, no holes, loops at every joint, the extreme poses in the plan before and after, all clips on the five backgrounds, and the triangle limits in the plan.

Show the study and Narda's new mesh to the user before the other heroes start.

## Set up on Linux

1. Get the large files: `git lfs pull --include "SourceArt/CHARACTERS/**"`.
2. Link this folder and the repo to the paths the scripts use:
   `ln -s "$PWD/SourceArt/CHARACTERS" /opt/kalyeah-hero-study` and `ln -s "$PWD" /opt/maps4kalyeah`.
3. From characters4kalyeah, commit `6d77c2c7e2068b98594cc0d4e6185805f61ced41` (read only, sparse, never push), copy to `narda/src/`:
   - `characters/C01_Narda/exports/C01_Narda_Unity.fbx`
   - `characters/C01_Narda/source/` files `C01_Narda_Skill1_Piko.blend`, `C01_Narda_Skill2_PitikBulag.blend`, `C01_Narda_Ult_BatoPik.blend`
   - the four maps in `characters/C01_Narda/textures/`
4. From the same commit, copy the textures named `T_AmmoPouch_*` and `T_PikoStone_*` to `narda/proptex/`.
5. `m0.blend` is not here. `bash work/b.sh "narda/work/master.py"` makes it from `narda/src/`.
6. `bash work/b.sh "SCRIPT -- ARGS"` runs Blender jobs in order.

Paths in the scripts, the `opn` test in `n.py` and `work/b.sh` are already changed for Linux.

**Tested on Linux, 2026-12-23**, on a machine with 4 cores and no graphics card, using a full copy of the folder:
- Work: `master.py`, `imp.py`, `props.py`, `out.py`, `fin.py -- new` and `-- old` (still pose and backgrounds, clip rows not run), `fxprev.py`, `build.py` (3 clips), `post.py`, `ck.py`, `joinck.py`. The join numbers match `HANDOFF.md`. The exported motion differs by 0.00 cm.
- EEVEE and Workbench need a software driver first: `apt-get install -y libegl1 libgl1-mesa-dri libegl-mesa0 mesa-vulkan-drivers`. One 480 pixel EEVEE picture takes about 10 seconds. Cycles works without it.
- Set the process count in `X(8)` and `X(9)` to the number of cores.
- `joinp.py` uses DejaVuSans now. It has not run, because it needs all clip rows.
- Not run: `export.py`, `weights.py`, `paint.py`, `fxart.py`, the full `build.py`, the clip rows of `fin.py`.

The Narda retopology study and plan is in `narda/RETOPO_PLAN.md`.

All these originals are identical to the public files in characters4kalyeah (checked by hash). No pictures are published here: see `HANDOFF.md` section 11 before adding any.

## Heroes and tools

- `narda/`, `jumong/README.md`, `inggo/README.md`: one folder per hero.
- `shared/README.md`: tools and checks for all heroes.
- `skill/README.md`: the hero polish skill, text and scripts only.
- Models and textures of the polished heroes and props: characters4kalyeah, branch `character-polish`, the `polish` folders.
