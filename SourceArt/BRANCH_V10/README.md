# BRANCH V10, phase 1 greybox

`branch_layout_spec_v3.json` is the only source of truth. Everything else is built from it.
Units are metres: x east, z north, y up. The hero is 1.30 m tall.

Run from this folder, in this order:

| Step | Command |
| --- | --- |
| Tests | `python -m unittest discover -s tests` |
| Rules | `python validate_layout.py --json review/rules_v10.json` (add `--old` for the V9 map) |
| Bots | `python simulate_bots.py --rounds 24000 --json review/bots.json` |
| Greybox | `blender -b --factory-startup -P build_greybox.py` |
| Key views | `blender -b build/greybox.blend -P render_views.py` |
| Other cameras | add `-- --cams shoulder,ads,skill,ultimate --size 640x360 --out build/cams`, then `-- --cams hip --left --size 640x360 --out build/cams` |
| Sheets | `python render_minimap.py`, `python render_sheets.py`, `python render_camera_sheet.py` |
| Walk page | `python build_web.py`, then `python -m http.server --directory web` |

Needs Python with numpy, scipy and Pillow, and Blender 5.3 (on Linux the official `bpy==5.3.1` package gives the same results through a small wrapper). `SIDE=1 bash corner/gate.sh` runs the checks side by side. `build/` and the packed web data are not committed.

## Limits

- Bots compare plays with each other. They do not measure real balance.
- Widths have a 0.1 m tolerance (the grid is 0.1 m) and the longest sightline has 0.5 m.
- The walk page allows a 0.88 m jump, so a player can stand on the 0.85 m rails.

## Phase 2: the finished corner (`corner/`)
Imprenta passage, A Site entrance and fountain, built over the greybox. Current stage: painted, lit and running in Unity, waiting for Review 2.

- `material_cards.json`: locked materials. `kit.py` stops the build when a piece uses a material that is not on its card.
- `sh corner/draft.sh key` or `close`: build, render one set of views, join them in `build/corner/sheet.jpg`. Add a size and `keep` to skip the build.
- `blender -b build/corner.blend --python-exit-code 1 -P corner/check_footprint.py`: proves that new detail stays out of the approved walking space.
- `python corner/atelier.py` (add `--only granite,bark` for a few): paints the tileable surfaces and the leaves into `Assets/_Project/Maps/BRANCH_V10/Textures`.
- `corner/street.py`: tram, track and buffer stop, earth, trees, posts with cables, lamps, carts and stalls. `corner/sign_layouts.py`: one composition per business.
- The seam between the years: `BranchTimeSeam.cs` feeds `BranchApplyEra` in `BranchCommon.hlsl`. World x decides the mood: warm with a slight vignette in 1896, neutral in 2026, without blur or fog. Heroes are never tinted.
- Signs take two passes: the build writes the sizes it needs to `build/sign_sizes.json`, `python corner/sign_art.py` paints them on two sheets, then build again. `tests/test_signs.py` fails if a sign has no painting.
- `python corner/assign_variants.py`: gives each building its painted variant, after a build.
- `corner/looks.json`: one look file, read by Blender (`corner/look.py`) and by Unity (`BranchV10Corner.cs`).
- `blender -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py`: writes the corner, its surroundings and the approved collision shape as FBX.
- Unity runs on GitHub (`.github/workflows/v10-corner.yml`): each push assembles the test scene, bakes the light, checks the cameras and takes pictures. Put `[build]` in the commit message to also make the web build, which is played by touch on a phone. Android is made only with `[android]`.
- Pictures: `review/corner_grey/`, `review/corner_painted/`.

