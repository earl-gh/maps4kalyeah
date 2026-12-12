// Run via:
//   unity command script run --file AgentScripts/BakeBranchNavAndMinimap.cs --entry BranchNavAndMinimap.BuildAll --project-path "C:\Users\Jnorlynne\My project (2)"
//   unity command script run --file AgentScripts/BakeBranchNavAndMinimap.cs --entry BranchNavAndMinimap.RenderMinimapOnly --project-path "C:\Users\Jnorlynne\My project (2)"
// Outside Assets/ -> zero domain reloads when iterated!
// Builds persisted NavMeshSurface + 24 OffMeshLinks (14 JumpPads, 8 ClimbRopes, 2 Teleporters),
// asserts PathComplete across West/Mid/East lanes + Mid-Boss Cistern, places 20 Manila
// BranchZoneCallout triggers + lane trooper waypoints, and renders a 1024x1024 orthographic
// top-down minimap PNG wired onto BranchMobileHudOverlay.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Newtonsoft.Json.Linq;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

public static class BranchNavAndMinimap
{
    private const string SpecJsonPath = "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec.json";
    private const string MasterScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string NavDataAssetPath = "Assets/_Project/Maps/BRANCH/Data/NavMesh_BRANCH_Master.asset";
    private const string MinimapDir = "Assets/_Project/Maps/BRANCH/Textures/UI";
    private const string MinimapAssetPath = "Assets/_Project/Maps/BRANCH/Textures/UI/T_BRANCH_Minimap_Rendered.png";
    private const string NavRootName = "--- NAVIGATION_AND_CALLOUTS ---";

    private static readonly string[] ExcludedExactGroupNames =
    {
        "CosmicVeils",
        "BreakableParkourLines",
        "--- HEROES_AND_PLAYER ---",
        "--- LANDMARKS_SILHOUETTE ---",
        "LRT_Event_Track_Y9p5",
        "Overhead_Utility_Cables",
        "Ziplines",
        "BRANCH_VerticalSlice_Cameras",
        "BRANCH_BakedLighting_Probes"
    };

    private static readonly string[] ExcludedSubstrings =
    {
        "Vista",
        "Foliage",
        "ManilaMango",
        "PalmCluster",
        "Bougainvillea",
        "StreetLamp",
        "LanternString",
        "LightShaft",
        "Sign_",
        "Signage",
        "Veil",
        "Decal"
    };

    public static string BuildAll()
    {
        if (!File.Exists(SpecJsonPath))
            throw new FileNotFoundException($"BRANCH v2.0 JSON spec not found: '{SpecJsonPath}'.");

        Scene scene = EditorSceneManager.GetActiveScene();
        if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
            scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

        JObject spec = JObject.Parse(File.ReadAllText(SpecJsonPath));
        var sb = new StringBuilder();

        // 1. Configure default NavMesh Agent (agentTypeID = 0) to H=1.30m, r=0.30m, slope=45, step=0.45m
        ConfigureNavMeshAgentSettings();

        // 2. Cleanly mark non-walkable clutter with NavMeshModifier (ignoreFromBuild = true)
        int excludedCount = ApplyNavMeshExclusions(scene);

        // 3. Rebuild clean --- NAVIGATION_AND_CALLOUTS --- root
        DestroySceneRootByName(scene, NavRootName);
        GameObject navRoot = new GameObject(NavRootName);
        SceneManager.MoveGameObjectToScene(navRoot, scene);

        // 3b. Bridge flush 2.0m deck lip connecting Mid Base Ramps (Z=+-66) into Base Courtyards (Z=+-68)
        BuildMidBaseRampBridgeLips(navRoot.transform);

        // 4. Create & bake persisted NavMeshSurface
        NavMeshSurface surface = BuildAndPersistNavMeshSurface(navRoot.transform);

        // 5. Create 24 OffMeshLinks (14 JumpPads, 8 ClimbRopes, 2 Outer Teleporters)
        var linkCounts = BuildNavMeshLinks(spec, navRoot.transform, surface.agentTypeID);

        // 6. Assert mandatory PathComplete across West, Mid, East lanes & Mid-Boss Cistern!
        string pathReport = VerifyMandatoryNavPaths();

        // 7. Place 20 strategic Manila BranchZoneCallout triggers + Lane Waypoints
        int zoneCount = BuildZoneCalloutsAndWaypoints(spec, navRoot.transform);

        // 8. Render crisp 1024x1024 orthographic top-down minimap from the finished art scene & wire HUD
        bool hudWired = RenderAndWireMinimap(scene, out string minimapStats);

        EditorSceneManager.MarkSceneDirty(scene);
        AssetDatabase.SaveAssets();
        bool saved = EditorSceneManager.SaveScene(scene, MasterScenePath);
        if (!saved)
            throw new IOException($"Failed to save scene '{MasterScenePath}'.");

        sb.AppendLine("BranchNavAndMinimap.BuildAll complete:");
        sb.AppendLine($"- AgentType 0 configured: radius=0.30m, height=1.30m, slope=45deg, step=0.45m");
        sb.AppendLine($"- Non-walkable groups/props excluded via NavMeshModifier: {excludedCount}");
        sb.AppendLine($"- NavMeshData persisted: {NavDataAssetPath} (bounds={surface.navMeshData.sourceBounds.size})");
        sb.AppendLine($"- OffMeshLinks built: JumpPads={linkCounts.jumpPads}, ClimbRopes={linkCounts.climbRopes}, Teleporters={linkCounts.teleporters} (total={linkCounts.total})");
        sb.AppendLine($"- Mandatory NavMesh Paths VERIFIED:\n{pathReport}");
        sb.AppendLine($"- Strategic Manila BranchZoneCallout volumes placed: {zoneCount}");
        sb.AppendLine($"- Rendered 1024x1024 Minimap: {MinimapAssetPath} ({minimapStats}) | HUD wired={hudWired}");

        string output = sb.ToString();
        Debug.Log(output);
        return output;
    }

