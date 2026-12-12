// Read-only top-down orthographic capture + live XZ footprint exporter for Map #1: BRANCH (V3.1).
// Run via:
//   unity command script run --file AgentScripts/CaptureBranchTopViews.cs --entry BranchTopViews.CaptureAndExport --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 120

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class BranchTopViews
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\top_views";
    private const float OrthoHalfSize = 56.0f; // V5.1: Full 2048x2048 framing (X=-56..+56, Z=-50..+62) -> 100% Binondo Church & Seawall inside frame!
    private const int Res = 2048;

    public static string CaptureAndExport()
    {
        Directory.CreateDirectory(OutDir);

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) { boot.PushHeightFogGlobals(); boot.PushMacroWashGlobals(); }
        foreach (var rsuv in UnityEngine.Object.FindObjectsByType<RendererUserValueAuthoring>())
            rsuv.Apply();

        // Temporarily hide Player, BuyBarriers, and distant Vista ring (restored cleanly in finally; zero scene dirtying!)
        var hiddenObjects = new List<(GameObject go, bool prev)>();
        var hiddenRenderers = new List<Renderer>();
        var origRp = QualitySettings.renderPipeline;
        bool prevFog = RenderSettings.fog;
        bool prevAsync = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;

        GameObject camGo = null;
        RenderTexture rt = null;
        var sb = new StringBuilder();

        try
        {
            void HideGo(string path)
            {
                var g = GameObject.Find(path);
                if (g != null && g.activeSelf)
                {
                    hiddenObjects.Add((g, true));
                    g.SetActive(false);
                }
            }

            HideGo("Player_Hero_V2");
            HideGo("BRANCH_V2_World/BuyBarriers");

            // Hide distant Vista skyline/water ring so the top-down frame sits cleanly on a crisp matte backdrop
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (r == null || !r.enabled) continue;
                string n = r.gameObject.name;
                string p = r.transform.parent != null ? r.transform.parent.name : "";
                if (n.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("ManilaBay", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Skyline", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.StartsWith("V51_NorthLRT_", StringComparison.OrdinalIgnoreCase) ||
                    p.IndexOf("Vista_DualEra", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    r.enabled = false;
                    hiddenRenderers.Add(r);
                }
            }

            RenderSettings.fog = false;

            var rpHigh = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_High.asset");
            if (rpHigh != null) QualitySettings.renderPipeline = rpHigh;

            camGo = new GameObject("__BranchTopViewCam_Temp");
            Camera cam = camGo.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = OrthoHalfSize;
            cam.aspect = 1.0f;
            cam.nearClipPlane = 0.5f;
            cam.farClipPlane = 120f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.055f, 0.075f, 0.114f, 1.0f); // Deep VALORANT slate #0E131D
            cam.allowMSAA = true;
            cam.allowHDR = true;
            camGo.transform.position = new Vector3(0f, 68f, 6.0f);
            camGo.transform.rotation = Quaternion.Euler(90f, 0f, 0f);

            var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
            uacd.renderPostProcessing = true;
            uacd.antialiasing = AntialiasingMode.None; // Hardware 4x MSAA

            var desc = new RenderTextureDescriptor(Res, Res, RenderTextureFormat.ARGB32, 24)
            {
                msaaSamples = 4,
                sRGB = true,
                autoGenerateMips = false,
                useMipMap = false
            };
            rt = new RenderTexture(desc);
            rt.Create();
            cam.targetTexture = rt;

            VolumeManager.instance.Update(camGo.transform, ~0);
            // V7: Synchronous 4x MSAA PSO warmup + readback GPU sync so StylizedLit never skips frame 1 on fresh D3D12 compile!
            for (int w = 0; w < 4; w++) { cam.Render(); GL.Flush(); }
            RenderTexture syncRt = RenderTexture.GetTemporary(64, 64, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Graphics.Blit(rt, syncRt);
            RenderTexture prevS = RenderTexture.active; RenderTexture.active = syncRt;
            Texture2D syncTex = new Texture2D(64, 64, TextureFormat.RGB24, false, false);
            syncTex.ReadPixels(new Rect(0, 0, 64, 64), 0, 0); syncTex.Apply();
            RenderTexture.active = prevS; RenderTexture.ReleaseTemporary(syncRt);
            UnityEngine.Object.DestroyImmediate(syncTex);
            cam.Render(); GL.Flush();

            RenderTexture resolved = RenderTexture.GetTemporary(Res, Res, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Graphics.Blit(rt, resolved);
            RenderTexture prevActive = RenderTexture.active;
            RenderTexture.active = resolved;
            Texture2D tex = new Texture2D(Res, Res, TextureFormat.RGB24, false, false);
            tex.ReadPixels(new Rect(0, 0, Res, Res), 0, 0);
            tex.Apply();
            RenderTexture.active = prevActive;
            RenderTexture.ReleaseTemporary(resolved);

            string fullPng = Path.Combine(OutDir, "BRANCH_TopView_Full_V8.png");
            File.WriteAllBytes(fullPng, tex.EncodeToPNG());
            string v8ShowDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_showcase";
            Directory.CreateDirectory(v8ShowDir);
            File.WriteAllBytes(Path.Combine(v8ShowDir, "BRANCH_TopView_Full_V8.png"), tex.EncodeToPNG());
            sb.AppendLine($"Captured {fullPng} ({Res}x{Res}, 4x MSAA, orthoSize={OrthoHalfSize})");

            // V8 (#305): Export synced 512x512 circular anti-aliased V8 5-lane + Hell/Shadow HUD Minimap directly from live V8 TopView!
            ExportCircularHudMinimapFromTopView(tex, "Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png");
            sb.AppendLine("Updated Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png (512x512 V8 5-lane circular minimap)");
            UnityEngine.Object.DestroyImmediate(tex);

            // Export live XZ footprints for key V8 landmarks, roofs, canopies, vehicles & covers so the CAD outline matches 1:1!
            string jsonPath = Path.Combine(OutDir, "v8_live_footprints.json");
            ExportLiveFootprints(jsonPath);
            sb.AppendLine($"Exported {jsonPath}");
        }
        finally
        {
            RenderSettings.fog = prevFog;
            ShaderUtil.allowAsyncCompilation = prevAsync;
            QualitySettings.renderPipeline = origRp;
            if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
            if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
            foreach (var r in hiddenRenderers) if (r != null) r.enabled = true;
            foreach (var item in hiddenObjects) if (item.go != null) item.go.SetActive(item.prev);
        }

        return sb.ToString();
    }

    private static void ExportLiveFootprints(string jsonPath)
    {
        var ci = CultureInfo.InvariantCulture;
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"ortho_half_size\": {OrthoHalfSize.ToString("F3", ci)},");
        sb.AppendLine("  \"items\": [");

        var entries = new List<string>();
        var mrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude);
        foreach (var mr in mrs)
        {
            if (mr == null || !mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            string path = GetHierarchyPath(mr.transform);
            if (path.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0 ||
                path.IndexOf("Decal", StringComparison.OrdinalIgnoreCase) >= 0 ||
                path.IndexOf("Mural", StringComparison.OrdinalIgnoreCase) >= 0 ||
                path.IndexOf("Cable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                path.IndexOf("Botany", StringComparison.OrdinalIgnoreCase) >= 0 ||
                path.IndexOf("Sign", StringComparison.OrdinalIgnoreCase) >= 0)
                continue;

            Bounds b = mr.bounds;
            if (b.size.x < 0.25f && b.size.z < 0.25f) continue;
            if (b.max.x < -OrthoHalfSize || b.min.x > OrthoHalfSize || b.max.z < -OrthoHalfSize || b.min.z > OrthoHalfSize) continue;

            // Compute exact oriented 4-corner footprint from MeshFilter local bounds transformed to world XZ
            var mf = mr.GetComponent<MeshFilter>();
            string cornersJson = "[]";
            if (mf != null && mf.sharedMesh != null)
            {
                Bounds lb = mf.sharedMesh.bounds;
                Vector3 mn = lb.min, mx = lb.max;
                Transform tf = mr.transform;
                Vector3[] c = new Vector3[4]
                {
                    tf.TransformPoint(new Vector3(mn.x, 0f, mn.z)),
                    tf.TransformPoint(new Vector3(mx.x, 0f, mn.z)),
                    tf.TransformPoint(new Vector3(mx.x, 0f, mx.z)),
                    tf.TransformPoint(new Vector3(mn.x, 0f, mx.z))
                };
                cornersJson = string.Format(ci,
                    "[[{0:F3},{1:F3}],[{2:F3},{3:F3}],[{4:F3},{5:F3}],[{6:F3},{7:F3}]]",
                    c[0].x, c[0].z, c[1].x, c[1].z, c[2].x, c[2].z, c[3].x, c[3].z);
            }

            string escPath = path.Replace("\\", "\\\\").Replace("\"", "\\\"");
            string escName = mr.gameObject.name.Replace("\\", "\\\\").Replace("\"", "\\\"");
            entries.Add(string.Format(ci,
                "    {{\"name\":\"{0}\",\"path\":\"{1}\",\"min_x\":{2:F3},\"max_x\":{3:F3},\"min_y\":{4:F3},\"max_y\":{5:F3},\"min_z\":{6:F3},\"max_z\":{7:F3},\"corners\":{8}}}",
                escName, escPath, b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z, cornersJson));
        }

        sb.AppendLine(string.Join(",\n", entries));
        sb.AppendLine("  ]");
        sb.AppendLine("}");
        File.WriteAllText(jsonPath, sb.ToString(), Encoding.UTF8);
    }

    private static void ExportCircularHudMinimapFromTopView(Texture2D topTex, string minimapAssetPath)
    {
        if (topTex == null) return;
        // TopView camera is centered at (0, 68, 6.0) with OrthoHalfSize = 56.0 (covers X=-56..+56, Z=-50..+62).
        // Crop the central playable arena X=-40..+40, Z=-40..+40 -> exact match to BranchMobileHudOverlay minimap coordinates!
        const int outSize = 512;
        float uMin = (-40.0f + OrthoHalfSize) / (2.0f * OrthoHalfSize); // 16 / 112
        float uMax = ( 40.0f + OrthoHalfSize) / (2.0f * OrthoHalfSize); // 96 / 112
        float vMin = (-40.0f - 6.0f + OrthoHalfSize) / (2.0f * OrthoHalfSize); // 10 / 112
        float vMax = ( 40.0f - 6.0f + OrthoHalfSize) / (2.0f * OrthoHalfSize); // 90 / 112

        var mini = new Texture2D(outSize, outSize, TextureFormat.RGBA32, false, false);
        var pixels = new Color32[outSize * outSize];
        float half = (outSize - 1) * 0.5f;
        float rOuter = outSize * 0.494f;
        float rInner = rOuter - 2.5f;

        for (int y = 0; y < outSize; y++)
        {
            float ty = y / (float)(outSize - 1);
            float sv = Mathf.Lerp(vMin, vMax, ty);
            float dy = y - half;
            for (int x = 0; x < outSize; x++)
            {
                float tx = x / (float)(outSize - 1);
                float su = Mathf.Lerp(uMin, uMax, tx);
                float dx = x - half;
                float dist = Mathf.Sqrt(dx * dx + dy * dy);
                float a = Mathf.Clamp01((rOuter - dist) / (rOuter - rInner));
                Color c = topTex.GetPixelBilinear(su, sv);
                pixels[y * outSize + x] = new Color32(
                    (byte)Mathf.Clamp(Mathf.RoundToInt(c.r * 255f), 0, 255),
                    (byte)Mathf.Clamp(Mathf.RoundToInt(c.g * 255f), 0, 255),
                    (byte)Mathf.Clamp(Mathf.RoundToInt(c.b * 255f), 0, 255),
                    (byte)Mathf.Clamp(Mathf.RoundToInt(a * 255f), 0, 255));
            }
        }
        mini.SetPixels32(pixels);
        mini.Apply();
        File.WriteAllBytes(minimapAssetPath, mini.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(mini);
        AssetDatabase.ImportAsset(minimapAssetPath, ImportAssetOptions.ForceUpdate);
    }

    private static string GetHierarchyPath(Transform t)
    {
        var stack = new Stack<string>();
        while (t != null)
        {
            stack.Push(t.name);
            t = t.parent;
        }
        return string.Join("/", stack);
    }
}
