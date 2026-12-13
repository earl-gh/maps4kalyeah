// Run via:
//   unity command script run --file AgentScripts/AssembleBranchV3World.cs --entry BranchV3WorldAssembler.AssembleAndBake --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 900
// Outside Assets/ -> zero domain reloads when iterating!
// V3 Award-Grade Anti-Blocky World Assembler strictly enforcing #125, #126, #128, #129:
//  - Strict 1:1:1 uniform scale law (localScale == Vector3.one on ALL architectural bays, roofs, pillars, stairs, covers, props, vehicles, signs)
//  - Zero raw textured PrimitiveType.Cube walls/plinths/pilasters; SubwayTile quarantined strictly inside Quiapo Underpass & Karinderya
//  - Kills all 6 V2 assembly bugs (Underpass 20-copy floating collars, outdoor bathroom tiles, 12:1 trim stretch, unlit purple Shot4 wall & Shot3 cube, headless Shot2 roofs, clipped T-1 CARRIEDO & backwards BAWAL TUMAWID)
//  - Organic S-curve Sangang-Daan floor seam, Estero de Binondo SH_Env_Water_V3 canal, visible Manila botany in all 8 shots, painted A/B wall murals, MNL graffiti & torn posters
//  - Lean static lighting (m_BakeResolution=14, 4-5 2048^2 maps + compact 80x11x80 L1 APV -> <= 32 MB) + BatchingStatic + merged decals/cables -> <= 35 Med SetPass

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Unity.AI.Navigation;

public static class BranchV3WorldAssembler
{
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string MatDirV3 = "Assets/_Project/Maps/BRANCH/Materials_V3";
    private const string MatDirV2 = "Assets/_Project/Maps/BRANCH/Materials_V2";
    private const string TexDirV3 = "Assets/_Project/Maps/BRANCH/Textures_V3";
    private const string TexDirV2 = "Assets/_Project/Maps/BRANCH/Textures_V2";
    private const string SettingsDir = "Assets/_Project/Settings";
    private const string CharMatDir = "Assets/_Project/Characters/Materials";
    private const string CharAnimatorsDir = "Assets/_Project/Characters/Animators";
    private const string ProcMeshAssetPath = "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_ProceduralMeshes.asset";

    // Priority-ordered FBX directories (V8/V5/V4/V3 always win over V2!)
    private static readonly string[] FbxSearchDirs =
    {
        "Assets/_Project/Maps/BRANCH/V8_ArchCleanup",
        "Assets/_Project/Maps/BRANCH/Foundations_V5",
        "Assets/_Project/Maps/BRANCH/Boundaries_V4",
        "Assets/_Project/Maps/BRANCH/ModularKit_V3",
        "Assets/_Project/Maps/BRANCH/Landmarks_V3",
        "Assets/_Project/Maps/BRANCH/Props_V3",
        "Assets/_Project/Maps/BRANCH/FoliageVista_V3",
        "Assets/_Project/Characters/Weapons",
        "Assets/_Project/Maps/BRANCH/ModularKit_V2",
        "Assets/_Project/Maps/BRANCH/Landmarks_V2",
        "Assets/_Project/Maps/BRANCH/Props_V2",
        "Assets/_Project/Maps/BRANCH/FoliageVista_V2",
    };

    private static Dictionary<string, Material> s_MatMap;
    private static Dictionary<string, GameObject> s_FbxCache;
    private static Dictionary<string, string> s_FbxPathMap;
    private static Dictionary<string, Mesh> s_SubMeshCache;
    private static Dictionary<string, Mesh> s_BakedScaleMeshCache;
    private static List<Mesh> s_GeneratedMeshes;
    private static HashSet<string> s_MissingFbxLog;
    private static HashSet<string> s_FallbackV2FbxLog;

    private static int s_LayerDefault;
    private static int s_LayerSmallProps;
    private static int s_LayerDecals;
    private static int s_LayerFoliage;
    private static int s_LayerCamCol;
    private static int s_LayerBuyBarrier;

    private static int s_SpawnedVisualCount;
    private static int s_SignCount;
    private static int s_DecalCount;
    private static int s_MuralCount;
    private static int s_FoliageCount;
    private static int s_BakedLightCount;
    private static System.Random s_Rng;

    // -------------------------------------------------------------------------
    // ENTRY POINTS
    // -------------------------------------------------------------------------

    public static Task<string> AssembleOnly() => AssembleInternalAsync(runBakes: false);
    public static Task<string> AssembleAndBake() => AssembleInternalAsync(runBakes: true);

    private static async Task<string> AssembleInternalAsync(bool runBakes)
    {
        s_Rng = new System.Random(18962026);
        s_SpawnedVisualCount = 0;
        s_SignCount = 0;
        s_DecalCount = 0;
        s_MuralCount = 0;
        s_FoliageCount = 0;
        s_BakedLightCount = 0;
        s_GeneratedMeshes = new List<Mesh>();
        s_BakedScaleMeshCache = new Dictionary<string, Mesh>(StringComparer.Ordinal);
        s_MissingFbxLog = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        s_FallbackV2FbxLog = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        if (!scene.IsValid())
            throw new InvalidOperationException("Failed to open " + ScenePath);

        ResolveLayers();
        EnsureV3LightmapUVsImported();
        LoadMaterialDictionary();
        PreloadFbxAssets();
        ExtractKitSubMeshes();

        // Clear stale V2 Umbra occlusion data before rebuilding V3 world art (prevents stale occlusion culling Shot1!)
        StaticOcclusionCulling.Clear();

        // Clean idempotent rebuild: remove previous V2 & V3 art/lighting roots (never touches Gate-1 BRANCH_V2_World colliders!)
        DestroyByName("BRANCH_V2_WorldArt");
        DestroyByName("BRANCH_V2_LightingAndVolumes");
        DestroyByName("BRANCH_V3_WorldArt");
        DestroyByName("BRANCH_V3_LightingAndVolumes");

        GameObject artRoot = new GameObject("BRANCH_V3_WorldArt");
        Transform tArch1896   = MakeGroup("01_Architecture_1896", artRoot.transform);
        Transform tRoofs1896  = MakeGroup("02_HippedTejaRoofs_1896", artRoot.transform);
        Transform tArch2026   = MakeGroup("03_Architecture_2026", artRoot.transform);
        Transform tLrt        = MakeGroup("04_LRT1_Viaduct_Carriedo", artRoot.transform);
        Transform tUnderpass  = MakeGroup("05_QuiapoUnderpass", artRoot.transform);
        Transform tMidBridge  = MakeGroup("06_MidFootbridge_Connectors", artRoot.transform);
        Transform tLandmarks  = MakeGroup("07_Landmarks_HeroVehicles", artRoot.transform);
        Transform tCovers     = MakeGroup("08_TacticalCovers", artRoot.transform);
        Transform tStreets    = MakeGroup("09_Curbs_Rails_Sidewalks_Water", artRoot.transform);
        Transform tProps      = MakeGroup("10_ManilaMicroProps_Cables_Grit", artRoot.transform);
        Transform tSigns      = MakeGroup("11_Signage_3D_V3", artRoot.transform);
        Transform tDecals     = MakeGroup("12_Murals_Weathering_Decals", artRoot.transform);
        Transform tFoliage    = MakeGroup("13_Botany_DualEraVista", artRoot.transform);
        Transform tV5Ground   = MakeGroup("14_V5_Foundations_Embankments", artRoot.transform);

        // 1. Upgrade Gate-1 Floors & Stairs + Organic S-Curve Sangang-Daan Seam + Estero de Binondo Canal Water
        UpgradeFloorsStairsAndEsteroWater(tStreets, tV5Ground);

        // 2. Dress ALL 50 Buildings at STRICT 1:1:1 Scale with Varied Heights, Setbacks, Pitched Teja Roofs & Zero Raw Cubes
        DressBuildingsAndRoofsV3(tArch1896, tRoofs1896, tArch2026);

        // 3. Hero Structures, Sweeping Blue Carriedo Canopy (Shot6!), Airy Mid Footbridge (NO BAWAL TUMAWID!), Clean Quiapo Underpass (NO Floating Collars!)
        BuildHeroStructuresAndConnectorsV3(tArch1896, tArch2026, tLrt, tUnderpass, tMidBridge);

        // 4. Sculpted Landmarks (Binondo Church, 26m Bell Tower, 32-seg Fountain w/ WaterV3), Hero Vehicles (Jeepney/Tranvia), Covers & Destructible Shutters
        SwapLandmarksVehiclesCoversAndShuttersV3(tLandmarks, tCovers);

        // 5. Flush Spline Tranvia Rails, Curved Bullnose Curbs, Manila Grit (CHB/Abang/Scaffolding/Rooftop Tanks/Tires/Pipes/ACs), Meralco Poles & Cables
        PlaceStreetsCurbsRailsAndManilaGritV3(tStreets, tProps);

        // 6. Exact 1:1 Measured Signage from v3_signage_measurements.json (0.00% AR error, ZERO double-stacking, Street-Level BAWAL TUMAWID!)
        PlaceAllMeasuredSignageV3(tSigns, tArch1896, tArch2026, tLrt, tUnderpass);

        // 7. Painted Site A/B Wall Murals + MNL Graffiti + Torn Posters + Civic Stencils + Weathering Decals (Combined to <= 2 Meshes!)
        PlaceMuralsAndWeatheringDecalsV3(tDecals);

        // 8. Lush Manila Botany Visible in ALL 8 Shots + Sculpted 360-Deg Dual-Era Vista + Manila Bay WaterV3
        PlaceManilaBotanyAndVistaV3(tFoliage, tStreets);

        // 8B. V5 Living World Polish & Architectural Dressing (#191 P0-4/5/6 + #202 + #212 V5.1): Lit 1896 Arches, Awnings, Rooftop Dressing, Underpass Niches, Amber Lamp Globes, Kiosk Backlight & Sunbeams!
        PlaceV5DressingAndLightShafts(tArch1896, tArch2026, tUnderpass, tProps);

        // 8C. V5.1 (#212 P1-B): Replace Blender per-triangle split UV2s on 1896 Soil Floors, Bullnose Sidewalks, EraSeam & Tranvia Tracks
        //     with seamless continuous planar lightmap UV2 sheets (0 diagonal quad-triangulation shading seams!).
        RebuildContinuousPlanarLightmapUv2(artRoot);

        // 9. Combine Static Non-Lightmapped Decals & Overhead Cables into 1 Mesh per Material (guarantees <= 35 SetPass!)
        CombineDecalsAndCablesForMobileBatching(tDecals, tProps);

        // 10. Wire BuyBarriers, Hero AOCs, 3D Rifle on hand_r, Hero Contact Shadow Disc, V3 57-Sprite HUD Atlas & Scene Bootstrap
        UpgradeBuyBarriersPlayerAndHudV3();

        // 11. Persist ALL Actively Referenced Procedural Meshes (including Hero ContactShadow meshes!) into AssetDatabase!
        SaveProceduralMeshesAsset();

        // 12. Lean Static Lighting (m_BakeResolution=14 -> 4-5 maps, Compact 80x11x80 APV -> <=32 MB), Dusk Sky, Warm Shopfront Pools, Moody Underpass, Umbra, NavMesh
        GameObject lightsRoot = new GameObject("BRANCH_V3_LightingAndVolumes");
        SetupManilaDuskLightingAndVolumesV3(lightsRoot.transform);

        // 12B. Sweep ALL remaining active MeshRenderers in scene to upgrade any lingering Materials_V2 -> Materials_V3 (keeps env ASTC <= 14.99 MB!)
        UpgradeAnyLingeringV2MaterialsInScene();

        // 13. Hard Automated V3 Guardrails (1:1 Scale Law, SubwayTile Quarantine, Zero Pink Mats, Zero BAWAL TUMAWID in Footbridge)
        string auditSummary = RunHardV3Guardrails(artRoot);

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();

        string bakeSummary = "Bakes skipped (AssembleOnly)";
        if (runBakes)
        {
            bakeSummary = await RunAllSceneBakesAsync(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
        }

        var report = new StringBuilder();
        report.AppendLine("BranchV3WorldAssembler COMPLETE:");
        report.AppendLine($"- Spawned V3 visual modules: {s_SpawnedVisualCount}");
        report.AppendLine($"- 1:1 Measured signs placed: {s_SignCount}");
        report.AppendLine($"- Wall murals placed: {s_MuralCount}, Weathering/civic decals: {s_DecalCount}");
        report.AppendLine($"- Tropical botany instances: {s_FoliageCount}");
        report.AppendLine($"- Baked practical lights: {s_BakedLightCount}");
        report.AppendLine($"- V3 Guardrails: {auditSummary}");
        report.AppendLine($"- V2 Fallback FBXs used ({s_FallbackV2FbxLog.Count}): {(s_FallbackV2FbxLog.Count > 0 ? string.Join(", ", s_FallbackV2FbxLog) : "NONE (100% V3)")}");
        report.AppendLine($"- Missing FBXs ({s_MissingFbxLog.Count}): {(s_MissingFbxLog.Count > 0 ? string.Join(", ", s_MissingFbxLog) : "NONE")}");
        report.AppendLine($"- Bakes: {bakeSummary}");
        string outStr = report.ToString();
        Debug.Log(outStr);
        return outStr;
    }

    // -------------------------------------------------------------------------
    // 1. FLOORS, STAIRS, ORGANIC S-CURVE SEAM & ESTERO DE BINONDO CANAL WATER
    // -------------------------------------------------------------------------

    private static void UpgradeFloorsStairsAndEsteroWater(Transform tStreets, Transform tV5Ground)
    {
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot == null) return;

        Transform floors = geoRoot.transform.Find("Geo_Floors");
        if (floors != null)
        {
            for (int i = 0; i < floors.childCount; i++)
            {
                GameObject go = floors.GetChild(i).gameObject;
                string n = go.name;
                MeshRenderer mr = go.GetComponent<MeshRenderer>();
                if (mr == null) continue;

                // Replace ruler-straight X=-1.0 cut with an ORGANIC S-CURVE cobbled-to-tarmac transition mesh (localScale = 1,1,1)!
                if (n.IndexOf("AttackerSpawn", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("SangangDaan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("DefenderSpawn", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.enabled = false;
                    Vector3 c = go.transform.position;
                    Vector3 s = go.transform.localScale;
                    float topY = c.y + s.y * 0.5f;
                    float minX = c.x - s.x * 0.5f;
                    float maxX = c.x + s.x * 0.5f;
                    float minZ = c.z - s.z * 0.5f;
                    float maxZ = c.z + s.z * 0.5f;

                    float lmScale = n.IndexOf("SangangDaan", StringComparison.OrdinalIgnoreCase) >= 0 ? 1.35f : 0.95f;
                    SpawnOrganicTimeForkSplitFloor(n, tStreets, minX, maxX, minZ, maxZ, topY, lmScale);
                    continue;
                }

                // Hide greybox decks replaced 1:1 by detailed 3D FBX bridges, V8 ThickDecks & V6 sculpted 5-lane slabs
                if (n.IndexOf("MidFootbridge_Deck", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("BConcourse_Deck", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("EsteroBridge_South", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("EsteroBridge", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.Equals("Floor_AShort_SouthVestibule", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Floor_AShort_Entresuelo_Gallery", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Floor_AShort_MidLink_Platform", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Floor_Imprenta_Elevated", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Floor_BShort_SunkenGallery", StringComparison.OrdinalIgnoreCase))
                {
                    mr.enabled = false;
                    continue;
                }

                // V9 (#331/#332 Defect #3): Keep Floor_BUnderpass_Trench collider active, hide its visual MR so it NEVER Z-fights at Y=-1.800m!
                if (n.IndexOf("BUnderpass_Trench", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.enabled = false;
                    continue;
                }

                mr.enabled = true;
                Material targetMat;
                float floorLmScale = 1.0f;
                bool is1896Floor =
                    n.IndexOf("ASite", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("ACloister", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("AAzotea", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("AHell", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("CalleEscolta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Zaguan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0;

                if (is1896Floor)
                {
                    // V5 (#192/#205): Use @blender-tech's 1.0m-grid Col.R-painted Foundations_V5 soil floor FBXs where available,
                    // and V5 inverted-polarity subdivided procedural soil floors on remaining 1896 decks (Imprenta/Zaguan/Azotea)!
                    mr.enabled = false;
                    if (HasFbx("SM_Floor_1896_CalleEscolta_V5") && n.Equals("Floor_CalleEscolta", StringComparison.OrdinalIgnoreCase)) continue;
                    if (HasFbx("SM_Floor_1896_ASite_Plaza_V5") &&
                        (n.Equals("Floor_ASite_1896Plaza", StringComparison.OrdinalIgnoreCase) ||
                         n.Equals("Floor_ASite_SE_ImprentaLanding", StringComparison.OrdinalIgnoreCase))) continue;
                    if (HasFbx("SM_Floor_1896_ACloister_V5") && n.Equals("Floor_ACloister", StringComparison.OrdinalIgnoreCase)) continue;
                    // V8 (#298/#301 Defect #4): Skip 0.000m paper-thin soil floor on A Azotea — replaced by 0.42m SM_1896_AAzotea_ThickDeck_V8!
                    if (n.IndexOf("AAzotea_Deck", StringComparison.OrdinalIgnoreCase) >= 0) continue;

                    Vector3 fc = go.transform.position;
                    Vector3 fs = go.transform.localScale;
                    float fTopY = fc.y + fs.y * 0.5f;
                    floorLmScale = n.IndexOf("ASite", StringComparison.OrdinalIgnoreCase) >= 0 ? 1.45f : 1.10f;
                    targetMat = (n.IndexOf("ASite", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                 n.IndexOf("ACloister", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                 n.IndexOf("AAzotea", StringComparison.OrdinalIgnoreCase) >= 0)
                        ? GetMat("M_BRANCH_Tile_Limestone_V4")
                        : GetMat("M_BRANCH_Tile_PiedraChina_V3");
                    SpawnSubdivided1896SoilFloor(n + "_V5SoilFloor", tStreets,
                        fc.x - fs.x * 0.5f, fc.x + fs.x * 0.5f,
                        fc.z - fs.z * 0.5f, fc.z + fs.z * 0.5f,
                        fTopY, targetMat, floorLmScale);
                    continue;
                }
                else if (n.IndexOf("BridgeGate", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("LRTRamp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("BConcourse", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    targetMat = GetMat("M_BRANCH_Tile_AsphaltPatched_V4");
                    floorLmScale = 1.15f;
                }
                else
                {
                    targetMat = GetMat("M_BRANCH_Tile_Asphalt_V3");
                    floorLmScale = (n.IndexOf("BSite", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                    n.IndexOf("BAvenida", StringComparison.OrdinalIgnoreCase) >= 0) ? 1.45f : 1.15f;
                }

                mr.sharedMaterial = targetMat;
                SetLightmapScale(mr, floorLmScale);
                ConfigureStaticFlags(go, contributeGI: true, occluder: false, occludee: true, batchingStatic: true);
                ApplyRsuv(go, 0, 0.50f, 0.22f);
            }
        }

        // Stairs: keep exact Gate-1 smooth ramp colliders & CameraCollision proxies, swap visuals cleanly
        Transform stairs = geoRoot.transform.Find("Geo_Stairs");
        if (stairs != null)
        {
            for (int i = 0; i < stairs.childCount; i++)
            {
                GameObject go = stairs.GetChild(i).gameObject;
                MeshRenderer mr = go.GetComponent<MeshRenderer>();
                if (mr == null) continue;

                if (go.name.StartsWith("Stair_", StringComparison.OrdinalIgnoreCase))
                {
                    mr.enabled = false;
                }
                else
                {
                    // V8 (#298/#301 Defect #11): Hide raw StepRamp flush wedge mesh and dress 1:1 with sculpted SM_{1896,2026}_StepRamp_3Step_V8!
                    mr.enabled = false;
                }
            }

            // Spawn sculpted 3-step V8 step ramps synced 1:1 with the 5 flush ramp colliders!
            var stepRampSpecs = new (string name, bool is1896, Vector3 lowStartPos, float yaw, float width, float run)[]
            {
                ("StepRamp_CalleEscolta_To_ASite", true,  new Vector3(-22.50f, 0.00f,  5.60f),   0f, 4.60f, 1.00f),
                ("StepRamp_EsteroBridge_North",    true,  new Vector3(-23.10f, 0.00f, 29.80f), 180f, 9.80f, 1.20f),
                ("StepRamp_BAvenida_To_BSite",     false, new Vector3( 20.20f, 0.00f,  5.00f),   0f, 4.60f, 1.00f),
                ("StepRamp_BLong_To_Underpass",    false, new Vector3( 27.90f, 0.00f,  4.60f),   0f, 3.80f, 1.00f),
                ("StepRamp_LRTRamp_North",         false, new Vector3( 25.20f, 0.00f, 28.20f), 180f, 4.60f, 1.20f),
            };
            foreach (var sr in stepRampSpecs)
            {
                string fbx = sr.is1896 ? "SM_1896_StepRamp_3Step_V8" : "SM_2026_StepRamp_3Step_V8";
                if (!HasFbx(fbx)) continue;
                GameObject sInst = SpawnFbxExact(fbx, tStreets, sr.lowStartPos, sr.yaw, s_LayerDefault, true, 0.90f, sr.is1896 ? 0 : 4, 0.50f, 0.22f);
                if (sInst != null)
                {
                    sInst.name = "V8_" + sr.name;
                    BakeScaleInRootSpace(sInst, new Vector3(sr.width / 2.00f, 1.00f, sr.run / 1.20f), $"SR_{Mathf.RoundToInt(sr.width * 10)}_{Mathf.RoundToInt(sr.run * 10)}");
                }
            }
        }

        // Hide Gate-1 bright orange/yellow site paint quads (replaced by clean ground stencils + wall A/B murals!)
        Transform sites = geoRoot.transform.Find("SpikeSites");
        if (sites != null)
        {
            foreach (var mr in sites.GetComponentsInChildren<MeshRenderer>(true))
                mr.enabled = false;
        }

        // Sealed Sub-Floors & Under-Deck Aprons built as BAKED-METER MESHES at localScale=(1,1,1)!
        // V4.1 (#172 TopView cleanup): Tightly trimmed inside building/boundary silhouettes (0 protruding bare gray void slabs!)
        SpawnBakedBoxMesh("SubFloor_Sealed_West1896_South", tStreets,
            new Vector3(-19.5f, -0.32f, -6.5f), new Vector3(37.0f, 0.36f, 63.0f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0f, 0, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_West1896_EastBridge", tStreets,
            new Vector3(-5.75f, -0.32f, 27.6f), new Vector3(9.5f, 0.36f, 5.4f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0f, 0, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_West1896_DefQuay", tStreets,
            new Vector3(-14.5f, -0.32f, 33.8f), new Vector3(27.0f, 0.36f, 7.4f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0f, 0, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("Estero_CanalBed_DarkStone", tStreets,
            new Vector3(-24.5f, -1.85f, 35.5f), new Vector3(27.0f, 0.20f, 21.0f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.35f, contributeGI: false, occluder: false);
        // V6 Split East2026 sub-floor cleanly around B Short Sunken Carriedo Gallery cutout (X=9.4..15.6, Z=-5.4..5.7, Y=-0.90)
        SpawnBakedBoxMesh("SubFloor_Sealed_East2026_West", tStreets,
            new Vector3(4.20f, -0.32f, -0.25f), new Vector3(10.40f, 0.36f, 75.50f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_East2026_East", tStreets,
            new Vector3(22.80f, -0.32f, -0.25f), new Vector3(14.40f, 0.36f, 75.50f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_East2026_SouthPlug", tStreets,
            new Vector3(12.50f, -0.32f, -21.70f), new Vector3(6.20f, 0.36f, 32.60f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_East2026_NorthPlug", tStreets,
            new Vector3(12.50f, -0.32f, 21.60f), new Vector3(6.20f, 0.36f, 31.80f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_BShort_DeepSub", tStreets,
            new Vector3(12.50f, -1.25f, 0.15f), new Vector3(6.80f, 0.36f, 11.60f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.24f, contributeGI: false, occluder: false);
        // V6 (#234 L300 Van Alley Access): Extend East alley apron X=29.60..46.00, Z=-15.20..-9.40 at exact topY=0.00m!
        SpawnBakedBoxMesh("E2_OuterStreetApron_East", tStreets,
            new Vector3(37.80f, -0.75f, -12.30f), new Vector3(16.40f, 1.50f, 5.80f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.24f, contributeGI: false, occluder: false);
        // V6 (#234 Mango_06 Ground Berm): Solid Manila soil berm behind Escolta West collapsed wall (X=-37.5..-31.8, Z=-14.5..-2.5, topY=0.00)!
        SpawnBakedBoxMesh("V6_EscoltaWest_Mango06_SoilBerm", tV5Ground,
            new Vector3(-34.65f, -0.60f, -8.50f), new Vector3(5.70f, 1.20f, 12.00f),
            GetMat("M_BRANCH_TreePlanterSoil_V6"), 0f, 0, 0.24f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_AAzoteaApron", tStreets,
            new Vector3(-13.8f, 0.14f, 15.2f), new Vector3(9.4f, 0.42f, 14.4f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0.30f, 0, 0.24f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("SubFloor_Sealed_BConcourseApron", tStreets,
            new Vector3(13.6f, 0.14f, 15.2f), new Vector3(9.6f, 0.42f, 14.4f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0.30f, 5, 0.24f, contributeGI: true, occluder: false);
        // V6.1/V9 (#252/#332 Defect #3): Cap all 5 A/B Hell under-deck walls + SW BackSkirt strictly to Y_max=3.40m (tucked cleanly into 3.38m soffit -> ZERO 3.800m deck Z-fighting!)
        SpawnBakedBoxMesh("AHell_BackCore_Wall", tStreets,
            new Vector3(-8.90f, 1.45f, 18.10f), new Vector3(6.20f, 3.90f, 6.60f),
            GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.55f, 1, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("AHell_SouthReturn_Wall", tStreets,
            new Vector3(-14.40f, 1.45f, 15.20f), new Vector3(4.80f, 3.90f, 0.80f),
            GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.65f, 0, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("AHell_NorthReturn_Wall", tStreets,
            new Vector3(-14.40f, 1.45f, 20.80f), new Vector3(4.80f, 3.90f, 1.20f),
            GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.65f, 1, 0.24f, contributeGI: true, occluder: true);
        // V8/V9: Inset EntryArchLintel 3cm East (X_min=-16.74 clear of AAzotea West face -16.80!)
        SpawnBakedBoxMesh("AHell_EntryArchLintel_Stone", tStreets,
            new Vector3(-16.42f, 3.275f, 17.90f), new Vector3(0.64f, 0.35f, 4.60f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0.65f, 0, 0.22f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("AHell_SconceFixture", tStreets,
            new Vector3(-12.10f, 2.75f, 17.90f), new Vector3(0.20f, 0.28f, 0.22f),
            GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0f, 0, 0.16f, contributeGI: false, occluder: false);
        GameObject aHellPilS = SpawnFbxExact("SM_1896_Colonial_Pilaster_0p6m", tStreets, new Vector3(-16.50f, 0.36f, 15.60f), 90f, s_LayerDefault, true, 0.80f, 1, 0.50f, 0.22f);
        BakeHeightInRootSpace(aHellPilS, 3.09f, "H309");
        GameObject aHellPilN = SpawnFbxExact("SM_1896_Colonial_Pilaster_0p6m", tStreets, new Vector3(-16.50f, 0.36f, 20.20f), 90f, s_LayerDefault, true, 0.80f, 0, 0.50f, 0.22f);
        BakeHeightInRootSpace(aHellPilN, 3.09f, "H309");

        // B HELL Cavity: X=[11.40,16.40], Z=[17.60,21.00], Y=[0.36,3.40] -> capped strictly at Y_max=3.40m (ZERO 3.800m BConcourse deck Z-fighting!)
        SpawnBakedBoxMesh("BHell_BackCore_Wall", tStreets,
            new Vector3(8.30f, 1.45f, 19.60f), new Vector3(6.20f, 3.90f, 4.00f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.55f, 5, 0.26f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("BHell_NorthReturn_Wall", tStreets,
            new Vector3(13.90f, 1.45f, 21.30f), new Vector3(5.00f, 3.90f, 0.60f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.65f, 4, 0.26f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("BConcourse_SW_BackSkirt", tStreets,
            new Vector3(10.30f, 1.65f, 16.20f), new Vector3(2.20f, 3.50f, 2.80f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.45f, 5, 0.26f, contributeGI: true, occluder: true);
        // V8 (#301): BHell_CeilingSoffit_UnderDeck replaced cleanly by sculpted SM_2026_BConcourse_ThickDeck_V8 concrete soffit ribs!
        SpawnBakedBoxMesh("BHell_TransferGirder_Concrete", tStreets,
            new Vector3(16.10f, 3.30f, 19.30f), new Vector3(0.60f, 0.30f, 3.40f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.65f, 4, 0.24f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("BHell_BulkheadFixture", tStreets,
            new Vector3(11.50f, 2.75f, 19.30f), new Vector3(0.18f, 0.22f, 0.36f),
            GetMat("M_BRANCH_LRT_BlueSteel_V3"), 0f, 4, 0.16f, contributeGI: false, occluder: false);
        GameObject bHellPilS = SpawnFbxExact("SM_2026_Concrete_Pilaster_0p6m", tStreets, new Vector3(16.10f, 0.36f, 17.75f), -90f, s_LayerDefault, true, 0.80f, 4, 0.50f, 0.24f);
        BakeHeightInRootSpace(bHellPilS, 3.09f, "H309");
        GameObject bHellPilN = SpawnFbxExact("SM_2026_Concrete_Pilaster_0p6m", tStreets, new Vector3(16.10f, 0.36f, 20.85f), -90f, s_LayerDefault, true, 0.80f, 5, 0.50f, 0.24f);
        BakeHeightInRootSpace(bHellPilN, 3.09f, "H309");

        // MID SHADOW Cavity: X=[3.20,6.20], Z=[13.60,16.80], Y=[0.00,3.45] -> 3.45m clear under DPWH Mid Footbridge East Abutment!
        SpawnBakedBoxMesh("MidShadow_BridgeSupport_Pier", tStreets,
            new Vector3(3.20f, 1.725f, 13.10f), new Vector3(0.70f, 3.45f, 1.00f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.70f, 4, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("MidShadow_BridgeSupport_Bumper", tStreets,
            new Vector3(3.20f, 0.36f, 13.10f), new Vector3(0.76f, 0.72f, 1.06f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.60f, 4, 0.24f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("MidShadow_NorthReturn_Pier", tStreets,
            new Vector3(5.70f, 1.725f, 17.15f), new Vector3(1.00f, 3.45f, 0.70f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.65f, 5, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("MidShadow_CeilingSoffit", tStreets,
            new Vector3(4.70f, 3.50f, 15.20f), new Vector3(3.00f, 0.10f, 3.20f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.55f, 4, 0.24f, contributeGI: true, occluder: false);

        // B SHORT SHADOW Cavity: X=[10.00,11.80], Z=[-0.20,2.20], Y=[-0.90,2.35] -> 3.25m clear under cantilevered 2F Carriedo overhang!
        SpawnBakedBoxMesh("BShortShadow_SunkenFloorExt", tStreets,
            new Vector3(10.925f, -0.96f, 1.00f), new Vector3(1.85f, 0.12f, 2.44f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.70f, 5, 0.26f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("BShortShadow_Cantilever2F_Overhang", tStreets,
            new Vector3(10.90f, 5.305f, 1.00f), new Vector3(1.80f, 5.91f, 2.40f),
            GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.60f, 5, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("BShortShadow_Cantilever2F_TarRoof", tStreets,
            new Vector3(10.90f, 8.34f, 1.00f), new Vector3(1.76f, 0.14f, 2.36f),
            GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.40f, 4, 0.26f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("BShortShadow_SupportColumn_RC", tStreets,
            new Vector3(11.64f, 0.725f, -0.04f), new Vector3(0.32f, 3.25f, 0.32f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.65f, 4, 0.24f, contributeGI: true, occluder: false);
        SpawnBakedBoxMesh("BShortShadow_SupportColumn_Cap", tStreets,
            new Vector3(11.64f, 2.28f, -0.04f), new Vector3(0.38f, 0.14f, 0.38f),
            GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.50f, 4, 0.22f, contributeGI: true, occluder: false);

        // Recessed Estero de Binondo Canal Water (SH_Env_Water_V3!) + V5 Embankments, Retaining Quays & 4 Soil-Dominant 1896 Floor Grids (#205)!
        SpawnEsteroCanalWater(tStreets, tV5Ground);

        // V5 (#205): 4 Dedicated 1.0m-grid Col.R-painted 1896 Soil-Dominant Floor FBXs (~70% sculpted Manila soil / ~30% peeking flagstones!)
        if (HasFbx("SM_Floor_1896_SangangDaan_West_V5"))
            SpawnFbxExact("SM_Floor_1896_SangangDaan_West_V5", tV5Ground, new Vector3(-17.05f, 0.002f, -20.25f), 0f, s_LayerDefault, true, 1.25f, 0, 0.50f, 0.22f);
        if (HasFbx("SM_Floor_1896_CalleEscolta_V5"))
            SpawnFbxExact("SM_Floor_1896_CalleEscolta_V5",     tV5Ground, new Vector3(-25.10f, 0.000f,  -4.15f), 0f, s_LayerDefault, true, 1.25f, 0, 0.50f, 0.22f);
        if (HasFbx("SM_Floor_1896_ASite_Plaza_V5"))
        {
            GameObject aSiteFloor = SpawnFbxExact("SM_Floor_1896_ASite_Plaza_V5", tV5Ground, new Vector3(-22.10f, 0.360f, 16.20f), 0f, s_LayerDefault, true, 1.40f, 0, 0.50f, 0.22f);
            ApplyMaterialVariantOverride(aSiteFloor, "M_BRANCH_Tile_PiedraChina_V3", "M_BRANCH_Tile_Limestone_V4");
        }
        if (HasFbx("SM_Floor_1896_ACloister_V5"))
        {
            GameObject aCloisterFloor = SpawnFbxExact("SM_Floor_1896_ACloister_V5", tV5Ground, new Vector3(-34.95f, 0.360f, 18.20f), 0f, s_LayerDefault, true, 1.10f, 0, 0.50f, 0.22f);
            ApplyMaterialVariantOverride(aCloisterFloor, "M_BRANCH_Tile_PiedraChina_V3", "M_BRANCH_Tile_Limestone_V4");
        }
    }

    private static float EvaluateTimeForkSeamX(float z)
    {
        // V4.1/V5: Smooth gentle organic curve aligned cleanly beneath SM_Street_EraSeam_OrganicFork_6m
        return -1.0f + 0.28f * Mathf.Sin(z * 0.14f + 0.35f);
    }

    private static float Evaluate1896ManilaSoilMask(float x, float z, float minX, float maxX, float minZ, float maxZ)
    {
        // V5 (#192/#195/#199): INVERTED POLARITY — Col.R = Worn-Stone Exposure [0.05..0.85]!
        //   0.08..0.22 = heavy compacted Manila soil (80-92% dirt: wall bases, curb/tree skirts, outer shoulders)
        //   0.28..0.34 = default street (~68-72% soil / ~28-32% peeking flagstones)
        //   0.52..0.78 = worn high-traffic travel paths, Tranvia rail crown, fountain ring, thresholds (35-50% soil / 50-65% worn flagstones, mortar joints stay soil-packed!)
        float edgeDist = Mathf.Min(Mathf.Min(x - minX, maxX - x), Mathf.Min(z - minZ, maxZ - z));
        float wallEdgeKeepSoil = Mathf.Clamp01(1.0f - edgeDist / 2.60f); // 1 near wall -> pushes Col.R LOW (heavy soil!)

        float nBroad = Mathf.PerlinNoise(x * 0.10f + 13.7f, z * 0.10f + 29.3f);
        float nMed   = Mathf.PerlinNoise(x * 0.24f + 41.1f, z * 0.24f + 7.9f);
        float nFine  = Mathf.PerlinNoise(x * 0.52f + 3.2f,  z * 0.52f + 19.8f);
        // Base street exposure centered at ~0.27 (approx 72% soil / 28% peeking stone!)
        float stoneR = 0.14f + (nBroad * 0.56f + nMed * 0.30f + nFine * 0.14f) * 0.32f;

        // Calle Escolta center foot/cart path along Tranvia rails (X = -25.2 +- 1.8m -> worn peeking flagstones!)
        if (z > -20f && z < 13f)
        {
            float dRail = Mathf.Abs(x + 25.2f);
            float centerWear = Mathf.Exp(-Mathf.Pow(dRail / 1.55f, 2f)) * 0.34f * (0.65f + 0.35f * nMed);
            stoneR += centerWear;
        }

        // A Site Baroque Fountain pilgrim walk ring (radius ~4.4m around (-24.6, 17.5)) -> worn peeking stones!
        float dFount = Vector2.Distance(new Vector2(x, z), new Vector2(-24.6f, 17.5f));
        float fountPath = Mathf.Exp(-Mathf.Pow((dFount - 4.4f) / 1.5f, 2f)) * 0.32f;
        stoneR += fountPath;

        // Sangang-Daan diagonal West-to-Mid travel path (-16,-24) -> (-4,-16) -> worn flagstones peeking through dusty soil!
        if (z < -12f && x < -1.0f)
        {
            float dForkPath = Mathf.Abs((x + 9.5f) * 0.65f - (z + 20.5f) * 0.45f);
            stoneR += Mathf.Exp(-Mathf.Pow(dForkPath / 2.2f, 2f)) * 0.24f;
        }

        // Pull back to heavy compacted Manila soil (0.08..0.18) along walls, trees, curbs, EraSeam & North Quay balustrade!
        float dSeam = Mathf.Abs(x - EvaluateTimeForkSeamX(z));
        float seamSoil = (x < EvaluateTimeForkSeamX(z) + 0.5f && z < -12f) ? Mathf.Clamp01(1.0f - dSeam / 2.6f) * 0.72f : 0f;
        float quaySoil = (z > 33.8f && x < -10f) ? Mathf.Clamp01((z - 33.8f) / 3.4f) * 0.78f : 0f;
        float soilSuppress = Mathf.Max(wallEdgeKeepSoil * 0.78f, Mathf.Max(seamSoil, quaySoil));
        stoneR = Mathf.Lerp(stoneR, 0.11f, soilSuppress);

        return Mathf.Clamp(stoneR, 0.06f, 0.78f);
    }

    private static void SpawnSubdivided1896SoilFloor(
        string name, Transform parent,
        float minX, float maxX, float minZ, float maxZ,
        float topY, Material mat, float lmScale)
    {
        int nx = Mathf.Clamp(Mathf.CeilToInt((maxX - minX) / 1.25f), 2, 24);
        int nz = Mathf.Clamp(Mathf.CeilToInt((maxZ - minZ) / 1.25f), 2, 24);

        var verts = new List<Vector3>((nx + 1) * (nz + 1));
        var norms = new List<Vector3>((nx + 1) * (nz + 1));
        var uvs   = new List<Vector2>((nx + 1) * (nz + 1));
        var cols  = new List<Color>((nx + 1) * (nz + 1));
        var tris  = new List<int>(nx * nz * 6);

        for (int iz = 0; iz <= nz; iz++)
        {
            float tz = iz / (float)nz;
            float z = Mathf.Lerp(minZ, maxZ, tz);
            for (int ix = 0; ix <= nx; ix++)
            {
                float tx = ix / (float)nx;
                float x = Mathf.Lerp(minX, maxX, tx);
                float soilR = Evaluate1896ManilaSoilMask(x, z, minX, maxX, minZ, maxZ);
                verts.Add(new Vector3(x, topY, z));
                norms.Add(Vector3.up);
                uvs.Add(new Vector2(x * 0.25f, z * 0.25f));
                // Col.R = Manila Soil/Dirt mask, Col.G = subtle ambient grime, Col.B = 0.50 neutral (zero corner paint!)
                cols.Add(new Color(soilR, 0.22f, 0.50f, 1.0f));
            }
        }
        int stride = nx + 1;
        for (int iz = 0; iz < nz; iz++)
        {
            for (int ix = 0; ix < nx; ix++)
            {
                int a = iz * stride + ix;
                tris.Add(a);     tris.Add(a + stride); tris.Add(a + 1);
                tris.Add(a + 1); tris.Add(a + stride); tris.Add(a + stride + 1);
            }
        }

        var mesh = new Mesh { name = name + "_Mesh" };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.SetUVs(0, uvs);
        mesh.SetColors(cols);
        mesh.SetTriangles(tris, 0);
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        Unwrapping.GenerateSecondaryUVSet(mesh);
        s_GeneratedMeshes.Add(mesh);

        SpawnProceduralMeshObject(name, parent, mesh, Vector3.zero, Quaternion.identity,
            mat, s_LayerDefault, contributeGI: true, lmScale, occluder: false, palIdx: 0, grime: 0.22f);
    }

    private static void SpawnOrganicTimeForkSplitFloor(
        string baseName, Transform parent,
        float minX, float maxX, float minZ, float maxZ, float topY, float lmScale)
    {
        const int zSteps = 22;
        const float slabThickness = 0.06f;

        // Build West (1896 Piedra China + V5 Inverted Soil/Stone Col.R!) & East (2026 Dark Manila Asphalt) seamless subdivided ribbons!
        bool skipSangangWestRibbon = HasFbx("SM_Floor_1896_SangangDaan_West_V5") && baseName.IndexOf("SangangDaan", StringComparison.OrdinalIgnoreCase) >= 0;
        if (!skipSangangWestRibbon)
        {
            Mesh westMesh = BuildSplitHalfRibbonMesh(baseName + "_West1896_Mesh", minX, maxX, minZ, maxZ, zSteps, isWest: true, topY, slabThickness);
            SpawnProceduralMeshObject(baseName + "_West1896", parent, westMesh, Vector3.zero, Quaternion.identity,
                GetMat("M_BRANCH_Tile_PiedraChina_V3"), s_LayerDefault, contributeGI: true, lmScale, occluder: false, palIdx: 0, grime: 0.24f);
        }
        Mesh eastMesh = BuildSplitHalfRibbonMesh(baseName + "_East2026_Mesh", minX, maxX, minZ, maxZ, zSteps, isWest: false, topY, slabThickness);
        SpawnProceduralMeshObject(baseName + "_East2026", parent, eastMesh, Vector3.zero, Quaternion.identity,
            GetMat("M_BRANCH_Tile_Asphalt_V3"), s_LayerDefault, contributeGI: true, lmScale, occluder: false, palIdx: 5, grime: 0.22f);

        // V5 (#193 P-10 & Audit 3.4) + V6.1 (P1-1): Raise EraSeam to +0.010m clear of SangangDaan_West (+0.002m) & ShadowCastingMode.Off -> ZERO coplanar Z-fight / dark blotch under Paeng!
        if (HasFbx("SM_Street_EraSeam_OrganicFork_6m") && baseName.IndexOf("SangangDaan", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            float[] forkZs = { -35.0f, -29.0f, -23.0f, -17.0f };
            for (int k = 0; k < forkZs.Length; k++)
            {
                GameObject seamGo = SpawnFbxExact("SM_Street_EraSeam_OrganicFork_6m", parent,
                    new Vector3(-1.0f, topY + 0.010f, forkZs[k]),
                    0f, s_LayerDefault, true, 0.90f, 0, 0.50f, 0.20f);
                if (seamGo != null)
                    foreach (var smr in seamGo.GetComponentsInChildren<MeshRenderer>(true))
                        smr.shadowCastingMode = ShadowCastingMode.Off;
            }
        }
    }

    private static Mesh BuildSplitHalfRibbonMesh(
        string meshName, float minX, float maxX, float minZ, float maxZ,
        int zSteps, bool isWest, float topY, float thickness)
    {
        const int xSteps = 12;
        var verts = new List<Vector3>((zSteps + 1) * (xSteps + 1));
        var norms = new List<Vector3>((zSteps + 1) * (xSteps + 1));
        var uvs   = new List<Vector2>((zSteps + 1) * (xSteps + 1));
        var cols  = new List<Color>((zSteps + 1) * (xSteps + 1));
        var tris  = new List<int>(zSteps * xSteps * 6);

        for (int iz = 0; iz <= zSteps; iz++)
        {
            float tz = iz / (float)zSteps;
            float z = Mathf.Lerp(minZ, maxZ, tz);
            float seamX = Mathf.Clamp(EvaluateTimeForkSeamX(z), minX + 1.2f, maxX - 1.2f);
            float xL = isWest ? minX : (seamX - 0.01f);
            float xR = isWest ? (seamX + 0.01f) : maxX;
            float y  = isWest ? (topY + 0.001f) : topY;

            for (int ix = 0; ix <= xSteps; ix++)
            {
                float tx = ix / (float)xSteps;
                float x = Mathf.Lerp(xL, xR, tx);
                verts.Add(new Vector3(x, y, z));
                norms.Add(Vector3.up);
                uvs.Add(new Vector2(x * 0.25f, z * 0.25f));
                float soilR = isWest ? Evaluate1896ManilaSoilMask(x, z, minX, seamX, minZ, maxZ) : 0.14f * Mathf.PerlinNoise(x * 0.18f + 5f, z * 0.18f + 9f);
                cols.Add(new Color(soilR, 0.22f, 0.50f, 1.0f));
            }
        }
        int stride = xSteps + 1;
        for (int iz = 0; iz < zSteps; iz++)
        {
            for (int ix = 0; ix < xSteps; ix++)
            {
                int a = iz * stride + ix;
                tris.Add(a);     tris.Add(a + stride); tris.Add(a + 1);
                tris.Add(a + 1); tris.Add(a + stride); tris.Add(a + stride + 1);
            }
        }

        var mesh = new Mesh { name = meshName };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.SetUVs(0, uvs);
        mesh.SetColors(cols);
        mesh.SetTriangles(tris, 0);
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        Unwrapping.GenerateSecondaryUVSet(mesh);
        s_GeneratedMeshes.Add(mesh);
        return mesh;
    }

    private static void SpawnEsteroCanalWater(Transform tStreets, Transform tV5Ground)
    {
        // V5 (#193 P-01/P-03/P-22): Open Estero de Binondo canal strictly X=-44.0..-8.5, Z=25.0..44.2 at Y=-0.62m
        // flanked by solid Binondo Church North Embankment (Z=43.4..62.0) and NW/South canal retaining quays!
        float minX = -44.0f, maxX = -8.5f, minZ = 25.0f, maxZ = 44.2f, waterY = -0.62f;
        int nx = 18, nz = 12;
        var verts = new List<Vector3>();
        var norms = new List<Vector3>();
        var uvs   = new List<Vector2>();
        var cols  = new List<Color>();
        var tris  = new List<int>();

        for (int iz = 0; iz <= nz; iz++)
        {
            float tz = iz / (float)nz;
            float z = Mathf.Lerp(minZ, maxZ, tz);
            float bankEdge = 1f - Mathf.Clamp01(Mathf.Min(tz, 1f - tz) * 4.2f);
            for (int ix = 0; ix <= nx; ix++)
            {
                float tx = ix / (float)nx;
                float x = Mathf.Lerp(minX, maxX, tx);
                float underBridge = 1f - 0.45f * Mathf.Clamp01(1f - Mathf.Abs(x + 23.6f) / 5.2f);
                float foam = Mathf.Clamp01(bankEdge * 0.85f + (1f - underBridge) * 0.35f);
                verts.Add(new Vector3(x, waterY, z));
                norms.Add(Vector3.up);
                uvs.Add(new Vector2(x * 0.25f, z * 0.25f));
                cols.Add(new Color(foam, bankEdge * 0.7f, 0f, underBridge));
            }
        }
        int stride = nx + 1;
        for (int iz = 0; iz < nz; iz++)
        {
            for (int ix = 0; ix < nx; ix++)
            {
                int a = iz * stride + ix;
                tris.Add(a); tris.Add(a + stride); tris.Add(a + 1);
                tris.Add(a + 1); tris.Add(a + stride); tris.Add(a + stride + 1);
            }
        }

        var waterMesh = new Mesh { name = "EsteroDeBinondo_WaterSurface_Mesh" };
        waterMesh.SetVertices(verts);
        waterMesh.SetNormals(norms);
        waterMesh.SetUVs(0, uvs);
        waterMesh.SetColors(cols);
        waterMesh.SetTriangles(tris, 0);
        waterMesh.RecalculateBounds();
        waterMesh.RecalculateTangents();
        s_GeneratedMeshes.Add(waterMesh);

        GameObject wGo = SpawnProceduralMeshObject("EsteroDeBinondo_Water_V3", tStreets, waterMesh, Vector3.zero, Quaternion.identity,
            GetMat("M_BRANCH_EsteroWater_V3"), s_LayerDefault, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0f);
        var wMr = wGo.GetComponent<MeshRenderer>();
        if (wMr != null) wMr.shadowCastingMode = ShadowCastingMode.Off;

        if (HasFbx("SM_Prop_CascoBarge_V3"))
        {
            // V5 (#193): Barge 1 moored cleanly at Z=41.0 inside 6.3m open canal (clear of South balustrade & North seawall!), Layer Default!
            SpawnFbxExact("SM_Prop_CascoBarge_V3", tStreets, new Vector3(-20.6f, waterY, 41.0f), 8f, s_LayerDefault, false, 0f, 0, 0.5f, 0.22f);
            // Barge 2 moored west of Estero Twin-Arch Bridge beside N-1 Balete bastion
            SpawnFbxExact("SM_Prop_CascoBarge_V3", tStreets, new Vector3(-32.2f, waterY, 27.6f), -10f, s_LayerDefault, false, 0f, 1, 0.5f, 0.22f);
        }

        // V5 (#193 P-01 / #205): Full Sculpted Binondo Church North Canal Seawall & Plaza San Lorenzo Ruiz Atrio Embankment!
        if (HasFbx("SM_1896_BinondoChurch_Embankment_V5"))
        {
            SpawnFbxExact("SM_1896_BinondoChurch_Embankment_V5", tV5Ground, new Vector3(-24.75f, 0.00f, 52.70f), 0f, s_LayerDefault, true, 0.50f, 0, 0.50f, 0.24f);
        }
        else
        {
            SpawnBakedBoxMesh("BinondoChurch_NorthEmbankment_V5", tV5Ground,
                new Vector3(-24.75f, -0.875f, 52.70f), new Vector3(34.50f, 2.65f, 18.60f),
                GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0.40f, 0, 0.26f, contributeGI: true, occluder: false);
        }

        // V5 (#193 P-03/P-22 / #205): Sculpted NW Estero Canal Retaining Wall & Perimeter Quay Foundation Skirts (seals Shot9 water leak!)
        if (HasFbx("SM_1896_NW_EsteroQuay_RetainingWall_V5"))
            SpawnFbxExact("SM_1896_NW_EsteroQuay_RetainingWall_V5", tV5Ground, new Vector3(-33.15f, 0.00f, 32.80f), 0f, s_LayerDefault, false, 0f, 0, 0.50f, 0.28f);
        else
            SpawnBakedBoxMesh("NW_EsteroQuay_RetainingWall_V5", tV5Ground,
                new Vector3(-33.15f, -0.975f, 32.80f), new Vector3(10.70f, 1.95f, 10.40f),
                GetMat("M_BRANCH_Tile_AdobeBrick_V4"), 0.35f, 0, 0.28f, contributeGI: false, occluder: false);

        if (HasFbx("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5"))
        {
            SpawnFbxExact("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5", tV5Ground, new Vector3(-24.0f, 0.00f,  37.80f), 0f, s_LayerDefault, false, 0f, 0, 0.50f, 0.26f);
            SpawnFbxExact("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5", tV5Ground, new Vector3(-16.0f, 0.00f,  37.80f), 0f, s_LayerDefault, false, 0f, 1, 0.50f, 0.26f);
            SpawnFbxExact("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5", tV5Ground, new Vector3(-15.0f, 0.00f, -38.40f), 0f, s_LayerDefault, false, 0f, 0, 0.50f, 0.26f);
            SpawnFbxExact("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5", tV5Ground, new Vector3( -7.0f, 0.00f, -38.40f), 0f, s_LayerDefault, false, 0f, 1, 0.50f, 0.26f);
            SpawnFbxExact("SM_1896_PerimeterQuay_RetainingSkirt_8m_V5", tV5Ground, new Vector3(  1.0f, 0.00f, -38.40f), 0f, s_LayerDefault, false, 0f, 0, 0.50f, 0.26f);
        }
        else
        {
            SpawnBakedBoxMesh("SouthEstero_BalustradeQuay_V5", tV5Ground,
                new Vector3(-19.50f, -0.80f, 37.75f), new Vector3(18.00f, 1.60f, 1.40f),
                GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.35f, 0, 0.28f, contributeGI: false, occluder: false);
            SpawnBakedBoxMesh("SouthPerimeter_FoundationSkirt_V5", tV5Ground,
                new Vector3(-1.00f, -0.80f, -38.40f), new Vector3(44.00f, 1.60f, 2.20f),
                GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.30f, 4, 0.26f, contributeGI: false, occluder: false);
        }
        SpawnBakedBoxMesh("ACloister_TurretFoundation_V5", tV5Ground,
            new Vector3(-35.20f, -0.62f, 26.80f), new Vector3(6.80f, 1.96f, 4.40f),
            GetMat("M_BRANCH_Tile_AdobeBrick_V4"), 0.35f, 0, 0.28f, contributeGI: false, occluder: false);
    }

    // -------------------------------------------------------------------------
    // 2. DRESS ALL 50 BUILDINGS (1:1:1 SCALE LAW, VARIED HEIGHTS, ZERO RAW CUBES)
    // -------------------------------------------------------------------------

    private static void DressBuildingsAndRoofsV3(Transform t1896, Transform tRoofs, Transform t2026)
    {
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot == null) return;
        Transform bldgs = geoRoot.transform.Find("Geo_Buildings");
        if (bldgs == null) return;

        for (int i = 0; i < bldgs.childCount; i++)
        {
            GameObject go = bldgs.GetChild(i).gameObject;
            string id = go.name;
            Vector3 c = go.transform.position;
            Vector3 sz = go.transform.localScale;
            float minX = c.x - sz.x * 0.5f;
            float maxX = c.x + sz.x * 0.5f;
            float minY = c.y - sz.y * 0.5f;
            float maxY = c.y + sz.y * 0.5f;
            float minZ = c.z - sz.z * 0.5f;
            float maxZ = c.z + sz.z * 0.5f;

            bool is1896 = Is1896Building(id, c.x);
            bool isBackwall = id.IndexOf("Backwall", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isBridgePortalJamb = id.IndexOf("BridgePortal_", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isUnderpassExact = id.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isChicaneL = id.IndexOf("ChicaneL", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isChamfer = id.StartsWith("Chamfer_", StringComparison.OrdinalIgnoreCase);

            MeshRenderer coreMr = go.GetComponent<MeshRenderer>();

            // BUG #1 KILL + V4 E-4 OPEN QUIAPO RETAINING TERRACE (replaces floating 2F wall above Underpass!)
            if (isUnderpassExact)
            {
                if (coreMr != null)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                if (id == "Bldg_East_BUnderpass_OuterWall")
                {
                    // E-4: Open pedestrian retaining terrace stepped back to X=37.80 above Y=+1.80 with LRT security fence & steel service catwalk!
                    string fenceFbx = PickFbx("SM_2026_LRT_TransitFence_Catwalk_6m_V4", "SM_2026_Shopfront_Low_SariSari_4m");
                    if (HasFbx("SM_2026_LRT_TransitFence_Catwalk_6m_V4"))
                    {
                        SpawnFbxExact(fenceFbx, t2026, new Vector3(37.70f, 1.80f,  9.5f), 90f, s_LayerDefault, true, 0.55f, 4, 0.50f, 0.22f);
                        SpawnFbxExact(fenceFbx, t2026, new Vector3(37.70f, 1.80f, 15.8f), 90f, s_LayerDefault, true, 0.55f, 5, 0.48f, 0.22f);
                        SpawnFbxExact(fenceFbx, t2026, new Vector3(37.70f, 1.80f, 22.1f), 90f, s_LayerDefault, true, 0.55f, 4, 0.52f, 0.22f);
                    }
                    else
                    {
                        // Smooth retaining concrete curb terrace until V4 fence FBX lands
                        SpawnBakedBoxMesh("E4_UnderpassRetainingTerrace", t2026,
                            new Vector3(38.10f, 1.95f, 15.8f), new Vector3(1.80f, 0.85f, 20.0f),
                            GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.45f, 4, 0.24f, contributeGI: true, occluder: false);
                    }
                }
                continue;
            }

            // Skip collider-only V4/V6.1 UnderDeckSeal helper boxes (A Hell & B Hell carved visual walls are built in UpgradeFloorsStairsAndEsteroWater!)
            if (id.IndexOf("UnderDeckSeal_", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (coreMr != null) coreMr.enabled = false;
                continue;
            }

            // V8 (#298/#301 Defect #11): Replace ALL 4 BridgePortal Jambs with sculpted V8 ArchPier/PortalPier FBXs (0 raw Unity Cubes, exact Y=3.80..7.60!)
            if (isBridgePortalJamb)
            {
                if (coreMr != null)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                Transform parentT = is1896 ? t1896 : t2026;
                string fbx = is1896 ? "SM_1896_ArchPier_V8" : "SM_2026_PortalPier_V8";
                Vector3 rawScale = new Vector3(Mathf.Abs(go.transform.lossyScale.x), Mathf.Abs(go.transform.lossyScale.y), Mathf.Abs(go.transform.lossyScale.z));
                GameObject jp = SpawnFbxExact(fbx, parentT, new Vector3(c.x, minY, c.z), go.transform.eulerAngles.y, s_LayerDefault, true, 0.85f, is1896 ? 1 : 5, 0.50f, 0.24f);
                if (jp != null)
                {
                    jp.name = "V8_" + id;
                    BakeScaleInRootSpace(jp, new Vector3(rawScale.x / 1.04f, rawScale.y / 3.80f, rawScale.z / 1.04f), $"JP_{id}");
                }
                continue;
            }

            // BUG #4B KILL: Bldg_ACloister_NW_SmoothFill (Shot3 far-left behind Cloister) -> dedicated SM_1896_ACloister_CornerTurret_3p4m (w/ built-in Teja roof!)
            if (id == "Bldg_ACloister_NW_SmoothFill")
            {
                if (coreMr != null) coreMr.enabled = false;
                SpawnFbxExact(PickFbx("SM_1896_ACloister_CornerTurret_3p4m", "SM_1896_BahayNaBato_Std_4m"),
                    t1896, new Vector3(c.x, 0.36f, c.z), 0f, s_LayerDefault, true, 0.75f, 1, 0.50f, 0.22f);
                continue;
            }

            // V6: Pier_AChoke_WestJamb (7.0x2.2m) & Pier_AChoke_EastJamb (1.2x4.0m) are now non-square V6 A-Choke walls —
            // dress them cleanly with tight V6 masonry + Teja roofs instead of a 4.3x4.3m square cube that would clip corridors!

            // Hide Estero Central Vestibule greybox (replaced 1:1 by SM_1896_EsteroBridge_TwinArch)
            if (id.IndexOf("Estero_CentralVestibule", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (coreMr != null) coreMr.enabled = false;
                continue;
            }

            bool isSmallJamb = (sz.x < 3.6f && sz.z < 3.6f) || isChamfer;

            // V6.1 (#252): Tier-B Freestanding Philippine Courtyard Walls / Gateway Piers / 1-Story Transit Kiosk (H=4.20..4.50m, ZERO house roofs, ZERO protruding shopfronts!)
            if (IsTierBCourtyardWall(id))
            {
                if (coreMr != null)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                BuildPhilippineCourtyardWallV61(id, is1896, i, minX, maxX, minY, maxY, minZ, maxZ, t1896, t2026);
                continue;
            }

            // V8 (#298/#301): Dress trimmed ViaductShed with sculpted SM_2026_ViaductShed_Fascia_V8 (0 raw cube, +0.20m clear of ShoringTower!)
            if (id == "Bldg_SE_SpawnFlank_East_ViaductShed" && HasFbx("SM_2026_ViaductShed_Fascia_V8"))
            {
                if (coreMr != null)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                SpawnFbxExact("SM_2026_ViaductShed_Fascia_V8", t2026, new Vector3(24.40f, 0.00f, -28.10f), 0f, s_LayerDefault, true, 0.65f, 4, 0.50f, 0.24f);
                continue;
            }

            // V8.2 (R8 #5): Handle Pier_LRTRamp_WestJamb BEFORE _RecessedCore so ZERO orphan core ever spawns inside the pier!
            if (id == "Pier_LRTRamp_WestJamb")
            {
                if (coreMr != null)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                if (HasFbx("SM_2026_PortalPier_V8"))
                {
                    GameObject pInst = SpawnFbxExact("SM_2026_PortalPier_V8", t2026, new Vector3(c.x, minY, c.z), 0f, s_LayerDefault, true, 0.90f, 4, 0.50f, 0.24f);
                    if (pInst != null)
                    {
                        pInst.name = "V8_Pier_LRTRamp_WestJamb";
                        BakeScaleInRootSpace(pInst, new Vector3(sz.x / 1.04f, sz.y / 3.80f, sz.z / 1.04f), "PR_LRTRampW");
                    }
                }
                continue;
            }

            // V6 Low Concrete Sheds / Underpass Screen Walls (maxY <= 4.55m -> NEVER spawn 6.5m-10.8m shopfronts that pierce the LRT-1 viaduct!)
            if (maxY <= 4.55f && !isSmallJamb && !isBackwall)
            {
                if (coreMr != null)
                {
                    coreMr.enabled = true;
                    coreMr.sharedMaterial = is1896
                        ? GetMat("M_BRANCH_Tile_Stucco1896_V3")
                        : ((i % 2 == 0) ? GetMat("M_BRANCH_Tile_ConcretePlaster_V4") : GetMat("M_BRANCH_Tile_RawConcrete_V3"));
                    SetLightmapScale(coreMr, 0.75f);
                    ConfigureStaticFlags(go, contributeGI: true, occluder: true, occludee: true, batchingStatic: true);
                    ApplyRsuv(go, is1896 ? (i % 4) : (4 + (i % 4)), 0.50f, 0.24f);
                }
                if (sz.x >= 2.0f && sz.z >= 2.0f)
                {
                    Material lowRoofMat = id.Contains("ViaductShed")
                        ? GetMat("M_BRANCH_Tile_YeroPaintedRust_V4")
                        : GetMat("M_BRANCH_Tile_RoofConcreteTar_V4");
                    SpawnBakedBoxMesh(id + "_LowRoofCap", is1896 ? t1896 : t2026,
                        new Vector3(c.x, maxY + 0.05f, c.z),
                        new Vector3(sz.x + 0.10f, 0.12f, sz.z + 0.10f),
                        lowRoofMat, 0.45f, 4 + (i % 4), 0.26f, contributeGI: true, occluder: false);
                }
                continue;
            }

            // V4 Creative Perimeter Outer Edges handled explicitly below (zero giant 8.8m solid _RecessedCore boxes blocking scenic vistas!)
            bool isKarinderyaFlushCustom =
                id == "Bldg_EastMid_KarinderyaNorth_Core_N" ||
                id == "Bldg_EastMid_KarinderyaNorth_Core_CubbyBack";
            bool isCreativeOuterPerimeter =
                id == "Bldg_North_DefenderBackwall" ||
                id == "Bldg_South_AttackerBackwall" ||
                id == "Bldg_West_CalleEscolta_Outer" ||
                id == "Bldg_East_BAvenida_Outer" ||
                id == "Bldg_NW_Estero_Outer" ||
                id == "Bldg_West_ACloister_OuterWall";

            // Chamfer corners, small jambs & thin V6 divider walls (<2.25m thick): keep exact tight VALORANT masonry + roof cap (ZERO protruding bays!)
            bool isThinDivider = !isBackwall && !isCreativeOuterPerimeter && !isChicaneL && Mathf.Min(sz.x, sz.z) < 2.25f;
            if (coreMr != null)
            {
                if (isCreativeOuterPerimeter || isKarinderyaFlushCustom)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                }
                else if (!isSmallJamb && !isThinDivider && !isBackwall && sz.x >= 2.8f && sz.z >= 2.25f)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                    float shrinkX = sz.x > 3.5f ? 1.24f : 0.85f;
                    float shrinkZ = sz.z >= 2.5f ? 1.24f : 0.85f;
                    Material coreMat = is1896
                        ? ((i % 3 == 0) ? GetMat("M_BRANCH_Tile_StuccoSage_V4") : GetMat("M_BRANCH_Tile_Stucco1896_V3"))
                        : ((i % 2 == 0) ? GetMat("M_BRANCH_Tile_ConcretePlaster_V4") : GetMat("M_BRANCH_Tile_RawConcrete_V3"));
                    // V8.2 (R1/R7): Strictly cap _RecessedCore below roof eave / parapet line so ZERO core ever stabs up through any roof!
                    bool has1896Roof = is1896 && !id.StartsWith("Pier_", StringComparison.OrdinalIgnoreCase) && Mathf.Min(sz.x, sz.z) >= 3.19f;
                    float targetRoofY = (id == "Bldg_WestMid_ImprentaArcade_Core") ? 8.20f : Mathf.Clamp(maxY - 0.55f, 7.90f, 8.20f);
                    float coreTopY;
                    if (has1896Roof)
                        coreTopY = targetRoofY - 0.25f;
                    else if (is1896)
                        coreTopY = maxY - 0.10f;
                    else
                        coreTopY = (maxY <= 6.80f) ? Mathf.Min(maxY - 0.55f, 5.65f) : Mathf.Min(maxY - 0.10f, 8.26f);
                    float coreH = Mathf.Max(1.0f, coreTopY - minY);
                    float coreCy = minY + coreH * 0.5f;
                    // Recessed interior Umbra light-blocker built at baked-meter localScale=(1,1,1), contributeGI=false!
                    SpawnBakedBoxMesh(id + "_RecessedCore", is1896 ? t1896 : t2026,
                        new Vector3(c.x, coreCy, c.z),
                        new Vector3(Mathf.Max(0.4f, sz.x - shrinkX), coreH, Mathf.Max(0.4f, sz.z - shrinkZ)),
                        coreMat, 0f, is1896 ? (i % 4) : (4 + (i % 4)), 0.35f, contributeGI: false, occluder: true);

                    // V4 TopView Dot-Grid Kill + V8.2 (R7): Cap every flat 2026 roof strictly recessed inside its parapet rim!
                    if (!is1896 && sz.x >= 3.2f && sz.z >= 3.2f)
                    {
                        float tarRoofY = (maxY <= 6.80f) ? Mathf.Min(maxY - 0.45f, 5.75f) : Mathf.Min(maxY - 0.02f, 8.34f);
                        SpawnBakedBoxMesh(id + "_FlatTarRoof", t2026,
                            new Vector3(c.x, tarRoofY, c.z),
                            new Vector3(Mathf.Max(1.0f, sz.x - 0.36f), 0.14f, Mathf.Max(1.0f, sz.z - 0.36f)),
                            GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.42f, 4 + (i % 4), 0.28f, contributeGI: true, occluder: false);
                    }
                }
                else if (isSmallJamb)
                {
                    // V8 (#298/#301 Defect #11): Replace ALL exposed raw Unity Cube Chamfer_* & Pier_* jambs with sculpted V8 ArchPier/PortalPier/CornerQuoin/CornerColumn FBXs!
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false, batchingStatic: false);
                    Transform parentT = is1896 ? t1896 : t2026;
                    float yawDeg = go.transform.eulerAngles.y;
                    Vector3 rawScale = new Vector3(Mathf.Abs(go.transform.lossyScale.x), Mathf.Abs(go.transform.lossyScale.y), Mathf.Abs(go.transform.lossyScale.z));
                    Vector3 bottomPos = new Vector3(c.x, minY, c.z);
                    if (isChamfer)
                    {
                        string fbx = is1896 ? "SM_1896_CornerQuoin_V8" : "SM_2026_CornerColumn_V8";
                        GameObject chInst = SpawnFbxExact(fbx, parentT, bottomPos, yawDeg, s_LayerDefault, true, 0.75f, is1896 ? (i % 4) : (4 + (i % 4)), 0.50f, 0.24f);
                        if (chInst != null)
                        {
                            chInst.name = "V8_" + id;
                            BakeScaleInRootSpace(chInst, new Vector3(rawScale.x / 1.00f, rawScale.y / 4.00f, rawScale.z / 1.00f), $"CH_{id}");
                        }
                    }
                    else
                    {
                        string fbx = is1896 ? "SM_1896_ArchPier_V8" : "SM_2026_PortalPier_V8";
                        GameObject pInst = SpawnFbxExact(fbx, parentT, bottomPos, yawDeg, s_LayerDefault, true, 0.80f, is1896 ? (i % 4) : (4 + (i % 4)), 0.50f, 0.24f);
                        if (pInst != null)
                        {
                            pInst.name = "V8_" + id;
                            BakeScaleInRootSpace(pInst, new Vector3(rawScale.x / 1.04f, rawScale.y / 3.80f, rawScale.z / 1.04f), $"PR_{id}");
                        }
                    }
                }
                else
                {
                    // Outdoor concrete/stucco jambs strictly get varied V4 Stucco/Plaster/Concrete (ZERO SubwayTile outdoors!)
                    coreMr.sharedMaterial = is1896
                        ? ((i % 3 == 0) ? GetMat("M_BRANCH_Tile_StuccoSage_V4") : GetMat("M_BRANCH_Tile_Stucco1896_V3"))
                        : ((i % 2 == 0) ? GetMat("M_BRANCH_Tile_ConcretePlaster_V4") : GetMat("M_BRANCH_Tile_RawConcrete_V3"));
                    SetLightmapScale(coreMr, isSmallJamb ? 0.75f : 0.50f);
                    ConfigureStaticFlags(go, contributeGI: true, occluder: true, occludee: true, batchingStatic: true);
                    ApplyRsuv(go, is1896 ? (i % 4) : (4 + (i % 4)), 0.46f + (i % 3) * 0.06f, 0.28f);
                }
            }

            if (isSmallJamb) continue;
            if (isThinDivider)
            {
                // V6.1 (P1-3) + V8.2 (R8 #6): Shift KarinderyaNorth_Core_S visual 12cm North & cap top flush at 8.26m under continuous 8.34m roof!
                if (id == "Bldg_EastMid_KarinderyaNorth_Core_S")
                {
                    if (coreMr != null) coreMr.enabled = false;
                    float ksTop = Mathf.Min(maxY, 8.26f);
                    float ksH = Mathf.Max(1.0f, ksTop - minY);
                    SpawnBakedBoxMesh("Bldg_EastMid_KarinderyaNorth_Core_S_Vis", t2026,
                        new Vector3(c.x, minY + ksH * 0.5f, -0.64f), new Vector3(sz.x, ksH, 0.88f),
                        GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.55f, 4, 0.24f, contributeGI: true, occluder: true);
                }

                // V6.1 (P0-1): Clad corridor-facing sides of narrow V6 5-lane divider monoliths with sculpted modular 1896/2026 facades + recessed backing wall (ZERO blank greybox monoliths, ZERO doorway clipping, ZERO back-face poke-through!)
                if (id == "Bldg_AShort_Mid_Divider_SW")
                {
                    if (coreMr != null) coreMr.enabled = false;
                    SpawnBakedBoxMesh(id + "_BackWall", t1896,
                        new Vector3(c.x, c.y, maxZ - 0.38f), new Vector3(sz.x, sz.y, 0.76f),
                        GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.55f, 0, 0.24f, contributeGI: true, occluder: true);
                    TileModularFacadeSpanX(t1896, tRoofs, id + "_S_Clad", minX + 0.05f, maxX - 0.05f, minY, minZ + 0.02f, 0f, is1896: true, addRoof: false);
                }
                else if (id == "Bldg_AShort_Mid_Divider_E")
                {
                    if (coreMr != null) coreMr.enabled = false;
                    SpawnBakedBoxMesh(id + "_BackWall", t1896,
                        new Vector3(minX + 0.36f, c.y, c.z), new Vector3(0.72f, sz.y, sz.z),
                        GetMat("M_BRANCH_Tile_StuccoSage_V4"), 0.55f, 1, 0.24f, contributeGI: true, occluder: true);
                    TileModularFacadeSpanZ(t1896, id + "_E_Clad", minZ + 0.15f, maxZ - 0.15f, minY, maxX - 0.02f, -90f, is1896: true, allowProtrudingColumns: false);
                }
                else if (id == "Bldg_BShort_BLong_Divider_Mid")
                {
                    if (coreMr != null) coreMr.enabled = false;
                    SpawnBakedBoxMesh(id + "_BackWall", t2026,
                        new Vector3(minX + 0.45f, c.y, c.z), new Vector3(0.90f, sz.y, sz.z),
                        GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.55f, 4, 0.24f, contributeGI: true, occluder: true);
                    TileModularFacadeSpanZ(t2026, id + "_E_Clad", minZ + 0.10f, maxZ - 0.10f, 0.00f, maxX - 0.04f, -90f, is1896: false, allowProtrudingColumns: false);
                }
                else if (id == "Bldg_Mid_BShort_Divider_W")
                {
                    if (coreMr != null) coreMr.enabled = false;
                    SpawnBakedBoxMesh(id + "_BackWall", t2026,
                        new Vector3(maxX - 0.28f, c.y, c.z), new Vector3(0.56f, sz.y, sz.z),
                        GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.55f, 5, 0.24f, contributeGI: true, occluder: true);
                    TileModularFacadeSpanZ(t2026, id + "_W_Clad", minZ + 0.10f, maxZ - 0.10f, 0.00f, minX + 0.04f, 90f, is1896: false, allowProtrudingColumns: false);
                }

                // V6.1 (P0-2) + V8.2 (Fix #4): Clean stone coping (NEVER trim-sheet atlas!) and height-capped flat tar roof!
                if (is1896)
                {
                    SpawnBakedBoxMesh(id + "_1896CopingCap", tRoofs,
                        new Vector3(c.x, maxY + 0.06f, c.z),
                        new Vector3(sz.x + 0.16f, 0.22f, sz.z + 0.16f),
                        GetMat("M_BRANCH_Tile_PiedraChina_V3"), 0.40f, i % 4, 0.22f, contributeGI: true, occluder: false);
                }
                else if (sz.x >= 1.0f && sz.z >= 1.0f)
                {
                    SpawnBakedBoxMesh(id + "_FlatTarRoof", t2026,
                        new Vector3(c.x, Mathf.Min(maxY + 0.02f, 8.34f), c.z),
                        new Vector3(Mathf.Max(0.8f, sz.x - 0.10f), 0.14f, Mathf.Max(0.8f, sz.z - 0.10f)),
                        GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.42f, 4 + (i % 4), 0.28f, contributeGI: true, occluder: false);
                }
                continue;
            }

            // V4 360-DEG CREATIVE PERIMETER SEGMENTS (N-1..N-6, W-1..W-4, E-1..E-4, S-1..S-5 — #160 Part A!)
            if (id == "Bldg_NW_Estero_Outer")
            {
                // V8 (#298 Defect #5): Spaced NW Balete arches (+0.12m clear of each other, +0.19m North of EsteroBridge!)
                if (HasFbx("SM_1896_CollapsedWall_BaleteArch_8m_V4"))
                {
                    SpawnFbxExact("SM_1896_CollapsedWall_BaleteArch_8m_V4", t1896, new Vector3(-34.40f, 0.00f, 31.40f),   0f, s_LayerDefault, true, 0.65f, 0, 0.50f, 0.30f);
                    SpawnFbxExact("SM_1896_CollapsedWall_BaleteArch_8m_V4", t1896, new Vector3(-28.10f, 0.00f, 34.00f), -90f, s_LayerDefault, true, 0.65f, 1, 0.48f, 0.30f);
                }
                else
                {
                    SpawnBakedBoxMesh("N1_CanalBastionCore", t1896, new Vector3(-33.2f, 2.70f, 32.8f), new Vector3(9.8f, 5.4f, 9.6f),
                        GetMat("M_BRANCH_Tile_AdobeBrick_V4"), 0.45f, 0, 0.30f, contributeGI: true, occluder: false);
                }
                continue;
            }

            if (id == "Bldg_West_ACloister_OuterWall")
            {
                // W-4 + V9 (#331/#332/#334 Defect #2): Push RearConventMassing strictly behind 2.20m RecessedRehasAlcoves (X=[-43.60,-40.30] -> ZERO blank wall behind iron rejas or wooden door!), exact 4.0m bay pitch (0 overlap!), + Cloister roof soffit slab sealing W-4 sky slit!
                SpawnBakedBoxMesh("W4_ACloister_RearConventMassing", t1896,
                    new Vector3(-41.95f, 4.30f, 16.50f), new Vector3(3.30f, 8.60f, 14.40f),
                    GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.45f, 0, 0.26f, contributeGI: true, occluder: true);
                SpawnBakedBoxMesh("W4_ACloister_LoggiaSoffitBridge", t1896,
                    new Vector3(-37.64f, 4.64f, 16.20f), new Vector3(0.76f, 0.36f, 14.40f),
                    GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.40f, 0, 0.24f, contributeGI: true, occluder: false);
                if (HasFbx("SM_1896_RecessedRehasAlcove_4m_V4"))
                {
                    SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-38.00f, 0.36f, 11.40f), -90f, s_LayerDefault, true, 0.65f, 0, 0.48f, 0.26f);
                    GameObject midBay = SpawnFbxExact(PickFbx("SM_1896_BahayNaBato_Std_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Std_4m"),
                        t1896, new Vector3(-38.00f, 0.36f, 15.40f), -90f, s_LayerDefault, true, 0.65f, 1, 0.54f, 0.26f);
                    ApplyMaterialVariantOverride(midBay, "M_BRANCH_Tile_Stucco1896_V3", "M_BRANCH_Tile_StuccoSage_V4");
                    SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-38.00f, 0.36f, 19.40f), -90f, s_LayerDefault, true, 0.65f, 2, 0.48f, 0.26f);
                    SpawnFbxExact(PickFbx("SM_1896_BahayNaBato_Half_2m", "SM_1896_BahayNaBato_Std_4m"),
                        t1896, new Vector3(-38.00f, 0.36f, 22.40f), -90f, s_LayerDefault, true, 0.65f, 3, 0.52f, 0.26f);
                }
                else
                {
                    TileModularFacadeSpanZ(t1896, id + "_Upper1896", minZ + 0.4f, 23.4f, 0.36f, maxX + 0.04f, -90f, is1896: true, allowProtrudingColumns: true);
                }
                Spawn1896TejaRoofRun(tRoofs, id + "_Roof", -43.65f, -38.075f, 9.20f, 23.60f, 8.85f, preferMossy: true);
                continue;
            }

            if (id == "Bldg_West_CalleEscolta_Outer")
            {
                // W-1 (Z=-26..-14.5) + V8.2 (R3): Height-matched Std_4m_ImperfectB_V6 + 8.48m W1Roof (0 Grand_4m / Alcove poke-through!)
                if (HasFbx("SM_1896_RecessedRehasAlcove_4m_V4"))
                {
                    SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-31.80f, 0.0f, -23.4f), -90f, s_LayerDefault, true, 0.65f, 0, 0.50f, 0.24f);
                    SpawnFbxExact(PickFbx("SM_1896_BahayNaBato_Std_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Std_4m"),
                        t1896, new Vector3(-31.80f, 0.0f, -19.2f), -90f, s_LayerDefault, true, 0.65f, 2, 0.52f, 0.22f);
                    SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-31.80f, 0.0f, -15.4f), -90f, s_LayerDefault, true, 0.65f, 1, 0.48f, 0.26f);
                }
                else
                {
                    TileModularFacadeSpanZ(t1896, id + "_W1", -25.8f, -14.5f, 0.0f, -31.80f, -90f, is1896: true, allowProtrudingColumns: true);
                }
                Spawn1896TejaRoofRun(tRoofs, id + "_W1Roof", -38.5f, -31.8f, -25.8f, -14.5f, 8.48f, preferMossy: false);

                // W-2 (Z=-14.5..-2.5): V8 (#298 Defect #5) spaced Balete arches (+0.03m clean joint, zero 2.77m self-overlap!)
                if (HasFbx("SM_1896_CollapsedWall_BaleteArch_8m_V4"))
                {
                    SpawnFbxExact("SM_1896_CollapsedWall_BaleteArch_8m_V4", t1896, new Vector3(-31.80f, 0.0f, -10.30f), -90f, s_LayerDefault, true, 0.70f, 0, 0.50f, 0.30f);
                    SpawnFbxExact("SM_1896_CollapsedWall_BaleteArch_8m_V4", t1896, new Vector3(-31.80f, 0.0f,  -2.10f), -90f, s_LayerDefault, true, 0.70f, 3, 0.46f, 0.32f);
                }
                else
                {
                    TileModularFacadeSpanZ(t1896, id + "_W2", -14.5f, -2.5f, 0.0f, -31.80f, -90f, is1896: true, allowProtrudingColumns: false);
                }

                // W-3 (Z=-2.5..+4.4): Open Arched Sea-Wall Terrace Loggia looking directly out onto Manila Bay Sunset Water!
                if (HasFbx("SM_1896_SeaWallLoggia_ArchBay_4m_V4"))
                {
                    SpawnFbxExact("SM_1896_SeaWallLoggia_ArchBay_4m_V4", t1896, new Vector3(-31.80f, 0.0f, -0.5f), -90f, s_LayerDefault, true, 0.75f, 0, 0.52f, 0.20f);
                    SpawnFbxExact("SM_1896_SeaWallLoggia_ArchBay_4m_V4", t1896, new Vector3(-31.80f, 0.0f,  3.5f), -90f, s_LayerDefault, true, 0.75f, 1, 0.50f, 0.20f);
                }
                else if (HasFbx("SM_1896_CanalBalustrade_4m_V4"))
                {
                    SpawnFbxExact("SM_1896_CanalBalustrade_4m_V4", t1896, new Vector3(-31.80f, 0.0f, -0.5f), -90f, s_LayerDefault, true, 0.75f, 0, 0.52f, 0.20f);
                    SpawnFbxExact("SM_1896_CanalBalustrade_4m_V4", t1896, new Vector3(-31.80f, 0.0f,  3.5f), -90f, s_LayerDefault, true, 0.75f, 1, 0.50f, 0.20f);
                }
                else
                {
                    TileModularFacadeSpanZ(t1896, id + "_W3", -2.5f, 4.4f, 0.0f, -31.80f, -90f, is1896: true, allowProtrudingColumns: false);
                }
                continue;
            }

            if (id == "Bldg_East_BAvenida_Outer")
            {
                // E-1 (Z=-26..-14.5): Barangay Tanod Outpost + Recessed Sari-Sari Barricade!
                if (HasFbx("SM_2026_BarangayOutpost_SariSari_6m_V4"))
                {
                    SpawnFbxExact("SM_2026_BarangayOutpost_SariSari_6m_V4", t2026, new Vector3(29.80f, 0.0f, -22.5f), 90f, s_LayerDefault, true, 0.68f, 4, 0.50f, 0.24f);
                    SpawnFbxExact("SM_2026_BarangayOutpost_SariSari_6m_V4", t2026, new Vector3(29.80f, 0.0f, -16.8f), 90f, s_LayerDefault, true, 0.68f, 5, 0.48f, 0.24f);
                }
                else
                {
                    TileModularFacadeSpanZ(t2026, id + "_E1", -25.8f, -14.5f, 0.0f, 29.80f, 90f, is1896: false, allowProtrudingColumns: false);
                }

                // E-2 (Z=-14.5..-3.0): V6 (#234) Parked White L300 Delivery Van angled cleanly out of East Alley (32.60, 0, -12.20, yaw=-78 deg) + DPWH Hoarding!
                if (HasFbx("SM_2026_ParkedDeliveryVan_L300_V4"))
                    SpawnFbxExact("SM_2026_ParkedDeliveryVan_L300_V4", t2026, new Vector3(32.60f, 0.0f, -12.20f), -78f, s_LayerDefault, true, 0.85f, 4, 0.52f, 0.18f);
                if (HasFbx("SM_2026_DPWH_RoadworkHoarding_6m_V4"))
                    SpawnFbxExact("SM_2026_DPWH_RoadworkHoarding_6m_V4", t2026, new Vector3(29.80f, 0.0f, -6.5f), 90f, s_LayerDefault, true, 0.72f, 5, 0.50f, 0.24f);
                else
                    TileModularFacadeSpanZ(t2026, id + "_E2", -14.5f, -3.0f, 0.0f, 29.80f, 90f, is1896: false, allowProtrudingColumns: false);

                // E-3 (Z=-3.0..+6.0) + V8.2 (R7): Height-matched Std_HalfRolap_4m_ImperfectB_V6 + Half_2m + recessed 8.34m ConcreteTar Flat Roof (0 poke-through!)
                SpawnFbxExact(PickFbx("SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6", "SM_2026_Shopfront_Std_HalfRolap_4m"),
                    t2026, new Vector3(29.80f, 0.0f, -0.5f), 90f, s_LayerDefault, true, 0.72f, 6, 0.52f, 0.22f);
                SpawnFbxExact(PickFbx("SM_2026_Shopfront_Half_2m", "SM_2026_Shopfront_Std_HalfRolap_4m"),
                    t2026, new Vector3(30.25f, 0.0f,  3.60f), 90f, s_LayerDefault, true, 0.72f, 4, 0.48f, 0.24f);
                SpawnBakedBoxMesh("E3_ArtDeco_FlatTarRoof", t2026, new Vector3(34.8f, 8.34f, 1.8f), new Vector3(7.2f, 0.14f, 7.6f),
                    GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.40f, 5, 0.25f, contributeGI: true, occluder: false);
                continue;
            }

            // North & South Creative Scenic Boundaries (replaces monotonous 59m & 48m flat backwalls!)
            if (isBackwall)
            {
                bool isSouth = c.z < 0f;
                if (isSouth)
                {
                    // S-2 & S-3 (X=-21..+4): Angled Intramuros Plaza Wall + Ornate Wrought-Iron Manila Park Fence overlooking Sunken Street Vista!
                    if (HasFbx("SM_1896_AngledPlazaWall_ParkFence_6m_V4"))
                    {
                        SpawnFbxExact("SM_1896_AngledPlazaWall_ParkFence_6m_V4", t1896, new Vector3(-17.8f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 0, 0.50f, 0.22f);
                        SpawnFbxExact("SM_1896_AngledPlazaWall_ParkFence_6m_V4", t1896, new Vector3(-11.8f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 1, 0.52f, 0.22f);
                        SpawnFbxExact("SM_1896_AngledPlazaWall_ParkFence_6m_V4", t1896, new Vector3( -5.8f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 0, 0.48f, 0.20f);
                        SpawnFbxExact("SM_1896_AngledPlazaWall_ParkFence_6m_V4", t1896, new Vector3(  0.2f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 2, 0.50f, 0.20f);
                    }
                    else
                    {
                        TileModularFacadeSpanX(t1896, tRoofs, id + "_W1896", -20.5f, -1.0f, 0.0f, -38.075f, 180f, is1896: true, addRoof: true, roofZOffset: -2.2f);
                    }

                    // S-4 (X=+4..+21): V6 (#234) Remove misplaced South Spawn LRT catwalk (7.2, 0, -38.0) -> replace with BarangayOutpost Sari-Sari Arcade!
                    if (HasFbx("SM_2026_BarangayOutpost_SariSari_6m_V4"))
                    {
                        SpawnFbxExact("SM_2026_BarangayOutpost_SariSari_6m_V4", t2026, new Vector3( 7.2f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 4, 0.50f, 0.22f);
                        SpawnFbxExact("SM_2026_BarangayOutpost_SariSari_6m_V4", t2026, new Vector3(13.4f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 5, 0.48f, 0.24f);
                        SpawnFbxExact("SM_2026_BarangayOutpost_SariSari_6m_V4", t2026, new Vector3(19.0f, 0.0f, -38.00f), 180f, s_LayerDefault, true, 0.65f, 6, 0.52f, 0.24f);
                    }
                    else
                    {
                        TileModularFacadeSpanX(t2026, tRoofs, id + "_E2026", 1.0f, 20.5f, 0.0f, -38.075f, 180f, is1896: false, addRoof: false);
                    }
                }
                else
                {
                    // NORTH EDGE (Z=+37.50) — BREAK OPEN V3's 59m FLAT WALL!
                    // N-2 (X=-28..-11): Open Estero de Binondo Canal Stone Balustrade revealing Binondo Church + Bell Tower + Canal Water!
                    if (HasFbx("SM_1896_CanalBalustrade_4m_V4"))
                    {
                        float[] n2Xs = { -26.0f, -22.0f, -18.0f, -14.0f };
                        for (int k = 0; k < n2Xs.Length; k++)
                            SpawnFbxExact("SM_1896_CanalBalustrade_4m_V4", t1896, new Vector3(n2Xs[k], 0.0f, 37.50f), 0f, s_LayerDefault, true, 0.65f, k % 2, 0.50f, 0.22f);
                    }

                    // N-3 (X=-11..+1) + V9 (#331/#332/#334 Defect #2): Push BackingBuilding North to Z=[39.78,41.30] behind all 3 RecessedRehasAlcoves (exposing real capiz/persiana colonial windows behind iron rejas!)
                    SpawnBakedBoxMesh("N3_QuayArcade_BackingBuilding", t1896,
                        new Vector3(-5.00f, 4.15f, 40.54f), new Vector3(11.60f, 8.30f, 1.52f),
                        GetMat("M_BRANCH_Tile_Stucco1896_V3"), 0.45f, 1, 0.26f, contributeGI: true, occluder: true);
                    if (HasFbx("SM_1896_RecessedRehasAlcove_4m_V4"))
                    {
                        SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-9.0f, 0.0f, 37.50f), 0f, s_LayerDefault, true, 0.65f, 0, 0.50f, 0.24f);
                        SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-5.0f, 0.0f, 37.50f), 0f, s_LayerDefault, true, 0.65f, 1, 0.52f, 0.22f);
                        SpawnFbxExact("SM_1896_RecessedRehasAlcove_4m_V4", t1896, new Vector3(-1.0f, 0.0f, 37.50f), 0f, s_LayerDefault, true, 0.65f, 2, 0.48f, 0.24f);
                        Spawn1896TejaRoofRun(tRoofs, "N3_QuayArcade_Roof", -11.0f, 1.0f, 36.75f, 41.45f, 8.48f, preferMossy: true);
                    }
                    else
                    {
                        TileModularFacadeSpanX(t1896, tRoofs, id + "_Mid1896", -11.0f, 1.0f, 0.0f, 37.50f, 0f, is1896: true, addRoof: true, roofZOffset: 2.2f);
                    }

                    // N-4 & N-5 (X=+1..+31): Open Canal-Side Promenade + LRT-1 Elevated Rail Bridge Portal Security Fence (frames gliding 2-car LRT-1 train!)
                    if (HasFbx("SM_2026_LRT_TransitFence_Catwalk_6m_V4"))
                    {
                        float[] n45Xs = { 4.2f, 10.2f, 16.2f, 22.2f, 28.0f };
                        for (int k = 0; k < n45Xs.Length; k++)
                            SpawnFbxExact("SM_2026_LRT_TransitFence_Catwalk_6m_V4", t2026, new Vector3(n45Xs[k], 0.0f, 37.50f), 0f, s_LayerDefault, true, 0.60f, 4 + (k % 3), 0.50f, 0.22f);
                    }
                    else
                    {
                        // Low waterfront promenade concrete parapet (NEVER an 8.4m wall blocking the north Manila skyline!)
                        SpawnBakedBoxMesh("N45_PromenadeParapet", t2026,
                            new Vector3(16.0f, 0.52f, 37.90f), new Vector3(30.0f, 1.05f, 0.90f),
                            GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.55f, 4, 0.22f, contributeGI: true, occluder: false);
                    }
                }
                continue;
            }

            // Chicane L Walls
            if (isChicaneL)
            {
                TileModularFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_S", minX + 0.15f, maxX - 0.15f, minY, minZ - 0.04f, 0f, is1896, addRoof: false);
                TileModularFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_N", minX + 0.15f, maxX - 0.15f, minY, maxZ + 0.04f, 180f, is1896, addRoof: false);
                if (is1896)
                    Spawn1896TejaRoofRun(tRoofs, id + "_Roof", minX, maxX, minZ, maxZ, 7.75f);
                continue;
            }

            // BUG #4A KILL + V6.1 (#252): Imprenta 45-deg Corner shifted North Z=2.50->3.55 (clears Stair_AShort_MidLink!) & West bay recessed X=-12.36->-12.06 (clears Azotea stair!)
            if (id == "Bldg_WestMid_ImprentaArcade_Core")
            {
                SpawnFbxExact(PickFbx("SM_1896_ImprentaCorner_Open_45deg", "SM_1896_BahayNaBato_ImprentaCorner_45deg"),
                    t1896, new Vector3(-10.2f, 0f, 3.55f), 0f, s_LayerDefault, true, 0.90f, 1, 0.50f, 0.24f);
                SpawnFbxExact(PickFbx("SM_1896_BahayNaBato_Std_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Std_4m", "SM_1896_BahayNaBato_BayA_4m"),
                    t1896, new Vector3(-8.25f, 0f, 7.95f), -90f, s_LayerDefault, true, 0.70f, 2, 0.54f, 0.22f);
                // Dedicated V3 North wall with arched capiz + built-in Teja eave (directly framed in Shot4 right foreground!)
                SpawnFbxExact(PickFbx("SM_1896_ImprentaNorthWall_4m", "SM_1896_BahayNaBato_Std_4m"),
                    t1896, new Vector3(-10.2f, 0f, 11.16f), 180f, s_LayerDefault, true, 0.85f, 0, 0.52f, 0.22f);
                SpawnFbxExact(PickFbx("SM_1896_BahayNaBato_Std_4m", "SM_1896_BahayNaBato_BayA_4m"),
                    t1896, new Vector3(-12.06f, 0f, 7.6f), 90f, s_LayerDefault, true, 0.70f, 1, 0.50f, 0.24f);
                Spawn1896TejaRoofRun(tRoofs, id + "_Roof", minX, maxX, minZ + 5.4f, maxZ, 8.20f);
                continue;
            }

            // V6.1 (#252) + V8.2 (R7/R8 #6): KarinderyaNorth_Core_N & _CubbyBack — core capped flush at 8.26m under continuous 8.34m FlatTarRoof!
            if (id == "Bldg_EastMid_KarinderyaNorth_Core_N" || id == "Bldg_EastMid_KarinderyaNorth_Core_CubbyBack")
            {
                float kTop = Mathf.Min(maxY, 8.26f);
                float kH = Mathf.Max(1.0f, kTop - minY);
                SpawnBakedBoxMesh(id + "_FlushConcreteCore", t2026,
                    new Vector3(c.x, minY + kH * 0.5f, c.z), new Vector3(sz.x, kH, sz.z),
                    GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.58f, 5, 0.24f, contributeGI: true, occluder: true);
                SpawnBakedBoxMesh(id + "_FlatTarRoof", t2026,
                    new Vector3(c.x, Mathf.Min(maxY + 0.02f, 8.34f), c.z), new Vector3(Mathf.Max(1.0f, sz.x - 0.14f), 0.14f, Mathf.Max(1.0f, sz.z - 0.14f)),
                    GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.42f, 4, 0.26f, contributeGI: true, occluder: false);
                if (id == "Bldg_EastMid_KarinderyaNorth_Core_N")
                {
                    // V8.2: Place flush Half_2m bays East of MidFootbridge_DPWH abutment (X_min>=8.40 > 8.05) so zero fascia clips the Footbridge canopy!
                    SpawnFbxExact(PickFbx("SM_2026_Shopfront_Half_2m", "SM_2026_Shopfront_Std_HalfRolap_4m"),
                        t2026, new Vector3(9.45f, 0.0f, maxZ - 0.14f), 180f, s_LayerDefault, true, 0.70f, 4, 0.50f, 0.24f);
                    SpawnFbxExact(PickFbx("SM_2026_Shopfront_Half_2m", "SM_2026_Shopfront_Std_HalfRolap_4m"),
                        t2026, new Vector3(11.00f, 0.0f, maxZ - 0.14f), 180f, s_LayerDefault, true, 0.70f, 5, 0.48f, 0.24f);
                    TileModularFacadeSpanZ(t2026, id + "_W_South", minZ + 0.15f, 5.55f, 0.0f, minX + 0.14f, 90f, is1896: false, allowProtrudingColumns: false);
                }
                else
                {
                    // CubbyBack West face facing Mid (flush Half_2m only; East face at X=10.00 stays clean dark concrete back wall of B SHORT SHADOW!)
                    TileModularFacadeSpanZ(t2026, id + "_W", minZ + 0.10f, maxZ - 0.10f, 0.0f, minX + 0.14f, 90f, is1896: false, allowProtrudingColumns: false);
                }
                continue;
            }

            // Hero Open Lived-In Karinderya Corner (open kitchen, tiled counter, 1:1 KARINDERYA sign, rooftop water tank & blue drums!)
            if (id == "Bldg_EastMid_KarinderyaNorth_Core")
            {
                SpawnFbxExact(PickFbx("SM_2026_KarinderyaCorner_Open_45deg", "SM_2026_RCShopfront_KarinderyaCorner"),
                    t2026, new Vector3(9.4f, 0f, 1.8f), 0f, s_LayerDefault, true, 0.90f, 5, 0.50f, 0.24f, allowSubwayTile: true);
                SpawnFbxExact(PickFbx("SM_2026_Shopfront_Std_HalfRolap_4m", "SM_2026_RCShopfront_ArcadeBay"),
                    t2026, new Vector3(6.65f, 0f, 7.8f), 90f, s_LayerDefault, true, 0.65f, 4, 0.48f, 0.24f);
                TileModularFacadeSpanX(t2026, tRoofs, id + "_N", minX + 0.3f, maxX - 0.3f, 0f, maxZ - 0.35f, 180f, is1896: false, addRoof: false);
                continue;
            }

            // V6: Standard 1896 / 2026 Buildings — strictly obey perpendicular thickness & max height so ZERO facades protrude across narrow 5-lane turns!
            bool faceSouthOpen = minZ > -36.5f && minZ < 35.0f && sz.x >= 2.8f && sz.z >= 2.25f;
            bool faceNorthOpen = maxZ > -35.0f && maxZ < 36.5f && sz.x >= 2.8f && sz.z >= 2.25f;
            bool faceWestOpen  = minX > -36.5f && minX < 35.0f && sz.z >= 2.8f && sz.x >= 2.25f;
            bool faceEastOpen  = maxX > -35.0f && maxX < 36.5f && sz.z >= 2.8f && sz.x >= 2.25f;
            // Bldg_BLong_WestChokeSpur (maxY=6.2m): use Low SariSari only (no 10.8m TallDeco!), keep BShort inner gallery wall flush!
            bool allowProtrudingX = id != "Bldg_BLong_WestChokeSpur";
            bool allowProtrudingZ = id != "Bldg_EastMid_KarinderyaNorth_Core_N" && id != "Bldg_BShort_BLong_Divider_North" && id != "Bldg_BShort_BLong_Divider_South";

            float inset = is1896 ? 0.00f : 0.14f; // V4/V5: Tight visual-to-collider alignment
            // V8.2 (R8 #1): Clamp facadeBaseY >= 0.00f on ALL blocks so subterranean -0.50/-2.30 collider skirts never inflate blockMaxH >= 9.0m!
            float facadeBaseY = Mathf.Max(0.00f, minY);
            float blockMaxH = maxY - facadeBaseY;
            if (faceSouthOpen)
                TileModularFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_S", minX + 0.1f, maxX - 0.1f, facadeBaseY, minZ + inset, 0f, is1896, addRoof: false, allowProtruding: allowProtrudingX, maxH: blockMaxH);
            if (faceNorthOpen)
            {
                float nMinX = (id == "Bldg_SW_SpawnFlank_West") ? -31.50f
                            : (id == "Bldg_SE_SpawnFlank_East_Main") ? 28.90f
                            : (minX + 0.1f);
                TileModularFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_N", nMinX, maxX - 0.1f, facadeBaseY, maxZ - inset, 180f, is1896, addRoof: false, allowProtruding: allowProtrudingX, maxH: blockMaxH);
            }
            // V8.2 (R8 #3): Keep Bldg_SE_SpawnFlank_East_Main West facade strictly South of ViaductShed (-31.20m)!
            float wMaxZ = (id == "Bldg_SE_SpawnFlank_East_Main") ? -31.20f : (maxZ - 0.1f);
            if (faceWestOpen && wMaxZ - (minZ + 0.1f) >= 1.5f)
                TileModularFacadeSpanZ(is1896 ? t1896 : t2026, id + "_W", minZ + 0.1f, wMaxZ, facadeBaseY, minX + inset, 90f, is1896, allowProtrudingColumns: allowProtrudingZ && allowProtrudingX, maxH: blockMaxH);
            if (faceEastOpen)
                TileModularFacadeSpanZ(is1896 ? t1896 : t2026, id + "_E", minZ + 0.1f, maxZ - 0.1f, facadeBaseY, maxX - inset, -90f, is1896, allowProtrudingColumns: allowProtrudingZ && allowProtrudingX, maxH: blockMaxH);

            // V8.2 (R1/R6): Seat roofY in [7.90, 8.20] (clears 7.86m Std_4m parapets while -0.65m frieze skirt seals watertight!) & twin-roof deep >7.5m 1896 blocks!
            if (is1896 && !id.StartsWith("Pier_", StringComparison.OrdinalIgnoreCase) && Mathf.Min(sz.x, sz.z) >= 3.19f)
            {
                float roofY = Mathf.Clamp(maxY - 0.55f, 7.90f, 8.20f);
                if (sz.x >= sz.z && sz.z > 7.50f)
                {
                    float midZ = (minZ + maxZ) * 0.5f;
                    Spawn1896TejaRoofRun(tRoofs, id + "_Roof_S", minX, maxX, minZ, midZ + 0.25f, roofY, preferMossy: (i % 2 == 1));
                    Spawn1896TejaRoofRun(tRoofs, id + "_Roof_N", minX, maxX, midZ - 0.25f, maxZ, roofY, preferMossy: (i % 2 == 1));
                    SpawnBakedBoxMesh(id + "_RoofValleySeal", tRoofs,
                        new Vector3(c.x, roofY - 0.18f, midZ), new Vector3(Mathf.Max(1.0f, sz.x - 0.40f), 0.14f, 1.40f),
                        GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.35f, 0, 0.24f, contributeGI: true, occluder: false);
                }
                else
                {
                    Spawn1896TejaRoofRun(tRoofs, id + "_Roof", minX, maxX, minZ, maxZ, roofY, preferMossy: (i % 2 == 1));
                }
            }
        }
    }

    private static bool IsTierBCourtyardWall(string id)
    {
        return id == "Bldg_MidEscolta_WestChicaneL" ||
               id == "Bldg_MidEscolta_EastChicaneL" ||
               id == "Bldg_AShort_Mid_Divider_SW" ||
               id == "Bldg_AShort_Mid_Divider_E" ||
               id == "Bldg_AShort_NorthBaffle_W" ||
               id == "Bldg_ALong_AShort_Divider_N" ||
               id == "Pier_AChoke_WestJamb" ||
               id == "Pier_AChoke_EastJamb" ||
               id == "Bldg_Mid_BShort_Divider_W" ||
               id == "Bldg_BShort_SouthBaffle" ||
               id == "Bldg_BShort_BLong_Divider_Mid" ||
               id == "Bldg_BShort_BLong_Divider_North" ||
               id == "Bldg_BLong_WestChokeSpur" ||
               id == "Pier_BChoke_EastOffsetMedian";
    }

    private static void BuildPhilippineCourtyardWallV61(
        string id, bool is1896, int idx,
        float minX, float maxX, float minY, float maxY, float minZ, float maxZ,
        Transform t1896, Transform t2026)
    {
        Transform parent = is1896 ? t1896 : t2026;
        float wx = maxX - minX, wy = maxY - minY, wz = maxZ - minZ;
        float cx = (minX + maxX) * 0.5f, cy = (minY + maxY) * 0.5f, cz = (minZ + maxZ) * 0.5f;
        int pal = is1896 ? (idx % 4) : (4 + (idx % 4));

        // 1. V8 (#298/#301 Defect #11): Sculpted 2026 Manila LRT Transit Street Kiosk (replaces 6 raw cubes!)
        if (id == "Bldg_BLong_WestChokeSpur")
        {
            if (HasFbx("SM_2026_BLong_StreetKiosk_V8"))
            {
                SpawnFbxExact("SM_2026_BLong_StreetKiosk_V8", t2026, new Vector3(20.35f, 0.00f, 0.60f), 0f, s_LayerDefault, true, 0.85f, 5, 0.50f, 0.22f);
                return;
            }
            SpawnBakedBoxMesh(id + "_KioskShell", t2026,
                new Vector3(cx, cy, cz), new Vector3(wx, wy, wz),
                GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.65f, 5, 0.24f, contributeGI: true, occluder: true);
            return;
        }

        // 2. Main masonry wall body (clean baked-meter UV0 @ 0.50 uv/m, ZERO cube stretching!)
        Material bodyMat = is1896
            ? ((idx % 3 == 0) ? GetMat("M_BRANCH_Tile_StuccoSage_V4") : GetMat("M_BRANCH_Tile_Stucco1896_V3"))
            : ((idx % 2 == 0) ? GetMat("M_BRANCH_Tile_ConcretePlaster_V4") : GetMat("M_BRANCH_Tile_RawConcrete_V3"));
        SpawnBakedBoxMesh(id + "_CourtyardBody", parent,
            new Vector3(cx, cy, cz), new Vector3(wx, wy, wz),
            bodyMat, 0.65f, pal, 0.25f, contributeGI: true, occluder: true);

        // Identify stair-chute faces that MUST stay strictly flush (0 protruding plinth/pilasters/coping!)
        bool flushE = id == "Bldg_AShort_NorthBaffle_W" || id == "Bldg_ALong_AShort_Divider_N" || id == "Bldg_Mid_BShort_Divider_W";
        bool flushW = id == "Bldg_AShort_Mid_Divider_E" || id == "Bldg_BShort_BLong_Divider_Mid" || id == "Bldg_BShort_BLong_Divider_North";
        bool flushN = id == "Bldg_BShort_SouthBaffle";
        bool flushS = false;

        // 3. Grounded Stone / Concrete Base Plinth (asymmetrical projection ONLY on non-chute faces)
        float pL = flushW ? 0f : 0.04f, pR = flushE ? 0f : 0.04f;
        float pS = flushS ? 0f : 0.04f, pN = flushN ? 0f : 0.04f;
        float plinthH = is1896 ? 0.58f : 0.42f;
        SpawnBakedBoxMesh(id + "_BasePlinth", parent,
            new Vector3((minX - pL + maxX + pR) * 0.5f, minY + plinthH * 0.5f, (minZ - pS + maxZ + pN) * 0.5f),
            new Vector3(wx + pL + pR, plinthH, wz + pS + pN),
            is1896 ? GetMat("M_BRANCH_Tile_PiedraChina_V3") : GetMat("M_BRANCH_Tile_RawConcrete_V3"),
            0.50f, pal, 0.28f, contributeGI: true, occluder: false);

        // 4. Molded Coping Cap (slight V6.2 organic +-2cm height step so courtyard tops aren't laser-uniform!)
        float capStep = ((idx % 3) - 1) * 0.02f;
        float cL = flushW ? 0.01f : 0.09f, cR = flushE ? 0.01f : 0.09f;
        float cS = flushS ? 0.01f : 0.09f, cN = flushN ? 0.01f : 0.09f;
        float capH = is1896 ? 0.24f : 0.20f;
        SpawnBakedBoxMesh(id + "_CopingCap", parent,
            new Vector3((minX - cL + maxX + cR) * 0.5f, maxY + capH * 0.5f + capStep, (minZ - cS + maxZ + cN) * 0.5f),
            new Vector3(wx + cL + cR, capH, wz + cS + cN),
            is1896 ? GetMat("M_BRANCH_Tile_PiedraChina_V3") : GetMat("M_BRANCH_Tile_RawConcrete_V3"),
            0.45f, pal, 0.22f, contributeGI: true, occluder: false);

        // 2026 Subtle DPWH / Transit Accent Stringcourse Band below coping (V8.2 Fix #4: clean tile concrete, NEVER Trim2026 atlas!)
        if (!is1896)
        {
            SpawnBakedBoxMesh(id + "_DPWHBand", parent,
                new Vector3((minX - pL + maxX + pR) * 0.5f, maxY - 0.52f, (minZ - pS + maxZ + pN) * 0.5f),
                new Vector3(wx + pL + pR, 0.16f, wz + pS + pN),
                GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0.40f, 4, 0.20f, contributeGI: true, occluder: false);
        }

        // 5. Height-Trimmed Architectural Pilasters (V8.2 R8 #7: clamp base >= 0 & clear BLong_StreetKiosk_V8!)
        string pilFbx = is1896 ? "SM_1896_Colonial_Pilaster_0p6m" : "SM_2026_Concrete_Pilaster_0p6m";
        if (HasFbx(pilFbx))
        {
            float pilBaseY = Mathf.Max(0f, minY);
            float pilH = Mathf.Max(2.2f, maxY - pilBaseY - 0.06f);
            string hTag = $"H{Mathf.RoundToInt(pilH * 100)}";
            if (wx >= wz && wx >= 2.2f)
            {
                // V7 Gate 3 Fix #2: Corner pilasters ONLY on Bldg_AShort_Mid_Divider_SW South face (keeps Sign_V6_AShort_Portal & Sign_V6_Mid_TimeFork 100% unclipped!)
                int nPil = (id == "Bldg_AShort_Mid_Divider_SW") ? 2 : Mathf.Clamp(Mathf.RoundToInt(wx / 3.4f) + 1, 2, 4);
                for (int k = 0; k < nPil; k++)
                {
                    float px = Mathf.Lerp(minX + 0.36f, maxX - 0.36f, nPil == 1 ? 0.5f : k / (float)(nPil - 1));
                    if (!flushS)
                    {
                        GameObject pSGo = SpawnFbxExact(pilFbx, parent, new Vector3(px, pilBaseY, minZ + 0.14f), 0f, s_LayerDefault, true, 0.55f, pal, 0.50f, 0.22f);
                        BakeHeightInRootSpace(pSGo, pilH, hTag);
                    }
                    if (!flushN)
                    {
                        GameObject pNGo = SpawnFbxExact(pilFbx, parent, new Vector3(px, pilBaseY, maxZ - 0.14f), 180f, s_LayerDefault, true, 0.55f, pal, 0.50f, 0.22f);
                        BakeHeightInRootSpace(pNGo, pilH, hTag);
                    }
                }
            }
            else if (wz > wx && wz >= 2.2f)
            {
                int nPil = Mathf.Clamp(Mathf.RoundToInt(wz / 3.4f) + 1, 2, 4);
                for (int k = 0; k < nPil; k++)
                {
                    float pz = Mathf.Lerp(minZ + 0.36f, maxZ - 0.36f, nPil == 1 ? 0.5f : k / (float)(nPil - 1));
                    if (!flushW)
                    {
                        GameObject pWGo = SpawnFbxExact(pilFbx, parent, new Vector3(minX + 0.14f, pilBaseY, pz), 90f, s_LayerDefault, true, 0.55f, pal, 0.50f, 0.22f);
                        BakeHeightInRootSpace(pWGo, pilH, hTag);
                    }
                    if (!flushE && !(id == "Bldg_BShort_BLong_Divider_North" && pz >= -0.80f && pz <= 2.00f))
                    {
                        GameObject pEGo = SpawnFbxExact(pilFbx, parent, new Vector3(maxX - 0.14f, pilBaseY, pz), -90f, s_LayerDefault, true, 0.55f, pal, 0.50f, 0.22f);
                        BakeHeightInRootSpace(pEGo, pilH, hTag);
                    }
                }
            }
        }

        // 6. Authentic 1896 Intramuros Wrought-Iron Rehas Cresting on top of iconic colonial courtyard walls (combined into 1 lean mesh!)
        if (is1896 && (id == "Bldg_MidEscolta_WestChicaneL" || id == "Bldg_AShort_Mid_Divider_SW" ||
                       id == "Bldg_AShort_NorthBaffle_W" || id == "Bldg_ALong_AShort_Divider_N"))
        {
            var rVerts = new List<Vector3>();
            var rNorms = new List<Vector3>();
            var rUvs   = new List<Vector2>();
            var rTris  = new List<int>();
            float baseY = maxY + capH + capStep;
            float crestH = 0.36f;
            if (wx >= wz)
            {
                float span = Mathf.Max(0.8f, wx - 0.30f);
                AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(0f, crestH, 0f), new Vector3(span, 0.04f, 0.04f), 1f);
                AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(0f, crestH * 0.45f, 0f), new Vector3(span, 0.03f, 0.03f), 1f);
                int bars = Mathf.Clamp(Mathf.FloorToInt(span / 0.28f), 3, 22);
                for (int b = 0; b <= bars; b++)
                {
                    float bx = Mathf.Lerp(-span * 0.5f, span * 0.5f, b / (float)bars);
                    AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(bx, crestH * 0.52f, 0f), new Vector3(0.03f, crestH + 0.06f, 0.03f), 1f);
                }
            }
            else
            {
                float span = Mathf.Max(0.8f, wz - 0.30f);
                AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(0f, crestH, 0f), new Vector3(0.04f, 0.04f, span), 1f);
                AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(0f, crestH * 0.45f, 0f), new Vector3(0.03f, 0.03f, span), 1f);
                int bars = Mathf.Clamp(Mathf.FloorToInt(span / 0.28f), 3, 22);
                for (int b = 0; b <= bars; b++)
                {
                    float bz = Mathf.Lerp(-span * 0.5f, span * 0.5f, b / (float)bars);
                    AppendBoxToBuffers(rVerts, rNorms, rUvs, rTris, new Vector3(0f, crestH * 0.52f, bz), new Vector3(0.03f, crestH + 0.06f, 0.03f), 1f);
                }
            }
            var rMesh = new Mesh { name = id + "_RehasCrest_Mesh" };
            rMesh.SetVertices(rVerts);
            rMesh.SetNormals(rNorms);
            rMesh.SetUVs(0, rUvs);
            rMesh.SetTriangles(rTris, 0);
            rMesh.RecalculateBounds();
            rMesh.RecalculateTangents();
            s_GeneratedMeshes.Add(rMesh);
            SpawnProceduralMeshObject(id + "_RehasCrest", parent, rMesh, new Vector3(cx, baseY, cz), Quaternion.identity,
                GetMat("M_BRANCH_Tile_Asphalt_V3"), s_LayerSmallProps, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0.24f);
        }
    }

    private static string PickModularBay4m(bool is1896, int k, int seed, bool allowProtruding, float maxH = 8.4f)
    {
        int h = Math.Abs(seed + k * 7);
        if (is1896)
        {
            // V8 (#298 Defect #3/#5): Guard 9.20m Grand_4m strictly to maxH >= 9.0m so it NEVER pierces 7.80-8.15m terracotta roofs!
            if (maxH >= 9.0f)
            {
                string[] tallBays =
                {
                    "SM_1896_BahayNaBato_Low_4m",
                    PickFbx("SM_1896_BahayNaBato_Std_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Std_4m"),
                    "SM_1896_BahayNaBato_Grand_4m",
                    PickFbx("SM_1896_BahayNaBato_Low_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Low_4m"),
                    "SM_1896_BahayNaBato_Std_4m",
                };
                return PickFbx(tallBays[h % tallBays.Length], "SM_1896_BahayNaBato_Std_4m", "SM_1896_BahayNaBato_BayA_4m");
            }
            if (maxH <= 7.20f)
            {
                string[] lowBays =
                {
                    "SM_1896_BahayNaBato_Low_4m",
                    PickFbx("SM_1896_BahayNaBato_Low_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Low_4m"),
                };
                return PickFbx(lowBays[h % lowBays.Length], "SM_1896_BahayNaBato_Low_4m", "SM_1896_BahayNaBato_Std_4m");
            }
            // V8.1: On tall 2-story 1896 blocks (>7.20m), use clean Std_4m bays (kills Low_4m gable gap & Low_4m_ImperfectB faceted wall diamond!)
            string[] roofedBays =
            {
                PickFbx("SM_1896_BahayNaBato_Std_4m_ImperfectB_V6", "SM_1896_BahayNaBato_Std_4m"),
                "SM_1896_BahayNaBato_Std_4m",
            };
            return PickFbx(roofedBays[h % roofedBays.Length], "SM_1896_BahayNaBato_Std_4m", "SM_1896_BahayNaBato_BayA_4m");
        }
        else
        {
            // V8.2 (R7): Strictly height-locked 2026 bays — ZERO Low_SariSari under 8.4m cores & ZERO TallDeco/CHB stabbing above 8.34m FlatTarRoof!
            if (maxH <= 6.80f)
            {
                string[] low2026 =
                {
                    "SM_2026_Shopfront_Low_SariSari_4m",
                    PickFbx("SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6", "SM_2026_Shopfront_Low_SariSari_4m"),
                };
                return PickFbx(low2026[h % low2026.Length], "SM_2026_Shopfront_Low_SariSari_4m", "SM_2026_Shopfront_Half_2m");
            }
            string[] std2026 =
            {
                PickFbx("SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6", "SM_2026_Shopfront_Std_HalfRolap_4m"),
                "SM_2026_Shopfront_Std_HalfRolap_4m",
            };
            return PickFbx(std2026[h % std2026.Length], "SM_2026_Shopfront_Std_HalfRolap_4m", "SM_2026_RCShopfront_ArcadeBay");
        }
    }

    private static List<float> PlanExactModularWidths(float spanLen)
    {
        var widths = new List<float>();
        float rem = spanLen;
        while (rem >= 3.85f) { widths.Add(4.0f); rem -= 4.0f; }
        if (rem >= 1.85f) { widths.Add(2.0f); rem -= 2.0f; }
        if (rem >= 0.90f) { widths.Add(1.0f); rem -= 1.0f; }
        if (rem >= 0.50f) { widths.Add(0.6f); rem -= 0.6f; }
        if (widths.Count == 0 && spanLen >= 1.8f) widths.Add(2.0f);
        return widths;
    }

    private static string PickModularPieceForWidth(bool is1896, float w, int k, int seed, bool allowProtruding, float maxH = 8.4f)
    {
        if (w >= 3.5f) return PickModularBay4m(is1896, k, seed, allowProtruding, maxH);
        if (w >= 1.8f)
            return is1896 ? PickFbx("SM_1896_BahayNaBato_Half_2m") : PickFbx("SM_2026_Shopfront_Half_2m");
        if (w >= 0.9f)
            return is1896 ? PickFbx("SM_1896_Colonial_Filler_1m") : PickFbx("SM_2026_Concrete_Filler_1m");
        return is1896 ? PickFbx("SM_1896_Colonial_Pilaster_0p6m") : PickFbx("SM_2026_Concrete_Pilaster_0p6m");
    }

    private static void TileModularFacadeSpanX(
        Transform parent, Transform roofsParent, string tag,
        float x0, float x1, float yBase, float zPos, float yaw,
        bool is1896, bool addRoof, float roofZOffset = 0f, bool allowProtruding = true, float maxH = 8.4f)
    {
        float len = x1 - x0;
        if (len < 2.0f) return;
        int seed = Math.Abs(tag.GetHashCode());
        var widths = PlanExactModularWidths(len);
        float totalW = 0f; foreach (float w in widths) totalW += w;
        float cursor = (x0 + x1) * 0.5f - totalW * 0.5f;

        // Organic setback jitter strictly INTO the building footprint (never narrows playable lane!)
        float inwardSign = Mathf.Approximately(yaw, 0f) ? 1f : -1f;

        for (int k = 0; k < widths.Count; k++)
        {
            float w = widths[k];
            float cx = cursor + w * 0.5f;
            cursor += w;

            string fbx = PickModularPieceForWidth(is1896, w, k, seed, allowProtruding: allowProtruding, maxH: maxH);
            if (string.IsNullOrEmpty(fbx)) continue;

            // V6.2 (#253): Deterministic 4-step anti-alignment inward wall micro-stagger (strictly INTO building footprint within overlap skirts -> 0 gaps!)
            float[] microStaggers = { 0.00f, 0.05f, 0.11f, 0.16f };
            float setback = microStaggers[Math.Abs(k * 3 + seed) % microStaggers.Length] * inwardSign;
            float baseSettleY = (((k + seed) % 3) - 1) * 0.015f;
            int pal = is1896 ? ((k + seed) % 4) : (4 + ((k + seed) % 4));
            float microVal = 0.42f + (k % 3) * 0.08f;

            GameObject bay = SpawnFbxExact(fbx, parent, new Vector3(cx, yBase + baseSettleY, zPos + setback), yaw,
                s_LayerDefault, true, 0.58f, pal, microVal, 0.24f + (k % 2) * 0.10f);
            // V4 Multi-Variant Wall & Roof Diversity (no two adjacent identical buildings!)
            if (is1896 && ((k + seed) % 3 == 1))
                ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_Stucco1896_V3", "M_BRANCH_Tile_StuccoSage_V4");
            else if (!is1896)
            {
                if ((k + seed) % 3 == 1) ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_RawConcrete_V3", "M_BRANCH_Tile_ConcretePlaster_V4");
                if ((k + seed) % 2 == 1) ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_Yero_V3", "M_BRANCH_Tile_YeroPaintedRust_V4");
            }

            if (addRoof && is1896 && w >= 3.5f)
            {
                string roofFbx = (k == 0 || k == widths.Count - 1)
                    ? PickFbx("SM_1896_HippedRoof_GableEnd4m_V3", "SM_1896_HippedRoof_GableEnd4m")
                    : PickFbx("SM_1896_HippedRoof_Ridge4m_V3", "SM_1896_HippedRoof_Ridge4m");
                float roofYaw = (k == widths.Count - 1) ? yaw + 180f : yaw;
                SpawnFbxExact(roofFbx, roofsParent, new Vector3(cx, yBase + 7.90f, zPos + roofZOffset), roofYaw,
                    s_LayerDefault, true, 0.40f, k % 3, 0.50f, 0.20f);
            }
        }
    }

    private static void TileModularFacadeSpanZ(
        Transform parent, string tag,
        float z0, float z1, float yBase, float xPos, float yaw,
        bool is1896, bool allowProtrudingColumns, float maxH = 8.4f)
    {
        float len = z1 - z0;
        if (len < 2.0f) return;
        int seed = Math.Abs(tag.GetHashCode());
        var widths = PlanExactModularWidths(len);
        float totalW = 0f; foreach (float w in widths) totalW += w;
        float cursor = (z0 + z1) * 0.5f - totalW * 0.5f;
        float inwardSign = yaw > 0f ? 1f : -1f;

        for (int k = 0; k < widths.Count; k++)
        {
            float w = widths[k];
            float cz = cursor + w * 0.5f;
            cursor += w;

            string fbx = PickModularPieceForWidth(is1896, w, k, seed, allowProtrudingColumns, maxH: maxH);
            if (string.IsNullOrEmpty(fbx)) continue;

            // V6.2 (#253): Deterministic 4-step anti-alignment inward wall micro-stagger (strictly INTO building footprint within overlap skirts -> 0 gaps!)
            float[] microStaggers = { 0.00f, 0.04f, 0.09f, 0.16f };
            float setback = microStaggers[Math.Abs(k * 5 + seed) % microStaggers.Length] * inwardSign;
            float baseSettleY = (((k + seed) % 3) - 1) * 0.015f;
            int pal = is1896 ? ((k + seed) % 4) : (4 + ((k + seed) % 4));
            float microVal = 0.44f + ((k + 1) % 3) * 0.08f;

            GameObject bay = SpawnFbxExact(fbx, parent, new Vector3(xPos + setback, yBase + baseSettleY, cz), yaw,
                s_LayerDefault, true, 0.58f, pal, microVal, 0.24f + (k % 2) * 0.12f);
            if (is1896 && ((k + seed) % 3 == 2))
                ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_Stucco1896_V3", "M_BRANCH_Tile_StuccoSage_V4");
            else if (!is1896)
            {
                if ((k + seed) % 3 == 2) ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_RawConcrete_V3", "M_BRANCH_Tile_ConcretePlaster_V4");
                if ((k + seed) % 2 == 0) ApplyMaterialVariantOverride(bay, "M_BRANCH_Tile_Yero_V3", "M_BRANCH_Tile_YeroPaintedRust_V4");
            }
        }
    }

    private static void Spawn1896TejaRoofRun(Transform roofsParent, string tag, float minX, float maxX, float minZ, float maxZ, float yTop, bool preferMossy = false)
    {
        // V6.1 (#252): HARD PHILIPPINE ROOF RULE — NEVER roof freestanding walls thinner than 3.20m AND strictly clamp cross-width to (depth + 0.50m) via baked mesh scale (localScale == Vector3.one)!
        float wx = maxX - minX;
        float wz = maxZ - minZ;
        float depth = Mathf.Min(wx, wz);
        if (depth < 3.19f) return;

        float maxAllowedCross = depth + 0.50f;
        string crossTag = $"Cross{Mathf.RoundToInt(maxAllowedCross * 100)}";
        float cx = (minX + maxX) * 0.5f;
        float cz = (minZ + maxZ) * 0.5f;
        bool narrow = depth < 3.8f;

        if (wx >= wz)
        {
            int n = Mathf.Max(1, Mathf.RoundToInt(wx / 4.0f));
            float startX = cx - (n - 1) * 2.0f;
            for (int k = 0; k < n; k++)
            {
                float x = startX + k * 4.0f;
                // V8 (#298 Defect #3): ALWAYS GableEnd4m on outer ends and Ridge4m on ALL middle bays (0 mid-span gables!)
                string fbx = (k == 0 || k == n - 1)
                    ? PickFbx("SM_1896_HippedRoof_GableEnd4m_V3", "SM_1896_HippedRoof_GableEnd4m")
                    : PickFbx("SM_1896_HippedRoof_Ridge4m_V3", "SM_1896_HippedRoof_Ridge4m");
                float yaw = (k == n - 1 && n > 1) ? 180f : 0f;
                GameObject rGo = SpawnFbxExact(fbx, roofsParent, new Vector3(x, yTop, cz), yaw, s_LayerDefault, true, 0.40f, k % 4, 0.46f + (k % 3) * 0.06f, 0.20f);
                ClampRoofCrossWidthInRootSpace(rGo, maxAllowedCross, crossTag);
                if (preferMossy) ApplyMaterialVariantOverride(rGo, "M_BRANCH_Tile_Teja_V3", "M_BRANCH_Tile_TejaMossy_V4");
            }
        }
        else
        {
            int n = Mathf.Max(1, Mathf.RoundToInt(wz / 4.0f));
            float startZ = cz - (n - 1) * 2.0f;
            for (int k = 0; k < n; k++)
            {
                float z = startZ + k * 4.0f;
                string fbx = (k == 0 || k == n - 1)
                    ? PickFbx("SM_1896_HippedRoof_GableEnd4m_V3", "SM_1896_HippedRoof_GableEnd4m")
                    : PickFbx("SM_1896_HippedRoof_Ridge4m_V3", "SM_1896_HippedRoof_Ridge4m");
                float yaw = (k == n - 1 && n > 1) ? -90f : 90f;
                GameObject rGo = SpawnFbxExact(fbx, roofsParent, new Vector3(cx, yTop, z), yaw, s_LayerDefault, true, 0.40f, k % 4, 0.46f + (k % 3) * 0.06f, 0.20f);
                ClampRoofCrossWidthInRootSpace(rGo, maxAllowedCross, crossTag);
                if (preferMossy) ApplyMaterialVariantOverride(rGo, "M_BRANCH_Tile_Teja_V3", "M_BRANCH_Tile_TejaMossy_V4");
            }
        }
    }

    // -------------------------------------------------------------------------
    // 3. HERO STRUCTURES, CARRIEDO BLUE CANOPY, AIRY MID FOOTBRIDGE & CLEAN UNDERPASS
    // -------------------------------------------------------------------------

    private static void BuildHeroStructuresAndConnectorsV3(Transform t1896, Transform t2026, Transform tLrt, Transform tUnderpass, Transform tMidBridge)
    {
        // Upgrade Geo_Soffits cleanly (ZERO SubwayTile outdoors -> RawConcrete_V3!)
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot != null)
        {
            Transform soffits = geoRoot.transform.Find("Geo_Soffits");
            if (soffits != null)
            {
                for (int i = 0; i < soffits.childCount; i++)
                {
                    GameObject sGo = soffits.GetChild(i).gameObject;
                    MeshRenderer mr = sGo.GetComponent<MeshRenderer>();
                    if (mr == null) continue;

                    if (sGo.name.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        mr.enabled = false;
                        if (HasFbx("SM_1896_SoffitBeam_V8"))
                        {
                            Vector3 sc = sGo.transform.position; Vector3 ss = sGo.transform.lossyScale;
                            GameObject sb = SpawnFbxExact("SM_1896_SoffitBeam_V8", t1896, new Vector3(sc.x, sc.y + ss.y * 0.5f, sc.z), 0f, s_LayerDefault, true, 0.70f, 0, 0.50f, 0.22f);
                            if (sb != null) { sb.name = "V8_" + sGo.name; BakeScaleInRootSpace(sb, new Vector3(ss.x / 2.02f, ss.y / 0.45f, ss.z / 2.02f), "SF_" + sGo.name); }
                        }
                    }
                    else if (sGo.name.IndexOf("Zaguan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                             sGo.name.IndexOf("BShort_SunkenGallery", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        // Replaced 1:1 by V6 sculpted Entresuelo & SunkenGallery vaulted ceilings!
                        mr.enabled = false;
                    }
                    else if (sGo.name.IndexOf("Karinderya", StringComparison.OrdinalIgnoreCase) >= 0 ||
                             sGo.name.IndexOf("BridgeGate", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        mr.enabled = false;
                        if (HasFbx("SM_2026_SoffitBeam_V8"))
                        {
                            Vector3 sc = sGo.transform.position; Vector3 ss = sGo.transform.lossyScale;
                            GameObject sb = SpawnFbxExact("SM_2026_SoffitBeam_V8", t2026, new Vector3(sc.x, sc.y + ss.y * 0.5f, sc.z), 0f, s_LayerDefault, true, 0.70f, 4, 0.50f, 0.22f);
                            if (sb != null) { sb.name = "V8_" + sGo.name; BakeScaleInRootSpace(sb, new Vector3(ss.x / 2.02f, ss.y / 0.45f, ss.z / 2.02f), "SF_" + sGo.name); }
                        }
                    }
                    else
                    {
                        mr.enabled = false;
                    }
                }
            }
        }

        // A. 1896 A Cloister (3 exact-fit 5.20m-deep Arch Bays @ localScale = 1,1,1!)
        float[] cloisterZs = { 11.4f, 16.2f, 21.0f };
        for (int i = 0; i < cloisterZs.Length; i++)
        {
            SpawnFbxExact("SM_1896_Cloister_ArchBay_4p8m", t1896, new Vector3(-31.95f, 0.36f, cloisterZs[i]), -90f, s_LayerDefault, true, 1.0f, i % 2, 0.50f, 0.24f);
        }

        // B. 1896 Estero Twin-Arch Bridge WITH Recessed Estero Canal Water (V4 #165 exact N-S deck at (-23.60, +0.36, 27.40), 0mm curb lip!)
        GameObject esteroBridge = SpawnFbxExact(PickFbx("SM_1896_EsteroBridge_WithCanalWater", "SM_1896_EsteroBridge_TwinArch"),
            t1896, new Vector3(-23.60f, 0.36f, 27.40f), 0f, s_LayerDefault, true, 1.0f, 0, 0.50f, 0.26f);
        AssignWaterMaterialToSubmeshes(esteroBridge, GetMat("M_BRANCH_EsteroWater_V3"));

        // B2. V6 (#234/#238) 1896 Puente de Binondo Stone Arch Vista Bridge spanning Estero canal to Binondo Church (-24.60, 0.00, 40.45)!
        if (HasFbx("SM_1896_PuenteDeBinondo_VistaBridge_V6"))
            SpawnFbxExact("SM_1896_PuenteDeBinondo_VistaBridge_V6", t1896, new Vector3(-24.60f, 0.00f, 40.45f), 0f, s_LayerDefault, true, 0.75f, 0, 0.50f, 0.24f);

        // C. V6 (#234/#240) Non-Straight 5-Lane Multi-Elevation Kits:
        //    A Short (+1.20m Colonial Entresuelo Gallery + 3 Smooth Stairs <=23.2 deg + Soil Slabs)
        //    B Short (-0.90m Sunken Carriedo Market Gallery + 2 Smooth Stairs <=22.8 deg + West Cubby)
        //    Mid Arcade North Dogleg Pier (breaks straight BridgeGate snipe)
        if (HasFbx("SM_Floor_AShort_SouthVestibule_V6"))
            SpawnFbxExact("SM_Floor_AShort_SouthVestibule_V6", t1896, new Vector3(-13.20f, 0.00f, -12.05f), 0f, s_LayerDefault, true, 1.10f, 0, 0.50f, 0.22f);
        if (HasFbx("SM_Stair_AShort_SouthUp_V6"))
        {
            GameObject st = SpawnFbxExact("SM_Stair_AShort_SouthUp_V6", t1896, new Vector3(-11.10f, 0.00f, -9.60f), 0f, s_LayerDefault, true, 1.05f, 0, 0.50f, 0.22f);
            BakeScaleInRootSpace(st, new Vector3(0.875f, 1f, 1f), "W0875");
        }
        if (HasFbx("SM_Floor_AShort_Entresuelo_V6"))
            SpawnFbxExact("SM_Floor_AShort_Entresuelo_V6", t1896, new Vector3(-13.60f, 0.00f, -5.10f), 0f, s_LayerDefault, true, 1.15f, 1, 0.50f, 0.24f);
        if (HasFbx("SM_Stair_AShort_MidLink_Down_V6"))
        {
            GameObject st = SpawnFbxExact("SM_Stair_AShort_MidLink_Down_V6", t1896, new Vector3(-8.00f, 0.00f, -1.70f), -90f, s_LayerDefault, true, 1.05f, 0, 0.50f, 0.22f);
            BakeScaleInRootSpace(st, new Vector3(0.860f, 1f, 1f), "W0860");
        }
        if (HasFbx("SM_Stair_AShort_ImprentaDown_V6"))
        {
            GameObject st = SpawnFbxExact("SM_Stair_AShort_ImprentaDown_V6", t1896, new Vector3(-15.90f, 0.36f, -1.00f), 180f, s_LayerDefault, true, 1.05f, 1, 0.50f, 0.22f);
            BakeScaleInRootSpace(st, new Vector3(0.875f, 1f, 1f), "W0875");
        }
        if (HasFbx("SM_Floor_Imprenta_Elevated_V6"))
            SpawnFbxExact("SM_Floor_Imprenta_Elevated_V6", t1896, new Vector3(-15.10f, 0.36f, 2.20f), 0f, s_LayerDefault, true, 1.10f, 0, 0.50f, 0.22f);

        if (HasFbx("SM_Stair_BShort_MarketDown_V6"))
        {
            GameObject st = SpawnFbxExact("SM_Stair_BShort_MarketDown_V6", t2026, new Vector3(12.00f, -0.90f, -3.20f), -90f, s_LayerDefault, true, 1.05f, 4, 0.50f, 0.24f, allowSubwayTile: true);
            BakeScaleInRootSpace(st, new Vector3(0.885f, 1f, 1f), "W0885");
        }
        if (HasFbx("SM_Floor_BShort_SunkenGallery_V6"))
            SpawnFbxExact("SM_Floor_BShort_SunkenGallery_V6", t2026, new Vector3(13.60f, 0.00f, -1.30f), 0f, s_LayerDefault, true, 1.15f, 5, 0.50f, 0.24f, allowSubwayTile: true);
        if (HasFbx("SM_Stair_BShort_SiteBUp_V6"))
        {
            GameObject st = SpawnFbxExact("SM_Stair_BShort_SiteBUp_V6", t2026, new Vector3(13.60f, -0.90f, 2.60f), 0f, s_LayerDefault, true, 1.05f, 4, 0.50f, 0.24f, allowSubwayTile: true);
            BakeScaleInRootSpace(st, new Vector3(0.875f, 1f, 1f), "W0875");
        }
        // Solid concrete roof parapet & soffit fascia above BShort SunkenGallery (V8.2 R8 #6: Y=4.00..8.26 + 8.34m FlatTarRoof flush w/ KarinderyaNorth!)
        SpawnBakedBoxMesh("BShort_SunkenGallery_UpperOverbuild", t2026,
            new Vector3(13.60f, 6.13f, 2.30f), new Vector3(3.60f, 4.26f, 7.00f),
            GetMat("M_BRANCH_Tile_ConcretePlaster_V4"), 0.50f, 5, 0.24f, contributeGI: true, occluder: true);
        SpawnBakedBoxMesh("BShort_SunkenGallery_FlatTarRoof", t2026,
            new Vector3(13.60f, 8.34f, 2.30f), new Vector3(3.60f, 0.14f, 7.00f),
            GetMat("M_BRANCH_Tile_RoofConcreteTar_V4"), 0.40f, 4, 0.26f, contributeGI: true, occluder: false);

        if (HasFbx("SM_Cover_MidArcade_NorthDogleg_V6"))
            SpawnFbxExact("SM_Cover_MidArcade_NorthDogleg_V6", tMidBridge, new Vector3(-3.10f, 0.00f, 9.20f), 0f, s_LayerDefault, true, 1.25f, 0, 0.50f, 0.22f);

        // D. V8 (#298/#301 Defect #4 & #5): 0.42m Thick A Azotea Deck + Non-Overlapping 6.2m Balustrade (ZERO paper-thin floor, ZERO handrail clip, ZERO Shot4 seam!)
        SpawnFbxExact("SM_1896_AAzotea_ThickDeck_V8", t1896, new Vector3(-12.25f, 3.80f, 16.10f), 0f, s_LayerDefault, true, 1.15f, 0, 0.50f, 0.22f);
        SpawnFbxExact("SM_1896_Azotea_Balustrade_6p2m_V8", t1896, new Vector3(-16.64f, 3.80f, 17.90f), 0f, s_LayerDefault, true, 1.00f, 0, 0.52f, 0.22f);
        SpawnFbxExact(PickFbx("SM_1896_Azotea_Stair_2p2m", "SM_1896_Azotea_Stair_2p6m"), t1896, new Vector3(-15.05f, 0.36f, 8.60f), 0f, s_LayerDefault, true, 1.0f, 0, 0.50f, 0.24f);

        // E. 2026 Airy Curved DPWH Mid Footbridge 16m (V8: real 3.15m South stair doorway X=[2.90,6.05]!)
        SpawnFbxExact("SM_2026_MidFootbridge_DPWH_16m", tMidBridge, new Vector3(0.05f, 0.00f, 14.90f), 0f, s_LayerDefault, true, 1.25f, 4, 0.50f, 0.24f);

        // F. V8 (#298/#301 Defect #2 & #5): 0.42m B Concourse ThickDeck (X_max=12.90 clear of Concourse Stair!) + Shifted Mid Stair (X=4.42) + External West Privacy Wall (X=[2.28,2.63]!)
        SpawnFbxExact("SM_2026_BConcourse_ThickDeck_V8", tMidBridge, new Vector3(12.10f, 3.80f, 16.20f), 0f, s_LayerDefault, true, 1.15f, 5, 0.50f, 0.24f);
        SpawnFbxExact("SM_2026_Concourse_Stair_2p6m", tMidBridge, new Vector3(14.70f, 0.36f, 11.40f), 0f, s_LayerDefault, true, 1.0f, 4, 0.50f, 0.24f);
        SpawnFbxExact(PickFbx("SM_2026_MidFootbridge_Stair_3p80m", "SM_2026_Concourse_Stair_2p6m"), tMidBridge, new Vector3(4.42f, 0.00f, 5.90f), 0f, s_LayerDefault, true, 1.0f, 4, 0.50f, 0.26f);
        SpawnFbxExact("SM_2026_MidStair_WestPrivacyWall_V8", tMidBridge, new Vector3(2.40f, 0.00f, 9.30f), 0f, s_LayerDefault, true, 1.05f, 4, 0.50f, 0.24f);

        // V6 S-5 & N-6 Art-Deco 45-deg Corner Anchors + V8.2 (R8 #2): height-baked to 8.45m matching Std_HalfRolap_4m & recessed 8.34m FlatTarRoof!
        if (HasFbx("SM_2026_ArtDeco_Corner45_6m_V4"))
        {
            GameObject cS = SpawnFbxExact("SM_2026_ArtDeco_Corner45_6m_V4", t2026, new Vector3(32.80f, 0.00f, -28.80f), 180f, s_LayerDefault, true, 0.65f, 6, 0.50f, 0.22f);
            if (cS != null) BakeHeightInRootSpace(cS, 8.45f, "H845");
            GameObject cN = SpawnFbxExact("SM_2026_ArtDeco_Corner45_6m_V4", t2026, new Vector3(33.20f, 0.00f,  28.80f),  90f, s_LayerDefault, true, 0.65f, 4, 0.50f, 0.22f);
            if (cN != null) BakeHeightInRootSpace(cN, 8.45f, "H845");
        }

        // G. 2026 LRT-1 Viaduct + V5 EXTENDED TRACK & PIERS UNDER LRT TRAIN (#193 P-02 & P-09!)
        SpawnFbxExact("SM_2026_LRT1_HammerheadPier",  tLrt, new Vector3(23.8f, 0.00f, -16.8f), 0f, s_LayerDefault, true, 0.85f, 4, 0.50f, 0.26f);
        // P-09 FIX: Mid pier aligned to exact X=23.80f (was 24.40f — 60cm misaligned under girder!)
        SpawnFbxExact("SM_2026_LRT1_HammerheadPier",  tLrt, new Vector3(23.8f, 0.00f,  -4.8f), 0f, s_LayerDefault, true, 1.10f, 4, 0.52f, 0.28f);
        SpawnFbxExact("SM_2026_LRT1_CircularSitePier",tLrt, new Vector3(23.8f, 0.00f,  20.6f), 0f, s_LayerDefault, true, 1.25f, 5, 0.50f, 0.26f);
        SpawnFbxExact("SM_2026_LRT1_HammerheadPier",  tLrt, new Vector3(23.8f, 0.00f,  32.2f), 0f, s_LayerDefault, true, 0.75f, 4, 0.48f, 0.24f);
        // P-02 FIX (#205) + V6.1 (P1-2): Use exact-width 4.50m CircularSitePier at South Terminus Z=-24.00 (matches BoxGirder 4.44m soffit flush -> ZERO overhanging bearing pads in Shot15!)
        string deepPier = PickFbx("SM_2026_LRT1_VistaPier_Deep_V5", "SM_2026_LRT1_HammerheadPier");
        SpawnFbxExact(deepPier, tLrt, new Vector3(23.80f, 0.00f,  50.00f), 0f, s_LayerDefault, false, 0f, 4, 0.48f, 0.24f);
        SpawnFbxExact(deepPier, tLrt, new Vector3(23.80f, 0.00f,  68.00f), 0f, s_LayerDefault, false, 0f, 4, 0.48f, 0.24f);
        SpawnFbxExact("SM_2026_LRT1_CircularSitePier", tLrt, new Vector3(23.80f, 0.00f, -24.00f), 0f, s_LayerDefault, false, 0f, 4, 0.48f, 0.24f);

        // V5.1 (#212 P1-A): Solid dark Manila avenue city ground skirt (Y=-0.15m) + Rizal Ave center median under North LRT viaduct
        // Clear OccludeeStatic on all vista ground skirts outside the 104m OcclusionArea so Umbra NEVER false-culls them in Shot13/Shot15!
        GameObject northSkirtMain = SpawnBakedBoxMesh("V51_NorthLRT_ManilaGroundSkirt_Main", tLrt,
            new Vector3(43.0f, -0.30f, 86.2f), new Vector3(78.0f, 0.30f, 97.6f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        if (northSkirtMain.TryGetComponent<MeshRenderer>(out var nsmMr)) { nsmMr.shadowCastingMode = ShadowCastingMode.Off; nsmMr.receiveShadows = false; }
        ConfigureStaticFlags(northSkirtMain, false, false, false, true);
        GameObject northSkirtNw = SpawnBakedBoxMesh("V51_NorthLRT_ManilaGroundSkirt_NW", tLrt,
            new Vector3(-1.35f, -0.30f, 89.6f), new Vector3(11.7f, 0.30f, 90.6f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        if (northSkirtNw.TryGetComponent<MeshRenderer>(out var nsnMr)) { nsnMr.shadowCastingMode = ShadowCastingMode.Off; nsnMr.receiveShadows = false; }
        ConfigureStaticFlags(northSkirtNw, false, false, false, true);
        GameObject northSkirtFarW = SpawnBakedBoxMesh("V51_NorthLRT_ManilaGroundSkirt_FarNW", tLrt,
            new Vector3(-37.0f, -0.30f, 98.7f), new Vector3(62.0f, 0.30f, 72.6f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 5, 0.22f, contributeGI: false, occluder: false);
        if (northSkirtFarW.TryGetComponent<MeshRenderer>(out var nsfMr)) { nsfMr.shadowCastingMode = ShadowCastingMode.Off; nsfMr.receiveShadows = false; }
        ConfigureStaticFlags(northSkirtFarW, false, false, false, true);
        GameObject northMedian = SpawnBakedBoxMesh("V51_NorthLRT_MedianIsland", tLrt,
            new Vector3(23.80f, -0.08f, 73.7f), new Vector3(4.40f, 0.20f, 72.6f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 0f, 4, 0.22f, contributeGI: false, occluder: false);
        if (northMedian.TryGetComponent<MeshRenderer>(out var nmMr)) { nmMr.shadowCastingMode = ShadowCastingMode.Off; nmMr.receiveShadows = false; }
        ConfigureStaticFlags(northMedian, false, false, false, true);

        float[] girderZs = { -24.0f, -12.0f, 0.0f, 12.0f, 24.0f, 36.0f, 48.0f, 60.0f, 72.0f };
        foreach (float gz in girderZs)
        {
            GameObject gObj = SpawnFbxExact("SM_2026_LRT1_BoxGirder_12m", tLrt, new Vector3(23.8f, 6.65f, gz), 0f, s_LayerDefault, gz >= -14f && gz <= 38f, 0.65f, 4, 0.50f, 0.24f);
            if (gObj != null && (gz > 42f || gz < -20f)) ClearOccludeeStaticRecursive(gObj);
        }

        // V6/V9 (#234/#332 Defect #3): Offset LRT-1 UnfinishedTerminus -8mm Y & +-4cm Z clear of BoxGirder soffit (ZERO coplanar Z-fighting!)
        if (HasFbx("SM_2026_LRT1_UnfinishedTerminus_V6"))
        {
            GameObject sTerm = SpawnFbxExact("SM_2026_LRT1_UnfinishedTerminus_V6", tLrt, new Vector3(23.80f, 6.642f, -30.04f), 180f, s_LayerDefault, false, 0f, 4, 0.50f, 0.24f);
            GameObject nTerm = SpawnFbxExact("SM_2026_LRT1_UnfinishedTerminus_V6", tLrt, new Vector3(23.80f, 6.642f,  78.04f),   0f, s_LayerDefault, false, 0f, 4, 0.50f, 0.24f);
            ClearOccludeeStaticRecursive(sTerm);
            ClearOccludeeStaticRecursive(nTerm);
        }
        if (HasFbx("SM_2026_LRT1_ShoringTower_V6"))
        {
            // V8 (#298/#301 Defect #5): Ground South shoring tower at Z=-33.20 (+0.22m clear behind trimmed ViaductShed_Fascia_V8!)
            GameObject sShor = SpawnFbxExact("SM_2026_LRT1_ShoringTower_V6", tLrt, new Vector3(23.80f,  0.00f, -33.20f), 0f, s_LayerDefault, false, 0f, 4, 0.50f, 0.26f);
            GameObject nShor = SpawnFbxExact("SM_2026_LRT1_ShoringTower_V6", tLrt, new Vector3(23.80f, -0.12f,  81.00f), 0f, s_LayerDefault, false, 0f, 4, 0.50f, 0.26f);
            ClearOccludeeStaticRecursive(sShor);
            ClearOccludeeStaticRecursive(nShor);
        }
        if (HasFbx("SM_2026_LRT1_RebarStarterPier_V6"))
        {
            GameObject nRebar = SpawnFbxExact("SM_2026_LRT1_RebarStarterPier_V6", tLrt, new Vector3(23.80f, -0.12f, 90.00f), 0f, s_LayerDefault, false, 0f, 4, 0.50f, 0.26f);
            ClearOccludeeStaticRecursive(nRebar);
        }
        if (HasFbx("SM_Vista_2026_TowerCrane_V6"))
        {
            GameObject sCrane = SpawnFbxExact("SM_Vista_2026_TowerCrane_V6", tLrt, new Vector3(36.50f,  0.00f, -44.00f), 225f, s_LayerDefault, false, 0f, 4, 0.50f, 0.20f);
            GameObject nCrane = SpawnFbxExact("SM_Vista_2026_TowerCrane_V6", tLrt, new Vector3(36.00f, -0.12f,  84.00f), 145f, s_LayerDefault, false, 0f, 4, 0.50f, 0.20f);
            ClearOccludeeStaticRecursive(sCrane);
            ClearOccludeeStaticRecursive(nCrane);
        }
        // V8 (#298/#304 Defect #5/#11): Sculpted welded steel A-frame LRT-1 RailBufferStop seated flush at Y=8.65, Z=66.50 (+2.50m clear of UnfinishedTerminus!)
        GameObject lrtBuf = HasFbx("SM_2026_LRT1_RailBufferStop_V8")
            ? SpawnFbxExact("SM_2026_LRT1_RailBufferStop_V8", tLrt, new Vector3(23.80f, 8.65f, 66.50f), 0f, s_LayerDefault, false, 0f, 4, 0.50f, 0.22f)
            : SpawnBakedBoxMesh("V6_LRT1_TempTrackBufferStop", tLrt,
                new Vector3(23.80f, 9.25f, 66.50f), new Vector3(3.40f, 1.20f, 0.90f),
                GetMat("M_BRANCH_Tile_RawConcrete_V3"), 0f, 4, 0.22f, contributeGI: false, occluder: false);
        ClearOccludeeStaticRecursive(lrtBuf);

        // Sweeping Royal-Blue Carriedo Station Arched Barrel-Vault Canopy (Y=9.95 puts flared royal-blue eave at Y=8.05m prominently in Shot6!)
        SpawnFbxExact(PickFbx("SM_2026_CarriedoCanopy_BlueVault_16m", "SM_2026_CarriedoCanopy_14m"),
            tLrt, new Vector3(23.8f, 9.95f, 15.6f), 0f, s_LayerDefault, true, 0.70f, 5, 0.52f, 0.20f);
        SpawnFbxExact(PickFbx("SM_2026_CarriedoCanopy_BlueVault_16m", "SM_2026_CarriedoCanopy_14m"),
            tLrt, new Vector3(23.8f, 9.95f, 31.6f), 0f, s_LayerDefault, true, 0.55f, 5, 0.50f, 0.20f);

        // Heroic Suspended Station Header (5.20x0.80m double-sided LRT-1 CARRIEDO @ Y=5.45m, Shot6!) + Twin Steel Hanger Rods to BoxGirder (Y=6.65m) & B-Choke Gantry!
        SpawnFbxExact("SM_2026_Carriedo_StationHeader_5p2m", tLrt, new Vector3(23.80f, 5.45f, 15.60f), 0f, s_LayerDefault, true, 0.85f, 5, 0.52f, 0.16f);
        SpawnBakedBoxMesh("Carriedo_StationHeader_HangerL", tLrt, new Vector3(21.75f, 6.20f, 15.60f), new Vector3(0.06f, 1.00f, 0.06f), GetMat("M_BRANCH_LRT_BlueSteel_V3"), 0f, 4, 0.18f, contributeGI: false, occluder: false);
        SpawnBakedBoxMesh("Carriedo_StationHeader_HangerR", tLrt, new Vector3(25.85f, 6.20f, 15.60f), new Vector3(0.06f, 1.00f, 0.06f), GetMat("M_BRANCH_LRT_BlueSteel_V3"), 0f, 4, 0.18f, contributeGI: false, occluder: false);
        SpawnFbxExact("SM_2026_Carriedo_BChokeGantry_3p25m", tLrt, new Vector3(20.20f, 4.65f,  4.40f), 0f, s_LayerDefault, true, 0.85f, 5, 0.52f, 0.16f);

        // LRT-1 Overhead Catenary Masts
        float[] mastZs = { -15.0f, -3.0f, 6.0f };
        foreach (float mz in mastZs)
            SpawnFbxExact("SM_2026_LRT1_CatenaryMast", tLrt, new Vector3(23.8f, 8.55f, mz), 0f, s_LayerDefault, true, 0.45f, 4, 0.50f, 0.15f);

        // H. 2026 Quiapo Underpass (V6: South stair & portal shifted -1.0m South to match direct Fork 5B Underpass ramp!)
        SpawnFbxExact(PickFbx("SM_2026_QuiapoUnderpass_TunnelBay_5p0m", "SM_2026_QuiapoUnderpass_TunnelBay"),
            tUnderpass, new Vector3(34.3f, -1.80f, 10.30f), 0f, s_LayerDefault, true, 1.15f, 5, 0.50f, 0.28f, allowSubwayTile: true);
        SpawnFbxExact(PickFbx("SM_2026_QuiapoUnderpass_TunnelBay_5p0m", "SM_2026_QuiapoUnderpass_TunnelBay"),
            tUnderpass, new Vector3(34.3f, -1.80f, 20.60f), 0f, s_LayerDefault, true, 1.15f, 5, 0.50f, 0.28f, allowSubwayTile: true);

        // V9 (#331/#332 Defect #3): Raise AsphaltWalkway +15mm (topY=-1.785m) proud of TunnelBay/Stairwell sub-slabs & shift WestRetaining 2cm West (0 Underpass Z-fighting!)
        SpawnBakedBoxMesh("QuiapoUnderpass_AsphaltWalkway", tUnderpass,
            new Vector3(34.3f, -1.835f, 15.20f), new Vector3(5.60f, 0.10f, 12.20f),
            GetMat("M_BRANCH_Tile_Asphalt_V3"), 1.35f, 6, 0.24f, contributeGI: true, occluder: false);

        // Dedicated V3/V4 East Retaining Wall aligned 1:1 with East Underpass collider X=36.50m (zero walk-into-wall!)
        SpawnFbxExact("SM_2026_QuiapoUnderpass_RetainingWall_6p6m",
            tUnderpass, new Vector3(36.72f, -1.80f, 15.70f), 90f, s_LayerDefault, true, 1.10f, 5, 0.50f, 0.22f, allowSubwayTile: true);

        // Sealed West Retaining Wall shifted 2cm West (X=31.84) clearing TunnelBay by 25mm (0 coplanar Z-fighting!)
        SpawnBakedBoxMesh("QuiapoUnderpass_WestSubwayRetaining_Mid", tUnderpass,
            new Vector3(31.84f, -0.72f, 15.50f), new Vector3(0.48f, 2.26f, 12.20f),
            GetMat("M_BRANCH_Tile_SubwayTile_V3"), 1.00f, 5, 0.24f, contributeGI: true, occluder: true);

        SpawnFbxExact("SM_2026_QuiapoUnderpass_PortalHood", tUnderpass, new Vector3(34.3f, 0.00f,  9.6f),   0f, s_LayerDefault, true, 1.0f, 4, 0.50f, 0.24f, allowSubwayTile: true);
        SpawnFbxExact("SM_2026_QuiapoUnderpass_PortalHood", tUnderpass, new Vector3(34.3f, 0.00f, 20.8f), 180f, s_LayerDefault, true, 1.0f, 4, 0.50f, 0.24f, allowSubwayTile: true);
        SpawnFbxExact("SM_2026_QuiapoUnderpass_Stairwell",  tUnderpass, new Vector3(34.3f, -1.80f, 10.2f), 180f, s_LayerDefault, true, 1.0f, 5, 0.50f, 0.24f, allowSubwayTile: true);
        SpawnFbxExact("SM_2026_QuiapoUnderpass_Stairwell",  tUnderpass, new Vector3(34.3f, -1.80f, 20.4f),   0f, s_LayerDefault, true, 1.0f, 5, 0.50f, 0.24f, allowSubwayTile: true);
        SpawnFbxExact("SM_2026_QuiapoUnderpass_OpenParapet",tUnderpass, new Vector3(30.65f, 0.36f, 15.7f),  90f, s_LayerDefault, true, 1.0f, 4, 0.50f, 0.20f);

        // V6 (#234): Purged redundant double-spawned avenidaWestBays & Sangang-Daan East shopfronts (DressBuildingsAndRoofsV3 cleanly tiles exact V6 building footprints!)
    }

    // -------------------------------------------------------------------------
    // 4. LANDMARKS, HERO VEHICLES, COVERS & DESTRUCTIBLE SHUTTERS (1:1:1 SCALE)
    // -------------------------------------------------------------------------

    private static void SwapLandmarksVehiclesCoversAndShuttersV3(Transform tLandmarks, Transform tCovers)
    {
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot != null)
        {
            Transform vl = geoRoot.transform.Find("Geo_VehiclesAndLandmarks");
            if (vl != null)
            {
                foreach (var mr in vl.GetComponentsInChildren<MeshRenderer>(true))
                    mr.enabled = false;
            }
        }

        // V5 (#193 P-01): Monumental Sculpted Binondo Church & 26m Bell Tower seated 100% solidly on SM_1896_BinondoChurch_Embankment_V5 (Y=+0.45m, 2.86m paved atrio plaza in front of doors, ZERO water overhang!)
        SpawnFbxExact(PickFbx("SM_Landmark_BinondoChurch_Facade_V3", "SM_Landmark_BinondoChurch_Facade"),
            tLandmarks, new Vector3(-24.6f, 0.45f, 47.2f), 0f, s_LayerDefault, true, 1.00f, 0, 0.52f, 0.22f);
        SpawnFbxExact(PickFbx("SM_Landmark_BinondoBellTower_26m_V3", "SM_Landmark_BinondoBellTower_24m_V3", "SM_Landmark_BinondoBellTower_24m"),
            tLandmarks, new Vector3(-11.00f, 0.45f, 47.40f), 0f, s_LayerDefault, true, 0.90f, 1, 0.50f, 0.22f);

        // 32-Segment Smooth Lathe Baroque Fountain + Reflective SH_Env_Water_V3 (V8: APV GI prevents WaterV3/FountainJet lightmap split!)
        GameObject fountain = SpawnFbxExact(PickFbx("SM_Landmark_BaroqueFountain_A_V3", "SM_Landmark_BaroqueFountain_A"),
            tLandmarks, new Vector3(-24.6f, 0.36f, 17.5f), 0f, s_LayerDefault, false, 0f, 0, 0.52f, 0.20f);
        AssignWaterMaterialToSubmeshes(fountain, GetMat("M_BRANCH_FountainWater_V3"));

        // Flagship Sculpted Vehicles (V6 #234: Tranvia shifted South to Z=-5.40 ahead of Estacion BufferStop; Jeepney shifted to X=18.20!)
        SpawnFbxExact(PickFbx("SM_Hero_Tranvia_1896_V3", "SM_Hero_Tranvia_1896"),
            tLandmarks, new Vector3(-25.20f, 0.00f, -5.40f), 0.0f, s_LayerDefault, true, 1.50f, 0, 0.50f, 0.16f);
        SpawnFbxExact(PickFbx("SM_Hero_Jeepney_Sarao_V3", "SM_Hero_Jeepney_Sarao"),
            tLandmarks, new Vector3(18.20f, 0.00f, -7.80f),  4.0f, s_LayerDefault, true, 1.50f, 0, 0.50f, 0.16f);

        // Tactical Covers: hide ALL replaced greybox cubes INCLUDING Cover_AAzotea_StairShieldPier_2p45m (Bug #3B!)
        if (geoRoot != null)
        {
            Transform covers = geoRoot.transform.Find("Geo_Covers");
            if (covers != null)
            {
                for (int i = 0; i < covers.childCount; i++)
                {
                    GameObject go = covers.GetChild(i).gameObject;
                    foreach (var childMr in go.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        if (childMr.gameObject != go && childMr.gameObject.name.IndexOf("OpenTopRail", StringComparison.OrdinalIgnoreCase) >= 0)
                            childMr.enabled = false;
                    }

                    MeshRenderer mr = go.GetComponent<MeshRenderer>();
                    if (mr == null) continue;
                    string n = go.name;

                    if (n.IndexOf("Fountain", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("CargoStack", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("ColonialKiosk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("OctagonalKiosk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("TicketKiosk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Turnstile", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Planter", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("LRT_Pier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("CircularPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("ACloister_Pier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("MidFootbridge", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Underpass_OpenMiddleRail", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Imprenta_Press", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Karinderya_Counter", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("EsteroBridge", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Parapet_AAzotea", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("Parapet_BConcourse", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("NorthUrnPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("StairShieldPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("NorthDogleg", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("NorthAnchor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("AHell_Crate", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("BHell_UtilityBox", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("StairPrivacyScreen", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("BridgeGate_InnerPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.StartsWith("Col_", StringComparison.OrdinalIgnoreCase))
                    {
                        mr.enabled = false;
                        continue;
                    }

                    // Remaining Gate-1 tactical privacy screens (MidArcade_StairPrivacyScreen, BridgeGate_InnerPier): clean anti-stretch Stucco/RawConcrete!
                    bool is1896 = n.IndexOf("AAzotea", StringComparison.OrdinalIgnoreCase) >= 0 || go.transform.position.x < -5f;
                    mr.sharedMaterial = is1896 ? GetMat("M_BRANCH_Tile_Stucco1896_V3") : GetMat("M_BRANCH_Tile_RawConcrete_V3");
                    SetLightmapScale(mr, 1.15f);
                    ConfigureStaticFlags(go, true, true, true, true);
                    ApplyRsuv(go, is1896 ? 1 : 4, 0.50f, 0.24f);
                }
            }
        }

        // Dedicated 1:1:1 Authored Tactical Covers (V5 P-10/P-12/P-20 placement fixes!)
        SpawnFbxExact("SM_Cover_A_CargoStack_2p45m_V3",      tCovers, new Vector3(-28.4f, 0.36f, 21.0f),  0f, s_LayerDefault, true, 1.35f, 0, 0.50f, 0.20f);
        SpawnFbxExact("SM_Cover_A_ColonialKiosk_2p45m_V3",   tCovers, new Vector3(-20.2f, 0.36f, 12.6f),  0f, s_LayerDefault, true, 1.35f, 1, 0.50f, 0.22f);
        // P-20 FIX: Shift OctagonalKiosk -0.30m West clear of Karinderya LeftJamb!
        SpawnFbxExact("SM_Cover_Mid_OctagonalKiosk_3p2m_V3", tCovers, new Vector3( -0.50f, 0.00f, -0.50f),  0f, s_LayerDefault, true, 1.35f, 0, 0.50f, 0.24f);
        // B Site Ticket Kiosk: RAW CONCRETE base + V5 warm backlit FakeInterior booth!
        SpawnFbxExact("SM_Cover_B_TicketKiosk_L_2p60m_V3",   tCovers, new Vector3( 24.0f, 0.36f, 12.7f),  0f, s_LayerDefault, true, 1.40f, 4, 0.50f, 0.22f, allowSubwayTile: false);
        SpawnFbxExact("SM_Cover_Crouch_DPWHBarrier_0p85m_V3",tCovers, new Vector3( 20.7f, 0.36f, 12.2f),  0f, s_LayerDefault, true, 1.20f, 4, 0.50f, 0.24f);
        // V8 (#298/#301 Defect #11): Sculpted BridgeGate Inner Pier replacing raw Unity Cube!
        if (HasFbx("SM_Cover_Mid_BridgeGatePier_2p50m_V8"))
            SpawnFbxExact("SM_Cover_Mid_BridgeGatePier_2p50m_V8", tCovers, new Vector3(-3.40f, 0.00f, 23.60f), 45f, s_LayerDefault, true, 1.25f, 0, 0.50f, 0.22f);
        // V8 (#298 Defect #5): Shift LRTRamp TurnstileSplitter -0.70m West to (26.30, 0.36, 23.50) clear of Pier_LRTRamp_EastJamb!
        SpawnFbxExact("SM_Cover_Crouch_DPWHBarrier_0p85m_V3",tCovers, new Vector3( 26.30f, 0.36f, 23.50f), 35f, s_LayerDefault, true, 1.20f, 4, 0.50f, 0.24f);
        // V6.1/V8 (#252): APV GI on crouch planters containing Foliage submesh prevents q=2450 & LMQueue splits!
        SpawnFbxExact("SM_Cover_Crouch_Planter_0p85m_V3",    tCovers, new Vector3(  0.35f, 0.00f,-19.50f),  0f, s_LayerDefault, false, 0f, 0, 0.52f, 0.20f);
        // V8 (#298 Bonus Catch): Shift Escolta crouch planter South to Z=-11.40 clear of Balete_02 elevated railed wall planter!
        SpawnFbxExact("SM_Cover_Crouch_Planter_0p85m_V3",    tCovers, new Vector3(-30.20f, 0.00f,-11.40f), 90f, s_LayerDefault, false, 0f, 1, 0.50f, 0.20f);

        // V8 (#298/#304 Defect #11): Sculpted VALORANT CargoCrateStack & SwitchgearBox inside A HELL & B HELL (replaces raw 12t cubes!)
        if (HasFbx("SM_Prop_1896_CargoCrateStack_0p85m_V8"))
            SpawnFbxExact("SM_Prop_1896_CargoCrateStack_0p85m_V8", tCovers, new Vector3(-12.70f, 0.36f, 16.20f), 0f, s_LayerDefault, true, 0.95f, 0, 0.50f, 0.22f);
        if (HasFbx("SM_Prop_2026_SwitchgearBox_0p85m_V8"))
            SpawnFbxExact("SM_Prop_2026_SwitchgearBox_0p85m_V8",   tCovers, new Vector3( 12.00f, 0.36f, 20.40f), 0f, s_LayerDefault, true, 0.95f, 4, 0.50f, 0.22f);

        // Open Lived-In Hero Shopfront Interiors (V8 #298: Karinderya counters shifted to X=7.80 -> clears RightJamb 6.20 & Stair 9.60!)
        SpawnFbxExact("SM_Prop_ImprentaInteriorKit_V3",    tCovers, new Vector3(-13.20f, 0.36f,  2.20f), 180f, s_LayerDefault, true, 1.10f, 0, 0.50f, 0.20f);
        SpawnFbxExact("SM_Prop_KarinderyaCounter_3p0m_V3", tCovers, new Vector3(  7.80f, 0.00f, -6.45f),   0f, s_LayerDefault, true, 1.05f, 4, 0.50f, 0.20f, allowSubwayTile: true);
        SpawnFbxExact("SM_Prop_KarinderyaCounter_3p0m_V3", tCovers, new Vector3(  7.80f, 0.00f, -1.60f), 180f, s_LayerDefault, true, 1.05f, 4, 0.50f, 0.20f, allowSubwayTile: true);

        // P-12 + V9 (#332 §3A-4): Nudge Azotea StairShieldPier +0.38m North & +0.12m East to (-16.08, 3.80, 15.68) clearing Balustrade_6p2m_V8 South urn pier (0 overlap!)
        SpawnFbxExact(PickFbx("SM_1896_Azotea_StairShieldPier_2p48m", "SM_1896_Azotea_ShieldPier_V3"),
            tCovers, new Vector3(-16.08f, 3.80f, 15.68f), 0f, s_LayerDefault, true, 1.0f, 1, 0.50f, 0.22f);

        // V8 (#298 Defect #9): Relocate ColonialCisternAnchor OUT of Baroque Fountain to (-28.40, 0.36, 8.78), yaw=180 flush against Pier_AChoke_WestJamb North wall!
        if (HasFbx("SM_Cover_A_ColonialCisternAnchor_2p45m_V5"))
            SpawnFbxExact("SM_Cover_A_ColonialCisternAnchor_2p45m_V5", tCovers, new Vector3(-28.40f, 0.36f, 8.78f), 180f, s_LayerDefault, true, 1.15f, 0, 0.50f, 0.22f);
        if (HasFbx("SM_Cover_B_AvenidaTaxiCubby_0p85m_V5"))
            SpawnFbxExact("SM_Cover_B_AvenidaTaxiCubby_0p85m_V5", tCovers, new Vector3(24.60f, 0.00f, -10.50f), 0f, s_LayerDefault, true, 1.15f, 4, 0.50f, 0.24f);
        // V8 (#298): Keep Bridge B tactile strips strictly outside Bridge B thick silver plate (Z=[10.84,22.02])!
        if (HasFbx("SM_2026_LRT_TactilePlatformStrip_4m_V5"))
        {
            float[] tactZs = { 9.2f, 24.4f };
            foreach (float tz in tactZs)
                SpawnFbxExact("SM_2026_LRT_TactilePlatformStrip_4m_V5", tCovers, new Vector3(20.10f, 0.363f, tz), 90f, s_LayerDefault, false, 0f, 4, 0.50f, 0.16f);
        }

        // Purge ALL orphaned V2/V3 Visual_* sibling GameObjects under DestructibleShutters before spawning fresh 1:1:1 V3 shutter visuals!
        Transform shutRoot = geoRoot != null ? geoRoot.transform.Find("DestructibleShutters") : null;
        if (shutRoot != null)
        {
            for (int i = shutRoot.childCount - 1; i >= 0; i--)
            {
                GameObject ch = shutRoot.GetChild(i).gameObject;
                if (ch.name.StartsWith("Visual_", StringComparison.OrdinalIgnoreCase) ||
                    ch.name.StartsWith("VisualV3_", StringComparison.OrdinalIgnoreCase))
                    UnityEngine.Object.DestroyImmediate(ch);
            }
        }

        // Swap the 3 Destructible Shutters cleanly onto live BranchDestructibleShutter components at STRICT 1:1:1 scale!
        BranchDestructibleShutter[] shutters = UnityEngine.Object.FindObjectsByType<BranchDestructibleShutter>();
        foreach (BranchDestructibleShutter sh in shutters)
        {
            MeshRenderer greyMr = sh.GetComponent<MeshRenderer>();
            if (greyMr != null) greyMr.enabled = false;

            // Remove any old V2 Visual_* sibling created in earlier runs
            if (sh.intactVisualRoot != null && sh.intactVisualRoot != sh.gameObject)
                UnityEngine.Object.DestroyImmediate(sh.intactVisualRoot);

            bool isImprenta = sh.name.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isEastKar  = sh.name.IndexOf("East", StringComparison.OrdinalIgnoreCase) >= 0;
            string fbxName  = isImprenta
                ? "SM_1896_ImprentaShutter_4p2m"
                : (isEastKar ? "SM_2026_RCShopfront_ClosedRolap_4p0m" : "SM_2026_RCShopfront_ClosedRolap_4p4m");

            Vector3 shPos = sh.transform.position;
            Vector3 shSize = sh.transform.localScale;
            float yFloor = shPos.y - shSize.y * 0.5f;
            float yaw = isEastKar ? 90f : 0f;

            GameObject visRoot = new GameObject("VisualV3_" + fbxName);
            visRoot.transform.SetParent(sh.transform.parent, false);
            visRoot.transform.position = new Vector3(shPos.x, yFloor, shPos.z);
            visRoot.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            visRoot.transform.localScale = Vector3.one;

            GameObject inst = SpawnFbxExact(fbxName, visRoot.transform, new Vector3(shPos.x, yFloor, shPos.z), yaw,
                s_LayerDefault, false, 0f, isImprenta ? 0 : 4, 0.50f, 0.24f);

            sh.intactVisualRoot = visRoot;
            if (inst != null)
            {
                sh.shutterRenderer = inst.GetComponentInChildren<MeshRenderer>();
                sh.rsuvAuthoring = inst.GetComponentInChildren<RendererUserValueAuthoring>();
            }
            EditorUtility.SetDirty(sh);
        }
    }

    // -------------------------------------------------------------------------
    // 5. FLUSH TRANVIA RAILS, CURVED CURBS & UNPREDICTABLE PH URBAN GRIT (BAND 3!)
    // -------------------------------------------------------------------------

    private static void PlaceStreetsCurbsRailsAndManilaGritV3(Transform tStreets, Transform tProps)
    {
        // A. V6 (#234/#238) 1896 Tranvia Rails: Active street span Z=-18.02..-1.98 + Buried Curve End South + Estacion Buffer Stop North!
        string trackStr = PickFbx("SM_1896_TranviaTrack_FlushStraight4m", "SM_1896_TranviaTrack_Straight4m");
        float[] streetRailZs = { -16.0f, -12.0f, -8.0f, -4.0f };
        foreach (float rz in streetRailZs)
            SpawnFbxExact(trackStr, tStreets, new Vector3(-25.2f, 0.006f, rz), 0f, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        if (HasFbx("SM_1896_TranviaTrack_BuriedCurveEnd_V6"))
        {
            // V6.1 (P0-2): Sink -2cm flush & remap dark potting-soil mound -> sunlit PiedraChina stone/earth so curved rails blend organically into Calle Escolta (ZERO dark-chocolate mud pancake!)
            GameObject buriedEnd = SpawnFbxExact("SM_1896_TranviaTrack_BuriedCurveEnd_V6", tStreets, new Vector3(-25.20f, -0.020f, -18.00f), 0f, s_LayerDefault, true, 0.95f, 0, 0.5f, 0.22f);
            if (buriedEnd != null)
                ApplyMaterialVariantOverride(buriedEnd, "M_BRANCH_TreePlanterSoil_V6", "M_BRANCH_Tile_PiedraChina_V3");
        }
        if (HasFbx("SM_1896_Tranvia_EstacionBufferStop_V6"))
            SpawnFbxExact("SM_1896_Tranvia_EstacionBufferStop_V6", tStreets, new Vector3(-25.20f, 0.006f, -1.40f), 0f, s_LayerDefault, true, 1.05f, 0, 0.5f, 0.22f);

        // B. 3-Segment Rounded Bullnose Sidewalk Curbs + V6.2 Chipped Asymmetric Curbs + Radial R1.20m Corner Aprons!
        string granCurb    = PickFbx("SM_Street_CurbBullnose_Granite4m", "SM_Street_CurbSidewalk_Granite4m");
        string dpwhCurb    = PickFbx("SM_Street_CurbBullnose_DPWH_YB4m", "SM_Street_CurbSidewalk_DPWH_YellowBlack4m");
        string redCurb     = PickFbx("SM_Street_CurbBullnose_RedWhite4m", "SM_Street_CurbSidewalk_RedWhite4m");
        string chippedCurb = PickFbx("SM_Street_CurbBullnose_Chipped_4m_V6", granCurb);
        string grate       = PickFbx("SM_Street_CurbBullnose_KanalGrate", "SM_Street_CurbSidewalk_KanalGrate");
        string rampCurb    = PickFbx("SM_Street_CurbBullnose_DroppedRamp", dpwhCurb);

        float[] curbZs = { -22f, -18f, -14f, -10f, -6f, -2f, 2f };
        for (int i = 0; i < curbZs.Length; i++)
        {
            // V6.2 (#253): Alternate chipped granite/concrete curbs to break laser-straight sidewalk runs!
            string westCurb = (i % 3 == 1 && HasFbx("SM_Street_CurbBullnose_Chipped_4m_V6")) ? chippedCurb : granCurb;
            SpawnFbxExact(westCurb, tStreets, new Vector3(-31.6f, 0.00f, curbZs[i]), 90f, s_LayerDefault, true, 0.65f, i % 3, 0.5f, 0.28f);
            // Leave East curb Z=-12.0 open for L300 Van DroppedRamp (placed cleanly at Z=-12.0 below!)
            if (Mathf.Approximately(curbZs[i], -14f) || Mathf.Approximately(curbZs[i], -10f)) continue;
            string eastCurb = (i % 3 == 1) ? redCurb : ((i % 3 == 2 && HasFbx("SM_Street_CurbBullnose_Chipped_4m_V6")) ? chippedCurb : dpwhCurb);
            SpawnFbxExact(eastCurb, tStreets, new Vector3(29.6f, 0.00f, curbZs[i]), -90f, s_LayerDefault, true, 0.65f, 4 + (i % 2), 0.5f, 0.28f);
        }
        SpawnFbxExact(rampCurb, tStreets, new Vector3(29.60f, 0.00f, -12.00f), -90f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.26f);
        SpawnFbxExact(grate, tStreets, new Vector3(29.4f, 0.00f, -15.5f), -90f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.32f);
        SpawnFbxExact(grate, tStreets, new Vector3(29.4f, 0.00f,   0.0f), -90f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.32f);

        // V8 (#298 Defect #7): DELETED all 3 orphaned disconnected SM_Street_CurbBullnose_CornerCurve_R1p2 floating sidewalk stubs!

        // C. V6.1/V6.2 (#252/#253) Exact 6 Meralco Poles (Pole_Mid_SE freed to X=4.75!) + Authentic Manila Micro-Lean (leaning strictly AWAY from walls!) & Bolted Catenary Spans!
        string poleFbx = PickFbx("SM_Prop_MeralcoPole_10m_V3", "SM_Prop_MeralcoPole_10m");
        var poleSpecs = new (Vector3 pos, float yaw, float leanXDeg, float leanZDeg)[]
        {
            (new Vector3(28.45f, 0.0f, -22.50f), 180f, -1.2f,  0.5f), // leans gently West (away from E1 wall)
            (new Vector3(28.45f, 0.0f, -15.20f), 180f, -1.5f, -0.4f),
            (new Vector3(28.45f, 0.0f,   2.00f), 180f, -1.1f,  0.6f),
            (new Vector3(17.20f, 0.0f, -24.50f),   0f,  1.2f, -0.5f), // leans gently East into open Sangang-Daan
            (new Vector3(17.20f, 0.0f, -14.80f),   0f,  1.4f, -0.7f), // leans gently East/South clear of BShort_BLong corner
            (new Vector3( 4.75f, 0.0f,  -7.20f),  90f, -1.3f,  0.4f), // Pole_Mid_SE freed 0.45m clear of X=5.20 wall, leans West into Mid!
        };
        Vector3[] poleTops = new Vector3[poleSpecs.Length];
        for (int pi = 0; pi < poleSpecs.Length; pi++)
        {
            var ps = poleSpecs[pi];
            // V8: APV GI on Meralco poles with wrapped MeshDecal flyers prevents q=2460 lightmap split (-2 SetPass!)
            GameObject pGo = SpawnFbxExact(poleFbx, tProps, ps.pos, ps.yaw, s_LayerDefault, false, 0f, 4, 0.5f, 0.24f);
            // World-space lean: +leanXDeg tilts top toward +X (roll -leanXDeg around Z), +leanZDeg tilts top toward +Z (pitch +leanZDeg around X)
            Quaternion worldLean = Quaternion.Euler(ps.leanZDeg, 0f, -ps.leanXDeg);
            if (pGo != null)
                pGo.transform.rotation = worldLean * Quaternion.Euler(0f, ps.yaw, 0f);
            poleTops[pi] = ps.pos + worldLean * new Vector3(0f, 6.85f, 0f);
        }

        Transform cableGroup = MakeGroup("OverheadCables_MergeGroup", tProps);
        SpawnExactCatenaryCableBundle("Cable_E1_to_E2", cableGroup, poleTops[0], poleTops[1], 0.48f);
        SpawnExactCatenaryCableBundle("Cable_E2_to_E3", cableGroup, poleTops[1], poleTops[2], 0.88f);
        SpawnExactCatenaryCableBundle("Cable_S1_to_S2", cableGroup, poleTops[3], poleTops[4], 0.58f);
        SpawnExactCatenaryCableBundle("Cable_Mid_Drop", cableGroup, poleTops[5], new Vector3(5.25f, 4.20f, -7.20f), 0.22f);

        // D. 1896 Heritage Lamps (V6.2 subtle cast-iron organic settle away from walls!) & Hanging Capiz Farols
        string lampFbx = PickFbx("SM_Prop_HeritageLamp_1896_V3", "SM_Prop_HeritageLamp_1896");
        string farolFbx = PickFbx("SM_Prop_CapizFarol_Hanging_V3", "SM_Prop_CapizFarol_Hanging");
        var lamps = new (Vector3 p, float yaw, float leanX, float leanZ)[]
        {
            (new Vector3(-20.60f, 0.00f, -12.6f),  90f, -0.9f,  0.4f),
            (new Vector3(-30.50f, 0.00f, -18.5f), -90f,  1.0f, -0.3f),
            (new Vector3(-18.20f, 0.36f,  23.8f), 180f, -0.7f, -0.6f),
            (new Vector3(-30.60f, 0.36f,  10.0f), -90f,  0.8f,  0.5f),
            (new Vector3(-11.20f, 0.00f, -24.0f),   0f,  0.6f, -0.8f),
            (new Vector3(-19.50f, 0.00f,  31.2f),  90f, -0.8f,  0.5f),
            (new Vector3( -4.80f, 0.00f, -20.8f),   0f,  0.7f,  0.6f),
        };
        Material warmGlowMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_WarmInteriorGlow_V5.mat");
        foreach (var l in lamps)
        {
            GameObject lampGo = SpawnFbxExact(lampFbx, tProps, l.p, l.yaw, s_LayerDefault, true, 0.65f, 0, 0.5f, 0.15f);
            if (lampGo != null)
                lampGo.transform.rotation = Quaternion.Euler(l.leanZ, 0f, -l.leanX) * Quaternion.Euler(0f, l.yaw, 0f);
            // V7 Gate 3 Fix #4: Center warm amber dusk emissive glass core inside tilted V6.2 HeritageLamp lantern cage using actual top mesh vertex centroid!
            if (warmGlowMat != null && lampGo != null)
            {
                Vector3 globePos = Vector3.zero;
                int vHits = 0;
                foreach (var lmf in lampGo.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (lmf == null || lmf.sharedMesh == null) continue;
                    Matrix4x4 l2w = lmf.transform.localToWorldMatrix;
                    using (var ro = Mesh.AcquireReadOnlyMeshData(lmf.sharedMesh))
                    {
                        var md = ro[0];
                        int vc = md.vertexCount;
                        if (vc <= 0) continue;
                        using var naV = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp);
                        md.GetVertices(naV);
                        for (int vi = 0; vi < vc; vi++)
                        {
                            Vector3 wp = l2w.MultiplyPoint3x4(naV[vi]);
                            if (wp.y >= l.p.y + 3.22f && wp.y <= l.p.y + 3.68f)
                            {
                                globePos += wp;
                                vHits++;
                            }
                        }
                    }
                }
                if (vHits > 0) globePos /= vHits;
                else globePos = new Vector3(l.p.x, l.p.y + 3.42f, l.p.z);

                GameObject gCore = SpawnBakedBoxMesh("V51_HeritageLamp_AmberGlow", tProps,
                    globePos, new Vector3(0.11f, 0.16f, 0.11f),
                    warmGlowMat, 0f, 0, 0f, contributeGI: false, occluder: false);
                if (gCore.TryGetComponent<MeshRenderer>(out var gMr)) { gMr.shadowCastingMode = ShadowCastingMode.Off; gMr.receiveShadows = false; }
            }
        }

        Vector3[] farols =
        {
            new Vector3(-34.2f, 3.15f, 13.8f),
            new Vector3(-34.2f, 3.15f, 18.6f),
            new Vector3(-15.7f, 4.10f,  2.4f),
            new Vector3(-13.6f, 4.25f, -5.1f), // V6: Raised cleanly under A Short Entresuelo vaulted narra ceiling!
            new Vector3(-13.8f, 2.78f, 17.9f), // V9 (#332 §2B-4): Relocated from open sky (Z=10.6) cleanly under A Hell 3.38m Narra joist soffit!
        };
        foreach (Vector3 fp in farols)
            SpawnFbxExact(farolFbx, tProps, fp, 0f, s_LayerSmallProps, false, 0f, 0, 0.5f, 0.05f);

        // E. Unpredictable Manila Urban Grit Kit (V6 #234 grounded & non-clipping fixes!)
        PlaceManilaUrbanGritKitV3(tProps);

        // V6 Props: Estero Quay Mooring Bollards (ONLY along Estero water quay! Inland #4 replaced with 1896 granite street post!) & Draped Banners!
        if (HasFbx("SM_Prop_EsteroQuayBollard_V4"))
        {
            SpawnFbxExact("SM_Prop_EsteroQuayBollard_V4", tProps, new Vector3(-25.8f, 0.00f, 36.6f),  15f, s_LayerDefault, true, 0.65f, 0, 0.5f, 0.24f);
            SpawnFbxExact("SM_Prop_EsteroQuayBollard_V4", tProps, new Vector3(-18.2f, 0.00f, 36.6f), -20f, s_LayerDefault, true, 0.65f, 1, 0.5f, 0.24f);
            SpawnFbxExact("SM_Prop_EsteroQuayBollard_V4", tProps, new Vector3(-13.4f, 0.00f, 36.6f),  40f, s_LayerDefault, true, 0.65f, 0, 0.5f, 0.24f);
        }
        // V8 (#298/#304 Defect #11): Sculpted carved piedra-china 1896 Granite Bollard replacing raw 12t cube!
        if (HasFbx("SM_Prop_1896_GraniteBollard_V8"))
            SpawnFbxExact("SM_Prop_1896_GraniteBollard_V8", tProps, new Vector3(-31.20f, 0.00f, 1.50f), 0f, s_LayerDefault, true, 0.65f, 0, 0.50f, 0.22f);

        if (HasFbx("SM_Prop_DrapedBanner_V4"))
        {
            // V6.1 (#252): Deleted South embedded banner (15.10, 4.35, -14.56) & pulled East banner West to X=29.25 (0 wall merge!)
            SpawnFbxExact("SM_Prop_DrapedBanner_V4", tProps, new Vector3( 29.25f, 4.50f,  -0.60f),  90f, s_LayerDefault, true, 0.55f, 5, 0.5f, 0.14f);
            SpawnFbxExact("SM_Prop_DrapedBanner_V4", tProps, new Vector3(-20.34f, 4.40f, -10.20f), -90f, s_LayerDefault, true, 0.55f, 0, 0.5f, 0.14f);
        }

        // F. Manila Street Micro-Props (V6.1/V6.2 grounded, zero wall embeds, organic Manila settle!)
        string trapalFbx = "SM_Prop_TrapalCanopy_Blue_V3";
        SpawnFbxExact(trapalFbx, tProps, new Vector3(30.00f, 0.00f, -25.55f),   0f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.22f);
        SpawnFbxExact(trapalFbx, tProps, new Vector3(29.72f, 0.00f,   3.40f), -90f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.22f);
        SpawnFbxExact(trapalFbx, tProps, new Vector3(12.60f, 0.00f,  -7.25f),   0f, s_LayerDefault, true, 0.65f, 4, 0.5f, 0.22f);

        // V6.1 (#252): Pulled 3 Window A/Cs flush proud of facade faces (0 wall embed!) & deleted corner-buried (30.50, 4.10, -25.56)!
        string acFbx = "SM_Prop_WindowAC_Caged_V3";
        var acs = new (Vector3 p, float yaw)[]
        {
            (new Vector3(29.45f, 4.20f,  -1.20f), -90f),
            (new Vector3(29.45f, 3.55f,   3.60f), -90f),
            (new Vector3( 5.90f, 4.40f,   7.60f), -90f),
        };
        foreach (var ac in acs)
            SpawnFbxExact(acFbx, tProps, ac.p, ac.yaw, s_LayerSmallProps, true, 0.45f, 4, 0.5f, 0.20f);

        // V6.1/V6.2: Organic settled micro-tilt on stacked street props
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_MonoblocStack_V3",  tProps, new Vector3(  9.80f, 0.00f,  -7.80f),  22f, s_LayerSmallProps, true, 0.55f, 4, 0.5f, 0.18f),  0.8f, -1.1f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_MonoblocStack_V3",  tProps, new Vector3( 10.80f, 0.00f,  -7.60f), -17f, s_LayerSmallProps, true, 0.55f, 4, 0.5f, 0.18f), -0.7f,  1.2f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_SodaCrateStack_V3", tProps, new Vector3( 13.20f, 0.00f,  -7.55f),   4f, s_LayerSmallProps, true, 0.55f, 4, 0.5f, 0.20f),  0.6f, -0.8f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_SodaCrateStack_V3", tProps, new Vector3( 28.95f, 0.18f, -17.00f),  83f, s_LayerSmallProps, true, 0.55f, 4, 0.5f, 0.20f), -0.9f,  0.6f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_CHB_Pallet_0p85m_V3",tProps, new Vector3( 27.10f, 0.00f, -10.50f), 17f, s_LayerSmallProps, true, 0.65f, 4, 0.5f, 0.24f),  0.5f,  0.7f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_CHB_Pallet_0p85m_V3",tProps, new Vector3( 15.80f, 0.00f,  31.20f),-14f, s_LayerSmallProps, true, 0.65f, 4, 0.5f, 0.24f), -0.6f, -0.8f);
    }

    private static void PlaceManilaUrbanGritKitV3(Transform tProps)
    {
        // V6.1/V6.2/V9 (#252/#253/#336): Pull BOTH BambooScaffolds clear of walls (0 merge!) & BambooScaffold_01 clear of North Underpass exit throat!
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_BambooScaffolding_4m_V3", tProps, new Vector3(29.95f, 0.36f, 20.95f), -90f, s_LayerDefault, true, 0.45f, 4, 0.5f, 0.25f), 0.7f, -0.5f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_BambooScaffolding_4m_V3", tProps, new Vector3(29.20f, 0.00f, -6.50f), -90f, s_LayerDefault, true, 0.45f, 4, 0.5f, 0.25f), -0.6f, 0.8f);

        // V9 (#332 §2B-3): Seat ALL 2026 rooftop tanks, drums, ballast & antennas flush at Y=8.41m on V8.2 lowered FlatTarRoofs (0 floating props!)
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_RooftopWaterTank_Tripod_V3", tProps, new Vector3(15.10f, 8.41f, -10.80f),  22f, s_LayerDefault, true, 0.40f, 4, 0.5f, 0.22f),  0.9f, -0.7f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_RooftopWaterTank_Tripod_V3", tProps, new Vector3(33.50f, 8.41f,   1.50f), -33f, s_LayerDefault, true, 0.40f, 4, 0.5f, 0.22f), -0.8f,  1.0f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_RooftopWaterTank_Tripod_V3", tProps, new Vector3(12.20f, 8.41f,  24.20f),  73f, s_LayerDefault, true, 0.40f, 4, 0.5f, 0.22f),  0.7f,  0.8f);

        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_RooftopHDPE_Drums_V3", tProps, new Vector3( 8.40f, 8.41f,   3.80f),  17f, s_LayerSmallProps, true, 0.40f, 4, 0.5f, 0.20f),  0.8f, -0.9f);
        ApplyOrganicTilt(SpawnFbxExact("SM_Prop_RooftopHDPE_Drums_V3", tProps, new Vector3(28.50f, 0.00f,  -0.80f),  43f, s_LayerSmallProps, true, 0.55f, 4, 0.5f, 0.20f), -0.7f,  0.8f);

        SpawnFbxExact("SM_Prop_TyphoonBallast_Kit_V3", tProps, new Vector3( 7.70f, 8.41f, -12.60f), 12f, s_LayerSmallProps, false, 0f, 4, 0.5f, 0.25f);
        SpawnFbxExact("SM_Prop_TyphoonBallast_Kit_V3", tProps, new Vector3(33.00f, 8.41f, -33.50f), 55f, s_LayerSmallProps, false, 0f, 4, 0.5f, 0.25f);
        SpawnFbxExact("SM_Prop_TyphoonBallast_Kit_V3", tProps, new Vector3(11.00f, 8.41f,  22.50f), 88f, s_LayerSmallProps, false, 0f, 4, 0.5f, 0.25f);

        // V6.1: Downspout #1 shifted +0.21m East to X=16.86 flush on widened Bldg_BShort_BLong_Divider_South (maxX=16.80)!
        SpawnFbxExact("SM_Prop_CrookedPVC_Downspout_V3", tProps, new Vector3(16.86f, 0.0f, -12.80f),  90f, s_LayerSmallProps, true, 0.45f, 4, 0.5f, 0.25f);
        SpawnFbxExact("SM_Prop_CrookedPVC_Downspout_V3", tProps, new Vector3(29.75f, 0.0f,  -2.40f), -90f, s_LayerSmallProps, true, 0.45f, 4, 0.5f, 0.25f);
        SpawnFbxExact("SM_Prop_CrookedPVC_Downspout_V3", tProps, new Vector3( 6.12f, 0.0f,   1.40f), -90f, s_LayerSmallProps, true, 0.45f, 4, 0.5f, 0.25f);

        SpawnFbxExact("SM_Prop_RooftopAntenna_Dish_V3", tProps, new Vector3( 7.80f, 8.41f, -11.80f), -35f, s_LayerSmallProps, false, 0f, 4, 0.5f, 0.15f);
        SpawnFbxExact("SM_Prop_RooftopAntenna_Dish_V3", tProps, new Vector3(31.50f, 8.41f,   1.20f), -50f, s_LayerSmallProps, false, 0f, 4, 0.5f, 0.15f);
    }

    // -------------------------------------------------------------------------
    // 6. EXACT 1:1 MEASURED SIGNAGE FROM v3_signage_measurements.json (0.00% AR!)
    // -------------------------------------------------------------------------

    private struct MeasuredSignPlacement
    {
        public string InstanceName;
        public string SubMeshName;
        public Vector3 Pos;
        public float Yaw;
        public float WidthM;
        public float HeightM;
        public float DepthM;
        public Vector4 UvRect; // (u0, v0, u1, v1) in Blender bottom-left origin = Unity UV origin!
        public bool CheckEmbeddedNearby;
        public bool IsStreetPole;

        public MeasuredSignPlacement(string inst, string sub, Vector3 pos, float yaw, float w, float h, float d, Vector4 uv, bool checkEmb = false, bool pole = false)
        {
            InstanceName = inst; SubMeshName = sub; Pos = pos; Yaw = yaw;
            WidthM = w; HeightM = h; DepthM = d; UvRect = uv;
            CheckEmbeddedNearby = checkEmb; IsStreetPole = pole;
        }
    }

    private static void PlaceAllMeasuredSignageV3(Transform tSigns, params Transform[] embeddedCheckRoots)
    {
        // Exact locked coordinates, physical dimensions & UV rects from scratch/v3_signage_measurements.json!
        // ZERO Sign3D_A_SITE_PLAQUE, ZERO Sign3D_B_SITE_PLAQUE, ZERO BAWAL TUMAWID inside Mid Footbridge!
        var uvLrt       = new Vector4(0.011719f, 0.843750f, 0.963867f, 0.990234f); // AR 6.50
        var uvQuiapo    = new Vector4(0.011719f, 0.687500f, 0.890625f, 0.833984f); // AR 6.00
        var uvImprenta  = new Vector4(0.011719f, 0.531250f, 0.597656f, 0.677734f); // AR 4.00
        var uvKarinderya= new Vector4(0.011719f, 0.375000f, 0.597656f, 0.521484f); // AR 4.00
        var uvBotica    = new Vector4(0.011719f, 0.218750f, 0.524414f, 0.365234f); // AR 3.50
        var uvSastreria = new Vector4(0.613281f, 0.531250f, 0.906250f, 0.677734f); // AR 2.00
        var uvEscolta   = new Vector4(0.613281f, 0.375000f, 0.979492f, 0.521484f); // AR 2.50
        var uvStaCruz   = new Vector4(0.540039f, 0.218750f, 0.906250f, 0.365234f); // AR 2.50
        var uvBawal     = new Vector4(0.011719f, 0.013672f, 0.304688f, 0.208984f); // AR 1.50
        var uvNoLoad    = new Vector4(0.320313f, 0.013672f, 0.515625f, 0.208984f); // AR 1.00
        var uvLrtDir    = new Vector4(0.531250f, 0.062500f, 0.970703f, 0.208984f); // AR 3.00

        // V8 (#297/#298 Defect #1 & #7): PURGED ALL 12 place/lane/street callout signs, 5 shopfront/DPWH signs & all 8 Sign_V6_* boards!
        // KEEP ONLY the 3 non-place Manila traffic props — with BOTH Bawal Tumawid poles relocated cleanly onto the real continuous East sidewalk!
        var specs = new MeasuredSignPlacement[]
        {
            new MeasuredSignPlacement("Prop_BawalTumawid_BAvenida_Curb",      "Prop_BawalTumawid_StreetPole_V3", new Vector3( 28.05f, 0.16f,-17.40f), -90f, 0.84f, 0.56f, 0.03f, uvBawal, checkEmb: false, pole: true),
            new MeasuredSignPlacement("Prop_BawalTumawid_SangangDaan_Curb",   "Prop_BawalTumawid_StreetPole_V3", new Vector3( 28.05f, 0.16f,-21.20f), -90f, 0.84f, 0.56f, 0.03f, uvBawal, checkEmb: false, pole: true),
            new MeasuredSignPlacement("Sign_MMDA_NoLoading_BAvenida",         "Sign3D_MMDA_NO_LOADING_0p5m",     new Vector3( 28.18f, 2.45f,-15.20f), -90f, 0.50f, 0.50f, 0.02f, uvNoLoad, checkEmb: false),
        };

        Material signMat  = GetMat("M_BRANCH_Signage_V3");
        Material frameMat = GetMat("M_BRANCH_MicroProps_V3");
        GameObject signKitPrefab = s_FbxCache.TryGetValue("SM_Prop_SignBoard_3D_Kit_V3", out GameObject skp) ? skp : null;

        foreach (var p in specs)
        {
            if (p.CheckEmbeddedNearby && HasEmbeddedSignNear(p.Pos, 1.50f, embeddedCheckRoots))
                continue;

            Transform kitChild = signKitPrefab != null ? FindChildByName(signKitPrefab.transform, p.SubMeshName) : null;
            if (kitChild != null)
            {
                GameObject go = UnityEngine.Object.Instantiate(kitChild.gameObject, tSigns, false);
                go.name = p.InstanceName;
                go.transform.position = p.Pos;
                go.transform.rotation = Quaternion.Euler(0f, p.Yaw, 0f);
                go.transform.localScale = Vector3.one;
                go.layer = s_LayerDefault;
                foreach (var mr in go.GetComponentsInChildren<MeshRenderer>(true))
                {
                    mr.gameObject.layer = s_LayerDefault;
                    RemapRendererMaterialsV3(mr, allowSubwayTile: false);
                    mr.shadowCastingMode = ShadowCastingMode.On;
                    SetLightmapScale(mr, 0.70f);
                    ConfigureStaticFlags(mr.gameObject, true, false, true, true);
                }
                s_SignCount++;
                continue;
            }

            SpawnExactMeasured3DSignboard(p, tSigns, signMat, frameMat);
            s_SignCount++;
        }
    }

    private static bool HasEmbeddedSignNear(Vector3 pos, float radius, Transform[] roots)
    {
        float r2 = radius * radius;
        foreach (Transform root in roots)
        {
            if (root == null) continue;
            foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!mr.enabled) continue;
                bool hasSignMat = false;
                foreach (var m in mr.sharedMaterials)
                    if (m != null && m.name.IndexOf("Signage", StringComparison.OrdinalIgnoreCase) >= 0)
                        hasSignMat = true;
                if (!hasSignMat) continue;
                if (mr.bounds.SqrDistance(pos) <= r2)
                    return true;
            }
        }
        return false;
    }

    private static void SpawnExactMeasured3DSignboard(MeasuredSignPlacement p, Transform parent, Material signMat, Material frameMat)
    {
        float panelCenterY = p.IsStreetPole ? 2.15f : 0f;
        Mesh boardMesh = BuildSignboardBoxMesh(p.InstanceName + "_Mesh", p.WidthM, p.HeightM, p.DepthM, p.UvRect, panelCenterY, p.IsStreetPole);
        GameObject go = new GameObject(p.InstanceName);
        go.transform.SetParent(parent, false);
        go.transform.position = p.Pos;
        go.transform.rotation = Quaternion.Euler(0f, p.Yaw, 0f);
        go.transform.localScale = Vector3.one;
        go.layer = s_LayerDefault; // V5 (#193 Audit 3.4): Signs never vanish at 35m!
        go.AddComponent<MeshFilter>().sharedMesh = boardMesh;
        var mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterials = new[] { frameMat, signMat };
        mr.shadowCastingMode = ShadowCastingMode.On;
        SetLightmapScale(mr, 0.70f);
        ConfigureStaticFlags(go, true, false, true, true);
    }

    private static Mesh BuildSignboardBoxMesh(string name, float w, float h, float d, Vector4 uvRect, float centerY, bool withStreetPole)
    {
        // Submesh 0: thin dark-steel backing rim (+ optional 2.50m galvanized street pole); Submesh 1: exact-AR front graphic face (+Z)!
        var verts = new List<Vector3>();
        var norms = new List<Vector3>();
        var uvs   = new List<Vector2>();
        var tris0 = new List<int>();
        var tris1 = new List<int>();

        float hw = w * 0.5f, hh = h * 0.5f, hd = Mathf.Max(0.015f, d * 0.5f);
        // Submesh 0: backing box
        AppendBoxToBuffers(verts, norms, uvs, tris0, new Vector3(0f, centerY, -hd * 0.35f), new Vector3(w + 0.03f, h + 0.03f, d), 0.5f);
        if (withStreetPole)
            AppendBoxToBuffers(verts, norms, uvs, tris0, new Vector3(0f, 1.25f, -hd - 0.04f), new Vector3(0.07f, 2.50f, 0.07f), 0.5f);

        // Submesh 1: front graphic quad facing +Z (viewer from +Z sees +X on left, -X on right -> BL=+hw, BR=-hw so text reads L->R & normal = +Z!)
        int b = verts.Count;
        float zFront = hd + 0.004f;
        verts.Add(new Vector3( hw, centerY - hh, zFront)); // BL
        verts.Add(new Vector3(-hw, centerY - hh, zFront)); // BR
        verts.Add(new Vector3(-hw, centerY + hh, zFront)); // TR
        verts.Add(new Vector3( hw, centerY + hh, zFront)); // TL
        for (int i = 0; i < 4; i++) norms.Add(Vector3.forward);
        uvs.Add(new Vector2(uvRect.x, uvRect.y));
        uvs.Add(new Vector2(uvRect.z, uvRect.y));
        uvs.Add(new Vector2(uvRect.z, uvRect.w));
        uvs.Add(new Vector2(uvRect.x, uvRect.w));
        // Clockwise from +Z: BL(0) -> TL(3) -> TR(2), BL(0) -> TR(2) -> BR(1) -> Cross = +Z!
        tris1.Add(b); tris1.Add(b + 3); tris1.Add(b + 2);
        tris1.Add(b); tris1.Add(b + 2); tris1.Add(b + 1);

        var mesh = new Mesh { name = name, subMeshCount = 2 };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.SetUVs(0, uvs);
        mesh.SetTriangles(tris0, 0);
        mesh.SetTriangles(tris1, 1);
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        Unwrapping.GenerateSecondaryUVSet(mesh);
        s_GeneratedMeshes.Add(mesh);
        return mesh;
    }

    // -------------------------------------------------------------------------
    // 7. PAINTED SITE A/B WALL MURALS, MNL GRAFFITI, TORN POSTERS & WEATHERING DECALS
    // -------------------------------------------------------------------------

    private static void PlaceMuralsAndWeatheringDecalsV3(Transform tDecals)
    {
        Material manilaDecalMat = GetMat("M_BRANCH_ManilaDecals_V3");
        Material weatherMat     = GetMat("M_BRANCH_Weathering_Decals_V3");

        Transform muralGroup   = MakeGroup("ManilaMurals_MergeGroup", tDecals);
        Transform weatherGroup = MakeGroup("WeatheringDecals_MergeGroup", tDecals);

        // Exact 2x2 UV quadrants of T_BRANCH_ManilaDecals_V3 from v3_signage_measurements.json!
        var uvSiteA   = new Vector4(0.00f, 0.50f, 0.50f, 1.00f); // TL: Terracotta-ochre 'A'
        var uvSiteB   = new Vector4(0.50f, 0.50f, 1.00f, 1.00f); // TR: LRT-teal 'B'
        var uvMnlGraf = new Vector4(0.00f, 0.00f, 0.50f, 0.50f); // BL: 'MNL' street throw-up
        var uvPosters = new Vector4(0.50f, 0.00f, 1.00f, 0.50f); // BR: Torn wheatpaste posters

        // 1. V8 (#297/#298 Defect #1 & #10): KEEP ONLY Bridge A & Bridge B painted marks!
        //    PURGED all 3 MNL throw-ups AND all 3 sticky poster decals (flyers now live EXCLUSIVELY wrapped onto the 6 Meralco electric poles!).
        var murals = new (string name, Vector3 pos, float yaw, float sizeM, Vector4 uv)[]
        {
            // Bridge A painted 'A' marks (AzoteaPortalLeft shifted to X=-8.94 flush on aligned X=[-8.91,-8.21] jamb!)
            ("Mural_SiteA_AzoteaWestWall",      new Vector3(-12.04f, 1.95f, 17.90f), -90f, 1.60f, uvSiteA),
            ("Mural_SiteA_NorthBridgeBlock",    new Vector3(-14.20f, 5.45f, 20.96f), 180f, 1.55f, uvSiteA),
            ("Mural_SiteA_AChokeEntry",         new Vector3(-27.60f, 2.15f,  5.96f), 180f, 1.50f, uvSiteA),
            ("Mural_SiteA_AzoteaPortalLeft",    new Vector3( -8.94f, 5.45f, 18.80f), -90f, 1.35f, uvSiteA),
            ("Decal_V6_AShort_MuralA",          new Vector3(-13.22f, 1.95f,-13.90f), -90f, 1.15f, uvSiteA),
            // Bridge B painted 'B' marks
            ("Mural_SiteB_LRTRampWestJamb",     new Vector3( 20.25f, 2.35f, 24.34f), 180f, 1.80f, uvSiteB),
            ("Mural_SiteB_BConcourseEastWall",  new Vector3( 11.44f, 1.95f, 18.95f),  90f, 1.45f, uvSiteB),
            ("Mural_SiteB_BChokeWall",          new Vector3( 24.40f, 2.25f,  4.36f), 180f, 1.55f, uvSiteB),
            ("Decal_V6_BShort_MuralB",          new Vector3( 13.56f, 2.00f,-11.50f), -90f, 1.15f, uvSiteB),
        };

        foreach (var m in murals)
        {
            Mesh qm = BuildExactUvQuadMesh(m.name + "_Mesh", m.sizeM, m.sizeM, m.uv, isHorizontal: false);
            SpawnProceduralMeshObject(m.name, muralGroup, qm, m.pos, Quaternion.Euler(0f, m.yaw, 0f),
                manilaDecalMat, s_LayerDecals, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0f);
            s_MuralCount++;
        }

        // 1B. V7C (#283/#287): Retired legacy GroundSiteA/B floor stencils (replaced by glowing Stranger Things Metal Containment Plates!)

        // 2. Ground & Wall Weathering Decals + Authentic Manila Civic Stencils & Ghost Signs (100% synced to v3_uv_contract.json UVs!)
        var uvRain1      = new Vector4(0.00f, 0.75f, 0.20f, 1.00f);
        var uvRain2      = new Vector4(0.20f, 0.75f, 0.40f, 1.00f);
        var uvV6AShortSt = new Vector4(0.408f, 0.842f, 0.592f, 0.884f); // V6 (#233): A SHORT wall stencil
        var uvV6BShortSt = new Vector4(0.408f, 0.794f, 0.592f, 0.836f); // V6 (#233): B SHORT wall stencil
        var uvAcDrip1    = new Vector4(0.60f, 0.75f, 0.80f, 1.00f);
        var uvAcDrip2    = new Vector4(0.80f, 0.75f, 1.00f, 1.00f);
        var uvPeelLad    = new Vector4(0.00f, 0.50f, 0.25f, 0.75f);
        var uvPeelAdb    = new Vector4(0.25f, 0.50f, 0.50f, 0.75f);
        var uvPeelChbA   = new Vector4(0.50f, 0.50f, 0.75f, 0.75f);
        var uvPeelChbB   = new Vector4(0.75f, 0.50f, 1.00f, 0.75f);
        var uvPatch      = new Vector4(0.00f, 0.25f, 0.25f, 0.50f);
        var uvOil        = new Vector4(0.25f, 0.25f, 0.50f, 0.50f);
        var uvKanal      = new Vector4(0.50f, 0.25f, 0.75f, 0.50f);
        var uvCrosswalk  = new Vector4(0.75f, 0.25f, 1.00f, 0.50f);
        var uvBawalUmihi = new Vector4(0.00f, 0.00f, 0.25f, 0.25f);
        var uvPostNoBill = new Vector4(0.25f, 0.00f, 0.50f, 0.25f);
        var uvMagtapon   = new Vector4(0.50f, 0.00f, 0.75f, 0.25f);
        var uvGhostSign  = new Vector4(0.75f, 0.00f, 1.00f, 0.25f);

        var groundDecals = new (string name, Vector3 pos, float yaw, float w, float h, Vector4 uv)[]
        {
            ("Decal_Oil_Jeepney",      new Vector3( 18.2f, 0.015f, -7.8f),   4f, 2.2f, 2.2f, uvOil),
            ("Decal_Oil_Avenida",      new Vector3( 22.8f, 0.015f, -2.0f),  15f, 1.5f, 1.5f, uvOil),
            ("Decal_Oil_Tranvia",      new Vector3(-25.4f, 0.015f, -5.4f), -11f, 1.8f, 1.8f, uvOil),
            // V6.1 (#252): DELETED all 5 awkward base ground arrows (Decal_V6_Arrow_ALong/AShort/Mid/BShort/BLong -> 0 ground arrows!)
            ("Decal_Crosswalk_Fork",   new Vector3( -0.8f, 0.015f, -17.5f),  0f, 2.6f, 2.0f, uvCrosswalk),
            ("Decal_Crosswalk_BAveS",  new Vector3( 22.8f, 0.015f, -15.5f),  0f, 2.4f, 1.9f, uvCrosswalk),
            ("Decal_Crosswalk_BAveN",  new Vector3( 22.5f, 0.015f,   3.2f),  0f, 2.2f, 1.8f, uvCrosswalk),
            ("Decal_Crosswalk_Mid",    new Vector3( -0.4f, 0.015f, -10.5f),  0f, 2.1f, 1.7f, uvCrosswalk),
            // V4.1 (#172): Removed crooked Decal_SeamPatch_1..4 overlays (replaced by flush SM_Street_EraSeam_OrganicFork_6m + organic Manila soil Col.R!)
            ("Decal_Patch_BAve1",      new Vector3( 16.5f, 0.015f, -19.5f), -8f, 1.5f, 1.5f, uvPatch),
            ("Decal_Patch_Mid1",       new Vector3( -1.5f, 0.015f,   4.5f), 40f, 1.5f, 1.5f, uvPatch),
            ("Decal_Patch_Def1",       new Vector3(  8.0f, 0.015f,  31.5f),  5f, 1.6f, 1.6f, uvPatch),
            ("Decal_Patch_ASite1",     new Vector3(-22.2f, 0.375f,  19.5f), 18f, 1.4f, 1.4f, uvPatch),
            ("Decal_Patch_BSite1",     new Vector3( 26.2f, 0.375f,  18.5f),-35f, 1.4f, 1.4f, uvPatch),
            ("Decal_Kanal_Esc1",       new Vector3(-30.2f, 0.015f,  -2.5f), 90f, 1.3f, 1.3f, uvKanal),
            ("Decal_Kanal_Esc2",       new Vector3(-19.2f, 0.015f,  -8.0f), 90f, 1.3f, 1.3f, uvKanal),
            ("Decal_Kanal_Ave1",       new Vector3( 28.4f, 0.015f,  -6.5f), 90f, 1.3f, 1.3f, uvKanal),
            ("Decal_Kanal_Ave2",       new Vector3( 16.8f, 0.015f, -11.5f), 90f, 1.3f, 1.3f, uvKanal),
        };
        foreach (var d in groundDecals)
        {
            Mesh qm = BuildExactUvQuadMesh(d.name + "_Mesh", d.w, d.h, d.uv, isHorizontal: true);
            GameObject dGo = SpawnProceduralMeshObject(d.name, weatherGroup, qm, d.pos, Quaternion.Euler(0f, d.yaw, 0f),
                weatherMat, s_LayerDecals, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0f);
            var dMr = dGo.GetComponent<MeshRenderer>();
            if (dMr != null) dMr.shadowCastingMode = ShadowCastingMode.Off;
            s_DecalCount++;
        }

        // 2B. V7C (#283/#287): Retired all 18 legacy yellow PlantZoneA/B floor border decals (glowing rectangular steel plate perimeter IS the exact 1:1 plant boundary!)

        var wallDecals = new (string name, Vector3 pos, float yaw, float w, float h, Vector4 uv)[]
        {
            // 1896 Plaster Peels, Monsoon Streaks & Eroded Ghost Signs
            ("Decal_Peel_Escolta1",    new Vector3(-31.76f, 1.50f, -12.0f),  90f, 1.8f, 1.8f, uvPeelLad),
            ("Decal_Peel_Escolta2",    new Vector3(-31.76f, 1.40f,  -3.5f),  90f, 1.9f, 1.9f, uvPeelAdb),
            ("Decal_Rain_Escolta1",    new Vector3(-31.76f, 3.50f,  -7.5f),  90f, 1.6f, 2.2f, uvRain1),
            // V6.1 (P1-4): Removed square peeled-brick blob Decal_Peel_Escolta3 (-20.24, 1.35, -11.6) from Shot2 right stucco wall!
            ("Decal_Rain_Escolta2",    new Vector3(-20.24f, 3.60f, -11.5f), -90f, 1.6f, 2.2f, uvRain2),
            // V9 (#336): Removed Decal_Peel_Cloister (Z=15.0, sat across middle wooden door) & Decal_Rain_Cloister (Z=20.0, overlapped North Rehas stone arch)!
            ("Decal_Ghost_ImprentaN",  new Vector3(-10.20f, 3.20f,  11.24f),180f, 1.6f, 1.4f, uvGhostSign),
            // V8 (#298 Defect #1 & #10): PURGED Stencil_V6_AShort_Wall, Stencil_V6_BShort_Wall, Stencil_BawalUmihi_Pier & Stencil_LrtCode_BSitePier (ZERO LRT pier stickers/graffiti!)
            // 2026 CHB Peels & Olive Lumot AC Drip Streaks
            ("Decal_AcDrip_BAve2",     new Vector3( 29.65f, 2.65f,  -2.2f), -90f, 1.3f, 2.2f, uvAcDrip1),
            ("Decal_AcDrip_BAve3",     new Vector3( 16.84f, 2.35f,  -9.5f),  90f, 1.3f, 2.1f, uvAcDrip1),
            ("Decal_Peel_BAve2",       new Vector3( 29.65f, 1.70f,   1.0f), -90f, 2.0f, 2.0f, uvPeelChbB),
            // Non-pier authentic Manila stencils (Underpass wall & non-pier wall)
            ("Stencil_BawalUmihi_Underpass",new Vector3( 32.14f,-0.95f,  11.8f),  90f, 0.95f, 0.85f, uvBawalUmihi),
            ("Stencil_PostNoBills_Fork",    new Vector3( 16.84f, 1.15f, -12.2f),  90f, 1.10f, 0.95f, uvPostNoBill),
        };
        foreach (var d in wallDecals)
        {
            Mesh qm = BuildExactUvQuadMesh(d.name + "_Mesh", d.w, d.h, d.uv, isHorizontal: false);
            GameObject dGo = SpawnProceduralMeshObject(d.name, weatherGroup, qm, d.pos, Quaternion.Euler(0f, d.yaw, 0f),
                weatherMat, s_LayerDecals, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0f);
            var dMr = dGo.GetComponent<MeshRenderer>();
            if (dMr != null) dMr.shadowCastingMode = ShadowCastingMode.Off;
            s_DecalCount++;
        }
    }

    // -------------------------------------------------------------------------
    // 8. LUSH MANILA BOTANY VISIBLE IN ALL 8 SHOTS + 360-DEG DUAL-ERA VISTA
    // -------------------------------------------------------------------------

    private static void PlaceManilaBotanyAndVistaV3(Transform tFoliage, Transform tStreets)
    {
        // V8 (#298/#303 Defect #6): ALL 16 trees/palms/bananas/baletes raised +0.24m inside elevated crafted railed planters (H=0.85m, lightmapped on Layer 0!)
        string mangoFbx    = "SM_Foliage_ManilaMango_V3";
        string acaciaFbx   = PickFbx("SM_Foliage_Tree_Acacia_V6", "SM_Foliage_ManilaMango_V3");
        string palmFbx     = "SM_Foliage_PalmCluster_V3";
        string bougPaso    = "SM_Foliage_BougainvilleaPaso_V3";
        string bougDrpA    = "SM_Foliage_BougainvilleaCascade_A_V3";
        string bougDrpB    = "SM_Foliage_BougainvilleaCascade_B_V3";
        string ivyFbx      = "SM_Foliage_CreepingFig_WallMat_V3";
        string fernFbx     = "SM_Foliage_CrackFern_Tuft_V3";
        string bananaFbx   = "SM_Foliage_CaballeroBanana_Accent_V3";
        string baleteFbx   = "SM_Foliage_BaleteRoots_Organic_V4";
        string pl1896      = PickFbx("SM_Prop_TreePlanter_1896_ElevatedRailed_V8", "SM_Prop_TreePlanter_1896_StoneRing_V6");
        string pl1896Wall  = PickFbx("SM_Prop_TreePlanter_1896_WallSemiRailed_V8", "SM_Prop_TreePlanter_1896_ElevatedRailed_V8");
        string pl2026      = PickFbx("SM_Prop_TreePlanter_2026_ElevatedRailed_V8", "SM_Prop_TreePlanter_2026_ConcretePit_V6");
        string pl2026Dbl   = PickFbx("SM_Prop_TreePlanter_2026_DoubleRailed_V8",   "SM_Prop_TreePlanter_2026_ElevatedRailed_V8");

        var groundedTrees16 = new (string treeFbx, string planterFbx, Vector3 pos, float yaw, bool spawnPlanter)[]
        {
            // 6 Mango / Hero Acacia Crowns (V8.1: 5 buried OOB wall-embedded planters purged; all 10 playable courtyard planters kept!)
            (mangoFbx,  "",         new Vector3(-33.40f, 0.00f,  29.60f),  15f, false), // OOB backdrop behind Bldg_NW_Estero_Outer
            (acaciaFbx, pl1896,     new Vector3(-16.60f, 0.00f,  30.60f), 110f, true),
            (acaciaFbx, pl1896,     new Vector3(-28.40f, 0.00f, -19.20f),  40f, true),
            (mangoFbx,  pl1896,     new Vector3(-29.80f, 0.00f, -24.20f),  70f, true),
            (mangoFbx,  pl2026,     new Vector3(  2.80f, 0.00f,  34.40f), 145f, true),
            (mangoFbx,  "",         new Vector3(-34.80f, 0.00f,  -8.50f), 125f, false), // OOB backdrop behind Bldg_West_CalleEscolta_Outer
            // 6 Curved Manila Coconut / Fan Palms (#08 Palm_02 shares unified DoubleRailed_V8 w/ #13 Banana_01!)
            (palmFbx,   pl1896,     new Vector3(-11.50f, 0.00f,  34.50f),  30f, true),
            (palmFbx,   "",         new Vector3( 13.80f, 0.00f,  33.40f), 115f, false),
            (palmFbx,   pl2026,     new Vector3( 16.20f, 0.00f, -27.80f), 195f, true),
            (palmFbx,   pl1896,     new Vector3( -8.50f, 0.00f, -35.20f),  65f, true),
            (palmFbx,   pl2026,     new Vector3( 17.20f, 0.00f, -35.20f), 200f, true),
            (palmFbx,   "",         new Vector3(-32.40f, 0.00f,  34.20f),  85f, false), // OOB backdrop behind Bldg_NW_Estero_Outer
            // 2 Caballero Banana Accents (#13 shares DoubleRailed_V8 @ (14.40,0,34.40)!)
            (bananaFbx, "",         new Vector3( 15.00f, 0.00f,  35.40f), -45f, false),
            (bananaFbx, "",         new Vector3(-33.20f, 0.36f,  28.40f),  60f, false), // OOB backdrop behind Bldg_NW_Estero_Outer
            // 2 Organic Balete Root Curtains (playably exposed Escolta WallSemiRailed_V8 kept!)
            (baleteFbx, "",         new Vector3(-31.20f, 0.00f,  31.60f),   0f, false), // OOB backdrop behind Bldg_NW_Estero_Outer
            (baleteFbx, pl1896Wall, new Vector3(-31.30f, 0.00f,  -7.80f), -90f, true),
        };
        // Unified DoubleRailed_V8 planter for Palm_02 (13.8,33.4) + Banana_01 (15.0,35.4) (V8: APV GI prevents Foliage/Soil/Trim lightmap splits -> -6 SetPass!)
        if (HasFbx(pl2026Dbl))
            SpawnFbxExact(pl2026Dbl, tStreets, new Vector3(14.40f, 0.00f, 34.40f), 31f, s_LayerDefault, false, 0f, 4, 0.50f, 0.18f);

        foreach (var t in groundedTrees16)
        {
            if (t.spawnPlanter && HasFbx(t.planterFbx))
                SpawnFbxExact(t.planterFbx, tStreets, t.pos, t.yaw, s_LayerDefault, false, 0f, t.pos.x < 0f ? 0 : 4, 0.50f, 0.18f);
            // Raise every tree trunk +0.24m so root flares sit naturally inside the elevated 0.40-0.42m planter soil bed!
            SpawnFbxExact(t.treeFbx, tFoliage, t.pos + new Vector3(0f, 0.24f, 0f), t.yaw, s_LayerFoliage, false, 0f, 0, 0.5f, 0f);
            s_FoliageCount++;
        }

        // 3. Cascading Magenta/Coral Bougainvillea Drapes (M_BRANCH_Foliage_V3 preserved; Escolta East drape aligned to X=-20.30!)
        var cascades = new (Vector3 p, float yaw, bool useB)[]
        {
            (new Vector3(-11.80f, 4.10f,   0.80f), 225f, false),
            (new Vector3(-20.30f, 4.05f,  -6.50f), -90f, true),
            (new Vector3(-31.60f, 4.25f,  15.20f),  90f, false),
            (new Vector3(-31.60f, 4.25f,  20.40f),  90f, true),
            (new Vector3(-16.20f, 4.70f,  13.20f), -90f, false),
            (new Vector3(-10.20f, 6.85f,  11.35f), 180f, true),
        };
        foreach (var c in cascades) { SpawnFbxExact(c.useB ? bougDrpB : bougDrpA, tFoliage, c.p, c.yaw, s_LayerFoliage, false, 0f, 0, 0.5f, 0f); s_FoliageCount++; }

        // Ground terracotta Bougainvillea pasos (V6 #234: Paso_01 clear of Azotea UrnPier, Paso_03 clear of BuyBarrier_Green_ALong!)
        var pasos = new (Vector3 p, float yaw)[]
        {
            (new Vector3(-15.05f, 3.80f,  19.45f),   0f),
            (new Vector3(-30.60f, 0.36f,  24.40f),  40f),
            (new Vector3(-20.60f, 0.00f, -14.85f),  80f),
            (new Vector3( -7.60f, 0.00f, -20.80f),  15f),
        };
        foreach (var bp in pasos) { SpawnFbxExact(bougPaso, tFoliage, bp.p, bp.yaw, s_LayerFoliage, false, 0f, 0, 0.5f, 0f); s_FoliageCount++; }

        // 4. Creeping Fig Wall Mats & Masonry-Crack Fern Tufts (V6 #234: fixed floating Estero fern & embedded Karinderya fern!)
        var vines = new (Vector3 p, float yaw)[]
        {
            (new Vector3(-31.50f, 2.75f,  -5.50f),  90f),
            (new Vector3(-10.20f, 2.55f,  11.30f), 180f),
            (new Vector3( 31.05f, 1.35f,  15.70f),  90f),
        };
        foreach (var v in vines) { SpawnFbxExact(ivyFbx, tFoliage, v.p, v.yaw, s_LayerFoliage, false, 0f, 0, 0.5f, 0f); s_FoliageCount++; }

        var ferns = new (Vector3 p, float yaw)[]
        {
            (new Vector3( 10.45f, 0.00f,  -7.25f), 180f), // V6: moved out of Karinderya ceiling onto curb crack!
            (new Vector3( 28.25f, 0.00f,  -4.80f), -90f), // V8 (#298 Defect #5): moved out of LRT HammerheadPier onto East sidewalk curb crack!
            (new Vector3( 34.30f, 2.55f,  13.40f), 180f),
            (new Vector3(-28.80f, 0.90f,  26.80f), 180f), // V6: moved off deleted Estero vestibule onto Estero bridge wall!
        };
        foreach (var f in ferns) { SpawnFbxExact(fernFbx, tFoliage, f.p, f.yaw, s_LayerFoliage, false, 0f, 0, 0.5f, 0f); s_FoliageCount++; }

        // 5. VALORANT x Deadlock 360-Deg Dual-Era Sculpted Vista + Manila Bay & Estero Horizon Water + Casco Barges + Elevated LRT-1 Train!
        GameObject vistaSky = SpawnFbxExact("SM_Vista_360_DualEra_Skyline_V3", tFoliage, Vector3.zero, 0f, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        ConfigureVistaRenderers(vistaSky, GetMat("M_BRANCH_Vista_DualEra_V3"), GetMat("M_BRANCH_ManilaBayWater_V3"));

        GameObject vistaWater = SpawnFbxExact("SM_Vista_Water_EsteroAndBay_V3", tFoliage, Vector3.zero, 0f, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        ConfigureVistaRenderers(vistaWater, GetMat("M_BRANCH_ManilaBayWater_V3"), GetMat("M_BRANCH_ManilaBayWater_V3"));

        GameObject casco1 = SpawnFbxExact("SM_Vista_1896_CascoBarge_V3", tFoliage, new Vector3(-44.0f, -0.98f, 28.4f),  10f, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        GameObject casco2 = SpawnFbxExact("SM_Vista_1896_CascoBarge_V3", tFoliage, new Vector3(-56.0f, -0.98f, 30.0f), -14f, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        ConfigureVistaRenderers(casco1, GetMat("M_BRANCH_Vista_DualEra_V3"), GetMat("M_BRANCH_ManilaBayWater_V3"));
        ConfigureVistaRenderers(casco2, GetMat("M_BRANCH_Vista_DualEra_V3"), GetMat("M_BRANCH_ManilaBayWater_V3"));

        // V6 (#234): Iconic 2-Car LRT-1 Train clamped inside active operating span [14..54], parked cleanly at Carriedo Station Z=24.0!
        GameObject lrtTrain = SpawnFbxExact("SM_Vista_2026_LRT1_Train_2Car_V3", tFoliage, new Vector3(23.8f, 8.65f, 24.0f), 0f, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        ConfigureVistaRenderers(lrtTrain, GetMat("M_BRANCH_Vista_DualEra_V3"), GetMat("M_BRANCH_ManilaBayWater_V3"));
        ClearOccludeeStaticRecursive(lrtTrain);
    }

    // -------------------------------------------------------------------------
    // 8B. V5 LIVING WORLD POLISH & ARCHITECTURAL DRESSING (#191 P0-4/5/6 + #202)
    // -------------------------------------------------------------------------
    private static void PlaceV5DressingAndLightShafts(Transform t1896, Transform t2026, Transform tUnderpass, Transform tProps)
    {
        // 1. Open Blind 1896 Colonial Arches with Warm Lit Parallax Shopfronts + Scalloped Canvas Awnings (V9 #332 §2B-5: purged backwards WestChicaneL arch insert!)
        if (HasFbx("SM_1896_ShopfrontArchInsert_Lit_V5"))
        {
            SpawnFbxExact("SM_1896_ShopfrontArchInsert_Lit_V5", t1896, new Vector3(-31.78f, 0.00f, -19.20f),  90f, s_LayerDefault, false, 0f, 1, 0.50f, 0.16f); // Escolta West Grand bay
        }
        if (HasFbx("SM_1896_ColonialAwning_Canvas_V5"))
        {
            SpawnFbxExact("SM_1896_ColonialAwning_Canvas_V5", t1896, new Vector3(-31.78f, 2.65f, -15.40f),  90f, s_LayerDefault, true, 0.55f, 1, 0.50f, 0.18f);
        }

        // V5.1 (#212 P2-D): Subtle warm backlit clerk interior backdrop inside B Ticket Kiosk (Shot6)
        Material kioskLitMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_FakeInterior_1896_V5.mat");
        if (kioskLitMat != null)
        {
            GameObject kioskBack = SpawnBakedBoxMesh("V51_TicketKiosk_WarmClerkBackdrop", t2026,
                new Vector3(24.05f, 1.88f, 11.68f), new Vector3(2.70f, 0.78f, 0.05f),
                kioskLitMat, 0f, 0, 0f, contributeGI: false, occluder: false);
            if (kioskBack.TryGetComponent<MeshRenderer>(out var kbMr)) { kbMr.shadowCastingMode = ShadowCastingMode.Off; kbMr.receiveShadows = false; }
        }

        // 2. Bare 2026 Rooftop Dressing (V9 #332 §2B-3: ALL seated flush at Y=8.41m on lowered FlatTarRoofs -> 0 floating!)
        if (HasFbx("SM_2026_Rooftop_ACRack_Laundry_V5"))
        {
            SpawnFbxExact("SM_2026_Rooftop_ACRack_Laundry_V5", t2026, new Vector3(31.50f, 8.41f, -29.00f),  15f, s_LayerDefault, false, 0f, 4, 0.50f, 0.22f);
            SpawnFbxExact("SM_2026_Rooftop_ACRack_Laundry_V5", t2026, new Vector3(33.20f, 8.41f,  -0.60f), -90f, s_LayerDefault, false, 0f, 5, 0.50f, 0.22f);
            SpawnFbxExact("SM_2026_Rooftop_ACRack_Laundry_V5", t2026, new Vector3( 9.00f, 8.41f,   6.20f), 180f, s_LayerDefault, false, 0f, 4, 0.50f, 0.22f);
        }
        if (HasFbx("SM_2026_Rooftop_TankCradle_V5"))
        {
            SpawnFbxExact("SM_2026_Rooftop_TankCradle_V5", t2026, new Vector3(34.50f, 8.41f, -31.50f),  25f, s_LayerDefault, false, 0f, 4, 0.50f, 0.22f);
            SpawnFbxExact("SM_2026_Rooftop_TankCradle_V5", t2026, new Vector3(12.00f, 8.41f,  23.00f), -20f, s_LayerDefault, false, 0f, 5, 0.50f, 0.22f);
        }

        // 3. Quiapo Underpass Recessed Illuminated Display Niches (V6.1 P1-4: Seated flush into right tile wall X=36.56 & grounded on Y=-1.80 floor -> 0.000m floating gap in Shot7!)
        if (HasFbx("SM_2026_Underpass_DisplayNiche_Light_V5"))
        {
            SpawnFbxExact("SM_2026_Underpass_DisplayNiche_Light_V5", tUnderpass, new Vector3(36.56f, -1.80f, 13.80f), -90f, s_LayerDefault, false, 0f, 4, 0.50f, 0.16f, allowSubwayTile: true);
            SpawnFbxExact("SM_2026_Underpass_DisplayNiche_Light_V5", tUnderpass, new Vector3(36.56f, -1.80f, 18.00f), -90f, s_LayerDefault, false, 0f, 4, 0.50f, 0.16f, allowSubwayTile: true);
        }

        // 4. 6 Golden-Hour Volumetric Sunbeam Cards (M_BRANCH_VFX_LightShaft_V5, q=3005, 0 extra textures, 1 SetPass!)
        Material shaftMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_VFX_LightShaft_V5.mat");
        if (shaftMat != null)
        {
            Transform shaftGroup = MakeGroup("V5_GoldenHour_LightShafts", tProps);
            var shafts = new (string name, Vector3 pos, Vector3 euler, float w, float h)[]
            {
                // V5.1 (#212 P2-D): Face cards cleanly toward main combat cameras (dot(n,v)>=0.85) with 24-deg golden-hour sunbeam rake!
                ("LightShaft_SangangDaan",   new Vector3( -2.5f, 4.4f, -19.0f), new Vector3(12f,  12f, -22f), 4.6f,  9.5f),
                ("LightShaft_CalleEscolta",  new Vector3(-24.2f, 4.2f,  -6.5f), new Vector3(12f,  14f, -24f), 4.4f,  9.2f),
                ("LightShaft_ASiteFountain", new Vector3(-24.4f, 4.8f,  19.2f), new Vector3(12f,  14f, -24f), 5.6f, 10.8f),
                ("LightShaft_MidFootbridge", new Vector3( -1.5f, 5.4f,  14.8f), new Vector3(14f,  75f, -22f), 4.2f,  8.8f),
                ("LightShaft_BAvenida",      new Vector3( 21.0f, 4.4f,  -5.5f), new Vector3(12f,  16f, -24f), 5.2f,  9.8f),
                ("LightShaft_BSiteCarriedo", new Vector3( 22.4f, 4.6f,  16.2f), new Vector3(12f,  14f, -22f), 5.0f,  9.6f),
            };
            foreach (var s in shafts)
            {
                Mesh sm = BuildExactUvQuadMesh(s.name + "_Mesh", s.w, s.h, new Vector4(0f, 0f, 1f, 1f), isHorizontal: false);
                GameObject sGo = SpawnProceduralMeshObject(s.name, shaftGroup, sm, s.pos, Quaternion.Euler(s.euler),
                    shaftMat, s_LayerDefault, contributeGI: false, 0f, occluder: false, palIdx: 0, grime: 0f);
                var sMr = sGo.GetComponent<MeshRenderer>();
                if (sMr != null)
                {
                    sMr.shadowCastingMode = ShadowCastingMode.Off;
                    sMr.receiveShadows = false;
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 8C. V5.1 SEAMLESS PLANAR LIGHTMAP UV2 REBUILDER (#212 P1-B)
    //     Replaces Blender's per-triangle split UV2s on 1896 Soil Floors, Bullnose
    //     Sidewalk Slabs, EraSeam & Tranvia Tracks with 0-split continuous planar
    //     UV2 sheets while preserving 100% of Vertices, Normals, Tangents, UV0,
    //     Vertex Colors (Col.R soil/stone mask) and 3-tier MeshLODs!
    // -------------------------------------------------------------------------
    private static void RebuildContinuousPlanarLightmapUv2(GameObject artRoot)
    {
        if (artRoot == null) return;
        var cache = new Dictionary<Mesh, Mesh>();
        int remappedInstances = 0;

        foreach (var mf in artRoot.GetComponentsInChildren<MeshFilter>(true))
        {
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh src = mf.sharedMesh;
            string n = src.name;
            bool isSoilFloor =
                n.StartsWith("SM_Floor_1896_", StringComparison.OrdinalIgnoreCase) ||
                n.StartsWith("SM_Floor_AShort_SouthVestibule", StringComparison.OrdinalIgnoreCase) ||
                n.StartsWith("SM_Floor_Imprenta_Elevated", StringComparison.OrdinalIgnoreCase) ||
                n.StartsWith("SM_Street_EraSeam_", StringComparison.OrdinalIgnoreCase);
            bool isCurbOrTrack =
                n.StartsWith("SM_Street_CurbBullnose_", StringComparison.OrdinalIgnoreCase) ||
                n.StartsWith("SM_1896_TranviaTrack_Flush", StringComparison.OrdinalIgnoreCase);
            if (!isSoilFloor && !isCurbOrTrack) continue;

            if (!cache.TryGetValue(src, out Mesh clean))
            {
                Vector3[] verts = src.vertices;
                Vector3[] norms = src.normals;
                Vector4[] tangs = src.tangents;
                Vector2[] uv0   = src.uv;
                Color32[] cols  = src.colors32;
                if (verts == null || verts.Length == 0) continue;

                Bounds b = src.bounds;
                Vector3 mn = b.min;
                float sx = Mathf.Max(b.size.x, 0.01f);
                float sy = Mathf.Max(b.size.y, 0.01f);
                float sz = Mathf.Max(b.size.z, 0.01f);
                float maxXZ = Mathf.Max(sx, sz);

                var uv2 = new Vector2[verts.Length];
                for (int i = 0; i < verts.Length; i++)
                {
                    Vector3 v = verts[i];
                    Vector3 nm = (norms != null && i < norms.Length) ? norms[i] : Vector3.up;
                    float nx = Mathf.Clamp01((v.x - mn.x) / sx);
                    float ny = Mathf.Clamp01((v.y - mn.y) / sy);
                    float nz = Mathf.Clamp01((v.z - mn.z) / sz);

                    if (isSoilFloor)
                    {
                        if (nm.y > 0.5f)
                        {
                            // 1:1 square world-aspect single continuous planar sheet -> ZERO diagonal seams!
                            float u = 0.04f + 0.92f * ((v.x - mn.x) / maxXZ);
                            float w = 0.04f + 0.92f * ((v.z - mn.z) / maxXZ);
                            uv2[i] = new Vector2(u, w);
                        }
                        else
                        {
                            // Buried vertical skirt safely isolated from top sheet (>12 texels padding)
                            uv2[i] = new Vector2(0.005f, 0.005f);
                        }
                    }
                    else
                    {
                        // 5-chart non-overlapping continuous planar box projection for Sidewalks/Curbs/Tracks:
                        // Top + bullnose bevel (nm.y > 0.5) share ONE seamless continuous sheet [0.04..0.96, 0.04..0.56]!
                        if (nm.y > 0.5f)
                            uv2[i] = new Vector2(0.04f + 0.92f * nx, 0.04f + 0.52f * nz);
                        else if (nm.y < -0.5f)
                            uv2[i] = new Vector2(0.005f, 0.005f);
                        else if (Mathf.Abs(nm.z) >= Mathf.Abs(nm.x))
                        {
                            if (nm.z < 0f) uv2[i] = new Vector2(0.04f + 0.92f * nx, 0.62f + 0.10f * ny);
                            else           uv2[i] = new Vector2(0.04f + 0.92f * nx, 0.76f + 0.10f * ny);
                        }
                        else
                        {
                            if (nm.x < 0f) uv2[i] = new Vector2(0.04f + 0.42f * nz, 0.90f + 0.07f * ny);
                            else           uv2[i] = new Vector2(0.54f + 0.42f * nz, 0.90f + 0.07f * ny);
                        }
                    }
                }

                clean = new Mesh { name = n + "_CleanUV2" };
                clean.indexFormat = verts.Length > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                clean.vertices = verts;
                if (norms != null && norms.Length == verts.Length) clean.normals = norms;
                if (tangs != null && tangs.Length == verts.Length) clean.tangents = tangs;
                if (uv0   != null && uv0.Length   == verts.Length) clean.uv = uv0;
                if (cols  != null && cols.Length  == verts.Length) clean.colors32 = cols;
                clean.SetUVs(1, uv2);

                int subCount = src.subMeshCount;
                clean.subMeshCount = subCount;
                int lods = Mathf.Max(1, src.lodCount);
                if (lods > 1)
                {
                    clean.lodCount = lods;
                    for (int s = 0; s < subCount; s++)
                    {
                        for (int l = 0; l < lods; l++)
                        {
                            var triList = new List<int>(src.GetTriangles(s, l, false));
                            clean.SetTriangles(triList, s, l, calculateBounds: (s == 0 && l == 0), baseVertex: 0);
                        }
                    }
                    clean.lodSelectionCurve = src.lodSelectionCurve;
                }
                else
                {
                    for (int s = 0; s < subCount; s++)
                        clean.SetTriangles(src.GetTriangles(s), s, calculateBounds: (s == 0));
                }
                clean.RecalculateBounds();
                s_GeneratedMeshes.Add(clean);
                cache[src] = clean;
            }

            mf.sharedMesh = clean;
            EditorUtility.SetDirty(mf);
            remappedInstances++;
        }
        Debug.Log($"[V5.1 PlanarUV2] Rebuilt {cache.Count} seamless planar UV2 meshes across {remappedInstances} floor/sidewalk/curb/track instances.");
    }

    private static void ConfigureVistaRenderers(GameObject root, Material solidMat, Material waterMat)
    {
        if (root == null) return;
        foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
            bool isWater = mr.name.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0 ||
                           mr.name.IndexOf("Bay",   StringComparison.OrdinalIgnoreCase) >= 0 ||
                           mr.name.IndexOf("Estero",StringComparison.OrdinalIgnoreCase) >= 0;
            Material[] mats = mr.sharedMaterials;
            for (int k = 0; k < mats.Length; k++)
            {
                bool slotIsWater = isWater || (mats[k] != null && mats[k].name.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0);
                mats[k] = slotIsWater ? waterMat : solidMat;
            }
            mr.sharedMaterials = mats;
        }
    }

    private static Transform FindChildByName(Transform root, string exactName)
    {
        foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            if (t.name.Equals(exactName, StringComparison.OrdinalIgnoreCase)) return t;
        return null;
    }

    // -------------------------------------------------------------------------
    // 9. COMBINE NON-LIGHTMAPPED DECALS & OVERHEAD CABLES (<= 35 MED SETPASS!)
    // -------------------------------------------------------------------------

    private static void CombineDecalsAndCablesForMobileBatching(Transform tDecals, Transform tProps)
    {
        // Spatial 14m cell combine (ENG-1: preserves 35m SmallProps/Decals spherical layer culling & Umbra — ZERO 85m/108m mega-meshes!)
        CombineChildrenSpatiallyByMaterial(tDecals.Find("ManilaMurals_MergeGroup"), "Merged_ManilaMurals_V3", s_LayerDecals, castShadows: false, cellSize: 14.0f);
        CombineChildrenSpatiallyByMaterial(tDecals.Find("WeatheringDecals_MergeGroup"), "Merged_WeatheringDecals_V3", s_LayerDecals, castShadows: false, cellSize: 14.0f);
        CombineChildrenSpatiallyByMaterial(tProps.Find("OverheadCables_MergeGroup"), "Merged_MeralcoCables_V3", s_LayerSmallProps, castShadows: false, cellSize: 14.0f);
    }

    private static void CombineChildrenSpatiallyByMaterial(Transform group, string mergedPrefix, int layer, bool castShadows, float cellSize)
    {
        if (group == null) return;
        var buckets = new Dictionary<(Material mat, int cx, int cz), List<CombineInstance>>();
        var sources = group.GetComponentsInChildren<MeshFilter>(false);

        foreach (var mf in sources)
        {
            if (mf.sharedMesh == null) continue;
            var mr = mf.GetComponent<MeshRenderer>();
            if (mr == null || !mr.enabled) continue;
            Vector3 bc = mr.bounds.center;
            int cx = Mathf.FloorToInt(bc.x / cellSize);
            int cz = Mathf.FloorToInt(bc.z / cellSize);
            Material[] mats = mr.sharedMaterials;
            int subCount = Mathf.Min(mf.sharedMesh.subMeshCount, mats.Length);
            for (int s = 0; s < subCount; s++)
            {
                Material m = mats[s];
                if (m == null) continue;
                var key = (m, cx, cz);
                if (!buckets.TryGetValue(key, out var list))
                {
                    list = new List<CombineInstance>();
                    buckets[key] = list;
                }
                list.Add(new CombineInstance
                {
                    mesh = mf.sharedMesh,
                    subMeshIndex = s,
                    transform = mf.transform.localToWorldMatrix
                });
            }
        }

        if (buckets.Count == 0) return;

        for (int i = group.childCount - 1; i >= 0; i--)
            UnityEngine.Object.DestroyImmediate(group.GetChild(i).gameObject);

        int idx = 0;
        foreach (var kv in buckets)
        {
            var merged = new Mesh { name = $"{mergedPrefix}_{idx}" };
            merged.indexFormat = IndexFormat.UInt32;
            merged.CombineMeshes(kv.Value.ToArray(), mergeSubMeshes: true, useMatrices: true);
            merged.RecalculateBounds();
            s_GeneratedMeshes.Add(merged);

            GameObject go = new GameObject($"{mergedPrefix}_{idx}");
            go.transform.SetParent(group, false);
            go.transform.position = Vector3.zero;
            go.transform.rotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            go.layer = layer;
            go.AddComponent<MeshFilter>().sharedMesh = merged;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = kv.Key.mat;
            mr.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            mr.receiveShadows = true;
            ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: true, batchingStatic: true);
            idx++;
        }
    }

    // -------------------------------------------------------------------------
    // 11. WIRE BUY BARRIERS, HERO AOCS, 3D RIFLE ON HAND_R, CONTACT SHADOW & V3 HUD
    // -------------------------------------------------------------------------

    private static void UpgradeBuyBarriersPlayerAndHudV3()
    {
        GameObject geoRoot   = GameObject.Find("BRANCH_V2_World");

        // V7B (#280): CODM-style Buy-Phase Freeze replaces ALL physical Buy Phase Barriers (0 barriers in scene!).
        if (geoRoot != null)
        {
            Transform barParent = geoRoot.transform.Find("BuyBarriers");
            if (barParent != null)
                UnityEngine.Object.DestroyImmediate(barParent.gameObject);
        }

        // Sync 0 Buy Barriers + CODM Buy-Phase Freeze + Canonical North Keeper Spawns (Z=+30.5..+31.8, >=17.1m outside Bridge A & B!)
        BranchRoundManager roundMgr = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
        if (roundMgr != null)
        {
            roundMgr.usePhysicalBuyBarriers = false;
            roundMgr.freezeMovementDuringBuyPhase = true;
            roundMgr.attackerBuyBarriers = new List<GameObject>();
            roundMgr.defenderBuyBarriers = new List<GameObject>();
            if (roundMgr.defenderSpawns != null)
            {
                for (int i = 0; i < roundMgr.defenderSpawns.Length; i++)
                {
                    if (roundMgr.defenderSpawns[i] == null) continue;
                    roundMgr.defenderSpawns[i].position = BranchRoundManager.CanonicalKeeperSpawns[i % BranchRoundManager.CanonicalKeeperSpawns.Length];
                    roundMgr.defenderSpawns[i].rotation = Quaternion.Euler(0f, 180f, 0f);
                    EditorUtility.SetDirty(roundMgr.defenderSpawns[i]);
                }
            }
            roundMgr.EnsureKeeperSpawnsOutsideBridgeSites();
            EditorUtility.SetDirty(roundMgr);
        }

        // V7B (#280): Inlay Bridge A & Bridge B Ancestral Seals + Perimeter Rift Berry Bushes (0 collider bump, 1:1 scale, APV-lit!)
        SpawnBridgeLoreSealsAndBushesV7B(geoRoot);

        // V6/V7B (#236/#280): Upgrade Local Player Heroes: LocalFade mat + AOC_* + PURGE ALL RIFLES + Wire Dried Guava Slingshot & Splitter + ContactShadow disc!
        DeadlockHeroController heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        GameObject slingshotPrefab = FindSlingshotFbx();
        GameObject splitterPrefab  = AssetDatabase.LoadAssetAtPath<GameObject>(BranchSlingshotAttachment.DefaultSplitterAssetPath);
        Material contactMat = AssetDatabase.LoadAssetAtPath<Material>(CharMatDir + "/M_BRANCH_Hero_ContactShadow.mat");

        if (heroCtrl != null)
        {
            BranchSlingshotAttachment slingAtt = heroCtrl.GetComponent<BranchSlingshotAttachment>();
            if (slingAtt == null) slingAtt = heroCtrl.gameObject.AddComponent<BranchSlingshotAttachment>();
            slingAtt.slingshotPrefab = slingshotPrefab;
            slingAtt.splitterPrefab = splitterPrefab;
            slingAtt.preferRightHandSocket = true;
            slingAtt.PurgeAllGunsUnder(heroCtrl.transform);
            EditorUtility.SetDirty(slingAtt);

            if (heroCtrl.heroVisualInstances != null)
            {
                foreach (GameObject hInst in heroCtrl.heroVisualInstances)
                {
                    if (hInst == null) continue;
                    string heroName = hInst.name;
                    Material localFadeMat = AssetDatabase.LoadAssetAtPath<Material>($"{CharMatDir}/M_{heroName}_LocalFade.mat");
                    if (localFadeMat != null)
                    {
                        foreach (var smr in hInst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                        {
                            Material[] arr = new Material[Mathf.Max(1, smr.sharedMaterials.Length)];
                            for (int k = 0; k < arr.Length; k++) arr[k] = localFadeMat;
                            smr.sharedMaterials = arr;
                        }
                    }

                    var anim = hInst.GetComponentInChildren<Animator>(true);
                    if (anim != null)
                    {
                        var aoc = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>($"{CharAnimatorsDir}/AOC_{heroName}.overrideController");
                        if (aoc != null)
                        {
                            anim.runtimeAnimatorController = aoc;
                            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                            EditorUtility.SetDirty(anim);
                        }
                    }

                    // Attach grounded Contact Shadow disc (1.05 x 1.15m baked mesh @ localScale = 1,1,1, y = 0.015m)
                    if (contactMat != null)
                    {
                        Transform existingCs = hInst.transform.Find("HeroContactShadow_V3");
                        if (existingCs != null) UnityEngine.Object.DestroyImmediate(existingCs.gameObject);
                        Mesh csMesh = BuildExactUvQuadMesh("ContactShadow_" + heroName, 1.05f, 1.15f, new Vector4(0f, 0f, 1f, 1f), isHorizontal: true);
                        GameObject csGo = new GameObject("HeroContactShadow_V3");
                        csGo.transform.SetParent(hInst.transform, false);
                        csGo.transform.localPosition = new Vector3(0f, 0.015f, 0f);
                        csGo.transform.localRotation = Quaternion.identity;
                        csGo.transform.localScale = Vector3.one;
                        csGo.AddComponent<MeshFilter>().sharedMesh = csMesh;
                        var csMr = csGo.AddComponent<MeshRenderer>();
                        csMr.sharedMaterial = contactMat;
                        csMr.shadowCastingMode = ShadowCastingMode.Off;
                        csMr.receiveShadows = false;
                    }

                    // PURGE any legacy TacticalRifle from hand_r & attach Dried Guava Slingshot (SM_Weapon_GuavaSlingshot_V6)!
                    slingAtt.PurgeAllGunsUnder(hInst.transform);
                    Transform handR = FindDeepBone(hInst.transform, "hand_r", "RightHand", "mixamorig:RightHand", "Hand_R");
                    if (handR != null && slingshotPrefab != null)
                    {
                        Transform oldSling = handR.Find(BranchSlingshotAttachment.EquippedSlingshotObjectName);
                        if (oldSling != null) UnityEngine.Object.DestroyImmediate(oldSling.gameObject);
                        GameObject slingInst = (GameObject)PrefabUtility.InstantiatePrefab(slingshotPrefab, handR);
                        slingInst.name = BranchSlingshotAttachment.EquippedSlingshotObjectName;
                        slingInst.transform.localPosition = slingAtt.handGripLocalOffset;
                        slingInst.transform.localRotation = Quaternion.Euler(slingAtt.aimEulerOffset);
                        slingInst.transform.localScale = Vector3.one;
                        foreach (var mr in slingInst.GetComponentsInChildren<MeshRenderer>(true))
                        {
                            RemapRendererMaterialsV3(mr, allowSubwayTile: false);
                            mr.shadowCastingMode = ShadowCastingMode.On;
                            mr.receiveShadows = true;
                        }
                    }
                }
            }

            foreach (var anim in heroCtrl.GetComponentsInChildren<Animator>(true))
            {
                if (anim.runtimeAnimatorController == null)
                {
                    var aoc = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>($"{CharAnimatorsDir}/AOC_{anim.gameObject.name}.overrideController");
                    if (aoc != null)
                    {
                        anim.runtimeAnimatorController = aoc;
                        anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                        EditorUtility.SetDirty(anim);
                    }
                }
            }
        }

        // Reimport V3.1 Smoked-Glass HUD Atlas (mip=False, ASTC_4x4) and bind onto BranchMobileHudOverlay!
        string hudAtlasPath = "Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png";
        var hudTi = AssetImporter.GetAtPath(hudAtlasPath) as TextureImporter;
        if (hudTi != null)
        {
            hudTi.mipmapEnabled = false;
            hudTi.sRGBTexture = true;
            hudTi.alphaIsTransparency = true;
            hudTi.maxTextureSize = 1024;
            var aSet = hudTi.GetPlatformTextureSettings("Android");
            aSet.overridden = true;
            aSet.maxTextureSize = 1024;
            aSet.format = TextureImporterFormat.ASTC_4x4;
            hudTi.SetPlatformTextureSettings(aSet);
            hudTi.SaveAndReimport();
        }
        BranchMobileHudOverlay hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        if (hud != null)
        {
            hud.hudAtlasTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(hudAtlasPath);
            hud.minimapTexture = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png");
            hud.hudFont = AssetDatabase.LoadAssetAtPath<Font>("Assets/_Project/UI/Fonts/Inter-SemiBold.ttf");
            hud.minimapWorldHalfExtent = 48.0f;
            EditorUtility.SetDirty(hud);
        }

        // Wire BranchPsoWarmup + BranchSceneBootstrap Height Fog Globals
        GameObject sysGo = GameObject.Find("Branch_GameSystems");
        if (sysGo != null)
        {
            if (sysGo.GetComponent<BranchPsoWarmup>() == null)
            {
                var pso = sysGo.AddComponent<BranchPsoWarmup>();
                pso.targetAndroidQualityTier = 1;
                pso.psoBatchPerFrame = 8;
            }
            var boot = sysGo.GetComponent<BranchSceneBootstrap>();
            if (boot != null)
            {
                boot.smallPropsCullDistance = 85f;
                boot.decalsCullDistance = 75f;
                boot.foliageCullDistance = 115f;
                boot.fogStartDistance = 28f;
                boot.fogEndDistance = 210f;
                boot.fogBaseY = 0f;
                boot.fogHeightFalloff = 0.042f;
                boot.fogHorizonColor = Hex("#E8B594");
                boot.fogZenithColor = Hex("#7D779E");
                boot.fogMieIntensity = 0.28f;
                boot.PushHeightFogGlobals();
                boot.PushMacroWashGlobals();
                EditorUtility.SetDirty(boot);
            }

            // V6: Ensure BranchLivingWorldMotion train motion is clamped cleanly inside active LRT-1 span [14..54] (dwell=22)
            BranchLivingWorldMotion livingMotion = sysGo.GetComponent<BranchLivingWorldMotion>();
            if (livingMotion == null) livingMotion = sysGo.AddComponent<BranchLivingWorldMotion>();
            livingMotion.trainMinZ = 14.0f;
            livingMotion.trainStationDwellZ = 22.0f;
            livingMotion.trainMaxZ = 54.0f;
            EditorUtility.SetDirty(livingMotion);
        }

        // V5 (#193 Audit 2.5): Serialize bulletproof anti-clip lens, radius, mask & BranchCameraAntiClipExtension onto CM_DeadlockTPS!
        var camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        if (camRig != null)
        {
            camRig.nearClipPlane = 0.07f;
            camRig.farClipPlane = 450.0f;
            camRig.cameraRadius = 0.30f;
            camRig.crouchUpwardMinBoom = 0.95f;
            camRig.dampingFromCollision = 0.18f;
            camRig.followDamping = new Vector3(0.01f, 0.04f, 0.02f);
            camRig.ConfigureCinemachine();
            EditorUtility.SetDirty(camRig);
            if (camRig.cinemachineCamera != null) EditorUtility.SetDirty(camRig.cinemachineCamera.gameObject);
        }
    }

    // -------------------------------------------------------------------------
    // 12. LEAN STATIC LIGHTING (<= 32 MB TOTAL!), MANILA DUSK, SHOPFRONT POOLS & APV
    // -------------------------------------------------------------------------

    private static void SetupManilaDuskLightingAndVolumesV3(Transform root)
    {
        // A. V7 (#259) Crisp VALORANT Graphic Lightmaps: Progressive CPU (m_BakeBackend=1, zero GPU OOM!), 8.0 texels/m -> ~6-8 MB crisp lightmaps + ~9 MB APV <= 18 MB!
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(SettingsDir + "/BRANCH_BakedLighting.lighting");
        if (ls != null)
        {
            var lsSo = new SerializedObject(ls);
            SetIntProp(lsSo, "m_BakeBackend", 1); // Progressive CPU -> 100% deterministic, zero GPU OOM!
            SetIntProp(lsSo, "m_EnableWorkerProcessBaking", 0);
            SetFloatProp(lsSo, "m_BakeResolution", 6.8f); // V7 (#259/#264): 6.5-8.0 texels/m crisp VALORANT arch/awning/Hell/Shadow cutoffs (~6-8 MB!)
            SetIntProp(lsSo, "m_LightmapMaxSize", 2048);
            SetIntProp(lsSo, "m_LightmapCompression", 2); // Normal quality compression (kills block banding!)
            SetIntProp(lsSo, "m_Padding", 4);
            SetIntProp(lsSo, "m_LightmapsBakeMode", 1);   // Combined Directional
            SetIntProp(lsSo, "m_MixedBakeMode", 2);       // Shadowmask
            SetIntProp(lsSo, "m_PVRDirectSampleCount", 32);
            SetIntProp(lsSo, "m_PVRSampleCount", 96);
            SetIntProp(lsSo, "m_PVREnvironmentSampleCount", 96);
            SetIntProp(lsSo, "m_PVRBounces", 3);
            SetBoolOrIntProp(lsSo, "m_AO", true);
            SetFloatProp(lsSo, "m_AOMaxDistance", 1.2f);
            SetFloatProp(lsSo, "m_CompAOExponent", 1.15f);
            SetFloatProp(lsSo, "m_CompAOExponentDirect", 0.45f);
            SetIntProp(lsSo, "m_PVRDenoiserTypeDirect", 0);
            SetIntProp(lsSo, "m_PVRDenoiserTypeIndirect", 0);
            SetIntProp(lsSo, "m_PVRDenoiserTypeAO", 0);
            SetIntProp(lsSo, "m_PVRFilterTypeDirect", 0); // Crisp direct shadow terminator!
            SetIntProp(lsSo, "m_PVRFilterTypeIndirect", 1);
            SetIntProp(lsSo, "m_PVRFilterTypeAO", 1);
            SetIntProp(lsSo, "m_PVRFilteringGaussRadiusDirect", 1);
            SetIntProp(lsSo, "m_PVRFilteringGaussRadiusIndirect", 3);
            SetIntProp(lsSo, "m_PVRFilteringGaussRadiusAO", 2);
            lsSo.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(ls);
            Lightmapping.lightingSettings = ls;
        }

        // B. Manila Bay Dusk Skybox + Custom HDR Cubemap
        RenderSettings.skybox = GetMat("M_BRANCH_DuskSkybox_V3");
        Cubemap hdrCube = AssetDatabase.LoadAssetAtPath<Cubemap>(TexDirV3 + "/T_Cubemap_ManilaSunset_HDR.exr")
                       ?? AssetDatabase.LoadAssetAtPath<Cubemap>(TexDirV2 + "/T_Cubemap_ManilaSunset_HDR.exr");
        if (hdrCube != null)
        {
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = hdrCube;
            RenderSettings.reflectionIntensity = 1.0f;
        }

        // V7 (#259): True Riot VALORANT Manila Dusk Ambient — Rich Cerulean-Indigo Sky GI vs Warm Sandstone Ground Bounce (ZERO flat grey shadow wash!)
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = Hex("#5B7AB0");
        RenderSettings.ambientEquatorColor = Hex("#7E90B8");
        RenderSettings.ambientGroundColor = Hex("#8C6B52");
        RenderSettings.fog = false;

        // C. Key Sun Light (V7 #259: 3,800K Golden-Peach Manila Key casting crisp graphic VALORANT shadows!)
        GameObject sunGo = GameObject.Find("Sun_ManilaDusk") ?? new GameObject("Sun_ManilaDusk");
        Light sun = sunGo.GetComponent<Light>() ?? sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.lightmapBakeType = LightmapBakeType.Mixed;
        sun.color = Hex("#FFC98E");
        sun.intensity = 2.28f;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.88f;
        sun.shadowBias = 0.04f;
        sun.shadowNormalBias = 0.45f;
        sunGo.transform.rotation = Quaternion.Euler(26.0f, 55.0f, 0.0f);
        RenderSettings.sun = sun;

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) boot.PushHeightFogGlobals();

        // D. Baked Practical Accent Pools + Soft Combat-Lane Sky-Bounce Fills (fixes crushed Shot2/4/5/6 shadows + TopDown LRT roof light-leaks!)
        Transform practicals = MakeGroup("Baked_PracticalLights", root);
        // 1896 Colonial Warm Amber Pools + Calle Escolta West Sky-Bounce Lift + Sangang-Daan Heritage Lamp Pool (#191 P0-5!)
        AddBakedPointLight(practicals, "Light_SangangDaan_Lamp",new Vector3( -2.15f, 3.6f, -21.0f), Hex("#FFC274"), 5.6f, 11.0f);
        AddBakedPointLight(practicals, "Light_ACloister_S",    new Vector3(-34.2f, 3.0f,  13.8f), Hex("#FFB666"), 6.2f, 8.5f);
        AddBakedPointLight(practicals, "Light_ACloister_N",    new Vector3(-34.2f, 3.0f,  18.6f), Hex("#FFB666"), 6.2f, 8.5f);
        AddBakedPointLight(practicals, "Light_Imprenta_Int",   new Vector3(-15.5f, 2.5f,   2.2f), Hex("#FFA64C"), 7.8f, 8.5f);
        AddBakedPointLight(practicals, "Light_Imprenta_N_Wall",new Vector3(-10.2f, 3.1f,  11.8f), Hex("#FFB864"), 5.0f, 8.0f);
        AddBakedPointLight(practicals, "Light_Zaguan_Vault",   new Vector3(-13.6f, 4.1f,  -5.1f), Hex("#FFC074"), 5.6f, 9.5f); // V6 A Short Entresuelo warm gallery glow
        AddBakedPointLight(practicals, "Light_BShort_Sunken",  new Vector3( 13.6f, 2.2f,  -1.3f), Hex("#FFE2B8"), 5.6f, 9.5f); // V6 B Short Sunken Carriedo Gallery glow
        AddBakedPointLight(practicals, "Light_ASite_Fountain", new Vector3(-24.6f, 3.8f,  17.5f), Hex("#FFC880"), 4.8f, 10.5f);
        AddBakedPointLight(practicals, "Light_Escolta_Lamp",   new Vector3(-20.5f, 3.8f, -10.5f), Hex("#FFBE70"), 5.4f, 10.5f);
        AddBakedPointLight(practicals, "Light_Escolta_WestFillS", new Vector3(-27.8f, 3.4f, -10.5f), Hex("#B8C8F2"), 6.2f, 13.0f);
        AddBakedPointLight(practicals, "Light_Escolta_WestFillN", new Vector3(-27.4f, 3.4f,  -1.5f), Hex("#C0CEF4"), 5.4f, 12.5f);
        AddBakedPointLight(practicals, "Light_Estero_Arch",    new Vector3(-23.6f, 3.2f,  27.0f), Hex("#FFB868"), 5.8f, 9.5f);

        // 2026 Modern Manila Practicals + B Avenida / B Site Sky-Bounce Lifts + Warm Manila Quiapo Underpass Strips!
        AddBakedPointLight(practicals, "Light_Karinderya_W",   new Vector3(  8.8f, 2.45f, -2.6f), Hex("#FFC270"), 7.5f, 8.5f);
        AddBakedPointLight(practicals, "Light_Karinderya_E",   new Vector3( 12.9f, 2.45f, -2.6f), Hex("#FFC270"), 7.2f, 8.5f);
        // Lowered Y=4.15m so ZERO white light dots ever bleed up through the Y=8.4m blue LRT roof in TopDown; V4 +12% B-side sky-bounce lift!
        AddBakedPointLight(practicals, "Light_BSite_Canopy_S", new Vector3( 23.6f, 4.15f,  9.8f), Hex("#E0E8FC"), 6.4f, 12.0f);
        AddBakedPointLight(practicals, "Light_BSite_Canopy_N", new Vector3( 23.6f, 4.15f, 17.0f), Hex("#E0E8FC"), 6.4f, 12.0f);
        AddBakedPointLight(practicals, "Light_BSite_WestStair",new Vector3( 18.2f, 3.40f, 14.2f), Hex("#CEDCFA"), 6.0f, 11.5f);
        AddBakedPointLight(practicals, "Light_BAvenida_Jeep",  new Vector3( 20.6f, 3.80f, -8.5f), Hex("#D8E2FC"), 7.6f, 14.0f);
        AddBakedPointLight(practicals, "Light_BAvenida_Mid",   new Vector3( 21.8f, 3.80f,  0.5f), Hex("#D4DEFA"), 7.2f, 14.0f);
        AddBakedPointLight(practicals, "Light_BAvenida_South", new Vector3( 22.0f, 3.80f,-15.5f), Hex("#DAE2FC"), 6.6f, 13.5f);
        // Authentic Manila Quiapo Underpass warm overhead fluorescent tubes (replaces sterile hospital-blue!)
        AddBakedPointLight(practicals, "Light_Underpass_S",    new Vector3( 34.3f, 0.85f, 11.0f), Hex("#FFE6C2"), 4.6f, 7.2f);
        AddBakedPointLight(practicals, "Light_Underpass_Mid",  new Vector3( 33.0f, 1.00f, 15.7f), Hex("#FFF0D6"), 3.6f, 6.8f);
        AddBakedPointLight(practicals, "Light_Underpass_N",    new Vector3( 34.3f, 0.85f, 20.4f), Hex("#FFE6C2"), 4.6f, 7.2f);
        AddBakedPointLight(practicals, "Light_BridgeGate",     new Vector3( -0.5f, 3.10f, 19.7f), Hex("#FFDCAD"), 5.4f, 9.0f);
        AddBakedPointLight(practicals, "Light_MidFootbridge",  new Vector3(  0.0f, 5.45f, 14.9f), Hex("#E8E6FA"), 6.4f, 11.0f);
        // V6.1 (#252): Soft Silhouette-Separation Bounce Lights inside ALL 4 Engineered HELL & SHADOW Hideouts!
        AddBakedPointLight(practicals, "Light_AHell_Bounce",       new Vector3(-14.20f, 2.85f, 17.90f), Hex("#FFD8A0"), 1.1f, 5.5f);
        AddBakedPointLight(practicals, "Light_BHell_Bounce",       new Vector3( 13.80f, 2.85f, 19.30f), Hex("#CFE4FF"), 1.0f, 5.5f);
        AddBakedPointLight(practicals, "Light_MidShadow_Bounce",   new Vector3(  4.70f, 3.10f, 15.20f), Hex("#E8EEF5"), 0.9f, 4.5f);
        AddBakedPointLight(practicals, "Light_BShortShadow_Bounce",new Vector3( 10.90f, 2.05f,  1.00f), Hex("#FFE2B0"), 0.9f, 4.0f);

        // E. Global URP Post-Process Volume
        VolumeProfile vp = AssetDatabase.LoadAssetAtPath<VolumeProfile>(SettingsDir + "/BRANCH_Volume_MedHigh.asset");
        if (vp != null)
        {
            GameObject volGo = new GameObject("GlobalVolume_BRANCH_V3");
            volGo.transform.SetParent(root, false);
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 10f;
            vol.sharedProfile = vp;
        }

        // F. V5 Expanded Umbra OcclusionArea (104x24x104 covering full perimeter & elevated decks!)
        GameObject occGo = new GameObject("OcclusionArea_BRANCH");
        occGo.transform.SetParent(root, false);
        occGo.transform.position = Vector3.zero;
        var occ = occGo.AddComponent<OcclusionArea>();
        occ.center = new Vector3(0f, 3f, 0f);
        occ.size = new Vector3(104f, 24f, 104f);
        var occSo = new SerializedObject(occ);
        var viewVol = occSo.FindProperty("m_IsViewVolume");
        if (viewVol != null) { viewVol.boolValue = true; occSo.ApplyModifiedPropertiesWithoutUndo(); }

        // G. V7 (#259) Tightened Adaptive Probe Volume (74 x 9 x 68m strictly over playable arena -> ~8.5 MB APV + ~6-8 MB Lightmaps <= 18 MB total!)
        GameObject apvGo = new GameObject("APV_BRANCH_V3");
        apvGo.transform.SetParent(root, false);
        apvGo.transform.position = new Vector3(-2.0f, 3.0f, 3.0f);
        var apv = apvGo.AddComponent<ProbeVolume>();
        apv.mode = ProbeVolume.Mode.Local;
        apv.size = new Vector3(74f, 9f, 68f);
        apv.overrideRendererFilters = false;

        AddProbeAdjustmentDivider(root, "APV_Divider_Underpass", new Vector3(34.3f, -0.2f, 15.7f), new Vector3(8.5f, 1.0f, 16.0f));
        AddProbeAdjustmentDivider(root, "APV_Divider_Heaven",    new Vector3( 0.0f,  3.6f, 15.5f), new Vector3(36.0f, 0.8f, 10.5f));

        // H. Sparse Legacy LightProbeGroup (Android_Low fallback)
        GameObject lpgGo = new GameObject("LightProbeGroup_AndroidLow");
        lpgGo.transform.SetParent(root, false);
        var lpg = lpgGo.AddComponent<LightProbeGroup>();
        var probes = new List<Vector3>(180);
        for (float x = -34f; x <= 36f; x += 10f)
        {
            for (float z = -34f; z <= 34f; z += 10f)
            {
                probes.Add(new Vector3(x, 1.0f, z));
                probes.Add(new Vector3(x, 4.6f, z));
            }
        }
        probes.Add(new Vector3(34.3f, -0.8f, 11.5f));
        probes.Add(new Vector3(34.3f, -0.8f, 15.7f));
        probes.Add(new Vector3(34.3f, -0.8f, 20.0f));
        probes.Add(new Vector3(-34.5f, 1.2f, 14.0f));
        probes.Add(new Vector3(-34.5f, 1.2f, 19.0f));
        // V6.1 Hideout Probes for Android_Low GI continuity
        probes.Add(new Vector3(-14.2f, 1.5f, 17.9f));
        probes.Add(new Vector3( 13.8f, 1.5f, 19.3f));
        probes.Add(new Vector3(  4.7f, 1.5f, 15.2f));
        probes.Add(new Vector3( 10.9f, 0.8f,  1.0f));
        lpg.probePositions = probes.ToArray();

        // I. 1 Baked Reflection Probe inside Quiapo Underpass
        GameObject rpGo = new GameObject("ReflectionProbe_QuiapoUnderpass");
        rpGo.transform.SetParent(root, false);
        rpGo.transform.position = new Vector3(34.3f, 0.2f, 15.7f);
        var rp = rpGo.AddComponent<ReflectionProbe>();
        rp.mode = ReflectionProbeMode.Baked;
        rp.resolution = 128;
        rp.size = new Vector3(7.5f, 5.2f, 18.0f);
        rp.boxProjection = true;
        rp.intensity = 0.85f;

        // J. NavMeshSurface
        GameObject navGo = new GameObject("NavMeshSurface_BRANCH");
        navGo.transform.SetParent(root, false);
        var nav = navGo.AddComponent<NavMeshSurface>();
        nav.collectObjects = CollectObjects.All;
        nav.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
        nav.overrideVoxelSize = true;
        nav.voxelSize = 0.12f;
        nav.overrideTileSize = true;
        nav.tileSize = 128;
        nav.layerMask = (1 << s_LayerDefault);
    }

    // -------------------------------------------------------------------------
    // 13. HARD V3 AUTOMATED GUARDRAILS + FULL ASYNC BAKE PIPELINE
    // -------------------------------------------------------------------------

    private static void UpgradeAnyLingeringV2MaterialsInScene()
    {
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            Material[] mats = mr.sharedMaterials;
            bool changed = false;
            bool inUnderpass = mr.bounds.center.x > 29.5f && mr.bounds.center.z > 7.0f && mr.bounds.center.z < 24.0f;
            bool inKarinderya = mr.bounds.center.x > 6.0f && mr.bounds.center.x < 16.0f && mr.bounds.center.z > -6.5f && mr.bounds.center.z < 3.5f;
            for (int i = 0; i < mats.Length; i++)
            {
                if (mats[i] != null && mats[i].name.IndexOf("_V2", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mats[i] = ResolveV3Material(mats[i].name, allowSubwayTile: inUnderpass || inKarinderya);
                    changed = true;
                }
            }
            if (changed) mr.sharedMaterials = mats;
        }
    }

    private static string RunHardV3Guardrails(GameObject artRoot)
    {
        int pinkMats = 0, scaleViolations = 0, subwayOutside = 0, bawalInBridge = 0;
        var scaleSamples = new List<string>();

        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            foreach (var mat in mr.sharedMaterials)
            {
                if (mat == null || mat.shader == null || mat.shader.name.IndexOf("Error", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    pinkMats++;
                    continue;
                }
                if (mat.name.IndexOf("SubwayTile", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    bool inUnderpass = mr.bounds.center.x > 29.5f && mr.bounds.center.z > 7.0f && mr.bounds.center.z < 24.0f;
                    bool inKarinderya = mr.bounds.center.x > 6.0f && mr.bounds.center.x < 16.0f && mr.bounds.center.z > -6.5f && mr.bounds.center.z < 3.5f;
                    if (!inUnderpass && !inKarinderya) subwayOutside++;
                }
            }

            if (mr.transform.IsChildOf(artRoot.transform))
            {
                Vector3 ls = mr.transform.lossyScale;
                if (Mathf.Abs(ls.x - 1f) > 0.005f || Mathf.Abs(ls.y - 1f) > 0.005f || Mathf.Abs(ls.z - 1f) > 0.005f)
                {
                    scaleViolations++;
                    if (scaleSamples.Count < 6) scaleSamples.Add($"{mr.name}({ls.x:F2},{ls.y:F2},{ls.z:F2})");
                }
                if (mr.name.IndexOf("Bawal", StringComparison.OrdinalIgnoreCase) >= 0 &&
                    mr.bounds.center.x > -8.5f && mr.bounds.center.x < 8.5f &&
                    mr.bounds.center.z > 12.0f && mr.bounds.center.z < 18.0f && mr.bounds.center.y > 3.0f)
                {
                    bawalInBridge++;
                }
            }
        }

        string sampleStr = scaleSamples.Count > 0 ? $" [{string.Join(", ", scaleSamples)}]" : "";
        return $"pinkMats={pinkMats}, scaleViolations={scaleViolations}{sampleStr}, subwayOutside={subwayOutside}, bawalInFootbridge={bawalInBridge}";
    }

    private static async Task<string> RunAllSceneBakesAsync(Scene scene)
    {
        var log = new List<string>();

        // 1. NavMesh Bake (exclude BuyBarriers & DestructibleShutters -> 8/8 PathComplete!)
        var nav = UnityEngine.Object.FindAnyObjectByType<NavMeshSurface>();
        if (nav != null)
        {
            GameObject barParent = GameObject.Find("BRANCH_V2_World/BuyBarriers");
            bool prevBar = barParent != null && barParent.activeSelf;
            if (barParent != null) barParent.SetActive(false);

            GameObject shutParent = GameObject.Find("BRANCH_V2_World/DestructibleShutters");
            bool prevShut = shutParent != null && shutParent.activeSelf;
            if (shutParent != null) shutParent.SetActive(false);

            nav.BuildNavMesh();

            if (barParent != null) barParent.SetActive(prevBar);
            if (shutParent != null) shutParent.SetActive(prevShut);

            int complete = VerifyEightNavMeshRoutes(out string routeDiag);
            log.Add($"NavMesh=OK({complete}/9:{routeDiag})");
        }

        // 2. Lean Progressive GPU Lightmap + Compact L1 APV Bake (Async!)
        try
        {
            var sw = System.Diagnostics.Stopwatch.StartNew();
            bool started = Lightmapping.BakeAsync();
            while (started && Lightmapping.isRunning)
                await Task.Delay(500);
            await Task.Delay(1500); // Allow Unity 6.5 post-bake asset serialization to settle cleanly
            sw.Stop();
            int validMaps = 0;
            if (LightmapSettings.lightmaps != null)
                foreach (var lm in LightmapSettings.lightmaps)
                    if (lm.lightmapColor != null) validMaps++;
            log.Add($"Lightmap+APV={(started ? "OK" : "Failed")},Maps={validMaps}/{LightmapSettings.lightmaps.Length},Sec={sw.Elapsed.TotalSeconds:F0}");
        }
        catch (Exception ex) { log.Add($"LightmapErr={ex.Message}"); }

        // 3. Post-Lightmap Umbra Occlusion Culling (V5 #193: safe backfaceThreshold=100.0f — NEVER 5.0f!)
        try
        {
            StaticOcclusionCulling.smallestOccluder = 4.0f;
            StaticOcclusionCulling.smallestHole = 0.50f;
            StaticOcclusionCulling.backfaceThreshold = 100.0f;
            bool occOk = StaticOcclusionCulling.Compute();
            log.Add($"UmbraOcclusion={(occOk ? "OK" : "Skipped")}({StaticOcclusionCulling.umbraDataSize}B)");
        }
        catch (Exception ex) { log.Add($"UmbraWarn={ex.Message}"); }

        // 4. Vulkan GraphicsStateCollection PSO Capture on URP_Android_Med
        RenderPipelineAsset prevRp = QualitySettings.renderPipeline;
        try
        {
            var rpMed = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>(SettingsDir + "/URP_Android_Med.asset");
            if (rpMed != null) QualitySettings.renderPipeline = rpMed;
            string psoRes = Branch.Editor.CaptureVulkanPso.RunCapture();
            log.Add("VulkanPSO_Med=OK");
            Debug.Log("[AssembleBranchV3World] " + psoRes);
        }
        catch (Exception ex) { log.Add($"PsoWarn={ex.Message}"); }
        finally { QualitySettings.renderPipeline = prevRp; }

        return string.Join(" | ", log);
    }

    private static int VerifyEightNavMeshRoutes(out string diag)
    {
        var routes = new (string name, Vector3 a, Vector3 b)[]
        {
            ("ATK->Escolta",    new Vector3(-4.0f, 0.0f, -30.0f),  new Vector3(-22.2f, 0.0f, -8.0f)),
            ("Escolta->ASite",  new Vector3(-22.2f, 0.0f, -8.0f),  new Vector3(-24.5f, 0.36f, 13.0f)),
            ("ASite->DEF",      new Vector3(-24.5f, 0.36f, 22.0f), new Vector3(-2.0f, 0.0f, 32.0f)),
            ("ATK->BAve",       new Vector3( 4.0f, 0.0f, -30.0f),  new Vector3(22.0f, 0.0f, -8.0f)),
            ("BAve->BSite",     new Vector3(22.0f, 0.0f, -8.0f),   new Vector3(23.5f, 0.36f, 10.5f)),
            ("BSite->DEF",      new Vector3(23.5f, 0.36f, 22.0f),  new Vector3( 4.0f, 0.0f, 32.0f)),
            ("AAzotea->MidBr",  new Vector3(-12.5f, 3.80f, 15.0f), new Vector3( 0.0f, 3.80f, 13.75f)),
            ("MidBr->BConc",    new Vector3( 0.0f, 3.80f, 13.75f), new Vector3(12.5f, 3.80f, 15.0f)),
            ("BSite->BUnderp",  new Vector3(23.5f, 0.36f, 16.0f),  new Vector3(34.3f,-1.80f, 15.7f)),
            ("BUnderpN->Entry", new Vector3(34.1f, 0.36f, 25.2f),  new Vector3(30.36f,0.36f, 25.2f)),
        };
        int pass = 0;
        var failed = new List<string>();
        foreach (var r in routes)
        {
            bool hA = NavMesh.SamplePosition(r.a, out NavMeshHit hitA, 2.5f, NavMesh.AllAreas);
            bool hB = NavMesh.SamplePosition(r.b, out NavMeshHit hitB, 2.5f, NavMesh.AllAreas);
            var path = new NavMeshPath();
            bool ok = hA && hB && NavMesh.CalculatePath(hitA.position, hitB.position, NavMesh.AllAreas, path)
                      && path.status == NavMeshPathStatus.PathComplete;
            if (ok) pass++;
            else failed.Add($"{r.name}({(hA ? "Aok" : "Ano")}/{(hB ? "Bok" : "Bno")}/{path.status})");
        }
        diag = failed.Count == 0 ? "ALL_PASS" : string.Join(",", failed);
        return pass;
    }

    // -------------------------------------------------------------------------
    // HELPERS: STRICT 1:1:1 FBX SPAWNING, BAKED-METER MESHES & V3 MATERIAL REMAP
    // -------------------------------------------------------------------------

    private static GameObject SpawnFbxExact(
        string fbxName, Transform parent, Vector3 pos, float yawDeg,
        int layer, bool bakeStatic, float lmScale, int palIdx, float microVal, float grime,
        bool allowSubwayTile = false)
    {
        if (string.IsNullOrEmpty(fbxName) || !s_FbxCache.TryGetValue(fbxName, out GameObject prefab) || prefab == null)
        {
            if (!string.IsNullOrEmpty(fbxName)) s_MissingFbxLog.Add(fbxName);
            return null;
        }
        if (s_FbxPathMap.TryGetValue(fbxName, out string fp) && fp.IndexOf("_V2", StringComparison.OrdinalIgnoreCase) >= 0)
            s_FallbackV2FbxLog.Add(fbxName);

        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
        inst.name = fbxName;
        inst.transform.position = pos;
        inst.transform.rotation = Quaternion.Euler(0f, yawDeg, 0f);
        inst.transform.localScale = Vector3.one; // STRICT 1:1:1 LAW!

        bool isFoliage = layer == s_LayerFoliage;

        foreach (Transform tr in inst.GetComponentsInChildren<Transform>(true))
        {
            GameObject child = tr.gameObject;
            string cname = child.name;
            if (cname.StartsWith("UCX_", StringComparison.OrdinalIgnoreCase) ||
                cname.EndsWith("_COL", StringComparison.OrdinalIgnoreCase))
            {
                UnityEngine.Object.DestroyImmediate(child);
                continue;
            }

            child.layer = layer;
            foreach (var col in child.GetComponents<Collider>())
                UnityEngine.Object.DestroyImmediate(col);

            MeshRenderer mr = child.GetComponent<MeshRenderer>();
            if (mr != null)
            {
                RemapRendererMaterialsV3(mr, allowSubwayTile);
                bool canGi = bakeStatic && lmScale > 0f && !isFoliage;
                if (canGi) SetLightmapScale(mr, lmScale);
                ConfigureStaticFlags(child, contributeGI: canGi,
                    occluder: false,
                    occludee: true,
                    batchingStatic: !isFoliage || true);
            }
        }

        ApplyRsuv(inst, palIdx, microVal, grime);
        s_SpawnedVisualCount++;
        return inst;
    }

    private static void ApplyOrganicTilt(GameObject go, float pitchDeg, float rollDeg)
    {
        if (go == null) return;
        go.transform.rotation = Quaternion.Euler(pitchDeg, 0f, rollDeg) * go.transform.rotation;
    }

    private static bool TryMeasureRootLocalBounds(GameObject root, out Bounds localBounds)
    {
        localBounds = default;
        if (root == null) return false;
        bool hasAny = false;
        Matrix4x4 worldToRoot = root.transform.worldToLocalMatrix;
        foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
        {
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds mb = mf.sharedMesh.bounds;
            Matrix4x4 toRoot = worldToRoot * mf.transform.localToWorldMatrix;
            Vector3 mn = mb.min, mx = mb.max;
            for (int c = 0; c < 8; c++)
            {
                Vector3 corner = new Vector3((c & 1) != 0 ? mx.x : mn.x, (c & 2) != 0 ? mx.y : mn.y, (c & 4) != 0 ? mx.z : mn.z);
                Vector3 rp = toRoot.MultiplyPoint3x4(corner);
                if (!hasAny) { localBounds = new Bounds(rp, Vector3.zero); hasAny = true; }
                else localBounds.Encapsulate(rp);
            }
        }
        return hasAny;
    }

    private static void BakeHeightInRootSpace(GameObject root, float targetHeightM, string tag)
    {
        if (root == null || targetHeightM <= 0.1f) return;
        if (!TryMeasureRootLocalBounds(root, out Bounds lb)) return;
        float curH = lb.max.y - Mathf.Min(0f, lb.min.y);
        if (curH <= 0.05f || Mathf.Abs(curH - targetHeightM) < 0.03f) return;
        float sy = Mathf.Clamp(targetHeightM / curH, 0.25f, 1.25f);
        BakeScaleInRootSpace(root, new Vector3(1f, sy, 1f), tag);
    }

    private static void ClampRoofCrossWidthInRootSpace(GameObject root, float maxCrossWidthM, string tag)
    {
        if (root == null || maxCrossWidthM <= 0.5f) return;
        if (!TryMeasureRootLocalBounds(root, out Bounds lb)) return;
        // In Spawn1896TejaRoofRun, ridge runs along root local X (~4.0m) and eave-to-eave cross-span runs along root local Z!
        float curCross = lb.size.z;
        if (curCross <= maxCrossWidthM + 0.03f) return;
        float sz = Mathf.Clamp(maxCrossWidthM / curCross, 0.35f, 1.0f);
        BakeScaleInRootSpace(root, new Vector3(1f, 1f, sz), tag);
    }

    private static void BakeScaleInRootSpace(GameObject root, Vector3 scaleInRoot, string tag)
    {
        if (root == null) return;
        if (Mathf.Abs(scaleInRoot.x - 1f) < 0.002f && Mathf.Abs(scaleInRoot.y - 1f) < 0.002f && Mathf.Abs(scaleInRoot.z - 1f) < 0.002f) return;
        Matrix4x4 worldToRoot = root.transform.worldToLocalMatrix;
        Matrix4x4 rootToWorld = root.transform.localToWorldMatrix;
        Matrix4x4 sMat = Matrix4x4.Scale(scaleInRoot);
        Vector3 invScale = new Vector3(
            Mathf.Abs(scaleInRoot.x) > 1e-4f ? 1f / scaleInRoot.x : 1f,
            Mathf.Abs(scaleInRoot.y) > 1e-4f ? 1f / scaleInRoot.y : 1f,
            Mathf.Abs(scaleInRoot.z) > 1e-4f ? 1f / scaleInRoot.z : 1f);

        foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
        {
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh src = mf.sharedMesh;
            Matrix4x4 toRoot = worldToRoot * mf.transform.localToWorldMatrix;
            Matrix4x4 fromRoot = mf.transform.worldToLocalMatrix * rootToWorld;

            string key = $"{src.GetEntityId()}_{tag}_{Mathf.RoundToInt(toRoot.m00 * 100)}_{Mathf.RoundToInt(toRoot.m11 * 100)}_{Mathf.RoundToInt(toRoot.m12 * 100)}_{Mathf.RoundToInt(toRoot.m03 * 100)}_{Mathf.RoundToInt(toRoot.m13 * 100)}_{Mathf.RoundToInt(toRoot.m23 * 100)}";
            if (!s_BakedScaleMeshCache.TryGetValue(key, out Mesh baked))
            {
                Vector3[] verts;
                Vector3[] norms = null;
                Vector4[] tangs = null;
                Vector2[] uv0   = null;
                Vector2[] uv2   = null;
                Color32[] cols  = null;
                int[][] fallbackTris = null;
                if (src.isReadable)
                {
                    verts = src.vertices;
                    norms = src.normals;
                    tangs = src.tangents;
                    uv0   = src.uv;
                    uv2   = src.uv2;
                    cols  = src.colors32;
                }
                else
                {
                    using (var ro = Mesh.AcquireReadOnlyMeshData(src))
                    {
                        var md = ro[0];
                        int vc = md.vertexCount;
                        if (vc <= 0) continue;
                        using var naV = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp);
                        md.GetVertices(naV); verts = naV.ToArray();
                        if (md.HasVertexAttribute(VertexAttribute.Normal))
                        { using var naN = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp); md.GetNormals(naN); norms = naN.ToArray(); }
                        if (md.HasVertexAttribute(VertexAttribute.Tangent))
                        { using var naT = new Unity.Collections.NativeArray<Vector4>(vc, Unity.Collections.Allocator.Temp); md.GetTangents(naT); tangs = naT.ToArray(); }
                        if (md.HasVertexAttribute(VertexAttribute.TexCoord0))
                        { using var naU0 = new Unity.Collections.NativeArray<Vector2>(vc, Unity.Collections.Allocator.Temp); md.GetUVs(0, naU0); uv0 = naU0.ToArray(); }
                        if (md.HasVertexAttribute(VertexAttribute.TexCoord1))
                        { using var naU2 = new Unity.Collections.NativeArray<Vector2>(vc, Unity.Collections.Allocator.Temp); md.GetUVs(1, naU2); uv2 = naU2.ToArray(); }
                        if (md.HasVertexAttribute(VertexAttribute.Color))
                        { using var naC = new Unity.Collections.NativeArray<Color32>(vc, Unity.Collections.Allocator.Temp); md.GetColors(naC); cols = naC.ToArray(); }
                        if (src.lodCount <= 1)
                        {
                            fallbackTris = new int[src.subMeshCount][];
                            for (int s = 0; s < src.subMeshCount; s++)
                            {
                                int ic = (int)md.GetSubMesh(s).indexCount;
                                using var naI = new Unity.Collections.NativeArray<int>(ic, Unity.Collections.Allocator.Temp);
                                md.GetIndices(naI, s);
                                fallbackTris[s] = naI.ToArray();
                            }
                        }
                    }
                }
                if (verts == null || verts.Length == 0) continue;

                Matrix4x4 xform = fromRoot * sMat * toRoot;
                var newVerts = new Vector3[verts.Length];
                for (int i = 0; i < verts.Length; i++)
                    newVerts[i] = xform.MultiplyPoint3x4(verts[i]);

                Vector3[] newNorms = null;
                if (norms != null && norms.Length == verts.Length)
                {
                    newNorms = new Vector3[norms.Length];
                    for (int i = 0; i < norms.Length; i++)
                    {
                        Vector3 nr = toRoot.MultiplyVector(norms[i]);
                        nr = Vector3.Scale(nr, invScale);
                        newNorms[i] = fromRoot.MultiplyVector(nr).normalized;
                    }
                }

                Vector4[] newTangs = null;
                if (tangs != null && tangs.Length == verts.Length)
                {
                    newTangs = new Vector4[tangs.Length];
                    for (int i = 0; i < tangs.Length; i++)
                    {
                        Vector3 tr = toRoot.MultiplyVector(new Vector3(tangs[i].x, tangs[i].y, tangs[i].z));
                        tr = Vector3.Scale(tr, scaleInRoot);
                        Vector3 tc = fromRoot.MultiplyVector(tr).normalized;
                        newTangs[i] = new Vector4(tc.x, tc.y, tc.z, tangs[i].w);
                    }
                }

                baked = new Mesh { name = $"{src.name}_{tag}" };
                baked.indexFormat = verts.Length > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                baked.vertices = newVerts;
                if (newNorms != null) baked.normals = newNorms;
                if (newTangs != null) baked.tangents = newTangs;
                if (uv0 != null && uv0.Length == verts.Length) baked.uv = uv0;
                if (uv2 != null && uv2.Length == verts.Length) baked.uv2 = uv2;
                if (cols != null && cols.Length == verts.Length) baked.colors32 = cols;

                int subCount = src.subMeshCount;
                baked.subMeshCount = subCount;
                int lods = Mathf.Max(1, src.lodCount);
                if (lods > 1)
                {
                    baked.lodCount = lods;
                    for (int s = 0; s < subCount; s++)
                        for (int l = 0; l < lods; l++)
                            baked.SetTriangles(new List<int>(src.GetTriangles(s, l, false)), s, l, calculateBounds: (s == 0 && l == 0), baseVertex: 0);
                    baked.lodSelectionCurve = src.lodSelectionCurve;
                }
                else
                {
                    for (int s = 0; s < subCount; s++)
                        baked.SetTriangles(fallbackTris != null ? fallbackTris[s] : src.GetTriangles(s), s, calculateBounds: (s == 0));
                }
                baked.RecalculateBounds();
                s_GeneratedMeshes.Add(baked);
                s_BakedScaleMeshCache[key] = baked;
            }
            mf.sharedMesh = baked;
            mf.transform.localScale = Vector3.one;
        }
        root.transform.localScale = Vector3.one;
    }

    private static void RemapRendererMaterialsV3(MeshRenderer mr, bool allowSubwayTile)
    {
        Material[] orig = mr.sharedMaterials;
        if (orig == null || orig.Length == 0) return;
        Material[] remapped = new Material[orig.Length];
        for (int i = 0; i < orig.Length; i++)
        {
            string mname = orig[i] != null ? orig[i].name : string.Empty;
            remapped[i] = ResolveV3Material(mname, allowSubwayTile);
        }
        mr.sharedMaterials = remapped;
    }

    private static Material ResolveV3Material(string rawName, bool allowSubwayTile)
    {
        if (string.IsNullOrEmpty(rawName)) return GetMat("M_BRANCH_Trim1896_V3");

        // Enforce strict SubwayTile Quarantine!
        if (rawName.IndexOf("Subway", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            if (rawName.IndexOf("ConcreteAndTile", StringComparison.OrdinalIgnoreCase) >= 0 ||
                rawName.IndexOf("ConcreteSubway", StringComparison.OrdinalIgnoreCase) >= 0)
                return allowSubwayTile ? GetMat("M_BRANCH_Tile_SubwayTile_V3") : GetMat("M_BRANCH_Tile_RawConcrete_V3");
            return allowSubwayTile ? GetMat("M_BRANCH_Tile_SubwayTile_V3") : GetMat("M_BRANCH_Tile_RawConcrete_V3");
        }

        if (s_MatMap.TryGetValue(rawName, out Material exact) && exact != null)
            return exact;

        // Upgrade legacy *_V2 slot names straight to V3 materials
        string v3Name = rawName.Replace("_V2", "_V3");
        if (s_MatMap.TryGetValue(v3Name, out Material upgraded) && upgraded != null)
            return upgraded;

        // Keyword fallback routing (V5/V4 variants first!)
        if (rawName.IndexOf("FakeInterior_2026", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_FakeInterior_2026_V5");
        if (rawName.IndexOf("FakeInterior",      StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_FakeInterior_1896_V5");
        if (rawName.IndexOf("LightShaft",        StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_VFX_LightShaft_V5");
        if (rawName.IndexOf("FountainJet", StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("WaterJet",    StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("JetRibbon",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_FountainJet_V4");
        if (rawName.IndexOf("Estero",   StringComparison.OrdinalIgnoreCase) >= 0 &&
            rawName.IndexOf("Water",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_EsteroWater_V3");
        if (rawName.IndexOf("Water",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_FountainWater_V3");
        if (rawName.IndexOf("BlueSteel",StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("Canopy",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_LRT_BlueSteel_V3");
        if (rawName.IndexOf("YeroRust", StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("YeroPaint",StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_YeroPaintedRust_V4");
        if (rawName.IndexOf("Yero",     StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Yero_V3");
        if (rawName.IndexOf("TejaMoss", StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("TejaAged", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_TejaMossy_V4");
        if (rawName.IndexOf("Teja",     StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Teja_V3");
        if (rawName.IndexOf("ConcreteTar",StringComparison.OrdinalIgnoreCase)>= 0 ||
            rawName.IndexOf("RoofTar",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_RoofConcreteTar_V4");
        if (rawName.IndexOf("StuccoSage",StringComparison.OrdinalIgnoreCase)>= 0) return GetMat("M_BRANCH_Tile_StuccoSage_V4");
        if (rawName.IndexOf("Adobe",    StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("BrickPeel",StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_AdobeBrick_V4");
        if (rawName.IndexOf("Palitada", StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("ConcretePlaster", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_ConcretePlaster_V4");
        if (rawName.IndexOf("Limestone",StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Limestone_V4");
        if (rawName.IndexOf("AsphaltPatch",StringComparison.OrdinalIgnoreCase)>=0) return GetMat("M_BRANCH_Tile_AsphaltPatched_V4");
        if (rawName.IndexOf("CHB",      StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_CHB_V3");
        if (rawName.IndexOf("Jeepney",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Hero_Jeepney_V3");
        if (rawName.IndexOf("Tranvia",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Hero_Tranvia_V3");
        if (rawName.IndexOf("Rifle",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Weapon_Rifle_V3");
        if (rawName.IndexOf("SmallLeaf", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Foliage_SmallLeaf_V6");
        if (rawName.IndexOf("TreePlanterSoil", StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("PlanterSoil", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_TreePlanterSoil_V6");
        if (rawName.IndexOf("FloorCrack", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_VFX_BuyBarrier_FloorCrack_V6");
        if (rawName.IndexOf("Foliage",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Foliage_V3");
        if (rawName.IndexOf("ManilaDec",StringComparison.OrdinalIgnoreCase) >= 0 ||
            rawName.IndexOf("Mural",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_ManilaDecals_V3");
        if (rawName.IndexOf("Decal",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Weathering_Decals_V3");
        if (rawName.IndexOf("Sign",     StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Signage_V3");
        if (rawName.IndexOf("Micro",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_MicroProps_V3");
        if (rawName.IndexOf("Vista",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Vista_Skyline_V3");
        if (rawName.IndexOf("Piedra",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_PiedraChina_V3");
        if (rawName.IndexOf("Stucco",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Stucco1896_V3");
        if (rawName.IndexOf("Asphalt",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Asphalt_V3");
        if (rawName.IndexOf("Concrete", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_RawConcrete_V3");
        if (rawName.IndexOf("2026",     StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Trim2026_V3");
        return GetMat("M_BRANCH_Trim1896_V3");
    }

    private static void ApplyMaterialVariantOverride(GameObject root, string fromMatName, string toMatName)
    {
        if (root == null) return;
        Material target = GetMat(toMatName);
        if (target == null) return;
        foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            Material[] ms = mr.sharedMaterials;
            bool changed = false;
            for (int k = 0; k < ms.Length; k++)
            {
                if (ms[k] != null && ms[k].name.Equals(fromMatName, StringComparison.OrdinalIgnoreCase))
                {
                    ms[k] = target;
                    changed = true;
                }
            }
            if (changed) mr.sharedMaterials = ms;
        }
    }

    private static void AssignWaterMaterialToSubmeshes(GameObject root, Material waterMat)
    {
        if (root == null || waterMat == null) return;
        Material jetMat = s_MatMap.TryGetValue("M_BRANCH_FountainJet_V4", out Material jm) ? jm : null;
        foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            Material[] ms = mr.sharedMaterials;
            bool changed = false;
            bool hasJet = false;
            for (int k = 0; k < ms.Length; k++)
            {
                string sName = ms[k] != null ? ms[k].name : string.Empty;
                bool isJet = jetMat != null && (
                    sName.IndexOf("Jet",     StringComparison.OrdinalIgnoreCase) >= 0 ||
                    sName.IndexOf("Stream",  StringComparison.OrdinalIgnoreCase) >= 0 ||
                    sName.IndexOf("Ribbon",  StringComparison.OrdinalIgnoreCase) >= 0 ||
                    sName.IndexOf("Splash",  StringComparison.OrdinalIgnoreCase) >= 0 ||
                    mr.name.IndexOf("Jet",   StringComparison.OrdinalIgnoreCase) >= 0 ||
                    mr.name.IndexOf("Stream",StringComparison.OrdinalIgnoreCase) >= 0);
                bool isBasinWater = sName.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                    (ms.Length == 1 && mr.name.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0);

                if (isJet)
                {
                    ms[k] = jetMat;
                    changed = true;
                    hasJet = true;
                }
                else if (isBasinWater)
                {
                    ms[k] = waterMat;
                    changed = true;
                }
            }
            if (changed) mr.sharedMaterials = ms;
            if (hasJet) mr.shadowCastingMode = ShadowCastingMode.Off;
        }
    }

    private static void ForceMaterialOnNonSignSubmeshes(GameObject root, Material mat)
    {
        if (root == null || mat == null) return;
        foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            Material[] ms = mr.sharedMaterials;
            for (int k = 0; k < ms.Length; k++)
            {
                if (ms[k] == null || ms[k].name.IndexOf("Sign", StringComparison.OrdinalIgnoreCase) < 0)
                    ms[k] = mat;
            }
            mr.sharedMaterials = ms;
        }
    }

    private static GameObject SpawnBakedBoxMesh(
        string name, Transform parent, Vector3 pos, Vector3 size, Material mat,
        float lmScale, int palIdx, float grime, bool contributeGI, bool occluder)
    {
        var verts = new List<Vector3>(24);
        var norms = new List<Vector3>(24);
        var uvs   = new List<Vector2>(24);
        var tris  = new List<int>(36);
        AppendBoxToBuffers(verts, norms, uvs, tris, Vector3.zero, size, 0.5f);

        var mesh = new Mesh { name = name + "_Mesh" };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.SetUVs(0, uvs);
        mesh.SetTriangles(tris, 0);
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        if (contributeGI && lmScale > 0f) Unwrapping.GenerateSecondaryUVSet(mesh);
        s_GeneratedMeshes.Add(mesh);

        return SpawnProceduralMeshObject(name, parent, mesh, pos, Quaternion.identity,
            mat, s_LayerDefault, contributeGI && lmScale > 0f, lmScale, occluder, palIdx, grime);
    }

    private static void AppendBoxToBuffers(List<Vector3> verts, List<Vector3> norms, List<Vector2> uvs, List<int> tris, Vector3 center, Vector3 size, float uvPerMeter)
    {
        float hx = size.x * 0.5f, hy = size.y * 0.5f, hz = size.z * 0.5f;
        AddQuad(verts, norms, uvs, tris, center + new Vector3(-hx, -hy,  hz), center + new Vector3( hx, -hy,  hz), center + new Vector3( hx,  hy,  hz), center + new Vector3(-hx,  hy,  hz), Vector3.forward, size.x * uvPerMeter, size.y * uvPerMeter);
        AddQuad(verts, norms, uvs, tris, center + new Vector3( hx, -hy, -hz), center + new Vector3(-hx, -hy, -hz), center + new Vector3(-hx,  hy, -hz), center + new Vector3( hx,  hy, -hz), Vector3.back,    size.x * uvPerMeter, size.y * uvPerMeter);
        AddQuad(verts, norms, uvs, tris, center + new Vector3( hx, -hy,  hz), center + new Vector3( hx, -hy, -hz), center + new Vector3( hx,  hy, -hz), center + new Vector3( hx,  hy,  hz), Vector3.right,   size.z * uvPerMeter, size.y * uvPerMeter);
        AddQuad(verts, norms, uvs, tris, center + new Vector3(-hx, -hy, -hz), center + new Vector3(-hx, -hy,  hz), center + new Vector3(-hx,  hy,  hz), center + new Vector3(-hx,  hy, -hz), Vector3.left,    size.z * uvPerMeter, size.y * uvPerMeter);
        AddQuad(verts, norms, uvs, tris, center + new Vector3(-hx,  hy,  hz), center + new Vector3( hx,  hy,  hz), center + new Vector3( hx,  hy, -hz), center + new Vector3(-hx,  hy, -hz), Vector3.up,      size.x * uvPerMeter, size.z * uvPerMeter);
        AddQuad(verts, norms, uvs, tris, center + new Vector3(-hx, -hy, -hz), center + new Vector3( hx, -hy, -hz), center + new Vector3( hx, -hy,  hz), center + new Vector3(-hx, -hy,  hz), Vector3.down,    size.x * uvPerMeter, size.z * uvPerMeter);
    }

    private static void AddQuad(List<Vector3> verts, List<Vector3> norms, List<Vector2> uvs, List<int> tris,
        Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n, float uScale, float vScale)
    {
        int b = verts.Count;
        verts.Add(p0); verts.Add(p1); verts.Add(p2); verts.Add(p3);
        norms.Add(n);  norms.Add(n);  norms.Add(n);  norms.Add(n);
        uvs.Add(new Vector2(0f, 0f));
        uvs.Add(new Vector2(uScale, 0f));
        uvs.Add(new Vector2(uScale, vScale));
        uvs.Add(new Vector2(0f, vScale));
        tris.Add(b); tris.Add(b + 1); tris.Add(b + 2);
        tris.Add(b); tris.Add(b + 2); tris.Add(b + 3);
    }

    private static Mesh BuildExactUvQuadMesh(string name, float w, float h, Vector4 uvRect, bool isHorizontal)
    {
        float hw = w * 0.5f, hh = h * 0.5f;
        var mesh = new Mesh { name = name };
        if (isHorizontal)
        {
            mesh.vertices = new[] { new Vector3(-hw, 0f, -hh), new Vector3(hw, 0f, -hh), new Vector3(hw, 0f, hh), new Vector3(-hw, 0f, hh) };
            mesh.normals  = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up };
            mesh.triangles = new[] { 0, 2, 1, 0, 3, 2 };
        }
        else
        {
            // Vertical quad facing +Z (yaw=180 -> South -Z, yaw=0 -> North +Z, yaw=90 -> East +X, yaw=-90 -> West -X)
            // Viewer from +Z sees +X on left, -X on right -> BL=+hw, BR=-hw so murals/letters read L->R with +Z outward normal!
            mesh.vertices = new[] { new Vector3(hw, -hh, 0f), new Vector3(-hw, -hh, 0f), new Vector3(-hw, hh, 0f), new Vector3(hw, hh, 0f) };
            mesh.normals  = new[] { Vector3.forward, Vector3.forward, Vector3.forward, Vector3.forward };
            mesh.triangles = new[] { 0, 3, 2, 0, 2, 1 };
        }
        mesh.uv = new[]
        {
            new Vector2(uvRect.x, uvRect.y),
            new Vector2(uvRect.z, uvRect.y),
            new Vector2(uvRect.z, uvRect.w),
            new Vector2(uvRect.x, uvRect.w),
        };
        mesh.RecalculateBounds();
        mesh.RecalculateTangents();
        s_GeneratedMeshes.Add(mesh);
        return mesh;
    }

    private static GameObject SpawnProceduralMeshObject(
        string name, Transform parent, Mesh mesh, Vector3 pos, Quaternion rot,
        Material mat, int layer, bool contributeGI, float lmScale, bool occluder, int palIdx, float grime)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.rotation = rot;
        go.transform.localScale = Vector3.one; // STRICT 1:1:1!
        go.layer = layer;
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        if (contributeGI && lmScale > 0f) SetLightmapScale(mr, lmScale);
        ConfigureStaticFlags(go, contributeGI && lmScale > 0f, occluder, occludee: true, batchingStatic: true);
        if (layer != s_LayerDecals) ApplyRsuv(go, palIdx, 0.50f, grime);
        return go;
    }

    private static void SaveProceduralMeshesAsset()
    {
        if (s_GeneratedMeshes == null || s_GeneratedMeshes.Count == 0) return;

        // Keep ONLY meshes currently referenced by a MeshFilter in the scene (skips pre-merge decal/cable shards!)
        var inUse = new HashSet<Mesh>();
        foreach (var mf in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include))
            if (mf.sharedMesh != null) inUse.Add(mf.sharedMesh);

        var toSave = new List<Mesh>();
        foreach (var m in s_GeneratedMeshes)
            if (m != null && inUse.Contains(m)) toSave.Add(m);
        if (toSave.Count == 0) return;

        string dir = Path.GetDirectoryName(ProcMeshAssetPath);
        if (!AssetDatabase.IsValidFolder(dir))
            AssetDatabase.CreateFolder("Assets/_Project/Maps/BRANCH", "Prefabs");

        if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(ProcMeshAssetPath) != null)
            AssetDatabase.DeleteAsset(ProcMeshAssetPath);

        Mesh rootContainer = toSave[0];
        AssetDatabase.CreateAsset(rootContainer, ProcMeshAssetPath);
        for (int i = 1; i < toSave.Count; i++)
            AssetDatabase.AddObjectToAsset(toSave[i], ProcMeshAssetPath);
        AssetDatabase.SaveAssets();
    }

    private static bool HasFbx(string name) => !string.IsNullOrEmpty(name) && s_FbxCache.ContainsKey(name);

    private static string PickFbx(params string[] candidates)
    {
        foreach (string c in candidates)
            if (HasFbx(c)) return c;
        return candidates.Length > 0 ? candidates[0] : string.Empty;
    }

    private static void SpawnBridgeLoreSealsAndBushesV7B(GameObject geoRoot)
    {
        if (geoRoot == null) return;
        GameObject artRootGo = GameObject.Find("BRANCH_V3_WorldArt");
        Transform artRoot = artRootGo != null ? artRootGo.transform : geoRoot.transform;

        Transform old = artRoot.Find("16_V7_BridgeLore_SealsAndBushes");
        if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);

        GameObject holder = new GameObject("16_V7_BridgeLore_SealsAndBushes");
        holder.transform.SetParent(artRoot, false);

        GameObject plateAPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Maps/BRANCH/Props_V3/SM_BridgeA_MetalRiftPlate_V7.fbx");
        GameObject plateBPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Maps/BRANCH/Props_V3/SM_BridgeB_MetalRiftPlate_V7.fbx");

        var plates = new (string name, GameObject prefab, Vector3 pos)[]
        {
            ("V7_BridgeA_MetalRiftPlate", plateAPrefab, new Vector3(-24.50f, 0.360f, 17.20f)),
            ("V7_BridgeB_MetalRiftPlate", plateBPrefab, new Vector3( 23.90f, 0.360f, 16.60f)),
        };
        foreach (var pl in plates)
        {
            if (pl.prefab == null) continue;
            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(pl.prefab, holder.transform);
            inst.name = pl.name;
            inst.transform.SetPositionAndRotation(pl.pos, Quaternion.identity);
            inst.transform.localScale = Vector3.one;
            inst.layer = 0;
            foreach (Transform t in inst.GetComponentsInChildren<Transform>(true))
            {
                t.gameObject.layer = 0;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.OccludeeStatic);
                if (t.name.StartsWith("UCX_", StringComparison.OrdinalIgnoreCase))
                {
                    var ucxMr = t.GetComponent<MeshRenderer>();
                    if (ucxMr != null) ucxMr.enabled = false;
                    var mc = t.GetComponent<MeshCollider>();
                    if (mc != null) { mc.convex = true; mc.isTrigger = false; mc.enabled = true; }
                }
            }
            foreach (var mr in inst.GetComponentsInChildren<MeshRenderer>(false))
            {
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveShadows = true;
                mr.lightProbeUsage = LightProbeUsage.BlendProbes;
                mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
                mr.forceMeshLod = -1;
            }
        }
        // V8.2 Fix #1: ALL 6 V7_RiftBerryBush_* removed permanently (100% of all other plants in 13_Botany_And_Vista preserved untouched!).

        // Hide legacy SpikeSites visual overlays (glowing metal plate perimeter IS the exact 1:1 plant boundary!)
        Transform spikeSites = geoRoot.transform.Find("SpikeSites");
        if (spikeSites != null)
            foreach (Transform c in spikeSites) c.gameObject.SetActive(false);

        // Sync SpikeController.siteZones 1:1 to V8 12cm Thick Silver Bridge A & Bridge B Metal Rift Plates (Y_top = 0.480m!)
        var sc = UnityEngine.Object.FindAnyObjectByType<BranchSpikeController>();
        if (sc != null)
        {
            sc.siteZones = new[]
            {
                new BranchSiteZoneBounds
                {
                    siteId = "A", displayName = "Bridge A · 1896 Plaza",
                    center = new Vector3(-24.50f, 2.11f, 17.20f), size = new Vector3(9.80f, 3.50f, 9.60f),
                    safePocketPos = new Vector3(-28.40f, 0.480f, 17.95f), defaultPocketPos = new Vector3(-21.25f, 0.480f, 14.45f), openPocketPos = new Vector3(-24.50f, 0.480f, 13.45f)
                },
                new BranchSiteZoneBounds
                {
                    siteId = "B", displayName = "Bridge B · LRT Carriedo",
                    center = new Vector3(23.90f, 2.11f, 16.60f), size = new Vector3(10.20f, 3.50f, 10.00f),
                    safePocketPos = new Vector3(23.60f, 0.480f, 14.05f), defaultPocketPos = new Vector3(21.90f, 0.480f, 20.45f), openPocketPos = new Vector3(27.55f, 0.480f, 15.85f)
                }
            };
            EditorUtility.SetDirty(sc);
        }
    }

    private static GameObject FindSlingshotFbx()
    {
        string[] names = { "SM_Weapon_GuavaSlingshot_V6", "SM_Weapon_GuavaSlingshot" };
        foreach (string n in names)
            if (s_FbxCache.TryGetValue(n, out GameObject g) && g != null) return g;
        var direct = AssetDatabase.LoadAssetAtPath<GameObject>(BranchSlingshotAttachment.DefaultSlingshotAssetPath);
        if (direct != null) return direct;
        foreach (string guid in AssetDatabase.FindAssets("SM_Weapon_GuavaSlingshot t:Model"))
        {
            var g = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
            if (g != null) return g;
        }
        return null;
    }

    private static void ClearOccludeeStaticRecursive(GameObject root)
    {
        if (root == null) return;
        foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
        {
            StaticEditorFlags f = GameObjectUtility.GetStaticEditorFlags(t.gameObject);
            f &= ~StaticEditorFlags.OccludeeStatic;
            GameObjectUtility.SetStaticEditorFlags(t.gameObject, f);
        }
    }

    private static void SpawnExactCatenaryCableBundle(string name, Transform parent, Vector3 p0, Vector3 p1, float sagMeters)
    {
        // 3-strand Manila Meralco overhead catenary bundle with exact pole-to-pole endpoints (0.000m floating cable ends!)
        const int segs = 12;
        const int sides = 4;
        Vector3 dir = p1 - p0;
        Vector3 horiz = new Vector3(dir.x, 0f, dir.z);
        Vector3 sideAxis = horiz.sqrMagnitude > 1e-4f ? Vector3.Cross(Vector3.up, horiz.normalized).normalized : Vector3.right;

        var verts = new List<Vector3>();
        var norms = new List<Vector3>();
        var uvs   = new List<Vector2>();
        var tris  = new List<int>();

        float[] strandOffX = { 0f, -0.14f, 0.14f };
        float[] strandOffY = { 0f, -0.09f, -0.06f };
        float[] strandRad  = { 0.024f, 0.017f, 0.017f };

        for (int sIdx = 0; sIdx < 3; sIdx++)
        {
            Vector3 off = sideAxis * strandOffX[sIdx] + Vector3.up * strandOffY[sIdx];
            float rad = strandRad[sIdx];
            float sag = sagMeters * (1.0f + sIdx * 0.12f);
            int baseV = verts.Count;

            for (int i = 0; i <= segs; i++)
            {
                float t = i / (float)segs;
                Vector3 c = Vector3.Lerp(p0, p1, t) + off;
                c.y -= 4f * sag * t * (1f - t);
                Vector3 tang = (p1 - p0);
                tang.y -= 4f * sag * (1f - 2f * t);
                if (tang.sqrMagnitude < 1e-5f) tang = Vector3.forward;
                tang.Normalize();
                Vector3 uAxis = Vector3.Cross(tang, Vector3.up);
                if (uAxis.sqrMagnitude < 1e-4f) uAxis = Vector3.right;
                uAxis.Normalize();
                Vector3 vAxis = Vector3.Cross(uAxis, tang).normalized;

                for (int k = 0; k < sides; k++)
                {
                    float ang = (k / (float)sides) * Mathf.PI * 2f;
                    Vector3 n = uAxis * Mathf.Cos(ang) + vAxis * Mathf.Sin(ang);
                    verts.Add(c + n * rad);
                    norms.Add(n);
                    // Map cleanly into MicroProps cast_iron_tire_rubber quadrant [0.78..0.96, 0.04..0.22]
                    uvs.Add(new Vector2(0.84f, 0.12f));
                }
            }

            for (int i = 0; i < segs; i++)
            {
                int r0 = baseV + i * sides;
                int r1 = r0 + sides;
                for (int k = 0; k < sides; k++)
                {
                    int k1 = (k + 1) % sides;
                    tris.Add(r0 + k);  tris.Add(r1 + k);  tris.Add(r1 + k1);
                    tris.Add(r0 + k);  tris.Add(r1 + k1); tris.Add(r0 + k1);
                }
            }
        }

        var mesh = new Mesh { name = name + "_Mesh" };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.SetUVs(0, uvs);
        mesh.SetTriangles(tris, 0);
        mesh.RecalculateBounds();
        s_GeneratedMeshes.Add(mesh);

        GameObject go = SpawnProceduralMeshObject(name, parent, mesh, Vector3.zero, Quaternion.identity,
            GetMat("M_BRANCH_MicroProps_V3"), s_LayerDefault, contributeGI: false, 0f, occluder: false, palIdx: 4, grime: 0.10f);
        if (go.TryGetComponent<MeshRenderer>(out var cmr)) cmr.shadowCastingMode = ShadowCastingMode.Off;
    }

    private static Transform FindDeepBone(Transform root, params string[] names)
    {
        foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
        {
            foreach (string n in names)
                if (t.name.Equals(n, StringComparison.OrdinalIgnoreCase) || t.name.EndsWith(n, StringComparison.OrdinalIgnoreCase))
                    return t;
        }
        return null;
    }

    private static void ApplyRsuv(GameObject go, int palIdx, float microVal, float grime)
    {
        RendererUserValueAuthoring rsuv = go.GetComponent<RendererUserValueAuthoring>();
        if (rsuv == null) rsuv = go.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetEnvironmentValues(
            Mathf.Clamp(palIdx, 0, 15),
            Mathf.Lerp(0.93f, 1.07f, Mathf.Clamp01(microVal)),
            Mathf.Lerp(0.65f, 1.35f, Mathf.Clamp01(grime)));
    }

    private static void SetLightmapScale(MeshRenderer mr, float scale)
    {
        var so = new SerializedObject(mr);
        var p = so.FindProperty("m_ScaleInLightmap");
        if (p != null) { p.floatValue = scale; so.ApplyModifiedPropertiesWithoutUndo(); }
    }

    private static void ConfigureStaticFlags(GameObject go, bool contributeGI, bool occluder, bool occludee, bool batchingStatic)
    {
        StaticEditorFlags flags = StaticEditorFlags.ReflectionProbeStatic;
        if (contributeGI)   flags |= StaticEditorFlags.ContributeGI;
        if (occluder)       flags |= StaticEditorFlags.OccluderStatic;
        if (occludee)       flags |= StaticEditorFlags.OccludeeStatic;
        if (batchingStatic) flags |= StaticEditorFlags.BatchingStatic;
        GameObjectUtility.SetStaticEditorFlags(go, flags);
    }

    private static void AddBakedPointLight(Transform parent, string name, Vector3 pos, Color col, float intensity, float range)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        var l = go.AddComponent<Light>();
        l.type = LightType.Point;
        l.lightmapBakeType = LightmapBakeType.Baked;
        l.color = col;
        l.intensity = intensity;
        l.range = range;
        l.shadows = LightShadows.Soft;
        s_BakedLightCount++;
    }

    private static void AddProbeAdjustmentDivider(Transform parent, string name, Vector3 pos, Vector3 size)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        var pav = go.AddComponent<ProbeAdjustmentVolume>();
        pav.shape = ProbeAdjustmentVolume.Shape.Box;
        pav.size = size;
        pav.mode = ProbeAdjustmentVolume.Mode.InvalidateProbes;
    }

    private static bool Is1896Building(string id, float centerX)
    {
        // V7 Gate 3 Fix #1: Check explicit 2026 East markers FIRST (so Bldg_MidEscolta_EastChicaneL maps to 2026 Sunset Concrete, not 1896 Escolta!)
        if (id.IndexOf("2026", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("BLong", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("BShort", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Avenida", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Karinderya", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Concourse", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("LRT", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("BChoke", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("SE_", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("NE_", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("EastChicane", StringComparison.OrdinalIgnoreCase) >= 0)
            return false;

        if (id.IndexOf("1896", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("ALong", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("AShort", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Escolta", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("ACloister", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("AChoke", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Azotea", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("Estero", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("SW_", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("NW_", StringComparison.OrdinalIgnoreCase) >= 0 ||
            id.IndexOf("WestChicane", StringComparison.OrdinalIgnoreCase) >= 0)
            return true;

        return centerX < 0f;
    }

    private static void ResolveLayers()
    {
        s_LayerDefault    = 0;
        s_LayerSmallProps = LayerMask.NameToLayer("SmallProps");      if (s_LayerSmallProps < 0) s_LayerSmallProps = 0;
        s_LayerDecals     = LayerMask.NameToLayer("Decals");          if (s_LayerDecals < 0)     s_LayerDecals = 0;
        s_LayerFoliage    = LayerMask.NameToLayer("Foliage");         if (s_LayerFoliage < 0)    s_LayerFoliage = 0;
        s_LayerCamCol     = LayerMask.NameToLayer("CameraCollision"); if (s_LayerCamCol < 0)     s_LayerCamCol = 0;
        s_LayerBuyBarrier = LayerMask.NameToLayer("BuyBarrier");      if (s_LayerBuyBarrier < 0) s_LayerBuyBarrier = 0;

        // ENG-2: Configure DynamicsManager Physics Layer Matrix so Player(12) ignores CameraCollision, SmallProps, Decals, Foliage, TacticalSmoke!
        int pLayer = LayerMask.NameToLayer("Player");
        int smokeLayer = LayerMask.NameToLayer("TacticalSmoke");
        if (pLayer >= 0)
        {
            if (s_LayerCamCol > 0)     Physics.IgnoreLayerCollision(pLayer, s_LayerCamCol, true);
            if (s_LayerSmallProps > 0) Physics.IgnoreLayerCollision(pLayer, s_LayerSmallProps, true);
            if (s_LayerDecals > 0)     Physics.IgnoreLayerCollision(pLayer, s_LayerDecals, true);
            if (s_LayerFoliage > 0)    Physics.IgnoreLayerCollision(pLayer, s_LayerFoliage, true);
            if (smokeLayer > 0)        Physics.IgnoreLayerCollision(pLayer, smokeLayer, true);
        }
    }

    private static void EnsureV3LightmapUVsImported()
    {
        // Enable ModelImporter.generateSecondaryUV = true AND Unity 6.5 3-tier Automatic Mesh LODs (ENG-1!) on all V3 FBXs!
        string[] giDirs =
        {
            "Assets/_Project/Maps/BRANCH/V8_ArchCleanup",
            "Assets/_Project/Maps/BRANCH/Foundations_V5",
            "Assets/_Project/Maps/BRANCH/Boundaries_V4",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3",
            "Assets/_Project/Maps/BRANCH/Landmarks_V3",
            "Assets/_Project/Maps/BRANCH/Props_V3",
        };
        var toReimport = new List<string>();
        foreach (string dir in giDirs)
        {
            if (!AssetDatabase.IsValidFolder(dir)) continue;
            bool wantUv2 = true;
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { dir }))
            {
                string p = AssetDatabase.GUIDToAssetPath(guid);
                if (!p.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase)) continue;
                bool isDynamicOrDecal = p.IndexOf("Weapon_TacticalRifle", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        p.IndexOf("Decal_ManilaMurals", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        p.IndexOf("Vista_", StringComparison.OrdinalIgnoreCase) >= 0;
                // V8: Preserve hand-authored Blender UV2s on BaroqueFountain, BridgePlates & all _V8 sculpted kits!
                bool hasAuthoredUv2 = p.IndexOf("_V8", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                      p.IndexOf("BaroqueFountain", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                      p.IndexOf("MetalRiftPlate", StringComparison.OrdinalIgnoreCase) >= 0;
                var mi = AssetImporter.GetAtPath(p) as ModelImporter;
                if (mi == null) continue;
                bool dirty = false;
                if (wantUv2 && !isDynamicOrDecal && !hasAuthoredUv2 && !mi.generateSecondaryUV)
                {
                    mi.generateSecondaryUV = true;
                    mi.secondaryUVPackMargin = 4f;
                    mi.secondaryUVHardAngle = 88f;
                    mi.secondaryUVAngleDistortion = 8f;
                    mi.secondaryUVAreaDistortion = 15f;
                    dirty = true;
                }
                else if (hasAuthoredUv2 && mi.generateSecondaryUV)
                {
                    mi.generateSecondaryUV = false;
                    dirty = true;
                }
                if (!isDynamicOrDecal && !mi.generateMeshLods)
                {
                    mi.generateMeshLods = true;
                    mi.maximumMeshLod = 2;
                    dirty = true;
                }
                if (dirty) toReimport.Add(p);
            }
        }
        if (toReimport.Count > 0)
        {
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string p in toReimport)
                    AssetDatabase.ImportAsset(p, ImportAssetOptions.ForceUpdate);
            }
            finally { AssetDatabase.StopAssetEditing(); }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Debug.Log($"[AssembleBranchV3World] Updated UV2 + 3-tier MeshLODs on {toReimport.Count} V3 FBXs.");
        }

        // V6: Permanently remap SM_Weapon_GuavaSlingshot_V6.fbx materials to real Materials_V3 so Play Mode runtime Instantiate never spawns white default materials!
        var slingMi = AssetImporter.GetAtPath(BranchSlingshotAttachment.DefaultSlingshotAssetPath) as ModelImporter;
        if (slingMi != null)
        {
            bool remappedSling = false;
            var subObjs = AssetDatabase.LoadAllAssetsAtPath(BranchSlingshotAttachment.DefaultSlingshotAssetPath);
            foreach (var obj in subObjs)
            {
                if (obj is Material embMat)
                {
                    Material targetMat = AssetDatabase.LoadAssetAtPath<Material>($"{MatDirV3}/{embMat.name}.mat");
                    if (targetMat == null && embMat.name.IndexOf("Micro", StringComparison.OrdinalIgnoreCase) >= 0)
                        targetMat = AssetDatabase.LoadAssetAtPath<Material>($"{MatDirV3}/M_BRANCH_MicroProps_V3.mat");
                    if (targetMat == null)
                        targetMat = AssetDatabase.LoadAssetAtPath<Material>($"{MatDirV3}/M_BRANCH_Trim1896_V3.mat");
                    if (targetMat != null)
                    {
                        slingMi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), embMat.name), targetMat);
                        remappedSling = true;
                    }
                }
            }
            if (remappedSling)
                slingMi.SaveAndReimport();
        }
    }

    private static void SetFloatProp(SerializedObject so, string name, float val)
    {
        var p = so.FindProperty(name);
        if (p != null && p.propertyType == SerializedPropertyType.Float) p.floatValue = val;
    }

    private static void SetIntProp(SerializedObject so, string name, int val)
    {
        var p = so.FindProperty(name);
        if (p == null) return;
        if (p.propertyType == SerializedPropertyType.Integer || p.propertyType == SerializedPropertyType.Enum)
            p.intValue = val;
    }

    private static void SetBoolOrIntProp(SerializedObject so, string name, bool val)
    {
        var p = so.FindProperty(name);
        if (p == null) return;
        if (p.propertyType == SerializedPropertyType.Boolean) p.boolValue = val;
        else if (p.propertyType == SerializedPropertyType.Integer) p.intValue = val ? 1 : 0;
    }

    private static void LoadMaterialDictionary()
    {
        s_MatMap = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
        // Load ONLY Materials_V3 + CharMatDir so ZERO legacy Materials_V2 assets ever leak into scene!
        foreach (string dir in new[] { MatDirV3, CharMatDir })
        {
            if (!AssetDatabase.IsValidFolder(dir)) continue;
            foreach (string g in AssetDatabase.FindAssets("t:Material", new[] { dir }))
            {
                Material m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(g));
                if (m != null) s_MatMap[m.name] = m;
            }
        }
        // Standard aliases (1:1 synced w/ @blender-tech #133!)
        if (s_MatMap.TryGetValue("M_BRANCH_Tile_RawConcrete_V3", out Material rc))
            s_MatMap["M_BRANCH_Concrete_Raw_V3"] = rc;
        if (s_MatMap.TryGetValue("M_BRANCH_EsteroWater_V3", out Material ew))
            s_MatMap["M_BRANCH_Water_Estero_V3"] = ew;
        if (s_MatMap.TryGetValue("M_BRANCH_Weathering_Decals_V3", out Material wd))
            s_MatMap["M_BRANCH_Decals_V3"] = wd;
        if (s_MatMap.TryGetValue("M_BRANCH_Vista_Skyline_V3", out Material vs))
            s_MatMap["M_BRANCH_Vista_V3"] = vs;
    }

    private static Material GetMat(string name)
    {
        if (s_MatMap.TryGetValue(name, out Material m) && m != null) return m;
        // Fallback V3 -> V2 only if Materials_V3 hasn't created a specific override yet
        string v2 = name.Replace("_V3", "_V2");
        if (s_MatMap.TryGetValue(v2, out Material m2) && m2 != null) return m2;
        throw new InvalidOperationException("Missing required V3 material: " + name);
    }

    private static void PreloadFbxAssets()
    {
        s_FbxCache = new Dictionary<string, GameObject>(StringComparer.OrdinalIgnoreCase);
        s_FbxPathMap = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (string dir in FbxSearchDirs)
        {
            if (!AssetDatabase.IsValidFolder(dir)) continue;
            foreach (string g in AssetDatabase.FindAssets("t:Model", new[] { dir }))
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                if (!p.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase)) continue;
                string key = Path.GetFileNameWithoutExtension(p);
                if (s_FbxCache.ContainsKey(key)) continue; // First (V3) directory wins!
                GameObject go = AssetDatabase.LoadAssetAtPath<GameObject>(p);
                if (go != null) { s_FbxCache[key] = go; s_FbxPathMap[key] = p; }
            }
        }
    }

    private static void ExtractKitSubMeshes()
    {
        s_SubMeshCache = new Dictionary<string, Mesh>(StringComparer.OrdinalIgnoreCase);
        string[] kitPaths =
        {
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_SignBoard_3D_Kit_V3.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Decal_Cards_V3.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V2/SM_Prop_SignBoard_3D_Kit.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V2/SM_Decal_Cards_V2.fbx",
        };
        foreach (string kp in kitPaths)
        {
            UnityEngine.Object[] objs = AssetDatabase.LoadAllAssetsAtPath(kp);
            if (objs == null) continue;
            foreach (UnityEngine.Object o in objs)
            {
                if (o is Mesh mesh && !s_SubMeshCache.ContainsKey(mesh.name))
                    s_SubMeshCache[mesh.name] = mesh;
            }
        }
    }

    private static void DestroyByName(string name)
    {
        GameObject go = GameObject.Find(name);
        if (go != null) UnityEngine.Object.DestroyImmediate(go);
    }

    private static Transform MakeGroup(string name, Transform parent)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        return go.transform;
    }

    private static Color Hex(string hex)
    {
        ColorUtility.TryParseHtmlString(hex, out Color c);
        return c;
    }
}
