---
name: character-rigging
description: Edge loops (rings) round the joints, skin weights, twist bones and pose tests for the Kalyeah heroes. Read before changing a hero's mesh, topology, weights or bones, and before accepting one.
---

# Rings, weights and bones

A bend looks right when three things agree. Fix them in this order, because a later one cannot hide an earlier one:
**1. pivot place, 2. rings of edges, 3. weights, 4. a helper bone or corrective shape.** Never smooth weights over a wrong pivot.

## Measure first

    blender -b --python .claude/skills/character-rigging/joint_check.py -- Assets/_Project/Characters/Models/C01_Narda.fbx

It bends elbows, knees, wrists, shoulders and hips with the skinning Unity uses and prints rows of edges, blend, thickness and stretch.
It was tried on test arms of known quality: a clean elbow keeps about 75% of its thickness at 100 degrees, one with a single row is caught
as "needs 3 rows", hard weights as "doll", a blend over the whole arm as "rubber". It cannot see beauty, so always look at the poses too.
Loose clothes can be counted as "bones of the other side": look before removing those weights.

## Rings

- **Three rings at every hinge** (elbow, knee, finger, wrist): one on the crease, one on each side of it. The outer two hold the volume.
- Rings close on themselves and stand square to the limb. A ring that spirals or runs along the limb creases wrongly.
- More rows on the outside of the bend, which stretches, than in the crease, which folds. Triangles may merge rows on the inside.
- Shoulder: rings follow the deltoid and run round the armpit, not straight across the chest. Hip: rings follow the crease of the groin.
- Eyes and mouth: closed rings round each. Upper and lower lid have the same count.
- Poles (where 3, 5 or more edges meet) sit where nothing moves, never on a crease ring.
- Spend triangles on the silhouette and on joints; use big ones on flat still parts. Automatic remeshing gives no rings: fine for props, never for a joint.
- Limb rings of 8 to 12 vertices suit our budget. Keep the UV seams, or rebake the textures after a change of topology.

## Weights

- **Block first:** every vertex 100% to its nearest bone, then pose. If that already looks nearly right, the pivots and rings are good.
- Then blend. At a hinge the blend is about one limb thickness long. Shorter breaks like a doll, longer bends like rubber.
- Two or three bones a seam, **four at most a vertex**, sum exactly 1, drop anything under 0.01 before smoothing.
- Automatic weights fail silently and leak over the crotch and the armpits. Count vertices without weight; strip left bones from the right half.
- Hard things (buckles, slingshot, badges, teeth, eyes) follow one bone at 100%.
- Tight clothes take the weights of the skin under them, copied and applied, so they never drift. A skirt or coat tail needs its own bones or a
  copy limited to close, aligned skin, or it tears between the legs.
- Wrist: spread the turn over the forearm with a twist bone (about 1.0, 0.66, 0.33, 0.1 from the hand to the elbow). Without one the wrist wraps like a candy.
- Blender's Preserve Volume, Corrective Smooth and bendy bones do not reach Unity. Judge with them off.
- Deep bends (over 100 degrees) may need one helper bone at the elbow or knee. Prefer that to a shape key: it is cheaper on the web, which skins on the CPU.

## Bones

- Pivots in the middle of the volume, elbows and knees bent 1 to 3 degrees in the rest pose, one hinge axis for each.
- Do not rename bones and do not change the rest pose: every hero shares the clips, and `BranchHeroBody` finds pelvis, spine_01 to 03, head, thigh, calf and foot by name.
- One root, scale applied, no mirrored scale.

## Poses to look at

Arms up, arms crossed for aiming, elbow 100, knee 110, wrist turned 80, crouch, full stride, dash (one leg long, one folded), slide, look up and down.
Test one motion at a time first, so it is clear which joint fails, then the real clips. Check armpit, elbow, wrist, groin, knee, collar, from front, side and three quarters.

Sources, all MIT: scenario-labs/skills (blender-rigging, blender-retopology, maya-deformation), EL4CTEO/blender-skills (character-rigging, retopology-uv,
clothing), majidmanzarpour/blender-game-skills (rigging-animation). Left out: Rigify and new skeletons (ours is shared), Unreal and Roblox parts, face capture, film subdivision.
