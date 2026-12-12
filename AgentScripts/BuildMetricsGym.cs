using System;
using System.IO;
using Branch.Gameplay;
using Branch.Rendering;
using Unity.Cinemachine;
using Unity.Mathematics;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.Splines;

/// <summary>
/// Ephemeral Unity Pipeline builder (outside Assets/ — zero domain reloads).
/// Run via:
///   unity command script run --file AgentScripts/BuildMetricsGym.cs --entry BranchMetricsGym.BuildAll
///
/// Builds Assets/_Project/Maps/BRANCH/Scenes/Gym_Metrics.unity containing:
/// - Manila Dusk lighting, Skybox, Global Volume (BRANCH_Volume_MedHigh), BranchSceneBootstrap.
/// - Jump/Mantle bars (1.3m, 1.8m, 3.5m, 4.0m) + 7.0m Dash-Jump rooftop gap + Wall-Bounce alley.
/// - Cover calibration blocks (0.85m crouch, 1.15m chest, 2.0m blocker) + 3.5m Eskinita OTS test alley.
/// - Sunken -3.5m Underpass (3.2m ceiling clearance) w/ ramp & BranchClimbRope.
/// - +7.0m Spline Zipline (BranchZipline + SplineContainer + baked SplineExtrude mesh).
/// - BranchJumpPad, BranchDestructibleShutter (300 HP, RSUV damage glow), Paired BranchTeleporters, Veil.
/// - 10-60m Sightline Ruler (highlighting 39m max street sightline).
/// - Band 1 Luma Swatch Wall (38%, 48%, 55%, 62%) w/ C02_Jumong, C06_Paeng, C08_Karding, C12_Domeng.
/// - Playable Player_DeadlockHero (C06/C08/C12/C02 switcher, Cinemachine 3.1.8 OTS camera).
/// </summary>
public static class BranchMetricsGym
{
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Gym_Metrics.unity";
    private const string ZiplineMeshPath = "Assets/_Project/Maps/BRANCH/Scenes/Gym_Zipline_Mesh.asset";

    private const string MatStreet = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Greybox_Street.mat";
    private const string MatCover = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Greybox_Cover.mat";
    private const string MatRoof = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Greybox_Roof.mat";
    private const string MatUnderpass = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Greybox_Underpass.mat";
    private const string MatWest1896 = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Env_West1896.mat";
    private const string MatEast2026 = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Env_East2026.mat";
    private const string MatZiplineMid = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Zipline_MidCyan.mat";
    private const string MatVeil = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Veil_Tarp.mat";
    private const string MatSkybox = "Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_DuskSkybox.mat";
    private const string VolumeMedHigh = "Assets/_Project/Settings/BRANCH_Volume_MedHigh.asset";

    private static readonly string[] HeroModelPaths =
    {
        "Assets/_Project/Characters/Models/C06_Paeng.fbx",
        "Assets/_Project/Characters/Models/C08_Karding.fbx",
        "Assets/_Project/Characters/Models/C12_Domeng.fbx",
        "Assets/_Project/Characters/Models/C02_Jumong.fbx"
    };

    [Serializable]
    private sealed class GymReport
    {
        public bool ok;
        public string scenePath;
        public int rootObjects;
        public bool hasPlayer;
        public bool hasZipline;
        public bool hasJumpPad;
        public bool hasShutter;
        public bool hasTeleporters;
        public int heroStandInsPlaced;
    }

