// Run standalone OR invoked automatically by AssembleBranchV3World.cs:
//   unity command script run --file AgentScripts/UpgradeBranchV4CollidersAndBoundaries.cs --entry UpgradeBranchV4CollidersAndBoundaries.Run --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 120
// Implements 100% of #160 Part B.1-B.4:
//   1. Seals ALL 9 playable floor void pits (4 Underpass stair voids, Azotea & BConcourse under-deck, LRT Ramp flanks, NW A-Site junction).
//   2. Enforces >=0.40m corner overlaps on all 6 outer corners (kills (-38.075, +8.80) point seam!) & closes all 4 interior wall gaps (50-400mm).
//   3. Thickens all <0.60m colliders (BridgePortal jambs -> 0.70m, Karinderya jambs -> >=0.65m, MidFootbridge exterior PlayerClip -> 0.65m,
//      ALL 9 BuyBarriers & 3 Shutters -> 0.80m collider depth; BuyBarrier_Green_* spans full corridor + 0.40m overlap while visual stays trimmed!).
//   4. Builds continuous 2.0m-thick Geo_BoundaryClipHull on Layer 16 PlayerClip (Y=-4..16m) + SkyCeiling + SafetySubFloor_CatchSlab.
//   5. Syncs 1:1 visual-collider transforms on HeroVehicle_Tranvia_1896 & Cover_MidFootbridge_CenterPillar_2p45m.
//   6. Trims ALL 5 high-floor colliders to exact ramp tops (kills 288mm Imprenta step wall!) and replaces ALL 10 Geo_Stairs
//      overhanging tilted cubes with flush 8-vertex convex prism MeshColliders (0.000m lip poke!) persisted in BRANCH_V4_FlushRampColliders.asset.

