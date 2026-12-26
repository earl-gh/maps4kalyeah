# What the user decided

Design doc (read only): (link kept out of this public repo)

All of this was said by the user while Narda was made. The newest decision stands. "All" is meant for every hero, "Narda" only for her.

## The goal
- Cool, anime-like, athletic. "Real cool as fuck animations and movement and not some awkward robotic stiff motions." A fast game like VALORANT, seen like Deadlock, moving like Fortnite.
- Game-ready and animation-ready matter more than a pretty mesh. Quads, clean rings.
- There is no triangle limit ("a bad project law"). Spend points where a bend or an outline needs them. A phone still has to run it, so measure.
- The texture must pass as a VALORANT character texture, for craft, never copied.

## Movement, all heroes
| Topic | Decision |
|---|---|
| Walk | There is no slow walk. A combat jog takes its place |
| Run | Body leans well forward, energetic, arms swing opposite to the legs, not too wide |
| Front button | Standing or jogging: crouch. Running: knee slide on **both** knees. No one-knee slide, no roll, no front flip |
| Backward | Jog backward or a quick step back. No backward run. The body leans a little back |
| Jumps | Standing and jogging share one jump. The running jump is longer and only comes from a run or a knee slide. No bunny hop |
| In the air | Body leans slightly back, arms like slow swimming strokes, opposite to the legs, elbows bent and alive. Snappy, not floating. No leg flies up before the landing |
| Stops | Jog and run have their own sudden stop |
| Turning | 360 degrees in every move, by joystick, all angles |
| Camera | Third person, a little nearer than Deadlock, always settles behind the way the hero goes. Only the player swings it. The hero never turns the head to where the camera points. It follows smoothly in turns |
| Control | The player feels in full control. Moves answer at once. Slightly quick |
| Stance | Composed for battle in every move, also in idle. The walk must not suddenly stand up straight |

**Never:** stiff, robotic, jittery, floaty, marching, goofy hips, too much swinging, bouncing. Arms like a scarecrow, a cloth hanger, Spider-Man, or stuck to the sides. Extra moves after the main move ("cringy"). Smears, trails, effects. A single hurt-looking arm in idle.
**Always:** head, chest, hips, limbs, hands and fingers move together as one body.

## Shooting, all heroes with the slingshot
- The ammo is the glowing blue berry with stem and leaves, never a stone. 7 berries, one shot at a time with its own stretch, fast like an archer. Then a reload of 3.5 seconds with the hand in the waist pouch. The design doc says 3 seconds: the user's 3.5 is newer, mention it once.
- Arms never bend or turn in a way that would hurt a real child. In the reload the upper arm hangs, the elbow points back and a little out, the chest turns to the pouch. The user called the old one shoulder breaking. Run `scripts/measure/shoulder_check.js` on every hero.
- While aiming with one eye shut every hero crunches the skin between the eyes (brows in and down, folds at the root of the nose). Run `scripts/mesh/face_dump.js`, then `crunch.py` LAST after every texture bake, and `crunch.py ... check` before every film. Look at the aiming face in close-up. Thick brows: `frown_wide.py`.
- The crunch is uneven: strong beside the shut left eye, much less on the right side where the eye is open.
- While aiming the iris sits in the middle of the open eye, never high under the lid (`EYE` in narda.js, or `K.sl.num.eye` for one hero). Look at a face close-up of every new hero.
- In the reload the left arm has no pose of its own, it continues the motion of the move. The eyes never roll toward the pouch, only the head bows. The user called rolled eyes creepy.
- The reload is only the search in the pouch. Never show a berry coming out of it and never show loading the slingshot.
- The reload guides the right hand from wherever it is right now straight to the pouch. No reset to a fixed point first, no waiting over the pouch.
- Free cloth such as Jumong's towel must be soft: it drapes when he stands and ripples when he runs, never a stiff board, never over his head.
- The hero really aims with the eyes: left eye fully shut, skin between the brows folds.
- Form, from a photo of a real shooter: body side on and upright, only the head turned to the target, slingshot held sideways.
- Bow arm (left): arm, wrist and hand one straight line, pushed forward with conviction. Only the left side pushes, the right shoulder stays.
- Pull hand (right): at the cheek beside the mouth, just under nose level, elbow level with the hand.
- No twisted or folded arm in any move. In slides, backward jogs and jumps the chest stays upright while the hips lean.
- A shot fits into every move. Check every combination.

## Body
- Real volume. Limbs are not a hollow straw, balloon, hot dog, jelly, slime or snake. The upper arm is never thinner than the forearm.
- The arm begins at the shoulder joint, not at the lower chest, also with raised arms.
- Correct anatomy from the whole body down to each finger. Realistic limits of rotation.