    /// <summary>
    /// Fast post-bake entry point: reuses the already-open Map_BRANCH_Master.unity (avoiding GRD cold-start),
    /// renders the fully lightmap-baked 1024x1024 orthographic top-down minimap, wires it onto
    /// BranchMobileHudOverlay, and saves the scene.
    /// </summary>
    public static string RenderMinimapOnly()
    {
        Scene scene = EditorSceneManager.GetActiveScene();
        if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
            scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

        bool hudWired = RenderAndWireMinimap(scene, out string minimapStats);

        EditorSceneManager.MarkSceneDirty(scene);
        AssetDatabase.SaveAssets();
        bool saved = EditorSceneManager.SaveScene(scene, MasterScenePath);
        if (!saved)
            throw new IOException($"Failed to save scene '{MasterScenePath}'.");

        string msg = $"BranchNavAndMinimap.RenderMinimapOnly complete: {MinimapAssetPath} ({minimapStats}) | HUD wired={hudWired}";
        Debug.Log(msg);
        return msg;
    }

    // =========================================================================
    // 1. NAVMESH AGENT SETTINGS (ProjectSettings/NavMeshAreas.asset)
    // =========================================================================
    private static void ConfigureNavMeshAgentSettings()
    {
        UnityEngine.Object[] assets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/NavMeshAreas.asset");
        if (assets == null || assets.Length == 0)
            throw new InvalidOperationException("Could not load ProjectSettings/NavMeshAreas.asset.");

        SerializedObject so = new SerializedObject(assets[0]);
        SerializedProperty settingsArr = so.FindProperty("m_Settings");
        if (settingsArr == null || settingsArr.arraySize == 0)
            throw new InvalidOperationException("NavMeshAreas.asset has empty m_Settings array.");

        SerializedProperty agent0 = settingsArr.GetArrayElementAtIndex(0);
        SetFloatProp(agent0, "agentRadius", 0.30f);
        SetFloatProp(agent0, "agentHeight", 1.30f);
        SetFloatProp(agent0, "agentSlope", 45.0f);
        SetFloatProp(agent0, "agentClimb", 0.45f);
        SetFloatProp(agent0, "minRegionArea", 1.0f);
        so.ApplyModifiedPropertiesWithoutUndo();
        AssetDatabase.SaveAssets();
    }

    private static void SetFloatProp(SerializedProperty parent, string propName, float value)
    {
        SerializedProperty p = parent.FindPropertyRelative(propName);
        if (p != null && p.propertyType == SerializedPropertyType.Float)
            p.floatValue = value;
    }

