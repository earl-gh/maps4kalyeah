// Run via:
//   unity command script run --file AgentScripts/AssembleBranchV2World.cs --entry BranchV2WorldAssembler.AssembleAndBake --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 600
// Outside Assets/ -> zero domain reloads when iterating!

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

public static class BranchV2WorldAssembler
{
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string SpecJsonPath = "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec_v2.json";
    private const string MatDirV2 = "Assets/_Project/Maps/BRANCH/Materials_V2";
    private const string TexDirV2 = "Assets/_Project/Maps/BRANCH/Textures_V2";
    private const string KitDir = "Assets/_Project/Maps/BRANCH/ModularKit_V2";
    private const string LandmarkDir = "Assets/_Project/Maps/BRANCH/Landmarks_V2";
    private const string PropsDir = "Assets/_Project/Maps/BRANCH/Props_V2";
    private const string FoliageDir = "Assets/_Project/Maps/BRANCH/FoliageVista_V2";
    private const string SettingsDir = "Assets/_Project/Settings";
    private const string CharMatDir = "Assets/_Project/Characters/Materials";
    private const string CharAnimatorsDir = "Assets/_Project/Characters/Animators";

    private static Dictionary<string, Material> s_MatMap;
    private static Dictionary<string, GameObject> s_FbxCache;
    private static Dictionary<string, Mesh> s_SubMeshCache;

    private static int s_LayerDefault;
    private static int s_LayerSmallProps;
    private static int s_LayerDecals;
    private static int s_LayerFoliage;
    private static int s_LayerCamCol;
    private static int s_LayerBuyBarrier;

    private static int s_SpawnedVisualCount;
    private static int s_DecalCount;
    private static int s_SignCount;
    private static int s_BakedLightCount;
    private static System.Random s_Rng;

    // -------------------------------------------------------------------------
    // ENTRY POINTS
    // -------------------------------------------------------------------------

    public static Task<string> AssembleOnly()
    {
        return AssembleInternalAsync(runBakes: false);
    }

    public static Task<string> AssembleAndBake()
    {
        return AssembleInternalAsync(runBakes: true);
    }

    private static async Task<string> AssembleInternalAsync(bool runBakes)
    {
        s_Rng = new System.Random(18962026);
        s_SpawnedVisualCount = 0;
        s_DecalCount = 0;
        s_SignCount = 0;
        s_BakedLightCount = 0;

        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        if (!scene.IsValid())
            throw new InvalidOperationException("Failed to open " + ScenePath);

        ResolveLayers();
        LoadMaterialDictionary();
        PreloadFbxAssets();
        ExtractKitSubMeshes();

        // Remove any previous V2 art root so the assembler is 100% idempotent
        GameObject oldArt = GameObject.Find("BRANCH_V2_WorldArt");
        if (oldArt != null) UnityEngine.Object.DestroyImmediate(oldArt);
        GameObject oldLights = GameObject.Find("BRANCH_V2_LightingAndVolumes");
        if (oldLights != null) UnityEngine.Object.DestroyImmediate(oldLights);

        GameObject artRoot = new GameObject("BRANCH_V2_WorldArt");
        Transform tArch1896   = MakeGroup("01_Architecture_1896", artRoot.transform);
        Transform tRoofs1896  = MakeGroup("02_HippedTejaRoofs_1896", artRoot.transform);
        Transform tArch2026   = MakeGroup("03_Architecture_2026", artRoot.transform);
        Transform tLrt        = MakeGroup("04_LRT1_Viaduct_Carriedo", artRoot.transform);
        Transform tUnderpass  = MakeGroup("05_QuiapoUnderpass", artRoot.transform);
        Transform tMidBridge  = MakeGroup("06_MidFootbridge_Connectors", artRoot.transform);
        Transform tLandmarks  = MakeGroup("07_Landmarks_HeroVehicles", artRoot.transform);
        Transform tCovers     = MakeGroup("08_TacticalCovers", artRoot.transform);
        Transform tStreets    = MakeGroup("09_Curbs_Rails_Sidewalks", artRoot.transform);
        Transform tProps      = MakeGroup("10_ManilaMicroProps_Cables", artRoot.transform);
        Transform tSigns      = MakeGroup("11_Signage_3D", artRoot.transform);
        Transform tDecals     = MakeGroup("12_Weathering_Decals", artRoot.transform);
        Transform tFoliage    = MakeGroup("13_Foliage_Vista", artRoot.transform);

        // 1. Upgrade Gate-1 Greybox Floors in-place (preserving 100% of Gate-1 walk colliders!)
        UpgradeGreyboxFloorsAndStairs(tStreets);

        // 2. Dress ALL Gate-1 Buildings with Authentic 1896 Bahay na Bato + 40deg Teja Roofs & 2026 RC Shopfronts!
        DressBuildingsAndRoofs(tArch1896, tRoofs1896, tArch2026);

        // 3. Swap Soffits, Connectors, A Cloister, Zaguan, Estero Bridge, A Azotea, Mid Footbridge, B Concourse, LRT-1 Viaduct, Quiapo Underpass
        BuildHeroStructuresAndConnectors(tArch1896, tLrt, tUnderpass, tMidBridge);

        // 4. Swap Landmarks (Binondo Church, 24m Bell Tower, Baroque Fountain), Flagship Vehicles (Tranvia & Sarao Jeepney), Covers & Destructible Shutters
        SwapLandmarksVehiclesCoversAndShutters(tLandmarks, tCovers);

        // 5. Place Streets, Granite/DPWH Curbs, Kanal Grates, Cape-Gauge Tranvia Rails, Micro-Props & Overhead Meralco Poles/Cables
        PlaceStreetsCurbsRailsAndProps(tStreets, tProps);

        // 6. Mount ALL 11 3D Beveled Manila Signboards (zero paper quads!)
        PlaceAll3DSignboards(tSigns);

        // 7. Scatter ~55 Zero-DBuffer Offset Weathering/Site/Crosswalk/Oil/Rain-Streak/Peel Decals (1 SetPass!)
        PlaceWeatheringAndTacticalDecals(tDecals);

        // 8. Place Spherical-Normal Manila Foliage (Mango, Palm, Bougainvillea) & Manila Bay Skyline Vista
        PlaceFoliageAndManilaBayVista(tFoliage);

        // 9. Upgrade Buy Barriers to V2 Material & Player Hero/HUD/Animator/PsoWarmup Wiring
        UpgradeBuyBarriersPlayerAndHud();

        // 10. Setup Manila Golden-Hour Dusk Lighting, Painted Skybox, Custom Specular HDR Cubemap, Baked Practicals, APV, LightProbes, Umbra & NavMesh
        GameObject lightsRoot = new GameObject("BRANCH_V2_LightingAndVolumes");
        SetupManilaDuskLightingAndVolumes(lightsRoot.transform);

        // 11. Strip any lingering greybox visual meshes on swapped proxies & verify zero missing materials/scripts
        int pinkMats = AuditAndForceV2Materials();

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
        report.AppendLine("BranchV2WorldAssembler COMPLETE:");
        report.AppendLine($"- Spawned V2 visual modules: {s_SpawnedVisualCount}");
        report.AppendLine($"- 3D Signboards placed: {s_SignCount}");
        report.AppendLine($"- Offset Decals placed: {s_DecalCount}");
        report.AppendLine($"- Baked practical lights: {s_BakedLightCount}");
        report.AppendLine($"- Pink/Error/Unassigned materials remaining: {pinkMats}");
        report.AppendLine($"- Bakes: {bakeSummary}");
        string outStr = report.ToString();
        Debug.Log(outStr);
        return outStr;
    }

    // -------------------------------------------------------------------------
    // 1. UPGRADE GATE-1 FLOORS & STAIRS IN PLACE
    // -------------------------------------------------------------------------

    private static void UpgradeGreyboxFloorsAndStairs(Transform splitFloorsParent)
    {
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot == null) return;

