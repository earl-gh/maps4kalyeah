// Read-only V5 Brutal Forensic Audit: Placement/Gravity, Camera Physics & Visibility/Culling
// Run via:
//   unity command script run --file AgentScripts/AuditV5PlacementAndCulling.cs --entry AuditV5PlacementAndCulling.Run --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 180
// STRICTLY READ-ONLY: Never modifies or dirties Map_BRANCH_Master.unity or any project asset!

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Branch.Gameplay;
using Unity.Cinemachine;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class AuditV5PlacementAndCulling
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\audit_v5_raw";

    private sealed class RendererRecord
    {
        public string Path;
        public string Name;
        public string Group;
        public bool Active;
        public bool IsMergedSource;
        public int Layer;
        public string LayerName;
        public Bounds WorldBounds;
        public Bounds MeshLocalBounds;
        public Vector3 Position;
        public Vector3 Euler;
        public Vector3 LossyScale;
        public int TriCount;
        public int SubMeshCount;
        public int LodCount;
        public int ForceMeshLod;
        public int LightmapIndex;
        public StaticEditorFlags StaticFlags;
        public bool AllowOcclusionWhenDynamic;
        public ShadowCastingMode ShadowMode;
        public string MeshName;
        public string MeshAssetPath;
        public string[] Materials;
        public bool HasColliderOnSelf;
        public float MinColliderGap;
        public float MaxColliderGap;
        public int SupportedCorners;
        public string SupportHitName;
        public float SupportHitY;
        public float WaterOverlapGap;
        public string WaterHitName;
        public float NearestWallHorizDist;
        public float ColliderOverhangMax;
        public string ColliderOverhangDetails;
        public List<string> Flags = new List<string>();
    }

    public static string Run()
    {
        Directory.CreateDirectory(OutDir);
        Scene scene = SceneManager.GetActiveScene();
        bool wasDirty = scene.isDirty;

        var summary = new StringBuilder();
        summary.AppendLine("=== V5 BRUTAL FORENSIC AUDIT (READ-ONLY) ===");
        summary.AppendLine($"Scene: {scene.name} ({scene.path}) | isDirtyBefore={wasDirty} | isPlaying={Application.isPlaying}");

        // 1. Collect Camera, Bootstrap, Quality & Layer Matrix diagnostics
        string sysReport = AuditSystemsAndCameraConfig();
        File.WriteAllText(Path.Combine(OutDir, "01_systems_and_camera_config.txt"), sysReport);

        // 2. Collect ALL active renderers AND merged source renderers
        var allRecords = CollectAllRenderers();
        summary.AppendLine($"Collected {allRecords.Count} renderer records ({allRecords.Count(r => !r.IsMergedSource)} active, {allRecords.Count(r => r.IsMergedSource)} merged sources).");

        // 3. Audit 1: Placement, Gravity, Support, Water Overhangs, Clipping, Binondo Church Deep-Dive
        string placementReport = AuditPlacementAndGravity(allRecords);
        File.WriteAllText(Path.Combine(OutDir, "02_placement_and_gravity.txt"), placementReport);

        // 4. Audit 2: Camera Frustum Math, Visual-vs-Collider Overhangs & Live 3D Camera Sweep Stress Test
        string cameraReport = AuditCameraCollisionAndOverhangs(allRecords);
        File.WriteAllText(Path.Combine(OutDir, "03_camera_clipping_forensics.txt"), cameraReport);

        // 5. Audit 3: Umbra Occlusion Culling, Per-Layer Cull Distances, Bounds/Frustum & MeshLODs
        string cullingReport = AuditVisibilityAndCulling(allRecords);
        File.WriteAllText(Path.Combine(OutDir, "04_visibility_and_culling.txt"), cullingReport);

        bool isDirtyAfter = scene.isDirty;
        summary.AppendLine($"Scene isDirtyAfter={isDirtyAfter} (dirtyChanged={isDirtyAfter != wasDirty})");
        summary.AppendLine($"Outputs written to: {OutDir}");
        File.WriteAllText(Path.Combine(OutDir, "00_summary.txt"), summary.ToString());
        return summary.ToString();
    }

    // =========================================================================
    // 1. SYSTEMS, LAYERS, CAMERA & QUALITY SNAPSHOT
    // =========================================================================
    private static string AuditSystemsAndCameraConfig()
    {
        var sb = new StringBuilder();
        sb.AppendLine("=== LAYERS & PHYSICS MATRIX ===");
        for (int i = 0; i < 32; i++)
        {
            string ln = LayerMask.LayerToName(i);
            if (!string.IsNullOrEmpty(ln))
                sb.AppendLine($"  Layer {i,2}: {ln}");
        }

        sb.AppendLine("\n=== CAMERA & CINEMACHINE LIVE CONFIG ===");
        Camera mainCam = Camera.main ?? UnityEngine.Object.FindAnyObjectByType<Camera>();
        if (mainCam != null)
        {
            sb.AppendLine($"MainCamera: {GetPath(mainCam.transform)} | pos={V3(mainCam.transform.position)} rot={V3(mainCam.transform.eulerAngles)}");
            sb.AppendLine($"  FOV={mainCam.fieldOfView:F2} | Near={mainCam.nearClipPlane:F4} | Far={mainCam.farClipPlane:F2} | Aspect={mainCam.aspect:F4}");
            sb.AppendLine($"  useOcclusionCulling={mainCam.useOcclusionCulling} | layerCullSpherical={mainCam.layerCullSpherical} | allowMSAA={mainCam.allowMSAA}");
            float[] lcd = mainCam.layerCullDistances;
            if (lcd != null)
            {
                for (int i = 0; i < lcd.Length; i++)
                    if (lcd[i] > 0f)
                        sb.AppendLine($"  layerCullDistances[{i} {LayerMask.LayerToName(i)}] = {lcd[i]:F2}m");
            }
            var brain = mainCam.GetComponent<CinemachineBrain>();
            if (brain != null)
                sb.AppendLine($"  CinemachineBrain: UpdateMethod={brain.UpdateMethod}, BlendUpdateMethod={brain.BlendUpdateMethod}, IgnoreTimeScale={brain.IgnoreTimeScale}");
        }

        var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        if (rig != null)
        {
            sb.AppendLine($"\nDeadlockCameraRig on {GetPath(rig.transform)}:");
            sb.AppendLine($"  pivotHeight={rig.pivotHeight:F3}, shoulderYStanding={rig.shoulderYStanding:F3}, crouchPivotHeight={rig.crouchPivotHeight:F3}, shoulderYCrouch={rig.shoulderYCrouch:F3}");
            sb.AppendLine($"  hipShoulderX={rig.hipShoulderX:F3}, adsShoulderX={rig.adsShoulderX:F3}, hipBoom={rig.hipBoomDistance:F3}, adsBoom={rig.adsBoomDistance:F3}");
            sb.AppendLine($"  downwardMinBoom={rig.downwardMinBoom:F3}, upwardMinBoom={rig.upwardMinBoom:F3}, pitch=[{rig.minPitch:F1}, {rig.maxPitch:F1}]");
            sb.AppendLine($"  cameraRadius={rig.cameraRadius:F3}, dampingInto={rig.dampingIntoCollision:F3}, dampingFrom={rig.dampingFromCollision:F3}, followDamping={V3(rig.followDamping)}");
            sb.AppendLine($"  hipFOV={rig.hipFieldOfView:F2}, adsFOV={rig.adsFieldOfView:F2}");
            if (rig.cinemachineCamera != null)
            {
                var lens = rig.cinemachineCamera.Lens;
                sb.AppendLine($"  CinemachineCamera ({rig.cinemachineCamera.name}): Lens FOV={lens.FieldOfView:F2}, Near={lens.NearClipPlane:F4}, Far={lens.FarClipPlane:F2}");
            }
            if (rig.thirdPersonFollow != null)
            {
                var tpf = rig.thirdPersonFollow;
                sb.AppendLine($"  CinemachineThirdPersonFollow: ShoulderOffset={V3(tpf.ShoulderOffset)}, VerticalArm={tpf.VerticalArmLength:F3}, CameraSide={tpf.CameraSide:F2}, CameraDist={tpf.CameraDistance:F3}, Damping={V3(tpf.Damping)}");
                sb.AppendLine($"  AvoidObstacles: Enabled={tpf.AvoidObstacles.Enabled}, CameraRadius={tpf.AvoidObstacles.CameraRadius:F3}, DampingInto={tpf.AvoidObstacles.DampingIntoCollision:F3}, DampingFrom={tpf.AvoidObstacles.DampingFromCollision:F3}, IgnoreTag='{tpf.AvoidObstacles.IgnoreTag}', Mask=0x{tpf.AvoidObstacles.CollisionFilter.value:X8} ({MaskToNames(tpf.AvoidObstacles.CollisionFilter.value)})");
            }
            sb.AppendLine($"  BuildCameraCollisionMask() = 0x{DeadlockCameraRig.BuildCameraCollisionMask().value:X8} ({MaskToNames(DeadlockCameraRig.BuildCameraCollisionMask().value)})");
        }

        var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        if (hero != null)
        {
            var cc = hero.GetComponent<CharacterController>();
            sb.AppendLine($"\nDeadlockHeroController on {GetPath(hero.transform)}: pos={V3(hero.transform.position)}, standH={hero.standingHeight}, crouchH={hero.crouchHeight}, capR={hero.capsuleRadius}");
            if (cc != null)
                sb.AppendLine($"  CharacterController: height={cc.height}, radius={cc.radius}, center={V3(cc.center)}, skinWidth={cc.skinWidth}, stepOffset={cc.stepOffset}");
        }

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null)
        {
            sb.AppendLine($"\nBranchSceneBootstrap on {GetPath(boot.transform)}:");
            sb.AppendLine($"  smallPropsCull={boot.smallPropsCullDistance}m, decalsCull={boot.decalsCullDistance}m, foliageCull={boot.foliageCullDistance}m, spherical={boot.sphericalLayerCulling}");
            sb.AppendLine($"  fogStart={boot.fogStartDistance}m, fogEnd={boot.fogEndDistance}m, fogBaseY={boot.fogBaseY}, fogFalloff={boot.fogHeightFalloff}");
        }

        sb.AppendLine("\n=== QUALITY & UMBRA SETTINGS ===");
        int ql = QualitySettings.GetQualityLevel();
        var rp = QualitySettings.renderPipeline ?? GraphicsSettings.defaultRenderPipeline;
        sb.AppendLine($"  QualityLevel={ql} ({QualitySettings.names[ql]}) | RP={(rp != null ? rp.name : "null")} | lodBias={QualitySettings.lodBias:F2} | meshLodThreshold={QualitySettings.meshLodThreshold:F3} | maxLod={QualitySettings.maximumLODLevel}");
        sb.AppendLine($"  StaticOcclusionCulling: umbraDataSize={StaticOcclusionCulling.umbraDataSize} bytes, smallestOccluder={StaticOcclusionCulling.smallestOccluder:F2}, smallestHole={StaticOcclusionCulling.smallestHole:F2}, backfaceThreshold={StaticOcclusionCulling.backfaceThreshold:F2}");

        return sb.ToString();
    }

    // =========================================================================
    // 2. COLLECT ALL RENDERERS (ACTIVE + MERGED SOURCES)
    // =========================================================================
    private static List<RendererRecord> CollectAllRenderers()
    {
        var list = new List<RendererRecord>();
        var allMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include);

        foreach (var mr in allMrs)
        {
            if (mr == null) continue;
            bool isMergedSrc = mr.gameObject.name.EndsWith("__V3CellMergedSource", StringComparison.Ordinal);
            bool active = mr.enabled && mr.gameObject.activeInHierarchy;
            if (!active && !isMergedSrc) continue;
            if (active && mr.shadowCastingMode == ShadowCastingMode.ShadowsOnly) continue;

            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh mesh = mf.sharedMesh;

            Bounds wb = active ? mr.bounds : TransformBounds(mesh.bounds, mr.transform.localToWorldMatrix);
            int tris = 0;
            for (int s = 0; s < mesh.subMeshCount; s++)
                tris += (int)(mesh.GetIndexCount(s) / 3);

            string path = GetPath(mr.transform);
            string group = ExtractGroup(path);
            var mats = mr.sharedMaterials;
            string[] matNames = new string[mats.Length];
            for (int i = 0; i < mats.Length; i++) matNames[i] = mats[i] != null ? mats[i].name : "NULL";

            list.Add(new RendererRecord
            {
                Path = path,
                Name = mr.gameObject.name,
                Group = group,
                Active = active,
                IsMergedSource = isMergedSrc,
                Layer = mr.gameObject.layer,
                LayerName = LayerMask.LayerToName(mr.gameObject.layer),
                WorldBounds = wb,
                MeshLocalBounds = mesh.bounds,
                Position = mr.transform.position,
                Euler = mr.transform.eulerAngles,
                LossyScale = mr.transform.lossyScale,
                TriCount = tris,
                SubMeshCount = mesh.subMeshCount,
                LodCount = mesh.lodCount,
                ForceMeshLod = mr.forceMeshLod,
                LightmapIndex = mr.lightmapIndex,
                StaticFlags = GameObjectUtility.GetStaticEditorFlags(mr.gameObject),
                AllowOcclusionWhenDynamic = mr.allowOcclusionWhenDynamic,
                ShadowMode = mr.shadowCastingMode,
                MeshName = mesh.name,
                MeshAssetPath = AssetDatabase.GetAssetPath(mesh),
                Materials = matNames,
                HasColliderOnSelf = mr.GetComponent<Collider>() != null
            });
        }
        return list;
    }

    // =========================================================================
    // 3. AUDIT 1: BRUTAL PLACEMENT, GRAVITY, SUPPORT & INTERPENETRATION
    // =========================================================================
    private static string AuditPlacementAndGravity(List<RendererRecord> records)
    {
        var sb = new StringBuilder();

        // Find all water surfaces and solid floor/ground/roof surfaces
        var waterRecs = records.Where(r => !r.IsMergedSource && (
            r.Materials.Any(m => m.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0) ||
            r.Name.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Canal", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("EsteroWater", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("ManilaBay", StringComparison.OrdinalIgnoreCase) >= 0)).ToList();

        sb.AppendLine("=== 1A. WATER SURFACES & CANAL FOOTPRINTS ===");
        foreach (var w in waterRecs.OrderBy(r => r.Path))
        {
            sb.AppendLine($"  {w.Path} | pos={V3(w.Position)} | min={V3(w.WorldBounds.min)} max={V3(w.WorldBounds.max)} size={V3(w.WorldBounds.size)} | mats=[{string.Join(",", w.Materials)}]");
        }

        // Collect all solid colliders (Default, PlayerClip, CameraCollision)
        int solidMask = DeadlockCameraRig.BuildCameraCollisionMask();
        var allColliders = UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Exclude)
            .Where(c => c.enabled && !c.isTrigger && ((solidMask & (1 << c.gameObject.layer)) != 0)).ToList();

        var buildingColliders = new List<(string name, Bounds b)>();
        GameObject geoB = GameObject.Find("BRANCH_V2_World/Geo_Buildings");
        if (geoB != null)
        {
            foreach (Transform ch in geoB.transform)
            {
                if (!ch.gameObject.activeInHierarchy) continue;
                var c = ch.GetComponent<Collider>();
                if (c != null && c.enabled)
                    buildingColliders.Add((ch.name, c.bounds));
            }
        }

        var floorColliders = new List<(string name, Bounds b)>();
        GameObject geoF = GameObject.Find("BRANCH_V2_World/Geo_Floors");
        if (geoF != null)
        {
            foreach (Transform ch in geoF.transform)
            {
                if (!ch.gameObject.activeInHierarchy) continue;
                var c = ch.GetComponent<Collider>();
                if (c != null && c.enabled)
                    floorColliders.Add((ch.name, c.bounds));
            }
        }

        // Collect visual floor/slab/plinth/platform records (for vista & non-collided structures)
        var solidVisualSupports = records.Where(r => !r.IsMergedSource && (
            r.Group == "Geo_Floors" ||
            r.Group == "09_Curbs_Rails_Sidewalks_Water" ||
            r.Name.IndexOf("Floor", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Plinth", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Quay", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Sidewalk", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Deck", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Apron", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Plaza", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Bridge", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Bank", StringComparison.OrdinalIgnoreCase) >= 0) &&
            !waterRecs.Contains(r)).ToList();

        // 1B. Deep dive on Binondo Church, Bell Tower, Estero, North Boundary & Shot8/Shot9 hotspots
        sb.AppendLine("\n=== 1B. BINONDO CHURCH, BELL TOWER, ESTERO, VISTA LANDMARKS & SHOT8/9 HOTSPOTS ===");
        string[] focusKeys = { "Binondo", "Church", "BellTower", "Estero", "Barge", "Quay", "Balustrade", "Fountain", "Planter", "Sangang", "Kiosk", "Tranvia", "Jeepney", "LRT", "Viaduct", "Vista", "Bay", "Pier", "Footbridge", "Underpass", "Collapsed", "Arch", "Balete", "Van", "Boundary" };
        foreach (var r in records.Where(x => !x.IsMergedSource && focusKeys.Any(k => x.Path.IndexOf(k, StringComparison.OrdinalIgnoreCase) >= 0)).OrderBy(x => x.Path))
        {
            EvaluateSupport(r, solidMask, waterRecs, solidVisualSupports, buildingColliders);
            sb.AppendLine($"  {r.Path}");
            sb.AppendLine($"    pos={V3(r.Position)} rot={V3(r.Euler)} scale={V3(r.LossyScale)} | min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)} size={V3(r.WorldBounds.size)}");
            sb.AppendLine($"    layer={r.LayerName} lm={r.LightmapIndex} tris={r.TriCount} lods={r.LodCount} | supportHit='{r.SupportHitName}' hitY={r.SupportHitY:F3} gap=[{r.MinColliderGap:F3}..{r.MaxColliderGap:F3}]m corners={r.SupportedCorners}/5 | water='{r.WaterHitName}' waterGap={r.WaterOverlapGap:F3}m | flags=[{string.Join(", ", r.Flags)}]");
        }

        // Specifically sample 5x5 grid under BinondoChurch & BinondoBellTower!
        sb.AppendLine("\n=== 1C. BINONDO CHURCH & BELL TOWER 5x5 FOOTPRINT GROUNDING GRID ===");
        foreach (var r in records.Where(x => !x.IsMergedSource && (x.Name.IndexOf("Binondo", StringComparison.OrdinalIgnoreCase) >= 0 || x.Name.IndexOf("Church", StringComparison.OrdinalIgnoreCase) >= 0)))
        {
            sb.AppendLine($"Grid under {r.Path} (bounds min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)}):");
            for (int ix = 0; ix < 5; ix++)
            {
                for (int iz = 0; iz < 5; iz++)
                {
                    float px = Mathf.Lerp(r.WorldBounds.min.x + 0.1f, r.WorldBounds.max.x - 0.1f, ix / 4f);
                    float pz = Mathf.Lerp(r.WorldBounds.min.z + 0.1f, r.WorldBounds.max.z - 0.1f, iz / 4f);
                    Vector3 origin = new Vector3(px, r.WorldBounds.min.y + 0.5f, pz);
                    bool hitCol = Physics.Raycast(origin, Vector3.down, out RaycastHit h, 40f, solidMask, QueryTriggerInteraction.Ignore);
                    string wNames = string.Join("+", waterRecs.Where(w => px >= w.WorldBounds.min.x && px <= w.WorldBounds.max.x && pz >= w.WorldBounds.min.z && pz <= w.WorldBounds.max.z).Select(w => $"{w.Name}(Y={w.WorldBounds.max.y:F2})"));
                    string vNames = string.Join("+", solidVisualSupports.Where(v => v != r && px >= v.WorldBounds.min.x && px <= v.WorldBounds.max.x && pz >= v.WorldBounds.min.z && pz <= v.WorldBounds.max.z && v.WorldBounds.max.y <= r.WorldBounds.min.y + 0.25f).Select(v => $"{v.Name}(Y={v.WorldBounds.max.y:F2})"));
                    sb.AppendLine($"  ({px,6:F2}, {pz,6:F2}): col={(hitCol ? $"{h.collider.name}@{h.point.y:F2}(gap={r.WorldBounds.min.y - h.point.y:F2}m)" : "NONE")} | water={(string.IsNullOrEmpty(wNames) ? "NONE" : wNames)} | visSup={(string.IsNullOrEmpty(vNames) ? "NONE" : vNames)}");
                }
            }
        }

        // 1D. Evaluate EVERY SINGLE RENDERER (both active AND merged sources!)
        sb.AppendLine("\n=== 1D. EXHAUSTIVE SUPPORT & GRAVITY AUDIT (ALL ACTIVE + MERGED-SOURCE RENDERERS) ===");
        var issues = new List<RendererRecord>();
        foreach (var r in records)
        {
            if (r.Flags.Count == 0)
                EvaluateSupport(r, solidMask, waterRecs, solidVisualSupports, buildingColliders);
            if (r.Flags.Count > 0)
                issues.Add(r);
        }

        // Summary counts by flag
        var flagCounts = new Dictionary<string, int>();
        foreach (var r in issues)
            foreach (var f in r.Flags)
                flagCounts[f] = flagCounts.TryGetValue(f, out int c) ? c + 1 : 1;

        sb.AppendLine($"Total flagged records: {issues.Count} / {records.Count}");
        foreach (var kv in flagCounts.OrderByDescending(k => k.Value))
            sb.AppendLine($"  {kv.Key}: {kv.Value}");

        // Dump ALL flagged records grouped by severity / category
        sb.AppendLine("\n--- ALL FLAGGED OBJECTS (DETAILED) ---");
        foreach (var r in issues.OrderBy(x => x.Group).ThenBy(x => x.Path))
        {
            string tag = r.IsMergedSource ? "[MERGED_SRC]" : "[ACTIVE]";
            sb.AppendLine($"{tag} {r.Path}");
            sb.AppendLine($"  min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)} size={V3(r.WorldBounds.size)} | layer={r.LayerName}");
            sb.AppendLine($"  sup='{r.SupportHitName}' hitY={r.SupportHitY:F3} gap=[{r.MinColliderGap:F3}..{r.MaxColliderGap:F3}]m corners={r.SupportedCorners}/5 | water='{r.WaterHitName}' wGap={r.WaterOverlapGap:F3}m | wallDist={r.NearestWallHorizDist:F2}m");
            sb.AppendLine($"  FLAGS: {string.Join(" | ", r.Flags)}");
        }

        // 1E. Interpenetration / Clipping audit (props, vehicles, planters, foliage, covers vs Geo_Buildings / each other)
        sb.AppendLine("\n=== 1E. INTERPENETRATION & CLIPPING AUDIT ===");
        var propLike = records.Where(r =>
            r.Group == "07_Landmarks_HeroVehicles" ||
            r.Group == "08_TacticalCovers" ||
            r.Group == "10_ManilaMicroProps_Cables_Grit" ||
            r.Group == "11_Signage_3D_V3" ||
            r.Group == "13_Botany_DualEraVista" ||
            r.Name.IndexOf("Planter", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Barge", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Lamp", StringComparison.OrdinalIgnoreCase) >= 0 ||
            r.Name.IndexOf("Pole", StringComparison.OrdinalIgnoreCase) >= 0).ToList();

        int clipCount = 0;
        foreach (var p in propLike)
        {
            if (p.Name.StartsWith("SpatialBotany_", StringComparison.Ordinal) || p.Name.StartsWith("CellBatch_", StringComparison.Ordinal))
                continue;
            if (p.Name.IndexOf("Cable", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("Wire", StringComparison.OrdinalIgnoreCase) >= 0)
                continue;

            foreach (var (bName, bBox) in buildingColliders)
            {
                if (bName.IndexOf("UnderDeck", StringComparison.OrdinalIgnoreCase) >= 0 && p.WorldBounds.min.y >= 3.70f) continue;
                Bounds inter = IntersectBounds(p.WorldBounds, bBox);
                if (inter.size.x > 0.12f && inter.size.y > 0.12f && inter.size.z > 0.12f)
                {
                    // Skip intentional wall-mounted signs/ACs/pipes if penetration depth <= 0.25m on one axis
                    float minAxis = Mathf.Min(inter.size.x, Mathf.Min(inter.size.y, inter.size.z));
                    bool isWallMount = p.Group == "11_Signage_3D_V3" || p.Name.IndexOf("Sign", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("AC", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("Pipe", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("Awning", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("Canopy", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("Lamp", StringComparison.OrdinalIgnoreCase) >= 0;
                    if (isWallMount && minAxis < 0.28f) continue;
                    clipCount++;
                    sb.AppendLine($"  CLIP_VS_BLDG: {(p.IsMergedSource ? "[MERGED]" : "[ACTIVE]")} {p.Path} overlaps {bName} by {V3(inter.size)} at center {V3(inter.center)}");
                }
            }
        }
        sb.AppendLine($"Total prop-vs-building clips: {clipCount}");

        // Check Shot8 Sangang-Daan Planter region specifically (X in [-10, 10], Z in [-25, -5])
        sb.AppendLine("\n=== 1F. SHOT 8 PLANTER & SANGANG-DAAN REGION (X=[-10..10], Z=[-26..-4]) ===");
        foreach (var r in records.Where(x => x.WorldBounds.center.x >= -10f && x.WorldBounds.center.x <= 10f && x.WorldBounds.center.z >= -26f && x.WorldBounds.center.z <= -4f && x.WorldBounds.size.magnitude < 25f).OrderBy(x => x.Path))
        {
            sb.AppendLine($"  {(r.IsMergedSource ? "[MERGED]" : "[ACTIVE]")} {r.Path} | min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)} | gap=[{r.MinColliderGap:F3}..{r.MaxColliderGap:F3}]");
        }

        // Check Shot9 Far-Left Collapsed Arch & Estero Water Edge (X=[-40..-15], Z=[15..42])
        sb.AppendLine("\n=== 1G. SHOT 9 ESTERO & NORTH-WEST WALLS REGION (X=[-42..-10], Z=[14..46]) ===");
        foreach (var r in records.Where(x => x.WorldBounds.max.x >= -42f && x.WorldBounds.min.x <= -10f && x.WorldBounds.max.z >= 14f && x.WorldBounds.min.z <= 46f).OrderBy(x => x.Path))
        {
            sb.AppendLine($"  {(r.IsMergedSource ? "[MERGED]" : "[ACTIVE]")} {r.Path} | min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)} | layer={r.LayerName} | mats=[{string.Join(",", r.Materials)}]");
        }

        return sb.ToString();
    }

    private static void EvaluateSupport(
        RendererRecord r,
        int solidMask,
        List<RendererRecord> waterRecs,
        List<RendererRecord> solidVisualSupports,
        List<(string name, Bounds b)> buildingColliders)
    {
        r.Flags.Clear();
        Bounds b = r.WorldBounds;
        if (b.size.sqrMagnitude < 1e-6f)
        {
            r.Flags.Add("ZERO_SIZE_BOUNDS");
            return;
        }

        // Skip water itself, decals, buy barriers, skies, contact shadows, cell/botany megachunks from per-item gravity
        string nl = r.Name.ToLowerInvariant();
        if (nl.Contains("water") || nl.Contains("buybarrier") || nl.Contains("contactshadow") ||
            r.Group == "12_Murals_Weathering_Decals" || r.Group == "Geo_Floors" ||
            nl.StartsWith("cellbatch_") || nl.StartsWith("spatialbotany_"))
        {
            r.MinColliderGap = 0f;
            r.MaxColliderGap = 0f;
            r.SupportedCorners = 5;
            return;
        }

        bool isElevatedIntentional =
            r.Group == "02_HippedTejaRoofs_1896" ||
            nl.Contains("roof") || nl.Contains("teja") || nl.Contains("yero") || nl.Contains("eave") ||
            nl.Contains("cable") || nl.Contains("wire") || nl.Contains("sign") || nl.Contains("mural") ||
            nl.Contains("canopy") || nl.Contains("awning") || nl.Contains("viaduct") || nl.Contains("lintel") ||
            nl.Contains("arch") || nl.Contains("balcony") || nl.Contains("ventanilla") || nl.Contains("shutter") ||
            nl.Contains("ac_") || nl.Contains("acunit") || nl.Contains("aircon") || nl.Contains("clothesline") ||
            nl.Contains("banner") || nl.Contains("bunting") || nl.Contains("lantern") || nl.Contains("sconce") ||
            nl.Contains("skylight") || nl.Contains("soffit") || nl.Contains("beam") || nl.Contains("truss") ||
            nl.Contains("overpass") || nl.Contains("footbridge") || nl.Contains("lrt") || nl.Contains("train") ||
            nl.Contains("skyline") || nl.Contains("cloud") || nl.Contains("moon");

        // 5-point downward raycast (center + 4 inset corners)
        float insetX = Mathf.Min(0.15f, b.extents.x * 0.35f);
        float insetZ = Mathf.Min(0.15f, b.extents.z * 0.35f);
        Vector2[] pts =
        {
            new Vector2(b.center.x, b.center.z),
            new Vector2(b.min.x + insetX, b.min.z + insetZ),
            new Vector2(b.max.x - insetX, b.min.z + insetZ),
            new Vector2(b.min.x + insetX, b.max.z - insetZ),
            new Vector2(b.max.x - insetX, b.max.z - insetZ)
        };

        float minGap = float.PositiveInfinity;
        float maxGap = float.NegativeInfinity;
        int supported = 0;
        string bestHitName = "NONE";
        float bestHitY = float.NaN;

        for (int i = 0; i < pts.Length; i++)
        {
            Vector3 origin = new Vector3(pts[i].x, b.min.y + 0.20f, pts[i].y);
            bool hitAny = false;
            float hitY = float.NegativeInfinity;
            string hitN = "";

            // 1. Physics raycast down (skip own collider if any)
            var hits = Physics.RaycastAll(origin, Vector3.down, 35f, solidMask, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (a, c) => a.distance.CompareTo(c.distance));
            foreach (var h in hits)
            {
                if (h.collider.gameObject.name == r.Name) continue;
                // Ignore catch slab at Y=-2.5 if we want to know true ground!
                if (h.collider.gameObject.name == "SafetySubFloor_CatchSlab") continue;
                hitAny = true;
                hitY = h.point.y;
                hitN = h.collider.gameObject.name;
                break;
            }

            // 2. Also check solidVisualSupports (e.g. curbs, sidewalks, bridges, plinths without colliders)
            foreach (var v in solidVisualSupports)
            {
                if (v == r || v.Name == r.Name) continue;
                if (pts[i].x >= v.WorldBounds.min.x - 0.02f && pts[i].x <= v.WorldBounds.max.x + 0.02f &&
                    pts[i].y >= v.WorldBounds.min.z - 0.02f && pts[i].y <= v.WorldBounds.max.z + 0.02f &&
                    v.WorldBounds.max.y <= b.min.y + 0.25f && v.WorldBounds.max.y > hitY)
                {
                    hitAny = true;
                    hitY = v.WorldBounds.max.y;
                    hitN = "VIS:" + v.Name;
                }
            }

            if (hitAny)
            {
                float gap = b.min.y - hitY;
                if (gap < minGap) { minGap = gap; bestHitName = hitN; bestHitY = hitY; }
                if (gap > maxGap) maxGap = gap;
                if (gap <= 0.10f) supported++;
            }
            else
            {
                maxGap = float.PositiveInfinity;
            }
        }

        r.MinColliderGap = minGap;
        r.MaxColliderGap = maxGap;
        r.SupportedCorners = supported;
        r.SupportHitName = bestHitName;
        r.SupportHitY = bestHitY;

        // Check water overlap
        float bestWaterGap = float.NaN;
        string bestWater = "NONE";
        foreach (var w in waterRecs)
        {
            if (b.max.x > w.WorldBounds.min.x && b.min.x < w.WorldBounds.max.x &&
                b.max.z > w.WorldBounds.min.z && b.min.z < w.WorldBounds.max.z)
            {
                float wg = b.min.y - w.WorldBounds.max.y;
                if (float.IsNaN(bestWaterGap) || Mathf.Abs(wg) < Mathf.Abs(bestWaterGap))
                {
                    bestWaterGap = wg;
                    bestWater = w.Name;
                }
            }
        }
        r.WaterHitName = bestWater;
        r.WaterOverlapGap = bestWaterGap;

        // Check nearest horizontal wall / building collider distance (for wall-mounted items)
        float nearestWall = float.PositiveInfinity;
        foreach (var (_, bb) in buildingColliders)
        {
            if (b.max.y < bb.min.y - 0.5f || b.min.y > bb.max.y + 0.5f) continue;
            float dx = Mathf.Max(0f, Mathf.Max(bb.min.x - b.max.x, b.min.x - bb.max.x));
            float dz = Mathf.Max(0f, Mathf.Max(bb.min.z - b.max.z, b.min.z - bb.max.z));
            float d = Mathf.Sqrt(dx * dx + dz * dz);
            if (d < nearestWall) nearestWall = d;
        }
        r.NearestWallHorizDist = nearestWall;

        // Flagging logic
        bool overWater = bestWater != "NONE";
        if (overWater && bestWaterGap > 0.03f && supported < 5 && !isElevatedIntentional)
            r.Flags.Add($"FLOATING_OVER_WATER(gap={bestWaterGap:F2}m over {bestWater})");

        if (float.IsPositiveInfinity(minGap))
        {
            if (overWater)
            {
                if (!isElevatedIntentional && bestWaterGap > 0.03f)
                    r.Flags.Add("NO_SOLID_SUPPORT_OVER_WATER");
                else if (!isElevatedIntentional && bestWaterGap <= 0.03f && !nl.Contains("barge") && !nl.Contains("boat") && !nl.Contains("pier"))
                    r.Flags.Add($"SUNK_OR_IN_WATER(wGap={bestWaterGap:F2}m)");
            }
            else if (!isElevatedIntentional)
            {
                r.Flags.Add("FLOATING_OVER_VOID(no ground below)");
            }
            else if (nearestWall > 0.50f && !nl.Contains("vista") && !nl.Contains("cable") && !nl.Contains("viaduct") && !nl.Contains("lrt") && !nl.Contains("train") && !nl.Contains("bridge"))
            {
                r.Flags.Add($"ELEVATED_DETACHED_OVER_VOID(wallDist={nearestWall:F2}m)");
            }
        }
        else
        {
            if (!isElevatedIntentional)
            {
                if (minGap > 0.03f)
                    r.Flags.Add($"FLOATING(minGap={minGap:F3}m above {bestHitName})");
                if (supported > 0 && supported < 5 && (float.IsPositiveInfinity(maxGap) || maxGap > 0.35f))
                    r.Flags.Add($"UNFOUNDED_OVERHANG({supported}/5 corners supported, maxGap={(float.IsPositiveInfinity(maxGap) ? "VOID" : maxGap.ToString("F2") + "m")})");
                if (minGap < -0.45f && r.Group != "01_Architecture_1896" && r.Group != "03_Architecture_2026" && !nl.Contains("pole") && !nl.Contains("tree") && !nl.Contains("pier") && !nl.Contains("retaining") && !nl.Contains("skirt") && !nl.Contains("underpass"))
                    r.Flags.Add($"DEEP_SINK({minGap:F2}m into {bestHitName})");
            }
            else
            {
                // Even for elevated items (signs, ACs, roofs, awnings), check if completely detached in mid-air!
                if (minGap > 0.50f && nearestWall > 0.60f &&
                    !nl.Contains("cable") && !nl.Contains("wire") && !nl.Contains("viaduct") && !nl.Contains("lrt") && !nl.Contains("train") &&
                    !nl.Contains("footbridge") && !nl.Contains("vista") && !nl.Contains("bunting") && !nl.Contains("clothesline"))
                {
                    r.Flags.Add($"DETACHED_IN_MIDAIR(gap={minGap:F2}m, wallDist={nearestWall:F2}m)");
                }
            }
        }
    }

    // =========================================================================
    // 4. AUDIT 2: CAMERA FRUSTUM, VISUAL-VS-COLLIDER OVERHANGS & SWEEP STRESS
    // =========================================================================
    private static string AuditCameraCollisionAndOverhangs(List<RendererRecord> records)
    {
        var sb = new StringBuilder();
        var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        float near = rig != null && rig.cinemachineCamera != null ? rig.cinemachineCamera.Lens.NearClipPlane : 0.18f;
        float vFovHip = rig != null ? rig.hipFieldOfView : 56f;
        float vFovAds = rig != null ? rig.adsFieldOfView : 40f;
        float camR = rig != null ? rig.cameraRadius : 0.20f;

        sb.AppendLine("=== 2A. EXACT NEAR-CLIP FRUSTUM CORNER GEOMETRY vs CAMERA RADIUS ===");
        sb.AppendLine($"Live NearClipPlane={near:F4}m | Live CameraRadius={camR:F4}m | Hip vFOV={vFovHip:F1} deg | ADS vFOV={vFovAds:F1} deg");
        float[] aspects = { 16f / 9f, 19.5f / 9f, 20f / 9f, 21f / 9f };
        string[] aspectNames = { "16:9 PC", "19.5:9 Phone", "20:9 Android", "21:9 Ultrawide" };
        for (int i = 0; i < aspects.Length; i++)
        {
            float tanHalfAspect = Mathf.Tan(vFovHip * 0.5f * Mathf.Deg2Rad);
            float halfH = near * tanHalfAspect;
            float halfW = halfH * aspects[i];
            float diag2D = Mathf.Sqrt(halfH * halfH + halfW * halfW);
            float corner3D = Mathf.Sqrt(near * near + halfH * halfH + halfW * halfW);
            float stab = corner3D - camR;
            sb.AppendLine($"  [{aspectNames[i],14}] nearHalfH={halfH:F4}m, nearHalfW={halfW:F4}m, diag2D={diag2D:F4}m, corner3D={corner3D:F4}m vs camR={camR:F3}m -> {(stab > 0 ? $"STABS THROUGH WALL BY +{stab * 100f:F2} cm!!" : $"SAFE margin {-stab * 100f:F2} cm")}");
        }

        // Check upward-pitch floor clearance math!
        sb.AppendLine("\n=== 2B. UPWARD PITCH FLOOR CLEARANCE MATH (STANDING vs CROUCHING ON FLAT FLOOR) ===");
        if (rig != null)
        {
            float nearHalfH = near * Mathf.Tan(vFovHip * 0.5f * Mathf.Deg2Rad);
            foreach (bool crouch in new[] { false, true })
            {
                float pivH = crouch ? rig.crouchPivotHeight : rig.pivotHeight;
                float shY = crouch ? rig.shoulderYCrouch : rig.shoulderYStanding;
                foreach (float pitch in new[] { 0f, -15f, -30f, -40f, -48f })
                {
                    float boom = rig.ComputePitchAdaptiveBoom(pitch, 0f);
                    float rad = pitch * Mathf.Deg2Rad;
                    float camY = pivH + shY * Mathf.Cos(rad) + boom * Mathf.Sin(rad);
                    float lowestFrustumCornerY = camY - near * Mathf.Sin(-rad) - nearHalfH * Mathf.Cos(rad);
                    sb.AppendLine($"  {(crouch ? "CROUCH" : "STAND ")} pitch={pitch,5:F1} deg | boom={boom:F2}m | camCenterY={camY,6:F3}m | nearBottomEdgeY={lowestFrustumCornerY,6:F3}m -> {(lowestFrustumCornerY < 0.02f ? "CLIPS FLOOR!!" : "clear")}");
                }
            }
        }

        // 2C. Visual Mesh vs CameraCollisionMask Collider Coverage Audit!
        sb.AppendLine("\n=== 2C. VISUAL GEOMETRY UNCOVERED BY / PROUD OF CAMERA COLLIDERS (PLAYABLE ARENA |X|<=44, |Z|<=44) ===");
        int camMask = DeadlockCameraRig.BuildCameraCollisionMask();
        var camColliders = UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Exclude)
            .Where(c => c.enabled && !c.isTrigger && ((camMask & (1 << c.gameObject.layer)) != 0)).ToList();

        var uncoveredList = new List<(string path, string group, Bounds b, float maxProtrusion, float uncoveredRatio, string reason)>();

        foreach (var r in records)
        {
            if (r.IsMergedSource) continue;
            Bounds b = r.WorldBounds;
            if (b.max.x < -44f || b.min.x > 44f || b.max.z < -44f || b.min.z > 44f) continue;
            if (b.min.y > 10.5f || b.max.y < -3.0f) continue;
            string nl = r.Name.ToLowerInvariant();
            if (nl.Contains("water") || nl.Contains("cable") || nl.Contains("wire") || nl.Contains("decal") ||
                nl.Contains("mural") || nl.Contains("graffiti") || nl.Contains("poster") || nl.Contains("botany") ||
                nl.Contains("foliage") || nl.Contains("buybarrier") || nl.Contains("contactshadow") ||
                r.Group == "12_Murals_Weathering_Decals" || r.Group == "13_Botany_DualEraVista" ||
                r.Group == "15_CellBatchedStaticArt" || r.Group == "BRANCH_V2_World")
                continue;
            // Skip tiny props < 0.35m unless structural
            if (b.size.magnitude < 0.45f) continue;

            // Sample 26 points on the visual bounds shell (6 face centers + 8 corners + 12 edge midpoints), inset 5cm
            var samples = SampleBoundsShell(b, 0.05f);
            int uncovered = 0;
            float maxDistToCol = 0f;

            foreach (Vector3 pt in samples)
            {
                // Only care about points within camera-reachable height [-2.2m .. 7.5m] and near playable footprint [-39.5..39.5]
                if (pt.y < -2.2f || pt.y > 7.5f || Mathf.Abs(pt.x) > 40.5f || Mathf.Abs(pt.z) > 40.5f)
                    continue;

                float bestDist = float.PositiveInfinity;
                for (int i = 0; i < camColliders.Count; i++)
                {
                    Collider col = camColliders[i];
                    Bounds cb = col.bounds;
                    // Fast AABB lower bound skip
                    Vector3 sq = new Vector3(
                        Mathf.Max(0f, Mathf.Max(cb.min.x - pt.x, pt.x - cb.max.x)),
                        Mathf.Max(0f, Mathf.Max(cb.min.y - pt.y, pt.y - cb.max.y)),
                        Mathf.Max(0f, Mathf.Max(cb.min.z - pt.z, pt.z - cb.max.z)));
                    if (sq.sqrMagnitude >= bestDist * bestDist) continue;

                    float d;
                    if (col is BoxCollider || col is SphereCollider || col is CapsuleCollider || (col is MeshCollider mc && mc.convex))
                    {
                        Vector3 cp = col.ClosestPoint(pt);
                        d = Vector3.Distance(pt, cp);
                    }
                    else
                    {
                        d = sq.magnitude;
                    }
                    if (d < bestDist) bestDist = d;
                    if (bestDist < 0.005f) break;
                }

                if (bestDist > 0.08f) uncovered++;
                if (!float.IsPositiveInfinity(bestDist) && bestDist > maxDistToCol) maxDistToCol = bestDist;
            }

            if (uncovered > 0 && maxDistToCol > 0.12f)
            {
                float ratio = (float)uncovered / samples.Count;
                string reason = ratio > 0.75f ? "NO_MATCHING_CAM_COLLIDER" : "VISUAL_PROUD_OF_COLLIDER";
                uncoveredList.Add((r.Path, r.Group, b, maxDistToCol, ratio, reason));
            }
        }

        sb.AppendLine($"Found {uncoveredList.Count} visual structures/props in playable range with uncovered/protruding visual geometry (>12cm outside any CameraCollision collider):");
        foreach (var u in uncoveredList.OrderByDescending(x => x.maxProtrusion).Take(120))
        {
            sb.AppendLine($"  [{u.reason}] {u.path} | maxProtrusion={u.maxProtrusion:F2}m ({u.uncoveredRatio * 100f:F0}% shell uncovered) | min={V3(u.b.min)} max={V3(u.b.max)}");
        }

        // 2D. Also check Geo_Floors & Geo_Stairs visual meshes vs colliders
        sb.AppendLine("\n=== 2D. FLOOR & STAIR VISUAL-VS-COLLIDER ALIGNMENT ===");
        foreach (var r in records.Where(x => !x.IsMergedSource && (
            x.Name.IndexOf("Stair", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("Ramp", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("Terrace", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("Bridge", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("Soffit", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("SoilFloor", StringComparison.OrdinalIgnoreCase) >= 0 ||
            x.Name.IndexOf("TimeFork", StringComparison.OrdinalIgnoreCase) >= 0)).OrderBy(x => x.Path))
        {
            sb.AppendLine($"  {r.Path} | min={V3(r.WorldBounds.min)} max={V3(r.WorldBounds.max)} | hasSelfCol={r.HasColliderOnSelf} | layer={r.LayerName}");
        }

        // 2E. Live Simulated CinemachineThirdPersonFollow Anti-Clip Stress Test!
        sb.AppendLine("\n=== 2E. LIVE SIMULATED CINEMACHINE THIRD-PERSON FOLLOW PENETRATION STRESS TEST ===");
        // Test 30 critical player stations (wall hugs, corners, doorways, stairs, underpass, low soffits, balustrades, vehicles)
        var testStations = new (string label, Vector3 footPos)[]
        {
            ("AttackerSpawn_Center",           new Vector3(  0.0f,  0.00f, -31.5f)),
            ("AttackerSpawn_SouthBalustrade",  new Vector3( -8.0f,  0.00f, -37.5f)),
            ("AttackerSpawn_WestWallHug",      new Vector3(-20.1f,  0.00f, -31.0f)),
            ("SangangDaan_PlanterHug",         new Vector3( -3.0f,  0.00f, -15.5f)),
            ("CalleEscolta_WestWallHug",       new Vector3(-31.3f,  0.00f,  -8.0f)),
            ("CalleEscolta_TranviaHug",        new Vector3(-23.6f,  0.00f,  -4.6f)),
            ("CalleEscolta_StepRamp",          new Vector3(-25.2f,  0.18f,   5.7f)),
            ("ASite_FountainRimHug",           new Vector3(-22.0f,  0.36f,  15.0f)),
            ("ASite_CloisterWestWallHug",      new Vector3(-37.5f,  0.36f,  18.0f)),
            ("ASite_StairToAzotea_Mid",        new Vector3(-15.05f, 2.08f,  11.7f)),
            ("AAzotea_TopWestBalustrade",      new Vector3(-16.0f,  3.80f,  17.5f)),
            ("AAzotea_BridgePortalJamb",       new Vector3( -7.8f,  3.80f,  13.2f)),
            ("MidFootbridge_CenterSouthRail",  new Vector3(  0.0f,  3.80f,  13.4f)),
            ("MidFootbridge_CenterPillarHug",  new Vector3( -0.6f,  3.80f,  14.9f)),
            ("MidArcade_UnderFootbridge",      new Vector3(  0.0f,  0.00f,  15.0f)),
            ("MidArcade_StairToBridge_Mid",    new Vector3(  4.5f,  1.90f,   9.35f)),
            ("BridgeGate_WestJamb",            new Vector3( -2.4f,  0.00f,  20.0f)),
            ("Karinderya_InteriorCorner",      new Vector3(  5.3f,  0.00f,  -1.8f)),
            ("BAvenida_EastWallHug",           new Vector3( 29.3f,  0.00f, -10.0f)),
            ("BAvenida_JeepneyHug",            new Vector3( 22.0f,  0.00f,  -6.0f)),
            ("BSite_UnderLRT_Pillar",          new Vector3( 22.0f,  0.36f,  14.0f)),
            ("BSite_StairToConcourse_Mid",     new Vector3( 14.9f,  2.08f,  11.7f)),
            ("BConcourse_PortalJamb",          new Vector3(  7.4f,  3.80f,  13.2f)),
            ("BUnderpass_SouthStair_Mid",      new Vector3( 34.3f, -0.72f,   9.2f)),
            ("BUnderpass_TrenchCenter",        new Vector3( 34.3f, -1.80f,  15.8f)),
            ("BUnderpass_TrenchWestWallHug",   new Vector3( 32.5f, -1.80f,  15.8f)),
            ("BUnderpass_NorthStair_Mid",      new Vector3( 34.3f, -0.72f,  22.4f)),
            ("DefenderSpawn_EsteroBalustrade", new Vector3(-23.0f,  0.36f,  27.4f)),
            ("DefenderSpawn_NorthBalustrade",  new Vector3( -4.0f,  0.00f,  37.0f)),
            ("LRTRamp_WestJamb",               new Vector3( 23.3f,  0.36f,  25.8f)),
        };

        // Visual meshes to test camera-inside-visual-mesh penetration (buildings, walls, stairs, soffits, roofs, landmarks)
        var visualHullBoxes = records.Where(r => !r.IsMergedSource &&
            (r.Group == "01_Architecture_1896" || r.Group == "02_HippedTejaRoofs_1896" || r.Group == "03_Architecture_2026" ||
             r.Group == "04_LRT1_Viaduct_Carriedo" || r.Group == "05_QuiapoUnderpass" || r.Group == "06_MidFootbridge_Connectors" ||
             r.Group == "07_Landmarks_HeroVehicles" || r.Group == "08_TacticalCovers") &&
            r.WorldBounds.size.x > 0.35f && r.WorldBounds.size.y > 0.35f && r.WorldBounds.size.z > 0.35f).ToList();

        float[] yaws = { 0f, 45f, 90f, 135f, 180f, 225f, 270f, 315f };
        float[] pitches = { -45f, -20f, 0f, 25f, 50f };
        float aspect209 = 20f / 9f;
        float tanHalf = Mathf.Tan(vFovHip * 0.5f * Mathf.Deg2Rad);
        float nearH = near * tanHalf;
        float nearW = nearH * aspect209;

        int totalProbes = 0;
        int colCornerStabs = 0;
        int colCenterInside = 0;
        int floorClips = 0;
        int shoulderSweepLeaks = 0;
        int losBlockedToPivot = 0;
        var stationFailures = new Dictionary<string, int>();
        var worstExamples = new List<string>();

        foreach (var st in testStations)
        {
            int stFails = 0;
            foreach (bool crouch in new[] { false, true })
            {
                float pivH = crouch ? (rig != null ? rig.crouchPivotHeight : 0.72f) : (rig != null ? rig.pivotHeight : 1.02f);
                float shY = crouch ? (rig != null ? rig.shoulderYCrouch : 0.14f) : (rig != null ? rig.shoulderYStanding : 0.16f);
                float shX = rig != null ? rig.hipShoulderX : 0.48f;
                Vector3 root = st.footPos + Vector3.up * pivH;

                foreach (float side in new[] { 1f, 0f }) // Right & Left shoulder
                {
                    foreach (float yaw in yaws)
                    {
                        foreach (float pitch in pitches)
                        {
                            totalProbes++;
                            Quaternion targetRot = Quaternion.Euler(pitch, yaw, 0f);
                            Quaternion heading = Quaternion.Euler(0f, yaw, 0f);
                            Vector3 fwd = targetRot * Vector3.forward;
                            Vector3 right = targetRot * Vector3.right;
                            Vector3 up = targetRot * Vector3.up;

                            float sxSigned = Mathf.Lerp(-shX, shX, side);
                            Vector3 shoulder = root + heading * new Vector3(sxSigned, 0f, 0f);
                            Vector3 hand = shoulder + targetRot * new Vector3(0f, shY, 0f);
                            float boom = rig != null ? rig.ComputePitchAdaptiveBoom(pitch, 0f) : 2.40f;
                            Vector3 rawCamPos = hand - fwd * boom;

                            // Exact replica of CinemachineThirdPersonFollow.cs lines 266-268 & 331-366!
                            Vector3 collidedHand = SimCinemachineResolve(root, hand, camR * 1.05f, camMask);
                            Vector3 camPos = SimCinemachineResolve(collidedHand, rawCamPos, camR, camMask);

                            // Check 1: Is camPos center itself overlapping a solid collider (tiny 2cm sphere)?
                            bool centerInsideCol = Physics.CheckSphere(camPos, 0.02f, camMask, QueryTriggerInteraction.Ignore);

                            // Check 2: Are any of the 4 near-clip frustum corners (at 20:9, near=0.18m) inside or behind a collider?
                            Vector3 nearCenter = camPos + fwd * near;
                            Vector3[] corners =
                            {
                                nearCenter + up * nearH + right * nearW,
                                nearCenter + up * nearH - right * nearW,
                                nearCenter - up * nearH + right * nearW,
                                nearCenter - up * nearH - right * nearW
                            };

                            bool cornerStab = false;
                            string hitObj = "";
                            for (int ci = 0; ci < 4; ci++)
                            {
                                if (Physics.Linecast(camPos, corners[ci], out RaycastHit ch, camMask, QueryTriggerInteraction.Ignore))
                                {
                                    cornerStab = true;
                                    hitObj = ch.collider.name;
                                    break;
                                }
                                if (Physics.CheckSphere(corners[ci], 0.01f, camMask, QueryTriggerInteraction.Ignore))
                                {
                                    cornerStab = true;
                                    var cols = Physics.OverlapSphere(corners[ci], 0.01f, camMask, QueryTriggerInteraction.Ignore);
                                    hitObj = cols.Length > 0 ? cols[0].name : "Overlap";
                                    break;
                                }
                            }

                            // Check 3: Does Linecast from root -> camPos hit a wall (meaning camera ended up on WRONG SIDE of a wall!)?
                            bool wrongSide = Physics.Linecast(root, camPos, out RaycastHit losH, camMask, QueryTriggerInteraction.Ignore);

                            // Check 4: Floor penetration under camPos!
                            bool floorPen = false;
                            float camMinY = Mathf.Min(camPos.y, corners.Min(c => c.y));
                            if (Physics.Raycast(new Vector3(camPos.x, Mathf.Max(root.y, camPos.y) + 0.5f, camPos.z), Vector3.down, out RaycastHit fh, 5f, camMask, QueryTriggerInteraction.Ignore))
                            {
                                if (camMinY < fh.point.y + 0.005f)
                                {
                                    floorPen = true;
                                    if (string.IsNullOrEmpty(hitObj)) hitObj = fh.collider.name;
                                }
                            }

                            // Check 5: Shoulder segment leak (collidedHand -> rawCamPos starts inside a collider so SphereCast misses it!)
                            bool handOverlap = Physics.CheckSphere(collidedHand, camR * 0.95f, camMask, QueryTriggerInteraction.Ignore);

                            if (centerInsideCol) colCenterInside++;
                            if (cornerStab) colCornerStabs++;
                            if (floorPen) floorClips++;
                            if (wrongSide) losBlockedToPivot++;
                            if (handOverlap && (wrongSide || centerInsideCol)) shoulderSweepLeaks++;

                            if (centerInsideCol || cornerStab || floorPen || wrongSide)
                            {
                                stFails++;
                                if (worstExamples.Count < 45 && (wrongSide || centerInsideCol || (floorPen && !crouch) || (cornerStab && stFails <= 2)))
                                {
                                    worstExamples.Add($"  FAIL [{st.label}] {(crouch ? "Crouch" : "Stand")} {(side > 0.5f ? "R" : "L")} yaw={yaw:F0} pitch={pitch:F0}: centerIn={centerInsideCol} cornerStab={cornerStab} floorPen={floorPen} wrongSide={wrongSide} handOverlap={handOverlap} | hit={hitObj}{(wrongSide ? $" losHit={losH.collider.name}" : "")} | camPos={V3(camPos)}");
                                }
                            }
                        }
                    }
                }
            }
            stationFailures[st.label] = stFails;
        }

        sb.AppendLine($"Simulated {totalProbes} poses across {testStations.Length} stations (Stand+Crouch x L/R x 8 yaw x 5 pitch):");
        sb.AppendLine($"  - Near-clip frustum corner STABS into colliders: {colCornerStabs} / {totalProbes} ({100f * colCornerStabs / totalProbes:F1}%)");
        sb.AppendLine($"  - Floor penetration (cam center or near-bottom < floorY): {floorClips} / {totalProbes} ({100f * floorClips / totalProbes:F1}%)");
        sb.AppendLine($"  - Camera on WRONG SIDE of wall (root->camPos blocked): {losBlockedToPivot} / {totalProbes} ({100f * losBlockedToPivot / totalProbes:F1}%)");
        sb.AppendLine($"  - Camera center INSIDE solid collider: {colCenterInside} / {totalProbes} ({100f * colCenterInside / totalProbes:F1}%)");
        sb.AppendLine($"  - Shoulder-to-boom SphereCast start-overlap leak: {shoulderSweepLeaks} / {totalProbes} ({100f * shoulderSweepLeaks / totalProbes:F1}%)");

        sb.AppendLine("\nFailures per station (out of 160 poses per station):");
        foreach (var kv in stationFailures.OrderByDescending(k => k.Value))
            sb.AppendLine($"  {kv.Key,-34}: {kv.Value,3} / 160 ({100f * kv.Value / 160f:F1}%)");

        sb.AppendLine("\nRepresentative Failure Traces:");
        foreach (var ex in worstExamples)
            sb.AppendLine(ex);

        return sb.ToString();
    }

    private static Vector3 SimCinemachineResolve(Vector3 root, Vector3 tip, float radius, int mask)
    {
        Vector3 dir = tip - root;
        float len = dir.magnitude;
        if (len < 1e-4f) return tip;
        dir /= len;

        if (Physics.SphereCast(new Ray(root, dir), radius, out RaycastHit hit, len, mask, QueryTriggerInteraction.Ignore))
        {
            Vector3 desiredResult = hit.point + hit.normal * radius;
            float desiredCorrection = (desiredResult - tip).magnitude;
            return tip - dir * desiredCorrection;
        }
        return tip;
    }

    // =========================================================================
    // 5. AUDIT 3: VISIBILITY, UMBRA OCCLUSION, LAYER CULLING, BOUNDS & LODS
    // =========================================================================
    private static string AuditVisibilityAndCulling(List<RendererRecord> records)
    {
        var sb = new StringBuilder();
        var activeRecs = records.Where(r => !r.IsMergedSource).ToList();

        // 3A. Per-layer distribution & what is being culled at 35m / 65m!
        sb.AppendLine("=== 3A. ACTIVE RENDERERS BY LAYER (LAYER CULL DISTANCE IMPACT) ===");
        foreach (var grp in activeRecs.GroupBy(r => r.LayerName).OrderByDescending(g => g.Count()))
        {
            sb.AppendLine($"  Layer '{grp.Key}': {grp.Count()} renderers, totalTris={grp.Sum(x => x.TriCount):N0}");
        }

        sb.AppendLine("\n--- ALL ACTIVE RENDERERS ON 'SmallProps' (35m CULL!) ---");
        foreach (var r in activeRecs.Where(x => x.LayerName == "SmallProps").OrderByDescending(x => x.WorldBounds.size.magnitude))
        {
            sb.AppendLine($"  {r.Path} | size={V3(r.WorldBounds.size)} (diag={r.WorldBounds.size.magnitude:F1}m) | center={V3(r.WorldBounds.center)} | tris={r.TriCount}");
        }

        sb.AppendLine("\n--- ALL ACTIVE RENDERERS ON 'Decals' (35m CULL!) ---");
        foreach (var r in activeRecs.Where(x => x.LayerName == "Decals").OrderByDescending(x => x.WorldBounds.size.magnitude))
        {
            sb.AppendLine($"  {r.Path} | size={V3(r.WorldBounds.size)} (diag={r.WorldBounds.size.magnitude:F1}m) | center={V3(r.WorldBounds.center)} | tris={r.TriCount}");
        }

        sb.AppendLine("\n--- ALL ACTIVE RENDERERS ON 'Foliage' (65m CULL!) ---");
        foreach (var r in activeRecs.Where(x => x.LayerName == "Foliage").OrderByDescending(x => x.WorldBounds.size.magnitude))
        {
            sb.AppendLine($"  {r.Path} | size={V3(r.WorldBounds.size)} (diag={r.WorldBounds.size.magnitude:F1}m) | center={V3(r.WorldBounds.center)} | tris={r.TriCount}");
        }

        // 3B. Inspect ALL Umbra Proxy Volumes in 14_UmbraClosedCores & OccluderStatic flags!
        sb.AppendLine("\n=== 3B. UMBRA OCCLUSION PROXIES & STATIC FLAGS ===");
        GameObject umbraFolder = GameObject.Find("BRANCH_V3_WorldArt/14_UmbraClosedCores");
        if (umbraFolder != null)
        {
            sb.AppendLine($"14_UmbraClosedCores children: {umbraFolder.transform.childCount}");
            foreach (Transform ch in umbraFolder.transform)
            {
                var mr = ch.GetComponent<MeshRenderer>();
                var mf = ch.GetComponent<MeshFilter>();
                Bounds wb = (mf != null && mf.sharedMesh != null) ? TransformBounds(mf.sharedMesh.bounds, ch.localToWorldMatrix) : new Bounds();
                var fl = GameObjectUtility.GetStaticEditorFlags(ch.gameObject);
                sb.AppendLine($"  {ch.name,-48} | enabled={(mr != null && mr.enabled)} | flags={fl} | min={V3(wb.min)} max={V3(wb.max)} size={V3(wb.size)}");
            }
        }
        else sb.AppendLine("14_UmbraClosedCores NOT FOUND!");

        int occStatic = activeRecs.Count(r => (r.StaticFlags & StaticEditorFlags.OccluderStatic) != 0);
        int occludeeStatic = activeRecs.Count(r => (r.StaticFlags & StaticEditorFlags.OccludeeStatic) != 0);
        int dynOcc = activeRecs.Count(r => r.AllowOcclusionWhenDynamic);
        sb.AppendLine($"Active renderers: OccluderStatic={occStatic}, OccludeeStatic={occludeeStatic}, allowOcclusionWhenDynamic={dynOcc}");

        // 3C. Mesh Bounds & Vertex Extent Integrity + Far Clip Distance + LODGroups + MeshLODs
        sb.AppendLine("\n=== 3C. MESH BOUNDS, FAR CLIP, LODGROUPS & UNITY 6.5 MESHLOD INTEGRITY ===");
        var lodGroups = UnityEngine.Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude);
        sb.AppendLine($"Active LODGroups in scene: {lodGroups.Length}");
        foreach (var lg in lodGroups)
        {
            var lods = lg.GetLODs();
            sb.AppendLine($"  LODGroup {GetPath(lg.transform)}: count={lods.Length}, heights=[{string.Join(",", lods.Select(l => l.screenRelativeTransitionHeight.ToString("F3")))}]");
        }

        // Check max distance from playable corners to all active renderers (vs FarClip=350m)
        float maxDistToAny = 0f;
        string farthestObj = "";
        int farClipViolations = 0;
        int boundsAnomalies = 0;
        int meshLodEmptyOrDegenerate = 0;
        int negativeScaleCount = 0;

        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy || mr.shadowCastingMode == ShadowCastingMode.ShadowsOnly) continue;
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh m = mf.sharedMesh;

            // Check negative scale
            Vector3 ls = mr.transform.lossyScale;
            if (ls.x < 0f || ls.y < 0f || ls.z < 0f)
            {
                negativeScaleCount++;
                sb.AppendLine($"  NEG_SCALE: {GetPath(mr.transform)} scale={V3(ls)}");
            }

            // Check distance to opposite map corner ([-38,-38]..[+38,+38])
            float maxCornerDist = 0f;
            foreach (var c in new[] { new Vector3(-38, 1.5f, -38), new Vector3(38, 1.5f, -38), new Vector3(-38, 1.5f, 38), new Vector3(38, 1.5f, 38) })
            {
                float d = Vector3.Distance(c, mr.bounds.ClosestPoint(c));
                float dFar = Vector3.Distance(c, mr.bounds.center) + mr.bounds.extents.magnitude;
                if (dFar > maxCornerDist) maxCornerDist = dFar;
                if (d > 340f)
                {
                    farClipViolations++;
                    sb.AppendLine($"  FAR_CLIP_RISK: {GetPath(mr.transform)} closestDist={d:F1}m farDist={dFar:F1}m (FarClip=350m)");
                }
            }
            if (maxCornerDist > maxDistToAny) { maxDistToAny = maxCornerDist; farthestObj = GetPath(mr.transform); }

            // Check Mesh local bounds vs actual vertices (when readable)
            if (m.isReadable && m.vertexCount > 0)
            {
                var verts = m.vertices;
                Vector3 vmin = verts[0], vmax = verts[0];
                for (int i = 1; i < verts.Length; i++)
                {
                    vmin = Vector3.Min(vmin, verts[i]);
                    vmax = Vector3.Max(vmax, verts[i]);
                }
                Bounds mb = m.bounds;
                float minErr = (mb.min - vmin).magnitude;
                float maxErr = (mb.max - vmax).magnitude;
                if (minErr > 0.05f || maxErr > 0.05f)
                {
                    boundsAnomalies++;
                    sb.AppendLine($"  CORRUPT_BOUNDS: {GetPath(mr.transform)} mesh={m.name} | meshBounds=[{V3(mb.min)}..{V3(mb.max)}] actualVerts=[{V3(vmin)}..{V3(vmax)}]");
                }
            }

            // Check Unity 6.5 MeshLOD submesh index counts
            if (m.lodCount > 1)
            {
                int lod0 = 0, lodLast = 0;
                for (int s = 0; s < m.subMeshCount; s++)
                {
                    lod0 += (int)(m.GetIndexCount(s) / 3);
                    var desc = m.GetLod(s, m.lodCount - 1);
                    lodLast += (int)(desc.indexCount / 3);
                }
                if (lodLast == 0 || (lod0 > 100 && lodLast < 6))
                {
                    meshLodEmptyOrDegenerate++;
                    sb.AppendLine($"  DEGENERATE_MESHLOD: {GetPath(mr.transform)} mesh={m.name} lodCount={m.lodCount} lod0Tris={lod0} lastLodTris={lodLast}");
                }
            }
        }
        sb.AppendLine($"Max far-extent distance across arena: {maxDistToAny:F1}m ({farthestObj}) | farClipRisks={farClipViolations} | corruptReadableBounds={boundsAnomalies} | negScales={negativeScaleCount} | degenerateMeshLods={meshLodEmptyOrDegenerate}");

        // Check SkinnedMeshRenderers too!
        var smrs = UnityEngine.Object.FindObjectsByType<SkinnedMeshRenderer>(FindObjectsInactive.Exclude);
        sb.AppendLine($"Active SkinnedMeshRenderers: {smrs.Length}");
        foreach (var smr in smrs)
            sb.AppendLine($"  SMR {GetPath(smr.transform)}: updateWhenOffscreen={smr.updateWhenOffscreen} localBounds={V3(smr.localBounds.size)} worldBounds={V3(smr.bounds.size)}");

        // 3D. LIVE DIFFERENTIAL RENDERING TEST: UMBRA OFF vs UMBRA ON & LAYER CULL OFF vs ON!
        // Uses a HideFlags.HideAndDontSave camera + 192x108 RenderTexture -> ZERO scene mutation!
        sb.AppendLine("\n=== 3D. LIVE DIFFERENTIAL RENDER TEST (12 STANDPOINTS x 8 YAW = 96 VIEWS: UMBRA & LAYER CULL) ===");
        var standpoints = new (string name, Vector3 pos)[]
        {
            ("01_AttackerSpawn",    new Vector3(  0.0f, 1.55f, -31.0f)),
            ("02_SangangDaan",      new Vector3( -1.0f, 1.55f, -18.0f)),
            ("03_CalleEscolta",     new Vector3(-25.0f, 1.55f,  -8.0f)),
            ("04_ASitePlaza",       new Vector3(-22.0f, 1.91f,  15.5f)),
            ("05_AAzoteaHigh",      new Vector3(-11.5f, 5.35f,  17.5f)),
            ("06_MidArcade",        new Vector3( -1.0f, 1.55f,   4.0f)),
            ("07_MidFootbridge",    new Vector3(  0.0f, 5.35f,  15.0f)),
            ("08_BAvenida",         new Vector3( 22.0f, 1.55f, -10.0f)),
            ("09_BSiteCarriedo",    new Vector3( 23.0f, 1.91f,  14.0f)),
            ("10_BConcourseHigh",   new Vector3( 11.5f, 5.35f,  17.5f)),
            ("11_QuiapoUnderpass",  new Vector3( 34.3f, -0.25f, 15.8f)),
            ("12_DefenderSpawn",    new Vector3(  0.0f, 1.55f,  32.0f)),
        };

        RunDifferentialRenderSweep(sb, standpoints, activeRecs);

        return sb.ToString();
    }

    private static void RunDifferentialRenderSweep(StringBuilder sb, (string name, Vector3 pos)[] standpoints, List<RendererRecord> activeRecs)
    {
        const int W = 192;
        const int H = 108;
        GameObject camGo = null;
        RenderTexture rtBase = null, rtUmbra = null, rtLayer = null;
        Texture2D texBase = null, texUmbra = null, texLayer = null;

        try
        {
            camGo = new GameObject("__AuditV5_TmpCam") { hideFlags = HideFlags.HideAndDontSave };
            var cam = camGo.AddComponent<Camera>();
            cam.enabled = false;
            cam.fieldOfView = 56f;
            cam.nearClipPlane = 0.18f;
            cam.farClipPlane = 350f;
            cam.allowMSAA = false;
            cam.allowHDR = false;

            Camera mainCam = Camera.main;
            if (mainCam != null)
            {
                cam.clearFlags = mainCam.clearFlags;
                cam.backgroundColor = mainCam.backgroundColor;
                cam.cullingMask = mainCam.cullingMask;
            }

            float[] zeroCull = new float[32];
            float[] liveCull = new float[32];
            int lSmall = LayerMask.NameToLayer("SmallProps");
            int lDecal = LayerMask.NameToLayer("Decals");
            int lFol = LayerMask.NameToLayer("Foliage");
            if (lSmall >= 0) liveCull[lSmall] = 35f;
            if (lDecal >= 0) liveCull[lDecal] = 35f;
            if (lFol >= 0) liveCull[lFol] = 65f;

            rtBase = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { hideFlags = HideFlags.HideAndDontSave };
            rtUmbra = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { hideFlags = HideFlags.HideAndDontSave };
            rtLayer = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { hideFlags = HideFlags.HideAndDontSave };
            texBase = new Texture2D(W, H, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };
            texUmbra = new Texture2D(W, H, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };
            texLayer = new Texture2D(W, H, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };

            var umbraFailures = new List<(string sp, float yaw, float diffPct, int diffPixels, Vector2 centerUV, string suspectedObjs, Color32[] basePx, Color32[] umbraPx)>();
            var layerFailures = new List<(string sp, float yaw, float diffPct, int diffPixels, Vector2 centerUV, string suspectedObjs)>();

            float[] yaws = { 0f, 45f, 90f, 135f, 180f, 225f, 270f, 315f };

            foreach (var sp in standpoints)
            {
                foreach (float yaw in yaws)
                {
                    camGo.transform.position = sp.pos;
                    camGo.transform.rotation = Quaternion.Euler(2f, yaw, 0f);

                    // 1. Baseline: Umbra OFF, LayerCull OFF
                    cam.useOcclusionCulling = false;
                    cam.layerCullDistances = zeroCull;
                    cam.layerCullSpherical = true;
                    RenderToTex(cam, rtBase, texBase);
                    Color32[] pxBase = texBase.GetPixels32();

                    // 2. Umbra ON, LayerCull OFF
                    cam.useOcclusionCulling = true;
                    cam.layerCullDistances = zeroCull;
                    RenderToTex(cam, rtUmbra, texUmbra);
                    Color32[] pxUmbra = texUmbra.GetPixels32();

                    // 3. Umbra OFF, LayerCull ON
                    cam.useOcclusionCulling = false;
                    cam.layerCullDistances = liveCull;
                    RenderToTex(cam, rtLayer, texLayer);
                    Color32[] pxLayer = texLayer.GetPixels32();

                    var (uDiffPx, uCenter) = DiffImages(pxBase, pxUmbra, W, H, 12);
                    float uPct = 100f * uDiffPx / (W * H);
                    if (uPct >= 0.08f)
                    {
                        string suspects = FindObjectsAlongScreenRay(cam, uCenter, activeRecs);
                        umbraFailures.Add((sp.name, yaw, uPct, uDiffPx, uCenter, suspects, pxBase, pxUmbra));
                    }

                    var (lDiffPx, lCenter) = DiffImages(pxBase, pxLayer, W, H, 12);
                    float lPct = 100f * lDiffPx / (W * H);
                    if (lPct >= 0.08f)
                    {
                        string suspects = FindObjectsAlongScreenRay(cam, lCenter, activeRecs);
                        layerFailures.Add((sp.name, yaw, lPct, lDiffPx, lCenter, suspects));
                    }
                }
            }

            sb.AppendLine($"UMBRA FALSE-CULL VIEWS (>=0.08% screen diff): {umbraFailures.Count} / {standpoints.Length * yaws.Length} views!");
            foreach (var f in umbraFailures.OrderByDescending(x => x.diffPct))
            {
                sb.AppendLine($"  UMBRA_CULLED [{f.sp} yaw={f.yaw,3:F0}]: {f.diffPct,5:F2}% screen ({f.diffPixels} px) @ UV=({f.centerUV.x:F2},{f.centerUV.y:F2}) | rayHits: {f.suspectedObjs}");
            }

            sb.AppendLine($"\nLAYER-CULL (35m/65m) POP-OUT VIEWS (>=0.08% screen diff): {layerFailures.Count} / {standpoints.Length * yaws.Length} views!");
            foreach (var f in layerFailures.OrderByDescending(x => x.diffPct))
            {
                sb.AppendLine($"  LAYER_CULLED [{f.sp} yaw={f.yaw,3:F0}]: {f.diffPct,5:F2}% screen ({f.diffPixels} px) @ UV=({f.centerUV.x:F2},{f.centerUV.y:F2}) | rayHits: {f.suspectedObjs}");
            }

            // Save side-by-side PNGs (Base | UmbraON | Diff) for the top 8 worst Umbra failures!
            int saved = 0;
            foreach (var f in umbraFailures.OrderByDescending(x => x.diffPct).Take(8))
            {
                SaveTripleComparePng(Path.Combine(OutDir, $"umbra_fail_{saved}_{f.sp}_yaw{f.yaw:F0}.png"), f.basePx, f.umbraPx, W, H);
                saved++;
            }
            sb.AppendLine($"Saved {saved} Umbra side-by-side comparison PNGs to {OutDir}.");
        }
        finally
        {
            RenderTexture.active = null;
            if (texBase != null) UnityEngine.Object.DestroyImmediate(texBase);
            if (texUmbra != null) UnityEngine.Object.DestroyImmediate(texUmbra);
            if (texLayer != null) UnityEngine.Object.DestroyImmediate(texLayer);
            if (rtBase != null) { rtBase.Release(); UnityEngine.Object.DestroyImmediate(rtBase); }
            if (rtUmbra != null) { rtUmbra.Release(); UnityEngine.Object.DestroyImmediate(rtUmbra); }
            if (rtLayer != null) { rtLayer.Release(); UnityEngine.Object.DestroyImmediate(rtLayer); }
            if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
        }
    }

    private static void RenderToTex(Camera cam, RenderTexture rt, Texture2D dst)
    {
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        dst.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
        dst.Apply();
        cam.targetTexture = null;
        RenderTexture.active = null;
    }

    private static (int count, Vector2 centerUV) DiffImages(Color32[] a, Color32[] b, int w, int h, int thresh)
    {
        int cnt = 0;
        double sx = 0, sy = 0;
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                int i = y * w + x;
                int dr = Mathf.Abs(a[i].r - b[i].r);
                int dg = Mathf.Abs(a[i].g - b[i].g);
                int db = Mathf.Abs(a[i].b - b[i].b);
                if (dr + dg + db > thresh * 3)
                {
                    cnt++;
                    sx += (x + 0.5) / w;
                    sy += (y + 0.5) / h;
                }
            }
        }
        Vector2 uv = cnt > 0 ? new Vector2((float)(sx / cnt), (float)(sy / cnt)) : new Vector2(0.5f, 0.5f);
        return (cnt, uv);
    }

    private static string FindObjectsAlongScreenRay(Camera cam, Vector2 uv, List<RendererRecord> activeRecs)
    {
        Ray ray = cam.ViewportPointToRay(new Vector3(uv.x, uv.y, 0f));
        var hits = new List<(float dist, string name)>();
        foreach (var r in activeRecs)
        {
            if (r.WorldBounds.IntersectRay(ray, out float d) && d >= 0f && d <= 350f)
                hits.Add((d, $"{r.Name}({d:F1}m,{r.LayerName})"));
        }
        return string.Join(", ", hits.OrderBy(h => h.dist).Take(6).Select(h => h.name));
    }

    private static void SaveTripleComparePng(string path, Color32[] basePx, Color32[] testPx, int w, int h)
    {
        var outTex = new Texture2D(w * 3, h, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };
        var dst = new Color32[w * 3 * h];
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                int si = y * w + x;
                dst[y * w * 3 + x] = basePx[si];
                dst[y * w * 3 + w + x] = testPx[si];
                int d = (Mathf.Abs(basePx[si].r - testPx[si].r) + Mathf.Abs(basePx[si].g - testPx[si].g) + Mathf.Abs(basePx[si].b - testPx[si].b)) / 3;
                byte mag = (byte)Mathf.Clamp(d * 4, 0, 255);
                dst[y * w * 3 + w * 2 + x] = d > 12 ? new Color32(255, 40, 220, 255) : new Color32(mag, mag, mag, 255);
            }
        }
        outTex.SetPixels32(dst);
        outTex.Apply();
        File.WriteAllBytes(path, outTex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(outTex);
    }

    // =========================================================================
    // HELPERS
    // =========================================================================
    private static List<Vector3> SampleBoundsShell(Bounds b, float inset)
    {
        Vector3 min = b.min + Vector3.one * Mathf.Min(inset, Mathf.Min(b.extents.x, Mathf.Min(b.extents.y, b.extents.z)) * 0.4f);
        Vector3 max = b.max - Vector3.one * Mathf.Min(inset, Mathf.Min(b.extents.x, Mathf.Min(b.extents.y, b.extents.z)) * 0.4f);
        Vector3 c = b.center;
        return new List<Vector3>(14)
        {
            new Vector3(min.x, c.y, c.z), new Vector3(max.x, c.y, c.z),
            new Vector3(c.x, min.y, c.z), new Vector3(c.x, max.y, c.z),
            new Vector3(c.x, c.y, min.z), new Vector3(c.x, c.y, max.z),
            new Vector3(min.x, min.y, min.z), new Vector3(max.x, min.y, min.z),
            new Vector3(min.x, max.y, min.z), new Vector3(max.x, max.y, min.z),
            new Vector3(min.x, min.y, max.z), new Vector3(max.x, min.y, max.z),
            new Vector3(min.x, max.y, max.z), new Vector3(max.x, max.y, max.z),
        };
    }

    private static Bounds TransformBounds(Bounds local, Matrix4x4 m)
    {
        Vector3 c = m.MultiplyPoint3x4(local.center);
        Vector3 e = local.extents;
        Vector3 ax = m.MultiplyVector(new Vector3(e.x, 0, 0));
        Vector3 ay = m.MultiplyVector(new Vector3(0, e.y, 0));
        Vector3 az = m.MultiplyVector(new Vector3(0, 0, e.z));
        Vector3 we = new Vector3(
            Mathf.Abs(ax.x) + Mathf.Abs(ay.x) + Mathf.Abs(az.x),
            Mathf.Abs(ax.y) + Mathf.Abs(ay.y) + Mathf.Abs(az.y),
            Mathf.Abs(ax.z) + Mathf.Abs(ay.z) + Mathf.Abs(az.z));
        return new Bounds(c, we * 2f);
    }

    private static Bounds IntersectBounds(Bounds a, Bounds b)
    {
        Vector3 min = Vector3.Max(a.min, b.min);
        Vector3 max = Vector3.Min(a.max, b.max);
        if (max.x <= min.x || max.y <= min.y || max.z <= min.z) return new Bounds(Vector3.zero, Vector3.zero);
        return new Bounds((min + max) * 0.5f, max - min);
    }

    private static string GetPath(Transform t)
    {
        var sb = new StringBuilder(t.name);
        while (t.parent != null) { t = t.parent; sb.Insert(0, t.name + "/"); }
        return sb.ToString();
    }

    private static string ExtractGroup(string path)
    {
        string[] parts = path.Split('/');
        if (parts.Length >= 2) return parts[1];
        return parts[0];
    }

    private static string MaskToNames(int mask)
    {
        var names = new List<string>();
        for (int i = 0; i < 32; i++)
            if ((mask & (1 << i)) != 0)
            {
                string n = LayerMask.LayerToName(i);
                names.Add(string.IsNullOrEmpty(n) ? $"L{i}" : $"{n}({i})");
            }
        return string.Join(", ", names);
    }

    private static string V3(Vector3 v) => $"({v.x:F2}, {v.y:F2}, {v.z:F2})";
}
