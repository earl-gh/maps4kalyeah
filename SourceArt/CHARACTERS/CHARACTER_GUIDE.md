# Kalyeah character guide

Version 4, 2026-12-24. The working guide for making the 12 heroes game-ready for the BRANCH V10 map.
It goes from the whole hero, to the parts, to the last small detail.

**This guide is not a law.** It is the best answer we have today. When a test, the user's eye or the game shows something better, we change the page and write it in section 20. A rule that nobody can defend any more is deleted.

**How sure is each line?**

| Mark | Meaning |
|---|---|
| **[S]** | The studio or engine maker says it, and I read the page |
| **[A]** | An artist, a paper or a wiki says it, and I read the page |
| **[E]** | I only saw it in a search extract, not on the page |
| **[V]** | I see it in a picture |
| **[M]** | I measured it. The scripts are in `work/measure/` |
| **[U]** | The user said it. This wins over all other marks |
| **[G]** | My own judgment or starting value. Test it before you trust it |

Study only, never copy. We take habits from VALORANT, not shapes, faces, clothes or textures.

## Contents

1. Start here
2. What VALORANT really does
3. What our map asks from a hero
4. Where our 12 heroes stand today
5. Macro: design, outline, body, light and dark, color
6. Blockout
7. Parts and layers
8. Mesh and retopology
9. Joints and bones
10. Weights
11. UV
12. Bake
13. Texture
14. Micro: the small things people notice
15. Unity and the phone
16. How an AI like me goes wrong in 3D, and how we stop it
17. Gates: when a hero is ready
18. Order of work
19. Open questions and tests to run
20. Change log
21. Sources

---

## 1. Start here

**The goal in one line:** a child hero that you know at once from behind on a phone, that bends like a real body, and that looks made by the same hand as the map.

### The twelve habits

1. **Big before small.** Outline, then body, then parts, then mesh, then UV, then paint. Never fix a big fault with a small tool.
2. **The game camera is the judge.** Look at the hero at phone size, from behind and a little above, on the real map colors, moving. A close-up is the second test.
3. **One finished hero first.** The map got good after one finished corner. Narda is our corner.
4. **Rings of edges before weights, weights before helper bones.** A later step cannot hide an earlier fault.
5. **Every part of the body keeps its volume.** No straw, no slime, no snake. [U]
6. **One readable UV sheet.** Another person must be able to point at the sleeve, the face and the shoe.
7. **No sunlight painted in the texture.** The game makes the light. We paint color, material and soft depth.
8. **Quiet areas are a feature.** Detail sits at the head, chest and hands.
9. **Mark what is skin.** The game must know it, not guess it.
10. **Test the test.** Break something on purpose. If the check stays green, the check is worthless.
11. **Numbers find faults, eyes decide.** Both must agree before the word "done".
12. **Fix a known weak thing now.** Do not put it on a list for later. [U]

### The five biggest finds of version 1

| Find | Why it matters |
|---|---|
| **Our texture sheets are confetti.** 11 of 12 heroes have 822 to 1,866 loose UV scraps. Shipped games use clear, straight panels [M] [V] | Nobody can paint on them, seams show, and the phone does about double the point work |
| **The game guesses which pixels are skin** from warm color. VALORANT marks skin on the mesh with vertex colors [S] | Our yellow, pink and red clothes get skin shade, and darker skin gets too little of it [M] |
| **The light runs the wrong way.** All 12 heroes have a head darker than the chest, and feet lighter than the head. In 29 of 30 official VALORANT agent pictures the head is lighter than the feet [M] | The eye goes to the slippers, not to the face |
| **16 twist bones are dead on all 12 heroes.** No point follows them [M] | Wrists and shoulders twist like a candy wrapper, no matter how good the motion is |
| **Each AI fault here has a known counter.** Free measuring of the 3D shape gives AI builders their best shapes, better than looking at pictures alone [A] | We measure the shape itself, then look from many sides |

### The finds of version 3: how others get accurate heroes with an AI like me

| Find | Why it matters | Where |
|---|---|---|
| **The best known AI retopology does not press a button.** It draws the rings first, builds one ring at a time, and a separate judge plus fixed numbers must both say yes [A31] | We copy the way of working, not a tool | 16.6 |
| **"79 percent quads" hid a weak spot of Narda v43.** Her new arms sit 99.9 percent on closed rings. Her head: 0. Her legs: 11 [M] | No closed ring goes around her eyes or mouth. That is the next mesh job | 8.12 |
| **A right new mesh looks the same as the old one in a shaded picture.** So shaded pictures cannot judge a mesh [A31] | Look at the wire on top of the old shape, with a grid | 16.6 |
| **A skirt hangs from the belt. The legs push it, they do not carry it** [A32] | A clear weight rule for the skirt cuts | 10.3 |

### The ten new finds of version 2

| Find | Why it matters | Where |
|---|---|---|
| **The twist bones never turn.** 36 clips, 6 heroes, all 16 bones: 0.0 degrees. The hand turns up to 93 degrees in the reload [M] | New weights alone change nothing. The export or the game must turn these bones | 9.1 |
| **Eight of twelve heroes blink badly.** White scraps stay, brows slide down over the eye, the lash line is missing [V] | A blink is the first sign of life in a menu | 14.1 |
| **A real child of 1.30 m, measured.** 859 children, over 80 body sizes [A] [M] | We stop guessing hands, wrists, fingers and feet | 5.2 |
| **The wrist is too thick on the old heroes and too thin on the new Narda** [M] | Together with a stiff bend this gives the hotdog arm, or a doll arm | 5.2 |
| **The heroes move the same.** Same clips, same angles, no person in the motion [M] | Twelve skins of one hero | 9.3 |
| **Manoy and Paeng have almost one outline**, 91 percent the same. Jumong, Kikay and Tere come close [M] | Players mix them up from behind | 5.5 |
| **LOD1 has a worse outline than LOD2** on eight heroes. Parts up to 10.4 cm long go missing [M] | The hero changes shape at close distance | 8.8 |
| **Up to 28 percent of the triangles are never seen** from outside at rest [M] | We pay for them in each frame | 8.9 |
| **The face shade is spotty, and smoothed normals calm it** on all 12, without one extra point [M] | Clean anime shade for free | 8.10 |
| **Confetti UV also costs color.** On small sizes a fifth to a third of the surface of five heroes shows a wrong color. The new Narda: 0.2 percent [M] | A clean sheet looks better far away and allows a smaller file | 11.7 |

---

## 2. What VALORANT really does

### 2.1 What Riot says

From the article by a VALORANT engineer [S1], read in full, unless another source is named.

| Topic | Fact | What we take |
|---|---|---|
| Three pillars | Performance, fair play and art, in balance | A pretty thing that hides or slows a hero is wrong |
| Light | One light. Half-Lambert from Team Fortress 2, extended to **Gradient Lambert**: the artist sets the brightness of highlight, middle tone and core shadow, and also where they change | Our map shader already has this idea. Paint for three soft tones |
| Skin | The dark side of skin gets more red, plus a soft glow from below | Skin needs its own mask |
| Skin mask | One channel of **vertex colors** turns it on or off. It "saves us an extra texture" | Do this for all 12 heroes |
| Textures | A character uses **4**: base color, one packed map (metal, shade, glow, roughness), normal, and gradients | We need fewer: base color, sometimes normal |
| Packed map | Shade and glow share one channel: under 0.5 is shade, over 0.5 is glow | Clever saving, not needed by us now |
| Shine | "using an inverted roughness map as a specular map works pretty well" | No extra shine map |
| Rim light | Enemy red, ally blue and neutral. Stronger on faces that look up, and on the upper body | Clean soft forms at head and shoulders give a clean rim |
| Distance | Far characters get brighter, and the enemy rim gets larger | Our shader does this as well. Do not fight it with dark colors |
| Low settings | Characters lose their shine first, because "characters don't need to be shiny to read well" | **A hero must look right with no shine at all** |
| Shadows | No moving shadows in the play space. Only first person hands and weapon have them | Do not count on a shadow to ground a hero |
| Cost | Character shader 128 steps on high, 84 on low | Simple is normal, also for them |

More from Riot people:

- A unique outline is one of the biggest parts of the job, "so you know who you're looking at from a distance". Each agent has one signature shape [S2].
- Gameplay comes first, also for clothes color and outline. The outline must stay fair. Pouches, belts and straps are there for a reason: every agent carries weapons [S3].
- The style sits between realism and cel shading. It must be clear on any machine. The angular forms and the graphic look are "set in stone" [S4].
- The low quality version is part of the design, not a cut at the end [S1].
- A new agent starts from the mechanic, is tested with a stand-in model, and then takes three to four months of 3D, tech art, effects, animation, sound and testing [E1].
- A culture is studied with people from that culture. For Waylay the team hired a consultant and asked two Thai artists in the team [S5]. Our heroes are Filipino children, so Filipino eyes, starting with the user, decide what is right.
- The rigging team makes character rigs, moving parts and solutions that run in the game. They ask for strong knowledge of body and face anatomy, and use Maya, Unreal and Python [E2]. So script plus anatomy is also their way of working.
- Portfolio pages show the split of work: one detailed model, then a low model for first person and one for third person, UVs, texture, and setup in the engine [E3].

### 2.2 What I see and measure

| Seen | Where | For us |
|---|---|---|
| Triangle count 19,800 to 22,800 for a whole agent on PC | Fan uploads of five agents, see `narda/RETOPO_PLAN.md` | For reference only. We have no triangle limit, see 8.2 |
| Rows of edges run around limbs, close at joints and knuckles, wide between them | Same uploads [V] | Section 8 |
| Hair in thick solid locks. Folds and seams mostly painted | Same [V] | Section 8 and 13 |
| **UV sheet of one agent** [V] [A1]: upright panels, bent strips made straight, a **wide light painted edge** on each panel, soft clouds of value inside, almost no empty space, colors spread past every edge | Polycount wiki, study picture | Section 11 and 13 |
| Same page, other games: trousers as two or three tall panels, jackets as whole front and back, faces large | Overwatch, Zenless Zone Zero, Deadlock [V] | The same layout habit lives for more than ten years |

**Light and dark on 30 official agent pictures** [M]. L is lightness from 0 to 100.

| Zone | Middle value of L | Middle saturation | Contrast inside the zone |
|---|---|---|---|
| Head area | 46 | 0.40 | 24 |
| Chest | 35 | 0.37 | 23 |
| Legs | 23 | 0.35 | 19 |
| Feet | 24 | 0.30 | 18 |

Head lighter than feet: 29 of 30. Chest lighter than legs: 27 of 30.
*What this does not prove:* these are painted pictures with light, guns and effects, not game textures. The zones are simple slices of the picture. **Use the order, not the numbers.**

What the same 30 pictures show by eye [V]: two or three large color areas and one small loud accent. Straight lines against curves. Folds as a few flat planes with a sharp turn, at elbow, knee and waist only. Legs calm. Small gear sits at the belt and the forearm.

### 2.3 What I could not see

- Riot publishes no rule for rings of edges, weights, bones or texture size. I found none.
- ArtStation refuses automatic reading, so the artist pages are search extracts only.
- I saw no VALORANT rig from the inside. Every line about their weights is a guess, so I make none.
- VALORANT agents are adults. Nothing there teaches the body of a child. We use body studies for that.

---

## 3. What our map asks from a hero

Read from the map branch: the plan, the hero shader and the skills [M]. The map conversation owns those files. I do not change them.

### 3.1 What the hero shader reads

| Input | Used? | So |
|---|---|---|
| Base color, 1024 | Yes | This picture carries almost everything |
| Normal map, OpenGL, green up | Optional | Only where it shows at game distance: folds, hair, face planes |
| Shade, roughness, metal | **No** | Our present maps for these do nothing in V10 |
| Vertex colors | **No** | See 3.2 |
| Shine | Very weak, one value for the whole hero | Paint soft material hints, never a hard white dot |
| Three tones of light | Yes: lit, middle, core. Core is cool and purple, skin core is warm red | Keep the base color clean, so the tones do the work |
| Rim | Upper parts, weak near, stronger far | Smooth normals at hair and shoulders |

### 3.2 The skin guess

The shader decides skin with: red minus blue, times 2.4. I measured the result on our real textures, from 0 (cloth shade) to 1 (skin shade) [M].

| Hero | Chest area | Forearm, which is real skin on most |
|---|---|---|
| Manoy | **0.80** | 0.96 |
| Kikay | **0.65** | 0.90 |
| Pamela | **0.61** | 0.71 |
| Karding | **0.55** | 0.62 |
| Domeng | 0.46 | 0.96 |
| Inggo | 0.43 | 0.61 |
| Oriang | 0.38 | 0.63 |
| Tere | 0.35 | **0.49** |
| Paeng | 0.20 | 0.66 |
| Jumong | 0.18 | 0.53 |
| Jopay | 0.14 | 0.60 |
| Narda | 0.04 | 1.00 |

It fails both ways. Warm clothes turn into skin, and the darker skin of Tere gets half of its warm shade. Part of the chest number is real skin at the neck and arms, so it is a warning and not a fault count.

**Fix, two steps.** Step one is ours: every hero file carries a vertex color with **red = 1 on skin, 0 elsewhere**. Step two belongs to the map conversation: let the shader read it. An unpainted mesh is white, so the shader needs a switch or a safe default. Until then the guess stays, and nothing breaks.

Plan for the four channels [G]: red = skin, green = soft shade, blue = cloth that may crease, alpha = free. A vertex color that changes at a seam can split points, so change it only where the parts already change.

### 3.3 How the hero must sit in the map

- The map is large, simple, warm, with clean wide bevels. 70 percent calm, 20 percent middle, 10 percent detail. The hero follows the same share.
- Walls stay close in value, so heroes stand out. The gate from the map standard: a lightness difference of **0.18 or more on a scale of 0 to 1** between hero and wall. Check it at head and chest on the five backgrounds.
- 1896 is cream, terracotta and dark warm wood. 2026 is cool concrete, blue steel and yellow. **Brown on brown** is Karding's trap. **Pink and cream on cream** is the trap of Kikay and Pamela.
- Do not use on a hero: cyan and sky blue (rift and cracks), Splitter purple as a large area, enemy red as a rim-like edge.
- Shade moves toward wine or blue, never toward grey or black. The same is true inside our textures.
- Wear needs a place and a cause. Clean is normal. A child's knee can be dusty. A dust layer over everything is a tell.
- Bevels, thick cloth edges and rounded soles on the hero match the chunky bevels of the map. A paper-thin sleeve edge looks foreign.

---

## 4. Where our 12 heroes stand today

Measured on the Unity files in characters4kalyeah, commit 6d77c2c [M]. Heights set to 1.30 m.

| Hero | Triangles | Real points | Points after UV cuts | UV scraps | Scraps of 4 faces or less | Sheet used | Loose pieces | Bones |
|---|---|---|---|---|---|---|---|---|
| Narda (old) | 14,997 | 7,810 | 15,713 | 1,366 | 786 | 54% | 18 | 114 |
| Jumong | 14,499 | 7,548 | 15,824 | 1,580 | 988 | 40% | 26 | 81 |
| Inggo | 14,499 | 7,623 | 14,345 | 1,187 | 665 | 41% | 25 | 81 |
| Jopay | 14,998 | 7,896 | 16,864 | 1,866 | 1,271 | 36% | 56 | 84 |
| Oriang | 14,995 | 7,723 | 15,532 | 1,360 | 718 | 44% | 18 | 109 |
| Paeng | 9,919 | 5,129 | 10,306 | 822 | 348 | 69% | 16 | 81 |
| Kikay | 10,515 | 5,407 | 12,002 | 1,234 | 633 | 64% | 15 | 98 |
| Karding | 16,910 | 8,690 | 17,636 | 1,346 | 560 | 65% | 21 | 102 |
| Manoy | 9,906 | 5,206 | 10,450 | 851 | 370 | 69% | 12 | 81 |
| Tere | 9,759 | 5,080 | 10,414 | 894 | 405 | 67% | 17 | 102 |
| Pamela | 10,117 | 5,384 | 12,216 | 1,458 | 945 | 70% | 33 | 91 |
| Domeng | 15,500 | 7,752 | 9,834 | 115 | 3 | 67% | 1 | 81 |

The scrap count here differs from the 1,625 in `RETOPO_PLAN.md`, because this script joins points in a slightly different way. The size of the fault is the same.

**True for all twelve** [M]

- One material, one mesh, two blink shapes, at most 4 bones on a point, no point without weight. This base is good. Keep it.
- 16 of 16 twist bones carry no weight.
- The face gets the same texture detail as the sole of the foot. Between 4 and 7 pixels for each cm at 1024.
- The roughness map is one flat value, about 0.88 with a spread of 0.01 to 0.03. It holds no material information.
- No vertex colors.
- 72 to 90 percent of the triangles pair back into quads. The rows are partly still there.
- Only six heroes have a normal map in the Unity folder: Narda, Jumong, Inggo, Jopay, Oriang, Domeng. It is weak. **Correction in version 2:** the `export_ue5` folder has twelve files, but eleven of them are blank, one single flat color. Only Domeng's holds detail. So Paeng, Kikay, Karding, Manoy, Tere and Pamela have no normal map anywhere.
- LOD1 and LOD2 exist, at half and a quarter. They are automatic cuts.
- Dark share: Inggo has 12 percent of the texture under 45 of 255, Jopay, Pamela and Narda 9 percent.

**Joint test, thickness kept in the bend, left and right** [M] with `joint_check.py` of the map skill. Compare the rows, do not trust one number: this tool moves with its settings.

| Hero | Elbow 100 | Knee 110 | Wrist turn 80 | Shoulder 70 | Hip 90 |
|---|---|---|---|---|---|
| Narda (old) | 70 / 47 | 46 / 50 | 81 / 79 | 75 / 78 | 55 / 52 |
| Jumong | 48 / 58 | 49 / 58 | 81 / 78 | 61 / 72 | 60 / 62 |
| Inggo | 61 / 64 | 61 / 61 | 78 / 81 | 84 / 87 | 58 / 58 |
| Jopay | **36 / 44** | 57 / **37** | 82 / 78 | 70 / 78 | 58 / 59 |
| Oriang | 64 / 67 | 54 / 53 | 80 / 83 | 76 / 95 | 52 / 52 |
| Paeng | 48 / 48 | 68 / 62 | 83 / 79 | 94 / 89 | 62 / 66 |
| Kikay | 64 / 45 | 46 / 62 | 81 / 81 | 69 / 68 | **42 / 47** |
| Karding | **37 / 44** | 47 / 46 | 80 / 80 | 80 / 80 | 50 / 44 |
| Manoy | 66 / 47 | 59 / 52 | 80 / 78 | 92 / 96 | 59 / 54 |
| Tere | 60 / 67 | 64 / 63 | 87 / 79 | 75 / 72 | 49 / 59 |
| Pamela | 67 / 74 | 53 / 53 | 82 / 82 | 72 / 59 | 57 / 58 |
| Domeng | 62 / 60 | 61 / 61 | 83 / 79 | 90 / 87 | 51 / 57 |

Left and right differ a lot on one hero. An artist would not do that. It is the mark of automatic work.

**Bodies** [M], rough. The chin is found by script, and tall hair counts in the height, so read it as a hint.

| | Lowest | Highest |
|---|---|---|
| Heads tall | 3.7 Jopay | 5.3 Narda |
| Hip height | 51.5 cm Jopay | 65.8 cm Kikay |
| Shoulder joint width | 19.3 cm Kikay | 31.7 cm Domeng |
| Hand length | 11.0 cm Pamela, 11.3 cm Domeng | 16.6 cm Jumong, Inggo |
| Foot length | 15.3 cm Narda, Inggo | 24.4 cm Domeng |

Twelve children can have twelve bodies. That is good for the outline. But a hand of 11 cm next to one of 16.6 cm is not design, it is chance.

**The new Narda, v43, on the same test** [M]

