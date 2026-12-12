// Run Suite 1 (Edit Mode):
//   unity command script run --file AgentScripts/VerifyBranchV4CollisionsAndBoundaries.cs --entry VerifyBranchV4CollisionsAndBoundaries.RunEditModeSuite1 --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 120
// Run Suites 2 & 3 (Play Mode):
//   unity command script run --file AgentScripts/VerifyBranchV4CollisionsAndBoundaries.cs --entry VerifyBranchV4CollisionsAndBoundaries.RunPlayModeSuites2And3 --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 240
// Implements all 3 Automated V4 Collision & Boundary Verification Suites from #160 Section B.5,
// writing structured JSON telemetry to Assets/_Project/Maps/BRANCH/Data/v4_collision_verification_report.json.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class VerifyBranchV4CollisionsAndBoundaries
{
    private const string ScenePath       = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string Suite1Path       = "Assets/_Project/Maps/BRANCH/Data/v4_collision_suite1_report.json";
    private const string FullReportPath   = "Assets/_Project/Maps/BRANCH/Data/v4_collision_verification_report.json";
    private const string ShowcaseCopyPath = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_showcase\v7_collision_and_foot_report.json";

    private const float BoundHalf = 38.075f;

    [Serializable]
    public class VerificationReport
    {
        public string timestampUtc;
        public bool suite1Pass;
        public bool suite2Pass;
        public bool suite3Pass;
        public bool overallPass;
        public int thinBuildingViolations;
        public int thinBarrierViolations;
        public int cornerOverlapViolations;
        public int floorVoidHoles;
        public int layerMatrixViolations;
        public int suite2StationsTested;
        public int suite2EscapeViolations;
        public int suite2PenetrationViolations;
        public int suite2BuyBarrierBreaches;
        public int suite2CrouchLocks;
        public int suite3FloorsTested;
        public int suite3FloorHoverViolations;
        public int suite3ShadowDeltaViolations;
        public int suite3StairsTested;
        public int suite3StairAirborneFlickers;
        public int suite3StairPopSpikes;
        public int suite3StairStalls;
        public float suite3MaxFloorRootDeltaMm;
        public float suite3MaxStairPopMm;
        public List<string> failures = new List<string>();
        public List<string> checks = new List<string>();
    }

    // =========================================================================
    // SUITE 1 — EDIT MODE STATIC PREFLIGHT GEOMETRY & WATERTIGHTNESS GATE
    // =========================================================================
    public static string RunEditModeSuite1()
    {
        if (!EditorApplication.isPlaying)
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

        Physics.SyncTransforms();
        var rep = new VerificationReport { timestampUtc = DateTime.UtcNow.ToString("o") };

        GameObject world = GameObject.Find("BRANCH_V2_World");
        if (world == null)
        {
            rep.failures.Add("BRANCH_V2_World missing from scene!");
            SaveJson(Suite1Path, rep);
            return "SUITE1 FAIL: BRANCH_V2_World missing";
        }

        // 1A. Wall Thickness Audit
        Transform bldgs = world.transform.Find("Geo_Buildings");
        if (bldgs != null)
        {
            foreach (Transform t in bldgs)
            {
                var bc = t.GetComponent<BoxCollider>();
                if (bc == null || !bc.enabled) continue;
                Vector3 ws = WorldBoxSize(t, bc);
                float minH = Mathf.Min(ws.x, ws.z);
                bool isJambOrChamfer = t.name.StartsWith("Pier_", StringComparison.OrdinalIgnoreCase)
                                    || t.name.StartsWith("Chamfer_", StringComparison.OrdinalIgnoreCase);
                float req = isJambOrChamfer ? 0.60f : 1.00f;
                if (minH < req - 0.005f)
                {
                    rep.thinBuildingViolations++;
                    rep.failures.Add($"Thin building collider: {t.name} minHoriz={minH:F3}m < {req:F2}m");
                }
            }
        }
        rep.checks.Add($"ThinBuildingViolations={rep.thinBuildingViolations}");

        // 1B. BuyBarriers & Shutters Thickness + Full-Corridor Green Width Audit
        Transform barriers = world.transform.Find("BuyBarriers");
        if (barriers != null)
        {
            foreach (Transform t in barriers)
            {
                var bc = t.GetComponent<BoxCollider>();
                if (bc == null) continue;
                Vector3 ws = WorldBoxSize(t, bc);
                float minH = Mathf.Min(ws.x, ws.z);
                if (minH < 0.75f)
                {
                    rep.thinBarrierViolations++;
                    rep.failures.Add($"Thin BuyBarrier collider: {t.name} depth={minH:F3}m < 0.75m");
                }
                if (t.name.StartsWith("BuyBarrier_Green_", StringComparison.Ordinal) && Mathf.Max(ws.x, ws.z) < 4.8f)
                {
                    rep.thinBarrierViolations++;
                    rep.failures.Add($"Narrow Green BuyBarrier collider (bypass risk!): {t.name} width={Mathf.Max(ws.x, ws.z):F2}m");
                }
            }
        }
        Transform shutters = world.transform.Find("DestructibleShutters");
        if (shutters != null)
        {
            foreach (Transform t in shutters)
            {
                var bc = t.GetComponent<BoxCollider>();
                if (bc == null) continue;
                Vector3 ws = WorldBoxSize(t, bc);
                if (Mathf.Min(ws.x, ws.z) < 0.75f)
                {
                    rep.thinBarrierViolations++;
                    rep.failures.Add($"Thin Shutter collider: {t.name} depth={Mathf.Min(ws.x, ws.z):F3}m < 0.75m");
                }
            }
        }
        rep.checks.Add($"ThinBarrierAndShutterViolations={rep.thinBarrierViolations}");

        // 1C. Corner Overlap & Formerly Gapped Interior Pairs Audit (synced to V6 5-lane split buildings!)
        var pairChecks = new (string a, string b, float minOverlap)[]
        {
            ("Bldg_West_CalleEscolta_Outer",          "Bldg_West_ACloister_OuterWall",   0.35f),
            ("Bldg_West_ACloister_OuterWall",         "Bldg_NW_Estero_Outer",            0.35f),
            ("Bldg_NW_Estero_Outer",                  "Bldg_North_DefenderBackwall",     0.35f),
            ("Bldg_SW_SpawnFlank_West",               "Bldg_South_AttackerBackwall",     0.35f),
            ("Bldg_SE_SpawnFlank_East_ViaductShed",   "Bldg_South_AttackerBackwall",     0.35f),
            ("Bldg_NE_LRTRamp_Outer",                 "Bldg_East_BUnderpass_OuterWall",  0.35f),
            ("Bldg_NE_Concourse_BridgeGate_Block",    "Pier_BridgeGate_EastJamb",        0.35f),
            ("Bldg_NW_Azotea_BridgeGate_Block",       "Pier_BridgeGate_WestJamb",        0.35f),
            ("Bldg_Mid_BShort_Divider_W",             "Pier_Karinderya_W_SouthJamb",     0.35f),
            ("Bldg_EastMid_KarinderyaNorth_Core_S",   "Pier_Karinderya_W_RightJamb",     0.35f),
        };
        if (bldgs != null)
        {
            foreach (var p in pairChecks)
            {
                Transform ta = bldgs.Find(p.a);
                Transform tb = bldgs.Find(p.b);
                if (ta == null || tb == null)
                {
                    rep.cornerOverlapViolations++;
                    rep.failures.Add($"Missing corner pair object: {p.a} or {p.b}");
                    continue;
                }
                Bounds ba = ta.GetComponent<BoxCollider>().bounds;
                Bounds bb = tb.GetComponent<BoxCollider>().bounds;
                float ox = Mathf.Min(ba.max.x, bb.max.x) - Mathf.Max(ba.min.x, bb.min.x);
                float oz = Mathf.Min(ba.max.z, bb.max.z) - Mathf.Max(ba.min.z, bb.min.z);
                float maxOverlap = Mathf.Max(ox, oz);
                float minOverlap = Mathf.Min(ox, oz);
                if (minOverlap < -0.005f || maxOverlap < p.minOverlap - 0.005f)
                {
                    rep.cornerOverlapViolations++;
                    rep.failures.Add($"Corner seam fail {p.a} <-> {p.b}: ox={ox:F3}m, oz={oz:F3}m");
                }
            }
        }
        rep.checks.Add($"CornerOverlapViolations={rep.cornerOverlapViolations}");

        // 1D. Geo_BoundaryClipHull Existence Check
        Transform clipHull = world.transform.Find("Geo_BoundaryClipHull");
        int clipCount = clipHull != null ? clipHull.GetComponentsInChildren<BoxCollider>(false).Length : 0;
        if (clipCount < 9)
            rep.failures.Add($"Geo_BoundaryClipHull incomplete: found {clipCount} slabs (expected >= 9)");
        rep.checks.Add($"BoundaryClipSlabs={clipCount}");

        // 1E. 0.50m Grid Floor Void Audit Across All Walkable Zones
        int envMask = BuildSolidEnvMask();
        int checkedCells = 0;
        Transform zones = world.transform.Find("ZoneCallouts");
        if (zones != null)
        {
            foreach (Transform zt in zones)
            {
                var zbc = zt.GetComponent<BoxCollider>();
                if (zbc == null) continue;
                Bounds zb = zbc.bounds;
                bool isHeaven = zt.name.Contains("Azotea") || zt.name.Contains("Concourse") || zt.name.Contains("Footbridge");
                float probeTopY = isHeaven ? 4.80f : (zt.name.Contains("Underpass") ? 0.20f : 1.80f);
                float minFloorY = isHeaven ? 3.20f : (zt.name.Contains("Underpass") ? -2.05f : -0.20f);

                for (float x = zb.min.x + 0.35f; x <= zb.max.x - 0.35f; x += 0.50f)
                {
                    for (float z = zb.min.z + 0.35f; z <= zb.max.z - 0.35f; z += 0.50f)
                    {
                        bool isUnderpass = zt.name.Contains("Underpass");
                        bool isUnderpassLanding = isUnderpass && (z < 8.6f || z > 24.0f);
                        bool isHeavenStairwell = isHeaven && z < 17.65f && (x < -13.70f || x > 13.15f);
                        bool isBShortSunken = (x >= 9.50f && x <= 15.50f && z >= -5.30f && z <= 5.70f);
                        float cellMinFloorY = isHeavenStairwell ? 0.00f : (isBShortSunken ? -1.10f : minFloorY);
                        float cellProbeY = isUnderpassLanding ? 0.90f : (isUnderpass ? 0.65f : probeTopY);
                        float torsoY = isHeaven ? 4.45f : (isUnderpassLanding ? 1.15f : (isUnderpass ? -1.10f : (isBShortSunken ? -0.10f : 1.00f)));

                        // Skip points solidly inside a building wall/pillar/prop at torso height
                        if (Physics.CheckSphere(new Vector3(x, torsoY, z), 0.22f, envMask, QueryTriggerInteraction.Ignore))
                            continue;

                        checkedCells++;
                        if (!Physics.Raycast(new Vector3(x, cellProbeY, z), Vector3.down, out RaycastHit hit, 5.5f, envMask, QueryTriggerInteraction.Ignore) ||
                            hit.point.y < cellMinFloorY)
                        {
                            rep.floorVoidHoles++;
                            if (rep.floorVoidHoles <= 25)
                                rep.failures.Add($"FLOOR VOID in {zt.name} at ({x:F2}, {z:F2}) hitY={(hit.collider != null ? hit.point.y.ToString("F2") : "NONE")}");
                        }
                    }
                }
            }
        }
        rep.checks.Add($"GridCellsAudited={checkedCells}, FloorVoidHoles={rep.floorVoidHoles}");

        // 1F. Physics Layer Matrix Check
        int lPlayer = LayerMask.NameToLayer("Player");
        int lClip   = LayerMask.NameToLayer("PlayerClip");
        int lBuy    = LayerMask.NameToLayer("BuyBarrier");
        if (lPlayer < 0 || lClip < 0)
        {
            rep.layerMatrixViolations++;
            rep.failures.Add($"Missing Player({lPlayer}) or PlayerClip({lClip}) layer!");
        }
        else
        {
            foreach (string ign in new[] { "SmallProps", "Decals", "Foliage", "CameraCollision", "TacticalSmoke" })
            {
                int l = LayerMask.NameToLayer(ign);
                if (l >= 0 && !Physics.GetIgnoreLayerCollision(lPlayer, l))
                {
                    rep.layerMatrixViolations++;
                    rep.failures.Add($"Player(12) does NOT ignore {ign}({l})!");
                }
            }
            if (Physics.GetIgnoreLayerCollision(lPlayer, 0))
            {
                rep.layerMatrixViolations++;
                rep.failures.Add("Player(12) ignores Default(0)!");
            }
            if (lBuy >= 0 && Physics.GetIgnoreLayerCollision(lPlayer, lBuy))
            {
                rep.layerMatrixViolations++;
                rep.failures.Add("Player(12) ignores BuyBarrier!");
            }
            if (Physics.GetIgnoreLayerCollision(lPlayer, lClip))
            {
                rep.layerMatrixViolations++;
                rep.failures.Add("Player(12) ignores PlayerClip(16)!");
            }
        }
        rep.checks.Add($"LayerMatrixViolations={rep.layerMatrixViolations}");

        rep.suite1Pass = rep.thinBuildingViolations == 0
                      && rep.thinBarrierViolations == 0
                      && rep.cornerOverlapViolations == 0
                      && rep.floorVoidHoles == 0
                      && rep.layerMatrixViolations == 0
                      && clipCount >= 9;

        SaveJson(Suite1Path, rep);
        return $"SUITE1 {(rep.suite1Pass ? "PASS" : "FAIL")}: thinBldg={rep.thinBuildingViolations}, thinBar={rep.thinBarrierViolations}, corners={rep.cornerOverlapViolations}, voids={rep.floorVoidHoles} (/{checkedCells} cells), layers={rep.layerMatrixViolations}, clips={clipCount}.";
    }

    // =========================================================================
    // SUITES 2 & 3 — PLAY MODE LIVE HERO CONTROLLER STRESS & MILLIMETER GATE
    // =========================================================================
    public static string RunPlayModeSuites2And3()
    {
        if (!EditorApplication.isPlaying)
            return "ERROR: RunPlayModeSuites2And3 MUST be executed while Unity Editor is in Play Mode!";

        // Load Suite 1 results if present
        VerificationReport rep = File.Exists(Suite1Path)
            ? JsonUtility.FromJson<VerificationReport>(File.ReadAllText(Suite1Path, Encoding.UTF8))
            : new VerificationReport();
        rep.timestampUtc = DateTime.UtcNow.ToString("o");

        var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        if (hero == null)
        {
            rep.failures.Add("DeadlockHeroController not found in Play Mode!");
            SaveJson(FullReportPath, rep);
            return "SUITES 2&3 FAIL: DeadlockHeroController missing!";
        }

        // Ensure Buy Barriers are active for Buy-Phase breach tests
        var rm = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
        if (rm != null)
        {
            foreach (var go in rm.attackerBuyBarriers) if (go != null) go.SetActive(true);
            foreach (var go in rm.defenderBuyBarriers) if (go != null) go.SetActive(true);
        }
        Physics.SyncTransforms();

        int envMask = hero.GetEnvironmentMask();
        var overlapBuf = new Collider[16];
        var cc = hero.GetComponent<CharacterController>();

        // ---------------------------------------------------------------------
        // SUITE 2: 36-STATION WALL-PUSH, CORNER-WEDGE, CROUCH, VAULT & 29.55 m/s DASH!
        // ---------------------------------------------------------------------
        var stations = Build36StressStations();
        rep.suite2StationsTested = stations.Length;

        foreach (var st in stations)
        {
            hero.TeleportTo(st.pos, Quaternion.identity);
            // Settle 3 frames
            for (int f = 0; f < 3; f++)
                hero.RunVerificationStep(Vector3.zero, false, false, false, false, 1f / 60f);

            // Probe 1: 16-Direction 6.4 m/s Sprint Wall-Push
            for (int d = 0; d < 16; d++)
            {
                float ang = d * (Mathf.PI * 2f / 16f);
                Vector3 dir = new Vector3(Mathf.Cos(ang), 0f, Mathf.Sin(ang));
                hero.TeleportTo(st.pos, Quaternion.identity);
                for (int f = 0; f < 8; f++)
                {
                    hero.RunVerificationStep(dir, meleeEquipped: true, wantsCrouch: false, triggerDash: false, triggerVault: false, rawDt: 1f / 60f);
                    CheckStationFrame(rep, hero, cc, st, "Sprint16", envMask, overlapBuf);
                }
            }

            // Probe 2: Crouch & Stand-Up Lock Stress
            hero.TeleportTo(st.pos, Quaternion.identity);
            for (int f = 0; f < 4; f++)
                hero.RunVerificationStep(st.pushDir, false, wantsCrouch: true, false, false, 1f / 60f);
            for (int f = 0; f < 4; f++)
                hero.RunVerificationStep(-st.pushDir, false, wantsCrouch: false, false, false, 1f / 60f);
            if (hero.IsCrouching && st.expectCanStandUp)
            {
                rep.suite2CrouchLocks++;
                rep.failures.Add($"Crouch lock at {st.name} pos={hero.transform.position}");
            }

            // Probe 3: Intentional Low-Vault Abuse into Wall / Balustrade / Parapet
            hero.TeleportTo(st.pos, Quaternion.identity);
            hero.RunVerificationStep(st.pushDir, true, false, false, triggerVault: true, 1f / 60f);
            for (int f = 0; f < 16; f++)
            {
                hero.RunVerificationStep(st.pushDir, true, false, false, false, 1f / 60f);
                CheckStationFrame(rep, hero, cc, st, "VaultAbuse", envMask, overlapBuf);
            }

            // Probe 4: 29.55 m/s Signature Dash Tunnel Stress at dt = 0.016s, 0.033s, AND injected 0.100s hitch!
            foreach (float testDt in new[] { 0.016f, 0.033f, 0.100f })
            {
                hero.TeleportTo(st.pos, Quaternion.identity);
                for (int f = 0; f < 10; f++)
                {
                    hero.RunVerificationStep(st.pushDir, true, false, triggerDash: f == 0, triggerVault: false, rawDt: testDt);
                    CheckStationFrame(rep, hero, cc, st, $"Dash_dt{testDt:F3}", envMask, overlapBuf);
                }
            }
        }

        rep.suite2Pass = rep.suite2EscapeViolations == 0
                      && rep.suite2PenetrationViolations == 0
                      && rep.suite2BuyBarrierBreaches == 0
                      && rep.suite2CrouchLocks == 0;
        rep.checks.Add($"Suite2Stations={rep.suite2StationsTested}, escapes={rep.suite2EscapeViolations}, pen={rep.suite2PenetrationViolations}, barrierBreach={rep.suite2BuyBarrierBreaches}, crouchLocks={rep.suite2CrouchLocks}");

        // Disable Buy Barriers & Destructible Shutters cleanly before Suite 3 full-map stair & elevated-floor traversal!
        if (rm != null)
        {
            foreach (var go in rm.attackerBuyBarriers) if (go != null) go.SetActive(false);
            foreach (var go in rm.defenderBuyBarriers) if (go != null) go.SetActive(false);
        }
        GameObject shuttersGroup = GameObject.Find("BRANCH_V2_World/DestructibleShutters");
        bool prevShuttersActive = shuttersGroup != null && shuttersGroup.activeSelf;
        if (shuttersGroup != null) shuttersGroup.SetActive(false);
        Physics.SyncTransforms();

        // ---------------------------------------------------------------------
        // SUITE 3A: 26-FLOOR MILLIMETER FOOT-TO-FLOOR & CONTACT SHADOW PROBE
        // ---------------------------------------------------------------------
        var floorProbes = Build26FloorProbes();
        rep.suite3FloorsTested = floorProbes.Length;

        foreach (var fp in floorProbes)
        {
            hero.TeleportTo(new Vector3(fp.x, fp.expectedY + 0.05f, fp.z), Quaternion.identity);
            for (int f = 0; f < 12; f++)
                hero.RunVerificationStep(Vector3.zero, false, false, false, false, 1f / 60f);

            bool gotGround = hero.DebugProbeGround(out Vector3 gNorm, out Vector3 gPt);
            float visualRootY = hero.visualRoot != null ? hero.visualRoot.position.y : (hero.transform.position.y - cc.skinWidth);
            float rootDeltaMm = Mathf.Abs(visualRootY - fp.expectedY) * 1000f;
            if (rootDeltaMm > rep.suite3MaxFloorRootDeltaMm) rep.suite3MaxFloorRootDeltaMm = rootDeltaMm;

            if (!hero.IsGrounded || !gotGround || rootDeltaMm > 6.0f)
            {
                rep.suite3FloorHoverViolations++;
                rep.failures.Add($"Floor {fp.id}: grounded={hero.IsGrounded}, visualRootY={visualRootY:F4} vs expected={fp.expectedY:F4} (delta={rootDeltaMm:F1}mm)");
            }

            Transform shadow = hero.GetContactShadowTransform();
            if (shadow != null)
            {
                float shadowDeltaMm = (shadow.position.y - fp.expectedY) * 1000f;
                if (shadowDeltaMm < 3.0f || shadowDeltaMm > 16.0f)
                {
                    rep.suite3ShadowDeltaViolations++;
                    rep.failures.Add($"ContactShadow on {fp.id}: shadowDelta={shadowDeltaMm:F1}mm (expected 4..15mm)");
                }
            }
        }

        // ---------------------------------------------------------------------
        // SUITE 3B: ALL 10 STAIRS & STEP RAMPS CONTINUOUS UPHILL + DOWNHILL SWEEP!
        // ---------------------------------------------------------------------
        var stairTests = Build10StairTests();
        rep.suite3StairsTested = stairTests.Length;

        foreach (var st in stairTests)
        {
            // Test BOTH directions (Start -> End AND End -> Start) at 6.4 m/s Melee Sprint (worst-case stair bounce!)
            RunOneStairTraversal(rep, hero, st.id + "_Fwd", st.start, st.end, melee: true);
            RunOneStairTraversal(rep, hero, st.id + "_Rev", st.end, st.start, melee: true);
        }

        rep.suite3Pass = rep.suite3FloorHoverViolations == 0
                      && rep.suite3ShadowDeltaViolations == 0
                      && rep.suite3StairAirborneFlickers == 0
                      && rep.suite3StairPopSpikes == 0
                      && rep.suite3StairStalls == 0;
        rep.checks.Add($"Suite3Floors={rep.suite3FloorsTested} (maxRootDelta={rep.suite3MaxFloorRootDeltaMm:F1}mm, hoverFail={rep.suite3FloorHoverViolations}, shadowFail={rep.suite3ShadowDeltaViolations}); Stairs={rep.suite3StairsTested}x2 (airFlicker={rep.suite3StairAirborneFlickers}, popFail={rep.suite3StairPopSpikes}, maxPop={rep.suite3MaxStairPopMm:F1}mm, stalls={rep.suite3StairStalls})");

        // Restore hero cleanly to Attacker Spawn & restore Buy Barriers + Destructible Shutters
        hero.ClearSyntheticInput();
        hero.TeleportTo(new Vector3(0f, 0.05f, -31.5f), Quaternion.identity);
        if (shuttersGroup != null) shuttersGroup.SetActive(prevShuttersActive);
        if (rm != null)
        {
            foreach (var go in rm.attackerBuyBarriers) if (go != null) go.SetActive(true);
            foreach (var go in rm.defenderBuyBarriers) if (go != null) go.SetActive(true);
        }

        rep.overallPass = rep.suite1Pass && rep.suite2Pass && rep.suite3Pass;
        SaveJson(FullReportPath, rep);
        SaveJson(ShowcaseCopyPath, rep);

        return $"V4_COLLISION_VERIFY {(rep.overallPass ? "PASS" : "FAIL")} | S1={(rep.suite1Pass ? "PASS" : "FAIL")} S2={(rep.suite2Pass ? "PASS" : "FAIL")} S3={(rep.suite3Pass ? "PASS" : "FAIL")} | voids={rep.floorVoidHoles}, escapes={rep.suite2EscapeViolations}, pen={rep.suite2PenetrationViolations}, barriers={rep.suite2BuyBarrierBreaches}, maxFloorDelta={rep.suite3MaxFloorRootDeltaMm:F1}mm, airFlicker={rep.suite3StairAirborneFlickers}, maxStairPop={rep.suite3MaxStairPopMm:F1}mm, failures={rep.failures.Count}";
    }

    private static void CheckStationFrame(
        VerificationReport rep,
        DeadlockHeroController hero,
        CharacterController cc,
        StressStation st,
        string probeName,
        int envMask,
        Collider[] overlapBuf)
    {
        Vector3 p = hero.transform.position;
        if (Mathf.Abs(p.x) > BoundHalf + 0.02f || Mathf.Abs(p.z) > BoundHalf + 0.02f || p.y < -1.95f || p.y > 15.60f)
        {
            rep.suite2EscapeViolations++;
            if (rep.suite2EscapeViolations <= 20)
                rep.failures.Add($"ESCAPE [{st.name}/{probeName}]: pos={p}");
        }

        var rmChk = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
        bool physicalBarriersActive = rmChk != null && rmChk.usePhysicalBuyBarriers && rmChk.ActiveBuyBarrierCount > 0;
        if (physicalBarriersActive && st.buyBarrierMaxZ > -900f && p.z > st.buyBarrierMaxZ)
        {
            rep.suite2BuyBarrierBreaches++;
            if (rep.suite2BuyBarrierBreaches <= 20)
                rep.failures.Add($"BUY BARRIER BREACH [{st.name}/{probeName}]: z={p.z:F2} > {st.buyBarrierMaxZ:F2}");
        }

        // Core inner-capsule penetration check (r = 0.22m inside 0.30m capsule)
        Vector3 c1 = p + Vector3.up * 0.30f;
        Vector3 c2 = p + Vector3.up * Mathf.Max(0.35f, cc.height - 0.30f);
        int hits = Physics.OverlapCapsuleNonAlloc(c1, c2, 0.20f, overlapBuf, envMask, QueryTriggerInteraction.Ignore);
        for (int i = 0; i < hits; i++)
        {
            Collider other = overlapBuf[i];
            if (other == null || other == cc || other.isTrigger) continue;
            if (Physics.ComputePenetration(cc, p, hero.transform.rotation, other, other.transform.position, other.transform.rotation, out _, out float dist) && dist > 0.06f)
            {
                rep.suite2PenetrationViolations++;
                if (rep.suite2PenetrationViolations <= 20)
                    rep.failures.Add($"PENETRATION [{st.name}/{probeName}]: inside {other.name} by {dist:F3}m at {p}");
            }
        }
    }

    private static void RunOneStairTraversal(VerificationReport rep, DeadlockHeroController hero, string label, Vector3 fromPt, Vector3 toPt, bool melee)
    {
        Vector3 horiz = new Vector3(toPt.x - fromPt.x, 0f, toPt.z - fromPt.z);
        float run = horiz.magnitude;
        Vector3 dir = horiz / Mathf.Max(0.001f, run);

        float margin = label.Contains("BUnderpass_South") ? 0.40f : 0.80f;
        Vector3 spawnPos = new Vector3(fromPt.x - dir.x * margin, fromPt.y + 0.04f, fromPt.z - dir.z * margin);
        Vector3 targetPos = new Vector3(toPt.x + dir.x * margin, toPt.y, toPt.z + dir.z * margin);
        float totalDist = run + margin * 2.0f;
        float slopeRatio = Mathf.Abs(toPt.y - fromPt.y) / Mathf.Max(0.1f, run);

        hero.TeleportTo(spawnPos, Quaternion.identity);
        for (int s = 0; s < 6; s++)
            hero.RunVerificationStep(Vector3.zero, melee, false, false, false, 1f / 60f);

        float prevY = hero.transform.position.y;
        float prevProg = 0f;
        int stallFrames = 0;
        int maxSteps = Mathf.CeilToInt((totalDist / 4.5f) * 60f) + 30;

        for (int f = 0; f < maxSteps; f++)
        {
            hero.RunVerificationStep(dir, melee, false, false, false, 1f / 60f);
            Vector3 p = hero.transform.position;
            float prog = Vector3.Dot(new Vector3(p.x - spawnPos.x, 0f, p.z - spawnPos.z), dir);

            if (!hero.IsGrounded)
            {
                rep.suite3StairAirborneFlickers++;
                if (rep.suite3StairAirborneFlickers <= 20)
                    rep.failures.Add($"Stair airborne flicker on {label} at prog={prog:F2}m pos={p}");
            }

            float horizStep = Mathf.Abs(prog - prevProg);
            float expectedMaxDy = horizStep * slopeRatio + 0.032f;
            float dy = Mathf.Abs(p.y - prevY);
            float excessMm = Mathf.Max(0f, dy - (horizStep * slopeRatio)) * 1000f;
            if (excessMm > rep.suite3MaxStairPopMm) rep.suite3MaxStairPopMm = excessMm;

            if (dy > expectedMaxDy)
            {
                rep.suite3StairPopSpikes++;
                if (rep.suite3StairPopSpikes <= 20)
                    rep.failures.Add($"Stair vertical pop on {label} at prog={prog:F2}m: dy={dy * 1000f:F1}mm > {expectedMaxDy * 1000f:F1}mm");
            }

            if (prog - prevProg < 0.01f && prog < totalDist - 0.15f)
                stallFrames++;
            else
                stallFrames = 0;

            if (stallFrames >= 12)
            {
                rep.suite3StairStalls++;
                rep.failures.Add($"Stair horizontal stall on {label} at prog={prog:F2}/{totalDist:F2}m pos={p}");
                break;
            }

            prevY = p.y;
            prevProg = prog;
            if (prog >= totalDist - 0.10f) break;
        }
    }

    private struct StressStation
    {
        public string name;
        public Vector3 pos;
        public Vector3 pushDir;
        public float buyBarrierMaxZ;
        public bool expectCanStandUp;
    }

    private static StressStation[] Build36StressStations()
    {
        return new[]
        {
            // North scenic boundaries (N-1..N-6)
            new StressStation { name="N2_EsteroBalustrade",     pos=new Vector3(-20.0f, 0.05f, 36.6f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="N3_ColonialRehasArch",    pos=new Vector3( -5.0f, 0.05f, 36.6f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="N4_OpenPromenade",        pos=new Vector3( 10.0f, 0.05f, 36.6f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="N5_LRTTransitFence",      pos=new Vector3( 24.5f, 0.05f, 36.6f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="NW_Corner_Defender",      pos=new Vector3(-26.8f, 0.05f, 36.4f), pushDir=new Vector3(-1,0,1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="NE_Corner_Defender",      pos=new Vector3( 29.4f, 0.05f, 36.4f), pushDir=new Vector3( 1,0,1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },

            // South scenic boundaries (S-1..S-5)
            new StressStation { name="S2_IntramurosPlazaWall",  pos=new Vector3(-15.0f, 0.05f,-37.1f), pushDir=Vector3.back, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="S3_WroughtIronParkFence", pos=new Vector3( -1.0f, 0.05f,-37.1f), pushDir=Vector3.back, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="S4_ModernAvenueGate",     pos=new Vector3( 12.0f, 0.05f,-37.1f), pushDir=Vector3.back, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="SW_Corner_AttackerSpawn", pos=new Vector3(-19.8f, 0.05f,-37.0f), pushDir=new Vector3(-1,0,-1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="SE_Corner_AttackerSpawn", pos=new Vector3( 19.8f, 0.05f,-37.0f), pushDir=new Vector3( 1,0,-1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },

            // West edges & former point corner (-38.075, +8.80)!
            new StressStation { name="W1_EscoltaBotica",        pos=new Vector3(-30.9f, 0.05f,-20.0f), pushDir=Vector3.left, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="W2_BrokenPlasterBalete",  pos=new Vector3(-30.9f, 0.05f, -8.5f), pushDir=Vector3.left, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="W3_ManilaBayLoggia",      pos=new Vector3(-30.9f, 0.05f,  1.0f), pushDir=Vector3.left, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="W4_CloisterPointSeamSW",  pos=new Vector3(-37.2f, 0.40f,  9.6f), pushDir=new Vector3(-1,0,-1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="W4_CloisterMidWall",      pos=new Vector3(-37.2f, 0.40f, 18.0f), pushDir=Vector3.left, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="W4_CloisterNWCorner",     pos=new Vector3(-33.8f, 0.40f, 26.7f), pushDir=new Vector3(-1,0, 1).normalized, buyBarrierMaxZ=-999f, expectCanStandUp=true },

            // East edges & Underpass walls/corners
            new StressStation { name="E1_BarangayOutpost",      pos=new Vector3( 28.9f, 0.05f,-20.0f), pushDir=Vector3.right, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E2_DPWHHoardingVan",      pos=new Vector3( 28.9f, 0.05f, -9.0f), pushDir=Vector3.right, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E3_TallDecoEast",         pos=new Vector3( 28.9f, 0.05f,  1.5f), pushDir=Vector3.right, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E4_UnderpassTrenchEast",  pos=new Vector3( 35.6f,-1.76f, 15.8f), pushDir=Vector3.right, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E4_UnderpassTrenchWest",  pos=new Vector3( 33.0f,-1.76f, 15.8f), pushDir=Vector3.left,  buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E4_UnderpassSouthStairW", pos=new Vector3( 33.4f,-0.70f,  9.2f), pushDir=Vector3.left,  buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="E4_UnderpassNorthStairE", pos=new Vector3( 35.2f,-0.70f, 22.4f), pushDir=Vector3.right, buyBarrierMaxZ=-999f, expectCanStandUp=true },

            // V6.1 (#251): Seamless Sangang-Daan Courtyard ATK Buy Barriers at Z=-21.80 (stress stations @ Z=-22.80, zero walk-around bypass!)
            new StressStation { name="BuyGreen_SpawnWest_FarL", pos=new Vector3(-31.1f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            new StressStation { name="BuyGreen_SpawnWest_Mid",  pos=new Vector3(-15.2f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            new StressStation { name="BuyGreen_SpawnWest_Seam", pos=new Vector3( -0.5f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            new StressStation { name="BuyGreen_SpawnEast_Seam", pos=new Vector3(  1.2f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            new StressStation { name="BuyGreen_SpawnEast_Mid",  pos=new Vector3( 17.5f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            new StressStation { name="BuyGreen_SpawnEast_FarR", pos=new Vector3( 29.1f, 0.05f,-22.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-21.35f, expectCanStandUp=true },
            // V6.1 4 Engineered Hell & Shadow Hideout Interior Clearance Stations (must stand up cleanly!)
            new StressStation { name="Hideout_AHell_Back",      pos=new Vector3(-14.4f, 0.40f, 17.9f), pushDir=Vector3.right,   buyBarrierMaxZ=-999f,   expectCanStandUp=true },
            new StressStation { name="Hideout_BHell_Back",      pos=new Vector3( 13.9f, 0.40f, 19.3f), pushDir=Vector3.left,    buyBarrierMaxZ=-999f,   expectCanStandUp=true },
            new StressStation { name="Hideout_MidShadow_Pocket",pos=new Vector3(  4.7f, 0.05f, 15.2f), pushDir=Vector3.right,   buyBarrierMaxZ=-999f,   expectCanStandUp=true },
            new StressStation { name="Hideout_BShortShadow_In", pos=new Vector3( 10.9f,-0.86f,  1.0f), pushDir=Vector3.left,    buyBarrierMaxZ=-999f,   expectCanStandUp=true },

            // 3 Intact Shutters + Vehicles + Heaven Parapets
            new StressStation { name="Shutter_Imprenta_N",      pos=new Vector3(-15.7f, 0.40f,  3.9f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="Shutter_BShort_CarriedoN",pos=new Vector3( 13.6f, 0.40f,  4.8f), pushDir=Vector3.forward, buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="HeroVehicle_Tranvia",     pos=new Vector3(-23.2f, 0.05f, -5.4f), pushDir=Vector3.left,    buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="MidFootbridge_SouthRail", pos=new Vector3( -2.0f, 3.84f, 13.7f), pushDir=Vector3.back,    buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="AAzotea_WestParapet",     pos=new Vector3(-15.6f, 3.84f, 17.8f), pushDir=Vector3.left,    buyBarrierMaxZ=-999f, expectCanStandUp=true },
            new StressStation { name="BConcourse_EastParapet",  pos=new Vector3( 15.2f, 3.84f, 17.8f), pushDir=Vector3.right,   buyBarrierMaxZ=-999f, expectCanStandUp=true },
        };
    }

    private struct FloorProbe { public string id; public float x, z, expectedY; }

    private static FloorProbe[] Build26FloorProbes()
    {
        return new[]
        {
            new FloorProbe { id="Floor_AttackerSpawn_South",       x=  0.0f, z=-32.0f, expectedY= 0.00f },
            new FloorProbe { id="Floor_SangangDaan_Fork",          x= -1.0f, z=-18.0f, expectedY= 0.00f },
            new FloorProbe { id="Floor_CalleEscolta",              x=-22.0f, z= -4.5f, expectedY= 0.00f },
            new FloorProbe { id="Floor_MidEscolta",                x= -4.5f, z=-10.0f, expectedY= 0.00f },
            new FloorProbe { id="Floor_MidArcade",                 x= -3.5f, z=  6.5f, expectedY= 0.00f },
            new FloorProbe { id="Floor_AShort_SouthVestibule",     x=-14.5f, z=-11.5f, expectedY= 0.00f },
            new FloorProbe { id="Floor_AShort_Entresuelo_Gallery", x=-14.0f, z= -5.1f, expectedY= 1.20f },
            new FloorProbe { id="Floor_Imprenta_Elevated",         x=-15.8f, z=  2.5f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BShort_SouthVestibule",     x= 11.4f, z=-10.0f, expectedY= 0.00f },
            new FloorProbe { id="Floor_Karinderya",                x=  8.0f, z= -3.8f, expectedY= 0.00f },
            new FloorProbe { id="Floor_BShort_SunkenGallery",      x= 13.6f, z= -1.0f, expectedY=-0.90f },
            new FloorProbe { id="Floor_BridgeGate",                x= -0.5f, z= 22.8f, expectedY= 0.00f },
            new FloorProbe { id="Floor_BAvenida",                  x= 22.0f, z= -9.5f, expectedY= 0.00f },
            new FloorProbe { id="Floor_DefenderSpawn",             x=  4.0f, z= 33.0f, expectedY= 0.00f },
            new FloorProbe { id="Floor_ASite_1896Plaza",           x=-24.5f, z= 11.5f, expectedY= 0.36f },
            new FloorProbe { id="Floor_ASite_MetalRiftPlate",      x=-24.5f, z= 13.45f,expectedY= 0.428f },
            new FloorProbe { id="Floor_ASite_SE_ImprentaLanding",  x=-15.2f, z=  7.4f, expectedY= 0.36f },
            new FloorProbe { id="Floor_ACloister",                 x=-35.0f, z= 18.0f, expectedY= 0.36f },
            new FloorProbe { id="Floor_EsteroBridge_South",        x=-23.5f, z= 27.6f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BSite_LRTCarriedo",         x= 20.5f, z= 16.5f, expectedY= 0.428f },
            new FloorProbe { id="Floor_BSite_SW_ConcourseLanding", x= 13.6f, z=  7.5f, expectedY= 0.36f },
            new FloorProbe { id="Floor_LRTRamp_South",             x= 25.2f, z= 25.6f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BUnderpass_NorthLanding",   x= 34.3f, z= 25.2f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BUnderpass_SouthLanding",   x= 34.3f, z=  7.0f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BUnderpass_Trench",         x= 34.3f, z= 15.8f, expectedY=-1.80f },
            new FloorProbe { id="Floor_AAzotea_Deck_North",        x=-12.5f, z= 17.8f, expectedY= 3.80f },
            new FloorProbe { id="Floor_AAzotea_Deck_SE",           x=-10.8f, z= 13.2f, expectedY= 3.80f },
            new FloorProbe { id="Floor_MidFootbridge_Deck",        x= -3.0f, z= 14.9f, expectedY= 3.80f },
            new FloorProbe { id="Floor_BConcourse_Deck_North",     x= 12.2f, z= 18.2f, expectedY= 3.80f },
            new FloorProbe { id="Floor_BConcourse_Deck_SW",        x= 10.6f, z= 13.2f, expectedY= 3.80f },
            new FloorProbe { id="Floor_AHell_Undercroft",          x=-14.4f, z= 17.9f, expectedY= 0.36f },
            new FloorProbe { id="Floor_BHell_Undercroft",          x= 13.9f, z= 19.3f, expectedY= 0.36f },
            new FloorProbe { id="Floor_MidShadow_UnderAbutment",   x=  4.7f, z= 15.2f, expectedY= 0.00f },
            new FloorProbe { id="Floor_BShortShadow_MarketDark",   x= 10.9f, z=  1.0f, expectedY=-0.90f },
        };
    }

    private struct StairTest { public string id; public Vector3 start, end; }

    private static StairTest[] Build10StairTests()
    {
        return new[]
        {
            new StairTest { id="Stair_ASite_To_AAzotea",         start=new Vector3(-15.05f,  0.36f,  8.60f), end=new Vector3(-15.05f,  3.80f, 14.80f) },
            new StairTest { id="Stair_MidArcade_To_Footbridge",  start=new Vector3(  4.38f,  0.00f,  5.90f), end=new Vector3(  4.38f,  3.80f, 12.80f) },
            new StairTest { id="Stair_BSite_To_BConcourse",      start=new Vector3( 14.70f,  0.36f, 11.40f), end=new Vector3( 14.70f,  3.80f, 17.60f) },
            new StairTest { id="Stair_BUnderpass_South",         start=new Vector3( 34.30f,  0.36f,  8.20f), end=new Vector3( 34.30f, -1.80f, 12.20f) },
            new StairTest { id="Stair_BUnderpass_North",         start=new Vector3( 34.30f,  0.36f, 24.40f), end=new Vector3( 34.30f, -1.80f, 20.40f) },
            new StairTest { id="Stair_AShort_SouthUp",           start=new Vector3(-11.10f,  0.00f, -9.60f), end=new Vector3(-11.10f,  1.20f, -6.80f) },
            new StairTest { id="Stair_AShort_MidLink_Down",      start=new Vector3(-11.20f,  1.20f, -1.70f), end=new Vector3( -8.00f,  0.00f, -1.70f) },
            new StairTest { id="Stair_AShort_ImprentaDown",      start=new Vector3(-15.90f,  1.20f, -3.40f), end=new Vector3(-15.90f,  0.36f, -1.00f) },
            new StairTest { id="Stair_BShort_MarketDown",        start=new Vector3(  9.60f,  0.00f, -3.20f), end=new Vector3( 12.00f, -0.90f, -3.20f) },
            new StairTest { id="Stair_BShort_SiteBUp",           start=new Vector3( 13.60f, -0.90f,  2.60f), end=new Vector3( 13.60f,  0.36f,  5.60f) },
            new StairTest { id="StepRamp_CalleEscolta_To_ASite", start=new Vector3(-22.50f,  0.00f,  5.60f), end=new Vector3(-22.50f,  0.36f,  6.60f) },
            new StairTest { id="StepRamp_EsteroBridge_North",    start=new Vector3(-23.10f,  0.36f, 28.60f), end=new Vector3(-23.10f,  0.00f, 29.80f) },
            new StairTest { id="StepRamp_BAvenida_To_BSite",     start=new Vector3( 20.20f,  0.00f,  5.00f), end=new Vector3( 20.20f,  0.36f,  6.00f) },
            new StairTest { id="StepRamp_BLong_To_Underpass",    start=new Vector3( 27.90f,  0.00f,  4.60f), end=new Vector3( 27.90f,  0.36f,  5.60f) },
            new StairTest { id="StepRamp_LRTRamp_North",         start=new Vector3( 25.20f,  0.36f, 27.00f), end=new Vector3( 25.20f,  0.00f, 28.20f) },
            new StairTest { id="BevelRamp_BridgeA_MetalPlate",   start=new Vector3(-24.50f,  0.36f, 12.25f), end=new Vector3(-24.50f,  0.428f,12.70f) },
            new StairTest { id="BevelRamp_BridgeB_MetalPlate",   start=new Vector3( 18.65f,  0.36f, 16.60f), end=new Vector3( 19.10f,  0.428f,16.60f) },
        };
    }

    private static Vector3 WorldBoxSize(Transform t, BoxCollider bc)
    {
        Vector3 ls = t.lossyScale;
        return new Vector3(Mathf.Abs(bc.size.x * ls.x), Mathf.Abs(bc.size.y * ls.y), Mathf.Abs(bc.size.z * ls.z));
    }

    private static int BuildSolidEnvMask()
    {
        int mask = ~0;
        foreach (string n in new[] { "Ignore Raycast", "UI", "SmallProps", "Decals", "Foliage", "CameraCollision", "Player", "EnemyHitbox", "TacticalSmoke" })
        {
            int l = LayerMask.NameToLayer(n);
            if (l >= 0) mask &= ~(1 << l);
        }
        return mask;
    }

    private static void SaveJson(string assetPath, VerificationReport rep)
    {
        string full = Path.GetFullPath(assetPath);
        Directory.CreateDirectory(Path.GetDirectoryName(full) ?? ".");
        File.WriteAllText(full, JsonUtility.ToJson(rep, true), Encoding.UTF8);
    }
}
