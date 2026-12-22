# BRANCH V10, phase 1 greybox

`branch_layout_spec_v3.json` is the only source of truth. Everything else is built from it.
Units are metres: x east, z north, y up. The hero is 1.30 m tall.

Run from this folder, in this order:

| Step | Command |
| --- | --- |
| Tests | `python -m unittest discover -s tests` |
| Rules | `python validate_layout.py --json review/rules_v10.json` (add `--old` for the V9 map) |
| Bots | `python simulate_bots.py --rounds 1500 --json review/bots.json` |
| Greybox | `blender -b --factory-startup -P build_greybox.py` |
| Key views | `blender -b build/greybox.blend -P render_views.py` |
| Other cameras | add `-- --cams shoulder,ads,skill,ultimate --size 640x360 --out build/cams`, then `-- --cams hip --left --size 640x360 --out build/cams` |
| Sheets | `python render_minimap.py`, `python render_sheets.py`, `python render_camera_sheet.py` |
| Walk page | `python build_web.py`, then `python -m http.server --directory web` |

Needs Python with numpy, scipy and Pillow, and Blender 5.3. `build/` and the packed web data are not committed.

## Limits

- Bots compare plays with each other. They do not measure real balance.
- Widths have a 0.1 m tolerance (the grid is 0.1 m) and the longest sightline has 0.5 m.
- The walk page allows a 0.88 m jump, so a player can stand on the 0.85 m rails.

## Phase 2: the finished corner (`corner/`)
Imprenta passage, A Site entrance and fountain, built over the greybox. Current stage: grey sculpt, no final materials.

- `material_cards.json`: locked materials. `kit.py` stops the build when a piece uses a material that is not on its card.
- `sh corner/draft.sh key` or `close`: build, render one set of views, join them in `build/corner/sheet.jpg`. Add a size and `keep` to skip the build.
- `blender -b build/corner.blend --python-exit-code 1 -P corner/check_footprint.py`: proves that new detail stays out of the approved walking space.
- `python corner/paint_textures.py`: paints the tileable textures into `Assets/_Project/Maps/BRANCH_V10/Textures`.
- `corner/looks.json`: one look file, read by Blender (`corner/look.py`) and by Unity (`BranchV10Corner.cs`).
- `blender -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py`: writes the corner, its surroundings and the approved collision shape as FBX.
- Unity runs on GitHub (`.github/workflows/v10-corner.yml`): each push assembles the test scene, bakes the light, checks the cameras and takes pictures. Put `[build]` in the commit message to also make the Android and web builds.
- Pictures: `review/corner_grey/`, `review/corner_painted/`.

Materials wait for the Unity licence test (`.github/workflows/unity-licence-test.yml`), as the plan requires.
