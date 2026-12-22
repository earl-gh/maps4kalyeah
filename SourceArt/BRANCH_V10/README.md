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
