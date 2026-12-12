// Run via:
//   unity command script run --file AgentScripts/CreateBranchMaterials.cs --entry BranchMaterials.BuildAll --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!

using System;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class BranchMaterials
{
    private const string MapMatDir = "Assets/_Project/Maps/BRANCH/Materials";
    private const string CharMatDir = "Assets/_Project/Characters/Materials";
    private const string CharModelDir = "Assets/_Project/Characters/Models";
    private const string CharTexDir = "Assets/_Project/Characters/Textures";
    private const string CharNormDir = "Assets/_Project/Characters/Textures/Normals";

    private static readonly string[] HeroIds =
    {
        "C01_Narda",
        "C02_Jumong",
        "C03_Inggo",
        "C04_Jopay",
        "C05_Oriang",
        "C06_Paeng",
        "C07_Kikay",
        "C08_Karding",
        "C09_Manoy",
        "C10_Tere",
        "C11_Pamela",
        "C12_Domeng"
    };

    public static string BuildAll()
    {
        EnsureFolder(MapMatDir);
        EnsureFolder(CharMatDir);

        Shader shEnvLit   = RequireShader("BRANCH/Env/StylizedLit");
        Shader shHero     = RequireShader("BRANCH/Char/StylizedHero");
        Shader shWindow   = RequireShader("BRANCH/Env/FakeInteriorWindow");
        Shader shFoliage  = RequireShader("BRANCH/Env/Foliage");
        Shader shZipline  = RequireShader("BRANCH/VFX/ZiplineRail");
        Shader shVeil     = RequireShader("BRANCH/VFX/Veil");
        Shader shShaft    = RequireShader("BRANCH/Env/LightShaft");
        Shader shSkybox   = RequireShader("BRANCH/Env/DuskSkybox");

        var summary = new StringBuilder();
        int createdOrUpdated = 0;

        // 1. Manila Golden-Hour Dusk Skybox (aligned to Euler(32, 232, 0))
        Material mSky = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_DuskSkybox.mat", shSkybox);
        mSky.SetColor("_ZenithColor",  Hex("#4B4E7D"));
        mSky.SetColor("_MidSkyColor",  Hex("#8E6E92"));
        mSky.SetColor("_PeachColor",   Hex("#EDAD7B"));
        mSky.SetColor("_HorizonColor", Hex("#FAD99E"));
        mSky.SetColor("_NadirColor",   Hex("#393752"));
        mSky.SetVector("_SunDirection", new Vector4(0.668f, 0.530f, 0.522f, 0.0f));
        mSky.SetColor("_SunDiscColor", new Color(1.45f, 1.18f, 0.82f, 1.0f));
        mSky.SetFloat("_SunDiscSize", 0.9985f);
        mSky.SetColor("_SunHaloColor", new Color(1.0f, 0.78f, 0.50f, 1.0f));
        mSky.SetFloat("_SunHaloPower", 8.0f);
        mSky.SetFloat("_SunHaloIntensity", 0.42f);
        mSky.SetColor("_CloudColor", new Color(0.96f, 0.78f, 0.66f, 1.0f));
        mSky.SetFloat("_CloudOpacity", 0.16f);
        EditorUtility.SetDirty(mSky);
        createdOrUpdated++;

        // 2. Production Kit Zone Environment Materials (Contract A Linear VColor ON)
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Env_West1896.mat", shEnvLit, "#A68D75", "#F5DFC2", true);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Env_East2026.mat", shEnvLit, "#8E909A", "#DCE0EA", true);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Env_MidFork.mat", shEnvLit, "#75717B", "#D6D1DB", true);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Env_Underpass.mat", shEnvLit, "#5B657D", "#B8C2DE", true);

        // 3. Greybox / ProBuilder Starter Materials (VColor Masks = 0 so unpainted white meshes stay clean!)
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Greybox_Street.mat", shEnvLit, "#75717B", "#FFFFFF", false);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Greybox_Roof.mat", shEnvLit, "#78828E", "#FFFFFF", false);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Greybox_Cover.mat", shEnvLit, "#A68D75", "#FFFFFF", false);
        createdOrUpdated += ConfigureEnvMaterial($"{MapMatDir}/M_BRANCH_Greybox_Underpass.mat", shEnvLit, "#5B657D", "#FFFFFF", false);

        // 4. Warm Dusk Fake-Interior Window Materials (Capiz 1896 Band 2 + Shopfront 2026 Band 1 Safe)
        Material mCapiz = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_Window_Capiz1896.mat", shWindow);
        mCapiz.SetVector("_GridCount", new Vector4(4f, 6f, 0f, 0f));
        mCapiz.SetFloat("_MullionWidth", 0.06f);
        mCapiz.SetFloat("_EmissionCap", 1.18f);
        mCapiz.SetFloat("_LitChance", 0.72f);
        mCapiz.SetFloat("_MetaBounceScale", 0.80f);
        mCapiz.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(mCapiz);
        createdOrUpdated++;

        Material mShopWin = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_Window_Shop2026.mat", shWindow);
        mShopWin.SetVector("_GridCount", new Vector4(2f, 8f, 0f, 0f));
        mShopWin.SetFloat("_MullionWidth", 0.05f);
        mShopWin.SetFloat("_EmissionCap", 0.92f); // Band 1 safe (no bloom behind gunfights)
        mShopWin.SetFloat("_LitChance", 0.68f);
        mShopWin.SetFloat("_MetaBounceScale", 0.65f);
        mShopWin.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(mShopWin);
        createdOrUpdated++;

        // 5. Opaque Clustered Spherized-Normal Foliage Material
        Material mFoliage = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_Foliage_Canopy.mat", shFoliage);
        mFoliage.SetColor("_BaseColor", Hex("#749E48"));
        mFoliage.SetColor("_CrownTint", new Color(0.85f, 0.80f, 0.42f, 1.0f));
        mFoliage.SetColor("_ShadowFloorColor", Hex("#3E564A"));
        mFoliage.SetFloat("_Cull", 2.0f); // Backface cull for opaque clusters (zero overdraw!)
        mFoliage.DisableKeyword("_ALPHATEST_ON");
        EditorUtility.SetDirty(mFoliage);
        createdOrUpdated++;

        // 6. Three Diegetic Manila Zipline Rail Materials (1 Shader -> 1 SRP Batch)
        createdOrUpdated += ConfigureZiplineMaterial($"{MapMatDir}/M_BRANCH_Zipline_WestGold.mat", shZipline, "#E6B422", 0f, 1.2f, 1.8f);
        createdOrUpdated += ConfigureZiplineMaterial($"{MapMatDir}/M_BRANCH_Zipline_MidCyan.mat", shZipline, "#38BDF8", 1f, 1.0f, 2.0f);
        createdOrUpdated += ConfigureZiplineMaterial($"{MapMatDir}/M_BRANCH_Zipline_EastEmerald.mat", shZipline, "#34D399", 2f, 1.5f, 2.2f);

        // 7. One-Way Iridescent Filipino Tarp Veil & Additive Dusk LightShaft
        Material mVeil = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_Veil_Tarp.mat", shVeil);
        mVeil.SetColor("_IridescentA", Hex("#E84AD8"));
        mVeil.SetColor("_IridescentB", Hex("#38D9FF"));
        mVeil.SetColor("_IridescentC", Hex("#F5C04A"));
        mVeil.SetFloat("_OutsideAlpha", 0.94f);
        mVeil.SetFloat("_InsideAlpha", 0.15f);
        EditorUtility.SetDirty(mVeil);
        createdOrUpdated++;

        Material mShaft = CreateOrUpdateMaterial($"{MapMatDir}/M_BRANCH_LightShaft_Dusk.mat", shShaft);
        mShaft.SetColor("_BeamColor", Hex("#FFD494"));
        mShaft.SetFloat("_BeamAlpha", 0.13f);
        mShaft.SetFloat("_ViewFadePower", 1.6f);
        mShaft.SetFloat("_ProxFadeStart", 4.0f);
        mShaft.SetFloat("_ProxFadeRange", 8.0f);
        EditorUtility.SetDirty(mShaft);
        createdOrUpdated++;

        // 8. All 12 Hero Materials (C01_Narda .. C12_Domeng) + Automatic FBX Material Remap
        int heroesWired = 0;
        int fbxsRemapped = 0;
        var missingNotes = new List<string>();

        foreach (string heroId in HeroIds)
        {
            string matPath = $"{CharMatDir}/M_{heroId}.mat";
            Material mHero = CreateOrUpdateMaterial(matPath, shHero);
            mHero.SetColor("_BaseColor", Color.white);
            mHero.SetFloat("_WrapAmount", 0.35f);
            mHero.SetColor("_HeroShadowTint", Hex("#5C557D"));
            mHero.SetColor("_HeroShadowLift", Hex("#696978")); // sRGB #696978 -> Linear ~(0.14, 0.14, 0.19)
            mHero.SetFloat("_SoftSpec", 0.08f);
            mHero.SetColor("_DefaultRimColor", Hex("#FFE0B2"));
            mHero.SetFloat("_RimPowerNear", 2.8f);
            mHero.SetFloat("_RimPowerFar", 1.85f);
            mHero.SetFloat("_RimThreshold", 0.32f);
            mHero.SetFloat("_RimSoftness", 0.22f);
            mHero.SetFloat("_RimIntensityNear", 0.55f);
            mHero.SetFloat("_RimIntensityFar", 1.25f);
            mHero.SetFloat("_FarBrightnessLift", 0.08f);

            string bcPath = $"{CharTexDir}/T_{heroId}_BC.png";
            Texture2D bcTex = AssetDatabase.LoadAssetAtPath<Texture2D>(bcPath);
            if (bcTex != null)
            {
                mHero.SetTexture("_BaseMap", bcTex);
                heroesWired++;
            }
            else
            {
                missingNotes.Add($"Missing texture: {bcPath}");
            }

            // Enable OpenGL Y+ normal map ONLY on C12_Domeng (C01..C11 keep 0 normal samples -> 1 SRP batch!)
            if (heroId == "C12_Domeng")
            {
                string normPath = $"{CharNormDir}/T_C12_Domeng_N.png";
                Texture2D normTex = AssetDatabase.LoadAssetAtPath<Texture2D>(normPath);
                if (normTex != null)
                {
                    mHero.SetTexture("_BumpMap", normTex);
                    mHero.SetFloat("_UseNormalMap", 1.0f);
                    mHero.SetFloat("_BumpScale", 1.0f);
                    mHero.EnableKeyword("_NORMALMAP");
                }
                else
                {
                    mHero.SetFloat("_UseNormalMap", 0.0f);
                    mHero.DisableKeyword("_NORMALMAP");
                    missingNotes.Add($"Missing C12 normal: {normPath}");
                }
            }
            else
            {
                mHero.SetTexture("_BumpMap", null);
                mHero.SetFloat("_UseNormalMap", 0.0f);
                mHero.DisableKeyword("_NORMALMAP");
            }

            EditorUtility.SetDirty(mHero);
            createdOrUpdated++;

            // Remap embedded FBX material slots onto M_<Hero>.mat (idempotent across re-runs!)
            string fbxPath = $"{CharModelDir}/{heroId}.fbx";
            if (RemapFbxMaterials(fbxPath, mHero))
            {
                fbxsRemapped++;
            }
            else
            {
                missingNotes.Add($"FBX not found or had 0 material slots: {fbxPath}");
            }
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();

        summary.AppendLine($"BranchMaterials.BuildAll complete:");
        summary.AppendLine($"- Total materials created/updated: {createdOrUpdated}");
        summary.AppendLine($"- Hero BC textures wired: {heroesWired}/{HeroIds.Length}");
        summary.AppendLine($"- Hero FBXs remapped: {fbxsRemapped}/{HeroIds.Length}");
        if (missingNotes.Count > 0)
        {
            summary.AppendLine($"- Notes ({missingNotes.Count}): {string.Join("; ", missingNotes)}");
        }
        Debug.Log(summary.ToString());
        return summary.ToString();
    }

    private static int ConfigureEnvMaterial(string path, Shader shader, string baseHex, string zoneTintHex, bool enableVColorKit)
    {
        Material mat = CreateOrUpdateMaterial(path, shader);
        mat.SetColor("_BaseColor", Hex(baseHex));
        mat.SetColor("_ZoneTintColor", Hex(zoneTintHex));
        mat.SetColor("_GrimeColor", Hex("#4E4852"));
        mat.SetColor("_EdgeColor", Hex("#FFE6C8"));
        mat.SetColor("_ShadowFloorColor", Hex("#4A4E7A"));
        mat.SetColor("_EventPulseColor", Hex("#FFAC4B"));

        mat.SetFloat("_TintStrength", enableVColorKit ? 1.0f : 0.0f);
        mat.SetFloat("_GrimeStrength", enableVColorKit ? 0.45f : 0.0f);
        mat.SetFloat("_EdgeLift", enableVColorKit ? 0.22f : 0.0f);
        mat.SetFloat("_AOFloor", 0.52f);
        mat.SetFloat("_ShadowFloorStrength", 0.28f);
        mat.SetFloat("_MacroNoiseScale", 0.19f);
        mat.SetFloat("_MacroNoiseStrength", 0.045f);
        mat.SetFloat("_Smoothness", 0.18f);
        mat.SetFloat("_SpecIntensity", 0.25f);
        mat.SetFloat("_EventPulseIntensity", 0.65f);
        mat.SetFloat("_UseNormalMap", 0.0f);
        mat.DisableKeyword("_NORMALMAP");
        mat.DisableKeyword("_ALPHATEST_ON");
        EditorUtility.SetDirty(mat);
        return 1;
    }

    private static int ConfigureZiplineMaterial(string path, Shader shader, string laneHex, float railStyle, float tiling, float speed)
    {
        Material mat = CreateOrUpdateMaterial(path, shader);
        mat.SetColor("_JacketColor", Hex("#2B2F3D"));
        mat.SetColor("_LaneColor", Hex(laneHex));
        mat.SetFloat("_EmissionBoost", 1.35f);
        mat.SetFloat("_DashTiling", tiling);
        mat.SetFloat("_ScrollSpeed", speed);
        mat.SetFloat("_RimPower", 2.0f);
        mat.SetFloat("_RimStrength", 0.45f);
        mat.SetFloat("_RailStyle", railStyle);
        EditorUtility.SetDirty(mat);
        return 1;
    }

    private static bool RemapFbxMaterials(string fbxPath, Material targetMat)
    {
        ModelImporter importer = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
        if (importer == null)
            return false;

        bool changed = false;
        if (importer.materialImportMode == ModelImporterMaterialImportMode.None)
        {
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.SaveAndReimport();
        }

        // 1. Collect any existing external material remap IDs (keeps re-runs 100% idempotent)
        var existingMap = importer.GetExternalObjectMap();
        var idsToRemap = new List<AssetImporter.SourceAssetIdentifier>();
        foreach (var kvp in existingMap)
        {
            if (kvp.Key.type == typeof(Material))
                idsToRemap.Add(kvp.Key);
        }

        // 2. Collect any embedded Material sub-assets inside the FBX
        UnityEngine.Object[] subAssets = AssetDatabase.LoadAllAssetsAtPath(fbxPath);
        foreach (UnityEngine.Object obj in subAssets)
        {
            if (obj is Material embeddedMat)
            {
                var id = new AssetImporter.SourceAssetIdentifier(embeddedMat);
                if (!idsToRemap.Contains(id))
                    idsToRemap.Add(id);
            }
        }

        foreach (var id in idsToRemap)
        {
            importer.AddRemap(id, targetMat);
            changed = true;
        }

        if (changed)
        {
            importer.SaveAndReimport();
            return true;
        }
        return false;
    }

    private static Material CreateOrUpdateMaterial(string assetPath, Shader shader)
    {
        Material mat = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
        if (mat == null)
        {
            mat = new Material(shader);
            AssetDatabase.CreateAsset(mat, assetPath);
        }
        else if (mat.shader != shader)
        {
            mat.shader = shader;
        }
        return mat;
    }

    private static Shader RequireShader(string shaderName)
    {
        Shader sh = Shader.Find(shaderName);
        if (sh == null)
            throw new InvalidOperationException($"Required shader not found or failed to compile: '{shaderName}'.");
        return sh;
    }

    private static Color Hex(string hex)
    {
        if (!ColorUtility.TryParseHtmlString(hex, out Color c))
            throw new ArgumentException($"Invalid hex color: {hex}");
        return c;
    }

    private static void EnsureFolder(string folderPath)
    {
        string[] parts = folderPath.Split('/');
        string current = parts[0];
        for (int i = 1; i < parts.Length; i++)
        {
            string next = $"{current}/{parts[i]}";
            if (!AssetDatabase.IsValidFolder(next))
                AssetDatabase.CreateFolder(current, parts[i]);
            current = next;
        }
    }
}