| | Old | v43 | Goal |
|---|---|---|---|
| Quads | 0% stored, 81% can pair | 79% real quads by face, 15,000 triangles | 90% or more |
| UV scraps | 1,366 | 644, of which 489 tiny | 60 or fewer |
| Points after UV cuts, real points = 1 | 2.01 | 1.45 | 1.20 or less |
| Sheet used | 54% | 53% | 75% or more |

Her sheet now shows a real shirt, arms, skirt and face. It is still not good enough: the face is upside down and cut at the eyes, and two rows of hair and slipper scraps sit at the edge. Those are the next UV work, not something to leave.

The older notes per hero (ears, stains, seams, brands) stay in `Docs/CHARACTER_POLISH_PLAN.md`.

### 4.1 Second measuring round, version 2

| Hero | Never seen at rest | LOD1 outline kept, worst side | LOD2 outline kept, worst side | Wrong color at 64 px, share of surface | Light and dark spots on the face, now | With smoothed normals |
|---|---|---|---|---|---|---|
| Narda (old) | 13% | 99.1 | 99.0 | 20% | 12.3 | 8.7 |
| Jumong | 20% | 96.5 | 98.4 | 22% | 12.6 | 9.4 |
| Inggo | 28% | **94.2** | 98.3 | 25% | 6.6 | 4.1 |
| Jopay | 27% | 98.3 | 97.6 | **32%** | 4.1 | 3.1 |
| Oriang | 14% | 98.6 | 98.0 | 25% | **13.6** | 5.6 |
| Paeng | 13% | 96.1 | 98.5 | 5% | 10.9 | 7.3 |
| Kikay | 12% | 95.4 | 97.8 | 13% | 9.2 | 5.5 |
| Karding | 19% | 98.5 | 97.1 | 11% | 8.2 | 6.0 |
| Manoy | 9% | 97.2 | 98.6 | 10% | 6.7 | 4.5 |
| Tere | 13% | 95.0 | 97.6 | 6% | 6.1 | 4.8 |
| Pamela | 5% | 97.5 | 98.4 | 9% | 7.1 | 4.4 |
| Domeng | 1% | 98.0 | 98.8 | 8% | 9.4 | 4.5 |

How I measured [M]: *never seen* sends rays to 96 directions from each triangle, in the rest pose only. *Outline* compares black pictures from 8 sides, hero 190 pixels tall. *Wrong color* compares each small texture size with the same size built only from real texels. *Spots* counts separate light and dark patches on the face, average of 18 light directions, so 2 is the best possible number.

**More facts from this round** [M]

- **Points double only because of the UV scraps.** No hero has a hard edge. Clean UV is the whole cure.
- **Eight heroes are mirror twins**, left and right equal within 0.1 cm. Oriang and Jopay are the least equal.
- The mesh center sits 0.25 cm beside the pelvis bone on Narda, Jumong, Inggo, Kikay, Manoy and Tere, 0.55 on Paeng and 0.70 on Oriang. Mirror about the real mesh center, not about the bone.
- **Tere's arms and legs are 12 to 14 L darker than the face.** That is one child in two skins. Her face is too light, not her arms too dark. Inggo's hand back is 20 L darker. Look first, it may be a glove or paint.
- Jopay's four fingers are equally long, with the little finger the longest. Karding's index finger is longer than the middle one.

---

## 5. Macro: design, outline, body, light and dark, color

### 5.1 Outline

- Fill the hero with black, 64 pixels tall, from behind, in the idle and in the run. Who is it, and where is the front? Both answers must come in a second.
- Each hero has **one signature shape** above the waist: Narda's long hair and headband, Karding's cape, Tere's cap. The shape must live in the back view, because that is what the player and the team see.
- Large, middle, small: one large form, two or three middle ones, a few small ones. Three forms of the same size look like noise.
- Straight against curve. A straight shin front against a round calf. A flat back of the sleeve against a round front. Two parallel curves make a sausage.
- Limbs taper. Never two equal cylinders.
- Leave clear holes: between arm and body, between the legs, under the hair. They close first at small size.
- Hit fairness: the head, chest and leg size seen from the front stays close between heroes. The exact game hit shapes belong to the game side. Report large sleeves, capes and hats to them.

### 5.2 A child's body

Kalyeah heroes are children of about ten. They are not small adults and not dolls.

| Rule | Value | Source |
|---|---|---|
| Heads tall, real child of 1.30 m | 6.8. The head is 19.1 cm high | [A15] [M] |
| Heads tall in drawing books | 6 years about 6, 12 years about 7. Stylized children 4 to 5 | [E4] |
| Our range | **4.3 to 5.2 heads with hair**, chosen for each hero and then fixed | [G] |
| Upper arm | At 1.30 m nearly equal to the forearm, 19.2 against 18.8 cm around. In older, heavier girls 22.5 against 20.2. Never thinner, also not in the bend | [A15] [A2] [U] |
| Hands and feet | A little large, limbs soft and round, no hard muscle lines | [E4] [G] |
| Hand length | Real 14.2 cm. For our style 14 to 15.5 cm | [A15] [G] |
| Foot length | Real 20.4 cm, a second study gives 20.0. Slippers a little longer | [A15] [A16] |
| Elbow | At the waist line. Wrist at the top of the thigh | [G] |
| Belly and back | A soft belly and a small arch in the back. The rib cage and the pelvis are two forms with a soft part between | [G] |
| Neck | Thin and short, leans forward. Never a pipe standing straight up | [G] |

Bony points that must show, even through soft flesh: collar bone ends, elbow point, wrist knob on the little finger side, kneecap, shin edge, both ankle knobs (the inner one higher), heel. These hard points are what stops an arm from looking like slime.

**Every pose keeps bodies modest and childlike.** No adult curves, no tight cloth. Shorts go under every skirt.

**The real child, 1.30 m tall** [A15] [M]. I calculated this from the raw list of 3,900 American children measured one by one (published 1977). I used the 859 children between 1.20 and 1.40 m. They are 8.8 years old in the middle. Filipino children reach this height a little later [E13]. All in cm, around the limb at bare skin.

| Size | Real child | Normal spread | Our old heroes, bare or tight | New Narda v43 |
|---|---|---|---|---|
| Upper arm, around | 19.2 | 2.0 | 19.6 to 23.9 | 19.6 |
| Forearm, thickest | 18.8 | 1.3 | 18.6 to 23.2 | 17.5 |
| **Wrist, around** | **13.0** | 1.0 | **14.8 to 19.5** | **10.2** |
| Calf, thickest | 26.1 | 2.0 | 27.1 to 31.4 | 27.3 |
| Ankle, around | 17.6 | 1.4 | 18.0 to 22.3 | 17.1 |
| Neck, around | 27.2 | 1.5 | 19 to 29, hair and collars disturb | not measured |
| Hand length | 14.2 | 0.6 | 10.5 to 16.5 | 13.5 |
| Hand width | 6.5 | 0.3 | | |
| Index, middle finger, thick | 1.2, 1.25 | 0.07 | 1.4 to 2.5 at the cleanest finger | 1.23, 1.21 |
| Thumb, thick | 1.56 | 0.08 | 1.9 to 4.3 | 1.53 |
| Foot length, width | 20.4, 7.9 | 0.7, 0.5 | | 21.4 with slipper |
| Shoulder points, apart | 28.5 | 1.1 | joints 19.3 to 31.7 | |
| Hip width | 22.8 | 1.3 | | |
| Head width, height | 14.2, 19.1 | 0.5, 0.9 | | |
| Knee height, hip point height | 33.7, 65.4 | 1.4, 1.9 | 28.6 to 36.8, 51.5 to 65.8 | 34.8, 63.7 |
| Chest, waist, hip, around | 64, 58, 66 | 4, 6, 5 | cloth | cloth |

Domeng is a heavy child by design, so his limbs are not in these ranges. Oriang and Kikay wear long sleeves or wide trousers.

**Read this table as a compass, not as a target.** Our heroes have big heads, so everything else is a little shorter. But three things are true for a real child and for a good drawing:

1. **Taper gives the limb its life.** Forearm divided by wrist is 1.45. Calf divided by ankle is 1.49. Old Narda has 1.25 at the arm, Manoy 1.26, Pamela 1.31: a tube. New Narda has 1.72: her wrist is 22 percent thinner than a real one and needs about 12 cm around.
2. **The upper arm bone is longer than the forearm bone**, about 1.25 to 1. Jopay has 0.89, Pamela 0.94, Karding 1.06. Such an arm looks wrong in each run, and no clip can cure it. Jopay's right forearm is also 2.4 cm longer than the left one, Jumong's 1.4 cm.
3. **Waist and chest differ little in a child**, 58 against 64 cm. A narrow waist makes a small adult.

**Corrected in version 4:** the finger lengths of Narda v44 match a real child, but the hand does not look like a hand. The user rates it -1 [U]. Right lengths prove nothing about roots, palm, web, thumb and fist. The full rules are in `HAND_STUDY.md`. All heroes of the same size share the new hand.

### 5.3 Light and dark

Valve writes it for its own heroes: "darkest at feet/lower body to lightest at the upper body and head". Contrast is higher at the upper body and lower at the legs. No pure black or white [S6]. The VALORANT pictures go the same way from head to legs. Their legs and feet are about equal [M].

Our heroes do the opposite, all twelve [M]. Part of it is real: black Filipino hair and light slippers.

**We do not lighten skin and we do not bleach hair.** We use these tools:

1. Slippers, socks and shoes one or two steps darker, less contrast.
2. The shirt gets a soft gradient, darker at the hem.
3. Light next to the face: collar, headband, towel, earring, teeth, eye whites.
4. Hair gets a broad soft shine band, so its form reads.
5. The strongest light and dark contrast of the whole hero is at the face and collar.
6. Lower skin gets a slightly deeper tone by the same gradient, no more than 6 L [G].

| Zone, base color only | L goal [G] |
|---|---|
| Face | 50 to 68, by the hero's own skin tone |
| Hair | 18 to 32, with a shine band to 45 |
| Shirt | 35 to 85, top lighter than hem by 5 to 10 |
| Shorts, skirt | 25 to 50 |
| Shoes, slippers | 22 to 42 |
| Nothing on the hero | Under 12 or over 93, except tiny dots in the eye |

### 5.4 Color

- Three color areas and one accent, about 60, 25, 10 and 5 percent.
- Small areas carry the highest saturation. Saturation falls toward the legs [S6].
- New colors come from mixing the hero's own colors, so the set stays one family [S6].
- Two heroes of one team must not share both outline and main color.
- Check in grey first. If the hero falls apart in grey, color cannot save it.
- Check with a color-blind filter, mainly red against green.

### 5.5 Twelve outlines next to each other

I laid the black shapes over each other, from the front and the back, at the same height [M].

| Most alike | Same area |
|---|---|
| Manoy and Paeng | **91%** |
| Tere and Paeng, Tere and Manoy | 87% |
| Paeng and Jumong | 83% |
| Kikay and Jumong | 82% |
| Karding against the others | 56 to 72%, the best outline of the set |

Jumong, Paeng and Manoy are one plain boy in shirt and shorts three times. Tere's cap only shows from the side. These read well: Narda's long hair, Inggo's spikes, Jopay's bag, Oriang's wide trousers, Karding's cape, Pamela's pigtails, Domeng's wide body.

**Rules**

- **Goal: no pair over 80 percent** at rest from behind [G]. Change the hair, the bag, the pose and the shorts first, never the child's body for its own sake.
- **Name three anchors for each hero** and keep them in every costume. The Marvel Rivals team keeps outline, logo, main weapon and colors as anchors [A17].
- **Judge the hero in a group.** TF2 heroes stay easy to read next to each other because small choices repeat, such as one way to draw noses, and because each has one large splash of color [A18].
- **Order of reading, by Valve: team, then person, then held weapon.** Color tells the team. Outline, body and shoes tell the person. The strongest contrast sits at chest height, where the weapon is [S12]. For us: face, collar and hands form one bright band, because our heroes hold a stone, a slipper or a slingshot there.
- **Folds repeat the outline.** Valve chose inner lines that echo the outer shape [S12].
- **Work out the design in three-quarter view**, with shadow shapes only, then paint over a screenshot and match the model to the painting [S12].
- **The back is the front.** Epic: the back of the player character is the view that players see the most, so design it on purpose. Do not let a tool invent it [S13].
- **Eyes set the age.** Larger eyes placed lower in the head look younger [A19].
- **Rest areas:** calves and arms stay calm. Detail everywhere is as good as no detail [A19].
- **Filipino faces are not one face.** One study gives a mean nose index of 86, a broad nose [E14]. Do not let a tool slide every hero to the narrow anime nose.

### 5.6 How many pixels do we really have

The map code says: normal camera 2.40 m behind at 56 degrees, shoulder aim 1.90 m at 48, sights 1.50 m at 40. From that [M]:

| Screen of 1080 lines | Pixels for each cm | Whole hero | One eye, 3.5 cm |
|---|---|---|---|
| Normal play | 4.2 | 550 | 15 |
| Shoulder aim | 6.4 | 830 | 22 |
| Sights | 9.9 | larger than the screen | 35 |
| Enemy 10 m away | 1.0 | 132 | 4 |
| Enemy 20 m away | 0.5 | 66 | 2 |

With 720 lines all numbers fall by a third.

- A line thinner than 0.5 cm is under 2 pixels in normal play. It flickers. Make it wider or leave it out.
- The body needs 4 to 6 texture pixels for each cm. The face needs about 10, for the sights and the menu.
- At 20 m a hero is 66 pixels tall. Only outline, large color and motion are left. That is why 5.5 comes before any detail.

---

## 6. Blockout

The step I am most tempted to skip, and the one that decides most.

1. **Model sheet first.** For each hero one page of numbers: height, heads tall, hip, knee, shoulder width, hand, foot, head width, largest hair width. The numbers come from the present hero plus the fixes in section 5. Write them before touching a point.
2. **Grey forms only.** Rib cage, pelvis, head with a jaw wedge, limbs as tapered forms with a flat side, hands as mitts with a thumb, feet as wedges. Clothes as thick shells.
3. **Pose the blockout** in five poses before any detail: idle, run, crouch, knee slide, throw. A body that only looks right in the rest pose is wrong.
4. **Compare** old and new from 8 sides as black shapes on top of each other. Identity must hold.
5. **Bones in the volume.** Put the skeleton in and look where each pivot sits (section 9). Moving a form is cheap now.
6. **Planes.** Cut the large turns: front, side and back of the head, cheek plane, front and side of the thigh, top of the foot. VALORANT forms are clear planes with soft turns, not balloons and not crystals [V].
7. **Gate:** the user sees the grey blockout, or I judge it against the old hero without labels. No retopology before it passes.

**Order of sculpt work from artists who made VALORANT style figures** [A3] [A4]: base from simple forms, stay on the low levels as long as possible, go up only when needed, then harden the edges at cheekbone, nose and lips. The face takes the longest. Folds are "precise and smooth, with direction". Break the symmetry late and on purpose.

---

## 7. Parts and layers

- Work with **separate parts, join at the end** into one mesh and one material. Unity says one skinned mesh for each character, because two can nearly double the cost [S7].
- Parts for a normal hero: head with neck, eyes, teeth and tongue, hair, body skin that shows, shirt, lower cloth, under-shorts, shoes, hard items (glasses, buckle), soft items (pouch, towel, rope).
- **Two parts never share a point** unless they are one material in real life. Narda's hair and shirt shared one point. Domeng is one single piece, so his neck pulls his mouth.
- Hidden skin: remove it where the cloth can never open. Keep it under skirts, capes, wide sleeves and wide shorts.
- Overlap: skin goes 1.5 to 2.5 cm under the cloth edge, so no hole opens in a pose [G].
- Cloth thickness: a visible edge gets a real fold inward of 0.8 to 1.2 cm, one row deep [G].
- Gap between cloth and skin 0.4 to 0.8 cm for tight cloth, more for loose cloth [G]. Less will flicker or cut through.
- Order of layers from inside: skin, under-shorts, shirt, lower cloth, belt or rope, bag. Write which layer wins, and test that order in every pose.
- Mirror work: build one side, mirror it, then break symmetry with parting, pocket, strap and wear.
- No doubled items. Narda had two pairs of glasses and two necklaces [U]. A script lists all parts by name and position, and a person looks at the front view.
- No brand, no known team, no TV art. Write own lettering as vector shapes.

### 7.1 Parts that Epic warns about [S13]

- **Hair below the neck moves with the body, not with the head**, when a tool sets the weights. Narda, Tere and Pamela have such hair.
- High collars, capes, tails, large bags and things in the hand give trouble. Make them as own parts, with own bones.
- Glasses and tiny details come out bent. Build them by hand, on a mirror line.
- Know the right name of each cloth and material before you describe it: baro, saya, tapis, salakot, tsinelas, bakya.

### 7.2 Body under the cloth

- Split the body into zones that the game or the export can hide: head, trunk, arms, hands, legs, feet. Covered skin is then gone, so it cannot poke through [A20].
- Cloth overlaps, it never ends edge to edge: shorts go up under the shirt, the wrist goes into the sleeve, the foot into the shoe [A20].
- Keep a skin strip of 2 to 3 cm inside each opening, so no hole shows when an arm lifts [G].

---

## 8. Mesh and retopology

### 8.1 Truths

- The phone draws triangles. We **build** in quads because rows make weights, UV and LODs clean, and we **cut to triangles once** at the end, so bake, Blender and Unity agree [S8].
- "Make every triangle count": it helps the outline or it helps the bend [S8].
- Avoid long thin triangles. They shade wrongly in motion [S8].
- Detail has a gradient too: fewest at the feet, most at head and upper body [S8].
- One-click quad tools do not know where a body bends. The best of three automatic tools finds 36 percent of an artist's loops [A5]. My own trial with QuadriFlow moved the arm by up to 3.5 cm.
- **Quads alone are not the goal. Closed rings are.** A mesh can be 100 percent quads and still have rows that run across the eyelid. See 8.12.

### 8.2 No triangle limit

**There is no triangle limit [U].** The user removed it on 2026-12-24 and calls it a bad project law: it made hair, hands and cloth poor to save numbers that nobody sees. Each part gets the points that its outline, its bend and its drape need.

What stays is common sense, not a law:

- No points that do nothing: no hidden faces, no dense flat areas.
- Lower versions (LOD1 to LOD3) carry the far view. Enemies far away never use the full mesh.
- The real test is the frame time on the budget phone. If a phone is too slow, measure first which part costs it, then act on that part.

For reference only, Narda after this change: about 39,400 triangles with hair, rope, pouch and slingshot. The table under this line is an older guess of shares and binds nobody.

**Share for a normal LOD0** [G]

| Part | Triangles |
|---|---|
| Head and neck | 2,400 to 3,000 |
| Hair | 1,800 to 2,600 |
| Two hands | 1,500 to 1,900 |
| Arms | 700 to 900 |
| Shirt | 1,200 to 1,600 |
| Lower cloth | 1,000 to 2,300, a skirt or cape at the top end |
| Legs | 900 to 1,200 |
| Feet and shoes | 900 to 1,200 |
| Items | 700 to 1,200 |

### 8.3 Rings at the joints

| Place | Rows | Direction | Micro rule |
|---|---|---|---|
| Elbow, knee | 3 at least, 5 for the own hero | Around the limb, opening like a V toward the outer side | No row exactly in the middle of the inside. One on each side of the crease, or the joint gets thin [A6]. Extra rows on the outer side |
| Wrist | 3, plus 3 rows in the forearm for the turn | Straight around | Rows match the twist bones |
| Finger joint | 3 on top, 2 below | Around | Top row sits on the knuckle. 8 sides, 6 for LOD1 |
| Thumb root | Rows fan from the wrist | Follow the fold of the ball of the thumb | The web to the index finger needs 2 rows, or it tears |
| Shoulder | 5 to 7 | Around the deltoid and through the armpit, slanted | A real closed armhole ring on the shirt, and the same ring on the arm below |
| Hip | 4 to 6 | V at the groin, more rows behind | Under-shorts and thigh share the rows |
| Ankle | 3 | Slanted, high behind, low in front | Heel cord keeps its own column |
| Toe joint | 2 | Slanted as the toes run | A slipper bends here and nowhere else |
| Neck | 4 | Low in front, high behind | Meets the collar on a row, not in the middle of a face |
| Waist | 4 to 5 | Around | More on the sides, where the bend folds |
| Eye | 3 rings | Around the opening | Upper and lower lid have the same number of points |
| Mouth | 3 rings | Around the lips | Corner has one point that all rings pass |