    public static string BuildAll()
    {
        string dir = Path.GetDirectoryName(Path.GetFullPath(ScenePath));
        if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            Directory.CreateDirectory(dir);

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        Material mStreet = LoadMat(MatStreet);
        Material mCover = LoadMat(MatCover);
        Material mRoof = LoadMat(MatRoof);
        Material mUnderpass = LoadMat(MatUnderpass);
        Material mWest = LoadMat(MatWest1896);
        Material mEast = LoadMat(MatEast2026);
        Material mZipline = LoadMat(MatZiplineMid);
        Material mVeil = LoadMat(MatVeil);
        Material mSky = LoadMat(MatSkybox);

        // 1. Lighting, Skybox, Fog, Global Volume & Scene Bootstrap (Contract D & E)
        SetupDuskLightingAndBootstrap(mSky);

        // 2. Main Ground Courtyard (88m x 88m) with cutout area for -3.5m Underpass on East side
        var envRoot = new GameObject("Gym_Environment").transform;
        CreateBox("Floor_MainWest", new Vector3(-20f, -0.5f, 10f), new Vector3(48f, 1f, 88f), mStreet, envRoot);
        CreateBox("Floor_MainEastNorth", new Vector3(24f, -0.5f, 36f), new Vector3(40f, 1f, 36f), mStreet, envRoot);
        CreateBox("Floor_MainEastSouth", new Vector3(24f, -0.5f, -16f), new Vector3(40f, 1f, 36f), mStreet, envRoot);
        CreateBox("Floor_MainFarEast", new Vector3(36f, -0.5f, 10f), new Vector3(16f, 1f, 16f), mStreet, envRoot);

        // 3. Station A: Jump / Mantle / Rooftop Bars (1.3m, 1.8m, 3.5m, 4.0m) + 7.0m Dash-Jump Gap
        var jumpRoot = new GameObject("Station_JumpAndMantle").transform;
        CreateBox("Bar_SingleJump_1p3m", new Vector3(-16f, 0.65f, 4f), new Vector3(4f, 1.3f, 3f), mCover, jumpRoot);
        CreateBox("Bar_Mantle_1p8m", new Vector3(-16f, 0.90f, 10f), new Vector3(4f, 1.8f, 3f), mCover, jumpRoot);
        CreateBox("Bar_WallBounce_3p5m", new Vector3(-16f, 1.75f, 17f), new Vector3(4f, 3.5f, 3.5f), mWest, jumpRoot);
        CreateBox("Roof_PlatformA_4p0m", new Vector3(-16f, 2.0f, 25f), new Vector3(6f, 4.0f, 6f), mRoof, jumpRoot);
        // 7.0m clear horizontal gap (Z: 28 -> 35) for Dash-Jump test (<= 7.5m)
        CreateBox("Roof_PlatformB_4p0m_Gap7m", new Vector3(-16f, 2.0f, 38f), new Vector3(6f, 4.0f, 6f), mRoof, jumpRoot);
        // Parallel Wall-Bounce Alley (3.5m tall walls, 3.5m apart)
        CreateBox("WallBounce_WallL", new Vector3(-24.5f, 1.75f, 14f), new Vector3(1f, 3.5f, 12f), mWest, jumpRoot);
        CreateBox("WallBounce_WallR", new Vector3(-20.0f, 1.75f, 14f), new Vector3(1f, 3.5f, 12f), mWest, jumpRoot);

        // 4. Station B: Cover Row (0.85m, 1.15m, 2.0m) + 3.5m Eskinita OTS Camera Alley
        var coverRoot = new GameObject("Station_CoverAndEskinita").transform;
        CreateBox("Cover_Crouch_0p85m", new Vector3(-6f, 0.425f, 6f), new Vector3(3.0f, 0.85f, 1.2f), mCover, coverRoot);
        CreateBox("Cover_Chest_1p15m", new Vector3(-2f, 0.575f, 6f), new Vector3(3.0f, 1.15f, 1.4f), mCover, coverRoot);
        CreateBox("Cover_FullBlocker_2p0m", new Vector3(2.5f, 1.0f, 6f), new Vector3(3.0f, 2.0f, 1.2f), mEast, coverRoot);

        // 3.5m Eskinita OTS camera test corridor with 2.6m doorway
        CreateBox("Eskinita_WallWest", new Vector3(-9.75f, 2.0f, 22f), new Vector3(1.0f, 4.0f, 16f), mWest, coverRoot);
        CreateBox("Eskinita_WallEast", new Vector3(-5.25f, 2.0f, 22f), new Vector3(1.0f, 4.0f, 16f), mWest, coverRoot);
        CreateBox("Eskinita_DoorHeader_2p6m", new Vector3(-7.5f, 3.35f, 14.5f), new Vector3(3.5f, 1.3f, 0.8f), mWest, coverRoot);
        CreateBox("Eskinita_DoorJambL", new Vector3(-9.025f, 1.35f, 14.5f), new Vector3(0.45f, 2.7f, 0.8f), mWest, coverRoot);
        CreateBox("Eskinita_DoorJambR", new Vector3(-5.975f, 1.35f, 14.5f), new Vector3(0.45f, 2.7f, 0.8f), mWest, coverRoot);

        // 5. Station C: -3.5m Quiapo Underpass Chamber (3.2m clear ceiling) + Ramp + Climb Rope
        var underpassRoot = new GameObject("Station_Underpass_Neg3p5m").transform;
        CreateBox("Underpass_Floor_Neg3p5m", new Vector3(16f, -4.0f, 10f), new Vector3(24f, 1.0f, 18f), mUnderpass, underpassRoot);
        CreateBox("Underpass_CeilingSlab_Clear3p2m", new Vector3(18f, -0.15f, 10f), new Vector3(14f, 0.3f, 14f), mStreet, underpassRoot);
        CreateBox("Underpass_WallNorth", new Vector3(16f, -1.75f, 18.5f), new Vector3(24f, 3.5f, 1.0f), mUnderpass, underpassRoot);
        CreateBox("Underpass_WallSouth", new Vector3(16f, -1.75f, 1.5f), new Vector3(24f, 3.5f, 1.0f), mUnderpass, underpassRoot);
        CreateBox("Underpass_WallEast", new Vector3(27.5f, -1.75f, 10f), new Vector3(1.0f, 3.5f, 18f), mUnderpass, underpassRoot);

        // Smooth 15-degree entry ramp descending from (4, 0, 10) down to (17, -3.5, 10)
        GameObject ramp = CreateBox("Underpass_Ramp", new Vector3(7.5f, -1.85f, 10f), new Vector3(13.5f, 0.4f, 4.0f), mUnderpass, underpassRoot);
        ramp.transform.rotation = Quaternion.Euler(0f, 0f, -15.0f);

        // Climb Rope inside underpass rising from -3.5m to 0.0m
        var ropeGo = new GameObject("Underpass_ClimbRope");
        ropeGo.transform.SetParent(underpassRoot, false);
        ropeGo.transform.position = new Vector3(24f, -3.5f, 6f);
        var rope = ropeGo.AddComponent<BranchClimbRope>();
        rope.bottomPointLocal = Vector3.zero;
        rope.topPointLocal = new Vector3(0f, 3.5f, 0f);
        rope.topExitOffsetLocal = new Vector3(0f, 0.2f, -1.2f);
        CreateCylinderVisual("Rope_Visual", ropeGo.transform, new Vector3(0f, 1.75f, 0f), new Vector3(0.08f, 1.75f, 0.08f), mCover);

        // 6. Station D: Overhead +7.0m Spline Zipline (BranchZipline + SplineContainer + SplineExtrude)
        BranchZipline zipline = CreateGymZipline(mZipline, mEast);

        // 7. Station E: Interactive Nodes (Jump Pad, Destructible Shutter, Paired Teleporters, Veil)
        var interRoot = new GameObject("Station_InteractiveNodes").transform;

        // Jump Pad launching onto Roof_PlatformA_4p0m (-16, 4.0, 25) from (-6, 0, 25)
        var jpGo = new GameObject("Gym_JumpPad");
        jpGo.transform.SetParent(interRoot, false);
        jpGo.transform.position = new Vector3(-11f, 0.05f, 25f);
        var jpCol = jpGo.AddComponent<BoxCollider>();
        jpCol.isTrigger = true;
        jpCol.size = new Vector3(2.2f, 0.5f, 2.2f);
        var jumpPad = jpGo.AddComponent<BranchJumpPad>();
        jumpPad.launchVelocity = new Vector3(-5.0f, 13.8f, 0.0f); // arcs onto (-16, +4.0, 25) at g=-18
        jumpPad.padId = "Gym_JumpPad_Roof4m";
        CreateBox("JumpPad_Visual", Vector3.zero, new Vector3(2.0f, 0.12f, 2.0f), mZipline, jpGo.transform, addCollider: false);

        // Destructible Shutter (300 HP, 3.5 x 0.5 x 2.8m) directly in front of player spawn at (0, 0, 2)
        var shutterGo = new GameObject("Gym_DestructibleShutter");
        shutterGo.transform.SetParent(interRoot, false);
        shutterGo.transform.position = new Vector3(0f, 0f, 0f);
        GameObject shutterMesh = CreateBox("Shutter_Panel", new Vector3(0f, 1.4f, 0f), new Vector3(3.5f, 2.8f, 0.5f), mEast, shutterGo.transform);
        var shutterRsuv = shutterGo.AddComponent<RendererUserValueAuthoring>();
        shutterRsuv.SetEnvironmentValues(paletteIdx: 2, microVal: 1.0f, grimeMult: 1.0f);
        var shutter = shutterGo.AddComponent<BranchDestructibleShutter>();
        shutter.maxHealth = 300f;
        shutter.shutterRenderer = shutterMesh.GetComponent<MeshRenderer>();
        shutter.blockingCollider = shutterMesh.GetComponent<Collider>();
        shutter.intactVisualRoot = shutterMesh;
        shutter.rsuvAuthoring = shutterRsuv;
        shutter.shutterId = "Gym_Shutter_Rolap";

        // Paired Teleporters A <-> B
        BranchTeleporter tpA = CreateTeleporter("Gym_Teleporter_A", new Vector3(8f, 0f, -6f), mZipline, interRoot);
        BranchTeleporter tpB = CreateTeleporter("Gym_Teleporter_B", new Vector3(-16f, 4.0f, 38f), mZipline, interRoot);
        tpA.linkedTeleporter = tpB;
        tpB.linkedTeleporter = tpA;

        // One-Way Veil Tarp Curtain
        GameObject veilGo = CreateBox("Gym_Veil_Tarp", new Vector3(6f, 1.6f, 14f), new Vector3(4.0f, 3.2f, 0.08f), mVeil, interRoot, addCollider: false);
        veilGo.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

        // 8. Station F: 10-60m Sightline Ruler along X = +12m, Z = 0..60m
        var rulerRoot = new GameObject("Station_SightlineRuler_10to60m").transform;
        for (int dist = 10; dist <= 60; dist += 10)
        {
            Material postMat = (dist == 40) ? mZipline : mEast;
            CreateBox($"RulerPost_{dist}m", new Vector3(12f, 1.5f, dist - 8f), new Vector3(0.5f, 3.0f, 0.5f), postMat, rulerRoot);
        }
        CreateBox("RulerPost_MaxSightline_39m", new Vector3(13.5f, 2.0f, 31f), new Vector3(0.4f, 4.0f, 0.4f), mZipline, rulerRoot);

        // 9. Station G: Band 1 Luma Swatch Wall (38%, 48%, 55%, 62%) + Hero Readability Lineup
        int standIns = CreateBand1ReadabilityWall(mWest, mStreet);

        // 10. Playable Player_DeadlockHero + Main Camera + Cinemachine 3.1.8 OTS Rig
        GameObject player = CreatePlayableDeadlockHero(new Vector3(0f, 0.05f, -8f), Quaternion.identity);

        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();

        var report = new GymReport
        {
            ok = player != null && zipline != null && jumpPad != null && shutter != null && tpA != null && standIns == 4,
            scenePath = ScenePath,
            rootObjects = scene.rootCount,
            hasPlayer = player != null,
            hasZipline = zipline != null,
            hasJumpPad = jumpPad != null,
            hasShutter = shutter != null,
            hasTeleporters = tpA != null && tpB != null,
            heroStandInsPlaced = standIns
        };

        return JsonUtility.ToJson(report, true);
    }

