# Kalyeah maps

Unity 6 URP game map (Branch V10) and test scene. Source art is built by Blender scripts in `SourceArt/BRANCH_V10`, Unity work is in `Assets/_Project`.
This repository is public: no secrets, no private details.

- Skills in `.claude/skills` hold what we learned: character-rigging, character-animation, skill-vfx, phone-web, map-making. Read the one that fits, not all.
- Map change: edit the scripts in `corner/`, run `SIDE=1 bash SourceArt/BRANCH_V10/corner/gate.sh`. Every line must pass before a commit.
- `[build]` in a commit message makes the web build. Builds share one Unity licence and wait for each other, over an hour each: collect changes first.
- Only cracks glow in the map. The camera may rise 4.1 m over the floor: the map is not finished as seen from higher.
- Code: reuse what is here, fix the cause where all callers meet, add no option nobody asked for, leave one check. This is about code. Never simplify art to save work.
- Say what was measured, what was only looked at, and what was not tried.
