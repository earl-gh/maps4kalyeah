# Jopay (C04_Jopay): polish scripts

State: started. The clean mesh is not built yet.

- `work/split.py`: names the pieces of the original and leaves out the second bag, which is melted into the back of the shirt. It needs `comp.npz` from `../inggo/work/comp.py`.
- `work/over.py`: the sheet over the original face, straight from the front, at one scale.
- `__WORK__` stands for the work folder, `__HEROES__` for the folder of characters4kalyeah.
- Decided by the user: the print NEVER GIVE UP stays, the collar hangs off the left shoulder, the bag keeps its design and gets carabao horns.
- The finished model may go to characters4kalyeah, branch `character-polish`, `characters/C04_Jopay/polish` (yes of the user, 2026-12-26).
- Not here: the sheet, its crops, textures and meshes.

## Measured

- With the irises on top of each other, the original face is about 4 cm wider and 3 cm longer than the sheet, at drawing size. The head size stays. The eyes become about 17 percent larger and move apart, then mouth, nose and brows follow the traced lines.
- Sheet: 17.6 dots a cm at the distance of the original irises, about 15.0 at the size of the head. Middle between the irises: dot 546, 544.
- Front bag: 1,320 triangles, one piece, this one stays. Second bag: 895 triangles in the shirt piece and about 166 in loose scraps, removed. Shirt and shorts behind it are whole.