The V rows and the extra outer rows are from Arc System Works [A6]. The fact that a bent tube keeps its form with two triangles in the hollow and a real point on the outside is shown on Polycount as well [V] [A7].

### 8.4 Between the joints

- Limbs 8 to 12 points around. The number stays the same along the limb.
- Few rows between joints. A straight shin needs two.
- Poles, the points where 3 or 5 edges meet, sit on flat still skin: middle of the thigh, side of the chest, back of the hand, cheek. Never on a crease and never on the outline [A7].
- Change the count of points across a limb with a clean step in a hidden place.
- Quads stay near square, corners between 45 and 135 degrees. A slanted grid shades as a zigzag.

### 8.5 Cloth

- Loose cloth is an even grid, all cuts in one direction. Skirt columns line up with the bone chains.
- **The columns between two bone chains need weight from both,** or the leg pushes through between them. That is the open fault in the v43 crouch and idle jump.
- Where cloth lies on skin, both share the same rings and weights.
- Model a fold only when it changes the outline: sleeve edge, waist gather, skirt pleat, knee of long trousers. Paint or bake the rest.
- Hem, sleeve end and collar: one inner row and a small flat edge, so light catches it.
- Folds by fabric, pull and press, stitches: kit in `scripts/wear`, reasons in the hair and cloth library of the skill.

### 8.6 Hair

- **Corrected 2026-12-26 [U]:** single locks all over the head read as big scales. Hair is a closed cap plus 3 to 7 big smooth masses. Each mass is made of streams that start at the crown, the parting or the hairline and run without a break to the end. It splits only near the ends. A few thin strays break the outline. How, why and sources: `references/hair-cloth-library.md` in the skill, kit in `scripts/wear`.
- **Made like a prop [U]:** trace the sheet, sculpt all masses into one solid, lay it over the sheet, net, bake, paint. Every spike of the sheet keeps its place, direction and size.
- **The hair must not change the shape of the head [U].** Trace the head of a normal person behind the face (`headtrace.py`) and measure the hair from it. On the back the hair stays 2 to 3.5 cm off the head and closes in at the base of the skull. Too much at the upper back together with a hollow above the nape makes the head look long. Spikes of the sheet may stand out, the mass between them may not.
- **No bald place [U].** Real hair goes to the hairline everywhere: under goggles, bands and caps, at the temples, on the top of the ears, right behind them and down to the nape. After that the skin under it takes the root color. The nape ends in uneven clumps that lie on the neck, as on the sheet.
- **Long hair and layers:** hair is flat at the root and waves grow to the ends. Hair over a band and hair under it stand on two different surfaces. A band or bandana that sat on hair that was too deep moves in with it. Recipes: `references/hair-cloth-library.md` part 1c.
- **Narda, Inggo and Jumong have black hair [U].** Never pure black.
- No see-through sheets. They cost much on phones and sort wrongly.
- A lock starts inside the cap by 1 cm. No floating locks.
- Hair stands off the neck and collar by at least 1 cm in the rest pose, so it can move [U].
- Loops run along the lock, root to tip. The UV follows the same way.

- **Hair and items must be checked in motion, not only in still pictures.** Measure how deep each one goes into its neighbours over the whole take, then look at the worst pictures. Hair at the nape follows the neck, not only the head. A cord round the neck is lifted off skin and cloth in every picture, bones alone cannot do it [M]
- **Weight on phones:** nobody sees the inner side of a band, and a rope strand with five sides looks round. The items of Narda went from 29,300 to 15,900 triangles without a change to the eye [M]

**Worn items of Jumong.** The design stays as on the sheet, the build is new: `skill/kalyeah-prop-craft/worked/jumong_items`. The bandana keeps the outer size of the old one, so the hair still fits. The wristband and the bracelets take the bones of the old ones. The towel a player sees hangs on the hidden net of the simulation, so its motion does not change. Check after a change: `wdump.js`, `wcheck.py`, `wclose.js`, and `wornlook.js` for six close views at rest.

### 8.7 Face

- Keep the face points unless a test shows a fault. The likeness lives there.
- The eye is a separate ball or a cup, not paint on the lid. The lids have thickness, 0.15 cm.
- Eye corners: the outer one is a little higher. The upper lid covers the top of the iris.
- The jaw line is one clean row from ear to chin.
- Ears are simple: rim, bowl, lobe. Jumong's flat ear is too simple.

### 8.8 LODs

- **Do not use Unity's automatic Mesh LOD on heroes.** Unity writes that it does not look at weights or blend shapes, and that the skinning still runs on the full mesh [S9]. So it does not save the work that costs us most.
- Make each LOD by taking out whole rings and closing small parts. Keep the 3 rows at elbow and knee down to LOD1, one row at LOD2.
- Fingers: 8 sides, then 6, then a mitt with a thumb and a pointing finger at LOD2, then a simple hand.
- Straight UV borders survive the removal of points. Bent ones open seams [A1].
- The outline at the change must hold: 98 percent the same at the change distance [G].

**Our own LODs fail this test** [M]. LOD1 keeps only 94.2 to 97.5 percent of the outline on Inggo, Tere, Kikay, Paeng, Jumong, Manoy and Pamela. LOD2, the smaller file, keeps more on these seven and on Domeng. LOD1 loses whole pieces, up to 10.4 cm on Kikay, Paeng and Tere, and Inggo gets 4.1 cm flatter. Check a LOD by its outline from 8 sides, never by its triangle count.

### 8.9 Triangles that nobody sees

Between 1 and 28 percent of the triangles are hidden at rest (table 4.1). Most sit inside the head: skull and inner hair under the outer hair. Karding has 2,236 there, Inggo 1,768, Jopay 1,766. Then feet inside shoes, and Inggo's thighs under the shorts, about 1,000.

- Take them out by part, by hand, after the parts have names. Never by a blind ray test: the inside of the mouth, the eyes behind the lids and everything under moving cloth must stay.
- The saved points go to fingers, shoulders and the face.

### 8.10 Normals are a paint brush

Our shader makes steps of light and dark. A step shows every small bend of a normal as a spot. On an AI face there are many.

- Smoothing only the point normals, six soft passes, lowers the spot count on all 12 faces, for Oriang from 13.6 to 5.6 [M]. The shape, the point count and the file size do not change.
- Artists do the same: they edit normals, copy them from a simple smooth form, or smooth them over uneven triangles [A21]. Blender Studio blurs normals too, because the true shape under toon light "can very easily look quite cheap" [A22]. Arc System Works states that the smallest fault in a normal shows at once in this style [E15].
- **Warning from a real case:** one developer tried copied normals on an AI face and got dark patches between the brows and at the mouth. They went back to plain smooth normals [A20]. So look at 18 light directions, each time.
- Keep the real form at nose, lips and chin. Smooth the cheeks, forehead and jaw most.
- Give the vertex color a second job later: one channel for skin, one for "shade me earlier", as in cel shaded games [E15]. The map side must agree first.

### 8.11 The order that works for an AI builder

From the method in 16.6 [A31], fitted to our heroes [G]:

1. Rings first: eyes, mouth, nose, neck, shoulder, elbow, wrist, fingers, hip, knee, ankle.
2. Then grow rows between the rings.
3. Then bridge. Both sides need the same number of points, so choose the numbers before the first ring.
4. Fill what is left. A fill needs an even number of points around it.
5. After each region: wire over the old shape, distance in both directions, then go on. If it is worse, go back to the saved step.

**Build the eye ring on the closed lid**, just inside the fold. Then the blink closes along one line [A31].
Ears and nostrils are the known weak place of this method, because they are small in a full picture [A31]. They get their own close pictures.

### 8.12 Closed rings, a new number for the mesh

`work/measure/loops.py` follows each row of quads until it closes or stops. It gives the share of the surface that lies on closed rings. One triangle breaks a ring, so the test is strict.

Narda v43 [M]:

| Part | Quads | On closed rings |
|---|---|---|
| New arms and hands | 100% | 99.9% |
| Soles | 95% | 99.4% |
| Glasses, cord, stone, belt wrap | 100% | 100% |
| Shirt | 82% | 41% |
| Legs | 78% | 11% |
| Skirt | 81% | 9% |
| Hair | 48% | 1% |
| **Head** | 75% | **0%** |
| **All** | 79% | **24%** |

What it says: the arms are truly new. The head, legs, skirt and hair are still old triangles that were joined into quads. They look like quads in a count, but their rows are broken.

**Correction [M]:** the rows were not missing in the art. The quads of the artist can be found again exactly in the old triangles. Our own thinning step broke them. So find the old quads first, and never thin a mesh with rows by an automatic tool.

**Narda v44 [M]:** arms 99.9 percent, skirt 100, legs 80 (her own feet stay), shirt 48, head 21, all 69. Around each eye 5 closed rings of faces, around the mouth 5. Quads 97 percent.

**Count what the player sees [M].** After the legs got the girth of a real child, a counter found leg cuts in 57 percent of the pictures. The thigh stood up to 6.7 cm out of the lap. A shape for each hip, made from the measured depth, took that under 1 cm, but at full strength it flattens the thigh. So a second test sets the strength (60 percent for Narda). It colors the upper leg and looks from 8 sides: 0 percent in 8 of 11 moves. Cuts inside the folds do not matter, visible ones do.

To compare [A31], on other shapes and with their own way of counting, so only a rough guide: three classic automatic tools reach 3 to 17 percent, the best AI method 43 percent.

**Target for our heroes [G]:** arms, legs and fingers 95 percent. At least three closed rings around each eye and around the mouth. Skirt rows closed around the body. Hair rows run along the lock, so hair does not need closed rings. The total number is not a goal by itself.

---

## 9. Joints and bones

- **Keep all names, the order and the rest pose.** Every clip and the game code depend on them.
- A pivot sits in the middle of the volume, with three known exceptions:

| Joint | Where the pivot sits | Common fault |
|---|---|---|
| Elbow | A little to the back, close to the point of the elbow | Too far in front makes the point disappear. Narda's sits 1.5 cm in front, and only weights and helper bones can soften that |
| Knee | Middle of side view, slightly behind the center | Too low makes a long thigh in the crouch |
| Hip | At the ball of the thigh, a palm in from the side | Too far in tears the buttock in the crouch |
| Shoulder | Under the outer end of the collar bone | Too low makes a hanger |
| Finger | Under the knuckle, in the upper third | In the middle, the top flattens |
| Skull | Just below and in front of the ear | At the neck base, the nod is a hinge |

- Elbow and knee have a small bend of 1 to 3 degrees in the rest pose, so they know the way.
- One hinge has one axis. The three joints of one finger share it, the thumb has its own.
- **Use the 16 twist bones.** Section 10 has the shares.
- The collar bone moves with the arm. Of a full arm lift, the shoulder blade gives about a third, and more in children [A2]. An arm that lifts alone is the "shoulder injury" look.
- Do not add bones for beauty. A helper bone is allowed when a deep bend fails with good rings and weights. First choice: one half-angle bone at the elbow and at the knee, which turns half as far as the joint and pushes out a little [E5]. All 12 heroes would share it, and the game side has to agree first.
- Unity: more bones cost time, unused ones are nearly free, one root, at most 4 for each point [S7].

**Limits for clips** (from `BODY_STUDY.md`, with sources there): elbow 0 to 150, knee 0 to 142, hip 135 forward and 20 back, wrist about 60 to 80 each way, forearm turn 81 and 90, foot up 17 free and 30 to 40 with weight, foot down 57. The knee and the elbow bend one way only. An anime pose may break a limit for two frames. A held pose may not.

### 9.0 From the thumb to the torso: how the chain shares a motion

Audit of all 11 clips with `work/ready/chain.js` [M]. The limits come from `BODY_STUDY.md`.

| Place | Before | Now | Rule |
|---|---|---|---|
| Hips against chest, turn | 74 degrees | 43 | Soft limit from 26, never over 44 [G] |
| Back bones | Each took one fifth of everything | Low back bends 51 percent in two joints, rib cage turns 62 percent in two joints | The waist bends, the chest turns |
| Neck turn | 51 | 29 | Follows from the chest |
| Wrist, jump between frames | 20 degrees | 1 | The wrist follows the forearm late and soft |
| Forearm turn | Fixed | 21 degrees with the arm swing | Palm in at the front, palm back behind |
| Wrist sideways | Fixed | 1 to 12 degrees to the little finger | A straight wrist looks like a doll |
| Forearm and wrist, around | 97 to 101 percent | 98 to 101 percent | Flesh keeps its size |
| Shoulder girdle | 13 degrees up at an arm lift of 97 | Same | Was right, not touched |

The clips of the gray kid stay the same. The new rules only work when a hero has `flow` in its data.

### 9.0b Shooting with a slingshot, combined with every move

The ammo is the glowing blue berry with stem and leaves, for every hero [U]. It replaces the stone completely. Its model lives on the branch `claude/berry-polish`. The near version sits in the hand and in the leather, the light version flies. The stone on the necklace of Narda stays.

The user set these rules [U]: 7 berries, then a reload of 3.5 seconds with the hand in the waist pouch. She must really aim with her eyes. Every shot has its own stretch, but the rhythm is as fast as an archer's.

| Phase | Seconds | What the body does |
|---|---|---|
| Grab | 0.15 | The hand goes to the leather of the slingshot. The bow arm is bent |
| Draw | 0.23 | Push and pull: the bow arm goes out while the other hand comes to the cheek |
| Aim | 0.30 | The left eye shuts, the brows go in and down, the skin between them folds, the right eye stays on the line and does not blink |
| Let go | 0.20 | The bands snap past the fork and settle. The hand opens and goes back 5 cm |
| Reload | 3.5 | The hand goes from where it is to the pouch, two fingers feel inside for 2.4 seconds, then the arm falls back into its own swing. No berry shows and nothing is put on the slingshot [U]. The head bows to the pouch first and then looks ahead. The left arm keeps the motion of the move [U] |

- The head goes to the line, not the line to the head. The fork stands in front of the open eye, the leather lies at the cheek under it.
- Pose the hands from the slingshot: first the fork on the aim, then the left hand from the fork, then the right hand on the leather. The gap from finger to leather is 0.00 cm in every shot.
- The slingshot turns 84 degrees in the hand between carrying and aiming. The grip for walking and the grip for aiming are not the same.
- Arms and head shoot, legs and hips keep their own move. So one shot fits every move, on the ground and in the air.
- A helper that keeps hands out of the skirt must let go while she aims. Ours pushed the bow arm 10 to 15 cm off and the shot flew 23 degrees wide. Now it stays within 5 degrees of the aim [M].
- At each change of phase start from where the hand is and let the gap melt away in 0.16 seconds. Otherwise the hand jumps.
- Blend weights of an arm start and end softly. A straight ramp that turns round in the middle of a move makes the hand jerk: 15 cm before, 8.6 cm at most now, in the 0.15 second grab [M].
- The closed eye goes with the whole face: brows 0.6 cm in and 0.8 cm down, two upright folds and two short folds at the root of the nose, the cheek under the closed eye up 0.3 cm. The folds sit in the free channel of the wrinkle picture `w2.png`. Made by `new_mesh/frown.py`.
- Check with `work/ready/sc.js`.

**The form of a shot** [U] [M], from a photo of a slingshot shooter that the user chose. It overrides the pull behind the ear and the 160 degree bow arm in the notes below:
- The body stands side on and upright, only the head turns to the target.
- The slingshot lies sideways: one tip above the other, back of the bow hand on top (`cant` 82 degrees). The bands turn a quarter so their wide side stands upright.
- The bow arm is almost straight, 167 degrees when she stands, with the elbow to the outside, not down. An elbow that points down twists upper arm and forearm against each other (82 and 64 degrees, now 27 and 6).
- Forearm, wrist and bow hand are one line [U]. Turn the hand round the handle until the wrist is straight: 7 degrees off at most, before it was up to 21.
- The chest stays upright over the hips, also in a slide, a jog backward or a jump [U]. If the chest leans back with the hips, the shoulder sinks, the hand stays at the cheek and the pull arm folds and twists. The hips and legs keep the lean of the move.
- The hidden end of the arm inside the sleeve is slimmer, or it comes through the shirt when the shoulder pushes. Test: `work/ready/sp.js`.
- The pull hand lies at the cheek beside the mouth, 2 to 3 cm under the nose tip. Its back reaches to under the ear.
- The elbow of the pull arm is level with the hand, within 5 cm in all moves. Elbow, hand, bands and fork make one line.
- The fork is at the height of the pull hand, so the bands run level.

**The bow arm** [U] [M]: a bent bow arm looks weak. At full draw the elbow opens to about 160 degrees (it was 132), never fully locked, and the left collar bone pushes the shoulder 2 to 3 cm forward. The push comes late in the draw, so the pull hand keeps its path (within 0.5 cm). Do not turn the chest for it: that moves the right shoulder too. Tests: `work/ready/el.js` for the elbow, `work/ready/rk.js old_core.js new_core.js` for the side that must stay.

**The pull arm** [U] [M]: pull to just behind the ear, at the height of the nose tip. Take that height from the nose in the world, because a tilted head lifts a point beside the ear by about 3 cm, and a high hand bends the wrist. The elbow goes far back, level with the hand, so hand, forearm and bands make one line. One fixed elbow direction works only for one lean of the body: it bent the wrist up to 63 degrees in the slide. Look round the circle of the elbow in every frame and take the place where the forearm runs on in the line of the bands. The wrist then stays under 20 degrees in all moves. Do not let elbow and hand each follow the other, they run away and flip. Test: `work/ready/pa.js`.

**No wrung arm** [U] [M]: hand and elbow can be in the right place and the arm still looks broken, because the roll is hidden in it. Our forearm was turned 112 degrees round its own bone; a real one turns about 80 to 90. Choose the turn of the hand that keeps the roll low: palm down, thumb to the ear, 54 degrees at full pull, 74 at most in all moves. Shoulder down: take 14 degrees of lift off the collar bone while she pulls. The elbow stays low while the hand reaches for the pouch, it rises only with the pull. After the shot the hand comes down in an arc to the front, not straight down past the shoulder. Look at every second frame from two sides, not only at full draw. Tests: `work/ready/roll.js` (frame by frame), `work/ready/tm.js` (worst values).

**The reload hand** [U] [M]: aim at the opening of the pouch, not at the middle of the pouch. The hand comes from above, the knuckles stay over the rim, index and middle finger go straight down 1 to 2 cm, ring and little finger stay folded, the thumb stays at the rim. A hand that only comes near the pouch pushes its fingers through the front wall. Measure the finger tips in the space of the pouch (`work/ready/dig.js`) and look from the front and from the side.

### 9.0c A skirt no leg can pass

The first repair moved the guide of the cloth again and again, one case at a time. That never ends. The rule now is about the cloth itself: it cannot be passed, it cannot tear, it stretches a little, and then it takes cloth from its loose sides. What does the work:

1. **Legs and cloth move together in small steps.** A fast knee crosses 8 cm in one frame and jumps over the cloth. In small shared steps it meets the cloth and pushes it.
2. **Every thread has a hard limit:** 1.05 of its length inside the solver, 1.35 at the end of the frame. Over the limit the neighbours must follow. That is the borrowing from the loose sides.
3. **The threads speak last.** Contact first, then the limit. The other order tears the cloth into spikes, up to 14 times its length.
4. **The guide only leads.** It pulls softly, 8 percent, and lies in front of the leg as a sloped tent.
5. **When a knee shoots up faster than cloth can pass the pull on,** the whole skirt follows the guide for that moment: from 7 cm of knee travel in a frame the pull grows from 8 to 70 percent. The knee slide needs this for three frames.
6. A drawing safeguard stays: knee and thigh skin is drawn as if it lies 14 cm deeper. Not near the floor, where she kneels.

