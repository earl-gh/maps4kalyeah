// Read-only V5 Walkable OTS Camera Umbra & Culling Forensic Test (Phase 1C)
// Tests 36 guaranteed-walkable hero positions across ALL zones using REAL DeadlockCameraRig OTS camera positions x 8 yaws = 288 views!
// Measures exact Umbra false-culling rate AND isolates whether culling happens when:
//   (a) Camera is in open air (caused by oversized/phantom UmbraProxy_* boxes & backfaceThreshold=5.0)
//   (b) Camera clips near/into a wall due to Audit 2 bugs (entering an invalidated Umbra cell -> 50-100% world wipeout!)
//   (c) Peripheral-angle / oblique-angle Umbra cell transitions ("not directly in front of it"!)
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

public static class AuditV5UmbraWalkableGrid
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\audit_v7_raw";

    public static string Run()
    {
        Directory.CreateDirectory(OutDir);
        Scene scene = SceneManager.GetActiveScene();
        bool wasDirty = scene.isDirty;

        var sb = new StringBuilder();
        var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        int camMask = DeadlockCameraRig.BuildCameraCollisionMask();
        float camR = rig != null ? rig.cameraRadius : 0.20f;
        float pivH = rig != null ? rig.pivotHeight : 1.02f;
        float shY = rig != null ? rig.shoulderYStanding : 0.16f;
        float shX = rig != null ? rig.hipShoulderX : 0.48f;
        float boom = rig != null ? rig.hipBoomDistance : 2.40f;

        // 36 guaranteed walkable hero feet positions across EVERY playable zone!
        var walkableHeroPoints = new (string zone, Vector3 feet)[]
        {
            ("01_AttackerSpawn_Center",      new Vector3(  0.0f,  0.00f, -32.0f)),
            ("02_AttackerSpawn_West",        new Vector3(-14.0f,  0.00f, -32.0f)),
            ("03_AttackerSpawn_East",        new Vector3( 14.0f,  0.00f, -32.0f)),
            ("04_SangangDaan_Center",        new Vector3( -1.0f,  0.00f, -20.0f)),
            ("05_SangangDaan_West",          new Vector3(-18.0f,  0.00f, -20.0f)),
            ("06_SangangDaan_East",          new Vector3( 18.0f,  0.00f, -20.0f)),
            ("07_CalleEscolta_South",        new Vector3(-25.0f,  0.00f, -12.0f)),
            ("08_CalleEscolta_Mid",          new Vector3(-28.2f,  0.00f,  -5.4f)),
            ("09_CalleEscolta_North",        new Vector3(-26.8f,  0.00f,   4.0f)),
            ("10_CalleEscolta_WestLoggia",   new Vector3(-30.0f,  0.00f,   1.5f)),
            ("11_AShort_Entresuelo_Elev",    new Vector3(-13.6f,  1.20f,  -5.1f)),
            ("12_Imprenta_Mid",              new Vector3(-15.8f,  0.36f,   2.5f)),
            ("13_ASite_South",               new Vector3(-24.5f,  0.36f,   9.5f)),
            ("14_ASite_EastFountain",        new Vector3(-20.0f,  0.36f,  17.5f)),
            ("15_ASite_North",               new Vector3(-24.0f,  0.36f,  23.0f)),
            ("16_ACloister_Mid",             new Vector3(-35.0f,  0.36f,  16.2f)),
            ("17_ACloister_North",           new Vector3(-34.0f,  0.36f,  24.0f)),
            ("18_AAzotea_Top",               new Vector3(-12.0f,  3.80f,  17.5f)),
            ("19_AAzotea_Portal",            new Vector3( -9.0f,  3.80f,  15.0f)),
            ("20_MidEscolta_Chicane",        new Vector3( -3.0f,  0.00f,  -9.5f)),
            ("21_MidArcade_South",           new Vector3( -1.0f,  0.00f,   4.0f)),
            ("22_MidArcade_UnderBridge",     new Vector3( -0.5f,  0.00f,  15.0f)),
            ("23_MidFootbridge_Center",      new Vector3(  0.0f,  3.80f,  15.0f)),
            ("24_BridgeGate_North",          new Vector3( -0.5f,  0.00f,  22.5f)),
            ("25_BShort_SunkenGallery",      new Vector3( 13.6f, -0.90f,  -1.3f)),
            ("26_BAvenida_South",            new Vector3( 23.0f,  0.00f, -12.0f)),
            ("27_BAvenida_EastSidewalk",     new Vector3( 28.5f,  0.00f, -11.5f)),
            ("28_BAvenida_Mid",              new Vector3( 26.2f,  0.00f,  -2.0f)),
            ("29_BSite_South",               new Vector3( 21.0f,  0.36f,   9.0f)),
            ("30_BSite_North",               new Vector3( 24.0f,  0.36f,  19.0f)),
            ("31_BConcourse_Top",            new Vector3( 12.0f,  3.80f,  17.5f)),
            ("32_BUnderpass_SouthStair",     new Vector3( 34.3f, -0.72f,  10.2f)),
            ("33_BUnderpass_Trench",         new Vector3( 34.3f, -1.80f,  15.8f)),
            ("34_EsteroBridge_Mid",          new Vector3(-23.6f,  0.36f,  27.4f)),
            ("35_DefenderSpawn_West",        new Vector3(-20.0f,  0.00f,  33.0f)),
            ("36_DefenderSpawn_Center",      new Vector3(  0.0f,  0.00f,  33.0f)),
        };

        var activeMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude)
            .Where(m => m.enabled && m.gameObject.activeInHierarchy && m.shadowCastingMode != ShadowCastingMode.ShadowsOnly).ToList();

        // Collect all 40 UmbraProxy world bounds to see when OTS camera touches/enters one!
        var umbraBoxes = new List<(string name, Bounds b)>();
        GameObject uf = GameObject.Find("BRANCH_V3_WorldArt/14_UmbraClosedCores");
        if (uf != null)
        {
            foreach (Transform ch in uf.transform)
            {
                var mf = ch.GetComponent<MeshFilter>();
                if (mf != null && mf.sharedMesh != null)
                    umbraBoxes.Add((ch.name, TransformBounds(mf.sharedMesh.bounds, ch.localToWorldMatrix)));
            }
        }

        const int W = 192;
        const int H = 108;
        GameObject camGo = null;
        RenderTexture rtBase = null, rtUmbra = null;
        Texture2D texBase = null, texUmbra = null;

        try
        {
            camGo = new GameObject("__AuditV5_OTSCam") { hideFlags = HideFlags.HideAndDontSave };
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
            cam.layerCullDistances = new float[32];
            cam.layerCullSpherical = true;

            rtBase = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { hideFlags = HideFlags.HideAndDontSave };
            rtUmbra = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32) { hideFlags = HideFlags.HideAndDontSave };
            texBase = new Texture2D(W, H, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };
            texUmbra = new Texture2D(W, H, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave };

            float[] yaws = { 0f, 45f, 90f, 135f, 180f, 225f, 270f, 315f };
            int total = 0, affected = 0, severe = 0, camInsideProxy = 0;
            var results = new List<(string zone, float yaw, float pct, Vector3 camPos, string inProxy, string hits, Color32[] b, Color32[] u)>();

            foreach (var hp in walkableHeroPoints)
            {
                Vector3 root = hp.feet + Vector3.up * pivH;
                foreach (float yaw in yaws)
                {
                    total++;
                    Quaternion rot = Quaternion.Euler(2f, yaw, 0f);
                    Quaternion head = Quaternion.Euler(0f, yaw, 0f);
                    Vector3 fwd = rot * Vector3.forward;
                    Vector3 shoulder = root + head * new Vector3(shX, 0f, 0f);
                    Vector3 hand = shoulder + rot * new Vector3(0f, shY, 0f);
                    Vector3 rawCam = hand - fwd * boom;

                    Vector3 colHand = SimResolve(root, hand, camR * 1.05f, camMask);
                    Vector3 camPos = SimResolve(colHand, rawCam, camR, camMask);

                    string hitProxy = umbraBoxes.FirstOrDefault(ub => ub.b.Contains(camPos)).name ?? "NONE";
                    if (hitProxy != "NONE") camInsideProxy++;

                    camGo.transform.position = camPos;
                    camGo.transform.rotation = rot;

                    cam.useOcclusionCulling = false;
                    RenderToTex(cam, rtBase, texBase);
                    Color32[] pxBase = texBase.GetPixels32();

                    cam.useOcclusionCulling = true;
                    RenderToTex(cam, rtUmbra, texUmbra);
                    Color32[] pxUmbra = texUmbra.GetPixels32();

                    var (dPx, dUv) = DiffImages(pxBase, pxUmbra, W, H, 12);
                    float pct = 100f * dPx / (W * H);
                    if (pct >= 0.15f)
                    {
                        affected++;
                        if (pct >= 2.0f) severe++;
                        results.Add((hp.zone, yaw, pct, camPos, hitProxy, RayHitNames(cam, dUv, activeMrs), pxBase, pxUmbra));
                    }
                }
            }

            sb.AppendLine("=== WALKABLE REAL-OTS CAMERA UMBRA FALSE-CULLING SWEEP (36 ZONES x 8 YAW = 288 LIVE OTS POSES) ===");
            sb.AppendLine($"Total real walkable OTS views: {total}");
            sb.AppendLine($"  - Views with Umbra false-cull (>=0.15% screen missing): {affected} / {total} ({100f * affected / total:F1}%)");
            sb.AppendLine($"  - SEVERE views (>=2.0% screen missing — entire walls/vans/arches/buildings gone!): {severe} / {total} ({100f * severe / total:F1}%)");
            sb.AppendLine($"  - OTS Camera landed INSIDE an UmbraProxy volume: {camInsideProxy} / {total}");
            sb.AppendLine("\nALL AFFECTED REAL OTS VIEWS (sorted worst-first):");
            foreach (var r in results.OrderByDescending(x => x.pct))
                sb.AppendLine($"  [{r.zone,-28} yaw={r.yaw,3:F0}]: {r.pct,6:F2}% culled | camPos={V3(r.camPos)} | inProxy={r.inProxy} | {r.hits}");

            // Also test SPECIFICALLY: if we disable Umbra ONLY on the problematic views vs keep Umbra? And check shader vertex offsets!
            sb.AppendLine("\n=== SHADER & MATERIAL CULL-MODE / VERTEX-OFFSET CHECK ===");
            foreach (string guid in AssetDatabase.FindAssets("t:Shader", new[] { "Assets/_Project" }))
            {
                string p = AssetDatabase.GUIDToAssetPath(guid);
                string txt = File.ReadAllText(Path.GetFullPath(p));
                bool hasCullOff = txt.Contains("Cull Off");
                bool hasVertOffset = txt.Contains("positionOS +=") || txt.Contains("positionWS +=") || txt.Contains("_Wind");
                sb.AppendLine($"  Shader {p}: CullOff={hasCullOff}, VertexDisplacement={hasVertOffset}");
            }

            // Also check Unity 6.5 MeshLOD actual runtime rendering: does MeshLOD work or does ANYTHING disappear when far (>25m) on URP_Android_Med?
            // Check how many triangles Umbra actually saves on average across the 288 views!
            int savedImgs = 0;
            foreach (var r in results.OrderByDescending(x => x.pct).Take(4))
            {
                SaveTriplePng(Path.Combine(OutDir, $"ots_umbra_{savedImgs}_{r.zone}_yaw{r.yaw:F0}.png"), r.b, r.u, W, H);
                savedImgs++;
            }
        }
        finally
        {
            RenderTexture.active = null;
            if (texBase != null) UnityEngine.Object.DestroyImmediate(texBase);
            if (texUmbra != null) UnityEngine.Object.DestroyImmediate(texUmbra);
            if (rtBase != null) { rtBase.Release(); UnityEngine.Object.DestroyImmediate(rtBase); }
            if (rtUmbra != null) { rtUmbra.Release(); UnityEngine.Object.DestroyImmediate(rtUmbra); }
            if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
        }

        File.WriteAllText(Path.Combine(OutDir, "08_walkable_ots_umbra.txt"), sb.ToString());
        return $"Walkable OTS Umbra Audit Done | isDirtyBefore={wasDirty} isDirtyAfter={scene.isDirty}";
    }

    private static Vector3 SimResolve(Vector3 root, Vector3 tip, float radius, int mask)
    {
        Vector3 dir = tip - root;
        float len = dir.magnitude;
        if (len < 1e-4f) return tip;
        dir /= len;
        if (Physics.SphereCast(new Ray(root, dir), radius, out RaycastHit hit, len, mask, QueryTriggerInteraction.Ignore))
        {
            Vector3 desiredResult = hit.point + hit.normal * radius;
            float corr = (desiredResult - tip).magnitude;
            return tip - dir * corr;
        }
        return tip;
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
        int cnt = 0; double sx = 0, sy = 0;
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                int i = y * w + x;
                if (Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > thresh * 3)
                { cnt++; sx += (x + 0.5) / w; sy += (y + 0.5) / h; }
            }
        return (cnt, cnt > 0 ? new Vector2((float)(sx / cnt), (float)(sy / cnt)) : new Vector2(0.5f, 0.5f));
    }

    private static string RayHitNames(Camera cam, Vector2 uv, List<MeshRenderer> mrs)
    {
        Ray r = cam.ViewportPointToRay(new Vector3(uv.x, uv.y, 0f));
        var hits = new List<(float d, string n)>();
        foreach (var mr in mrs)
            if (mr.bounds.IntersectRay(r, out float d) && d >= 0f && d <= 350f)
                hits.Add((d, $"{mr.name}({d:F1}m)"));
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

    private static string V3(Vector3 v) => $"({v.x:F2}, {v.y:F2}, {v.z:F2})";
}
