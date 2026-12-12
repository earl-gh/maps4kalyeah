// Run via:
//   unity command script run --file AgentScripts/BranchMapBuilder.cs --entry BranchMapBuilder.BuildAll --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!
// Ingests Assets/_Project/Maps/BRANCH/Data/branch_layout_spec.json (BRANCH v2.0) and builds
// Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity using Prefab Variant Shell/Visual architecture.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Branch.Rendering;
using Newtonsoft.Json.Linq;
using Unity.Cinemachine;
using Unity.Mathematics;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.Splines;

public static class BranchMapBuilder
{
    private const string SpecJsonPath = "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec.json";
    private const string SceneDir = "Assets/_Project/Maps/BRANCH/Scenes";
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string PrefabShellDir = "Assets/_Project/Maps/BRANCH/Prefabs/Shells";
    private const string MeshOutDir = "Assets/_Project/Maps/BRANCH/Blockout/Meshes";
    private const string MatDir = "Assets/_Project/Maps/BRANCH/Materials";
    private const string CharModelDir = "Assets/_Project/Characters/Models";
    private const string SettingsDir = "Assets/_Project/Settings";

    // Contract E: Forward+ GRD requires BatchingStatic OFF!
    private const StaticEditorFlags StaticArchFlags =
        StaticEditorFlags.ContributeGI |
        StaticEditorFlags.OccluderStatic |
        StaticEditorFlags.OccludeeStatic |
        StaticEditorFlags.ReflectionProbeStatic;

    private const StaticEditorFlags StaticSmallFlags =
        StaticEditorFlags.ContributeGI |
        StaticEditorFlags.OccludeeStatic;

    private struct Rect2D
    {
        public float MinX, MaxX, MinZ, MaxZ;
        public Rect2D(float minX, float maxX, float minZ, float maxZ)
        {
            MinX = minX; MaxX = maxX; MinZ = minZ; MaxZ = maxZ;
        }
        public bool ContainsCenter(float x, float z) => x > MinX && x < MaxX && z > MinZ && z < MaxZ;
    }

    private struct MatPalette
    {
        public Material Street;
        public Material Roof;
        public Material Cover;
        public Material Underpass;
        public Material EnvWest1896;
        public Material EnvEast2026;
        public Material EnvMidFork;
        public Material EnvUnderpass;
        public Material ZiplineWest;
        public Material ZiplineMid;
        public Material ZiplineEast;
        public Material Veil;
        public Material Skybox;
        public Material WindowCapiz;
        public Material WindowShop;
    }

    private static Dictionary<string, GameObject> s_ShellPrefabs;
    private static MatPalette s_Mats;
    private static Mesh s_CubeMesh;
    private static Mesh s_CylinderMesh;
    private static readonly List<RendererUserValueAuthoring> s_EventPulseTargets = new List<RendererUserValueAuthoring>();

    public static string BuildAll()
    {
        if (!File.Exists(SpecJsonPath))
            throw new FileNotFoundException($"BRANCH v2.0 JSON spec not found at '{SpecJsonPath}'.");

        EnsureFolder(SceneDir);
        EnsureFolder(PrefabShellDir);
        EnsureFolder(MeshOutDir);

        CachePrimitiveMeshes();
        s_EventPulseTargets.Clear();
        s_Mats = LoadMaterials();
        s_ShellPrefabs = EnsureBaseShellPrefabs();

        JObject spec = JObject.Parse(File.ReadAllText(SpecJsonPath));

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var stats = new Dictionary<string, int>();

        // 1. Lighting, Manila Dusk Atmosphere, Volume, Bootstrap
        Transform rootLighting = CreateGroup("--- LIGHTING_AND_BOOTSTRAP ---");
        BuildDuskLightingAndAtmosphere(rootLighting);

        // 2. Arena Ground (with real Oculus & stairwell cutouts!), Elevated Bases, Spawn Overlooks
        Transform rootGround = CreateGroup("--- ARENA_GROUND_AND_BASES ---");
        stats["ground_slabs"] = BuildArenaGroundAndBases(spec, rootGround);

        // 3. Subterranean Stratum (-3.5m Mid-Boss Cistern, Tunnels, Quiapo Underpass & Estero Crypt)
        Transform rootUnder = CreateGroup("--- UNDERGROUND_STRATUM ---");
        stats["underground_zones"] = BuildUndergroundStratum(spec, rootUnder);

        // 4. Walkable Buildings & Rooftops (20 hollow/permeable shophouse shells w/ Colliders + Visual)
        Transform rootBldgs = CreateGroup("--- BUILDINGS_ROOFTOPS ---");
        stats["buildings"] = BuildBuildingsAndRooftops(spec, rootBldgs);

        // 5. Continuous +4.5m Skyline Spine (5 flush bridge slabs incl. Mid Steel Footbridge)
        Transform rootSkywalk = CreateGroup("--- SKYWALK_SPINE ---");
        stats["skywalk_decks"] = BuildSkywalkSpine(spec, rootSkywalk);

        // 6. Mandatory 16 Walkable 2.5m Overhangs & Catwalks
        Transform rootOverhangs = CreateGroup("--- OVERHANGS_CATWALKS ---");
        stats["overhangs"] = BuildOverhangsCatwalks(spec, rootOverhangs);

        // 7. All 28 Smooth Walkable Stairs/Ramps + Roof Landings
        Transform rootStairs = CreateGroup("--- STAIRS_AND_RAMPS ---");
        stats["stairs_ramps"] = BuildStairsAndRamps(spec, rootStairs);

        // 8. Traversal & Interactive Nodes (3 Spline Ziplines, Utility Cables, JumpPads, Ropes, Teleporters, Shutters, Wall-Bounce)
        Transform rootTraversal = CreateGroup("--- TRAVERSAL_INTERACTIVES ---");
        stats["ziplines"] = BuildSplineZiplines(spec, rootTraversal);
        stats["utility_cables"] = BuildOverheadUtilityCables(rootTraversal);
        stats["jump_pads"] = BuildJumpPads(spec, rootTraversal);
        stats["climb_ropes"] = BuildClimbRopes(spec, rootTraversal);
        stats["teleporters"] = BuildTeleporters(spec, rootTraversal);
        stats["shutters"] = BuildDestructibleShutters(spec, rootTraversal);
        stats["wall_bounce"] = BuildWallBounceLedges(spec, rootTraversal);

        // 9. Cosmic Veils (18) & Juke Closets (6)
        Transform rootVeils = CreateGroup("--- VEILS_AND_JUKES ---");
        stats["veils"] = BuildCosmicVeils(spec, rootVeils);
        stats["juke_closets"] = BuildJukeClosets(spec, rootVeils);

        // 10. Objectives (30), Jungle Camps (12), Sinner Altars (4), Bridge Buffs (2), Macro Nodes, Breakables (48)
        Transform rootMacro = CreateGroup("--- OBJECTIVES_AND_MACRO ---");
        stats["objectives"] = BuildObjectives(spec, rootMacro);
        stats["jungle_camps"] = BuildJungleCamps(spec, rootMacro);
        stats["sinner_altars"] = BuildSinnerAltars(spec, rootMacro);
        stats["bridge_buffs"] = BuildBridgeBuffs(spec, rootMacro);
        stats["macro_nodes"] = BuildMacroNodes(spec, rootMacro);
        stats["breakables"] = BuildBreakables(spec, rootMacro);

        // 11. Cover Blocks (Twin-Silhouette Vehicles, Piers, Waist Barriers, Mid Island, Pit Pillars)
        Transform rootCover = CreateGroup("--- COVER_BLOCKS ---");
        stats["cover_blocks"] = BuildCoverBlocks(spec, rootCover);

        // 12. Silhouette Landmarks (Church Bell Tower, LRT-1 Canopy, Cloister & Sidewalk Arcades)
        Transform rootLandmarks = CreateGroup("--- LANDMARKS_SILHOUETTE ---");
        stats["landmarks"] = BuildLandmarks(spec, rootLandmarks);

        // 12b. Elevated LRT-1 Event Track (built after Oculus & Canopy so eventPulseTargets captures them!)
        BuildLrtEventTrack(spec, rootTraversal);

        // 13. Playable Deadlock Hero + Cinemachine 3.1.8 OTS Rig + 4 Mid Crossing Readability Stand-Ins
        Transform rootHeroes = CreateGroup("--- HEROES_AND_PLAYER ---");
        BuildPlayerAndReadabilityStandIns(rootHeroes);

        AssetDatabase.SaveAssets();
        bool saved = EditorSceneManager.SaveScene(scene, ScenePath);
        if (!saved)
            throw new IOException($"Failed to save scene to '{ScenePath}'.");

        var sb = new StringBuilder();
        sb.AppendLine($"BranchMapBuilder.BuildAll complete -> {ScenePath}");
        foreach (var kvp in stats)
            sb.AppendLine($"  - {kvp.Key}: {kvp.Value}");
        string msg = sb.ToString();
        Debug.Log(msg);
        return msg;
    }