7. **The leg shape must cover the whole leg.** Ours had a hole at the ankle and bare spheres for the feet, so the heel and the green sole came through the green cloth. Now there is an ankle ball, balls between foot and toes, and a ring of 14 small balls along the edge of each sole, taken from the real mesh.
8. **A hem that hangs above its place falls faster:** the pull down grows to 50 percent. Otherwise the skirt stays up when she gets up from the slide.

Results without the safeguard, eight sides, skin above 30 cm at rest [M]: 0 square cm in the knee slide and the crouch walk, 2 in the running jump, 5 to 6 at worst in the quick step back and the film takes. Longest thread 1.3 to 1.6 times, 1.85 for one frame in the knee slide.

Check with `bare.js` and `strain.js` in `work/ready`, and look at pictures of the worst frames. Prove the check too: `PUSH=-14` moves the legs forward on purpose, and the number must jump. Cloth of the far side, seen under a raised hem, is not a leg through the skirt. A number that says "fine" while the picture shows a knee is a wrong check: ours missed a bare knee tip because it looked only straight above and below each point, and it missed the heel because it skips everything lower than 30 cm. For ankle, heel and sole look at pictures from behind.

The cloth is heavy: about 30 ms a frame in one JavaScript thread on a desktop core. A phone needs a lighter version, fewer points or Burst code [G]. Not built yet.

### 9.0d Where the arm begins

The upper arm looked joined to the chest. Two causes:

- **The joint sat 7 cm under the skin of the shoulder.** A body has it 3 to 4 cm under. It is 2.4 cm higher now. Only the rest place changed, names and order did not.
- **The collar bone did not follow guided hands.** When a hand is placed on the slingshot, the arm goes up and the collar bone stayed down. Now it always follows the real direction of the upper arm and does about a third of the lift.

After a joint moves, compute the hinge of the elbow, the rest bend and the turn of the forearm again, with the same definition as before. A hinge made from upper arm and forearm fails, because at rest the arm is almost straight and the answer is noise. Ours threw the drawing hand 20 cm off until this was fixed [M].

Check with `shaud.js`: in both film takes the joint never sinks more than 0.2 cm under its rest height.

### 9.1 The twist bones, now proven

I read 36 clips of Narda, Jumong, Kikay, Karding, Tere and Domeng: idle, run, walk, hold, shoot, reload. **All 16 twist bones turn 0.0 degrees in all of them**, while the hand turns 80 to 93 degrees in the reload [M].

So three steps belong together, and one alone is worthless:

1. Weights on the twist bones (section 10).
2. Something that turns them: written into the clips at export, or a small rule in the game. For our own new clips the export can do it, and no game script has to change. **Export first** [G].
3. A test: turn the hand 80 degrees and measure the wrist.

### 9.2 Pivots, measured

How far the middle of the flesh lies from the bone, seen from the side [M]. Minus means the bone sits too far in front.

| Joint | Good, within 0.7 cm | To move or to soften |
|---|---|---|
| Elbow | Most heroes | Narda -1.1, Karding -1.2 and -0.9, Jopay left -2.2 but right 0, Domeng +0.8 |
| Knee | Most heroes | Karding -2.9, Jopay -2.3 and -1.2, Jumong -1.2, Domeng -1.1 |

The rest pose is fixed because all clips depend on it. One developer moved the joints of a hero to the right height and kept every name, parent and turning axis. All 76 clips still worked, because the clips store turns and not places [A20]. So moving a pivot is possible. Test it on Karding's knees, on a copy, before anyone decides.

### 9.3 A person in the motion

All tested heroes play the same clips with the same angles: 52.6 degrees at the upper arm in the run, for all [M]. Only Domeng differs a little.

- The Marvel Rivals team begins a hero with idle, run and jump, because these set how this person moves. Skills come after [A17].
- We do not need twelve full sets. Start with three small things for each hero: **the idle pose, the head and spine in the run, the hand shape** [G].
- TF2 models each hero in its own pose already in the mesh, not in a neutral one [E16]. For us the idle pose does that job.
- Seen from behind, a person is known by shoulders, tilt of the hip and speed of the arms. Not by the face.

---

## 10. Weights

**Order:** block, pose, blend, twist, cloth, clean, test.

1. **Block.** Every point 100 percent on its nearest bone. Pose it. If this already looks nearly right, rings and pivots are good. If not, go back.
2. **Blend** by ring, never by free brush. All points of one ring share one weight, except the V at elbow and knee.
3. **Length of the blend:** about one limb thickness. Shorter breaks like a doll. Longer bends like rubber, which is our slime and snake look.

**Start values** [G], for ring positions counted from the joint, in limb thicknesses:

| Ring | Weight of the lower bone, outer side | Inner side |
|---|---|---|
| 0.6 above | 0 | 0 |
| 0.25 above | 0.15 | 0.05 |
| At the joint | 0.50 | no row here |
| 0.25 below | 0.85 | 0.95 |
| 0.6 below | 1 | 1 |

The inside changes faster than the outside. That keeps flesh in front of the elbow.

4. **Twist.**

| Limb | Share of the turn |
|---|---|
| Forearm, elbow to wrist | about 0.1, 0.33, 0.66, 1.0 |
| Upper arm, shoulder to elbow | shoulder takes little, elbow all. Same steps, other way round |
| Thigh, calf | Same idea, gentler |

In our clips the twist bones do not turn at all, see 9.1 [M]. A weight on a bone that never turns does nothing. The export must write their turns.

5. **Cloth.** Tight cloth copies the weights of the skin below, then it is smoothed on its own rows. Loose cloth never copies blindly: papers on automatic weights name loose clothes, hems and fingers as the usual places of failure [E6].
6. **Hard things** follow one bone at 100 percent: glasses, buckle, stone, badge, teeth, eyeballs.
7. **Hair** follows the head. Long tips may give up to 40 percent to the upper back or to hair bones, but never to the arms.
8. **Clean.** Drop under 0.01, at most 4 bones, sum exactly 1. No left bone on the right half, except the middle strip. The old heroes have between 17 and 324 such points on a side [M]. Some are honest cloth, so look first.
9. **Volume shapes.** Bones turn flesh, they do not swell it. The v43 file holds small shapes for elbow and knee, driven by the angle. Keep them under 0.6 cm.

**What good looks like:** thickness 80 percent or more at the elbow and knee at 100 degrees, measured from bone to skin on four sides, on the side of the limb that should not fold. The upper arm never gets thinner than the forearm.

**Pose list for every weight test:** arms up, arms across the chest, elbow 60, 100 and 130, wrist turn 80 both ways, fist, slingshot grip, throw, knee 60, 110 and 130, hip 100, crouch, full stride, knee slide, head turn 45 and nod, spine side bend and twist. One joint alone first, then the real clips.

### 10.1 Cloth that is too long for one method

Blizzard's team had this with Ana's long coat. Free cloth fell through the floor because she stands bent. Bones that follow the pose cost too much. The answer was a mix: the pose sets the main shape, free cloth adds a little on top [A23]. The same mix fits Narda's skirt and Karding's cape: **first a pose rule that keeps the cloth out of the legs, then a small swing.**

They also corrected the thighs in the crouch by a special rule, and the angle of the knee pad. A crouch needs its own correction even in the best teams [A23].

### 10.2 What automatic weights do wrong

Papers on automatic rigs say the same thing three times: they expect a T-pose, they miss hands, and their weights come in blocks and jump [A24]. So a tool may give a first draft for a trunk. Never for fingers, skirt, hair or straps.

### 10.3 Skirt weights, a rule from another AI pipeline

A public pipeline that builds heroes with Claude in Blender solved a skirt with these rules [A32]. We test them on Narda, we do not trust them blindly:

- **Fold first.** The hem lies closest to the lower leg, so copied weights make it follow the foot. Move all weight of lower leg, foot and toe to the upper leg before anything else.
- **Then give 45 percent of each point to the hip bone.** The skirt hangs from the belt. The legs push it. For a tight loincloth 45 was too much, and about 30 was the next try.
- The belt line stays stiff. A soft change leads down to the loose cloth.
- The loose cloth gets short chains of two bones, front and back.
- **A tear is the step in weight times the way the bone travels.** So look for small steps on bones that move a lot.
- **Prove that it is the weights** before you change weights. In one case the fault was a bent bone type that the game does not have.

A hard cuff on the forearm and the deep elbow bend were still open problems when they wrote it. So this is a good source, not a finished answer.

---

## 11. UV

This is where most of our quality is lost today.

### 11.1 The sheet we want

- **60 islands or fewer** for a hero. 25 to 45 is normal for ours [G].
- Upright. The head is up on the sheet when it is up on the hero. A person can read the sheet [A1].
- Straight borders. A sleeve, a belt, a strap and a leg become straight rectangles. A few percent of stretch is a fair price for it [A1] [V].
- 75 percent of the sheet used, or more. VALORANT's sheet looks nearly full [V].
- Packed by hand rules, not only by a button. Polycount says automatic packing has its uses but comes second to a readable sheet [A1].

### 11.2 Where to cut

| Part | Cut |
|---|---|
| Head | From the crown down the back, hidden by hair. Never through eyes, cheeks or lips |
| Ear | Its own island behind the rim, or left on the head if it stays flat |
| Neck | Joined to the face as far as the collar |
| Arm | One line on the inner side, wrist to armpit |
| Hand | Side line of the palm. Back of the hand in one piece with the fingers. Palm and its finger halves in one piece |
| Shirt | Side seams, shoulder seams, sleeve ring: where a tailor cuts |
| Skirt, shorts | Side or back seams. Pleats stay whole |
| Leg | Inner line |
| Foot, slipper | Sole apart. Upper in one piece. Strap as a strip |
| Hair lock | One line on the hidden side. The lock becomes a straight strip, root up |

A seam goes to the inner side, under another part, or where the real cloth has a seam.

### 11.3 Size on the sheet

Rule of thumb: a hero that fills 45 percent of a 1080 line screen gets about 3.7 screen pixels for each cm. A 1024 sheet with 75 percent use and 2 square metres of surface has about 6.3. **So 1024 is enough in the game,** and 2048 only helps the hero menu [G].

| Part | Size against the body |
|---|---|
| Face and eyes | 2.0 |
| Hands, chest front, signature item | 1.3 |
| Arms, shirt, hair front | 1.0 |
| Legs, back of hair | 0.85 |
| Soles, inside of cloth, under-shorts | 0.4 |

Within one island the size stays even, within 10 percent. Across a visible seam of the same material the step stays under 20 percent.

### 11.4 Sharing and mirroring

- Share space for: two eyes, soles, slipper straps, hair locks of the same kind, inner sides. Not for: the face, chest, or anything with letters.
- Shared or mirrored islands move by exactly one whole unit before a bake [A1].
- A mirrored left and right leg saves room. The price is that both knees get the same dust.

### 11.5 Space between islands

- Colors must run past each edge, or lines show at a distance. Polycount: 4 pixels at 512, and the gap is twice that [A1]. So **8 pixels at 1024, gap 16**. For 2048 double it.
- Fill all empty places with the nearest color, never with black.

### 11.6 Checks

Checker picture with letters on the hero: squares even, letters not mirrored on the chest, no square bent at a joint. Count of islands, count of tiny ones (must be 0), share used, stretch, size table. Points after UV cuts, divided by real points: **1.20 or less**. Old heroes sit near 2.0 [M]. The web build of our game skins on the processor, so each extra point costs time there for all ten heroes.

### 11.7 Clean islands keep the colors far away

A phone shows a small version of the sheet when the hero is far. In the small version, neighbors mix. I measured how wrong the color on the hero gets [M]:

| Sheet at 64 pixels | Mean color error | Surface with a visible error |
|---|---|---|
| Jopay | 4.4 | 32% |
| Inggo, Oriang | 3.6 | 25% |
| Jumong | 3.2 | 22% |
| Narda, old | 2.9 | 20% |
| The other seven | 1.1 to 2.2 | 5 to 13% |
| **Narda v43, filled gaps** | **0.07** | **0.2%** |

So the filled gap rule in 11.5 is worth more than a sharper texture.

---

## 12. Bake

- Bake from the detailed or the old model to the new one. Cut to triangles **before** the bake and keep that same cut [A1].
- One tangent method for bake and engine. Ours: MikkTSpace, Unity set to calculate Mikk or import, one choice for all heroes.
- **A hard edge needs a UV cut there. A UV cut does not need a hard edge** [A1].
- Bake parts apart from each other, or matched by name. Hair next to a neck, and fingers next to fingers, stain each other.
- The cage is a slightly larger copy of the mesh. Rays that miss make holes, rays too long hit the next finger.
- Bake at double size and scale down.
- Green channel up (OpenGL). Test: a bump must look like a bump when the light is on top.
- Do not turn or mirror an island after the bake.
- **Old light is baked into some old textures.** Inggo has a strong case. A direct color copy brings it back, so the copy needs cleaning and repainting. Stains and seams come along as well: after a bake, look at each old seam.
- Shade map: soft and wide. Use it as a hint in the paint at 20 to 35 percent [G], because the shader has no input for it.
- Folds that move, like a skirt pleat, do not get deep shade. The pleat opens and the shade stays.

---

## 13. Texture

### 13.1 Order of layers

1. **Flat color** for each material. Look at it in the game light. If it is dull now, stop.
2. **Large gradient**, top light to bottom dark, 5 to 10 L over the hero.
3. **Hue drift.** Warm and cool clouds, very wide, 3 to 5 L at most. No flat fill, no noise.
4. **Soft depth**: under collar, between fingers, behind ears. Colored, never grey. Wine on warm colors, blue on cool ones.
5. **Worn or lit edges**: a wide soft light band, 0.5 to 0.8 cm, on hems, collar, soles, straps, buckles. It breaks up and has two strengths. VALORANT's sheet shows exactly this kind of wide edge [V]. A thin even white line is the mark of a button press.
6. **Pattern and seams**: plaid, stripes, stitch groups. The size must survive on a phone: nothing smaller than 0.5 cm carries meaning, see 5.6.
7. **Painted material hint**: a wide shine band in hair, a soft light on a rubber slipper. No single white dot.
8. **Story marks**: one to three on a hero, with a place and a cause.
9. **Quiet pass.** Remove a third of what you added.

An artist who made a VALORANT style figure works in the same order: base, subtle variation, clear light and dark within the color, faint cloth pattern, then shade, and "I always avoid pure black and white" [A3].

### 13.2 No painted sunlight

- Test: turn the hero around under an even light. If one side stays darker, light is baked in.
- Allowed: depth that is true from all sides, and the top to bottom gradient.
- Not allowed: a shadow under the nose to one side, a shine dot on a cheek, a dark half of a leg.

### 13.3 Materials without a roughness map

The V10 shader treats all of the hero as matte. So the difference comes from paint:

| Material | Edge light | Change inside | Pattern | Note |
|---|---|---|---|---|
| Cotton shirt | Wide, soft, +6 L | 3 L clouds | Very faint weave, own hero only | Few broad folds |
| Denim, heavy shorts | Wide, +8 L, on seams | 4 L | Fade at thigh and seat | Thick double seams |
| Knit, towel | Soft, uneven | 5 L | Short strokes | Edge not perfectly straight |
| Skin | None | Warm zones | None | See 13.4 |
| Hair | On lock edges, +8 L | Root dark, middle band light | Long wide strokes | Never single hairs |
| Rubber slipper | Narrow, +12 L | 2 L | None | Rounded edge does the work |
| Metal, silver | Strong, two sides, +20 L | High contrast bands | None | Glasses: thin rectangle, silver [U] |
| Wood | Medium, +8 L | Long grain, 3 to 5 lines | Grain follows length | Slingshot |
| Stone | Broken, +10 L | Three flat planes | Few pits | Amulet |

### 13.4 Skin

- Redder at cheeks, nose tip, ears, knuckles, elbows, knees, heels. Yellower at the forehead. Cooler and slightly darker at the lower jaw. Soft, no make-up look [A3].
- Same skin on every part of the hero: face, arms and legs differ less than 4 L and look like one person. This is a common fault where parts come from different sources.
- Twelve heroes have their own natural Filipino skin tones. Keep each one. Never lighten a tone to pass a value test.
- No pores, no spots of noise. A few freckles or a small scar are identity, not noise.
- No wrinkle lines at the elbow of a child. One soft crease is enough.

### 13.5 Eyes, brows, mouth

- Eyes read first. White is a warm light grey, L 80 to 86. A soft shade from the upper lid on the white.
- Iris in two tones, dark rim, lighter bottom. One painted light spot at the same side in both eyes, the only one allowed.
- Upper lash line as one thick tapered shape, thicker at the outer end. Lower line nearly gone.
- Brows are shapes with a clean end, not hair strokes.
- Lips: the line between them is the darkest, upper lip a bit darker than the lower one.
- Teeth are one light band without lines between them.

**Large eyes need simple skin.** People find a face eerie when the size or the detail of the eyes does not match the skin. Eyes enlarged by half look fine on a doll-like skin and disturbing on realistic skin [A25]. Our heroes have large eyes, so no pores, no real skin photos, no fine wrinkles. This is a reason, not only a taste.

**Hair and shine:** the band follows the direction of the lock, so lay all lock islands on the sheet in one direction [A26].

### 13.6 Values and saving

- Keep the base color between 45 and 230 in sRGB, as in the map standard. Small dark spots in the eye are allowed.
- Metal, normal and mask pictures are not sRGB. Base color is [S10].
- Text and logos come from vector shapes. A generated picture never writes letters: Jumong's towel shows why.
- Any generated or photo source must be cleaned of light, noise and false letters before use.

### 13.7 The phone format, tested

I packed the 1024 sheets of all 12 heroes and of v43 in the phone format and compared them with the original [M]:

| Format | File without small sizes | Mean color error | Worst 1 percent |
|---|---|---|---|
| ASTC 5x5 | 656 KB | 0.5 to 1.2 | 2.7 to 10.8 |
| ASTC 6x6 | 456 KB | 0.7 to 1.6 | 3.6 to 13.4 |
| ASTC 8x8 | 256 KB | 0.9 to 2.2 | 5.4 to 18.2 |

**The new Narda at 6x6 has the same error (0.71) as the old Narda at 5x5 (0.70).** A clean sheet saves 30 percent of the memory with no loss. Karding is the worst case: fine pattern and noise. So the quiet pass in 13.1 also makes the file better.

### 13.8 Folds that come and go

Version 1 asked for folds that move with the pose. The known way since 2007 [A27]: two extra pictures of folds, one for stretched and one for pressed, a mask for each zone, and one number for each zone that a joint drives. Zero shows nothing, plus one shows the pressed folds, minus one the stretched ones.

- For us: zones elbow, armpit, waist, back, skirt. The joint angle gives the number. It needs a small part in the shader, so the map side decides [G].
- Until then: broad folds in the mesh that the joint shapes push, as v43 does.
- Blender Studio adds: made-by-rule folds only show what the mesh really does. If the mesh moves wrongly, the folds make the fault louder. Hand-made large folds plus made-by-rule small ones work best [A28].

### 13.9 A texture at the level of VALORANT: order that works

Read on 80.lv: artists who made Sova, Volva and Sacrifice explain their steps [A]. Riot itself explains the shader [S]. The numbers are ours [M] or a guess [G].

1. One clean color for each material, together with its roughness [A]. Old projected paint never shines through: heal it or replace it.
2. Very soft changes of color inside the same color range. "I always avoid pure black and white" [A]. We stay between 45 and 234 [G].
3. Broad flat planes, 1 to 3 percent apart in value [G]. They read as hand paint and not as noise.
4. Valleys cooler and darker, ridges warmer and lighter, measured on the real mesh and not invented [A] [M].
5. A pattern follows the threads. The plaid comes from the column and the length of the skirt mesh, so it stays straight on every fold [M].
6. Construction, not decoration: rib collar, sleeve seam, double stitch, hem edge. No print and no drawn design [U].
7. Skin: redder where bone or blood is near (knuckles, elbow, knee, heel), cooler below. A little: a strong red looks like a wound [A] [M].
8. Each material shines in its own way: cotton 0.93, skin 0.56, hair 0.56, rubber 0.70 to 0.72, stone 0.45, lips 0.36 [G]. Rubber at 0.42 gives a white rim that looks like a fault [M].

