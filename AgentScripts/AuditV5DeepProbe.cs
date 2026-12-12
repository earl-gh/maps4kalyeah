// Read-only V5 Deep-Dive Forensic Probe (Phase 1B):
//  1. Exhaustive Umbra Occlusion Culling stress test across 50+ playable + wall-hug + OTS camera + creative-boundary viewpoints!
//  2. Exact per-UmbraProxy audit: which UmbraProxy boxes block open V4 creative boundaries / sit on top of playable/camera space!
//  3. Complete OcclusionArea, StaticOcclusionCulling, Camera, MeshLOD (LOD0/1/2 tri counts), and LayerCull long-sightline audit!
//  4. Targeted placement deep-dives: Shot8 Planter struts, Shot10 Floating AC/Scaffolding/Canopy/CHB/Pole, LRT Pier-vs-Viaduct alignment,
//     ALL Wall Signs, ALL ACs, ALL Downspouts, ALL Lamps, ALL Planters, ALL Bridges, ALL Roofs!
// STRICTLY READ-ONLY: zero scene dirtying!

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Branch.Gameplay;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class AuditV5DeepProbe
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\audit_v5_raw";

    public static string Run()
    {
        Directory.CreateDirectory(OutDir);
        Scene scene = SceneManager.GetActiveScene();
        bool wasDirty = scene.isDirty;

        var sbSummary = new StringBuilder();
        sbSummary.AppendLine($"=== V5 DEEP PROBE (isDirtyBefore={wasDirty}) ===");

        // 1. Deep Umbra & Culling Investigation
        string cullingDeep = RunDeepCullingAudit();
        File.WriteAllText(Path.Combine(OutDir, "05_deep_culling_and_umbra.txt"), cullingDeep);

        // 2. Deep Placement Investigation (Shot8 Planter, Shot10 Props, LRT Alignment, All Props/Signs/Roofs/Skyline)
        string placementDeep = RunDeepPlacementAudit();
        File.WriteAllText(Path.Combine(OutDir, "06_deep_placement_anomalies.txt"), placementDeep);

        // 3. Detailed Visual-vs-Collider Overhang Breakdown by Category (for Audit 2 fix specs)
        string camColDeep = RunDeepCameraColliderAudit();
        File.WriteAllText(Path.Combine(OutDir, "07_deep_camera_colliders.txt"), camColDeep);

        bool isDirtyAfter = scene.isDirty;
        sbSummary.AppendLine($"isDirtyAfter={isDirtyAfter} (dirtyChanged={isDirtyAfter != wasDirty})");
        return sbSummary.ToString();
    }

    // =========================================================================
    // 1. DEEP CULLING & UMBRA AUDIT
    // =========================================================================
    private static string RunDeepCullingAudit()
    {
        var sb = new StringBuilder();

        // A. Check OcclusionAreas & OcclusionPortals
        var occAreas = UnityEngine.Object.FindObjectsByType<OcclusionArea>(FindObjectsInactive.Include);
        var occPortals = UnityEngine.Object.FindObjectsByType<OcclusionPortal>(FindObjectsInactive.Include);
        sb.AppendLine($"=== 5A. OCCLUSION AREAS & PORTALS ===");
        sb.AppendLine($"OcclusionAreas in scene: {occAreas.Length} | OcclusionPortals: {occPortals.Length}");
        foreach (var oa in occAreas)
            sb.AppendLine($"  OcclusionArea {GetPath(oa.transform)}: center={V3(oa.center)} size={V3(oa.size)}");

        // B. Check ALL active MeshRenderers: MeshLOD LOD0/LOD1/LOD2 counts, bounds anomalies, transform-vs-bounds offset, culling masks
        sb.AppendLine("\n=== 5B. UNITY 6.5 MESHLOD (LOD0/1/2) & BOUNDS AUDIT ===");
        var activeMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude)
            .Where(m => m.enabled && m.gameObject.activeInHierarchy && m.shadowCastingMode != ShadowCastingMode.ShadowsOnly).ToList();

        int multiLodCount = 0;
        int nonReadableCount = 0;
        int hugeBoundsOffsetCount = 0;
        var lodStats = new List<string>();
        var seenMeshes = new HashSet<Mesh>();

        foreach (var mr in activeMrs)
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh m = mf.sharedMesh;
            if (!m.isReadable) nonReadableCount++;

            // Check distance between transform.position and world bounds center (excluding batched 0,0,0 chunks)
            if (!mr.name.StartsWith("CellBatch_") && !mr.name.StartsWith("SpatialBotany_") && !mr.name.StartsWith("Merged_") && !mr.name.Contains("Vista") && !mr.name.Contains("Floor_") && !mr.name.Contains("Water"))
            {
                float pivotOffset = Vector3.Distance(mr.transform.position, mr.bounds.center);
                if (pivotOffset > mr.bounds.extents.magnitude + 2.0f)
                {
                    hugeBoundsOffsetCount++;
                    sb.AppendLine($"  HUGE_PIVOT_OFFSET: {GetPath(mr.transform)} pos={V3(mr.transform.position)} boundsCenter={V3(mr.bounds.center)} offset={pivotOffset:F2}m");
                }
            }

            if (m.lodCount > 1 && seenMeshes.Add(m))
            {
                multiLodCount++;
                var counts = new List<int>();
                for (int l = 0; l < m.lodCount; l++)
                {
                    int t = 0;
                    for (int s = 0; s < m.subMeshCount; s++)
                        t += (int)(m.GetLod(s, l).indexCount / 3);
                    counts.Add(t);
                }
                float dropRatio = counts[0] > 0 ? (float)counts[counts.Count - 1] / counts[0] : 1f;
                if (dropRatio < 0.20f || counts[counts.Count - 1] < 30)
                    lodStats.Add($"  AGGRESSIVE_LOD: {m.name,-45} lods={m.lodCount} tris=[{string.Join(" -> ", counts)}] (last={dropRatio * 100f:F1}%)");
            }
        }
        sb.AppendLine($"Active MRs={activeMrs.Count} | nonReadable={nonReadableCount} | uniqueMultiLodMeshes={multiLodCount} | hugePivotOffsets={hugeBoundsOffsetCount}");
        sb.AppendLine($"Aggressive LOD drops (<20% or <30 tris at last LOD): {lodStats.Count}");
        foreach (var s in lodStats.OrderBy(x => x)) sb.AppendLine(s);

        // C. Check ALL 40 UmbraProxy_* boxes vs Actual Visual Geometry & V4 Open Boundaries!
        sb.AppendLine("\n=== 5C. UMBRA PROXY BOXES vs ACTUAL VISUAL SOLIDITY & CAMERA REACH ===");
        GameObject umbraFolder = GameObject.Find("BRANCH_V3_WorldArt/14_UmbraClosedCores");
        if (umbraFolder != null)
        {
            foreach (Transform ch in umbraFolder.transform)
            {
                var mf = ch.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null) continue;
                Bounds ub = TransformBounds(mf.sharedMesh.bounds, ch.localToWorldMatrix);

                // Count visual meshes overlapping this UmbraProxy
                var overlappingVis = activeMrs.Where(mr =>
                    !mr.name.StartsWith("SM_Vista_") &&
                    !mr.name.Contains("Water") &&
                    !mr.name.StartsWith("SubFloor_") &&
                    !mr.name.StartsWith("Floor_") &&
                    IntersectsBy(mr.bounds, ub, 0.10f)).ToList();

                // Check max visual height overlapping this UmbraProxy
                float maxVisY = overlappingVis.Count > 0 ? overlappingVis.Max(m => m.bounds.max.y) : -99f;
                float minVisY = overlappingVis.Count > 0 ? overlappingVis.Min(m => m.bounds.min.y) : 99f;
                bool hasRecessedCore = overlappingVis.Any(m => m.name.EndsWith("_RecessedCore"));
                bool hasOpenBoundaryArt = overlappingVis.Any(m =>
                    m.name.Contains("CollapsedWall") || m.name.Contains("Balete") ||
                    m.name.Contains("Hoarding") || m.name.Contains("CanalBalustrade") ||
                    m.name.Contains("ParkFence") || m.name.Contains("TransitFence") ||
                    m.name.Contains("SeaWallLoggia") || m.name.Contains("EsteroBridge"));

                string flag = "";
                if (hasOpenBoundaryArt) flag += " [BLOCKS_OPEN_V4_BOUNDARY!!]";
                if (!hasRecessedCore && overlappingVis.Count == 0) flag += " [PHANTOM_EMPTY_OCCLUDER!!]";
                if (ub.max.y > maxVisY + 0.5f) flag += $" [TALLER_THAN_VISUAL(proxyTop={ub.max.y:F2} vs visTop={maxVisY:F2})]";
                if (ch.name.Contains("Estero") || ch.name.Contains("BAvenida_Outer") || ch.name.Contains("ViaductDeck") || ch.name.Contains("Underpass") || ch.name.Contains("Footbridge") || ch.name.Contains("ACloister"))
                    flag += " [HIGH_RISK_ZONE]";

                if (!string.IsNullOrEmpty(flag))
                {
                    sb.AppendLine($"  {ch.name,-48} | ub=[{V3(ub.min)}..{V3(ub.max)}]{flag}");
                    sb.AppendLine($"    visMatches ({overlappingVis.Count}): {string.Join(", ", overlappingVis.Take(6).Select(m => m.name))}");
                }
            }
        }

        // D. EXHAUSTIVE LIVE DIFFERENTIAL UMBRA & LAYER-CULL SWEEP!
        // Include:
        //  (1) Open corridors & long cross-map sightlines (0..75m!)
        //  (2) Creative Boundary sightlines (East Van, NW Balete Arch, West Loggia, North Estero, South ParkFence)
        //  (3) Wall-hug / OTS camera positions (0.20m-0.45m from walls, stairs, doors, corners, under viaduct/footbridge!)
        //  (4) Slightly clipped OTS camera positions (simulating the real Audit 2 clip positions!)
        sb.AppendLine("\n=== 5D. EXHAUSTIVE LIVE UMBRA & LAYER-CULL SWEEP (40 CRITICAL CAMERA POSITIONS x 8 YAW = 320 VIEWS!) ===");
        var probePoints = new (string label, Vector3 pos)[]
        {
            // Long sightlines & elevated overlooks
            ("Long_AttackerSouth_Center",      new Vector3(  0.0f, 1.55f, -35.5f)),
            ("Long_AttackerWest_CalleEscolta", new Vector3(-25.0f, 1.55f, -32.0f)),
            ("Long_AttackerEast_BAvenida",     new Vector3( 23.0f, 1.55f, -32.0f)),
            ("Long_DefenderWest_NorthEdge",    new Vector3(-20.0f, 1.55f,  35.5f)),
            ("Long_DefenderEast_NorthEdge",    new Vector3( 20.0f, 1.55f,  35.5f)),
            ("Long_ASite_SouthLookingN",       new Vector3(-24.0f, 1.91f,   8.0f)),
            ("Long_BSite_SouthLookingN",       new Vector3( 23.0f, 1.91f,   7.5f)),
            ("Elev_AAzotea_WestEdge",          new Vector3(-15.5f, 5.20f,  17.5f)),
            ("Elev_AAzotea_BridgeEntry",       new Vector3( -8.5f, 5.20f,  15.0f)),
            ("Elev_MidFootbridge_Center",      new Vector3(  0.0f, 5.20f,  15.0f)),
            ("Elev_BConcourse_EastEdge",       new Vector3( 15.0f, 5.20f,  17.5f)),
            ("Elev_BConcourse_BridgeEntry",    new Vector3(  8.5f, 5.20f,  15.0f)),

            // Creative Boundary sightlines (East Van, NW Estero Balete Arch, West SeaWall Loggia, South ParkFence)
            ("Bound_BAvenida_LookEastVan",     new Vector3( 25.0f, 1.55f, -11.5f)),
            ("Bound_BAvenida_NearEastWall",    new Vector3( 29.0f, 1.55f, -11.5f)),
            ("Bound_BAvenida_DPWH_Hoarding",   new Vector3( 28.0f, 1.55f,  -6.5f)),
            ("Bound_NW_Estero_BaleteArch",     new Vector3(-25.5f, 1.55f,  33.0f)),
            ("Bound_NW_EsteroBridge_Mid",      new Vector3(-23.6f, 1.91f,  27.4f)),
            ("Bound_NW_EsteroBridge_West",     new Vector3(-27.0f, 1.91f,  27.4f)),
            ("Bound_West_SeaWallLoggia",       new Vector3(-30.5f, 1.55f,   1.5f)),
            ("Bound_West_CloisterInside",      new Vector3(-35.0f, 1.91f,  16.2f)),
            ("Bound_South_ParkFence",          new Vector3(-10.0f, 1.55f, -36.5f)),

            // Tight corridors, chokes, stairs & underpass
            ("Choke_AChoke_Center",            new Vector3(-25.2f, 1.55f,   5.6f)),
            ("Choke_Imprenta_Interior",        new Vector3(-15.5f, 1.55f,   2.5f)),
            ("Choke_Zaguan_Interior",          new Vector3(-13.5f, 1.55f,  -2.4f)),
            ("Choke_BridgeGate_Arch",          new Vector3( -0.6f, 1.55f,  20.0f)),
            ("Choke_Karinderya_Interior",      new Vector3( 10.5f, 1.55f,  -3.5f)),
            ("Choke_BChoke_Entry",             new Vector3( 20.2f, 1.55f,   5.2f)),
            ("Choke_LRTRamp_Gate",             new Vector3( 25.2f, 1.91f,  25.7f)),
            ("Underpass_SouthStair_Mid",       new Vector3( 34.3f, 0.80f,   9.2f)),
            ("Underpass_Trench_South",         new Vector3( 34.3f, -0.30f, 12.5f)),
            ("Underpass_Trench_North",         new Vector3( 34.3f, -0.30f, 19.0f)),
            ("Underpass_NorthStair_Mid",       new Vector3( 34.3f, 0.80f,  22.4f)),

            // OTS Wall-Hug & Slight-Clip positions (0.20m from colliders — EXACTLY where DeadlockCameraRig puts the camera!)
            ("WallHug_BAvenida_East_29p6",     new Vector3( 29.60f, 1.20f, -10.0f)),
            ("WallHug_CalleEscolta_West_31p6", new Vector3(-31.60f, 1.20f,  -8.0f)),
            ("WallHug_ASite_Cloister_37p85",   new Vector3(-37.85f, 1.50f,  18.0f)),
            ("WallHug_MidArcade_UnderBridge",  new Vector3(  0.00f, 1.55f,  15.5f)),
            ("WallHug_UnderLRT_HighCam",       new Vector3( 22.00f, 5.80f,   8.0f)),
            ("WallHug_AzoteaPortal_Clip",      new Vector3( -7.50f, 4.98f,  12.82f)),
            ("WallHug_BConcoursePortal_Clip",  new Vector3(  7.60f, 4.98f,  12.82f)),
            ("WallHug_UnderpassWest_32p3",     new Vector3( 32.30f, -0.50f, 15.8f)),
        };

        RunDeepRenderSweep(sb, probePoints, activeMrs);

        // E. Check what happens to EVERY single merged-source item on SmallProps(35m) / Decals(35m) / Foliage(65m)
        sb.AppendLine("\n=== 5E. COMPLETE INVENTORY OF OBJECTS CULLED AT 35m (SmallProps + Decals) & 65m (Foliage) ===");
        var allMrsInc = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include);
        var smallPropSrcs = allMrsInc.Where(m => m.gameObject.layer == LayerMask.NameToLayer("SmallProps") &&
            (m.enabled || m.gameObject.name.EndsWith("__V3CellMergedSource"))).ToList();
        var groupedSmall = smallPropSrcs.GroupBy(m => CleanBaseName(m.gameObject.name)).OrderByDescending(g => g.Count());
        sb.AppendLine($"SmallProps layer (35m cull) — {smallPropSrcs.Count} source objects grouped by prefab/type:");
        foreach (var g in groupedSmall)
            sb.AppendLine($"  {g.Key,-52}: {g.Count(),3} instances");

        var decalSrcs = allMrsInc.Where(m => m.gameObject.layer == LayerMask.NameToLayer("Decals") &&
            (m.enabled || m.gameObject.name.EndsWith("__V3CellMergedSource"))).ToList();
        sb.AppendLine($"\nDecals layer (35m cull) — {decalSrcs.Count} active/source objects:");
        foreach (var g in decalSrcs.GroupBy(m => CleanBaseName(m.gameObject.name)).OrderByDescending(g => g.Count()))
            sb.AppendLine($"  {g.Key,-52}: {g.Count(),3} instances");

        return sb.ToString();
    }

    private static void RunDeepRenderSweep(StringBuilder sb, (string label, Vector3 pos)[] points, List<MeshRenderer> activeMrs)
    {
        const int W = 192;
        const int H = 108;
        GameObject camGo = null;
        RenderTexture rtBase = null, rtUmbra = null, rtLayer = null;
        Texture2D texBase = null, texUmbra = null, texLayer = null;

        try
        {
            camGo = new GameObject("__AuditV5_DeepCam") { hideFlags = HideFlags.HideAndDontSave };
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

            var umbraFails = new List<(string label, float yaw, float pct, int px, Vector2 uv, string hits, Color32[] b, Color32[] u)>();
            var layerFails = new List<(string label, float yaw, float pct, int px, Vector2 uv, string hits, Color32[] b, Color32[] l)>();
            float[] yaws = { 0f, 45f, 90f, 135f, 180f, 225f, 270f, 315f };

            foreach (var pt in points)
            {
                foreach (float yaw in yaws)
                {
                    camGo.transform.position = pt.pos;
                    camGo.transform.rotation = Quaternion.Euler(2f, yaw, 0f);

                    cam.useOcclusionCulling = false;
                    cam.layerCullDistances = zeroCull;
                    cam.layerCullSpherical = true;
                    RenderToTex(cam, rtBase, texBase);
                    Color32[] pxBase = texBase.GetPixels32();

                    cam.useOcclusionCulling = true;
                    cam.layerCullDistances = zeroCull;
                    RenderToTex(cam, rtUmbra, texUmbra);
                    Color32[] pxUmbra = texUmbra.GetPixels32();

                    cam.useOcclusionCulling = false;
                    cam.layerCullDistances = liveCull;
                    RenderToTex(cam, rtLayer, texLayer);
                    Color32[] pxLayer = texLayer.GetPixels32();

                    var (uPx, uUv) = DiffImages(pxBase, pxUmbra, W, H, 12);
                    float uPct = 100f * uPx / (W * H);
                    if (uPct >= 0.15f)
                        umbraFails.Add((pt.label, yaw, uPct, uPx, uUv, RayHitNames(cam, uUv, activeMrs), pxBase, pxUmbra));

                    var (lPx, lUv) = DiffImages(pxBase, pxLayer, W, H, 12);
                    float lPct = 100f * lPx / (W * H);
                    if (lPct >= 0.10f)
                        layerFails.Add((pt.label, yaw, lPct, lPx, lUv, RayHitNames(cam, lUv, activeMrs), pxBase, pxLayer));
                }
            }

            sb.AppendLine($"DEEP UMBRA FALSE-CULL VIEWS (>=0.15% screen diff): {umbraFails.Count} / {points.Length * yaws.Length} views!");
            foreach (var f in umbraFails.OrderByDescending(x => x.pct).Take(40))
                sb.AppendLine($"  UMBRA [{f.label,-30} yaw={f.yaw,3:F0}]: {f.pct,6:F2}% ({f.px,5} px) UV=({f.uv.x:F2},{f.uv.y:F2}) | {f.hits}");

            sb.AppendLine($"\nDEEP LAYER-CULL (35m/65m) POP-OUT VIEWS (>=0.10% screen diff): {layerFails.Count} / {points.Length * yaws.Length} views!");
            foreach (var f in layerFails.OrderByDescending(x => x.pct).Take(30))
                sb.AppendLine($"  LAYER [{f.label,-30} yaw={f.yaw,3:F0}]: {f.pct,6:F2}% ({f.px,5} px) UV=({f.uv.x:F2},{f.uv.y:F2}) | {f.hits}");

            int idx = 0;
            foreach (var f in umbraFails.OrderByDescending(x => x.pct).Take(6))
            {
                SaveTriplePng(Path.Combine(OutDir, $"deep_umbra_{idx}_{f.label}_yaw{f.yaw:F0}.png"), f.b, f.u, W, H);
                idx++;
            }
            idx = 0;
            foreach (var f in layerFails.OrderByDescending(x => x.pct).Take(4))
            {
                SaveTriplePng(Path.Combine(OutDir, $"deep_layer_{idx}_{f.label}_yaw{f.yaw:F0}.png"), f.b, f.l, W, H);
                idx++;
            }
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

    // =========================================================================
    // 2. DEEP PLACEMENT ANOMALIES
    // =========================================================================
    private static string RunDeepPlacementAudit()
    {
        var sb = new StringBuilder();
        var allMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include)
            .Where(m => (m.enabled && m.gameObject.activeInHierarchy) || m.gameObject.name.EndsWith("__V3CellMergedSource")).ToList();

        // A. Shot 8 Planter mystery (every object within 3m of (-0.20, 0.00, -21.00))
        sb.AppendLine("=== 6A. SHOT 8 SANGANG-DAAN PLANTER & BLACK STRUTS MYSTERY (3m radius of (-0.20, 0, -21.00)) ===");
        Vector3 planterCenter = new Vector3(-0.20f, 0.40f, -21.00f);
        foreach (var mr in allMrs)
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds wb = mr.enabled ? mr.bounds : TransformBounds(mf.sharedMesh.bounds, mr.transform.localToWorldMatrix);
            if (wb.size.magnitude > 25f) continue;
            Vector3 cp = wb.ClosestPoint(planterCenter);
            if (Vector3.Distance(cp, planterCenter) < 3.0f)
            {
                sb.AppendLine($"  {(mr.enabled ? "[ACTIVE]" : "[MERGED]")} {GetPath(mr.transform)} | pos={V3(mr.transform.position)} rot={V3(mr.transform.eulerAngles)} | min={V3(wb.min)} max={V3(wb.max)} | mesh={mf.sharedMesh.name} readable={mf.sharedMesh.isReadable}");
                // If planter mesh is readable, dump lowest 15 vertices to see if struts are part of the planter mesh!
                if (mr.name.Contains("Planter") && mf.sharedMesh.isReadable)
                {
                    var verts = mf.sharedMesh.vertices.Select(v => mr.transform.TransformPoint(v)).OrderBy(v => v.y).Take(20).ToList();
                    sb.AppendLine($"    Planter lowest 10 verts: {string.Join(", ", verts.Take(10).Select(V3))}");
                }
            }
        }
        // Also check ALL Transforms (even without MeshRenderer!) within 2m of planterCenter
        foreach (var t in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include))
        {
            if (Vector3.Distance(t.position, planterCenter) < 2.5f)
                sb.AppendLine($"  [TRANSFORM] {GetPath(t)} pos={V3(t.position)} scale={V3(t.lossyScale)} active={t.gameObject.activeInHierarchy}");
        }

        // B. LRT-1 Viaduct vs Hammerhead Piers vs Carriedo Canopy vs LRT-1 Train Alignment!
        sb.AppendLine("\n=== 6B. LRT-1 VIADUCT, PIERS, CANOPY, STATION HEADER & TRAIN ALIGNMENT ===");
        foreach (var mr in allMrs.Where(m => m.name.IndexOf("LRT", StringComparison.OrdinalIgnoreCase) >= 0 || m.name.IndexOf("Carriedo", StringComparison.OrdinalIgnoreCase) >= 0 || m.name.IndexOf("Viaduct", StringComparison.OrdinalIgnoreCase) >= 0 || m.name.IndexOf("Train", StringComparison.OrdinalIgnoreCase) >= 0).OrderBy(m => m.name))
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds wb = mr.enabled ? mr.bounds : TransformBounds(mf.sharedMesh.bounds, mr.transform.localToWorldMatrix);
            sb.AppendLine($"  {(mr.enabled ? "[ACTIVE]" : "[MERGED]")} {GetPath(mr.transform)}");
            sb.AppendLine($"    pos={V3(mr.transform.position)} | center={V3(wb.center)} | min={V3(wb.min)} max={V3(wb.max)} | size={V3(wb.size)}");
        }

        // C. ALL MicroProps (ACs, Scaffolding, Canopies, Downspouts, WaterTanks, Antennas, CHB Stacks, Tires, Drums, Lamps, Poles, Bollards, Banners)
        sb.AppendLine("\n=== 6C. ALL MICRO-PROPS & SIGNAGE EXACT PLACEMENT AUDIT ===");
        int solidMask = DeadlockCameraRig.BuildCameraCollisionMask();
        foreach (var mr in allMrs.Where(m => GetPath(m.transform).Contains("10_ManilaMicroProps") || GetPath(m.transform).Contains("11_Signage_3D_V3")).OrderBy(m => GetPath(m.transform)))
        {
            if (mr.name.Contains("Cable")) continue;
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds wb = mr.enabled ? mr.bounds : TransformBounds(mf.sharedMesh.bounds, mr.transform.localToWorldMatrix);

            // Raycast down from center and 4 sides horizontally
            bool downHit = Physics.Raycast(new Vector3(wb.center.x, wb.min.y + 0.15f, wb.center.z), Vector3.down, out RaycastHit dh, 20f, solidMask, QueryTriggerInteraction.Ignore);
            float downGap = downHit ? (wb.min.y - dh.point.y) : 99f;

            // Check horizontal touch in 4 cardinal directions from wb.center
            float minSideGap = 99f;
            string sideHitName = "NONE";
            Vector3[] dirs = { Vector3.right, Vector3.left, Vector3.forward, Vector3.back };
            float[] halfExts = { wb.extents.x, wb.extents.x, wb.extents.z, wb.extents.z };
            for (int d = 0; d < 4; d++)
            {
                if (Physics.Raycast(wb.center, dirs[d], out RaycastHit sh, halfExts[d] + 3.0f, solidMask, QueryTriggerInteraction.Ignore))
                {
                    float g = sh.distance - halfExts[d];
                    if (g < minSideGap) { minSideGap = g; sideHitName = sh.collider.name; }
                }
            }

            // Also check distance to closest visual building mesh!
            bool suspicious = (downGap > 0.04f && minSideGap > 0.15f) || downGap < -0.20f || minSideGap < -0.15f ||
                mr.name.Contains("Scaffolding") || mr.name.Contains("WindowAC") || mr.name.Contains("Trapal") ||
                mr.name.Contains("Downspout") || mr.name.Contains("CHB") || mr.name.Contains("Banner") || mr.name.Contains("Sign_");

            if (suspicious)
            {
                sb.AppendLine($"  {(mr.enabled ? "[ACTIVE]" : "[MERGED]")} {mr.name,-52} | min={V3(wb.min)} max={V3(wb.max)}");
                sb.AppendLine($"    downGap={downGap:F3}m (hit={(downHit ? dh.collider.name : "NONE")}) | sideGap={minSideGap:F3}m (hit={sideHitName})");
            }
        }

        // D. Check ALL Shot 10 region objects (East B-Avenida X in [26..38], Z in [-22..2])
        sb.AppendLine("\n=== 6D. SHOT 10 EAST B-AVENIDA REGION (X=[26..38], Z=[-22..2]) ===");
        foreach (var mr in allMrs.Where(m => !m.name.StartsWith("CellBatch_") && !m.name.StartsWith("SpatialBotany_") && !m.name.Contains("Vista")))
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds wb = mr.enabled ? mr.bounds : TransformBounds(mf.sharedMesh.bounds, mr.transform.localToWorldMatrix);
            if (wb.size.magnitude > 25f) continue;
            if (wb.max.x >= 26f && wb.min.x <= 38f && wb.max.z >= -22f && wb.min.z <= 2f)
                sb.AppendLine($"  {(mr.enabled ? "[ACTIVE]" : "[MERGED]")} {GetPath(mr.transform)} | min={V3(wb.min)} max={V3(wb.max)}");
        }

        // E. Check ALL Rooftops (02_HippedTejaRoofs_1896 & FlatTarRoof) for gaps or overhangs
        sb.AppendLine("\n=== 6E. ROOF GROUNDING & GAP CHECK ===");
        foreach (var mr in allMrs.Where(m => GetPath(m.transform).Contains("02_HippedTejaRoofs") || m.name.Contains("FlatTarRoof")))
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Bounds wb = mr.enabled ? mr.bounds : TransformBounds(mf.sharedMesh.bounds, mr.transform.localToWorldMatrix);
            bool hit = Physics.Raycast(new Vector3(wb.center.x, wb.min.y + 0.5f, wb.center.z), Vector3.down, out RaycastHit h, 15f, solidMask, QueryTriggerInteraction.Ignore);
            float g = hit ? (wb.min.y - h.point.y) : 99f;
            if (Mathf.Abs(g) > 0.40f)
                sb.AppendLine($"  ROOF_GAP: {(mr.enabled ? "[ACTIVE]" : "[MERGED]")} {mr.name} | minY={wb.min.y:F2} hitY={(hit ? h.point.y.ToString("F2") : "NONE")} ({(hit ? h.collider.name : "NONE")}) gap={g:F2}m | xz=[{wb.min.x:F1}..{wb.max.x:F1}, {wb.min.z:F1}..{wb.max.z:F1}]");
        }

        // F. Check Pier_Estero_CentralVestibule & ALL Geo_Buildings without visual match!
        sb.AppendLine("\n=== 6F. GEO_BUILDINGS & GEO_COVERS vs VISUAL ART MISMATCHES ===");
        GameObject geoB = GameObject.Find("BRANCH_V2_World/Geo_Buildings");
        if (geoB != null)
        {
            foreach (Transform ch in geoB.transform)
            {
                if (!ch.gameObject.activeInHierarchy) continue;
                var c = ch.GetComponent<Collider>();
                if (c == null || !c.enabled) continue;
                var cb = c.bounds;
                var visNear = allMrs.Where(m => m.enabled && !m.name.StartsWith("SM_Vista_") && !m.name.Contains("Water") && !GetPath(m.transform).StartsWith("BRANCH_V2_World/") && IntersectsBy(m.bounds, cb, 0.05f)).ToList();
                var selfMr = ch.GetComponent<MeshRenderer>();
                bool selfVis = selfMr != null && selfMr.enabled;
                if (visNear.Count == 0 && !selfVis)
                    sb.AppendLine($"  INVISIBLE_COLLIDER_NO_VISUAL: {ch.name} | min={V3(cb.min)} max={V3(cb.max)}");
                else if (ch.name.Contains("Estero") || ch.name.Contains("NW_Estero") || ch.name.Contains("BAvenida_Outer") || ch.name.Contains("CalleEscolta_Outer") || ch.name.Contains("Backwall"))
                    sb.AppendLine($"  BOUNDARY_COLLIDER: {ch.name} | selfVis={selfVis} | min={V3(cb.min)} max={V3(cb.max)} | overlappingVis={visNear.Count} ({string.Join(", ", visNear.Take(4).Select(m => m.name))})");
            }
        }

        // G. Check ALL Botany individual placements by inspecting SpatialBotany bounds & checking where trees overlap covers/crates/walls!
        sb.AppendLine("\n=== 6G. BOTANY vs COVERS / BUILDINGS OVERLAP ===");
        var covers = allMrs.Where(m => m.enabled && GetPath(m.transform).Contains("08_TacticalCovers")).ToList();
        var botany = allMrs.Where(m => m.enabled && m.name.StartsWith("SpatialBotany_")).ToList();
        foreach (var cv in covers)
        {
            foreach (var bt in botany)
            {
                if (IntersectsBy(cv.bounds, bt.bounds, 0.05f))
                    sb.AppendLine($"  BOTANY_NEAR_COVER: {bt.name} overlaps {cv.name} | cover=[{V3(cv.bounds.min)}..{V3(cv.bounds.max)}]");
            }
        }

        return sb.ToString();
    }

    // =========================================================================
    // 3. DEEP CAMERA COLLIDER COVERAGE AUDIT
    // =========================================================================
    private static string RunDeepCameraColliderAudit()
    {
        var sb = new StringBuilder();
        sb.AppendLine("=== 7A. PLAYABLE WALLS/BOUNDARIES/SOFFITS/COVERS CAMERA COLLIDER GAP SUMMARY ===");

        // Specifically audit EVERY V4 creative boundary module & hero structure!
        int camMask = DeadlockCameraRig.BuildCameraCollisionMask();
        var camCols = UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Exclude)
            .Where(c => c.enabled && !c.isTrigger && ((camMask & (1 << c.gameObject.layer)) != 0)).ToList();

        // Check Live serialized CinemachineThirdPersonFollow CollisionFilter vs BuildCameraCollisionMask!
        var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        if (rig != null && rig.thirdPersonFollow != null)
        {
            int liveMask = rig.thirdPersonFollow.AvoidObstacles.CollisionFilter.value;
            int codeMask = DeadlockCameraRig.BuildCameraCollisionMask().value;
            sb.AppendLine($"CRITICAL LAYER MASK CHECK:");
            sb.AppendLine($"  Serialized CM_DeadlockTPS AvoidObstacles.CollisionFilter = 0x{liveMask:X8} (PlayerClip included? {((liveMask & (1 << 16)) != 0)})");
            sb.AppendLine($"  DeadlockCameraRig.BuildCameraCollisionMask()             = 0x{codeMask:X8} (PlayerClip included? {((codeMask & (1 << 16)) != 0)})");
        }

        // Check EVERY Geo_CameraCollisionProxies vs Geo_Buildings!
        GameObject camProx = GameObject.Find("BRANCH_V2_World/Geo_CameraCollisionProxies");
        GameObject geoB = GameObject.Find("BRANCH_V2_World/Geo_Buildings");
        sb.AppendLine($"\nGeo_CameraCollisionProxies count: {(camProx != null ? camProx.transform.childCount : 0)} vs Geo_Buildings count: {(geoB != null ? geoB.transform.childCount : 0)}");

        // Check EVERY visual facade facing playable space: how far does the visual facade protrude PAST the collider face into the corridor?
        var activeMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude)
            .Where(m => m.enabled && m.gameObject.activeInHierarchy && m.shadowCastingMode != ShadowCastingMode.ShadowsOnly).ToList();

        string[] criticalPrefixes = {
            "SM_1896_BahayNaBato", "SM_2026_Shopfront", "SM_1896_CanalBalustrade", "SM_1896_CollapsedWall",
            "SM_1896_SeaWallLoggia", "SM_1896_RecessedRehasAlcove", "SM_1896_AngledPlazaWall",
            "SM_2026_BarangayOutpost", "SM_2026_DPWH_RoadworkHoarding", "SM_2026_LRT_TransitFence",
            "SM_1896_Azotea_", "SM_1896_Cloister_", "SM_1896_Zaguan_", "SM_1896_EsteroBridge",
            "SM_2026_MidFootbridge", "SM_2026_QuiapoUnderpass", "SM_2026_LRT1_HammerheadPier",
            "SM_Landmark_BaroqueFountain", "SM_Hero_", "SM_Cover_"
        };

        var byPrefab = new Dictionary<string, (int count, float maxOverhang, float avgOverhang, string worstPos)>();
        foreach (var mr in activeMrs)
        {
            string match = criticalPrefixes.FirstOrDefault(p => mr.name.StartsWith(p, StringComparison.OrdinalIgnoreCase));
            if (match == null) continue;
            Bounds b = mr.bounds;
            // Measure face protrusion at eye/camera height (Y = clamp to [b.min.y+0.3, min(b.max.y-0.2, 4.5)])
            float yTest = Mathf.Clamp(b.center.y, b.min.y + 0.3f, Mathf.Min(b.max.y - 0.1f, 3.8f));
            Vector3[] facePts =
            {
                new Vector3(b.min.x + 0.03f, yTest, b.center.z),
                new Vector3(b.max.x - 0.03f, yTest, b.center.z),
                new Vector3(b.center.x, yTest, b.min.z + 0.03f),
                new Vector3(b.center.x, yTest, b.max.z - 0.03f),
            };
            float maxD = 0f;
            foreach (var pt in facePts)
            {
                float best = 99f;
                for (int i = 0; i < camCols.Count; i++)
                {
                    Collider col = camCols[i];
                    if (col is BoxCollider || col is SphereCollider || col is CapsuleCollider || (col is MeshCollider mc && mc.convex))
                    {
                        float d = Vector3.Distance(pt, col.ClosestPoint(pt));
                        if (d < best) best = d;
                    }
                    else
                    {
                        Bounds cb = col.bounds;
                        Vector3 sq = new Vector3(
                            Mathf.Max(0f, Mathf.Max(cb.min.x - pt.x, pt.x - cb.max.x)),
                            Mathf.Max(0f, Mathf.Max(cb.min.y - pt.y, pt.y - cb.max.y)),
                            Mathf.Max(0f, Mathf.Max(cb.min.z - pt.z, pt.z - cb.max.z)));
                        if (sq.magnitude < best) best = sq.magnitude;
                    }
                    if (best < 0.005f) break;
                }
                if (best > maxD) maxD = best;
            }

            if (!byPrefab.TryGetValue(mr.name, out var entry))
                byPrefab[mr.name] = (1, maxD, maxD, V3(b.center));
            else
                byPrefab[mr.name] = (entry.count + 1, Mathf.Max(entry.maxOverhang, maxD), entry.avgOverhang + maxD, maxD > entry.maxOverhang ? V3(b.center) : entry.worstPos);
        }

        sb.AppendLine("\nEYE-HEIGHT VISUAL FACE PROTRUSION PAST CAMERA COLLIDERS (grouped by prefab):");
        foreach (var kv in byPrefab.OrderByDescending(k => k.Value.maxOverhang))
        {
            float avg = kv.Value.avgOverhang / kv.Value.count;
            sb.AppendLine($"  {kv.Key,-46} | n={kv.Value.count,2} | maxProtrusion={kv.Value.maxOverhang:F2}m | avg={avg:F2}m | worstAt={kv.Value.worstPos}");
        }

        return sb.ToString();
    }

    // =========================================================================
    // HELPERS
    // =========================================================================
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
                int diff = Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b);
                if (diff > thresh * 3) { cnt++; sx += (x + 0.5) / w; sy += (y + 0.5) / h; }
            }
        }
        return (cnt, cnt > 0 ? new Vector2((float)(sx / cnt), (float)(sy / cnt)) : new Vector2(0.5f, 0.5f));
    }

    private static string RayHitNames(Camera cam, Vector2 uv, List<MeshRenderer> mrs)
    {
        Ray r = cam.ViewportPointToRay(new Vector3(uv.x, uv.y, 0f));
        var hits = new List<(float d, string n)>();
        foreach (var mr in mrs)
            if (mr.bounds.IntersectRay(r, out float d) && d >= 0f && d <= 350f)
                hits.Add((d, $"{mr.name}({d:F1}m,{LayerMask.LayerToName(mr.gameObject.layer)})"));
        return string.Join(", ", hits.OrderBy(h => h.d).Take(5).Select(h => h.n));
    }

    private static void SaveTriplePng(string path, Color32[] basePx, Color32[] testPx, int w, int h)
    {
        var outTex = new Texture2D(w * 3, h, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };
        var dst = new Color32[w * 3 * h];
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                int si = y * w + x;
                dst[y * w * 3 + x] = basePx[si];
                dst[y * w * 3 + w + x] = testPx[si];
                int d = (Mathf.Abs(basePx[si].r - testPx[si].r) + Mathf.Abs(basePx[si].g - testPx[si].g) + Mathf.Abs(basePx[si].b - testPx[si].b)) / 3;
                byte mag = (byte)Mathf.Clamp(d * 4, 0, 255);
                dst[y * w * 3 + w * 2 + x] = d > 12 ? new Color32(255, 40, 220, 255) : new Color32(mag, mag, mag, 255);
            }
        outTex.SetPixels32(dst);
        outTex.Apply();
        File.WriteAllBytes(path, outTex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(outTex);
    }

    private static bool IntersectsBy(Bounds a, Bounds b, float minOverlap)
    {
        return (Mathf.Min(a.max.x, b.max.x) - Mathf.Max(a.min.x, b.min.x)) > minOverlap &&
               (Mathf.Min(a.max.y, b.max.y) - Mathf.Max(a.min.y, b.min.y)) > minOverlap &&
               (Mathf.Min(a.max.z, b.max.z) - Mathf.Max(a.min.z, b.min.z)) > minOverlap;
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

    private static string CleanBaseName(string n)
    {
        const string tag = "__V3CellMergedSource";
        if (n.EndsWith(tag, StringComparison.Ordinal))
            n = n.Substring(0, n.Length - tag.Length);
        return n;
    }

    private static string GetPath(Transform t)
    {
        var sb = new StringBuilder(t.name);
        while (t.parent != null) { t = t.parent; sb.Insert(0, t.name + "/"); }
        return sb.ToString();
    }

    private static string V3(Vector3 v) => $"({v.x:F2}, {v.y:F2}, {v.z:F2})";
}
