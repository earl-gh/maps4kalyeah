# Hand study: from the palm bones to the closed fist

Made for the Kalyeah heroes, who are children of about 1.30 m. Used first on Narda. It covers how a real hand is built, what it can and cannot do, what the first new hand gets wrong, and the rules and checks that follow.

Marks: **[S]** a study or a review says it. **[W]** a weaker source, such as a drawing or rigging guide. **[M]** measured on our own mesh. **[G]** our own guess or choice.

## 1. What the user asks for

1. Check every finger, not only the hand as a whole.
2. Check the root bone of every finger, not only the tip.
3. Respect the limits of twist.
4. Model the skin between the pointing finger and the thumb.
5. A closed fist is really closed. No air inside, no gap between the fingers. It never looks as if it holds something.

## 2. The bones

Mean lengths from an X-ray table, adult, cm [S1]. Our hand is 14.7 cm long, so we use .778 of them.

| Finger | Palm bone | First | Middle | End |
|---|---|---|---|---|
| Index | 6.42 | 4.07 | 2.24 | 1.69 |
| Middle | 6.20 | 4.45 | 2.61 | 1.69 |
| Ring | 5.43 | 4.15 | 2.59 | 1.78 |
| Little | 4.89 | 3.26 | 1.85 | 1.65 |
| Thumb | 4.47 | 2.93 | none | 2.31 |

- A palm bone starts just past the wrist, not at the wrist. In our hand its root lies 2.2 to 2.75 cm past the wrist joint [M].
- Skin hides half of the first finger bone. The webs reach to about half of it and slope 45 to 50 degrees [S2]. So a finger looks shorter from the palm than from the back.
- The crease under a finger lies 14 to 20 mm past the knuckle joint in an adult [S3]. A crease drawn at the knuckle is wrong.

## 3. What every joint can do

| Joint | Moves | Does not move |
|---|---|---|
| Palm bones of index and middle | Almost nothing | They are the fixed post of the hand |
| Palm bone of ring | 15 degrees or less [S4, S5] | |
| Palm bone of little finger | 15 to 25 degrees, and it turns to the thumb while it bends [S4, S5, S6] | |
| Knuckle | 90 degrees of bend, about 20 to each side when straight | Sideways play stays to about 70 degrees of bend and then falls sharply [S7]. A bent finger cannot spread |
| Middle joint | 0 to about 105 by its own muscles [S8] | It is a hinge. No sideways, no twist |
| End joint | 0 to about 70 or 80 | It is a hinge, and it follows the middle joint at .5 to .75 of its bend |
| Thumb root | Lift 61, side 63, across 10 [S9] | Its roll of 10 to 23 degrees is not free. It comes with bend and lift [S10] |
| Thumb middle and end joint | 60 and 88 [S9] | No twist |

Rules that follow:

- **No finger bone ever turns round its own length.** If a tip looks wrong, the cause sits in the hinge line at the knuckle or in the palm bone. One degree of turn in the palm bone moves the tip like five degrees [S11].
- Each finger has its own hinge line. Ours tip by -5, 1, 6.5 and 13 degrees from index to little finger [G]. The tips then run together to the root of the thumb as the hand closes. They run toward one area, not to one exact point. In 240 normal fingers no hand has all four on one point [S11].
- **The thumb nail does not look the same way as the finger nails.** It sits turned by about 80 degrees [S12]. The first new hand has 56, and that alone makes the thumb look broken.
- Fingers never bend by one number. The little finger leads when the hand closes, the index leads when it opens, the thumb comes last [G].

## 4. The skin between thumb and pointing finger

- At rest the angle is about 36 degrees [S13]. It opens to 40 to 60 between the bones [S14] and to about 100 for a flat, fully spread hand [S15].
- The edge of the web runs from the base of the first thumb bone to the middle of the palm bone of the index [S16]. It is a sheet with a thin edge and a muscle on its back, not a corner.
- When the thumb lifts, the web opens like a fan. Points near the thumb go with the thumb, points near the index stay. The share runs evenly between the two.
- When the hand closes, the web folds and the muscle swells against the pointing finger. This closes the last hole of a fist.

## 5. The closed fist

A fist that looks as if it holds a stick has a tunnel. We measure the tunnel: cut the hand along the plane of every finger and add up the cells that lie in no flesh and have no way out (`void.py`).

| Version | Index | Middle | Ring | Little | Space between fingers |
|---|---|---|---|---|---|
| First fist | 1.13 sq cm | .31 | .34 | .12 | .20 to .26 cm |
| New fist | 0 | 0 | 0 | 0 | They touch |

What closes it, in order of effect [M]:

1. **Flesh that swells.** A real finger has a soft palm side. When it folds, the flesh has nowhere to go and fills the hollow. Skin that only follows bones leaves a tunnel at every angle. Each finger now swells up to .46 cm under the first bone, .22 under the others, up to .10 to the sides. The pads under the finger roots and the thumb web swell too. The driver is the bend of one joint, so it can become a corrective shape in Unity.
2. **More bend.** Knuckle 84 to 91, middle joint 101 to 116, end joint 73 to 84. Muscles alone reach about 104 to 107 at the middle joint [S8]. The last degrees come from the press of the thumb and the other fingers. That part is our guess [G].
3. **Right width.** Fingers are 4 percent wider than before. The space between two knuckles is about 1.1 finger widths, so the fingers must run together a little to touch.
4. **Thumb last.** It lies across the middle bones of index and middle finger, pad to the fingers [W1].

The skin on the back of the hand stretches 10 to 35 percent in a fist [S17]. The back therefore needs even quads and no crease drawn into the texture.

**Knuckles.** Three things make them read: a bump with its own ball of bone, a valley between two bumps, and enough points. A single point on the bend makes a spike or a square corner. We use one ring .4 cm before the joint, one on it and one .45 cm after it, and the back of the hand turns over 1 cm while the palm side turns over 2 cm.

## 6. Grip

- A hand on a handle is not a loose fist. For a thickness of 2.8 cm the four fingers differ in every joint. Measured grips on 10 to 120 mm bars give the start values [S18, S19].
- The solver moves the skin, not the bones, onto the wood. Pads touch, nothing lies deeper than .2 cm in the wood [M].

## 7. Checks for every pose

1. `haudit.py`: joint limits, end joint against middle joint, gap to the neighbour, tip place, way of the nail, cuts.
2. `gaps.py`: skin to skin between neighbours, tips to palm.
3. `void.py`: empty space inside. A closed fist has 0.
4. Pictures from six sides: back, palm, front of the fist, thumb side, little finger side, and from the eye of the player.
5. Look at the root first, then the tip.

## 8. What was wrong in our own work

- The first study looks only at how a fist ends, not at where bones start. Palm bones turned at the wrist, 2 cm too early.
- The middle bones were too long, the thumb was turned by 56 instead of about 80 degrees, and its roll had the wrong sign.
- Limits were typed from memory. Some poses passed 64 degrees of thumb lift, over the measured 61.
- "No cuts" was said about 10 poses. Three thumbs set by hand after that check cut up to .83 cm into a finger. **A pose that changes is checked again. A value set by hand is checked twice.**
- "Fingertips touch the palm" was taken as proof of a closed fist. The tunnel was still there. **Measure the thing the eye complains about, not a thing beside it.**

## 9. Not known

- No measured value found for the space between the knuckles in a fist, and none for how far flesh swells. Both come from looking and from our own measure.
- No public source from Riot or Valve on how they build hands.
- All bone tables are for adults. We scale them. Children have rounder, shorter fingers.

## Sources

S1 https://pmc.ncbi.nlm.nih.gov/articles/PMC13526157/ . S2 https://pmc.ncbi.nlm.nih.gov/articles/PMC5115922/ . S3 https://pubmed.ncbi.nlm.nih.gov/8222413/ . S4 https://pmc.ncbi.nlm.nih.gov/articles/PMC3928373/ . S5 https://pmc.ncbi.nlm.nih.gov/articles/PMC3788642/ (one person: 7.65 and 14.67 degrees). S6 https://pubmed.ncbi.nlm.nih.gov/8330771/ . S7 https://pubmed.ncbi.nlm.nih.gov/3610409/ . S8 https://pmc.ncbi.nlm.nih.gov/articles/PMC4372184/table/tbl3 (seen only as a search summary, the page does not open for us). S9 https://pubmed.ncbi.nlm.nih.gov/24426915/ . S10 https://pmc.ncbi.nlm.nih.gov/articles/PMC3940763/ , https://pubmed.ncbi.nlm.nih.gov/28888568/ , https://pmc.ncbi.nlm.nih.gov/articles/PMC3940759/ . S11 https://pubmed.ncbi.nlm.nih.gov/22423303/ , https://pmc.ncbi.nlm.nih.gov/articles/PMC10840131/ , https://pmc.ncbi.nlm.nih.gov/articles/PMC2807002/ . S12 Cooney and others 1981. S13 https://pmc.ncbi.nlm.nih.gov/articles/PMC7458833/ . S14 https://pmc.ncbi.nlm.nih.gov/articles/PMC10423802/ . S15 https://pmc.ncbi.nlm.nih.gov/articles/PMC11436336/ . S16 https://pmc.ncbi.nlm.nih.gov/articles/PMC2532268/ . S17 a review of hand skin strain, number read in an earlier round. S18 https://pmc.ncbi.nlm.nih.gov/articles/PMC6339738/ . S19 https://pmc.ncbi.nlm.nih.gov/articles/PMC4756747/ . W1 a drawing guide, weak.
