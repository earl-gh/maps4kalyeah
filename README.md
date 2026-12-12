# maps4kalyeah — Map #1 `BRANCH` (Unity 6 URP Android + Blender SourceArt)

5v5 tactical plant-and-defuse mobile map (**The Youngstars: Breakers vs. Keepers**) blending **1896 Calle Escolta / Binondo** and **2026 Avenida Rizal / LRT-1 Carriedo** in Riot VALORANT hand-painted matte art direction with Valve Deadlock third-person over-the-shoulder (OTS) gameplay.

## Repository Layout
- `Assets/_Project/Maps/BRANCH/` — Master Unity scene (`Scenes/Map_BRANCH_Master.unity`), modular kits, V8 architectural cleanup kits, thick silver-crack Bridge A/B plates, elevated railed planters, textures, shaders, materials, lightmaps, APV & Umbra occlusion data.
- `Assets/_Project/Scripts/` — Runtime Deadlock OTS camera (`DeadlockCameraRig.cs`), CODM crouch/slide/slide-jump movement (`DeadlockHeroController.cs`), Guava Slingshot (*Tirador*) & Guava **Splitter**, CODM Buy-Phase Freeze (`BranchRoundManager.cs`), Bridge-only mobile HUD (`BranchMobileHudOverlay.cs`), and editor import rules.
- `Assets/_Project/Characters/` — 1.30 m *Youngstars* hero models, textures & compressed animations.
- `AgentScripts/` — Reproducible Unity world-assembly, collider/boundary & verification scripts (`AssembleBranchV3World.cs`, `UpgradeBranchV4CollidersAndBoundaries.cs`).
- `ConceptArt/` — Map concept art & tactical minimaps (`BRANCH`, `BLEND`, `FIESTA`, `VACATION`).
- `SourceArt/BRANCH_Latest/` — Blender 5.3 Python generators for architecture kits, silver Bridge plates, elevated railed planters, props, foliage & hand-painted texture pipelines.

## Cloning (Requires Git LFS)
```bash
git lfs install
git clone https://github.com/earl-gh/maps4kalyeah.git
```
Open the repository root in **Unity 6000.5.8f1** (`URP 17.5.0`, `Cinemachine 3.1.8`) and load `Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity`.
