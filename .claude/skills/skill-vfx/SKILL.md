---
name: skill-vfx
description: How to design, build and check effects of hero skills in Kalyeah (casts, projectiles, smoke, hits, areas, ultimates) for a phone browser. Read before making or changing any effect.
---

# Effects for skills

**The player must read three things in one look: where it is, whose it is, when it ends.** Beauty comes after that.

## Rules

- The main shape is exactly as big as the area that counts (0.85 to 1.2 of the real radius at most). Nothing stays behind for over half a second after the danger ends.
- Brightness is a budget by importance: step, basic shot, skill, ultimate. If a basic shot glows like an ultimate, nothing reads.
- Friend and enemy differ by colour **and** shape. In the map only cracks glow blue, so skills need another colour of light.
- **A mesh with a moving texture beats a cloud of particles.** A shockwave as one ring covers each pixel once; as puffs, five to seven times. Particles are the garnish.
- Three beats: gather, burst (1 to 3 frames, biggest and brightest), leave (5 to 20 times longer, shrinks or fades).
- Three to five layers, one job each: main shape, body, sparks, light on the ground, leftovers. One focus. They start 0.05 to 0.2 s apart, never all at zero.
- Size and speed never change in a straight line: fast out, slow end. Sparks shrink while smoke grows. Vary life, turn and size, so no two casts look cloned.
- Three colours at most: core nearly white, main, edge darker. Dark see-through body **under** the light, because pure light disappears on a bright wall.
- Test over the brightest and the darkest place of the map, and with ten copies at once.
- No more than three big flashes a second.

## Each skill has three effects

Hand (in the wind-up, follows the bone), travel (short trail, 0.15 to 0.2 s), landing (mark on the ground, burst, leftovers). Each hero has one motif in all of them,
from the Kalyeah doc: powder, thread, coconut, paper. Take shape and colour from the hero, not from a stock spell.

| Effect | Life | Start from |
|---|---|---|
| Release flash | 0.05 to 0.1 s | one card, random turn |
| Hit | sparks 0.15 to 0.35 s, dust 0.4 to 0.7 s | 1 flash, 8 sparks, 3 puffs |
| Shockwave | 0.25 to 0.35 s | one flat ring mesh, fast out |
| Burst | flash 0.08 s, body 0.3 to 0.5 s, smoke 1 to 2 s | smoke starts 0.05 s late |
| Area on the ground | as long as the skill | edge line at the true radius, faint fill |
| Trail | 0.15 to 0.2 s | `TrailRenderer`; call `Clear()` when reused |

## Phone browser limits

- Unity's **Particle System only**. VFX Graph needs compute, which WebGL 2 does not have.
- Whole screen: 300 to 500 living particles. One effect: 2 to 3 systems, under 100 particles each. See-through layers over the full screen: 2 at the peak.
- Cost is covered pixels times layers, not the count. First make soft cards fewer and smaller, then shorten life.
- Textures 256, all in one atlas, soft to zero before their edge, one shared material. No real light, no particle collision, no distortion (it needs a copy of the screen).
- Reuse from a pool. Never Instantiate and Destroy a shot. Draw each effect once in `BranchWebPhone.WarmUp`, or its first cast stops the game.
- Limit the size on screen, so a burst at the camera does not fill it.

## Check

Photograph it at 0, 0.05, 0.1, 0.2, 0.4, 0.8, 1.5 s from the game camera and look at every picture. Then ten at once. Then in the web build on the phone.

Sources: scenario-labs/skills (unity-vfx), MlsMoon/unity-legacy-vfx-creator (art reference), MIT; Apax1c/unity-gamedev-skills (unity-vfx), Apache 2.0.
Left out: VFX Graph, lit six-way smoke, distortion, htrivedi99 stylized fire (one fire only), the kits' scripts (written for other setups).
