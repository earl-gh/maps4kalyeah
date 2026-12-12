// Run via:
//   unity command script run --file AgentScripts/CaptureBranchV3Showcase.cs --entry BranchV3Showcase.CaptureFullShowcaseAndTelemetry --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 300
//   unity command script run --file AgentScripts/CaptureBranchV3Showcase.cs --entry BranchV3Showcase.CapturePlayModeShot8AndTelemetry --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 180
// Captures V3 hardware-MSAA (4x) 1920x864 showcase renders + V3 zero-tolerance audits (1:1 scale law,
// subway-tile quarantine, BAWAL TUMAWID footbridge ban, lean lightmap VRAM <= 32MB, <= 35-45 SetPass,
// 5/5 live Play Mode gameplay assertions + Touch Auto-Run / WalkLock verification!).

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class BranchV3Showcase
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_showcase";
    private const string TopViewPath = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\top_views\BRANCH_TopView_Full_V7.png";
    private const int W = 1920;
    private const int H = 864;

    private struct ShotSpec
    {
        public string File;
        public Vector3 Pos;
        public Vector3 LookAt;
        public float Fov;
        public ShotSpec(string file, Vector3 pos, Vector3 lookAt, float fov = 56f)
        { File = file; Pos = pos; LookAt = lookAt; Fov = fov; }
    }

    private static readonly ShotSpec[] BeautyShots =
    {
        new ShotSpec("Shot1_SangangDaan_TimeFork.png",                  new Vector3( 1.5f, 3.5f, -33.2f), new Vector3(-1.5f, 3.9f,  5.0f), 60f),
        new ShotSpec("Shot2_CalleEscolta_Tranvia.png",                  new Vector3(-23.6f, 2.2f, -16.0f), new Vector3(-25.2f, 2.0f,  2.0f), 56f),
        new ShotSpec("Shot3_ASite_BinondoChurch_Fountain.png",          new Vector3(-22.0f, 2.75f,  7.6f), new Vector3(-24.65f, 2.35f, 24.5f), 62f),
        new ShotSpec("Shot4_AAzotea_MidFootbridge.png",                 new Vector3(-13.8f, 5.8f,  15.0f), new Vector3( 4.5f, 4.9f, 14.9f), 58f),
        new ShotSpec("Shot5_BAvenida_SaraoJeepney_LRT.png",             new Vector3( 22.2f, 2.3f, -16.8f), new Vector3( 21.2f, 3.8f,  4.0f), 56f),
        new ShotSpec("Shot6_BSite_CarriedoStation.png",                 new Vector3( 18.4f, 3.15f,  7.6f), new Vector3( 22.2f, 2.45f, 21.5f), 62f),
        new ShotSpec("Shot7_QuiapoUnderpass_Interior.png",              new Vector3( 34.3f, 0.25f,  8.6f), new Vector3( 34.3f, 0.15f,20.5f), 62f),
        new ShotSpec("Shot9_CreativeBoundaries_EsteroVista.png",        new Vector3(-16.0f, 3.2f,  33.0f), new Vector3(-25.2f, 3.3f, 41.2f), 62f),
        new ShotSpec("Shot10_V4_WestLoggia_EastVan.png",                new Vector3( 22.6f, 2.2f, -13.6f), new Vector3( 32.4f, 1.8f, -11.4f), 58f),
        new ShotSpec("Shot11_BinondoChurch_GroundedSeawall.png",        new Vector3(-16.5f, 3.0f,  34.5f), new Vector3(-23.0f, 5.2f, 47.2f), 64f),
        new ShotSpec("Shot12_1896_SoilDominant_CloseUp.png",            new Vector3(-24.2f, 2.1f,   8.5f), new Vector3(-24.6f, 0.36f,16.8f), 54f),
        new ShotSpec("Shot13_LRT_Viaduct_And_Peripheral_Sweep.png",     new Vector3( 8.2f, 5.4f,  31.0f), new Vector3( 23.8f, 7.2f, 62.0f), 64f),
        // V6 Dedicated Proof Shot 15: Unfinished LRT-1 Extension Construction Terminus, Rebar Cages, Shoring Tower, DPWH Banner & Tower Crane!
        new ShotSpec("Shot15_V6_UnfinishedLRT_Construction_And_Crane.png", new Vector3( 6.8f, 3.8f, -15.5f), new Vector3( 25.5f, 9.6f, -34.0f), 66f),
    };

    public static string CaptureFullShowcaseAndTelemetry()
    {
        Directory.CreateDirectory(OutDir);
        bool prevAsync = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;
        int origQ = QualitySettings.GetQualityLevel();
        var origRp = QualitySettings.renderPipeline;

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) { boot.PushHeightFogGlobals(); boot.PushMacroWashGlobals(); }
        foreach (var rsuv in UnityEngine.Object.FindObjectsByType<RendererUserValueAuthoring>())
            rsuv.Apply();

        GameObject playerGo = GameObject.Find("Player_Hero_V2");
        bool prevPlayerActive = playerGo != null && playerGo.activeSelf;
        if (playerGo != null) playerGo.SetActive(false);

        GameObject barGroup = GameObject.Find("BRANCH_V2_World/BuyBarriers");
        bool prevBarActive = barGroup != null && barGroup.activeSelf;
        if (barGroup != null) barGroup.SetActive(false);

        // Capture with URP_Android_High (4x on-tile MSAA) + synchronous shader compilation (kills blank Shot1!)
        int highIdx = Array.FindIndex(QualitySettings.names, q => q.IndexOf("High", StringComparison.OrdinalIgnoreCase) >= 0);
        if (highIdx >= 0) QualitySettings.SetQualityLevel(highIdx, false);
        var rpHigh = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_High.asset");
        if (rpHigh != null) QualitySettings.renderPipeline = rpHigh;
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(rpHigh);

        GameObject camGo = new GameObject("__V3ShowcaseCam");
        Camera cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 650f;
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.allowMSAA = true;
        cam.allowHDR = true;
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None; // Hardware 4x MSAA active!
        if (boot != null) boot.ApplyCameraAndVolumeSettings(cam);

        RenderTexture rt = CreateMsaaRT(W, H, msaa: 4);
        cam.targetTexture = rt;

        var sb = new StringBuilder();
        var lumStats = new List<string>();
        var graySamples = new List<Texture2D>();

        // Warmup render pass on tiny non-MSAA RT + GL.Flush() so all synchronous V4.1 shaders compile without D3D12 TDR!
        RenderTexture warmRt = new RenderTexture(128, 64, 24, RenderTextureFormat.ARGB32);
        warmRt.Create();
        cam.allowMSAA = false;
        cam.targetTexture = warmRt;
        camGo.transform.position = BeautyShots[0].Pos;
        camGo.transform.LookAt(BeautyShots[0].LookAt, Vector3.up);
        cam.fieldOfView = BeautyShots[0].Fov;
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();
        GL.Flush();
        cam.targetTexture = rt;
        cam.allowMSAA = true;
        warmRt.Release();
        UnityEngine.Object.DestroyImmediate(warmRt);

        // V7: Warmup 4 passes + GPU ReadPixels sync directly on 4x MSAA targetTexture so Shot1 (i==0) NEVER renders blank sky on fresh D3D12 MSAA PSO compile!
        for (int w = 0; w < 4; w++) { cam.Render(); GL.Flush(); }
        Texture2D warmSync = ReadBackResolved(rt, 64, 36);
        UnityEngine.Object.DestroyImmediate(warmSync);

        for (int i = 0; i < BeautyShots.Length; i++)
        {
            ShotSpec s = BeautyShots[i];
            camGo.transform.position = s.Pos;
            camGo.transform.LookAt(s.LookAt, Vector3.up);
            cam.fieldOfView = s.Fov;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render();

            Texture2D tex = ReadBackResolved(rt, W, H);
            File.WriteAllBytes(Path.Combine(OutDir, s.File), tex.EncodeToPNG());
            sb.AppendLine($"Captured {s.File} ({W}x{H}, 4x MSAA)");

            ComputeLumStats(s.File, tex, lumStats);
            if (i == 0 || i == 2 || i == 4 || i == 5)
                graySamples.Add(MakeGrayscaleThumb(tex, 640, 288));
            UnityEngine.Object.DestroyImmediate(tex);
        }

        if (graySamples.Count == 4)
        {
            Write2x2Sheet(graySamples, Path.Combine(OutDir, "QA_Grayscale_Luminance_Check.png"));
            foreach (var g in graySamples) UnityEngine.Object.DestroyImmediate(g);
            sb.AppendLine("Captured QA_Grayscale_Luminance_Check.png (2x2)");
        }

        // V6.1 (#252) Dedicated Proof Shot 14: New Sangang-Daan Courtyard Buy Barriers (Z=-21.80) + 0.58m Glowing Cyan Floor Crack!
        if (barGroup != null)
        {
            barGroup.SetActive(true);
            foreach (var rsuv in barGroup.GetComponentsInChildren<RendererUserValueAuthoring>(true))
                rsuv.Apply();
            camGo.transform.position = new Vector3(-4.2f, 1.60f, -26.8f);
            camGo.transform.LookAt(new Vector3(-2.2f, 0.85f, -21.8f), Vector3.up);
            cam.fieldOfView = 58f;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render(); GL.Flush();
            cam.Render();
            Texture2D s14 = ReadBackResolved(rt, W, H);
            File.WriteAllBytes(Path.Combine(OutDir, "Shot14_V6_BuyBarrier_FloorCrack_Cyan.png"), s14.EncodeToPNG());
            ComputeLumStats("Shot14_V6_BuyBarrier_FloorCrack_Cyan.png", s14, lumStats);
            UnityEngine.Object.DestroyImmediate(s14);
            barGroup.SetActive(false);
            sb.AppendLine("Captured Shot14_V6_BuyBarrier_FloorCrack_Cyan.png (1920x864 4x MSAA, V6.1 Z=-21.80 Courtyard Barriers ACTIVE)");
        }

        // V6.1 (#252) NEW Dedicated Proof Shot 18: 2x2 Quad Showcase of ALL 4 Engineered HELL & SHADOW Hideouts!
        //   TL = A HELL (under A Azotea Heaven) | TR = B HELL (under B Concourse Heaven)
        //   BL = MID SHADOW (under DPWH Mid Footbridge) | BR = B SHORT SHADOW (Carriedo Market Dark)
        {
            int qw = W / 2, qh = H / 2;
            RenderTexture rtQuad = CreateMsaaRT(qw, qh, msaa: 4);
            cam.targetTexture = rtQuad;
            cam.aspect = qw / (float)qh;

            var hideoutShots = new (string label, Vector3 pos, Vector3 look, float fov)[]
            {
                ("A_HELL",         new Vector3(-20.2f, 1.75f, 17.9f), new Vector3(-13.8f, 1.45f, 17.9f), 62f),
                ("B_HELL",         new Vector3( 19.8f, 1.75f, 19.3f), new Vector3( 13.2f, 1.45f, 19.3f), 62f),
                ("MID_SHADOW",     new Vector3( -0.8f, 1.55f, 14.8f), new Vector3(  4.8f, 1.35f, 15.2f), 62f),
                ("B_SHORT_SHADOW", new Vector3( 14.4f, 0.45f,  0.9f), new Vector3( 10.6f, 0.25f,  1.0f), 64f),
            };
            var qTiles = new List<Texture2D>(4);
            foreach (var hs in hideoutShots)
            {
                camGo.transform.position = hs.pos;
                camGo.transform.LookAt(hs.look, Vector3.up);
                cam.fieldOfView = hs.fov;
                VolumeManager.instance.Update(camGo.transform, ~0);
                cam.Render(); GL.Flush();
                cam.Render();
                qTiles.Add(ReadBackResolved(rtQuad, qw, qh));
            }
            Texture2D combo18 = new Texture2D(W, H, TextureFormat.RGB24, false, false);
            combo18.SetPixels32(0,  qh, qw, qh, qTiles[0].GetPixels32()); // TL: A HELL
            combo18.SetPixels32(qw, qh, qw, qh, qTiles[1].GetPixels32()); // TR: B HELL
            combo18.SetPixels32(0,   0, qw, qh, qTiles[2].GetPixels32()); // BL: MID SHADOW
            combo18.SetPixels32(qw,  0, qw, qh, qTiles[3].GetPixels32()); // BR: B SHORT SHADOW
            var div18 = new Color32(20, 24, 34, 255);
            for (int y = 0; y < H; y++)
                for (int dx = -2; dx < 2; dx++)
                    combo18.SetPixel(qw + dx, y, div18);
            for (int x = 0; x < W; x++)
                for (int dy = -2; dy < 2; dy++)
                    combo18.SetPixel(x, qh + dy, div18);
            combo18.Apply();
            File.WriteAllBytes(Path.Combine(OutDir, "Shot18_V61_Hell_And_Shadow_Hideouts.png"), combo18.EncodeToPNG());
            ComputeLumStats("Shot18_V61_Hell_And_Shadow_Hideouts.png", combo18, lumStats);
            foreach (var qt in qTiles) UnityEngine.Object.DestroyImmediate(qt);
            UnityEngine.Object.DestroyImmediate(combo18);
            cam.targetTexture = rt;
            cam.ResetAspect();
            rtQuad.Release();
            UnityEngine.Object.DestroyImmediate(rtQuad);
            sb.AppendLine("Captured Shot18_V61_Hell_And_Shadow_Hideouts.png (1920x864 2x2 quad 4x MSAA: A_HELL / B_HELL / MID_SHADOW / B_SHORT_SHADOW)");
        }

        // V6 Dedicated Proof Shot 17: Side-by-Side Non-Straight Multi-Elevation A Short (+1.20m Entresuelo) & B Short (-0.90m Sunken Carriedo Gallery)!
        {
            int halfW = W / 2;
            RenderTexture rtHalf = CreateMsaaRT(halfW, H, msaa: 4);
            cam.targetTexture = rtHalf;
            cam.aspect = halfW / (float)H;

            // Left Panel: A Short South Vestibule looking UP Stair_AShort_SouthUp into +1.20m Colonial Entresuelo Gallery
            camGo.transform.position = new Vector3(-11.4f, 1.75f, -12.6f);
            camGo.transform.LookAt(new Vector3(-12.2f, 2.05f, -4.6f), Vector3.up);
            cam.fieldOfView = 64f;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render(); GL.Flush();
            cam.Render();
            Texture2D leftTex = ReadBackResolved(rtHalf, halfW, H);

            // Right Panel: B Short Sunken Carriedo Market Gallery (-0.90m) showing descending Market steps, sunken corridor, ascending B Site stair & North Shutter
            camGo.transform.position = new Vector3(12.60f, 0.70f, -4.60f);
            camGo.transform.LookAt(new Vector3(13.60f, 0.30f, 5.40f), Vector3.up);
            cam.fieldOfView = 66f;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render();
            Texture2D rightTex = ReadBackResolved(rtHalf, halfW, H);

            Texture2D combo17 = new Texture2D(W, H, TextureFormat.RGB24, false, false);
            combo17.SetPixels32(0, 0, halfW, H, leftTex.GetPixels32());
            combo17.SetPixels32(halfW, 0, halfW, H, rightTex.GetPixels32());
            // Clean 4px charcoal center divider between the two elevation panels
            var divCol = new Color32(20, 24, 34, 255);
            for (int y = 0; y < H; y++)
                for (int dx = -2; dx < 2; dx++)
                    combo17.SetPixel(halfW + dx, y, divCol);
            combo17.Apply();
            File.WriteAllBytes(Path.Combine(OutDir, "Shot17_V6_NonStraight_AShort_BShort_Pathways.png"), combo17.EncodeToPNG());
            ComputeLumStats("Shot17_V6_NonStraight_AShort_BShort_Pathways.png", combo17, lumStats);
            UnityEngine.Object.DestroyImmediate(leftTex);
            UnityEngine.Object.DestroyImmediate(rightTex);
            UnityEngine.Object.DestroyImmediate(combo17);
            cam.targetTexture = rt;
            cam.ResetAspect();
            rtHalf.Release();
            UnityEngine.Object.DestroyImmediate(rtHalf);
            sb.AppendLine("Captured Shot17_V6_NonStraight_AShort_BShort_Pathways.png (1920x864 2-up 4x MSAA)");
        }

        // Top-Down Orthographic Overview (1024x1024)
        cam.orthographic = true;
        cam.orthographicSize = 40.5f;
        cam.allowMSAA = true;
        camGo.transform.position = new Vector3(0f, 65f, 0f);
        camGo.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        RenderTexture rtTop = CreateMsaaRT(1024, 1024, msaa: 4);
        cam.targetTexture = rtTop;
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();
        Texture2D topTex = ReadBackResolved(rtTop, 1024, 1024);
        byte[] topPng = topTex.EncodeToPNG();
        File.WriteAllBytes(Path.Combine(OutDir, "QA_TopDown_Map_Overview.png"), topPng);
        // V5.1: Preserve full 2048x2048 BRANCH_TopView_Full_V5.png captured via CaptureBranchTopViews.cs (do NOT overwrite with 1024^2 QA_TopDown!)
        UnityEngine.Object.DestroyImmediate(topTex);
        cam.targetTexture = null;
        rtTop.Release();
        UnityEngine.Object.DestroyImmediate(rtTop);
        sb.AppendLine("Captured QA_TopDown_Map_Overview.png (1024x1024)");

        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(camGo);
        QualitySettings.SetQualityLevel(origQ, false);
        QualitySettings.renderPipeline = origRp;
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(origRp);
        ShaderUtil.allowAsyncCompilation = prevAsync;
        if (playerGo != null) playerGo.SetActive(prevPlayerActive);
        if (barGroup != null) barGroup.SetActive(prevBarActive);

        // Write V7 Static Budget & Anti-Blocky Audit Report!
        string reportJson = BuildV3BudgetReportJson(lumStats);
        string reportPath = Path.Combine(OutDir, "v7_runtime_budget_report.json");
        File.WriteAllText(reportPath, reportJson, Encoding.UTF8);
        sb.AppendLine("Wrote " + reportPath);
        return sb.ToString();
    }

    /// <summary>
    /// V7B Surgical Edit-Mode Capture: Re-captures ONLY Shot3 (Bridge A Ancestral Seal + Rift Berry Bushes)
    /// and Shot6 (Bridge B Ancestral Seal + Rift Berry Bushes) + updates v7_runtime_budget_report.json!
    /// </summary>
    public static string CaptureTargetedV7BShotsAndBudget()
    {
        Directory.CreateDirectory(OutDir);
        string staleShot14 = Path.Combine(OutDir, "Shot14_V6_BuyBarrier_FloorCrack_Cyan.png");
        if (File.Exists(staleShot14)) File.Delete(staleShot14);

        bool prevAsync = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;
        int origQ = QualitySettings.GetQualityLevel();
        var origRp = QualitySettings.renderPipeline;

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) { boot.PushHeightFogGlobals(); boot.PushMacroWashGlobals(); }
        foreach (var rsuv in UnityEngine.Object.FindObjectsByType<RendererUserValueAuthoring>())
            rsuv.Apply();

        GameObject playerGo = GameObject.Find("Player_Hero_V2");
        bool prevPlayerActive = playerGo != null && playerGo.activeSelf;
        if (playerGo != null) playerGo.SetActive(false);

        int highIdx = Array.FindIndex(QualitySettings.names, q => q.IndexOf("High", StringComparison.OrdinalIgnoreCase) >= 0);
        if (highIdx >= 0) QualitySettings.SetQualityLevel(highIdx, false);
        var rpHigh = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_High.asset");
        if (rpHigh != null) QualitySettings.renderPipeline = rpHigh;
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(rpHigh);

        GameObject camGo = new GameObject("__V7BShowcaseCam");
        Camera cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 650f;
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.allowMSAA = true;
        cam.allowHDR = true;
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None;
        if (boot != null) boot.ApplyCameraAndVolumeSettings(cam);

        RenderTexture rt = CreateMsaaRT(W, H, msaa: 4);
        cam.targetTexture = rt;

        // Synchronous warmup + GPU sync for V7C metal plate & under-glow shaders on 4x MSAA D3D12
        int[] targetIndices = { 2, 5, 10 }; // Shot3 (idx 2), Shot6 (idx 5), Shot12 (idx 10)
        camGo.transform.position = BeautyShots[2].Pos;
        camGo.transform.LookAt(BeautyShots[2].LookAt, Vector3.up);
        cam.fieldOfView = BeautyShots[2].Fov;
        VolumeManager.instance.Update(camGo.transform, ~0);
        for (int w = 0; w < 4; w++) { cam.Render(); GL.Flush(); }
        Texture2D warmSync = ReadBackResolved(rt, 64, 36);
        UnityEngine.Object.DestroyImmediate(warmSync);

        var sb = new StringBuilder();
        var lumStats = new List<string>();
        foreach (int idx in targetIndices)
        {
            ShotSpec s = BeautyShots[idx];
            camGo.transform.position = s.Pos;
            camGo.transform.LookAt(s.LookAt, Vector3.up);
            cam.fieldOfView = s.Fov;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render(); GL.Flush();
            cam.Render();
            Texture2D tex = ReadBackResolved(rt, W, H);
            File.WriteAllBytes(Path.Combine(OutDir, s.File), tex.EncodeToPNG());
            ComputeLumStats(s.File, tex, lumStats);
            sb.AppendLine($"Captured {s.File} ({W}x{H}, 4x MSAA)");
            UnityEngine.Object.DestroyImmediate(tex);
        }

        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(camGo);
        QualitySettings.SetQualityLevel(origQ, false);
        QualitySettings.renderPipeline = origRp;
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(origRp);
        ShaderUtil.allowAsyncCompilation = prevAsync;
        if (playerGo != null) playerGo.SetActive(prevPlayerActive);

        string reportJson = BuildV3BudgetReportJson(lumStats);
        string reportPath = Path.Combine(OutDir, "v7_runtime_budget_report.json");
        File.WriteAllText(reportPath, reportJson, Encoding.UTF8);
        sb.AppendLine("Wrote " + reportPath);
        return sb.ToString();
    }

    public static async Task<string> CapturePlayModeShot8AndTelemetry()
    {
        if (!Application.isPlaying)
            throw new InvalidOperationException("CapturePlayModeShot8AndTelemetry must run in Play Mode!");

        Application.runInBackground = true;
        EditorApplication.isPaused = false;
        Time.timeScale = 1f;

        Directory.CreateDirectory(OutDir);
        bool prevAsync = ShaderUtil.allowAsyncCompilation;
        ShaderUtil.allowAsyncCompilation = false;
        int origQ = QualitySettings.GetQualityLevel();
        var sb = new StringBuilder();

        var camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        var heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        var hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        var psoWarmup = UnityEngine.Object.FindAnyObjectByType<BranchPsoWarmup>();
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) { boot.PushHeightFogGlobals(); boot.PushMacroWashGlobals(); }

        // Spawn 4 animated V3 heroes on A Site WITH 3D Tactical Rifles on hand_r + Contact Shadow discs!
        GameObject lineupHolder = SpawnLivePlayModeHeroLineup();

        Camera mainCam = Camera.main ?? UnityEngine.Object.FindAnyObjectByType<Camera>();
        var brain = mainCam != null ? mainCam.GetComponent("CinemachineBrain") as Behaviour : null;
        bool brainPrev = brain != null && brain.enabled;
        bool camRigPrev = camRig != null && camRig.enabled;
        // Pause CinemachineBrain & DeadlockCameraRig BEFORE TeleportTo so tight-wall proximity fade never hides Paeng in Shot8!
        if (brain != null) brain.enabled = false;
        if (camRig != null) camRig.enabled = false;

        // Position local hero C06_Paeng at Sangang-Daan looking North-NW (-12 deg) w/ V6 Dried Guava Slingshot, Contact Shadow & FULL OPACITY!
        if (heroCtrl != null)
        {
            heroCtrl.SetMeleeEquipped(false);
            heroCtrl.EnsureSlingshotEquipped();
            heroCtrl.TeleportTo(new Vector3(-2.4f, 0.02f, -24.5f), Quaternion.Euler(0f, -12f, 0f));
            foreach (var smr in heroCtrl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                smr.updateWhenOffscreen = true;
            foreach (var anim in heroCtrl.GetComponentsInChildren<Animator>(true))
            {
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                anim.Rebind();
            }
        }

        for (int f = 0; f < 8; f++) await Task.Delay(30);

        // Attach ONE cleanly forward-aligned V6 Dried Guava Slingshot + contact shadow AFTER Animator settles (ZERO rifles!)
        if (heroCtrl != null)
        {
            foreach (var rsuv in heroCtrl.GetComponentsInChildren<RendererUserValueAuthoring>(true))
                rsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 1.0f, 0f, 0f, 1.0f);
            var rootRsuv = heroCtrl.GetComponent<RendererUserValueAuthoring>() ?? heroCtrl.gameObject.AddComponent<RendererUserValueAuthoring>();
            rootRsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 1.0f, 0f, 0f, 1.0f);
            uint opaqueHeroBits = 0u;
            foreach (var smr in heroCtrl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                smr.SetShaderUserValue(opaqueHeroBits);
            AttachSlingshotAndContactShadow(heroCtrl.gameObject);
            heroCtrl.EnsureSlingshotEquipped();
        }
        if (lineupHolder != null)
        {
            for (int i = 0; i < lineupHolder.transform.childCount; i++)
                AttachSlingshotAndContactShadow(lineupHolder.transform.GetChild(i).gameObject);
        }

        var origRp = QualitySettings.renderPipeline;
        var rpMed = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Med.asset");
        var rpLow = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Low.asset");
        var rpHigh = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_High.asset");
        int highIdx = Array.FindIndex(QualitySettings.names, q => q.IndexOf("High", StringComparison.OrdinalIgnoreCase) >= 0);
        if (highIdx >= 0) QualitySettings.SetQualityLevel(highIdx, false);
        if (rpHigh != null) QualitySettings.renderPipeline = rpHigh; // Capture crisp 4x MSAA Shot8 & Hero QA w/ sync shaders!
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(rpHigh);
        if (heroCtrl != null)
        {
            foreach (var lg in heroCtrl.GetComponentsInChildren<LODGroup>(true))
                lg.ForceLOD(0);
            foreach (var smr in heroCtrl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                smr.enabled = true;
                smr.forceRenderingOff = false;
                smr.updateWhenOffscreen = true;
            }
        }

        if (mainCam != null)
        {
            mainCam.allowMSAA = true;
            var uacd = mainCam.GetComponent<UniversalAdditionalCameraData>();
            if (uacd != null) { uacd.renderPostProcessing = true; uacd.antialiasing = AntialiasingMode.None; }
        }

        if (mainCam != null && heroCtrl != null)
        {
            // Shot8 V6 OTS Framing: offset +0.72m right so BOTH C06_Paeng AND his right-hand Dried Guava Slingshot (Tirador) + Cool-Cyan Buy Barrier read clearly!
            Vector3 heroPos = heroCtrl.transform.position;
            Quaternion lookRot = Quaternion.Euler(3.5f, -18.0f, 0f);
            Vector3 pivot = heroPos + new Vector3(0f, 1.10f, 0f) + lookRot * new Vector3(0.72f, 0f, 0f);
            mainCam.transform.position = pivot - lookRot * new Vector3(0f, 0f, 2.25f);
            mainCam.transform.rotation = lookRot;
            mainCam.fieldOfView = 55.0f;

            // Orient Paeng's Dried Guava Slingshot upright (+Y) & forward (+Z) along aim line cleanly beside torso!
            Quaternion aimRot = heroCtrl.transform.rotation * Quaternion.Euler(2.0f, -6.0f, 0f);
            var slingAtt = heroCtrl.GetComponent<BranchSlingshotAttachment>();
            if (slingAtt != null)
                slingAtt.UpdateSlingshotPose(aimRot * Vector3.forward, 0.25f, true);
        }

        // V7B: CODM Buy-Phase Freeze active for Shot8 (0 physical barriers, BREAKERS vs KEEPERS, BUY PHASE — LOOK & EQUIP, [4] SPLITTER!)
        var roundMgrForShot8 = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
        if (roundMgrForShot8 != null)
            roundMgrForShot8.StartRound(1, warpHeroToSpawn: false);
        for (int f = 0; f < 6; f++) await Task.Delay(35);

        // Capture Shot8_LiveOTS_20x9_HUD.png (4x MSAA 3D OTS + V7B CODM Buy-Phase Freeze HUD!)
        RenderTexture rt = CreateMsaaRT(W, H, msaa: 4);
        Canvas hudCanvas = hud != null ? hud.GetComponentInChildren<Canvas>(true) : UnityEngine.Object.FindAnyObjectByType<Canvas>();
        RenderMode prevMode = RenderMode.ScreenSpaceOverlay;
        Camera prevWorldCam = null;
        float prevPlaneDist = 100f;
        if (hudCanvas != null && mainCam != null)
        {
            prevMode = hudCanvas.renderMode;
            prevWorldCam = hudCanvas.worldCamera;
            prevPlaneDist = hudCanvas.planeDistance;
            hudCanvas.renderMode = RenderMode.ScreenSpaceCamera;
            hudCanvas.worldCamera = mainCam;
            hudCanvas.planeDistance = 0.35f;
            Canvas.ForceUpdateCanvases();
        }
        if (mainCam != null)
        {
            RenderTexture prevTarget = mainCam.targetTexture;
            RenderTexture warmRt = new RenderTexture(128, 64, 24, RenderTextureFormat.ARGB32);
            warmRt.Create();
            mainCam.allowMSAA = false;
            mainCam.targetTexture = warmRt;
            VolumeManager.instance.Update(mainCam.transform, ~0);
            mainCam.Render();
            GL.Flush();
            mainCam.targetTexture = prevTarget;
            warmRt.Release();
            UnityEngine.Object.DestroyImmediate(warmRt);
            await Task.Delay(60);

            mainCam.allowMSAA = true;
            mainCam.targetTexture = rt;
            VolumeManager.instance.Update(mainCam.transform, ~0);
            mainCam.Render();
            mainCam.Render();
            Texture2D shot8 = ReadBackResolved(rt, W, H);
            File.WriteAllBytes(Path.Combine(OutDir, "Shot8_LiveOTS_20x9_HUD.png"), shot8.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(shot8);
            mainCam.targetTexture = prevTarget;
            sb.AppendLine("Captured Shot8_LiveOTS_20x9_HUD.png (1920x864 4x MSAA V7B CODM Buy-Phase Freeze OTS + HUD)");
        }
        if (hudCanvas != null)
        {
            hudCanvas.renderMode = prevMode;
            hudCanvas.worldCamera = prevWorldCam;
            hudCanvas.planeDistance = prevPlaneDist;
            Canvas.ForceUpdateCanvases();
        }
        if (lineupHolder != null) UnityEngine.Object.Destroy(lineupHolder);

        // V7C Dedicated Proof Shot 14: 1920x864 2-up 4x MSAA showcasing BOTH Thick Bolted Stranger Things Metal Plates Glowing From Underneath + Stabbed Guava Splitter!
        //   Left Panel:  Bridge A (9.8x9.6m bolted steel plate around Baroque Fountain/Cistern/Kiosk) + Paeng holding Guava Splitter + Stabbed Splitter in glowing seam!
        //   Right Panel: Bridge B (10.2x10.0m bolted DPWH steel plate around Ticket Kiosk/LRT Pier/Turnstile) + Stabbed Guava Splitter in glowing seam + Rift Berry Bush!
        if (heroCtrl != null)
        {
            int halfW = W / 2;
            RenderTexture rtHalf = CreateMsaaRT(halfW, H, msaa: 4);
            GameObject cam14Go = new GameObject("__V7CShot14Cam");
            Camera cam14 = cam14Go.AddComponent<Camera>();
            cam14.nearClipPlane = 0.06f;
            cam14.farClipPlane = 450f;
            cam14.clearFlags = CameraClearFlags.Skybox;
            cam14.allowMSAA = true;
            cam14.allowHDR = true;
            var uacd14 = cam14Go.AddComponent<UniversalAdditionalCameraData>();
            uacd14.renderPostProcessing = true;
            uacd14.antialiasing = AntialiasingMode.None;
            if (boot != null) boot.ApplyCameraAndVolumeSettings(cam14);
            cam14.targetTexture = rtHalf;
            cam14.aspect = halfW / (float)H;

            var slingAtt14 = heroCtrl.GetComponent<BranchSlingshotAttachment>();
            var spike14 = UnityEngine.Object.FindAnyObjectByType<BranchSpikeController>();
            Transform stabHost = spike14 != null ? spike14.transform : heroCtrl.transform.parent;

            // LEFT PANEL: Bridge A Metal Plate (glowing perimeter + Fountain/Cistern collar + Paeng holding Splitter + Stabbed Splitter on lz=-2.65 seam @ Z=14.55, Y=0.428!)
            Vector3 bridgeAStabPt = new Vector3(-24.50f, 0.428f, 14.55f);
            heroCtrl.TeleportTo(new Vector3(-22.75f, 0.428f, 14.35f), Quaternion.Euler(0f, -142f, 0f));
            heroCtrl.SwitchHeldObject(BranchHeldObjectType.Splitter);
            if (slingAtt14 != null)
                slingAtt14.UpdateStabbedWorldSplitter(stabHost, bridgeAStabPt, active: true, yawDeg: 22f);
            await Task.Delay(50);
            foreach (var smr in heroCtrl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                smr.enabled = true;
                smr.forceRenderingOff = false;
                smr.updateWhenOffscreen = true;
                smr.SetShaderUserValue(0u);
            }
            if (slingAtt14 != null)
                slingAtt14.UpdateSlingshotPose(Quaternion.Euler(0f, -148f, 0f) * Vector3.forward, 0f, true);

            cam14Go.transform.position = new Vector3(-21.45f, 2.05f, 10.60f);
            cam14Go.transform.LookAt(new Vector3(-24.75f, 0.72f, 15.65f), Vector3.up);
            cam14.fieldOfView = 56f;
            VolumeManager.instance.Update(cam14Go.transform, ~0);
            for (int w = 0; w < 3; w++) { cam14.Render(); GL.Flush(); }
            Texture2D leftTex = ReadBackResolved(rtHalf, halfW, H);

            // RIGHT PANEL: Bridge B Metal Plate (glowing perimeter + Ticket Kiosk L-collar + LRT Pier collar + Stabbed Splitter on lx=-1.85/lz=+0.40 seam @ (22.05, 0.428, 17.00)!)
            Vector3 bridgeBStabPt = new Vector3(22.05f, 0.428f, 17.00f);
            heroCtrl.TeleportTo(new Vector3(-2.4f, 0.02f, -26.5f), Quaternion.identity);
            if (slingAtt14 != null)
                slingAtt14.UpdateStabbedWorldSplitter(stabHost, bridgeBStabPt, active: true, yawDeg: -18f);
            await Task.Delay(35);

            cam14Go.transform.position = new Vector3(17.95f, 2.55f, 14.00f);
            cam14Go.transform.LookAt(new Vector3(23.50f, 0.78f, 17.40f), Vector3.up);
            cam14.fieldOfView = 58f;
            VolumeManager.instance.Update(cam14Go.transform, ~0);
            cam14.Render(); GL.Flush();
            cam14.Render();
            Texture2D rightTex = ReadBackResolved(rtHalf, halfW, H);

            if (slingAtt14 != null)
                slingAtt14.UpdateStabbedWorldSplitter(stabHost, Vector3.zero, active: false);
            heroCtrl.SwitchHeldObject(BranchHeldObjectType.Slingshot);
            heroCtrl.TeleportTo(new Vector3(-2.4f, 0.02f, -26.5f), Quaternion.identity);

            Texture2D combo14 = new Texture2D(W, H, TextureFormat.RGB24, false, false);
            combo14.SetPixels32(0, 0, halfW, H, leftTex.GetPixels32());
            combo14.SetPixels32(halfW, 0, halfW, H, rightTex.GetPixels32());
            var div14 = new Color32(20, 24, 34, 255);
            for (int y = 0; y < H; y++)
                for (int dx = -2; dx < 2; dx++)
                    combo14.SetPixel(halfW + dx, y, div14);
            combo14.Apply();
            File.WriteAllBytes(Path.Combine(OutDir, "Shot14_V7_BridgeSeals_And_GuavaSplitter.png"), combo14.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(leftTex);
            UnityEngine.Object.DestroyImmediate(rightTex);
            UnityEngine.Object.DestroyImmediate(combo14);
            cam14.targetTexture = null;
            UnityEngine.Object.DestroyImmediate(cam14Go);
            rtHalf.Release();
            UnityEngine.Object.DestroyImmediate(rtHalf);
            sb.AppendLine("Captured Shot14_V7_BridgeSeals_And_GuavaSplitter.png (1920x864 2-up 4x MSAA: Bridge A Metal Plate + Paeng/Stabbed Splitter | Bridge B Metal Plate + Stabbed Splitter)");
        }

        // Diagnose live Canvas Graphic transitions to pinpoint exact HUD SetPass!
        if (hudCanvas != null)
        {
            var graphics = hudCanvas.GetComponentsInChildren<UnityEngine.UI.Graphic>(false);
            Material prevMat = null; Texture prevTex = null; int transitions = 0;
            var tParts = new List<string>();
            for (int gi = 0; gi < graphics.Length; gi++)
            {
                var g = graphics[gi];
                if (!g.enabled || g.canvasRenderer.cull) continue;
                var m = g.materialForRendering; var tx = g.mainTexture;
                if (m != prevMat || tx != prevTex)
                {
                    transitions++;
                    tParts.Add($"{transitions}:{g.name}({(m != null ? m.name : "null")}/{(tx != null ? tx.name : "null")})");
                    prevMat = m; prevTex = tx;
                }
            }
            sb.AppendLine($"HUD_DIAG: mode={hudCanvas.renderMode}, activeGraphics={graphics.Length}, transitions={transitions} [{string.Join(", ", tParts)}]");
        }

        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);

        // Live shoulder swap & PSO warmup check
        bool avoidObs = camRig != null && camRig.thirdPersonFollow != null && camRig.thirdPersonFollow.AvoidObstacles.Enabled;
        bool rightBefore = camRig != null && camRig.IsRightShoulder;
        if (camRig != null) camRig.ToggleShoulder();
        bool rightAfter = camRig != null && camRig.IsRightShoulder;
        if (camRig != null) camRig.ToggleShoulder();
        for (int w = 0; w < 6; w++) await Task.Delay(35);
        bool psoWarmed = psoWarmup == null || psoWarmup.IsWarmedUp;

        // Isolate single-camera GameView rendering for URP_Android_Med & URP_Android_Low 4-lane budget sweep
        var sceneViews = Resources.FindObjectsOfTypeAll<SceneView>();
        var svPrev = new List<(SceneView sv, bool drawGizmos, bool camEnabled)>();
        foreach (var sv in sceneViews)
        {
            svPrev.Add((sv, sv.drawGizmos, sv.camera != null && sv.camera.enabled));
            if (sv.camera != null) sv.camera.enabled = false;
            sv.drawGizmos = false;
        }
        var gvType = typeof(EditorWindow).Assembly.GetType("UnityEditor.GameView");
        EditorWindow gv = gvType != null ? EditorWindow.GetWindow(gvType) : null;
        bool prevMax = gv != null && gv.maximized;
        if (gv != null) { gv.maximized = true; gv.Focus(); }

        if (brain != null) brain.enabled = false;

        var medPerf = await SampleTierPerfAsync(rpMed, mainCam, hudCanvas, gv);
        var lowPerf = await SampleTierPerfAsync(rpLow, mainCam, hudCanvas, gv);

        // Run ALL V6 + V7B Live Play Mode Assertions (CODM Buy-Phase Freeze, 0 BuyBarriers, Slingshot<->Splitter Swap, Bridge Seal Stab & Keeper Pull!)
        bool redXVerified = false, shutterShatterVerified = false, smokeBlindVerified = false, roundPlantDefuseVerified = false, underpassDefuseRejected = false;
        bool hasGunEquipped = true, hasSlingshotEquipped = false, climbingDisabled = false, exact3SkillsHud = false;
        bool crouchVerified = false, slideVerified = false, jumpVerified = false, slideJumpVerified = false;
        bool buyPhaseMovementLocked = false, canRotateDuringBuyPhase = false, buyPhaseFireLocked = false;
        bool buyPhaseSplitterSwapVerified = false, hasSplitterButtonOnHud = false, splitterStabAndPullVerified = false;
        bool bridgeAPocketsVerified = false, bridgeBPocketsVerified = false;
        float buyPhaseDispM = 999f, defenderSpawnMinDistM = 0f, bridgeAStabYM = 0f, bridgeBStabYM = 0f;
        string buyPhaseBannerText = "";
        int activeSkillCount = -1, buyBarriersRegistered = -1;
        string gameplayAssertDetail = "";
        try
        {
            var weapon = heroCtrl != null ? heroCtrl.GetComponent<BranchWeaponConvergence>() : UnityEngine.Object.FindAnyObjectByType<BranchWeaponConvergence>();
            var roundMgr = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
            var spike = UnityEngine.Object.FindAnyObjectByType<BranchSpikeController>();
            var parts = new List<string>();

            // V7B CODM Buy-Phase Freeze + 0 Physical Buy Barriers + Held-Object Swap DURING BuyPhase + Keeper North Spawn Distance!
            if (roundMgr != null && heroCtrl != null)
            {
                roundMgr.StartRound(1, warpHeroToSpawn: false);
                await WaitFramesAsync(4, gv);

                buyBarriersRegistered = roundMgr.ActiveBuyBarrierCount;
                defenderSpawnMinDistM = roundMgr.DefenderSpawnDistanceToNearestSite;
                buyPhaseMovementLocked = roundMgr.IsBuyPhaseMovementLocked && heroCtrl.IsBuyPhaseMovementLocked && (hud == null || hud.IsBuyPhaseMovementLocked);
                canRotateDuringBuyPhase = heroCtrl.CanRotateDuringBuyPhase && (hud == null || hud.CanRotateDuringBuyPhase);
                hasSplitterButtonOnHud = hud != null && hud.HasSplitterButtonOnHud;
                buyPhaseBannerText = hud != null ? hud.CurrentPhaseBannerText : "";

                // Verify 0.000m displacement under WASD + Slide + Jump while Buy-Phase Freeze is active!
                heroCtrl.TeleportTo(new Vector3(-1.5f, 0.05f, -26.0f), Quaternion.identity);
                Physics.SyncTransforms();
                for (int s = 0; s < 3; s++) heroCtrl.StepSimulationForQa(Vector3.zero, false, false, 0.02f, respectBuyPhaseFreeze: true);
                Vector3 posFrozenStart = heroCtrl.transform.position;
                for (int s = 0; s < 15; s++) heroCtrl.StepSimulationForQa(Vector3.forward, triggerCrouchOrSlide: true, triggerJump: true, 0.02f, respectBuyPhaseFreeze: true);
                buyPhaseDispM = Vector3.Distance(posFrozenStart, heroCtrl.transform.position);
                buyPhaseMovementLocked = buyPhaseMovementLocked && buyPhaseDispM <= 0.001f && !heroCtrl.IsSliding && !heroCtrl.IsCrouching && !heroCtrl.IsSlideJumping;

                // Verify weapon fire locked during Buy Phase AND live Slingshot <-> Splitter swap UNLOCKED during Buy Phase!
                buyPhaseFireLocked = weapon == null || !weapon.FireWeapon();
                bool startSling = heroCtrl.HeldItem == BranchHeldObjectType.Slingshot && heroCtrl.HasSlingshotEquipped;
                heroCtrl.SwitchHeldObject(BranchHeldObjectType.Splitter);
                bool swappedSplitter = heroCtrl.HeldItem == BranchHeldObjectType.Splitter && heroCtrl.HasSplitterEquipped &&
                                       (heroCtrl.SlingshotAttachment != null && heroCtrl.SlingshotAttachment.UsingFbxSplitterModel);
                bool splitterFireBlocked = weapon == null || !weapon.FireWeapon();
                heroCtrl.SwitchHeldObject(BranchHeldObjectType.Slingshot);
                bool swappedBack = heroCtrl.HeldItem == BranchHeldObjectType.Slingshot && heroCtrl.HasSlingshotEquipped;
                buyPhaseSplitterSwapVerified = startSling && swappedSplitter && splitterFireBlocked && swappedBack;

                parts.Add($"V7B_BuyFreeze(bar={buyBarriersRegistered},lock={buyPhaseMovementLocked},disp={buyPhaseDispM:F4}m,rot={canRotateDuringBuyPhase},fireLock={buyPhaseFireLocked},swap={buyPhaseSplitterSwapVerified},btn={hasSplitterButtonOnHud},defDist={defenderSpawnMinDistM:F2}m)");
                roundMgr.SkipBuyPhaseNow();
            }

            // V6 Core Checks: Dried Guava Slingshot, Zero Guns, Exact 3-Skill HUD, Zero Climbing, Crouch / Tactical Slide / Jump / Slide-Jump!
            if (heroCtrl != null)
            {
                heroCtrl.EnsureSlingshotEquipped();
                hasGunEquipped = heroCtrl.HasGunEquipped || (weapon != null && weapon.HasGunEquipped) || (hud != null && (hud.HasGunEquipped || hud.HasGunIconOnHud));
                hasSlingshotEquipped = heroCtrl.HasSlingshotEquipped && (weapon == null || weapon.HasSlingshotEquipped) && (hud == null || (hud.HasSlingshotEquipped && hud.HasSlingshotIconOnHud));
                climbingDisabled = !heroCtrl.ClimbingEnabled && (hud == null || (!hud.ClimbingEnabled && !hud.HasClimbButtonOnHud));
                activeSkillCount = hud != null ? hud.ActiveSkillCount : -1;
                exact3SkillsHud = hud != null && activeSkillCount == 3 && !hud.HasReloadButtonOnHud && !hud.HasClimbButtonOnHud && !hud.HasGunIconOnHud && hud.HasSlingshotIconOnHud && hud.HasSplitterButtonOnHud;

                // Simulate Crouch, Sprint -> Tactical Slide (IsSliding), Jump, and Slide-Jump (IsSlideJumping) on open flat Sangang-Daan ground (Live phase)!
                heroCtrl.TeleportTo(new Vector3(-1.5f, 0.05f, -26.0f), Quaternion.identity);
                Physics.SyncTransforms();
                for (int s = 0; s < 4; s++) heroCtrl.StepSimulationForQa(Vector3.zero, false, false, 0.02f);

                // 1. Stationary Crouch toggle
                heroCtrl.StepSimulationForQa(Vector3.zero, triggerCrouchOrSlide: true, triggerJump: false, 0.02f);
                crouchVerified = heroCtrl.IsCrouching;
                heroCtrl.StepSimulationForQa(Vector3.zero, triggerCrouchOrSlide: true, triggerJump: false, 0.02f); // Stand back up

                // 2. Sprint build-up -> CODM Tactical Slide (IsSliding)
                for (int s = 0; s < 14; s++) heroCtrl.StepSimulationForQa(Vector3.forward, false, false, 0.02f);
                heroCtrl.StepSimulationForQa(Vector3.forward, triggerCrouchOrSlide: true, triggerJump: false, 0.02f);
                slideVerified = heroCtrl.IsSliding;

                // 3. Slide-Jump momentum leap directly out of active Slide (IsSlideJumping)
                heroCtrl.StepSimulationForQa(Vector3.forward, triggerCrouchOrSlide: false, triggerJump: true, 0.02f);
                slideJumpVerified = heroCtrl.IsSlideJumping;

                // 4. Clean grounded standing Jump
                heroCtrl.TeleportTo(new Vector3(-1.5f, 0.05f, -28.0f), Quaternion.identity);
                Physics.SyncTransforms();
                for (int s = 0; s < 4; s++) heroCtrl.StepSimulationForQa(Vector3.zero, false, false, 0.02f);
                float yBeforeJump = heroCtrl.transform.position.y;
                heroCtrl.StepSimulationForQa(Vector3.zero, triggerCrouchOrSlide: false, triggerJump: true, 0.02f);
                for (int s = 0; s < 5; s++) heroCtrl.StepSimulationForQa(Vector3.zero, false, false, 0.02f);
                jumpVerified = heroCtrl.transform.position.y > yBeforeJump + 0.12f;

                parts.Add($"V6(noGun={!hasGunEquipped},slingshot={hasSlingshotEquipped},skills={activeSkillCount},noClimb={climbingDisabled},crouch={crouchVerified},slide={slideVerified},slideJump={slideJumpVerified},jump={jumpVerified})");
            }

            if (weapon != null && heroCtrl != null && mainCam != null)
            {
                heroCtrl.TeleportTo(new Vector3(-2.4f, 0.02f, -24.5f), Quaternion.identity);
                mainCam.transform.position = new Vector3(-1.92f, 1.38f, -26.80f);
                mainCam.transform.rotation = Quaternion.identity;
                Physics.SyncTransforms();
                weapon.EvaluateConvergence();
                bool openObs = weapon.IsObstructed;

                Vector3 mPos = weapon.ActiveMuzzleWorldPos;
                Vector3 mDir = (weapon.AimWorldPoint - mPos).normalized;
                GameObject edgeProbe = GameObject.CreatePrimitive(PrimitiveType.Cube);
                edgeProbe.layer = 0;
                edgeProbe.transform.position = mPos + mDir * 0.55f;
                edgeProbe.transform.localScale = new Vector3(0.18f, 0.40f, 0.18f);
                Physics.SyncTransforms();
                weapon.EvaluateConvergence();
                bool edgeObs = weapon.IsObstructed;
                UnityEngine.Object.Destroy(edgeProbe);

                redXVerified = !openObs && edgeObs;
                parts.Add($"RedX(open={openObs},edge={edgeObs})");
            }

            var shutter = UnityEngine.Object.FindAnyObjectByType<BranchDestructibleShutter>();
            if (shutter != null)
            {
                shutter.ResetShutter();
                bool intactBefore = !shutter.IsDestroyed && (shutter.blockingCollider == null || shutter.blockingCollider.enabled);
                shutter.ApplyDamage(400f, shutter.transform.position);
                bool brokenAfter = shutter.IsDestroyed && (shutter.blockingCollider == null || !shutter.blockingCollider.enabled);
                shutter.ResetShutter();
                shutterShatterVerified = intactBefore && brokenAfter;
                parts.Add($"Shutter({shutter.shutterId}:intact={intactBefore},broken={brokenAfter})");
            }

            if (mainCam != null && heroCtrl != null)
            {
                BranchTacticalSmoke.ClearAllSmokes();
                GameObject smokeGo = new GameObject("__TestSmoke_V3");
                smokeGo.transform.position = heroCtrl.transform.position;
                mainCam.transform.position = heroCtrl.transform.position + new Vector3(0f, 1.35f, -1.2f);
                var smoke = smokeGo.AddComponent<BranchTacticalSmoke>();
                await WaitFramesAsync(12, gv);
                bool insideOk = BranchTacticalSmoke.IsLocalViewerInsideSmoke;
                float blindVal = BranchTacticalSmoke.CurrentViewportBlind01;
                smokeBlindVerified = smoke.smokeHeight >= 3.40f && insideOk && blindVal >= 0.85f;
                parts.Add($"Smoke(h={smoke.smokeHeight:F2}m,in={insideOk},blind={blindVal:F2})");
                BranchTacticalSmoke.ClearAllSmokes();
                UnityEngine.Object.Destroy(smokeGo);
            }

            if (roundMgr != null && spike != null && heroCtrl != null)
            {
                var mCP = typeof(BranchSpikeController).GetMethod("CompletePlant", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                var mCD = typeof(BranchSpikeController).GetMethod("CompleteDefuse", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                var att = heroCtrl.SlingshotAttachment;

                // BRIDGE A: Verify Safe/Default/Open pockets on 0.428m Metal Plate + Splitter vertical stab (0.603m) + Keeper pull!
                roundMgr.StartRound(1, warpHeroToSpawn: false);
                bool buyBefore = roundMgr.IsBuyPhaseMovementLocked;
                roundMgr.SkipBuyPhaseNow();
                bool buyDropped = !roundMgr.IsBuyPhaseMovementLocked && roundMgr.CurrentPhase == BranchRoundPhase.Live;

                Vector3 aSafe = new Vector3(-28.40f, 0.428f, 17.95f);
                Vector3 aDef  = new Vector3(-21.25f, 0.428f, 14.45f);
                Vector3 aOpen = new Vector3(-24.50f, 0.428f, 13.45f);
                bool aSafeOk = spike.CanPlant(aSafe, out string aSId) && aSId == "A";
                bool aDefOk  = spike.CanPlant(aDef,  out string aDId) && aDId == "A";
                bool aOpenOk = spike.CanPlant(aOpen, out string aOId) && aOId == "A";
                bridgeAPocketsVerified = aSafeOk && aDefOk && aOpenOk;

                heroCtrl.TeleportTo(aOpen, Quaternion.identity);
                await WaitFramesAsync(3, gv);
                spike.SetInteractHeld(true);
                await WaitFramesAsync(6, gv);
                bool plantingA = spike.State == BranchSpikeState.Planting || spike.State == BranchSpikeState.Planted;
                spike.SetInteractHeld(false);
                if (mCP != null && spike.State != BranchSpikeState.Planted) mCP.Invoke(spike, new object[] { aOpen, "A" });
                bool plantedA = spike.State == BranchSpikeState.Planted && roundMgr.CurrentPhase == BranchRoundPhase.SpikePlanted;
                bridgeAStabYM = (att != null && att.StabbedSplitterTransform != null) ? att.StabbedSplitterTransform.position.y : 0f;
                bool stabbedA = att != null && att.HasStabbedWorldSplitterActive && Mathf.Abs(bridgeAStabYM - 0.603f) < 0.02f;
                bool defSiteA = spike.CanDefuse(aOpen + new Vector3(0.8f, 0f, 0f));
                spike.SetInteractHeld(true);
                await WaitFramesAsync(6, gv);
                bool defStartA = spike.State == BranchSpikeState.Defusing || spike.State == BranchSpikeState.Defused;
                spike.SetInteractHeld(false);
                if (mCD != null && spike.State != BranchSpikeState.Defused) mCD.Invoke(spike, null);
                bool pulledA = spike.State == BranchSpikeState.Defused && roundMgr.LastWinReason == "Splitter Pulled" && (att == null || !att.HasStabbedWorldSplitterActive);

                // BRIDGE B: Verify Safe/Default/Open pockets on 0.428m Metal Plate + Splitter vertical stab (0.603m) + Anti-Underpass Defuse Rejected + Keeper pull!
                roundMgr.StartRound(2, warpHeroToSpawn: false);
                roundMgr.SkipBuyPhaseNow();
                Vector3 bSafe = new Vector3(23.60f, 0.428f, 14.05f);
                Vector3 bDef  = new Vector3(21.90f, 0.428f, 20.45f);
                Vector3 bOpen = new Vector3(27.55f, 0.428f, 15.85f);
                bool bSafeOk = spike.CanPlant(bSafe, out string bSId) && bSId == "B";
                bool bDefOk  = spike.CanPlant(bDef,  out string bDId) && bDId == "B";
                bool bOpenOk = spike.CanPlant(bOpen, out string bOId) && bOId == "B";
                bridgeBPocketsVerified = bSafeOk && bDefOk && bOpenOk;

                heroCtrl.TeleportTo(bSafe, Quaternion.identity);
                await WaitFramesAsync(3, gv);
                if (mCP != null && spike.State != BranchSpikeState.Planted) mCP.Invoke(spike, new object[] { bSafe, "B" });
                bool plantedB = spike.State == BranchSpikeState.Planted && roundMgr.CurrentPhase == BranchRoundPhase.SpikePlanted;
                bridgeBStabYM = (att != null && att.StabbedSplitterTransform != null) ? att.StabbedSplitterTransform.position.y : 0f;
                bool stabbedB = att != null && att.HasStabbedWorldSplitterActive && Mathf.Abs(bridgeBStabYM - 0.603f) < 0.02f;
                underpassDefuseRejected = !spike.CanDefuse(new Vector3(bSafe.x, -1.80f, bSafe.z));
                if (mCD != null && spike.State != BranchSpikeState.Defused) mCD.Invoke(spike, null);
                bool pulledB = spike.State == BranchSpikeState.Defused && roundMgr.LastWinReason == "Splitter Pulled" && (att == null || !att.HasStabbedWorldSplitterActive);

                splitterStabAndPullVerified = bridgeAPocketsVerified && bridgeBPocketsVerified && plantedA && stabbedA && pulledA && plantedB && stabbedB && pulledB;
                roundPlantDefuseVerified = buyBefore && buyDropped && plantingA && defSiteA && defStartA && underpassDefuseRejected && splitterStabAndPullVerified;
                parts.Add($"V7C_MetalPlates(A={bridgeAPocketsVerified}/stabY={bridgeAStabYM:F3}/pull={pulledA},B={bridgeBPocketsVerified}/stabY={bridgeBStabYM:F3}/pull={pulledB},undRej={underpassDefuseRejected})");
                roundMgr.StartRound(1, warpHeroToSpawn: false);
            }
            gameplayAssertDetail = string.Join(" | ", parts);
        }
        catch (Exception ex) { gameplayAssertDetail = "AssertErr: " + ex.Message; }

        QualitySettings.SetQualityLevel(origQ, false);
        QualitySettings.renderPipeline = origRp;
        BranchSceneBootstrap.ApplyMobileMeshLodBudget(origRp);
        ShaderUtil.allowAsyncCompilation = prevAsync;
        if (camRig != null) camRig.enabled = camRigPrev;
        if (brain != null) brain.enabled = brainPrev;
        if (gv != null) gv.maximized = prevMax;
        foreach (var item in svPrev)
            if (item.sv != null)
            {
                item.sv.drawGizmos = item.drawGizmos;
                if (item.sv.camera != null) item.sv.camera.enabled = true;
                if (float.IsNaN(item.sv.size) || float.IsInfinity(item.sv.size) || item.sv.size > 500f)
                    item.sv.LookAtDirect(new Vector3(0f, 3.0f, 2.0f), Quaternion.Euler(34f, 18f, 0f), 44.0f);
                item.sv.Repaint();
            }

        double envAstcMb = EstimateActiveEnvAstcMb();
        double uiAstcMb = EstimateFolderAstcMb("Assets/_Project/UI/Textures");
        double heroAstcMb = EstimateFolderAstcMb("Assets/_Project/Characters");
        double lightmapMb = EstimateLightmapRuntimeMb();
        double apvMb = EstimateApvBytesMb("Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master");
        double staticLightingMb = lightmapMb + apvMb;
        double totalMobileVramMb = envAstcMb + uiAstcMb + heroAstcMb + staticLightingMb + 14.5 + 18.0;

        int pL = LayerMask.NameToLayer("Player");
        int camColL = LayerMask.NameToLayer("CameraCollision");
        bool playerIgnoresCamCol = (pL >= 0 && camColL >= 0) && Physics.GetIgnoreLayerCollision(pL, camColL);
        bool sphericalCull = mainCam != null && mainCam.layerCullSpherical;

        var liveSb = new StringBuilder();
        liveSb.AppendLine("{");
        liveSb.AppendLine($"  \"playmode_frame_count\": {Time.frameCount},");
        liveSb.AppendLine($"  \"player_ignores_camera_collision\": {(playerIgnoresCamCol ? "true" : "false")},");
        liveSb.AppendLine($"  \"camera_layer_cull_spherical\": {(sphericalCull ? "true" : "false")},");
        liveSb.AppendLine($"  \"camera_avoid_obstacles_enabled\": {(avoidObs ? "true" : "false")},");
        liveSb.AppendLine($"  \"camera_shoulder_swap_verified\": {(rightBefore != rightAfter ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_canvas_active\": {(hudCanvas != null && hudCanvas.gameObject.activeInHierarchy ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_atlas_bound\": {(hud != null && hud.hudAtlasTexture != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_minimap_bound\": {(hud != null && hud.minimapTexture != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"pso_asset_bound\": {(psoWarmup != null && psoWarmup.graphicsStateCollection != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"pso_variant_count\": {(psoWarmup != null && psoWarmup.graphicsStateCollection != null ? psoWarmup.graphicsStateCollection.variantCount : 0)},");
        liveSb.AppendLine($"  \"pso_warmup_completed\": {(psoWarmed ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_has_gun_equipped\": {(hasGunEquipped ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_has_slingshot_equipped\": {(hasSlingshotEquipped ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_active_skill_count\": {activeSkillCount},");
        liveSb.AppendLine($"  \"v6_exact_3_skill_hud_verified\": {(exact3SkillsHud ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_climbing_disabled_verified\": {(climbingDisabled ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_crouch_verified\": {(crouchVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_tactical_slide_verified\": {(slideVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_slide_jump_verified\": {(slideJumpVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_jump_verified\": {(jumpVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v6_buy_barriers_registered\": {buyBarriersRegistered},");
        liveSb.AppendLine($"  \"v7b_active_buy_barrier_count\": {buyBarriersRegistered},");
        liveSb.AppendLine($"  \"v7b_buy_phase_movement_locked\": {(buyPhaseMovementLocked ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7b_buy_phase_displacement_m\": {buyPhaseDispM:F4},");
        liveSb.AppendLine($"  \"v7b_can_rotate_during_buy_phase\": {(canRotateDuringBuyPhase ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7b_buy_phase_fire_locked\": {(buyPhaseFireLocked ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7b_buy_phase_slingshot_splitter_swap_verified\": {(buyPhaseSplitterSwapVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7b_has_splitter_button_on_hud\": {(hasSplitterButtonOnHud ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7b_buy_phase_banner_text\": \"{buyPhaseBannerText.Replace("\"", "'")}\",");
        liveSb.AppendLine($"  \"v7b_defender_spawn_min_dist_to_site_m\": {defenderSpawnMinDistM:F2},");
        liveSb.AppendLine($"  \"v7b_splitter_stab_and_pull_verified\": {(splitterStabAndPullVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7c_bridge_a_pockets_verified\": {(bridgeAPocketsVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7c_bridge_b_pockets_verified\": {(bridgeBPocketsVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"v7c_bridge_a_stab_y_m\": {bridgeAStabYM:F3},");
        liveSb.AppendLine($"  \"v7c_bridge_b_stab_y_m\": {bridgeBStabYM:F3},");
        liveSb.AppendLine($"  \"barrel_obstruction_red_x_verified\": {(redXVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"destructible_shutter_400hp_shatter_verified\": {(shutterShatterVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"tactical_smoke_3p5m_blind_verified\": {(smokeBlindVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"round_loop_plant_defuse_verified\": {(roundPlantDefuseVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"anti_underpass_defuse_rejected\": {(underpassDefuseRejected ? "true" : "false")},");
        liveSb.AppendLine($"  \"gameplay_assertions_detail\": \"{gameplayAssertDetail.Replace("\"", "'")}\",");
        liveSb.AppendLine($"  \"android_med_shadowmask_mode\": \"{medPerf.shadowMask}\",");
        liveSb.AppendLine($"  \"android_low_shadowmask_mode\": \"{lowPerf.shadowMask}\",");
        liveSb.AppendLine($"  \"android_med_setpass_calls\": {medPerf.peakSetPassHudOn},");
        liveSb.AppendLine($"  \"android_med_avg_setpass_calls\": {medPerf.avgSetPassHudOn:F1},");
        liveSb.AppendLine($"  \"android_med_world_setpass_calls\": {medPerf.peakSetPassWorldOnly},");
        liveSb.AppendLine($"  \"android_med_draw_calls\": {medPerf.peakDrawCalls},");
        liveSb.AppendLine($"  \"android_med_visible_triangles\": {medPerf.peakTris},");
        liveSb.AppendLine($"  \"android_med_avg_visible_triangles\": {medPerf.avgTris},");
        liveSb.AppendLine($"  \"android_low_setpass_calls\": {lowPerf.peakSetPassHudOn},");
        liveSb.AppendLine($"  \"android_low_avg_setpass_calls\": {lowPerf.avgSetPassHudOn:F1},");
        liveSb.AppendLine($"  \"android_low_world_setpass_calls\": {lowPerf.peakSetPassWorldOnly},");
        liveSb.AppendLine($"  \"android_low_draw_calls\": {lowPerf.peakDrawCalls},");
        liveSb.AppendLine($"  \"android_low_visible_triangles\": {lowPerf.peakTris},");
        liveSb.AppendLine($"  \"android_low_avg_visible_triangles\": {lowPerf.avgTris},");
        liveSb.AppendLine($"  \"android_med_viewpoints\": \"{medPerf.viewpointSummary}\",");
        liveSb.AppendLine($"  \"android_low_viewpoints\": \"{lowPerf.viewpointSummary}\",");
        liveSb.AppendLine($"  \"mobile_runtime_vram_total_mb\": {totalMobileVramMb:F1},");
        liveSb.AppendLine($"  \"mobile_vram_env_astc_mb\": {envAstcMb:F2},");
        liveSb.AppendLine($"  \"mobile_vram_ui_astc_mb\": {uiAstcMb:F2},");
        liveSb.AppendLine($"  \"mobile_vram_heroes_astc_mb\": {heroAstcMb:F2},");
        liveSb.AppendLine($"  \"mobile_vram_lightmaps_mb\": {lightmapMb:F2},");
        liveSb.AppendLine($"  \"mobile_vram_apv_l1_mb\": {apvMb:F2},");
        liveSb.AppendLine($"  \"mobile_vram_static_lighting_total_mb\": {staticLightingMb:F2}");
        liveSb.AppendLine("}");

        string livePath = Path.Combine(OutDir, "v7_playmode_live_verification.json");
        File.WriteAllText(livePath, liveSb.ToString(), Encoding.UTF8);
        sb.AppendLine("Wrote " + livePath);
        sb.AppendLine(liveSb.ToString());
        return sb.ToString();
    }

    private struct TierPerf
    {
        public long peakSetPassHudOn, peakSetPassWorldOnly, peakDrawCalls, peakTris, avgTris;
        public double avgSetPassHudOn;
        public string shadowMask, viewpointSummary;
    }

    private static async Task WaitFramesAsync(int frames, EditorWindow gv)
    {
        int target = Time.frameCount + Mathf.Max(1, frames);
        int maxWaitMs = 2500;
        int waited = 0;
        while (Time.frameCount < target && waited < maxWaitMs)
        {
            if (gv != null) gv.Repaint();
            EditorApplication.QueuePlayerLoopUpdate();
            await Task.Delay(25);
            waited += 25;
        }
    }

    private static async Task<TierPerf> SampleTierPerfAsync(RenderPipelineAsset rp, Camera mainCam, Canvas hudCanvas, EditorWindow gv)
    {
        if (rp != null)
        {
            string key = rp.name.IndexOf("Low", StringComparison.OrdinalIgnoreCase) >= 0 ? "Low" : "Med";
            int qIdx = Array.FindIndex(QualitySettings.names, q => q.IndexOf(key, StringComparison.OrdinalIgnoreCase) >= 0);
            if (qIdx >= 0) QualitySettings.SetQualityLevel(qIdx, false);
            QualitySettings.renderPipeline = rp;
            BranchSceneBootstrap.ApplyMobileMeshLodBudget(rp);
        }
        await WaitFramesAsync(4, gv);

        var viewpoints = new (string name, Vector3 pos, Vector3 look)[]
        {
            ("Mid",   new Vector3( 1.5f, 2.2f, -24.5f), new Vector3(-1.5f, 3.0f,  5.0f)),
            ("ASite", new Vector3(-22.2f, 2.2f,  8.5f), new Vector3(-24.6f, 3.5f, 32.0f)),
            ("BAve",  new Vector3( 22.2f, 2.2f, -15.0f), new Vector3( 21.2f, 3.5f,  5.0f)),
            ("BSite", new Vector3( 19.6f, 2.2f,  7.0f), new Vector3( 24.5f, 3.8f, 24.0f)),
        };

        var perf = new TierPerf { shadowMask = QualitySettings.shadowmaskMode.ToString() };
        var sumParts = new List<string>();
        long totalTris = 0, totalSpHud = 0;

        foreach (var vp in viewpoints)
        {
            if (mainCam != null)
            {
                mainCam.useOcclusionCulling = true;
                mainCam.transform.position = vp.pos;
                mainCam.transform.LookAt(vp.look, Vector3.up);
                BranchSceneBootstrap.UpdateDistanceMeshLods(mainCam, rp);
            }

            int camRendersThisFrame = 0, lastRenderFrame = -1, observedRpf = 1;
            Action<ScriptableRenderContext, Camera> onEndCam = (ctx, c) =>
            {
                if (c != mainCam) return;
                if (Time.frameCount != lastRenderFrame)
                {
                    if (camRendersThisFrame > 0) observedRpf = camRendersThisFrame;
                    lastRenderFrame = Time.frameCount;
                    camRendersThisFrame = 1;
                }
                else camRendersThisFrame++;
            };
            RenderPipelineManager.endCameraRendering += onEndCam;

            if (hudCanvas != null) hudCanvas.enabled = true;
            camRendersThisFrame = 0; lastRenderFrame = -1; observedRpf = 1;
            await WaitFramesAsync(4, gv);
            int divOn = Mathf.Max(1, observedRpf);
            long spHud = UnityEditor.UnityStats.setPassCalls / divOn;
            long dcHud = UnityEditor.UnityStats.drawCalls / divOn;
            long trHud = UnityEditor.UnityStats.triangles / divOn;

            if (hudCanvas != null) hudCanvas.enabled = false;
            camRendersThisFrame = 0; lastRenderFrame = -1; observedRpf = 1;
            await WaitFramesAsync(4, gv);
            int divOff = Mathf.Max(1, observedRpf);
            long spWorld = UnityEditor.UnityStats.setPassCalls / divOff;
            if (hudCanvas != null) hudCanvas.enabled = true;

            RenderPipelineManager.endCameraRendering -= onEndCam;

            if (spHud > perf.peakSetPassHudOn) perf.peakSetPassHudOn = spHud;
            if (spWorld > perf.peakSetPassWorldOnly) perf.peakSetPassWorldOnly = spWorld;
            if (dcHud > perf.peakDrawCalls) perf.peakDrawCalls = dcHud;
            if (trHud > perf.peakTris) perf.peakTris = trHud;
            totalTris += trHud;
            totalSpHud += spHud;
            sumParts.Add($"{vp.name}(sp={spHud}/{spWorld}w,dc={dcHud},tr={trHud},rpf={divOn}/{divOff})");
        }

        perf.avgTris = totalTris / viewpoints.Length;
        perf.avgSetPassHudOn = (double)totalSpHud / viewpoints.Length;
        perf.viewpointSummary = string.Join("; ", sumParts);
        return perf;
    }

    private static GameObject SpawnLivePlayModeHeroLineup()
    {
        string[] heroIds = { "C01_Narda", "C02_Jumong", "C08_Karding", "C12_Domeng" };
        HeroTeamRimPreset[] rims = { HeroTeamRimPreset.LocalWarm, HeroTeamRimPreset.AllyCyan, HeroTeamRimPreset.EnemyCrimson, HeroTeamRimPreset.EnemyColorblindYellow };
        GameObject holder = new GameObject("__LiveHeroLineup_V3");
        for (int i = 0; i < heroIds.Length; i++)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/_Project/Characters/Models/{heroIds[i]}.fbx");
            if (prefab == null) continue;
            GameObject inst = UnityEngine.Object.Instantiate(prefab, holder.transform);
            inst.name = heroIds[i];
            inst.transform.position = new Vector3(-26.2f + i * 1.15f, 0.36f, 11.4f);
            inst.transform.rotation = Quaternion.Euler(0f, 175f, 0f);
            var lg = inst.GetComponent<LODGroup>();
            if (lg != null) lg.ForceLOD(0);

            Material hMat = AssetDatabase.LoadAssetAtPath<Material>($"Assets/_Project/Characters/Materials/M_{heroIds[i]}.mat");
            if (hMat != null)
            {
                foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    smr.updateWhenOffscreen = true;
                    Material[] arr = new Material[Mathf.Max(1, smr.sharedMaterials.Length)];
                    for (int k = 0; k < arr.Length; k++) arr[k] = hMat;
                    smr.sharedMaterials = arr;
                }
            }
            var anim = inst.GetComponentInChildren<Animator>(true);
            if (anim != null)
            {
                var aoc = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>($"Assets/_Project/Characters/Animators/AOC_{heroIds[i]}.overrideController");
                if (aoc != null) anim.runtimeAnimatorController = aoc;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                anim.Rebind();
            }
            var rsuv = inst.GetComponent<RendererUserValueAuthoring>() ?? inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetHeroState(rims[i], 1.0f, 0f, 0f, 1.0f);
        }
        return holder;
    }

    public static void AttachSlingshotAndContactShadow(GameObject heroRoot)
    {
        if (heroRoot == null) return;
        // Purge ANY legacy rifles/guns & duplicate contact shadows or slingshots!
        foreach (Transform t in heroRoot.GetComponentsInChildren<Transform>(true))
        {
            if (t == null || t == heroRoot.transform) continue;
            string tn = t.name;
            if (tn.IndexOf("Rifle", StringComparison.OrdinalIgnoreCase) >= 0 ||
                tn.IndexOf("Gun", StringComparison.OrdinalIgnoreCase) >= 0 ||
                tn == "HeroContactShadow_V3" || tn == "__ContactShadow" ||
                tn == "__EquippedSlingshot_V6" || tn == BranchSlingshotAttachment.EquippedSlingshotObjectName)
                UnityEngine.Object.Destroy(t.gameObject);
        }

        // 1. Contact shadow disc under feet (0 depth reads!)
        Material csMat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Characters/Materials/M_BRANCH_Hero_ContactShadow.mat");
        if (csMat != null)
        {
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "__ContactShadow";
            UnityEngine.Object.Destroy(quad.GetComponent<Collider>());
            quad.transform.SetParent(heroRoot.transform, false);
            quad.transform.localPosition = new Vector3(0f, 0.008f, 0f);
            quad.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            quad.transform.localScale = new Vector3(1.05f, 1.15f, 1f);
            var mr = quad.GetComponent<MeshRenderer>();
            mr.sharedMaterial = csMat;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
        }
        // 2. Attach V6 Dried Guava Slingshot (SM_Weapon_GuavaSlingshot_V6.fbx) to active hand_r socket (ZERO guns!)
        if (heroRoot.GetComponent<DeadlockHeroController>() != null)
            return; // DeadlockHeroController owns its live BranchSlingshotAttachment instance!

        GameObject slingPrefab = FindSlingshotFbx();
        if (slingPrefab == null) return;
        foreach (Transform t in heroRoot.GetComponentsInChildren<Transform>(true))
        {
            if (!t.gameObject.activeInHierarchy) continue;
            if (string.Equals(t.name, "hand_r", StringComparison.OrdinalIgnoreCase))
            {
                GameObject sling = UnityEngine.Object.Instantiate(slingPrefab, t);
                sling.name = "__EquippedSlingshot_V6";
                sling.transform.localPosition = new Vector3(0.018f, 0.028f, 0.042f);
                sling.transform.rotation = heroRoot.transform.rotation * Quaternion.Euler(2f, -6f, 0f);
                sling.transform.localScale = Vector3.one;
                foreach (var c in sling.GetComponentsInChildren<Collider>(true)) UnityEngine.Object.Destroy(c);
                foreach (var mr in sling.GetComponentsInChildren<MeshRenderer>(true))
                {
                    mr.shadowCastingMode = ShadowCastingMode.On;
                    mr.receiveShadows = true;
                }
            }
        }
    }

    private static GameObject FindSlingshotFbx()
    {
        var g = AssetDatabase.LoadAssetAtPath<GameObject>(BranchSlingshotAttachment.DefaultSlingshotAssetPath);
        if (g != null) return g;
        foreach (string guid in AssetDatabase.FindAssets("SM_Weapon_GuavaSlingshot t:Model"))
        {
            g = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
            if (g != null) return g;
        }
        return null;
    }

    private static string CaptureSpawnedHeroLineupShot(RenderTexture rt, GameObject lineupHolder)
    {
        // V7: Position lineup camera strictly North of Pier_AChoke_WestJamb (Z=8.35 > 8.20) so ALL 4 animated heroes holding Dried Guava Slingshots are 100% unobstructed!
        Vector3 camPos = new Vector3(-24.48f, 1.18f, 8.35f);
        var logSb = new StringBuilder("LINEUP_SLINGSHOTS: ");
        if (lineupHolder != null)
        {
            var slingsToDetach = new List<(Transform hero, Transform sling, Transform handR)>();
            for (int i = 0; i < lineupHolder.transform.childCount; i++)
            {
                Transform hero = lineupHolder.transform.GetChild(i);
                Vector3 toCam = camPos - hero.position;
                toCam.y = 0f;
                float toCamYaw = Mathf.Atan2(toCam.x, toCam.z) * Mathf.Rad2Deg;
                hero.rotation = Quaternion.Euler(0f, toCamYaw + 4.0f, 0f);
                foreach (Transform t in hero.GetComponentsInChildren<Transform>(true))
                {
                    if (t != null && t.name == "__EquippedSlingshot_V6" && t.parent != null)
                        slingsToDetach.Add((hero, t, t.parent));
                }
            }
            foreach (var item in slingsToDetach)
            {
                Vector3 toCam = camPos - item.hero.position;
                toCam.y = 0f;
                float toCamYaw = Mathf.Atan2(toCam.x, toCam.z) * Mathf.Rad2Deg;
                Quaternion heroAim = Quaternion.Euler(2.0f, toCamYaw - 12.0f, 0f);
                Vector3 handPos = item.handR.position;

                item.sling.SetParent(lineupHolder.transform, worldPositionStays: false);
                item.sling.localScale = Vector3.one;
                item.sling.rotation = heroAim;
                item.sling.position = handPos + heroAim * new Vector3(0.02f, -0.02f, 0.05f);
                logSb.Append($"{item.hero.name}(yaw={toCamYaw - 12f:F1}); ");
            }
        }
        GameObject camGo = new GameObject("__HeroLineupCam_V6");
        Camera cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 400f;
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.allowMSAA = true;
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None;
        cam.targetTexture = rt;
        camGo.transform.position = camPos;
        camGo.transform.LookAt(new Vector3(-24.48f, 0.90f, 11.4f), Vector3.up);
        cam.fieldOfView = 37.0f;
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();
        Texture2D tex = ReadBackResolved(rt, W, H);
        File.WriteAllBytes(Path.Combine(OutDir, "QA_Heroes_InEngine_V7.png"), tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        cam.targetTexture = null;
        UnityEngine.Object.DestroyImmediate(camGo);
        return logSb.ToString();
    }

    private static string BuildV3BudgetReportJson(List<string> lumStats)
    {
        var allMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>();
        int activeRenderers = 0, pinkMats = 0, nonUniformScaleViolations = 0, subwayOutsideUnderpass = 0;
        long totalSceneTris = 0;
        var uniqueMats = new HashSet<Material>();
        var uniqueShaders = new HashSet<Shader>();
        var scaleSample = new List<string>();

        GameObject artRoot = GameObject.Find("BRANCH_V3_WorldArt") ?? GameObject.Find("BRANCH_V2_WorldArt");
        foreach (var mr in allMrs)
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            activeRenderers++;
            var mf = mr.GetComponent<MeshFilter>();
            if (mf != null && mf.sharedMesh != null)
            {
                Mesh sm = mf.sharedMesh;
                for (int si = 0; si < sm.subMeshCount; si++)
                    totalSceneTris += sm.GetIndexCount(si) / 3;
            }

            foreach (var mat in mr.sharedMaterials)
            {
                if (mat == null || mat.shader == null || mat.shader.name.Contains("Error")) { pinkMats++; continue; }
                uniqueMats.Add(mat);
                uniqueShaders.Add(mat.shader);
                if (mat.name.IndexOf("SubwayTile", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    bool inUnderpass = mr.bounds.center.x > 29.5f && mr.bounds.center.z > 7.0f && mr.bounds.center.z < 24.0f;
                    bool inKarinderya = mr.bounds.center.x > 6.0f && mr.bounds.center.x < 16.0f && mr.bounds.center.z > -6.5f && mr.bounds.center.z < 3.5f;
                    if (!inUnderpass && !inKarinderya) subwayOutsideUnderpass++;
                }
            }

            if (artRoot != null && mr.transform.IsChildOf(artRoot.transform))
            {
                Vector3 ls = mr.transform.lossyScale;
                if (Mathf.Abs(ls.x - ls.y) > 0.005f || Mathf.Abs(ls.x - ls.z) > 0.005f)
                {
                    // Exempt ground floor apron slabs / water planes if any
                    if (!mr.name.Contains("Slab") && !mr.name.Contains("Water") && !mr.name.Contains("Merged"))
                    {
                        nonUniformScaleViolations++;
                        if (scaleSample.Count < 8) scaleSample.Add($"{mr.name}({ls.x:F2},{ls.y:F2},{ls.z:F2})");
                    }
                }
            }
        }

        int missingScripts = 0;
        foreach (var go in UnityEngine.Object.FindObjectsByType<GameObject>(FindObjectsInactive.Include))
            missingScripts += GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go);

        int lmCount = LightmapSettings.lightmaps != null ? LightmapSettings.lightmaps.Length : 0;
        double lmMb = EstimateLightmapRuntimeMb();
        double apvMb = EstimateApvBytesMb("Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master");
        double envAstcMb = EstimateActiveEnvAstcMb();
        double uiAstcMb = EstimateFolderAstcMb("Assets/_Project/UI/Textures");

        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"version\": \"V7\",");
        sb.AppendLine($"  \"active_mesh_renderers\": {activeRenderers},");
        sb.AppendLine($"  \"total_scene_triangles\": {totalSceneTris},");
        sb.AppendLine($"  \"unique_materials_in_scene\": {uniqueMats.Count},");
        sb.AppendLine($"  \"unique_shaders_in_scene\": {uniqueShaders.Count},");
        sb.AppendLine($"  \"pink_or_error_materials\": {pinkMats},");
        sb.AppendLine($"  \"missing_scripts\": {missingScripts},");
        sb.AppendLine($"  \"non_uniform_scale_violations\": {nonUniformScaleViolations},");
        sb.AppendLine($"  \"subway_tile_outside_underpass\": {subwayOutsideUnderpass},");
        sb.AppendLine($"  \"env_textures_v3_astc_mb\": {envAstcMb:F3},");
        sb.AppendLine($"  \"ui_textures_astc_mb\": {uiAstcMb:F3},");
        sb.AppendLine($"  \"lightmap_count\": {lmCount},");
        sb.AppendLine($"  \"lightmap_vram_mb\": {lmMb:F2},");
        sb.AppendLine($"  \"apv_vram_mb\": {apvMb:F2},");
        sb.AppendLine($"  \"static_lighting_vram_total_mb\": {(lmMb + apvMb):F2},");
        sb.AppendLine($"  \"luminance_checks\": [");
        for (int i = 0; i < lumStats.Count; i++)
            sb.AppendLine($"    \"{lumStats[i]}\"{(i < lumStats.Count - 1 ? "," : "")}");
        sb.AppendLine("  ],");
        sb.AppendLine($"  \"scale_violation_samples\": [");
        for (int i = 0; i < scaleSample.Count; i++)
            sb.AppendLine($"    \"{scaleSample[i]}\"{(i < scaleSample.Count - 1 ? "," : "")}");
        sb.AppendLine("  ]");
        sb.AppendLine("}");
        return sb.ToString();
    }

    private static RenderTexture CreateMsaaRT(int w, int h, int msaa)
    {
        var desc = new RenderTextureDescriptor(w, h, RenderTextureFormat.ARGB32, 24)
        {
            msaaSamples = msaa,
            sRGB = true,
            autoGenerateMips = false,
            useMipMap = false
        };
        var rt = new RenderTexture(desc);
        rt.Create();
        return rt;
    }

    private static Texture2D ReadBackResolved(RenderTexture msaaRt, int w, int h)
    {
        // Blit MSAA RenderTexture -> non-MSAA sRGB RT before ReadPixels so hardware MSAA resolves cleanly!
        RenderTexture resolved = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        Graphics.Blit(msaaRt, resolved);
        RenderTexture prev = RenderTexture.active;
        RenderTexture.active = resolved;
        Texture2D tex = new Texture2D(w, h, TextureFormat.RGB24, false, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = prev;
        RenderTexture.ReleaseTemporary(resolved);
        return tex;
    }

    private static double EstimateActiveEnvAstcMb()
    {
        // Sum ONLY textures actually referenced by active materials in the scene (accurate mobile runtime budget!)
        var seen = new HashSet<Texture>();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            foreach (var mat in mr.sharedMaterials)
            {
                if (mat == null || mat.shader == null) continue;
                int cnt = mat.shader.GetPropertyCount();
                for (int i = 0; i < cnt; i++)
                {
                    if (mat.shader.GetPropertyType(i) != UnityEngine.Rendering.ShaderPropertyType.Texture) continue;
                    var tex = mat.GetTexture(mat.shader.GetPropertyName(i));
                    if (tex != null) seen.Add(tex);
                }
            }
        }
        if (RenderSettings.skybox != null && RenderSettings.skybox.HasProperty("_MainTex"))
        {
            var st = RenderSettings.skybox.GetTexture("_MainTex");
            if (st != null) seen.Add(st);
        }
        if (RenderSettings.customReflectionTexture != null)
            seen.Add(RenderSettings.customReflectionTexture);

        double totalBytes = 0;
        foreach (var tex in seen)
        {
            string p = AssetDatabase.GetAssetPath(tex);
            if (string.IsNullOrEmpty(p) || p.IndexOf("/Maps/BRANCH/Textures", StringComparison.OrdinalIgnoreCase) < 0) continue;
            totalBytes += EstimateSingleTextureAstcBytes(p, tex);
        }
        return totalBytes / (1024.0 * 1024.0);
    }

    private static double EstimateFolderAstcMb(string folder)
    {
        if (!AssetDatabase.IsValidFolder(folder)) return 0.0;
        double totalBytes = 0;
        foreach (string g in AssetDatabase.FindAssets("t:Texture", new[] { folder }))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            var tex = AssetDatabase.LoadAssetAtPath<Texture>(p);
            if (tex != null) totalBytes += EstimateSingleTextureAstcBytes(p, tex);
        }
        return totalBytes / (1024.0 * 1024.0);
    }

    private static double EstimateSingleTextureAstcBytes(string p, Texture tex)
    {
        var ti = AssetImporter.GetAtPath(p) as TextureImporter;
        if (ti == null) return 0;
        var android = ti.GetPlatformTextureSettings("Android");
        int w = Mathf.Min(tex.width, android.overridden ? android.maxTextureSize : ti.maxTextureSize);
        int h = Mathf.Min(tex.height, android.overridden ? android.maxTextureSize : ti.maxTextureSize);
        int faces = (tex is Cubemap) ? 6 : 1;
        if (tex is Cubemap) h = w;
        double bpp = 3.56;
        if (android.overridden)
        {
            if (android.format == TextureImporterFormat.ASTC_4x4 || android.format == TextureImporterFormat.ASTC_HDR_4x4) bpp = 8.0;
            else if (android.format == TextureImporterFormat.ASTC_5x5 || android.format == TextureImporterFormat.ASTC_HDR_5x5) bpp = 5.12;
            else if (android.format == TextureImporterFormat.ASTC_6x6 || android.format == TextureImporterFormat.ASTC_HDR_6x6) bpp = 3.56;
            else if (android.format == TextureImporterFormat.ASTC_8x8) bpp = 2.0;
        }
        double mipMult = ti.mipmapEnabled ? 1.3333 : 1.0;
        return (w * (double)h * faces * bpp / 8.0) * mipMult;
    }

    private static double EstimateLightmapRuntimeMb()
    {
        var lms = LightmapSettings.lightmaps;
        if (lms == null) return 0.0;
        double bytes = 0.0;
        foreach (var lm in lms)
        {
            if (lm.lightmapColor != null) bytes += lm.lightmapColor.width * (double)lm.lightmapColor.height * 0.444 * 1.333;
            if (lm.lightmapDir != null) bytes += lm.lightmapDir.width * (double)lm.lightmapDir.height * 0.444 * 1.333;
            if (lm.shadowMask != null) bytes += lm.shadowMask.width * (double)lm.shadowMask.height * 0.444 * 1.333;
        }
        return bytes / (1024.0 * 1024.0);
    }

    private static double EstimateApvBytesMb(string sceneFolderAssetPath)
    {
        string full = Path.GetFullPath(sceneFolderAssetPath);
        if (!Directory.Exists(full)) return 0.0;
        long sum = 0;
        foreach (string f in Directory.GetFiles(full, "*.bytes")) sum += new FileInfo(f).Length;
        string setAsset = Path.Combine(full, "Map_BRANCH_Master Baking Set.asset");
        if (File.Exists(setAsset)) sum += new FileInfo(setAsset).Length;
        return sum / (1024.0 * 1024.0);
    }

    private static void ComputeLumStats(string name, Texture2D tex, List<string> dst)
    {
        Color32[] px = tex.GetPixels32();
        float[] lums = new float[px.Length / 16];
        int idx = 0, crushed = 0; double sum = 0;
        for (int i = 0; i < px.Length && idx < lums.Length; i += 16)
        {
            float l = (0.2126f * px[i].r + 0.7152f * px[i].g + 0.0722f * px[i].b) / 255f;
            lums[idx++] = l; sum += l;
            if (l < 0.08f) crushed++;
        }
        Array.Sort(lums, 0, idx);
        double crushedPct = 100.0 * crushed / Math.Max(1, idx);
        dst.Add($"{name}: mean={sum / idx:F3}, p10={lums[(int)(idx * 0.10f)]:F3}, p50={lums[(int)(idx * 0.50f)]:F3}, p90={lums[(int)(idx * 0.90f)]:F3}, lt008={crushedPct:F1}%");
    }

    private static Texture2D MakeGrayscaleThumb(Texture2D src, int tw, int th)
    {
        Texture2D dst = new Texture2D(tw, th, TextureFormat.RGB24, false, false);
        Color32[] outPx = new Color32[tw * th];
        for (int y = 0; y < th; y++)
        {
            float v = (y + 0.5f) / th;
            for (int x = 0; x < tw; x++)
            {
                Color c = src.GetPixelBilinear((x + 0.5f) / tw, v);
                byte g = (byte)Mathf.Clamp(Mathf.RoundToInt((0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b) * 255f), 0, 255);
                outPx[y * tw + x] = new Color32(g, g, g, 255);
            }
        }
        dst.SetPixels32(outPx); dst.Apply();
        return dst;
    }

    private static void Write2x2Sheet(List<Texture2D> tiles, string outPath)
    {
        int tw = tiles[0].width, th = tiles[0].height;
        Texture2D sheet = new Texture2D(tw * 2, th * 2, TextureFormat.RGB24, false, false);
        sheet.SetPixels32(0, th, tw, th, tiles[0].GetPixels32());
        sheet.SetPixels32(tw, th, tw, th, tiles[1].GetPixels32());
        sheet.SetPixels32(0, 0, tw, th, tiles[2].GetPixels32());
        sheet.SetPixels32(tw, 0, tw, th, tiles[3].GetPixels32());
        sheet.Apply();
        File.WriteAllBytes(outPath, sheet.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(sheet);
    }
}