    private static void SetupDuskLightingAndBootstrap(Material skyboxMat)
    {
        RenderSettings.skybox = skyboxMat;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = ParseHex("#6873A8") * 1.15f;
        RenderSettings.ambientEquatorColor = ParseHex("#9A808E");
        RenderSettings.ambientGroundColor = ParseHex("#7D6150") * 0.90f;
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = ParseHex("#B58E8C");
        RenderSettings.fogStartDistance = 65f;
        RenderSettings.fogEndDistance = 215f;

        var sunGo = new GameObject("Sun_ManilaDusk");
        sunGo.transform.rotation = Quaternion.Euler(32f, 232f, 0f);
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.lightmapBakeType = LightmapBakeType.Mixed;
        sun.color = ParseHex("#FFD8A8");
        sun.intensity = 2.45f;
        sun.shadows = LightShadows.Hard;
        RenderSettings.sun = sun;

        var volGo = new GameObject("GlobalVolume_BRANCH");
        var vol = volGo.AddComponent<Volume>();
        vol.isGlobal = true;
        vol.sharedProfile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(VolumeMedHigh);

        var bootGo = new GameObject("BranchSceneBootstrap");
        bootGo.AddComponent<BranchSceneBootstrap>();
    }

    private static BranchZipline CreateGymZipline(Material railMat, Material pylonMat)
    {
        var zipRoot = new GameObject("Station_SplineZipline_7m");
        var container = zipRoot.AddComponent<SplineContainer>();
        Spline spline = container.Spline;
        spline.Clear();
        spline.Add(new BezierKnot(new float3(-2f, 7.0f, -12f)), TangentMode.AutoSmooth);
        spline.Add(new BezierKnot(new float3(-2f, 7.2f, 6f)), TangentMode.AutoSmooth);
        spline.Add(new BezierKnot(new float3(-2f, 7.0f, 24f)), TangentMode.AutoSmooth);

        var railGo = new GameObject("Gym_Zipline_Rail");
        railGo.transform.SetParent(zipRoot.transform, false);
        var extrude = railGo.AddComponent<SplineExtrude>();
        extrude.Container = container;
        extrude.Sides = 6;
        extrude.Radius = 0.08f;
        extrude.SegmentsPerUnit = 0.5f;
        extrude.Capped = true;
        extrude.RebuildOnSplineChange = false;

        Mesh bakedMesh = AssetDatabase.LoadAssetAtPath<Mesh>(ZiplineMeshPath);
        if (bakedMesh == null)
        {
            bakedMesh = new Mesh { name = "Gym_Zipline_Mesh" };
            AssetDatabase.CreateAsset(bakedMesh, ZiplineMeshPath);
        }

        extrude.targetMesh = bakedMesh;
        extrude.Rebuild();

        var mr = railGo.GetComponent<MeshRenderer>();
        if (mr != null && railMat != null)
            mr.sharedMaterial = railMat;

        var zipline = zipRoot.AddComponent<BranchZipline>();
        zipline.splineContainer = container;
        zipline.railRenderer = mr;
        zipline.laneId = "Gym_Mid";
        zipline.attachRadius = 3.5f;

        // End pylons
        CreateBox("Zipline_PylonSouth", new Vector3(-2f, 3.5f, -12f), new Vector3(0.4f, 7.0f, 0.4f), pylonMat, zipRoot.transform);
        CreateBox("Zipline_PylonNorth", new Vector3(-2f, 3.5f, 24f), new Vector3(0.4f, 7.0f, 0.4f), pylonMat, zipRoot.transform);

        return zipline;
    }