## Hands
- "Ugly hands" was rated -1. Check each finger, its root bone, the thumb, the skin between thumb and pointing finger, the gaps between knuckles.
- A tight fist has no gap and must not look as if it holds something. The thumb lies well on a simple closed fist.
- Every finger has a planned place in every move.

## Clothes
- Skirts and capes: the cloth cannot be passed, cannot tear, stretches a little, then borrows from its loose sides. No fixing case by case. No leg through the skirt, no floating front, no tent.
- Shirts: soft cotton, slightly thick, drapes on the body. Not tight like sports wear, not puffed with air. Creases and stretch when moving.
- Plain cloth stays plain. Never add a print or drawn lines that nobody asked for. Narda: no print at all.
- A belt or rope sits tight on the cloth and does not float, but does not cut in.
- **The berry pouch from the branch `claude/berry-pouch-polish` is the default pouch of every hero** ("this berry pouch will be their default berry pouch from now on"). One per hero, never next to an old one. No icon, nothing visible of what is inside. It hangs at the right hip. In front of the hip the thigh kicks it up in every stride.
- Under a skirt: black, short inner shorts.
- One of each thing. No doubled glasses or necklace when a new part replaces an old one.
- Glasses (Narda): thin metal frame, narrow rectangle, real glass.

## Hair
- One mass, light, in the style of an animated film, not strand by strand and not a stiff block.
- It hangs. Only speed or a jump lifts it. The highest lift has a limit, so the nape never shows bare.
- Each float looks a little different. What floats highest lands last.
- It lies over a raised shoulder only on that side. It is not glued to the back and never tucked into the nape.

## Picture quality
- No pixelated edges. No painted-in sunlight.

## Video
- Gray world, game camera, a small second window for the face and hands. Normal speed. A label for each part. Short and without repeats. Show every move together with a shot. No skills until the user asks for them. No "all movements" part at the end.
- Look at the frames of the finished film before sending.


## Added with Jumong
- Polish the original, do not build a new model. "the reference ... 1 is to 1 as much as possible. be very careful with the face."
- No smirk or smile as the default face.
- Keep and only clean the hair of heroes with short hair, no hair motion.
- Shoulders never look pulled down. Check them on every hero against the original.
- Folded cloth must look folded: bandana, towel. See `match-original.md`.
- Heroes are made in number order.

- Openings of clothes are real openings. A lid in the sleeve looks "like a meat cut". The arm, the thigh and the chest inside are whole, never hollow.
- No seam line between shoulder and sleeve: unnecessary, removed.
- A fault found on one hero is checked at once on all heroes that are already done.

## Added 2026-12-26 (Inggo)

- The body inside the clothes is complete: neck, arms, hands, fingers, torso, pelvis, thighs, legs and feet hang together. Players who peek into the clothes see no floating parts.
- The top of the shoulder must not look pressed down, and no extra skin bulges below the armpit in any move.
- The film of a hero: the game camera as the big picture, and at the bottom right a camera on face and upper body.
- Pockets and other sewn parts that a player sees are modeled with thickness and a real opening, not only painted.
- Ribbons never clip into face or ear. They flap little, look slightly thick, and never stiff.
- Inggo looks proud and sure of himself, a little boastful, cool.
- The face matches the character sheet. Lay sheet and model on top of each other, trace, mark and repeat. Pictures next to each other are not enough.
- No double chin and no double jaw: one clean jaw line from every side.
- Ribbons never clip into strap, shirt, shoulder, arm or slingshot.
- Glass has no color tint. It is clear, looks thick like real glass, and never like plastic.
- One output only: Narda, Jumong and Inggo run side by side, and one column of small screens on the right shows each one close, head to chest. No separate zoom film.
- Every hero has the same real speed at 1.30 m. A correction that one hero needs goes to all heroes, and the user hears about it before it goes in, with the reason. Never give one hero a different speed, jump or timing in silence.

## Added 2026-12-26 (faces, joints, props)

- Jumong keeps the face that lies on his sheet, with the brows of the sheet. The user rejected a calm version, a realistic version and a stylized rebuild, and took the earlier face back.
- Faces are stylized like Narda and Inggo, never realistic.
- Faces are not too dark. Narda is naturally lighter.
- No mark on the skin where arms, neck or legs meet the torso. The heroes are not jointed dolls.
- Armpit creases stay soft and never dark.
- The goggles of Inggo: thin frame of light brown carved wood with chiseled corners, thick clear glass, and the black rubber of the slingshot. No foam, no gasket.
- The area between strap and upper arm never looks pushed down, also while aiming.
- Plan first, search references first, then apply, and keep the research in the skill.
