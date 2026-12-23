---
name: character-animation
description: Timing, poses and Unity rules for hero animation in Kalyeah, above all skill casts, dashes, attacks and hits. Read before making or changing a clip, a procedural pose or an Animator.
---

# Animation for heroes and skills

## A skill in five beats

| Beat | Length | What it does |
|---|---|---|
| Wind-up | basic 0.05 to 0.12 s, skill 0.2 to 0.35 s, ultimate 0.5 to 0.9 s | the body goes the opposite way; the enemy must be able to read it |
| Snap | 2 to 3 frames | hold, then change pose fast. No slow drift into the hit |
| Release | 1 frame | the effect, the sound and the damage start **here**. An extreme pose one frame before sells it |
| Hold | 0.05 to 0.2 s | the pose people remember. Longer for an ultimate |
| Recovery | 0.2 to 0.5 s | settle in parts; the player may already move, aim or dash out of it |

The lengths of the beats are our starting values, not measured from another game. Set them by feel, keep the order.

- Input answers in the same frame. Wind-up may delay the effect, never the first visible movement.
- Each skill has one clear silhouette. Fill the hero with black: it must still read at phone size, from behind, at the game camera.
- Lead with one part (hips for a throw, shoulder for a push). Then chest, arm, hand, prop, each 1 to 2 frames later. Nothing starts or stops together.
- Arcs for hands, feet and head. Left and right are never twins. Weight stands over the supporting foot.
- Fast is wide spacing, not a higher playback speed. A hard hit has no ease-in; a settle has one small overshoot.
- A part in the air falls with real gravity. A planted foot does not slide.
- Make key poses first, stepped, and approve them as a picture strip. Curves come last: letting the computer fill in early makes it float.

## Clip contract

Write down for every skill: start, release, end of hold, moment a dash or a move may cut it, whether legs are free, sockets used. Put them in **seconds**.
Name the clip `Anim_<Hero>_<Skill>`. Loops end one frame before the first pose repeats.

## Unity

- Code moves the hero; clips stay in place. A clip that carries travel slides or doubles the speed.
- Blend tree positions are real metres a second, measured from the clip, not 0, 0.5, 1. Speed that disagrees with the clip is what makes feet skate.
- Casts play on an upper-body layer with a mask, so the legs keep running. A layer without a mask takes the whole body.
- Turn off Has Exit Time for anything the player asks for. Use `CrossFadeInFixedTime`: plain `CrossFade` counts in clip lengths, not seconds. Blend in 0.05 to 0.1 s.
- A trigger waits until something uses it. Reset it when the moment has passed, or it fires late.
- Order here: Animator, then `BranchHeroBody` (hips, lean, dash legs, aim). Do not key what it drives. Check foot skate with numbers while moving forward, sideways and back.
- Test each cast while standing, running back, dashing and looking straight up.
- Hit stop 0.04 to 0.06 s normal, 0.10 to 0.15 s heavy, only on the hero and the target. Never stop the clock of a 5v5 match.

Sources: scenario-labs/skills (blender-animation, unity-animation), EL4CTEO/blender-skills (animation), majidmanzarpour/blender-game-skills, all MIT;
Apax1c/unity-gamedev-skills (unity-animation, game-feel), Apache 2.0. Left out: lip sync, film cameras, Timeline, root motion, mocap retargeting with Humanoid.
