// Run via:
//   unity command script run --file AgentScripts/CreateBranchV2Materials.cs --entry BranchV2Materials.BuildAll --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class BranchV2Materials
{
    public const string MatDirV2 = "Assets/_Project/Maps/BRANCH/Materials_V2";
    public const string TexDirV2 = "Assets/_Project/Maps/BRANCH/Textures_V2";
    public const string CharMatDir = "Assets/_Project/Characters/Materials";
    public const string CharTexDir = "Assets/_Project/Characters/Textures";
    public const string CharNormDir = "Assets/_Project/Characters/Textures/Normals";
    public const string CharModelDir = "Assets/_Project/Characters/Models";

    private static readonly string[] HeroIds =
    {
        "C01_Narda", "C02_Jumong", "C03_Inggo", "C04_Jopay",
        "C05_Oriang", "C06_Paeng", "C07_Kikay", "C08_Karding",
        "C09_Manoy", "C10_Tere", "C11_Pamela", "C12_Domeng"
    };

    public static string BuildAll()
    {
        EnsureFolder(MatDirV2);
        EnsureFolder(CharMatDir);

        Shader shEnvLit  = RequireShader("BRANCH/Env/StylizedLit");
        Shader shDecal   = RequireShader("BRANCH/Env/MeshDecal");
        Shader shWindow  = RequireShader("BRANCH/Env/FakeInteriorWindow");
        Shader shFoliage = RequireShader("BRANCH/Env/Foliage");
        Shader shSkybox  = RequireShader("BRANCH/Env/DuskSkybox");
        Shader shShaft   = RequireShader("BRANCH/Env/LightShaft");
        Shader shHero    = RequireShader("BRANCH/Char/StylizedHero");
        Shader shBarrier = RequireShader("BRANCH/VFX/BuyBarrier");
        Shader shSmoke   = RequireShader("BRANCH/VFX/TacticalSmoke");

        var sb = new StringBuilder();
        var missing = new List<string>();
        int count = 0;

        // 0. Audit zero shader compile errors across ALL 9 V2 shaders
        Shader[] allShaders = { shEnvLit, shDecal, shWindow, shFoliage, shSkybox, shShaft, shHero, shBarrier, shSmoke };
        int shaderErrors = 0;
        foreach (Shader s in allShaders)
        {
            if (ShaderUtil.ShaderHasError(s))
            {
                shaderErrors++;
                sb.AppendLine($"[ERROR] Shader has compile error: {s.name}");
                foreach (var msg in ShaderUtil.GetShaderMessages(s))
                    sb.AppendLine($"   {msg.severity} {msg.file}:{msg.line} {msg.message}");
            }
        }

        // 1. Painted Manila Bay Golden-Hour Skybox Panorama (ZERO MS-Paint white disc!)
        Material mSky = CreateOrUpdate($"{MatDirV2}/M_BRANCH_DuskSkybox_V2.mat", shSkybox);
        Texture2D skyTex = LoadTex($"{TexDirV2}/T_Sky_ManilaDusk_Painted.png", missing);
        if (skyTex != null)
        {
            mSky.SetTexture("_MainTex", skyTex);
            mSky.SetFloat("_UsePanorama", 1.0f);
            mSky.EnableKeyword("_USE_PANORAMA");
        }
        else
        {
            mSky.SetFloat("_UsePanorama", 0.0f);
            mSky.DisableKeyword("_USE_PANORAMA");
        }
        mSky.SetColor("_Tint", Color.white);
        mSky.SetFloat("_Exposure", 1.05f);
        mSky.SetFloat("_Rotation", 252.64f); // Aligns painted sun u=0.451 to WSW Manila Bay (Sun_ManilaDusk Euler 25, 55, 0!)
        mSky.SetVector("_SunDirection", new Vector4(-0.7424f, 0.4226f, -0.5198f, 0f));
        mSky.SetColor("_SunHaloColor", new Color(1.0f, 0.76f, 0.46f, 1.0f));
        mSky.SetFloat("_SunHaloPower", 14.0f);
        mSky.SetFloat("_SunHaloIntensity", 0.14f);
        EditorUtility.SetDirty(mSky);
        count++;

        // 2. Primary Architectural Trim Sheets (BC + OpenGL N + Packed ORM [R=AO, G=Rough, B=Metal] -> _NORMALMAP ON!)
        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Trim1896_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Trim_1896_Colonial_BC.png",
            $"{TexDirV2}/T_Trim_1896_Colonial_N.png",
            $"{TexDirV2}/T_Trim_1896_Colonial_ORM.png",
            zoneTintHex: "#F7E6CE", tintStrength: 0.45f, grimeStrength: 0.42f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.36f, envSpecInt: 0.72f, bumpScale: 1.05f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Trim2026_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Trim_2026_Manila_BC.png",
            $"{TexDirV2}/T_Trim_2026_Manila_N.png",
            $"{TexDirV2}/T_Trim_2026_Manila_ORM.png",
            zoneTintHex: "#E5EAF2", tintStrength: 0.38f, grimeStrength: 0.45f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.40f, envSpecInt: 0.80f, bumpScale: 1.05f, missing: missing);

        // 3. Seamless Tileables (Ground uses _WORLD_UV_GROUND -> ZERO stretched zebra slabs!)
        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Tile_PiedraChina_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Tile_1896_PiedraChina_BC.png",
            $"{TexDirV2}/T_Tile_1896_PiedraChina_N.png",
            $"{TexDirV2}/T_Tile_1896_PiedraChina_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.35f,
            worldUv: true, worldScale: 0.28f, puddleStrength: 0.78f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.38f, envSpecInt: 0.78f, bumpScale: 0.95f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Tile_Stucco1896_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Tile_1896_Stucco_BC.png",
            $"{TexDirV2}/T_Tile_1896_Stucco_N.png",
            $"{TexDirV2}/T_Tile_1896_Stucco_ORM.png",
            zoneTintHex: "#F7E9D4", tintStrength: 0.35f, grimeStrength: 0.32f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.20f, envSpecInt: 0.42f, bumpScale: 0.85f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Tile_Asphalt2026_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Tile_2026_Asphalt_BC.png",
            $"{TexDirV2}/T_Tile_2026_Asphalt_N.png",
            $"{TexDirV2}/T_Tile_2026_Asphalt_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.32f,
            worldUv: true, worldScale: 0.24f, puddleStrength: 0.85f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.35f, envSpecInt: 0.75f, bumpScale: 0.90f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Tile_ConcreteSubway_V2.mat", shEnvLit,
            $"{TexDirV2}/T_Tile_2026_ConcreteAndTile_BC.png",
            $"{TexDirV2}/T_Tile_2026_ConcreteAndTile_N.png",
            $"{TexDirV2}/T_Tile_2026_ConcreteAndTile_ORM.png",
            zoneTintHex: "#E8ECF4", tintStrength: 0.35f, grimeStrength: 0.40f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.42f, envSpecInt: 0.82f, bumpScale: 0.95f, missing: missing);

        // 4. Micro Props, 3D Signage, Flagship Vehicles (Sarao Jeepney & 1896 Tranvia!)
        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_MicroProps_V2.mat", shEnvLit,
            $"{TexDirV2}/T_BRANCH_MicroProps_1896_2026_BC.png",
            null,
            $"{TexDirV2}/T_BRANCH_MicroProps_1896_2026_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.25f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.42f, envSpecInt: 0.80f, bumpScale: 1.0f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Signage_V2.mat", shEnvLit,
            $"{TexDirV2}/T_BRANCH_Signage_Master_BC.png",
            null,
            $"{TexDirV2}/T_BRANCH_Signage_Master_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.14f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.45f, envSpecInt: 0.78f, bumpScale: 1.0f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Hero_Jeepney_V2.mat", shEnvLit,
            $"{TexDirV2}/T_BRANCH_Hero_Jeepney_BC.png",
            $"{TexDirV2}/T_BRANCH_Hero_Jeepney_N.png",
            $"{TexDirV2}/T_BRANCH_Hero_Jeepney_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.18f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.55f, envSpecInt: 0.98f, bumpScale: 1.0f, missing: missing);

        count += BuildPbrEnvMat($"{MatDirV2}/M_BRANCH_Hero_Tranvia_V2.mat", shEnvLit,
            $"{TexDirV2}/T_BRANCH_Hero_Tranvia_BC.png",
            $"{TexDirV2}/T_BRANCH_Hero_Tranvia_N.png",
            $"{TexDirV2}/T_BRANCH_Hero_Tranvia_ORM.png",
            zoneTintHex: "#FFFFFF", tintStrength: 0.0f, grimeStrength: 0.20f,
            worldUv: false, worldScale: 0.25f, puddleStrength: 0.0f,
            layerBlend: false, peelMapPath: null,
            specInt: 0.48f, envSpecInt: 0.88f, bumpScale: 1.0f, missing: missing);

        // 5. Zero-DBuffer Offset Geometry Weathering Decal Atlas (1 SetPass for entire map!)
        Material mDecal = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Weathering_Decals_V2.mat", shDecal);
        Texture2D decalBc = LoadTex($"{TexDirV2}/T_BRANCH_Weathering_Decals_BC.png", missing);
        Texture2D decalN  = LoadTex($"{TexDirV2}/T_BRANCH_Weathering_Decals_N.png", missing);
        mDecal.SetTexture("_BaseMap", decalBc);
        mDecal.SetColor("_BaseColor", Color.white);
        if (decalN != null)
        {
            mDecal.SetTexture("_BumpMap", decalN);
            mDecal.SetFloat("_UseNormalMap", 1.0f);
            mDecal.SetFloat("_BumpScale", 0.9f);
            mDecal.EnableKeyword("_NORMALMAP");
        }
        else
        {
            mDecal.SetFloat("_UseNormalMap", 0.0f);
            mDecal.DisableKeyword("_NORMALMAP");
        }
        mDecal.SetFloat("_Smoothness", 0.34f);
        mDecal.SetFloat("_EnvSpecIntensity", 0.55f);
        mDecal.SetColor("_ShadowFloorColor", Hex("#565D86"));
        mDecal.SetFloat("_ShadowFloorStrength", 0.22f);
        mDecal.SetFloat("_AlphaBoost", 1.0f);
        EditorUtility.SetDirty(mDecal);
        count++;

        // 6. Anti-Aliased fwidth Windows (Band-2 Emission <= 0.78!)
        Material mCapiz = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Window_Capiz1896_V2.mat", shWindow);
        mCapiz.SetVector("_GridCount", new Vector4(4f, 6f, 0f, 0f));
        mCapiz.SetFloat("_MullionWidth", 0.065f);
        mCapiz.SetFloat("_EmissionCap", 0.74f);
        mCapiz.SetFloat("_LitChance", 0.70f);
        mCapiz.SetFloat("_ReflectStrength", 0.65f);
        mCapiz.SetFloat("_MetaBounceScale", 0.75f);
        mCapiz.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(mCapiz);
        count++;

        Material mShopWin = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Window_Shop2026_V2.mat", shWindow);
        mShopWin.SetVector("_GridCount", new Vector4(2f, 6f, 0f, 0f));
        mShopWin.SetFloat("_MullionWidth", 0.055f);
        mShopWin.SetFloat("_EmissionCap", 0.68f);
        mShopWin.SetFloat("_LitChance", 0.65f);
        mShopWin.SetFloat("_ReflectStrength", 0.78f);
        mShopWin.SetFloat("_MetaBounceScale", 0.60f);
        mShopWin.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(mShopWin);
        count++;

        // 7. Spherical-Normal Alpha-Cutout Manila Foliage
        Material mFoliage = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Foliage_V2.mat", shFoliage);
        Texture2D folTex = LoadTex($"{TexDirV2}/T_Foliage_Manila_BC.png", missing);
        mFoliage.SetTexture("_BaseMap", folTex);
        mFoliage.SetColor("_BaseColor", Color.white);
        mFoliage.SetColor("_CoreTint", Hex("#3D5B47"));
        mFoliage.SetColor("_CrownTint", Hex("#F2D984"));
        mFoliage.SetColor("_ShadowFloorColor", Hex("#3E4A66"));
        mFoliage.SetFloat("_ShadowFloorStrength", 0.28f);
        mFoliage.SetFloat("_AOFloor", 0.44f);
        mFoliage.SetFloat("_CrownLift", 0.32f);
        mFoliage.SetFloat("_AlphaClip", 1.0f);
        mFoliage.SetFloat("_Cutoff", 0.42f);
        mFoliage.EnableKeyword("_ALPHATEST_ON");
        mFoliage.SetFloat("_FlipBackfaceNormal", 0.0f); // Preserves Blender 5.3 spherical normals!
        mFoliage.SetFloat("_Cull", 0.0f);               // Double-sided leaf cards
        EditorUtility.SetDirty(mFoliage);
        count++;

        // 8. Manila Bay Water + Makati/Binondo Skyline Vista + LightShaft
        Material mVistaSkyline = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Vista_Skyline_V2.mat", shEnvLit);
        Texture2D vistaTex = LoadTex($"{TexDirV2}/T_Vista_Skyline_V2_BC.png", missing);
        if (vistaTex != null)
        {
            mVistaSkyline.SetTexture("_BaseMap", vistaTex);
            mVistaSkyline.SetColor("_BaseColor", Color.white);
        }
        else
        {
            mVistaSkyline.SetColor("_BaseColor", Hex("#877B8E"));
        }
        mVistaSkyline.SetFloat("_UseNormalMap", 0f); mVistaSkyline.DisableKeyword("_NORMALMAP");
        mVistaSkyline.SetFloat("_UseOrmMap", 0f);    mVistaSkyline.DisableKeyword("_ORMMAP");
        mVistaSkyline.SetFloat("_TintStrength", 0f);
        mVistaSkyline.SetFloat("_GrimeStrength", 0.20f);
        mVistaSkyline.SetColor("_GrimeColor", Hex("#D8A68B"));
        mVistaSkyline.SetFloat("_Smoothness", 0.14f);
        mVistaSkyline.SetFloat("_SpecIntensity", 0.18f);
        mVistaSkyline.SetFloat("_EnvSpecIntensity", 0.25f);
        mVistaSkyline.SetFloat("_AOFloor", 0.72f);
        mVistaSkyline.SetColor("_ShadowFloorColor", Hex("#565D86"));
        mVistaSkyline.SetFloat("_ShadowFloorStrength", 0.35f);
        EditorUtility.SetDirty(mVistaSkyline);
        count++;

        Material mBayWater = CreateOrUpdate($"{MatDirV2}/M_BRANCH_Vista_ManilaBayWater_V2.mat", shEnvLit);
        mBayWater.SetColor("_BaseColor", Hex("#636D82"));
        mBayWater.SetFloat("_UseNormalMap", 0f); mBayWater.DisableKeyword("_NORMALMAP");
        mBayWater.SetFloat("_UseOrmMap", 0f);    mBayWater.DisableKeyword("_ORMMAP");
        mBayWater.SetFloat("_TintStrength", 0f);
        mBayWater.SetFloat("_GrimeStrength", 0f);
        mBayWater.SetFloat("_Smoothness", 0.90f);
        mBayWater.SetFloat("_Metallic", 0.15f);
        mBayWater.SetFloat("_SpecIntensity", 0.95f);
        mBayWater.SetFloat("_EnvSpecIntensity", 1.25f);
        mBayWater.SetFloat("_AOFloor", 0.80f);
        mBayWater.SetColor("_ShadowFloorColor", Hex("#565D86"));
        mBayWater.SetFloat("_ShadowFloorStrength", 0.30f);
        EditorUtility.SetDirty(mBayWater);
        count++;

        Material mShaft = CreateOrUpdate($"{MatDirV2}/M_BRANCH_LightShaft_V2.mat", shShaft);
        mShaft.SetColor("_BeamColor", Hex("#FFD494"));
        mShaft.SetFloat("_BeamAlpha", 0.11f);
        mShaft.SetFloat("_ViewFadePower", 1.6f);
        mShaft.SetFloat("_ProxFadeStart", 4.5f);
        mShaft.SetFloat("_ProxFadeRange", 8.0f);
        EditorUtility.SetDirty(mShaft);
        count++;

        // 9. Valorant Plant/Defuse VFX Materials (BuyBarrier + Hollow Anti-Peek Tactical Smoke)
        Material mBarrier = CreateOrUpdate($"{MatDirV2}/M_BRANCH_BuyBarrier_V2.mat", shBarrier);
        mBarrier.SetColor("_AttackerColor", Hex("#2CE6A8"));
        mBarrier.SetColor("_DefenderColor", Hex("#FF3B4F"));
        mBarrier.SetFloat("_BaseAlpha", 0.24f);
        mBarrier.SetFloat("_EdgeAlpha", 0.88f);
        mBarrier.SetFloat("_GridScale", 2.4f);
        mBarrier.SetFloat("_ScrollSpeed", 0.85f);
        EditorUtility.SetDirty(mBarrier);
        count++;

        Material mSmoke = CreateOrUpdate($"{MatDirV2}/M_BRANCH_TacticalSmoke_V2.mat", shSmoke);
        mSmoke.SetColor("_OuterCoreColor", Hex("#343C54"));
        mSmoke.SetColor("_OuterLitColor", Hex("#A6959E"));
        mSmoke.SetColor("_EdgeAccentColor", Hex("#4ED8F5"));
        mSmoke.SetColor("_InnerDomeColor", Hex("#262B3D"));
        mSmoke.SetFloat("_InnerAlpha", 0.88f);
        mSmoke.SetFloat("_FadeProgress", 1.0f);
        EditorUtility.SetDirty(mSmoke);
        count++;

        // 10. Refresh all 12 Hero Materials + create local-player Bayer fade variants (_HERO_LOCAL_FADE ON!)
        int heroMatsUpdated = 0;
        foreach (string heroId in HeroIds)
        {
            string basePath = $"{CharMatDir}/M_{heroId}.mat";
            Material mHero = CreateOrUpdate(basePath, shHero);
            ConfigureHeroMaterial(mHero, heroId, enableLocalFade: false);
            heroMatsUpdated++;

            string localPath = $"{CharMatDir}/M_{heroId}_LocalFade.mat";
            Material mLocal = CreateOrUpdate(localPath, shHero);
            ConfigureHeroMaterial(mLocal, heroId, enableLocalFade: true);
            count += 2;
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        sb.AppendLine("BranchV2Materials.BuildAll complete:");
        sb.AppendLine($"- Shader compile errors across 9 V2 shaders: {shaderErrors}");
        sb.AppendLine($"- V2 materials created/updated: {count} (incl. {heroMatsUpdated} heroes + LocalFade variants)");
        if (missing.Count > 0)
            sb.AppendLine($"- Missing textures pending bake ({missing.Count}): {string.Join(", ", missing)}");
        else
            sb.AppendLine("- All V2 textures present & bound!");

        string output = sb.ToString();
        Debug.Log(output);
        return output;
    }

    private static int BuildPbrEnvMat(
        string matPath, Shader sh,
        string bcPath, string nPath, string ormPath,
        string zoneTintHex, float tintStrength, float grimeStrength,
        bool worldUv, float worldScale, float puddleStrength,
        bool layerBlend, string peelMapPath,
        float specInt, float envSpecInt, float bumpScale,
        List<string> missing)
    {
        Material m = CreateOrUpdate(matPath, sh);

        Texture2D bc = LoadTex(bcPath, missing);
        if (bc != null) m.SetTexture("_BaseMap", bc);
        m.SetColor("_BaseColor", Color.white);

        Texture2D n = !string.IsNullOrEmpty(nPath) ? LoadTex(nPath, missing) : null;
        if (n != null)
        {
            m.SetTexture("_BumpMap", n);
            m.SetFloat("_UseNormalMap", 1.0f);
            m.SetFloat("_BumpScale", bumpScale);
            m.EnableKeyword("_NORMALMAP");
        }
        else
        {
            m.SetTexture("_BumpMap", null);
            m.SetFloat("_UseNormalMap", 0.0f);
            m.DisableKeyword("_NORMALMAP");
        }

        Texture2D orm = !string.IsNullOrEmpty(ormPath) ? LoadTex(ormPath, missing) : null;
        if (orm != null)
        {
            m.SetTexture("_ORMMap", orm);
            m.SetFloat("_UseOrmMap", 1.0f);
            m.EnableKeyword("_ORMMAP");
        }
        else
        {
            m.SetTexture("_ORMMap", null);
            m.SetFloat("_UseOrmMap", 0.0f);
            m.DisableKeyword("_ORMMAP");
        }

        if (worldUv)
        {
            m.SetFloat("_WorldUvGround", 1.0f);
            m.SetFloat("_WorldTileScale", worldScale);
            m.EnableKeyword("_WORLD_UV_GROUND");
        }
        else
        {
            m.SetFloat("_WorldUvGround", 0.0f);
            m.DisableKeyword("_WORLD_UV_GROUND");
        }

        if (layerBlend && !string.IsNullOrEmpty(peelMapPath))
        {
            Texture2D peel = LoadTex(peelMapPath, missing);
            if (peel != null)
            {
                m.SetTexture("_PeelMap", peel);
                m.SetFloat("_UseLayerBlend", 1.0f);
                m.SetFloat("_PeelStrength", 0.85f);
                m.EnableKeyword("_LAYER_BLEND");
            }
            else
            {
                m.SetFloat("_UseLayerBlend", 0.0f);
                m.DisableKeyword("_LAYER_BLEND");
            }
        }
        else
        {
            m.SetFloat("_UseLayerBlend", 0.0f);
            m.DisableKeyword("_LAYER_BLEND");
        }

        m.SetColor("_ZoneTintColor", Hex(zoneTintHex));
        m.SetFloat("_TintStrength", tintStrength);
        m.SetColor("_GrimeColor", Hex("#474A42"));
        m.SetFloat("_GrimeStrength", grimeStrength);
        m.SetFloat("_PuddleStrength", puddleStrength);
        m.SetColor("_EdgeColor", Hex("#FFE8CC"));
        m.SetFloat("_EdgeLift", 0.06f);
        m.SetFloat("_AOFloor", 0.38f);
        m.SetColor("_ShadowFloorColor", Hex("#565D86"));
        m.SetFloat("_ShadowFloorStrength", 0.22f);
        m.SetFloat("_MacroNoiseScale", 0.16f);
        m.SetFloat("_MacroNoiseStrength", 0.045f);
        m.SetFloat("_Smoothness", 0.22f);
        m.SetFloat("_Metallic", 0.0f);
        m.SetFloat("_SpecIntensity", specInt);
        m.SetFloat("_EnvSpecIntensity", envSpecInt);
        m.DisableKeyword("_ALPHATEST_ON");

        EditorUtility.SetDirty(m);
        return 1;
    }

    private static void ConfigureHeroMaterial(Material mHero, string heroId, bool enableLocalFade)
    {
        mHero.SetColor("_BaseColor", Color.white);
        mHero.SetFloat("_WrapAmount", 0.35f);
        mHero.SetColor("_HeroShadowTint", Hex("#5C557D"));
        mHero.SetColor("_HeroShadowLift", Hex("#61637A"));
        mHero.SetFloat("_SoftSpec", 0.09f);
        mHero.SetColor("_DefaultRimColor", Hex("#FFE0B2"));
        mHero.SetFloat("_RimPowerNear", 2.8f);
        mHero.SetFloat("_RimPowerFar", 1.85f);
        mHero.SetFloat("_RimThreshold", 0.32f);
        mHero.SetFloat("_RimSoftness", 0.22f);
        mHero.SetFloat("_RimIntensityNear", 0.55f);
        mHero.SetFloat("_RimIntensityFar", 1.25f);
        mHero.SetFloat("_FarBrightnessLift", 0.08f);

        Texture2D bcTex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{CharTexDir}/T_{heroId}_BC.png");
        if (bcTex != null) mHero.SetTexture("_BaseMap", bcTex);

        if (heroId == "C12_Domeng")
        {
            Texture2D normTex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{CharNormDir}/T_C12_Domeng_N.png");
            if (normTex != null)
            {
                mHero.SetTexture("_BumpMap", normTex);
                mHero.SetFloat("_UseNormalMap", 1.0f);
                mHero.EnableKeyword("_NORMALMAP");
            }
        }
        else
        {
            mHero.SetFloat("_UseNormalMap", 0.0f);
            mHero.DisableKeyword("_NORMALMAP");
        }

        if (enableLocalFade)
        {
            mHero.SetFloat("_EnableLocalFade", 1.0f);
            mHero.EnableKeyword("_HERO_LOCAL_FADE");
        }
        else
        {
            mHero.SetFloat("_EnableLocalFade", 0.0f);
            mHero.DisableKeyword("_HERO_LOCAL_FADE");
        }

        EditorUtility.SetDirty(mHero);
    }

    private static Texture2D LoadTex(string path, List<string> missing)
    {
        if (string.IsNullOrEmpty(path)) return null;
        Texture2D tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        if (tex == null) missing.Add(Path.GetFileName(path));
        return tex;
    }

    private static Material CreateOrUpdate(string path, Shader sh)
    {
        Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(sh);
            AssetDatabase.CreateAsset(m, path);
        }
        else if (m.shader != sh)
        {
            m.shader = sh;
        }
        return m;
    }

    private static Shader RequireShader(string name)
    {
        Shader s = Shader.Find(name);
        if (s == null) throw new InvalidOperationException($"Required shader missing: '{name}'.");
        return s;
    }

    private static Color Hex(string hex)
    {
        ColorUtility.TryParseHtmlString(hex, out Color c);
        return c;
    }

    private static void EnsureFolder(string folder)
    {
        string[] parts = folder.Split('/');
        string cur = parts[0];
        for (int i = 1; i < parts.Length; i++)
        {
            string next = cur + "/" + parts[i];
            if (!AssetDatabase.IsValidFolder(next))
                AssetDatabase.CreateFolder(cur, parts[i]);
            cur = next;
        }
    }
}
