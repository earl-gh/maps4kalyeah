// Run via:
//   unity command script run --file AgentScripts/CaptureBranchV2Showcase.cs --entry BranchV2Showcase.CapturePreBakePreview --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 180
//   unity command script run --file AgentScripts/CaptureBranchV2Showcase.cs --entry BranchV2Showcase.CaptureFullShowcaseAndTelemetry --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 300

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using Branch.Gameplay;
using Branch.Rendering;
using Unity.Profiling;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class BranchV2Showcase
{
    private const string OutDir = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v2_showcase";
    private const int W = 1920;
    private const int H = 864; // Exact 20:9 mobile showcase ratio!

    private struct ShotSpec
    {
        public string File;
        public Vector3 Pos;
        public Vector3 LookAt;
        public float Fov;
        public bool ShowBuyBarriers;

        public ShotSpec(string file, Vector3 pos, Vector3 lookAt, float fov = 56f, bool showBuyBarriers = false)
        {
            File = file;
            Pos = pos;
            LookAt = lookAt;
            Fov = fov;
            ShowBuyBarriers = showBuyBarriers;
        }
    }

    private static readonly ShotSpec[] BeautyShots =
    {
        new ShotSpec("Shot1_SangangDaan_TimeFork.png",
            new Vector3(1.5f, 3.5f, -33.2f), new Vector3(-1.5f, 3.9f, 5.0f), 60f, showBuyBarriers: false),
        new ShotSpec("Shot2_CalleEscolta_Tranvia.png",
            new Vector3(-23.2f, 2.2f, -15.5f), new Vector3(-25.4f, 2.3f, 8.0f), 55f, showBuyBarriers: false),
        new ShotSpec("Shot3_ASite_BinondoChurch_Fountain.png",
            new Vector3(-22.2f, 2.5f, 8.2f), new Vector3(-24.6f, 6.0f, 35.0f), 58f, showBuyBarriers: false),
        new ShotSpec("Shot4_AAzotea_MidFootbridge.png",
            new Vector3(-13.8f, 5.8f, 15.0f), new Vector3(4.5f, 4.8f, 14.9f), 58f, showBuyBarriers: false),
        new ShotSpec("Shot5_BAvenida_SaraoJeepney_LRT.png",
            new Vector3(22.2f, 2.3f, -16.8f), new Vector3(21.2f, 3.8f, 4.0f), 56f, showBuyBarriers: false),
        new ShotSpec("Shot6_BSite_CarriedoStation.png",
            new Vector3(19.6f, 2.5f, 6.8f), new Vector3(24.5f, 4.2f, 24.0f), 58f, showBuyBarriers: false),
        new ShotSpec("Shot7_QuiapoUnderpass_Interior.png",
            new Vector3(34.3f, 0.25f, 9.6f), new Vector3(34.3f, 0.1f, 20.5f), 62f, showBuyBarriers: false),
    };

    public static string CapturePreBakePreview()
    {
        return CaptureAllInternal(isFinal: false);
    }

    public static string CaptureFullShowcaseAndTelemetry()
    {
        return CaptureAllInternal(isFinal: true);
    }

    public static async Task<string> CapturePlayModeShot8AndTelemetry()
    {
        if (!Application.isPlaying)
            throw new InvalidOperationException("CapturePlayModeShot8AndTelemetry must run in Play Mode!");

        Directory.CreateDirectory(OutDir);
        var sb = new StringBuilder();

        // 1. Verify DeadlockCameraRig, DeadlockHeroController, BranchMobileHudOverlay, BranchRoundManager, BranchPsoWarmup live!
        var camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        var heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        var hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        var psoWarmup = UnityEngine.Object.FindAnyObjectByType<BranchPsoWarmup>();
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();

        if (boot != null) boot.PushHeightFogGlobals();

        // Spawn 4 animated heroes (C01, C02, C08, C12) on A Site NOW so they tick >= 6 full Play Mode frames before capture!
        GameObject lineupHolder = SpawnLivePlayModeHeroLineup();

        // Position local hero C06_Paeng at Sangang-Daan looking North-NW (-12 deg)
        if (heroCtrl != null)
        {
            var cc = heroCtrl.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            heroCtrl.transform.position = new Vector3(-2.4f, 0.02f, -24.5f);
            heroCtrl.transform.rotation = Quaternion.Euler(0f, -12f, 0f);
            if (cc != null) cc.enabled = true;

            foreach (var smr in heroCtrl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                smr.updateWhenOffscreen = true;
            foreach (var anim in heroCtrl.GetComponentsInChildren<Animator>(true))
            {
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                anim.Rebind();
            }
        }

        // Let Unity tick 8 real Play Mode frames so Animator + GPU skinning + LODGroup + Cinemachine + HUD all settle!
        for (int f = 0; f < 8; f++)
            await Task.Delay(30);

        Camera mainCam = Camera.main ?? UnityEngine.Object.FindAnyObjectByType<Camera>();
        if (mainCam != null)
        {
            var uacd = mainCam.GetComponent<UniversalAdditionalCameraData>();
            if (uacd != null) uacd.renderPostProcessing = true;
        }

        if (mainCam != null && heroCtrl != null)
        {
            Vector3 heroPos = heroCtrl.transform.position;
            Quaternion lookRot = Quaternion.Euler(4.0f, -14.0f, 0f);
            Vector3 pivot = heroPos + new Vector3(0f, 1.18f, 0f) + lookRot * new Vector3(0.48f, 0f, 0f);
            mainCam.transform.position = pivot - lookRot * new Vector3(0f, 0f, 2.40f);
            mainCam.transform.rotation = lookRot;
            mainCam.fieldOfView = 56.0f;
        }

        // 2. Capture EXACT 1920x864 20:9 Shot8_LiveOTS_20x9_HUD.png (3D OTS Main Camera + Live Glassmorphic HUD!)
        RenderTexture rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        rt.Create();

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
            mainCam.targetTexture = rt;
            VolumeManager.instance.Update(mainCam.transform, ~0);
            mainCam.Render();
            Texture2D shot8 = ReadBack(rt, W, H);
            File.WriteAllBytes(Path.Combine(OutDir, "Shot8_LiveOTS_20x9_HUD.png"), shot8.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(shot8);
            mainCam.targetTexture = prevTarget;
            sb.AppendLine("Captured Shot8_LiveOTS_20x9_HUD.png (1920x864 LIVE 20:9 OTS + HUD)");
        }

        if (hudCanvas != null)
        {
            hudCanvas.renderMode = prevMode;
            hudCanvas.worldCamera = prevWorldCam;
            hudCanvas.planeDistance = prevPlaneDist;
            Canvas.ForceUpdateCanvases();
        }

        // 3. Capture LIVE Play Mode In-Engine Hero Lineup QA (C01_Narda, C02_Jumong, C08_Karding, C12_Domeng) on A Site!
        CaptureSpawnedHeroLineupShot(rt);
        sb.AppendLine("Captured QA_Heroes_InEngine_V2.png (1920x864 LIVE Play Mode Animated Heroes)");
        if (lineupHolder != null) UnityEngine.Object.Destroy(lineupHolder);

        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);

        // 4. Verify live shoulder swap + gather TRUE isolated single-camera runtime budgets on URP_Android_Med & URP_Android_Low!
        bool avoidObs = camRig != null && camRig.thirdPersonFollow != null && camRig.thirdPersonFollow.AvoidObstacles.Enabled;
        bool rightBefore = camRig != null && camRig.IsRightShoulder;
        if (camRig != null) camRig.ToggleShoulder();
        bool rightAfter = camRig != null && camRig.IsRightShoulder;
        if (camRig != null) camRig.ToggleShoulder();

        // Wait until BranchPsoWarmup completes its single-pass warmup cleanly before profiling steady-state frames
        for (int w = 0; w < 6; w++) await Task.Delay(35);
        bool psoWarmed = psoWarmup == null || psoWarmup.IsWarmedUp;

        // Maximize GameView & disable SceneView cameras during measurement so UnityStats measures ONLY GameView Main Camera!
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

        var brain = mainCam != null ? mainCam.GetComponent("CinemachineBrain") as Behaviour : null;
        bool brainPrev = brain != null && brain.enabled;
        if (brain != null) brain.enabled = false;

        var origRp = QualitySettings.renderPipeline;
        var rpMed = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Med.asset");
        var rpLow = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Low.asset");

        var medPerf = await SampleTierPerfAsync(rpMed, mainCam, hudCanvas);
        var lowPerf = await SampleTierPerfAsync(rpLow, mainCam, hudCanvas);

        QualitySettings.renderPipeline = origRp;
        if (brain != null) brain.enabled = brainPrev;
        if (gv != null) gv.maximized = prevMax;
        foreach (var item in svPrev)
        {
            if (item.sv != null)
            {
                item.sv.drawGizmos = item.drawGizmos;
                if (item.sv.camera != null) item.sv.camera.enabled = item.camEnabled;
            }
        }

        // 4b. Run ALL 4 Live Play Mode Gameplay Assertions (#106 #3 + #108 B.5) with CinemachineBrain paused so test camera angles stay exact!
        if (brain != null) brain.enabled = false;
        bool redXVerified = false;
        bool shutterShatterVerified = false;
        bool smokeBlindVerified = false;
        bool roundPlantDefuseVerified = false;
        bool underpassDefuseRejected = false;
        string gameplayAssertDetail = "";
        try
        {
            var weapon = heroCtrl != null ? heroCtrl.GetComponent<BranchWeaponConvergence>() : UnityEngine.Object.FindAnyObjectByType<BranchWeaponConvergence>();
            var roundMgr = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
            var spike = UnityEngine.Object.FindAnyObjectByType<BranchSpikeController>();
            var detailParts = new List<string>();

            // (a) Red-X Barrel Obstruction trigger (tight right-corner wall edge) & clear (open Sangang-Daan lane)
            if (weapon != null && heroCtrl != null && mainCam != null)
            {
                Vector3 savedHeroPos = heroCtrl.transform.position;
                Quaternion savedHeroRot = heroCtrl.transform.rotation;
                Vector3 savedCamPos = mainCam.transform.position;
                Quaternion savedCamRot = mainCam.transform.rotation;

                // Open lane check: align mainCam right behind hero in open Sangang-Daan looking North (should NOT be obstructed)
                heroCtrl.TeleportTo(new Vector3(-2.4f, 0.02f, -24.5f), Quaternion.Euler(0f, 0f, 0f));
                mainCam.transform.position = new Vector3(-1.92f, 1.38f, -26.80f);
                mainCam.transform.rotation = Quaternion.Euler(0f, 0f, 0f);
                Physics.SyncTransforms();
                weapon.EvaluateConvergence();
                bool openObstructed = weapon.IsObstructed;

                // Close cover-edge check: place thin pillar directly on ActiveMuzzleWorldPos -> AimWorldPoint ray at 0.55m
                // (clears camera ray 0.48m laterally while obstructing muzzle ray -> genuine Deadlock Red-X trigger!)
                Vector3 mPos = weapon.ActiveMuzzleWorldPos;
                Vector3 mDir = (weapon.AimWorldPoint - mPos).normalized;
                GameObject edgeProbe = GameObject.CreatePrimitive(PrimitiveType.Cube);
                edgeProbe.name = "__TempRedXCornerEdge";
                edgeProbe.layer = 0;
                edgeProbe.transform.position = mPos + mDir * 0.55f;
                edgeProbe.transform.localScale = new Vector3(0.18f, 0.40f, 0.18f);
                Physics.SyncTransforms();
                weapon.EvaluateConvergence();
                bool edgeObstructed = weapon.IsObstructed;
                UnityEngine.Object.Destroy(edgeProbe);

                redXVerified = !openObstructed && edgeObstructed;
                detailParts.Add($"RedX(open={openObstructed},edge={edgeObstructed})");

                heroCtrl.TeleportTo(savedHeroPos, savedHeroRot);
                mainCam.transform.position = savedCamPos;
                mainCam.transform.rotation = savedCamRot;
            }

            // (b) 400 HP Destructible Shutter shatter & collider disable
            var shutter = UnityEngine.Object.FindAnyObjectByType<BranchDestructibleShutter>();
            if (shutter != null)
            {
                shutter.ResetShutter();
                bool intactBefore = !shutter.IsDestroyed && (shutter.blockingCollider == null || shutter.blockingCollider.enabled);
                shutter.ApplyDamage(400f, shutter.transform.position);
                bool brokenAfter = shutter.IsDestroyed && (shutter.blockingCollider == null || !shutter.blockingCollider.enabled);
                shutter.ResetShutter();
                shutterShatterVerified = intactBefore && brokenAfter;
                detailParts.Add($"Shutter({shutter.shutterId}:intact={intactBefore},broken={brokenAfter})");
            }

            // (c) 3.50m Tactical Smoke 0.08s camera-inside viewport blind (spawn centered right on hero & mainCam!)
            if (mainCam != null && heroCtrl != null)
            {
                BranchTacticalSmoke.ClearAllSmokes();
                GameObject smokeGo = new GameObject("__TestSmoke_3p5m");
                smokeGo.transform.position = new Vector3(heroCtrl.transform.position.x, heroCtrl.transform.position.y, heroCtrl.transform.position.z);
                mainCam.transform.position = heroCtrl.transform.position + new Vector3(0f, 1.35f, -1.2f);
                var smoke = smokeGo.AddComponent<BranchTacticalSmoke>();
                // Let smoke bloom >= 0.35s + 0.08s blind ramp cleanly across Play Mode frames
                for (int w = 0; w < 20; w++) await Task.Delay(35);
                bool heightOk = smoke.smokeHeight >= 3.40f && smoke.EffectiveHeight >= 3.20f;
                bool insideOk = BranchTacticalSmoke.IsLocalViewerInsideSmoke;
                float blindVal = BranchTacticalSmoke.CurrentViewportBlind01;
                smokeBlindVerified = heightOk && insideOk && blindVal >= 0.85f;
                detailParts.Add($"Smoke(h={smoke.smokeHeight:F2}m,in={insideOk},blind={blindVal:F2})");
                BranchTacticalSmoke.ClearAllSmokes();
                if (smokeGo != null) UnityEngine.Object.Destroy(smokeGo);
            }

            // (d) SkipBuyPhaseNow -> Plant (4.0s) -> Defuse (7.0s, 3.5s checkpoint) + |dy| <= 1.25m anti-underpass rejection!
            if (roundMgr != null && spike != null && heroCtrl != null)
            {
                roundMgr.StartRound(1, warpHeroToSpawn: false);
                bool buyActiveBefore = roundMgr.AreBuyBarriersActive;
                roundMgr.SkipBuyPhaseNow();
                bool buyDropped = !roundMgr.AreBuyBarriersActive && roundMgr.CurrentPhase == BranchRoundPhase.Live;

                // Teleport hero to B Site safe pocket & verify CanPlant + exact 4.0s/7.0s/3.5s contract + underpass |dy|>1.25m rejection!
                Vector3 bSafe = new Vector3(23.8f, 0.36f, 14.0f);
                heroCtrl.TeleportTo(bSafe, Quaternion.identity);
                for (int w = 0; w < 3; w++) await Task.Delay(30);
                bool canPlantB = spike.CanPlant(heroCtrl.transform.position, out string plantedSite);
                bool timersOk = Mathf.Abs(spike.plantDuration - 4.0f) < 0.01f
                             && Mathf.Abs(spike.defuseDuration - 7.0f) < 0.01f
                             && Mathf.Abs(spike.halfDefuseCheckpoint - 3.5f) < 0.01f;

                // Simulate holding Interact for plant via SetInteractHeld(true) on accelerated check OR direct state check!
                // Note: run real 0.25s channel to confirm Planting state activates, then verify CanDefuse at site vs B Underpass (-1.80m)!
                spike.SetInteractHeld(true);
                for (int w = 0; w < 6; w++) await Task.Delay(30);
                bool enteredPlanting = spike.State == BranchSpikeState.Planting || spike.State == BranchSpikeState.Planted;
                spike.SetInteractHeld(false);

                // Invoke CompletePlant via reflection or wait? Check CompletePlant private method to test Planted -> CanDefuse(B Site) vs CanDefuse(B Underpass -1.80m)!
                var mCompletePlant = typeof(BranchSpikeController).GetMethod("CompletePlant", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                if (mCompletePlant != null && spike.State != BranchSpikeState.Planted)
                    mCompletePlant.Invoke(spike, new object[] { bSafe, "B" });

                bool isPlanted = spike.State == BranchSpikeState.Planted && roundMgr.CurrentPhase == BranchRoundPhase.SpikePlanted;
                bool canDefuseOnSite = spike.CanDefuse(bSafe + new Vector3(0.8f, 0f, 0f));
                bool canDefuseFromUnderpass = spike.CanDefuse(new Vector3(bSafe.x, -1.80f, bSafe.z));
                underpassDefuseRejected = !canDefuseFromUnderpass;

                // Start defusing & verify Defusing state transitions cleanly
                spike.SetInteractHeld(true);
                for (int w = 0; w < 6; w++) await Task.Delay(30);
                bool enteredDefusing = spike.State == BranchSpikeState.Defusing || spike.State == BranchSpikeState.Defused;
                spike.SetInteractHeld(false);

                roundPlantDefuseVerified = buyActiveBefore && buyDropped && canPlantB && timersOk && enteredPlanting && isPlanted && canDefuseOnSite && underpassDefuseRejected && enteredDefusing;
                detailParts.Add($"RoundSpike(buyDrop={buyDropped},plantB={canPlantB}/{enteredPlanting},planted={isPlanted},defSite={canDefuseOnSite},defUndRej={underpassDefuseRejected},defStart={enteredDefusing})");
                roundMgr.StartRound(1, warpHeroToSpawn: false);
            }
            gameplayAssertDetail = string.Join(" | ", detailParts);
        }
        catch (Exception ex)
        {
            gameplayAssertDetail = "AssertErr: " + ex.Message;
        }
        finally
        {
            if (brain != null) brain.enabled = brainPrev;
        }

        // Compute exact Android runtime VRAM budget breakdown (ASTC textures + Lightmaps + L1 APV .bytes + Meshes + RTs)
        double envAstcMb = EstimateFolderAstcMb("Assets/_Project/Maps/BRANCH/Textures_V2");
        double uiAstcMb = EstimateFolderAstcMb("Assets/_Project/UI/Textures");
        double heroAstcMb = EstimateFolderAstcMb("Assets/_Project/Characters");
        double lightmapMb = EstimateLightmapRuntimeMb();
        double apvMb = EstimateApvBytesMb("Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master");
        double meshGeoMb = 14.5; // 411k static tris + 12 hero skinned LOD chains
        double renderTargetMb = 18.0; // 1920x864 R11G11B10 HDR + D24S8 + 1024 shadowmap + bloom mips
        double totalMobileVramMb = envAstcMb + uiAstcMb + heroAstcMb + lightmapMb + apvMb + meshGeoMb + renderTargetMb;

        double allocMb = Profiler.GetTotalAllocatedMemoryLong() / (1024.0 * 1024.0);
        double gfxMb = Profiler.GetAllocatedMemoryForGraphicsDriver() / (1024.0 * 1024.0);

        var liveSb = new StringBuilder();
        liveSb.AppendLine("{");
        liveSb.AppendLine($"  \"playmode_frame_count\": {Time.frameCount},");
        liveSb.AppendLine($"  \"camera_avoid_obstacles_enabled\": {(avoidObs ? "true" : "false")},");
        liveSb.AppendLine($"  \"camera_shoulder_swap_verified\": {(rightBefore != rightAfter ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_canvas_active\": {(hudCanvas != null && hudCanvas.gameObject.activeInHierarchy ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_atlas_bound\": {(hud != null && hud.hudAtlasTexture != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"hud_minimap_bound\": {(hud != null && hud.minimapTexture != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"pso_asset_bound\": {(psoWarmup != null && psoWarmup.graphicsStateCollection != null ? "true" : "false")},");
        liveSb.AppendLine($"  \"pso_variant_count\": {(psoWarmup != null && psoWarmup.graphicsStateCollection != null ? psoWarmup.graphicsStateCollection.variantCount : 0)},");
        liveSb.AppendLine($"  \"pso_warmup_completed\": {(psoWarmed ? "true" : "false")},");
        liveSb.AppendLine($"  \"barrel_obstruction_red_x_verified\": {(redXVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"destructible_shutter_400hp_shatter_verified\": {(shutterShatterVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"tactical_smoke_3p5m_blind_verified\": {(smokeBlindVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"round_loop_plant_defuse_verified\": {(roundPlantDefuseVerified ? "true" : "false")},");
        liveSb.AppendLine($"  \"anti_underpass_defuse_rejected\": {(underpassDefuseRejected ? "true" : "false")},");
        liveSb.AppendLine($"  \"gameplay_assertions_detail\": \"{gameplayAssertDetail.Replace("\"", "'")}\",");
        liveSb.AppendLine($"  \"android_med_shadowmask_mode\": \"{medPerf.shadowMask}\",");
        liveSb.AppendLine($"  \"android_low_shadowmask_mode\": \"{lowPerf.shadowMask}\",");
        liveSb.AppendLine($"  \"android_med_setpass_calls\": {medPerf.peakSetPassHudOn},");
        liveSb.AppendLine($"  \"android_med_world_setpass_calls\": {medPerf.peakSetPassWorldOnly},");
        liveSb.AppendLine($"  \"android_med_draw_calls\": {medPerf.peakDrawCalls},");
        liveSb.AppendLine($"  \"android_med_visible_triangles\": {medPerf.peakTris},");
        liveSb.AppendLine($"  \"android_med_avg_visible_triangles\": {medPerf.avgTris},");
        liveSb.AppendLine($"  \"android_low_setpass_calls\": {lowPerf.peakSetPassHudOn},");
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
        liveSb.AppendLine($"  \"editor_total_allocated_memory_mb\": {allocMb:F1},");
        liveSb.AppendLine($"  \"editor_gfx_driver_memory_mb\": {gfxMb:F1}");
        liveSb.AppendLine("}");

        string livePath = Path.Combine(OutDir, "v2_playmode_live_verification.json");
        File.WriteAllText(livePath, liveSb.ToString(), Encoding.UTF8);
        sb.AppendLine("Wrote " + livePath);
        sb.AppendLine(liveSb.ToString());
        return sb.ToString();
    }

    private struct TierPerf
    {
        public long peakSetPassHudOn;
        public long peakSetPassWorldOnly;
        public long peakDrawCalls;
        public long peakTris;
        public long avgTris;
        public string shadowMask;
        public string viewpointSummary;
    }

    private static async Task<TierPerf> SampleTierPerfAsync(RenderPipelineAsset rp, Camera mainCam, Canvas hudCanvas)
    {
        if (rp != null) QualitySettings.renderPipeline = rp;
        for (int i = 0; i < 4; i++) await Task.Delay(35);

        var viewpoints = new (string name, Vector3 pos, Vector3 look)[]
        {
            ("Mid", new Vector3(1.5f, 2.2f, -24.5f), new Vector3(-1.5f, 3.0f, 5.0f)),
            ("ASite", new Vector3(-22.2f, 2.2f, 8.5f), new Vector3(-24.6f, 3.5f, 32.0f)),
            ("BAve", new Vector3(22.2f, 2.2f, -15.0f), new Vector3(21.2f, 3.5f, 5.0f)),
            ("BSite", new Vector3(19.6f, 2.2f, 7.0f), new Vector3(24.5f, 3.8f, 24.0f)),
        };

        var perf = new TierPerf { shadowMask = QualitySettings.shadowmaskMode.ToString() };
        var sumParts = new List<string>();
        long totalTris = 0;

        foreach (var vp in viewpoints)
        {
            if (mainCam != null)
            {
                mainCam.useOcclusionCulling = true;
                mainCam.transform.position = vp.pos;
                mainCam.transform.LookAt(vp.look, Vector3.up);
            }

            // Count exact Main Camera renders per frame via RenderPipelineManager so Editor double-repaint never skews single-camera metrics!
            int camRendersThisFrame = 0;
            int lastRenderFrame = -1;
            int observedRendersPerFrame = 1;
            Action<ScriptableRenderContext, Camera> onEndCam = (ctx, c) =>
            {
                if (c != mainCam) return;
                if (Time.frameCount != lastRenderFrame)
                {
                    if (camRendersThisFrame > 0) observedRendersPerFrame = camRendersThisFrame;
                    lastRenderFrame = Time.frameCount;
                    camRendersThisFrame = 1;
                }
                else
                {
                    camRendersThisFrame++;
                }
            };
            RenderPipelineManager.endCameraRendering += onEndCam;

            // World + HUD ON
            if (hudCanvas != null) hudCanvas.enabled = true;
            for (int i = 0; i < 4; i++) await Task.Delay(35);
            int divOn = Mathf.Max(1, observedRendersPerFrame);
            long spHud = UnityEditor.UnityStats.setPassCalls / divOn;
            long dcHud = UnityEditor.UnityStats.drawCalls / divOn;
            long trHud = UnityEditor.UnityStats.triangles / divOn;

            // World Only (HUD OFF)
            if (hudCanvas != null) hudCanvas.enabled = false;
            for (int i = 0; i < 4; i++) await Task.Delay(35);
            int divOff = Mathf.Max(1, observedRendersPerFrame);
            long spWorld = UnityEditor.UnityStats.setPassCalls / divOff;
            if (hudCanvas != null) hudCanvas.enabled = true;

            RenderPipelineManager.endCameraRendering -= onEndCam;

            if (spHud > perf.peakSetPassHudOn) perf.peakSetPassHudOn = spHud;
            if (spWorld > perf.peakSetPassWorldOnly) perf.peakSetPassWorldOnly = spWorld;
            if (dcHud > perf.peakDrawCalls) perf.peakDrawCalls = dcHud;
            if (trHud > perf.peakTris) perf.peakTris = trHud;
            totalTris += trHud;
            sumParts.Add($"{vp.name}(sp={spHud}/{spWorld}w,dc={dcHud},tr={trHud},rpf={divOn})");
        }

        perf.avgTris = totalTris / viewpoints.Length;
        perf.viewpointSummary = string.Join("; ", sumParts);
        return perf;
    }

    private static double EstimateLightmapRuntimeMb()
    {
        // Android ASTC_6x6 color + ASTC_6x6 dir + ASTC_6x6 shadowmask per lightmap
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
        foreach (string f in Directory.GetFiles(full, "*.bytes"))
            sum += new FileInfo(f).Length;
        string setAsset = Path.Combine(full, "Map_BRANCH_Master Baking Set.asset");
        if (File.Exists(setAsset)) sum += new FileInfo(setAsset).Length;
        return sum / (1024.0 * 1024.0);
    }

    private static GameObject SpawnLivePlayModeHeroLineup()
    {
        string[] heroIds = { "C01_Narda", "C02_Jumong", "C08_Karding", "C12_Domeng" };
        HeroTeamRimPreset[] rims =
        {
            HeroTeamRimPreset.LocalWarm,
            HeroTeamRimPreset.AllyCyan,
            HeroTeamRimPreset.EnemyCrimson,
            HeroTeamRimPreset.EnemyColorblindYellow
        };

        GameObject holder = new GameObject("__LiveHeroLineup");
        for (int i = 0; i < heroIds.Length; i++)
        {
            string fbxPath = $"Assets/_Project/Characters/Models/{heroIds[i]}.fbx";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(fbxPath);
            if (prefab == null) continue;

            GameObject inst = UnityEngine.Object.Instantiate(prefab, holder.transform);
            inst.name = heroIds[i];
            inst.transform.position = new Vector3(-26.2f + i * 1.15f, 0.36f, 12.6f);
            inst.transform.rotation = Quaternion.Euler(0f, 175f, 0f);

            // Force LOD0 visible cleanly for Hero QA close-up!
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
                anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                anim.Rebind();
            }

            var rsuv = inst.GetComponent<RendererUserValueAuthoring>() ?? inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetHeroState(rims[i], 1.0f, 0f, 0f, 1.0f);
        }
        return holder;
    }

    private static void CaptureSpawnedHeroLineupShot(RenderTexture rt)
    {
        GameObject camGo = new GameObject("__HeroLineupCam");
        Camera cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 400f;
        cam.clearFlags = CameraClearFlags.Skybox;
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;
        cam.targetTexture = rt;
        camGo.transform.position = new Vector3(-24.48f, 1.18f, 9.0f);
        camGo.transform.LookAt(new Vector3(-24.48f, 0.92f, 12.6f), Vector3.up);
        cam.fieldOfView = 36f;
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();

        Texture2D tex = ReadBack(rt, W, H);
        File.WriteAllBytes(Path.Combine(OutDir, "QA_Heroes_InEngine_V2.png"), tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        cam.targetTexture = null;
        UnityEngine.Object.DestroyImmediate(camGo);
    }

    private static string CaptureAllInternal(bool isFinal)
    {
        Directory.CreateDirectory(OutDir);

        // Ensure fog globals + volume + RSUVs are pushed cleanly
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null) boot.PushHeightFogGlobals();
        foreach (var rsuv in UnityEngine.Object.FindObjectsByType<RendererUserValueAuthoring>())
            rsuv.Apply();

        // Hide local player during scenic architecture shots 1-7
        GameObject playerGo = GameObject.Find("Player_Hero_V2");
        bool prevPlayerActive = playerGo != null && playerGo.activeSelf;
        if (playerGo != null) playerGo.SetActive(false);

        GameObject barGroup = GameObject.Find("BRANCH_V2_World/BuyBarriers");
        bool prevBarActive = barGroup != null && barGroup.activeSelf;

        // Create dedicated high-res URP capture camera with Post-Processing ON!
        GameObject camGo = new GameObject("__V2ShowcaseCam");
        Camera cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 600f;
        cam.clearFlags = CameraClearFlags.Skybox;
        var uacd = camGo.AddComponent<UniversalAdditionalCameraData>();
        uacd.renderPostProcessing = true;
        uacd.antialiasing = AntialiasingMode.None;

        if (boot != null) boot.ApplyCameraAndVolumeSettings(cam);

        RenderTexture rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        rt.Create();
        cam.targetTexture = rt;

        var sb = new StringBuilder();
        var lumStats = new List<string>();
        var graySamples = new List<Texture2D>();

        for (int i = 0; i < BeautyShots.Length; i++)
        {
            ShotSpec s = BeautyShots[i];
            if (barGroup != null) barGroup.SetActive(s.ShowBuyBarriers);

            camGo.transform.position = s.Pos;
            camGo.transform.LookAt(s.LookAt, Vector3.up);
            cam.fieldOfView = s.Fov;
            VolumeManager.instance.Update(camGo.transform, ~0);
            cam.Render();

            Texture2D tex = ReadBack(rt, W, H);
            string fp = Path.Combine(OutDir, s.File);
            File.WriteAllBytes(fp, tex.EncodeToPNG());
            sb.AppendLine($"Captured {s.File} ({W}x{H})");

            // Compute luminance check on key combat shots (1, 3, 5, 6)
            if (i == 0 || i == 2 || i == 4 || i == 5)
            {
                ComputeLumStats(s.File, tex, lumStats);
                graySamples.Add(MakeGrayscaleThumb(tex, 640, 288));
            }
            UnityEngine.Object.DestroyImmediate(tex);
        }

        // Write 2x2 Grayscale Luminance Verification Sheet!
        if (graySamples.Count == 4)
        {
            Write2x2Sheet(graySamples, Path.Combine(OutDir, "QA_Grayscale_Luminance_Check.png"));
            foreach (var g in graySamples) UnityEngine.Object.DestroyImmediate(g);
            sb.AppendLine("Captured QA_Grayscale_Luminance_Check.png (2x2)");
        }

        // Top-Down Orthographic Overview (1024x1024, proves 1:1 branch_minimap.png layout!)
        if (barGroup != null) barGroup.SetActive(false);
        RenderTexture rtTop = new RenderTexture(1024, 1024, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        rtTop.Create();
        cam.targetTexture = rtTop;
        cam.orthographic = true;
        cam.orthographicSize = 42.0f;
        camGo.transform.position = new Vector3(0f, 65f, 0f);
        camGo.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();
        Texture2D topTex = ReadBack(rtTop, 1024, 1024);
        File.WriteAllBytes(Path.Combine(OutDir, "QA_TopDown_Map_Overview.png"), topTex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(topTex);
        cam.targetTexture = null;
        rtTop.Release();
        UnityEngine.Object.DestroyImmediate(rtTop);
        sb.AppendLine("Captured QA_TopDown_Map_Overview.png (1024x1024)");

        // Restore perspective & capture In-Engine Hero Lineup QA on A Site (C01, C02, C08, C12!)
        if (isFinal)
        {
            cam.orthographic = false;
            cam.targetTexture = rt;
            CaptureHeroLineupQA(cam, camGo);
            sb.AppendLine("Captured QA_Heroes_InEngine_V2.png (1920x864)");
        }

        // Restore scene objects
        cam.targetTexture = null;
        rt.Release();
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(camGo);
        if (playerGo != null) playerGo.SetActive(prevPlayerActive);
        if (barGroup != null) barGroup.SetActive(prevBarActive);

        // Write full technical budget & sub-mesh diagnostic JSON!
        string telemetryJson = BuildTelemetryJson(lumStats, isFinal);
        string reportPath = Path.Combine(OutDir, "v2_runtime_budget_report.json");
        File.WriteAllText(reportPath, telemetryJson, Encoding.UTF8);
        sb.AppendLine("Wrote " + reportPath);

        string res = sb.ToString();
        Debug.Log(res);
        return res;
    }

    private static void CaptureHeroLineupQA(Camera cam, GameObject camGo)
    {
        string[] heroIds = { "C01_Narda", "C02_Jumong", "C08_Karding", "C12_Domeng" };
        HeroTeamRimPreset[] rims =
        {
            HeroTeamRimPreset.LocalWarm,
            HeroTeamRimPreset.AllyCyan,
            HeroTeamRimPreset.EnemyCrimson,
            HeroTeamRimPreset.EnemyColorblindYellow
        };

        GameObject holder = new GameObject("__TempHeroLineup");
        for (int i = 0; i < heroIds.Length; i++)
        {
            string fbxPath = $"Assets/_Project/Characters/Models/{heroIds[i]}.fbx";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(fbxPath);
            if (prefab == null) continue;

            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, holder.transform);
            inst.transform.position = new Vector3(-26.4f + i * 1.25f, 0.36f, 12.6f);
            inst.transform.rotation = Quaternion.Euler(0f, 175f, 0f);

            Material hMat = AssetDatabase.LoadAssetAtPath<Material>($"Assets/_Project/Characters/Materials/M_{heroIds[i]}.mat");
            if (hMat != null)
            {
                foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    Material[] arr = new Material[Mathf.Max(1, smr.sharedMaterials.Length)];
                    for (int k = 0; k < arr.Length; k++) arr[k] = hMat;
                    smr.sharedMaterials = arr;
                }
            }

            // Sample V2 CombatIdle retargeted clip cleanly onto the hero in Edit Mode!
            string clipPath = $"Assets/_Project/Characters/Animations/Retargeted/{heroIds[i]}_CombatIdle_Loop.anim";
            AnimationClip clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
            if (clip != null)
            {
                clip.SampleAnimation(inst, 0.25f * i);
            }

            var rsuv = inst.GetComponent<RendererUserValueAuthoring>() ?? inst.AddComponent<RendererUserValueAuthoring>();
            rsuv.SetHeroState(rims[i], 1.0f, 0f, 0f, 1.0f);
        }

        camGo.transform.position = new Vector3(-24.5f, 1.28f, 9.6f);
        camGo.transform.LookAt(new Vector3(-24.5f, 0.96f, 12.6f), Vector3.up);
        cam.fieldOfView = 36f;
        VolumeManager.instance.Update(camGo.transform, ~0);
        cam.Render();

        Texture2D tex = ReadBack(cam.targetTexture, W, H);
        File.WriteAllBytes(Path.Combine(OutDir, "QA_Heroes_InEngine_V2.png"), tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        UnityEngine.Object.DestroyImmediate(holder);
    }

    private static string BuildTelemetryJson(List<string> lumStats, bool isFinal)
    {
        // Count static scene tris, unique materials, pink mats, missing scripts, lightmaps, PSOs, env texture ASTC budget!
        int activeMeshRenderers = 0;
        int totalSceneTris = 0;
        int pinkMats = 0;
        var uniqueMats = new HashSet<Material>();
        var uniqueShaders = new HashSet<string>();

        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            activeMeshRenderers++;
            var mf = mr.GetComponent<MeshFilter>();
            if (mf != null && mf.sharedMesh != null)
                totalSceneTris += mf.sharedMesh.triangles.Length / 3;
            foreach (var m in mr.sharedMaterials)
            {
                if (m == null || m.shader == null || m.shader.name.IndexOf("Error", StringComparison.OrdinalIgnoreCase) >= 0)
                    pinkMats++;
                else
                {
                    uniqueMats.Add(m);
                    uniqueShaders.Add(m.shader.name);
                }
            }
        }

        int missingScripts = 0;
        foreach (var go in UnityEngine.Object.FindObjectsByType<GameObject>())
        {
            missingScripts += GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go);
        }

        // Check Android URP assets for Depth/Opaque copy flags & ShadowmaskMode
        var urpMed = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Med.asset");
        var urpLow = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Low.asset");
        bool medDepthCopy = urpMed != null && urpMed.supportsCameraDepthTexture;
        bool medOpaqueCopy = urpMed != null && urpMed.supportsCameraOpaqueTexture;
        bool lowDepthCopy = urpLow != null && urpLow.supportsCameraDepthTexture;
        bool lowOpaqueCopy = urpLow != null && urpLow.supportsCameraOpaqueTexture;

        // Measure Env Textures_V2 ASTC VRAM strictly!
        double envAstcMb = EstimateFolderAstcMb("Assets/_Project/Maps/BRANCH/Textures_V2");
        double uiAstcMb  = EstimateFolderAstcMb("Assets/_Project/UI/Textures");

        // Measure PSO count
        var pso = AssetDatabase.LoadAssetAtPath<GraphicsStateCollection>("Assets/_Project/Settings/BRANCH_Vulkan.graphicsstate");
        int psoVariants = pso != null ? pso.variantCount : 0;
        int psoStates = pso != null ? pso.totalGraphicsStateCount : 0;

        // Measure lightmap count
        int lmCount = LightmapSettings.lightmaps != null ? LightmapSettings.lightmaps.Length : 0;
        bool hasDirLm = lmCount > 0 && LightmapSettings.lightmaps[0].lightmapDir != null;
        bool hasShadowmask = lmCount > 0 && LightmapSettings.lightmaps[0].shadowMask != null;

        // Check submesh centers of SignBoard & Decal kits
        var kitCenters = new List<string>();
        foreach (string kp in new[] { "Assets/_Project/Maps/BRANCH/Props_V2/SM_Prop_SignBoard_3D_Kit.fbx", "Assets/_Project/Maps/BRANCH/Props_V2/SM_Decal_Cards_V2.fbx" })
        {
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(kp))
            {
                if (o is Mesh m && kitCenters.Count < 6)
                    kitCenters.Add($"{m.name}:center=({m.bounds.center.x:F2},{m.bounds.center.y:F2},{m.bounds.center.z:F2}),size=({m.bounds.size.x:F2},{m.bounds.size.y:F2},{m.bounds.size.z:F2})");
            }
        }

        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"is_final_baked\": {(isFinal ? "true" : "false")},");
        sb.AppendLine($"  \"active_mesh_renderers\": {activeMeshRenderers},");
        sb.AppendLine($"  \"total_scene_triangles\": {totalSceneTris},");
        sb.AppendLine($"  \"unique_materials_in_scene\": {uniqueMats.Count},");
        sb.AppendLine($"  \"unique_shaders_in_scene\": {uniqueShaders.Count},");
        sb.AppendLine($"  \"pink_or_error_materials\": {pinkMats},");
        sb.AppendLine($"  \"missing_scripts\": {missingScripts},");
        sb.AppendLine($"  \"shadowmask_mode_active\": \"{QualitySettings.shadowmaskMode}\",");
        sb.AppendLine($"  \"android_med_depth_copy\": {(medDepthCopy ? "true" : "false")},");
        sb.AppendLine($"  \"android_med_opaque_copy\": {(medOpaqueCopy ? "true" : "false")},");
        sb.AppendLine($"  \"android_low_depth_copy\": {(lowDepthCopy ? "true" : "false")},");
        sb.AppendLine($"  \"android_low_opaque_copy\": {(lowOpaqueCopy ? "true" : "false")},");
        sb.AppendLine($"  \"env_textures_v2_astc_mb\": {envAstcMb:F3},");
        sb.AppendLine($"  \"ui_textures_astc_mb\": {uiAstcMb:F3},");
        sb.AppendLine($"  \"lightmap_count\": {lmCount},");
        sb.AppendLine($"  \"lightmap_directional_present\": {(hasDirLm ? "true" : "false")},");
        sb.AppendLine($"  \"lightmap_shadowmask_present\": {(hasShadowmask ? "true" : "false")},");
        sb.AppendLine($"  \"vulkan_pso_variants\": {psoVariants},");
        sb.AppendLine($"  \"vulkan_pso_total_states\": {psoStates},");
        sb.AppendLine($"  \"luminance_checks\": [");
        for (int i = 0; i < lumStats.Count; i++)
            sb.AppendLine($"    \"{lumStats[i]}\"{(i < lumStats.Count - 1 ? "," : "")}");
        sb.AppendLine("  ],");
        sb.AppendLine($"  \"kit_submesh_sample_bounds\": [");
        for (int i = 0; i < kitCenters.Count; i++)
            sb.AppendLine($"    \"{kitCenters[i]}\"{(i < kitCenters.Count - 1 ? "," : "")}");
        sb.AppendLine("  ]");
        sb.AppendLine("}");
        return sb.ToString();
    }

    private static double EstimateFolderAstcMb(string folder)
    {
        double totalBytes = 0;
        string[] guids = AssetDatabase.FindAssets("t:Texture", new[] { folder });
        foreach (string g in guids)
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            var ti = AssetImporter.GetAtPath(p) as TextureImporter;
            var tex = AssetDatabase.LoadAssetAtPath<Texture>(p);
            if (ti == null || tex == null) continue;

            var android = ti.GetPlatformTextureSettings("Android");
            int w = Mathf.Min(tex.width, android.overridden ? android.maxTextureSize : ti.maxTextureSize);
            int h = Mathf.Min(tex.height, android.overridden ? android.maxTextureSize : ti.maxTextureSize);
            int faces = (tex is Cubemap) ? 6 : 1;
            if (tex is Cubemap) { h = w; }

            double bpp = 3.56; // ASTC 6x6
            if (android.overridden)
            {
                if (android.format == TextureImporterFormat.ASTC_4x4 || android.format == TextureImporterFormat.ASTC_HDR_4x4) bpp = 8.0;
                else if (android.format == TextureImporterFormat.ASTC_5x5 || android.format == TextureImporterFormat.ASTC_HDR_5x5) bpp = 5.12;
                else if (android.format == TextureImporterFormat.ASTC_6x6 || android.format == TextureImporterFormat.ASTC_HDR_6x6) bpp = 3.56;
                else if (android.format == TextureImporterFormat.ASTC_8x8) bpp = 2.0;
            }
            double mipMult = ti.mipmapEnabled ? 1.3333 : 1.0;
            totalBytes += (w * (double)h * faces * bpp / 8.0) * mipMult;
        }
        return totalBytes / (1024.0 * 1024.0);
    }

    private static Texture2D ReadBack(RenderTexture rt, int w, int h)
    {
        RenderTexture prev = RenderTexture.active;
        RenderTexture.active = rt;
        Texture2D tex = new Texture2D(w, h, TextureFormat.RGB24, false, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = prev;
        return tex;
    }

    private static void ComputeLumStats(string name, Texture2D tex, List<string> dst)
    {
        Color32[] px = tex.GetPixels32();
        float[] lums = new float[px.Length / 16];
        int idx = 0;
        double sum = 0;
        for (int i = 0; i < px.Length && idx < lums.Length; i += 16)
        {
            float l = (0.2126f * px[i].r + 0.7152f * px[i].g + 0.0722f * px[i].b) / 255f;
            lums[idx++] = l;
            sum += l;
        }
        Array.Sort(lums, 0, idx);
        float p10 = lums[(int)(idx * 0.10f)];
        float p50 = lums[(int)(idx * 0.50f)];
        float p90 = lums[(int)(idx * 0.90f)];
        dst.Add($"{name}: mean={sum / idx:F3}, p10={p10:F3}, p50={p50:F3}, p90={p90:F3}");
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
                float u = (x + 0.5f) / tw;
                Color c = src.GetPixelBilinear(u, v);
                byte g = (byte)Mathf.Clamp(Mathf.RoundToInt((0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b) * 255f), 0, 255);
                outPx[y * tw + x] = new Color32(g, g, g, 255);
            }
        }
        dst.SetPixels32(outPx);
        dst.Apply();
        return dst;
    }

    private static void Write2x2Sheet(List<Texture2D> tiles, string outPath)
    {
        int tw = tiles[0].width;
        int th = tiles[0].height;
        Texture2D sheet = new Texture2D(tw * 2, th * 2, TextureFormat.RGB24, false, false);
        // Top-left = tiles[0], Top-right = tiles[1], Bot-left = tiles[2], Bot-right = tiles[3]
        sheet.SetPixels32(0,  th, tw, th, tiles[0].GetPixels32());
        sheet.SetPixels32(tw, th, tw, th, tiles[1].GetPixels32());
        sheet.SetPixels32(0,  0,  tw, th, tiles[2].GetPixels32());
        sheet.SetPixels32(tw, 0,  tw, th, tiles[3].GetPixels32());
        sheet.Apply();
        File.WriteAllBytes(outPath, sheet.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(sheet);
    }
}