### 13.10 Cloth, rope and hair: what went wrong and what fixed it

- **A shirt that looks puffed** was a body shape made bigger. Cut the shirt as a flat pattern of straight tubes and let gravity hang it once (`tee.py`) [M] [U].
- **A rope that floats** was a ring with its own shape. Measure the cloth for each angle and press the rope into it, with a real twist, a knot and two tails (`rope.py`). The tails follow the shirt in motion [M] [U].
- **A shirt hem over a lifted thigh** must ride up along the surface of the skirt. A push away from the waist tears the hem [M].
- **Cloth folds into itself** when a strip may get shorter than about 0.88 of its length [M].
- **Skirt and shirt share one cloth step** at run time: thread length, legs as spheres, gravity, delay (`narda.js`, test `cloth.js`) [M].
- **A belt is only tight if the waist under it is real.** Our belt ring was 92.6 cm long and the skirt band under it 74 cm. First shape the torso (ribs, waist, curve of the lower back, shoulder blades), then narrow the shirt pattern to 1.07 of the belt, then tie the belt slowly in the simulation, then show small gathers [M] [U].
- **Hair moves like in a feature animation, not like real strands** [U]. The rules that work [M]:
  - Four joints from crown to tips, three chains, 92 percent shared swing. Two joints give a hinge, four give a curve.
  - Do not simulate positions. Give every joint a clear pose to reach (hang, stream back, float, sweep) and a soft spring that gets softer to the tips. Our position solver folded short links and made jumps of 14 to 28 cm. The new rule stays under 2 cm.
  - The root goes with the head, the middle follows, the tips come last. Each step sends a wave: the tip moves 19 degrees and comes about 11 frames after the root.
  - In a turn the hair sweeps to the outside, up to 42 degrees at the tips, swings back once or twice and settles. In a fall it floats. After a stop it settles on the back in about half a second.
  - The ends gather into one shape. Reduce the curl of each lock at the end, or the hair frays at speed.
  - Check with `work/ready/hm.js` (jumps) and `work/ready/hwave.js` (wave, stop, turn).
- **Hair hangs. Only speed or a jump lifts it** [U]. The rules that work [M]:
  - Gravity points down in the world, not along the head. The wind grows with the square of the speed, so a jog moves the tips a little and a run lifts the hair.
  - The greatest lift is fixed. It stays low enough that the nape is never bare.
  - The hair follows the turn of the body. It does not follow the head that aims, or every aim swings the hair.
  - Contact is per side and per point, like the skirt over a leg. 90 balls lie under the shirt. A raised right shoulder bends only the hair that lies on it, the left side keeps hanging. Push along the skin, ease the push, and spread the bend over all joints. A push in any other direction flips the locks, a bend in one joint makes a shelf.
- **No two moments float the same** [U]. The left, the back and the right part share the lift by lot. One part gets all of it, the others 9 to 26 percent less. A new lot comes at each start, at each jump, and every one to two seconds in a long run. The part that floats highest comes down last. The tips differ by 2 to 4 cm. The lot only takes lift away, so the greatest lift stays the limit [M]. Test: `work/ready/hv.js`.
- **There is always hair at the nape** [U]. Nine short tufts grow on the back of the head and never lift. The scalp under them is painted as hair.
- **Hair** is one dark closed layer with broad and narrow locks on it. The roots lie under the band. Old pieces near the ear are taken out, or they show as brown shards beside the neck (`locks.py`) [M].

---

## 14. Micro: the small things people notice

**Hands**
- Finger lengths: middle, then ring and index nearly equal, then little finger to the last joint of the ring finger.
- Knuckles form an arc, not a line. Fingers bend toward the wrist center, not in parallel.
- Relaxed fingers curl more from index to little. A flat hand looks dead.
- Fingers are blocks with a soft top and a full pad below, not tubes. The palm has two pads and a hollow.
- Nails: one soft lighter shape with a thin shade at the root, no hard outline. Thumb nail turned to the side.
- Skin web between fingers starts at half of the first finger bone, seen from the palm.
- A grip closes round the object. No finger floats and none goes inside. The thumb crosses over.

**Feet**
- The sole curves up at the arch on the inner side. Big toe straight or slightly up, others curl down.
- Slippers: the strap goes in between the first two toes and out at the sides of the sole. Its ends sink into the sole.
- The slipper sole is thicker at the heel and shows a side edge. The foot presses in 0.2 cm.

**Head**
- Hair line: soft step of tone between hair and skin, never a hard sticker edge. No hair painted on the forehead.
- Eyes sit in a socket. Seen from the side, the eye is behind the brow.
- The lids touch the eyeball on their whole length, also in the blink.
- Glasses: arms reach the ears, the bridge touches the nose, lenses do not cut lashes. One pair only [U].

**Cloth**
- Folds start at a point of pull (armpit, elbow, waist rope, knee) and fade. Two or three directions, uneven spacing.
- Folds move with the pose. At rest they must be nearly gone, and the rest pose for this is the idle, not the T pose.
- Sleeve openings are ovals. Collars stand on the collar bones.
- A pocket or a seam bends with the body form. It is never a flat picture on a round belly.
- A pouch hangs: narrow at the string, full below, a flat side to the hip, and it does not show what is inside [U].
- Rope: twisted form, two or three strands, the knot is a real knot shape. The end is tied off.

**Whole model**
- No open edge that shows the inside. No flipped face. No loose point.
- Shading is smooth across a joint of parts of the same material.
- Nothing cuts through at rest: 0 points.
- Two mirrored sides differ in at least three small things.

### 14.1 The blink, tested on all 12

I closed the eyes of each hero and looked from 17 cm width [V] [M].

| Hero | What the closed eye does |
|---|---|
| Karding, Manoy, Pamela | Good. Closed, with a lash line |
| Paeng | Nearly good, thin scraps at the corner |
| Tere, Jopay | Closed, but white scraps stay along the line |
| Jumong | Closed, but the line is broken into dots, so the eye vanishes |
| Kikay | Does not close, a dark bar with white in it |
| Domeng | Does not close, white and brown scraps |
| Oriang | The lid smears, a dark spike stays, the two eyes differ |
| Inggo | **The brows slide down over the eyes** |
| Narda, old | One eye tears behind the glasses, the other closes halfway |

**How to do it right**

1. The upper lid travels over the ball, about 80 percent of the way. The lower lid comes up a little.
2. The brow does not move. Not one point above the lid fold belongs to the blink.
3. **The lash line belongs to the lid edge and stays as one thick dark curve when closed.** At 15 pixels for an eye this curve is all we see.
4. The row next to the lid edge moves as far as the edge itself, so the lid does not stretch thin.
5. White of the eye and iris sit behind the lid. They never move with it.
6. Look at 0, 50 and 100 percent, both eyes, from the front and from the side.

---

## 15. Unity and the phone

| Setting | Value |
|---|---|
| Renderers | One skinned mesh, one material [S7] |
| Weights | 4 bones on LOD0 and LOD1, 2 on LOD2 and LOD3. Set at import, not at run time [S11] |
| LOD | A LOD Group with our own meshes, never automatic Mesh LOD on heroes [S9] |
| Blend shapes | Only two blinks and the needed joint shapes, on LOD0 |
| Update When Offscreen | Off, with bounds large enough for the longest jump pose |
| Base color | 1024, ASTC 5x5 to start, sRGB, mipmaps on. About 0.85 MB |
| Normal | 1024 or 512, ASTC 5x5, not sRGB. Skip it for LOD2 and LOD3 |
| Mask pictures | None for V10. Keep the files in the source folder |
| Read and Write | Off, unless a script needs the points |
| Normals and tangents | One choice for all heroes, the same as in the bake |
| Vertex color | Linear, exported from a float color layer |
| Filtering | Bilinear, 2x anisotropic at most [S10] |

Unity's own page starts ASTC at 5x5 or 6x6 [E7]. Clean new sheets can start at 6x6, old messy ones need 5x5 (13.7) [M]. The phone still has the last word.

- **GPU skinning in batches** is a Unity setting that joins several heroes into fewer calls. Unity says it helps from about three meshes on strong devices, and that other devices may do better with the plain GPU setting. The point data must have one exact plain layout [S14]. Ten heroes are our case, so the game side should test both.
- **Web build:** Unity's page says C# threads are not there yet on the web, and many draw calls cost more than in an app [S15]. One mesh and one material for each hero matters even more there.

Not proven here: all of this in the real game. I have no Unity and no phone in this place. The word before that test is "ready to test".

---

## 16. How an AI like me goes wrong in 3D, and how we stop it

I am good at this work, and the map and the new Narda body show it. The point of this section is to be good on purpose. A pilot uses a checklist because the plane is worth it, not because the pilot is bad.

### 16.1 What studies measure

| Fault | Evidence |
|---|---|
| Looks right from one side, breaks from another | The best AI meets every request in only 42 percent of 223 Blender tasks. Four faults come back, among them things that hold only from one camera, bent anatomy ("finger-like paws") and floating bodies [A8] |
| Checks the wrong thing and says "pass" | An AI had to make 150 mm wooden legs. It made 102 mm, measured leg plus wheel, and reported 150.0 as correct [A8] |
| Weak at seeing what is wrong in 3D | Find the object that breaks space between two photos: people 85 percent, best single AI 34, chance 8 [A9] |
| Looking more is not the same as fixing more | More picture checks did not mean higher scores [A8] |
| Parts work alone, not together | Single mechanisms score 83 of 100, clear room between moving parts only 21 [A10] |
| Characters are harder than objects | Even with full access to the target, characters stay hard. They cost much more time and text [A11] |
| Rows without knowledge of movement | 36 percent of the artist's loops, at best [A5] |
| Loose parts | "disconnected or floating" pieces stay after the code runs [A12] |

**And what helps, by the same papers**

- Free access to the 3D shape, with own measuring scripts, gave **every** tested AI its best shapes [A11]. That is how we work, so we do more of it.
- Several fixed views beat one view [A11].
- Reading the error and trying again lifts working code from 70 to 97 percent [A12].
- A second judge that looks into the file, not only at pictures, finds what pictures hide [A8].

*Limits:* these papers test other tasks and mostly other models. They tell us where to look, not how good this hero will be.

**New in version 2**

| Fault | Evidence | Rule |
|---|---|---|
| The verdict depends on the order of the pictures | About 26 percent of AI verdicts on 3D models flip when the two pictures change places [A29] | Compare twice, old left and old right. If the answer changes, it is a draw |
| Seeing is the weak part, not thinking | A second study names the picture side as the main limit of AI judges [A30] | Large crops, one question for each picture |
| Cheap numbers do not replace looking | Simple mesh checks agree with a careful judge only in part. They work for clear defects [A29] | Numbers for holes and spikes, eyes for beauty |
| A good texture hides a bad mesh | [E17] | Look at grey clay first, then at color |
| Small pictures hide faults | A developer passed a page of tiny pictures. At full size four fatal faults were there: holes at the shoulder, cut wrists, gaps at the boots, legs through the hem [A20] | At least 720 pixels for each judging picture |
| The builder is a mild judge | The same developer used a second, separate AI that saw only pictures and numbers. It refused five times. "A single agent grading its own work would have signed off way too early" [A20] | Judge as a stranger, in a fresh round, with a written list. The user is the last judge |
| One automatic remesh for the whole body | It melted five fingers into a mitten. Rings built by rule, 12 sides and 3 rows at the elbow, fixed it [A20] | Same way as v43 |

### 16.2 What I got wrong in this project

| What happened | Why | Counter now |
|---|---|---|
| Arm bent like a hollow straw | My score liked smooth curves and punished volume | The user's eye ranks two versions, then the number must agree with that rank |
| Idle arm looked injured | In one file forward is plus, in the other minus. The arm turned the wrong way | An axis test with a pointing arrow in each new file. A limit check on every joint, also in idle |
| Joint number "107 percent" | The way of measuring changed the result from 77 to 124 | A number counts only if it moves less than 5 percent when the settings move |
| Two pairs of glasses, two necklaces | I added the new part and never looked for the old one | List of parts, and a front picture |
| Slime and snake limbs | Blend too long, no hard points | Blend length rule, bony points |
| Folds too regular | One wave formula for all | Folds start at pull points, uneven |
| Skirt cut by legs in 14 percent of the pictures | Bones between chains share too little | Fix the weights of the columns first, then the motion |
| "Known weak things" at the end of a message | I reported faults instead of fixing them | Fix, then report [U] |
| Too much care for the close view | Close views are easy to make | The first picture of every review is the game view |
| Wrote a pass mark with no source | It sounded exact | Every number here has a mark, and [G] means "test it" |
| Texture scraps came along into v43 | I made the large parts new and packed the rest as it was | Tiny scraps must be 0 before painting starts |

**Added in version 4, from Narda v45**

| What happened | Why | Counter now |
|---|---|---|
| Hand like a set of tubes, rated -1 | I measure lengths and never close the fist | A hand passes only with a closed fist, a grip and an open hand, seen from four sides |
| Fist looks as if it holds something | Skin of a bent finger does not swell, so a tunnel stays | Slice the fist and measure the empty area. It is 0. Palm, finger pads and web swell with the bend |
| Fist is closed in the test and half open in the run | A second, softer pose plays in the run | Check the pose in the clip, not only the pose in the list |
| Thumb cuts into fingers | Thumb set by hand | A solver sets the thumb on the real skin |
| Hair folds into the nape in a run | The hair bends at one height, at the neck | The first joint sits at the crown. The bend runs over 22 cm, and the upper part goes along with the lower part |
| Locks fly apart | Three locks swing alone | Two thirds of the swing is shared, so the hair moves as one |
| Drawn lines on the back of the shirt | I add detail that nobody asks for | No drawn design on plain cloth [U] |
| Dark patch under the eyes | Clear glass throws a solid shadow | Glass throws no shadow |
| Skin dots in the hair | The skull lies too close under the locks | Hidden skull skin moves inwards by half a centimeter |
| Jagged edges | Painted edge thinner than one dot of the sheet, old paint kept, few points on curved strands | An edge is at least 1.5 dots wide. No old paint on new parts. Curved strands get more points |
| Pouch at the wrong side | I read "waist" and choose the side myself | Ask or keep the last side the user names |

### 16.2b Why our hero is still far from VALORANT level

My own criticism of v45, without kindness [M] [V], worst first:

1. **Hair is the weakest part.** It is an old mesh with 3 to 15 points in a ring between ear and shoulder. It bends in corners, its tips are thin hooks, and three locks cannot make the small late waves of a good chain.
2. **The skirt follows rules, not cloth.** In a deep crouch it spreads like a tent and its corners lie flat on the floor. A studio simulates or animates this by hand and checks each picture.
3. **The face is a polite doll.** One expression. No brow, lid or mouth moves with a jump, a landing or a stop.
4. **Shape comes from rules.** Rules give clean surfaces but few decisions. A studio artist exaggerates one thing and calms the rest. Her outline has no strong idea except the slingshot.
5. **Color blocks are weak.** White shirt, gray road, light skin. The eye has no clear first point.
6. **No test in the engine or on a phone** for this version.
7. **One person's eye is missing.** I judge from pictures, and I forgive my own work. The user finds in a minute what my numbers miss.

What others say. I saw these sources as search extracts only, not as full pages, so they are weak evidence:

- VALORANT's art director Moby Francke: light, characters, weapons and skills must stay clear on any hardware, and that leads to the simple style. There are limits to how far an outline may change [E19]. So more detail is not what we lack. Clear decisions are [G].
- Riot starts an agent with many possible designs [E20]. We make one design and polish it.
- I found no public page of Riot that explains hands or hair of an agent. For hair, official pictures of the in-game models show enough, see 8.6. What we do there comes from other games and from anatomy.
- Hair in games is a chain with a fixed root that lags, keeps moving after a stop and then settles. Stiffness limits how far each bone turns [E21]. No source says how to keep long hair from folding at the neck. Our cure is our own [M].
- A normal picture looks faceted when the low mesh has hard shading or too few points [E22]. More texture size does not cure it.
- Sculptors block the palm first and look at the hand in action, not flat [E23].

**Order of cure:** new hair mesh with real rows, skirt rows for the crouch, five face shapes for effort, then a color pass against the map walls.

### 16.3 The tells of an AI hero, and the cure

| Tell | Cure |
|---|---|
| Melted wax: soft everywhere, no hard point | Bony points, planes, edges with different softness |
| Or toy bricks: every edge the same bevel | Three bevel sizes |
| Same detail everywhere | 70, 20, 10 |
| Confetti UV | Section 11 |
| Painted light from one side | Turn test |
| Left and right are twins, or by chance very different | Mirror first, then three planned differences |
| Nonsense letters | Vector text only |
| Cloth stuck to the skin, no thickness | Shells with a folded edge |
| Hair as one helmet, or as a thousand strings | 12 to 30 locks in three sizes |
| Fingers like sausages, or a mitten | Section 14 |
| Dead eyes that stare past you | Lid over iris, shade on the white, same light spot |
| Weights by one button | Section 10 |
| Grey, dusty shade | Colored shade |
| Everything a bit brown | Check the hue of each area against the color list |

### 16.4 Working rules

1. **Say the expected number before you measure.** If it is far off, first doubt the test.
2. **Break it on purpose.** Each new check must catch one planted fault.
3. **Eight sides, three sizes, moving.** Close, game view, far. Never one good still.
4. **Look at the picture as a stranger.** Name what is wrong before what is good. Write at least three faults with a place. If I find none, I have not looked.
5. **Old against new without labels.** The old one is the opponent.
6. **Three tries on one part.** Then change the method, not the numbers.
7. **One change at a time** when hunting a fault.
8. **Ask what a stranger to the code would say:** "Is that a shoulder?"
9. **Honest both ways.** No "perfect" without proof. Also no "this is beyond me" without a real try.
10. **Write the lesson into this guide** on the same day.
11. **Draw the plan first.** Rings on a picture, with number of points, before building [A31].
12. **One region, one round, one saved step.** Worse means back [A31].
13. **Judge the mesh by the wire over the old shape**, never by a shaded picture [A31].
14. **Neither judge nor number can overrule the other** [A31].
15. **Each number in a report comes from a script** that ran on the finished file [A32].

### 16.5 What I am strong at, so use it

Measuring every point of 12 heroes in seconds. The same rule on all heroes with no tired hand. Exact rings, weights and mirrored parts. Hundreds of test pictures. Finding the one bad frame in 87 clips. Building a tool for one odd problem. Trying ten versions while a person has coffee. Reading a paper about elbows and turning it into a test.
The parts that need the most looking: the face, finger poses, hair tips, cloth folds, and the shoulder. They are not impossible. They get the most rounds and the user's eye.

### 16.6 How others get accurate heroes with an AI like me

New in version 3. I read one paper, two public work manuals with their faults, and two reports of one developer.

**A. The best result I found: an AI that builds the mesh by hand [A31]**

QuadLoom, December 2026. No special training. A language model works in Blender, in rounds: plan, build, check. One hundred people compared pairs of meshes and preferred it over the automatic tools.

| What they do | Why it works | What we take |
|---|---|---|
| A picture model draws the rings on a render of the hero first | Language models are weak at placing and counting points | Draw the ring plan on a picture before building |
| Each step says region, tool, place, view and number of points | The builder never has to guess | Same form in our row plan |
| One ring for each action, one region for each round | A fault stays small and is found at once | Same |
| Fixed tools with fixed inputs, no free code that adds points | "Typed actions beat raw code" | Our ring functions, no loose scripts |
| Points snap to the old surface | The shape stays | Same |
| Judge by the wire on top of the old shape, with a grid, from fixed views | Shaded pictures look the same when the mesh is right | New picture type for gate 2 |
| Every fault gets a view and a place in the picture | It can be found and fixed | Same |
| **A separate judge and fixed numbers must both pass. Neither can overrule the other** | A builder judges its own work too kindly. Numbers miss ugly rows | Our gates already have two parts. Now neither can be waved through |
| Save each step, go back when it gets worse | No slow decay | Same |

