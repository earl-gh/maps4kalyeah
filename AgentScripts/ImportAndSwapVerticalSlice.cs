// Run via:
//   unity command script run --file AgentScripts/ImportAndSwapVerticalSlice.cs --entry BranchVerticalSlice.ApplyAll --project-path "C:\Users\Jnorlynne\My project (2)"
//   unity command script run --file AgentScripts/ImportAndSwapVerticalSlice.cs --entry BranchVerticalSlice.BakeAndCapture6Shots --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

public static class BranchVerticalSlice
{
    private const string SourceTexRel = "SourceArt/BRANCH/Textures";
    private const string SourceFbxRel = "SourceArt/BRANCH/Export";

    private const string DestTexRoot = "Assets/_Project/Maps/BRANCH/Textures";
    private const string DestTexNormals = DestTexRoot + "/Normals";
    private const string DestTexTile = DestTexRoot + "/Tile";
    private const string DestTexTrims = DestTexRoot + "/Trims";
    private const string DestKitDir = "Assets/_Project/Maps/BRANCH/ModularKit";
    private const string ProcMeshAssetPath = DestKitDir + "/BRANCH_VS_ProceduralMeshes.asset";
    private const string DestMatDir = "Assets/_Project/Maps/BRANCH/Materials";
    private const string SettingsDir = "Assets/_Project/Settings";
    private const string LightingAssetPath = SettingsDir + "/BRANCH_BakedLighting.lighting";
    private const string MasterScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string CharModelDir = "Assets/_Project/Characters/Models";
    private const string VerticalSliceRootName = "BRANCH_VerticalSlice_Art";
    private const string VerticalSliceCamRootName = "BRANCH_VerticalSlice_Cameras";
    private const string VerticalSliceLightingRootName = "BRANCH_BakedLighting_Probes";

    private static readonly string[] ExpectedTextures =
    {
        "T_Trim_1896_Colonial_BC.png",
        "T_Trim_1896_Colonial_N.png",
        "T_Trim_2026_Manila_BC.png",
        "T_Trim_2026_Manila_N.png",
        "T_Trim_StreetProps_BC.png",
        "T_Tile_CobbleAsphalt_BC.png",
        "T_Tile_Stucco_BC.png",
        "T_Tile_Concrete_BC.png",
        "T_Tile_RoofGI_BC.png",
        "T_Atlas_Signage_BC.png"
    };

    private static readonly string[] ExpectedFbxs =
    {
        "SM_1896_Wall_4m.fbx",
        "SM_1896_ArchShop_4m.fbx",
        "SM_1896_Balcony_2p5m.fbx",
        "SM_2026_Shopfront_4m.fbx",
        "SM_2026_LRT_Pier.fbx",
        "SM_2026_ScaffoldCatwalk_2p5m.fbx",
        "SM_Mid_Footbridge_Span.fbx",
        "SM_Cover_WaistBarrier.fbx",
        "SM_Hero_Tranvia.fbx",
        "SM_Hero_Jeepney.fbx"
    };

    private sealed class SliceMaterials
    {
        public Material Trim1896;
        public Material Trim2026;
        public Material StreetProps;
        public Material TileCobble;
        public Material TileStucco;
        public Material TileConcrete;
        public Material TileRoofGI;
        public Material Signage;
        public Material Window1896;
        public Material Window2026;
        public Material LightShaft;
    }

    private sealed class SlicePrefabs
    {
        public GameObject Wall1896;
        public GameObject ArchShop1896;
        public GameObject Balcony1896;
        public GameObject Shopfront2026;
        public GameObject LrtPier2026;
        public GameObject Scaffold2026;
        public GameObject FootbridgeSpan;
        public GameObject WaistBarrier;
        public GameObject HeroTranvia;
        public GameObject HeroJeepney;
        public float FrontSign = 1.0f;
    }

    public static string ApplyAll()
    {
        var sb = new StringBuilder();
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        EnsureFolder(DestTexNormals);
        EnsureFolder(DestTexTile);
        EnsureFolder(DestTexTrims);
        EnsureFolder(DestKitDir);
        EnsureFolder(DestMatDir);
        EnsureFolder(SettingsDir);

        // 1. Copy 10 PNGs (routed to Normals/, Tile/, Trims/ for TextureImportRules ASTC + Aniso4 + Env mip group)
        int copiedTex = CopyTextures(projectRoot, sb);

        // 2. Copy 10 Vertical Slice FBXs into ModularKit/ (triggers ModelImportRules Hybrid Mesh LOD!)
        int copiedFbx = CopyFbxs(projectRoot, sb);

        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // 3. Create 10 Production Valorant Mobile Materials
        SliceMaterials mats = BuildProductionMaterials();
        AssetDatabase.SaveAssets();

        // 4. Remap all 10 FBXs to production materials & verify Hybrid Mesh LOD (generateMeshLods=true, max=2)
        int remappedFbx = RemapVerticalSliceFbxs(mats, sb);
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        SlicePrefabs prefabs = LoadSlicePrefabs();

        // 5. Open Map_BRANCH_Master.unity and execute in-place 25x25m Mid Crossing Vertical Slice Swap
        if (!File.Exists(Path.Combine(projectRoot, MasterScenePath)))
            throw new FileNotFoundException($"Master scene not found: {MasterScenePath}. Run BranchMapBuilder.BuildAll first.");

        Scene scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

        int upgradedGrounds = UpgradeStreetAndGroundMaterials(scene, mats);
        ResetProceduralMeshContainer();
        int swappedObjects = ExecuteVerticalSliceSwap(scene, prefabs, mats, sb);
        int signsPlaced = PlaceVerticalSliceSignage(scene, mats);
        int shaftsPlaced = PlaceDuskLightShafts(scene, mats);
        int pitLightsPlaced = PlaceMidBossBakedPracticals(scene);
        int standInsVerified = EnsureHeroReadabilityStandIns(scene);

        // 6. Configure Progressive GPU Mixed Shadowmask LightingSettings + Static Flags + APV + Probes
        LightingSettings lightingAsset = ConfigureLightingSettingsAsset(scene);
        int staticMarked = MarkSceneStaticFlags(scene);
        ConfigureProbeVolumesAndReflections(scene);

        // 7. Create/Update the 6 standardized 20:9 inspection cameras
        ConfigureSixInspectionCameras(scene);

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        AssetDatabase.SaveAssets();

        sb.AppendLine("BranchVerticalSlice.ApplyAll complete:");
        sb.AppendLine($"- Textures copied: {copiedTex}/{ExpectedTextures.Length}");
        sb.AppendLine($"- FBXs copied & remapped: {copiedFbx}/{ExpectedFbxs.Length} (remapped={remappedFbx})");
        sb.AppendLine($"- Street/slab materials upgraded: {upgradedGrounds}");
        sb.AppendLine($"- Vertical slice structures/props swapped in-place: {swappedObjects}");
        sb.AppendLine($"- Floating Band-2 Manila signs: {signsPlaced} | Dusk sunbeam shafts: {shaftsPlaced} | Pit baked lights: {pitLightsPlaced}");
        sb.AppendLine($"- Hero readability stand-ins verified: {standInsVerified}");
        sb.AppendLine($"- Static GI/Occluder renderers marked: {staticMarked}");
        sb.AppendLine($"- LightingSettings: {LightingAssetPath} (lightmapper={lightingAsset.lightmapper}, mixed={lightingAsset.mixedBakeMode}, res={lightingAsset.lightmapResolution})");
        sb.AppendLine($"- Scene saved: {MasterScenePath}");

        Debug.Log(sb.ToString());
        return sb.ToString();
    }

    public static string BakeAndCapture6Shots()
    {
        var sb = new StringBuilder();
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        Scene scene = EditorSceneManager.GetActiveScene();
        if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
        {
            scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);
        }

        // Ensure LightingSettings & 6 inspection cameras exist
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(LightingAssetPath);
        if (ls == null)
            ls = ConfigureLightingSettingsAsset(scene);
        else
            Lightmapping.lightingSettings = ls;

        List<Camera> cams = ConfigureSixInspectionCameras(scene);

        // Ensure VolumeManager & RSUV authoring are fresh before baking/rendering
        RefreshAllRsuvAuthoring(scene);
        VolumeManager.instance.Update(null, ~0);

        // Run Progressive GPU Lightmap + APV Bake
        var sw = Stopwatch.StartNew();
        bool bakeOk = false;
        if (Lightmapping.isRunning)
            Lightmapping.Cancel();

