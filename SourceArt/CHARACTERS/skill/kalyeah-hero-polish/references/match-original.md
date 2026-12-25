# Stay 1 to 1 with the original and the sheet

Learned on Jumong, hero 2. The user's words: "you keep on ignoring the reference for his face", "exact appearance from the reference like 1 is to 1 as much as possible".

## Order of truth
1. The newest message of the user.
2. The character reference sheet (face, hair outline, colors, every item, front and back).
3. The original mesh (body size, outline, how things sit).
4. Narda's parts: edge flow only.

## The face, step by step
1. Enlarge the face of the sheet to about 48 dots a centimeter. Write down the pixels of: eye corners, upper and lower lid, iris size and center, brow outline, nose wings and tip, mouth corners and middle, chin, face width at six heights, ears.
2. Find the scale from two far points (iris height and chin), the middle from the nose. A painted portrait is nearly flat, so use a camera of 3 degrees. The film camera of 20 degrees makes near parts bigger and hides the true error.
3. `ov.py` draws sheet, original and new at the same place, with rulers. Compare before touching anything. The largest errors on Jumong were eyes 1 cm too close together and brows of a different shape, and both came from Narda's head.
4. Move the landmarks in width and height only. Take depth from the original surface.
5. Lay the sheet's colors on through the same camera (`refface.py`). Use one side for both if the sheet has a crooked smile or a lock of hair, and fill hair, eyes and mouth creases from the skin around them. Paint eyes and lash lines sharp on top.
6. Take the rest of the skin from the original texture, shifted to the skin color of the sheet, or a seam shows at the ears and neck.
7. Look at the overlay, at 35 degrees, from the side, in the light of the film, with a blink and with the left eye shut.
The default mouth is calm and closed. A smile or smirk on a sheet is a pose, not the default face.

## Body, clothes, props
- `stick.py` moves points along their normal to the original surface, even on left and right. `like.py` then prints mean, 95 percent and worst distance for each part.
- Known false alarms: nape under hair (the original has no skin there), side slits.
- Shoulders: compare the height at 10, 12, 14 and 16 cm from the middle. Jumong was 3 cm low, Narda 1.5 cm low at the outer edge. `K.shr` in the hero numbers lifts the collar bones at rest in every move, in degrees (Jumong 6.5, Narda 8).
- **Upper torso.** The user calls Jumong's first one "crushed or mashed", while the shirt itself matches the original within 2 mm. The cause is the skin INSIDE the collar: it lies 1 to 3 cm too deep, so the neck stands in a dark funnel. Skin in a neckline or armhole must be the original chest too, and the last ring of the neck must sit on the original as well. `neckline.py` prints every row against the original, `sho.py` the shoulders, collar and chest, `ch.js` how far joints, chest and shirt go in motion.
- Do not smooth that skin freely: smoothing pulls it inward again and makes a shelf. Put the rows on the original surface and space them evenly.
- Paint soft collar bones, otherwise the bare chest reads as a flat board.
- Compare the torso in idle, run, crouch and full draw, not only in the rest pose. `skin_through.js` lists the clips where arm skin lies over the shirt. An arm that covers the edge of an armhole is natural. Skin inside the cloth is a fault, so look at the pictures it points to.
- A cloth that lies on another cloth must sit on the measured surface under it, about 3 mm above. If it cuts in, the cut line of two meshes looks torn.
- A cloth that rides on another one takes its bones from the points under it, smoothed over the neighbours. Nearest point alone gives a zigzag edge.
- Pin the tucked or resting rows to the cloth below, let only the hanging part swing.

## Items the user judged
- **Bandana:** a square cloth folded from corner to corner, not a band with a level pattern ("like a naruto headband"). Two or three layers whose edges run at a slant and are never parallel, creases that gather towards the knot, a print that the folds cut, the printed border crossing at a slant at the temples, a round knot, two pointed corners with a second layer.
- **Berry pouch:** one model for every hero, chosen by the user as the default from now on. See `pipeline.md`.
- **Good Morning towel:** tucked in the back of the collar, soft roll over both shoulders, wide enough to look almost like a cape from the front. Red lettering and stripes, thin blue double line down both long sides, no maker's logo. Floats like Narda's hair. The user on the first texture: "glossy white", "look more like a towel". `towelp.py` is the cure.
- **How terry cloth reads as terry cloth:** (1) rows of cotton loops, each about 4 mm wide, a little larger than real, with warm gray between them, never random noise, which looks like plaster. (2) A flat woven band under letters and stripes, a stitched hem at the sides. The change between loops and flat weave says "towel" even from far. (3) The base color is far below white, about 183 of 255 for the loops, or the light burns the detail away. Judge the color in the light of the film, not in the flat picture. (4) No hard shine at all and a pale fuzz at the edge of the shape, see `cot` in `pagej.py`. (5) Real folds in the mesh.
- **Rubber bands:** thin, slightly twisted, not in line. Not solid rings.
- **Sweatband:** black cotton terry, matte.
- **Shirts:** plain dark gray for now, no print, on heroes that wear a sando.

## Traps in the scripts
- An edit script that finds its text missing writes nothing, and the build then runs with the old file and looks fine. Stop on the error.
- The page builder copies shared files over the local ones. Change the shared motion code in one place only.
