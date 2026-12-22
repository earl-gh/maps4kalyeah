# BRANCH V10: handoff to a session on the owner's PC

Read `Docs/BRANCH_V10_PLAN.md` first. It is approved. Follow its phases and stop at each review.
Where the plan says work runs in the cloud, the owner now prefers their own PC and its Blender.

## State
- Branch: `claude/tender-heisenberg-fh7v62`. Only the plan and this file are new; no map work has been built yet.
- Next: phase 1 (layout spec v3, validator, greybox, minimap, 10 key views, strategy sheet, walkable web page), then stop for Review 1.
- Unity login is not needed for phase 1. Never ask for the password in chat.

## Data and disk limits (owner is on mobile data)
- Look for existing copies of both repos on the PC before downloading anything.
- `maps4kalyeah`: clone with `GIT_LFS_SKIP_SMUDGE=1`; its LFS assets total about 500 MB. Pull single files with `git lfs pull --include`.
- `characters4kalyeah`: about 1 GB even as a shallow clone. Use a partial, sparse clone, read only.
- Do not install Unity locally (15 GB+). Ask before any download over 50 MB or any install.
- The PC has limited memory (repo docs say 7.7 GB): one heavy program at a time.

## Findings
- `Map_BRANCH_Master.unity` is binary; geometry was reconstructed from `AgentScripts/UpgradeBranchV4CollidersAndBoundaries.cs` (live V6 to V9 geometry) and the layout JSON.
- `branch_layout_spec_v2.json` is stale and has a UTF-8 BOM; read it with `utf-8-sig`.
- All 12 `*_Unity.fbx` heroes in the characters repo measure 1.00 tall. The map metrics assume 1.30 m, so confirm the in-game scale before fixing cover heights.
- Metrics: run 6.4 m/s, dash 6.5 m in 0.22 s, slide starts at 8 m/s, smoke 8.2 m, plant 4 s, defuse 7 s, detonation 45 s, round 100 s.
- Hip camera 2.4 m / 56 deg, ADS 1.5 m / 40 deg; standing camera stays under 2.13 m.
- Shoulder swap code to remove: `DeadlockCameraRig.cs` (V), `BranchTouchInputRouter.cs` (Q), `BranchMobileHudOverlay.cs` (button).
- Background Blender has multires and mesh filters but no live brush strokes; those need an open Blender window.