        try
        {
            bakeOk = Lightmapping.Bake();
        }
        catch (Exception ex)
        {
            sb.AppendLine($"Bake exception (continuing to camera capture): {ex.Message}");
        }
        sw.Stop();

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);

        // Re-apply RSUV after bake (RSUV resets to 0 during baking!)
        RefreshAllRsuvAuthoring(scene);
        VolumeManager.instance.Update(null, ~0);

        sb.AppendLine($"BranchVerticalSlice.BakeAndCapture6Shots complete:");
        sb.AppendLine($"- Progressive GPU Bake: ok={bakeOk}, elapsed={sw.Elapsed.TotalSeconds:F1}s, lightmaps={LightmapSettings.lightmaps.Length}");

        RenderAllCameras(cams, projectRoot, sb);

        Debug.Log(sb.ToString());
        return sb.ToString();
    }

    public static string Capture6ShotsOnly()
    {
        var sb = new StringBuilder();
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        Scene scene = EditorSceneManager.GetActiveScene();
        if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
        {
            scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);
        }

        List<Camera> cams = ConfigureSixInspectionCameras(scene);
        RefreshAllRsuvAuthoring(scene);
        VolumeManager.instance.Update(null, ~0);

        sb.AppendLine($"BranchVerticalSlice.Capture6ShotsOnly complete (lightmaps={LightmapSettings.lightmaps.Length}):");
        RenderAllCameras(cams, projectRoot, sb);

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);

        Debug.Log(sb.ToString());
        return sb.ToString();
    }

    private static void RenderAllCameras(List<Camera> cams, string projectRoot, StringBuilder sb)
    {
        string outDir = Path.Combine(projectRoot, "Screenshots", "VerticalSlice");
        Directory.CreateDirectory(outDir);

        foreach (Camera cam in cams)
        {
            if (cam == null) continue;
            string pngPath = Path.Combine(outDir, cam.name + ".png");
            string stats = RenderCamera20by9(cam, pngPath, 1080, 486);
            sb.AppendLine($"- {cam.name}: {pngPath} | {stats}");
        }
    }

    // =========================================================================
    // 1. Copy Textures & FBXs
    // =========================================================================
    private static int CopyTextures(string projectRoot, StringBuilder sb)
    {
        int count = 0;
        string srcDir = Path.Combine(projectRoot, SourceTexRel);
        foreach (string fileName in ExpectedTextures)
        {
            string src = Path.Combine(srcDir, fileName);
            if (!File.Exists(src))
            {
                sb.AppendLine($"[WARN] Missing source texture: {src}");
                continue;
            }

            string destFolder;
            if (fileName.EndsWith("_N.png", StringComparison.OrdinalIgnoreCase))
                destFolder = DestTexNormals;
            else if (fileName.StartsWith("T_Tile_", StringComparison.OrdinalIgnoreCase))
                destFolder = DestTexTile;
            else
                destFolder = DestTexTrims;

            string dest = Path.Combine(projectRoot, destFolder, fileName);
            CopyIfChanged(src, dest);
            count++;
        }
        return count;
    }

    private static int CopyFbxs(string projectRoot, StringBuilder sb)
    {
        int count = 0;
        string srcDir = Path.Combine(projectRoot, SourceFbxRel);
        foreach (string fileName in ExpectedFbxs)
        {
            string src = Path.Combine(srcDir, fileName);
            if (!File.Exists(src))
            {
                sb.AppendLine($"[WARN] Missing source FBX: {src}");
                continue;
            }

            string dest = Path.Combine(projectRoot, DestKitDir, fileName);
            CopyIfChanged(src, dest);
            count++;
        }
        return count;
    }

    private static void CopyIfChanged(string src, string dest)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(dest) ?? ".");
        if (File.Exists(dest))
        {
            var sInfo = new FileInfo(src);
            var dInfo = new FileInfo(dest);
            if (sInfo.Length == dInfo.Length && sInfo.LastWriteTimeUtc == dInfo.LastWriteTimeUtc)
                return;
        }
        File.Copy(src, dest, true);
        File.SetLastWriteTimeUtc(dest, File.GetLastWriteTimeUtc(src));
    }

    // =========================================================================
    // 2. Production Valorant Mobile Materials
    // =========================================================================
    private static SliceMaterials BuildProductionMaterials()
    {
        Shader shEnv = RequireShader("BRANCH/Env/StylizedLit");
        Shader shWin = RequireShader("BRANCH/Env/FakeInteriorWindow");
        Shader shShaft = RequireShader("BRANCH/Env/LightShaft");

        Texture2D texTrim1896Bc = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTrims}/T_Trim_1896_Colonial_BC.png");
        Texture2D texTrim1896N  = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexNormals}/T_Trim_1896_Colonial_N.png");
        Texture2D texTrim2026Bc = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTrims}/T_Trim_2026_Manila_BC.png");
        Texture2D texTrim2026N  = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexNormals}/T_Trim_2026_Manila_N.png");
        Texture2D texPropsBc    = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTrims}/T_Trim_StreetProps_BC.png");
        Texture2D texSignageBc  = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTrims}/T_Atlas_Signage_BC.png");

        Texture2D texCobble   = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTile}/T_Tile_CobbleAsphalt_BC.png");
        Texture2D texStucco   = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTile}/T_Tile_Stucco_BC.png");
        Texture2D texConcrete = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTile}/T_Tile_Concrete_BC.png");
        Texture2D texRoofGI   = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexTile}/T_Tile_RoofGI_BC.png");

        var m = new SliceMaterials();

        // Trim sheets: White _BaseColor preserves baked Band 1 luminance cage; VColor R/G/B/A active!
        m.Trim1896 = SetupEnvMat($"{DestMatDir}/M_BRANCH_Trim1896.mat", shEnv, texTrim1896Bc, texTrim1896N,
            baseHex: "#FFFFFF", zoneHex: "#F5E2C8", tintStr: 0.70f, grimeStr: 0.45f, edgeLift: 0.18f,
            macroStr: 0.045f, smooth: 0.18f, spec: 0.24f, enableNormal: false);

        m.Trim2026 = SetupEnvMat($"{DestMatDir}/M_BRANCH_Trim2026.mat", shEnv, texTrim2026Bc, texTrim2026N,
            baseHex: "#FFFFFF", zoneHex: "#E3E7F0", tintStr: 0.65f, grimeStr: 0.45f, edgeLift: 0.20f,
            macroStr: 0.045f, smooth: 0.22f, spec: 0.28f, enableNormal: false);

        m.StreetProps = SetupEnvMat($"{DestMatDir}/M_BRANCH_StreetProps.mat", shEnv, texPropsBc, null,
            baseHex: "#FFFFFF", zoneHex: "#F4EFE6", tintStr: 0.45f, grimeStr: 0.35f, edgeLift: 0.18f,
            macroStr: 0.025f, smooth: 0.26f, spec: 0.32f, enableNormal: false);

        // Seamless 4D-torus Band 1 tileables (VColor masks = 0 so non-VColor ground/roof slabs stay crisp)
        m.TileCobble = SetupEnvMat($"{DestMatDir}/M_BRANCH_TileCobble.mat", shEnv, texCobble, null,
            baseHex: "#FFFFFF", zoneHex: "#FFFFFF", tintStr: 0.0f, grimeStr: 0.0f, edgeLift: 0.0f,
            macroStr: 0.055f, smooth: 0.16f, spec: 0.18f, enableNormal: false);

        m.TileStucco = SetupEnvMat($"{DestMatDir}/M_BRANCH_TileStucco.mat", shEnv, texStucco, null,
            baseHex: "#FFFFFF", zoneHex: "#F5E2C8", tintStr: 0.0f, grimeStr: 0.0f, edgeLift: 0.0f,
            macroStr: 0.050f, smooth: 0.14f, spec: 0.15f, enableNormal: false);

        m.TileConcrete = SetupEnvMat($"{DestMatDir}/M_BRANCH_TileConcrete.mat", shEnv, texConcrete, null,
            baseHex: "#FFFFFF", zoneHex: "#E3E7F0", tintStr: 0.0f, grimeStr: 0.0f, edgeLift: 0.0f,
            macroStr: 0.050f, smooth: 0.18f, spec: 0.20f, enableNormal: false);

        m.TileRoofGI = SetupEnvMat($"{DestMatDir}/M_BRANCH_TileRoofGI.mat", shEnv, texRoofGI, null,
            baseHex: "#FFFFFF", zoneHex: "#DCE4F0", tintStr: 0.0f, grimeStr: 0.0f, edgeLift: 0.0f,
            macroStr: 0.045f, smooth: 0.26f, spec: 0.30f, enableNormal: false);

        // Manila Band-2 Signage Atlas (0 macro noise so lettering stays razor crisp!)
        m.Signage = SetupEnvMat($"{DestMatDir}/M_BRANCH_Signage.mat", shEnv, texSignageBc, null,
            baseHex: "#FFFFFF", zoneHex: "#FFFFFF", tintStr: 0.0f, grimeStr: 0.0f, edgeLift: 0.0f,
            macroStr: 0.0f, smooth: 0.20f, spec: 0.18f, enableNormal: false);

        // Fake Interior Dusk Windows (Meta pass bakes warm amber bounce!)
        m.Window1896 = CreateOrUpdateMaterial($"{DestMatDir}/M_BRANCH_Window1896.mat", shWin);
        m.Window1896.SetColor("_WarmCoreColor", new Color(1.22f, 0.74f, 0.34f, 1.0f));
        m.Window1896.SetColor("_WarmEdgeColor", Hex("#8C4E2E"));
        m.Window1896.SetColor("_FrameColor", Hex("#4E3426"));
        m.Window1896.SetVector("_GridCount", new Vector4(4f, 6f, 0f, 0f));
        m.Window1896.SetFloat("_MullionWidth", 0.06f);
        m.Window1896.SetFloat("_DepthShift", 0.08f);
        m.Window1896.SetFloat("_LitChance", 0.78f);
        m.Window1896.SetFloat("_EmissionCap", 1.18f);
        m.Window1896.SetFloat("_MetaBounceScale", 0.85f);
        m.Window1896.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(m.Window1896);

        m.Window2026 = CreateOrUpdateMaterial($"{DestMatDir}/M_BRANCH_Window2026.mat", shWin);
        m.Window2026.SetColor("_WarmCoreColor", new Color(1.12f, 0.80f, 0.45f, 1.0f));
        m.Window2026.SetColor("_WarmEdgeColor", Hex("#7A5238"));
        m.Window2026.SetColor("_FrameColor", Hex("#3C4252"));
        m.Window2026.SetVector("_GridCount", new Vector4(2f, 8f, 0f, 0f));
        m.Window2026.SetFloat("_MullionWidth", 0.05f);
        m.Window2026.SetFloat("_DepthShift", 0.07f);
        m.Window2026.SetFloat("_LitChance", 0.72f);
        m.Window2026.SetFloat("_EmissionCap", 0.92f);
        m.Window2026.SetFloat("_MetaBounceScale", 0.70f);
        m.Window2026.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        EditorUtility.SetDirty(m.Window2026);

        // Reuse existing or create LightShaft material
        m.LightShaft = AssetDatabase.LoadAssetAtPath<Material>($"{DestMatDir}/M_BRANCH_LightShaft_Dusk.mat");
        if (m.LightShaft == null)
        {
            m.LightShaft = CreateOrUpdateMaterial($"{DestMatDir}/M_BRANCH_LightShaft_Dusk.mat", shShaft);
            m.LightShaft.SetColor("_BeamColor", Hex("#FFD494"));
            m.LightShaft.SetFloat("_BeamAlpha", 0.13f);
            m.LightShaft.SetFloat("_ViewFadePower", 1.6f);
            m.LightShaft.SetFloat("_ProxFadeStart", 4.0f);
            m.LightShaft.SetFloat("_ProxFadeRange", 8.0f);
            EditorUtility.SetDirty(m.LightShaft);
        }

        return m;
    }

    private static Material SetupEnvMat(
        string assetPath, Shader shader, Texture2D baseMap, Texture2D normalMap,
        string baseHex, string zoneHex, float tintStr, float grimeStr, float edgeLift,
        float macroStr, float smooth, float spec, bool enableNormal)
    {
        Material mat = CreateOrUpdateMaterial(assetPath, shader);
        mat.SetTexture("_BaseMap", baseMap);
        mat.SetTexture("_BumpMap", normalMap);
        mat.SetColor("_BaseColor", Hex(baseHex));
        mat.SetColor("_ZoneTintColor", Hex(zoneHex));
        mat.SetColor("_GrimeColor", Hex("#4E4852"));
        mat.SetColor("_EdgeColor", Hex("#FFE6C8"));
        mat.SetColor("_ShadowFloorColor", Hex("#4A4E7A"));
        mat.SetColor("_EventPulseColor", Hex("#FFAC4B"));

        mat.SetFloat("_TintStrength", tintStr);
        mat.SetFloat("_GrimeStrength", grimeStr);
        mat.SetFloat("_EdgeLift", edgeLift);
        mat.SetFloat("_AOFloor", 0.52f);
        mat.SetFloat("_ShadowFloorStrength", 0.28f);
        mat.SetFloat("_MacroNoiseScale", 0.19f);
        mat.SetFloat("_MacroNoiseStrength", macroStr);
        mat.SetFloat("_Smoothness", smooth);
        mat.SetFloat("_SpecIntensity", spec);
        mat.SetFloat("_EventPulseIntensity", 0.65f);
        mat.SetFloat("_BumpScale", 1.0f);

        if (enableNormal && normalMap != null)
        {
            mat.SetFloat("_UseNormalMap", 1.0f);
            mat.EnableKeyword("_NORMALMAP");
        }
        else
        {
            mat.SetFloat("_UseNormalMap", 0.0f);
            mat.DisableKeyword("_NORMALMAP");
        }
        mat.DisableKeyword("_ALPHATEST_ON");
        EditorUtility.SetDirty(mat);
        return mat;
    }

    private static int RemapVerticalSliceFbxs(SliceMaterials mats, StringBuilder sb)
    {
        var map = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase)
        {
            { "SM_1896_Wall_4m.fbx", mats.Trim1896 },
            { "SM_1896_ArchShop_4m.fbx", mats.Trim1896 },
            { "SM_1896_Balcony_2p5m.fbx", mats.Trim1896 },
            { "SM_2026_Shopfront_4m.fbx", mats.Trim2026 },
            { "SM_2026_LRT_Pier.fbx", mats.Trim2026 },
            { "SM_2026_ScaffoldCatwalk_2p5m.fbx", mats.Trim2026 },
            { "SM_Mid_Footbridge_Span.fbx", mats.Trim2026 },
            { "SM_Cover_WaistBarrier.fbx", mats.StreetProps },
            { "SM_Hero_Tranvia.fbx", mats.StreetProps },
            { "SM_Hero_Jeepney.fbx", mats.StreetProps }
        };

        int remapped = 0;
        foreach (var kvp in map)
        {
            string fbxPath = $"{DestKitDir}/{kvp.Key}";
            ModelImporter importer = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
            if (importer == null)
            {
                sb.AppendLine($"[WARN] Could not load ModelImporter: {fbxPath}");
                continue;
            }

            // Preserve Contract A Hybrid Mesh LOD!
            importer.generateMeshLods = true;
            importer.maximumMeshLod = 2;
            if (importer.materialImportMode == ModelImporterMaterialImportMode.None)
            {
                importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                importer.SaveAndReimport();
            }

            var ids = new List<AssetImporter.SourceAssetIdentifier>();
            foreach (var ext in importer.GetExternalObjectMap())
            {
                if (ext.Key.type == typeof(Material))
                    ids.Add(ext.Key);
            }

            foreach (UnityEngine.Object sub in AssetDatabase.LoadAllAssetsAtPath(fbxPath))
            {
                if (sub is Material embeddedMat)
                {
                    var id = new AssetImporter.SourceAssetIdentifier(embeddedMat);
                    if (!ids.Contains(id))
                        ids.Add(id);
                }
            }

            foreach (var id in ids)
                importer.AddRemap(id, kvp.Value);

            importer.SaveAndReimport();
            remapped++;
        }
        return remapped;
    }

    private static SlicePrefabs LoadSlicePrefabs()
    {
        var p = new SlicePrefabs
        {
            Wall1896       = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_1896_Wall_4m.fbx"),
            ArchShop1896   = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_1896_ArchShop_4m.fbx"),
            Balcony1896    = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_1896_Balcony_2p5m.fbx"),
            Shopfront2026  = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_2026_Shopfront_4m.fbx"),
            LrtPier2026    = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_2026_LRT_Pier.fbx"),
            Scaffold2026   = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_2026_ScaffoldCatwalk_2p5m.fbx"),
            FootbridgeSpan = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_Mid_Footbridge_Span.fbx"),
            WaistBarrier   = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_Cover_WaistBarrier.fbx"),
            HeroTranvia    = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_Hero_Tranvia.fbx"),
            HeroJeepney    = AssetDatabase.LoadAssetAtPath<GameObject>($"{DestKitDir}/SM_Hero_Jeepney.fbx")
        };

        // Mathematically detect front face (+Z vs -Z) from SM_2026_Shopfront_4m awning protrusion (1.35m front vs 0.30m back)
        p.FrontSign = DetectFrontSign(p.Shopfront2026);
        return p;
    }

    private static float DetectFrontSign(GameObject shopfrontPrefab)
    {
        if (shopfrontPrefab == null) return 1.0f;
        MeshFilter mf = shopfrontPrefab.GetComponentInChildren<MeshFilter>();
        if (mf == null || mf.sharedMesh == null) return 1.0f;
        Bounds b = mf.sharedMesh.bounds;
        return Mathf.Abs(b.max.z) >= Mathf.Abs(b.min.z) ? 1.0f : -1.0f;
    }

    // =========================================================================
    // 3. Street Ground Upgrade & In-Place Vertical Slice Visual Swap
    // =========================================================================
    private static int UpgradeStreetAndGroundMaterials(Scene scene, SliceMaterials mats)
    {
        int count = 0;
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (MeshRenderer mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr == null || !mr.enabled) continue;
                Material sm = mr.sharedMaterial;
                if (sm == null) continue;

                string goName = mr.gameObject.name;
                string pName = mr.transform.parent != null ? mr.transform.parent.name : string.Empty;
                string matName = sm.name;

                if (matName.IndexOf("Greybox_Street", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    goName.IndexOf("Ground", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    goName.IndexOf("Street", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    pName.IndexOf("Ground", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileCobble;
                    // Set world-consistent 4m tile UV scale via material if main ground, or keep crisp tiling
                    Vector3 lossy = mr.transform.lossyScale;
                    if (lossy.x > 40f && lossy.z > 40f)
                    {
                        mats.TileCobble.SetTextureScale("_BaseMap", new Vector2(lossy.x / 4.0f, lossy.z / 4.0f));
                        EditorUtility.SetDirty(mats.TileCobble);
                    }
                    count++;
                }
                else if (matName.IndexOf("Greybox_Underpass", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         pName.IndexOf("MidBoss_Pit", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         pName.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileConcrete;
                    count++;
                }
            }
        }
        return count;
    }

    private static int ExecuteVerticalSliceSwap(Scene scene, SlicePrefabs prefabs, SliceMaterials mats, StringBuilder sb)
    {
        // Idempotent cleanup of any previous VerticalSlice_Art container
        DestroySceneRootByName(scene, VerticalSliceRootName);
        GameObject sliceRoot = new GameObject(VerticalSliceRootName);
        SceneManager.MoveGameObjectToScene(sliceRoot, scene);

        // Index scene transforms by exact name for fast O(1) lookup
        var byName = new Dictionary<string, Transform>(StringComparer.OrdinalIgnoreCase);
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            {
                if (!byName.ContainsKey(t.name))
                    byName[t.name] = t;
            }
        }

        int swapped = 0;

        // A. The 4 Mid Crossing Corner Buildings (25x25m Beauty Corner: Imprenta West x Karinderya East)
        swapped += SwapMidBuildingFacade(byName, sliceRoot.transform, "Amber_Block_Imprenta_SW",
            new Vector3(-22f, 0f, -16f), 14f, 16f, 4f, is1896: true, paletteIdx: 1, microVal: 1.03f, winSeed: 3, prefabs, mats);
        swapped += SwapMidBuildingFacade(byName, sliceRoot.transform, "Sapphire_Block_Karinderya_SE",
            new Vector3(-22f, 0f, 16f), 14f, 16f, 4f, is1896: true, paletteIdx: 2, microVal: 0.96f, winSeed: 7, prefabs, mats);
        swapped += SwapMidBuildingFacade(byName, sliceRoot.transform, "Amber_Block_Karinderya_SE",
            new Vector3(22f, 0f, -16f), 14f, 16f, 4f, is1896: false, paletteIdx: 5, microVal: 1.02f, winSeed: 5, prefabs, mats);
        swapped += SwapMidBuildingFacade(byName, sliceRoot.transform, "Sapphire_Block_Imprenta_SW",
            new Vector3(22f, 0f, 16f), 14f, 16f, 4f, is1896: false, paletteIdx: 6, microVal: 0.95f, winSeed: 11, prefabs, mats);

        // B. Signature Mid Steel Footbridge (+4.5m arched truss across Mid Crossing)
        swapped += SwapMidFootbridge(byName, sliceRoot.transform, prefabs);

        // C. Walkable Balconies & Scaffold Catwalks framing Mid Crossing & Azotea/Concourse
        swapped += SwapOverhang(byName, sliceRoot.transform, "Amber_Balcony_Azotea_Inner_W",
            new Vector3(-36.75f, 4.5f, -13f), 2.5f, 8f, is1896: true, faceDir: Vector3.right, paletteIdx: 1, prefabs);
        swapped += SwapOverhang(byName, sliceRoot.transform, "Sapphire_Balcony_Azotea_Inner_E",
            new Vector3(-36.75f, 4.5f, 13f), 2.5f, 8f, is1896: true, faceDir: Vector3.right, paletteIdx: 2, prefabs);
        swapped += SwapOverhang(byName, sliceRoot.transform, "Amber_Balcony_Azotea_Inner_E",
            new Vector3(36.75f, 4.5f, -13f), 2.5f, 8f, is1896: false, faceDir: Vector3.left, paletteIdx: 5, prefabs);
        swapped += SwapOverhang(byName, sliceRoot.transform, "Sapphire_Balcony_Azotea_Inner_W",
            new Vector3(36.75f, 4.5f, 13f), 2.5f, 8f, is1896: false, faceDir: Vector3.left, paletteIdx: 6, prefabs);
        swapped += SwapOverhang(byName, sliceRoot.transform, "Amber_Balcony_MidGate_N_W",
            new Vector3(-21f, 4.0f, -30.75f), 10f, 2.5f, is1896: true, faceDir: Vector3.forward, paletteIdx: 3, prefabs);
        swapped += SwapOverhang(byName, sliceRoot.transform, "Amber_Balcony_MidGate_N_E",
            new Vector3(21f, 4.0f, -30.75f), 10f, 2.5f, is1896: false, faceDir: Vector3.forward, paletteIdx: 7, prefabs);

        // D. Hero Vehicles (Tranvia West + Jeepney East, locked 2.6x6.8x2.15m Twin-Silhouette Parity!)
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_West_Vehicle",
            new Vector3(-63.5f, 0f, -10f), 12f, prefabs.HeroTranvia, paletteIdx: 1, microVal: 1.0f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_East_Vehicle",
            new Vector3(-60.5f, 0f, 10f), 168f, prefabs.HeroTranvia, paletteIdx: 1, microVal: 0.97f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_East_Vehicle",
            new Vector3(60.5f, 0f, -10f), -12f, prefabs.HeroJeepney, paletteIdx: 5, microVal: 1.02f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_West_Vehicle",
            new Vector3(63.5f, 0f, 10f), 192f, prefabs.HeroJeepney, paletteIdx: 5, microVal: 0.98f);

        // E. Chamfered East LRT-1 Piers & Mid/Side Waist Barriers (incl. Mid Islands so 0 greybox cubes remain in slice!)
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_Mid_Island",
            new Vector3(-2.0f, 0f, -14.0f), 0f, prefabs.WaistBarrier, paletteIdx: 1, microVal: 1.0f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_Mid_Island",
            new Vector3(2.0f, 0f, 14.0f), 180f, prefabs.WaistBarrier, paletteIdx: 5, microVal: 0.98f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_East_Pillar",
            new Vector3(64f, 0f, -34f), 0f, prefabs.LrtPier2026, paletteIdx: 5, microVal: 1.0f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_West_Pillar",
            new Vector3(60f, 0f, 34f), 180f, prefabs.LrtPier2026, paletteIdx: 5, microVal: 0.96f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_Mid_Chest",
            new Vector3(4.5f, 0f, -33f), 10f, prefabs.WaistBarrier, paletteIdx: 8, microVal: 1.0f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_Mid_Chest",
            new Vector3(-4.5f, 0f, 33f), 190f, prefabs.WaistBarrier, paletteIdx: 8, microVal: 0.97f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Amber_Cover_East_Chest",
            new Vector3(57f, 0f, -32f), -8f, prefabs.WaistBarrier, paletteIdx: 5, microVal: 1.0f);
        swapped += SwapSingleProp(byName, sliceRoot.transform, "Sapphire_Cover_West_Chest",
            new Vector3(67f, 0f, 32f), 188f, prefabs.WaistBarrier, paletteIdx: 5, microVal: 0.98f);

        // Also place two visual-only LRT viaduct piers framing the East Avenue beauty shot near Mid Crossing (x=+68, z=+/-20)
        // strictly outside the 12m roadway (curb edge) to anchor Shot 3!
        SpawnStaticFbxVisual(prefabs.LrtPier2026, sliceRoot.transform, "VS_East_LRT_Pier_FrameS",
            new Vector3(68.5f, 0f, -18f), Quaternion.identity, Vector3.one, keepColliders: true, paletteIdx: 5, microVal: 1.02f, grimeMult: 1.15f, winSeed: 0);
        SpawnStaticFbxVisual(prefabs.LrtPier2026, sliceRoot.transform, "VS_East_LRT_Pier_FrameN",
            new Vector3(68.5f, 0f, 2f), Quaternion.identity, Vector3.one, keepColliders: true, paletteIdx: 6, microVal: 0.97f, grimeMult: 1.10f, winSeed: 0);

        return swapped;
    }

    private static int SwapMidBuildingFacade(
        Dictionary<string, Transform> byName, Transform sliceRoot,
        string targetName, Vector3 fallbackPos, float w, float l, float h,
        bool is1896, int paletteIdx, float microVal, int winSeed,
        SlicePrefabs prefabs, SliceMaterials mats)
    {
        Transform target = FindTarget(byName, targetName);
        Vector3 center = target != null ? new Vector3(target.position.x, 0f, target.position.z) : fallbackPos;
        bool hasExistingColliders = target != null && target.GetComponentsInChildren<Collider>(true).Length > 0;
        if (target != null)
            HideGreyboxVisualsOnly(target);

        GameObject bldgArt = new GameObject($"Art_{targetName}");
        bldgArt.transform.SetParent(sliceRoot, false);
        bldgArt.transform.position = center;

        GameObject wallPrefab = is1896 ? prefabs.Wall1896 : prefabs.Shopfront2026;
        GameObject shopPrefab = is1896 ? prefabs.ArchShop1896 : prefabs.Shopfront2026;
        Material winMat = is1896 ? mats.Window1896 : mats.Window2026;
        float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;

        // 1. East & West 16m faces (EXACT 4 x 4.0m bays — zero stretching!)
        float halfW = w * 0.5f;
        float halfL = l * 0.5f;
        for (int i = 0; i < 4; i++)
        {
            float zOff = -halfL + 2.0f + i * 4.0f;
            bool isMidFacingBay = (i == 1 || i == 2);
            int bayPal = is1896 ? (1 + ((paletteIdx + i) % 4)) : (5 + ((paletteIdx + i) % 3));
            float bayMicro = Mathf.Clamp(microVal + ((i % 2 == 0) ? 0.03f : -0.03f), 0.90f, 1.09f);

            // East face (+X, facing Mid Lane for West buildings)
            GameObject eastPrefab = (is1896 && isMidFacingBay) ? shopPrefab : wallPrefab;
            SpawnStaticFbxVisual(eastPrefab, bldgArt.transform, $"EastBay_{i}",
                center + new Vector3(halfW - 0.25f, 0f, zOff),
                Quaternion.Euler(0f, 90f + frontBias, 0f),
                Vector3.one, !hasExistingColliders, bayPal, bayMicro, 1.05f, (winSeed + i) % 16);

            // West face (-X, facing Mid Lane for East buildings)
            GameObject westPrefab = (!is1896 && isMidFacingBay) ? shopPrefab : wallPrefab;
            SpawnStaticFbxVisual(westPrefab, bldgArt.transform, $"WestBay_{i}",
                center + new Vector3(-halfW + 0.25f, 0f, zOff),
                Quaternion.Euler(0f, -90f + frontBias, 0f),
                Vector3.one, !hasExistingColliders, bayPal, bayMicro, 1.0f, (winSeed + i + 4) % 16);

            // Glowing fake-interior dusk window backing seated strictly behind shopfront frame (0.56m inset -> 0 diagonal clipping!)
            float winInset = is1896 ? 0.54f : 0.58f;
            float midFaceX = center.x < 0f ? (center.x + halfW - winInset) : (center.x - halfW + winInset);
            Quaternion midFaceRot = center.x < 0f ? Quaternion.Euler(0f, -90f, 0f) : Quaternion.Euler(0f, 90f, 0f);
            CreateGlowWindowQuad(bldgArt.transform, $"Win_MidFace_{i}",
                new Vector3(midFaceX, 1.65f, center.z + zOff), midFaceRot,
                new Vector2(2.35f, 2.25f), winMat, (winSeed + i * 3) % 16);
        }

        // 2. North & South 14m faces (4 bays scaled cleanly 14/16 = 0.875 on local X -> 3.5m each!)
        float nsBayW = w / 4.0f;
        Vector3 nsScale = new Vector3(nsBayW / 4.0f, 1.0f, 1.0f);
        for (int i = 0; i < 4; i++)
        {
            float xOff = -halfW + nsBayW * 0.5f + i * nsBayW;
            bool isShopBay = (i == 1 || i == 2);
            int bayPal = is1896 ? (1 + ((paletteIdx + i + 1) % 4)) : (5 + ((paletteIdx + i + 1) % 3));
            float bayMicro = Mathf.Clamp(microVal + ((i % 2 == 0) ? -0.02f : 0.04f), 0.90f, 1.09f);

            // North face (+Z)
            SpawnStaticFbxVisual(isShopBay ? shopPrefab : wallPrefab, bldgArt.transform, $"NorthBay_{i}",
                center + new Vector3(xOff, 0f, halfL - 0.25f),
                Quaternion.Euler(0f, 0f + frontBias, 0f),
                nsScale, !hasExistingColliders, bayPal, bayMicro, 1.0f, (winSeed + i + 2) % 16);

            // South face (-Z)
            SpawnStaticFbxVisual(isShopBay ? shopPrefab : wallPrefab, bldgArt.transform, $"SouthBay_{i}",
                center + new Vector3(xOff, 0f, -halfL + 0.25f),
                Quaternion.Euler(0f, 180f + frontBias, 0f),
                nsScale, !hasExistingColliders, bayPal, bayMicro, 1.05f, (winSeed + i + 6) % 16);

            // Window backing facing Mid Crossing (Z=0), seated strictly behind shopfront frame (0.56m inset -> 0 clipping!)
            float zWinInset = is1896 ? 0.54f : 0.58f;
            float zCrossing = center.z < 0f ? (center.z + halfL - zWinInset) : (center.z - halfL + zWinInset);
            Quaternion zCrossingRot = center.z < 0f ? Quaternion.Euler(0f, 180f, 0f) : Quaternion.identity;
            if (isShopBay)
            {
                CreateGlowWindowQuad(bldgArt.transform, $"Win_Crossing_{i}",
                    new Vector3(center.x + xOff, 1.65f, zCrossing), zCrossingRot,
                    new Vector2(2.20f, 2.25f), winMat, (winSeed + i * 5) % 16);
            }
        }

        // 3. Clean Walkable Rooftop Deck Cap (+4.0m) + Inner Dark Core (strictly behind 0.58m inset windows -> 0 z-fighting!)
        GameObject roofCap = GameObject.CreatePrimitive(PrimitiveType.Cube);
        roofCap.name = $"RoofDeck_{targetName}";
        roofCap.transform.SetParent(bldgArt.transform, false);
        roofCap.transform.position = center + new Vector3(0f, h - 0.16f, 0f);
        roofCap.transform.localScale = new Vector3(w - 0.55f, 0.30f, l - 0.55f);
        if (hasExistingColliders)
        {
            Collider c = roofCap.GetComponent<Collider>();
            if (c != null) UnityEngine.Object.DestroyImmediate(c);
        }
        MeshRenderer roofMr = roofCap.GetComponent<MeshRenderer>();
        roofMr.sharedMaterial = is1896 ? mats.TileStucco : mats.TileRoofGI;
        StampEnvRsuv(roofCap, is1896 ? 13 : 7, microVal, 0.0f, winSeed);

        GameObject innerCore = GameObject.CreatePrimitive(PrimitiveType.Cube);
        innerCore.name = $"InnerLightSeal_{targetName}";
        innerCore.transform.SetParent(bldgArt.transform, false);
        innerCore.transform.position = center + new Vector3(0f, (h - 0.35f) * 0.5f, 0f);
        innerCore.transform.localScale = new Vector3(w - 1.38f, h - 0.35f, l - 1.38f);
        Collider coreCol = innerCore.GetComponent<Collider>();
        if (coreCol != null) UnityEngine.Object.DestroyImmediate(coreCol);
        innerCore.GetComponent<MeshRenderer>().sharedMaterial = is1896 ? mats.TileStucco : mats.TileConcrete;

        return 1;
    }

    private static int SwapMidFootbridge(Dictionary<string, Transform> byName, Transform sliceRoot, SlicePrefabs prefabs)
    {
        if (prefabs.FootbridgeSpan == null) return 0;

        Transform target = FindTarget(byName, "Mid_Steel_Footbridge");
        bool hasColliders = target != null && target.GetComponentsInChildren<Collider>(true).Length > 0;
        if (target != null)
            HideGreyboxVisualsOnly(target);

        GameObject bridgeArt = new GameObject("Art_Mid_Steel_Footbridge");
        bridgeArt.transform.SetParent(sliceRoot, false);

        // Tile 6 x 12m arched Manila steel truss spans covering X in [-36, +36] at Y = 4.5m, Z = 0
        float[] spanXs = { -30f, -18f, -6f, 6f, 18f, 30f };
        for (int i = 0; i < spanXs.Length; i++)
        {
            SpawnStaticFbxVisual(prefabs.FootbridgeSpan, bridgeArt.transform, $"Footbridge_Span_{i}",
                new Vector3(spanXs[i], 4.5f, 0f), Quaternion.identity, Vector3.one,
                !hasColliders, paletteIdx: 9, microVal: 0.98f + (i % 2) * 0.04f, grimeMult: 0.65f, winSeed: 0);
        }
        return 1;
    }

    private static int SwapOverhang(
        Dictionary<string, Transform> byName, Transform sliceRoot,
        string targetName, Vector3 fallbackPos, float w, float l,
        bool is1896, Vector3 faceDir, int paletteIdx, SlicePrefabs prefabs)
    {
        GameObject prefab = is1896 ? prefabs.Balcony1896 : prefabs.Scaffold2026;
        if (prefab == null) return 0;

        Transform target = FindTarget(byName, targetName);
        Vector3 pos = target != null ? target.position : fallbackPos;
        bool hasColliders = target != null && target.GetComponentsInChildren<Collider>(true).Length > 0;
        if (target != null)
            HideGreyboxVisualsOnly(target);

        GameObject art = new GameObject($"Art_{targetName}");
        art.transform.SetParent(sliceRoot, false);

        float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;
        Quaternion rot = Quaternion.LookRotation(faceDir, Vector3.up) * Quaternion.Euler(0f, frontBias, 0f);
        float spanLen = Mathf.Max(w, l);
        int bays = Mathf.Max(1, Mathf.RoundToInt(spanLen / 4.0f));
        float bayW = spanLen / bays;
        Vector3 bayScale = new Vector3(bayW / 4.0f, 1.0f, 1.0f);
        Vector3 tangent = Vector3.Cross(Vector3.up, faceDir).normalized;

        for (int i = 0; i < bays; i++)
        {
            float off = -spanLen * 0.5f + bayW * 0.5f + i * bayW;
            // Seat floor deck flush at pos.y - 0.38m so walkable surface matches +4.0/+4.5m!
            Vector3 bayPos = new Vector3(pos.x, pos.y - 0.38f, pos.z) + tangent * off;
            SpawnStaticFbxVisual(prefab, art.transform, $"Bay_{i}", bayPos, rot, bayScale,
                !hasColliders, paletteIdx, 1.0f, 0.8f, 0);
        }
        return 1;
    }

    private static int SwapSingleProp(
        Dictionary<string, Transform> byName, Transform sliceRoot,
        string targetName, Vector3 fallbackPos, float fallbackRotY,
        GameObject prefab, int paletteIdx, float microVal)
    {
        if (prefab == null) return 0;

        Transform target = FindTarget(byName, targetName);
        Vector3 pos = target != null ? new Vector3(target.position.x, target.position.y, target.position.z) : fallbackPos;
        Quaternion rot = target != null ? Quaternion.Euler(0f, target.eulerAngles.y, 0f) : Quaternion.Euler(0f, fallbackRotY, 0f);
        bool hasColliders = target != null && target.GetComponentsInChildren<Collider>(true).Length > 0;
        if (target != null)
            HideGreyboxVisualsOnly(target);

        SpawnStaticFbxVisual(prefab, sliceRoot, $"Art_{targetName}", pos, rot, Vector3.one,
            !hasColliders, paletteIdx, microVal, 1.0f, 0);
        return 1;
    }

    private static GameObject SpawnStaticFbxVisual(
        GameObject fbxPrefab, Transform parent, string name,
        Vector3 pos, Quaternion rot, Vector3 scale, bool keepColliders,
        int paletteIdx, float microVal, float grimeMult, int winSeed)
    {
        if (fbxPrefab == null) return null;
        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(fbxPrefab);
        inst.name = name;
        inst.transform.SetParent(parent, false);
        inst.transform.position = pos;
        inst.transform.rotation = rot;
        inst.transform.localScale = scale;

        if (!keepColliders)
        {
            foreach (Collider col in inst.GetComponentsInChildren<Collider>(true))
                col.enabled = false;
        }

        StampEnvRsuv(inst, paletteIdx, microVal, grimeMult, winSeed);
        return inst;
    }

    private static void HideGreyboxVisualsOnly(Transform shellRoot)
    {
        // Prefab-safe visual swap: never DestroyImmediate inside a Prefab instance; disable only visual renderers!
        Transform vis = shellRoot.Find("Visual");
        if (vis != null)
        {
            foreach (MeshRenderer mr in vis.GetComponentsInChildren<MeshRenderer>(true))
            {
                mr.enabled = false;
                mr.shadowCastingMode = ShadowCastingMode.Off;
                GameObjectUtility.SetStaticEditorFlags(mr.gameObject, 0);
            }
            return;
        }

        // Fallback if shell has renderer directly on root/children without a "Visual" wrapper
        foreach (MeshRenderer mr in shellRoot.GetComponentsInChildren<MeshRenderer>(true))
        {
            mr.enabled = false;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            GameObjectUtility.SetStaticEditorFlags(mr.gameObject, 0);
        }
    }

    // =========================================================================
    // 4. Floating Band-2 Manila Signage Quads (Exact T_Atlas_Signage_BC UVs!)
    // =========================================================================
    private static int PlaceVerticalSliceSignage(Scene scene, SliceMaterials mats)
    {
        GameObject sliceRoot = GameObject.Find(VerticalSliceRootName);
        if (sliceRoot == null) return 0;

        GameObject signRoot = new GameObject("VerticalSlice_Signage");
        signRoot.transform.SetParent(sliceRoot.transform, false);

        // Exact normalized UV rects from bake_branch_trims.py ([0,4]x[0,4] -> /4.0)
        // 1. IMPRENTA on West 1896 Imprenta building facing Mid Crossing (+X)
        CreateSignQuad(signRoot.transform, "Sign_IMPRENTA_Mid",
            new Vector3(-14.55f, 3.25f, -10.5f), Quaternion.Euler(0f, -90f, 0f),
            new Vector2(3.10f, 1.15f), new Rect(0.020f, 0.740f, 0.465f, 0.240f), mats.Signage);

        // 2. KARINDERYA on East 2026 Karinderya building facing Mid Crossing (-X)
        CreateSignQuad(signRoot.transform, "Sign_KARINDERYA_Mid",
            new Vector3(14.55f, 3.25f, -10.5f), Quaternion.Euler(0f, 90f, 0f),
            new Vector2(3.10f, 1.15f), new Rect(0.515f, 0.740f, 0.465f, 0.240f), mats.Signage);

        // 3. ESCOLTA 1896 Street Plaque on North-West Mid corner facing South (-Z, directly visible in Shot 1!)
        CreateSignQuad(signRoot.transform, "Sign_ESCOLTA1896_NW",
            new Vector3(-18.5f, 3.25f, 7.55f), Quaternion.identity,
            new Vector2(2.20f, 1.10f), new Rect(0.625f, 0.260f, 0.355f, 0.205f), mats.Signage);

        // 4. QUIAPO UNDERPASS plaque on North-East Mid corner facing South (-Z, directly visible in Shot 1!)
        CreateSignQuad(signRoot.transform, "Sign_QUIAPO_UNDERPASS_NE",
            new Vector3(18.5f, 3.25f, 7.55f), Quaternion.identity,
            new Vector2(2.85f, 1.05f), new Rect(0.020f, 0.260f, 0.580f, 0.205f), mats.Signage);

        // 5. LRT-1 CARRIEDO STATION high Band-2 canopy banner over East Footbridge & Avenida (+5.8m)
        CreateSignQuad(signRoot.transform, "Sign_LRT1_CARRIEDO_Mid",
            new Vector3(24.0f, 5.75f, -3.40f), Quaternion.identity,
            new Vector2(5.40f, 1.22f), new Rect(0.020f, 0.495f, 0.960f, 0.215f), mats.Signage);

        CreateSignQuad(signRoot.transform, "Sign_LRT1_CARRIEDO_Avenida",
            new Vector3(68.2f, 5.45f, -10.0f), Quaternion.Euler(0f, 90f, 0f),
            new Vector2(5.60f, 1.25f), new Rect(0.020f, 0.495f, 0.960f, 0.215f), mats.Signage);

        return 6;
    }

    private static void CreateSignQuad(
        Transform parent, string name, Vector3 pos, Quaternion rot,
        Vector2 size, Rect uvRect, Material mat)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.rotation = rot;

        Mesh mesh = BuildCroppedQuadMesh(name + "_Mesh", size.x, size.y, uvRect);
        MeshFilter mf = go.AddComponent<MeshFilter>();
        mf.sharedMesh = mesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = ShadowCastingMode.Off;
    }

    private static void CreateGlowWindowQuad(
        Transform parent, string name, Vector3 pos, Quaternion rot,
        Vector2 size, Material winMat, int winSeed)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.rotation = rot;

        Mesh mesh = BuildCroppedQuadMesh(name + "_Mesh", size.x, size.y, new Rect(0f, 0f, 1f, 1f));
        MeshFilter mf = go.AddComponent<MeshFilter>();
        mf.sharedMesh = mesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = winMat;
        mr.shadowCastingMode = ShadowCastingMode.Off;
        StampEnvRsuv(go, 0, 1.0f, 1.0f, winSeed);
    }

    private static Mesh BuildCroppedQuadMesh(string meshName, float w, float h, Rect uv)
    {
        float hw = w * 0.5f;
        float hh = h * 0.5f;
        var m = new Mesh { name = meshName };
        m.vertices = new[]
        {
            new Vector3(-hw, -hh, 0f),
            new Vector3( hw, -hh, 0f),
            new Vector3( hw,  hh, 0f),
            new Vector3(-hw,  hh, 0f)
        };
        m.normals = new[] { -Vector3.forward, -Vector3.forward, -Vector3.forward, -Vector3.forward };
        m.tangents = new[] { new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1) };
        m.uv = new[]
        {
            new Vector2(uv.xMin, uv.yMin),
            new Vector2(uv.xMax, uv.yMin),
            new Vector2(uv.xMax, uv.yMax),
            new Vector2(uv.xMin, uv.yMax)
        };
        m.uv2 = new[]
        {
            new Vector2(0.05f, 0.05f),
            new Vector2(0.95f, 0.05f),
            new Vector2(0.95f, 0.95f),
            new Vector2(0.05f, 0.95f)
        };
        m.triangles = new[] { 0, 2, 1, 0, 3, 2 };
        m.RecalculateBounds();
        PersistProceduralMesh(m);
        return m;
    }

    // =========================================================================
    // 5. Soft Additive Dusk Sunbeams & Baked Mid-Boss Sodium Practicals
    // =========================================================================
    private static int PlaceDuskLightShafts(Scene scene, SliceMaterials mats)
    {
        GameObject sliceRoot = GameObject.Find(VerticalSliceRootName);
        if (sliceRoot == null || mats.LightShaft == null) return 0;

        GameObject shaftRoot = new GameObject("VerticalSlice_DuskLightShafts");
        shaftRoot.transform.SetParent(sliceRoot.transform, false);

        // Aligned EXACTLY to Sun_ManilaDusk ray direction Euler(32, 232, 0) = (-0.668, -0.530, -0.522)
        Vector3 sunRayDir = new Vector3(-0.668f, -0.530f, -0.522f).normalized;
        Quaternion beamRot = Quaternion.FromToRotation(Vector3.down, sunRayDir);

        Vector3[] origins =
        {
            new Vector3(-6.0f, 5.2f, -1.5f),
            new Vector3( 2.0f, 5.2f, -0.5f),
            new Vector3(10.0f, 5.2f,  1.0f),
            new Vector3( 0.0f, 2.2f,  0.5f),  // Slicing diagonally into Mid-Boss Cistern Oculus!
            new Vector3( 3.0f, 2.0f,  2.0f),  // Secondary Cistern Oculus beam
            new Vector3(64.5f, 6.2f, -14.0f)  // East LRT Pier golden dusk shaft
        };
        Vector2[] sizes =
        {
            new Vector2(3.6f, 8.2f),
            new Vector2(4.0f, 8.6f),
            new Vector2(3.4f, 8.0f),
            new Vector2(4.4f, 7.2f),
            new Vector2(3.4f, 6.8f),
            new Vector2(3.8f, 9.2f)
        };

        for (int i = 0; i < origins.Length; i++)
        {
            // Crossed 2-card tapered sunbeam (8 tris total, zero depth copy!)
            GameObject go = new GameObject($"DuskSunbeam_{i:00}");
            go.transform.SetParent(shaftRoot.transform, false);
            go.transform.position = origins[i];
            go.transform.rotation = beamRot;

            Mesh mesh = BuildCrossedShaftMesh($"ShaftMesh_{i}", sizes[i].x, sizes[i].y);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mats.LightShaft;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
        }
        return origins.Length;
    }

    private static Mesh BuildCrossedShaftMesh(string name, float width, float length)
    {
        float topW = width * 0.35f;
        float botW = width * 0.65f;
        var m = new Mesh { name = name };
        // Two crossed tapered quads hanging along local -Y from 0 down to -length
        m.vertices = new[]
        {
            // Card A (XY plane)
            new Vector3(-botW, -length, 0f), new Vector3(botW, -length, 0f),
            new Vector3( topW,  0f,     0f), new Vector3(-topW, 0f,    0f),
            // Card B (ZY plane)
            new Vector3(0f, -length, -botW), new Vector3(0f, -length, botW),
            new Vector3(0f,  0f,      topW), new Vector3(0f,  0f,    -topW)
        };
        m.normals = new[]
        {
            Vector3.forward, Vector3.forward, Vector3.forward, Vector3.forward,
            Vector3.right,   Vector3.right,   Vector3.right,   Vector3.right
        };
        m.uv = new[]
        {
            new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1),
            new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1)
        };
        m.triangles = new[] { 0, 2, 1, 0, 3, 2, 4, 6, 5, 4, 7, 6 };
        m.RecalculateBounds();
        PersistProceduralMesh(m);
        return m;
    }

    private static int PlaceMidBossBakedPracticals(Scene scene)
    {
        GameObject sliceRoot = GameObject.Find(VerticalSliceRootName);
        if (sliceRoot == null) return 0;

        GameObject lightRoot = new GameObject("VerticalSlice_BakedPracticals");
        lightRoot.transform.SetParent(sliceRoot.transform, false);

        // 4 Baked-only warm Manila sodium-vapor lights inside Mid-Boss Cistern (0 runtime cost!)
        Vector3[] sodiumPos =
        {
            new Vector3(-7.5f, -0.8f, -7.5f),
            new Vector3( 7.5f, -0.8f, -7.5f),
            new Vector3(-7.5f, -0.8f,  7.5f),
            new Vector3( 7.5f, -0.8f,  7.5f)
        };
        for (int i = 0; i < sodiumPos.Length; i++)
        {
            CreateBakedPointLight(lightRoot.transform, $"Baked_PitSodium_{i}", sodiumPos[i], Hex("#FFAC4B"), 8.0f, 14.0f);
        }

        // 2 Subtle cool indigo skylight bounce fills inside Pit arches (prevents dark corners)
        CreateBakedPointLight(lightRoot.transform, "Baked_PitCoolFill_W", new Vector3(-11.0f, -1.2f, 0f), Hex("#6C82B0"), 3.2f, 15.0f);
        CreateBakedPointLight(lightRoot.transform, "Baked_PitCoolFill_E", new Vector3( 11.0f, -1.2f, 0f), Hex("#6C82B0"), 3.2f, 15.0f);

        // 2 Warm shopfront practical spills at Imprenta & Karinderya arches
        CreateBakedPointLight(lightRoot.transform, "Baked_ImprentaLamp", new Vector3(-14.2f, 2.7f, -14.0f), Hex("#FFB866"), 5.5f, 10.0f);
        CreateBakedPointLight(lightRoot.transform, "Baked_KarinderyaLamp", new Vector3(14.2f, 2.7f, -14.0f), Hex("#FFB866"), 5.5f, 10.0f);

        return 8;
    }

    private static void CreateBakedPointLight(Transform parent, string name, Vector3 pos, Color col, float intensity, float range)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        Light l = go.AddComponent<Light>();
        l.type = LightType.Point;
        l.lightmapBakeType = LightmapBakeType.Baked;
        l.color = col;
        l.intensity = intensity;
        l.range = range;
        l.shadows = LightShadows.Soft;
    }

    // =========================================================================
    // 6. Hero Readability Stand-Ins (C02_Jumong Darkest + C12_Domeng Brightest)
    // =========================================================================
    private static int EnsureHeroReadabilityStandIns(Scene scene)
    {
        GameObject sliceRoot = GameObject.Find(VerticalSliceRootName);
        if (sliceRoot == null) return 0;

        GameObject standRoot = new GameObject("VerticalSlice_HeroReadability");
        standRoot.transform.SetParent(sliceRoot.transform, false);

        GameObject c02 = AssetDatabase.LoadAssetAtPath<GameObject>($"{CharModelDir}/C02_Jumong.fbx");
        GameObject c12 = AssetDatabase.LoadAssetAtPath<GameObject>($"{CharModelDir}/C12_Domeng.fbx");

        int placed = 0;
        // Pair 1: Sunlit West-Mid pavement (x = -5.2 / -2.6, z = -10.5), angled toward Shot 6 (+Z) for clean front & rim readability
        placed += SpawnHeroStandIn(c02, standRoot.transform, "QA_Sunlit_C02_Enemy", new Vector3(-5.2f, 0.0f, -10.5f),  25f, HeroTeamRimPreset.EnemyCrimson, 1.0f);
        placed += SpawnHeroStandIn(c12, standRoot.transform, "QA_Sunlit_C12_Ally",  new Vector3(-2.6f, 0.0f, -10.5f),  10f, HeroTeamRimPreset.AllyCyan, 0.45f);
        // Pair 2: Shadowed East-Mid strip under Footbridge/Karinderya shadow (x = +4.6 / +7.2, z = -8.5)
        placed += SpawnHeroStandIn(c02, standRoot.transform, "QA_Shadow_C02_Enemy", new Vector3( 4.6f, 0.0f,  -8.5f), -15f, HeroTeamRimPreset.EnemyCrimson, 1.0f);
        placed += SpawnHeroStandIn(c12, standRoot.transform, "QA_Shadow_C12_Ally",  new Vector3( 7.2f, 0.0f,  -8.5f), -30f, HeroTeamRimPreset.AllyCyan, 0.45f);
        return placed;
    }

    private static int SpawnHeroStandIn(
        GameObject heroFbx, Transform parent, string name,
        Vector3 pos, float rotY, HeroTeamRimPreset rimPreset, float rimScale)
    {
        if (heroFbx == null) return 0;
        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(heroFbx);
        inst.name = name;
        inst.transform.SetParent(parent, false);
        inst.transform.position = pos;
        inst.transform.rotation = Quaternion.Euler(0f, rotY, 0f);
        inst.transform.localScale = Vector3.one;

        var rsuv = inst.GetComponent<RendererUserValueAuthoring>();
        if (rsuv == null) rsuv = inst.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetHeroState(rimPreset, rimScale, 0f, 0f);
        return 1;
    }

    // =========================================================================
    // 7. LightingSettings, Static Flags, APV, ProbeAdjustmentVolumes & Probes
    // =========================================================================
    private static LightingSettings ConfigureLightingSettingsAsset(Scene scene)
    {
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(LightingAssetPath);
        if (ls == null)
        {
            ls = new LightingSettings { name = "BRANCH_BakedLighting" };
            AssetDatabase.CreateAsset(ls, LightingAssetPath);
        }

        ls.bakedGI = true;
        ls.realtimeGI = false;
        ls.lightmapper = LightingSettings.Lightmapper.ProgressiveGPU;
        ls.mixedBakeMode = MixedLightingMode.Shadowmask;
        ls.lightmapResolution = 12.0f;
        ls.lightmapPadding = 4;
        ls.lightmapMaxSize = 2048;
        ls.directionalityMode = LightmapsMode.NonDirectional;
        ls.ao = true;
        ls.aoMaxDistance = 1.6f;
        ls.aoExponentDirect = 0.5f;
        ls.aoExponentIndirect = 1.0f;
        ls.directSampleCount = 32;
        ls.indirectSampleCount = 128;
        ls.environmentSampleCount = 128;

        EditorUtility.SetDirty(ls);
        Lightmapping.lightingSettings = ls;
        return ls;
    }

    private static int MarkSceneStaticFlags(Scene scene)
    {
        // ContributeGI + OccluderStatic + OccludeeStatic (NO BatchingStatic -> keeps GRD + Mesh LOD optimal!)
        const StaticEditorFlags archFlags =
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.OccludeeStatic;

        int marked = 0;
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (MeshRenderer mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr == null || !mr.enabled) continue;
                GameObject go = mr.gameObject;
                if (IsDynamicOrVfxObject(go))
                {
                    GameObjectUtility.SetStaticEditorFlags(go, 0);
                    continue;
                }

                GameObjectUtility.SetStaticEditorFlags(go, archFlags);
                marked++;
            }
        }
        return marked;
    }

    private static bool IsDynamicOrVfxObject(GameObject go)
    {
        string n = go.name;
        string p = go.transform.parent != null ? go.transform.parent.name : string.Empty;

        // Static hero vehicles (SM_Hero_Tranvia / SM_Hero_Jeepney) MUST stay static GI casters!
        if (n.IndexOf("Tranvia", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Jeepney", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            return false;
        }

        if (n.IndexOf("DeadlockHero", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.StartsWith("QA_", StringComparison.OrdinalIgnoreCase) ||
            n.IndexOf("Player", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Shutter", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Veil", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Sunbeam", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Zipline", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Train", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("Breakable", StringComparison.OrdinalIgnoreCase) >= 0 ||
            p.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
            p.IndexOf("HeroReadability", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            return true;
        }

        MeshRenderer mr = go.GetComponent<MeshRenderer>();
        if (mr != null && mr.sharedMaterial != null && mr.sharedMaterial.shader != null)
        {
            string shName = mr.sharedMaterial.shader.name;
            if (shName.Contains("VFX/") || shName.Contains("LightShaft") || shName.Contains("StylizedHero"))
                return true;
        }
        return false;
    }

    private static Mesh s_ProcMeshRoot;

    private static void ResetProceduralMeshContainer()
    {
        if (AssetDatabase.LoadAssetAtPath<Mesh>(ProcMeshAssetPath) != null)
            AssetDatabase.DeleteAsset(ProcMeshAssetPath);
        s_ProcMeshRoot = null;
    }

    private static void PersistProceduralMesh(Mesh mesh)
    {
        if (s_ProcMeshRoot == null)
        {
            s_ProcMeshRoot = mesh;
            AssetDatabase.CreateAsset(mesh, ProcMeshAssetPath);
        }
        else
        {
            AssetDatabase.AddObjectToAsset(mesh, ProcMeshAssetPath);
        }
    }

    private static void ConfigureProbeVolumesAndReflections(Scene scene)
    {
        DestroySceneRootByName(scene, VerticalSliceLightingRootName);
        GameObject probeRoot = new GameObject(VerticalSliceLightingRootName);
        SceneManager.MoveGameObjectToScene(probeRoot, scene);

        // 1. Adaptive Probe Volume covering full 172x208m BRANCH arena (-7.5m .. +14.5m)
        GameObject apvGo = new GameObject("APV_BRANCH_Arena");
        apvGo.transform.SetParent(probeRoot.transform, false);
        apvGo.transform.position = new Vector3(0f, 3.5f, 0f);
        ProbeVolume apv = apvGo.AddComponent<ProbeVolume>();
        apv.mode = ProbeVolume.Mode.Local;
        apv.size = new Vector3(184f, 22f, 218f);
        apv.minRendererVolumeSize = 0.25f;

        // 2. ProbeAdjustmentVolume strata dividers (-3.5m / 0m / +4.5m leak prevention)
        CreateProbeDivider(probeRoot.transform, "PAV_Divider_Underground_Street",
            new Vector3(0f, -0.35f, 0f), new Vector3(176f, 0.35f, 210f), ProbeAdjustmentVolume.Mode.InvalidateProbes);
        CreateProbeDivider(probeRoot.transform, "PAV_Divider_Street_Rooftops",
            new Vector3(0f, 4.15f, 0f), new Vector3(176f, 0.30f, 210f), ProbeAdjustmentVolume.Mode.InvalidateProbes);
        CreateProbeDivider(probeRoot.transform, "PAV_MidBoss_Cistern_VirtualOffset",
            new Vector3(0f, -2.0f, 0f), new Vector3(24f, 3.0f, 24f), ProbeAdjustmentVolume.Mode.OverrideVirtualOffsetSettings);

        // 3. Sparse LightProbeGroup (~48 probes for URP_Android_Low LegacyLightProbes GLES 3.0 tier!)
        GameObject lpgGo = new GameObject("LightProbeGroup_LowTier_Sparse");
        lpgGo.transform.SetParent(probeRoot.transform, false);
        LightProbeGroup lpg = lpgGo.AddComponent<LightProbeGroup>();
        var probes = new List<Vector3>(48);
        float[] xs = { -62f, -32f, -12f, 0f, 12f, 32f, 62f };
        float[] zs = { -50f, -18f, 0f, 18f, 50f };
        foreach (float x in xs)
        {
            foreach (float z in zs)
            {
                probes.Add(new Vector3(x, 1.0f, z)); // Street hero height
            }
        }
        // Rooftop (+5.2m) & Mid-Boss Cistern (-2.3m) probes
        probes.Add(new Vector3(-22f, 5.2f, -16f));
        probes.Add(new Vector3( 22f, 5.2f, -16f));
        probes.Add(new Vector3(  0f, 5.6f,   0f));
        probes.Add(new Vector3(-22f, 5.2f,  16f));
        probes.Add(new Vector3( 22f, 5.2f,  16f));
        probes.Add(new Vector3( -6f, -2.3f, -6f));
        probes.Add(new Vector3(  6f, -2.3f, -6f));
        probes.Add(new Vector3(  0f, -2.3f,  0f));
        probes.Add(new Vector3( -6f, -2.3f,  6f));
        probes.Add(new Vector3(  6f, -2.3f,  6f));
        probes.Add(new Vector3( 70f, -2.3f, -16f));
        probes.Add(new Vector3(-70f, -2.3f,  16f));
        lpg.probePositions = probes.ToArray();

        // 4. Two Baked ReflectionProbes (128x128, Box Projection ON)
        CreateBakedReflectionProbe(probeRoot.transform, "ReflProbe_MidCrossing",
            new Vector3(0f, 2.5f, 0f), new Vector3(64f, 12f, 56f));
        CreateBakedReflectionProbe(probeRoot.transform, "ReflProbe_MidBossCistern",
            new Vector3(0f, -1.8f, 0f), new Vector3(24f, 4.2f, 24f));
    }

    private static void CreateProbeDivider(Transform parent, string name, Vector3 pos, Vector3 size, ProbeAdjustmentVolume.Mode mode)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        ProbeAdjustmentVolume pav = go.AddComponent<ProbeAdjustmentVolume>();
        pav.shape = ProbeAdjustmentVolume.Shape.Box;
        pav.size = size;
        pav.mode = mode;
    }

    private static void CreateBakedReflectionProbe(Transform parent, string name, Vector3 pos, Vector3 size)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        ReflectionProbe rp = go.AddComponent<ReflectionProbe>();
        rp.mode = ReflectionProbeMode.Baked;
        rp.resolution = 128;
        rp.boxProjection = true;
        rp.size = size;
        rp.hdr = true;
    }

    // =========================================================================
    // 8. Six Named 20:9 Inspection Cameras & Render Utility
    // =========================================================================
    private static List<Camera> ConfigureSixInspectionCameras(Scene scene)
    {
        DestroySceneRootByName(scene, VerticalSliceCamRootName);
        GameObject camRoot = new GameObject(VerticalSliceCamRootName);
        SceneManager.MoveGameObjectToScene(camRoot, scene);

        var cams = new List<Camera>(6)
        {
            CreateShotCam(camRoot.transform, "Cam_Shot1_MidCrossing",
                new Vector3(0.0f, 2.6f, -24.5f), new Vector3(0.0f, 2.2f, 0.0f), 56f),
            CreateShotCam(camRoot.transform, "Cam_Shot2_Escolta1896_Tranvia",
                new Vector3(-55.5f, 2.0f, -20.5f), new Vector3(-63.5f, 1.3f, -10.0f), 52f),
            CreateShotCam(camRoot.transform, "Cam_Shot3_Avenida2026_Jeepney",
                new Vector3(52.5f, 2.0f, -20.5f), new Vector3(61.5f, 1.5f, -10.0f), 52f),
            CreateShotCam(camRoot.transform, "Cam_Shot4_Footbridge_Skyline",
                new Vector3(-18.5f, 6.2f, -17.0f), new Vector3(6.0f, 5.2f, 2.0f), 58f),
            CreateShotCam(camRoot.transform, "Cam_Shot5_MidBoss_Cistern",
                new Vector3(-8.5f, -1.6f, -9.5f), new Vector3(0.0f, -2.3f, 0.0f), 58f),
            CreateShotCam(camRoot.transform, "Cam_Shot6_HeroReadability_C02_C12",
                new Vector3(1.0f, 1.75f, 1.5f), new Vector3(1.0f, 0.95f, -9.5f), 46f)
        };
        return cams;
    }

    private static Camera CreateShotCam(Transform parent, string name, Vector3 pos, Vector3 lookAt, float fov)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.LookAt(lookAt, Vector3.up);

        Camera cam = go.AddComponent<Camera>();
        cam.fieldOfView = fov;
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 240.0f;
        cam.allowHDR = true;
        cam.allowMSAA = false;
        cam.enabled = false; // Enabled on demand when capturing so Player_DeadlockHero MainCamera stays primary!

        UniversalAdditionalCameraData uacd = cam.GetUniversalAdditionalCameraData();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None;
        return cam;
    }

    private static string RenderCamera20by9(Camera cam, string outPngPath, int width, int height)
    {
        RenderTexture rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        rt.Create();

        RenderTexture prevTarget = cam.targetTexture;
        RenderTexture prevActive = RenderTexture.active;
        bool prevEnabled = cam.enabled;

        cam.enabled = true;
        cam.aspect = (float)width / height;
        cam.targetTexture = rt;
        // Mandatory GRD warmup pass after lightmap bake so opaque instance buffers are resident on Shot 1!
        cam.Render();
        cam.Render();

        RenderTexture.active = rt;
        Texture2D tex = new Texture2D(width, height, TextureFormat.RGB24, false, false);
        tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
        tex.Apply();

        byte[] png = tex.EncodeToPNG();
        File.WriteAllBytes(outPngPath, png);

        // Compute quick Rec.709 grayscale luma distribution stats for readability audit
        Color32[] pixels = tex.GetPixels32();
        double sumLuma = 0.0;
        double minLuma = 1.0;
        double maxLuma = 0.0;
        int blackCrushed = 0;
        for (int i = 0; i < pixels.Length; i += 4)
        {
            double l = (0.2126 * pixels[i].r + 0.7152 * pixels[i].g + 0.0722 * pixels[i].b) / 255.0;
            sumLuma += l;
            if (l < minLuma) minLuma = l;
            if (l > maxLuma) maxLuma = l;
            if (l < 0.08) blackCrushed++;
        }
        int samples = (pixels.Length + 3) / 4;
        double meanLuma = samples > 0 ? sumLuma / samples : 0.0;
        double crushedPct = samples > 0 ? (100.0 * blackCrushed / samples) : 0.0;

        cam.targetTexture = prevTarget;
        cam.enabled = prevEnabled;
        RenderTexture.active = prevActive;
        UnityEngine.Object.DestroyImmediate(tex);
        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);

        return $"meanLuma={meanLuma * 100.0:F1}% range=[{minLuma * 100.0:F1}..{maxLuma * 100.0:F1}%] crushed<8%={crushedPct:F2}%";
    }

    // =========================================================================
    // Helpers
    // =========================================================================
    private static void StampEnvRsuv(GameObject go, int paletteIdx, float microVal, float grimeMult, int winSeed)
    {
        var rsuv = go.GetComponent<RendererUserValueAuthoring>();
        if (rsuv == null) rsuv = go.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetEnvironmentValues(paletteIdx, microVal, grimeMult, winSeed, 1.0f, 0.0f);
    }

    private static void RefreshAllRsuvAuthoring(Scene scene)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (var rsuv in root.GetComponentsInChildren<RendererUserValueAuthoring>(true))
            {
                rsuv.RefreshRendererCache();
                rsuv.Apply();
            }
        }
    }

    private static Transform FindTarget(Dictionary<string, Transform> byName, string exactName)
    {
        if (byName.TryGetValue(exactName, out Transform found))
            return found;

        foreach (var kvp in byName)
        {
            if (kvp.Key.IndexOf(exactName, StringComparison.OrdinalIgnoreCase) >= 0)
                return kvp.Value;
        }
        return null;
    }

    private static void DestroySceneRootByName(Scene scene, string rootName)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            if (string.Equals(root.name, rootName, StringComparison.Ordinal))
                UnityEngine.Object.DestroyImmediate(root);
        }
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
            throw new InvalidOperationException($"Required shader not found: '{shaderName}'.");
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
