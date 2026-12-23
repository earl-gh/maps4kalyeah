---
name: phone-web
description: What makes the Kalyeah web build slow or jerky on a phone and what to check. Read before changing build settings, shaders, the HUD or anything drawn every frame.
---

# Smooth on a phone browser

- **Set the code speed in the build step** (`UseFastCodeOnWeb`). Unity keeps it in Library, so a fresh machine silently uses "Shorter Build Time" and every script runs slow.
  The log must say `[V10] Web code: ... -> RuntimeSpeed`. The LTO variant failed to link on GitHub.
- `Application.targetFrameRate = -1` on the web. Any number uses a timer and judders.
- Starting memory near the real use. Growing it copies everything and can crash a phone.
- A shader is built at its first use and stops the game. Draw everything once at the start (`BranchWebPhone.WarmUp`), and add new effects there.
- The web skins characters on the CPU. Ten heroes cost far more than one: keep vertices, bones and four weights low, and test with ten.
- No threads: `Task.Run` hangs the page for good.
- Pixels: `half` in shaders, four texture reads or fewer, no copy of the screen, no depth texture unless used. 2x MSAA is cheap on phones.
- Few shader variants: `shader_feature_local`, not `multi_compile`.
- Moving HUD parts sit on a canvas of their own.
- Aim for 65% of the frame time (10.8 ms at 60). A phone gets hot and slows down after some minutes, so test for ten.
- Find out first whether pixels or scripts are slow: the number in Settings shows both the frame rate and the share of pixels. If fewer pixels do not help, it is scripts.

Sources: Unity-Technologies/unity-agent-plugin (optimize-web; facts only, no text copied), scenario-labs/skills (unity-web, unity-mobile) and
adevra/unity-shader-agent-skills, MIT. Left out: WebGL 1 rules (Unity 6 has none), stores, ads, and "directional light maps for the web".