        // Upgrade Floors: keep exact Gate-1 BoxColliders, swap greybox mats -> V2 World-UV ground mats!
        Transform floors = geoRoot.transform.Find("Geo_Floors");
        if (floors != null)
        {
            int origFloorCount = floors.childCount;
            for (int i = 0; i < origFloorCount; i++)
            {
                GameObject go = floors.GetChild(i).gameObject;
                string n = go.name;
                MeshRenderer mr = go.GetComponent<MeshRenderer>();
                if (mr == null) continue;

                // Split Sangang-Daan visually into 1896 West Piedra China vs 2026 East Asphalt!
                if (n.IndexOf("AttackerSpawn", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("SangangDaan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("DefenderSpawn", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    // Keep collider on main box, disable its single greybox renderer, spawn split 1896/2026 top slabs under artRoot!
                    mr.enabled = false;
                    Vector3 c = go.transform.position;
                    Vector3 s = go.transform.localScale;
                    float topY = c.y + s.y * 0.5f;
                    float minX = c.x - s.x * 0.5f;
                    float maxX = c.x + s.x * 0.5f;
                    float splitX = Mathf.Clamp(-1.0f, minX + 1f, maxX - 1f);

                    SpawnVisualSlab(n + "_West1896", splitFloorsParent,
                        new Vector3((minX + splitX) * 0.5f, topY - 0.04f, c.z),
                        new Vector3(Mathf.Max(0.5f, splitX - minX), 0.08f, s.z),
                        GetMat("M_BRANCH_Tile_PiedraChina_V2"), 1.0f, 0, 0.25f);
                    SpawnVisualSlab(n + "_East2026", splitFloorsParent,
                        new Vector3((splitX + maxX) * 0.5f, topY - 0.04f, c.z),
                        new Vector3(Mathf.Max(0.5f, maxX - splitX), 0.08f, s.z),
                        GetMat("M_BRANCH_Tile_Asphalt2026_V2"), 1.0f, 0, 0.22f);
                    continue;
                }

                // Hide greybox decks that are replaced 1:1 by detailed 3D FBX bridges/decks
                if (n.IndexOf("MidFootbridge_Deck", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("EsteroBridge_South", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    mr.enabled = false;
                    continue;
                }

                Material targetMat;
                float lmScale = 1.0f;
                if (n.IndexOf("ASite", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("ACloister", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("CalleEscolta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Zaguan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("AAzotea", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    targetMat = GetMat("M_BRANCH_Tile_PiedraChina_V2");
                    lmScale = n.IndexOf("ASite", StringComparison.OrdinalIgnoreCase) >= 0 ? 1.4f : 1.0f;
                }
                else if (n.IndexOf("BAvenida", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("MidEscolta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("MidArcade", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("BSite", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("LRTRamp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("BridgeGate", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("Karinderya", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("BConcourse", StringComparison.OrdinalIgnoreCase) >= 0 ||
                         n.IndexOf("BUnderpass", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    targetMat = GetMat("M_BRANCH_Tile_Asphalt2026_V2");
                    lmScale = n.IndexOf("BSite", StringComparison.OrdinalIgnoreCase) >= 0 ? 1.4f : 1.15f;
                }
                else
                {
                    targetMat = GetMat("M_BRANCH_Tile_Asphalt2026_V2");
                    lmScale = 1.0f;
                }

                mr.sharedMaterial = targetMat;
                SetLightmapScale(mr, lmScale);
                ConfigureStaticFlags(go, contributeGI: true, occluder: false, occludee: true);
                ApplyRsuv(go, 0, 0.5f, 0.22f);
            }
        }

        // Stairs: keep Gate-1 smooth ramp colliders & CameraCollision proxies, swap step ramps to V2 stone/concrete,
        // and hide the 5 tall staircase greybox ramps where our detailed 3D FBX stair meshes sit!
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
                    mr.enabled = false; // Replaced by SM_1896_Azotea_Stair / SM_2026_Concourse_Stair / SM_2026_QuiapoUnderpass_Stairwell!
                }
                else
                {
                    bool is1896 = go.name.IndexOf("Escolta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  go.name.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  go.name.IndexOf("Estero", StringComparison.OrdinalIgnoreCase) >= 0;
                    mr.sharedMaterial = is1896 ? GetMat("M_BRANCH_Tile_PiedraChina_V2") : GetMat("M_BRANCH_Tile_ConcreteSubway_V2");
                    SetLightmapScale(mr, 1.0f);
                }
            }
        }

        // Site paint & pocket markers: disable ugly bright orange/yellow greybox overlay quads on A & B sites!
        // (Replaced by crisp authentic painted Site A / Site B offset ground stencils from SM_Decal_Cards_V2!)
        Transform sites = geoRoot.transform.Find("SpikeSites");
        if (sites != null)
        {
            foreach (var mr in sites.GetComponentsInChildren<MeshRenderer>(true))
                mr.enabled = false;
        }

        // Seal ALL floor/stair underside seams so ZERO peach skybox ever leaks under B Concourse (Shot6), A Azotea (Shot3), or perimeter!
        // NOTE: contributeGI=false on buried underground sub-floors so ZERO wasted lightmap texels/VRAM!
        SpawnVisualSlab("SubFloor_Sealed_ArenaWest1896", splitFloorsParent,
            new Vector3(-21.5f, -0.24f, 0.0f), new Vector3(41.0f, 0.40f, 82.0f),
            GetMat("M_BRANCH_Tile_PiedraChina_V2"), 0f, 0, 0.22f, contributeGI: false);
        SpawnVisualSlab("SubFloor_Sealed_ArenaEast2026", splitFloorsParent,
            new Vector3(14.9f, -0.24f, 0.0f), new Vector3(31.8f, 0.40f, 82.0f),
            GetMat("M_BRANCH_Tile_Asphalt2026_V2"), 0f, 5, 0.22f, contributeGI: false);
        // Sealed +0.34m aprons tucked beneath A Azotea & B Concourse decks (closes Shot3 bottom-right & Shot6 far-left skybox voids!)
        SpawnVisualSlab("SubFloor_Sealed_AAzoteaApron", splitFloorsParent,
            new Vector3(-13.8f, 0.14f, 15.2f), new Vector3(9.4f, 0.42f, 14.4f),
            GetMat("M_BRANCH_Tile_PiedraChina_V2"), 0.25f, 0, 0.24f, contributeGI: true);
        SpawnVisualSlab("SubFloor_Sealed_BConcourseApron", splitFloorsParent,
            new Vector3(13.6f, 0.14f, 15.2f), new Vector3(9.6f, 0.42f, 14.4f),
            GetMat("M_BRANCH_Tile_Asphalt2026_V2"), 0.25f, 5, 0.24f, contributeGI: true);
        // Structural stone/concrete under-stair plinth skirts closing any dark gap behind Azotea/Concourse landings
        SpawnVisualSlab("Skirt_BConcourse_UnderDeck", splitFloorsParent,
            new Vector3(12.2f, 1.90f, 18.2f), new Vector3(5.2f, 3.60f, 5.6f),
            GetMat("M_BRANCH_Tile_ConcreteSubway_V2"), 0.25f, 5, 0.26f, contributeGI: true);
        SpawnVisualSlab("Skirt_AAzotea_UnderDeck", splitFloorsParent,
            new Vector3(-12.2f, 1.90f, 18.2f), new Vector3(5.2f, 3.60f, 5.6f),
            GetMat("M_BRANCH_Tile_Stucco1896_V2"), 0.25f, 1, 0.24f, contributeGI: true);
    }

    private static void SpawnVisualSlab(string name, Transform parent, Vector3 pos, Vector3 scale, Material mat, float lmScale, int palIdx, float grime, bool contributeGI = true, bool occluder = false)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        go.transform.localScale = scale;
        UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
        var mr = go.GetComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        if (contributeGI && lmScale > 0f)
            SetLightmapScale(mr, lmScale);
        ConfigureStaticFlags(go, contributeGI: contributeGI && lmScale > 0f, occluder: occluder, occludee: true);
        ApplyRsuv(go, palIdx, 0.5f, grime);
    }

    // -------------------------------------------------------------------------
    // 2. DRESS ALL BUILDINGS WITH REAL 1896 BAHAY NA BATO + 40deg TEJA ROOFS & 2026 RC SHOPFRONTS
    // -------------------------------------------------------------------------

    private static void DressBuildingsAndRoofs(Transform t1896, Transform tRoofs, Transform t2026)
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
            bool isSmallJamb = (sz.x < 3.6f && sz.z < 3.6f) || isBridgePortalJamb;
            bool isUnderpassWall = id.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isChicaneL = id.IndexOf("ChicaneL", StringComparison.OrdinalIgnoreCase) >= 0;

            // Keep Gate-1 collider & CameraCollision proxy 100% intact!
            // On dressed buildings, disable the flush outer core MeshRenderer and spawn a 0.46m-inset interior solid backing
            // so 0.35m recessed 1896 narra doors & window alcoves open into TRUE 3D shadow depth (zero beige plug-in)!
            MeshRenderer coreMr = go.GetComponent<MeshRenderer>();
            if (coreMr != null)
            {
                if (id.IndexOf("Estero_CentralVestibule", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    coreMr.enabled = false; // Replaced cleanly by SM_1896_EsteroBridge_TwinArch!
                }
                else if (!isSmallJamb && !isBackwall && !isUnderpassWall && sz.x >= 4.0f && sz.z >= 1.8f)
                {
                    coreMr.enabled = false;
                    ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: false);
                    float shrinkX = sz.x > 3.2f ? 0.92f : 0.30f;
                    float shrinkZ = sz.z > 3.2f ? 0.92f : 0.72f;
                    // Hidden interior occluder backing: contributeGI=false (ZERO wasted lightmap texels!) + occluder=true for Umbra!
                    SpawnVisualSlab(id + "_RecessedCore", is1896 ? t1896 : t2026,
                        new Vector3(c.x, c.y - 0.04f, c.z),
                        new Vector3(Mathf.Max(0.4f, sz.x - shrinkX), Mathf.Max(1.0f, sz.y - 0.12f), Mathf.Max(0.4f, sz.z - shrinkZ)),
                        is1896 ? GetMat("M_BRANCH_Tile_Stucco1896_V2") : GetMat("M_BRANCH_Tile_ConcreteSubway_V2"),
                        0f, is1896 ? 10 : 12, 0.65f, contributeGI: false, occluder: true);
                }
                else
                {
                    coreMr.sharedMaterial = is1896 ? GetMat("M_BRANCH_Tile_Stucco1896_V2") : GetMat("M_BRANCH_Tile_ConcreteSubway_V2");
                    SetLightmapScale(coreMr, isSmallJamb ? 0.90f : 0.55f);
                    ConfigureStaticFlags(go, contributeGI: true, occluder: true, occludee: true);
                    ApplyRsuv(go, is1896 ? (i % 4) : (4 + (i % 4)), 0.45f + (i % 3) * 0.06f, 0.30f);
                }
            }

            // Dress Shot4 Mid Footbridge Portal Jambs with beveled stone plinths, pilasters & coping caps (ZERO raw cubes!)
            if (isBridgePortalJamb)
            {
                Material trimMat = is1896 ? GetMat("M_BRANCH_Trim1896_V2") : GetMat("M_BRANCH_Trim2026_V2");
                Transform jambParent = is1896 ? t1896 : t2026;
                // Stone base plinth (Y = minY..minY+0.78m)
                SpawnVisualSlab(id + "_Plinth", jambParent,
                    new Vector3(c.x, minY + 0.38f, c.z), new Vector3(sz.x + 0.16f, 0.78f, sz.z + 0.16f),
                    trimMat, 0.95f, is1896 ? 1 : 5, 0.32f);
                // Stepped top cornice coping cap
                SpawnVisualSlab(id + "_Cornice", jambParent,
                    new Vector3(c.x, maxY - 0.12f, c.z), new Vector3(sz.x + 0.24f, 0.28f, sz.z + 0.24f),
                    trimMat, 0.95f, is1896 ? 1 : 5, 0.22f);
                // Portal-edge vertical architectural pilasters at North & South ends of each jamb
                SpawnVisualSlab(id + "_PilasterS", jambParent,
                    new Vector3(c.x, c.y, minZ + 0.14f), new Vector3(sz.x + 0.18f, sz.y, 0.32f),
                    trimMat, 0.95f, is1896 ? 2 : 4, 0.26f);
                SpawnVisualSlab(id + "_PilasterN", jambParent,
                    new Vector3(c.x, c.y, maxZ - 0.14f), new Vector3(sz.x + 0.18f, sz.y, 0.32f),
                    trimMat, 0.95f, is1896 ? 2 : 4, 0.26f);
                continue;
            }

            // Dress Shot3 far-left upper A Cloister West outer wall with real 1896 Bahay na Bato bays + 40deg Teja roof!
            if (id == "Bldg_West_ACloister_OuterWall")
            {
                TileFacadeSpanZ(t1896, id + "_Upper1896", minZ + 0.4f, maxZ - 0.4f, 0.36f, maxX + 0.04f, -90f, is1896: true);
                Spawn1896RoofRun(tRoofs, id + "_Roof", minX - 2.6f, maxX + 0.6f, minZ, maxZ, 8.15f);
                continue;
            }

            if (isSmallJamb || id.IndexOf("Estero_CentralVestibule", StringComparison.OrdinalIgnoreCase) >= 0)
                continue;

            // Dress EVERY street-facing perimeter edge facing the playable arena (-38..+38) with authentic modular facades!
            if (isBackwall)
            {
                bool isSouth = c.z < 0f;
                float faceZ = isSouth ? maxZ : minZ;
                float yaw = isSouth ? 180f : 0f; // -Z local front -> faces +Z (North) for South backwall, -Z (South) for North backwall!
                if (isSouth)
                {
                    TileFacadeSpanX(t1896, tRoofs, id + "_W1896", minX + 1.0f, -1.0f, minY, faceZ, yaw, is1896: true, addRoof: true, roofDepth: 4.5f, roofZOffset: -2.2f);
                    TileFacadeSpanX(t2026, tRoofs, id + "_E2026", 1.0f, maxX - 1.0f, minY, faceZ, yaw, is1896: false, addRoof: false, roofDepth: 0f, roofZOffset: 0f);
                }
                else
                {
                    // North Defender Backwall: hide solid greybox visual behind Binondo Church (-28..-11) so the full Baroque Church & 24m Bell Tower dominate A Site!
                    if (coreMr != null) coreMr.enabled = false;
                    // Solid textured east backing behind Defender Spawn (-11..+31) + detailed 1896/2026 facades!
                    SpawnVisualSlab("DefenderBackwall_CoreEast", t2026, new Vector3(10.0f, 4.2f, 38.35f), new Vector3(42.0f, 8.4f, 1.7f),
                        GetMat("M_BRANCH_Tile_ConcreteSubway_V2"), 0.5f, 4, 0.25f);
                    TileFacadeSpanX(t1896, tRoofs, id + "_Mid1896", -11.0f, 1.0f, minY, faceZ, yaw, is1896: true, addRoof: true, roofDepth: 4.5f, roofZOffset: 2.2f);
                    TileFacadeSpanX(t2026, tRoofs, id + "_E2026", 1.0f, maxX - 1.0f, minY, faceZ, yaw, is1896: false, addRoof: false, roofDepth: 0f, roofZOffset: 0f);
                }
                continue;
            }

            // Dress all 4 faces that border playable map interior (within [-36, +36])
            bool faceSouthOpen = minZ > -36.5f && minZ < 35.0f && sz.x >= 3.8f;
            bool faceNorthOpen = maxZ > -35.0f && maxZ < 36.5f && sz.x >= 3.8f;
            bool faceWestOpen  = minX > -36.5f && minX < 35.0f && sz.z >= 3.8f;
            bool faceEastOpen  = maxX > -35.0f && maxX < 36.5f && sz.z >= 3.8f;

            // Avoid protruding bays into ultra-tight underpass wall; dress upper east backdrop cleanly above +0.36m!
            if (id.IndexOf("Underpass", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                TileFacadeSpanZ(t2026, id + "_UpperE", 6.5f, 25.5f, 0.36f, 38.05f, 90f, is1896: false);
                continue;
            }
            if (isChicaneL)
            {
                // Dress Chicane L walls proud of recessed inner core so Shot1 center shows FULL chiseled 1896 1F arches/zocalos!
                TileFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_S", minX + 0.2f, maxX - 0.2f, minY, minZ - 0.04f, 0f, is1896, addRoof: false, 0f, 0f);
                TileFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_N", minX + 0.2f, maxX - 0.2f, minY, maxZ + 0.04f, 180f, is1896, addRoof: is1896, 4.0f, -(maxZ - minZ) * 0.5f);
                continue;
            }

            // Special 45-deg Ochava Corners (Imprenta & Karinderya!)
            if (id == "Bldg_WestMid_ImprentaArcade_Core")
            {
                SpawnFbx("SM_1896_BahayNaBato_ImprentaCorner_45deg", t1896, new Vector3(-10.2f, 0f, 2.5f), 0f, Vector3.one, s_LayerDefault, true, 0.7f, 1, 0.50f, 0.25f);
                SpawnFbx("SM_1896_BahayNaBato_BayA_4m", t1896, new Vector3(-8.25f, 0f, 7.6f), -90f, Vector3.one, s_LayerDefault, true, 0.65f, 2, 0.55f, 0.22f);
                Spawn1896RoofRun(tRoofs, id + "_Roof", minX, maxX, minZ, maxZ, 8.25f);
                continue;
            }
            if (id == "Bldg_EastMid_KarinderyaNorth_Core")
            {
                SpawnFbx("SM_2026_RCShopfront_KarinderyaCorner", t2026, new Vector3(9.4f, 0f, 1.8f), 0f, Vector3.one, s_LayerDefault, true, 0.7f, 5, 0.50f, 0.26f);
                SpawnFbx("SM_2026_RCShopfront_ArcadeBay", t2026, new Vector3(6.8f, 0f, 7.8f), 90f, Vector3.one, s_LayerDefault, true, 0.65f, 4, 0.48f, 0.24f);
                continue;
            }

            // Standard 1896 / 2026 Buildings: keep 1896 1F stone zocalo, arched narra doors & rejas na buntis 4cm proud of core box!
            float inset = is1896 ? -0.04f : 0.48f;
            if (faceSouthOpen)
                TileFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_S", minX + 0.3f, maxX - 0.3f, minY, minZ + inset, 0f, is1896, false, 0f, 0f);
            if (faceNorthOpen)
                TileFacadeSpanX(is1896 ? t1896 : t2026, tRoofs, id + "_N", minX + 0.3f, maxX - 0.3f, minY, maxZ - inset, 180f, is1896, false, 0f, 0f);
            if (faceWestOpen)
                TileFacadeSpanZ(is1896 ? t1896 : t2026, id + "_W", minZ + 0.3f, maxZ - 0.3f, minY, minX + inset, 90f, is1896);
            if (faceEastOpen)
                TileFacadeSpanZ(is1896 ? t1896 : t2026, id + "_E", minZ + 0.3f, maxZ - 0.3f, minY, maxX - inset, -90f, is1896);

            // Top EVERY 1896 colonial building with authentic 40-deg Hipped Teja Roofs (ZERO flat boxes / ZERO pallet ramps!)
            if (is1896 && sz.x >= 4.0f && sz.z >= 4.0f)
            {
                float roofY = Mathf.Clamp(maxY - 0.35f, 7.65f, 8.45f);
                Spawn1896RoofRun(tRoofs, id + "_Roof", minX, maxX, minZ, maxZ, roofY);
            }
        }
    }

    private static void TileFacadeSpanX(
        Transform parent, Transform roofsParent, string tag,
        float x0, float x1, float yBase, float zPos, float yaw,
        bool is1896, bool addRoof, float roofDepth, float roofZOffset)
    {
        float len = x1 - x0;
        if (len < 3.4f) return;
        int count = Mathf.Max(1, Mathf.RoundToInt(len / 4.05f));
        float step = len / count;
        float scaleX = Mathf.Clamp(step / 4.04f, 0.84f, 1.15f);

        for (int k = 0; k < count; k++)
        {
            float cx = x0 + (k + 0.5f) * step;
            string fbx = is1896
                ? ((k % 2 == 0) ? "SM_1896_BahayNaBato_BayA_4m" : "SM_1896_BahayNaBato_BayB_4m")
                : "SM_2026_RCShopfront_ArcadeBay";

            int pal = is1896 ? ((k + Math.Abs(tag.GetHashCode())) % 4) : (4 + ((k + Math.Abs(tag.GetHashCode())) % 4));
            float microVal = 0.42f + (k % 3) * 0.08f;
            SpawnFbx(fbx, parent, new Vector3(cx, yBase, zPos), yaw, new Vector3(scaleX, 1f, 1f),
                s_LayerDefault, true, 0.65f, pal, microVal, 0.25f + (k % 2) * 0.12f);

            if (addRoof && is1896)
            {
                string roofFbx = (k == 0 || k == count - 1) ? "SM_1896_HippedRoof_GableEnd4m" : "SM_1896_HippedRoof_Ridge4m";
                float roofYaw = (k == count - 1) ? yaw + 180f : yaw;
                SpawnFbx(roofFbx, roofsParent, new Vector3(cx, yBase + 7.95f, zPos + roofZOffset), roofYaw,
                    new Vector3(scaleX, 1f, Mathf.Clamp(roofDepth / 6.5f, 0.72f, 1.15f)),
                    s_LayerDefault, true, 0.45f, 0, 0.5f, 0.20f);
            }
        }
    }

    private static void TileFacadeSpanZ(
        Transform parent, string tag,
        float z0, float z1, float yBase, float xPos, float yaw, bool is1896)
    {
        float len = z1 - z0;
        if (len < 3.4f) return;
        int count = Mathf.Max(1, Mathf.RoundToInt(len / 4.05f));
        float step = len / count;
        float scaleX = Mathf.Clamp(step / 4.04f, 0.84f, 1.15f);

        for (int k = 0; k < count; k++)
        {
            float cz = z0 + (k + 0.5f) * step;
            string fbx = is1896
                ? ((k % 2 == 0) ? "SM_1896_BahayNaBato_BayB_4m" : "SM_1896_BahayNaBato_BayA_4m")
                : "SM_2026_RCShopfront_ArcadeBay";

            int pal = is1896 ? ((k + Math.Abs(tag.GetHashCode())) % 4) : (4 + ((k + Math.Abs(tag.GetHashCode())) % 4));
            float microVal = 0.44f + ((k + 1) % 3) * 0.08f;
            SpawnFbx(fbx, parent, new Vector3(xPos, yBase, cz), yaw, new Vector3(scaleX, 1f, 1f),
                s_LayerDefault, true, 0.65f, pal, microVal, 0.24f + (k % 2) * 0.14f);
        }
    }

    private static void Spawn1896RoofRun(Transform roofsParent, string tag, float minX, float maxX, float minZ, float maxZ, float yTop)
    {
        float wx = maxX - minX;
        float wz = maxZ - minZ;
        float cx = (minX + maxX) * 0.5f;
        float cz = (minZ + maxZ) * 0.5f;

        if (wx >= wz)
        {
            int n = Mathf.Max(1, Mathf.RoundToInt(wx / 4.0f));
            float step = wx / n;
            float sz = Mathf.Clamp((wz + 1.2f) / 7.0f, 0.68f, 1.35f);
            float sx = Mathf.Clamp(step / 4.0f, 0.85f, 1.18f);
            for (int k = 0; k < n; k++)
            {
                float x = minX + (k + 0.5f) * step;
                string fbx = (n > 1 && (k == 0 || k == n - 1)) ? "SM_1896_HippedRoof_GableEnd4m" : "SM_1896_HippedRoof_Ridge4m";
                float yaw = (k == n - 1 && n > 1) ? 180f : 0f;
                SpawnFbx(fbx, roofsParent, new Vector3(x, yTop, cz), yaw, new Vector3(sx, 1f, sz),
                    s_LayerDefault, true, 0.45f, k % 3, 0.50f, 0.18f);
            }
        }
        else
        {
            int n = Mathf.Max(1, Mathf.RoundToInt(wz / 4.0f));
            float step = wz / n;
            float sz = Mathf.Clamp((wx + 1.2f) / 7.0f, 0.68f, 1.35f);
            float sx = Mathf.Clamp(step / 4.0f, 0.85f, 1.18f);
            for (int k = 0; k < n; k++)
            {
                float z = minZ + (k + 0.5f) * step;
                string fbx = (n > 1 && (k == 0 || k == n - 1)) ? "SM_1896_HippedRoof_GableEnd4m" : "SM_1896_HippedRoof_Ridge4m";
                float yaw = (k == n - 1 && n > 1) ? -90f : 90f;
                SpawnFbx(fbx, roofsParent, new Vector3(cx, yTop, z), yaw, new Vector3(sx, 1f, sz),
                    s_LayerDefault, true, 0.45f, k % 3, 0.50f, 0.18f);
            }
        }
    }

    // -------------------------------------------------------------------------
    // 3. HERO STRUCTURAL CONNECTORS, LRT-1 VIADUCT & QUIAPO UNDERPASS
    // -------------------------------------------------------------------------

    private static void BuildHeroStructuresAndConnectors(Transform t1896, Transform tLrt, Transform tUnderpass, Transform tMidBridge)
    {
        // Hide greybox Soffits (replaced 1:1 by real vaulted Cloister, Zaguan, DPWH Footbridge, LRT-1 Box Girder, Carriedo Canopy, Quiapo Portal Hoods!)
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

                    // Keep BridgeGate/Imprenta/Karinderya ceiling slabs textured cleanly in V2 stucco/concrete; hide the others replaced by full 3D kits!
                    if (sGo.name.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        mr.sharedMaterial = GetMat("M_BRANCH_Tile_Stucco1896_V2");
                    }
                    else if (sGo.name.IndexOf("Karinderya", StringComparison.OrdinalIgnoreCase) >= 0 ||
                             sGo.name.IndexOf("BridgeGate", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        mr.sharedMaterial = GetMat("M_BRANCH_Tile_ConcreteSubway_V2");
                    }
                    else
                    {
                        mr.enabled = false;
                    }
                }
            }
        }

        // A. 1896 A Cloister (3 Arch Bays along X = -31.8, opening East onto A Site Plaza!)
        float[] cloisterZs = { 11.4f, 16.2f, 21.0f };
        for (int i = 0; i < cloisterZs.Length; i++)
        {
            // Local X = [-2.48..+2.48] (4.95m bay), Z = [-0.14..+3.60] (vault extends +Z -> at yaw=90 extends +X, at yaw=-90 extends -X into cloister!)
            SpawnFbx("SM_1896_Cloister_ArchBay_4p8m", t1896, new Vector3(-31.95f, 0.36f, cloisterZs[i]), -90f,
                new Vector3(1.0f, 1.0f, 1.45f), s_LayerDefault, true, 1.0f, i % 2, 0.50f, 0.25f);
        }

        // B. 1896 Estero Twin-Arch Bridge (North A Retake!)
        SpawnFbx("SM_1896_EsteroBridge_TwinArch", t1896, new Vector3(-23.6f, 0.36f, 26.8f), 0f,
            new Vector3(1.05f, 1.0f, 0.90f), s_LayerDefault, true, 1.0f, 0, 0.50f, 0.28f);

        // C. 1896 Zaguan Vaulted Connector (2 bays along X = -16.4..-10.8, Z = -2.4)
        SpawnFbx("SM_1896_Zaguan_Vault_4p5m", t1896, new Vector3(-16.2f, 0.0f, -2.4f), 90f,
            new Vector3(0.92f, 1.0f, 1.12f), s_LayerDefault, true, 0.9f, 1, 0.48f, 0.32f);
        SpawnFbx("SM_1896_Zaguan_Vault_4p5m", t1896, new Vector3(-10.8f, 0.0f, -2.4f), 90f,
            new Vector3(0.92f, 1.0f, 1.12f), s_LayerDefault, true, 0.9f, 1, 0.48f, 0.32f);

        // D. 1896 A Azotea Terrace Balustrades & Stone Stair
        SpawnFbx("SM_1896_Azotea_Terrace_4m", t1896, new Vector3(-15.0f, 3.80f, 13.6f), 90f, Vector3.one, s_LayerDefault, true, 1.0f, 0, 0.52f, 0.22f);
        SpawnFbx("SM_1896_Azotea_Terrace_4m", t1896, new Vector3(-15.0f, 3.80f, 17.8f), 90f, Vector3.one, s_LayerDefault, true, 1.0f, 1, 0.48f, 0.22f);
        SpawnFbx("SM_1896_Azotea_Stair_2p6m", t1896, new Vector3(-15.05f, 0.36f, 8.70f), 0f,
            new Vector3(0.84f, 0.95f, 1.02f), s_LayerDefault, true, 1.0f, 0, 0.50f, 0.25f);

        // E. 2026 DPWH Mid Footbridge 16m (Pivot at Y=0 -> Deck lands at EXACT +3.80m, Soffit +3.45m!)
        SpawnFbx("SM_2026_MidFootbridge_DPWH_16m", tMidBridge, new Vector3(0.05f, 0.00f, 14.90f), 0f,
            Vector3.one, s_LayerDefault, true, 1.25f, 4, 0.50f, 0.26f);

        // F. 2026 B Concourse Deck & Both 2026 Stairs (Mid Arcade -> Footbridge & B Site -> B Concourse!)
        SpawnFbx("SM_2026_Concourse_Deck_4m", tMidBridge, new Vector3(14.5f, 3.80f, 13.6f), -90f, Vector3.one, s_LayerDefault, true, 1.0f, 5, 0.50f, 0.24f);
        SpawnFbx("SM_2026_Concourse_Deck_4m", tMidBridge, new Vector3(14.5f, 3.80f, 17.8f), -90f, Vector3.one, s_LayerDefault, true, 1.0f, 5, 0.50f, 0.24f);
        SpawnFbx("SM_2026_Concourse_Stair_2p6m", tMidBridge, new Vector3(14.70f, 0.36f, 8.70f), 0f,
            new Vector3(0.84f, 0.95f, 1.02f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.26f);
        SpawnFbx("SM_2026_Concourse_Stair_2p6m", tMidBridge, new Vector3(4.50f, 0.00f, 6.20f), 0f,
            new Vector3(0.84f, 1.05f, 1.12f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.28f);

        // G. 2026 LRT-1 Viaduct: Hammerhead Piers w/ 0.35m Neoprene Bearing Gap + Circular Site Pier + Box Girders + Carriedo Canopy + OCS Masts!
        // Pier bearing sole plates top out at EXACT Y=+6.65m! Box girders snap flush at Y=+6.65m! Canopy snaps flush at Y=+9.50m!
        SpawnFbx("SM_2026_LRT1_HammerheadPier", tLrt, new Vector3(23.8f, 0.00f, -16.8f), 0f, Vector3.one, s_LayerDefault, true, 0.9f, 4, 0.50f, 0.28f);
        SpawnFbx("SM_2026_LRT1_HammerheadPier", tLrt, new Vector3(24.4f, 0.00f, -4.8f),  0f, Vector3.one, s_LayerDefault, true, 1.1f, 4, 0.52f, 0.30f);
        SpawnFbx("SM_2026_LRT1_CircularSitePier", tLrt, new Vector3(23.8f, 0.00f, 20.6f), 0f, Vector3.one, s_LayerDefault, true, 1.2f, 5, 0.50f, 0.28f);
        SpawnFbx("SM_2026_LRT1_HammerheadPier", tLrt, new Vector3(23.8f, 0.00f, 32.2f),  0f, Vector3.one, s_LayerDefault, true, 0.8f, 4, 0.48f, 0.26f);

        float[] girderZs = { -12.0f, 0.0f, 12.0f, 24.0f, 36.0f };
        for (int i = 0; i < girderZs.Length; i++)
        {
            SpawnFbx("SM_2026_LRT1_BoxGirder_12m", tLrt, new Vector3(23.8f, 6.65f, girderZs[i]), 0f,
                Vector3.one, s_LayerDefault, true, 0.75f, 4, 0.50f, 0.25f);
        }

        // Iconic Carriedo Station Canopy over B Site (leaving 3.6/3.8m open sunset sky strips on both flanks!)
        SpawnFbx("SM_2026_CarriedoCanopy_14m", tLrt, new Vector3(23.8f, 9.50f, 15.6f), 0f, Vector3.one, s_LayerDefault, true, 0.75f, 5, 0.52f, 0.22f);
        SpawnFbx("SM_2026_CarriedoCanopy_14m", tLrt, new Vector3(23.8f, 9.50f, 29.6f), 0f, Vector3.one, s_LayerDefault, true, 0.65f, 5, 0.50f, 0.22f);

        // LRT-1 Overhead Catenary Masts along southern viaduct deck (Y=+8.55m)
        SpawnFbx("SM_2026_LRT1_CatenaryMast", tLrt, new Vector3(23.8f, 8.55f, -15.0f), 0f, Vector3.one, s_LayerDefault, true, 0.5f, 4, 0.50f, 0.15f);
        SpawnFbx("SM_2026_LRT1_CatenaryMast", tLrt, new Vector3(23.8f, 8.55f, -3.0f),  0f, Vector3.one, s_LayerDefault, true, 0.5f, 4, 0.50f, 0.15f);
        SpawnFbx("SM_2026_LRT1_CatenaryMast", tLrt, new Vector3(23.8f, 8.55f,  6.0f),  0f, Vector3.one, s_LayerDefault, true, 0.5f, 4, 0.50f, 0.15f);

        // H. 2026 Quiapo Underpass (-1.80m subway-tiled trench + 3.60m clear N/S portal hoods + double-railed stairs + ACTUALLY OPEN middle-third flash/molly window!)
        // Bookend TunnelBays strictly at N/S hooded portals (Z=[9.84..12.56] & [18.84..21.56]), leaving middle third Z=[12.56..18.84] 100% OPEN to sky & B Site guardrail!
        SpawnFbx("SM_2026_QuiapoUnderpass_TunnelBay", tUnderpass, new Vector3(34.3f, -1.80f, 11.20f), 0f, new Vector3(1.06f, 1.0f, 0.68f), s_LayerDefault, true, 1.0f, 5, 0.52f, 0.30f);
        SpawnFbx("SM_2026_QuiapoUnderpass_TunnelBay", tUnderpass, new Vector3(34.3f, -1.80f, 20.20f), 0f, new Vector3(1.06f, 1.0f, 0.68f), s_LayerDefault, true, 1.0f, 5, 0.52f, 0.30f);
        // Clean brushed asphalt trench floor replacing tie-rod formwork concrete inside Quiapo Underpass (Shot7!)
        SpawnVisualSlab("QuiapoUnderpass_AsphaltWalkway", tUnderpass,
            new Vector3(34.3f, -1.82f, 15.70f), new Vector3(5.60f, 0.12f, 10.60f),
            GetMat("M_BRANCH_Tile_Asphalt2026_V2"), 1.2f, 6, 0.24f);
        // East subway-tiled retaining wall along the open middle-third section (keeps East wall cleanly tiled!)
        SpawnVisualSlab("QuiapoUnderpass_EastRetainingWall_Mid", tUnderpass,
            new Vector3(37.45f, -0.45f, 15.70f), new Vector3(0.45f, 2.80f, 6.60f),
            GetMat("M_BRANCH_Tile_ConcreteSubway_V2"), 1.0f, 5, 0.22f);
        SpawnFbx("SM_2026_QuiapoUnderpass_PortalHood", tUnderpass, new Vector3(34.3f, 0.00f, 10.6f), 0f,   new Vector3(1.12f, 1.0f, 1.15f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.25f);
        SpawnFbx("SM_2026_QuiapoUnderpass_PortalHood", tUnderpass, new Vector3(34.3f, 0.00f, 20.8f), 180f, new Vector3(1.12f, 1.0f, 1.15f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.25f);
        SpawnFbx("SM_2026_QuiapoUnderpass_Stairwell", tUnderpass, new Vector3(34.3f, -1.80f, 11.2f), 180f, new Vector3(1.04f, 1.0f, 0.96f), s_LayerDefault, true, 1.0f, 5, 0.50f, 0.25f);
        SpawnFbx("SM_2026_QuiapoUnderpass_Stairwell", tUnderpass, new Vector3(34.3f, -1.80f, 20.4f), 0f,   new Vector3(1.04f, 1.0f, 0.96f), s_LayerDefault, true, 1.0f, 5, 0.50f, 0.25f);
        SpawnFbx("SM_2026_QuiapoUnderpass_OpenParapet", tUnderpass, new Vector3(30.65f, 0.36f, 15.7f), 90f, new Vector3(1.22f, 1.0f, 1.0f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.20f);

        // I. Corrugated Filipino Steel Rolap Shutters on B Avenida & Sangang-Daan East 1F Shopfront Bays (replaces glossy subway tile bays in Shot5 & Shot1!)
        float[] avenidaWestRolapZs = { -16.8f, -12.6f, -8.4f, -4.2f };
        foreach (float rz in avenidaWestRolapZs)
            SpawnFbx("SM_2026_RCShopfront_ClosedRolap", tLrt, new Vector3(16.10f, 0.00f, rz), -90f, new Vector3(0.92f, 1.0f, 1.0f), s_LayerDefault, true, 0.8f, 4, 0.48f, 0.26f);
        float[] avenidaEastRolapZs = { -20.0f, -15.8f, -11.6f, -7.4f, -3.2f, 1.0f };
        foreach (float rz in avenidaEastRolapZs)
            SpawnFbx("SM_2026_RCShopfront_ClosedRolap", tLrt, new Vector3(29.55f, 0.00f, rz), 90f, new Vector3(0.92f, 1.0f, 1.0f), s_LayerDefault, true, 0.8f, 5, 0.52f, 0.26f);
        // Also cover East 2026 Sangang-Daan front bays cleanly in Shot1 right!
        SpawnFbx("SM_2026_RCShopfront_ClosedRolap", tLrt, new Vector3(9.1f, 0.00f, -14.22f), 0f, new Vector3(0.95f, 1.0f, 1.0f), s_LayerDefault, true, 0.8f, 4, 0.50f, 0.24f);
        SpawnFbx("SM_2026_RCShopfront_ClosedRolap", tLrt, new Vector3(13.3f, 0.00f, -14.22f), 0f, new Vector3(0.95f, 1.0f, 1.0f), s_LayerDefault, true, 0.8f, 5, 0.48f, 0.24f);
    }

    // -------------------------------------------------------------------------
    // 4. SWAP LANDMARKS, FLAGSHIP VEHICLES, COVERS & DESTRUCTIBLE SHUTTERS
    // -------------------------------------------------------------------------

    private static void SwapLandmarksVehiclesCoversAndShutters(Transform tLandmarks, Transform tCovers)
    {
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");

        // Hide ALL greybox Vehicles_Landmarks meshes (keep exact colliders!)
        if (geoRoot != null)
        {
            Transform vl = geoRoot.transform.Find("Geo_VehiclesAndLandmarks");
            if (vl != null)
            {
                foreach (var mr in vl.GetComponentsInChildren<MeshRenderer>(true))
                    mr.enabled = false;
            }
        }

        // Flagship Landmarks & Vehicles (1:1 exact coordinates & facing verified against v2_fbx_unity_bounds.txt!)
        // Binondo Church Facade: local front faces -Z at yaw=0 -> sits behind A Site facing SOUTH into golden Manila sunset!
        SpawnFbx("SM_Landmark_BinondoChurch_Facade", tLandmarks, new Vector3(-24.6f, 0.36f, 36.8f), 0f, Vector3.one, s_LayerDefault, true, 1.1f, 0, 0.52f, 0.22f);
        // 24m 5-Tier Tapering Octagonal Binondo Bell Tower!
        SpawnFbx("SM_Landmark_BinondoBellTower_24m", tLandmarks, new Vector3(-14.8f, 0.36f, 38.6f), 0f, Vector3.one, s_LayerDefault, true, 1.0f, 1, 0.50f, 0.22f);
        // A Site Baroque Fountain (0.85m crouch rim + 2.55m spire + golden dusk water disc!)
        GameObject fountain = SpawnFbx("SM_Landmark_BaroqueFountain_A", tLandmarks, new Vector3(-24.6f, 0.36f, 17.5f), 0f, Vector3.one, s_LayerDefault, true, 1.4f, 0, 0.52f, 0.20f);
        if (fountain != null)
        {
            // Remap fountain water sub-slot specifically to shimmering golden Manila Bay water shader!
            foreach (var mr in fountain.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material[] ms = mr.sharedMaterials;
                for (int k = 0; k < ms.Length; k++)
                {
                    if (ms[k] != null && ms[k].name.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0)
                        ms[k] = GetMat("M_BRANCH_Vista_ManilaBayWater_V2");
                }
                mr.sharedMaterials = ms;
            }
        }

        // Flagship Hero Vehicles (4.1k 1896 Tranvia & 3.6k Sarao Jeepney!)
        SpawnFbx("SM_Hero_Tranvia_1896", tLandmarks, new Vector3(-25.4f, 0.00f, -4.6f), -11.0f, Vector3.one, s_LayerDefault, true, 1.4f, 0, 0.50f, 0.16f);
        SpawnFbx("SM_Hero_Jeepney_Sarao", tLandmarks, new Vector3(18.6f, 0.00f, -7.8f),   4.0f, Vector3.one, s_LayerDefault, true, 1.4f, 0, 0.50f, 0.16f);

        // Tactical Covers: hide greybox cubes that have dedicated 3D FBXs + disable ALL double-scaled _OpenTopRail child visuals!
        if (geoRoot != null)
        {
            Transform covers = geoRoot.transform.Find("Geo_Covers");
            if (covers != null)
            {
                for (int i = 0; i < covers.childCount; i++)
                {
                    GameObject go = covers.GetChild(i).gameObject;
                    // Disable ALL greybox _OpenTopRail children (replaced 1:1 by real 3D Azotea/Concourse/Footbridge/Underpass kits!)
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
                        n.IndexOf("NorthAnchor", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        mr.enabled = false;
                        continue;
                    }

                    // Keep Gate-1 tactical privacy screens & Azotea/Concourse parapets textured cleanly in V2 stone/concrete!
                    bool is1896 = n.IndexOf("AAzotea", StringComparison.OrdinalIgnoreCase) >= 0 || go.transform.position.x < -5f;
                    mr.sharedMaterial = is1896 ? GetMat("M_BRANCH_Trim1896_V2") : GetMat("M_BRANCH_Tile_ConcreteSubway_V2");
                    SetLightmapScale(mr, 1.2f);
                    ApplyRsuv(go, is1896 ? 1 : 4, 0.50f, 0.25f);
                }
            }
        }

        // Spawn Dedicated 3D Tactical Covers (1:1 matched to Gate-1 cover centers & heights!)
        SpawnFbx("SM_Cover_A_CargoStack_2p45m", tCovers, new Vector3(-28.4f, 0.36f, 21.0f), 0f, Vector3.one, s_LayerDefault, true, 1.3f, 0, 0.50f, 0.20f);
        SpawnFbx("SM_Cover_A_ColonialKiosk_2p45m", tCovers, new Vector3(-20.2f, 0.36f, 12.6f), 0f, Vector3.one, s_LayerDefault, true, 1.3f, 1, 0.50f, 0.22f);
        SpawnFbx("SM_Cover_Mid_OctagonalKiosk_2p55m", tCovers, new Vector3(-0.2f, 0.00f, -0.5f), 0f, Vector3.one, s_LayerDefault, true, 1.3f, 0, 0.50f, 0.24f);
        SpawnFbx("SM_Cover_B_TicketKiosk_L_2p60m", tCovers, new Vector3(24.0f, 0.36f, 12.7f), 0f, new Vector3(1.15f, 1.0f, 1.05f), s_LayerDefault, true, 1.35f, 4, 0.50f, 0.22f);
        SpawnFbx("SM_Cover_Crouch_DPWHBarrier_0p85m", tCovers, new Vector3(20.7f, 0.36f, 12.2f), 0f, Vector3.one, s_LayerDefault, true, 1.2f, 4, 0.50f, 0.25f);
        SpawnFbx("SM_Cover_Crouch_DPWHBarrier_0p85m", tCovers, new Vector3(28.8f, 0.36f, 23.6f), 35f, new Vector3(0.80f, 1.0f, 1.0f), s_LayerDefault, true, 1.2f, 4, 0.50f, 0.25f);
        SpawnFbx("SM_Cover_Crouch_Planter_0p85m", tCovers, new Vector3(-0.2f, 0.00f, -21.0f), 0f, new Vector3(1.15f, 1.0f, 1.15f), s_LayerDefault, true, 2.4f, 0, 0.52f, 0.20f);
        SpawnFbx("SM_Cover_Crouch_Planter_0p85m", tCovers, new Vector3(-30.2f, 0.00f, -7.2f), 90f, Vector3.one, s_LayerDefault, true, 2.0f, 1, 0.50f, 0.20f);
        SpawnFbx("SM_Prop_ImprentaBarrels", tCovers, new Vector3(-13.6f, 0.00f, 2.4f), 45f, Vector3.one, s_LayerDefault, true, 1.1f, 0, 0.50f, 0.20f);
        SpawnFbx("SM_Prop_KarinderyaEscaparate", tCovers, new Vector3(8.7f, 0.00f, -1.05f), 0f, new Vector3(1.85f, 0.48f, 0.80f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.20f);
        SpawnFbx("SM_Prop_KarinderyaEscaparate", tCovers, new Vector3(12.9f, 0.00f, -1.05f), 0f, new Vector3(1.85f, 0.48f, 0.80f), s_LayerDefault, true, 1.0f, 4, 0.50f, 0.20f);

        // Swap the 3 Destructible Shutters in-place onto their live BranchDestructibleShutter components!
        BranchDestructibleShutter[] shutters = UnityEngine.Object.FindObjectsByType<BranchDestructibleShutter>();
        foreach (BranchDestructibleShutter sh in shutters)
        {
            MeshRenderer greyMr = sh.GetComponent<MeshRenderer>();
            if (greyMr != null) greyMr.enabled = false;

            bool isImprenta = sh.name.IndexOf("Imprenta", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isEastKar  = sh.name.IndexOf("East", StringComparison.OrdinalIgnoreCase) >= 0;
            string fbxName  = isImprenta ? "SM_1896_ImprentaShutter_4p2m" : "SM_2026_RCShopfront_ClosedRolap";

            // Place child visual aligned flush with ground y = bottom of shutter box
            Vector3 shPos = sh.transform.position;
            Vector3 shSize = sh.transform.localScale;
            float yFloor = shPos.y - shSize.y * 0.5f;
            float yaw = isEastKar ? 90f : 0f;
            float widthM = isEastKar ? shSize.z : shSize.x;

            GameObject visRoot = new GameObject("Visual_" + fbxName);
            visRoot.transform.SetParent(sh.transform.parent, false);
            visRoot.transform.position = new Vector3(shPos.x, yFloor, shPos.z);
            visRoot.transform.rotation = Quaternion.Euler(0f, yaw, 0f);

            GameObject inst = SpawnFbx(fbxName, visRoot.transform, new Vector3(shPos.x, yFloor, shPos.z), yaw,
                new Vector3(widthM / 4.2f, shSize.y / 3.4f, 1.0f), s_LayerDefault, false, 1.0f, isImprenta ? 0 : 4, 0.50f, 0.24f);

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
    // 5. STREETS, CURBS, CAPE-GAUGE TRANVIA RAILS, MICRO-PROPS & MERALCO CABLES
    // -------------------------------------------------------------------------

    private static void PlaceStreetsCurbsRailsAndProps(Transform tStreets, Transform tProps)
    {
        // A. Flush 1,067mm Cape-Gauge 1896 Tranvia Tracks running Sangang-Daan -> Calle Escolta -> A Site Apron!
        SpawnFbx("SM_1896_TranviaTrack_AsphaltSeam", tStreets, new Vector3(-22.8f, 0.01f, -16.0f), -14f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-23.7f, 0.01f, -12.0f), -12f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-24.6f, 0.01f,  -8.1f), -11f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-25.4f, 0.01f,  -4.2f), -11f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Curve15",     tStreets, new Vector3(-25.8f, 0.01f,  -0.3f),  -6f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-25.4f, 0.01f,   3.6f),  -2f, Vector3.one, s_LayerDefault, true, 0.9f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-25.2f, 0.37f,   9.0f),   0f, Vector3.one, s_LayerDefault, true, 1.0f, 0, 0.5f, 0.20f);
        SpawnFbx("SM_1896_TranviaTrack_Straight4m",  tStreets, new Vector3(-25.2f, 0.37f,  13.0f),   0f, Vector3.one, s_LayerDefault, true, 1.0f, 0, 0.5f, 0.20f);

        // B. Raised 0.18m Sidewalk Curbs: 1896 Granite along Calle Escolta, 2026 DPWH Yellow/Black & Red/White along B Avenida & Sangang-Daan!
        float[] escoltaCurbZs = { -22f, -18f, -14f, -10f, -6f, -2f, 2f };
        foreach (float cz in escoltaCurbZs)
        {
            SpawnFbx("SM_Street_CurbSidewalk_Granite4m", tStreets, new Vector3(-31.6f, 0.00f, cz), 90f, Vector3.one, s_LayerSmallProps, true, 0.7f, 0, 0.5f, 0.28f);
        }
        float[] avenidaCurbZs = { -22f, -18f, -14f, -10f, -6f, -2f, 2f };
        for (int i = 0; i < avenidaCurbZs.Length; i++)
        {
            string curbFbx = (i % 3 == 1) ? "SM_Street_CurbSidewalk_RedWhite4m" : "SM_Street_CurbSidewalk_DPWH_YellowBlack4m";
            SpawnFbx(curbFbx, tStreets, new Vector3(29.6f, 0.00f, avenidaCurbZs[i]), -90f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.28f);
        }
        SpawnFbx("SM_Street_CurbSidewalk_KanalGrate",  tStreets, new Vector3(29.4f, 0.00f, -12.0f), -90f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.32f);
        SpawnFbx("SM_Street_CurbSidewalk_KanalGrate",  tStreets, new Vector3(29.4f, 0.00f,   0.0f), -90f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.32f);
        // B2. Flush 1896 Granite Heritage Time-Fork Seam Divider along X=-1.0 in Sangang-Daan (replaces ruler-straight texture seam in Shot1!)
        float[] seamZs = { -34.0f, -30.0f, -26.0f, -22.0f, -18.0f, -14.0f };
        foreach (float sz in seamZs)
        {
            SpawnFbx("SM_Street_CurbSidewalk_Granite4m", tStreets, new Vector3(-1.0f, -0.145f, sz), 90f, new Vector3(1.0f, 1.0f, 0.85f), s_LayerSmallProps, true, 0.7f, 0, 0.5f, 0.22f);
        }

        // C. Meralco Octagonal Utility Poles + Bold Overhead Catenary Cable Spans (pivot Y=0 -> cables at +4.35..+7.61m >= +4.2m!)
        SpawnFbx("SM_Prop_MeralcoPole_10m", tProps, new Vector3(14.8f, 0.0f, -16.8f),   0f, Vector3.one, s_LayerDefault, true, 0.7f, 4, 0.5f, 0.24f);
        SpawnFbx("SM_Prop_MeralcoPole_10m", tProps, new Vector3(29.0f, 0.0f, -11.5f), 180f, Vector3.one, s_LayerDefault, true, 0.7f, 4, 0.5f, 0.24f);
        SpawnFbx("SM_Prop_MeralcoPole_10m", tProps, new Vector3(29.0f, 0.0f,   2.0f), 180f, Vector3.one, s_LayerDefault, true, 0.7f, 4, 0.5f, 0.24f);
        SpawnFbx("SM_Prop_MeralcoPole_10m", tProps, new Vector3( 5.6f, 0.0f,  -5.2f),  90f, Vector3.one, s_LayerDefault, true, 0.7f, 4, 0.5f, 0.24f);
        SpawnFbx("SM_Prop_MeralcoPole_10m", tProps, new Vector3(18.5f, 0.0f, -24.5f),  45f, Vector3.one, s_LayerDefault, true, 0.7f, 4, 0.5f, 0.24f);

        // NOTE: SM_Prop_MeralcoCableSpan_12m has local min.y=+4.35, max.y=+7.61 -> spawn at world Y=0.0!
        SpawnFbx("SM_Prop_MeralcoCableSpan_12m", tProps, new Vector3(22.0f, 0.0f, -14.0f), 65f, Vector3.one, s_LayerSmallProps, false, 0.4f, 4, 0.5f, 0.10f);
        SpawnFbx("SM_Prop_MeralcoCableSpan_12m", tProps, new Vector3(29.0f, 0.0f,  -4.8f), 90f, Vector3.one, s_LayerSmallProps, false, 0.4f, 4, 0.5f, 0.10f);
        SpawnFbx("SM_Prop_MeralcoCableSpan_12m", tProps, new Vector3(10.2f, 0.0f, -11.0f), 38f, Vector3.one, s_LayerSmallProps, false, 0.4f, 4, 0.5f, 0.10f);
        SpawnFbx("SM_Prop_MeralcoCableSpan_12m", tProps, new Vector3(16.8f, 0.0f, -20.5f), 25f, Vector3.one, s_LayerSmallProps, false, 0.4f, 4, 0.5f, 0.10f);

        // D. 1896 Heritage Street Lamps & Hanging Capiz Farols (Warm Colonial Silhouettes!)
        Vector3[] lamps =
        {
            new Vector3(-19.0f, 0.00f, -11.0f),
            new Vector3(-30.5f, 0.00f, -18.5f),
            new Vector3(-18.2f, 0.36f,  23.8f),
            new Vector3(-30.6f, 0.36f,  10.0f),
            new Vector3(-11.2f, 0.00f, -24.0f),
            new Vector3(-19.5f, 0.00f,  31.2f)
        };
        float[] lampYaws = { 90f, -90f, 180f, -90f, 0f, 90f };
        for (int i = 0; i < lamps.Length; i++)
            SpawnFbx("SM_Prop_HeritageLamp_1896", tProps, lamps[i], lampYaws[i], Vector3.one, s_LayerSmallProps, true, 0.7f, 0, 0.5f, 0.15f);

        Vector3[] farols =
        {
            new Vector3(-34.2f, 3.15f, 13.8f),
            new Vector3(-34.2f, 3.15f, 18.6f),
            new Vector3(-15.7f, 3.10f,  2.4f),
            new Vector3(-13.6f, 3.25f, -2.4f)
        };
        foreach (Vector3 fp in farols)
            SpawnFbx("SM_Prop_CapizFarol_Hanging", tProps, fp, 0f, Vector3.one, s_LayerSmallProps, false, 0.5f, 0, 0.5f, 0.05f);

        // E. Authentic Manila Street Life Vignettes (Blue Trapal, Caged Window ACs, Monobloc Stacks, Soda Crates, Barrels!)
        SpawnFbx("SM_Prop_TrapalCanopy_Blue", tProps, new Vector3(12.5f, 2.85f, -24.0f),  0f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.22f);
        SpawnFbx("SM_Prop_TrapalCanopy_Blue", tProps, new Vector3(28.5f, 2.95f,  -8.0f), -90f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.22f);
        SpawnFbx("SM_Prop_TrapalCanopy_Blue", tProps, new Vector3( 7.6f, 2.85f,  -6.5f),  0f, Vector3.one, s_LayerSmallProps, true, 0.7f, 4, 0.5f, 0.22f);

        // Caged Window ACs mounted cleanly at Band 3 (Y=3.2..5.4m) on 2026 RC facades!
        Vector3[] acPos =
        {
            new Vector3(15.6f, 3.4f,  -8.5f),
            new Vector3(29.6f, 4.4f, -15.5f),
            new Vector3(29.6f, 4.4f,  -2.5f),
            new Vector3( 6.4f, 4.2f,   3.5f),
            new Vector3(16.0f, 4.4f,  21.5f),
            new Vector3(24.0f, 4.2f, -26.2f)
        };
        float[] acYaws = { 90f, -90f, -90f, -90f, 180f, 0f };
        for (int i = 0; i < acPos.Length; i++)
            SpawnFbx("SM_Prop_WindowAC_Caged", tProps, acPos[i], acYaws[i], Vector3.one, s_LayerSmallProps, true, 0.5f, 4, 0.5f, 0.20f);

        // Ground-hugging Manila micro-vignettes tucked flush against walls (never blocking lanes!)
        SpawnFbx("SM_Prop_MonoblocStack",  tProps, new Vector3( 17.5f, 0.00f, -25.0f), 20f, Vector3.one, s_LayerSmallProps, true, 0.6f, 4, 0.5f, 0.18f);
        SpawnFbx("SM_Prop_MonoblocStack",  tProps, new Vector3( 10.6f, 0.00f,  -6.1f), -15f, Vector3.one, s_LayerSmallProps, true, 0.6f, 4, 0.5f, 0.18f);
        SpawnFbx("SM_Prop_SodaCrateStack", tProps, new Vector3( 14.5f, 0.00f,  -6.2f),  0f, Vector3.one, s_LayerSmallProps, true, 0.6f, 4, 0.5f, 0.20f);
        SpawnFbx("SM_Prop_SodaCrateStack", tProps, new Vector3( 28.6f, 0.00f, -17.0f), 85f, Vector3.one, s_LayerSmallProps, true, 0.6f, 4, 0.5f, 0.20f);
        SpawnFbx("SM_Prop_ImprentaBarrels",tProps, new Vector3(-30.8f, 0.00f, -14.2f), 15f, Vector3.one, s_LayerSmallProps, true, 0.7f, 0, 0.5f, 0.22f);
        SpawnFbx("SM_Prop_ImprentaBarrels",tProps, new Vector3(-36.2f, 0.36f,  23.2f), -30f, Vector3.one, s_LayerSmallProps, true, 0.7f, 0, 0.5f, 0.22f);
    }

    // -------------------------------------------------------------------------
    // 6. MOUNT ALL 11 3D BEVELED MANILA SIGNBOARDS (FROM SM_Prop_SignBoard_3D_Kit)
    // -------------------------------------------------------------------------

    private static void PlaceAll3DSignboards(Transform tSigns)
    {
        // Note: Sign3D_* local front faces +Z -> yaw=180 faces South (-Z toward Attackers), yaw=0 faces North (+Z), yaw=90 faces East (+X), yaw=-90 faces West (-X)!
        var placements = new (string meshName, Vector3 pos, float yaw, float scale)[]
        {
            ("Sign3D_IMPRENTA",         new Vector3(-15.7f, 3.65f,   4.35f),   0f, 1.15f),
            ("Sign3D_BOTICA",           new Vector3(-18.5f, 3.85f,  -9.80f), -90f, 1.10f),
            ("Sign3D_SASTRERIA",        new Vector3(-31.3f, 3.85f,  -1.20f),  90f, 1.10f),
            ("Sign3D_CALLE_ESCOLTA",    new Vector3(-18.4f, 3.45f, -14.55f), 180f, 1.05f),
            ("Sign3D_PLAZA_STA_CRUZ",   new Vector3(-24.6f, 3.90f,  26.10f), 180f, 1.15f),
            ("Sign3D_KARINDERYA",       new Vector3( 10.8f, 3.70f,  -0.75f), 180f, 1.15f),
            ("Sign3D_LRT1_CARRIEDO",    new Vector3( 20.2f, 4.10f,   4.35f), 180f, 0.68f),
            ("Sign3D_QUIAPO_UNDERPASS", new Vector3( 34.3f, 2.35f,   8.65f), 180f, 1.10f),
            ("Sign3D_QUIAPO_UNDERPASS", new Vector3( 34.3f, 2.35f,  22.75f),   0f, 1.10f),
            ("Sign3D_BAWAL_TUMAWID",    new Vector3(  0.0f, 4.85f,  12.75f), 180f, 1.10f),
            ("Sign3D_A_SITE_PLAQUE",    new Vector3(-31.32f, 2.55f, 16.20f),  90f, 1.25f),
            ("Sign3D_A_SITE_PLAQUE",    new Vector3(-16.95f, 2.40f, 16.50f), -90f, 1.25f),
            ("Sign3D_B_SITE_PLAQUE",    new Vector3( 23.8f, 2.55f,  11.30f), 180f, 1.25f),
            ("Sign3D_B_SITE_PLAQUE",    new Vector3( 16.55f, 2.55f, 16.50f),  90f, 1.25f),
        };

        Material signMat = GetMat("M_BRANCH_Signage_V2");
        Material microMat = GetMat("M_BRANCH_MicroProps_V2");

        foreach (var p in placements)
        {
            if (!s_SubMeshCache.TryGetValue(p.meshName, out Mesh mesh) || mesh == null) continue;
            GameObject go = new GameObject(p.meshName);
            go.transform.SetParent(tSigns, false);
            go.transform.position = p.pos;
            go.transform.rotation = Quaternion.Euler(0f, p.yaw, 0f);
            go.transform.localScale = Vector3.one * p.scale;
            go.layer = s_LayerSmallProps;

            var mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            if (mesh.subMeshCount >= 2)
                mr.sharedMaterials = new[] { microMat, signMat };
            else
                mr.sharedMaterial = signMat;
            mr.shadowCastingMode = ShadowCastingMode.On;
            SetLightmapScale(mr, 0.8f);
            ConfigureStaticFlags(go, contributeGI: true, occluder: false, occludee: true);
            s_SignCount++;
        }
    }

    // -------------------------------------------------------------------------
    // 7. SCATTER ~55 ZERO-DBUFFER OFFSET DECALS (1 SINGLE SETPASS FOR ENTIRE MAP!)
    // -------------------------------------------------------------------------

    private static void PlaceWeatheringAndTacticalDecals(Transform tDecals)
    {
        Material decalMat = GetMat("M_BRANCH_Weathering_Decals_V2");

        // A. Ground Decals (laid flat on ground at y + 0.015m -> zero z-fighting thanks to shader Offset -1, -1!)
        var groundDecals = new (string meshName, Vector3 pos, float yaw, float scale)[]
        {
            // Site A & Site B crisp painted tactical stencils!
            ("Decal_SiteA_Stencil",   new Vector3(-24.6f, 0.375f, 13.0f),  0f, 2.4f),
            ("Decal_SiteA_Stencil",   new Vector3(-28.0f, 0.375f, 17.5f), 90f, 2.0f),
            ("Decal_SiteB_Stencil",   new Vector3( 23.8f, 0.375f, 16.4f),  0f, 2.4f),
            ("Decal_SiteB_Stencil",   new Vector3( 27.6f, 0.375f, 14.2f), -90f, 2.0f),

            // Iconic Jeepney oil drip underneath Sarao Jeepney + Tranvia grease stains!
            ("Decal_OilDrip_Jeepney", new Vector3( 18.6f, 0.015f, -7.8f),   4f, 2.2f),
            ("Decal_OilDrip_Jeepney", new Vector3( 22.8f, 0.015f, -2.0f),  15f, 1.5f),
            ("Decal_OilDrip_Jeepney", new Vector3(-25.4f, 0.015f, -4.6f), -11f, 1.8f),

            // Manila Pedestrian Crosswalk bars & subtle organic asphalt patches (no giant sharp dark rectangles in Shot1!)
            ("Decal_CrosswalkBars",   new Vector3( -0.8f, 0.015f, -17.5f),  0f, 2.4f),
            ("Decal_AsphaltPatch_A",  new Vector3( -1.2f, 0.016f, -23.8f), 14f, 1.35f),
            ("Decal_AsphaltPatch_B",  new Vector3( -0.7f, 0.016f, -28.8f), -18f, 1.40f),
            ("Decal_AsphaltPatch_A",  new Vector3( -1.1f, 0.016f, -33.2f), 22f, 1.30f),
            ("Decal_CrosswalkBars",   new Vector3( 22.8f, 0.015f, -15.5f),  0f, 2.2f),
            ("Decal_CrosswalkBars",   new Vector3( 22.5f, 0.015f,   3.2f),  0f, 2.0f),
            ("Decal_CrosswalkBars",   new Vector3( -0.4f, 0.015f, -10.5f),  0f, 1.9f),

            // Subtle weathered patches breaking up repetition across Avenida, Mid, Sangang-Daan & A Plaza
            ("Decal_AsphaltPatch_A",  new Vector3(  6.2f, 0.015f, -25.0f), 18f, 1.30f),
            ("Decal_AsphaltPatch_B",  new Vector3( 16.5f, 0.015f, -19.5f), -8f, 1.45f),
            ("Decal_AsphaltPatch_A",  new Vector3( 23.2f, 0.015f, -10.2f), 25f, 1.50f),
            ("Decal_AsphaltPatch_B",  new Vector3( 21.0f, 0.015f,   0.5f), 90f, 1.40f),
            ("Decal_AsphaltPatch_A",  new Vector3( -1.5f, 0.015f,   4.5f), 40f, 1.45f),
            ("Decal_AsphaltPatch_B",  new Vector3(  2.5f, 0.015f,  10.8f), -20f, 1.35f),
            ("Decal_AsphaltPatch_A",  new Vector3(  8.0f, 0.015f,  31.5f),  5f, 1.55f),
            ("Decal_AsphaltPatch_B",  new Vector3(-11.0f, 0.015f, -26.0f), 32f, 1.35f),
            ("Decal_AsphaltPatch_A",  new Vector3(-23.0f, 0.015f, -12.5f), -14f, 1.35f),
            ("Decal_AsphaltPatch_B",  new Vector3(-22.2f, 0.375f,  19.5f), 18f, 1.35f),
            ("Decal_AsphaltPatch_A",  new Vector3(-27.2f, 0.375f,  11.8f), 75f, 1.30f),
            ("Decal_AsphaltPatch_B",  new Vector3( 26.2f, 0.375f,  18.5f), -35f, 1.35f),

            // Storm-drain Kanal grates at street gutters
            ("Decal_KanalGrate",      new Vector3(-30.2f, 0.015f,  -2.5f), 90f, 1.3f),
            ("Decal_KanalGrate",      new Vector3(-19.2f, 0.015f,  -8.0f), 90f, 1.3f),
            ("Decal_KanalGrate",      new Vector3( 28.4f, 0.015f,  -6.5f), 90f, 1.3f),
            ("Decal_KanalGrate",      new Vector3( 16.8f, 0.015f, -11.5f), 90f, 1.3f),
        };

        foreach (var d in groundDecals)
            SpawnDecalQuad(d.meshName, tDecals, d.pos, Quaternion.Euler(0f, d.yaw, 0f), d.scale, decalMat, isGround: true);

        // B. Wall Weathering Decals (Monsoon Rain Streaks & Peeled Ladrillo/Adobe/CHB Plaster along 1896 & 2026 street walls!)
        var wallDecals = new (string meshName, Vector3 pos, float yaw, float scale)[]
        {
            // 1896 Calle Escolta & A Site colonial plaster peel + monsoon streaks (tucked flush against BayA/BayB 1F masonry!)
            ("Decal_Peel_1896_Ladrillo", new Vector3(-31.76f, 1.5f, -12.0f),  90f, 1.8f),
            ("Decal_Peel_1896_Adobe",    new Vector3(-31.76f, 1.4f,  -3.5f),  90f, 1.9f),
            ("Decal_RainStreak_01",      new Vector3(-31.76f, 3.5f,  -7.5f),  90f, 2.0f),
            ("Decal_Peel_1896_Ladrillo", new Vector3(-18.44f, 1.4f,  -9.0f), -90f, 1.8f),
            ("Decal_RainStreak_02",      new Vector3(-18.44f, 3.6f, -11.5f), -90f, 2.0f),
            ("Decal_Peel_1896_Adobe",    new Vector3(-37.95f, 1.8f,  15.0f),  90f, 2.3f),
            ("Decal_RainStreak_03",      new Vector3(-37.95f, 3.6f,  20.0f),  90f, 2.2f),
            ("Decal_Peel_1896_Ladrillo", new Vector3(-16.95f, 2.0f,  23.5f), -90f, 1.9f),
            ("Decal_Peel_1896_Adobe",    new Vector3(-12.50f, 1.6f,   7.0f), -90f, 1.8f),
            ("Decal_RainStreak_04",      new Vector3( -7.85f, 3.4f,  -9.5f),  90f, 2.1f),
            ("Decal_Peel_1896_Ladrillo", new Vector3( -5.00f, 1.7f, -37.9f), 180f, 2.2f),

            // 2026 B Avenida, Mid Arcade & LRT Piers monsoon streaks + CHB concrete peel
            ("Decal_Peel_2026_CHB_A",    new Vector3( 29.65f, 1.6f, -13.0f), -90f, 2.1f),
            ("Decal_RainStreak_05",      new Vector3( 29.65f, 4.1f,  -5.5f), -90f, 2.3f),
            ("Decal_Peel_2026_CHB_B",    new Vector3( 29.65f, 1.7f,   1.0f), -90f, 2.0f),
            ("Decal_RainStreak_01",      new Vector3( 15.95f, 3.8f, -10.5f),  90f, 2.1f),
            ("Decal_Peel_2026_CHB_A",    new Vector3(  6.65f, 1.5f, -10.0f), -90f, 1.9f),
            ("Decal_RainStreak_02",      new Vector3(  6.05f, 3.5f,   4.5f), -90f, 2.1f),
            ("Decal_Peel_2026_CHB_B",    new Vector3( 17.75f, 1.8f,  24.0f),  90f, 1.9f),
            ("Decal_RainStreak_03",      new Vector3( 37.65f, 1.0f,  14.5f), -90f, 2.2f),
            ("Decal_RainStreak_04",      new Vector3( 37.65f, 1.0f,  18.5f), -90f, 2.2f),
            ("Decal_Peel_2026_CHB_A",    new Vector3(  8.00f, 1.6f,  37.35f),  0f, 2.2f),
            ("Decal_RainStreak_05",      new Vector3( 23.80f, 3.2f,  19.50f),  0f, 1.8f),
        };

        foreach (var d in wallDecals)
            SpawnDecalQuad(d.meshName, tDecals, d.pos, Quaternion.Euler(0f, d.yaw, 0f), d.scale, decalMat, isGround: false);
    }

    private static void SpawnDecalQuad(string meshName, Transform parent, Vector3 pos, Quaternion rot, float scale, Material mat, bool isGround)
    {
        if (!s_SubMeshCache.TryGetValue(meshName, out Mesh mesh) || mesh == null) return;
        GameObject go = new GameObject(meshName);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        // Inspect mesh bounds to determine if this decal mesh was authored horizontal (XZ) or vertical (XY)
        Bounds b = mesh.bounds;
        bool meshIsHorizontal = b.size.y < 0.15f;
        if (isGround && !meshIsHorizontal)
            go.transform.rotation = rot * Quaternion.Euler(90f, 0f, 0f);
        else if (!isGround && meshIsHorizontal)
            go.transform.rotation = rot * Quaternion.Euler(-90f, 0f, 0f);
        else
            go.transform.rotation = rot;

        go.transform.localScale = Vector3.one * scale;
        go.layer = s_LayerDecals;

        var mf = go.AddComponent<MeshFilter>();
        mf.sharedMesh = mesh;
        var mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = ShadowCastingMode.Off;
        mr.receiveShadows = true;
        ConfigureStaticFlags(go, contributeGI: false, occluder: false, occludee: true);
        s_DecalCount++;
    }

    // -------------------------------------------------------------------------
    // 8. SPHERICAL-NORMAL FOLIAGE & MANILA BAY SKYLINE VISTA
    // -------------------------------------------------------------------------

    private static void PlaceFoliageAndManilaBayVista(Transform tFoliage)
    {
        // Mango Trees (Spherical Custom Normals -> soft painterly canopy!) framing A Site, Estero & Sangang-Daan West!
        SpawnFbx("SM_Foliage_ManilaMango_V2", tFoliage, new Vector3(-33.2f, 0.36f, 29.8f),  15f, Vector3.one * 1.15f, s_LayerFoliage, true, 0.6f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_ManilaMango_V2", tFoliage, new Vector3(-34.8f, 0.00f, -28.0f), 70f, Vector3.one * 1.25f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_ManilaMango_V2", tFoliage, new Vector3(-29.5f, 0.00f,  38.5f), 140f, Vector3.one * 1.20f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);

        // Tropical Manila Palms flanking Defender Spawn, Sangang-Daan Time-Fork & B Vista!
        SpawnFbx("SM_Foliage_PalmCluster_V2", tFoliage, new Vector3(-10.5f, 0.00f,  36.0f),  30f, Vector3.one * 1.10f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_PalmCluster_V2", tFoliage, new Vector3( 14.5f, 0.00f,  36.2f), 115f, Vector3.one * 1.05f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_PalmCluster_V2", tFoliage, new Vector3( -8.5f, 0.00f, -35.8f),  65f, Vector3.one * 1.00f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_PalmCluster_V2", tFoliage, new Vector3( 18.0f, 0.00f, -35.8f), 200f, Vector3.one * 1.12f, s_LayerFoliage, true, 0.5f, 0, 0.5f, 0f);

        // Bougainvillea Alcove Terracotta Pots (1.05m H -> ZERO rooftop 2m palayok!)
        SpawnFbx("SM_Foliage_BougainvilleaPaso_V2", tFoliage, new Vector3(-15.6f, 3.80f, 20.1f),   0f, Vector3.one, s_LayerFoliage, true, 0.7f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_BougainvilleaPaso_V2", tFoliage, new Vector3(-30.6f, 0.36f, 24.4f),  40f, Vector3.one, s_LayerFoliage, true, 0.7f, 0, 0.5f, 0f);
        SpawnFbx("SM_Foliage_BougainvilleaPaso_V2", tFoliage, new Vector3(-19.2f, 0.00f, -13.6f), 80f, Vector3.one, s_LayerFoliage, true, 0.7f, 0, 0.5f, 0f);
        // Move Sangang-Daan bougainvillea pot to ground alcove (Y=0.00m) so ZERO stacked props enter banned 1.35..2.25m cover zone!
        SpawnFbx("SM_Foliage_BougainvilleaPaso_V2", tFoliage, new Vector3( -7.6f, 0.00f, -20.8f), 15f, Vector3.one * 0.90f, s_LayerFoliage, true, 0.7f, 0, 0.5f, 0f);

        // Manila Bay Golden Dusk Water & Makati/Binondo Horizon Skyline Ring (R=165..340m, melts into BranchApplyHeightFog!)
        GameObject vista = SpawnFbx("SM_Vista_ManilaBay_Skyline_V2", tFoliage, Vector3.zero, 0f, Vector3.one, s_LayerDefault, false, 0f, 0, 0.5f, 0f);
        if (vista != null)
        {
            foreach (var mr in vista.GetComponentsInChildren<MeshRenderer>(true))
            {
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveShadows = false;
                mr.sharedMaterial = GetMat("M_BRANCH_Vista_Skyline_V2");
            }
        }
    }

    // -------------------------------------------------------------------------
    // 9. UPGRADE BUY BARRIERS, PLAYER HERO LOCAL-FADE MATERIAL, ANIMATOR & HUD
    // -------------------------------------------------------------------------

    private static void UpgradeBuyBarriersPlayerAndHud()
    {
        Material v2Barrier = GetMat("M_BRANCH_BuyBarrier_V2");
        GameObject geoRoot = GameObject.Find("BRANCH_V2_World");
        if (geoRoot != null)
        {
            Transform barParent = geoRoot.transform.Find("BuyBarriers");
            if (barParent != null)
            {
                for (int i = 0; i < barParent.childCount; i++)
                {
                    GameObject bGo = barParent.GetChild(i).gameObject;
                    bGo.layer = s_LayerBuyBarrier;
                    MeshRenderer mr = bGo.GetComponent<MeshRenderer>();
                    if (mr != null)
                    {
                        mr.sharedMaterial = v2Barrier;
                        mr.shadowCastingMode = ShadowCastingMode.Off;
                    }
                    bool isDef = bGo.name.IndexOf("Red", StringComparison.OrdinalIgnoreCase) >= 0;
                    var rsuv = bGo.GetComponent<RendererUserValueAuthoring>() ?? bGo.AddComponent<RendererUserValueAuthoring>();
                    rsuv.SetBuyBarrierTeam(isDef);
                }
            }
        }

        // Upgrade Local Player Heroes to M_<Hero>_LocalFade.mat (enables RSUV b3..7 Bayer 4x4 close-cam fade!) + V2 AOCs
        DeadlockHeroController heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        if (heroCtrl != null && heroCtrl.heroVisualInstances != null)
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
            }
        }
        // Also ensure every child Animator under Player_Hero_V2 has its matching AOC bound!
        if (heroCtrl != null)
        {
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

        // Apply V2 Polish Material Tweaks:
        // 1. Cool Periwinkle-Indigo Twilight Shadow Floor (#4B5994 @ 0.31) across all V2 env & decal mats (Ascent Mobile contrast!)
        // 2. Reflective Golden-Slate Dusk Water on A Site Fountain (zero 95% white HDR clipping!)
        // 3. Softened Decal alpha + unified _NORMALMAP keyword on MicroProps & Signage (saves SetPass calls!)
        foreach (var kv in s_MatMap)
        {
            Material m = kv.Value;
            if (m == null || m.shader == null) continue;
            if (m.HasProperty("_ShadowFloorColor"))
                m.SetColor("_ShadowFloorColor", Hex("#4B5994"));
            if (m.HasProperty("_ShadowFloorStrength"))
                m.SetFloat("_ShadowFloorStrength", 0.31f);
            if (m.name == "M_BRANCH_Vista_ManilaBayWater_V2")
            {
                m.SetColor("_BaseColor", Hex("#3C4C66"));
                m.SetFloat("_Smoothness", 0.72f);
                m.SetFloat("_SpecIntensity", 0.32f);
                m.SetFloat("_EnvSpecIntensity", 0.45f);
            }
            if (m.name == "M_BRANCH_Weathering_Decals_V2" && m.HasProperty("_AlphaBoost"))
            {
                m.SetFloat("_AlphaBoost", 0.72f);
            }
            if (m.name == "M_BRANCH_MicroProps_V2" || m.name == "M_BRANCH_Signage_V2")
            {
                // Disable _NORMALMAP on null-bump materials per #108 B.3 (saves bandwidth on 85 renderers!)
                m.SetFloat("_UseNormalMap", 0.0f);
                m.SetFloat("_BumpScale", 0.0f);
                m.DisableKeyword("_NORMALMAP");
            }
            EditorUtility.SetDirty(m);
        }

        // Force-reimport 4 stale pre-08:05 textures per #108 B.1 so Android ASTC & mip rules are 100% locked!
        ForceReimportStaleTextures();

        // Serialize Gate-5 V2 HUD Atlas, 2D Minimap & Inter Font directly onto BranchMobileHudOverlay!
        BranchMobileHudOverlay hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        if (hud != null)
        {
            hud.hudAtlasTexture = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png");
            hud.minimapTexture = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png");
            hud.hudFont = AssetDatabase.LoadAssetAtPath<Font>("Assets/_Project/UI/Fonts/Inter-SemiBold.ttf");
            hud.minimapWorldHalfExtent = 48.0f;
            EditorUtility.SetDirty(hud);
        }

        // Ensure BranchPsoWarmup exists on Branch_GameSystems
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
                boot.fogStartDistance = 26f;
                boot.fogEndDistance = 195f;
                boot.fogBaseY = 0f;
                boot.fogHeightFalloff = 0.042f;
                boot.fogHorizonColor = Hex("#E8B594");
                boot.fogZenithColor = Hex("#7D779E");
                boot.fogMieIntensity = 0.30f;
                boot.PushHeightFogGlobals();
                EditorUtility.SetDirty(boot);
            }
        }
    }

    // -------------------------------------------------------------------------
    // 10. MANILA GOLDEN-HOUR DUSK LIGHTING, SPECULAR CUBEMAP, PRACTICALS, APV, UMBRA & NAVMESH
    // -------------------------------------------------------------------------

    private static void SetupManilaDuskLightingAndVolumes(Transform root)
    {
        // A. Bind BRANCH_BakedLighting.lighting (CombinedDirectional + Shadowmask @ 24 tex/m, AO ON, 3 bounces!)
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(SettingsDir + "/BRANCH_BakedLighting.lighting");
        if (ls != null)
            Lightmapping.lightingSettings = ls;

        // B. Painted Manila Bay Sunset Skybox + Custom HDR Specular Cubemap (1-tap cubemap reflections!)
        Material skyMat = GetMat("M_BRANCH_DuskSkybox_V2");
        RenderSettings.skybox = skyMat;

        Cubemap hdrCube = AssetDatabase.LoadAssetAtPath<Cubemap>(TexDirV2 + "/T_Cubemap_ManilaSunset_HDR.exr");
        if (hdrCube != null)
        {
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = hdrCube;
            RenderSettings.reflectionIntensity = 1.05f;
        }
        else
        {
            Debug.LogWarning("[AssembleBranchV2World] T_Cubemap_ManilaSunset_HDR.exr did not import as Cubemap!");
        }

        // Airy VALORANT twilight shadow fill: crisp warm golden-peach sun vs cool periwinkle-indigo twilight shadows (#565D86)!
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = Hex("#5A6BC4");
        RenderSettings.ambientEquatorColor = Hex("#5E699A");
        RenderSettings.ambientGroundColor = Hex("#3A4168");
        RenderSettings.fog = false; // Analytical BranchApplyHeightFog in shader (0% fog 0..26m!)

        // C. Key Sun Light: WSW Manila Bay Golden-Hour Key (Euler 25, 55, 0) aligned 1:1 to painted skybox sun!
        Light sun = null;
        GameObject sunGo = GameObject.Find("Sun_ManilaDusk");
        if (sunGo == null)
        {
            sunGo = new GameObject("Sun_ManilaDusk");
            sun = sunGo.AddComponent<Light>();
        }
        else
        {
            sun = sunGo.GetComponent<Light>() ?? sunGo.AddComponent<Light>();
        }
        sun.type = LightType.Directional;
        sun.lightmapBakeType = LightmapBakeType.Mixed;
        sun.color = Hex("#FFB46E");
        sun.intensity = 2.55f;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.88f;
        sun.shadowBias = 0.04f;
        sun.shadowNormalBias = 0.45f;
        sunGo.transform.rotation = Quaternion.Euler(25.0f, 55.0f, 0.0f);
        RenderSettings.sun = sun;

        // Push shader height fog globals synced to the exact Sun_ManilaDusk vector!
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) boot.PushHeightFogGlobals();

        // D. Baked Practical Accent Pools (0 runtime GPU cost! Warm amber 1896 vs cool-mint 2026 focal accents, zero hotspots!)
        Transform practicals = MakeGroup("Baked_PracticalLights", root);
        // 1896 Colonial Warm Amber Pools (A Cloister, Zaguan, Imprenta, A Fountain, Estero Bridge, Calle Escolta)
        AddBakedPointLight(practicals, "Light_ACloister_S",    new Vector3(-34.2f, 3.0f,  13.8f), Hex("#FFB25E"), 6.2f, 8.2f);
        AddBakedPointLight(practicals, "Light_ACloister_N",    new Vector3(-34.2f, 3.0f,  18.6f), Hex("#FFB25E"), 6.2f, 8.2f);
        AddBakedPointLight(practicals, "Light_Imprenta_Int",   new Vector3(-15.7f, 2.9f,   2.4f), Hex("#FFA44A"), 6.8f, 8.0f);
        AddBakedPointLight(practicals, "Light_Zaguan_Vault",   new Vector3(-13.6f, 3.1f,  -2.4f), Hex("#FFAE56"), 6.5f, 8.2f);
        AddBakedPointLight(practicals, "Light_ASite_Fountain", new Vector3(-24.6f, 3.6f,  17.5f), Hex("#FFC072"), 4.2f, 9.5f);
        AddBakedPointLight(practicals, "Light_Escolta_Lamp",   new Vector3(-20.5f, 3.8f, -10.5f), Hex("#FFB460"), 4.8f, 9.0f);
        AddBakedPointLight(practicals, "Light_Estero_Arch",    new Vector3(-23.6f, 3.2f,  27.0f), Hex("#FFB460"), 5.5f, 9.0f);

        // 2026 Modern Manila Practicals (Carriedo lights pulled >=3.5m off concrete pier so ZERO clipped white hotspots; Underpass N/S cool pools contrasting open sunlit middle trench!)
        AddBakedPointLight(practicals, "Light_Karinderya_W",   new Vector3(  8.8f, 3.0f,  -3.6f), Hex("#FFC87C"), 6.5f, 8.5f);
        AddBakedPointLight(practicals, "Light_Karinderya_E",   new Vector3( 13.0f, 3.0f,  -3.6f), Hex("#FFC87C"), 6.2f, 8.5f);
        AddBakedPointLight(practicals, "Light_BSite_Canopy_S", new Vector3( 23.8f, 5.2f,   9.6f), Hex("#FFD8A4"), 3.4f, 10.5f);
        AddBakedPointLight(practicals, "Light_BSite_Canopy_N", new Vector3( 23.8f, 5.4f,  16.2f), Hex("#FFD8A4"), 3.4f, 11.5f);
        AddBakedPointLight(practicals, "Light_BAvenida_Jeep",  new Vector3( 21.8f, 4.4f,  -7.5f), Hex("#FFC98A"), 4.8f, 10.5f);
        AddBakedPointLight(practicals, "Light_Underpass_S",    new Vector3( 34.3f, 0.95f, 10.9f), Hex("#B4E4FF"), 3.2f, 5.8f);
        AddBakedPointLight(practicals, "Light_Underpass_N",    new Vector3( 34.3f, 0.95f, 20.5f), Hex("#B4E4FF"), 3.2f, 5.8f);
        AddBakedPointLight(practicals, "Light_BridgeGate",     new Vector3( -0.5f, 3.1f,  19.7f), Hex("#FFD8A8"), 5.2f, 8.5f);
        AddBakedPointLight(practicals, "Light_MidFootbridge",  new Vector3(  0.0f, 6.2f,  14.9f), Hex("#FFE0B2"), 4.5f, 9.5f);

        // E. Global URP Post-Process Volume (V2 Clean Neutral Profile — locked 0.0 exposure, ZERO purple soup!)
        VolumeProfile vp = AssetDatabase.LoadAssetAtPath<VolumeProfile>(SettingsDir + "/BRANCH_Volume_MedHigh.asset");
        if (vp != null)
        {
            GameObject volGo = new GameObject("GlobalVolume_BRANCH_V2");
            volGo.transform.SetParent(root, false);
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 10f;
            vol.sharedProfile = vp;
        }

        // F. Umbra OcclusionArea (m_IsViewVolume = true spanning playable 76.15m arena!)
        GameObject occGo = new GameObject("OcclusionArea_BRANCH");
        occGo.transform.SetParent(root, false);
        occGo.transform.position = new Vector3(0f, 6f, 0f);
        var occ = occGo.AddComponent<OcclusionArea>();
        occ.size = new Vector3(92f, 22f, 92f);
        var occSo = new SerializedObject(occ);
        var viewVol = occSo.FindProperty("m_IsViewVolume");
        if (viewVol != null) { viewVol.boolValue = true; occSo.ApplyModifiedPropertiesWithoutUndo(); }

        // G. Compact Adaptive Probe Volume (L1 APV for Med/High) + ProbeAdjustmentVolume Anti-Leak Dividers!
        GameObject apvGo = new GameObject("APV_BRANCH_V2");
        apvGo.transform.SetParent(root, false);
        apvGo.transform.position = new Vector3(0f, 6f, 0f);
        var apv = apvGo.AddComponent<ProbeVolume>();
        apv.mode = ProbeVolume.Mode.Local;
        apv.size = new Vector3(92f, 24f, 92f);
        apv.overrideRendererFilters = false;

        AddProbeAdjustmentDivider(root, "APV_Divider_Underpass", new Vector3(34.3f, -0.2f, 15.7f), new Vector3(8.5f, 1.0f, 16.0f));
        AddProbeAdjustmentDivider(root, "APV_Divider_Heaven",    new Vector3( 0.0f,  3.6f, 15.5f), new Vector3(36.0f, 0.8f, 10.5f));

        // H. Sparse Legacy LightProbeGroup (Android_Low clean fallback!)
        GameObject lpgGo = new GameObject("LightProbeGroup_AndroidLow");
        lpgGo.transform.SetParent(root, false);
        var lpg = lpgGo.AddComponent<LightProbeGroup>();
        var probes = new List<Vector3>(180);
        for (float x = -34f; x <= 36f; x += 10f)
        {
            for (float z = -34f; z <= 34f; z += 10f)
            {
                probes.Add(new Vector3(x, 1.0f, z));
                probes.Add(new Vector3(x, 4.8f, z));
            }
        }
        // Extra probes inside Quiapo Underpass & A Cloister
        probes.Add(new Vector3(34.3f, -0.8f, 11.5f));
        probes.Add(new Vector3(34.3f, -0.8f, 15.7f));
        probes.Add(new Vector3(34.3f, -0.8f, 20.0f));
        probes.Add(new Vector3(-34.5f, 1.2f, 14.0f));
        probes.Add(new Vector3(-34.5f, 1.2f, 19.0f));
        lpg.probePositions = probes.ToArray();

        // I. 1 Baked Reflection Probe inside Quiapo Underpass (so subway tiles reflect cool tube light instead of sunset sky!)
        GameObject rpGo = new GameObject("ReflectionProbe_QuiapoUnderpass");
        rpGo.transform.SetParent(root, false);
        rpGo.transform.position = new Vector3(34.3f, 0.2f, 15.7f);
        var rp = rpGo.AddComponent<ReflectionProbe>();
        rp.mode = ReflectionProbeMode.Baked;
        rp.resolution = 128;
        rp.size = new Vector3(7.5f, 5.2f, 18.0f);
        rp.boxProjection = true;
        rp.intensity = 0.85f;

        // J. NavMeshSurface for tactical pathing & validation (exclude BuyBarrier & DestructibleShutter layers during bake!)
        GameObject navGo = new GameObject("NavMeshSurface_BRANCH");
        navGo.transform.SetParent(root, false);
        var nav = navGo.AddComponent<NavMeshSurface>();
        nav.collectObjects = CollectObjects.All;
        nav.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
        nav.overrideVoxelSize = true;
        nav.voxelSize = 0.12f;
        nav.overrideTileSize = true;
        nav.tileSize = 128;
        int navMask = (1 << s_LayerDefault);
        nav.layerMask = navMask;
    }

    private static void ForceReimportStaleTextures()
    {
        string[] stalePaths =
        {
            "Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png",
            "Assets/_Project/Maps/BRANCH/Textures_V2/T_Sky_ManilaDusk_Painted.png",
            "Assets/_Project/Maps/BRANCH/Textures_V2/T_Foliage_Manila_BC.png",
            "Assets/_Project/Maps/BRANCH/Textures_V2/T_BRANCH_Weathering_Decals_BC.png",
        };
        foreach (string p in stalePaths)
        {
            if (AssetDatabase.LoadAssetAtPath<Texture2D>(p) != null)
                AssetDatabase.ImportAsset(p, ImportAssetOptions.ForceUpdate);
        }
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

    // -------------------------------------------------------------------------
    // 11. FULL SYNCHRONOUS BAKES (LIGHTMAPS + APV + UMBRA + NAVMESH + VULKAN PSO!)
    // -------------------------------------------------------------------------

    private static async Task<string> RunAllSceneBakesAsync(Scene scene)
    {
        var log = new List<string>();

        // 1. NavMesh Bake (temporarily disable BuyBarrier & DestructibleShutter colliders so all 8 tactical routes connect 100%!)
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
            log.Add($"NavMesh=OK({complete}/8:{routeDiag})");
        }

        // 2. Progressive GPU CombinedDirectional + Shadowmask Lightmap + APV Bake (Async so Editor stays 100% responsive!)
        try
        {
            var sw = System.Diagnostics.Stopwatch.StartNew();
            bool started = Lightmapping.BakeAsync();
            while (started && Lightmapping.isRunning)
                await Task.Delay(500);
            sw.Stop();
            log.Add($"Lightmap+APV={(started ? "OK" : "Failed")},Maps={LightmapSettings.lightmaps.Length},Sec={sw.Elapsed.TotalSeconds:F0}");
        }
        catch (Exception ex)
        {
            log.Add($"LightmapErr={ex.Message}");
        }

        // 3. Umbra Occlusion Culling Bake AFTER Lightmapping.BakeAsync() per #108 B.5!
        try
        {
            StaticOcclusionCulling.smallestOccluder = 3.0f;
            StaticOcclusionCulling.smallestHole = 0.25f;
            StaticOcclusionCulling.backfaceThreshold = 100f;
            bool occOk = StaticOcclusionCulling.Compute();
            log.Add($"UmbraOcclusion={(occOk ? "OK" : "Skipped")}({StaticOcclusionCulling.umbraDataSize}B)");
        }
        catch (Exception ex)
        {
            log.Add($"UmbraWarn={ex.Message}");
        }

        // 4. Vulkan GraphicsStateCollection PSO Capture on URP_Android_Med per #108 B.5!
        RenderPipelineAsset prevRp = QualitySettings.renderPipeline;
        try
        {
            var rpMed = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>(SettingsDir + "/URP_Android_Med.asset");
            if (rpMed != null) QualitySettings.renderPipeline = rpMed;
            string psoRes = Branch.Editor.CaptureVulkanPso.RunCapture();
            log.Add("VulkanPSO_Med=OK");
            Debug.Log("[AssembleBranchV2World] " + psoRes);
        }
        catch (Exception ex)
        {
            log.Add($"PsoWarn={ex.Message}");
        }
        finally
        {
            QualitySettings.renderPipeline = prevRp;
        }

        return string.Join(" | ", log);
    }

    private static int VerifyEightNavMeshRoutes(out string diag)
    {
        var routes = new (string name, Vector3 a, Vector3 b)[]
        {
            ("ATK->Escolta",    new Vector3(-4.0f, 0.0f, -30.0f),  new Vector3(-24.5f, 0.0f, -8.0f)),
            ("Escolta->ASite",  new Vector3(-24.5f, 0.0f, -8.0f),  new Vector3(-24.5f, 0.36f, 13.0f)),
            ("ASite->DEF",      new Vector3(-24.5f, 0.36f, 22.0f), new Vector3(-2.0f, 0.0f, 32.0f)),
            ("ATK->BAve",       new Vector3( 4.0f, 0.0f, -30.0f),  new Vector3(22.0f, 0.0f, -8.0f)),
            ("BAve->BSite",     new Vector3(22.0f, 0.0f, -8.0f),   new Vector3(23.5f, 0.36f, 10.5f)),
            ("BSite->DEF",      new Vector3(23.5f, 0.36f, 22.0f),  new Vector3( 4.0f, 0.0f, 32.0f)),
            ("AAzotea->MidBr",  new Vector3(-12.5f, 3.80f, 15.0f), new Vector3( 0.0f, 3.80f, 13.75f)),
            ("MidBr->BConc",    new Vector3( 0.0f, 3.80f, 13.75f), new Vector3(12.5f, 3.80f, 15.0f)),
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
    // HELPERS: FBX INSTANTIATION, MATERIAL REMAP, RSUV, SUB-MESH EXTRACTION
    // -------------------------------------------------------------------------

    private static GameObject SpawnFbx(
        string fbxName, Transform parent, Vector3 pos, float yawDeg, Vector3 scale,
        int layer, bool bakeStatic, float lmScale, int palIdx, float microVal, float grime)
    {
        if (!s_FbxCache.TryGetValue(fbxName, out GameObject prefab) || prefab == null)
        {
            Debug.LogWarning("[AssembleBranchV2World] Missing FBX in cache: " + fbxName);
            return null;
        }

        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
        inst.name = fbxName;
        inst.transform.position = pos;
        inst.transform.rotation = Quaternion.Euler(0f, yawDeg, 0f);
        inst.transform.localScale = scale;

        bool isFoliage = layer == s_LayerFoliage;

        foreach (Transform tr in inst.GetComponentsInChildren<Transform>(true))
        {
            GameObject child = tr.gameObject;
            string cname = child.name;

            // Strip any UCX_ / _COL collider meshes from visual instances so Gate-1 smooth colliders stay 100% authoritative!
            if (cname.StartsWith("UCX_", StringComparison.OrdinalIgnoreCase) ||
                cname.EndsWith("_COL", StringComparison.OrdinalIgnoreCase))
            {
                UnityEngine.Object.DestroyImmediate(child);
                continue;
            }

            child.layer = layer;
            // Remove auto-generated colliders on visual art shells (Gate-1 owns exact verified colliders!)
            foreach (var col in child.GetComponents<Collider>())
                UnityEngine.Object.DestroyImmediate(col);

            MeshRenderer mr = child.GetComponent<MeshRenderer>();
            if (mr != null)
            {
                RemapRendererMaterials(mr);
                if (bakeStatic && lmScale > 0f)
                {
                    SetLightmapScale(mr, lmScale);
                    ConfigureStaticFlags(child, contributeGI: true, occluder: !isFoliage && layer == s_LayerDefault, occludee: true);
                }
                else
                {
                    ConfigureStaticFlags(child, contributeGI: false, occluder: false, occludee: true);
                }
            }
        }

        ApplyRsuv(inst, palIdx, microVal, grime);
        s_SpawnedVisualCount++;
        return inst;
    }

    private static void RemapRendererMaterials(MeshRenderer mr)
    {
        Material[] orig = mr.sharedMaterials;
        if (orig == null || orig.Length == 0) return;
        Material[] remapped = new Material[orig.Length];
        for (int i = 0; i < orig.Length; i++)
        {
            string mname = orig[i] != null ? orig[i].name : string.Empty;
            if (s_MatMap.TryGetValue(mname, out Material mapped))
                remapped[i] = mapped;
            else
                remapped[i] = ResolveFallbackMaterial(mname);
        }
        mr.sharedMaterials = remapped;
    }

    private static Material ResolveFallbackMaterial(string name)
    {
        if (string.IsNullOrEmpty(name)) return GetMat("M_BRANCH_Trim1896_V2");
        if (name.IndexOf("Jeepney", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Hero_Jeepney_V2");
        if (name.IndexOf("Tranvia", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Hero_Tranvia_V2");
        if (name.IndexOf("Foliage", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Foliage_V2");
        if (name.IndexOf("Decal",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Weathering_Decals_V2");
        if (name.IndexOf("Sign",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Signage_V2");
        if (name.IndexOf("Micro",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_MicroProps_V2");
        if (name.IndexOf("Vista",   StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Vista_Skyline_V2");
        if (name.IndexOf("Piedra",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_PiedraChina_V2");
        if (name.IndexOf("Stucco",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Stucco1896_V2");
        if (name.IndexOf("Asphalt", StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_Asphalt2026_V2");
        if (name.IndexOf("Concrete",StringComparison.OrdinalIgnoreCase) >= 0 ||
            name.IndexOf("Subway",  StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Tile_ConcreteSubway_V2");
        if (name.IndexOf("2026",    StringComparison.OrdinalIgnoreCase) >= 0) return GetMat("M_BRANCH_Trim2026_V2");
        return GetMat("M_BRANCH_Trim1896_V2");
    }

    private static int AuditAndForceV2Materials()
    {
        int bad = 0;
        MeshRenderer[] all = UnityEngine.Object.FindObjectsByType<MeshRenderer>();
        foreach (var mr in all)
        {
            if (!mr.enabled) continue;
            Material[] mats = mr.sharedMaterials;
            for (int i = 0; i < mats.Length; i++)
            {
                if (mats[i] == null || mats[i].shader == null ||
                    mats[i].shader.name.IndexOf("Error", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    bad++;
                }
            }
        }
        return bad;
    }

    private static void ApplyRsuv(GameObject go, int palIdx, float microVal, float grime)
    {
        var rsuv = go.GetComponent<RendererUserValueAuthoring>() ?? go.AddComponent<RendererUserValueAuthoring>();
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

    private static void ConfigureStaticFlags(GameObject go, bool contributeGI, bool occluder, bool occludee)
    {
        StaticEditorFlags flags = StaticEditorFlags.ReflectionProbeStatic;
        if (contributeGI) flags |= StaticEditorFlags.ContributeGI;
        if (occluder)     flags |= StaticEditorFlags.OccluderStatic;
        if (occludee)     flags |= StaticEditorFlags.OccludeeStatic;
        GameObjectUtility.SetStaticEditorFlags(go, flags);
    }

    private static bool Is1896Building(string id, float centerX)
    {
        if (id.IndexOf("1896", StringComparison.OrdinalIgnoreCase) >= 0 ||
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

        if (id.IndexOf("2026", StringComparison.OrdinalIgnoreCase) >= 0 ||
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

        return centerX < 0f;
    }

    private static void ResolveLayers()
    {
        s_LayerDefault    = 0;
        s_LayerSmallProps = LayerMask.NameToLayer("SmallProps"); if (s_LayerSmallProps < 0) s_LayerSmallProps = 0;
        s_LayerDecals     = LayerMask.NameToLayer("Decals");     if (s_LayerDecals < 0) s_LayerDecals = 0;
        s_LayerFoliage    = LayerMask.NameToLayer("Foliage");    if (s_LayerFoliage < 0) s_LayerFoliage = 0;
        s_LayerCamCol     = LayerMask.NameToLayer("CameraCollision"); if (s_LayerCamCol < 0) s_LayerCamCol = 0;
        s_LayerBuyBarrier = LayerMask.NameToLayer("BuyBarrier"); if (s_LayerBuyBarrier < 0) s_LayerBuyBarrier = 0;
    }

    private static void LoadMaterialDictionary()
    {
        s_MatMap = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
        string[] guids = AssetDatabase.FindAssets("t:Material", new[] { MatDirV2 });
        foreach (string g in guids)
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            Material m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (m != null) s_MatMap[m.name] = m;
        }
        // Register exact aliases used by Gate-3B FBXs (#97)!
        if (s_MatMap.TryGetValue("M_BRANCH_Weathering_Decals_V2", out Material dm))
            s_MatMap["M_BRANCH_Decals_V2"] = dm;
        if (s_MatMap.TryGetValue("M_BRANCH_Vista_Skyline_V2", out Material vm))
            s_MatMap["M_BRANCH_Vista_V2"] = vm;
    }

    private static Material GetMat(string name)
    {
        if (s_MatMap.TryGetValue(name, out Material m) && m != null) return m;
        throw new InvalidOperationException("Missing required V2 material: " + name);
    }

    private static void PreloadFbxAssets()
    {
        s_FbxCache = new Dictionary<string, GameObject>(StringComparer.OrdinalIgnoreCase);
        string[] dirs = { KitDir, LandmarkDir, PropsDir, FoliageDir };
        foreach (string dir in dirs)
        {
            string[] guids = AssetDatabase.FindAssets("t:Model", new[] { dir });
            foreach (string g in guids)
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                if (!p.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase)) continue;
                GameObject go = AssetDatabase.LoadAssetAtPath<GameObject>(p);
                if (go != null)
                    s_FbxCache[Path.GetFileNameWithoutExtension(p)] = go;
            }
        }
    }

    private static void ExtractKitSubMeshes()
    {
        s_SubMeshCache = new Dictionary<string, Mesh>(StringComparer.OrdinalIgnoreCase);
        string[] kitPaths =
        {
            PropsDir + "/SM_Prop_SignBoard_3D_Kit.fbx",
            PropsDir + "/SM_Decal_Cards_V2.fbx"
        };
        foreach (string kp in kitPaths)
        {
            UnityEngine.Object[] objs = AssetDatabase.LoadAllAssetsAtPath(kp);
            foreach (UnityEngine.Object o in objs)
            {
                if (o is Mesh mesh)
                    s_SubMeshCache[mesh.name] = mesh;
            }
        }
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