    // =========================================================================
    // BASE SHELL PREFABS (Colliders locked on Shell, Visual child swappable!)
    // =========================================================================
    private static Dictionary<string, GameObject> EnsureBaseShellPrefabs()
    {
        var map = new Dictionary<string, GameObject>();
        string[] shellKeys =
        {
            "PF_Shell_Building",
            "PF_Shell_SkywalkDeck",
            "PF_Shell_OverhangCatwalk",
            "PF_Shell_VehicleCover",
            "PF_Shell_PillarCover",
            "PF_Shell_WaistCover",
            "PF_Shell_FullBlocker",
            "PF_Shell_Shutter",
            "PF_Shell_Veil",
            "PF_Shell_JumpPad",
            "PF_Shell_ClimbRope",
            "PF_Shell_Teleporter",
            "PF_Shell_Objective",
            "PF_Shell_PropBreakable"
        };

        foreach (string key in shellKeys)
        {
            string prefabPath = $"{PrefabShellDir}/{key}.prefab";
            GameObject existing = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (existing != null)
            {
                map[key] = existing;
                continue;
            }

            GameObject temp = new GameObject(key);
            GameObject colliders = new GameObject("Colliders");
            colliders.transform.SetParent(temp.transform, false);
            GameObject visual = new GameObject("Visual");
            visual.transform.SetParent(temp.transform, false);

            switch (key)
            {
                case "PF_Shell_VehicleCover":
                    // Exact Twin-Silhouette Parity Box: 2.6(W) x 6.8(L) x 2.15(H) w/ 1.15m front mantleable hood/deck!
                    AddBoxCollider(colliders, "Col_Cabin", new Vector3(0f, 1.075f, -0.8f), new Vector3(2.6f, 2.15f, 5.2f));
                    AddBoxCollider(colliders, "Col_HoodDeck", new Vector3(0f, 0.575f, 2.6f), new Vector3(2.6f, 1.15f, 1.6f));
                    AddVisualBox(visual, "Vis_Cabin", new Vector3(0f, 1.075f, -0.8f), new Vector3(2.6f, 2.15f, 5.2f), s_Mats.Cover);
                    AddVisualBox(visual, "Vis_HoodDeck", new Vector3(0f, 0.575f, 2.6f), new Vector3(2.6f, 1.15f, 1.6f), s_Mats.Cover);
                    break;

                case "PF_Shell_PillarCover":
                    AddBoxCollider(colliders, "Col_Pillar", new Vector3(0f, 2.25f, 0f), new Vector3(2.4f, 4.5f, 2.4f));
                    AddVisualBox(visual, "Vis_Pillar", new Vector3(0f, 2.25f, 0f), new Vector3(2.4f, 4.5f, 2.4f), s_Mats.EnvEast2026);
                    break;

                case "PF_Shell_WaistCover":
                    AddBoxCollider(colliders, "Col_Barrier", new Vector3(0f, 0.575f, 0f), new Vector3(3.0f, 1.15f, 1.4f));
                    AddVisualBox(visual, "Vis_Barrier", new Vector3(0f, 0.575f, 0f), new Vector3(3.0f, 1.15f, 1.4f), s_Mats.Cover);
                    break;

                case "PF_Shell_Shutter":
                    // Destructible 3.5m wide x 2.8m tall shutter panel (default along Z, rotated per instance if needed)
                    AddBoxCollider(colliders, "Col_Shutter", new Vector3(0f, 1.4f, 0f), new Vector3(0.5f, 2.8f, 3.5f));
                    AddVisualBox(visual, "Vis_Shutter", new Vector3(0f, 1.4f, 0f), new Vector3(0.5f, 2.8f, 3.5f), s_Mats.Cover);
                    break;

                case "PF_Shell_Veil":
                    // Non-solid one-way vision curtain: ZERO physics collider!
                    AddVisualBox(visual, "Vis_VeilCurtain", new Vector3(0f, 1.6f, 0f), new Vector3(1.0f, 3.2f, 0.08f), s_Mats.Veil, false);
                    break;

                case "PF_Shell_JumpPad":
                    var jpTrig = colliders.AddComponent<BoxCollider>();
                    jpTrig.isTrigger = true;
                    jpTrig.center = new Vector3(0f, 0.45f, 0f);
                    jpTrig.size = new Vector3(2.2f, 0.9f, 2.2f);
                    AddVisualCylinder(visual, "Vis_PadDisc", new Vector3(0f, 0.08f, 0f), new Vector3(2.2f, 0.08f, 2.2f), s_Mats.ZiplineMid, false);
                    break;

                case "PF_Shell_ClimbRope":
                    var ropeTrig = colliders.AddComponent<BoxCollider>();
                    ropeTrig.isTrigger = true;
                    ropeTrig.center = new Vector3(0f, 2.0f, 0f);
                    ropeTrig.size = new Vector3(1.2f, 4.0f, 1.2f);
                    AddVisualCylinder(visual, "Vis_Rope", new Vector3(0f, 2.0f, 0f), new Vector3(0.10f, 2.0f, 0.10f), s_Mats.Cover, false);
                    break;

                case "PF_Shell_Teleporter":
                    var tpTrig = colliders.AddComponent<BoxCollider>();
                    tpTrig.isTrigger = true;
                    tpTrig.center = new Vector3(0f, 1.4f, 0f);
                    tpTrig.size = new Vector3(2.6f, 2.8f, 2.6f);
                    AddVisualBox(visual, "Vis_BoothFrame", new Vector3(0f, 1.6f, 0f), new Vector3(3.2f, 3.2f, 3.2f), s_Mats.EnvUnderpass, false);
                    break;

                case "PF_Shell_Objective":
                    AddBoxCollider(colliders, "Col_Objective", new Vector3(0f, 1.8f, 0f), new Vector3(2.4f, 3.6f, 2.4f));
                    AddVisualCylinder(visual, "Vis_Objective", new Vector3(0f, 1.8f, 0f), new Vector3(2.4f, 1.8f, 2.4f), s_Mats.Cover);
                    break;

                case "PF_Shell_PropBreakable":
                    AddBoxCollider(colliders, "Col_Crate", new Vector3(0f, 0.425f, 0f), new Vector3(0.95f, 0.85f, 0.95f));
                    AddVisualBox(visual, "Vis_Crate", new Vector3(0f, 0.425f, 0f), new Vector3(0.95f, 0.85f, 0.95f), s_Mats.Cover);
                    break;

                default:
                    // PF_Shell_Building, PF_Shell_SkywalkDeck, PF_Shell_OverhangCatwalk, PF_Shell_FullBlocker:
                    // Container shells populated per instance dimension (keeps Prefab link & clean Colliders/Visual split!)
                    break;
            }

            GameObject savedPrefab = PrefabUtility.SaveAsPrefabAsset(temp, prefabPath);
            UnityEngine.Object.DestroyImmediate(temp);
            map[key] = savedPrefab;
        }

        AssetDatabase.SaveAssets();
        return map;
    }

    private static GameObject InstantiateShell(string shellKey, string instanceName, Vector3 pos, Quaternion rot, Transform parent)
    {
        GameObject prefab = s_ShellPrefabs[shellKey];
        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
        inst.name = instanceName;
        inst.transform.SetPositionAndRotation(pos, rot);
        inst.transform.localScale = Vector3.one;
        return inst;
    }

    // =========================================================================
    // 1. MANILA DUSK LIGHTING, ATMOSPHERE, VOLUME & BOOTSTRAP
    // =========================================================================
    private static void BuildDuskLightingAndAtmosphere(Transform parent)
    {
        // Sun_ManilaDusk: Mixed, Euler(32, 232, 0), #FFD8A8, intensity 2.45
        GameObject sunGo = new GameObject("Sun_ManilaDusk");
        sunGo.transform.SetParent(parent, false);
        sunGo.transform.rotation = Quaternion.Euler(32f, 232f, 0f);
        Light sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.lightmapBakeType = LightmapBakeType.Mixed;
        sun.color = Hex("#FFD8A8");
        sun.intensity = 2.45f;
        sun.shadows = LightShadows.Hard; // Crisp Valorant graphic shadows on Med/Low!
        sun.shadowStrength = 1.0f;
        sun.shadowBias = 0.05f;
        sun.shadowNormalBias = 0.40f;

        // Trilight Ambient + Linear Dusk Fog + Skybox (Contract D)
        RenderSettings.sun = sun;
        RenderSettings.skybox = s_Mats.Skybox;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = Hex("#6873A8") * 1.15f;
        RenderSettings.ambientEquatorColor = Hex("#9A808E");
        RenderSettings.ambientGroundColor = Hex("#7D6150") * 0.90f;
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = Hex("#B58E8C");
        RenderSettings.fogStartDistance = 65f;
        RenderSettings.fogEndDistance = 215f;

        // Global Volume -> BRANCH_Volume_MedHigh.asset
        GameObject volGo = new GameObject("Global_Volume");
        volGo.transform.SetParent(parent, false);
        Volume vol = volGo.AddComponent<Volume>();
        vol.isGlobal = true;
        vol.priority = 1f;
        VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>($"{SettingsDir}/BRANCH_Volume_MedHigh.asset");
        if (profile != null)
            vol.sharedProfile = profile;

        // BranchSceneBootstrap (VolumeManager update + LayerCullDistances + 60 FPS lock)
        GameObject bootGo = new GameObject("Branch_Bootstrap");
        bootGo.transform.SetParent(parent, false);
        BranchSceneBootstrap boot = bootGo.AddComponent<BranchSceneBootstrap>();
        boot.targetFrameRate = 60;
        boot.smallPropsCullDistance = 35f;
        boot.decalsCullDistance = 30f;
        boot.foliageCullDistance = 65f;
    }

