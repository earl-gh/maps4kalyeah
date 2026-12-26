# Inggo (C03_Inggo): polish scripts

- `work/`: the scripts that clean, fit, paint, check and film Inggo. `num.json` holds his numbers. A script that is the same as in `../jumong/work` is not here again.
- Order: `headi.py`, `fit.py`, `upper.py`, `clothi.py`, `hairlocks.py`, `gog.py`, `scalp.py`, then the gate `meshq.py`, then `goi.sh` (put together, textures, page, crunch between the eyes). `slip.py` makes the slippers and runs inside `asmi.py`.
- `ck.sh` runs all checks, four at a time.
- Shared movement code: `../narda/work/pose_dummy/play/core.js` and `../narda/work/ready/narda.js`. His own part is `work/inggo.js`, his cloth settings are the entry `ing` in `work/drape.js`.
- Shared tools and checks: `../shared`. Rules and lessons: `../CHARACTER_GUIDE.md`, section 18.2.
- `__WORK__` in a script stands for the work folder of the machine that runs it.
- Decided by the user: SUPER and the goggles stay. The pants are long denim pants, folded up to above the knee.
- Long clip: `python3 pagej.py; python3 pov_page.py`, then `SEG=4 CL=./clips_pov.js node film.js out 1280 720 60 part 4` for the parts 0 to 3 at the same time. Big picture: the game camera. Small picture: his face and upper body from the front, on his right side in aim and reload, so the arm never covers the mouth.
- `hips.py` closes the body inside the clothes, `open.js` proves it. `shoulder.js` measures the shoulder in every move. `ab2.sh` runs the checks for body and cloth.
- `pocket.py` builds the two back pockets, `cover.js` looks for places where the hips lie open under the cloth.
- `trace.py` lays his face on the traced sheet and holds the smile (`SMILE`). `bash hcmp.sh out.png` shows sheet and model, `hb.png` both on top of each other.
- Close clip of face and ribbons: `python3 close_page.py`, then `SITE=site_close CL=./clips_close.js node film_close.js`.
- Not here: the sheet, its crops, textures and meshes.