The proof that the way of working counts, not only the model: the same model without the plan and tools simply pressed the automatic button. Surface on closed rings: 1.4 percent. With tools but without the plan: 8.9. With all: 43.0.
In the blink test on a monkey head, badly shaped faces were 14 percent against 24 with an automatic mesh, eyes closed.
Weak spots: 11 percent of its results had a mesh fault, and nostrils and ears are not precise enough.

**B. A full line from idea to Unity with Claude [A32]**

Seven small heroes, from a one-page idea to a moving Unity figure. The first shape comes from a 3D generator, not from the AI's own hand. Their style is a toy miniature, 64 pixels high.

- **Each stage has a number as an exit.** "The foot does not slide" becomes "0.1 cm for each picture or less".
- **Fix the model before the rig.** Can the arm pass the head? Do the fingers close around the handle? They found such faults after five finished clips and had to go back.
- **Three judges with different eyes:** motion, body, technique. They see pictures and numbers, never the code. "Look first, then measure."
- **The text of the builder is also checked.** In each of the first rounds the judges found 7 or 8 wrong claims in the builder's own report. So each number in a report must come from a script, not from memory.
- **Judge at game size.** What moves less than 2 pixels does not exist for the player.
- **A blind test:** only black shapes, no names. Who is it, and what does it do?
- **The judge's cure is only a guess.** Try it, measure, and take it back if the number gets worse.
- **A later fix is not a passed fix.** After a change, the old score does not count.
- Their own scores rose slowly: 7.62, 8.16, 8.38, 8.50, 8.67, 8.69 in six rounds. The user said yes before the target of 9.5. **The user's eye ends the work, not the score.**

**C. One hero from drawings [A33]**

- **Place the picture of the model over the drawing at the same scale and compare the width row by row.** This turned guesses into numbers: arm angles from 25 and 31 degrees to 19 and 24, crotch from 0.80 to 0.85 m.
- A face made from a ball with painted parts was called comical by the user. A good free base head, moved to fit, solved it.
- Several helpers may work at once only if each owns one part and all use the same ruler.
- It stopped at a still figure of 700,000 triangles. So it shows likeness, not a game mesh.

**D. One developer, two reports [A20] [A34]**

- Ready-made automatic rigs work for people, not for birds and frogs. A small script with 7 to 10 bones did better.
- A monster made from text alone never fit the game. A picture of the approved hero as style guide fixed it at once.

**E. Seen in search only [E18]**

One team rebuilt about 80 percent of an AI-made body by hand. The help they valued most was a script for weights by rule: the trunk takes nothing from the arm bones.

**What all of them share**

1. The plan comes before the first point.
2. Small steps with fixed tools.
3. Pictures from fixed views, made for the question.
4. A judge who did not build it, and numbers that nobody can talk away.
5. A person with taste says the last word.

**What nobody has shown yet:** a finished anime child hero, with cloth, face and full game motion, made from start to end by an AI alone at the level of VALORANT. So there is no recipe to copy. We have parts of the answer, and the new arms show that our own way gives order: 99.9 percent on closed rings.

*Limits:* A32 and A33 are the authors' own reports. Nobody has tested them from outside. Two articles on zenn.dev about the same subject could not be opened here.

---

## 17. Gates: when a hero is ready

Each gate has a machine part and an eye part. Both must pass. Numbers with [G] are starting values.

| Gate | Machine | Eye |
|---|---|---|
| 1 Blockout | Numbers of the model sheet, limb sizes against table 5.2, upper arm bone longer than forearm bone, left and right bones equal, no other hero over 80% the same outline [G] | Black shape at 64 pixels, five poses |
| 2 Mesh | 90% quads before the cut [G], closed rings by table 8.12, 0 tiny triangles, 0 edges with three faces, rows in every joint, parts named | Wire over the old shape with a grid, from 8 sides, plus close pictures of eyes, mouth, nose, ears, fingers. Rows run around limbs |
| 2b Hand | Tunnel inside the fist 0, no finger outside the limits of `HAND_STUDY.md`, no cut deeper than 1 mm except the thumb press | Fist, grip, open hand and the hands inside the run, each from 4 sides |
| 3 Bend | Elbow and knee keep 80% [G], all better than the old hero, twist bones have weight **and turn** in the clips, 0 points without weight, sum 1, at most 4 | Pose list, grey, close and at game size |
| 4 UV | 60 islands or fewer, 0 tiny ones, 75% used, ratio 1.20 or less, size table, gaps | Checker picture. A stranger can name the parts |
| 5 Texture | Wrong color at 64 px under 1% [G], skin of face and limbs within 4 L, value range, order of light and dark, skin mask, L difference 0.18 to the walls | Grey version, even light turn, five backgrounds, color-blind view |
| 6 Motion | Legs cut the cloth in less than 2% of pictures and never deeper than 1 cm [G], hair under cloth 0, tip step under 3 cm per frame, no fold at the nape from the side, no jump between frames, feet do not slide | All clips from the game camera and from the front, modest views |
| 7 LODs | Budgets, outline 98% at the change [G] | Change not visible at the real distance. No part missing |
| 8 File | Read back: 0.00 cm, names, order, blinks, vertex color | Same picture before and after |
| 9 Game | On a cheap phone with ten heroes | The user says yes |

**Score sheet, 0 to 10, for each review:** outline, body, face, hands, hair, cloth, bend, texture, fit with the map, readability far away. The lowest score is the next job. The user's score wins.

**What stops a hero at once:** body shown in an immodest way, brand or TV art, lost likeness, nonsense letters, a joint that breaks, a head that cannot be seen on the wall.

---

## 18. Order of work

### For one hero

1. Measure, look, write the ten scores and the model sheet.
2. Blockout, five poses, gate 1.
3. Parts and mesh, gate 2. Bend test on the plain grey mesh, gate 3. **No UV before the bend passes.**
4. UV, gate 4. Skin mask in the vertex color.
5. Bake what is worth keeping, paint in the order of section 13, gate 5.
6. Clips, cloth and hair, gate 6.
7. LODs, file, gates 7 and 8.
8. Video at the game view, before and after, to the user.
9. Lessons into this guide.

**Added in version 2, inside these steps**

- Step 1: limb table with `limb.py`, blink sheet with `blink.py`, outline against the other eleven.
- Step 3: take out hidden triangles by part. Smooth the face normals and look at 18 lights.
- Step 6: twist turns written into the clips. Blink at 0, 50 and 100 percent.
- **Test early with rough art.** Blizzard sets up and animates a rough model, and uses an older hero as a stand-in, before the final art exists. Working on two costumes at once showed faults sooner, such as a finger through a mask [A23].

**For Narda v43, new jobs from this round:** wrist to about 12 cm around, forearm to about 18.5, no old eye tear in the blink, twist turns in the export.

**Added in version 3, before those:** new rows for the head with closed rings around eyes and mouth, new rings for the legs, closed rows for the skirt, then the skirt weights of 10.3. The arms stay.

### For all heroes

**First finish Narda completely.** She is the finished corner. Then make a shared kit from her, because the same faults sit in all twelve:

| Kit part | Shared by |
|---|---|
| Hand with rows and weights, in two sizes, girls and boys can share | 12 |
| Foot with slipper or shoe base | 12 |
| Row plan for arm, leg, shoulder, hip | 12 |
| Twist bone weights | 12 |
| UV template: the same place on the sheet for face, hands, arms, legs | 12 |
| Head row plan. The points move to each face, the order stays | 12, tested on 2 first |
| Measuring and picture scripts | 12 |

IDOLY PRIDE does this with heads: same layout, order and UV for all (source in `RETOPO_PLAN.md`). The kit gives equal quality. **It must not give equal children.** Face, body numbers, hair, clothes and posture stay the hero's own.

**Then, in this order** [G]. It joins the older plan with the new numbers:

| Turn | Hero | Main reason |
|---|---|---|
| 1 | Narda | Template. Finish v43 |
| 2 | Kikay | Hardest to see on the wall, weakest hip, pink read as skin |
| 3 | Jopay | Weakest elbow and knee, most scraps, 56 pieces |
| 4 | Pamela | Second hardest to see, small hands, pink read as skin |
| 5 | Oriang | Torn necklace strip, armpit |
| 6 | Domeng | One welded piece: neck pulls the mouth |
| 7 | Tere | Painted hair on the face, cap strap, dark skin needs the real skin mask |
| 8 | Karding | Weak elbow, cape cuts, brown on brown |
| 9 | Paeng | Arm opens at the shoulder |
| 10 | Jumong | Ear, towel letters |
| 11 | Inggo | Painted light |
| 12 | Manoy | Shirt brand needs the user's decision |

---

### 18.1 Lessons of the second hero, Jumong

- Clean the surface of the hero. Do not push the parts of the first hero towards the next one. The parts of the first hero give only the direction of the quads. The user calls the other way "building a new model instead of just polishing the original model".
- The character sheet is the target for the face, the colors and all worn things. The original mesh is a rough copy of it. Ask for the sheet before the work starts.
- Measure the face against the sheet through one front camera with almost no perspective (3 degrees). Compare eye corners, lids, brows, nose, mouth, chin and face width first, then lay on the colors.
- Measure each part against the original surface. The mean distance stays under 0.45 cm, or there is a written reason.
- Measure the shoulder height against the original. Jumong was about 3 cm low, Narda about 1.5 cm low at the outer edge. The number `shr` in the hero data lifts the collar bones in all moves, in degrees.
- A folded cloth looks folded: layers with slanted edges, creases that run to the knot, a print that the folds cut.
- Cloth on cloth lies on the measured surface below it and takes its bones from there, smoothed over the neighbours. Rows that are tucked in stay fixed, only the hanging part swings.
- **Upper torso [U] [M].** The user calls the first one "crushed or mashed", while the shirt itself matches the original within 2 mm. The skin inside the collar lies 1 to 3 cm too deep, so the neck stands in a dark funnel. Skin in a neckline or an armhole follows the original too, and so does the last ring of the neck. Compare idle, run, crouch and full draw, not only the rest pose.
- **Default berry pouch [U].** The pouch of the branch `claude/berry-pouch-polish` is the pouch of every hero, one each. It hangs at the right hip side, 74 degrees from the front. At 46 degrees the thigh throws it up in every stride [M]. The right arm steers around it early and softly. A push only at contact makes the arm jerk [M].
- **Terry cloth [U] [M].** Random noise on near white looks like glossy plaster. A towel needs rows of loops, a flat woven band under the letters, stitched side hems, a base color far below white, no hard shine and a pale fuzz at the edge.
- **Hems and openings [U] [M].** An opening with 24 to 48 points around looks like a stiff lampshade. The mesh near a hem is split twice, so there are four times as many points around. The split alone changes little: the hem needs real cloth motion with weight, a fixed thread length and contact. `drape.js` holds it for all heroes.
- **What a hem needs to stay clean [M].** The turned in edge follows the outside edge, it is never moved on its own. The leg under the cloth is a round solid, so the way out is always clear. The leg sweeps from its last place as seen from the hips: seen from the world it cuts through the cloth at running speed. Shorts travel with the thigh they rest on. The skin of the thigh goes on to the hip and stays under the cloth, or a dark hole shows when the knee comes up.
- **Folds show the thickness of the cloth [U] [M].** The user sees "very thin fabric". The cause is the number and the width of the folds, not the mesh: 26 painted folds around the waist, one every 3.7 cm and about 1 cm wide, are silk. Cotton jersey folds 4 to 7 cm wide [G], and there are few: 5 to 9 around a body. The rule holds for all layers at once: painted folds, folds in the shape, and the stiffness of the moving cloth. Test it by switching off one layer after another in the same pose.
- **An opening is a real opening [U] [M].** The mesh from the AI closes sleeve, collar and waist with a lid of cloth. From near, a sleeve with a lid looks like a cut of meat. Take the lid out. One layer of cloth is enough: a folded edge 0.3 cm thick, and the back of the cloth darker with the depth. A second layer inside breaks through the first one where the armpit squeezes.
- **The body goes on inside [U] [M].** After the lid is gone, no stump may show. The arm goes on at full thickness to a round shoulder, the thigh to the hip, the neck to the chest. The hidden part follows the edge it grows from, stays under the cloth in every frame, and moves with the bones of the cloth above it. The shorts go on up to the rope, so a lifted shirt shows a waistband and no open cup.
- **Test for hidden skin [M].** From each hidden point a line goes into the body. When it meets the outer side of the cloth within 3 cm, the point lies outside. A test with the nearest plane gives false alarms at every edge. `poke_shirt.js` does it for all clips.
- **Outer cloth lies on the inner cloth as it is drawn [M].** A shirt that only knows the leg below sinks into the shorts and shows up inside the leg opening. The last step of the shirt is a push out of the finished surface of the shorts, shared with the neighbours.
- **No seam without a reason [U].** The user calls the painted seam between shoulder and sleeve unnecessary. A plain shirt has a sleeve hem and a waist hem, nothing across the shoulder.
- **Every fix of one hero is checked on the heroes before it [U].** The deep collar of Jumong was in Narda too.

### 18.2 Lessons of the third hero, Inggo

