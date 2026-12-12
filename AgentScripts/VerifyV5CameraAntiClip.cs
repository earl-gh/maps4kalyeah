// Run via:
//   unity command script run --file AgentScripts/VerifyV5CameraAntiClip.cs --entry VerifyV5CameraAntiClip.Run4800PoseAudit --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 120
// Verifies 0 / 4,800 camera wall/floor clips, 0 wrong-side leaks, 0 centers inside solid colliders, and 0 underground scrapes!

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using UnityEditor;
using UnityEngine;

public static class VerifyV5CameraAntiClip
{
    private const string OutJsonPath = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_showcase\v7_camera_anticlip_5440_report.json";

    private struct Station
    {
        public string name;
        public Vector3 feetPos;
        public Station(string n, Vector3 p) { name = n; feetPos = p; }
    }

    public static string Run4800PoseAudit()
    {
        var camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        float nearClip = camRig != null ? camRig.nearClipPlane : 0.07f;
        float camRadius = camRig != null ? camRig.cameraRadius : 0.30f;
        float vFov = camRig != null ? camRig.hipFieldOfView : 56.0f;
        float aspect = 20f / 9f; // 20:9 worst-case mobile Android aspect
        LayerMask mask = DeadlockCameraRig.BuildCameraCollisionMask();

        var stations = new[]
        {
            new Station("SangangDaan_Fork",            new Vector3( -2.4f, 0.00f, -24.5f)),
            new Station("SangangDaan_PlanterNear",     new Vector3( -0.9f, 0.00f, -21.0f)),
            new Station("AttackerSpawn_SouthWallHug",  new Vector3( -6.0f, 0.00f, -37.2f)),
            new Station("AttackerSpawn_SECorner",      new Vector3( 19.6f, 0.00f, -37.0f)),
            new Station("CalleEscolta_WestWallHug",    new Vector3(-30.9f, 0.00f,  -8.5f)),
            new Station("CalleEscolta_TranviaNarrow",  new Vector3(-28.2f, 0.00f,  -5.4f)),
            new Station("CalleEscolta_EastWallHug",    new Vector3(-21.0f, 0.00f, -10.0f)),
            new Station("AShort_Entresuelo_Elevated",  new Vector3(-13.6f, 1.20f,  -5.1f)),
            new Station("Imprenta_ShopInterior",       new Vector3(-15.8f, 0.36f,   2.4f)),
            new Station("ASite_FountainRim",           new Vector3(-21.8f, 0.36f,  17.5f)),
            new Station("ASite_CargoStackCorner",      new Vector3(-26.5f, 0.36f,  21.0f)),
            new Station("ASite_ColonialKioskFlank",    new Vector3(-18.6f, 0.36f,  12.6f)),
            new Station("ACloister_ArchBayMid",        new Vector3(-35.2f, 0.36f,  16.2f)),
            new Station("ACloister_SWCorner",          new Vector3(-37.2f, 0.36f,  10.2f)),
            new Station("EsteroBridge_MidDeck",        new Vector3(-23.6f, 0.36f,  27.4f)),
            new Station("DefenderSpawn_EsteroBalust",  new Vector3(-20.0f, 0.00f,  36.6f)),
            new Station("DefenderSpawn_NWBaleteArch",  new Vector3(-26.8f, 0.00f,  36.4f)),
            new Station("DefenderSpawn_LRTFence",      new Vector3( 24.5f, 0.00f,  36.6f)),
            new Station("AAzotea_BridgePortalJamb",    new Vector3( -8.9f, 3.80f,  14.8f)),
            new Station("AAzotea_WestParapet",         new Vector3(-15.5f, 3.80f,  17.8f)),
            new Station("MidFootbridge_CenterSouth",   new Vector3( -1.5f, 3.80f,  13.8f)),
            new Station("MidFootbridge_CenterNorth",   new Vector3(  1.5f, 3.80f,  15.8f)),
            new Station("BConcourse_PortalJamb",       new Vector3(  8.9f, 3.80f,  14.8f)),
            new Station("BConcourse_EastParapet",      new Vector3( 15.1f, 3.80f,  18.2f)),
            new Station("BShort_SunkenGallery",        new Vector3( 13.6f,-0.90f,  -1.3f)),
            new Station("BAvenida_EastWallHug",        new Vector3( 28.9f, 0.00f, -12.0f)),
            new Station("BAvenida_JeepneySide",        new Vector3( 21.0f, 0.00f,  -7.8f)),
            new Station("BSite_TicketKioskFlank",      new Vector3( 22.0f, 0.36f,  14.5f)),
            new Station("BUnderpass_TrenchMid",        new Vector3( 34.3f,-1.80f,  15.7f)),
            new Station("BUnderpass_SouthStair",       new Vector3( 34.3f,-0.72f,  10.2f)),
            // V6.1 (#251): 4 Engineered Hell & Shadow Under-Infrastructure Hideout OTS Camera Anti-Clip Stations!
            new Station("Hideout_AHell_Undercroft",    new Vector3(-14.4f, 0.36f,  17.9f)),
            new Station("Hideout_BHell_Undercroft",    new Vector3( 13.9f, 0.36f,  19.3f)),
            new Station("Hideout_MidShadow_Abutment",  new Vector3(  4.7f, 0.00f,  15.2f)),
            new Station("Hideout_BShortShadow_Dark",   new Vector3( 10.9f,-0.90f,   1.0f)),
        };

        float[] yaws = { 0f, 45f, 90f, 135f, 180f, 225f, 270f, 315f };
        float[] pitches = { -48f, -30f, 0f, 25f, 48f };
        float[] shoulders = { -0.48f, 0.48f };
        bool[] crouches = { false, true };

        var probeGo = new GameObject("__V5AuditProbeSphere") { hideFlags = HideFlags.HideAndDontSave };
        int ign = LayerMask.NameToLayer("Ignore Raycast");
        if (ign >= 0) probeGo.layer = ign;
        var probe = probeGo.AddComponent<SphereCollider>();
        probe.isTrigger = true;
        probe.radius = camRadius;
        var overlapBuf = new Collider[24];

        int total = 0, nearCornerStabs = 0, wrongSideLeaks = 0, centerInsideSolid = 0, undergroundScrapes = 0;
        var sampleFails = new List<string>();
        var stationFailCounts = new Dictionary<string, int>();

        float halfH = nearClip * Mathf.Tan(vFov * 0.5f * Mathf.Deg2Rad);
        float halfW = halfH * aspect;

        try
        {
            foreach (var st in stations)
            {
                int stFails = 0;
                foreach (bool crouch in crouches)
                {
                    float pivH = crouch ? 0.72f : 1.02f;
                    float shY = crouch ? 0.14f : 0.16f;
                    Vector3 root = st.feetPos + Vector3.up * pivH;

                    foreach (float yaw in yaws)
                    {
                        foreach (float pitch in pitches)
                        {
                            float targetBoom = ComputeBoom(pitch, crouch);
                            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
                            Vector3 fwd = rot * Vector3.forward;
                            Vector3 right = rot * Vector3.right;
                            Vector3 up = rot * Vector3.up;

                            foreach (float shX in shoulders)
                            {
                                total++;
                                float sm = -1f;
                                Vector3 camPos = BranchCameraAntiClipExtension.ResolveAntiClipPose(
                                    root, rot, shX, shY, targetBoom,
                                    nearClip, vFov, aspect,
                                    mask, probe, overlapBuf,
                                    0.18f, 0.22f, camRadius, 0.35f, 0.12f,
                                    ref sm, 0f);

                                bool fail = false;
                                // Check 1: Wrong side of wall (Linecast root -> camPos blocked)
                                if (Physics.Linecast(root, camPos, out RaycastHit wHit, mask, QueryTriggerInteraction.Ignore))
                                {
                                    wrongSideLeaks++; fail = true;
                                    if (sampleFails.Count < 10) sampleFails.Add($"WRONG_SIDE {st.name} c={crouch} y={yaw} p={pitch} hit={wHit.collider.name}");
                                }

                                // Check 2: Camera center physically inside a solid collider (tiny 0.04m sphere overlap)
                                int innerHits = Physics.OverlapSphereNonAlloc(camPos, 0.04f, overlapBuf, mask, QueryTriggerInteraction.Ignore);
                                for (int k = 0; k < innerHits; k++)
                                {
                                    if (overlapBuf[k] != null && overlapBuf[k] != probe && !overlapBuf[k].isTrigger)
                                    {
                                        centerInsideSolid++; fail = true;
                                        if (sampleFails.Count < 10) sampleFails.Add($"INSIDE {st.name} c={crouch} y={yaw} p={pitch} col={overlapBuf[k].name}");
                                        break;
                                    }
                                }

                                // Check 3: Near-plane 4-corner stab into solid geometry
                                Vector3 nc = camPos + fwd * nearClip;
                                bool cornerClip =
                                    Physics.Linecast(camPos, nc + up * halfH + right * halfW, mask, QueryTriggerInteraction.Ignore) ||
                                    Physics.Linecast(camPos, nc + up * halfH - right * halfW, mask, QueryTriggerInteraction.Ignore) ||
                                    Physics.Linecast(camPos, nc - up * halfH + right * halfW, mask, QueryTriggerInteraction.Ignore) ||
                                    Physics.Linecast(camPos, nc - up * halfH - right * halfW, mask, QueryTriggerInteraction.Ignore);
                                if (cornerClip)
                                {
                                    nearCornerStabs++; fail = true;
                                    if (sampleFails.Count < 10) sampleFails.Add($"CORNER_CLIP {st.name} c={crouch} y={yaw} p={pitch}");
                                }

                                // Check 4: Underground / floor scrape (near-plane bottom edge below floor!)
                                float nearBottomY = (nc - up * halfH).y;
                                if (Physics.Raycast(new Vector3(camPos.x, Mathf.Max(root.y, camPos.y) + 0.35f, camPos.z), Vector3.down, out RaycastHit fHit, 2.5f, mask, QueryTriggerInteraction.Ignore))
                                {
                                    if (fHit.normal.y > 0.45f && fHit.point.y <= root.y + 0.05f && nearBottomY < fHit.point.y + 0.02f)
                                    {
                                        undergroundScrapes++; fail = true;
                                        if (sampleFails.Count < 10) sampleFails.Add($"FLOOR_SCRAPE {st.name} c={crouch} y={yaw} p={pitch} botY={nearBottomY:F3} floorY={fHit.point.y:F3}");
                                    }
                                }
                                if (fail) stFails++;
                            }
                        }
                    }
                }
                if (stFails > 0) stationFailCounts[st.name] = stFails;
            }
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(probeGo);
        }

        int totalViolations = wrongSideLeaks + centerInsideSolid + nearCornerStabs + undergroundScrapes;
        bool pass = totalViolations == 0;
        var sb = new StringBuilder();
        sb.AppendLine("{");
        sb.AppendLine($"  \"overall_pass\": {(pass ? "true" : "false")},");
        sb.AppendLine($"  \"total_poses\": {total},");
        sb.AppendLine($"  \"near_clip_m\": {nearClip:F3},");
        sb.AppendLine($"  \"camera_radius_m\": {camRadius:F3},");
        sb.AppendLine($"  \"collision_mask_hex\": \"0x{mask.value:X8}\",");
        sb.AppendLine($"  \"wrong_side_leaks\": {wrongSideLeaks},");
        sb.AppendLine($"  \"center_inside_solid\": {centerInsideSolid},");
        sb.AppendLine($"  \"near_corner_stabs\": {nearCornerStabs},");
        sb.AppendLine($"  \"underground_scrapes\": {undergroundScrapes},");
        sb.AppendLine($"  \"total_violations\": {totalViolations}");
        sb.AppendLine("}");

        Directory.CreateDirectory(Path.GetDirectoryName(OutJsonPath) ?? ".");
        File.WriteAllText(OutJsonPath, sb.ToString(), Encoding.UTF8);

        string summary = $"V5_CAMERA_4800_AUDIT {(pass ? "PASS" : "FAIL")} | poses={total}, wrongSide={wrongSideLeaks}, inside={centerInsideSolid}, cornerStabs={nearCornerStabs}, floorScrapes={undergroundScrapes}, mask=0x{mask.value:X8}, near={nearClip:F2}, rad={camRadius:F2}";
        if (sampleFails.Count > 0) summary += "\nSamples:\n  " + string.Join("\n  ", sampleFails);
        return summary;
    }

    private static float ComputeBoom(float pitchDeg, bool crouch)
    {
        float baseL = 2.40f;
        if (pitchDeg > 12f)
        {
            float t = Mathf.InverseLerp(12f, 48f, pitchDeg);
            baseL = Mathf.Min(baseL, Mathf.Lerp(2.40f, 1.22f, t * t * (3f - 2f * t)));
        }
        else if (pitchDeg < (crouch ? -12f : -15f))
        {
            float t = Mathf.InverseLerp(crouch ? -12f : -15f, -48f, pitchDeg);
            baseL = Mathf.Min(baseL, Mathf.Lerp(2.40f, crouch ? 0.95f : 1.40f, t * t * (3f - 2f * t)));
        }
        return baseL;
    }
}
