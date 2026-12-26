# Research library for hair and cloth

Look here first. Search the web only when the answer is missing or marked weak. Add what you find.

Marks: **[U]** the user decided it. **[S]** read on the page. **[E]** read only in a search extract. **[V]** seen in a picture. **[M]** measured here. **[G]** a guess.

| Topic | State | Search again when |
|---|---|---|
| How VALORANT builds hair | good, from five official in-game models | a style that none of the five has: curls, braids, buns |
| How hair grows from the head | good for hairline and crown | no page gives angles for the crown and the nape |
| Spiky hair | good, built on Inggo, see 1b | never, only the sheet of the hero |
| Long wavy hair | good, built on Narda, see 1c | tight curls, braids, buns |
| Layered hair with a bandana | good, built on Jumong, see 1c | a full cap or hood |
| Folds of jersey and denim | good | plain cotton has no measured stiffness here |
| Hems, ribs, stitches | good | collars, buttons, zips |
| Room between body and cloth | from our own heroes only | a new kind of clothes |

## 1. How VALORANT builds hair

**The user, 2026-12-26 [U]:** hair failed because it looked like big scales and did not follow where hair sprouts from the head. Portraits are not enough: study how they do it.

**Portraits mislead.** The painted agent portraits show flat angular strokes. The in-game models are much smoother. Judge hair on the models.

