# Berry pouch

Old brown sack cloth, almost round, a little saggy because it is full. Berries press through the cloth. A loose cord ties it right under the opening, and the opening is dark, so no berry shows. The shape is fixed. The user asked for this look and approved it on 2026-12-25 as the default berry pouch, first on Narda and Jumong. Not in the game yet.

The scripts build all of it from nothing. No picture or model file lives in this public repo.

## Run

Needs Python with numpy, scipy, numba, Pillow and bpy 5.3. `CLOTH` is the folder with `cloth.npz`, `TEX` is the paint.

| Script | Does |
|---|---|
| `cloth.py FOLDER` | Hangs the cloth over 32 round berries, writes `cloth.npz`. The large shape is a round form; the berry bulges are pressed into it, and the small folds and gathers come from the drape |
| `shape.py FOLDER` | The game model, near and far version. Prints size and triangle count |
| `sheet.py OUT.png 1024` | UV sheet, paint, and the soft relief `OUT_n.png` |
| `export.py FOLDER` | `SM_BerryPouch.fbx`. Reads it back and compares |
| `check.py` | Back faces from 24 views, room for two fingers, distance to the hip. `check.py plant` removes six faces on purpose and must find them |
| `show.py`, `film.py` | Pictures and film frames on gray |

## Frame and anchor points

Centimeters. X goes along the waist rope, **-Y looks away from the hip**, Z goes up. The FBX is in meters. Zero is the hang point.

| Point | X, Y, Z |
|---|---|
| Hang point, middle of the rope, bone `pouch_swing` | 0, 0, 0 |
| Middle of the mouth | 0, -2.66, -1.09 |
| Mouth direction, out | 0, -0.156, 0.988 |
| Middle of the tie | 0, -2.33, -3.18 |
| Middle of the belly | 0.04, -2.80, -7.33 |
| Lowest point | Z -11.15 |
| Flat side | the loop reaches Y 0.61 behind the rope, the cloth reaches 0.42 |

- The loop fits a rope 0.9 thick. For a thinner rope change `ROPE_R` in `cloth.py`.
- Two fingers side by side, 2.6 by 1.3, fit down to 2.4 below the rim. The tightest place is 1.38 thick.
- The bag moves as one piece with one bone. It swings away from the hip only.

## Budget

| Version | Triangles | Points on the graphics chip |
|---|---|---|
| Near | 10,716 | 6,027 |
| Far | 2,288 | 1,437 |

The old pouch has 824. The user dropped the triangle limit. Ten near versions are about 107,000 triangles, so use the near one for the own hero and the hero menu, and the far one for the other players. Both use one material and one 1024 sheet: 12 islands, 45 percent used, 38.7 texture pixels for each cm on the front. The guide asks for 75 percent; the round front is one large piece and leaves space round it.

Size with the loop: 8.95 wide, 6.99 deep, 11.77 tall. The cloth alone is 8.95 by 6.43 by 10.25. The old pouch is about 7.6 by 5.9 by 11.5.

## Study

[S] the page says it. [V] seen in a picture. [M] measured here. [G] guess.

- Katsa is plain flour sack cotton that households use again. [S, read in a search extract] [Manila Bulletin and Inquirer pages on katsa](https://newsinfo.inquirer.net/1330081)
- A cloth pouch is sewn with the outsides together and turned, the top is folded, a cord closes it. [S] [Scout Life](https://scoutlife.org/hobbies-projects/projects/137454)
- A scanned cloth bag has a loose tie, uneven gathers and a wide heavy bottom. [V] [Sketchfab](https://sketchfab.com/3d-models/photoscan-bag-fa0ede1f6c5646d9b05a74b9601a4fba)
- That a Filipino child carries berries in a sack cloth bag: no source found. [G]
- The cloth has no pattern, so it borrows none from an indigenous people.
- The sizes, the finger room and the counts above. [M]

Not asked by the user, added here: the red leather loop that matches the slingshot patch, the small mended tear, the faint juice stains.

## Not done

- Not on a hero yet. The hero work fits it to all 12 and checks shirt, shorts, thigh and hand.
- Not tested in Unity or on a phone.
- The width of the narrowest painted edge is not measured.
- A few dark back face specks stay deep in the mouth: 60 pixels in 24 views near, 517 far, against 2,348 and 17,814 with six faces missing.