- **One net for the upper body [U] [M].** Chest, neck and shoulders are one net of quads, laid on the original surface. The arms join it at a closed ring under the shirt. Both sides of that ring use one rule for how the skin moves under the cloth. With two rules the ring opens 2.7 cm when the arm lifts, with one rule it stays at 0.
- **A mesh gate before the paint [U] [M].** `meshq.py` prints for each part the share of quads, thin faces, corner angles, bent faces, poles, loose points and edges with three faces. A part goes to the paint only after it passes, or with a written reason. Narrow turned in edges and the tips of hair locks stay thin on purpose.
- **Spiky hair, lock by lock [M].** A remesh of the whole hair rounds the tips off. Each lock gets its own clean tube of quads along its middle line, on a smooth cap. A scalp part goes from the open ring of the skin up under the hair, so no gap shows above the ear or at the temple.
- **His pants [U].** Long denim pants, folded up to above the knee. They are not shorts with a cuff. The band shows two folds on top of each other, the pale inside of the denim, the open side seams and the old hem with two rows of thread at the top.
- **A folded band rides on the leg cloth [M].** Band and leg cloth as two free layers pass through each other in a knee slide. Each point of the band hangs on the 10 nearest places of the leg cloth. With one place per point the edge looks torn.
- **A knee that comes down in two frames [M].** Points of the cloth stay behind on the wrong side of the leg and one edge stretches to 18 cm. The setting `hard` in `drape.js` takes them back to the guide before the last rounds, and the stretch stays under 4 cm.
- **Pants under a shirt [M].** The raised thigh pushes the pants through the shirt under the rope. The last step moves every covered point of the pants back under the nearest place of the shirt.
- **Turned normals [M].** Near a sharp opening the calculated direction of a cloth point can turn around for one frame. The cloth step then throws the edge out by 12 cm. When the direction disagrees with the bones, the direction of the bones wins.
- **One closed body inside the clothes [U] [M].** The user wants no floating body parts when a player looks into a sleeve, a neck opening or a pant leg. Head, neck, chest, arms with hands and fingers, belly, pelvis, thighs, legs and feet are one closed surface. `hips.py` closes ribs to thighs with one tube of quads, and the soles of the feet. `open.js` counts open edges: only the eyes, the mouth and the skull under the hair may stay open. The part inside the pants is a smooth doll shape without any detail, painted as plain dark undershorts from the waist to the middle of the thigh. Never leave bare skin there: the heroes are children. The two parts of a shared ring get the same bones and the same cloth rule, so nothing opens in motion.
- **The pressed shoulder [U] [M].** The rest shape matched the sheet and the shoulder still looked pressed down in motion. Three reasons: the cloth rule pushed the skin away under the shirt strap, the strap floated 1 to 2 cm above it, and the top of the shoulder sank with the hanging arm. The strap now lies 0.7 cm over (0.55 let a thin edge of skin through at the back) the skin at the top. The top of the shoulder gets up to 1.3 cm of fullness while the arm hangs and little when it lifts (`sf`, step `web` in `inggo.js`). The target is the sheet: the shoulder starts level with the strap and goes over in a round curve.
- **The lump below the armpit [U] [M].** With the arm lifted over 60 degrees, the bones carry the round rest shape of the armpit along and it hangs out as a ball. Skin is pulled tight there. The step `web` moves every point of that place toward the middle of its neighbours, stronger with more lift, and the shirt over it takes the same step. Weights alone do not solve it. Look from the front and from 40 degrees behind, in aim, jump and full pull.
- **Look at shoulder and armpit in motion, not only at rest [M].** `shoulder.js` measures the line from neck to shoulder in the space of the chest in every move. It misses a floating strap, so the pictures decide.
- **Back pockets of jeans are modeled, not painted [U] [M].** The user wants them as real pieces of cloth, placed well. `pocket.py` builds each one: outer side, rounded thick edge, folded hem of two layers, and an opening that stands off with an inner side behind it. Measure along the round of the seat, not straight across, else they look stretched to the sides. A yoke seam runs above and dips to the middle seam. Each pocket hangs 2 to 3 cm under the yoke, at the same distance from the middle, with the outer corner higher by 5 degrees and the bottom narrower than the opening. The texture only adds thread, the short dense rows at the corners and wear. In motion every point is tied to one triangle of the pants with its height over it (`pockets` in `inggo.js`), and the pants under it sink in 0.45 cm so they never look out through it.
- **One name, one setting [M].** A new setting with the name of an old one took the old value and tore holes into the pants. Search the list first.
- **Cut both sides of a cloth into triangles as in a mirror [M].** A straight line of thread bends where the triangles run the other way. `asmi.py` turns the quads of the right side to match the left.
- **Hem of a shirt over a raised thigh [M].** The pants broke through the shirt for a tenth of a second when the knee drops into the slide. Slide the hem out along one smooth direction, between forward and the front of the thigh, and spread the step over its neighbours. Never push the pants away along the normal of a hem that is folded up: that normal looks the wrong way and tears the pants (`hide` in `inggo.js`).
- **Ribs under the arm [M].** Skin and cloth under the armpit belong to the chest. Only the last centimetres go with the arm. With more, a wing grows between arm and ribs.
- **Turned in edges get their own place in the texture [M].** An edge that shares the place of the outside takes over its trim and looks jagged.
- **Slippers [M].** The strap lies on the skin of the foot over its full width and goes down between the toes into the sole. The sole is a grid with a round edge.
- **The face is traced, not compared [U] [M].** The user wants the sheet on top of the model, not next to it. Trace the sheet by hand in dots: eye openings, lashes, brows, lips, jaw, ears. `hcam.js` renders the model with the same ruler, so both pictures lie on each other dot for dot. `trace.py` moves the finished mesh onto the lines and paints brows, lashes and lips from the same lines. Render, lay on top, mark, correct, repeat. His outline went from 10 dots off to under 1 (47.6 dots are 1 cm).
- **The same ruler for every hero [M].** `crop.py` cuts the face out of the sheet, `hcam.js` renders the model with the same dots a cm (`KK`), `grid.py` enlarges a part with a ruler for the tracing by hand. First bring the irises and the chin together, then judge the rest. The first look at the finished Narda and Jumong this way, on 2026-12-26: Jumong is close, only his mouth sits about half a cm too low and looks sad. Narda is further away: her brows are thinner, lighter and higher than on the sheet, her eyes rounder, her nose narrower, her ears larger and her skin lighter. Nobody saw it while the pictures stood next to each other. Both faces are repaired since then, see the next lines.
- **A finished hero gets a new face without a new build [M].** `facefit.py` reads only the page data of the hero (`HERO.json` and `a.png`), lays the head on the lines in `lines.py`, solves the blink again and hands over to `facepaint.py`. `faceall.sh nar` or `faceall.sh jum` does all of it, the crunch last. It writes into a copy of the site. Check the copy first, then install it. The outlines of Narda and Jumong end 1 to 3 dots from the sheet (about half a mm).
- **The outline is not the face [U] [M].** Jumong's outline lay 1 to 3 dots from the sheet, and the user still called him ugly. Laid on top again, the faults were inside the outline: one eye mirrored, a flat mouth 0.65 cm too low on one side, a long low nose from the side, blotchy old paint, hair paint on the ears. Trace eyes, lashes, brows and lips on both sides, nothing mirrored, nothing calmed down. Then compare inside the outline part by part, and compare the side views with the finished heroes in one picture.
- **Paint the face from the sheet, not over old paint [U] [M].** `facepaint.py` first makes one even skin, then lays the drawn light and shade of the sheet on it as a factor (sheet divided by its own cheek tone, to the power 0.75, because the light of the game adds its part). Brows, eyes and lips come as clean shapes from the lines. The tone is about 5 percent lighter than the cheek of the sheet, else the face looks darker than neck and arms in the film light. Judge that in the film camera.
- **A nose seen from the side [M].** `TIP` in `lines.py`: tip 0.34 cm up, 0.12 cm back. With 0.55 cm back the nose looks squashed. The front view does not show any of it.
- **Iris of the sheet [M].** Radius 1.46 cm on a ball of 3.75, pupil 0.82, darker in the upper half, the glint up and to the left of the picture in both eyes, the white a little gray. A small iris with a small pupil stares.
- **A new skin needs the hair roots again [M].** `roots.py` takes the root color from the old skin and lays it on the new one, never on the ears.
- **Narrow eyes need a bigger ball behind the same front [M].** Narda's opening became longer and lower. With the old ball the outer corner stood off the eye. Radius 2.15 to 2.95 cm, the front of the ball stays where it is, and `num.eye` in the aim shrinks by the same factor, else the iris leaves the middle.
- **Do not trace what the hair or the light hides [M].** Jumong's ears bent when the lines pulled at them. His ears stay as they are (`EARS=0`).
- **The lid closes from corner to corner [M].** Each point of the upper edge lands on the lower edge right under it, both corners stay still, and the skin up to the brow follows evenly. Otherwise dark specks stay in the corners. Look at the lid half shut and fully shut, from near: a shut lid also shows old paint that nobody sees on an open eye.
- **Look at the full pull, not at the moment after the shot [M].** `AIM=20 node hcam.js` shows it: left eye fully shut, iris in the middle, strong crunch beside the shut eye. At `AIM=50` the eye is already on its way open again.
- **One skin for the whole child [M].** When the face takes the tone of the sheet, head, arms and legs change by the same factor. Compare the render with the sheet, not the texture with the sheet: the light of the page adds its own part.
- **Brows are shapes [U] [M].** One clean shape with an even tone, a clear end and hardly any single hairs. An earlier version of this line asked for soft hairs: that read as dirt in the game.
- **The mouth of the sheet [U].** Jumong's first face had an even, calm line, because an early request said no smirk. On 2026-12-26 the user asked for a new trace of the sheet, so he now has its small smile, higher on his left. The newest request counts.
- **Both sides of a drawn face differ, keep that [M].** An earlier version mirrored one side to stay calm. The likeness came only with the higher left brow and the higher left corner of the mouth.
- **The smile of the sheet [U] [M].** His sheet shows an open smile, the user wants a proud look and a face like the sheet. The lips open along the traced line and one calm white band lies behind them, with no single teeth. `SMILE=0` in `trace.py` closes the lips on the same line.
- **A front view hides a bad profile [M].** The lips fitted from the front and stuck out like a beak from the side. Look at 0, 45 and 90 degrees after every step of the face.
- **The face follows only the head bone [M].** With 15 percent neck in the skin of mouth and chin, both slid 2 mm down as soon as the head tilted.
- **Blink after a new eye shape [M].** The upper lid must land on the new lower lid. `trace.blink` calculates that step again, else a gap or a bulge stays.
- **Ribbons beside an ear [U] [M].** The rule of the nearest body point fails on the thin ear: a ribbon cut up to 3 cm into the head in almost every running frame. Now a field tells how far head, ear and neck reach outward at each height, and the whole width of the ribbon stays outside. `rib.js` measures it: 0.00 cm in all clips.
- **A ribbon flaps less when it travels with the head [U] [M].** It feels only a smoothed wind and a soft share of the bounce. Every link still bends and twists a little, so it does not look like a stick. Thickness 3 mm.
- **One jaw line, seen from the side too [U] [M].** A face traced only from the front can get a double jaw: the outline fits, but the skin under the jaw keeps an old fold. Look at the head without paint, in game light, at 0, 35, 65 and 90 degrees (`gray.sh`), and at cuts through the jaw (`jaw.py`). `trace.py` solves cheek, jaw and throat as one bent sheet that holds its rim, then fits the front outline again. The paint also shades the underside of the jaw, so light does not draw a second line.
- **A ribbon also stays outside of strap, shoulder, chest, neck, rubber and hand [U] [M].** `ribx.js` counts real cuts between ribbon triangles and body triangles in every second frame. A rule for the middle line alone leaves the wide tail in the strap. Small patches of the ribbon look for the way out of the live body, and they share that way with their neighbors. When each point moves alone, the count is zero but the cloth gets pinched and pulled up to 21 times its length, so `ribj.js` measures stretch and jumps too. While he aims, the tail lies between neck and rubber, and the drawing hand brushes it aside (`ribs.js`).
- **Goggles are solid clear glass [U] [M].** A blue tint and one thin layer look like plastic. The lens is a real body: back face, side wall, three bevel rings and a domed front plate, 1.5 cm thick at drawing size. The bevel is bright toward the light and dark below, and the window lights show twice, in front and deeper at the back. That is what makes it read as thick. No color anywhere, no shadow. `glass.js` builds it from the outline of the old lens and hangs it on the head bone.
- **Goggles are a prop of their own [U] [M].** The user wants glass, wood and the black rubber of the slingshot, nothing else. `goggles.py` carves two wood cups with straight knife cuts between uneven marks, a step behind the front board and hard edges, and ties the bands with a wound strip and two short ends like on the slingshot. The paint works in real cm on the model: rings that run through the board, one even tone for each cut, pale fresh wood on every sharp edge, a few slips of the knife, soft dark where parts meet. It has its own picture of 1024 dots.
- **Look at what a removed part has covered [M].** Without the old rubber, the cut top of the ribbon and the edge of the scalp lay open. The ribbon now starts under the band, and the scalp at the temple takes the tone and the light of the skin.
- **Judge a face through a long lens [U] [M].** A close camera at 1.2 m swells the nose and pulls the face to the middle, and the user calls that skewed. The close cameras stand 4.2 times farther away with a narrow angle, a little below the eye line. Judge in the camera of the film, never only in the measuring camera.
- **Look at the profile before you send a face [U] [M].** Mouth and jaw pushed forward read as a duck face. `profile.py` changes only the depth, so the front view keeps the lines of the sheet. Look at 0, 30, 60 and 90 degrees.
- **Light with three soft tones [U] [M].** `tone.js`: light, middle and core, the dark side of skin turns red and never gray, a soft glow from below, hardly any hard shadow on skin. A soft front light belongs to each close camera. The shader of the game needs the same mark for skin, else the faces turn dark again.
- **One even skin for each hero [U] [M].** `skin.py` holds one tone for face, scalp, arms and legs. Narda is clearly the fairest, Jumong is brown. Wide soft warm zones, no spots.
- **Always build from the clean source [M].** `go.sh` starts from the untouched picture and mesh. A second run on its own result gave yellow lips.
- **A calm, good looking face wins over the drawn worry [U].** Jumong's sheet shows raised, worried brows. The user wants him relaxed and handsome: straight brows, clear eyes, level mouth, slim jaw, no smirk. Later the user took the brows of the sheet back and asked for the trace of the sheet. For Jumong the sheet counts now.
- **The place between strap and arm while aiming [U] [M].** A raised arm needs the muscle on top of the shoulder. Bones alone leave a step beside the strap. `delt` in `inggo.js` swells that place with the lift of the arm, for skin and strap alike, and runs before the ribbon, else the ribbon cuts into the new shoulder. The slope from neck to shoulder also needs its muscle at rest (`shoulder.py`). `shoulder_top.js` prints the line.
- **One film for each round, with all finished heroes [U].** They run side by side in the same moves at their real size of 1.30 m. One column on the right holds a close camera for each hero, head to chest. `trio_page.py` builds the page and only reads the pages of the heroes, `film3.js` films it. Every hero's code is a function of its own that gets the shared names as arguments. A `with` block does the same but runs three times slower.
- **Same movement for every hero [U] [M].** The motion code draws the heroes 150 to 167 cm tall, and the game shows them at 1.30 m. Without a correction, Jumong and Inggo run 4.96 and 4.87 m/s where Narda runs 6.25, and jump 17 to 19 cm lower. The first repair gave each hero an own tempo. The speed was right, but the feet drifted out of step and arms and legs were up to 100 degrees apart at a moment. The second repair is `K.size`, S / 149.6817: every distance, speed and push in `core.js` grows with it, also the limits that choose a gear or a jump, and the tempo is the same for all. Result for all three: jog 3.80 and run 6.25 m/s, 4.5 steps a second, running jump 6.26 m long and 131 cm high, slide 8.38 m, quick step back 2.80 m, shot gap 0.9 s, reload 3.5 s. Hips, spine and head are 0 degrees apart. Narda moves as before to the last digit.
- **Know the person before you copy a vibe [U] [M].** The user named a real person as the presence for Jumong. The first search had the wrong spelling and found another person, and three rounds went wrong because of it. When the user names a person, look at real pictures and confirm the right one before the first change. If the pictures cannot be opened, say so and ask for them at once. Take the presence, never the likeness: no moles, no marks, no measured copy of a face.
- **A liked face stays [U] [M].** Four rounds changed the face of Jumong after the user asked only for a normal expression of eyes and brows. Each round moved more: brows, jaw, nose, mouth, skin. The user rejected all of them and took back the face that lies on the sheet, worried brows included. When a request names one part, change that part and nothing else, on a copy, and show it beside the accepted face. When two tries fail, go back to the accepted face at once.
- **Keep every accepted face as a file [M].** Mesh and textures of each version the user has seen stay in an own folder with the time. Going back then takes one minute and the front view is the same to the last dot, which a picture difference proves.
- **Stylized, never realistic [U].** Compare with Narda and Inggo in one picture before the user sees it. A long narrow bridge, small adult lips and a long middle of the face read as a real adult, although each number looks right. The heroes have a short round nose, warm cheeks, a short middle of the face and a wide soft mouth.
- **The net of a face runs in even rings [M].** Rows pushed together at nose, lips and chin make a face look compressed. All heads share one layout of points, so `clean.py` can bring the spacing of a clean head to another one. A net cut into loose triangles is no repair. This step is tried, not accepted by the user: the form changes with it.
- **The lid shuts, the brow stays [M].** The step of the blink reached the brow and dragged its paint down like a drop. `lidkeep.py` lets the step run out between 1.25 and 1.75 cm above the eye. Look at the shut eye after every change of the face.
- **The armpit is a hollow between two folds [S] [U] [M].** In front the chest muscle, higher and farther down the arm. Behind it the back muscle, lower and nearer to the ribs. The skin between them stretches when the arm lifts and springs back. Creases stay soft and skin colored: dark lines look dirty and funny. `armpit.js`.
- **No doll joints [U] [M].** Where neck, arms and legs meet the torso, no mark shows. Both sides share the same points, the same weights, the same normals and the same paint, and every rule that moves one side moves the other. `seam.py` measures the step of the paint, `seam.js` the gap and the light in rest, aim and run. Goal: gap 0, step under 6 of 255.
- **An arm that was its own piece gets one closed net [M].** `net.py` takes the net of a finished hero, warps it to the rings of the new one and lays it on his own surface. A strip between two edges twisted and tore.
- **Texture rows are flipped [M].** Row = (1 - v) times height. A check without it reads wrong colors.
- **Plan and research first [U].** Look in the library of the skill, then search only for the gap, then write the plan, then build. Each finding goes into the library the same day.
- **What may differ between heroes [M].** The fit of the arms to the body, about 10 to 14 degrees. The knee and heel limit of Narda's skirt. The guard arm of Inggo: without his own offset the slingshot is 0.1 cm from the face, with it 3.0 cm. Jumong has the same offset, half as large (`num.il`), because his slingshot was 0.3 cm from his face in the guard. In a reload on the run Inggo opens the left elbow 16 degrees more (`num.fl`), and the slingshot stays 2.4 cm or more away in every move. Hair, towel, ribbons, cloth and face.
- **The hold of the slingshot is measured for each hero [M].** The eyes of Inggo are 3 cm lower than those of Jumong, and the same hold touches the face. The nearest distance in all clips is the number to look at, over 1.5 cm. The pull point sits at the nose, given by `num.nose` and `num.an` in absolute height. Left at the height of the hero before, it lifts the left arm behind the chest. The resting guard arm counts too: standing up from the crouch, the slingshot of Jumong came to 0.07 cm of the chin. With `num.il` at -10, 0, 0, -12 it stays 2.4 cm or more away in all 14 clips.

**Silhouette matching: how to prove that a face is the face of the sheet** (the user asks for it by this name)
- Cut every part of the face into its own silhouette with the same cutter on the sheet and on the render: brows, eye shapes, irises, glints, shade of the lids, lines under the eyes, wings of the nose, nose shadow, nostrils, upper lip, mouth line, mouth corners, shade under the lip, jaw, ears. Lay them on top of each other: green is the same, red is only the sheet, blue is only the model. The score is the shared area divided by the whole area of both. `scripts/match/score.py` does it, `facematch.sh N 0.8` runs one full round in about 50 seconds.
- Jumong went from 54 to 96 of 100 with it. 100 is not possible: the sheet is a soft painting, a line of a few dots loses 10 points for one dot, and an ear has few points.
- Look for the cause of a gap before you move a line. Three causes were not in the lines: the build step put an older head back over the new one, chin and mouth hung partly on the neck bone (`headbone.py`), and the cutter itself was wrong at the chin.
- Suspect the cutter too. When a red strip does not react to a change, look at the render at double size. The jaw is cut from a depth picture: it ends where the surface jumps back to the neck.
- Paint corrects itself: the ratio of both pictures goes into `corr.npy` and into the next paint. Limit the lightening near the brows, or a pale rim shows around them. Feather the edges of the corrected area. Start again without `corr.npy` after a change of the cutter or a failed round, or the same correction counts twice.
- A higher score is not always the better face. Stop when the next round only adds noise, and take the clean skin over the last point.
- The front view hides faults. After the last round look at blink, half blink, wink while aiming, 45 and 90 degrees on both sides, and the light of the game. Found this way: a brow that dents with the lid, a pale spot at the root of the ear, a neck that moved with the jaw.
- The brow stays when the lid shuts: the movement of the lid fades out over 26 dots under the brow.
- The sheet has shade of hair and band on the skin above the brows and at their outer ends. On the model it looks as if the face is pasted on the head. `above_brows` in `facepaint.py` clears only that place, with the pale rim on the top edge of the brow. The shade between brow and nose, beside the nose, at the mouth corners and under the lip stays: it is the form of the face, and without it the face looks flat. When the user names one shade, remove that one and keep the others.
- A map without a change: `hcam_bare.js` takes the picture without hair, ribbons and lenses, `rest2.js` the head points, `silmap.py` cuts and compares the parts, `silmap_sheet.py` makes one picture for each hero. Look at both cut pictures before you believe a score: a frame of glasses that joins the eye, or lips that lose their ends, is a fault of the cutter and not of the face. Soft parts (nose, lips, iris) are outlined by eye on both pictures with one ruler. Give two scores, one for the shapes and one for small shades and eye shine, because tiny parts pull one average down. The map shows only the front: look at the side view too.
- Small shape faults on a finished head need no new paint: `earlips.py` moves ears and lips smoothly to the lines of the sheet, and the paint rides along. Fit the ear to the filled outline row by row, not to single points, or it gets a corner. Always start from the finished head and its first outlines: a second run that starts from moved outlines moves nothing and still reports a high score. Draw the outline on the new picture and look before you believe the number.
- `shadefix.py` paints what is left: iris, eye shine, brow edges and small shades. Take the light of sheet and model broad and smooth (5 dots) before you divide them, leave the lips out, and hardly lighten (at most 6 percent). A sharp correction scores higher but gives blotches on the nose, pale spots at the mouth and boxes around the brows. The look wins over the score. The inner end of a brow thins out in single hairs.
- Shape and shade scores do not see the color of the skin. Measure forehead, cheek and chin on the sheet and on the model too, and put the heroes side by side. `skintone.py` warms face, neck, arms and legs in one step, so no edge shows. Narda stays lighter than the boys, but light tan and never white: about 214 179 147 on the forehead in the picture. Look at the blush from the side: what is soft from the front is a red patch there.
- When the skin of one hero changes, look at all of them side by side, in the gray world and in game light, and keep the order of the sheets: Narda lightest, Inggo golden tan, Jumong warm tan. `skintone_boys.py` does it for the boys. Go only a part of the way to the sheet: game light makes skin deeper once more. On the chin in the picture: Narda 213 177 147, Inggo 204 156 107, Jumong 200 155 108. Take the scalp part along, or a pale wedge stays at the hairline.
- The same light does not make the same shading: most of it is painted in the skin. Measure it for all heroes: how much darker than the chin are the eye socket, the place under the eye, the side of the nose, under the nose, under the lip and the edge of the jaw, on the sheet and on the model. `formshade.py` brings the soft shades of the sheet to a face that looks flat. Every border of the shade fades out, upward, sideways and onto the neck, or the face looks pasted on. Where hair throws a shadow on the sheet, take the shade from the clean side of the face. Nothing goes above the brows.
- `facefix_inggo.py` moves nose, nostrils and lips to the sheet with one smooth field, and paints iris, pupil and eye shine at the place of the sheet. A second big shine on the eye that nobody painted is the light on a glossy eyeball: set its roughness to 232 of 255. Move a nostril whole and press it only a little, a hard press smears the paint. After you paint a part at a set place, measure it again from the picture: a score from the set numbers always says 100.
- The iris of the sheet is brown, lighter below, with a small soft pupil. A hard gold ring, a big black pupil or a wide white shine from the light are not on it. Paint one small oval glint and keep the eyeball rough, so the light adds no second one.

## 19. Open questions and tests to run

