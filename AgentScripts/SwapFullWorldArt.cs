// Run via:
//   unity command script run --file AgentScripts/SwapFullWorldArt.cs --entry BranchFullWorldSwap.ApplyAll --project-path "C:\Users\Jnorlynne\My project (2)"
//   unity command script run --file AgentScripts/SwapFullWorldArt.cs --entry BranchFullWorldSwap.CaptureFinal8Shots --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Branch.Rendering;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

public static class BranchFullWorldSwap
{
    private const string SourceRootRel = "SourceArt/BRANCH";
    private const string LayoutJsonRel = "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec.json";
    private const string MasterScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string LightingAssetPath = "Assets/_Project/Settings/BRANCH_BakedLighting.lighting";

    private const string DestLandmarksDir = "Assets/_Project/Maps/BRANCH/Landmarks";
    private const string DestKitDir = "Assets/_Project/Maps/BRANCH/ModularKit";
    private const string DestEnvDir = "Assets/_Project/Maps/BRANCH/Environment";
    private const string DestTexFoliageDir = "Assets/_Project/Maps/BRANCH/Textures/Foliage";
    private const string DestTexVistaDir = "Assets/_Project/Maps/BRANCH/Textures/Vista";
    private const string DestMatDir = "Assets/_Project/Maps/BRANCH/Materials";
    private const string CharModelDir = "Assets/_Project/Characters/Models";

    private const string ProcMeshAssetPath = DestKitDir + "/BRANCH_FullWorld_ProceduralMeshes.asset";
    private const string FullWorldRootName = "BRANCH_FullWorld_Art";
    private const string OldVerticalSliceRootName = "BRANCH_VerticalSlice_Art";
    private const string FinalCamRootName = "BRANCH_Final8_Cameras";
    private const string OcclusionRootName = "BRANCH_Umbra_OcclusionArea";
    private const string LightingProbeRootName = "BRANCH_BakedLighting_Probes";