**Sources with all sides of the in-game model:** Riot cosplay guides for [Hush](https://playvalorant.com/en-us/news/community/agent-cosplay-guide-hush/), [Miks](https://playvalorant.com/en-us/news/community/agent-cosplay-guide-miks/) and [Harbor](https://playvalorant.com/en-us/news/community/agent-cosplay-guide-harbor/). Fade, Chamber and Astra by the Riot artist who made them: [80.lv](https://80.lv/articles/a-closer-look-at-valorant-fade-chamber-and-astra). Study only: never copy a style, never put a picture in the repo.

**What the five models share [V]:**

1. **Three to seven big masses make the head.** Each runs without a break from the hairline or the parting to its end. One mass can cover half the head.
2. **The top is smooth.** A mass has two to five long shallow grooves along the flow, at uneven distances. Many cannot be seen at all. There is no ring of equal pieces.
3. **It splits only near the ends,** in the last fifth to third. The split pieces are S curves with different lengths, some touch and some leave a gap. Straight cut hair ends blunt with slits.
4. **The hairline has real thickness.** The mass rises from the skin like a low wall with small uneven teeth. Short sides are painted on the skin and fade out.
5. **Three to six thin hooks** leave the mass and break the outline.
6. **Color is calm.** One slow change from root to end, or into a second color. One wide soft shine with a ragged edge runs across the mass. No stripe for each piece, no fine strands.
7. **Spikes** (Astra) are many solid points on one ridge, and the sides stay tight to the head.

**Words of the makers.** Riot on Hush: a soft sheen, with a gradient that responds to the light [S, cosplay guide]. The Riot shader page names albedo, metal, AO, roughness, normal and gradient maps for characters, one styled light and painted highlights in the reflection picture; it does not mention hair [S] ([Riot](https://www.riotgames.com/en/news/valorant-shaders-and-gameplay-clarity)). Jett and Viper credit a separate hair artist [E] ([Jett](https://www.artstation.com/artwork/VggDnX), [Viper](https://www.artstation.com/artwork/5Xer48)). **No page of Riot explains how the hair is made.** Points 1 to 7 come from looking.

**How other artists make it.**
- Chunks first, then strands on top. Too few looks like clay, too many looks messy. Faults: clipping, copied strands, wobbly lines, too much symmetry [S] ([Dan Eder](https://80.lv/articles/guide-sculpting-stylized-hair-in-zbrush)).
- Big shapes and good flow only, waves from every side, no small detail. A gradient plus a few painted strands [S] ([Leti M. Vila](https://80.lv/articles/stylized-character-breakdown-sculpting-in-zbrush-anisotropic-hair)).
- "The stylization is more about the hairstyle and volumes rather than texture." Find the volumes first [S] ([Georgian Avasilcutei](https://80.lv/articles/001agt-002mrs-004adk-character-production-aspects)).
- Ask of the reference: where are the roots, which way does it grow, how does the hairline leave the skin [S] ([Calvin Verhoolen](https://80.lv/articles/techniques-for-game-character-hair-creation)).
- Fan model of Sova: all strands in the UV the same way, root to end [S] ([80.lv](https://80.lv/articles/creating-sova-from-valorant-with-blender-zbrush-marvelous-designer)).

## 1b. The way that works: one sculpted solid

**The user, 2026-12-26 [U]:** the strip hair is ugly, it did not get the blockout, retopology and texture work of the props. Keep the spikes of Inggo, they are intentional. No bald place anywhere: put real hair there first, then color the skin under it. A thing on the head (goggles, band, cap) never replaces the hair under it. Look at the top of the ears, behind the ears and the end at the nape. The nape ends as the sheet shows it.

VALORANT hair seen close is one solid: grooves flow out of the form, soft at the root and crisp at the end [V]. Strips pushed into each other never look like that. So, with `hairsculpt.py`:

1. **Trace.** Put the dots of every spike, petal and nape clump of the sheet, front and back, into the example. Each one is one `Mass` with ONE point. No ribs on it: they turn it into thorns.
2. **Sculpt.** All masses melt into each other in a volume and carry shallow grooves. The root is narrow and starts inside the head. All petals of the crown pass through one whorl.
3. **Lay over the sheet.** Outline front and back. Inggo: 81 and 94 percent, every tip on its place [M].
4. **Give it depth.** A front row alone looks like a crown of paper from the side. Repeat the big spikes 6 to 8 cm further back, a little shorter (`twin`).
   **Judge the side view, the sheet does not show it [U].** A smooth back that slopes straight to a far point and then cuts in to the neck looks like the headdress of a pharaoh and makes the head long. People read the shape of the head from the bulk of the hair, so trace the head first and dress it after.
   **Trace the head of a normal person behind the face** with `headtrace.py`: eye line at 48 percent of the way from chin to top, depth 0.94 and width 0.74 of the height [G, own child table and estimate]. Inggo: 29.1 high, 27.4 deep, 21.6 wide, top at z 152.4 [M]. White line is that head, orange is hair past the limit, numbers are cm off the head. On the back the body of the hair stays 2 to 3.5 cm off the head, from the crown down to the ear line, and closes in to 0.5 cm at the base of the skull. The sheet sets the height of the spikes in front and on top. Inggo had 4.2 to 8.6 cm at the upper back and was 2 cm hollow above the nape. Both faults together made the head look long: take off above AND fill below [M]. `Head.ray` gives the surface the hair stands on, so the hair follows the head by itself. The long petals of the crown lift about 3 cm at their own ends and break the outline. Short extra spikes there look like leaves [M].
5. **Fill the edge** with small flat hairs on the real skin (`Skin.lay`), in this order: front layer under the goggles, temple, in front of the ear, over the ear close to the skin, a second row that rests on the top of the ear, right behind the ear down to the lobe, nape.
6. **Nape** of short hair: a narrow point beside each ear, one flick outward on each side, two or three points on the neck, the widest in the middle, shorter pieces between them. All lie on the neck. A row of equal small teeth looks cut out. A tapered neckline has no hard edge and ends in a soft V [E] ([barber notes](https://open-exam-prep.com/study-guides/ms-barber/ms-barber-ch07/ms-barber-outlining-necklines-consultation)).
7. **Net** with `reduce` (keeps the points; a quad remesher cut them off), unwrap, bake, `paint`. Inggo: 18,800 triangles, 0.07 cm from the sculpt, 22 dots per cm.
8. **Skin under the hair** with `scalp`: root color, soft ragged edge. Others do the same to hide the skin [E] ([80.lv](https://80.lv/articles/designing-a-real-time-traditional-chinese-hairstyle-in-blender)). It is a safety net, not hair.
9. **Look** with `hairshow.js` at six sides, then close at the forehead, both temples, both ears from the side and from behind, and the nape. No skin between hair and ear, no slit.

Proven on three heads: short spiky, long wavy, layered. **Not tried yet:** tails, braids, tight curls, under a full cap, and movement.

## 1c. Long hair, layers, and things worn in the hair

**The hair of Narda, Inggo and Jumong is black [U].** Never pure black: body 24 to 37, light 50 to 72, a little cool, small crisp shine. All three share one paint (`INK`). A little extra blue looked right on a still picture of Jumong and navy beside the other two in the film: the light already adds the blue [M].

**Long and wavy** (`example_long.py`):
- Hair lies flat at the root. The wave starts under the ear and grows to the ends [E] ([hair.com](https://www.hair.com/type-2-hair.html), [Davines](https://us.davines.com/blogs/news/2b-hair)). Wave length 12 cm on Narda [M].
- Neighbour locks swing nearly together. A few on top swing out of step, otherwise the back looks combed.
- One lock runs from the part over the head to the end. Its width stays even until the last quarter. Two layers: the lower one is even and closes every gap.
- Push the line of each lock off the shirt with the nearest skin and cloth points. Hair never goes into cloth.
- Hair at the front hangs from the part to the ear. Two thin strands frame the face.

**Layers over and under a bandana** (`example_layered.py`):
- Two surfaces: one that the hair stands on, pressed in under the cloth, and one over the cloth for the top layer. No lock ever cuts through the cloth by chance.
- Between two top locks a second flat layer lies on the cloth, so no bare base shows.
- The hair at the neck starts inside the cloth, comes out under it, and closes in to the nape.
- **Move the cloth as well.** The bandana of Jumong sat on hair that was too deep. Its back half came in by up to 1.5 cm, the knot with it. The hair at the back went from about 8 cm off a normal head to 3 to 4 cm [M].
- `headtrace.py` needs the right chin height as its last number. A wrong chin of 2 cm makes false faults of 3 cm [M].

**On the moving hero** (`putwear.py`, `cordlie.js`, about 5 seconds for each hero):
- The points of the hero keep their order. Only the old hair and items go out, the new ones come in at the end, and the ranges of slingshot, pouch and shade are counted again. So blink, shot and folds go on without a change.
- New hair takes its bones from the nearest 14 old hair points, mixed by distance, then six soft passes over its own net.
- Hair at the nape goes three quarters with the neck at its lower end. A head that tips back no longer presses it into a towel or collar.
- The push of the shoulder must begin above the shoulder (126 cm on Narda). At 121 cm dark spots of hair came through the sleeve seam.
- A cord round the neck lies on skin and on cloth, and these two move apart by more than 1 cm in a shot. No choice of bones fits both: with one the cord sinks in, with the other it kinks. `cordlie.js` feels both near each ring of the cord and lifts it out, with its neighbours.
- The stone and its tie are one hard thing: one set of bones for all their points.
- Pictures of hair and items have their first line above (`flipY=false`), the pictures of the body do not.
- Check with numbers first: `wdump.js` writes the places of all points over the take, `wcheck.py` says how deep each thing goes into its neighbours, more than at rest, and in which picture. Then look at these pictures with `wclose.js`. A number alone is not a fault: hair tips that lie in a soft towel are fine.

**Faults that came back:** a tuft on the crown that stands up looks like a pineapple from the side: keep it low. The box of the ear must be the real ear, measured; a box that is too high leaves a bare place above it. A dark ring at the collar was a missing inner shirt in the picture, not a fault of the hero: show every part that closes an opening.

## 2. How hair grows from the head

- It leaves the skin at a low angle: 10 to 20 degrees at the front hairline, less than 10 at the temples, about 6 to 35 at the back of the head [S] ([Ahmad 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC5939005/)). `flow` uses 15 degrees.
- The direction turns round the crown, and gravity bends the front hair down in a curve [S] ([Park 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC5968325/)).
- The crown is one swirl, clockwise in most children, often right of the middle [E] ([study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5848856)).
- So **nothing starts in the middle of the head**. Streams start at the crown, at the parting or at the hairline.
- On the head, hair follows the skull. It hangs only where it leaves the skull, a little above the ears. Gravity too early opens a bare place at the temple [M].
- East Asian hair is thicker, rounder and straighter [E] ([table](https://pmc.ncbi.nlm.nih.gov/articles/PMC7187942/table/T0001)).

## 3. Our own numbers for hair [M]

| Hero | Tones dark, middle, light |
|---|---|
| Narda | 57,41,31 / 71,51,37 / 90,64,46 |
| Inggo | 47,28,19 / 61,35,24 / 76,45,30 |
| Jumong | 34,35,40 / 43,44,50 / 45,47,52 |

- Tones stay within 25 percent of the middle.
- Good test heads: 18 to 27 streams in 3 to 6 masses, up to 75 pieces with points and strays, 5 times as long as wide or more, cover 98 percent or more, roots 0.3 cm inside, 10,000 to 15,000 triangles.
- The user: hair hangs and moves, never a bare nape, no two moments float the same, short hair does not move. A hero whose hair is accepted keeps it until the user asks.

## 4. Ways that failed

| Try | How it looked | Why |
|---|---|---|
| Overlapping strips with a mesh for each | plates, bricks in curls | the pieces never become one form |
| Ribs on a spike | thorns | the sheet has one broad claw with one point |
| Hidden scalp pushed in up to its border | a slit at the temple | keep the join with the head in place |
| Short pieces placed all over the head | scales, leaves | roots in the middle of the head, pieces 2 to 3 times as long as wide |
| 30 to 60 round tubes from the crown | pumpkin | equal width, a deep groove at each border, all meet in one point |
| Shade from the shape at full strength on every piece | black stripes | grooves inside a mass need less than half of it |
| Top layer that ends halfway down the head | leaves | a piece laid over the mass runs to the ends like the rest |
| Rows of spikes behind the hairline | hedgehog | one long row that goes back over the top reads better |
| Pull of gravity on the skull | bare temples | see part 2 |

## 5. Cloth: how it folds

- **A fold has a cause.** Pull: a fan of ridges that dies out away from the point. Press: rings that lock like chain links at elbow, knee and waist [S] ([80.lv](https://80.lv/articles/tips-on-how-to-sculpt-clothes-folds-in-zbrush)). Hang: tubes from a held edge. The seven names: pipe, zigzag, spiral, half-lock, diaper, drop, inert [E] ([Proko](https://www.proko.com/lesson/a-review-of-the-7-folds)).
- Few folds, never parallel, not too deep [E] ([Creative Bloq](https://www.creativebloq.com/zbrush/how-create-stylised-characters-10134739)).
- Shape low, creases later, quads follow the biggest folds [S] ([80.lv](https://80.lv/articles/001agt-eureka-sculpting-stylized-cloth-pbr-texturing)).
- **Jersey [U]:** ridges 4 to 7 cm wide, 5 to 9 round the body. Narrow ones read as silk or foil.
- **Denim** is stiff: it falls straight for about 3 cm before it bends [E] ([PMC8646987](https://pmc.ncbi.nlm.nih.gov/articles/PMC8646987/)). Ridges 7 to 11 cm [G].
- **Plain cotton:** ridges 5 to 8 cm [G]. No measured source found.
- A fold under 1 cm wide is no fold. It only looks dirty [M].
- Measure a pull along the cloth, never straight through the body. Else the same folds also appear on the back [M].

## 6. Cloth: how it is sewn

- T-shirt: neck rib 1.6 to 2.2 cm, two rows of thread at sleeve and body hem [E] ([Gildan sheet](https://www.blankstyle.com/files/specs/500/SpecSheetMeasurements_64000.pdf)).
- Jeans: two rows 0.6 cm apart, the first 0.3 cm from the seam, hem 1.3 cm [E] ([Threads](https://www.threadsmagazine.com/project-guides/sew-your-own-jeans/why-make-your-own-jeans)). The hem twists a little, so high places fade in slanted marks [E] ([roping](https://vctnson.substack.com/p/roping)).
- Openings are real, with an edge and an inside [U]. No seam between shoulder and sleeve [U]. Pockets are modeled [U]. Terry cloth has soft loops, no shine [U].

| Cloth | Tones dark, middle, light [M] |
|---|---|
| White shirt | 207,203,197 / 223,220,212 / 228,225,216 |
| Green skirt | 54,69,48 / 77,94,61 / 104,122,77 |
| Gray tank | 63,63,65 / 74,75,77 / 75,76,78 |
| Gray shorts | 88,88,92 / 111,117,126 / 125,131,141 |
| Denim | 35,48,68 / 50,67,91 / 76,91,111 |
| Towel | 115,100,120 / 184,174,157 / 198,189,173 |

## 7. Worked examples

- `scripts/wear/example_hair.py` (crop, swept, spiky, bob, long) and `example_cloth.py` (jersey, plain, denim, ribbed).
- On heroes, older ways: `inggo/work/clothi.py`, `jumong/work/cloth.py`, `towelp.py`, `drape.js`, `scripts/mesh/pocket.py`. For hair, `inggo/work/hairlocks.py` keeps the outline of the original but reads as scales from behind: do not start from it.

## 8. What is weak in the kit

- `long` narrows to a tail, because the test has no shoulders. On a hero, spread the ends over his shoulders by hand or with `comb`.
- `spiky` is the least finished style. Trace the front spikes of the sheet and give them as `parts`.
- No curls, braids or buns.
- The kit is tested on a plain egg and on the shape of one real head. No hero wears it yet.