    // =========================================================================
    // 2. NON-WALKABLE EXCLUSIONS (VEILS, BREAKABLES, FOLIO, VISTA, HEROES)
    // =========================================================================
    private static int ApplyNavMeshExclusions(Scene scene)
    {
        int count = 0;
        var exactSet = new HashSet<string>(ExcludedExactGroupNames, StringComparer.OrdinalIgnoreCase);

        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (Transform tf in root.GetComponentsInChildren<Transform>(true))
            {
                bool shouldExclude = exactSet.Contains(tf.name);
                if (!shouldExclude)
                {
                    for (int i = 0; i < ExcludedSubstrings.Length; i++)
                    {
                        if (tf.name.IndexOf(ExcludedSubstrings[i], StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            shouldExclude = true;
                            break;
                        }
                    }
                }

                if (shouldExclude)
                {
                    NavMeshModifier mod = tf.GetComponent<NavMeshModifier>();
                    if (mod == null)
                        mod = tf.gameObject.AddComponent<NavMeshModifier>();
                    mod.ignoreFromBuild = true;
                    mod.applyToChildren = true;
                    count++;
                }
            }
        }
        return count;
    }

    // =========================================================================
    // 3. NAVMESHSURFACE BUILD & ASSET PERSISTENCE
    // =========================================================================
    private static NavMeshSurface BuildAndPersistNavMeshSurface(Transform navRoot)
    {
        GameObject surfGo = new GameObject("BRANCH_NavMeshSurface");
        surfGo.transform.SetParent(navRoot, false);
        surfGo.transform.position = Vector3.zero;

        NavMeshSurface surface = surfGo.AddComponent<NavMeshSurface>();
        surface.agentTypeID = 0;
        surface.collectObjects = CollectObjects.Volume;
        surface.center = new Vector3(0f, 1.5f, 0f);
        surface.size = new Vector3(176f, 14f, 212f);
        surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
        surface.defaultArea = 0;
        surface.ignoreNavMeshAgent = true;
        surface.ignoreNavMeshObstacle = true;
        surface.overrideVoxelSize = true;
        surface.voxelSize = 0.12f;
        surface.overrideTileSize = true;
        surface.tileSize = 128;
        surface.minRegionArea = 1.0f;
        surface.buildHeightMesh = false;

        // Exclude SmallProps / Decals / Foliage layers if configured in TagManager
        int mask = ~0;
        string[] excludeLayers = { "SmallProps", "Decals", "Foliage", "Ignore Raycast", "UI" };
        foreach (string lname in excludeLayers)
        {
            int layer = LayerMask.NameToLayer(lname);
            if (layer >= 0)
                mask &= ~(1 << layer);
        }
        surface.layerMask = mask;

        // Build synchronously (bypasses v1 CLI navmesh stub!)
        surface.BuildNavMesh();
        if (surface.navMeshData == null)
            throw new InvalidOperationException("NavMeshSurface.BuildNavMesh() produced null NavMeshData!");

        // Persist NavMeshData to disk so baked NavMesh survives scene reload & Android builds!
        EnsureFolder(Path.GetDirectoryName(NavDataAssetPath).Replace('\\', '/'));
        NavMeshData builtData = surface.navMeshData;
        builtData.name = "NavMesh_BRANCH_Master";

        NavMeshData existing = AssetDatabase.LoadAssetAtPath<NavMeshData>(NavDataAssetPath);
        if (existing != null)
        {
            surface.RemoveData();
            AssetDatabase.DeleteAsset(NavDataAssetPath);
        }

        AssetDatabase.CreateAsset(builtData, NavDataAssetPath);
        AssetDatabase.SaveAssets();

        NavMeshData persisted = AssetDatabase.LoadAssetAtPath<NavMeshData>(NavDataAssetPath);
        surface.RemoveData();
        surface.navMeshData = persisted;
        surface.AddData();
        EditorUtility.SetDirty(surface);

        return surface;
    }