using System;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class UpgradeBranchV4CollidersAndBoundaries
{
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string RampAssetPath = "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V4_FlushRampColliders.asset";

    public static string Run()
    {
        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        string report = ApplyToActiveScene();
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();
        return report;
    }

    public static string RebuildNavMeshAndVerify10Routes()
    {
        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        var nav = UnityEngine.Object.FindAnyObjectByType<Unity.AI.Navigation.NavMeshSurface>();
        if (nav == null) return "NO_NAVMESH_SURFACE";
        var b = GameObject.Find("BRANCH_V2_World/BuyBarriers");
        var s = GameObject.Find("BRANCH_V2_World/DestructibleShutters");
        bool pb = b != null && b.activeSelf, ps = s != null && s.activeSelf;
        if (b != null) b.SetActive(false);
        if (s != null) s.SetActive(false);
        nav.BuildNavMesh();
        if (b != null) b.SetActive(pb);
        if (s != null) s.SetActive(ps);

        // V6.1 (#251/#252): Verify ALL 14 non-straight 5-lane tactical routes (R01..R14) + 4 Hell/Shadow hideouts + direct North Underpass exit!
        var routes = new (string name, Vector3 a, Vector3 b, float maxLen)[]
        {
            ("R01_ALong_Atk->ASiteW",        new Vector3(-16.0f, 0.0f, -31.0f),  new Vector3(-22.5f, 0.36f, 14.5f), 70.0f),
            ("R02_ALong_CloisterWrap",       new Vector3(-28.0f, 0.0f, -13.6f),  new Vector3(-26.5f, 0.36f, 23.0f), 75.0f),
            ("R03_AShort_Atk->ASiteSE",      new Vector3(-10.0f, 0.0f, -30.5f),  new Vector3(-18.2f, 0.36f, 12.5f), 68.0f),
            ("R04_AShort_Entres->MidLink",   new Vector3(-15.2f, 0.0f, -13.6f),  new Vector3( -3.5f, 0.00f,  0.0f), 36.0f),
            ("R05_Mid_Atk->MidArcade",       new Vector3(  0.0f, 0.0f, -32.0f),  new Vector3(  0.0f, 0.00f,  4.5f), 54.0f),
            ("R06_Mid->AAzoteaHeaven",       new Vector3(  0.0f, 0.0f,   4.5f),  new Vector3(-13.5f, 3.80f, 16.5f), 42.0f),
            ("R07_Mid->BConcourseHeaven",    new Vector3(  0.0f, 0.0f,   4.5f),  new Vector3( 12.5f, 3.80f, 18.0f), 34.0f),
            ("R08_Mid->DefSpawnBridgeGate",  new Vector3(  0.0f, 0.0f,   4.5f),  new Vector3(  0.0f, 0.00f, 32.5f), 36.0f),
            ("R09_BShort_Atk->BSiteSW",      new Vector3( 10.0f, 0.0f, -30.5f),  new Vector3( 20.5f, 0.36f, 14.5f), 72.0f),
            ("R10_BShort_Karind->MidLink",   new Vector3( 11.4f, 0.0f, -13.6f),  new Vector3(  2.5f, 0.00f, -2.5f), 28.0f),
            ("R11_BShort->BConcourseStair",  new Vector3( 13.6f, 0.36f,  6.2f),  new Vector3( 12.5f, 3.80f, 18.2f), 24.0f),
            ("R12_BLong_Atk->BSiteE",        new Vector3( 16.0f, 0.0f, -30.5f),  new Vector3( 22.5f, 0.36f, 15.5f), 68.0f),
            ("R13_BLong_UnderpassFlank",     new Vector3( 22.0f, 0.0f, -13.6f),  new Vector3( 34.3f,-1.80f, 15.7f), 50.0f),
            ("R14_DefSpawn_CTRotate_A->B",   new Vector3(-21.5f, 0.36f, 17.5f),  new Vector3( 22.5f, 0.36f, 16.4f), 96.0f),
            // V6.1 4 Engineered Under-Infrastructure Hell & Shadow Hideout Reachability Checks
            ("H01_ASite->AHell_Undercroft",  new Vector3(-21.5f, 0.36f, 17.5f),  new Vector3(-14.4f, 0.36f, 17.9f), 16.0f),
            ("H02_BSite->BHell_Undercroft",  new Vector3( 20.5f, 0.36f, 18.5f),  new Vector3( 13.9f, 0.36f, 19.3f), 16.0f),
            ("H03_Mid->MidShadow_Abutment",  new Vector3(  0.0f, 0.00f, 14.5f),  new Vector3(  4.7f, 0.00f, 15.2f), 12.0f),
            ("H04_BShort->BShortShadow_Dark",new Vector3( 13.6f,-0.90f,  0.8f),  new Vector3( 10.9f,-0.90f,  1.0f),  8.0f),
        };
        int pass = 0;
        var failed = new List<string>();
        foreach (var r in routes)
        {
            bool hA = UnityEngine.AI.NavMesh.SamplePosition(r.a, out var hitA, 2.5f, UnityEngine.AI.NavMesh.AllAreas);
            bool hB = UnityEngine.AI.NavMesh.SamplePosition(r.b, out var hitB, 2.5f, UnityEngine.AI.NavMesh.AllAreas);
            var path = new UnityEngine.AI.NavMeshPath();
            bool ok = hA && hB && UnityEngine.AI.NavMesh.CalculatePath(hitA.position, hitB.position, UnityEngine.AI.NavMesh.AllAreas, path)
                      && path.status == UnityEngine.AI.NavMeshPathStatus.PathComplete;
            float len = 0f;
            if (ok && path.corners != null && path.corners.Length >= 2)
            {
                for (int ci = 1; ci < path.corners.Length; ci++)
                    len += Vector3.Distance(path.corners[ci - 1], path.corners[ci]);
            }
            if (ok) pass++;
            else failed.Add($"{r.name}(hA={hA},hB={hB},{path.status})");
        }
        // Also verify direct North Underpass exit <= 15m (no South detour!)
        float northExitLen = -1f;
        {
            bool hA = UnityEngine.AI.NavMesh.SamplePosition(new Vector3(34.3f, 0.36f, 25.0f), out var hitA, 2.5f, UnityEngine.AI.NavMesh.AllAreas);
            bool hB = UnityEngine.AI.NavMesh.SamplePosition(new Vector3(26.5f, 0.36f, 22.5f), out var hitB, 2.5f, UnityEngine.AI.NavMesh.AllAreas);
            var np = new UnityEngine.AI.NavMeshPath();
            if (hA && hB && UnityEngine.AI.NavMesh.CalculatePath(hitA.position, hitB.position, UnityEngine.AI.NavMesh.AllAreas, np) && np.status == UnityEngine.AI.NavMeshPathStatus.PathComplete)
            {
                northExitLen = 0f;
                for (int ci = 1; ci < np.corners.Length; ci++) northExitLen += Vector3.Distance(np.corners[ci - 1], np.corners[ci]);
            }
            if (northExitLen < 0f || northExitLen > 15.0f) failed.Add($"NorthExitDirect({northExitLen:F1}m)");
        }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();
        return $"NAVMESH_14_ROUTES={Mathf.Min(pass, 14)}/14 | HIDEOUTS_4={Mathf.Max(0, pass - 14)}/4 | TOTAL={pass}/18 | NorthExitDirectLen={northExitLen:F2}m | {(failed.Count == 0 ? "ALL_PASS" : string.Join(",", failed))}";
    }

    public static string ApplyToActiveScene()
    {
        GameObject worldRoot = GameObject.Find("BRANCH_V2_World");
        if (worldRoot == null)
            throw new InvalidOperationException("BRANCH_V2_World not found in active scene!");

        Transform floorsParent    = worldRoot.transform.Find("Geo_Floors");
        Transform stairsParent    = worldRoot.transform.Find("Geo_Stairs");
        Transform buildingsParent = worldRoot.transform.Find("Geo_Buildings");
        Transform soffitsParent   = worldRoot.transform.Find("Geo_Soffits");
        Transform camProxyParent  = worldRoot.transform.Find("Geo_CameraCollisionProxies");
        Transform coversParent    = worldRoot.transform.Find("Geo_Covers");
        Transform vehiclesParent  = worldRoot.transform.Find("Geo_VehiclesAndLandmarks");
        Transform barriersParent  = worldRoot.transform.Find("BuyBarriers");
        Transform shuttersParent  = worldRoot.transform.Find("DestructibleShutters");

        EnsurePlayerClipLayerAndMatrix();
        int playerClipLayer = LayerMask.NameToLayer("PlayerClip");
        if (playerClipLayer < 0)
        {
            Debug.LogWarning("[UpgradeBranchV4CollidersAndBoundaries] Layer 'PlayerClip' (16) not found in TagManager; falling back to Default(0)!");
            playerClipLayer = 0;
        }
        int camColLayer = LayerMask.NameToLayer("CameraCollision");
        int buyBarrierLayer = LayerMask.NameToLayer("BuyBarrier");

        var sb = new StringBuilder();
        int updatedBoxes = 0;
        int addedBoxes = 0;

        // =====================================================================
        // 1. SEAL ALL 9 FLOOR VOID PITS & TRIM ALL 5 HIGH-FLOOR EDGES
        // =====================================================================
        if (floorsParent != null)
        {
            // V6 (#234): Trim high floors to exact shifted ramp top edges & add ALL new non-straight A Short (+1.20m) & B Short (-0.90m) floors!
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_ASite_SE_ImprentaLanding",  -19.20f, -12.40f, -0.50f,  0.36f,   5.40f,  14.80f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_ASite_1896Plaza",           -31.80f, -16.80f, -0.50f,  0.36f,   6.60f,  26.20f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_CalleEscolta",              -31.80f, -18.40f, -0.50f,  0.00f, -14.50f,   6.60f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BSite_LRTCarriedo",          16.40f,  30.80f, -0.50f,  0.36f,   6.00f,  24.40f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BSite_SW_ConcourseLanding",  11.80f,  16.40f, -0.50f,  0.36f,   5.60f,  17.60f);
            // V8 (#298/#301): Sync A Azotea (0.42m ThickDeck, X_min=-13.22 clearing Azotea stair!) & B Concourse (0.42m ThickDeck, X_max=12.90 clearing Concourse stair!)
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_AAzotea_Deck_North",        -16.80f,  -7.70f,  3.38f,  3.80f,  14.80f,  21.00f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_AAzotea_Deck_SE",           -13.22f,  -7.70f,  3.38f,  3.80f,  11.20f,  14.80f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BConcourse_Deck_North",       7.80f,  16.40f,  3.38f,  3.80f,  17.60f,  21.20f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BConcourse_Deck_SW",          7.80f,  12.90f,  3.38f,  3.80f,  11.20f,  17.60f);
            // V6.1 (#251): Flush undercroft floors inside A Hell & B Hell hideouts (Y=0.36)!
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_AHell_Undercroft", -16.80f, -12.00f, -0.50f,  0.36f,  15.60f,  20.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BHell_Undercroft",  11.40f,  16.40f, -0.50f,  0.36f,  17.60f,  21.00f, 0);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_EsteroBridge_South",        -29.40f, -16.80f, -0.50f,  0.36f,  26.20f,  28.60f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_LRTRamp_South",              20.50f,  30.80f, -0.50f,  0.36f,  24.40f,  27.00f);

            // V6 Non-Straight 5-Lane Floors: A Short (+1.20m Entresuelo), Imprenta Elevated (+0.36m), B Short (-0.90m Sunken Gallery)
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_AShort_SouthVestibule",    -17.20f,  -9.20f, -0.50f,  0.00f, -14.50f,  -9.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_AShort_Entresuelo_Gallery",-18.00f,  -9.20f,  0.00f,  1.20f,  -6.80f,  -3.40f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_AShort_MidLink_Platform",  -14.00f, -11.20f,  0.00f,  1.20f,  -3.40f,   0.00f, 0);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_Imprenta",                          -17.80f, -12.40f, -0.50f,  0.36f,  -1.00f,   5.40f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_Zaguan",                            -14.00f,  -8.00f, -0.50f,  0.00f,  -3.40f,   0.00f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_Karinderya",                          6.20f,   9.60f, -0.50f,  0.00f,  -7.20f,  -1.20f);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BShort_KarinderyaEastApron", 9.50f,  10.60f, -0.50f,  0.00f,  -7.40f,  -5.10f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BShort_SouthVestibule",      6.20f,  13.60f, -0.50f,  0.00f, -14.50f,  -7.20f, 0);
            // V6.1 (#251): Extend Floor_BShort_SunkenGallery West into B Short Shadow (X=10.00..15.40, Z=-5.20..2.60, Y=-0.90)!
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BShort_SunkenGallery",      10.00f,  15.40f, -1.40f, -0.90f,  -5.20f,   2.60f, 0);

            // Sync Underpass landings & trench cleanly to V6 shifted stair endpoints (Z = 8.20..12.20, 20.40..24.40) + West cheek apron!
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BUnderpass_SouthLanding",    26.00f,  37.80f, -0.50f,  0.36f,   5.60f,   8.20f);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BUnderpass_WestCheekApron", 30.45f, 32.50f, -0.50f, 0.36f, 8.20f, 9.60f, 0);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BUnderpass_NorthLanding",    29.00f,  37.80f, -0.50f,  0.36f,  24.40f,  26.60f);
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_BUnderpass_Trench",          30.80f,  37.80f, -2.30f, -1.80f,  12.20f,  20.40f);

            // Extend Defender Spawn cleanly up to North backwall & Estero/LRT flanking aprons
            updatedBoxes += SetBoxBounds(floorsParent, "Floor_DefenderSpawn",             -28.00f,  30.40f, -0.50f,  0.00f,  28.00f,  37.60f);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_DefenderSpawn_LRTRampWestApron", 17.40f, 22.90f, -0.50f, 0.00f, 26.20f, 28.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_DefenderSpawn_LRTRampEastApron", 27.50f, 30.80f, -0.50f, 0.00f, 26.20f, 28.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_ACloister_EsteroJunction",      -32.00f, -28.00f, -0.50f, 0.36f, 26.00f, 27.80f, 0);
        }

        // =====================================================================
        // 2. V6 NON-STRAIGHT 5-LANE BUILDINGS (8 REMOVE / 11 MODIFY / 18 ADD) & WATERTIGHT CORNERS
        // =====================================================================
        if (buildingsParent != null)
        {
            // 2.0 V6 Remove 7 legacy straight-lane divider buildings/piers (+ matching CamProxies)
            string[] removeBuildings =
            {
                "Bldg_SW_EscoltaMid_Divider",
                "Bldg_SE_MidAvenida_Divider",
                "Bldg_EastMid_KarinderyaNorth_BChokeWall",
                "Bldg_EastMid_KarinderyaNorth_Core",
                "Pier_Karinderya_E_SouthJamb",
                "Pier_Karinderya_E_NorthJamb",
                "Bldg_SE_SpawnFlank_East",
                "Pier_Estero_CentralVestibule"
            };
            foreach (string rb in removeBuildings)
            {
                Transform rt = buildingsParent.Find(rb);
                if (rt != null) UnityEngine.Object.DestroyImmediate(rt.gameObject);
                if (camProxyParent != null)
                {
                    Transform rp = camProxyParent.Find(rb + "_CamProxy");
                    if (rp != null) UnityEngine.Object.DestroyImmediate(rp.gameObject);
                }
            }
            if (shuttersParent != null)
            {
                Transform oldSh = shuttersParent.Find("Shutter_Karinderya_East");
                if (oldSh != null) UnityEngine.Object.DestroyImmediate(oldSh.gameObject);
            }
            if (stairsParent != null)
            {
                Transform oldSr = stairsParent.Find("StepRamp_Imprenta_To_ASite");
                if (oldSr != null) UnityEngine.Object.DestroyImmediate(oldSr.gameObject);
            }

            // 2A. All Perimeter Corners with >=0.40m X/Z overlap (SE Spawn Flank split so LRT viaduct clears 3.8m staging shed!)
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_SW_SpawnFlank_West",         -39.50f, -20.60f, -0.50f,  8.60f, -39.50f, -25.60f);
            // V8 (#298/#301): Trim ViaductShed Z=[-30.60,-25.60] (+0.20m clear of ShoringTower at Z=-33.00!)
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_SE_SpawnFlank_East_ViaductShed", 20.60f, 28.20f, -0.50f, 3.80f, -30.60f, -25.60f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_SE_SpawnFlank_East_Main",        28.20f, 39.50f, -0.50f, 8.60f, -39.50f, -25.60f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_West_CalleEscolta_Outer",    -39.50f, -31.80f, -0.50f,  8.80f, -26.40f,   9.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_West_ACloister_OuterWall",   -40.00f, -38.075f,-0.50f,  8.80f,   8.40f,  28.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_NW_Estero_Outer",            -39.50f, -27.60f, -0.50f,  8.80f,  27.60f,  39.50f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_NE_LRTRamp_Outer",            30.40f,  39.50f, -2.30f,  9.00f,  26.50f,  39.50f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_East_BAvenida_Outer",         29.80f,  39.50f, -0.50f,  9.00f, -26.40f,   5.20f);

            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_North_DefenderBackwall",     -28.40f,  31.40f, -0.50f,  1.05f,  37.50f,  39.50f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_South_AttackerBackwall",     -24.40f,  24.40f, -0.50f,  1.05f, -39.80f, -38.075f);

            // 2A-V6.1 (#251): Tier-B freestanding piers/chicanes dropped to H=4.50m + recenter 4 choke chamfers 0.25m clear of step ramps!
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_AChoke_WestJamb",            -31.80f, -24.80f,  0.00f,  4.50f,   6.00f,   8.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_AChoke_EastJamb",            -20.20f, -19.00f,  0.00f,  4.50f,   4.20f,   8.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_MidEscolta_WestChicaneL",     -8.00f,   0.40f,  0.00f,  4.50f,  -7.00f,  -4.80f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_MidEscolta_EastChicaneL",     -1.20f,   6.60f,  0.00f,  4.50f, -13.50f, -11.40f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_BChoke_EastOffsetMedian",     22.50f,  26.00f,  0.00f,  4.50f,   4.40f,   6.60f);
            Transform chW = buildingsParent.Find("Chamfer_AChoke_West");
            if (chW != null) { chW.position = new Vector3(-25.35f, 1.90f, 5.85f); chW.rotation = Quaternion.Euler(0f, 45f, 0f); chW.localScale = new Vector3(0.70f, 3.80f, 0.70f); updatedBoxes++; }
            Transform chE = buildingsParent.Find("Chamfer_AChoke_East");
            if (chE != null) { chE.position = new Vector3(-19.65f, 1.90f, 5.85f); chE.rotation = Quaternion.Euler(0f, 45f, 0f); chE.localScale = new Vector3(0.70f, 3.80f, 0.70f); updatedBoxes++; }
            Transform chBW = buildingsParent.Find("Chamfer_BChoke_West");
            if (chBW != null) { chBW.position = new Vector3(17.40f, 1.90f, 4.65f); chBW.rotation = Quaternion.Euler(0f, 45f, 0f); chBW.localScale = new Vector3(0.70f, 3.80f, 0.70f); updatedBoxes++; }
            Transform chBE = buildingsParent.Find("Chamfer_BChoke_East");
            if (chBE != null) { chBE.position = new Vector3(23.00f, 1.90f, 4.65f); chBE.rotation = Quaternion.Euler(0f, 45f, 0f); chBE.localScale = new Vector3(0.70f, 3.80f, 0.70f); updatedBoxes++; }

            // 2A-V6.1-ADD (#251): 4 Tier-A Corner Buildings widened to 3.20m (H=8.4-8.6m) + 14 Tier-B Freestanding Courtyard Walls (H=4.50m, 4.20m under LRT) + B Short Shadow recess!
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_ALong_EastBendSpur",                     -24.90f, -20.20f,  0.00f, 8.40f,  -0.60f,   2.60f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_ALong_AShort_Divider_S",                 -20.20f, -17.00f,  0.00f, 8.40f, -14.50f,  -6.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_ALong_AShort_Divider_N",                 -20.20f, -17.80f,  0.00f, 4.50f,  -6.80f,   4.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_AShort_Mid_Divider_SW",                  -13.20f,  -8.00f,  0.00f, 4.50f, -14.50f, -13.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_AShort_Mid_Divider_E",                    -9.20f,  -8.00f,  0.00f, 4.50f, -13.20f,  -3.40f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_AShort_NorthBaffle_W",                   -17.20f, -13.00f,  0.00f, 4.50f,  -9.60f,  -6.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_Mid_BShort_Divider_S",                     6.20f,   9.40f,  0.00f, 8.60f, -14.50f, -10.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_Mid_BShort_Divider_W",                     5.20f,   6.20f,  0.00f, 4.50f, -11.40f,  -5.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_BShort_SouthBaffle",                      10.40f,  15.40f, -1.40f, 4.50f,  -7.20f,  -5.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_EastMid_KarinderyaNorth_Core_S",           6.20f,  11.80f, -1.40f, 8.60f,  -1.20f,  -0.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_EastMid_KarinderyaNorth_Core_CubbyBack",   6.20f,  10.00f, -1.40f, 8.60f,  -0.20f,   2.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_EastMid_KarinderyaNorth_Core_N",           6.20f,  11.80f, -1.40f, 8.60f,   2.20f,  11.60f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_BShort_BLong_Divider_South",              13.60f,  16.80f,  0.00f, 8.60f, -14.50f,  -7.20f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_BShort_BLong_Divider_Mid",                15.40f,  17.00f, -1.40f, 4.50f,  -7.20f,  -0.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_BShort_BLong_Divider_North",              15.40f,  17.90f, -1.40f, 4.50f,  -0.80f,   6.60f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_BLong_WestChokeSpur",                     17.90f,  22.80f,  0.00f, 4.20f,  -0.60f,   1.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_Underpass_WestDivider",                   25.20f,  26.20f,  0.36f, 3.80f,   6.40f,   9.80f);
            addedBoxes += UpsertBuildingCubeBox(buildingsParent, "Bldg_Underpass_NorthScreen",                   25.20f,  30.85f,  0.36f, 3.80f,   9.40f,  10.40f);

            // 2B. B_Underpass Walls Aligned 1:1 with V6 shifted South entry (Z=5.60..8.60 open 4.2m East turn!)
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_BUnderpass_WestHoodWall_South",    30.45f, 32.40f, -2.30f,  2.60f,  9.40f, 13.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_BUnderpass_WestRetainingWall_Mid", 30.45f, 32.10f, -2.30f,  0.36f, 13.00f, 18.40f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_BUnderpass_WestHoodWall_North",    30.45f, 32.60f, -2.30f,  2.60f, 20.40f, 23.00f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Bldg_East_BUnderpass_OuterWall",        36.50f, 39.50f, -2.30f,  1.80f,  4.80f, 26.50f);

            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_BUnderpass_WestTrench_South",  30.45f, 32.10f, -2.30f, 2.60f, 12.00f, 13.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_BUnderpass_WestTrench_North",  30.45f, 32.10f, -2.30f, 2.60f, 18.20f, 20.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_BUnderpass_EastStairCheek_S",  36.20f, 39.50f, -2.30f, 2.60f,  8.20f, 12.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_BUnderpass_EastStairCheek_N",  36.00f, 39.50f, -2.30f, 2.60f, 20.40f, 24.40f, 0);
            if (floorsParent != null)
            {
                addedBoxes += UpsertHiddenColliderBox(floorsParent, "Floor_BUnderpass_NorthEntryBridge", 28.00f, 32.60f, -0.50f, 0.36f, 23.00f, 26.50f, 0);
            }

            // 2C. V6.1 (#251): Carve A HELL (X=[-16.8,-12.0], Z=[15.6,20.2]) & B HELL (X=[11.4,16.4], Z=[17.6,21.0]) Undercrofts beneath A Azotea & B Concourse Heavens!
            foreach (string oldSeal in new[] { "Bldg_UnderDeckSeal_AAzotea", "Bldg_UnderDeckSeal_BConcourse_N" })
            {
                Transform os = buildingsParent.Find(oldSeal);
                if (os != null) UnityEngine.Object.DestroyImmediate(os.gameObject);
            }
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_AAzotea_BackCore",          -12.00f,  -5.80f, -0.50f, 3.80f, 14.80f, 21.40f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Pier_UnderDeckSeal_AAzotea_SouthReturn",       -16.80f, -12.00f, -0.50f, 3.80f, 14.80f, 15.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_AAzotea_NorthReturn",       -16.80f, -12.00f, -0.50f, 3.80f, 20.20f, 21.40f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_AAzotea_SE",                -13.22f,  -7.80f, -0.50f, 3.80f, 10.80f, 15.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_BConcourse_S",                6.20f,  12.90f, -0.50f, 3.80f, 10.80f, 15.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_BConcourse_M",                6.20f,   8.20f, -0.50f, 3.80f, 14.80f, 17.90f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Bldg_UnderDeckSeal_BConcourse_N_BackCore",       5.20f,  11.40f, -0.50f, 3.80f, 17.60f, 21.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(buildingsParent, "Pier_UnderDeckSeal_BConcourse_N_NorthReturn",   11.40f,  16.40f, -0.50f, 3.80f, 21.00f, 21.60f, 0);

            // 2D. Close interior gaps & extend LRT_Ramp jambs flush to Z=27.00
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_BridgeGate_WestJamb",        -5.80f, -2.90f,  0.00f, 7.60f, 18.60f, 21.40f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_BridgeGate_EastJamb",         1.70f,  5.20f,  0.00f, 7.60f, 18.60f, 21.60f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_Karinderya_W_SouthJamb",      5.20f,  6.20f,  0.00f, 4.20f, -6.20f, -4.80f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_Karinderya_W_RightJamb",      5.40f,  6.20f,  0.00f, 3.60f, -1.60f, -0.20f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_Karinderya_W_LeftJamb",       1.15f,  1.80f,  0.00f, 3.60f, -1.40f, -0.75f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_LRTRamp_WestJamb",           17.60f, 22.90f,  0.00f, 7.60f, 24.40f, 27.00f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_LRTRamp_EastJamb",           27.50f, 29.00f,  0.00f, 7.60f, 24.40f, 27.00f);

            // 2E. V8 (#298): Align all 4 Heaven BridgePortal Jambs cleanly outside SM_2026_MidFootbridge_DPWH_16m (X=±8.21 -> 0 truss clip!)
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_AAzotea_BridgePortal_SouthJamb",    -8.91f, -8.21f, 3.80f, 7.60f, 11.20f, 12.80f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_AAzotea_BridgePortal_NorthJamb",    -8.91f, -8.21f, 3.80f, 7.60f, 17.00f, 21.00f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_BConcourse_BridgePortal_SouthJamb",  8.21f,  8.91f, 3.80f, 7.60f, 11.20f, 12.80f);
            updatedBoxes += SetBoxBounds(buildingsParent, "Pier_BConcourse_BridgePortal_NorthJamb",  8.21f,  8.91f, 3.80f, 7.60f, 17.00f, 21.20f);
        }

        // 2F. V6.1 Soffits & Under-Infrastructure Hideout Overhead Lintels (A Hell 2.74m, B Hell 2.79m, B Short Shadow 3.25m clear!)
        if (soffitsParent != null)
        {
            updatedBoxes += SetBoxBounds(soffitsParent, "Soffit_Zaguan_Ceiling",   -18.00f, -8.00f, 4.90f, 5.40f, -6.80f, 0.00f);
            updatedBoxes += SetBoxBounds(soffitsParent, "Soffit_Imprenta_Ceiling", -17.80f,-12.40f, 4.90f, 5.40f,  0.00f, 5.40f);
            addedBoxes += UpsertHiddenColliderBox(soffitsParent, "Soffit_BShort_SunkenGallery_Ceiling", 11.80f, 15.40f, 4.00f, 8.00f, -1.20f, 5.80f, 0);
            addedBoxes += UpsertHiddenColliderBox(soffitsParent, "Soffit_AHell_EntryLintel",           -16.80f,-16.10f, 3.10f, 3.45f, 15.60f, 20.20f, 0);
            addedBoxes += UpsertHiddenColliderBox(soffitsParent, "Soffit_BHell_EntryLintel",            15.80f, 16.40f, 3.15f, 3.45f, 17.60f, 21.00f, 0);
            addedBoxes += UpsertHiddenColliderBox(soffitsParent, "Soffit_BShortShadow_OverheadLintel",  10.00f, 11.80f, 2.35f, 8.60f, -0.20f,  2.20f, 0);
        }

        // Sync CameraCollision proxies for any resized outer buildings so OTS camera tracks the new V4 bounds cleanly
        if (camProxyParent != null && buildingsParent != null)
        {
            foreach (Transform proxy in camProxyParent)
            {
                if (!proxy.name.EndsWith("_CamProxy", StringComparison.Ordinal)) continue;
                string srcName = proxy.name.Substring(0, proxy.name.Length - "_CamProxy".Length);
                Transform src = buildingsParent.Find(srcName);
                if (src == null) continue;
                var srcBc = src.GetComponent<BoxCollider>();
                var dstBc = proxy.GetComponent<BoxCollider>();
                if (srcBc == null || dstBc == null) continue;
                proxy.position = src.TransformPoint(srcBc.center);
                proxy.rotation = src.rotation;
                proxy.localScale = Vector3.one;
                dstBc.center = Vector3.zero;
                dstBc.size = new Vector3(
                    Mathf.Abs(srcBc.size.x * src.lossyScale.x),
                    Mathf.Abs(srcBc.size.y * src.lossyScale.y),
                    Mathf.Abs(srcBc.size.z * src.lossyScale.z));
                if (camColLayer >= 0) proxy.gameObject.layer = camColLayer;
            }
        }

        // =====================================================================
        // 3. SYNC VEHICLES, COVERS & THICKEN MID-FOOTBRIDGE PARAPET BACKING
        // =====================================================================
        if (vehiclesParent != null)
        {
            // V6 (#234): Shift Tranvia -0.80m S to (-25.20, 1.525, -5.40) and Jeepney to (18.20, 1.20, -7.80, yaw=4)
            Transform tranvia = vehiclesParent.Find("HeroVehicle_Tranvia_1896");
            if (tranvia != null)
            {
                tranvia.position = new Vector3(-25.20f, 1.525f, -5.40f);
                tranvia.rotation = Quaternion.identity;
                tranvia.localScale = new Vector3(2.15f, 3.05f, 6.40f);
                updatedBoxes++;
            }
            Transform jeep = vehiclesParent.Find("HeroVehicle_Jeepney_Sarao");
            if (jeep != null)
            {
                jeep.position = new Vector3(18.20f, 1.20f, -7.80f);
                jeep.rotation = Quaternion.Euler(0f, 4f, 0f);
                jeep.localScale = new Vector3(1.85f, 2.40f, 6.10f);
                updatedBoxes++;
            }
        }

        if (coversParent != null)
        {
            // V5 (#193 P-09): Align Mid LRT-1 Hammerhead Pier collider to X=23.80 (matching BoxGirders & North/South piers!)
            foreach (Transform c in coversParent)
            {
                if (c.name.IndexOf("LRT", StringComparison.OrdinalIgnoreCase) >= 0 &&
                    c.name.IndexOf("Pier", StringComparison.OrdinalIgnoreCase) >= 0 &&
                    Mathf.Abs(c.position.z - (-4.8f)) < 1.5f &&
                    Mathf.Abs(c.position.x - 24.4f) < 0.8f)
                {
                    c.position = new Vector3(23.80f, c.position.y, c.position.z);
                    updatedBoxes++;
                }
                // V5 (#191 P0-1): Lower Heaven solid knee-wall colliders on Default(0) from 0.85m (topY=4.65) -> 0.64m (topY=4.44)
                // so standing muzzle (0.96m -> Y=4.76) has 32cm clearance aiming downward (ZERO Red-X parapet self-block!),
                // while Layer 16 PlayerClip edge backing still prevents accidental walk-off!
                if (c.gameObject.layer == 0 &&
                    (c.name.IndexOf("Parapet_AAzotea", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     c.name.IndexOf("Parapet_BConcourse", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     c.name.IndexOf("Parapet_MidFootbridge", StringComparison.OrdinalIgnoreCase) >= 0))
                {
                    var pbc = c.GetComponent<BoxCollider>();
                    if (pbc != null)
                    {
                        float minY = c.TransformPoint(pbc.center).y - Mathf.Abs(pbc.size.y * c.lossyScale.y) * 0.5f;
                        float maxY = c.TransformPoint(pbc.center).y + Mathf.Abs(pbc.size.y * c.lossyScale.y) * 0.5f;
                        if (minY > 3.5f && maxY > 4.46f && maxY < 5.0f)
                        {
                            float newH = 0.64f;
                            float newCenterY = minY + newH * 0.5f;
                            c.position = new Vector3(c.position.x, newCenterY, c.position.z);
                            c.localScale = new Vector3(c.localScale.x, newH, c.localScale.z);
                            pbc.center = Vector3.zero;
                            pbc.size = Vector3.one;
                            updatedBoxes++;
                        }
                    }
                }
            }

            // V5 (#191 P0-2 / #205): MidFootbridge center pillar REMOVED in SM_2026_MidFootbridge_DPWH_16m (>=3.25m clear TPS lane!) — disable phantom collider!
            Transform centerPillar = coversParent.Find("Cover_MidFootbridge_CenterPillar_2p45m");
            if (centerPillar != null) UnityEngine.Object.DestroyImmediate(centerPillar.gameObject);

            // V8 (#298): Destroy legacy huge-scale disabled Parapet_*_OpenTopRail children under Geo_Covers!
            var deadTopRails = new List<GameObject>();
            foreach (Transform tr in coversParent.GetComponentsInChildren<Transform>(true))
            {
                if (tr != coversParent && tr.name.IndexOf("_OpenTopRail", StringComparison.OrdinalIgnoreCase) >= 0)
                    deadTopRails.Add(tr.gameObject);
            }
            foreach (var dtr in deadTopRails) UnityEngine.Object.DestroyImmediate(dtr);

            // V8 (#298/#301 Defect #2): Relocate MidArcade StairPrivacyScreen collider strictly OUTSIDE West stair cheek (X=[2.22,2.58] -> 0 overlap & 0 rail trapped behind wall!)
            updatedBoxes += SetBoxBounds(coversParent, "Cover_MidArcade_StairPrivacyScreen_2p45m",  2.22f,  2.58f, 0.00f, 6.25f,  5.80f, 12.80f);

            // V6/V8/V9 (#234/#298/#332): Sync tactical covers + purge phantom V2 colliders!
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_MidArcade_NorthDogleg_2p45m", -4.00f, -2.20f, 0.00f, 2.45f,  8.20f, 10.20f, 0);
            updatedBoxes += SetBoxBounds(coversParent, "Cover_Imprenta_Press_0p85m",                -13.95f,-12.45f, 0.36f, 1.95f,  1.10f,  2.95f);
            updatedBoxes += SetBoxBounds(coversParent, "Cover_Karinderya_CounterWest_0p85m",          6.26f,  9.34f, 0.00f, 1.18f, -6.92f, -5.98f);
            updatedBoxes += SetBoxBounds(coversParent, "Cover_Karinderya_CounterEast_0p85m",          6.26f,  9.34f, 0.00f, 1.18f, -2.06f, -1.14f);
            // V8 (#298 Bonus Catch): Shift Escolta crouch planter South clear of Balete_02 elevated railed wall planter!
            updatedBoxes += SetBoxBounds(coversParent, "Cover_CalleEscolta_Planter_0p85m",          -30.90f,-29.50f, 0.00f, 0.85f,-12.40f,-10.40f);

            // V9 (#332 §1A): Destroy 3 half-bay-misaligned Cloister archway phantom walls + orphaned BConcourse NorthAnchor phantom wall!
            foreach (string phantom in new[] {
                "Cover_ACloister_Pier_South", "Cover_ACloister_Pier_Mid", "Cover_ACloister_Pier_North",
                "Cover_BConcourse_NorthAnchor_2p45m" })
            {
                Transform ph = coversParent.Find(phantom);
                if (ph != null) UnityEngine.Object.DestroyImmediate(ph.gameObject);
            }
            // V9 (#332 §1A): Upsert 4 aligned Layer-0 colliders on the REAL A Cloister stone columns (Z=9.38/13.80/18.60/23.03)!
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_ACloister_Column_V9_South",  -32.77f, -31.88f, 0.36f, 4.16f,  8.94f,  9.82f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_ACloister_Column_V9_MidS",   -32.77f, -31.88f, 0.36f, 4.16f, 13.00f, 14.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_ACloister_Column_V9_MidN",   -32.77f, -31.88f, 0.36f, 4.16f, 17.80f, 19.40f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_ACloister_Column_V9_North",  -32.77f, -31.88f, 0.36f, 4.16f, 22.58f, 23.46f, 0);

            // V9 (#332 §1A): Sync StairShieldPier (nudged clear of Balustrade South urn pier), NorthUrnPier, OctagonalKiosk, BridgeGatePier (45 deg), MidFootbridge South/North kicks & BConcourse East parapet!
            updatedBoxes += SetBoxBounds(coversParent, "Cover_AAzotea_StairShieldPier_2p45m",       -16.64f, -15.52f, 3.80f, 6.28f, 15.12f, 16.24f);
            updatedBoxes += SetBoxBounds(coversParent, "Cover_AAzotea_NorthUrnPier_2p45m",          -16.88f, -16.40f, 3.80f, 5.30f, 20.60f, 21.08f);
            Transform octKiosk = coversParent.Find("Cover_Mid_OctagonalKiosk_2p55m");
            if (octKiosk != null)
            {
                octKiosk.position = new Vector3(-0.50f, octKiosk.position.y, -0.50f);
                updatedBoxes++;
            }
            Transform bgPier = coversParent.Find("Cover_BridgeGate_InnerPier_2p50m");
            if (bgPier != null)
            {
                bgPier.position = new Vector3(-3.40f, 1.25f, 23.60f);
                bgPier.rotation = Quaternion.Euler(0f, 45f, 0f);
                bgPier.localScale = new Vector3(1.70f, 2.50f, 1.70f);
                var bcBg = bgPier.GetComponent<BoxCollider>();
                if (bcBg != null) { bcBg.center = Vector3.zero; bcBg.size = Vector3.one; }
                updatedBoxes++;
            }
            // Trim MidFootbridge South Kick & South Opaque cover to X_max=2.87 (clears V8 Mid Stair 3.15m doorway X=[2.87,5.97]!)
            updatedBoxes += SetBoxBounds(coversParent, "Parapet_MidFootbridge_SouthKick_West_0p85m", -7.95f, 2.87f, 3.80f, 4.44f, 12.74f, 13.06f);
            Transform mfSouthOpaque = coversParent.Find("Cover_MidFootbridge_SouthOpaque60pct_2p45m");
            if (mfSouthOpaque != null)
            {
                float curMinX = mfSouthOpaque.position.x - Mathf.Abs(mfSouthOpaque.localScale.x) * 0.5f;
                updatedBoxes += SetBoxBounds(coversParent, "Cover_MidFootbridge_SouthOpaque60pct_2p45m", curMinX, 2.87f, 3.80f, 6.25f, 12.74f, 13.06f);
            }
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_MidFootbridge_SouthKick_East_0p85m",  5.97f, 8.05f, 3.80f, 4.44f, 12.74f, 13.06f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_MidFootbridge_NorthKick_0p85m",      -7.95f, 8.05f, 3.80f, 4.44f, 16.78f, 17.16f, 0);
            updatedBoxes += SetBoxBounds(coversParent, "Parapet_BConcourse_EastEdge_0p85m",                   16.05f, 16.45f, 3.80f, 4.44f, 17.60f, 21.20f);

            // V6.1/V8 (#251/#298): Relocate ColonialCisternAnchor flush to Pier_AChoke_WestJamb North wall (Defect #9: 0 Fountain clip!)
            foreach (string oldCrate in new[] { "Cover_LowVault_AzoteaDrop_V5", "Cover_LowVault_ConcourseDrop_V5" })
            {
                Transform oc = coversParent.Find(oldCrate);
                if (oc != null) UnityEngine.Object.DestroyImmediate(oc.gameObject);
            }
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_A_ColonialCisternAnchor_V5", -29.56f, -27.26f, 0.36f, 2.81f,  8.20f,  9.56f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_B_AvenidaTaxiCubby_V5",      23.40f,  25.80f, 0.00f, 0.85f, -10.95f, -10.05f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_AHell_Crate_0p85m",         -13.40f, -12.00f, 0.36f, 1.21f,  15.60f,  16.80f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Cover_BHell_UtilityBox_0p85m",     11.40f,  12.60f, 0.36f, 1.21f,  19.80f,  21.00f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_MidShadow_BridgeSupport",       2.85f,   3.55f, 0.00f, 3.45f,  12.60f,  13.60f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_MidShadow_NorthReturn",         5.20f,   6.20f, 0.00f, 3.45f,  16.80f,  17.50f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_BShortShadow_Support",         11.48f,  11.80f,-0.90f, 2.35f,  -0.20f,   0.12f, 0);

            // V6.1 (#251): Shift Sangang-Daan Fork Planter North to Z=-19.50 clear of Z=-21.80 Courtyard Buy Barriers!
            Transform forkPlanter = coversParent.Find("Cover_SangangDaan_ForkPlanter_0p85m");
            if (forkPlanter != null)
            {
                forkPlanter.position = new Vector3(0.35f, forkPlanter.position.y, -19.50f);
                updatedBoxes++;
            }

            // V8/V9 (#298/#332): Sync LRTRamp TurnstileSplitter position AND yaw=35 deg!
            Transform turnstileSplitter = coversParent.Find("Cover_LRTRamp_TurnstileSplitter_0p85m");
            if (turnstileSplitter != null)
            {
                turnstileSplitter.position = new Vector3(26.30f, 0.785f, 23.50f);
                turnstileSplitter.rotation = Quaternion.Euler(0f, 35f, 0f);
                turnstileSplitter.localScale = new Vector3(2.20f, 0.85f, 0.72f);
                var bcTs = turnstileSplitter.GetComponent<BoxCollider>();
                if (bcTs != null) { bcTs.center = Vector3.zero; bcTs.size = Vector3.one; }
                updatedBoxes++;
            }

            // Sync Estero Bridge West/East stone parapets 1:1 with SM_1896_EsteroBridge_WithCanalWater at (-23.60, 0.36, 27.40) (full Z=[25.20,29.60], roadway X=[-28.58,-18.62] open!)
            updatedBoxes += SetBoxBounds(coversParent, "Parapet_EsteroBridge_SouthWall_0p85m", -29.10f, -28.58f, 0.36f, 1.21f, 25.20f, 29.60f);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_EsteroBridge_EastWall_0p85m", -18.62f, -18.10f, 0.36f, 1.21f, 25.20f, 29.60f, 0);

            // V8 (#298/#301 Defect #2): Sync MidFootbridge South PlayerClip opening to exact 3.15m doorway X=[2.87, 5.97]!
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_MidFootbridge_SouthBacking_W", -7.95f, 2.87f, 3.80f, 6.25f, 12.40f, 13.05f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_MidFootbridge_SouthBacking_E",  5.97f, 8.05f, 3.80f, 4.65f, 12.40f, 13.05f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_MidFootbridge_NorthBacking",   -7.95f, 8.05f, 3.80f, 6.25f, 16.75f, 17.40f, playerClipLayer);

            // V9 (#332 §1B): Heaven SE/SW Overlook & Stairwell Guard Rails + MidFootbridge 2 Offset Deck Shields + SW Ground Leg + Entresuelo NE Parapet!
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_AAzotea_SE_Overlook_V9",          -13.21f, -7.95f, 3.80f, 4.44f, 11.22f, 11.48f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_AAzotea_SE_Overlook_V9",       -13.21f, -7.95f, 3.80f, 4.85f, 11.20f, 11.50f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_AAzotea_SE_Stairwell_V9",         -13.21f,-12.95f, 3.80f, 4.44f, 11.46f, 14.78f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_AAzotea_SE_Stairwell_V9",      -13.23f,-12.93f, 3.80f, 4.85f, 11.46f, 14.78f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_BConcourse_SW_Overlook_V9",         8.05f, 12.88f, 3.80f, 4.44f, 11.24f, 11.50f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_BConcourse_SW_Overlook_V9",      8.05f, 12.88f, 3.80f, 4.85f, 11.22f, 11.52f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_BConcourse_SW_Stairwell_V9",       12.64f, 12.90f, 3.80f, 4.44f, 11.50f, 17.58f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_BConcourse_SW_Stairwell_V9",    12.62f, 12.92f, 3.80f, 4.85f, 11.50f, 17.58f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_MidFootbridge_DeckShield_SW_V9",       -1.85f, -1.49f, 3.80f, 6.22f, 12.98f, 13.58f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_MidFootbridge_DeckShield_NE_V9",        1.59f,  1.95f, 3.80f, 6.22f, 16.22f, 16.82f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Col_MidFootbridge_SWGroundLeg_V9",         -7.56f, -6.84f, 0.00f, 3.80f, 12.52f, 13.24f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "Parapet_AShort_Entresuelo_NE_V9",         -11.18f, -9.22f, 1.20f, 1.84f, -3.62f, -3.42f, 0);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_AShort_Entresuelo_NE_V9",      -11.18f, -9.22f, 1.20f, 2.25f, -3.64f, -3.40f, playerClipLayer);

            // V8 (#298/#303 Defect #6): Smooth non-snag H=0.85m Layer-0 colliders for all 10 playable elevated railed tree planters!
            addedBoxes += UpsertV8TreePlanterColliders(coversParent);
            // V9 (#331/#332 Defect #1): Smooth Layer-0 colliders for ALL 15 street poles, 4 LRT piers/shoring & 17 playable street props!
            addedBoxes += UpsertV9SolidPropAndPoleColliders(coversParent);

            // Anti-vault PlayerClip behind Azotea/Concourse/Underpass thin parapets (V9: Concourse East trimmed strictly to Z=[17.60,21.20] clear of Concourse Stair!)
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_AAzotea_WestEdgeBacking",      -17.15f, -16.45f, 3.80f, 4.85f, 14.80f, 20.60f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_BConcourse_EastEdgeBacking",    16.05f,  16.75f, 3.80f, 4.85f, 17.60f, 21.20f, playerClipLayer);
            addedBoxes += UpsertHiddenColliderBox(coversParent, "PlayerClip_BUnderpass_MidRailBacking",     30.45f,  31.15f, 0.36f, 1.21f, 13.20f, 18.20f, playerClipLayer);
        }

        // =====================================================================
        // 4. BUY BARRIERS & SHUTTERS: 0.80m COLLIDER DEPTH + FULL-CORRIDOR GREEN COLLIDERS!
        // =====================================================================
        (int hardenedBarriers, int hardenedShutters) = HardenBuyBarriersAndShutters(barriersParent, shuttersParent, buyBarrierLayer);

        // =====================================================================
        // 5. CONTINUOUS WATERTIGHT Geo_BoundaryClipHull (Layer 16 PlayerClip, Y=-4..16m)
        // =====================================================================
        Transform oldClip = worldRoot.transform.Find("Geo_BoundaryClipHull");
        if (oldClip != null) UnityEngine.Object.DestroyImmediate(oldClip.gameObject);
        GameObject clipRoot = new GameObject("Geo_BoundaryClipHull");
        clipRoot.transform.SetParent(worldRoot.transform, false);

        int clipSlabs = 0;
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_North",              -40.075f,  40.075f, -4.00f, 16.00f,  37.500f,  39.500f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_South",              -40.075f,  40.075f, -4.00f, 16.00f, -40.075f, -38.075f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_West",               -40.075f, -38.075f, -4.00f, 16.00f, -40.075f,  40.075f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_East",                37.800f,  39.800f, -4.00f, 16.00f, -40.075f,  40.075f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_West_CalleEscolta",  -39.500f, -31.800f, -4.00f, 16.00f, -26.400f,   9.200f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_East_BAvenida",       29.800f,  39.500f, -4.00f, 16.00f, -26.400f,   5.200f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_East_Underpass",      36.500f,  39.800f, -4.00f, 16.00f,   4.800f,  26.500f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_SW_Corner",          -39.500f, -20.600f, -4.00f, 16.00f, -39.500f, -25.600f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_SE_Corner",           20.600f,  39.500f, -4.00f, 16.00f, -39.500f, -25.600f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_NW_Corner",          -39.500f, -27.600f, -4.00f, 16.00f,  27.600f,  39.500f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_NE_Corner",           30.400f,  39.500f, -4.00f, 16.00f,  26.500f,  39.500f, playerClipLayer);
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "BoundaryClip_SkyCeiling",         -40.075f,  40.075f, 15.50f, 16.50f, -40.075f,  40.075f, playerClipLayer);
        // Catch slab on Default so unexpected drops below -2.5m never enter infinite void before hero failsafe snaps back
        clipSlabs += UpsertHiddenColliderBox(clipRoot.transform, "SafetySubFloor_CatchSlab",        -40.075f,  40.075f, -3.00f, -2.50f, -40.075f,  40.075f, 0);

        // =====================================================================
        // 6. REPLACE ALL 10 Geo_Stairs OVERHANGING CUBES WITH FLUSH 8-VERTEX CONVEX PRISMS!
        // =====================================================================
        int flushRamps = RebuildAllTenFlushRampPrisms(stairsParent);

        // =====================================================================
        // 7. V5 CAMERA COLLISION COVERAGE FOR ALL PROTRUDING PLAYABLE VISUAL MESHES (#193 Audit 2.5!)
        // =====================================================================
        int visualCamProxies = RebuildVisualCameraCollisionProxies(worldRoot.transform, camColLayer);

        sb.AppendLine($"UpgradeBranchV4CollidersAndBoundaries COMPLETE: updatedBoxes={updatedBoxes}, addedBoxes={addedBoxes}, hardenedBarriers={hardenedBarriers}, hardenedShutters={hardenedShutters}, boundaryClips={clipSlabs}, flushRamps={flushRamps}, visualCamProxies={visualCamProxies}.");
        return sb.ToString();
    }

    /// <summary>
    /// V5 (#193 Audit 2.5): Generates exact Layer 11 (CameraCollision) MeshColliders matching ALL protruding playable
    /// visual architecture, V4 creative boundaries, Underpass tunnels/stairwells, Heaven stairs, LRT viaduct/piers,
    /// Zaguan/Cloister vaults, kiosks & hero covers!
    /// Player(12) ignores Layer 11 -> zero movement/NavMesh side effects, 0.000mm visual-shell camera penetration!
    /// </summary>
    public static int RebuildVisualCameraCollisionProxies(Transform worldRoot = null, int camColLayer = -1)
    {
        if (worldRoot == null)
        {
            var go = GameObject.Find("BRANCH_V2_World");
            if (go == null) return 0;
            worldRoot = go.transform;
        }
        if (camColLayer < 0) camColLayer = LayerMask.NameToLayer("CameraCollision");
        if (camColLayer < 0) return 0;

        Transform oldHolder = worldRoot.Find("Geo_VisualCameraMeshColliders_V5");
        if (oldHolder != null) UnityEngine.Object.DestroyImmediate(oldHolder.gameObject);

        GameObject artRoot = GameObject.Find("BRANCH_V3_WorldArt");
        if (artRoot == null) return 0;

        GameObject holder = new GameObject("Geo_VisualCameraMeshColliders_V5");
        holder.transform.SetParent(worldRoot, false);
        holder.layer = camColLayer;

        string[] eligibleFolders =
        {
            "01_Architecture_1896",
            "02_Roofs_1896_Teja",
            "02_HippedTejaRoofs_1896",
            "03_Architecture_2026",
            "04_LRT1_Carriedo_Viaduct",
            "04_LRT1_Viaduct_Carriedo",
            "05_Quiapo_Underpass",
            "05_QuiapoUnderpass",
            "06_Landmarks_HeroVehicles",
            "06_MidFootbridge_Connectors",
            "07_Landmarks_HeroVehicles",
            "07_TacticalCovers_V3",
            "08_MidFootbridge_Connectors",
            "08_TacticalCovers",
            "09_Curbs_Rails_Sidewalks_Water",
            "14_V5_Foundations_Embankments",
        };

        int added = 0;
        var allMrs = artRoot.GetComponentsInChildren<MeshRenderer>(false);
        foreach (var mr in allMrs)
        {
            if (mr == null || !mr.enabled) continue;
            string n = mr.gameObject.name;
            if (n.IndexOf("Water", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Jet", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Decal", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Mural", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Foliage", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Botany", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Banner", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Cable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("EraSeam", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Floor_", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("SoilFloor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("LRT1_Train", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("CascoBarge", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Shutter", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("ShadowsOnly", StringComparison.OrdinalIgnoreCase) >= 0)
                continue;

            // Only cover playable & perimeter visual meshes (within 46m of arena center)
            Bounds b = mr.bounds;
            if (Mathf.Abs(b.center.x) > 46f || Mathf.Abs(b.center.z) > 46f) continue;
            if (b.size.y < 0.35f) continue; // skip flat curbs/slabs/rugs

            bool inFolder = false;
            Transform cur = mr.transform;
            while (cur != null && cur != artRoot.transform)
            {
                for (int f = 0; f < eligibleFolders.Length; f++)
                {
                    if (cur.name == eligibleFolders[f]) { inFolder = true; break; }
                }
                if (inFolder) break;
                cur = cur.parent;
            }
            if (!inFolder) continue;

            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null || mf.sharedMesh.vertexCount < 3) continue;

            var proxyGo = new GameObject($"CamMesh_{added}_{n}");
            proxyGo.transform.SetParent(holder.transform, false);
            proxyGo.transform.position = mr.transform.position;
            proxyGo.transform.rotation = mr.transform.rotation;
            proxyGo.transform.localScale = mr.transform.lossyScale;
            proxyGo.layer = camColLayer;

            var mc = proxyGo.AddComponent<MeshCollider>();
            mc.sharedMesh = mf.sharedMesh;
            mc.convex = false;
            added++;
        }
        return added;
    }

    public static (int barriers, int shutters) HardenBuyBarriersAndShutters(Transform barriersParent = null, Transform shuttersParent = null, int buyBarrierLayer = -1)
    {
        if (barriersParent == null || shuttersParent == null)
        {
            GameObject worldRoot = GameObject.Find("BRANCH_V2_World");
            if (worldRoot != null)
            {
                if (barriersParent == null) barriersParent = worldRoot.transform.Find("BuyBarriers");
                if (shuttersParent == null) shuttersParent = worldRoot.transform.Find("DestructibleShutters");
            }
        }
        if (buyBarrierLayer < 0) buyBarrierLayer = LayerMask.NameToLayer("BuyBarrier");

        int hardenedBarriers = 0;
        if (barriersParent != null)
        {
            // V6.1 (#251): 9 Airtight VALORANT Courtyard + Site-Perimeter Buy Barriers (0/1,750 Buy-Phase LoS leaks, >=2.25s post-barrier contact!)
            // 2 ATK Sangang-Daan Courtyard barriers (Z=-21.80) + 7 DEF Site-Perimeter barriers!
            var v6Barriers = new (string id, Vector3 posXZ, float floorY, float yaw, float visW, float visH, Vector3 colSize)[]
            {
                ("BuyBarrier_Green_SpawnWest",       new Vector3(-15.70f, 0f, -21.80f), 0.00f,  0f, 32.10f, 3.40f, new Vector3(33.60f, 3.80f, 0.86f)),
                ("BuyBarrier_Green_SpawnEast",       new Vector3( 15.05f, 0f, -21.80f), 0.00f,  0f, 29.40f, 3.40f, new Vector3(30.80f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_ASite_South",       new Vector3(-27.40f, 0f,  14.60f), 0.36f,  0f, 21.20f, 3.40f, new Vector3(22.60f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_AAzotea_StairTop",  new Vector3(-13.80f, 0f,  14.80f), 3.80f,  0f,  6.00f, 3.40f, new Vector3( 7.20f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_AAzotea",           new Vector3(-10.80f, 0f,  17.85f), 3.80f, 90f,  6.10f, 3.40f, new Vector3( 7.40f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_MidBridgeGate",     new Vector3( -0.60f, 0f,  20.40f), 0.00f,  0f,  4.50f, 3.40f, new Vector3( 5.80f, 3.55f, 0.86f)),
                ("BuyBarrier_Red_BConcourse",        new Vector3( 10.90f, 0f,  16.15f), 3.80f, 90f,  9.90f, 3.40f, new Vector3(11.10f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_BSite_South",       new Vector3( 21.12f, 0f,  11.40f), 0.36f,  0f, 18.65f, 3.40f, new Vector3(20.00f, 3.80f, 0.86f)),
                ("BuyBarrier_Red_BUnderpass_North",  new Vector3( 34.30f, 0f,  24.40f), 0.36f,  0f,  7.00f, 3.40f, new Vector3( 8.40f, 3.80f, 0.86f)),
            };
            var validSet = new HashSet<string>();
            foreach (var spec in v6Barriers) validSet.Add(spec.id);
            for (int c = barriersParent.childCount - 1; c >= 0; c--)
            {
                Transform ch = barriersParent.GetChild(c);
                if (!validSet.Contains(ch.name)) UnityEngine.Object.DestroyImmediate(ch.gameObject);
            }
            const float visD = 0.16f;
            foreach (var spec in v6Barriers)
            {
                Transform bb = barriersParent.Find(spec.id);
                if (bb == null)
                {
                    var go = new GameObject(spec.id);
                    go.transform.SetParent(barriersParent, false);
                    bb = go.transform;
                }
                bb.position = new Vector3(spec.posXZ.x, spec.floorY + spec.visH * 0.5f, spec.posXZ.z);
                bb.rotation = Quaternion.Euler(0f, spec.yaw, 0f);
                bb.localScale = new Vector3(spec.visW, spec.visH, visD);
                if (buyBarrierLayer >= 0) bb.gameObject.layer = buyBarrierLayer;
                BoxCollider bc = bb.GetComponent<BoxCollider>();
                if (bc == null) bc = bb.gameObject.AddComponent<BoxCollider>();
                bc.center = new Vector3(0f, (spec.colSize.y - spec.visH) * 0.5f / spec.visH, 0f);
                bc.size = new Vector3(spec.colSize.x / spec.visW, spec.colSize.y / spec.visH, spec.colSize.z / visD);
                hardenedBarriers++;
            }
        }

        int hardenedShutters = 0;
        if (shuttersParent != null)
        {
            // V6 (#234): Sync Shutter_Imprenta_North & add Shutter_BShort_CarriedoNorth (destructible 400 HP shutter!)
            Transform shImp = shuttersParent.Find("Shutter_Imprenta_North");
            if (shImp != null)
            {
                shImp.position = new Vector3(-15.70f, 1.96f, 4.80f);
                shImp.rotation = Quaternion.identity;
                shImp.localScale = new Vector3(4.20f, 3.20f, 0.28f);
            }
            Transform shBShort = shuttersParent.Find("Shutter_BShort_CarriedoNorth");
            if (shBShort == null)
            {
                GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.name = "Shutter_BShort_CarriedoNorth";
                go.transform.SetParent(shuttersParent, false);
                go.layer = 0;
                var comp = go.AddComponent<Branch.Gameplay.BranchDestructibleShutter>();
                comp.shutterId = "Shutter_BShort_CarriedoNorth";
                comp.materialKind = "steel_rolap";
                comp.maxHealth = 400f;
                comp.blockingCollider = go.GetComponent<Collider>();
                shBShort = go.transform;
            }
            shBShort.position = new Vector3(13.60f, 1.96f, 5.80f);
            shBShort.rotation = Quaternion.identity;
            shBShort.localScale = new Vector3(3.60f, 3.20f, 0.28f);

            foreach (Transform sh in shuttersParent)
            {
                var bc = sh.GetComponent<BoxCollider>();
                if (bc == null) continue;
                Vector3 ls = sh.lossyScale;
                float sx = Mathf.Max(Mathf.Abs(ls.x), 0.01f);
                float sy = Mathf.Max(Mathf.Abs(ls.y), 0.01f);
                float sz = Mathf.Max(Mathf.Abs(ls.z), 0.01f);
                float wx = Mathf.Abs(bc.size.x * sx);
                float wy = Mathf.Abs(bc.size.y * sy);
                float wz = Mathf.Abs(bc.size.z * sz);
                if (wx < wz && wx < 0.80f) wx = 0.80f;
                else if (wz <= wx && wz < 0.80f) wz = 0.80f;
                bc.size = new Vector3(wx / sx, wy / sy, wz / sz);
                hardenedShutters++;
            }
        }

        return (hardenedBarriers, hardenedShutters);
    }

    private struct StairPrismSpec
    {
        public string Id;
        public Vector3 Start;
        public Vector3 End;
        public float Width;
        public bool IsMajorStair;
        public bool AddCheekRails;
        public float CheekOffsetX;
        public float CheekThick;
    }

    private static int RebuildAllTenFlushRampPrisms(Transform stairsParent)
    {
        if (stairsParent == null) return 0;
        int playerClipLayer = LayerMask.NameToLayer("PlayerClip");
        if (playerClipLayer < 0) playerClipLayer = 16;

        // Exact synced V6/V9 coordinates: ALL 15 stairs & step ramps + sloped Layer-0 & PlayerClip cheek/handrail prisms on ALL 7 open-sided stairs!
        var specs = new[]
        {
            // 5 Existing Major Stairs (V9 #332 §1B: sloped cheek/handrail prisms on Azotea & Concourse!)
            new StairPrismSpec { Id = "Stair_ASite_To_AAzotea",         Start = new Vector3(-15.05f,  0.36f,  8.60f), End = new Vector3(-15.05f,  3.80f, 14.80f), Width = 3.00f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.66f, CheekThick = 0.26f },
            new StairPrismSpec { Id = "Stair_MidArcade_To_Footbridge",  Start = new Vector3(  4.42f,  0.00f,  5.90f), End = new Vector3(  4.42f,  3.80f, 12.80f), Width = 3.04f, IsMajorStair = true,  AddCheekRails = false },
            new StairPrismSpec { Id = "Stair_BSite_To_BConcourse",      Start = new Vector3( 14.70f,  0.36f, 11.40f), End = new Vector3( 14.70f,  3.80f, 17.60f), Width = 3.10f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.69f, CheekThick = 0.24f },
            new StairPrismSpec { Id = "Stair_BUnderpass_South",         Start = new Vector3( 34.30f,  0.36f,  8.20f), End = new Vector3( 34.30f, -1.80f, 12.20f), Width = 3.80f, IsMajorStair = true,  AddCheekRails = false },
            new StairPrismSpec { Id = "Stair_BUnderpass_North",         Start = new Vector3( 34.30f,  0.36f, 24.40f), End = new Vector3( 34.30f, -1.80f, 20.40f), Width = 3.40f, IsMajorStair = true,  AddCheekRails = false },

            // 5 V6 Non-Straight A Short & B Short Stairs (V9 #332 §1B: sloped cheek/handrail prisms on ALL 5!)
            new StairPrismSpec { Id = "Stair_AShort_SouthUp",           Start = new Vector3(-11.10f,  0.00f, -9.60f), End = new Vector3(-11.10f,  1.20f, -6.80f), Width = 3.80f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.82f, CheekThick = 0.22f },
            new StairPrismSpec { Id = "Stair_AShort_MidLink_Down",      Start = new Vector3(-11.20f,  1.20f, -1.70f), End = new Vector3( -8.00f,  0.00f, -1.70f), Width = 3.40f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.62f, CheekThick = 0.22f },
            new StairPrismSpec { Id = "Stair_AShort_ImprentaDown",      Start = new Vector3(-15.90f,  1.20f, -3.40f), End = new Vector3(-15.90f,  0.36f, -1.00f), Width = 3.80f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.82f, CheekThick = 0.22f },
            new StairPrismSpec { Id = "Stair_BShort_MarketDown",        Start = new Vector3(  9.60f,  0.00f, -3.20f), End = new Vector3( 12.00f, -0.90f, -3.20f), Width = 4.00f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.92f, CheekThick = 0.22f },
            new StairPrismSpec { Id = "Stair_BShort_SiteBUp",           Start = new Vector3( 13.60f, -0.90f,  2.60f), End = new Vector3( 13.60f,  0.36f,  5.60f), Width = 3.60f, IsMajorStair = true,  AddCheekRails = true,  CheekOffsetX = 1.72f, CheekThick = 0.22f },

            // 5 Step Ramps (+0.36m transitions — Escolta shifted East for 90-deg bend, plus new BLong_To_Underpass!)
            new StairPrismSpec { Id = "StepRamp_CalleEscolta_To_ASite", Start = new Vector3(-22.50f,  0.00f,  5.60f), End = new Vector3(-22.50f,  0.36f,  6.60f), Width = 4.60f, IsMajorStair = false, AddCheekRails = false },
            new StairPrismSpec { Id = "StepRamp_EsteroBridge_North",    Start = new Vector3(-23.10f,  0.36f, 28.60f), End = new Vector3(-23.10f,  0.00f, 29.80f), Width = 9.80f, IsMajorStair = false, AddCheekRails = false },
            new StairPrismSpec { Id = "StepRamp_BAvenida_To_BSite",     Start = new Vector3( 20.20f,  0.00f,  5.00f), End = new Vector3( 20.20f,  0.36f,  6.00f), Width = 4.60f, IsMajorStair = false, AddCheekRails = false },
            new StairPrismSpec { Id = "StepRamp_BLong_To_Underpass",    Start = new Vector3( 27.90f,  0.00f,  4.60f), End = new Vector3( 27.90f,  0.36f,  5.60f), Width = 3.80f, IsMajorStair = false, AddCheekRails = false },
            new StairPrismSpec { Id = "StepRamp_LRTRamp_North",         Start = new Vector3( 25.20f,  0.36f, 27.00f), End = new Vector3( 25.20f,  0.00f, 28.20f), Width = 4.60f, IsMajorStair = false, AddCheekRails = false },
        };

        var savedMeshes = new List<Mesh>(specs.Length * 3);
        int rebuilt = 0;

        foreach (var sp in specs)
        {
            Transform tr = stairsParent.Find(sp.Id);
            if (tr == null)
            {
                var go = new GameObject(sp.Id);
                go.transform.SetParent(stairsParent, false);
                tr = go.transform;
            }

            // Destroy stale child _RampProxy or previous V9 cheek rail colliders
            for (int c = tr.childCount - 1; c >= 0; c--)
            {
                Transform ch = tr.GetChild(c);
                if (ch.name.EndsWith("_RampProxy", StringComparison.Ordinal) || ch.name.StartsWith("V9_CheekRail_", StringComparison.Ordinal))
                    UnityEngine.Object.DestroyImmediate(ch.gameObject);
            }

            // Remove old BoxCollider (overhanging tilted cube!)
            var oldBc = tr.GetComponent<BoxCollider>();
            if (oldBc != null) UnityEngine.Object.DestroyImmediate(oldBc);

            // Place transform at exact Start XZ with Y=0, identity rotation/scale -> mesh vertices are exact local meters!
            Vector3 horiz = new Vector3(sp.End.x - sp.Start.x, 0f, sp.End.z - sp.Start.z);
            float run = horiz.magnitude;
            Quaternion yawRot = Quaternion.LookRotation(horiz.normalized, Vector3.up);

            tr.position = new Vector3(sp.Start.x, 0f, sp.Start.z);
            tr.rotation = yawRot;
            tr.localScale = Vector3.one;
            tr.gameObject.layer = 0;

            Mesh prism = CreateFlushWedgePrismMesh($"V4_FlushRamp_{sp.Id}", sp.Width, run, sp.Start.y, sp.End.y);
            savedMeshes.Add(prism);

            var mf = tr.GetComponent<MeshFilter>();
            if (mf == null) mf = tr.gameObject.AddComponent<MeshFilter>();
            mf.sharedMesh = prism;

            var mc = tr.GetComponent<MeshCollider>();
            if (mc == null) mc = tr.gameObject.AddComponent<MeshCollider>();
            mc.sharedMesh = prism;
            mc.convex = true;

            var mr = tr.GetComponent<MeshRenderer>();
            if (mr != null)
            {
                // V8 (#298/#301): ALL 15 stairs & step ramps now use sculpted Blender V8/V6 FBX visuals -> hide raw flush prism renderers!
                mr.enabled = false;
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            GameObjectUtility.SetStaticEditorFlags(tr.gameObject,
                StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic);

            // V9 (#332 §1B): Sloped cheek-wall / handrail convex prism colliders (Layer 0 solid +0.68m + Layer 16 PlayerClip +1.15m!)
            if (sp.AddCheekRails)
            {
                Mesh solidCheek = CreateSlopedCheekPrismMesh($"V9_CheekSolid_{sp.Id}", sp.CheekThick, run, sp.Start.y, sp.End.y, 0.68f, true);
                Mesh clipCheek  = CreateSlopedCheekPrismMesh($"V9_CheekClip_{sp.Id}",  sp.CheekThick, run, sp.Start.y, sp.End.y, 1.15f, false);
                savedMeshes.Add(solidCheek);
                savedMeshes.Add(clipCheek);

                foreach (int side in new[] { -1, 1 })
                {
                    string sTag = side < 0 ? "L" : "R";
                    var goS = new GameObject($"V9_CheekRail_{sTag}_Solid");
                    goS.transform.SetParent(tr, false);
                    goS.transform.localPosition = new Vector3(side * sp.CheekOffsetX, 0f, 0f);
                    goS.transform.localRotation = Quaternion.identity;
                    goS.transform.localScale = Vector3.one;
                    goS.layer = 0;
                    var mcS = goS.AddComponent<MeshCollider>();
                    mcS.sharedMesh = solidCheek; mcS.convex = true; mcS.isTrigger = false;

                    var goC = new GameObject($"V9_CheekRail_{sTag}_Clip");
                    goC.transform.SetParent(tr, false);
                    goC.transform.localPosition = new Vector3(side * sp.CheekOffsetX, 0f, 0f);
                    goC.transform.localRotation = Quaternion.identity;
                    goC.transform.localScale = Vector3.one;
                    goC.layer = playerClipLayer;
                    var mcC = goC.AddComponent<MeshCollider>();
                    mcC.sharedMesh = clipCheek; mcC.convex = true; mcC.isTrigger = false;
                }
            }
            rebuilt++;
        }

        if (savedMeshes.Count > 0)
        {
            if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(RampAssetPath) != null)
                AssetDatabase.DeleteAsset(RampAssetPath);
            AssetDatabase.CreateAsset(savedMeshes[0], RampAssetPath);
            for (int i = 1; i < savedMeshes.Count; i++)
                AssetDatabase.AddObjectToAsset(savedMeshes[i], RampAssetPath);
            // V8 RAM Hygiene (#305): Mark FlushRamp meshes non-readable (m_IsReadable = 0) after asset creation!
            foreach (var sm in savedMeshes)
            {
                var soMesh = new SerializedObject(sm);
                var pRead = soMesh.FindProperty("m_IsReadable");
                if (pRead != null) { pRead.boolValue = false; soMesh.ApplyModifiedPropertiesWithoutUndo(); }
            }
            AssetDatabase.SaveAssets();
        }

        return rebuilt;
    }

    private static Mesh CreateFlushWedgePrismMesh(string meshName, float width, float run, float y0, float y1)
    {
        // Closed 8-vertex convex prism with EXACT flush top & bottom termination (0.000m lip overhang!):
        //   Top walkable sloped plane connects (z=0, y=y0) -> (z=run, y=y1) across x in [-hw, +hw].
        //   Solid vertical backing extends down to yBase = min(y0, y1) - 0.50m so prism is watertight.
        float hw = width * 0.5f;
        float yBase = Mathf.Min(y0, y1) - 0.50f;

        Vector3 tFL = new Vector3(-hw, y0, 0f);
        Vector3 tFR = new Vector3( hw, y0, 0f);
        Vector3 tBL = new Vector3(-hw, y1, run);
        Vector3 tBR = new Vector3( hw, y1, run);

        Vector3 bFL = new Vector3(-hw, yBase, 0f);
        Vector3 bFR = new Vector3( hw, yBase, 0f);
        Vector3 bBL = new Vector3(-hw, yBase, run);
        Vector3 bBR = new Vector3( hw, yBase, run);

        var verts = new List<Vector3>(24);
        var norms = new List<Vector3>(24);
        var uvs   = new List<Vector2>(24);
        var tris  = new List<int>(36);

        void AddQuad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
        {
            int i = verts.Count;
            Vector3 n = Vector3.Cross(b - a, c - a).normalized;
            verts.Add(a); verts.Add(b); verts.Add(c); verts.Add(d);
            norms.Add(n); norms.Add(n); norms.Add(n); norms.Add(n);
            uvs.Add(ua); uvs.Add(ub); uvs.Add(uc); uvs.Add(ud);
            tris.Add(i); tris.Add(i + 1); tris.Add(i + 2);
            tris.Add(i); tris.Add(i + 2); tris.Add(i + 3);
        }

        float slopeLen = Mathf.Sqrt(run * run + (y1 - y0) * (y1 - y0));
        // Top walkable slope (+Y outward)
        AddQuad(tFL, tBL, tBR, tFR, new Vector2(0, 0), new Vector2(0, slopeLen), new Vector2(width, slopeLen), new Vector2(width, 0));
        // Bottom (-Y outward)
        AddQuad(bFR, bBR, bBL, bFL, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);
        // Front vertical face (z=0, -Z outward)
        AddQuad(bFL, tFL, tFR, bFR, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);
        // Back vertical face (z=run, +Z outward)
        AddQuad(bBR, tBR, tBL, bBL, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);
        // Left side face (x=-hw, -X outward)
        AddQuad(bBL, tBL, tFL, bFL, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);
        // Right side face (x=+hw, +X outward)
        AddQuad(bFR, tFR, tBR, bBR, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);

        var m = new Mesh { name = meshName };
        m.SetVertices(verts);
        m.SetNormals(norms);
        m.SetUVs(0, uvs);
        m.SetTriangles(tris, 0);
        m.RecalculateBounds();
        m.RecalculateTangents();
        return m;
    }

    private static Mesh CreateSlopedCheekPrismMesh(string meshName, float thick, float run, float y0, float y1, float railHeight, bool extendToFloor)
    {
        float ht = thick * 0.5f;
        float yMinBase = Mathf.Min(y0, y1) - 0.15f;
        float bY0 = extendToFloor ? yMinBase : (y0 - 0.04f);
        float bY1 = extendToFloor ? yMinBase : (y1 - 0.04f);
        float tY0 = y0 + railHeight;
        float tY1 = y1 + railHeight;

        Vector3[] v =
        {
            new Vector3(-ht, bY0, 0f),  new Vector3( ht, bY0, 0f),
            new Vector3( ht, tY0, 0f),  new Vector3(-ht, tY0, 0f),
            new Vector3(-ht, bY1, run), new Vector3( ht, bY1, run),
            new Vector3( ht, tY1, run), new Vector3(-ht, tY1, run),
        };
        int[] tris =
        {
            0, 2, 1, 0, 3, 2, // front
            5, 7, 4, 5, 6, 7, // back
            3, 6, 2, 3, 7, 6, // top slope
            4, 1, 5, 4, 0, 1, // bottom
            4, 3, 0, 4, 7, 3, // left
            1, 6, 5, 1, 2, 6  // right
        };
        var m = new Mesh { name = meshName };
        m.vertices = v;
        m.triangles = tris;
        m.RecalculateNormals();
        m.RecalculateBounds();
        return m;
    }

    private static int SetBoxBounds(Transform parent, string childName, float minX, float maxX, float minY, float maxY, float minZ, float maxZ)
    {
        Transform t = parent.Find(childName);
        if (t == null) return 0;

        Vector3 center = new Vector3((minX + maxX) * 0.5f, (minY + maxY) * 0.5f, (minZ + maxZ) * 0.5f);
        Vector3 size   = new Vector3(Mathf.Max(0.05f, maxX - minX), Mathf.Max(0.05f, maxY - minY), Mathf.Max(0.05f, maxZ - minZ));

        t.position = center;
        t.rotation = Quaternion.identity;
        t.localScale = size;

        var bc = t.GetComponent<BoxCollider>();
        if (bc != null)
        {
            bc.center = Vector3.zero;
            bc.size = Vector3.one;
        }
        return 1;
    }

    private static int UpsertBuildingCubeBox(Transform parent, string name, float minX, float maxX, float minY, float maxY, float minZ, float maxZ)
    {
        Transform existing = parent.Find(name);
        GameObject go = existing != null ? existing.gameObject : GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        if (existing == null) go.transform.SetParent(parent, false);

        Vector3 center = new Vector3((minX + maxX) * 0.5f, (minY + maxY) * 0.5f, (minZ + maxZ) * 0.5f);
        Vector3 size   = new Vector3(Mathf.Max(0.05f, maxX - minX), Mathf.Max(0.05f, maxY - minY), Mathf.Max(0.05f, maxZ - minZ));

        go.transform.position = center;
        go.transform.rotation = Quaternion.identity;
        go.transform.localScale = size;
        go.layer = 0;

        BoxCollider bc = go.GetComponent<BoxCollider>();
        if (bc == null) bc = go.AddComponent<BoxCollider>();
        bc.isTrigger = false;
        bc.center = Vector3.zero;
        bc.size = Vector3.one;
        return 1;
    }

    private static int UpsertV8TreePlanterColliders(Transform coversParent)
    {
        // Idempotent clean of previous V8 planter colliders
        for (int i = coversParent.childCount - 1; i >= 0; i--)
        {
            Transform ch = coversParent.GetChild(i);
            if (ch.name.StartsWith("PlanterCol_V8_", StringComparison.Ordinal))
                UnityEngine.Object.DestroyImmediate(ch.gameObject);
        }

        const string pDir = "Assets/_Project/Maps/BRANCH/Props_V3/";
        Mesh LoadUcx(string fbxName)
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(pDir + fbxName + ".fbx");
            if (go == null) return null;
            foreach (Transform t in go.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.StartsWith("UCX_", StringComparison.OrdinalIgnoreCase))
                {
                    var mc = t.GetComponent<MeshCollider>();
                    if (mc != null && mc.sharedMesh != null) return mc.sharedMesh;
                    var mf = t.GetComponent<MeshFilter>();
                    if (mf != null && mf.sharedMesh != null) return mf.sharedMesh;
                }
            }
            return null;
        }

        Mesh ucx1896   = LoadUcx("SM_Prop_TreePlanter_1896_ElevatedRailed_V8");
        Mesh ucxWall   = LoadUcx("SM_Prop_TreePlanter_1896_WallSemiRailed_V8");
        Mesh ucx2026   = LoadUcx("SM_Prop_TreePlanter_2026_ElevatedRailed_V8");
        Mesh ucxDouble = LoadUcx("SM_Prop_TreePlanter_2026_DoubleRailed_V8");

        // V8.1: 10 playable courtyard elevated railed planters ONLY (5 buried wall-embedded OOB planters purged -> 0 self-overlap, 0 wall-overlap!)
        var planters = new (string id, Mesh ucx, Vector3 pos, float yaw, Vector3 fallbackSize)[]
        {
            ("PlanterCol_V8_02_Mango02",   ucx1896,   new Vector3(-16.60f, 0.00f,  30.60f), 110f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_03_Mango03",   ucx1896,   new Vector3(-28.40f, 0.00f, -19.20f),  40f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_04_Mango04",   ucx1896,   new Vector3(-29.80f, 0.00f, -24.20f),  70f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_05_Mango05",   ucx2026,   new Vector3(  2.80f, 0.00f,  34.40f), 145f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_07_Palm01",    ucx1896,   new Vector3(-11.50f, 0.00f,  34.50f),  30f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_08_DoubleNE",  ucxDouble, new Vector3( 14.40f, 0.00f,  34.40f),  31f, new Vector3(2.08f, 0.85f, 4.42f)),
            ("PlanterCol_V8_09_Palm03",    ucx2026,   new Vector3( 16.20f, 0.00f, -27.80f), 195f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_10_Palm04",    ucx1896,   new Vector3( -8.50f, 0.00f, -35.20f),  65f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_11_Palm05",    ucx2026,   new Vector3( 17.20f, 0.00f, -35.20f), 200f, new Vector3(2.06f, 0.85f, 2.06f)),
            ("PlanterCol_V8_16_Balete02",  ucxWall,   new Vector3(-31.30f, 0.00f,  -7.80f), -90f, new Vector3(2.70f, 0.85f, 1.15f)),
        };

        int added = 0;
        foreach (var pl in planters)
        {
            var go = new GameObject(pl.id);
            go.transform.SetParent(coversParent, false);
            go.transform.position = pl.pos;
            go.transform.rotation = Quaternion.Euler(0f, pl.yaw, 0f);
            go.transform.localScale = Vector3.one;
            go.layer = 0;
            if (pl.ucx != null)
            {
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = pl.ucx;
                mc.convex = true;
                mc.isTrigger = false;
            }
            else
            {
                var bc = go.AddComponent<BoxCollider>();
                bc.center = new Vector3(0f, pl.fallbackSize.y * 0.5f, 0f);
                bc.size = pl.fallbackSize;
                bc.isTrigger = false;
            }
            added++;
        }
        return added;
    }

    private static int UpsertV9SolidPropAndPoleColliders(Transform coversParent)
    {
        // Idempotent cleanup of previous V9 solid pole / pier / prop colliders
        for (int i = coversParent.childCount - 1; i >= 0; i--)
        {
            Transform ch = coversParent.GetChild(i);
            if (ch.name.StartsWith("V9Col_", StringComparison.Ordinal))
                UnityEngine.Object.DestroyImmediate(ch.gameObject);
        }

        int added = 0;

        void AddCapsule(string name, Vector3 basePos, float radius, float height)
        {
            var go = new GameObject(name);
            go.transform.SetParent(coversParent, false);
            go.transform.position = basePos + new Vector3(0f, height * 0.5f, 0f);
            go.transform.rotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            go.layer = 0; // Layer 0 Default ONLY (never Layer 11 CameraCollision so OTS cam glides cleanly past thin poles!)
            var cc = go.AddComponent<CapsuleCollider>();
            cc.radius = radius;
            cc.height = Mathf.Max(height, radius * 2f);
            cc.direction = 1;
            cc.isTrigger = false;
            added++;
        }

        void AddBox(string name, Vector3 baseCenterPos, Vector3 size, float yawDeg)
        {
            var go = new GameObject(name);
            go.transform.SetParent(coversParent, false);
            go.transform.position = baseCenterPos + new Vector3(0f, size.y * 0.5f, 0f);
            go.transform.rotation = Quaternion.Euler(0f, yawDeg, 0f);
            go.transform.localScale = Vector3.one;
            go.layer = 0;
            var bc = go.AddComponent<BoxCollider>();
            bc.center = Vector3.zero;
            bc.size = size;
            bc.isTrigger = false;
            added++;
        }

        // 1. 4 Unblocked LRT-1 Viaduct Piers & Shoring Tower
        AddCapsule("V9Col_LRT1_CircularPier_South",  new Vector3(23.80f, 0.00f, -24.00f), 1.05f, 6.65f);
        AddBox    ("V9Col_LRT1_Hammerhead_South",    new Vector3(23.80f, 0.00f, -16.80f), new Vector3(1.90f, 6.65f, 1.90f), 0f);
        AddBox    ("V9Col_LRT1_Hammerhead_North",    new Vector3(23.80f, 0.00f,  32.20f), new Vector3(1.90f, 6.65f, 1.90f), 0f);
        AddBox    ("V9Col_LRT1_ShoringTower_South",  new Vector3(23.80f, 0.00f, -33.20f), new Vector3(3.80f, 6.65f, 3.80f), 0f);

        // 2. ALL 6 Meralco Utility Poles (smooth circular CapsuleCollider — zero snag, zero OTS cam snap!)
        Vector3[] meralcoPos =
        {
            new Vector3(28.45f, 0.00f, -22.50f), new Vector3(28.45f, 0.00f, -15.20f), new Vector3(28.45f, 0.00f,  2.00f),
            new Vector3(17.20f, 0.00f, -24.50f), new Vector3(17.20f, 0.00f, -14.80f), new Vector3( 4.75f, 0.00f, -7.20f),
        };
        for (int i = 0; i < meralcoPos.Length; i++)
            AddCapsule($"V9Col_MeralcoPole_{i + 1:D2}", meralcoPos[i], 0.24f, 7.00f);

        // 3. ALL 7 1896 Heritage Lamp Posts
        Vector3[] lampPos =
        {
            new Vector3(-20.60f, 0.00f, -12.60f), new Vector3(-30.50f, 0.00f, -18.50f), new Vector3(-18.20f, 0.36f,  23.80f),
            new Vector3(-30.60f, 0.36f,  10.00f), new Vector3(-11.20f, 0.00f, -24.00f), new Vector3(-19.50f, 0.00f,  31.20f),
            new Vector3( -4.80f, 0.00f, -20.80f),
        };
        for (int i = 0; i < lampPos.Length; i++)
            AddCapsule($"V9Col_HeritageLamp_{i + 1:D2}", lampPos[i], 0.24f, 3.60f);

        // 4. ALL 2 Bawal Tumawid Street Sign Poles
        AddCapsule("V9Col_BawalTumawid_Pole_01", new Vector3(28.05f, 0.16f, -17.40f), 0.14f, 3.00f);
        AddCapsule("V9Col_BawalTumawid_Pole_02", new Vector3(28.05f, 0.16f, -21.20f), 0.14f, 3.00f);

        // 5. Tranvia Buffer Stop & All 4 Bollards
        AddBox    ("V9Col_Tranvia_BufferStop",   new Vector3(-25.20f, 0.00f, -1.40f), new Vector3(1.60f, 0.85f, 1.10f), 0f);
        AddCapsule("V9Col_QuayBollard_01",       new Vector3(-25.80f, 0.00f, 36.60f), 0.28f, 0.85f);
        AddCapsule("V9Col_QuayBollard_02",       new Vector3(-18.20f, 0.00f, 36.60f), 0.28f, 0.85f);
        AddCapsule("V9Col_QuayBollard_03",       new Vector3(-13.40f, 0.00f, 36.60f), 0.28f, 0.85f);
        AddCapsule("V9Col_GraniteBollard_01",    new Vector3(-31.20f, 0.00f,  1.50f), 0.24f, 0.88f);

        // 6. CHB Pallets, Monobloc Stacks, Soda Crate Stacks, Bamboo Scaffolding, Ground HDPE Drums
        AddBox("V9Col_CHB_Pallet_01",        new Vector3(27.10f, 0.00f, -10.50f), new Vector3(1.25f, 0.85f, 1.05f),  17f);
        AddBox("V9Col_CHB_Pallet_02",        new Vector3(15.80f, 0.00f,  31.20f), new Vector3(1.25f, 0.85f, 1.05f), -14f);
        AddBox("V9Col_MonoblocStack_01",     new Vector3( 9.80f, 0.00f,  -7.80f), new Vector3(0.68f, 1.10f, 0.68f),  22f);
        AddBox("V9Col_MonoblocStack_02",     new Vector3(10.80f, 0.00f,  -7.60f), new Vector3(0.68f, 1.10f, 0.68f), -17f);
        AddBox("V9Col_SodaCrateStack_01",    new Vector3(13.20f, 0.00f,  -7.55f), new Vector3(0.85f, 0.92f, 0.62f),   4f);
        AddBox("V9Col_SodaCrateStack_02",    new Vector3(28.95f, 0.18f, -17.00f), new Vector3(0.85f, 0.92f, 0.62f),  83f);
        AddBox("V9Col_BambooScaffold_01",    new Vector3(29.95f, 0.36f,  20.95f), new Vector3(0.62f, 3.80f, 3.80f),   0f);
        AddBox("V9Col_BambooScaffold_02",    new Vector3(29.20f, 0.00f,  -6.50f), new Vector3(0.68f, 3.80f, 3.80f),   0f);
        AddBox("V9Col_GroundHDPE_Drums",     new Vector3(28.50f, 0.00f,  -0.80f), new Vector3(1.25f, 0.92f, 0.72f),  43f);

        // 7. Trapal Canopy Front Support Posts (2 slender poles per canopy, leaves shaded underside walkable!)
        AddCapsule("V9Col_Trapal1_PostL", new Vector3(28.45f, 0.00f, -24.15f), 0.12f, 2.60f);
        AddCapsule("V9Col_Trapal1_PostR", new Vector3(31.55f, 0.00f, -24.15f), 0.12f, 2.60f);
        AddCapsule("V9Col_Trapal2_PostL", new Vector3(28.32f, 0.00f,   1.85f), 0.12f, 2.60f);
        AddCapsule("V9Col_Trapal2_PostR", new Vector3(28.32f, 0.00f,   4.95f), 0.12f, 2.60f);
        AddCapsule("V9Col_Trapal3_PostL", new Vector3(11.05f, 0.00f,  -5.85f), 0.12f, 2.60f);
        AddCapsule("V9Col_Trapal3_PostR", new Vector3(14.15f, 0.00f,  -5.85f), 0.12f, 2.60f);

        // 8. 4 Ground Terracotta Bougainvillea Pasos (pot base only; foliage stays non-blocking!)
        AddCapsule("V9Col_BougPaso_01", new Vector3(-15.05f, 3.80f,  19.45f), 0.36f, 0.78f);
        AddCapsule("V9Col_BougPaso_02", new Vector3(-30.60f, 0.36f,  24.40f), 0.36f, 0.78f);
        AddCapsule("V9Col_BougPaso_03", new Vector3(-20.60f, 0.00f, -14.85f), 0.36f, 0.78f);
        AddCapsule("V9Col_BougPaso_04", new Vector3( -7.60f, 0.00f, -20.80f), 0.36f, 0.78f);

        // 9. 4 A/B Hell Entry Pilasters (framing Hell cavities cleanly without narrowing entrances!)
        AddBox("V9Col_AHell_Pilaster_S", new Vector3(-16.50f, 0.36f, 15.60f), new Vector3(0.55f, 3.09f, 0.55f), 0f);
        AddBox("V9Col_AHell_Pilaster_N", new Vector3(-16.50f, 0.36f, 20.20f), new Vector3(0.55f, 3.09f, 0.55f), 0f);
        AddBox("V9Col_BHell_Pilaster_S", new Vector3( 16.10f, 0.36f, 17.75f), new Vector3(0.55f, 3.09f, 0.55f), 0f);
        AddBox("V9Col_BHell_Pilaster_N", new Vector3( 16.10f, 0.36f, 20.85f), new Vector3(0.55f, 3.09f, 0.55f), 0f);

        // 10. 3 Wall-Mounted PVC Downspouts
        AddCapsule("V9Col_Downspout_01", new Vector3(16.86f, 0.00f, -12.80f), 0.14f, 3.20f);
        AddCapsule("V9Col_Downspout_02", new Vector3(29.75f, 0.00f,  -2.40f), 0.14f, 3.20f);
        AddCapsule("V9Col_Downspout_03", new Vector3( 6.12f, 0.00f,   1.40f), 0.14f, 3.20f);

        return added;
    }

    private static int UpsertHiddenColliderBox(Transform parent, string name, float minX, float maxX, float minY, float maxY, float minZ, float maxZ, int layer)
    {
        Transform existing = parent.Find(name);
        GameObject go = existing != null ? existing.gameObject : new GameObject(name);
        if (existing == null) go.transform.SetParent(parent, false);

        Vector3 center = new Vector3((minX + maxX) * 0.5f, (minY + maxY) * 0.5f, (minZ + maxZ) * 0.5f);
        Vector3 size   = new Vector3(Mathf.Max(0.05f, maxX - minX), Mathf.Max(0.05f, maxY - minY), Mathf.Max(0.05f, maxZ - minZ));

        go.transform.position = center;
        go.transform.rotation = Quaternion.identity;
        go.transform.localScale = Vector3.one;
        go.layer = layer;

        var bc = go.GetComponent<BoxCollider>();
        if (bc == null) bc = go.AddComponent<BoxCollider>();
        bc.isTrigger = false;
        bc.center = Vector3.zero;
        bc.size = size;
        return 1;
    }

    private static void SetWorldBoxColliderOnExistingTransform(Transform tr, BoxCollider bc, Vector3 worldCenter, Vector3 worldSize)
    {
        Vector3 ls = tr.lossyScale;
        float sx = Mathf.Max(Mathf.Abs(ls.x), 0.01f);
        float sy = Mathf.Max(Mathf.Abs(ls.y), 0.01f);
        float sz = Mathf.Max(Mathf.Abs(ls.z), 0.01f);
        bc.center = tr.InverseTransformPoint(worldCenter);
        bc.size   = new Vector3(worldSize.x / sx, worldSize.y / sy, worldSize.z / sz);
    }

    private static void EnsurePlayerClipLayerAndMatrix()
    {
        UnityEngine.Object[] assets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
        if (assets != null && assets.Length > 0)
        {
            var tm = new SerializedObject(assets[0]);
            var layers = tm.FindProperty("layers");
            if (layers != null && layers.arraySize > 16)
            {
                var l16 = layers.GetArrayElementAtIndex(16);
                if (l16 != null && l16.stringValue != "PlayerClip")
                {
                    l16.stringValue = "PlayerClip";
                    tm.ApplyModifiedPropertiesWithoutUndo();
                    AssetDatabase.SaveAssets();
                }
            }
        }

        int lPlayer = LayerMask.NameToLayer("Player");
        int lClip   = LayerMask.NameToLayer("PlayerClip");
        int lBuy    = LayerMask.NameToLayer("BuyBarrier");
        if (lPlayer >= 0)
        {
            Physics.IgnoreLayerCollision(lPlayer, 0, false);
            if (lBuy >= 0) Physics.IgnoreLayerCollision(lPlayer, lBuy, false);
            foreach (string ign in new[] { "SmallProps", "Decals", "Foliage", "CameraCollision", "TacticalSmoke" })
            {
                int l = LayerMask.NameToLayer(ign);
                if (l >= 0) Physics.IgnoreLayerCollision(lPlayer, l, true);
            }
            if (lClip >= 0)
            {
                for (int l = 0; l < 32; l++)
                    Physics.IgnoreLayerCollision(lClip, l, l != lPlayer);
                Physics.IgnoreLayerCollision(lPlayer, lClip, false);
            }
        }
    }
}
