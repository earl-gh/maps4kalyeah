// Run via:
//   unity command script run --file AgentScripts/CreateBranchV3Materials.cs --entry BranchV3Materials.BuildAll --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 180
// Outside Assets/ -> zero domain reloads!
// Builds all BRANCH V4 Smooth Painterly + 4-Tier Anti-Tiling materials cleanly in
// Assets/_Project/Maps/BRANCH/Materials_V3/ strictly synced to #156, #157, #162, and #164.
// Strict SRP Batcher variant discipline:
//   - Ground (q=1995): 2 variants (Strip+LayerBlend for PiedraChina/Limestone; Dual+LayerBlend for Asphalt/Patched)
//   - Walls/Roofs/Trims (q=2000): 4 variants max across all 16 materials!
//   - WaterV3 (q=2005) + FountainJet (q=3000) + BuyBarrier (q=3010)

using System;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class BranchV3Materials
{
    private const string TexV3 = "Assets/_Project/Maps/BRANCH/Textures_V3";
    private const string TexV2 = "Assets/_Project/Maps/BRANCH/Textures_V2";
    private const string MatV3 = "Assets/_Project/Maps/BRANCH/Materials_V3";
    private const string CharMatDir = "Assets/_Project/Characters/Materials";

    private enum AntiTileMode { None, Strip, Dual }

    public static string BuildAll()
    {
        EnsureFolder("Assets/_Project/Maps/BRANCH", "Materials_V3");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // Force-reimport Textures_V3 with V4 TextureImportRules (ORM ASTC_8x8, MacroWash Linear 512 ASTC_6x6, aniso=4, foliage coverage mips)
        int v3Reimported = 0;
        if (AssetDatabase.IsValidFolder(TexV3))
        {
            foreach (string g in AssetDatabase.FindAssets("t:Texture", new[] { TexV3 }))
            {
                AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(g), ImportAssetOptions.ForceUpdate);
                v3Reimported++;
            }
        }

        Shader shEnvLit     = RequireShader("BRANCH/Env/StylizedLit");
        Shader shDecal      = RequireShader("BRANCH/Env/MeshDecal");
        Shader shFoliage    = RequireShader("BRANCH/Env/Foliage");
        Shader shWater      = RequireShader("BRANCH/Env/WaterV3");
        Shader shFountJet   = RequireShader("BRANCH/VFX/FountainJet");
        Shader shBarrier    = RequireShader("BRANCH/VFX/BuyBarrier");
        Shader shSkybox     = RequireShader("BRANCH/Env/DuskSkybox");
        Shader shContact    = RequireShader("BRANCH/Char/ContactShadow");

        var missing = new List<string>();
        int built = 0;

        // Shared V5 secondary/peel & Soil-Dominant 1896 Floor textures (#199/#200)
        Texture2D texTejaMossyBC      = FindTex(missing, "T_Tile_Roof_TejaMossy_V4_BC", "T_Tile_Roof_Teja_V3_BC");
        Texture2D texYeroRustBC       = FindTex(missing, "T_Tile_Roof_YeroPaintedRust_V4_BC", "T_Tile_Roof_Yero_V3_BC");
        Texture2D texAdobePeelBC      = FindTex(missing, "T_Tile_1896_AdobeBrickPeel_V4_BC", "T_Tile_1896_Stucco_V3_BC");
        Texture2D texConcretePlastBC  = FindTex(missing, "T_Tile_2026_ConcretePlaster_V4_BC", "T_Tile_2026_RawConcrete_V3_BC");
        Texture2D texManilaSoilBC     = FindTex(missing, "T_Tile_1896_ManilaSoilDirt_V4_BC", "T_Tile_1896_PiedraChina_V3_BC");
        Texture2D texManilaSoilN      = FindTex(missing, "T_Tile_1896_ManilaSoilDirt_V4_N",  "T_Tile_1896_PiedraChina_V3_N");
        Texture2D texManilaSoilORM    = FindTex(missing, "T_Tile_1896_ManilaSoilDirt_V4_ORM","T_Tile_1896_Stucco_V3_ORM");
        Texture2D texPiedraBC         = FindTex(missing, "T_Tile_1896_PiedraChina_V3_BC",    "T_Tile_1896_PiedraChina_BC");
        Texture2D texPiedraN          = FindTex(missing, "T_Tile_1896_PiedraChina_V3_N",     "T_Tile_1896_PiedraChina_N");
        Texture2D texStuccoN          = FindTex(missing, "T_Tile_1896_Stucco_V3_N",          "T_Tile_1896_StuccoPlaster_V3_N");
        Texture2D texAsphaltPatchBC   = FindTex(missing, "T_Tile_2026_AsphaltPatched_V4_BC", "T_Tile_2026_Asphalt_V3_BC");

        Color shadow2026 = new Color(0.44f, 0.48f, 0.78f, 1f); // #199 V5 luminous cool-lavender 2026 twilight shadow bounce

        // =====================================================================
        // 1. V5 SOIL-DOMINANT 1896 FLOORS + 2026 ASPHALT (q=1995, _WORLD_UV_GROUND, #192/#199/#200)
        // =====================================================================

        // 1A. V5 Inverted 1896 Floor: ManilaSoilDirt_V4 Base (2.60m Dual) + PiedraChina_V3 Flagstones Peel (2.00m -> 40x50-67cm, h_stone Alpha!)
        built += BuildEnvMat("M_BRANCH_Tile_PiedraChina_V3", shEnvLit,
            bc:  texManilaSoilBC, n: texManilaSoilN, orm: texManilaSoilORM,
            baseCol: Color.white, worldGround: true, worldWall: false, worldTileScale: 0.385f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.82f, dielectricMinRough: 0.68f, specInt: 0.24f, envSpecInt: 0.28f,
            groundValScale: 0.95f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.26f,
            tintStrength: 0.16f, shadowFloorStr: 0.34f,
            peelMap: texPiedraBC, peelTint: Color.white, peelLipCol: Hex("#D4BA98"), peelLipStr: 0.0f, peelRough: 0.70f, peelStr: 0.92f,
            peelBumpMap: texPiedraN, peelScale: new Vector2(1.30f, 1.30f), soilBaseCoverage: 0.70f);

        // 1B. V5 Heritage 1896 Plaza Flagstones (Soil-Dominant 66% soil / 34% peeking stone)
        built += BuildEnvMat("M_BRANCH_Tile_Limestone_V4", shEnvLit,
            bc:  texManilaSoilBC, n: texManilaSoilN, orm: texManilaSoilORM,
            baseCol: Hex("#FAF5EC"), worldGround: true, worldWall: false, worldTileScale: 0.385f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.82f, dielectricMinRough: 0.68f, specInt: 0.24f, envSpecInt: 0.28f,
            groundValScale: 0.96f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.22f,
            tintStrength: 0.16f, shadowFloorStr: 0.34f,
            peelMap: texPiedraBC, peelTint: Color.white, peelLipCol: Hex("#D4BA98"), peelLipStr: 0.0f, peelRough: 0.68f, peelStr: 0.92f,
            peelBumpMap: texPiedraN, peelScale: new Vector2(1.30f, 1.30f), soilBaseCoverage: 0.66f);

        // Sync APV_Queue clone of PiedraChina_V3 so any APV-routed 1896 ground meshes get the exact same Soil/Piedra V5 bindings!
        Material apvPiedra = AssetDatabase.LoadAssetAtPath<Material>(MatV3 + "/APV_Queue/M_BRANCH_Tile_PiedraChina_V3_APVQueue2002.mat");
        Material lmPiedra  = AssetDatabase.LoadAssetAtPath<Material>(MatV3 + "/M_BRANCH_Tile_PiedraChina_V3.mat");
        if (apvPiedra != null && lmPiedra != null)
        {
            apvPiedra.CopyPropertiesFromMaterial(lmPiedra);
            apvPiedra.shaderKeywords = lmPiedra.shaderKeywords;
            apvPiedra.renderQueue = 2002;
            EditorUtility.SetDirty(apvPiedra);
        }

        // 1C. 2026 Manila Tarmac Asphalt (V5 calibrated 0.87-1.6cm grit + cool-lavender shadow bounce)
        built += BuildEnvMat("M_BRANCH_Tile_Asphalt_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_2026_Asphalt_V3_BC", "T_Tile_2026_AsphaltManila_V3_BC", "T_Tile_2026_AsphaltManila_BC"),
            n:   FindTex(missing, "T_Tile_2026_Asphalt_V3_N",  "T_Tile_2026_AsphaltManila_V3_N",  "T_Tile_2026_AsphaltManila_N"),
            orm: FindTex(missing, "T_Tile_2026_Asphalt_V3_ORM","T_Tile_2026_AsphaltManila_V3_ORM","T_Tile_2026_AsphaltManila_ORM"),
            baseCol: Color.white, worldGround: true, worldWall: false, worldTileScale: 0.48f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.68f, specInt: 0.24f, envSpecInt: 0.28f,
            groundValScale: 1.02f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.40f,
            tintStrength: 0.16f, shadowFloorStr: 0.46f,
            peelMap: texAsphaltPatchBC, peelTint: Color.white, peelLipCol: Hex("#CFCBC4"), peelLipStr: 0.0f, peelRough: 0.72f, peelStr: 0.88f,
            shadowFloorCol: shadow2026);

        // 1D. V5 Patched Aggregate / Weathered Tarmac (cold-mix repair patches + tar veins)
        built += BuildEnvMat("M_BRANCH_Tile_AsphaltPatched_V4", shEnvLit,
            bc:  texAsphaltPatchBC,
            n:   FindTex(missing, "T_Tile_2026_Asphalt_V3_N",  "T_Tile_2026_AsphaltManila_V3_N"),
            orm: FindTex(missing, "T_Tile_2026_Asphalt_V3_ORM","T_Tile_2026_AsphaltManila_V3_ORM"),
            baseCol: Color.white, worldGround: true, worldWall: false, worldTileScale: 0.48f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.70f, specInt: 0.24f, envSpecInt: 0.26f,
            groundValScale: 1.02f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.28f,
            tintStrength: 0.16f, shadowFloorStr: 0.46f,
            peelMap: FindTexOpt("T_Tile_2026_Asphalt_V3_BC"), peelTint: Color.white, peelLipCol: Hex("#CFCBC4"), peelLipStr: 0.0f, peelRough: 0.72f, peelStr: 0.65f,
            shadowFloorCol: shadow2026);

        // =====================================================================
        // 2. V5 CALIBRATED 6-FAMILY WALLS + QUARANTINED SUBWAY TILE (q=2000)
        // =====================================================================

        // 2A. 1896 Smooth Limewash Stucco + 24x9cm Ladrillo Peel (_PeelMap_ST=(1.51,1.51)!)
        built += BuildEnvMat("M_BRANCH_Tile_Stucco1896_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_1896_Stucco_V3_BC", "T_Tile_1896_StuccoPlaster_V3_BC", "T_Tile_1896_StuccoPlaster_BC"),
            n:   texStuccoN,
            orm: FindTex(missing, "T_Tile_1896_Stucco_V3_ORM","T_Tile_1896_StuccoPlaster_V3_ORM","T_Tile_1896_StuccoPlaster_ORM"),
            baseCol: Hex("#F7F3EA"), worldGround: false, worldWall: true, worldTileScale: 0.46f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.78f, specInt: 0.24f, envSpecInt: 0.20f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.62f, shadowFloorStr: 0.34f,
            peelMap: texAdobePeelBC, peelTint: Color.white, peelLipCol: Hex("#F5E8D6"), peelLipStr: 0.34f, peelRough: 0.88f, peelStr: 0.88f,
            peelScale: new Vector2(1.51f, 1.51f), vistaHazeStr: 0.14f);

        // 2B. V5 Heritage Manila Sage Plaster (unified 24x9cm Ladrillo peel!)
        built += BuildEnvMat("M_BRANCH_Tile_StuccoSage_V4", shEnvLit,
            bc:  FindTex(missing, "T_Tile_1896_StuccoSage_V4_BC", "T_Tile_1896_Stucco_V3_BC"),
            n:   texStuccoN,
            orm: FindTex(missing, "T_Tile_1896_Stucco_V3_ORM","T_Tile_1896_StuccoPlaster_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: true, worldTileScale: 0.46f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.78f, specInt: 0.24f, envSpecInt: 0.20f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.52f, shadowFloorStr: 0.34f,
            peelMap: texAdobePeelBC, peelTint: Color.white, peelLipCol: Hex("#ECE7DC"), peelLipStr: 0.34f, peelRough: 0.88f, peelStr: 0.88f,
            peelScale: new Vector2(1.51f, 1.51f), vistaHazeStr: 0.14f);

        // 2C. V5 2026 Painted Manila Palitada Plaster (uses Stucco_V3_N to kill 90-deg rotated formwork grooves! 0.4167 -> 240cm!)
        built += BuildEnvMat("M_BRANCH_Tile_ConcretePlaster_V4", shEnvLit,
            bc:  texConcretePlastBC,
            n:   texStuccoN,
            orm: FindTex(missing, "T_Tile_2026_RawConcrete_V3_ORM","T_Tile_2026_RawConcrete_ORM"),
            baseCol: Hex("#E8EAEB"), worldGround: false, worldWall: true, worldTileScale: 0.4167f,
            antiTile: AntiTileMode.Dual, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.76f, specInt: 0.24f, envSpecInt: 0.24f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.58f, shadowFloorStr: 0.46f,
            peelMap: FindTexOpt("T_Tile_2026_RawConcrete_V3_BC"), peelTint: Color.white, peelLipCol: Hex("#E0DDD6"), peelLipStr: 0.22f, peelRough: 0.86f, peelStr: 0.80f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // 2D. 2026 Clean Poured Formwork Raw Concrete (0.4167 -> exact 240x120cm phenolic formwork!)
        built += BuildEnvMat("M_BRANCH_Tile_RawConcrete_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_2026_RawConcrete_V3_BC", "T_Tile_2026_RawConcrete_BC"),
            n:   FindTex(missing, "T_Tile_2026_RawConcrete_V3_N",  "T_Tile_2026_RawConcrete_N"),
            orm: FindTex(missing, "T_Tile_2026_RawConcrete_V3_ORM","T_Tile_2026_RawConcrete_ORM"),
            baseCol: Hex("#E4E6EA"), worldGround: false, worldWall: true, worldTileScale: 0.4167f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 1.0f), stripJitter: 0.05f,
            bumpScale: 0.78f, dielectricMinRough: 0.72f, specInt: 0.24f, envSpecInt: 0.26f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.48f, shadowFloorStr: 0.46f,
            peelMap: texConcretePlastBC, peelTint: Color.white, peelLipCol: Hex("#E2DFD9"), peelLipStr: 0.16f, peelRough: 0.86f, peelStr: 0.82f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // 2E. 2026 Clean CHB Hollow Block (0.625 -> exact 40x20cm PH standard!)
        built += BuildEnvMat("M_BRANCH_Tile_CHB_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_2026_CHB_Unfinished_V3_BC", "T_Tile_2026_CHB_V3_BC"),
            n:   FindTex(missing, "T_Tile_2026_CHB_Unfinished_V3_N",  "T_Tile_2026_CHB_V3_N"),
            orm: FindTex(missing, "T_Tile_2026_CHB_Unfinished_V3_ORM","T_Tile_2026_CHB_V3_ORM"),
            baseCol: Hex("#E6E6E8"), worldGround: false, worldWall: true, worldTileScale: 0.625f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 0.5f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.78f, specInt: 0.24f, envSpecInt: 0.22f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.45f, shadowFloorStr: 0.46f,
            peelMap: texConcretePlastBC, peelTint: Color.white, peelLipCol: Hex("#DDDAD2"), peelLipStr: 0.30f, peelRough: 0.86f, peelStr: 0.90f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // 2F. V5 Eroded 1896 Adobe/Ladrillo Brick (0.694 -> exact 24.0x9.0cm ladrillo!)
        built += BuildEnvMat("M_BRANCH_Tile_AdobeBrick_V4", shEnvLit,
            bc:  texAdobePeelBC,
            n:   FindTex(missing, "T_Tile_1896_AdobeBrickPeel_V4_N", "T_Tile_1896_Stucco_V3_N"),
            orm: FindTex(missing, "T_Tile_1896_Stucco_V3_ORM",       "T_Tile_1896_StuccoPlaster_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: true, worldTileScale: 0.694f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 0.5f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.78f, specInt: 0.24f, envSpecInt: 0.22f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.36f, shadowFloorStr: 0.34f,
            peelMap: FindTexOpt("T_Tile_1896_Stucco_V3_BC"), peelTint: Color.white, peelLipCol: Hex("#F5E8D6"), peelLipStr: 0.30f, peelRough: 0.86f, peelStr: 0.80f,
            vistaHazeStr: 0.14f);

        // 2G. Quarantined Quiapo Underpass Glazed Subway Tile (1.00m -> exact 20x10cm 2:1 ceramic tile!)
        built += BuildEnvMat("M_BRANCH_Tile_SubwayTile_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_2026_SubwayTile_V3_BC", "T_Tile_2026_SubwayTile_BC"),
            n:   FindTex(missing, "T_Tile_2026_SubwayTile_V3_N",  "T_Tile_2026_SubwayTile_N"),
            orm: FindTex(missing, "T_Tile_2026_SubwayTile_V3_ORM","T_Tile_2026_SubwayTile_ORM"),
            baseCol: Hex("#D8DFE2"), worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.28f, specInt: 0.42f, envSpecInt: 0.48f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.15f, shadowFloorStr: 0.46f, shadowFloorCol: shadow2026);

        // =====================================================================
        // 3. V5 CALIBRATED 5-FAMILY ROOFS (q=2000)
        // =====================================================================

        // 3A. 1896 Sunlit Barrel Clay Teja Roof (2.00m -> 22.2x33.3cm!)
        built += BuildEnvMat("M_BRANCH_Tile_Teja_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_Roof_Teja_V3_BC", "T_Tile_1896_Teja_V3_BC"),
            n:   FindTex(missing, "T_Tile_Roof_Teja_V3_N",  "T_Tile_1896_Teja_V3_N"),
            orm: FindTex(missing, "T_Tile_Roof_Teja_V3_ORM","T_Tile_1896_Teja_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.50f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 0.5f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.68f, specInt: 0.24f, envSpecInt: 0.24f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.48f, shadowFloorStr: 0.34f,
            peelMap: texTejaMossyBC, peelTint: Color.white, peelLipCol: Hex("#A09A7C"), peelLipStr: 0.0f, peelRough: 0.88f, peelStr: 0.90f,
            vistaHazeStr: 0.14f);

        // 3B. V5 Aged Umber / Olive-Moss Teja Roof
        built += BuildEnvMat("M_BRANCH_Tile_TejaMossy_V4", shEnvLit,
            bc:  texTejaMossyBC,
            n:   FindTex(missing, "T_Tile_Roof_Teja_V3_N", "T_Tile_1896_Teja_V3_N"),
            orm: FindTex(missing, "T_Tile_Roof_TejaMossy_V4_ORM", "T_Tile_Roof_Teja_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.50f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 0.5f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.72f, specInt: 0.24f, envSpecInt: 0.22f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.42f, shadowFloorStr: 0.34f,
            peelMap: FindTexOpt("T_Tile_Roof_Teja_V3_BC"), peelTint: Color.white, peelLipCol: Hex("#B68C6B"), peelLipStr: 0.0f, peelRough: 0.84f, peelStr: 0.75f,
            vistaHazeStr: 0.14f);

        // 3C. 2026 Galvanized Zinc Yero Roof (2.40m -> 22 flutes = 10.9cm pitch + 0.80m laps!)
        built += BuildEnvMat("M_BRANCH_Tile_Yero_V3", shEnvLit,
            bc:  FindTex(missing, "T_Tile_Roof_Yero_V3_BC", "T_Tile_2026_Yero_V3_BC"),
            n:   FindTex(missing, "T_Tile_Roof_Yero_V3_N",  "T_Tile_2026_Yero_V3_N"),
            orm: FindTex(missing, "T_Tile_Roof_Yero_V3_ORM","T_Tile_2026_Yero_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.4167f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 1.0f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.44f, specInt: 0.32f, envSpecInt: 0.38f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.46f, shadowFloorStr: 0.46f,
            peelMap: texYeroRustBC, peelTint: Color.white, peelLipCol: Hex("#B67B66"), peelLipStr: 0.0f, peelRough: 0.86f, peelStr: 0.90f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // 3D. V5 Painted Sun-Faded Teal/Red-Oxide Yero Roof
        built += BuildEnvMat("M_BRANCH_Tile_YeroPaintedRust_V4", shEnvLit,
            bc:  texYeroRustBC,
            n:   FindTex(missing, "T_Tile_Roof_Yero_V3_N", "T_Tile_2026_Yero_V3_N"),
            orm: FindTex(missing, "T_Tile_Roof_YeroPaintedRust_V4_ORM", "T_Tile_Roof_Yero_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.4167f,
            antiTile: AntiTileMode.Strip, stripCell: new Vector2(1.0f, 1.0f), stripJitter: 0.055f,
            bumpScale: 0.78f, dielectricMinRough: 0.58f, specInt: 0.26f, envSpecInt: 0.30f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.40f, shadowFloorStr: 0.46f,
            peelMap: FindTexOpt("T_Tile_Roof_Yero_V3_BC"), peelTint: Color.white, peelLipCol: Hex("#9EA4AB"), peelLipStr: 0.0f, peelRough: 0.72f, peelStr: 0.75f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // 3E. V5 Smooth Elastomeric Flat Concrete-Tar Rooftop (switched Dual -> Strip for straight 278cm slab grid!)
        built += BuildEnvMat("M_BRANCH_Tile_RoofConcreteTar_V4", shEnvLit,
            bc:  FindTex(missing, "T_Tile_Roof_ConcreteTar_V4_BC", "T_Tile_2026_RawConcrete_V3_BC"),
            n:   FindTex(missing, "T_Tile_Roof_ConcreteTar_V4_N",  "T_Tile_2026_RawConcrete_V3_N"),
            orm: FindTex(missing, "T_Tile_Roof_ConcreteTar_V4_ORM","T_Tile_2026_RawConcrete_V3_ORM"),
            baseCol: Hex("#E4E6E9"), worldGround: false, worldWall: true, worldTileScale: 0.36f,
            antiTile: AntiTileMode.Strip, stripCell: Vector2.one, stripJitter: 0.04f,
            bumpScale: 0.78f, dielectricMinRough: 0.74f, specInt: 0.24f, envSpecInt: 0.20f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.42f, shadowFloorStr: 0.46f,
            peelMap: texConcretePlastBC, peelTint: Color.white, peelLipCol: Hex("#D4D6D9"), peelLipStr: 0.0f, peelRough: 0.88f, peelStr: 0.65f,
            shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // =====================================================================
        // 4. CYCLES-BAKED TRIMS, SIGNAGE, PROPS, HERO VEHICLES & 4-STYLE VISTA
        // =====================================================================

        // Variant W4: Standard _NORMALMAP _ORMMAP (Trims, LRT Steel, SubwayTile)
        built += BuildEnvMat("M_BRANCH_LRT_BlueSteel_V3", shEnvLit,
            bc:  FindTex(missing, "T_Trim_2026_Manila_V3_BC", "T_Trim_2026_Manila_BC"),
            n:   FindTex(missing, "T_Trim_2026_Manila_V3_N",  "T_Trim_2026_Manila_N"),
            orm: FindTex(missing, "T_Trim_2026_Manila_V3_ORM","T_Trim_2026_Manila_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.5f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.46f, specInt: 0.34f, envSpecInt: 0.40f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.12f, shadowFloorStr: 0.46f, shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        built += BuildEnvMat("M_BRANCH_Trim1896_V3", shEnvLit,
            bc:  FindTex(missing, "T_Trim_1896_Colonial_V3_BC", "T_Trim_1896_Colonial_BC"),
            n:   FindTex(missing, "T_Trim_1896_Colonial_V3_N",  "T_Trim_1896_Colonial_N"),
            orm: FindTex(missing, "T_Trim_1896_Colonial_V3_ORM","T_Trim_1896_Colonial_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.5f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.50f, specInt: 0.28f, envSpecInt: 0.34f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.16f, shadowFloorStr: 0.34f, vistaHazeStr: 0.14f);

        built += BuildEnvMat("M_BRANCH_Trim2026_V3", shEnvLit,
            bc:  FindTex(missing, "T_Trim_2026_Manila_V3_BC", "T_Trim_2026_Manila_BC"),
            n:   FindTex(missing, "T_Trim_2026_Manila_V3_N",  "T_Trim_2026_Manila_N"),
            orm: FindTex(missing, "T_Trim_2026_Manila_V3_ORM","T_Trim_2026_Manila_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 0.5f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.78f, dielectricMinRough: 0.50f, specInt: 0.28f, envSpecInt: 0.34f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.16f, shadowFloorStr: 0.46f, shadowFloorCol: shadow2026, vistaHazeStr: 0.14f);

        // Signage, MicroProps, Hero Vehicles, Weapon Rifle & Vista (q=2002 APV)
        built += BuildEnvMat("M_BRANCH_Signage_V3", shEnvLit,
            bc:  FindTex(missing, "T_BRANCH_Signage_Master_V3_BC", "T_BRANCH_Signage_Master_V3", "T_BRANCH_Signage_Master_BC"),
            n:   null,
            orm: FindTexOpt("T_BRANCH_Signage_Master_V3_ORM", "T_BRANCH_Signage_Master_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.0f, dielectricMinRough: 0.38f, specInt: 0.28f, envSpecInt: 0.32f,
            groundValScale: 1.0f, edgeLift: 0.04f, cavityStrength: 0.12f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.36f);

        built += BuildEnvMat("M_BRANCH_MicroProps_V3", shEnvLit,
            bc:  FindTex(missing, "T_BRANCH_MicroProps_V3_BC", "T_Props_ManilaMicro_V3_BC", "T_Props_ManilaMicro_BC"),
            n:   null,
            orm: FindTexOpt("T_BRANCH_MicroProps_V3_ORM", "T_Props_ManilaMicro_V3_ORM", "T_Props_ManilaMicro_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.0f, dielectricMinRough: 0.44f, specInt: 0.30f, envSpecInt: 0.34f,
            groundValScale: 1.0f, edgeLift: 0.08f, cavityStrength: 0.18f, puddleStrength: 0.0f,
            tintStrength: 0.18f, shadowFloorStr: 0.38f);

        // Hero Vehicles V4: gleaming stainless chrome Jeepney + varnished narra / amber-lit Tranvia!
        built += BuildEnvMat("M_BRANCH_Hero_Jeepney_V3", shEnvLit,
            bc:  FindTex(missing, "T_BRANCH_Hero_Jeepney_V3_BC", "T_Hero_Jeepney_Sarao_V3_BC"),
            n:   FindTex(missing, "T_BRANCH_Hero_Jeepney_V3_N",  "T_Hero_Jeepney_Sarao_V3_N"),
            orm: FindTex(missing, "T_BRANCH_Hero_Jeepney_V3_ORM","T_Hero_Jeepney_Sarao_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.62f, dielectricMinRough: 0.18f, specInt: 0.72f, envSpecInt: 0.96f,
            groundValScale: 1.0f, edgeLift: 0.08f, cavityStrength: 0.22f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.36f);

        built += BuildEnvMat("M_BRANCH_Hero_Tranvia_V3", shEnvLit,
            bc:  FindTex(missing, "T_BRANCH_Hero_Tranvia_V3_BC", "T_Hero_Tranvia_1896_V3_BC"),
            n:   FindTex(missing, "T_BRANCH_Hero_Tranvia_V3_N",  "T_Hero_Tranvia_1896_V3_N"),
            orm: FindTex(missing, "T_BRANCH_Hero_Tranvia_V3_ORM","T_Hero_Tranvia_1896_V3_ORM"),
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.60f, dielectricMinRough: 0.22f, specInt: 0.56f, envSpecInt: 0.78f,
            groundValScale: 1.0f, edgeLift: 0.08f, cavityStrength: 0.22f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.34f);

        built += BuildEnvMat("M_BRANCH_Weapon_Rifle_V3", shEnvLit,
            bc:  FindTex(missing, "T_BRANCH_Weapon_Rifle_V3_BC", "T_BRANCH_MicroProps_V3_BC"),
            n:   null,
            orm: FindTexOpt("T_BRANCH_Weapon_Rifle_V3_ORM", "T_BRANCH_MicroProps_V3_ORM"),
            baseCol: new Color(1.08f, 1.10f, 1.14f, 1f),
            worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.0f, dielectricMinRough: 0.24f, specInt: 0.68f, envSpecInt: 0.88f,
            groundValScale: 1.0f, edgeLift: 0.14f, cavityStrength: 0.18f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.34f);

        // Decal Materials V3/V4
        built += BuildDecalMat("M_BRANCH_ManilaDecals_V3", shDecal,
            bc: FindTex(missing, "T_BRANCH_ManilaDecals_V3_BC", "T_BRANCH_ManilaDecals_V3", "T_BRANCH_Weathering_Decals_BC"),
            n:  null,
            alphaBoost: 0.84f, smoothness: 0.12f, envSpec: 0.10f, baseCol: new Color(0.78f, 0.78f, 0.78f, 1f));

        built += BuildDecalMat("M_BRANCH_Weathering_Decals_V3", shDecal,
            bc: FindTex(missing, "T_BRANCH_Weathering_Decals_V3_BC", "T_BRANCH_Weathering_Decals_BC"),
            n:  null,
            alphaBoost: 0.72f, smoothness: 0.14f, envSpec: 0.12f, baseCol: new Color(0.84f, 0.82f, 0.80f, 1f));

        // Foliage V3/V4 (AlphaToMask On + coverage mips + spherical normal wrap!)
        built += BuildFoliageMat("M_BRANCH_Foliage_V3", shFoliage,
            bc: FindTex(missing, "T_Foliage_Manila_V3_BC", "T_Foliage_Manila_BC"));

        // 4-Style Dusk Vista Skyline (V5 >42m golden-peach atmospheric distance haze!)
        built += BuildEnvMat("M_BRANCH_Vista_DualEra_V3", shEnvLit,
            bc:  FindTex(missing, "T_Vista_DualEra_Manila_V3_BC", "T_Vista_Skyline_V3_BC", "T_Vista_Skyline_V2_BC"),
            n:   null, orm: null,
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.0f, dielectricMinRough: 0.78f, specInt: 0.10f, envSpecInt: 0.12f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.36f, vistaHazeStr: 0.46f);
        built += BuildEnvMat("M_BRANCH_Vista_Skyline_V3", shEnvLit,
            bc:  FindTex(missing, "T_Vista_DualEra_Manila_V3_BC", "T_Vista_Skyline_V3_BC", "T_Vista_Skyline_V2_BC"),
            n:   null, orm: null,
            baseCol: Color.white, worldGround: false, worldWall: false, worldTileScale: 1.0f,
            antiTile: AntiTileMode.None, stripCell: Vector2.one, stripJitter: 0.0f,
            bumpScale: 0.0f, dielectricMinRough: 0.78f, specInt: 0.10f, envSpecInt: 0.12f,
            groundValScale: 1.0f, edgeLift: 0.0f, cavityStrength: 0.0f, puddleStrength: 0.0f,
            tintStrength: 0.0f, shadowFloorStr: 0.36f, vistaHazeStr: 0.46f);

        // =====================================================================
        // 5. V4 DEEP TWILIGHT WATER (ANTI-CHEVRON), FOUNTAIN JET VFX & BUY BARRIER
        // =====================================================================
        Cubemap hdrCube = AssetDatabase.LoadAssetAtPath<Cubemap>(TexV3 + "/T_Cubemap_ManilaSunset_HDR.exr")
                       ?? AssetDatabase.LoadAssetAtPath<Cubemap>(TexV2 + "/T_Cubemap_ManilaSunset_HDR.exr");

        // V4.1 Deep twilight-teal optical absorption + capped grazing Fresnel <= 0.46 (kills Shot9 yellow-custard Estero water!)
        Color waterShallow = new Color(0.106f, 0.325f, 0.416f, 1f);
        Color waterDeep    = new Color(0.047f, 0.196f, 0.302f, 1f);
        Color esteroShal   = new Color(0.106f, 0.325f, 0.416f, 1f);
        Color esteroDeep   = new Color(0.047f, 0.196f, 0.302f, 1f);

        built += BuildWaterMat("M_BRANCH_Water_V3",          shWater, hdrCube, waterShallow, waterDeep,  ripple: 0.26f, domainWarp: 1.45f, foamStrength: 0.42f, reflectStrength: 0.72f, sunSpec: 1.05f);
        built += BuildWaterMat("M_BRANCH_FountainWater_V3",  shWater, hdrCube, waterShallow, waterDeep,  ripple: 0.26f, domainWarp: 1.25f, foamStrength: 0.48f, reflectStrength: 0.72f, sunSpec: 1.05f);
        built += BuildWaterMat("M_BRANCH_EsteroWater_V3",    shWater, hdrCube, esteroShal,   esteroDeep, ripple: 0.26f, domainWarp: 1.45f, foamStrength: 0.24f, reflectStrength: 0.70f, sunSpec: 1.05f);
        built += BuildWaterMat("M_BRANCH_Water_Estero_V3",   shWater, hdrCube, esteroShal,   esteroDeep, ripple: 0.26f, domainWarp: 1.45f, foamStrength: 0.24f, reflectStrength: 0.70f, sunSpec: 1.05f);
        built += BuildWaterMat("M_BRANCH_ManilaBayWater_V3", shWater, hdrCube, waterShallow, waterDeep,  ripple: 0.22f, domainWarp: 1.60f, foamStrength: 0.16f, reflectStrength: 0.74f, sunSpec: 1.05f);

        // NEW V4 Translucent Scrolling Aerated Fountain Jet Ribbon (kills Shot 3 solid toothpaste tubes!)
        Material jetMat = GetOrCreateMat(MatV3 + "/M_BRANCH_FountainJet_V4.mat", shFountJet);
        if (jetMat.HasProperty("_WaterTint"))    jetMat.SetColor("_WaterTint",    new Color(0.28f, 0.64f, 0.76f, 1f));
        if (jetMat.HasProperty("_FrothColor"))   jetMat.SetColor("_FrothColor",   new Color(0.98f, 0.94f, 0.86f, 1f));
        if (jetMat.HasProperty("_BaseOpacity"))  jetMat.SetFloat("_BaseOpacity",  0.34f);
        if (jetMat.HasProperty("_FrothOpacity")) jetMat.SetFloat("_FrothOpacity", 0.78f);
        if (jetMat.HasProperty("_FlowSpeed"))    jetMat.SetFloat("_FlowSpeed",    2.65f);
        if (jetMat.HasProperty("_StreakScale"))  jetMat.SetVector("_StreakScale", new Vector4(5.5f, 4.2f, 0f, 0f));
        if (jetMat.HasProperty("_SplashBoost"))  jetMat.SetFloat("_SplashBoost",  0.55f);
        if (jetMat.HasProperty("_EdgeSoftness")) jetMat.SetFloat("_EdgeSoftness", 0.85f);
        if (jetMat.HasProperty("_FresnelPower")) jetMat.SetFloat("_FresnelPower", 2.40f);
        jetMat.renderQueue = 3000;
        EditorUtility.SetDirty(jetMat);
        built++;

        // Contact Shadow V4 (slope-projected onto real ground at +8mm by DeadlockHeroController.LateUpdate!)
        Material csMat = GetOrCreateMat(CharMatDir + "/M_BRANCH_Hero_ContactShadow.mat", shContact);
        if (csMat.HasProperty("_ShadowColor"))   csMat.SetColor("_ShadowColor", new Color(0.03f, 0.04f, 0.09f, 1f));
        if (csMat.HasProperty("_ShadowOpacity")) csMat.SetFloat("_ShadowOpacity", 0.82f);
        if (csMat.HasProperty("_CoreRadius"))    csMat.SetFloat("_CoreRadius", 0.38f);
        if (csMat.HasProperty("_FalloffPower"))  csMat.SetFloat("_FalloffPower", 1.80f);
        EditorUtility.SetDirty(csMat);
        built++;

        // Buy Barrier V4 (feathered perimeter + inset holographic emitter rails — kills Shot 8 hard wall slicing!)
        Material bbMat = GetOrCreateMat(MatV3 + "/M_BRANCH_BuyBarrier_V3.mat", shBarrier);
        if (bbMat.HasProperty("_BaseAlpha"))           bbMat.SetFloat("_BaseAlpha",           0.15f);
        if (bbMat.HasProperty("_EdgeAlpha"))           bbMat.SetFloat("_EdgeAlpha",           0.66f);
        if (bbMat.HasProperty("_SideFadeWidth"))       bbMat.SetFloat("_SideFadeWidth",       0.065f);
        if (bbMat.HasProperty("_EmitterFrameInset"))   bbMat.SetFloat("_EmitterFrameInset",   0.045f);
        if (bbMat.HasProperty("_BaseEmitterHeightUV")) bbMat.SetFloat("_BaseEmitterHeightUV", 0.075f);
        if (bbMat.HasProperty("_TopFadeStartUV"))      bbMat.SetFloat("_TopFadeStartUV",      0.55f);
        bbMat.renderQueue = 3010;
        EditorUtility.SetDirty(bbMat);
        built++;

        // Dusk Skybox V3/V4 (2048x1024 painted Manila Bay sunset aligned to WSW sun!)
        Material skyMat = GetOrCreateMat(MatV3 + "/M_BRANCH_DuskSkybox_V3.mat", shSkybox);
        Texture2D skyTex = FindTex(missing, "T_Sky_ManilaDusk_Painted_V3", "T_Sky_ManilaDusk_Painted");
        if (skyTex != null && skyMat.HasProperty("_MainTex")) skyMat.SetTexture("_MainTex", skyTex);
        if (skyMat.HasProperty("_Rotation")) skyMat.SetFloat("_Rotation", 252.64f);
        EditorUtility.SetDirty(skyMat);
        built++;

        AssetDatabase.SaveAssets();

        var sb = new StringBuilder();
        sb.AppendLine($"BranchV3Materials (V4 Painterly + Anti-Tiling) COMPLETE: built={built}, reimportedV3Tex={v3Reimported}, missingTex={missing.Count}");
        if (missing.Count > 0) sb.AppendLine("Missing: " + string.Join(", ", missing));
        return sb.ToString();
    }

    private static int BuildEnvMat(
        string name, Shader sh, Texture2D bc, Texture2D n, Texture2D orm, Color baseCol,
        bool worldGround, bool worldWall, float worldTileScale,
        AntiTileMode antiTile, Vector2 stripCell, float stripJitter,
        float bumpScale, float dielectricMinRough, float specInt, float envSpecInt,
        float groundValScale, float edgeLift, float cavityStrength, float puddleStrength,
        float tintStrength, float shadowFloorStr,
        Texture2D peelMap = null, Color? peelTint = null, Color? peelLipCol = null,
        float peelLipStr = 0f, float peelRough = 0.86f, float peelStr = 0f,
        Texture2D peelBumpMap = null, Vector2? peelScale = null, float soilBaseCoverage = 0f,
        Color? shadowFloorCol = null, float vistaHazeStr = 0f)
    {
        Material m = GetOrCreateMat($"{MatV3}/{name}.mat", sh);
        if (bc != null) m.SetTexture("_BaseMap", bc);
        m.SetColor("_BaseColor", baseCol);

        if (n != null)
        {
            // V4.1 (#172/#176): Restore crisp VALORANT architectural edges & joints (minimum 0.76 on normal-mapped surfaces!)
            float crispBump = Mathf.Clamp(Mathf.Max(bumpScale, 0.78f), 0.72f, 0.86f);
            m.SetTexture("_BumpMap", n);
            m.SetFloat("_UseNormalMap", 1f);
            m.SetFloat("_BumpScale", crispBump);
            m.EnableKeyword("_NORMALMAP");
        }
        else
        {
            m.SetTexture("_BumpMap", null);
            m.SetFloat("_UseNormalMap", 0f);
            m.SetFloat("_BumpScale", 0f);
            m.DisableKeyword("_NORMALMAP");
        }

        if (m.HasProperty("_NormalFadeStart")) m.SetFloat("_NormalFadeStart", 24.0f);
        if (m.HasProperty("_NormalFadeRange")) m.SetFloat("_NormalFadeRange", 28.0f);
        if (m.HasProperty("_NormalFarFloor"))  m.SetFloat("_NormalFarFloor",  0.68f);

        if (orm != null)
        {
            m.SetTexture("_ORMMap", orm);
            m.SetFloat("_UseOrmMap", 1f);
            m.EnableKeyword("_ORMMAP");
        }
        else
        {
            m.SetTexture("_ORMMap", null);
            m.SetFloat("_UseOrmMap", 0f);
            m.DisableKeyword("_ORMMAP");
        }

        // World UV projection
        if (worldGround) { m.SetFloat("_WorldUvGround", 1f); m.EnableKeyword("_WORLD_UV_GROUND"); }
        else             { m.SetFloat("_WorldUvGround", 0f); m.DisableKeyword("_WORLD_UV_GROUND"); }

        if (worldWall) { if (m.HasProperty("_WorldUvWall")) m.SetFloat("_WorldUvWall", 1f); m.EnableKeyword("_WORLD_UV_WALL"); }
        else           { if (m.HasProperty("_WorldUvWall")) m.SetFloat("_WorldUvWall", 0f); m.DisableKeyword("_WORLD_UV_WALL"); }

        if (m.HasProperty("_WorldTileScale")) m.SetFloat("_WorldTileScale", worldTileScale);

        // V4 Anti-Tiling keywords
        if (antiTile == AntiTileMode.Strip)
        {
            if (m.HasProperty("_AntiTileStrip"))   m.SetFloat("_AntiTileStrip", 1f);
            if (m.HasProperty("_AntiTileDual"))    m.SetFloat("_AntiTileDual",  0f);
            if (m.HasProperty("_StripCellTiles"))  m.SetVector("_StripCellTiles", new Vector4(stripCell.x, stripCell.y, 0f, 0f));
            if (m.HasProperty("_StripMirrorU"))    m.SetFloat("_StripMirrorU", 1f);
            if (m.HasProperty("_StripCellJitter")) m.SetFloat("_StripCellJitter", stripJitter);
            m.EnableKeyword("_ANTI_TILE_STRIP");
            m.DisableKeyword("_ANTI_TILE_DUAL");
        }
        else if (antiTile == AntiTileMode.Dual)
        {
            if (m.HasProperty("_AntiTileStrip"))   m.SetFloat("_AntiTileStrip", 0f);
            if (m.HasProperty("_AntiTileDual"))    m.SetFloat("_AntiTileDual",  1f);
            m.DisableKeyword("_ANTI_TILE_STRIP");
            m.EnableKeyword("_ANTI_TILE_DUAL");
        }
        else
        {
            if (m.HasProperty("_AntiTileStrip")) m.SetFloat("_AntiTileStrip", 0f);
            if (m.HasProperty("_AntiTileDual"))  m.SetFloat("_AntiTileDual",  0f);
            m.DisableKeyword("_ANTI_TILE_STRIP");
            m.DisableKeyword("_ANTI_TILE_DUAL");
        }

        // V4/V5 Tier-3 Secondary Variant / Peel Blend (_LAYER_BLEND + Soil-Dominant _PeelBumpMap!)
        if (peelMap != null && peelStr > 0.001f)
        {
            if (m.HasProperty("_UseLayerBlend"))   m.SetFloat("_UseLayerBlend", 1f);
            if (m.HasProperty("_PeelMap"))
            {
                m.SetTexture("_PeelMap", peelMap);
                m.SetTextureScale("_PeelMap", peelScale ?? Vector2.one);
                m.SetTextureOffset("_PeelMap", Vector2.zero);
            }
            if (m.HasProperty("_PeelBumpMap"))     m.SetTexture("_PeelBumpMap", peelBumpMap);
            if (m.HasProperty("_PeelTint"))        m.SetColor("_PeelTint", peelTint ?? Color.white);
            if (m.HasProperty("_PeelLipColor"))    m.SetColor("_PeelLipColor", peelLipCol ?? Hex("#F5E8D6"));
            if (m.HasProperty("_PeelLipStrength")) m.SetFloat("_PeelLipStrength", peelLipStr);
            if (m.HasProperty("_PeelRoughness"))   m.SetFloat("_PeelRoughness", peelRough);
            if (m.HasProperty("_PeelStrength"))    m.SetFloat("_PeelStrength", peelStr);
            m.EnableKeyword("_LAYER_BLEND");
        }
        else
        {
            if (m.HasProperty("_UseLayerBlend")) m.SetFloat("_UseLayerBlend", 0f);
            if (m.HasProperty("_PeelBumpMap"))   m.SetTexture("_PeelBumpMap", null);
            m.DisableKeyword("_LAYER_BLEND");
        }
        if (m.HasProperty("_SoilBaseCoverage"))       m.SetFloat("_SoilBaseCoverage", soilBaseCoverage);
        if (m.HasProperty("_VistaHazeStrength"))      m.SetFloat("_VistaHazeStrength", vistaHazeStr);

        if (m.HasProperty("_DielectricMinRoughness")) m.SetFloat("_DielectricMinRoughness", dielectricMinRough);
        if (m.HasProperty("_SpecIntensity"))          m.SetFloat("_SpecIntensity", Mathf.Max(specInt, 0.24f));
        if (m.HasProperty("_EnvSpecIntensity"))       m.SetFloat("_EnvSpecIntensity", envSpecInt);
        if (m.HasProperty("_GroundValueScale"))       m.SetFloat("_GroundValueScale", groundValScale);
        // V4.1/V5: ZERO multi-color painted corners (_EdgeLift=0, _CavityStrength=0, _MacroHueStrength=0.025)!
        if (m.HasProperty("_EdgeLift"))               m.SetFloat("_EdgeLift", 0.0f);
        if (m.HasProperty("_CavityStrength"))         m.SetFloat("_CavityStrength", 0.0f);
        if (m.HasProperty("_PuddleStrength"))         m.SetFloat("_PuddleStrength", puddleStrength);
        if (m.HasProperty("_TintStrength"))           m.SetFloat("_TintStrength", tintStrength);
        if (m.HasProperty("_ShadowFloorColor"))       m.SetColor("_ShadowFloorColor", shadowFloorCol ?? Hex("#6A7AB6"));
        if (m.HasProperty("_ShadowFloorStrength"))    m.SetFloat("_ShadowFloorStrength", shadowFloorStr);
        if (m.HasProperty("_AOFloor"))                m.SetFloat("_AOFloor", 0.46f);
        if (m.HasProperty("_MacroHueStrength"))       m.SetFloat("_MacroHueStrength", 0.025f);
        if (m.HasProperty("_MacroWashStrength"))      m.SetFloat("_MacroWashStrength", 0.10f);
        if (m.HasProperty("_VerticalGradStrength"))   m.SetFloat("_VerticalGradStrength", 0.06f);
        if (m.HasProperty("_MacroRoughnessStrength")) m.SetFloat("_MacroRoughnessStrength", 0.08f);

        EditorUtility.SetDirty(m);
        return 1;
    }

    private static int BuildDecalMat(string name, Shader sh, Texture2D bc, Texture2D n, float alphaBoost, float smoothness, float envSpec, Color? baseCol = null)
    {
        Material m = GetOrCreateMat($"{MatV3}/{name}.mat", sh);
        if (bc != null) m.SetTexture("_BaseMap", bc);
        m.SetColor("_BaseColor", baseCol ?? Color.white);
        if (n != null) { m.SetTexture("_BumpMap", n); m.SetFloat("_UseNormalMap", 1f); m.EnableKeyword("_NORMALMAP"); }
        else           { m.SetTexture("_BumpMap", null); m.SetFloat("_UseNormalMap", 0f); m.DisableKeyword("_NORMALMAP"); }
        if (m.HasProperty("_AlphaBoost"))          m.SetFloat("_AlphaBoost", alphaBoost);
        if (m.HasProperty("_Smoothness"))          m.SetFloat("_Smoothness", smoothness);
        if (m.HasProperty("_EnvSpecIntensity"))    m.SetFloat("_EnvSpecIntensity", envSpec);
        if (m.HasProperty("_ShadowFloorColor"))    m.SetColor("_ShadowFloorColor", Hex("#6A7AB6"));
        if (m.HasProperty("_ShadowFloorStrength")) m.SetFloat("_ShadowFloorStrength", 0.34f);
        EditorUtility.SetDirty(m);
        return 1;
    }

    private static int BuildFoliageMat(string name, Shader sh, Texture2D bc)
    {
        Material m = GetOrCreateMat($"{MatV3}/{name}.mat", sh);
        if (bc != null) m.SetTexture("_BaseMap", bc);
        m.SetColor("_BaseColor", Color.white);
        if (m.HasProperty("_Cutoff"))              m.SetFloat("_Cutoff", 0.42f);
        m.EnableKeyword("_ALPHATEST_ON");
        if (m.HasProperty("_ShadowFloorColor"))    m.SetColor("_ShadowFloorColor", Hex("#5C70A4"));
        if (m.HasProperty("_ShadowFloorStrength")) m.SetFloat("_ShadowFloorStrength", 0.38f);
        EditorUtility.SetDirty(m);
        return 1;
    }

    private static int BuildWaterMat(
        string name, Shader sh, Cubemap cube, Color shallow, Color deep,
        float ripple, float domainWarp, float foamStrength, float reflectStrength, float sunSpec)
    {
        Material m = GetOrCreateMat($"{MatV3}/{name}.mat", sh);
        if (m.HasProperty("_ShallowColor"))      m.SetColor("_ShallowColor", shallow);
        if (m.HasProperty("_DeepColor"))         m.SetColor("_DeepColor", deep);
        if (m.HasProperty("_RippleStrength"))    m.SetFloat("_RippleStrength", ripple);
        if (m.HasProperty("_DomainWarpAmp"))     m.SetFloat("_DomainWarpAmp", domainWarp);
        if (m.HasProperty("_FoamStrength"))      m.SetFloat("_FoamStrength", foamStrength);
        if (m.HasProperty("_ReflectStrength"))   m.SetFloat("_ReflectStrength", reflectStrength);
        if (m.HasProperty("_SunSpecIntensity"))  m.SetFloat("_SunSpecIntensity", sunSpec);
        if (m.HasProperty("_WaterRoughness"))    m.SetFloat("_WaterRoughness", 0.08f);
        if (m.HasProperty("_FoamColor"))         m.SetColor("_FoamColor", new Color(0.90f, 0.92f, 0.94f, 1f));
        if (m.HasProperty("_HorizonSheenColor")) m.SetColor("_HorizonSheenColor", new Color(0.55f, 0.68f, 0.84f, 1f));
        if (m.HasProperty("_MaxReflectBlend"))   m.SetFloat("_MaxReflectBlend", 0.46f);
        if (cube != null && m.HasProperty("_SkyCubemap"))
        {
            m.SetTexture("_SkyCubemap", cube);
            if (m.HasProperty("_UseCustomCubemap")) { m.SetFloat("_UseCustomCubemap", 1f); m.EnableKeyword("_USE_CUSTOM_CUBEMAP"); }
        }
        EditorUtility.SetDirty(m);
        return 1;
    }

    private static Material GetOrCreateMat(string assetPath, Shader sh)
    {
        Material m = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
        if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, assetPath); }
        else if (m.shader != sh) m.shader = sh;
        return m;
    }

    private static Texture2D FindTex(List<string> missing, params string[] names)
    {
        Texture2D t = FindTexOpt(names);
        if (t == null) missing.Add(names[0]);
        return t;
    }

    private static Texture2D FindTexOpt(params string[] names)
    {
        foreach (string n in names)
        {
            foreach (string dir in new[] { TexV3, TexV2 })
            {
                foreach (string ext in new[] { ".png", ".tga", ".jpg" })
                {
                    var t = AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/{n}{ext}");
                    if (t != null) return t;
                }
            }
        }
        return null;
    }

    private static Shader RequireShader(string name)
    {
        Shader s = Shader.Find(name);
        if (s == null) throw new InvalidOperationException("Missing required shader: " + name);
        return s;
    }

    private static void EnsureFolder(string parent, string child)
    {
        if (!AssetDatabase.IsValidFolder($"{parent}/{child}"))
            AssetDatabase.CreateFolder(parent, child);
    }

    private static Color Hex(string hex)
    {
        ColorUtility.TryParseHtmlString(hex, out Color c);
        return c;
    }
}