    // =========================================================================
    // 4. OFFMESHLINKS (14 JUMP PADS, 8 CLIMB ROPES, 2 OUTER TELEPORTERS)
    // =========================================================================
    private static (int jumpPads, int climbRopes, int teleporters, int total) BuildNavMeshLinks(
        JObject spec, Transform navRoot, int agentTypeId)
    {
        Transform linksRoot = new GameObject("OffMeshLinks").transform;
        linksRoot.SetParent(navRoot, false);

        int jpCount = 0;
        foreach (JObject jp in spec["jump_pads"])
        {
            string name = jp["name"].Value<string>();
            Vector3 start = SnapToNavMesh(ToVec3(jp["origin"]), 2.5f);
            Vector3 end = SnapToNavMesh(ToVec3(jp["target"]), 2.5f);
            CreateNavLink($"Link_{name}", start, end, width: 1.6f, bidirectional: false, area: 2, agentTypeId, linksRoot);
            jpCount++;
        }

        int ropeCount = 0;
        foreach (JObject rp in spec["climb_ropes"])
        {
            string name = rp["name"].Value<string>();
            Vector3 origin = ToVec3(rp["origin"]);
            Vector3 target = ToVec3(rp["target"]);

            // Match BranchMapBuilder inward rooftop exit offset so endPoint lands cleanly on walkable roof!
            Vector3 exitDir;
            if (name.Contains("Imprenta_Mid"))
                exitDir = origin.x < 0f ? Vector3.left : Vector3.right;
            else
                exitDir = origin.z < 0f ? Vector3.forward : Vector3.back;

            Vector3 start = SnapToNavMesh(origin, 2.5f);
            Vector3 end = SnapToNavMesh(target + exitDir * 1.15f, 2.5f);
            CreateNavLink($"Link_{name}", start, end, width: 1.0f, bidirectional: true, area: 2, agentTypeId, linksRoot);
            ropeCount++;
        }

        int tpCount = 0;
        var tpByName = new Dictionary<string, (Vector3 pos, string linkTo)>();
        foreach (JObject mn in spec["macro_nodes"])
        {
            if (mn["type"].Value<string>() != "Teleporter")
                continue;
            string name = mn["name"].Value<string>();
            Vector3 pos = new Vector3(mn["x"].Value<float>(), mn["y"].Value<float>(), mn["z"].Value<float>());
            tpByName[name] = (pos, mn["links_to"].Value<string>());
        }
        foreach (var kvp in tpByName)
        {
            if (!tpByName.TryGetValue(kvp.Value.linkTo, out var dest))
                continue;
            Vector3 startInward = kvp.Value.pos + (kvp.Value.pos.x < 0f ? Vector3.right : Vector3.left) * 1.5f;
            Vector3 endInward = dest.pos + (dest.pos.x < 0f ? Vector3.right : Vector3.left) * 2.2f;
            Vector3 start = SnapToNavMesh(startInward, 3.0f);
            Vector3 end = SnapToNavMesh(endInward, 3.0f);
            CreateNavLink($"Link_{kvp.Key}_To_{kvp.Value.linkTo}", start, end, width: 1.8f, bidirectional: false, area: 2, agentTypeId, linksRoot);
            tpCount++;
        }

        return (jpCount, ropeCount, tpCount, jpCount + ropeCount + tpCount);
    }

    private static NavMeshLink CreateNavLink(
        string name, Vector3 worldStart, Vector3 worldEnd, float width,
        bool bidirectional, int area, int agentTypeId, Transform parent)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.position = worldStart;
        go.transform.rotation = Quaternion.identity;