| Question | Test |
|---|---|
| ~~Do the twist bones turn in our clips?~~ | **Answered in version 2: no, never.** Next: does the export way work in Unity? |
| Does a head with closed eye and mouth rings blink better and keep her likeness? | Narda, old and new head, no labels, the user picks |
| Does the skirt rule of 10.3 bring the leg cuts from 14 percent under 2? | Narda, all clips |
| Will the map side read the skin mask? | Ask, with the table in 3.2 as proof |
| 1024 or 2048 in the menu? | Two pictures on the user's phone |
| ASTC 5x5 or 6x6 on the face? | Same |
| One head layout for 12 faces? | Pilot with Narda and one boy |
| Half-angle bones at elbow and knee? | One arm, compare with the shape way that v43 uses |
| ~~Are the normal maps in `export_ue5` real detail or noise?~~ | **Answered in version 2: eleven are blank, one is real (Domeng)** |
| Can Karding's knee pivot move back 2 cm without hurting clips? | On a copy, all clips, before and after |
| Do smoothed face normals look better in the real shader? | Two pictures in the game, no labels, the user picks |
| Are the clips in the game the same files as the ones I read? | Ask the game side |
| Does GPU skinning in batches help with ten heroes on a cheap phone? | Only in the game |
| Which three anchors and which idle for each hero? | One page for each hero, user picks |
| Which heads tall for each hero? | Model sheets, user picks |
| How much do ten new heroes cost on a cheap phone? | Only in the game |
- **An arm needs human limits, not one fixed elbow direction. [U][T]** The user saw the arm turn backward in the reload. The code gave the elbow one fixed direction and nobody asked if a shoulder can do that. Measured in the old reload: upper arm lifted 65 to 75 degrees, pushed 28 degrees behind the back and twisted 60 degrees inward at the same time. On the jog the twist ran up to 179 degrees and the left wrist asked for 90 to 100. Healthy adults reach about 45 to 60 degrees behind the back and 70 to 90 of inward twist, and daily tasks need about 38 and 64. Rule now, in `core.js`: `strain` rates every place of the elbow (lift, behind the back, across the chest, twist, forearm, wrist, distance to the chest), `easy` takes the easiest place and goes there without a jump, `soft` lets the hand give in before the wrist breaks. The body helps: the chest turns 14 degrees to the pouch and leans 7. The fork stands up while the arm rests and tips over only with the draw. Check: `shoulder_check.js`, all phases of the slingshot, both arms. Numbers of the limits sit in `JL`.
- **A reach starts at the hand as it is now, never at a stored pose. [U][T]** The reload began at the place the hand had after the last shot. Out of idle, jog and run the hand first went back there, up to 24 cm away from the pouch, then down. The user saw it at once. Rule: in the first frame take the real place, turn and speed of the hand in the space of the chest, let the speed fade, and guide the hand to the moving pouch. The time follows the distance, 0.24 to 0.44 seconds. No fixed point over the pouch where the hand waits. The way bends only when the body is in between. Check: `reload_start.js`, eleven starts. The first frame may differ from the own path of the hand by 2 cm at most.
- **Do not roll the eyes without the lids. [U][T]** The reload turned the eyeballs up to 24 degrees to the pouch while the lids stayed. The white showed above the iris, and the user called it creepy. The head does the looking, the eyes stay in the middle. Look at the face in close-up in every phase, not only at the hands.
- **A big head comes down close to the slingshot. [M]** Jumong's chin came to 0.6 cm of the fork, also in plain idle, because his breathing lifts the forearm. `K.sl.num.il` lowers the resting left arm of one hero (6 degrees for him, now 2.9 cm or more in every move). A smaller bow of the head did not help: measure the cause first. Check: `slingshot_gap.js`.
- **The hand in the pouch: measure again after every change of the reload. [M]** The search-only reload brought Jumong's fingers 1.5 cm into the side of the pouch. `K.sl.num.dp` 1.5 cm higher makes it 0.2 cm, and the fingers still go into the opening.
- **Every hero crunches the skin between the eyes while one eye is shut. [U][M]** Two upright folds between the brows and two short folds over the root of the nose, brows in and down. Without it the wink looks dead. Narda had it and lost it: a new bake of the cloth folds wrote its last fold into the free channel of `w2.png`, and nobody looked at the face after it. `crunch.py` now owns that channel, finds the place from the eyes, runs last after every bake, and has a `check` mode that fails when the folds are gone.
- **The crunch belongs to the shut eye. [U]** The side of the open eye takes 0.3 of the fold depth (`OPEN` in `crunch.py`) and 0.5 of the brow pull (`OPENB` in `narda.js`), with a soft change over the middle. Even folds on both sides look wrong, because the open side does not squeeze.
- **Make the crunch smaller for a child with a big face. [M]** Scaled with the eye distance it made an old man of Jumong. He takes 0.8 of the size and 0.62 of the depth.
- **Thick brows need one wide pull. [M]** The narrow pull made for thin brows broke his painted brow into blocks. `frown_wide.py` moves the whole brow, and the pull fades over a distance longer than the move itself, or the skin folds over and shows a hard line.
- **The iris stays in the middle of the opening while a hero aims. [U][M]** The chin goes down for the shot, so the code rolled the eye 12 degrees up to look level, and half of the iris hid under the lid. The user called it funny and awkward. A limit now holds the eye at 3 degrees down. Judge an aim by the picture of the face, not by the true line of sight.
- **Only the arm that works leaves its motion. [U]** The left arm had a fixed low pose in the reload. Now it runs on as in the same move without a reload, 0.00 cm apart. Check: `left_arm.js`.
- **The forearm does not leave the elbow in one plane. [T]** Narda's has an angle of 8 degrees, so the solver put her hand 2.3 cm beside the target. Correct the target by the miss and solve again.
- **Never mix two elbow directions by adding them. [T]** When they point to opposite sides the elbow flips in one frame (5000 degrees per second here). Put the wishes in the same rating and let one search decide.
- **Cloth that hangs free is simulated, not swung. [U][T]** The towel was one angle for the whole sheet plus 1.8 cm of play, so it looked like a board. Now every point has its own speed, air presses on each small face, threads do not stretch, bending is easy, and back, arms and head are solid (`cape` in `jumong.js`, numbers in `TC`). Three things keep it calm: part of the body's sudden speed goes to the cloth directly, the air close to the back is slower, and in a fall the sheet stays level and does not stand up over the head. Check: `towel_check.js`.

---

## 20. Change log

| Version | Date | Change |
|---|---|---|
| 1 | 2026-12-24 | First version. Riot's shader article, Valve's guides, Unity and Android pages, Polycount, artist articles, five AI papers, 30 official agent pictures, measurement of all 12 heroes and of Narda v43 |
| 2 | 2026-12-24 | Second study. 15 new tests on all heroes: twist bones, blink, limb sizes, outlines, LODs, hidden triangles, face shade, small texture sizes, phone format, skin tones, pivots. Real child sizes from raw data. Valve's TF2 talks, Overwatch, Marvel Rivals, Epic, Blender Studio, one long AI-to-game report, three papers on AI judges and rigs. Corrected: normal maps in `export_ue5`, hand and foot size, upper arm against forearm, phone format |
| 3 | 2026-12-24 | How others get accurate heroes with an AI like me: one paper, two public work manuals, two reports. New number: share of the surface on closed rings, with the script `loops.py`. New: 8.11, 8.12, 10.3, 16.6, working rules 11 to 15, gate 2. Corrected: "79 percent quads" is not enough, the head, legs and skirt of Narda v43 still need real rows |
| 4 | 2026-12-24 | Hand study in its own page `HAND_STUDY.md`. New: list of faults of v45, 16.2b why we are far from VALORANT level, gate 2b for hands, hair rule in gate 6. Corrected: right finger lengths do not make a good hand |
| 5 | 2026-12-24 | The triangle limit is gone [U], see 8.2. New: 13.9 order of a texture at the level of VALORANT, 13.10 lessons on cloth, rope and hair, 9.0 audit from thumb to torso |
| 6 | 2026-12-24 | 9.0b the reload hand goes into the opening of the pouch. 13.10 hair hangs, lifts with speed, drapes over one shoulder, and floats a little differently each time |
| 7 | 2026-12-25 | 18.1 lessons of the second hero: original surface and character sheet first, likeness measured in cm, shoulder height, folded cloth, cloth on cloth |
| 8 | 2026-12-25 | 18.1 skin inside the collar, the default berry pouch and its place, terry cloth |
| 9 | 2026-12-25 | 9.0b the berry replaces the stone. 18.1 hems as real cloth, folds that show the thickness of the cloth |
| 10 | 2026-12-25 | 18.1: real openings with a whole body part inside, waistband up to the rope, test for hidden skin, cloth on the finished cloth below, no seam across the shoulder |
| 11 | 2026-12-25 | 18.1: limits of the shoulder, forearm and wrist choose the elbow, new shoulder check, the reload starts at the real hand, free cloth is simulated |
| 12 | 2026-12-25 | The reload is only the search in the pouch |
| 13 | 2026-12-25 | 18.1: eyes stay in the middle in the reload, the left arm keeps its motion |
| 14 | 2026-12-25 | 18.1: crunch between the eyes for every hero, its own tool and check, wide pull for thick brows |
| 15 | 2026-12-25 | 18.1: gap between slingshot and chin, hand in the pouch, both with a number per hero |
| 16 | 2026-12-26 | 18.2: armpit between two folds, no doll joints, plan and research first, an accepted face stays (Jumong keeps the face that lies on his sheet), the lid shuts without the brow. New scripts `net.py`, `seam.py`, `seamfix.py`, `under.py`, `lidkeep.py`, `clean.py`, `armpit.js`. New skill for props: `kalyeah-prop-craft` |
| 17 | 2026-12-26 | 8.5 and 8.6: hair and cloth get a library, a kit and checks like the props. Hair is big smooth masses that grow from crown, parting and hairline, no longer single locks |
| 18 | 2026-12-26 | 8.6: hair is one sculpted solid traced from the sheet, no bald place, skin under the hair colored |
| 19 | 2026-12-26 | 8.6: the hair is measured from the head of a normal person, new script `headtrace.py` |
| 20 | 2026-12-26 | 8.6: black hair for the first three heroes, long wavy and layered hair, cloth in the hair moves in with it |
| 21 | 2026-12-26 | 8.6: hair and items on the moving heroes, touch check over the whole take, lighter items |
| 22 | 2026-12-26 | 8.6: Jumong's bandana, towel, wristband and bracelets rebuilt; fine cloth hangs on the simulated net |
| 23 | 2026-12-26 | 18.2: Jumong's face traced again from the sheet on both sides, painted from the sheet, nose from the side, iris, hair roots after a new skin |
| 24 | 2026-12-26 | 18.2: silhouette matching of every face part with a score, `score.py` and `facematch.sh`; face on the head bone only; brow stays when the lid shuts |
| 25 | 2026-12-26 | 18.2: no shade of hair and band above the brows, every other shade of the face stays |
| 26 | 2026-12-26 | 18.2: silhouette map of Narda and Inggo, only measured, two scores |
| 27 | 2026-12-26 | 18.2: ears and lips of Narda moved to the sheet, paint kept |
| 28 | 2026-12-26 | 18.2: last paint of the face of Narda, smooth shades, the look wins over the score |
| 29 | 2026-12-26 | 18.2: skin tone is measured too, warmer skin for Narda |
| 30 | 2026-12-26 | 18.2: skin of the three heroes in one order, boys a step deeper than Narda |
| 31 | 2026-12-27 | 18.2: painted shading is measured and brought to one level for all heroes |
| 32 | 2026-12-27 | 18.2: silhouette match of Inggo, glossy eyeball, honest measuring |

**How to change this page:** write the new rule, the reason, the evidence mark and the date. When a [G] is tested, change the mark. When the user corrects something, it becomes [U] the same day.

---

## 21. Sources

- Texture steps, 13.9: https://80.lv/articles/creating-sova-from-valorant-with-blender-zbrush-marvelous-designer , https://80.lv/articles/volva-stylized-character-workflow-in-zbrush-and-substance-painter , https://80.lv/articles/001agt-stylized-character-art-workflow-from-blockout-to-render

Read in full or in the needed part, 2026-12-24, unless marked.

**Studio and engine**
- S1 Riot, VALORANT Shaders and Gameplay Clarity: https://www.riotgames.com/en/news/valorant-shaders-and-gameplay-clarity
- S2 Riot, Vyse design: https://playvalorant.com/en-us/news/dev/vyse-adapt-or-die
- S3 Interview about agent design, 2021: https://screenrant.com/valorant-agents-character-design-gameplay-riot-games-interview/
- S4 Interview with art director Moby Francke: https://www.inverse.com/gaming/valorant-art-style-interview-moby-francke
- S5 Interview about agent design, 2025: https://www.philstar.com/sports/2025/06/03/2447898/behind-scenes-valorants-agent-designs
- S6 Valve, Dota 2 character art guide: https://help.steampowered.com/en/faqs/view/0688-7692-4D5A-1935
- S7 Unity, models for good performance: https://docs.unity3d.com/6000.3/Documentation/Manual/ModelingOptimizedCharacters.html
- S8 Valve, Dota 2 item model requirements: https://help.steampowered.com/en/faqs/view/5FB8-4078-8B2A-C52B
- S9 Unity, Mesh LOD: https://docs.unity3d.com/6000.3/Documentation/Manual/lod/mesh-lod-introduction.html
- S10 Android and Arm, textures: https://developer.android.com/games/optimize/textures
- S11 Unity, Skinned Mesh Renderer: https://docs.unity3d.com/6000.3/Documentation/Manual/class-SkinnedMeshRenderer.html
- S12 Valve, TF2 talks of 2007 and 2008: https://cdn.fastly.steamstatic.com/apps/valve/2008/GDC2008_StylizationWithAPurpose_TF2.pdf , https://cdn.fastly.steamstatic.com/apps/valve/2008/GameFest08_ArtInSource.pdf
- S13 Epic, mesh quality for characters: https://dev.epicgames.com/documentation/fortnite/mesh-quality-guidelines-for-canvas-in-fortnite
- S14 Unity, GPU batched skinning: https://docs.unity3d.com/6000.3/Documentation/ScriptReference/MeshDeformation.GPUBatched.html
- S15 Unity, web performance: https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/develop/performance

**Artists, wikis and papers**
- A1 Polycount wiki, UV, edge padding, baking, normal maps: https://wiki.polycount.com/wiki/Texture_Coordinates , https://wiki.polycount.com/wiki/Edge_padding , https://wiki.polycount.com/wiki/Texture_Baking , https://wiki.polycount.com/wiki/Normal_Map_Technical_Details
- A2 Body numbers, see the sources in `narda/BODY_STUDY.md`. Some of them were read as extracts
- A3 Sova fan model, full workflow: https://80.lv/articles/creating-sova-from-valorant-with-blender-zbrush-marvelous-designer
- A4 Etugen, stylized character: https://80.lv/articles/etugen-sculpting-and-texturing-a-stylized-3d-character
- A5 LCQRemesh, loops for animation: https://arxiv.org/abs/2612.14255
- A6 Arc System Works, skinning: https://www.docswell.com/s/ASW_Academy/56JDMV-GG-Skinning
- A7 Polycount wiki, topology and limbs: https://wiki.polycount.com/wiki/Topology , https://wiki.polycount.com/wiki/Limb_Topology
- A8 BlenderWorld: https://arxiv.org/abs/2610.23986
- A9 Spatial inconsistencies: https://arxiv.org/abs/2604.00799
- A10 Frontier3DBench: https://arxiv.org/abs/2611.09017
- A11 3DHarnessBench: https://arxiv.org/abs/2609.06535
- A12 3DCodeBench: https://arxiv.org/abs/2606.01057 (parts read through a summary)
- A15 AnthroKids, raw list of 3,900 children: https://math.nist.gov/~SRessler/anthrokids/ . Numbers calculated with `kid.py`
- A16 Foot sizes of children: https://pmc.ncbi.nlm.nih.gov/articles/PMC6057271/
- A17 Marvel Rivals art team: https://80.lv/articles/inside-marvel-rivals-character-art-vfx-destruction-pipeline
- A18 TF2 against Overwatch: https://80.lv/articles/comparing-team-fortress-2-and-overwatch-art-direction
- A19 A Riot character artist on shape and reading: https://80.lv/articles/character-design-shape-language-and-readability/
- A20 From an AI model to 4,204 triangles, with all faults on the way: https://terryl.in/en/blog/ai-3d-base-body-retopo
- A21 Normals for toon light: https://80.lv/articles/achieve-clean-stylized-rendering-with-custom-normals-add-on-for-blender , https://80.lv/articles/get-clean-normals-for-stylized-shading-with-this-free-blender-tool
- A22 Blender Studio, toon shading: https://studio.blender.org/blog/cartoon-character-shading-with-geometry-nodes
- A23 Report of a talk by a Blizzard technical artist, Ana: https://www.invenglobal.com/articles/1701/ndc-2017-how-technical-artists-streamline-overwatch-character-development-in-the-case-of-ana
- A24 Automatic rigs: https://arxiv.org/abs/2602.12740 , https://arxiv.org/abs/2504.12451
- A25 Eyes, skin and the eerie effect: https://pmc.ncbi.nlm.nih.gov/articles/PMC4264966/ (read in part)
- A26 Hand-painted character with shine bands: https://80.lv/articles/how-to-enhance-hand-painting-with-blender-shaders-for-stylized-character-art
- A27 Oat, Animated Wrinkle Maps, 2007: https://www.advances.realtimerendering.com/s2007/Oat%20-%20Wrinkles%20-%20Course%20notes%20(SIGGRAPH%202007).pdf
- A28 Blender Studio, wrinkles by rule: https://studio.blender.org/blog/procedural-wrinkles/
- A29 AI judges for 3D: https://arxiv.org/abs/2606.18451
- A30 What limits AI judges: https://arxiv.org/abs/2606.10142
- A31 QuadLoom, an AI agent for retopology: https://arxiv.org/abs/2612.09587
- A32 Character Factory, work manuals for Claude, Blender and Unity: https://github.com/luccacerfz/character-factory-skills (read in part: rig, review, main page, parts of design)
- A33 A hero from drawings, work manual: https://github.com/grapeot/gpt_3d_skill
- A34 Monsters, automatic rig against own script: https://terryl.in/en/blog/tripo-auto-rig-vs-blender

**Search extracts only, not read on the page**
- E1 Neon interview: https://www.oneesports.gg/valorant/valorant-agent-design-neon-riot-games/
- E2 Riot job page, rigging: https://www.riotgames.com/en/work-with-us/job/2410682/technical-artist-ii-rigging-valorant-los-angeles-usa
- E3 Artist pages: https://www.artstation.com/artwork/q99O2N , https://www.artstation.com/artwork/3ddaGg , https://www.artstation.com/artwork/5Xer48 , https://www.artstation.com/artwork/vzzr26
- E4 Child proportions: https://ceramicsatlas.com/proportion-guide/child-proportions-by-age/
- E5 Helper joints: https://ariserigging.com/docs/attachments/helperjoints/
- E6 Automatic weights: https://arxiv.org/abs/2506.14714 , https://app.cinevva.com/guides/automatic-rigging-explained
- E7 Unity, texture compression: https://learn.unity.com/tutorial/editing-texture-settings-8595
- E13 Heights of Filipino children, page without a named source, so weak
- E14 Nose shape study: https://intjmorphol.com/wp-content/uploads/2026/05/Art_10_442_2026.pdf
- E15 Arc System Works on normals and vertex color. The handout did not open here: https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf
- E16 TF2 paper, poses in the mesh: search extract. The slides that I read do not say it
- E17 Texture hides mesh faults: search extract
- E18 Research note of a game team: https://github.com/RonildoBraga/lauder/issues/142
- E19 Moby Francke interview: https://www.inverse.com/gaming/valorant-art-style-interview-moby-francke
- E20 VALORANT agent design: https://www.ryanalexanderlee.com/valorant , https://playvalorant.com/en-us/news/dev/astra-from-sketch-to-key-art/
- E21 Hair chains: https://medium.com/outfit7/the-my-talking-angela-2-hair-system-46cf06181893 , https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-blueprint-animdynamics-in-unreal-engine , https://wiki.resonite.com/Dynamic_bone_chain_parameters , https://devforum.roblox.com/t/procedural-hair-simulation/4758093
- E22 Adobe, faceted normal texture: https://helpx.adobe.com/substance-3d-bake/common-issues/normal-texture-looks-faceted.html
- E23 Sculpting hands: https://www.creativebloq.com/3d-world/how-sculpt-detailed-3d-hand-21410804 , https://80.lv/articles/80-level-digest-great-resources-on-sculpting-hands-in-zbrush

**Pictures measured**
- 30 official agent pictures through https://valorant-api.com/v1/agents . Used for numbers only. None is in this repo.

**Our own pages**
- `Docs/CHARACTER_POLISH_PLAN.md`, `narda/RETOPO_PLAN.md`, `narda/BODY_STUDY.md`, `narda/ANIME_MOTION_STUDY.md`, `HANDOFF.md`
- `work/measure/`: `hero.py` (mesh, UV, bones, textures of one hero), `body.py` (body numbers), `new_mesh.py` (UV numbers of the new mesh), `pictures.py` (light and dark in a folder of pictures). `hero.py` and `body.py` run in Blender with the hero folder in the variable `HEROES`. New in version 3: `loops.py` (closed rings). New in version 2: `kid.py` (sizes of real children), `limb.py` (limbs and fingers of a hero), `blink.py` (closed eyes), `twist.py` (do the twist bones turn), `shape.py` (hidden triangles, outlines, LODs, pivots), `grid.py` with `shade.py` and `bleed.py` (face shade, small sizes and phone format)
- Map branch: the hero shader, the BRANCH V10 plan, the skills for rigging, animation and phone web