    private static BranchTeleporter CreateTeleporter(string name, Vector3 pos, Material mat, Transform parent)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;

        var col = go.AddComponent<BoxCollider>();
        col.isTrigger = true;
        col.size = new Vector3(2.0f, 2.2f, 2.0f);
        col.center = new Vector3(0f, 1.1f, 0f);

        var tp = go.AddComponent<BranchTeleporter>();
        tp.teleporterId = name;
        tp.channelDuration = 0.25f;
        tp.exitOffsetLocal = new Vector3(0f, 0.1f, 2.2f);

        CreateBox("Pad_Visual", new Vector3(0f, 0.08f, 0f), new Vector3(2.0f, 0.16f, 2.0f), mat, go.transform, addCollider: false);
        return tp;
    }

    private static int CreateBand1ReadabilityWall(Material baseWallMat, Material floorMat)
    {
        var root = new GameObject("Station_Band1_LumaSwatches").transform;
        root.position = new Vector3(-4f, 0f, -18f);

        // 4 swatch backdrop panels representing Band 1 luminance cage (38%, 48%, 55%, 62% sRGB) via RSUV ZonePaletteIdx
        int[] swatchPalettes = { 4, 2, 1, 3 };
        string[] swatchNames = { "Swatch_38pct", "Swatch_48pct", "Swatch_55pct", "Swatch_62pct" };
        for (int i = 0; i < 4; i++)
        {
            GameObject panel = CreateBox(swatchNames[i], new Vector3(-6f + i * 4f, 1.6f, -2.5f), new Vector3(3.8f, 3.2f, 0.4f), baseWallMat, root);
            var rsuv = panel.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetEnvironmentValues(paletteIdx: swatchPalettes[i], microVal: 0.90f + i * 0.06f, grimeMult: 0.5f);
        }

        // Shade overhang over half the hero lineup to verify C02_Jumong & C12_Domeng in BOTH sun & shadow!
        CreateBox("ShadowTester_Canopy", new Vector3(-4f, 3.5f, 0f), new Vector3(8.0f, 0.3f, 5.0f), floorMat, root);

        // Instantiate 4 hero stand-ins: C02_Jumong (darkest), C06_Paeng, C08_Karding, C12_Domeng (brightest)
        string[] standInPaths =
        {
            "Assets/_Project/Characters/Models/C02_Jumong.fbx",
            "Assets/_Project/Characters/Models/C06_Paeng.fbx",
            "Assets/_Project/Characters/Models/C08_Karding.fbx",
            "Assets/_Project/Characters/Models/C12_Domeng.fbx"
        };
        HeroTeamRimPreset[] presets =
        {
            HeroTeamRimPreset.EnemyCrimson,
            HeroTeamRimPreset.LocalWarm,
            HeroTeamRimPreset.AllyCyan,
            HeroTeamRimPreset.EnemyCrimson
        };

        int placed = 0;
        for (int i = 0; i < standInPaths.Length; i++)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(standInPaths[i]);
            if (prefab == null)
                continue;

            var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            inst.name = "StandIn_" + Path.GetFileNameWithoutExtension(standInPaths[i]);
            inst.transform.SetParent(root, false);
            inst.transform.localPosition = new Vector3(-6f + i * 4f, 0f, 0f);
            inst.transform.localRotation = Quaternion.identity;

            var rsuv = inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetHeroState(presets[i], presets[i] == HeroTeamRimPreset.AllyCyan ? 0.55f : 1.0f);
            placed++;
        }

        return placed;
    }

    private static GameObject CreatePlayableDeadlockHero(Vector3 spawnPos, Quaternion spawnRot)
    {
        var playerGo = new GameObject("Player_DeadlockHero");
        playerGo.tag = "Player";
        playerGo.transform.SetPositionAndRotation(spawnPos, spawnRot);

        var cc = playerGo.AddComponent<CharacterController>();
        cc.height = 1.30f;
        cc.radius = 0.30f;
        cc.center = new Vector3(0f, 0.65f, 0f);

        var pivotGo = new GameObject("CameraPivot");
        pivotGo.transform.SetParent(playerGo.transform, false);
        pivotGo.transform.localPosition = new Vector3(0f, 1.15f, 0f);

        var visualRoot = new GameObject("VisualRoot");
        visualRoot.transform.SetParent(playerGo.transform, false);

        var heroInstances = new GameObject[HeroModelPaths.Length];
        for (int i = 0; i < HeroModelPaths.Length; i++)
        {
            GameObject fbx = AssetDatabase.LoadAssetAtPath<GameObject>(HeroModelPaths[i]);
            if (fbx == null) continue;

            var inst = (GameObject)PrefabUtility.InstantiatePrefab(fbx);
            inst.name = Path.GetFileNameWithoutExtension(HeroModelPaths[i]);
            inst.transform.SetParent(visualRoot.transform, false);
            inst.transform.localPosition = Vector3.zero;
            inst.transform.localRotation = Quaternion.identity;
            inst.SetActive(i == 0);

            var rsuv = inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 0.85f);
            heroInstances[i] = inst;
        }

        // Main Camera + CinemachineBrain + URP Post-Processing
        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        camGo.transform.position = spawnPos + new Vector3(0.45f, 1.45f, -2.6f);
        var cam = camGo.AddComponent<Camera>();
        cam.fieldOfView = 62f;
        cam.nearClipPlane = 0.25f;
        cam.farClipPlane = 350f;
        camGo.AddComponent<AudioListener>();
        camGo.AddComponent<CinemachineBrain>();
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;

        // Cinemachine 3.1.8 OTS Virtual Camera
        var cmGo = new GameObject("CM_DeadlockOTS");
        var cmCam = cmGo.AddComponent<CinemachineCamera>();
        cmCam.Target.TrackingTarget = pivotGo.transform;
        cmCam.Lens.FieldOfView = 62f;
        cmCam.Lens.NearClipPlane = 0.25f;
        cmCam.Lens.FarClipPlane = 350f;

        var tpf = cmGo.AddComponent<CinemachineThirdPersonFollow>();
        tpf.ShoulderOffset = new Vector3(0.45f, 0f, 0f);
        tpf.VerticalArmLength = 0f;
        tpf.CameraSide = 1.0f;
        tpf.CameraDistance = 2.60f;
        tpf.Damping = new Vector3(0.05f, 0.08f, 0.06f);

        var rig = playerGo.AddComponent<DeadlockCameraRig>();
        rig.cinemachineCamera = cmCam;
        rig.thirdPersonFollow = tpf;
        rig.cameraPivot = pivotGo.transform;
        rig.ConfigureCinemachine();

        var controller = playerGo.AddComponent<DeadlockHeroController>();
        controller.cameraRig = rig;
        controller.visualRoot = visualRoot.transform;
        controller.heroVisualInstances = heroInstances;

        return playerGo;
    }

    private static GameObject CreateBox(
        string name,
        Vector3 localPos,
        Vector3 scale,
        Material mat,
        Transform parent,
        bool addCollider = true)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPos;
        go.transform.localScale = scale;

        if (!addCollider)
        {
            var col = go.GetComponent<Collider>();
            if (col != null)
                UnityEngine.Object.DestroyImmediate(col);
        }

        var mr = go.GetComponent<MeshRenderer>();
        if (mr != null && mat != null)
            mr.sharedMaterial = mat;

        return go;
    }

    private static void CreateCylinderVisual(string name, Transform parent, Vector3 localPos, Vector3 scale, Material mat)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPos;
        go.transform.localScale = scale;

        var col = go.GetComponent<Collider>();
        if (col != null)
            UnityEngine.Object.DestroyImmediate(col);

        var mr = go.GetComponent<MeshRenderer>();
        if (mr != null && mat != null)
            mr.sharedMaterial = mat;
    }

    private static Material LoadMat(string assetPath)
    {
        return AssetDatabase.LoadAssetAtPath<Material>(assetPath);
    }

    private static Color ParseHex(string hex)
    {
        return ColorUtility.TryParseHtmlString(hex, out Color c) ? c : Color.white;
    }
}