        NavMeshLink link = go.AddComponent<NavMeshLink>();
        link.agentTypeID = agentTypeId;
        link.startPoint = Vector3.zero;
        link.endPoint = worldEnd - worldStart;
        link.width = width;
        link.bidirectional = bidirectional;
        link.area = area;
        link.costModifier = -1f;
        link.autoUpdate = false;
        link.UpdateLink();
        return link;
    }

    private static Vector3 SnapToNavMesh(Vector3 pos, float maxDist)
    {
        if (NavMesh.SamplePosition(pos, out NavMeshHit hit, maxDist, NavMesh.AllAreas))
            return hit.position;
        return pos;
    }

    // =========================================================================
    // 5. MANDATORY PATH VERIFICATION (WEST, MID, EAST LANES + MID-BOSS CISTERN)
    // =========================================================================
    private static string VerifyMandatoryNavPaths()
    {
        var checks = new (string label, Vector3 a, Vector3 b)[]
        {
            ("WestLane_SouthToMid",      new Vector3(0f, 1.5f, -75f),   new Vector3(-62f, 0f, -2f)),
            ("WestLane_MidToNorth",      new Vector3(-62f, 0f, -2f),    new Vector3(0f, 1.5f, 75f)),
            ("MidLane_SouthToMid",       new Vector3(0f, 1.5f, -75f),   new Vector3(-6.5f, 0f, -6f)),
            ("MidLane_MidToNorth",       new Vector3(-6.5f, 0f, -6f),   new Vector3(0f, 1.5f, 75f)),
            ("EastLane_SouthToMid",      new Vector3(0f, 1.5f, -75f),   new Vector3(62f, 0f, 2f)),
            ("EastLane_MidToNorth",      new Vector3(62f, 0f, 2f),      new Vector3(0f, 1.5f, 75f)),
            ("MidStreet_To_MidBoss",     new Vector3(-9.5f, 0f, -21f),  new Vector3(0f, -3.5f, -3.5f)),
            ("AzoteaStair_To_Footbridge",new Vector3(-51.5f, 0f, -19f), new Vector3(0f, 4.5f, 0f))
        };

        var sb = new StringBuilder();
        var failures = new List<string>();

        foreach (var (label, rawA, rawB) in checks)
        {
            bool okA = NavMesh.SamplePosition(rawA, out NavMeshHit hitA, 3.0f, NavMesh.AllAreas);
            bool okB = NavMesh.SamplePosition(rawB, out NavMeshHit hitB, 3.0f, NavMesh.AllAreas);
            if (!okA || !okB)
            {
                failures.Add($"{label}: SamplePosition failed (okA={okA} @ {rawA}, okB={okB} @ {rawB})");
                continue;
            }

            NavMeshPath path = new NavMeshPath();
            bool calc = NavMesh.CalculatePath(hitA.position, hitB.position, NavMesh.AllAreas, path);
            float dist = ComputePathLength(path.corners);
            if (!calc || path.status != NavMeshPathStatus.PathComplete)
            {
                failures.Add($"{label}: status={path.status}, corners={path.corners.Length} ({hitA.position} -> {hitB.position})");
            }
            else
            {
                sb.AppendLine($"  [PASS] {label}: PathComplete, corners={path.corners.Length}, dist={dist:F1}m");
            }
        }

        if (failures.Count > 0)
            throw new InvalidOperationException("NavMesh mandatory path verification FAILED:\n  - " + string.Join("\n  - ", failures));

        return sb.ToString().TrimEnd();
    }

    private static float ComputePathLength(Vector3[] corners)
    {
        if (corners == null || corners.Length < 2)
            return 0f;
        float total = 0f;
        for (int i = 1; i < corners.Length; i++)
            total += Vector3.Distance(corners[i - 1], corners[i]);
        return total;
    }

    // =========================================================================
    // 6. STRATEGIC MANILA CALLOUT ZONES & TROOPER LANE WAYPOINTS
    // =========================================================================
    private static int BuildZoneCalloutsAndWaypoints(JObject spec, Transform navRoot)
    {
        Transform zonesRoot = new GameObject("ZoneCallouts").transform;
        zonesRoot.SetParent(navRoot, false);

        // Extract lane waypoints from branch_layout_spec.json
        var laneWps = new Dictionary<string, BranchLaneWaypoint[]>();
        Transform wpRoot = new GameObject("LaneTrooperWaypoints").transform;
        wpRoot.SetParent(navRoot, false);

        foreach (JObject lane in spec["lanes"])
        {
            string laneId = lane["id"].Value<string>();
            Transform laneFolder = new GameObject($"Waypoints_{laneId}").transform;
            laneFolder.SetParent(wpRoot, false);

            var arr = (JArray)lane["waypoints_xz"];
            var list = new BranchLaneWaypoint[arr.Count];
            for (int i = 0; i < arr.Count; i++)
            {
                float wx = arr[i][0].Value<float>();
                float wz = arr[i][1].Value<float>();
                // Base endpoints sit on +1.5m/+3.0m base; Mid Oculus steers cleanly through lateral street deck
                float wy = Mathf.Abs(wz) >= 68f ? 1.5f : 0.0f;
                Vector3 groundPos = SnapToNavMesh(new Vector3(wx, wy, wz), 4.0f);

                list[i] = new BranchLaneWaypoint
                {
                    laneId = laneId,
                    orderIndex = i,
                    worldPosition = groundPos,
                    isElevated = groundPos.y > 0.8f
                };

                GameObject marker = new GameObject($"{laneId}_WP_{i:D2}");
                marker.transform.SetParent(laneFolder, false);
                marker.transform.position = groundPos;
            }
            laneWps[laneId] = list;
        }

        // 20 Iconic Manila Callout Volumes (layered by priority so Underground & Footbridge override wide lanes!)
        var defs = new (string id, string display, BranchZoneEra era, int prio, Vector3 pos, Vector3 size, string hex, string laneId)[]
        {
            ("Amber_Base",       "Amber Base",        BranchZoneEra.AmberBase,     12, new Vector3(0f, 3.0f, -85f),    new Vector3(72f, 8f, 34f),  "#F59E0B", ""),
            ("Sapphire_Base",    "Sapphire Base",     BranchZoneEra.SapphireBase,  12, new Vector3(0f, 3.0f,  85f),    new Vector3(72f, 8f, 34f),  "#3B82F6", ""),
            ("MidBoss_Cistern",  "Mid-Boss Cistern",  BranchZoneEra.Underground,   25, new Vector3(0f, -2.0f, 0f),     new Vector3(26f, 3.4f, 26f),"#EF4444", ""),
            ("Quiapo_Underpass", "Quiapo Underpass",  BranchZoneEra.Underground,   25, new Vector3(75f, -2.0f, -15f),  new Vector3(14f, 3.4f, 28f),"#8B5CF6", ""),
            ("Estero_Crypt",     "Estero Crypt",      BranchZoneEra.Underground,   25, new Vector3(-75f, -2.0f, 15f),  new Vector3(14f, 3.4f, 28f),"#8B5CF6", ""),
            ("Mid_Footbridge",   "Mid Footbridge",    BranchZoneEra.TimeForkMid,   22, new Vector3(0f, 5.8f, 0f),      new Vector3(76f, 3.2f, 7f), "#38BDF8", ""),
            ("A_Azotea_S",       "A Azotea",          BranchZoneEra.Colonial1896,  20, new Vector3(-44f, 5.5f, -10f),  new Vector3(14f, 3.5f, 18f),"#E6B422", ""),
            ("A_Azotea_N",       "A Azotea North",    BranchZoneEra.Colonial1896,  20, new Vector3(-44f, 5.5f, 10f),   new Vector3(14f, 3.5f, 18f),"#E6B422", ""),
            ("B_Concourse_S",    "B Concourse",       BranchZoneEra.ModernLrt2026, 20, new Vector3(44f, 5.5f, -10f),   new Vector3(14f, 3.5f, 18f),"#34D399", ""),
            ("B_Concourse_N",    "B Concourse North", BranchZoneEra.ModernLrt2026, 20, new Vector3(44f, 5.5f, 10f),    new Vector3(14f, 3.5f, 18f),"#34D399", ""),
            ("Imprenta_S",       "Imprenta",          BranchZoneEra.Colonial1896,  16, new Vector3(-22f, 2.5f, -16f),  new Vector3(18f, 6f, 18f),  "#D97706", ""),
            ("Imprenta_N",       "Imprenta North",    BranchZoneEra.Colonial1896,  16, new Vector3(-22f, 2.5f, 16f),   new Vector3(18f, 6f, 18f),  "#D97706", ""),
            ("Karinderya_S",     "Karinderya",        BranchZoneEra.ModernLrt2026, 16, new Vector3(22f, 2.5f, -16f),   new Vector3(18f, 6f, 18f),  "#10B981", ""),
            ("Karinderya_N",     "Karinderya North",  BranchZoneEra.ModernLrt2026, 16, new Vector3(22f, 2.5f, 16f),    new Vector3(18f, 6f, 18f),  "#10B981", ""),
            ("A_Cloister",       "A Cloister",        BranchZoneEra.Colonial1896,  15, new Vector3(-75f, 2.0f, -15f),  new Vector3(12f, 5f, 26f),  "#E6B422", ""),
            ("LRT_Arcade",       "Carriedo Arcade",   BranchZoneEra.ModernLrt2026, 15, new Vector3(75f, 2.0f, 15f),    new Vector3(12f, 5f, 26f),  "#34D399", ""),
            ("West_Jungle",      "Escolta Jungle",    BranchZoneEra.Colonial1896,   8, new Vector3(-35f, 2.5f, 0f),    new Vector3(26f, 8f, 110f), "#B45309", ""),
            ("East_Jungle",      "Avenida Jungle",    BranchZoneEra.ModernLrt2026,  8, new Vector3(35f, 2.5f, 0f),     new Vector3(26f, 8f, 110f), "#059669", ""),
            ("Escolta_1896",     "Escolta 1896",      BranchZoneEra.Colonial1896,   5, new Vector3(-64f, 3.0f, 0f),    new Vector3(32f, 10f, 136f),"#E6B422", "West_Escolta"),
            ("Mid_SangangDaan",  "Sangang-Daan",      BranchZoneEra.TimeForkMid,    5, new Vector3(0f, 3.0f, 0f),      new Vector3(32f, 10f, 136f),"#38BDF8", "Mid_SangangDaan"),
            ("Carriedo_LRT",     "Carriedo LRT",      BranchZoneEra.ModernLrt2026,  5, new Vector3(64f, 3.0f, 0f),     new Vector3(32f, 10f, 136f),"#34D399", "East_AvenidaLRT")
        };

        foreach (var d in defs)
        {
            GameObject go = new GameObject($"Zone_{d.id}");
            go.transform.SetParent(zonesRoot, false);
            go.transform.position = d.pos;

            BoxCollider bc = go.AddComponent<BoxCollider>();
            bc.isTrigger = true;
            bc.size = d.size;

            BranchZoneCallout zc = go.AddComponent<BranchZoneCallout>();
            zc.zoneId = d.id;
            zc.zoneDisplayName = d.display;
            zc.era = d.era;
            zc.priority = d.prio;
            zc.zoneAccentColor = Hex(d.hex);
            zc.laneId = d.laneId;
            if (!string.IsNullOrEmpty(d.laneId) && laneWps.TryGetValue(d.laneId, out var wps))
                zc.laneWaypoints = wps;
        }

        return defs.Length;
    }

    // =========================================================================
    // 7. RENDER 1024x1024 ORTHOGRAPHIC TOP-DOWN MINIMAP & WIRE HUD OVERLAY
    // =========================================================================
    private static bool RenderAndWireMinimap(Scene scene, out string stats)
    {
        EnsureFolder(MinimapDir);
        string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
        string fullPngPath = Path.Combine(projectRoot, MinimapAssetPath);
        Directory.CreateDirectory(Path.GetDirectoryName(fullPngPath) ?? ".");

        // Temporarily hide visual sky/vista clutter & fog so top-down orthographic minimap is razor-sharp!
        bool prevFog = RenderSettings.fog;
        var hiddenRenderers = new List<Renderer>();
        GameObject camGo = null;
        RenderTexture rt = null;
        Texture2D tex = null;

        try
        {
            RenderSettings.fog = false;
            foreach (GameObject root in scene.GetRootGameObjects())
            {
                foreach (Renderer r in root.GetComponentsInChildren<Renderer>(true))
                {
                    if (r == null || !r.enabled) continue;
                    string n = r.gameObject.name;
                    string pn = r.transform.parent != null ? r.transform.parent.name : string.Empty;
                    if (n.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        pn.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        n.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        pn.IndexOf("Overhead_Utility_Cables", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        pn.IndexOf("Lantern", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        r.enabled = false;
                        hiddenRenderers.Add(r);
                    }
                }
            }

            // Refresh RSUV & VolumeManager prior to capture
            foreach (GameObject root in scene.GetRootGameObjects())
            {
                foreach (var rsuv in root.GetComponentsInChildren<Branch.Rendering.RendererUserValueAuthoring>(true))
                    rsuv.Apply();
            }

            camGo = new GameObject("Temp_BRANCH_MinimapCam");
            SceneManager.MoveGameObjectToScene(camGo, scene);
            camGo.transform.position = new Vector3(0f, 88f, 0f);
            camGo.transform.rotation = Quaternion.Euler(90f, 0f, 0f);

            Camera cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = 108f; // Cleanly frames 172x208m playable arena with crisp border!
            cam.aspect = 1.0f;
            cam.nearClipPlane = 1.0f;
            cam.farClipPlane = 140.0f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Hex("#141822");
            cam.cullingMask = ~0;

            UniversalAdditionalCameraData uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
            uacd.renderPostProcessing = true;

            VolumeManager.instance.Update(cam.transform, ~0);

            const int size = 1024;
            rt = new RenderTexture(size, size, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.antiAliasing = 1;
            rt.Create();
            cam.targetTexture = rt;

            // Multi-pass GRD resident warmup (prevents cold-start blank frame after OpenScene/Bake!)
            UnityEditor.SceneView.RepaintAll();
            cam.Render();
            cam.Render();
            cam.Render();

            RenderTexture prevActive = RenderTexture.active;
            RenderTexture.active = rt;
            tex = new Texture2D(size, size, TextureFormat.RGB24, false, false);
            tex.ReadPixels(new Rect(0, 0, size, size), 0, 0);
            tex.Apply();
            RenderTexture.active = prevActive;

            // Compute crisp Rec.709 sanity stats
            Color32[] px = tex.GetPixels32();
            double sumLuma = 0;
            int nonBg = 0;
            for (int i = 0; i < px.Length; i++)
            {
                float l = (0.2126f * px[i].r + 0.7152f * px[i].g + 0.0722f * px[i].b) / 255f;
                sumLuma += l;
                if (l > 0.14f) nonBg++;
            }
            stats = $"{size}x{size}, meanLuma={100.0 * sumLuma / px.Length:F1}%, arenaCoverage={100.0 * nonBg / px.Length:F1}%";

            File.WriteAllBytes(fullPngPath, tex.EncodeToPNG());
        }
        finally
        {
            RenderSettings.fog = prevFog;
            for (int i = 0; i < hiddenRenderers.Count; i++)
                if (hiddenRenderers[i] != null) hiddenRenderers[i].enabled = true;
            if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
            if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
            if (tex != null) UnityEngine.Object.DestroyImmediate(tex);
        }

        // Import PNG cleanly as UI Sprite (skipped by TextureImportRules /UI/ rule!)
        AssetDatabase.ImportAsset(MinimapAssetPath, ImportAssetOptions.ForceUpdate);
        TextureImporter ti = AssetImporter.GetAtPath(MinimapAssetPath) as TextureImporter;
        if (ti != null)
        {
            ti.textureType = TextureImporterType.Sprite;
            ti.sRGBTexture = true;
            ti.mipmapEnabled = false;
            ti.isReadable = false;
            ti.maxTextureSize = 1024;
            ti.SaveAndReimport();
        }

        Texture2D minimapTex = AssetDatabase.LoadAssetAtPath<Texture2D>(MinimapAssetPath);

        // Wire cleanly onto BranchMobileHudOverlay if present in scene
        bool wired = WireMinimapOntoHud(scene, minimapTex);
        return wired;
    }

    private static bool WireMinimapOntoHud(Scene scene, Texture2D minimapTex)
    {
        if (minimapTex == null)
            return false;

        foreach (GameObject root in scene.GetRootGameObjects())
        {
            foreach (BranchMobileHudOverlay hud in root.GetComponentsInChildren<BranchMobileHudOverlay>(true))
            {
                if (hud == null)
                    continue;
                hud.minimapTexture = minimapTex;
                hud.SetMinimapTexture(minimapTex);
                hud.SetZoneCallout("Sangang-Daan");
                EditorUtility.SetDirty(hud);
                return true;
            }
        }
        return false;
    }

    // =========================================================================
    // HELPERS
    // =========================================================================
    private static void BuildMidBaseRampBridgeLips(Transform navRoot)
    {
        Material mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_TileConcrete.mat")
                    ?? AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Maps/BRANCH/Materials/M_BRANCH_Greybox_Roof.mat");

        float[] zCenters = { -67.0f, 67.0f };
        string[] names = { "MidBaseRamp_BridgeLip_Amber", "MidBaseRamp_BridgeLip_Sapphire" };
        for (int i = 0; i < 2; i++)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = names[i];
            go.transform.SetParent(navRoot, false);
            go.transform.position = new Vector3(0f, 1.35f, zCenters[i]);
            go.transform.localScale = new Vector3(7.0f, 0.30f, 2.2f);
            if (mat != null)
                go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic);
        }
    }

    private static void DestroySceneRootByName(Scene scene, string rootName)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            if (root.name == rootName)
                UnityEngine.Object.DestroyImmediate(root);
        }
    }

    private static Vector3 ToVec3(JToken tok)
    {
        var arr = (JArray)tok;
        return new Vector3(arr[0].Value<float>(), arr[1].Value<float>(), arr[2].Value<float>());
    }

    private static Color Hex(string hex)
    {
        if (!ColorUtility.TryParseHtmlString(hex, out Color c))
            return Color.white;
        return c;
    }

    private static void EnsureFolder(string folderPath)
    {
        if (string.IsNullOrEmpty(folderPath)) return;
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