    // =========================================================================
    // 2. ARENA GROUND (CUTOUT-DECOMPOSED FOR OCULUS & STAIRS!) & ELEVATED BASES
    // =========================================================================
    private static int BuildArenaGroundAndBases(JObject spec, Transform parent)
    {
        float[] bounds = ToFloatArray(spec["metrics"]["playable_bounds_xz"]);
        float minX = bounds[0], maxX = bounds[1], minZ = bounds[2], maxZ = bounds[3];

        // Collect all physical floor openings so players cleanly drop into Mid-Boss Oculus & descend all stairs!
        var cutouts = new List<Rect2D>
        {
            new Rect2D(-4.0f, 4.0f, -4.0f, 4.0f) // Central 8x8m Mid-Boss Oculus skylight shaft
        };

        foreach (JObject st in spec["stairs_ramps"])
        {
            float[] o = ToFloatArray(st["origin"]);
            float[] t = ToFloatArray(st["target"]);
            if (o[1] < -0.1f || t[1] < -0.1f)
            {
                float hw = st["width"].Value<float>() * 0.5f;
                float dx = t[0] - o[0];
                float dz = t[2] - o[2];
                float len = Mathf.Sqrt(dx * dx + dz * dz);
                float nx = len > 1e-4f ? -dz / len : 0f;
                float nz = len > 1e-4f ? dx / len : 1f;
                float rMinX = Mathf.Min(Mathf.Min(o[0] + nx * hw, o[0] - nx * hw), Mathf.Min(t[0] + nx * hw, t[0] - nx * hw));
                float rMaxX = Mathf.Max(Mathf.Max(o[0] + nx * hw, o[0] - nx * hw), Mathf.Max(t[0] + nx * hw, t[0] - nx * hw));
                float rMinZ = Mathf.Min(Mathf.Min(o[2] + nz * hw, o[2] - nz * hw), Mathf.Min(t[2] + nz * hw, t[2] - nz * hw));
                float rMaxZ = Mathf.Max(Mathf.Max(o[2] + nz * hw, o[2] - nz * hw), Mathf.Max(t[2] + nz * hw, t[2] - nz * hw));
                cutouts.Add(new Rect2D(rMinX, rMaxX, rMinZ, rMaxZ));
            }
        }

        // Build clean minimal slab decomposition at Y = -0.3..0.0m (0.3m thick deck -> 3.2m headroom over -3.5m)
        Transform floorGroup = CreateGroup("StreetFloor_Y0", parent);
        List<Rect2D> slabs = DecomposeFloorWithCutouts(minX, maxX, minZ, maxZ, cutouts);
        int idx = 0;
        foreach (Rect2D s in slabs)
        {
            float cx = 0.5f * (s.MinX + s.MaxX);
            float cz = 0.5f * (s.MinZ + s.MaxZ);
            float w = s.MaxX - s.MinX;
            float l = s.MaxZ - s.MinZ;
            GameObject slab = CreateStaticBox(
                $"StreetSlab_{idx:D2}",
                new Vector3(cx, -0.15f, cz),
                new Vector3(w, 0.30f, l),
                s_Mats.Street,
                floorGroup,
                StaticArchFlags);
            // Subtle zone tint variation via RSUV (West warm / Mid neutral / East cool)
            int pal = cx < -18f ? 1 : (cx > 18f ? 8 : 0);
            AttachEnvRsuv(slab, pal, 1.0f, 0.6f);
            idx++;
        }

        // Mid-Boss Oculus low stone parapet railing (0.9m tall, mantleable/jumpable! Pulses on LRT-1 Mid-Boss event!)
        Transform oculusRail = CreateGroup("MidBoss_Oculus_Parapet", parent);
        float railH = 0.90f, railT = 0.40f;
        CreateStaticBox("Oculus_Rail_N", new Vector3(0f, railH * 0.5f, 4.2f), new Vector3(8.8f, railH, railT), s_Mats.EnvMidFork, oculusRail, StaticSmallFlags);
        CreateStaticBox("Oculus_Rail_S", new Vector3(0f, railH * 0.5f, -4.2f), new Vector3(8.8f, railH, railT), s_Mats.EnvMidFork, oculusRail, StaticSmallFlags);
        CreateStaticBox("Oculus_Rail_W", new Vector3(-4.2f, railH * 0.5f, 0f), new Vector3(railT, railH, 8.0f), s_Mats.EnvMidFork, oculusRail, StaticSmallFlags);
        CreateStaticBox("Oculus_Rail_E", new Vector3(4.2f, railH * 0.5f, 0f), new Vector3(railT, railH, 8.0f), s_Mats.EnvMidFork, oculusRail, StaticSmallFlags);
        s_EventPulseTargets.Add(AttachEnvRsuv(oculusRail.gameObject, 0, 1.0f, 0.7f));

        // Arena Perimeter Boundary Containment Walls (4.5m tall around playable border)
        Transform borderGroup = CreateGroup("Arena_Boundary_Walls", parent);
        CreateStaticBox("Boundary_W", new Vector3(minX - 0.5f, 2.25f, 0f), new Vector3(1.0f, 4.5f, maxZ - minZ), s_Mats.EnvWest1896, borderGroup, StaticArchFlags);
        CreateStaticBox("Boundary_E", new Vector3(maxX + 0.5f, 2.25f, 0f), new Vector3(1.0f, 4.5f, maxZ - minZ), s_Mats.EnvEast2026, borderGroup, StaticArchFlags);
        CreateStaticBox("Boundary_S", new Vector3(0f, 2.25f, minZ - 0.5f), new Vector3(maxX - minX + 2f, 4.5f, 1.0f), s_Mats.EnvMidFork, borderGroup, StaticArchFlags);
        CreateStaticBox("Boundary_N", new Vector3(0f, 2.25f, maxZ + 0.5f), new Vector3(maxX - minX + 2f, 4.5f, 1.0f), s_Mats.EnvMidFork, borderGroup, StaticArchFlags);

        // Elevated Bases (+1.5m Courtyard with real Patron Pit cutout!) & Spawn Overlooks (+3.0m)
        Transform basesGroup = CreateGroup("Elevated_Bases", parent);
        foreach (JObject b in spec["bases"])
        {
            string bName = b["name"].Value<string>();
            float bx = b["x"].Value<float>();
            float by = b["y"].Value<float>();
            float bz = b["z"].Value<float>();
            float bw = b["w"].Value<float>();
            float bl = b["l"].Value<float>();
            bool isAmber = b["team"].Value<string>() == "amber";
            int pal = isAmber ? 3 : 10;

            if (b["patron_pit_center"] != null)
            {
                // Decompose +1.5m courtyard around sunken Patron Pit (11x11m cutout -> Y=0.0m pit floor!)
                float[] pc = ToFloatArray(b["patron_pit_center"]);
                float pr = b["patron_pit_radius"].Value<float>();
                var pitCut = new List<Rect2D> { new Rect2D(pc[0] - pr, pc[0] + pr, pc[2] - pr, pc[2] + pr) };
                List<Rect2D> baseSlabs = DecomposeFloorWithCutouts(bx - bw * 0.5f, bx + bw * 0.5f, bz - bl * 0.5f, bz + bl * 0.5f, pitCut);
                Transform cGroup = CreateGroup(bName, basesGroup);
                for (int i = 0; i < baseSlabs.Count; i++)
                {
                    Rect2D r = baseSlabs[i];
                    GameObject bs = CreateStaticBox(
                        $"{bName}_Slab_{i}",
                        new Vector3(0.5f * (r.MinX + r.MaxX), by * 0.5f, 0.5f * (r.MinZ + r.MaxZ)),
                        new Vector3(r.MaxX - r.MinX, by, r.MaxZ - r.MinZ),
                        s_Mats.Roof,
                        cGroup,
                        StaticArchFlags);
                    AttachEnvRsuv(bs, pal, 1.0f, 0.8f);
                }
            }
            else
            {
                // Spawn Overlook (+3.0m)
                GameObject sp = CreateStaticBox(
                    bName,
                    new Vector3(bx, by * 0.5f, bz),
                    new Vector3(bw, by, bl),
                    s_Mats.Roof,
                    basesGroup,
                    StaticArchFlags);
                AttachEnvRsuv(sp, pal, 1.05f, 0.5f);
            }
        }

        return slabs.Count;
    }