    private sealed class FullWorldMats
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
        public Material Foliage;
        public Material Vista;
    }

    private sealed class FullWorldPrefabs
    {
        // Wave 1B Vertical Slice Kit (10)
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

        // Wave 3A Landmarks (5)
        public GameObject ChurchTower;
        public GameObject CarriedoStation;
        public GameObject LrtPassbyTrain;
        public GameObject MidBossOculus;
        public GameObject PatronCore;

        // Wave 3A Modular Kit & Props (10)
        public GameObject RoofTerracotta4m;
        public GameObject RoofGI4m;
        public GameObject ShutterRolap3p5m;
        public GameObject CloisterPier2p4m;
        public GameObject StairModular4m;
        public GameObject SariSariBooth;
        public GameObject TeleporterBooth;
        public GameObject SodaCrateStack;
        public GameObject PalayokBreakable;
        public GameObject ZiplinePylon;

        // Wave 3A Environment (4)
        public GameObject FoliageMango;
        public GameObject FoliagePalm;
        public GameObject FoliageBougainvillea;
        public GameObject VistaRing;

        // Wave 3B Micro-Ambiance Props (3 optional)
        public GameObject StreetLamp1896;
        public GameObject StreetLamp2026;
        public GameObject CapizLanternString;

        public float FrontSign = 1.0f;
    }

    private static Mesh s_ProcMeshRoot;
    private static int s_LayerDefault;
    private static int s_LayerSmallProps;
    private static int s_LayerDecals;
    private static int s_LayerFoliage;

    public static string ApplyAll()
    {
        var sb = new StringBuilder();
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        // 1. Ensure SmallProps / Decals / Foliage layers exist in TagManager.asset for BranchSceneBootstrap LayerCullDistances!
        EnsureBranchLayers();

        EnsureFolder(DestLandmarksDir);
        EnsureFolder(DestKitDir);
        EnsureFolder(DestEnvDir);
        EnsureFolder(DestTexFoliageDir);
        EnsureFolder(DestTexVistaDir);
        EnsureFolder(DestMatDir);

        // 2. Copy Wave 3A textures + 19 Wave 3A FBXs + 3 Wave 3B micro-ambiance FBXs
        int copiedTex = CopyWave3Textures(projectRoot, sb);
        int copiedFbx = CopyWave3Fbxs(projectRoot, sb);

        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // 3. Load Wave 2 materials & build new M_BRANCH_Foliage + M_BRANCH_Vista
        FullWorldMats mats = LoadAndCreateMaterials();
        AssetDatabase.SaveAssets();

        // 4. Remap all newly imported FBXs (keeping generateMeshLods=true, maximumMeshLod=2!)
        int remapped = RemapAllWave3Fbxs(mats, sb);
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        FullWorldPrefabs prefabs = LoadAllPrefabs();

        // 5. Parse BRANCH v2.0 JSON & open Map_BRANCH_Master.unity
        string jsonFull = Path.Combine(projectRoot, LayoutJsonRel);
        if (!File.Exists(jsonFull))
            throw new FileNotFoundException($"Layout spec not found: {jsonFull}");
        JObject spec = JObject.Parse(File.ReadAllText(jsonFull));

        if (!File.Exists(Path.Combine(projectRoot, MasterScenePath)))
            throw new FileNotFoundException($"Master scene not found: {MasterScenePath}");

        Scene scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

        // Remove superseded partial VerticalSlice root + any previous FullWorld root (100% idempotent!)
        DestroySceneRootByName(scene, OldVerticalSliceRootName);
        DestroySceneRootByName(scene, FullWorldRootName);
        ResetProceduralMeshContainer();

        GameObject fullRoot = new GameObject(FullWorldRootName);
        SceneManager.MoveGameObjectToScene(fullRoot, scene);

        // Index scene transforms by exact name
        var byName = IndexSceneTransforms(scene);

        // Upgrade ground / street / underpass / base courtyard slab materials cleanly
        int groundUpgraded = UpgradeSceneGroundAndBaseSlabs(scene, mats);

        // A. Swap ALL 20 Buildings (1896 West w/ Terracotta roofs, 2026 East w/ GI roofs, preserving shutter corridors!)
        int bldgsSwapped = SwapAll20Buildings(spec, byName, fullRoot.transform, prefabs, mats);

        // B. Swap ALL 5 Skywalk Decks + ALL 16 Overhangs/Catwalks
        int skywalksSwapped = SwapAllSkywalksAndOverhangs(spec, byName, fullRoot.transform, prefabs);

        // C. Swap ALL 5 Landmarks (Baroque Church Tower, Carriedo Station, +9.5m LRT Train, Mid-Boss Oculus, Twin Patrons)
        var eventPulseList = new List<RendererUserValueAuthoring>();
        int landmarksSwapped = SwapAll5Landmarks(spec, byName, fullRoot.transform, prefabs, eventPulseList);

        // D. Swap ALL 8 Destructible Shutters (SM_Shutter_Rolap_3p5m re-bound to BranchDestructibleShutter!)
        int shuttersSwapped = SwapAll8DestructibleShutters(scene, prefabs);

        // E. Swap ALL 20 Cover Blocks (4 Vehicles, 4 Piers, 6 Waist/Crates, 2 Mid Islands, 4 Pit Pillars)
        int coversSwapped = SwapAll20CoverBlocks(spec, byName, fullRoot.transform, prefabs);

        // F. Dress Exterior Stairs (SM_Stair_Modular_4m visual-only over PlayerClip ramps!)
        int stairsDressed = DressExteriorStairs(spec, byName, fullRoot.transform, prefabs);

        // G. Swap ALL 10 Lane/Secret/Main Shops + 2 Outer Teleporters + Zipline Pylons
        int shopsSwapped = SwapAllShopsAndTeleporters(spec, byName, fullRoot.transform, prefabs);
        int pylonsPlaced = PlaceZiplinePylons(fullRoot.transform, prefabs);

        // H. Swap ALL 48 Breakables (Palayok West / SodaCrateStack East on SmallProps layer, ShadowCastingMode.Off!)
        int breakablesSwapped = SwapAll48Breakables(spec, byName, fullRoot.transform, prefabs);

        // I. Place Wave 3B Micro-Ambiance Pack (StreetLamp_1896/2026 + CapizLanternString)
        int ambiancePlaced = PlaceManilaAmbianceProps(fullRoot.transform, prefabs);

        // J. Place Zero-Overdraw Foliage (Mango, PalmCluster, BougainvilleaWall on Foliage layer!) + 360 Vista Ring!
        int foliagePlaced = PlaceZeroOverdrawFoliage(fullRoot.transform, prefabs);
        int vistaPlaced = PlaceVistaRing(fullRoot.transform, prefabs);

        // K. Band-2 Signage (Decals layer), Dusk Sunbeam LightShafts, Baked Practicals & Hero Readability Stand-Ins
        int signsPlaced = PlaceFullWorldSignage(fullRoot.transform, mats);
        int shaftsPlaced = PlaceDuskLightShafts(fullRoot.transform, mats);
        int lightsPlaced = PlaceBakedPracticals(fullRoot.transform);
        int standInsPlaced = EnsureHeroReadabilityStandIns(fullRoot.transform);

        // Wire LRT Event Train pulse targets (Oculus + Carriedo Station + Patrons)
        WireLrtEventPulseTargets(scene, eventPulseList);

        // L. Strict Android Render & Occlusion Discipline (#39 Catch #1!)
        ConfigureUmbraOcclusionArea(scene);
        ConfigureLightingSettingsAndProbes(scene);
        var renderAudit = EnforceAndroidStaticShadowAndLayerDiscipline(scene);

        // 8 Showcase Cameras + Main Camera farClipPlane (so 215m VistaRing never clips from Base!)
        ConfigureFinal8Cameras(scene);
        ConfigureMainCameraFarClip(scene);

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        AssetDatabase.SaveAssets();

        sb.AppendLine("BranchFullWorldSwap.ApplyAll complete:");
        sb.AppendLine($"- Wave 3 textures copied: {copiedTex}/2 | FBXs copied: {copiedFbx} | FBXs remapped: {remapped}");
        sb.AppendLine($"- Layers registered: SmallProps={s_LayerSmallProps}, Decals={s_LayerDecals}, Foliage={s_LayerFoliage}");
        sb.AppendLine($"- Ground/base slabs upgraded: {groundUpgraded}");
        sb.AppendLine($"- 20 Buildings swapped: {bldgsSwapped} | Skywalks+Overhangs: {skywalksSwapped} | 5 Landmarks: {landmarksSwapped}");
        sb.AppendLine($"- 8 Destructible Shutters re-bound: {shuttersSwapped} | 20 Covers: {coversSwapped} | Stairs: {stairsDressed}");
        sb.AppendLine($"- Shops+Teleporters: {shopsSwapped} | Zipline Pylons: {pylonsPlaced} | 48 Breakables: {breakablesSwapped}");
        sb.AppendLine($"- Ambiance (Lamps/Lanterns): {ambiancePlaced} | Foliage: {foliagePlaced} | VistaRing: {vistaPlaced}");
        sb.AppendLine($"- Signage: {signsPlaced} | Sunbeams: {shaftsPlaced} | Baked Lights: {lightsPlaced} | QA Stand-ins: {standInsPlaced}");
        sb.AppendLine($"- Android Render Discipline: {renderAudit}");
        sb.AppendLine($"- Scene saved: {MasterScenePath}");

        Debug.Log(sb.ToString());
        return sb.ToString();
    }

    public static string CaptureFinal8Shots()
    {
        var sb = new StringBuilder();
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        Scene scene = EditorSceneManager.GetActiveScene();
        if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
            scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

        List<Camera> cams = ConfigureFinal8Cameras(scene);
        RefreshAllRsuvAuthoring(scene);
        VolumeManager.instance.Update(null, ~0);

        // Park LRT pass-by train right over Carriedo Station (X=+78, Y=+9.5, Z=-16) for Shot 2 beauty framing!
        BranchLrtEventTrain lrt = UnityEngine.Object.FindAnyObjectByType<BranchLrtEventTrain>();
        if (lrt != null && lrt.trainTransform != null)
        {
            lrt.trainTransform.position = new Vector3(78f, 9.5f, -16f);
            lrt.trainTransform.rotation = Quaternion.identity;
        }

        // Locate BranchMobileHudOverlay so Shot 8 composites the real 20:9 Mobile HUD via ScreenSpaceCamera!
        BranchMobileHudOverlay hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        if (hud != null)
        {
            hud.BuildHudIfNeeded();
            Texture minimapTex = AssetDatabase.LoadAssetAtPath<Texture>("Assets/_Project/Maps/BRANCH/Textures/UI/T_BRANCH_Minimap_Rendered.png");
            if (minimapTex != null)
                hud.SetMinimapTexture(minimapTex);
            hud.SetZoneCallout("Sangang-Daan (Mid)");
        }

        string outDir = Path.Combine(projectRoot, "Screenshots", "FinalShowcase");
        Directory.CreateDirectory(outDir);

        sb.AppendLine($"BranchFullWorldSwap.CaptureFinal8Shots complete (lightmaps={LightmapSettings.lightmaps.Length}):");
        foreach (Camera cam in cams)
        {
            if (cam == null) continue;
            bool includeHud = cam.name.IndexOf("MobileHUD", StringComparison.OrdinalIgnoreCase) >= 0;
            string pngPath = Path.Combine(outDir, cam.name + ".png");
            string stats = RenderCamera20by9(cam, pngPath, 1080, 486, includeHud ? hud : null);
            sb.AppendLine($"- {cam.name}: {pngPath} | {stats}");
        }

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);

        Debug.Log(sb.ToString());
        return sb.ToString();
    }

    // =========================================================================
    // 1. Layers (SmallProps, Decals, Foliage)
    // =========================================================================
    private static void EnsureBranchLayers()
    {
        UnityEngine.Object[] tagAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
        if (tagAssets != null && tagAssets.Length > 0)
        {
            var so = new SerializedObject(tagAssets[0]);
            SerializedProperty layersProp = so.FindProperty("layers");
            EnsureLayerSlot(layersProp, "SmallProps", 8);
            EnsureLayerSlot(layersProp, "Decals", 9);
            EnsureLayerSlot(layersProp, "Foliage", 10);
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        s_LayerDefault = 0;
        s_LayerSmallProps = LayerMask.NameToLayer("SmallProps");
        s_LayerDecals = LayerMask.NameToLayer("Decals");
        s_LayerFoliage = LayerMask.NameToLayer("Foliage");
        if (s_LayerSmallProps < 0) s_LayerSmallProps = 0;
        if (s_LayerDecals < 0) s_LayerDecals = 0;
        if (s_LayerFoliage < 0) s_LayerFoliage = 0;
    }

    private static void EnsureLayerSlot(SerializedProperty layersProp, string layerName, int preferredSlot)
    {
        if (layersProp == null) return;
        for (int i = 0; i < layersProp.arraySize; i++)
        {
            if (string.Equals(layersProp.GetArrayElementAtIndex(i).stringValue, layerName, StringComparison.Ordinal))
                return;
        }

        if (preferredSlot < layersProp.arraySize && string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(preferredSlot).stringValue))
        {
            layersProp.GetArrayElementAtIndex(preferredSlot).stringValue = layerName;
            return;
        }

        for (int i = 8; i < layersProp.arraySize; i++)
        {
            if (string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(i).stringValue))
            {
                layersProp.GetArrayElementAtIndex(i).stringValue = layerName;
                return;
            }
        }
    }

    // =========================================================================
    // 2. Copy Wave 3A/3B Textures & FBXs
    // =========================================================================
    private static int CopyWave3Textures(string projectRoot, StringBuilder sb)
    {
        int count = 0;
        string srcDir = Path.Combine(projectRoot, SourceRootRel, "Textures");
        count += CopyOptionalFile(Path.Combine(srcDir, "T_Foliage_Manila_BC.png"), Path.Combine(projectRoot, DestTexFoliageDir, "T_Foliage_Manila_BC.png"), sb);
        count += CopyOptionalFile(Path.Combine(srcDir, "T_Vista_Skyline_BC.png"), Path.Combine(projectRoot, DestTexVistaDir, "T_Vista_Skyline_BC.png"), sb);
        return count;
    }

    private static int CopyWave3Fbxs(string projectRoot, StringBuilder sb)
    {
        int count = 0;
        string expDir = Path.Combine(projectRoot, SourceRootRel, "Export");

        string[] landmarks =
        {
            "SM_Landmark_BaroqueChurch_Tower.fbx",
            "SM_Landmark_LRT1_CarriedoStation.fbx",
            "SM_Landmark_LRT1_PassbyTrain.fbx",
            "SM_Landmark_MidBoss_Oculus.fbx",
            "SM_Landmark_PatronCore.fbx"
        };
        foreach (string f in landmarks)
            count += CopyOptionalFile(Path.Combine(expDir, "Landmarks", f), Path.Combine(projectRoot, DestLandmarksDir, f), sb);

        string[] kit =
        {
            "SM_1896_RoofTerracotta_4m.fbx",
            "SM_2026_RoofGI_4m.fbx",
            "SM_Shutter_Rolap_3p5m.fbx",
            "SM_Cloister_Pier_2p4m.fbx",
            "SM_Stair_Modular_4m.fbx",
            "SM_Shop_SariSariBooth.fbx",
            "SM_Teleporter_TurnstileBooth.fbx",
            "SM_Prop_SodaCrateStack.fbx",
            "SM_Prop_PalayokBreakable.fbx",
            "SM_Zipline_Pylon.fbx",
            // Wave 3B micro-ambiance props (optional graceful copy!)
            "SM_Prop_StreetLamp_1896.fbx",
            "SM_Prop_StreetLamp_2026.fbx",
            "SM_Prop_CapizLanternString.fbx"
        };
        foreach (string f in kit)
            count += CopyOptionalFile(Path.Combine(expDir, "Kit", f), Path.Combine(projectRoot, DestKitDir, f), sb);

        string[] env =
        {
            "SM_Foliage_ManilaMango.fbx",
            "SM_Foliage_PalmCluster.fbx",
            "SM_Foliage_BougainvilleaWall.fbx",
            "SM_BRANCH_VistaRing.fbx"
        };
        foreach (string f in env)
            count += CopyOptionalFile(Path.Combine(expDir, "Environment", f), Path.Combine(projectRoot, DestEnvDir, f), sb);

        return count;
    }

    private static int CopyOptionalFile(string src, string dest, StringBuilder sb)
    {
        if (!File.Exists(src))
        {
            sb.AppendLine($"[INFO] Optional source not present (skipped): {Path.GetFileName(src)}");
            return 0;
        }
        Directory.CreateDirectory(Path.GetDirectoryName(dest) ?? ".");
        if (File.Exists(dest))
        {
            var s = new FileInfo(src);
            var d = new FileInfo(dest);
            if (s.Length == d.Length && s.LastWriteTimeUtc == d.LastWriteTimeUtc)
                return 1;
        }
        File.Copy(src, dest, true);
        File.SetLastWriteTimeUtc(dest, File.GetLastWriteTimeUtc(src));
        return 1;
    }

    // =========================================================================
    // 3. Materials & FBX Remapping
    // =========================================================================
    private static FullWorldMats LoadAndCreateMaterials()
    {
        Shader shEnv = RequireShader("BRANCH/Env/StylizedLit");
        Shader shFoliage = RequireShader("BRANCH/Env/Foliage");

        var m = new FullWorldMats
        {
            Trim1896     = RequireMat($"{DestMatDir}/M_BRANCH_Trim1896.mat"),
            Trim2026     = RequireMat($"{DestMatDir}/M_BRANCH_Trim2026.mat"),
            StreetProps  = RequireMat($"{DestMatDir}/M_BRANCH_StreetProps.mat"),
            TileCobble   = RequireMat($"{DestMatDir}/M_BRANCH_TileCobble.mat"),
            TileStucco   = RequireMat($"{DestMatDir}/M_BRANCH_TileStucco.mat"),
            TileConcrete = RequireMat($"{DestMatDir}/M_BRANCH_TileConcrete.mat"),
            TileRoofGI   = RequireMat($"{DestMatDir}/M_BRANCH_TileRoofGI.mat"),
            Signage      = RequireMat($"{DestMatDir}/M_BRANCH_Signage.mat"),
            Window1896   = RequireMat($"{DestMatDir}/M_BRANCH_Window1896.mat"),
            Window2026   = RequireMat($"{DestMatDir}/M_BRANCH_Window2026.mat"),
            LightShaft   = RequireMat($"{DestMatDir}/M_BRANCH_LightShaft_Dusk.mat")
        };

        // Create/update M_BRANCH_Foliage (Zero-overdraw opaque spherized canopy + Contract A foliage VColor R/G/B/A!)
        Texture2D texFoliage = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexFoliageDir}/T_Foliage_Manila_BC.png");
        m.Foliage = CreateOrUpdateMaterial($"{DestMatDir}/M_BRANCH_Foliage.mat", shFoliage);
        m.Foliage.SetTexture("_BaseMap", texFoliage);
        m.Foliage.SetColor("_BaseColor", Color.white);
        m.Foliage.SetColor("_CrownTint", Hex("#FFE2A8"));
        m.Foliage.SetColor("_ShadowFloorColor", Hex("#3E564A"));
        m.Foliage.SetFloat("_ShadowFloorStrength", 0.36f);
        m.Foliage.SetFloat("_AOFloor", 0.50f);
        m.Foliage.SetFloat("_CrownLift", 0.28f);
        m.Foliage.SetFloat("_WindSpeed", 1.8f);
        m.Foliage.SetFloat("_WindAmplitude", 0.045f);
        m.Foliage.SetFloat("_Cull", 2.0f);
        m.Foliage.DisableKeyword("_ALPHATEST_ON");
        EditorUtility.SetDirty(m.Foliage);

        // Create/update M_BRANCH_Vista (Aerial perspective dusk horizon melt via VColor R=_GrimeColor #B58E8C!)
        Texture2D texVista = AssetDatabase.LoadAssetAtPath<Texture2D>($"{DestTexVistaDir}/T_Vista_Skyline_BC.png");
        m.Vista = CreateOrUpdateMaterial($"{DestMatDir}/M_BRANCH_Vista.mat", shEnv);
        m.Vista.SetTexture("_BaseMap", texVista);
        m.Vista.SetColor("_BaseColor", Color.white);
        m.Vista.SetColor("_ZoneTintColor", Color.white);
        m.Vista.SetColor("_GrimeColor", Hex("#B58E8C")); // Dusk fog horizon melt along bottom R=1!
        m.Vista.SetColor("_EdgeColor", Hex("#FAD99E"));  // Subtle golden horizon rim
        m.Vista.SetColor("_ShadowFloorColor", Hex("#5E618C"));
        m.Vista.SetFloat("_TintStrength", 0.0f);
        m.Vista.SetFloat("_GrimeStrength", 0.55f);
        m.Vista.SetFloat("_EdgeLift", 0.16f);
        m.Vista.SetFloat("_AOFloor", 0.72f);
        m.Vista.SetFloat("_ShadowFloorStrength", 0.42f);
        m.Vista.SetFloat("_MacroNoiseStrength", 0.0f);
        m.Vista.SetFloat("_Smoothness", 0.08f);
        m.Vista.SetFloat("_SpecIntensity", 0.12f);
        m.Vista.DisableKeyword("_NORMALMAP");
        m.Vista.DisableKeyword("_ALPHATEST_ON");
        EditorUtility.SetDirty(m.Vista);

        return m;
    }

    private static int RemapAllWave3Fbxs(FullWorldMats mats, StringBuilder sb)
    {
        var remapTable = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase)
        {
            // Landmarks
            { $"{DestLandmarksDir}/SM_Landmark_BaroqueChurch_Tower.fbx", mats.Trim1896 },
            { $"{DestLandmarksDir}/SM_Landmark_LRT1_CarriedoStation.fbx", mats.Trim2026 },
            { $"{DestLandmarksDir}/SM_Landmark_LRT1_PassbyTrain.fbx", mats.Trim2026 },
            { $"{DestLandmarksDir}/SM_Landmark_MidBoss_Oculus.fbx", mats.Trim2026 },
            { $"{DestLandmarksDir}/SM_Landmark_PatronCore.fbx", mats.Trim1896 },
            // Kit & Props
            { $"{DestKitDir}/SM_1896_RoofTerracotta_4m.fbx", mats.Trim1896 },
            { $"{DestKitDir}/SM_2026_RoofGI_4m.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Shutter_Rolap_3p5m.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Cloister_Pier_2p4m.fbx", mats.Trim1896 },
            { $"{DestKitDir}/SM_Stair_Modular_4m.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Shop_SariSariBooth.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Teleporter_TurnstileBooth.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Prop_SodaCrateStack.fbx", mats.StreetProps },
            { $"{DestKitDir}/SM_Prop_PalayokBreakable.fbx", mats.Trim1896 },
            { $"{DestKitDir}/SM_Zipline_Pylon.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Prop_StreetLamp_1896.fbx", mats.Trim1896 },
            { $"{DestKitDir}/SM_Prop_StreetLamp_2026.fbx", mats.Trim2026 },
            { $"{DestKitDir}/SM_Prop_CapizLanternString.fbx", mats.Trim1896 },
            // Environment
            { $"{DestEnvDir}/SM_Foliage_ManilaMango.fbx", mats.Foliage },
            { $"{DestEnvDir}/SM_Foliage_PalmCluster.fbx", mats.Foliage },
            { $"{DestEnvDir}/SM_Foliage_BougainvilleaWall.fbx", mats.Foliage },
            { $"{DestEnvDir}/SM_BRANCH_VistaRing.fbx", mats.Vista }
        };

        int count = 0;
        foreach (var kvp in remapTable)
        {
            ModelImporter imp = AssetImporter.GetAtPath(kvp.Key) as ModelImporter;
            if (imp == null) continue;

            // Preserve Contract A Hybrid Mesh LOD!
            imp.generateMeshLods = true;
            imp.maximumMeshLod = 2;
            if (imp.materialImportMode == ModelImporterMaterialImportMode.None)
            {
                imp.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                imp.SaveAndReimport();
            }

            var ids = new List<AssetImporter.SourceAssetIdentifier>();
            foreach (var ext in imp.GetExternalObjectMap())
            {
                if (ext.Key.type == typeof(Material))
                    ids.Add(ext.Key);
            }
            foreach (UnityEngine.Object sub in AssetDatabase.LoadAllAssetsAtPath(kvp.Key))
            {
                if (sub is Material embeddedMat)
                {
                    var id = new AssetImporter.SourceAssetIdentifier(embeddedMat);
                    if (!ids.Contains(id))
                        ids.Add(id);
                }
            }
            foreach (var id in ids)
                imp.AddRemap(id, kvp.Value);

            imp.SaveAndReimport();
            count++;
        }
        return count;
    }

    private static FullWorldPrefabs LoadAllPrefabs()
    {
        var p = new FullWorldPrefabs
        {
            Wall1896              = LoadGo($"{DestKitDir}/SM_1896_Wall_4m.fbx"),
            ArchShop1896          = LoadGo($"{DestKitDir}/SM_1896_ArchShop_4m.fbx"),
            Balcony1896           = LoadGo($"{DestKitDir}/SM_1896_Balcony_2p5m.fbx"),
            Shopfront2026         = LoadGo($"{DestKitDir}/SM_2026_Shopfront_4m.fbx"),
            LrtPier2026           = LoadGo($"{DestKitDir}/SM_2026_LRT_Pier.fbx"),
            Scaffold2026          = LoadGo($"{DestKitDir}/SM_2026_ScaffoldCatwalk_2p5m.fbx"),
            FootbridgeSpan        = LoadGo($"{DestKitDir}/SM_Mid_Footbridge_Span.fbx"),
            WaistBarrier          = LoadGo($"{DestKitDir}/SM_Cover_WaistBarrier.fbx"),
            HeroTranvia           = LoadGo($"{DestKitDir}/SM_Hero_Tranvia.fbx"),
            HeroJeepney           = LoadGo($"{DestKitDir}/SM_Hero_Jeepney.fbx"),

            ChurchTower           = LoadGo($"{DestLandmarksDir}/SM_Landmark_BaroqueChurch_Tower.fbx"),
            CarriedoStation       = LoadGo($"{DestLandmarksDir}/SM_Landmark_LRT1_CarriedoStation.fbx"),
            LrtPassbyTrain        = LoadGo($"{DestLandmarksDir}/SM_Landmark_LRT1_PassbyTrain.fbx"),
            MidBossOculus         = LoadGo($"{DestLandmarksDir}/SM_Landmark_MidBoss_Oculus.fbx"),
            PatronCore            = LoadGo($"{DestLandmarksDir}/SM_Landmark_PatronCore.fbx"),

            RoofTerracotta4m      = LoadGo($"{DestKitDir}/SM_1896_RoofTerracotta_4m.fbx"),
            RoofGI4m              = LoadGo($"{DestKitDir}/SM_2026_RoofGI_4m.fbx"),
            ShutterRolap3p5m      = LoadGo($"{DestKitDir}/SM_Shutter_Rolap_3p5m.fbx"),
            CloisterPier2p4m      = LoadGo($"{DestKitDir}/SM_Cloister_Pier_2p4m.fbx"),
            StairModular4m        = LoadGo($"{DestKitDir}/SM_Stair_Modular_4m.fbx"),
            SariSariBooth         = LoadGo($"{DestKitDir}/SM_Shop_SariSariBooth.fbx"),
            TeleporterBooth       = LoadGo($"{DestKitDir}/SM_Teleporter_TurnstileBooth.fbx"),
            SodaCrateStack        = LoadGo($"{DestKitDir}/SM_Prop_SodaCrateStack.fbx"),
            PalayokBreakable      = LoadGo($"{DestKitDir}/SM_Prop_PalayokBreakable.fbx"),
            ZiplinePylon          = LoadGo($"{DestKitDir}/SM_Zipline_Pylon.fbx"),

            FoliageMango          = LoadGo($"{DestEnvDir}/SM_Foliage_ManilaMango.fbx"),
            FoliagePalm           = LoadGo($"{DestEnvDir}/SM_Foliage_PalmCluster.fbx"),
            FoliageBougainvillea  = LoadGo($"{DestEnvDir}/SM_Foliage_BougainvilleaWall.fbx"),
            VistaRing             = LoadGo($"{DestEnvDir}/SM_BRANCH_VistaRing.fbx"),

            StreetLamp1896        = LoadGo($"{DestKitDir}/SM_Prop_StreetLamp_1896.fbx"),
            StreetLamp2026        = LoadGo($"{DestKitDir}/SM_Prop_StreetLamp_2026.fbx"),
            CapizLanternString    = LoadGo($"{DestKitDir}/SM_Prop_CapizLanternString.fbx")
        };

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
    // 4. Full-World Swaps Across 100% of BRANCH (172x208m)
    // =========================================================================
    private static int UpgradeSceneGroundAndBaseSlabs(Scene scene, FullWorldMats mats)
    {
        int count = 0;
        mats.TileCobble.SetTextureScale("_BaseMap", new Vector2(18f, 20f));
        EditorUtility.SetDirty(mats.TileCobble);

        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (MeshRenderer mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr == null || !mr.enabled) continue;
                Material sm = mr.sharedMaterial;
                if (sm == null) continue;

                string mName = sm.name;
                string gName = mr.gameObject.name;
                string pName = mr.transform.parent != null ? mr.transform.parent.name : string.Empty;

                if (mName.IndexOf("Greybox_Street", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    gName.IndexOf("StreetSlab", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    pName.IndexOf("Street", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileCobble;
                    count++;
                }
                else if (mName.IndexOf("Greybox_Underpass", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         pName.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         pName.IndexOf("Cistern", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         pName.IndexOf("MidBoss_Pit", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileConcrete;
                    count++;
                }
                else if (mName.IndexOf("Greybox_Roof", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mr.transform.position.x < 0f ? mats.TileStucco : mats.TileRoofGI;
                    count++;
                }
                else if (mName.IndexOf("Greybox_Cover", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mr.transform.position.x < 0f ? mats.TileStucco : mats.TileConcrete;
                    count++;
                }
                else if (mName.IndexOf("M_BRANCH_Env_West1896", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileStucco;
                    count++;
                }
                else if (mName.IndexOf("M_BRANCH_Env_East2026", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         mName.IndexOf("M_BRANCH_Env_MidFork", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         mName.IndexOf("M_BRANCH_Env_Underpass", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.sharedMaterial = mats.TileConcrete;
                    count++;
                }
            }
        }
        return count;
    }

    private static int SwapAll20Buildings(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot,
        FullWorldPrefabs prefabs, FullWorldMats mats)
    {
        GameObject bldgGroup = new GameObject("Art_All20_Buildings");
        bldgGroup.transform.SetParent(fullRoot, false);

        int swapped = 0;
        int idx = 0;
        foreach (JObject b in spec["buildings_rooftops"])
        {
            string bName = b["name"].Value<string>();
            float cx = b["x"].Value<float>();
            float cz = b["z"].Value<float>();
            float w = b["w"].Value<float>();
            float l = b["l"].Value<float>();
            float h = b["h"].Value<float>();
            bool is1896 = cx < 0f;
            bool hasShutterCorridor = bName.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0
                                   || bName.IndexOf("Karinderya", StringComparison.OrdinalIgnoreCase) >= 0;
            bool hasCenterZaguan = bName.IndexOf("Azotea", StringComparison.OrdinalIgnoreCase) >= 0
                                || bName.IndexOf("Concourse", StringComparison.OrdinalIgnoreCase) >= 0
                                || bName.IndexOf("MidGate", StringComparison.OrdinalIgnoreCase) >= 0
                                || bName.IndexOf("BaseFlank", StringComparison.OrdinalIgnoreCase) >= 0;
            bool hasDualZaguan = bName.IndexOf("EscoltaRow", StringComparison.OrdinalIgnoreCase) >= 0
                              || bName.IndexOf("AvenidaRow", StringComparison.OrdinalIgnoreCase) >= 0;

            Transform target = FindTarget(byName, bName);
            bool hasShellColliders = target != null && target.GetComponentsInChildren<Collider>(true).Length > 0;
            if (target != null)
                HideGreyboxVisualsOnly(target);

            Vector3 center = new Vector3(cx, 0f, cz);
            GameObject bArt = new GameObject($"Art_{bName}");
            bArt.transform.SetParent(bldgGroup.transform, false);
            bArt.transform.position = center;

            GameObject wallPrefab = is1896 ? prefabs.Wall1896 : prefabs.Shopfront2026;
            GameObject shopPrefab = is1896 ? prefabs.ArchShop1896 : prefabs.Shopfront2026;
            GameObject roofPrefab = is1896 ? prefabs.RoofTerracotta4m : prefabs.RoofGI4m;
            Material winMat = is1896 ? mats.Window1896 : mats.Window2026;
            float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;
            float yScale = h / 4.0f; // Supports both 4.0m standard & 4.5m Azotea/Concourse cleanly!
            float halfW = w * 0.5f;
            float halfL = l * 0.5f;

            int basePal = is1896 ? (1 + (idx % 4)) : (5 + (idx % 3));
            float baseMicro = 0.94f + (idx % 5) * 0.03f; // 0.94..1.06 (+/-12% safe!)
            int winSeed = (idx * 3 + 1) % 16;

            // 1. East & West perimeter faces (aligned 1:1 with BranchMapBuilder Shutter & Zaguan openings!)
            float winInset = is1896 ? 0.54f : 0.58f;
            var zSegments = new List<(float zOff, float bayLen, bool isPassage)>();
            if (hasDualZaguan && l >= 18f)
            {
                // Matches BranchMapBuilder Dual Zaguan breezeways at local Z = -6.0 and +6.0 (2+4+4+4+4+2 = 20m!)
                float endLen = Mathf.Max(1.5f, (l - 16.0f) * 0.5f);
                zSegments.Add((-halfL + endLen * 0.5f, endLen, false));
                zSegments.Add((-6.0f, 4.0f, true));
                zSegments.Add((-2.0f, 4.0f, false));
                zSegments.Add(( 2.0f, 4.0f, false));
                zSegments.Add(( 6.0f, 4.0f, true));
                zSegments.Add(( halfL - endLen * 0.5f, endLen, false));
            }
            else if (hasShutterCorridor || hasCenterZaguan)
            {
                // Matches BranchMapBuilder Center Shutter / Zaguan opening at local Z = 0.0 (4.0m centered archway!)
                float wingLen = Mathf.Max(2.0f, (l - 4.0f) * 0.5f);
                int wingBays = wingLen >= 5.5f ? 2 : 1;
                float subLen = wingLen / wingBays;
                for (int k = 0; k < wingBays; k++)
                    zSegments.Add((-halfL + subLen * (k + 0.5f), subLen, false));
                zSegments.Add((0.0f, 4.0f, true));
                for (int k = 0; k < wingBays; k++)
                    zSegments.Add((2.0f + subLen * (k + 0.5f), subLen, false));
            }
            else
            {
                int zBays = Mathf.Max(2, Mathf.RoundToInt(l / 4.0f));
                float zBayLen = l / zBays;
                for (int i = 0; i < zBays; i++)
                    zSegments.Add((-halfL + zBayLen * (i + 0.5f), zBayLen, false));
            }

            for (int i = 0; i < zSegments.Count; i++)
            {
                float zOff = zSegments[i].zOff;
                float segLen = zSegments[i].bayLen;
                bool isPassage = zSegments[i].isPassage;
                Vector3 zScale = new Vector3(segLen / 4.0f, yScale, 1.0f);
                int bayPal = is1896 ? (1 + ((basePal + i) % 4)) : (5 + ((basePal + i) % 3));
                float bayMicro = Mathf.Clamp(baseMicro + ((i % 2 == 0) ? 0.03f : -0.03f), 0.90f, 1.09f);

                // Passage bays strictly use open archway/shopfront bay (zero center pier obstructing tunnel!)
                GameObject bayPrefab = isPassage ? shopPrefab : ((segLen >= 3.2f && i % 2 == 1) ? shopPrefab : wallPrefab);

                SpawnArtFbx(bayPrefab, bArt.transform, $"EastBay_{i}",
                    center + new Vector3(halfW - 0.25f, 0f, zOff),
                    Quaternion.Euler(0f, 90f + frontBias, 0f),
                    zScale, !hasShellColliders, bayPal, bayMicro, 1.02f, (winSeed + i) % 16, s_LayerDefault);

                SpawnArtFbx(bayPrefab, bArt.transform, $"WestBay_{i}",
                    center + new Vector3(-halfW + 0.25f, 0f, zOff),
                    Quaternion.Euler(0f, -90f + frontBias, 0f),
                    zScale, !hasShellColliders, bayPal, bayMicro, 0.98f, (winSeed + i + 4) % 16, s_LayerDefault);

                // Glow window ONLY on solid non-passage bays so shutter corridors & zaguans stay 100% walk-through!
                if (!isPassage && segLen >= 2.6f)
                {
                    float laneFaceX = cx < 0f ? (cx + halfW - winInset) : (cx - halfW + winInset);
                    Quaternion laneFaceRot = cx < 0f ? Quaternion.Euler(0f, -90f, 0f) : Quaternion.Euler(0f, 90f, 0f);
                    CreateGlowWindowQuad(bArt.transform, $"Win_Side_{i}",
                        new Vector3(laneFaceX, 1.65f, cz + zOff), laneFaceRot,
                        new Vector2(Mathf.Min(2.35f, segLen * 0.62f), 2.20f), winMat, (winSeed + i * 3) % 16);
                }
            }

            // 2. North & South perimeter faces (along X width w)
            int xBays = Mathf.Max(2, Mathf.RoundToInt(w / 4.0f));
            float xBayLen = w / xBays;
            Vector3 xScale = new Vector3(xBayLen / 4.0f, yScale, 1.0f);

            for (int i = 0; i < xBays; i++)
            {
                float xOff = -halfW + xBayLen * 0.5f + i * xBayLen;
                bool isShopBay = (i == 1 || i == xBays - 2);
                int bayPal = is1896 ? (1 + ((basePal + i + 1) % 4)) : (5 + ((basePal + i + 1) % 3));
                float bayMicro = Mathf.Clamp(baseMicro + ((i % 2 == 0) ? -0.02f : 0.04f), 0.90f, 1.09f);

                SpawnArtFbx(isShopBay ? shopPrefab : wallPrefab, bArt.transform, $"NorthBay_{i}",
                    center + new Vector3(xOff, 0f, halfL - 0.25f),
                    Quaternion.Euler(0f, 0f + frontBias, 0f),
                    xScale, !hasShellColliders, bayPal, bayMicro, 1.0f, (winSeed + i + 2) % 16, s_LayerDefault);

                SpawnArtFbx(isShopBay ? shopPrefab : wallPrefab, bArt.transform, $"SouthBay_{i}",
                    center + new Vector3(xOff, 0f, -halfL + 0.25f),
                    Quaternion.Euler(0f, 180f + frontBias, 0f),
                    xScale, !hasShellColliders, bayPal, bayMicro, 1.02f, (winSeed + i + 6) % 16, s_LayerDefault);

                if (isShopBay)
                {
                    float zCross = cz < 0f ? (cz + halfL - winInset) : (cz - halfL + winInset);
                    Quaternion zRot = cz < 0f ? Quaternion.Euler(0f, 180f, 0f) : Quaternion.identity;
                    CreateGlowWindowQuad(bArt.transform, $"Win_NS_{i}",
                        new Vector3(cx + xOff, 1.65f, zCross), zRot,
                        new Vector2(Mathf.Min(2.15f, xBayLen * 0.62f), 2.20f), winMat, (winSeed + i * 5) % 16);
                }
            }

            // 3. Modular 4x4m Walkable Rooftop Deck (SM_1896_RoofTerracotta_4m West / SM_2026_RoofGI_4m East!)
            if (roofPrefab != null)
            {
                int rCols = Mathf.Max(2, Mathf.RoundToInt(w / 4.0f));
                int rRows = Mathf.Max(2, Mathf.RoundToInt(l / 4.0f));
                float tileW = (w - 0.45f) / rCols;
                float tileL = (l - 0.45f) / rRows;
                // Keep terracotta ridge gentle so rooftop deck stays flush with +4.0/+4.5m collider!
                Vector3 rScale = new Vector3(tileW / 4.0f, is1896 ? 0.42f : 0.90f, tileL / 4.0f);
                float roofY = h - (is1896 ? 0.16f : 0.22f);

                for (int r = 0; r < rRows; r++)
                {
                    for (int c = 0; c < rCols; c++)
                    {
                        float rx = -(w - 0.45f) * 0.5f + tileW * (c + 0.5f);
                        float rz = -(l - 0.45f) * 0.5f + tileL * (r + 0.5f);
                        // Low eave faces outward (-X west half, +X east half), high ridge meets at center!
                        Quaternion rRot = (c < rCols / 2)
                            ? Quaternion.Euler(0f, -90f + frontBias, 0f)
                            : Quaternion.Euler(0f,  90f + frontBias, 0f);
                        SpawnArtFbx(roofPrefab, bArt.transform, $"Roof_{r}_{c}",
                            center + new Vector3(rx, roofY, rz), rRot, rScale,
                            keepColliders: false, paletteIdx: is1896 ? 13 : 7,
                            microVal: 0.96f + ((r + c) % 3) * 0.03f, grimeMult: 0.25f, winSeed: 0, s_LayerDefault);
                    }
                }
            }

            // 4. Inner light-seal core (strictly split around Shutter Corridors & Single/Dual Zaguan breezeways!)
            Material coreMat = is1896 ? mats.TileStucco : mats.TileConcrete;
            if (hasDualZaguan && l >= 18f)
            {
                // Solid center pier between the two Z = -6 and Z = +6 Zaguan breezeways!
                CreateLightSealBox(bArt.transform, "LightSeal_MidPier", center + new Vector3(0f, (h - 0.35f) * 0.5f, 0f),
                    new Vector3(w - 1.45f, h - 0.35f, 7.6f), coreMat);
            }
            else if (hasShutterCorridor || hasCenterZaguan)
            {
                float wingL = (l - 4.4f) * 0.5f;
                if (wingL > 1.0f)
                {
                    CreateLightSealBox(bArt.transform, "LightSeal_S", center + new Vector3(0f, (h - 0.35f) * 0.5f, -(2.2f + wingL * 0.5f)),
                        new Vector3(w - 1.45f, h - 0.35f, wingL), coreMat);
                    CreateLightSealBox(bArt.transform, "LightSeal_N", center + new Vector3(0f, (h - 0.35f) * 0.5f, +(2.2f + wingL * 0.5f)),
                        new Vector3(w - 1.45f, h - 0.35f, wingL), coreMat);
                }
            }
            else
            {
                CreateLightSealBox(bArt.transform, "LightSeal_Core", center + new Vector3(0f, (h - 0.35f) * 0.5f, 0f),
                    new Vector3(w - 1.45f, h - 0.35f, l - 1.45f), coreMat);
            }

            swapped++;
            idx++;
        }

        return swapped;
    }

    private static int SwapAllSkywalksAndOverhangs(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_Skywalks_Overhangs");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;

        // 1. Mid Steel Footbridge + East/West Side Buff Overpasses
        if (prefabs.FootbridgeSpan != null)
        {
            Transform midTarget = FindTarget(byName, "Mid_Steel_Footbridge");
            if (midTarget != null) HideGreyboxVisualsOnly(midTarget);
            float[] midXs = { -30f, -18f, -6f, 6f, 18f, 30f };
            for (int i = 0; i < midXs.Length; i++)
            {
                SpawnArtFbx(prefabs.FootbridgeSpan, grp.transform, $"MidFootbridge_Span_{i}",
                    new Vector3(midXs[i], 4.5f, 0f), Quaternion.identity, Vector3.one,
                    keepColliders: false, paletteIdx: 9, microVal: 0.98f + (i % 2) * 0.04f, grimeMult: 0.65f, winSeed: 0, s_LayerDefault);
            }
            count++;

            foreach (string sideName in new[] { "Side_Buff_Overpass_W", "Side_Buff_Overpass_E" })
            {
                Transform st = FindTarget(byName, sideName);
                bool isW = sideName.EndsWith("_W");
                if (st != null) HideGreyboxVisualsOnly(st);
                float cx = isW ? -63f : 63f;
                for (int i = 0; i < 2; i++)
                {
                    float ox = cx + (i == 0 ? -6.5f : 6.5f);
                    SpawnArtFbx(prefabs.FootbridgeSpan, grp.transform, $"{sideName}_Span_{i}",
                        new Vector3(ox, 4.5f, 0f), Quaternion.identity, new Vector3(13.0f / 12.0f, 0.85f, 5.0f / 6.5f),
                        keepColliders: false, paletteIdx: isW ? 2 : 9, microVal: 1.0f, grimeMult: 0.60f, winSeed: 0, s_LayerDefault);
                }
                count++;
            }

            foreach (string juncName in new[] { "Skywalk_Junction_W", "Skywalk_Junction_E" })
            {
                Transform jt = FindTarget(byName, juncName);
                bool isW = juncName.EndsWith("_W");
                if (jt != null) HideGreyboxVisualsOnly(jt);
                SpawnArtFbx(prefabs.FootbridgeSpan, grp.transform, $"{juncName}_Span",
                    new Vector3(isW ? -44f : 44f, 4.5f, 0f), Quaternion.identity, new Vector3(1.0f, 0.78f, 4.0f / 6.5f),
                    keepColliders: false, paletteIdx: isW ? 2 : 9, microVal: 1.0f, grimeMult: 0.55f, winSeed: 0, s_LayerDefault);
                count++;
            }
        }

        // 2. All 16 Walkable Overhangs / Balconies / Scaffold Catwalks from JSON
        float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;
        foreach (JObject ov in spec["overhangs_catwalks"])
        {
            string oName = ov["name"].Value<string>();
            float ox = ov["x"].Value<float>();
            float oy = ov["y"].Value<float>();
            float oz = ov["z"].Value<float>();
            float ow = ov["w"].Value<float>();
            float ol = ov["l"].Value<float>();
            bool is1896 = ox < 0f;

            GameObject prefab = is1896 ? prefabs.Balcony1896 : prefabs.Scaffold2026;
            if (prefab == null) continue;

            Transform target = FindTarget(byName, oName);
            if (target != null) HideGreyboxVisualsOnly(target);

            Vector3 faceDir;
            if (ow < ol)
                faceDir = ox < 0f ? Vector3.right : Vector3.left;
            else
                faceDir = oz < 0f ? Vector3.forward : Vector3.back;

            Quaternion rot = Quaternion.LookRotation(faceDir, Vector3.up) * Quaternion.Euler(0f, frontBias, 0f);
            float spanLen = Mathf.Max(ow, ol);
            int bays = Mathf.Max(1, Mathf.RoundToInt(spanLen / 4.0f));
            float bayW = spanLen / bays;
            Vector3 bayScale = new Vector3(bayW / 4.0f, 1.0f, 1.0f);
            Vector3 tangent = Vector3.Cross(Vector3.up, faceDir).normalized;

            for (int i = 0; i < bays; i++)
            {
                float off = -spanLen * 0.5f + bayW * 0.5f + i * bayW;
                Vector3 bayPos = new Vector3(ox, oy - 0.38f, oz) + tangent * off;
                SpawnArtFbx(prefab, grp.transform, $"Art_{oName}_{i}", bayPos, rot, bayScale,
                    keepColliders: false, paletteIdx: is1896 ? 1 : 6, microVal: 1.0f, grimeMult: 0.75f, winSeed: 0, s_LayerDefault);
            }
            count++;
        }

        return count;
    }

    private static int SwapAll5Landmarks(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot,
        FullWorldPrefabs prefabs, List<RendererUserValueAuthoring> eventPulseList)
    {
        GameObject grp = new GameObject("Art_5_HeroLandmarks");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;

        // 1. West 1896 Baroque Church Bell Tower (-78, 0, +16)
        if (prefabs.ChurchTower != null)
        {
            Transform t = FindTarget(byName, "West_1896_Church_BellTower");
            if (t != null) HideGreyboxVisualsOnly(t);
            SpawnArtFbx(prefabs.ChurchTower, grp.transform, "Landmark_BaroqueChurch_Tower",
                new Vector3(-78.0f, 0.0f, 16.0f), Quaternion.Euler(0f, 90f, 0f), Vector3.one,
                keepColliders: false, paletteIdx: 1, microVal: 1.04f, grimeMult: 0.90f, winSeed: 0, s_LayerDefault);
            count++;
        }

        // 2. East 2026 LRT-1 Carriedo Station Canopy (X=+76, Y=0.0 grounded -> roof peak +8.15m cleanly below +9.5m train track!)
        if (prefabs.CarriedoStation != null)
        {
            Transform t = FindTarget(byName, "East_LRT1_Carriedo_Canopy");
            if (t != null) HideGreyboxVisualsOnly(t);

            float[] zs = { -23.0f, -9.0f };
            for (int i = 0; i < zs.Length; i++)
            {
                GameObject st = SpawnArtFbx(prefabs.CarriedoStation, grp.transform, $"Landmark_CarriedoStation_{i}",
                    new Vector3(76.0f, 0.0f, zs[i]), Quaternion.identity, new Vector3(1.0f, 1.55f, 1.0f),
                    keepColliders: false, paletteIdx: 5, microVal: 1.04f, grimeMult: 0.45f, winSeed: 0, s_LayerDefault);
                if (st != null)
                {
                    var rsuv = st.GetComponent<RendererUserValueAuthoring>();
                    if (rsuv != null) eventPulseList.Add(rsuv);
                }
            }
            count++;
        }

        // 3. Elevated +9.5m 3-Car Manila LRT-1 Pass-By Train wired directly to BranchLrtEventTrain.trainTransform!
        if (prefabs.LrtPassbyTrain != null)
        {
            BranchLrtEventTrain trainComp = UnityEngine.Object.FindAnyObjectByType<BranchLrtEventTrain>();
            if (trainComp != null)
            {
                if (trainComp.trainTransform != null)
                    HideGreyboxVisualsOnly(trainComp.trainTransform);

                Transform trainParent = trainComp.trainTransform != null ? trainComp.trainTransform : trainComp.transform;
                GameObject trainArt = (GameObject)PrefabUtility.InstantiatePrefab(prefabs.LrtPassbyTrain);
                trainArt.name = "SM_Landmark_LRT1_PassbyTrain_Visual";
                trainArt.transform.SetParent(trainParent, false);
                trainArt.transform.localPosition = Vector3.zero;
                trainArt.transform.localRotation = Quaternion.identity;
                trainArt.transform.localScale = Vector3.one;

                foreach (Collider c in trainArt.GetComponentsInChildren<Collider>(true))
                    c.enabled = false;
                ConfigureLightweightPropRenderers(trainArt, s_LayerDefault, castShadows: false, receiveLightProbesOnly: true);
                StampEnvRsuv(trainArt, 5, 1.06f, 0.1f, 2, 0.35f);

                // Park visibly above Carriedo Station in Edit mode (Play Mode Start() animates along spline!)
                trainParent.position = new Vector3(78f, 9.5f, -16f);
                trainParent.rotation = Quaternion.identity;
                count++;
            }
            else
            {
                GameObject fallback = SpawnArtFbx(prefabs.LrtPassbyTrain, grp.transform, "Landmark_LRT1_PassbyTrain",
                    new Vector3(78f, 9.5f, -16f), Quaternion.identity, Vector3.one,
                    keepColliders: false, paletteIdx: 5, microVal: 1.06f, grimeMult: 0.1f, winSeed: 2, s_LayerDefault);
                ConfigureLightweightPropRenderers(fallback, s_LayerDefault, castShadows: false, receiveLightProbesOnly: true);
                count++;
            }
        }

        // 4. Central 8x8m Mid-Boss Oculus Skylight Ring at (0, 0, 0)
        if (prefabs.MidBossOculus != null)
        {
            Transform oldOculus = FindTarget(byName, "MidBoss_Oculus_Parapet");
            if (oldOculus != null) HideGreyboxVisualsOnly(oldOculus);
            Transform oldRing = FindTarget(byName, "Oculus_Rim");
            if (oldRing != null) HideGreyboxVisualsOnly(oldRing);

            GameObject oc = SpawnArtFbx(prefabs.MidBossOculus, grp.transform, "Landmark_MidBoss_Oculus",
                new Vector3(0f, 0f, 0f), Quaternion.identity, Vector3.one,
                keepColliders: false, paletteIdx: 8, microVal: 1.02f, grimeMult: 0.70f, winSeed: 0, s_LayerDefault);
            if (oc != null)
            {
                var rsuv = oc.GetComponent<RendererUserValueAuthoring>();
                if (rsuv != null) eventPulseList.Add(rsuv);
            }
            count++;
        }

        // 5. Twin Base Patron Core Monuments (South Amber @ (0,0,-84) & North Sapphire @ (0,0,+84))
        if (prefabs.PatronCore != null)
        {
            SwapPatronCore(byName, grp.transform, "Amber_Patron", new Vector3(0f, 0f, -84f), 0f, 11, prefabs.PatronCore, eventPulseList);
            SwapPatronCore(byName, grp.transform, "Sapphire_Patron", new Vector3(0f, 0f, 84f), 180f, 12, prefabs.PatronCore, eventPulseList);
            count++;
        }

        return count;
    }

    private static void SwapPatronCore(
        Dictionary<string, Transform> byName, Transform parent, string targetName,
        Vector3 fallbackPos, float rotY, int teamPalIdx, GameObject patronPrefab,
        List<RendererUserValueAuthoring> eventPulseList)
    {
        Transform t = FindTarget(byName, targetName);
        Vector3 pos = t != null ? new Vector3(t.position.x, 0f, t.position.z) : fallbackPos;
        if (t != null) HideGreyboxVisualsOnly(t);

        GameObject pc = SpawnArtFbx(patronPrefab, parent, $"Landmark_{targetName}",
            pos, Quaternion.Euler(0f, rotY, 0f), Vector3.one,
            keepColliders: false, paletteIdx: teamPalIdx, microVal: 1.08f, grimeMult: 0.40f, winSeed: 0, s_LayerDefault);
        if (pc != null)
        {
            var rsuv = pc.GetComponent<RendererUserValueAuthoring>();
            if (rsuv != null)
            {
                rsuv.SetEnvironmentValues(teamPalIdx, 1.08f, 0.40f, 0, 1.4f, 0.75f);
                eventPulseList.Add(rsuv);
            }
        }
    }

    private static int SwapAll8DestructibleShutters(Scene scene, FullWorldPrefabs prefabs)
    {
        if (prefabs.ShutterRolap3p5m == null) return 0;

        int count = 0;
        BranchDestructibleShutter[] shutters = UnityEngine.Object.FindObjectsByType<BranchDestructibleShutter>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        foreach (BranchDestructibleShutter comp in shutters)
        {
            if (comp == null) continue;

            // Remove any prior swapped shutter art cleanly
            Transform oldArt = comp.transform.Find("Art_RolapShutter");
            if (oldArt != null) UnityEngine.Object.DestroyImmediate(oldArt.gameObject);

            // Disable greybox visual renderer(s), keeping locked blockingCollider intact!
            HideGreyboxVisualsOnly(comp.transform);

            GameObject art = (GameObject)PrefabUtility.InstantiatePrefab(prefabs.ShutterRolap3p5m);
            art.name = "Art_RolapShutter";
            art.transform.SetParent(comp.transform, false);
            art.transform.localPosition = Vector3.zero;
            // Shutter FBX is 3.5m along local X, 0.5m along local Z; scene shutter openings run along Z -> rotate 90 deg Y!
            art.transform.localRotation = Quaternion.Euler(0f, 90f, 0f);
            art.transform.localScale = Vector3.one;

            // Disable FBX UCX collider so shell's comp.blockingCollider remains authoritative!
            foreach (Collider c in art.GetComponentsInChildren<Collider>(true))
                c.enabled = false;

            MeshRenderer mr = art.GetComponentInChildren<MeshRenderer>(true);
            if (mr != null)
            {
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveGI = ReceiveGI.LightProbes;
                mr.scaleInLightmap = 0f;
            }
            GameObjectUtility.SetStaticEditorFlags(art, 0);
            foreach (Transform ch in art.GetComponentsInChildren<Transform>(true))
                GameObjectUtility.SetStaticEditorFlags(ch.gameObject, 0);

            // Re-bind BranchDestructibleShutter live references + RSUV!
            bool isWest = comp.transform.position.x < 0f;
            RendererUserValueAuthoring rsuv = comp.GetComponent<RendererUserValueAuthoring>();
            if (rsuv == null) rsuv = comp.gameObject.AddComponent<RendererUserValueAuthoring>();
            rsuv.RefreshRendererCache();
            rsuv.SetEnvironmentValues(isWest ? 4 : 7, 1.0f, 0.75f, 0, 1.0f, 0.0f);

            comp.shutterRenderer = mr;
            comp.intactVisualRoot = art;
            comp.rsuvAuthoring = rsuv;
            EditorUtility.SetDirty(comp);
            count++;
        }
        return count;
    }

    private static int SwapAll20CoverBlocks(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_All20_Covers");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;

        foreach (JObject cv in spec["cover_blocks"])
        {
            string cName = cv["name"].Value<string>();
            string cls = cv["cover_class"].Value<string>();
            float cx = cv["x"].Value<float>();
            float cy = cv["y"].Value<float>();
            float cz = cv["z"].Value<float>();
            float ch = cv["h"].Value<float>();
            float rotY = cv["rot_y"]?.Value<float>() ?? 0f;
            bool isWest = cx < 0f;

            GameObject prefab = null;
            Vector3 scale = Vector3.one;
            int pal = isWest ? 1 : 5;
            bool isSmall = false;

            if (cls == "vehicle_full")
            {
                prefab = isWest ? prefabs.HeroTranvia : prefabs.HeroJeepney;
            }
            else if (cls == "pillar_full")
            {
                prefab = isWest ? prefabs.CloisterPier2p4m : prefabs.LrtPier2026;
                pal = isWest ? 2 : 5;
            }
            else if (cls == "waist_chest")
            {
                bool useCrates = isWest && cName.IndexOf("Mid", StringComparison.OrdinalIgnoreCase) < 0;
                prefab = useCrates && prefabs.SodaCrateStack != null ? prefabs.SodaCrateStack : prefabs.WaistBarrier;
                if (useCrates) scale = new Vector3(1.55f, 1.0f, 1.08f);
                pal = isWest ? 3 : 8;
                isSmall = true;
            }
            else if (cls == "pit_pillar")
            {
                prefab = isWest ? prefabs.CloisterPier2p4m : prefabs.LrtPier2026;
                scale = new Vector3(2.0f / 2.4f, ch / 4.5f, 2.0f / 2.4f);
                pal = 10;
            }
            else
            {
                // full_blocker (Cover_Mid_Island) -> crisp chamfered WaistBarrier
                prefab = prefabs.WaistBarrier;
                pal = isWest ? 1 : 5;
            }

            if (prefab == null) continue;

            Transform t = FindTarget(byName, cName);
            Vector3 pos = t != null ? t.position : new Vector3(cx, cy, cz);
            Quaternion rot = t != null ? Quaternion.Euler(0f, t.eulerAngles.y, 0f) : Quaternion.Euler(0f, rotY, 0f);
            if (t != null) HideGreyboxVisualsOnly(t);

            GameObject art = SpawnArtFbx(prefab, grp.transform, $"Art_{cName}", pos, rot, scale,
                keepColliders: false, paletteIdx: pal, microVal: 1.0f, grimeMult: 1.0f, winSeed: 0,
                isSmall ? s_LayerSmallProps : s_LayerDefault);
            if (isSmall && art != null)
                ConfigureLightweightPropRenderers(art, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);

            count++;
        }

        // Extra East Avenue framing LRT piers (strictly curb-side outside roadway, anchors Shot 2!)
        if (prefabs.LrtPier2026 != null)
        {
            SpawnArtFbx(prefabs.LrtPier2026, grp.transform, "Art_EastLRT_CurbPier_S",
                new Vector3(68.5f, 0f, -18f), Quaternion.identity, Vector3.one, false, 5, 1.02f, 1.1f, 0, s_LayerDefault);
            SpawnArtFbx(prefabs.LrtPier2026, grp.transform, "Art_EastLRT_CurbPier_N",
                new Vector3(68.5f, 0f, 2f), Quaternion.identity, Vector3.one, false, 6, 0.97f, 1.1f, 0, s_LayerDefault);
        }
        return count;
    }

    private static int DressExteriorStairs(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot, FullWorldPrefabs prefabs)
    {
        if (prefabs.StairModular4m == null) return 0;
        GameObject grp = new GameObject("Art_ModularStairs");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;

        foreach (JObject st in spec["stairs_ramps"])
        {
            string sName = st["name"].Value<string>();
            JArray p0 = st["origin"] as JArray;
            JArray p1 = st["target"] as JArray;
            if (p0 == null || p1 == null) continue;
            float width = st["width"]?.Value<float>() ?? 3.5f;
            string kind = st["kind"]?.Value<string>() ?? "stair";

            // Leave wide 6-7m base ramps as smooth textured carriageway ramps (upgraded by UpgradeSceneGroundAndBaseSlabs)
            if (kind == "ramp" && width >= 5.5f) continue;

            Vector3 a = new Vector3(p0[0].Value<float>(), p0[1].Value<float>(), p0[2].Value<float>());
            Vector3 b = new Vector3(p1[0].Value<float>(), p1[1].Value<float>(), p1[2].Value<float>());
            // Ensure 'a' is the lower step and 'b' is the upper step
            if (a.y > b.y) { var tmp = a; a = b; b = tmp; }

            float rise = b.y - a.y;
            Vector3 horiz = new Vector3(b.x - a.x, 0f, b.z - a.z);
            float run = horiz.magnitude;
            if (rise < 0.8f || run < 1.5f) continue;

            Transform target = FindTarget(byName, sName);
            if (target != null) HideGreyboxVisualsOnly(target);

            Vector3 mid = new Vector3((a.x + b.x) * 0.5f, a.y, (a.z + b.z) * 0.5f);
            // SM_Stair_Modular_4m rises from front (FrontSign * +Z) to back (FrontSign * -Z) -> invariant to FBX axis sign!
            Quaternion rot = Quaternion.LookRotation(-prefabs.FrontSign * horiz.normalized, Vector3.up);
            Vector3 scale = new Vector3(width / 4.0f, rise / 2.0f, run / 4.0f);

            SpawnArtFbx(prefabs.StairModular4m, grp.transform, $"Art_{sName}", mid, rot, scale,
                keepColliders: false, paletteIdx: mid.x < 0f ? 2 : 5, microVal: 1.0f, grimeMult: 0.7f, winSeed: 0, s_LayerDefault);
            count++;
        }
        return count;
    }

    private static int SwapAllShopsAndTeleporters(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_Shops_Teleporters");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;
        float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;

        foreach (JObject mn in spec["macro_nodes"])
        {
            string mType = mn["type"].Value<string>();
            string mName = mn["name"].Value<string>();
            Vector3 pos = new Vector3(mn["x"].Value<float>(), mn["y"].Value<float>(), mn["z"].Value<float>());

            if (mType.Contains("Shop") && prefabs.SariSariBooth != null)
            {
                Transform t = FindTarget(byName, mName);
                if (t != null) HideGreyboxVisualsOnly(t);

                Quaternion rot;
                if (mType == "MainShop")
                    rot = Quaternion.Euler(0f, (pos.z < 0f ? 0f : 180f) + frontBias, 0f);
                else
                    rot = Quaternion.Euler(0f, (pos.x < 0f ? 90f : -90f) + frontBias, 0f);

                GameObject sh = SpawnArtFbx(prefabs.SariSariBooth, grp.transform, $"Art_{mName}", pos, rot, Vector3.one,
                    keepColliders: false, paletteIdx: pos.x < 0f ? 15 : 14, microVal: 1.04f, grimeMult: 0.65f, winSeed: 0, s_LayerSmallProps);
                ConfigureLightweightPropRenderers(sh, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);
                count++;
            }
            else if (mType == "Teleporter" && prefabs.TeleporterBooth != null)
            {
                Transform t = FindTarget(byName, mName);
                Quaternion rot = t != null ? t.rotation : Quaternion.Euler(0f, pos.x < 0f ? 90f : -90f, 0f);
                if (t != null) HideGreyboxVisualsOnly(t);

                SpawnArtFbx(prefabs.TeleporterBooth, grp.transform, $"Art_{mName}", pos, rot * Quaternion.Euler(0f, frontBias, 0f), Vector3.one,
                    keepColliders: false, paletteIdx: pos.x < 0f ? 2 : 5, microVal: 1.02f, grimeMult: 0.55f, winSeed: 0, s_LayerDefault);
                count++;
            }
        }
        return count;
    }

    private static int PlaceZiplinePylons(Transform fullRoot, FullWorldPrefabs prefabs)
    {
        if (prefabs.ZiplinePylon == null) return 0;
        GameObject grp = new GameObject("Art_ZiplinePylons");
        grp.transform.SetParent(fullRoot, false);

        // Anchor pylons strictly along outer curb edges clear of 12m street lanes
        Vector3[] positions =
        {
            new Vector3(-70.5f, 0f, -46f), new Vector3(-70.5f, 0f, 46f),
            new Vector3( 70.5f, 0f, -46f), new Vector3( 70.5f, 0f, 46f),
            new Vector3(-11.5f, 0f, -54f), new Vector3( 11.5f, 0f, 54f),
            new Vector3(-28.0f, 0f, -70f), new Vector3( 28.0f, 0f, 70f)
        };

        for (int i = 0; i < positions.Length; i++)
        {
            Quaternion rot = Quaternion.Euler(0f, positions[i].x < 0f ? 90f : -90f, 0f);
            GameObject py = SpawnArtFbx(prefabs.ZiplinePylon, grp.transform, $"ZiplinePylon_{i:00}",
                positions[i], rot, Vector3.one, keepColliders: false, paletteIdx: 8, microVal: 1.0f, grimeMult: 0.8f, winSeed: 0, s_LayerSmallProps);
            ConfigureLightweightPropRenderers(py, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);
        }
        return positions.Length;
    }

    private static int SwapAll48Breakables(
        JObject spec, Dictionary<string, Transform> byName, Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_48_Breakables");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;
        int idx = 0;

        foreach (JObject br in spec["breakable_parkour_lines"])
        {
            string bName = br["name"].Value<string>();
            Vector3 pos = new Vector3(br["x"].Value<float>(), br["y"].Value<float>(), br["z"].Value<float>());
            bool isWest = pos.x < 0f;

            GameObject prefab = (isWest || (idx % 2 == 0)) ? prefabs.PalayokBreakable : prefabs.SodaCrateStack;
            if (prefab == null) prefab = prefabs.PalayokBreakable ?? prefabs.SodaCrateStack;
            if (prefab == null) continue;

            Transform t = FindTarget(byName, bName);
            if (t != null) HideGreyboxVisualsOnly(t);

            Vector3 scale = prefab == prefabs.SodaCrateStack ? new Vector3(0.58f, 0.58f, 0.58f) : new Vector3(1.15f, 1.15f, 1.15f);
            GameObject go = SpawnArtFbx(prefab, grp.transform, $"Art_{bName}", pos, Quaternion.Euler(0f, (idx * 37) % 360, 0f), scale,
                keepColliders: false, paletteIdx: isWest ? 13 : 15, microVal: 0.98f + (idx % 3) * 0.04f, grimeMult: 0.25f, winSeed: 0, s_LayerSmallProps);
            ConfigureLightweightPropRenderers(go, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);

            count++;
            idx++;
        }
        return count;
    }

    private static int PlaceManilaAmbianceProps(Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_ManilaAmbiance_LampsLanterns");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;
        float frontBias = prefabs.FrontSign > 0f ? 0f : 180f;

        // 1. 1896 Colonial Wrought-Iron Streetlamps along West Escolta curb edges
        if (prefabs.StreetLamp1896 != null)
        {
            Vector3[] westLamps =
            {
                new Vector3(-55.5f, 0f, -44f), new Vector3(-55.5f, 0f, -24f), new Vector3(-55.5f, 0f, -6f),
                new Vector3(-55.5f, 0f,  16f), new Vector3(-55.5f, 0f,  36f),
                new Vector3(-13.8f, 0f, -22f), new Vector3(-13.8f, 0f, -10f),
                new Vector3(-13.8f, 0f,  10f), new Vector3(-13.8f, 0f,  22f),
                new Vector3(-18.0f, 1.5f, -74f), new Vector3(-18.0f, 1.5f, 74f)
            };
            for (int i = 0; i < westLamps.Length; i++)
            {
                float yaw = (westLamps[i].x < -30f ? -90f : 90f) + frontBias;
                GameObject lp = SpawnArtFbx(prefabs.StreetLamp1896, grp.transform, $"StreetLamp1896_{i:00}",
                    westLamps[i], Quaternion.Euler(0f, yaw, 0f), Vector3.one,
                    keepColliders: false, paletteIdx: 11, microVal: 1.06f, grimeMult: 0.45f, winSeed: 0, s_LayerSmallProps);
                ConfigureLightweightPropRenderers(lp, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);
                StampEnvRsuv(lp, 11, 1.06f, 0.45f, 0, 0.65f); // Warm glowing capiz lantern globe!
                count++;
            }
        }

        // 2. 2026 Modern Manila Streetlamp Poles along East Avenida curb edges
        if (prefabs.StreetLamp2026 != null)
        {
            Vector3[] eastLamps =
            {
                new Vector3(55.5f, 0f, -44f), new Vector3(55.5f, 0f, -24f), new Vector3(55.5f, 0f, -6f),
                new Vector3(55.5f, 0f,  16f), new Vector3(55.5f, 0f,  36f),
                new Vector3(13.8f, 0f, -22f), new Vector3(13.8f, 0f, -10f),
                new Vector3(13.8f, 0f,  10f), new Vector3(13.8f, 0f,  22f),
                new Vector3(18.0f, 1.5f, -74f), new Vector3(18.0f, 1.5f, 74f)
            };
            for (int i = 0; i < eastLamps.Length; i++)
            {
                float yaw = (eastLamps[i].x > 30f ? 90f : -90f) + frontBias;
                GameObject lp = SpawnArtFbx(prefabs.StreetLamp2026, grp.transform, $"StreetLamp2026_{i:00}",
                    eastLamps[i], Quaternion.Euler(0f, yaw, 0f), Vector3.one,
                    keepColliders: false, paletteIdx: 5, microVal: 1.04f, grimeMult: 0.40f, winSeed: 0, s_LayerSmallProps);
                ConfigureLightweightPropRenderers(lp, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);
                StampEnvRsuv(lp, 5, 1.04f, 0.40f, 0, 0.60f); // Warm sodium luminaire glow!
                count++;
            }
        }

        // 3. Festive Overhead Escolta Capiz Lantern Strings (8m span, hung at Y=+5.2m -> clears all 4m roofs!)
        if (prefabs.CapizLanternString != null)
        {
            (Vector3 pos, float yaw, float scaleX)[] strings =
            {
                (new Vector3(-63.0f, 5.2f, -28f), 0f, 1.45f),
                (new Vector3(-63.0f, 5.2f,  -4f), 0f, 1.45f),
                (new Vector3(-63.0f, 5.2f,  11f), 0f, 1.45f), // Frames Shot 3 Baroque Church Tower approach!
                (new Vector3(-63.0f, 5.2f,  24f), 0f, 1.45f),
                (new Vector3(-34.0f, 5.1f, -16f), 0f, 1.25f),
                (new Vector3(-34.0f, 5.1f,  16f), 0f, 1.25f),
                (new Vector3(  0.0f, 5.2f, -14f), 0f, 1.80f) // Spans festive overhead right at Mid Crossing South approach!
            };
            for (int i = 0; i < strings.Length; i++)
            {
                GameObject ls = SpawnArtFbx(prefabs.CapizLanternString, grp.transform, $"CapizLanternString_{i:00}",
                    strings[i].pos, Quaternion.Euler(0f, strings[i].yaw, 0f), new Vector3(strings[i].scaleX, 1.0f, 1.0f),
                    keepColliders: false, paletteIdx: 11, microVal: 1.08f, grimeMult: 0.0f, winSeed: 0, s_LayerSmallProps);
                ConfigureLightweightPropRenderers(ls, s_LayerSmallProps, castShadows: false, receiveLightProbesOnly: true);
                StampEnvRsuv(ls, 11, 1.08f, 0.0f, 0, 0.72f);
                count++;
            }
        }

        return count;
    }

    private static int PlaceZeroOverdrawFoliage(Transform fullRoot, FullWorldPrefabs prefabs)
    {
        GameObject grp = new GameObject("Art_ZeroOverdraw_Foliage");
        grp.transform.SetParent(fullRoot, false);
        int count = 0;

        // 1. Manila Mango Trees (courtyards, Church Plaza, West Azotea corners, Base flanks — strictly clear of lanes!)
        if (prefabs.FoliageMango != null)
        {
            Vector3[] mangoPos =
            {
                new Vector3(-72f, 0f,  26f), new Vector3(-72f, 0f,   4f),
                new Vector3(-53f, 0f, -18f), new Vector3(-53f, 0f,  18f),
                new Vector3(-31f, 0f, -52f), new Vector3(-31f, 0f,  52f),
                new Vector3(-28f, 1.5f, -84f), new Vector3( 28f, 1.5f,  84f),
                new Vector3(-34f, 1.5f, -92f), new Vector3( 34f, 1.5f,  92f)
            };
            for (int i = 0; i < mangoPos.Length; i++)
            {
                float s = 0.92f + (i % 3) * 0.14f;
                GameObject tr = SpawnArtFbx(prefabs.FoliageMango, grp.transform, $"Foliage_Mango_{i:00}",
                    mangoPos[i], Quaternion.Euler(0f, i * 47f, 0f), new Vector3(s, s, s),
                    keepColliders: false, paletteIdx: 0, microVal: 1.0f, grimeMult: 0f, winSeed: 0, s_LayerFoliage);
                ConfigureLightweightPropRenderers(tr, s_LayerFoliage, castShadows: false, receiveLightProbesOnly: true);
                count++;
            }
        }

        // 2. Philippine Palm Clusters (East Avenida plazas, Base courtyards)
        if (prefabs.FoliagePalm != null)
        {
            Vector3[] palmPos =
            {
                new Vector3( 72f, 0f, -32f), new Vector3( 72f, 0f,  28f),
                new Vector3( 53f, 0f, -18f), new Vector3( 53f, 0f,  18f),
                new Vector3( 31f, 0f, -52f), new Vector3( 31f, 0f,  52f),
                new Vector3( 28f, 1.5f, -84f), new Vector3(-28f, 1.5f,  84f),
                new Vector3( 34f, 1.5f, -92f), new Vector3(-34f, 1.5f,  92f)
            };
            for (int i = 0; i < palmPos.Length; i++)
            {
                float s = 0.95f + (i % 3) * 0.12f;
                GameObject tr = SpawnArtFbx(prefabs.FoliagePalm, grp.transform, $"Foliage_Palm_{i:00}",
                    palmPos[i], Quaternion.Euler(0f, i * 61f, 0f), new Vector3(s, s, s),
                    keepColliders: false, paletteIdx: 0, microVal: 1.0f, grimeMult: 0f, winSeed: 0, s_LayerFoliage);
                ConfigureLightweightPropRenderers(tr, s_LayerFoliage, castShadows: false, receiveLightProbesOnly: true);
                count++;
            }
        }

        // 3. Vibrant Bougainvillea Wall Accents (draping Escolta parapets & Base Gates)
        if (prefabs.FoliageBougainvillea != null)
        {
            (Vector3 pos, float yaw)[] boug =
            {
                (new Vector3(-15.1f, 3.4f, -12f),  90f),
                (new Vector3(-15.1f, 3.4f,  12f),  90f),
                (new Vector3(-38.0f, 4.0f, -10f),  90f),
                (new Vector3(-38.0f, 4.0f,  10f),  90f),
                (new Vector3(-16.0f, 2.8f, -72f),   0f),
                (new Vector3( 16.0f, 2.8f, -72f),   0f),
                (new Vector3(-16.0f, 2.8f,  72f), 180f),
                (new Vector3( 16.0f, 2.8f,  72f), 180f)
            };
            for (int i = 0; i < boug.Length; i++)
            {
                GameObject b = SpawnArtFbx(prefabs.FoliageBougainvillea, grp.transform, $"Foliage_Bougainvillea_{i:00}",
                    boug[i].pos, Quaternion.Euler(0f, boug[i].yaw, 0f), Vector3.one,
                    keepColliders: false, paletteIdx: 0, microVal: 1.0f, grimeMult: 0f, winSeed: 0, s_LayerFoliage);
                ConfigureLightweightPropRenderers(b, s_LayerFoliage, castShadows: false, receiveLightProbesOnly: true);
                count++;
            }
        }

        return count;
    }

    private static int PlaceVistaRing(Transform fullRoot, FullWorldPrefabs prefabs)
    {
        if (prefabs.VistaRing == null) return 0;
        GameObject vr = SpawnArtFbx(prefabs.VistaRing, fullRoot, "Art_BRANCH_VistaRing_360",
            Vector3.zero, Quaternion.identity, Vector3.one,
            keepColliders: false, paletteIdx: 0, microVal: 1.0f, grimeMult: 1.0f, winSeed: 0, s_LayerDefault);
        ConfigureLightweightPropRenderers(vr, s_LayerDefault, castShadows: false, receiveLightProbesOnly: true);
        return 1;
    }

    // =========================================================================
    // 5. Signage (Decals Layer), Dusk Sunbeams, Baked Practicals, QA Stand-Ins
    // =========================================================================
    private static int PlaceFullWorldSignage(Transform fullRoot, FullWorldMats mats)
    {
        GameObject grp = new GameObject("Art_Band2_ManilaSignage");
        grp.transform.SetParent(fullRoot, false);

        CreateSignQuad(grp.transform, "Sign_IMPRENTA_Mid",
            new Vector3(-14.55f, 3.25f, -10.5f), Quaternion.Euler(0f, -90f, 0f),
            new Vector2(3.10f, 1.15f), new Rect(0.020f, 0.740f, 0.465f, 0.240f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_KARINDERYA_Mid",
            new Vector3(14.55f, 3.25f, -10.5f), Quaternion.Euler(0f, 90f, 0f),
            new Vector2(3.10f, 1.15f), new Rect(0.515f, 0.740f, 0.465f, 0.240f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_ESCOLTA1896_NW",
            new Vector3(-18.5f, 3.25f, 7.55f), Quaternion.identity,
            new Vector2(2.20f, 1.10f), new Rect(0.625f, 0.260f, 0.355f, 0.205f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_QUIAPO_UNDERPASS_NE",
            new Vector3(18.5f, 3.25f, 7.55f), Quaternion.identity,
            new Vector2(2.85f, 1.05f), new Rect(0.020f, 0.260f, 0.580f, 0.205f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_LRT1_CARRIEDO_Mid",
            new Vector3(24.0f, 5.75f, -3.40f), Quaternion.identity,
            new Vector2(5.40f, 1.22f), new Rect(0.020f, 0.495f, 0.960f, 0.215f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_LRT1_CARRIEDO_Avenida",
            new Vector3(68.2f, 5.85f, -10.0f), Quaternion.Euler(0f, 90f, 0f),
            new Vector2(5.60f, 1.25f), new Rect(0.020f, 0.495f, 0.960f, 0.215f), mats.Signage);

        CreateSignQuad(grp.transform, "Sign_ESCOLTA_Plaza",
            new Vector3(-71.5f, 3.45f, 8.5f), Quaternion.Euler(0f, -90f, 0f),
            new Vector2(2.50f, 1.15f), new Rect(0.625f, 0.260f, 0.355f, 0.205f), mats.Signage);

        return 7;
    }

    private static int PlaceDuskLightShafts(Transform fullRoot, FullWorldMats mats)
    {
        if (mats.LightShaft == null) return 0;
        GameObject grp = new GameObject("Art_DuskLightShafts");
        grp.transform.SetParent(fullRoot, false);

        Vector3 sunRayDir = new Vector3(-0.668f, -0.530f, -0.522f).normalized;
        Quaternion beamRot = Quaternion.FromToRotation(Vector3.down, sunRayDir);

        (Vector3 pos, Vector2 sz)[] shafts =
        {
            (new Vector3(-6.0f, 5.2f,  -1.5f), new Vector2(3.6f, 8.2f)),
            (new Vector3( 2.0f, 5.2f,  -0.5f), new Vector2(4.0f, 8.6f)),
            (new Vector3(10.0f, 5.2f,   1.0f), new Vector2(3.4f, 8.0f)),
            (new Vector3( 0.0f, 2.2f,   0.5f), new Vector2(4.4f, 7.2f)),
            (new Vector3( 3.0f, 2.0f,   2.0f), new Vector2(3.4f, 6.8f)),
            (new Vector3(64.5f, 6.2f, -14.0f), new Vector2(3.8f, 9.2f)),
            (new Vector3( 0.0f, 6.5f, -82.0f), new Vector2(4.6f, 9.5f)),
            (new Vector3( 0.0f, 6.5f,  82.0f), new Vector2(4.6f, 9.5f))
        };

        for (int i = 0; i < shafts.Length; i++)
        {
            GameObject go = new GameObject($"DuskSunbeam_{i:00}");
            go.transform.SetParent(grp.transform, false);
            go.transform.position = shafts[i].pos;
            go.transform.rotation = beamRot;
            go.AddComponent<MeshFilter>().sharedMesh = BuildCrossedShaftMesh($"FW_ShaftMesh_{i}", shafts[i].sz.x, shafts[i].sz.y);
            MeshRenderer mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mats.LightShaft;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
            mr.receiveGI = ReceiveGI.LightProbes;
            mr.scaleInLightmap = 0f;
        }
        return shafts.Length;
    }

    private static int PlaceBakedPracticals(Transform fullRoot)
    {
        GameObject grp = new GameObject("Art_BakedPracticals");
        grp.transform.SetParent(fullRoot, false);

        // Mid-Boss Cistern warm sodium vapor + cool skylight fills (100% Baked -> 0 runtime cost!)
        CreateBakedPointLight(grp.transform, "Baked_PitSodium_SW", new Vector3(-7.5f, -0.8f, -7.5f), Hex("#FFAC4B"), 8.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_PitSodium_SE", new Vector3( 7.5f, -0.8f, -7.5f), Hex("#FFAC4B"), 8.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_PitSodium_NW", new Vector3(-7.5f, -0.8f,  7.5f), Hex("#FFAC4B"), 8.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_PitSodium_NE", new Vector3( 7.5f, -0.8f,  7.5f), Hex("#FFAC4B"), 8.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_PitCool_W",    new Vector3(-11.0f, -1.2f, 0f),   Hex("#6C82B0"), 3.2f, 15f);
        CreateBakedPointLight(grp.transform, "Baked_PitCool_E",    new Vector3( 11.0f, -1.2f, 0f),   Hex("#6C82B0"), 3.2f, 15f);

        // Underpass / Estero Crypt warm sodium pools
        CreateBakedPointLight(grp.transform, "Baked_QuiapoUnderpass_S", new Vector3( 72f, -1.0f, -20f), Hex("#FFAC4B"), 7.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_QuiapoUnderpass_N", new Vector3( 72f, -1.0f, -10f), Hex("#FFAC4B"), 7.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_EsteroCrypt_N",     new Vector3(-72f, -1.0f,  20f), Hex("#FFAC4B"), 7.0f, 14f);
        CreateBakedPointLight(grp.transform, "Baked_EsteroCrypt_S",     new Vector3(-72f, -1.0f,  10f), Hex("#FFAC4B"), 7.0f, 14f);

        // Mid shopfront spills & Base Patron team practicals (100% Baked)
        CreateBakedPointLight(grp.transform, "Baked_ImprentaLamp",   new Vector3(-14.2f, 2.7f, -14f), Hex("#FFB866"), 5.5f, 10f);
        CreateBakedPointLight(grp.transform, "Baked_KarinderyaLamp", new Vector3( 14.2f, 2.7f, -14f), Hex("#FFB866"), 5.5f, 10f);
        CreateBakedPointLight(grp.transform, "Baked_AmberPatron",    new Vector3(  0.0f, 3.8f, -84f), Hex("#F0A030"), 9.0f, 16f);
        CreateBakedPointLight(grp.transform, "Baked_SapphirePatron", new Vector3(  0.0f, 3.8f,  84f), Hex("#3B9EFF"), 9.0f, 16f);

        return 14;
    }

    private static int EnsureHeroReadabilityStandIns(Transform fullRoot)
    {
        // Reposition BranchMapBuilder's existing 4 Readability_StandIns cleanly (ZERO duplicate 8-hero clump!)
        // so BranchHeroAnims.ApplyAll() animates these exact 4 heroes in Idle pose for Shot 5!
        GameObject existingGroup = GameObject.Find("Readability_StandIns");
        var specs = new (string legacyName, string fallbackName, string heroFile, Vector3 pos, float rotY, HeroTeamRimPreset preset, float rimScale)[]
        {
            ("StandIn_C02_Jumong_Sunlit",   "QA_Sunlit_C02_Enemy", "C02_Jumong.fbx", new Vector3(-5.2f, 0f, -10.5f),  25f, HeroTeamRimPreset.EnemyCrimson, 1.0f),
            ("StandIn_C12_Domeng_Sunlit",   "QA_Sunlit_C12_Ally",  "C12_Domeng.fbx", new Vector3(-2.6f, 0f, -10.5f),  10f, HeroTeamRimPreset.AllyCyan,     0.45f),
            ("StandIn_C02_Jumong_Shadowed", "QA_Shadow_C02_Enemy", "C02_Jumong.fbx", new Vector3( 4.6f, 0f,  -8.5f), -15f, HeroTeamRimPreset.EnemyCrimson, 1.0f),
            ("StandIn_C12_Domeng_Shadowed", "QA_Shadow_C12_Ally",  "C12_Domeng.fbx", new Vector3( 7.2f, 0f,  -8.5f), -30f, HeroTeamRimPreset.AllyCyan,     0.45f)
        };

        int placed = 0;
        if (existingGroup != null)
        {
            for (int i = 0; i < specs.Length; i++)
            {
                Transform t = existingGroup.transform.Find(specs[i].legacyName);
                if (t == null) continue;
                t.position = specs[i].pos;
                t.rotation = Quaternion.Euler(0f, specs[i].rotY, 0f);
                t.localScale = Vector3.one;
                var rsuv = t.GetComponent<RendererUserValueAuthoring>();
                if (rsuv == null) rsuv = t.gameObject.AddComponent<RendererUserValueAuthoring>();
                rsuv.SetHeroState(specs[i].preset, specs[i].rimScale, 0f, 0f);
                placed++;
            }
            if (placed == specs.Length)
                return placed;
        }

        // Fallback if scene had no Readability_StandIns group
        GameObject standRoot = new GameObject("FullWorld_HeroReadability");
        standRoot.transform.SetParent(fullRoot, false);
        placed = 0;
        for (int i = 0; i < specs.Length; i++)
        {
            GameObject fbx = AssetDatabase.LoadAssetAtPath<GameObject>($"{CharModelDir}/{specs[i].heroFile}");
            placed += SpawnHeroStandIn(fbx, standRoot.transform, specs[i].fallbackName, specs[i].pos, specs[i].rotY, specs[i].preset, specs[i].rimScale);
        }
        return placed;
    }

    private static void WireLrtEventPulseTargets(Scene scene, List<RendererUserValueAuthoring> addedTargets)
    {
        BranchLrtEventTrain train = UnityEngine.Object.FindAnyObjectByType<BranchLrtEventTrain>();
        if (train == null) return;

        var combined = new List<RendererUserValueAuthoring>();
        if (train.eventPulseTargets != null)
        {
            foreach (var existing in train.eventPulseTargets)
            {
                if (existing != null && !combined.Contains(existing))
                    combined.Add(existing);
            }
        }
        foreach (var t in addedTargets)
        {
            if (t != null && !combined.Contains(t))
                combined.Add(t);
        }
        train.eventPulseTargets = combined.ToArray();
        EditorUtility.SetDirty(train);
    }

    // =========================================================================
    // 6. Strict Android Umbra Occlusion, Lightmap/APV & Static/Shadow Discipline
    // =========================================================================
    private static void ConfigureUmbraOcclusionArea(Scene scene)
    {
        DestroySceneRootByName(scene, OcclusionRootName);
        GameObject occGo = new GameObject(OcclusionRootName);
        SceneManager.MoveGameObjectToScene(occGo, scene);
        occGo.transform.position = Vector3.zero;

        OcclusionArea area = occGo.AddComponent<OcclusionArea>();
        area.center = new Vector3(0f, 4f, 0f);
        area.size = new Vector3(178f, 18f, 214f);

        // Set m_IsViewVolume = true via SerializedObject (verified non-public in Unity 6000.5.8f1 CoreModule!)
        var so = new SerializedObject(area);
        SerializedProperty isViewVol = so.FindProperty("m_IsViewVolume");
        if (isViewVol != null)
            isViewVol.boolValue = true;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void ConfigureLightingSettingsAndProbes(Scene scene)
    {
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(LightingAssetPath);
        if (ls != null)
            Lightmapping.lightingSettings = ls;

        // Verify ProbeVolume + ProbeAdjustmentVolumes + Sparse Low-Tier LightProbeGroup + ReflectionProbes exist
        if (GameObject.Find(LightingProbeRootName) == null)
        {
            GameObject probeRoot = new GameObject(LightingProbeRootName);
            SceneManager.MoveGameObjectToScene(probeRoot, scene);

            GameObject apvGo = new GameObject("APV_BRANCH_Arena");
            apvGo.transform.SetParent(probeRoot.transform, false);
            apvGo.transform.position = new Vector3(0f, 3.5f, 0f);
            ProbeVolume apv = apvGo.AddComponent<ProbeVolume>();
            apv.mode = ProbeVolume.Mode.Local;
            apv.size = new Vector3(184f, 22f, 218f);
            apv.minRendererVolumeSize = 0.25f;

            CreateProbeDivider(probeRoot.transform, "PAV_Divider_Underground_Street", new Vector3(0f, -0.35f, 0f), new Vector3(176f, 0.35f, 210f), ProbeAdjustmentVolume.Mode.InvalidateProbes);
            CreateProbeDivider(probeRoot.transform, "PAV_Divider_Street_Rooftops",    new Vector3(0f,  4.15f, 0f), new Vector3(176f, 0.30f, 210f), ProbeAdjustmentVolume.Mode.InvalidateProbes);
            CreateProbeDivider(probeRoot.transform, "PAV_MidBoss_Cistern_VirtualOffset", new Vector3(0f, -2.0f, 0f), new Vector3(24f, 3.0f, 24f), ProbeAdjustmentVolume.Mode.OverrideVirtualOffsetSettings);
        }
    }

    private static string EnforceAndroidStaticShadowAndLayerDiscipline(Scene scene)
    {
        // Major architecture: ContributeGI | OccluderStatic | OccludeeStatic (NO BatchingStatic -> GRD + Mesh LOD!)
        const StaticEditorFlags majorFlags =
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.OccludeeStatic;

        // Small static decor/foliage/decals: OccludeeStatic ONLY (never occluders, never bloat lightmap atlases!)
        const StaticEditorFlags lightPropFlags = StaticEditorFlags.OccludeeStatic;

        int majorCount = 0;
        int shadowOffCount = 0;
        int dynamicCount = 0;

        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (MeshRenderer mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr == null || !mr.enabled) continue;
                GameObject go = mr.gameObject;
                string fullPath = GetHierarchyHint(go.transform);
                string shName = mr.sharedMaterial != null && mr.sharedMaterial.shader != null ? mr.sharedMaterial.shader.name : string.Empty;

                // 1. Dynamic / VFX / Shutters / Train / Heroes -> non-static, ShadowCastingMode.Off (except heroes)
                bool isDynamic =
                    fullPath.IndexOf("Player_DeadlockHero", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("HeroReadability", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Shutter", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("LRT1_EventTrain", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("PassbyTrain", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Veil", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Zipline", StringComparison.OrdinalIgnoreCase) >= 0 && fullPath.IndexOf("Pylon", StringComparison.OrdinalIgnoreCase) < 0 ||
                    fullPath.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Sunbeam", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    shName.Contains("VFX/") || shName.Contains("LightShaft");

                if (isDynamic)
                {
                    GameObjectUtility.SetStaticEditorFlags(go, 0);
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.receiveGI = ReceiveGI.LightProbes;
                    mr.scaleInLightmap = 0f;
                    dynamicCount++;
                    shadowOffCount++;
                    continue;
                }

                // 2. Overhead Utility Cables, Breakables, Foliage, Vista, Signage, Streetlamps, Lanterns, Pylons, Small Props
                bool isFoliage = fullPath.IndexOf("Foliage", StringComparison.OrdinalIgnoreCase) >= 0 || shName.Contains("Foliage");
                bool isDecalSign = fullPath.IndexOf("Sign_", StringComparison.OrdinalIgnoreCase) >= 0 || fullPath.IndexOf("Signage", StringComparison.OrdinalIgnoreCase) >= 0;
                bool isVista = fullPath.IndexOf("VistaRing", StringComparison.OrdinalIgnoreCase) >= 0;
                bool isSmallProp =
                    fullPath.IndexOf("Break", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("StreetLamp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("CapizLantern", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("ZiplinePylon", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("UtilityCable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Cable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("SariSari", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Shop", StringComparison.OrdinalIgnoreCase) >= 0 && fullPath.IndexOf("ArchShop", StringComparison.OrdinalIgnoreCase) < 0 && fullPath.IndexOf("Shopfront", StringComparison.OrdinalIgnoreCase) < 0 ||
                    fullPath.IndexOf("Palayok", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("SodaCrate", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Camp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("JumpPad", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("ClimbRope", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("BridgeBuff", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    fullPath.IndexOf("Urn_Altar", StringComparison.OrdinalIgnoreCase) >= 0;

                if (isFoliage || isDecalSign || isVista || isSmallProp)
                {
                    if (isFoliage) go.layer = s_LayerFoliage;
                    else if (isDecalSign) go.layer = s_LayerDecals;
                    else if (isSmallProp) go.layer = s_LayerSmallProps;

                    GameObjectUtility.SetStaticEditorFlags(go, isVista ? 0 : lightPropFlags);
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.receiveGI = ReceiveGI.LightProbes;
                    mr.scaleInLightmap = 0f;
                    shadowOffCount++;
                    continue;
                }

                // 2b. Warm Dusk Glow Window Quads -> ContributeGI | OccludeeStatic (emits golden GI bounce, NOT Umbra Occluder!)
                bool isGlowWindow = go.name.StartsWith("Win_", StringComparison.OrdinalIgnoreCase) || shName.Contains("FakeInteriorWindow");
                if (isGlowWindow)
                {
                    GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic);
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.receiveGI = ReceiveGI.LightProbes;
                    mr.scaleInLightmap = 0f;
                    shadowOffCount++;
                    continue;
                }

                // 3. Major Static Architecture (buildings, roofs, footbridges, piers, vehicles, streets, base walls, landmarks)
                GameObjectUtility.SetStaticEditorFlags(go, majorFlags);
                mr.receiveGI = ReceiveGI.Lightmaps;
                if (mr.scaleInLightmap <= 0f)
                    mr.scaleInLightmap = 1.0f;
                majorCount++;
            }
        }

        return $"majorArchStatic={majorCount}, shadowOffLightProbeProps={shadowOffCount}, dynamicNonStatic={dynamicCount}";
    }

    // =========================================================================
    // 7. Final 8 Showcase Cameras (20:9 Phone Aspect + Mandatory GRD Warmup)
    // =========================================================================
    private static List<Camera> ConfigureFinal8Cameras(Scene scene)
    {
        DestroySceneRootByName(scene, FinalCamRootName);
        GameObject camRoot = new GameObject(FinalCamRootName);
        SceneManager.MoveGameObjectToScene(camRoot, scene);

        // Every camera verified 100% clear of all 20 building OBBs & Pit Pillars!
        var cams = new List<Camera>(8)
        {
            CreateShotCam(camRoot.transform, "Shot1_MidCrossing_TimeFork",
                new Vector3(0.0f, 2.8f, -25.5f), new Vector3(0.0f, 2.2f, 0.0f), 56f),
            CreateShotCam(camRoot.transform, "Shot2_CarriedoLRT_Train",
                new Vector3(55.5f, 3.2f, -36.0f), new Vector3(74.0f, 7.0f, -14.0f), 56f),
            CreateShotCam(camRoot.transform, "Shot3_Escolta1896_ChurchTower",
                new Vector3(-55.5f, 2.6f, 3.2f), new Vector3(-76.5f, 7.6f, 16.5f), 56f),
            CreateShotCam(camRoot.transform, "Shot4_MidBoss_Oculus_Cistern",
                new Vector3(-2.2f, -1.4f, -10.4f), new Vector3(0.5f, -1.0f, 1.5f), 60f),
            CreateShotCam(camRoot.transform, "Shot5_HeroReadability_C02_C12",
                new Vector3(1.0f, 1.75f, 1.5f), new Vector3(1.0f, 0.95f, -9.5f), 46f),
            CreateShotCam(camRoot.transform, "Shot6_AmberBase_PatronCourtyard",
                new Vector3(13.5f, 4.8f, -64.5f), new Vector3(0.0f, 2.4f, -84.0f), 54f),
            CreateShotCam(camRoot.transform, "Shot7_Skyline_Footbridge_Vista",
                new Vector3(-24.0f, 7.6f, -22.0f), new Vector3(18.0f, 5.0f, 8.0f), 58f),
            CreateShotCam(camRoot.transform, "Shot8_MobileHUD_20by9_View",
                new Vector3(0.45f, 1.42f, -30.65f), new Vector3(0.0f, 1.25f, -16.0f), 62f)
        };
        return cams;
    }

    private static void ConfigureMainCameraFarClip(Scene scene)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (Camera cam in root.GetComponentsInChildren<Camera>(true))
            {
                if (cam.CompareTag("MainCamera") && cam.farClipPlane < 320f)
                    cam.farClipPlane = 320f;
            }
            foreach (Component comp in root.GetComponentsInChildren<Component>(true))
            {
                if (comp == null || comp.GetType().Name != "CinemachineCamera") continue;
                var so = new SerializedObject(comp);
                SerializedProperty farProp = so.FindProperty("Lens.FarClipPlane");
                if (farProp != null && farProp.floatValue < 320f)
                {
                    farProp.floatValue = 320f;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
            }
        }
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
        cam.farClipPlane = 320.0f; // Captures full 215m VistaRing from any point in arena!
        cam.allowHDR = true;
        cam.allowMSAA = false;
        cam.enabled = false;

        UniversalAdditionalCameraData uacd = cam.GetUniversalAdditionalCameraData();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None;
        return cam;
    }

    private static string RenderCamera20by9(Camera cam, string outPngPath, int width, int height, BranchMobileHudOverlay hudOverlay = null)
    {
        RenderTexture rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        rt.Create();

        RenderTexture prevTarget = cam.targetTexture;
        RenderTexture prevActive = RenderTexture.active;
        bool prevEnabled = cam.enabled;

        Canvas hudCanvas = hudOverlay != null ? hudOverlay.hudCanvas : null;
        RenderMode prevRenderMode = hudCanvas != null ? hudCanvas.renderMode : RenderMode.ScreenSpaceOverlay;
        Camera prevWorldCam = hudCanvas != null ? hudCanvas.worldCamera : null;
        float prevPlaneDist = hudCanvas != null ? hudCanvas.planeDistance : 100f;
        bool prevCanvasEnabled = hudCanvas != null && hudCanvas.enabled;

        try
        {
            cam.enabled = true;
            cam.aspect = (float)width / height;
            cam.targetTexture = rt;

            if (hudCanvas != null)
            {
                hudCanvas.enabled = true;
                hudCanvas.renderMode = RenderMode.ScreenSpaceCamera;
                hudCanvas.worldCamera = cam;
                hudCanvas.planeDistance = 0.45f;
                Canvas.ForceUpdateCanvases();
            }

            // Mandatory GRD warmup pass before capture so opaque instance buffers are resident!
            cam.Render();
            cam.Render();

            RenderTexture.active = rt;
            Texture2D tex = new Texture2D(width, height, TextureFormat.RGB24, false, false);
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(outPngPath, tex.EncodeToPNG());

            Color32[] pixels = tex.GetPixels32();
            double sumLuma = 0.0;
            int crushed = 0;
            int blown = 0;
            for (int i = 0; i < pixels.Length; i += 4)
            {
                double l = (0.2126 * pixels[i].r + 0.7152 * pixels[i].g + 0.0722 * pixels[i].b) / 255.0;
                sumLuma += l;
                if (l < 0.08) crushed++;
                if (l > 0.96) blown++;
            }
            int n = (pixels.Length + 3) / 4;
            UnityEngine.Object.DestroyImmediate(tex);

            return $"meanLuma={(n > 0 ? 100.0 * sumLuma / n : 0):F1}% crushed<8%={(n > 0 ? 100.0 * crushed / n : 0):F2}% blown>96%={(n > 0 ? 100.0 * blown / n : 0):F2}%{(hudCanvas != null ? " [HUD+Minimap]" : "")}";
        }
        finally
        {
            if (hudCanvas != null)
            {
                hudCanvas.renderMode = prevRenderMode;
                hudCanvas.worldCamera = prevWorldCam;
                hudCanvas.planeDistance = prevPlaneDist;
                hudCanvas.enabled = prevCanvasEnabled;
            }
            cam.targetTexture = prevTarget;
            cam.enabled = prevEnabled;
            RenderTexture.active = prevActive;
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);
        }
    }

    // =========================================================================
    // Low-Level Utility Helpers
    // =========================================================================
    private static GameObject SpawnArtFbx(
        GameObject prefab, Transform parent, string name,
        Vector3 pos, Quaternion rot, Vector3 scale, bool keepColliders,
        int paletteIdx, float microVal, float grimeMult, int winSeed, int layer)
    {
        if (prefab == null) return null;
        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
        inst.name = name;
        inst.transform.SetParent(parent, false);
        inst.transform.position = pos;
        inst.transform.rotation = rot;
        inst.transform.localScale = scale;
        SetLayerRecursive(inst, layer);

        if (!keepColliders)
        {
            foreach (Collider c in inst.GetComponentsInChildren<Collider>(true))
                c.enabled = false;
        }

        if (paletteIdx > 0 || !Mathf.Approximately(microVal, 1.0f) || !Mathf.Approximately(grimeMult, 1.0f) || winSeed != 0)
            StampEnvRsuv(inst, paletteIdx, microVal, grimeMult, winSeed, 0f);

        return inst;
    }

    private static void ConfigureLightweightPropRenderers(GameObject go, int layer, bool castShadows, bool receiveLightProbesOnly)
    {
        if (go == null) return;
        SetLayerRecursive(go, layer);
        foreach (MeshRenderer mr in go.GetComponentsInChildren<MeshRenderer>(true))
        {
            mr.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            if (receiveLightProbesOnly)
            {
                mr.receiveGI = ReceiveGI.LightProbes;
                mr.scaleInLightmap = 0f;
            }
        }
    }

    private static void HideGreyboxVisualsOnly(Transform shellRoot)
    {
        Transform vis = shellRoot.Find("Visual");
        Transform target = vis != null ? vis : shellRoot;
        foreach (MeshRenderer mr in target.GetComponentsInChildren<MeshRenderer>(true))
        {
            mr.enabled = false;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            GameObjectUtility.SetStaticEditorFlags(mr.gameObject, 0);
        }
    }

    private static void CreateLightSealBox(Transform parent, string name, Vector3 pos, Vector3 size, Material mat)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.localScale = size;
        Collider c = go.GetComponent<Collider>();
        if (c != null) UnityEngine.Object.DestroyImmediate(c);
        go.GetComponent<MeshRenderer>().sharedMaterial = mat;
    }

    private static void CreateSignQuad(Transform parent, string name, Vector3 pos, Quaternion rot, Vector2 size, Rect uvRect, Material mat)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.rotation = rot;
        go.layer = s_LayerDecals;
        go.AddComponent<MeshFilter>().sharedMesh = BuildCroppedQuadMesh(name + "_Mesh", size.x, size.y, uvRect);
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = ShadowCastingMode.Off;
        mr.receiveGI = ReceiveGI.LightProbes;
        mr.scaleInLightmap = 0f;
    }

    private static void CreateGlowWindowQuad(Transform parent, string name, Vector3 pos, Quaternion rot, Vector2 size, Material winMat, int winSeed)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.rotation = rot;
        go.AddComponent<MeshFilter>().sharedMesh = BuildCroppedQuadMesh(name + "_Mesh", size.x, size.y, new Rect(0f, 0f, 1f, 1f));
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = winMat;
        mr.shadowCastingMode = ShadowCastingMode.Off;
        StampEnvRsuv(go, 0, 1.0f, 1.0f, winSeed, 0f);
    }

    private static Mesh BuildCroppedQuadMesh(string meshName, float w, float h, Rect uv)
    {
        float hw = w * 0.5f;
        float hh = h * 0.5f;
        var m = new Mesh { name = meshName };
        m.vertices = new[]
        {
            new Vector3(-hw, -hh, 0f), new Vector3( hw, -hh, 0f),
            new Vector3( hw,  hh, 0f), new Vector3(-hw,  hh, 0f)
        };
        m.normals = new[] { -Vector3.forward, -Vector3.forward, -Vector3.forward, -Vector3.forward };
        m.tangents = new[] { new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1), new Vector4(1, 0, 0, 1) };
        m.uv = new[]
        {
            new Vector2(uv.xMin, uv.yMin), new Vector2(uv.xMax, uv.yMin),
            new Vector2(uv.xMax, uv.yMax), new Vector2(uv.xMin, uv.yMax)
        };
        m.uv2 = new[] { new Vector2(0.05f, 0.05f), new Vector2(0.95f, 0.05f), new Vector2(0.95f, 0.95f), new Vector2(0.05f, 0.95f) };
        m.triangles = new[] { 0, 2, 1, 0, 3, 2 };
        m.RecalculateBounds();
        PersistProceduralMesh(m);
        return m;
    }

    private static Mesh BuildCrossedShaftMesh(string name, float width, float length)
    {
        float topW = width * 0.35f;
        float botW = width * 0.65f;
        var m = new Mesh { name = name };
        m.vertices = new[]
        {
            new Vector3(-botW, -length, 0f), new Vector3(botW, -length, 0f),
            new Vector3( topW,  0f,     0f), new Vector3(-topW, 0f,    0f),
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

    private static int SpawnHeroStandIn(GameObject heroFbx, Transform parent, string name, Vector3 pos, float rotY, HeroTeamRimPreset preset, float rimScale)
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
        rsuv.SetHeroState(preset, rimScale, 0f, 0f);
        return 1;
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

    private static void StampEnvRsuv(GameObject go, int paletteIdx, float microVal, float grimeMult, int winSeed, float pulse)
    {
        if (go == null) return;
        var rsuv = go.GetComponent<RendererUserValueAuthoring>();
        if (rsuv == null) rsuv = go.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetEnvironmentValues(paletteIdx, microVal, grimeMult, winSeed, 1.0f, pulse);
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

    private static Dictionary<string, Transform> IndexSceneTransforms(Scene scene)
    {
        var byName = new Dictionary<string, Transform>(StringComparer.OrdinalIgnoreCase);
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            {
                if (!byName.ContainsKey(t.name))
                    byName[t.name] = t;
            }
        }
        return byName;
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

    private static string GetHierarchyHint(Transform t)
    {
        string s = t.name;
        Transform p = t.parent;
        int depth = 0;
        while (p != null && depth < 3)
        {
            s = p.name + "/" + s;
            p = p.parent;
            depth++;
        }
        return s;
    }

    private static void SetLayerRecursive(GameObject go, int layer)
    {
        if (go == null || layer < 0) return;
        foreach (Transform t in go.GetComponentsInChildren<Transform>(true))
            t.gameObject.layer = layer;
    }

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

    private static void DestroySceneRootByName(Scene scene, string rootName)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            if (string.Equals(root.name, rootName, StringComparison.Ordinal))
                UnityEngine.Object.DestroyImmediate(root);
        }
    }

    private static GameObject LoadGo(string path) => AssetDatabase.LoadAssetAtPath<GameObject>(path);

    private static Material RequireMat(string path)
    {
        Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) throw new InvalidOperationException($"Required material missing: {path}");
        return m;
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
        if (sh == null) throw new InvalidOperationException($"Required shader missing: {shaderName}");
        return sh;
    }

    private static Color Hex(string hex)
    {
        if (!ColorUtility.TryParseHtmlString(hex, out Color c))
            throw new ArgumentException($"Invalid hex: {hex}");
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