    // =========================================================================
    // 3. SUBTERRANEAN STRATUM (-3.5m Mid-Boss Cistern, Tunnels, Underpasses)
    // =========================================================================
    private static int BuildUndergroundStratum(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject u in spec["underground_zones"])
        {
            string uName = u["name"].Value<string>();
            float ux = u["x"].Value<float>();
            float uy = u["y"].Value<float>();
            float uz = u["z"].Value<float>();
            float uw = u["w"].Value<float>();
            float ul = u["l"].Value<float>();
            float ceilH = u["ceiling_h"]?.Value<float>() ?? 3.2f;

            Transform uGroup = CreateGroup(uName, parent);

            // Solid subterranean floor at Y = -3.5m
            CreateStaticBox(
                $"{uName}_Floor",
                new Vector3(ux, uy - 0.15f, uz),
                new Vector3(uw, 0.30f, ul),
                s_Mats.Underpass,
                uGroup,
                StaticArchFlags);

            // Side retaining walls (leaving openings where ramps/tunnels enter!)
            float wallY = uy + ceilH * 0.5f;
            if (uName == "MidBoss_Pit")
            {
                // 4 outer boundary walls w/ openings for SW/NE stairs (X=+-9.5, Z=+-11) & W/E tunnels (X=+-12, Z=+-2)
                CreateStaticBox("Pit_Wall_N_Main", new Vector3(-2.5f, wallY, uz + ul * 0.5f), new Vector3(19.0f, ceilH, 0.4f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox("Pit_Wall_S_Main", new Vector3(2.5f, wallY, uz - ul * 0.5f), new Vector3(19.0f, ceilH, 0.4f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox("Pit_Wall_W_North", new Vector3(ux - uw * 0.5f, wallY, 6.25f), new Vector3(0.4f, ceilH, 11.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox("Pit_Wall_W_South", new Vector3(ux - uw * 0.5f, wallY, -8.25f), new Vector3(0.4f, ceilH, 7.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox("Pit_Wall_E_South", new Vector3(ux + uw * 0.5f, wallY, -6.25f), new Vector3(0.4f, ceilH, 11.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox("Pit_Wall_E_North", new Vector3(ux + uw * 0.5f, wallY, 8.25f), new Vector3(0.4f, ceilH, 7.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);

                // Warm sodium/amber baked-only practical accent light inside cistern (0 realtime cost!)
                AddBakedAccentLight(uGroup, "Light_MidBoss_Sodium", new Vector3(0f, uy + 2.7f, 0f), Hex("#FFAA52"), 4.2f, 16f);
            }
            else if (uName.Contains("MidBoss_Tunnel"))
            {
                // North and South walls along X-running tunnel
                CreateStaticBox($"{uName}_Wall_N", new Vector3(ux, wallY, uz + ul * 0.5f), new Vector3(uw, ceilH, 0.35f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox($"{uName}_Wall_S", new Vector3(ux, wallY, uz - ul * 0.5f), new Vector3(uw, ceilH, 0.35f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
            }
            else
            {
                // Quiapo Underpass (SE) / Estero Crypt (NW): outer wall + inner wall w/ central Veil doorway
                float outerSide = ux > 0 ? (ux + uw * 0.5f) : (ux - uw * 0.5f);
                float innerSide = ux > 0 ? (ux - uw * 0.5f) : (ux + uw * 0.5f);
                CreateStaticBox($"{uName}_OuterWall", new Vector3(outerSide, wallY, uz), new Vector3(0.4f, ceilH, ul), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox($"{uName}_InnerWall_A", new Vector3(innerSide, wallY, uz - 8.25f), new Vector3(0.4f, ceilH, 9.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);
                CreateStaticBox($"{uName}_InnerWall_B", new Vector3(innerSide, wallY, uz + 8.25f), new Vector3(0.4f, ceilH, 9.5f), s_Mats.EnvUnderpass, uGroup, StaticArchFlags);

                // Acoustic shallow-water strip (3cm visual cue) + AudioReverbZone!
                if (u["acoustic_water"]?.Value<bool>() == true)
                {
                    GameObject waterStrip = CreateVisualOnlyBox(
                        $"{uName}_AcousticWater",
                        new Vector3(ux, uy + 0.015f, uz),
                        new Vector3(4.5f, 0.03f, ul - 2.0f),
                        s_Mats.ZiplineMid,
                        uGroup);
                    waterStrip.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

                    GameObject audioGo = new GameObject($"{uName}_ReverbZone");
                    audioGo.transform.SetParent(uGroup, false);
                    audioGo.transform.position = new Vector3(ux, uy + 1.5f, uz);
                    AudioReverbZone rz = audioGo.AddComponent<AudioReverbZone>();
                    rz.reverbPreset = AudioReverbPreset.SewerPipe;
                    rz.minDistance = 8f;
                    rz.maxDistance = 18f;
                }

                AddBakedAccentLight(uGroup, $"{uName}_PracticalLight", new Vector3(ux, uy + 2.7f, uz), Hex("#FFD088"), 3.2f, 14f);
            }

            count++;
        }
        return count;
    }

    // =========================================================================
    // 4. WALKABLE BUILDINGS & ROOFTOPS (20 Shell/Visual Permeable Shophouses!)
    // =========================================================================
    private static int BuildBuildingsAndRooftops(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject b in spec["buildings_rooftops"])
        {
            string bName = b["name"].Value<string>();
            float bx = b["x"].Value<float>();
            float by = b["y"].Value<float>();
            float bz = b["z"].Value<float>();
            float bw = b["w"].Value<float>();
            float bl = b["l"].Value<float>();
            float bh = b["h"].Value<float>();
            string era = b["era"]?.Value<string>() ?? "Mid_TimeFork";

            Material wallMat = era == "1896_Escolta" ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026;
            int pal = era == "1896_Escolta" ? (1 + (count % 5)) : (8 + (count % 5));

            GameObject shell = InstantiateShell("PF_Shell_Building", bName, new Vector3(bx, by, bz), Quaternion.identity, parent);
            Transform colRoot = shell.transform.Find("Colliders");
            Transform visRoot = shell.transform.Find("Visual");

            bool hasShutterCorridor = bName.Contains("Imprenta") || bName.Contains("Karinderya");
            bool hasCenterZaguan = bName.Contains("Azotea") || bName.Contains("Concourse") || bName.Contains("MidGate") || bName.Contains("BaseFlank");
            bool hasDualZaguan = bName.Contains("EscoltaRow") || bName.Contains("AvenidaRow");

            if (hasShutterCorridor)
            {
                // Hollow ground-floor 3.5m x 2.8m E-W gank corridor directly behind Destructible Shutters!
                float passH = 2.8f;
                float passW = 3.5f;
                float wingL = (bl - passW) * 0.5f;
                float wingOffset = (passW + wingL) * 0.5f;
                float upperH = bh - passH;

                AddShellSegment(colRoot, visRoot, "Wing_N", new Vector3(0f, passH * 0.5f, wingOffset), new Vector3(bw, passH, wingL), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "Wing_S", new Vector3(0f, passH * 0.5f, -wingOffset), new Vector3(bw, passH, wingL), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "RoofDeck", new Vector3(0f, passH + upperH * 0.5f, 0f), new Vector3(bw, upperH, bl), s_Mats.Roof, StaticArchFlags);
            }
            else if (hasCenterZaguan)
            {
                // Open 4.0m x 3.2m ground-floor Zaguan archway cutting cleanly through E-W!
                float archH = 3.2f;
                float archW = 4.0f;
                float wingL = (bl - archW) * 0.5f;
                float wingOffset = (archW + wingL) * 0.5f;
                float upperH = bh - archH;

                AddShellSegment(colRoot, visRoot, "Wing_N", new Vector3(0f, archH * 0.5f, wingOffset), new Vector3(bw, archH, wingL), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "Wing_S", new Vector3(0f, archH * 0.5f, -wingOffset), new Vector3(bw, archH, wingL), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "RoofDeck", new Vector3(0f, archH + upperH * 0.5f, 0f), new Vector3(bw, upperH, bl), s_Mats.Roof, StaticArchFlags);
            }
            else if (hasDualZaguan)
            {
                // Two 4.0m ground-floor Zaguan breezeways at local Z = +-6.0m (world Z = -28 & -40)!
                float archH = 3.2f;
                float upperH = bh - archH;
                AddShellSegment(colRoot, visRoot, "Pier_N", new Vector3(0f, archH * 0.5f, 9.0f), new Vector3(bw, archH, 2.0f), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "Pier_Mid", new Vector3(0f, archH * 0.5f, 0.0f), new Vector3(bw, archH, 8.0f), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "Pier_S", new Vector3(0f, archH * 0.5f, -9.0f), new Vector3(bw, archH, 2.0f), wallMat, StaticArchFlags);
                AddShellSegment(colRoot, visRoot, "RoofDeck", new Vector3(0f, archH + upperH * 0.5f, 0f), new Vector3(bw, upperH, bl), s_Mats.Roof, StaticArchFlags);
            }
            else
            {
                AddShellSegment(colRoot, visRoot, "MainBlock", new Vector3(0f, bh * 0.5f, 0f), new Vector3(bw, bh, bl), wallMat, StaticArchFlags);
            }

            AttachEnvRsuv(shell, pal, 0.96f + (count % 3) * 0.04f, 0.9f);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 5. CONTINUOUS +4.5m SKYLINE SPINE (5 FLUSH DECKS INCL. MID FOOTBRIDGE)
    // =========================================================================
    private static int BuildSkywalkSpine(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject d in spec["skywalk_decks"])
        {
            string dName = d["name"].Value<string>();
            float dx = d["x"].Value<float>();
            float dy = d["y"].Value<float>();
            float dz = d["z"].Value<float>();
            float dw = d["w"].Value<float>();
            float dl = d["l"].Value<float>();
            float thick = d["slab_thickness"]?.Value<float>() ?? 0.30f;

            GameObject shell = InstantiateShell("PF_Shell_SkywalkDeck", dName, new Vector3(dx, dy, dz), Quaternion.identity, parent);
            Transform colRoot = shell.transform.Find("Colliders");
            Transform visRoot = shell.transform.Find("Visual");

            // Walkable deck slab (top surface at Y = +4.5m, underside +4.2m)
            AddShellSegment(colRoot, visRoot, "DeckSlab", new Vector3(0f, -thick * 0.5f, 0f), new Vector3(dw, thick, dl), s_Mats.Roof, StaticArchFlags);

            // Low 0.9m bridge side rails on Mid_Steel_Footbridge (leaving central 8m Oculus drop window open!)
            if (dName == "Mid_Steel_Footbridge")
            {
                float wingLen = (dw - 8.0f) * 0.5f;
                float wingX = (8.0f + wingLen) * 0.5f;
                AddShellSegment(colRoot, visRoot, "Rail_NW", new Vector3(-wingX, 0.45f, dl * 0.5f - 0.15f), new Vector3(wingLen, 0.9f, 0.3f), s_Mats.EnvMidFork, StaticSmallFlags);
                AddShellSegment(colRoot, visRoot, "Rail_NE", new Vector3(wingX, 0.45f, dl * 0.5f - 0.15f), new Vector3(wingLen, 0.9f, 0.3f), s_Mats.EnvMidFork, StaticSmallFlags);
                AddShellSegment(colRoot, visRoot, "Rail_SW", new Vector3(-wingX, 0.45f, -dl * 0.5f + 0.15f), new Vector3(wingLen, 0.9f, 0.3f), s_Mats.EnvMidFork, StaticSmallFlags);
                AddShellSegment(colRoot, visRoot, "Rail_SE", new Vector3(wingX, 0.45f, -dl * 0.5f + 0.15f), new Vector3(wingLen, 0.9f, 0.3f), s_Mats.EnvMidFork, StaticSmallFlags);
            }

            AttachEnvRsuv(shell, dx < -1f ? 2 : (dx > 1f ? 9 : 0), 1.0f, 0.6f);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 6. MANDATORY 16 WALKABLE 2.5m OVERHANGS & CATWALKS
    // =========================================================================
    private static int BuildOverhangsCatwalks(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject ov in spec["overhangs_catwalks"])
        {
            string oName = ov["name"].Value<string>();
            float ox = ov["x"].Value<float>();
            float oy = ov["y"].Value<float>();
            float oz = ov["z"].Value<float>();
            float ow = ov["w"].Value<float>();
            float ol = ov["l"].Value<float>();
            float thick = ov["slab_thickness"]?.Value<float>() ?? 0.30f;

            GameObject shell = InstantiateShell("PF_Shell_OverhangCatwalk", oName, new Vector3(ox, oy, oz), Quaternion.identity, parent);
            Transform colRoot = shell.transform.Find("Colliders");
            Transform visRoot = shell.transform.Find("Visual");

            Material mat = ox < 0 ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026;
            AddShellSegment(colRoot, visRoot, "DeckSlab", new Vector3(0f, -thick * 0.5f, 0f), new Vector3(ow, thick, ol), mat, StaticArchFlags);
            AttachEnvRsuv(shell, ox < 0 ? 4 : 11, 1.02f, 0.5f);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 7. ALL 28 SMOOTH WALKABLE STAIRS / RAMPS + ROOF LANDINGS
    // =========================================================================
    private static int BuildStairsAndRamps(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject st in spec["stairs_ramps"])
        {
            string sName = st["name"].Value<string>();
            Vector3 p0 = ToVec3(st["origin"]);
            Vector3 p1 = ToVec3(st["target"]);
            float width = st["width"].Value<float>();

            Vector3 delta = p1 - p0;
            float length = delta.magnitude;
            Vector3 mid = 0.5f * (p0 + p1);
            Quaternion rot = Quaternion.LookRotation(delta.normalized, Vector3.up);

            // Smooth walkable inclined ramp slab (top face aligns with p0 -> p1 line, 0.30m thick underneath!)
            GameObject rampGo = new GameObject(sName);
            rampGo.transform.SetParent(parent, false);
            rampGo.transform.SetPositionAndRotation(mid, rot);

            Vector3 slabOffset = new Vector3(0f, -0.15f, 0f);
            Vector3 slabSize = new Vector3(width, 0.30f, length);
            AddBoxCollider(rampGo, "PlayerClip_Ramp", slabOffset, slabSize);
            GameObject vis = AddVisualBox(rampGo, "Visual_Ramp", slabOffset, slabSize, s_Mats.Roof);
            GameObjectUtility.SetStaticEditorFlags(vis, StaticArchFlags);

            if (st["landing"] is JObject ld)
            {
                float lx = ld["x"].Value<float>();
                float ly = ld["y"].Value<float>();
                float lz = ld["z"].Value<float>();
                float lw = ld["w"].Value<float>();
                float ll = ld["l"].Value<float>();
                CreateStaticBox(
                    $"{sName}_Landing",
                    new Vector3(lx, ly - 0.15f, lz),
                    new Vector3(lw, 0.30f, ll),
                    s_Mats.Roof,
                    parent,
                    StaticArchFlags);
            }
            count++;
        }
        return count;
    }

    // =========================================================================
    // 8. TRAVERSAL & INTERACTIVES (SPLINE ZIPLINES, CABLES, LRT, PADS, ROPES, TP, SHUTTERS)
    // =========================================================================
    private static int BuildSplineZiplines(JObject spec, Transform parent)
    {
        Transform zipGroup = CreateGroup("Ziplines", parent);
        int count = 0;
        foreach (JObject lane in spec["lanes"])
        {
            string id = lane["id"].Value<string>();
            GameObject go = new GameObject($"Zipline_{id}");
            go.transform.SetParent(zipGroup, false);

            SplineContainer sc = go.AddComponent<SplineContainer>();
            Spline spline = sc.Spline;
            spline.Clear();
            foreach (JArray wp in lane["waypoints_xyz"])
            {
                float3 pt = new float3(wp[0].Value<float>(), wp[1].Value<float>(), wp[2].Value<float>());
                spline.Add(new BezierKnot(pt), TangentMode.AutoSmooth);
            }

            // Bake lightweight 6-sided tube mesh asset (zero runtime SplineExtrude CPU overhead!)
            Mesh tubeMesh = new Mesh { name = $"Mesh_Zipline_{id}" };
            SplineMesh.Extrude(spline, tubeMesh, 0.09f, 6, 96, true);
            Mesh savedMesh = SaveMeshAsset(tubeMesh, $"{MeshOutDir}/Mesh_Zipline_{id}.asset");

            MeshFilter mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = savedMesh;
            MeshRenderer mr = go.AddComponent<MeshRenderer>();
            mr.shadowCastingMode = ShadowCastingMode.Off;
            if (id.Contains("West")) mr.sharedMaterial = s_Mats.ZiplineWest;
            else if (id.Contains("East")) mr.sharedMaterial = s_Mats.ZiplineEast;
            else mr.sharedMaterial = s_Mats.ZiplineMid;

            RendererUserValueAuthoring rsuv = go.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetZiplineReversed(false);

            BranchZipline zip = go.AddComponent<BranchZipline>();
            zip.splineContainer = sc;
            zip.railRenderer = mr;
            zip.laneId = id;
            zip.rideSpeed = id.Contains("Mid") ? 15.0f : 16.5f;
            zip.attachRadius = 3.2f;
            zip.hangVerticalOffset = -1.35f;
            zip.reverseDirection = false;
            zip.CacheLength();
            zip.ApplyOwnershipVisual();

            count++;
        }
        return count;
    }

    private static int BuildOverheadUtilityCables(Transform parent)
    {
        Transform cableGroup = CreateGroup("Overhead_Utility_Cables", parent);
        // Iconic sagging Manila catenary wires slung across Mid Crossing & side streets (non-colliding, castShadows=Off!)
        (string name, Vector3 a, Vector3 b, float sag)[] cables =
        {
            ("Cable_Mid_S1", new Vector3(-15f, 5.2f, -12f), new Vector3(15f, 5.2f, -12f), 0.75f),
            ("Cable_Mid_S2", new Vector3(-15f, 5.5f, -20f), new Vector3(15f, 5.5f, -20f), 0.65f),
            ("Cable_Mid_N1", new Vector3(-15f, 5.2f, 12f),  new Vector3(15f, 5.2f, 12f),  0.75f),
            ("Cable_Mid_N2", new Vector3(-15f, 5.5f, 20f),  new Vector3(15f, 5.5f, 20f),  0.65f),
            ("Cable_Escolta_S", new Vector3(-51f, 5.1f, -30f), new Vector3(-74f, 5.4f, -26f), 0.55f),
            ("Cable_Avenida_N", new Vector3(51f, 5.1f, 30f),   new Vector3(74f, 5.4f, 26f),  0.55f),
        };

        for (int i = 0; i < cables.Length; i++)
        {
            var (cName, a, b, sag) = cables[i];
            GameObject go = new GameObject(cName);
            go.transform.SetParent(cableGroup, false);

            var spline = new Spline();
            Vector3 mid = 0.5f * (a + b) - new Vector3(0f, sag, 0f);
            spline.Add(new BezierKnot(new float3(a.x, a.y, a.z)), TangentMode.AutoSmooth);
            spline.Add(new BezierKnot(new float3(mid.x, mid.y, mid.z)), TangentMode.AutoSmooth);
            spline.Add(new BezierKnot(new float3(b.x, b.y, b.z)), TangentMode.AutoSmooth);

            Mesh wireMesh = new Mesh { name = $"Mesh_{cName}" };
            SplineMesh.Extrude(spline, wireMesh, 0.025f, 3, 14, false);
            Mesh savedMesh = SaveMeshAsset(wireMesh, $"{MeshOutDir}/Mesh_{cName}.asset");

            go.AddComponent<MeshFilter>().sharedMesh = savedMesh;
            MeshRenderer mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = s_Mats.Underpass;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.OccludeeStatic);
        }
        return cables.Length;
    }

    private static void BuildLrtEventTrack(JObject spec, Transform parent)
    {
        JObject lrt = (JObject)spec["lrt_event_spline"];
        float lx = lrt["x"].Value<float>();
        float ly = lrt["y"].Value<float>();
        float z0 = lrt["z_start"].Value<float>();
        float z1 = lrt["z_end"].Value<float>();

        Transform lrtGroup = CreateGroup("LRT_Event_Track_Y9p5", parent);
        GameObject trackGo = new GameObject("LRT1_SplineTrack");
        trackGo.transform.SetParent(lrtGroup, false);

        SplineContainer sc = trackGo.AddComponent<SplineContainer>();
        Spline spline = sc.Spline;
        spline.Clear();
        foreach (JArray wp in lrt["waypoints_xyz"])
            spline.Add(new BezierKnot(new float3(wp[0].Value<float>(), wp[1].Value<float>(), wp[2].Value<float>())), TangentMode.Linear);

        // Non-playable viaduct girder deck at X=+78, Y=+9.5 (clears +4.5m concourse, +7.0m zipline, +8.0m canopy!)
        CreateVisualOnlyBox("LRT1_UpperViaduct_Deck", new Vector3(lx, ly - 0.45f, 0.5f * (z0 + z1)), new Vector3(4.2f, 0.9f, z1 - z0), s_Mats.EnvEast2026, lrtGroup);

        // 3-car stylized pass-by train placeholder (swapped to SM_LRT1_PassbyTrain in Wave 3)
        GameObject trainRoot = new GameObject("LRT1_EventTrain_Controller");
        trainRoot.transform.SetParent(lrtGroup, false);
        GameObject trainVisual = new GameObject("LRT1_EventTrain");
        trainVisual.transform.SetParent(trainRoot.transform, false);
        trainVisual.transform.position = new Vector3(lx, ly, z0 + 15f);
        for (int car = -1; car <= 1; car++)
        {
            GameObject carVis = AddVisualBox(trainVisual, $"Car_{car + 2}", new Vector3(0f, 1.5f, car * 10.5f), new Vector3(2.8f, 3.0f, 9.6f), s_Mats.EnvEast2026, false);
            carVis.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
        }
        BranchLrtEventTrain trainComp = trainRoot.AddComponent<BranchLrtEventTrain>();
        trainComp.splineContainer = sc;
        trainComp.trainTransform = trainVisual.transform;
        trainComp.passDuration = 7.5f;
        trainComp.autoLoopInPreview = false;
        trainComp.eventPulseTargets = s_EventPulseTargets.ToArray();
    }

    private static int BuildJumpPads(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("JumpPads", parent);
        int count = 0;
        foreach (JObject jp in spec["jump_pads"])
        {
            string jName = jp["name"].Value<string>();
            Vector3 origin = ToVec3(jp["origin"]);
            Vector3 vel = ToVec3(jp["launch_vel"]);

            GameObject inst = InstantiateShell("PF_Shell_JumpPad", jName, origin, Quaternion.identity, grp);
            BranchJumpPad comp = inst.AddComponent<BranchJumpPad>();
            comp.launchVelocity = vel;
            comp.triggerRadius = 1.6f;
            comp.cooldown = 0.35f;
            comp.padId = jName;
            count++;
        }
        return count;
    }

    private static int BuildClimbRopes(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("ClimbRopes", parent);
        int count = 0;
        foreach (JObject rp in spec["climb_ropes"])
        {
            string rName = rp["name"].Value<string>();
            Vector3 origin = ToVec3(rp["origin"]);
            Vector3 target = ToVec3(rp["target"]);
            float h = Mathf.Max(1.0f, target.y - origin.y);

            // Orient rope +Z exit directly onto the target rooftop!
            Quaternion rot;
            if (rName.Contains("Imprenta_Mid"))
                rot = origin.x < 0f ? Quaternion.Euler(0f, 270f, 0f) : Quaternion.Euler(0f, 90f, 0f);
            else
                rot = origin.z < 0f ? Quaternion.identity : Quaternion.Euler(0f, 180f, 0f);

            GameObject inst = InstantiateShell("PF_Shell_ClimbRope", rName, origin, rot, grp);
            Transform vis = inst.transform.Find("Visual/Vis_Rope");
            if (vis != null)
            {
                vis.localPosition = new Vector3(0f, h * 0.5f, 0f);
                vis.localScale = new Vector3(0.10f, h * 0.5f, 0.10f);
            }
            BoxCollider bc = inst.GetComponentInChildren<BoxCollider>();
            if (bc != null)
            {
                bc.center = new Vector3(0f, h * 0.5f, 0f);
                bc.size = new Vector3(1.2f, h, 1.2f);
            }

            BranchClimbRope comp = inst.AddComponent<BranchClimbRope>();
            comp.bottomPointLocal = Vector3.zero;
            comp.topPointLocal = new Vector3(0f, h, 0f);
            comp.topExitOffsetLocal = new Vector3(0f, 0.25f, 0.90f);
            comp.climbSpeed = 6.5f;
            comp.attachRadius = 1.45f;
            comp.ropeId = rName;
            count++;
        }
        return count;
    }

    private static int BuildTeleporters(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("Teleporters", parent);
        var byName = new Dictionary<string, (GameObject go, BranchTeleporter comp, string linkName)>();

        foreach (JObject mn in spec["macro_nodes"])
        {
            if (mn["type"].Value<string>() != "Teleporter")
                continue;
            string tName = mn["name"].Value<string>();
            Vector3 pos = new Vector3(mn["x"].Value<float>(), mn["y"].Value<float>(), mn["z"].Value<float>());
            string linkName = mn["links_to"].Value<string>();

            // Face teleporter exit (+Z) inward toward the adjacent outer lane!
            Quaternion rot = pos.x < 0f ? Quaternion.Euler(0f, 90f, 0f) : Quaternion.Euler(0f, 270f, 0f);
            GameObject inst = InstantiateShell("PF_Shell_Teleporter", tName, pos, rot, grp);
            BranchTeleporter comp = inst.AddComponent<BranchTeleporter>();
            comp.exitOffsetLocal = new Vector3(0f, 0.1f, 2.2f);
            comp.channelDuration = mn["channel_s"]?.Value<float>() ?? 2.5f;
            comp.cooldown = mn["cooldown_s"]?.Value<float>() ?? 20.0f;
            comp.teleporterId = tName;
            byName[tName] = (inst, comp, linkName);
        }

        // Cross-link paired Outer Teleporters
        foreach (var kvp in byName)
        {
            if (byName.TryGetValue(kvp.Value.linkName, out var linked))
                kvp.Value.comp.linkedTeleporter = linked.comp;
        }
        return byName.Count;
    }

    private static int BuildDestructibleShutters(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("DestructibleShutters", parent);
        int count = 0;
        foreach (JObject sh in spec["destructible_shutters"])
        {
            string sName = sh["name"].Value<string>();
            Vector3 pos = new Vector3(sh["x"].Value<float>(), sh["y"].Value<float>(), sh["z"].Value<float>());
            float hp = sh["hp"]?.Value<float>() ?? 300f;

            GameObject inst = InstantiateShell("PF_Shell_Shutter", sName, pos, Quaternion.identity, grp);
            MeshRenderer mr = inst.GetComponentInChildren<MeshRenderer>();
            if (mr != null)
                mr.sharedMaterial = pos.x < 0 ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026;

            RendererUserValueAuthoring rsuv = inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetEnvironmentValues(pos.x < 0 ? 5 : 12, 1.0f, 0.7f, 0, 1.0f, 0.0f);

            BranchDestructibleShutter comp = inst.AddComponent<BranchDestructibleShutter>();
            comp.maxHealth = hp;
            comp.shutterRenderer = mr;
            comp.blockingCollider = inst.GetComponentInChildren<Collider>();
            Transform visTf = inst.transform.Find("Visual");
            comp.intactVisualRoot = visTf != null ? visTf.gameObject : null;
            comp.rsuvAuthoring = rsuv;
            comp.shutterId = sName;
            count++;
        }
        return count;
    }

    private static int BuildWallBounceLedges(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("WallBounceLedges", parent);
        int count = 0;
        foreach (JObject wb in spec["wall_bounce_ledges"])
        {
            string wName = wb["name"].Value<string>();
            Vector3 pos = new Vector3(wb["x"].Value<float>(), wb["y"].Value<float>(), wb["z"].Value<float>());
            Vector3 size = new Vector3(wb["w"].Value<float>(), wb["h"].Value<float>(), wb["l"].Value<float>());
            CreateStaticBox(wName, pos, size, pos.x < 0 ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026, grp, StaticSmallFlags);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 9. COSMIC VEILS (18) & JUKE CLOSETS (6)
    // =========================================================================
    private static int BuildCosmicVeils(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("CosmicVeils", parent);
        int count = 0;
        foreach (JObject v in spec["veils"])
        {
            string vName = v["name"].Value<string>();
            Vector3 pos = new Vector3(v["x"].Value<float>(), v["y"].Value<float>(), v["z"].Value<float>());
            float vw = v["w"].Value<float>();
            float vl = v["l"].Value<float>();
            float vh = v["h"].Value<float>();
            float[] n = ToFloatArray(v["normal_xz"]);

            Quaternion rot = Quaternion.LookRotation(new Vector3(n[0], 0f, n[1]).normalized, Vector3.up);
            GameObject inst = InstantiateShell("PF_Shell_Veil", vName, pos, rot, grp);
            Transform vis = inst.transform.Find("Visual/Vis_VeilCurtain");
            if (vis != null)
            {
                float span = Mathf.Max(vw, vl);
                vis.localPosition = new Vector3(0f, vh * 0.5f, 0f);
                vis.localScale = new Vector3(span, vh, 0.08f);
                MeshRenderer mr = vis.GetComponent<MeshRenderer>();
                if (mr != null)
                {
                    mr.sharedMaterial = s_Mats.Veil;
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                }
            }
            count++;
        }
        return count;
    }

    private static int BuildJukeClosets(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("JukeClosets", parent);
        int count = 0;
        foreach (JObject jk in spec["juke_closets"])
        {
            string jName = jk["name"].Value<string>();
            Vector3 pos = new Vector3(jk["x"].Value<float>(), jk["y"].Value<float>(), jk["z"].Value<float>());
            float jw = jk["w"].Value<float>();
            float jl = jk["l"].Value<float>();
            float jh = jk["h"].Value<float>();
            // Recessed LoS lip + roof overhang framing the juke pocket
            CreateStaticBox($"{jName}_Roof", pos + new Vector3(0f, jh, 0f), new Vector3(jw, 0.25f, jl), s_Mats.Roof, grp, StaticSmallFlags);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 10. OBJECTIVES (30), JUNGLE CAMPS, SINNER ALTARS, BRIDGE BUFFS, MACRO, BREAKABLES
    // =========================================================================
    private static int BuildObjectives(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("Objectives", parent);
        int count = 0;
        foreach (JObject ob in spec["objectives"])
        {
            string oName = ob["name"].Value<string>();
            string oType = ob["type"].Value<string>();
            Vector3 pos = new Vector3(ob["x"].Value<float>(), ob["y"].Value<float>(), ob["z"].Value<float>());
            float rad = ob["radius"].Value<float>();
            bool isAmber = ob["team"].Value<string>() == "amber";

            GameObject inst = InstantiateShell("PF_Shell_Objective", oName, pos, Quaternion.identity, grp);
            float h = oType == "PatronCore" ? 4.8f : (oType == "WalkerT2" ? 4.2f : 3.2f);
            float dia = Mathf.Min(rad * 1.1f, 4.2f);

            Transform vis = inst.transform.Find("Visual/Vis_Objective");
            if (vis != null)
            {
                vis.localPosition = new Vector3(0f, h * 0.5f, 0f);
                vis.localScale = new Vector3(dia, h * 0.5f, dia);
            }
            BoxCollider bc = inst.GetComponentInChildren<BoxCollider>();
            if (bc != null)
            {
                bc.center = new Vector3(0f, h * 0.5f, 0f);
                bc.size = new Vector3(dia, h, dia);
            }

            AttachEnvRsuv(inst, isAmber ? 3 : 10, 1.08f, 0.3f);
            count++;
        }
        return count;
    }

    private static int BuildJungleCamps(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("JungleCamps", parent);
        int count = 0;
        foreach (JObject jc in spec["jungle_camps"])
        {
            string cName = jc["name"].Value<string>();
            string tier = jc["tier"].Value<string>();
            Vector3 pos = new Vector3(jc["x"].Value<float>(), jc["y"].Value<float>(), jc["z"].Value<float>());
            float d = tier == "T3_Large" ? 3.8f : (tier == "T2_Medium" ? 3.0f : 2.2f);
            GameObject pad = CreateVisualOnlyCylinder(cName, pos + new Vector3(0f, 0.04f, 0f), new Vector3(d, 0.04f, d), s_Mats.ZiplineEast, grp);
            pad.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            count++;
        }
        return count;
    }

    private static int BuildSinnerAltars(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("SinnerAltars", parent);
        int count = 0;
        foreach (JObject sa in spec["sinner_altars"])
        {
            string sName = sa["name"].Value<string>();
            Vector3 pos = new Vector3(sa["x"].Value<float>(), sa["y"].Value<float>(), sa["z"].Value<float>());
            Vector3 size = new Vector3(sa["w"].Value<float>(), sa["h"].Value<float>(), sa["l"].Value<float>());
            GameObject go = CreateStaticBox(sName, pos + new Vector3(0f, size.y * 0.5f, 0f), size, s_Mats.Cover, grp, StaticSmallFlags);
            AttachEnvRsuv(go, 4, 1.08f, 0.2f);
            count++;
        }
        return count;
    }

    private static int BuildBridgeBuffs(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("BridgeBuffs", parent);
        int count = 0;
        foreach (JObject bb in spec["bridge_buffs"])
        {
            string bName = bb["name"].Value<string>();
            Vector3 pos = new Vector3(bb["x"].Value<float>(), bb["y"].Value<float>(), bb["z"].Value<float>());
            GameObject ped = CreateVisualOnlyCylinder(bName, pos + new Vector3(0f, 0.55f, 0f), new Vector3(1.1f, 0.55f, 1.1f), s_Mats.ZiplineMid, grp);
            ped.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            count++;
        }
        return count;
    }

    private static int BuildMacroNodes(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("MacroNodes", parent);
        int count = 0;
        foreach (JObject mn in spec["macro_nodes"])
        {
            string mType = mn["type"].Value<string>();
            if (mType == "Teleporter")
                continue; // Handled in BuildTeleporters
            string mName = mn["name"].Value<string>();
            Vector3 pos = new Vector3(mn["x"].Value<float>(), mn["y"].Value<float>(), mn["z"].Value<float>());

            if (mType == "MidBoss")
            {
                Transform mb = CreateGroup(mName, grp);
                CreateVisualOnlyCylinder("MidBoss_CorePedestal", pos + new Vector3(0f, 1.4f, 0f), new Vector3(3.2f, 1.4f, 3.2f), s_Mats.Cover, mb);
                foreach (JArray off in mn["crystal_offsets_xz"])
                {
                    Vector3 cp = pos + new Vector3(off[0].Value<float>(), 1.2f, off[1].Value<float>());
                    GameObject cr = CreateVisualOnlyBox("Rejuvenator_CrystalAnchor", cp, new Vector3(0.55f, 1.1f, 0.55f), s_Mats.ZiplineMid, mb);
                    cr.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                }
            }
            else if (mType.Contains("Shop"))
            {
                GameObject sh = CreateStaticBox(mName, pos + new Vector3(0f, 1.25f, 0f), new Vector3(2.4f, 2.5f, 1.4f), s_Mats.WindowShop, grp, StaticSmallFlags);
                AttachEnvRsuv(sh, 6, 1.05f, 0.3f);
            }
            else
            {
                // Urn Altar (Primary / Comeback)
                GameObject ua = CreateVisualOnlyCylinder(mName, pos + new Vector3(0f, 0.45f, 0f), new Vector3(1.6f, 0.45f, 1.6f), s_Mats.ZiplineWest, grp);
                ua.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            }
            count++;
        }
        return count;
    }

    private static int BuildBreakables(JObject spec, Transform parent)
    {
        Transform grp = CreateGroup("BreakableParkourLines", parent);
        int count = 0;
        foreach (JObject br in spec["breakable_parkour_lines"])
        {
            string bName = br["name"].Value<string>();
            Vector3 pos = new Vector3(br["x"].Value<float>(), br["y"].Value<float>(), br["z"].Value<float>());
            InstantiateShell("PF_Shell_PropBreakable", bName, pos, Quaternion.identity, grp);
            count++;
        }
        return count;
    }

    // =========================================================================
    // 11. COVER BLOCKS (EXACT TWIN-SILHOUETTE PARITY SHELLS!)
    // =========================================================================
    private static int BuildCoverBlocks(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject cv in spec["cover_blocks"])
        {
            string cName = cv["name"].Value<string>();
            string cls = cv["cover_class"].Value<string>();
            Vector3 pos = new Vector3(cv["x"].Value<float>(), cv["y"].Value<float>(), cv["z"].Value<float>());
            float cw = cv["w"].Value<float>();
            float cl = cv["l"].Value<float>();
            float ch = cv["h"].Value<float>();
            float rotY = cv["rot_y"]?.Value<float>() ?? 0f;
            Quaternion rot = Quaternion.Euler(0f, rotY, 0f);

            GameObject inst;
            if (cls == "vehicle_full")
            {
                inst = InstantiateShell("PF_Shell_VehicleCover", cName, pos, rot, parent);
                AttachEnvRsuv(inst, pos.x < 0 ? 3 : 12, 1.0f, 0.5f);
            }
            else if (cls == "pillar_full")
            {
                inst = InstantiateShell("PF_Shell_PillarCover", cName, pos, rot, parent);
                foreach (MeshRenderer mr in inst.GetComponentsInChildren<MeshRenderer>())
                    mr.sharedMaterial = pos.x < 0 ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026;
                AttachEnvRsuv(inst, pos.x < 0 ? 2 : 9, 1.0f, 0.8f);
            }
            else if (cls == "waist_chest")
            {
                inst = InstantiateShell("PF_Shell_WaistCover", cName, pos, rot, parent);
                AttachEnvRsuv(inst, pos.x < 0 ? 4 : 10, 1.0f, 0.6f);
            }
            else
            {
                // full_blocker (Cover_Mid_Island) & pit_pillar (Mid-Boss Pit 4 pillars)
                inst = InstantiateShell("PF_Shell_FullBlocker", cName, pos, rot, parent);
                Transform colRoot = inst.transform.Find("Colliders");
                Transform visRoot = inst.transform.Find("Visual");
                Material mat = cls == "pit_pillar" ? s_Mats.EnvUnderpass : s_Mats.EnvMidFork;
                AddShellSegment(colRoot, visRoot, "BlockerBody", new Vector3(0f, ch * 0.5f, 0f), new Vector3(cw, ch, cl), mat, StaticArchFlags);
            }
            count++;
        }
        return count;
    }

    // =========================================================================
    // 12. SILHOUETTE LANDMARKS (SKYLINE COMPASS ANCHORS)
    // =========================================================================
    private static int BuildLandmarks(JObject spec, Transform parent)
    {
        int count = 0;
        foreach (JObject lm in spec["landmarks"])
        {
            string lName = lm["name"].Value<string>();
            if (lName == "Mid_Boss_Sunken_Court" || lName == "Mid_Steel_Footbridge" || lName.Contains("StationHub") || lName.Contains("IntramurosGate"))
                continue; // Already built as active playable geometry!

            Vector3 pos = new Vector3(lm["x"].Value<float>(), lm["y"].Value<float>(), lm["z"].Value<float>());
            float lw = lm["w"].Value<float>();
            float ll = lm["l"].Value<float>();
            float lh = lm["h"].Value<float>();

            if (lName == "East_LRT1_Carriedo_Canopy")
            {
                // Elevated canopy roof hovering from +6.5m to +8.0m (open below, clears +9.5m LRT train track!)
                GameObject roof = CreateVisualOnlyBox(lName, new Vector3(pos.x, pos.y + lh - 0.5f, pos.z), new Vector3(lw, 1.0f, ll), s_Mats.EnvEast2026, parent);
                s_EventPulseTargets.Add(AttachEnvRsuv(roof, 10, 1.08f, 0.2f));
            }
            else if (lName == "West_1896_Church_BellTower")
            {
                // Iconic 22m Baroque Bell Tower silhouette above NW Crypt!
                Transform tower = CreateGroup(lName, parent);
                CreateVisualOnlyBox("Nave_Base", new Vector3(pos.x, 4.5f, pos.z), new Vector3(lw, 9.0f, ll), s_Mats.EnvWest1896, tower);
                CreateVisualOnlyBox("Bell_Spire", new Vector3(pos.x, 15.5f, pos.z), new Vector3(5.5f, 13.0f, 5.5f), s_Mats.EnvWest1896, tower);
                AttachEnvRsuv(tower.gameObject, 3, 1.04f, 0.6f);
            }
            else
            {
                // A Cloister Arcade & LRT Sidewalk Arcade roof canopies (open walkable street underneath!)
                GameObject arcRoof = CreateStaticBox(
                    $"{lName}_Roof",
                    new Vector3(pos.x, lh, pos.z),
                    new Vector3(lw, 0.4f, ll),
                    pos.x < 0 ? s_Mats.EnvWest1896 : s_Mats.EnvEast2026,
                    parent,
                    StaticArchFlags);
                AttachEnvRsuv(arcRoof, pos.x < 0 ? 2 : 9, 1.0f, 0.5f);
            }
            count++;
        }
        return count;
    }

    // =========================================================================
    // 13. PLAYABLE DEADLOCK HERO + CINEMACHINE OTS + 4 MID READABILITY STAND-INS
    // =========================================================================
    private static void BuildPlayerAndReadabilityStandIns(Transform parent)
    {
        // Playable Hero at (0, 0.05, -28) looking North (+Z) directly into Mid Crossing!
        GameObject playerGo = new GameObject("Player_DeadlockHero");
        playerGo.transform.SetParent(parent, false);
        playerGo.transform.SetPositionAndRotation(new Vector3(0f, 0.05f, -28f), Quaternion.identity);

        CharacterController cc = playerGo.AddComponent<CharacterController>();
        cc.height = 1.30f;
        cc.radius = 0.30f;
        cc.center = new Vector3(0f, 0.65f, 0f);
        cc.slopeLimit = 45f;
        cc.stepOffset = 0.35f;
        cc.skinWidth = 0.04f;

        GameObject camPivot = new GameObject("CameraPivot");
        camPivot.transform.SetParent(playerGo.transform, false);
        camPivot.transform.localPosition = new Vector3(0f, 1.15f, 0f);

        GameObject visualRoot = new GameObject("VisualRoot");
        visualRoot.transform.SetParent(playerGo.transform, false);
        visualRoot.transform.localPosition = Vector3.zero;

        // Spawn all 4 switchable heroes (1/2/3/4 -> C06_Paeng, C08_Karding, C12_Domeng, C02_Jumong)
        string[] switchHeroIds = { "C06_Paeng", "C08_Karding", "C12_Domeng", "C02_Jumong" };
        var switchInstances = new GameObject[switchHeroIds.Length];
        for (int i = 0; i < switchHeroIds.Length; i++)
        {
            GameObject hv = SpawnHeroModel(switchHeroIds[i], $"HeroVisual_{switchHeroIds[i]}", visualRoot.transform, Vector3.zero, Quaternion.identity);
            if (hv != null)
            {
                RendererUserValueAuthoring rsuv = hv.AddComponent<RendererUserValueAuthoring>();
                rsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 1.0f, 0f, 0f);
                hv.SetActive(i == 0);
            }
            switchInstances[i] = hv;
        }

        // Main Camera + CinemachineBrain + URP Camera Data
        GameObject mainCamGo = new GameObject("Main Camera");
        mainCamGo.tag = "MainCamera";
        mainCamGo.transform.SetParent(parent, false);
        mainCamGo.transform.SetPositionAndRotation(new Vector3(0.45f, 1.20f, -30.6f), Quaternion.identity);
        Camera cam = mainCamGo.AddComponent<Camera>();
        cam.fieldOfView = 62f;
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 230f;
        mainCamGo.AddComponent<AudioListener>();
        UniversalAdditionalCameraData urpCam = mainCamGo.AddComponent<UniversalAdditionalCameraData>();
        urpCam.renderPostProcessing = true;
        mainCamGo.AddComponent<CinemachineBrain>();

        // Cinemachine 3.1.8 OTS Virtual Camera (+0.45m right, 2.60m boom)
        GameObject cmGo = new GameObject("CM_DeadlockOTS");
        cmGo.transform.SetParent(parent, false);
        cmGo.transform.SetPositionAndRotation(new Vector3(0.45f, 1.20f, -30.6f), Quaternion.identity);
        CinemachineCamera cmCam = cmGo.AddComponent<CinemachineCamera>();
        cmCam.Target.TrackingTarget = camPivot.transform;
        cmCam.Lens.FieldOfView = 62f;
        cmCam.Lens.NearClipPlane = 0.15f;
        cmCam.Lens.FarClipPlane = 230f;

        CinemachineThirdPersonFollow follow = cmGo.AddComponent<CinemachineThirdPersonFollow>();
        follow.ShoulderOffset = new Vector3(0.45f, 0.0f, 0.0f);
        follow.CameraDistance = 2.60f;
        follow.VerticalArmLength = 0.0f;
        follow.CameraSide = 1.0f;
        follow.Damping = new Vector3(0.05f, 0.08f, 0.05f);

        // Attach DeadlockCameraRig & DeadlockHeroController directly onto Player_DeadlockHero (matches #29 contract!)
        DeadlockCameraRig camRig = playerGo.AddComponent<DeadlockCameraRig>();
        camRig.cinemachineCamera = cmCam;
        camRig.thirdPersonFollow = follow;
        camRig.cameraPivot = camPivot.transform;
        camRig.shoulderOffset = new Vector3(0.45f, 0.0f, 0.0f);
        camRig.pivotHeight = 1.15f;
        camRig.cameraDistance = 2.60f;
        camRig.minPitch = -55f;
        camRig.maxPitch = 68f;
        camRig.ConfigureCinemachine();

        DeadlockHeroController heroCtrl = playerGo.AddComponent<DeadlockHeroController>();
        heroCtrl.cameraRig = camRig;
        heroCtrl.visualRoot = visualRoot.transform;
        heroCtrl.heroVisualInstances = switchInstances;

        // 4 Hero Readability Stand-Ins at Mid Crossing (Sunlit & Shadowed C02_Jumong + C12_Domeng!)
        Transform standIns = CreateGroup("Readability_StandIns", parent);
        SpawnReadabilityStandIn("C02_Jumong", "StandIn_C02_Jumong_Sunlit", new Vector3(-6.0f, 0f, -9.0f), Quaternion.Euler(0f, 165f, 0f), HeroTeamRimPreset.EnemyCrimson, 1.0f, standIns);
        SpawnReadabilityStandIn("C02_Jumong", "StandIn_C02_Jumong_Shadowed", new Vector3(-13.5f, 0f, -10.5f), Quaternion.Euler(0f, 140f, 0f), HeroTeamRimPreset.EnemyCrimson, 1.0f, standIns);
        SpawnReadabilityStandIn("C12_Domeng", "StandIn_C12_Domeng_Sunlit", new Vector3(6.0f, 0f, -9.0f), Quaternion.Euler(0f, 195f, 0f), HeroTeamRimPreset.AllyCyan, 0.45f, standIns);
        SpawnReadabilityStandIn("C12_Domeng", "StandIn_C12_Domeng_Shadowed", new Vector3(11.5f, 0f, -2.0f), Quaternion.Euler(0f, 210f, 0f), HeroTeamRimPreset.AllyCyan, 0.45f, standIns);
    }

    private static void SpawnReadabilityStandIn(
        string heroId, string goName, Vector3 pos, Quaternion rot,
        HeroTeamRimPreset preset, float rimScale, Transform parent)
    {
        GameObject go = SpawnHeroModel(heroId, goName, parent, pos, rot);
        if (go == null)
            return;
        RendererUserValueAuthoring rsuv = go.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetHeroState(preset, rimScale, 0f, 0f);
    }

    private static GameObject SpawnHeroModel(string heroId, string goName, Transform parent, Vector3 localPos, Quaternion localRot)
    {
        GameObject fbx = AssetDatabase.LoadAssetAtPath<GameObject>($"{CharModelDir}/{heroId}.fbx");
        if (fbx == null)
        {
            Debug.LogWarning($"[BranchMapBuilder] Hero FBX missing: {CharModelDir}/{heroId}.fbx");
            return null;
        }
        GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(fbx, parent);
        inst.name = goName;
        inst.transform.localPosition = localPos;
        inst.transform.localRotation = localRot;
        inst.transform.localScale = Vector3.one;
        return inst;
    }

    // =========================================================================
    // FLOOR CUTOUT INTERVAL-GRID DECOMPOSER (ZERO-OVERLAP MINIMAL SLABS)
    // =========================================================================
    private static List<Rect2D> DecomposeFloorWithCutouts(float minX, float maxX, float minZ, float maxZ, List<Rect2D> cutouts)
    {
        var xs = new SortedSet<float> { minX, maxX };
        var zs = new SortedSet<float> { minZ, maxZ };
        foreach (Rect2D c in cutouts)
        {
            if (c.MinX > minX && c.MinX < maxX) xs.Add(c.MinX);
            if (c.MaxX > minX && c.MaxX < maxX) xs.Add(c.MaxX);
            if (c.MinZ > minZ && c.MinZ < maxZ) zs.Add(c.MinZ);
            if (c.MaxZ > minZ && c.MaxZ < maxZ) zs.Add(c.MaxZ);
        }

        var xList = new List<float>(xs);
        var zList = new List<float>(zs);
        int nx = xList.Count - 1;
        int nz = zList.Count - 1;
        bool[,] solid = new bool[nx, nz];

        for (int ix = 0; ix < nx; ix++)
        {
            float cx = 0.5f * (xList[ix] + xList[ix + 1]);
            for (int iz = 0; iz < nz; iz++)
            {
                float cz = 0.5f * (zList[iz] + zList[iz + 1]);
                bool cut = false;
                for (int k = 0; k < cutouts.Count; k++)
                {
                    if (cutouts[k].ContainsCenter(cx, cz))
                    {
                        cut = true;
                        break;
                    }
                }
                solid[ix, iz] = !cut;
            }
        }

        // Greedy 2D rectangle merge -> minimal slab count
        var result = new List<Rect2D>();
        bool[,] used = new bool[nx, nz];
        for (int iz = 0; iz < nz; iz++)
        {
            for (int ix = 0; ix < nx; ix++)
            {
                if (!solid[ix, iz] || used[ix, iz])
                    continue;
                int endX = ix;
                while (endX + 1 < nx && solid[endX + 1, iz] && !used[endX + 1, iz])
                    endX++;
                int endZ = iz;
                bool canGrow = true;
                while (endZ + 1 < nz && canGrow)
                {
                    for (int tx = ix; tx <= endX; tx++)
                    {
                        if (!solid[tx, endZ + 1] || used[tx, endZ + 1])
                        {
                            canGrow = false;
                            break;
                        }
                    }
                    if (canGrow) endZ++;
                }
                for (int tz = iz; tz <= endZ; tz++)
                    for (int tx = ix; tx <= endX; tx++)
                        used[tx, tz] = true;

                result.Add(new Rect2D(xList[ix], xList[endX + 1], zList[iz], zList[endZ + 1]));
            }
        }
        return result;
    }

    // =========================================================================
    // HELPERS (GEOMETRY, MATERIALS, REFLECTION-SAFE RUNTIME WIRING)
    // =========================================================================
    private static void AddShellSegment(
        Transform colRoot, Transform visRoot, string segName,
        Vector3 localCenter, Vector3 size, Material mat, StaticEditorFlags flags)
    {
        AddBoxCollider(colRoot.gameObject, $"Col_{segName}", localCenter, size);
        GameObject vis = AddVisualBox(visRoot.gameObject, $"Vis_{segName}", localCenter, size, mat);
        GameObjectUtility.SetStaticEditorFlags(vis, flags);
    }

    private static BoxCollider AddBoxCollider(GameObject parent, string name, Vector3 localCenter, Vector3 size)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent.transform, false);
        go.transform.localPosition = localCenter;
        BoxCollider bc = go.AddComponent<BoxCollider>();
        bc.size = size;
        return bc;
    }

    private static GameObject AddVisualBox(GameObject parent, string name, Vector3 localCenter, Vector3 size, Material mat, bool castShadows = true)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent.transform, false);
        go.transform.localPosition = localCenter;
        go.transform.localScale = size;
        go.AddComponent<MeshFilter>().sharedMesh = s_CubeMesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
        return go;
    }

    private static GameObject AddVisualCylinder(GameObject parent, string name, Vector3 localCenter, Vector3 scale, Material mat, bool castShadows = true)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent.transform, false);
        go.transform.localPosition = localCenter;
        go.transform.localScale = scale;
        go.AddComponent<MeshFilter>().sharedMesh = s_CylinderMesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
        return go;
    }

    private static GameObject CreateStaticBox(string name, Vector3 worldPos, Vector3 size, Material mat, Transform parent, StaticEditorFlags flags)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = worldPos;
        go.transform.localScale = size;
        go.AddComponent<MeshFilter>().sharedMesh = s_CubeMesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        go.AddComponent<BoxCollider>();
        GameObjectUtility.SetStaticEditorFlags(go, flags);
        return go;
    }

    private static GameObject CreateVisualOnlyBox(string name, Vector3 worldPos, Vector3 size, Material mat, Transform parent)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = worldPos;
        go.transform.localScale = size;
        go.AddComponent<MeshFilter>().sharedMesh = s_CubeMesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        GameObjectUtility.SetStaticEditorFlags(go, StaticArchFlags);
        return go;
    }

    private static GameObject CreateVisualOnlyCylinder(string name, Vector3 worldPos, Vector3 scale, Material mat, Transform parent)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = worldPos;
        go.transform.localScale = scale;
        go.AddComponent<MeshFilter>().sharedMesh = s_CylinderMesh;
        MeshRenderer mr = go.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        GameObjectUtility.SetStaticEditorFlags(go, StaticSmallFlags);
        return go;
    }

    private static void AddBakedAccentLight(Transform parent, string name, Vector3 pos, Color color, float intensity, float range)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = pos;
        Light l = go.AddComponent<Light>();
        l.type = LightType.Point;
        l.lightmapBakeType = LightmapBakeType.Baked; // Zero runtime Android shadow/light cost!
        l.color = color;
        l.intensity = intensity;
        l.range = range;
        l.shadows = LightShadows.None;
    }

    private static RendererUserValueAuthoring AttachEnvRsuv(GameObject go, int palIdx, float microVal, float grimeMult)
    {
        RendererUserValueAuthoring rsuv = go.GetComponent<RendererUserValueAuthoring>();
        if (rsuv == null)
            rsuv = go.AddComponent<RendererUserValueAuthoring>();
        rsuv.SetEnvironmentValues(palIdx, microVal, grimeMult, 0, 1.0f, 0f);
        return rsuv;
    }

    private static Mesh SaveMeshAsset(Mesh mesh, string assetPath)
    {
        Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
        if (existing != null)
        {
            EditorUtility.CopySerialized(mesh, existing);
            EditorUtility.SetDirty(existing);
            UnityEngine.Object.DestroyImmediate(mesh);
            return existing;
        }
        AssetDatabase.CreateAsset(mesh, assetPath);
        return mesh;
    }

    private static Transform CreateGroup(string name, Transform parent = null)
    {
        GameObject go = new GameObject(name);
        if (parent != null)
            go.transform.SetParent(parent, false);
        return go.transform;
    }

    private static void CachePrimitiveMeshes()
    {
        s_CubeMesh = ExtractPrimitiveMesh(PrimitiveType.Cube);
        s_CylinderMesh = ExtractPrimitiveMesh(PrimitiveType.Cylinder);
    }

    private static Mesh ExtractPrimitiveMesh(PrimitiveType type)
    {
        GameObject temp = GameObject.CreatePrimitive(type);
        Mesh m = temp.GetComponent<MeshFilter>().sharedMesh;
        UnityEngine.Object.DestroyImmediate(temp);
        return m;
    }

    private static MatPalette LoadMaterials()
    {
        return new MatPalette
        {
            Street = RequireMat("M_BRANCH_Greybox_Street.mat"),
            Roof = RequireMat("M_BRANCH_Greybox_Roof.mat"),
            Cover = RequireMat("M_BRANCH_Greybox_Cover.mat"),
            Underpass = RequireMat("M_BRANCH_Greybox_Underpass.mat"),
            EnvWest1896 = RequireMat("M_BRANCH_Env_West1896.mat"),
            EnvEast2026 = RequireMat("M_BRANCH_Env_East2026.mat"),
            EnvMidFork = RequireMat("M_BRANCH_Env_MidFork.mat"),
            EnvUnderpass = RequireMat("M_BRANCH_Env_Underpass.mat"),
            ZiplineWest = RequireMat("M_BRANCH_Zipline_WestGold.mat"),
            ZiplineMid = RequireMat("M_BRANCH_Zipline_MidCyan.mat"),
            ZiplineEast = RequireMat("M_BRANCH_Zipline_EastEmerald.mat"),
            Veil = RequireMat("M_BRANCH_Veil_Tarp.mat"),
            Skybox = RequireMat("M_BRANCH_DuskSkybox.mat"),
            WindowCapiz = RequireMat("M_BRANCH_Window_Capiz1896.mat"),
            WindowShop = RequireMat("M_BRANCH_Window_Shop2026.mat"),
        };
    }

    private static Material RequireMat(string fileName)
    {
        string path = $"{MatDir}/{fileName}";
        Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat == null)
            throw new FileNotFoundException($"Required BRANCH material missing: '{path}'. Run CreateBranchMaterials.BuildAll first.");
        return mat;
    }

    private static float[] ToFloatArray(JToken tok)
    {
        var arr = (JArray)tok;
        float[] res = new float[arr.Count];
        for (int i = 0; i < arr.Count; i++)
            res[i] = arr[i].Value<float>();
        return res;
    }

    private static Vector3 ToVec3(JToken tok)
    {
        float[] a = ToFloatArray(tok);
        return new Vector3(a[0], a[1], a[2]);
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
