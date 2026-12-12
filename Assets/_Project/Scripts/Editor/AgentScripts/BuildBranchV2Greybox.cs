#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Branch.Rendering;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Branch.EditorTools
{
    /// <summary>
    /// Gate-1 Editor Greybox Builder & Automated Plant/Defuse + TPS Verifier for BRANCH V2.
    /// Reads Assets/_Project/Maps/BRANCH/Data/branch_layout_spec_v2.json (76.15 x 76.15m exact
    /// branch_minimap.png layout), ensures required physics layers, constructs Map_BRANCH_Master.unity
    /// with zero MOBA entities, smooth CameraCollision proxies, 9 Buy Barriers, 3 Destructible Shutters,
    /// Sites A/B, all 20 Callout Zones, and full V2 Deadlock TPS Player Rig, then runs Gate-1 verification.
    /// </summary>
    public static class BuildBranchV2Greybox
    {
        public const string SpecJsonPath = "Assets/_Project/Maps/BRANCH/Data/branch_layout_spec_v2.json";
        public const string TargetScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
        public const string GreyboxMatFolder = "Assets/_Project/Maps/BRANCH/Materials/Greybox_V2";
        public const string ReportOutputPath = "Assets/_Project/Maps/BRANCH/Data/gate1_verification_report.json";

        private static readonly string[] HeroModelPaths =
        {
            "Assets/_Project/Characters/Models/C06_Paeng.fbx",
            "Assets/_Project/Characters/Models/C08_Karding.fbx",
            "Assets/_Project/Characters/Models/C12_Domeng.fbx",
            "Assets/_Project/Characters/Models/C02_Jumong.fbx"
        };

        private static readonly string[] HeroOverridePaths =
        {
            "Assets/_Project/Characters/Animators/AOC_C06_Paeng.overrideController",
            "Assets/_Project/Characters/Animators/AOC_C08_Karding.overrideController",
            "Assets/_Project/Characters/Animators/AOC_C12_Domeng.overrideController",
            "Assets/_Project/Characters/Animators/AOC_C02_Jumong.overrideController"
        };

        // =====================================================================
        // JSON DATA MODELS (100% Unity JsonUtility compatible!)
        // =====================================================================
        [Serializable] public class Vec3Dto { public float x, y, z; public Vector3 ToVector3() => new Vector3(x, y, z); }
        [Serializable] public class ColorDto { public float r, g, b, a; public Color ToColor() => new Color(r, g, b, a); }

        [Serializable]
        public class MetricsDto
        {
            public float playable_width_m;
            public float playable_depth_m;
            public float speed_rifle_mps;
            public float speed_melee_mps;
            public float speed_silent_walk_mps;
            public float speed_crouch_mps;
            public float footstep_radius_m;
            public float footstep_radius_metal_bridge_m;
            public float spike_blast_radius_m;
            public float crouch_solid_max_m;
            public float full_blocker_floor_m;
            public float soffit_hard_floor_m;
        }

        [Serializable]
        public class BoxItemDto
        {
            public string id;
            public string era;
            public string fbx_slot;
            public Vec3Dto center;
            public Vec3Dto size;
            public float yaw_deg;
            public float min_x, max_x, min_y, max_y, min_z, max_z;

            // Optional zone fields
            public string display_name;
            public int priority;
            public float elevation_m;
            public string surface_type;
            public float footstep_radius_m;
            public ColorDto accent_color;

            // Optional cover / building / soffit / barrier / destructible fields
            public bool has_camera_collision_proxy;
            public float clear_soffit_m;
            public string cover_tier;
            public string penetration;
            public float open_spindle_top_m;
            public bool is_solid_unroofed;
            public string team;
            public float width_m;
            public float pullback_from_bridge_m;
            public float max_hp;
            public float intact_penetration_mult;
            public float shatter_audio_radius_m;
            public string material_kind;
        }

        [Serializable]
        public class StairDto
        {
            public string id;
            public string era;
            public string fbx_slot;
            public Vec3Dto start;
            public Vec3Dto end;
            public float width_m;
            public float rise_m;
            public float run_m;
            public float slope_deg;
            public bool ramp_proxy_collider;
        }

        [Serializable]
        public class PlantPocketDto
        {
            public string kind;
            public Vec3Dto position;
            public float radius_m;
            public string note;
        }

        [Serializable]
        public class SpikeSiteDto
        {
            public string site_id;
            public string display_name;
            public string era;
            public Vec3Dto center;
            public Vec3Dto size;
            public float elevation_m;
            public PlantPocketDto[] plant_pockets;
        }

        [Serializable]
        public class SpawnDto
        {
            public string id;
            public string team;
            public Vec3Dto position;
            public float yaw_deg;
        }

        [Serializable]
        public class PropAnchorDto
        {
            public string id;
            public string era;
            public string fbx_slot;
            public Vec3Dto position;
            public float yaw_deg;
        }

        [Serializable]
        public class RouteDto
        {
            public string id;
            public string description;
            public string mode;
            public float speed_mps;
            public float target_distance_m;
            public float target_time_s;
            public float tolerance_s;
            public Vec3Dto[] waypoints;
        }

        [Serializable]
        public class BranchLayoutSpecV2
        {
            public string schema_version;
            public string map_id;
            public string mode;
            public int moba_entities;
            public MetricsDto metrics;
            public BoxItemDto[] zones;
            public BoxItemDto[] floors;
            public StairDto[] stairs;
            public BoxItemDto[] buildings;
            public BoxItemDto[] soffits;
            public BoxItemDto[] covers;
            public BoxItemDto[] vehicles_and_landmarks;
            public BoxItemDto[] buy_barriers;
            public BoxItemDto[] destructibles;
            public SpikeSiteDto[] spike_sites;
            public SpawnDto[] spawns;
            public PropAnchorDto[] prop_anchors;
            public RouteDto[] verification_routes;
        }

        // =====================================================================
        // PUBLIC MENU & CLI ENTRY POINTS
        // =====================================================================

        [MenuItem("BRANCH/V2/Build & Verify Gate 1 Greybox")]
        public static void BuildAndVerifyGate1()
        {
            BuildGreyboxScene();
            bool passed = VerifyGate1SceneAndMechanics();
            if (!passed)
                Debug.LogError("[BuildBranchV2Greybox] Gate-1 verification FAILED! Check console and report.");
            else
                Debug.Log("[BuildBranchV2Greybox] GATE1_VERIFY: PASS (100% canonical V2 locks verified!)");
        }

        [MenuItem("BRANCH/V2/Build Gate 1 Greybox Scene Only")]
        public static void BuildGreyboxScene()
        {
            if (!File.Exists(SpecJsonPath))
            {
                Debug.LogError($"[BuildBranchV2Greybox] Missing spec JSON at {SpecJsonPath}");
                return;
            }

            string json = File.ReadAllText(SpecJsonPath, Encoding.UTF8);
            BranchLayoutSpecV2 spec = JsonUtility.FromJson<BranchLayoutSpecV2>(json);
            if (spec == null || spec.metrics == null)
            {
                Debug.LogError("[BuildBranchV2Greybox] Failed to parse branch_layout_spec_v2.json");
                return;
            }

            EnsureRequiredLayers();
            int camColLayer = LayerMask.NameToLayer("CameraCollision");
            int playerLayer = LayerMask.NameToLayer("Player");

            Dictionary<string, Material> mats = EnsureGreyboxMaterials();

            // Create clean scene (purges all legacy 172x208m MOBA entities completely)
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            SetupManilaDuskLighting();

            GameObject worldRoot = new GameObject("BRANCH_V2_World");
            Transform floorsParent = CreateGroup("Geo_Floors", worldRoot.transform);
            Transform stairsParent = CreateGroup("Geo_Stairs", worldRoot.transform);
            Transform buildingsParent = CreateGroup("Geo_Buildings", worldRoot.transform);
            Transform camProxiesParent = CreateGroup("Geo_CameraCollisionProxies", worldRoot.transform);
            Transform soffitsParent = CreateGroup("Geo_Soffits", worldRoot.transform);
            Transform coversParent = CreateGroup("Geo_Covers", worldRoot.transform);
            Transform vehiclesParent = CreateGroup("Geo_VehiclesAndLandmarks", worldRoot.transform);
            Transform barriersParent = CreateGroup("BuyBarriers", worldRoot.transform);
            Transform shuttersParent = CreateGroup("DestructibleShutters", worldRoot.transform);
            Transform sitesParent = CreateGroup("SpikeSites", worldRoot.transform);
            Transform zonesParent = CreateGroup("ZoneCallouts", worldRoot.transform);
            Transform spawnsParent = CreateGroup("Spawns", worldRoot.transform);
            Transform anchorsParent = CreateGroup("PropAnchors_V2", worldRoot.transform);

            // 1. Walkable Floors
            if (spec.floors != null)
            {
                foreach (BoxItemDto f in spec.floors)
                {
                    Material mat = f.id.Contains("Footbridge") ? mats["SteelHeaven"]
                                 : (f.max_y >= 3.5f ? mats["HeavenDeck"]
                                 : (f.max_y < -0.5f ? mats["UnderpassTile"]
                                 : (f.max_y > 0.2f ? mats["SiteFloor"]
                                 : (f.era == "Colonial1896" ? mats["Floor1896"] : mats["Floor2026"]))));
                    CreateBox(f.id, floorsParent, f.center.ToVector3(), f.size.ToVector3(), f.yaw_deg, mat, 0, isStatic: true, addCollider: true);
                }
            }

            // 2. Smooth Ramp-Proxy Stairs
            if (spec.stairs != null)
            {
                foreach (StairDto st in spec.stairs)
                    CreateSmoothStairRamp(st, stairsParent, mats["StairRamp"], camColLayer);
            }

            // 3. Perimeter & Interior Buildings + Smooth CameraCollision Proxies
            if (spec.buildings != null)
            {
                foreach (BoxItemDto b in spec.buildings)
                {
                    Material mat = b.era == "Colonial1896" ? mats["Wall1896"]
                                 : (b.era == "ModernLrt2026" ? mats["Wall2026"] : mats["WallMid"]);
                    CreateBox(b.id, buildingsParent, b.center.ToVector3(), b.size.ToVector3(), b.yaw_deg, mat, 0, isStatic: true, addCollider: true);

                    if (b.has_camera_collision_proxy && camColLayer >= 0)
                    {
                        var proxy = new GameObject(b.id + "_CamProxy");
                        proxy.transform.SetParent(camProxiesParent, false);
                        proxy.transform.position = b.center.ToVector3();
                        proxy.transform.rotation = Quaternion.Euler(0f, b.yaw_deg, 0f);
                        proxy.layer = camColLayer;
                        var bc = proxy.AddComponent<BoxCollider>();
                        bc.size = b.size.ToVector3();
                    }
                }
            }

            // 4. Overhead Soffits, Bridges, Portal Hoods & LRT-1 Viaduct
            if (spec.soffits != null)
            {
                foreach (BoxItemDto s in spec.soffits)
                {
                    Material mat = s.id.Contains("LRT1") ? mats["ViaductConcrete"]
                                 : (s.id.Contains("Underpass") ? mats["UnderpassFascia"]
                                 : (s.era == "Colonial1896" ? mats["Wall1896"] : mats["SteelHeaven"]));
                    CreateBox(s.id, soffitsParent, s.center.ToVector3(), s.size.ToVector3(), s.yaw_deg, mat, 0, isStatic: true, addCollider: true);
                }
            }

            // 5. Tactical Cover & Parapets (<= 0.85m solid + open bullet-permeable rail bars 0.85..1.05m; >= 2.45m full blockers)
            if (spec.covers != null)
            {
                foreach (BoxItemDto c in spec.covers)
                {
                    Material mat = c.cover_tier == "tier_1_crouch" ? mats["CoverCrouch"]
                                 : (c.penetration == "tier_2_medium_wallbang" ? mats["CoverWallbang"] : mats["CoverFullBlocker"]);
                    GameObject go = CreateBox(c.id, coversParent, c.center.ToVector3(), c.size.ToVector3(), c.yaw_deg, mat, 0, isStatic: true, addCollider: true);

                    // Add non-blocking visual top rail bar (0.85..1.05m) so players visually see balustrade spindles while bullets clear freely!
                    if (c.open_spindle_top_m > 0.90f)
                    {
                        float railY = c.min_y + c.open_spindle_top_m - 0.03f;
                        Vector3 railCenter = new Vector3(c.center.x, railY, c.center.z);
                        Vector3 railSize = new Vector3(c.size.x, 0.05f, c.size.z);
                        CreateBox(c.id + "_OpenTopRail", go.transform, railCenter, railSize, c.yaw_deg, mats["OpenRail"], 0, isStatic: true, addCollider: false);
                    }
                }
            }

            // 6. Hero Vehicles & Flagship Landmarks
            if (spec.vehicles_and_landmarks != null)
            {
                foreach (BoxItemDto vl in spec.vehicles_and_landmarks)
                {
                    if (vl.cover_tier == "vista_only")
                    {
                        var anchor = new GameObject(vl.id);
                        anchor.transform.SetParent(anchorsParent, false);
                        anchor.transform.position = vl.center.ToVector3();
                        continue;
                    }

                    bool isVehicle = vl.id.StartsWith("HeroVehicle_", StringComparison.OrdinalIgnoreCase);
                    Material mat = vl.id.Contains("Jeepney") ? mats["VehicleJeepney"]
                                 : (vl.id.Contains("Tranvia") ? mats["VehicleTranvia"] : mats["LandmarkChurch"]);
                    CreateBox(vl.id, vehiclesParent, vl.center.ToVector3(), vl.size.ToVector3(), vl.yaw_deg, mat, 0, isStatic: true, addCollider: isVehicle || vl.cover_tier == "landmark_backdrop");
                }
            }

            // 7. Physical Buy Barriers (3 Green ATK + 6 Red DEF)
            var atkBarriers = new List<GameObject>(3);
            var defBarriers = new List<GameObject>(6);
            if (spec.buy_barriers != null)
            {
                foreach (BoxItemDto bb in spec.buy_barriers)
                {
                    bool isAtk = string.Equals(bb.team, "Attacker", StringComparison.OrdinalIgnoreCase);
                    Material mat = isAtk ? mats["BarrierGreen"] : mats["BarrierRed"];
                    GameObject go = CreateBox(bb.id, barriersParent, bb.center.ToVector3(), bb.size.ToVector3(), bb.yaw_deg, mat, 0, isStatic: false, addCollider: true);
                    var mr = go.GetComponent<MeshRenderer>();
                    if (mr != null) mr.shadowCastingMode = ShadowCastingMode.Off;
                    var rsuv = go.AddComponent<RendererUserValueAuthoring>();
                    rsuv.SetBuyBarrierTeam(!isAtk);

                    if (isAtk) atkBarriers.Add(go);
                    else defBarriers.Add(go);
                }
            }

            // 8. 3 Yellow-Dashed Destructible Shutters (400 HP, 55% intact pen, 55m shatter cue)
            if (spec.destructibles != null)
            {
                foreach (BoxItemDto ds in spec.destructibles)
                {
                    GameObject go = CreateBox(ds.id, shuttersParent, ds.center.ToVector3(), ds.size.ToVector3(), ds.yaw_deg, mats["ShutterDestructible"], 0, isStatic: false, addCollider: true);
                    var rsuv = go.AddComponent<RendererUserValueAuthoring>();
                    var shutter = go.AddComponent<BranchDestructibleShutter>();
                    shutter.shutterId = ds.id;
                    shutter.materialKind = ds.material_kind;
                    shutter.maxHealth = ds.max_hp > 0f ? ds.max_hp : 400f;
                    shutter.intactPenetrationMultiplier = ds.intact_penetration_mult > 0f ? ds.intact_penetration_mult : 0.55f;
                    shutter.shatterAudioRadius = ds.shatter_audio_radius_m > 0f ? ds.shatter_audio_radius_m : 55f;
                    shutter.shutterRenderer = go.GetComponent<MeshRenderer>();
                    shutter.blockingCollider = go.GetComponent<Collider>();
                    shutter.rsuvAuthoring = rsuv;
                }
            }

            // 9. Spike Sites A & B + Safe / Default / Open Pocket Markers
            var siteBoundsList = new List<BranchSiteZoneBounds>();
            if (spec.spike_sites != null)
            {
                foreach (SpikeSiteDto st in spec.spike_sites)
                {
                    Vector3 floorMarkerCenter = new Vector3(st.center.x, st.elevation_m + 0.015f, st.center.z);
                    Vector3 floorMarkerSize = new Vector3(st.size.x, 0.02f, st.size.z);
                    GameObject pad = CreateBox($"SpikeSite_{st.site_id}_Bounds", sitesParent, floorMarkerCenter, floorMarkerSize, 0f, mats["SitePaint"], 0, isStatic: true, addCollider: false);
                    var padMr = pad.GetComponent<MeshRenderer>();
                    if (padMr != null) padMr.shadowCastingMode = ShadowCastingMode.Off;

                    Vector3 safePos = st.center.ToVector3();
                    Vector3 defPos = st.center.ToVector3();
                    Vector3 openPos = st.center.ToVector3();

                    if (st.plant_pockets != null)
                    {
                        foreach (PlantPocketDto p in st.plant_pockets)
                        {
                            Vector3 pp = p.position.ToVector3();
                            if (p.kind == "Safe") safePos = pp;
                            else if (p.kind == "Default") defPos = pp;
                            else if (p.kind == "Open") openPos = pp;

                            GameObject disc = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                            disc.name = $"Site_{st.site_id}_Pocket_{p.kind}";
                            disc.transform.SetParent(sitesParent, false);
                            disc.transform.position = new Vector3(pp.x, pp.y + 0.03f, pp.z);
                            disc.transform.localScale = new Vector3(p.radius_m * 1.1f, 0.015f, p.radius_m * 1.1f);
                            UnityEngine.Object.DestroyImmediate(disc.GetComponent<Collider>());
                            var dMr = disc.GetComponent<MeshRenderer>();
                            if (dMr != null)
                            {
                                dMr.sharedMaterial = mats["PocketMarker"];
                                dMr.shadowCastingMode = ShadowCastingMode.Off;
                            }
                        }
                    }

                    siteBoundsList.Add(new BranchSiteZoneBounds
                    {
                        siteId = st.site_id,
                        displayName = st.display_name,
                        center = new Vector3(st.center.x, st.elevation_m + st.size.y * 0.5f, st.center.z),
                        size = st.size.ToVector3(),
                        safePocketPos = safePos,
                        defaultPocketPos = defPos,
                        openPocketPos = openPos
                    });
                }
            }

            // 10. All 20 Zone Callout Volumes
            if (spec.zones != null)
            {
                foreach (BoxItemDto z in spec.zones)
                {
                    var zGo = new GameObject("Zone_" + z.id);
                    zGo.transform.SetParent(zonesParent, false);
                    zGo.transform.position = z.center.ToVector3();
                    int ignoreRay = LayerMask.NameToLayer("Ignore Raycast");
                    if (ignoreRay >= 0) zGo.layer = ignoreRay;

                    var bc = zGo.AddComponent<BoxCollider>();
                    bc.isTrigger = true;
                    bc.size = z.size.ToVector3();

                    var callout = zGo.AddComponent<BranchZoneCallout>();
                    callout.zoneId = z.id;
                    callout.zoneDisplayName = string.IsNullOrEmpty(z.display_name) ? z.id : z.display_name;
                    if (BranchZoneCallout.TryParseZoneId(z.id, out BranchZoneId parsedId))
                        callout.zoneEnum = parsedId;
                    callout.era = ParseEra(z.era, z.id);
                    callout.priority = z.priority;
                    callout.footstepRadiusMeters = z.footstep_radius_m > 1f ? z.footstep_radius_m : 24.0f;
                    if (z.accent_color != null)
                        callout.zoneAccentColor = z.accent_color.ToColor();
                }
            }

            // 11. 5v5 Team Spawns
            var atkSpawnTransforms = new List<Transform>(5);
            var defSpawnTransforms = new List<Transform>(5);
            if (spec.spawns != null)
            {
                foreach (SpawnDto sp in spec.spawns)
                {
                    var spGo = new GameObject(sp.id);
                    spGo.transform.SetParent(spawnsParent, false);
                    spGo.transform.position = sp.position.ToVector3();
                    spGo.transform.rotation = Quaternion.Euler(0f, sp.yaw_deg, 0f);
                    if (string.Equals(sp.team, "Attacker", StringComparison.OrdinalIgnoreCase))
                        atkSpawnTransforms.Add(spGo.transform);
                    else
                        defSpawnTransforms.Add(spGo.transform);
                }
            }

            // 12. 1:1 Prop & Landmark Swap Anchors for V2 World Assembly
            if (spec.prop_anchors != null)
            {
                foreach (PropAnchorDto pa in spec.prop_anchors)
                {
                    var paGo = new GameObject($"{pa.id}__{pa.fbx_slot}");
                    paGo.transform.SetParent(anchorsParent, false);
                    paGo.transform.position = pa.position.ToVector3();
                    paGo.transform.rotation = Quaternion.Euler(0f, pa.yaw_deg, 0f);
                }
            }

            // 13. Cameras, Player Hero Rig & Core Plant/Defuse Game Systems
            BuildCameraPlayerAndSystems(
                atkSpawnTransforms,
                defSpawnTransforms,
                atkBarriers,
                defBarriers,
                siteBoundsList.ToArray(),
                playerLayer);

            Directory.CreateDirectory(Path.GetDirectoryName(TargetScenePath) ?? "Assets/_Project/Maps/BRANCH/Scenes");
            EditorSceneManager.SaveScene(scene, TargetScenePath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            Debug.Log($"[BuildBranchV2Greybox] Built and saved V2 Gate-1 Greybox scene -> {TargetScenePath}");
        }

        [MenuItem("BRANCH/V2/Verify Gate 1 Scene & TPS Mechanics")]
        public static bool VerifyGate1SceneAndMechanics()
        {
            var issues = new List<string>();
            var checks = new List<string>();

            // 1. Verify spec JSON loads
            if (!File.Exists(SpecJsonPath))
            {
                issues.Add($"Missing spec JSON: {SpecJsonPath}");
                WriteVerificationReport(false, checks, issues);
                return false;
            }

            BranchLayoutSpecV2 spec = JsonUtility.FromJson<BranchLayoutSpecV2>(File.ReadAllText(SpecJsonPath, Encoding.UTF8));

            // 2. Zero MOBA purge audit across open scene
            GameObject[] allObjects = UnityEngine.Object.FindObjectsByType<GameObject>();
            string[] bannedTokens = { "zipline", "jumppad", "climbrope", "teleporter", "patron", "midboss", "veil", "walker", "shrine", "jukecloset" };
            int mobaViolations = 0;
            foreach (GameObject go in allObjects)
            {
                string lower = go.name.ToLowerInvariant();
                for (int i = 0; i < bannedTokens.Length; i++)
                {
                    if (lower.Contains(bannedTokens[i]))
                    {
                        mobaViolations++;
                        issues.Add($"MOBA object still present in scene: {go.name}");
                    }
                }
            }
            checks.Add($"MOBA_Purge_Violations={mobaViolations}");

            // 3. Verify Zones, Barriers, Shutters, Spike Sites
            BranchZoneCallout[] zones = UnityEngine.Object.FindObjectsByType<BranchZoneCallout>();
            if (zones.Length < 20)
                issues.Add($"Expected 20 BranchZoneCallout zones, found {zones.Length}");
            checks.Add($"ZoneCallouts={zones.Length}");

            BranchDestructibleShutter[] shutters = UnityEngine.Object.FindObjectsByType<BranchDestructibleShutter>();
            if (shutters.Length != 3)
                issues.Add($"Expected 3 destructible shutters, found {shutters.Length}");
            foreach (BranchDestructibleShutter sh in shutters)
            {
                if (!Mathf.Approximately(sh.maxHealth, 400f) || !Mathf.Approximately(sh.shatterAudioRadius, 55f))
                    issues.Add($"Shutter {sh.shutterId} mismatch (HP={sh.maxHealth}, Audio={sh.shatterAudioRadius})");
            }
            checks.Add($"DestructibleShutters={shutters.Length}");

            BranchRoundManager rm = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
            if (rm == null)
            {
                issues.Add("Missing BranchRoundManager in scene!");
            }
            else
            {
                if (rm.attackerBuyBarriers.Count != 3 || rm.defenderBuyBarriers.Count != 6)
                    issues.Add($"Expected 3 Green + 6 Red buy barriers, got {rm.attackerBuyBarriers.Count} + {rm.defenderBuyBarriers.Count}");
                checks.Add($"BuyBarriers={rm.attackerBuyBarriers.Count}G/{rm.defenderBuyBarriers.Count}R");
            }

            BranchSpikeController spike = UnityEngine.Object.FindAnyObjectByType<BranchSpikeController>();
            if (spike == null || spike.siteZones == null || spike.siteZones.Length != 2)
                issues.Add("Missing BranchSpikeController or Site A/B bounds!");
            else
                checks.Add($"SpikeSites={spike.siteZones.Length} (Plant={spike.plantDuration}s, Defuse={spike.defuseDuration}s, Blast={spike.blastRadius}m)");

            // 4. Verify DeadlockCameraRig P0-3 Anti-Wallhack & Anti-Peek Math
            DeadlockCameraRig camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
            if (camRig == null || camRig.thirdPersonFollow == null)
            {
                issues.Add("Missing DeadlockCameraRig or CinemachineThirdPersonFollow!");
            }
            else
            {
                if (!camRig.thirdPersonFollow.AvoidObstacles.Enabled)
                    issues.Add("FATAL P0-3: AvoidObstacles.Enabled is FALSE!");
                if (Mathf.Abs(camRig.thirdPersonFollow.AvoidObstacles.CameraRadius - 0.20f) > 0.01f)
                    issues.Add($"CameraRadius expected 0.20m, got {camRig.thirdPersonFollow.AvoidObstacles.CameraRadius:F2}m");
                if (Mathf.Abs(camRig.thirdPersonFollow.ShoulderOffset.y) > 0.005f || Mathf.Abs(camRig.thirdPersonFollow.VerticalArmLength - camRig.shoulderYStanding) > 0.01f)
                    issues.Add($"Cinemachine VerticalArmLength mismatch: ShoulderOffset.y={camRig.thirdPersonFollow.ShoulderOffset.y:F3}, VerticalArmLength={camRig.thirdPersonFollow.VerticalArmLength:F3}");

                float maxStandingY = 0f;
                for (float p = camRig.minPitch; p <= camRig.maxPitch; p += 2.0f)
                {
                    float y = camRig.EvaluateStandingCameraHeightAtPitch(p, 0f);
                    if (y > maxStandingY) maxStandingY = y;
                }
                if (maxStandingY > 2.135f)
                    issues.Add($"FATAL P0-3: Standing y_cam peaked at {maxStandingY:F3}m > 2.13m anti-peek ceiling!");
                checks.Add($"Camera_AvoidObstacles={camRig.thirdPersonFollow.AvoidObstacles.Enabled}, MaxStandingCamY={maxStandingY:F3}m (<=2.13m), FOV={camRig.hipFieldOfView}->{camRig.adsFieldOfView}");
            }

            // 5. Verify DeadlockHeroController P0-5 Speeds & Vault Lock
            DeadlockHeroController hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
            if (hero == null)
            {
                issues.Add("Missing DeadlockHeroController!");
            }
            else
            {
                if (Mathf.Abs(hero.rifleRunSpeed - 5.2f) > 0.01f ||
                    Mathf.Abs(hero.meleeRunSpeed - 6.4f) > 0.01f ||
                    Mathf.Abs(hero.silentWalkSpeed - 3.0f) > 0.01f ||
                    Mathf.Abs(hero.crouchSpeed - 2.4f) > 0.01f ||
                    hero.lowVaultMaxHeight > 1.105f)
                {
                    issues.Add($"Hero locomotion speed/vault lock violation: {hero.rifleRunSpeed}/{hero.meleeRunSpeed}/{hero.silentWalkSpeed}/{hero.crouchSpeed}, vaultMax={hero.lowVaultMaxHeight}");
                }
                checks.Add($"HeroSpeeds={hero.rifleRunSpeed}/{hero.meleeRunSpeed}/{hero.silentWalkSpeed}/{hero.crouchSpeed} m/s, VaultMax={hero.lowVaultMaxHeight}m");
            }

            // 6. Cover Height & Route Timing Verification from Spec
            int forbiddenWalls = 0;
            if (spec.covers != null)
            {
                foreach (BoxItemDto c in spec.covers)
                {
                    if (c.is_solid_unroofed && c.size.y >= 1.35f && c.size.y <= 2.25f)
                    {
                        forbiddenWalls++;
                        issues.Add($"Forbidden 1.35-2.25m cover: {c.id} ({c.size.y:F2}m)");
                    }
                    if (c.cover_tier == "tier_1_crouch" && c.size.y > 0.855f)
                        issues.Add($"Crouch cover/parapet > 0.85m: {c.id} ({c.size.y:F2}m)");
                    if (c.cover_tier == "tier_3_full_blocker" && c.size.y < 2.35f)
                        issues.Add($"Full blocker < 2.35m: {c.id} ({c.size.y:F2}m)");
                }
            }
            checks.Add($"Forbidden_1p35_2p25_Walls={forbiddenWalls}");

            if (spec.soffits != null)
            {
                foreach (BoxItemDto sf in spec.soffits)
                {
                    if (sf.clear_soffit_m < 3.40f)
                        issues.Add($"Soffit below 3.40m: {sf.id} ({sf.clear_soffit_m:F2}m)");
                }
            }

            if (spec.verification_routes != null)
            {
                foreach (RouteDto r in spec.verification_routes)
                {
                    float dist = 0f;
                    for (int i = 0; i < r.waypoints.Length - 1; i++)
                    {
                        Vector3 a = r.waypoints[i].ToVector3();
                        Vector3 b = r.waypoints[i + 1].ToVector3();
                        dist += Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));
                    }
                    float t = dist / Mathf.Max(0.1f, r.speed_mps);
                    if (Mathf.Abs(t - r.target_time_s) > r.tolerance_s)
                        issues.Add($"Route {r.id}: {t:F2}s outside {r.target_time_s:F1} +/- {r.tolerance_s:F2}s");
                    checks.Add($"Route_{r.id}={dist:F1}m/{t:F2}s");
                }
            }

            bool passed = issues.Count == 0;
            WriteVerificationReport(passed, checks, issues);
            return passed;
        }

        // =====================================================================
        // INTERNAL SCENE CONSTRUCTION HELPERS
        // =====================================================================

        private static void BuildCameraPlayerAndSystems(
            List<Transform> atkSpawns,
            List<Transform> defSpawns,
            List<GameObject> atkBarriers,
            List<GameObject> defBarriers,
            BranchSiteZoneBounds[] siteZones,
            int playerLayer)
        {
            // Main Camera + CinemachineBrain
            var mainCamGo = new GameObject("Main Camera");
            mainCamGo.tag = "MainCamera";
            var cam = mainCamGo.AddComponent<Camera>();
            cam.fieldOfView = 56.0f;
            cam.nearClipPlane = 0.18f;
            cam.farClipPlane = 350.0f;
            mainCamGo.AddComponent<AudioListener>();
            mainCamGo.AddComponent<UniversalAdditionalCameraData>();
            mainCamGo.AddComponent<CinemachineBrain>();

            // Virtual CinemachineCamera + ThirdPersonFollow
            var cmGo = new GameObject("CM_DeadlockTPS");
            var cmCam = cmGo.AddComponent<CinemachineCamera>();
            var tpf = cmGo.AddComponent<CinemachineThirdPersonFollow>();

            // Player Hero Root at Spawn_ATK_0
            Vector3 spawnPos = atkSpawns.Count > 0 ? atkSpawns[0].position : new Vector3(0f, 0.05f, -32f);
            Quaternion spawnRot = atkSpawns.Count > 0 ? atkSpawns[0].rotation : Quaternion.identity;

            var playerGo = new GameObject("Player_Hero_V2");
            playerGo.tag = "Player";
            if (playerLayer >= 0) playerGo.layer = playerLayer;
            playerGo.transform.SetPositionAndRotation(spawnPos + Vector3.up * 0.02f, spawnRot);

            var cc = playerGo.AddComponent<CharacterController>();
            cc.height = 1.30f;
            cc.radius = 0.30f;
            cc.center = new Vector3(0f, 0.65f, 0f);
            cc.stepOffset = 0.32f;
            cc.slopeLimit = 46f;
            cc.skinWidth = 0.03f;
            cc.minMoveDistance = 0f;

            var camRig = playerGo.AddComponent<DeadlockCameraRig>();
            camRig.cinemachineCamera = cmCam;
            camRig.thirdPersonFollow = tpf;

            var hero = playerGo.AddComponent<DeadlockHeroController>();
            hero.cameraRig = camRig;

            // Populate VisualRoot with C06_Paeng, C08_Karding, C12_Domeng, C02_Jumong (or fallback 1.30m capsule if missing)
            var visualRoot = new GameObject("VisualRoot");
            visualRoot.transform.SetParent(playerGo.transform, false);
            hero.visualRoot = visualRoot.transform;

            var heroInstances = new List<GameObject>(4);
            for (int i = 0; i < HeroModelPaths.Length; i++)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(HeroModelPaths[i]);
                if (prefab != null)
                {
                    GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, visualRoot.transform);
                    inst.name = Path.GetFileNameWithoutExtension(HeroModelPaths[i]);
                    inst.transform.localPosition = Vector3.zero;
                    inst.transform.localRotation = Quaternion.identity;
                    SetLayerRecursive(inst, playerLayer >= 0 ? playerLayer : 0);

                    var rsuv = inst.GetComponent<RendererUserValueAuthoring>();
                    if (rsuv == null)
                        rsuv = inst.AddComponent<RendererUserValueAuthoring>();
                    rsuv.SetHeroState(HeroTeamRimPreset.LocalWarm);

                    var anim = inst.GetComponentInChildren<Animator>();
                    if (anim != null)
                    {
                        var aoc = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(HeroOverridePaths[i]);
                        if (aoc != null)
                            anim.runtimeAnimatorController = aoc;
                    }

                    inst.SetActive(i == 0);
                    heroInstances.Add(inst);
                }
            }

            if (heroInstances.Count == 0)
            {
                GameObject fallback = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                fallback.name = "HeroProxy_1p30m";
                fallback.transform.SetParent(visualRoot.transform, false);
                fallback.transform.localPosition = new Vector3(0f, 0.65f, 0f);
                fallback.transform.localScale = new Vector3(0.60f, 0.65f, 0.60f);
                UnityEngine.Object.DestroyImmediate(fallback.GetComponent<Collider>());
                fallback.AddComponent<RendererUserValueAuthoring>().SetHeroState(HeroTeamRimPreset.LocalWarm);
                heroInstances.Add(fallback);
            }

            hero.heroVisualInstances = heroInstances.ToArray();
            camRig.heroRsuvAuthoring = heroInstances[0].GetComponentInChildren<RendererUserValueAuthoring>();
            camRig.ConfigureCinemachine();

            var weapon = playerGo.AddComponent<BranchWeaponConvergence>();
            weapon.heroController = hero;
            weapon.cameraRig = camRig;

            var flashEval = playerGo.AddComponent<BranchFlashEvaluator>();
            flashEval.heroController = hero;
            flashEval.cameraRig = camRig;

            var touchRouter = playerGo.AddComponent<BranchTouchInputRouter>();
            touchRouter.cameraRig = camRig;
            touchRouter.heroController = hero;
            touchRouter.weaponConvergence = weapon;
            touchRouter.flashEvaluator = flashEval;

            // Core Game Systems Root
            var sysGo = new GameObject("Branch_GameSystems");
            sysGo.AddComponent<BranchSceneBootstrap>();

            var spike = sysGo.AddComponent<BranchSpikeController>();
            spike.siteZones = siteZones;
            spike.heroController = hero;

            var roundMgr = sysGo.AddComponent<BranchRoundManager>();
            roundMgr.attackerBuyBarriers = atkBarriers;
            roundMgr.defenderBuyBarriers = defBarriers;
            roundMgr.attackerSpawns = atkSpawns.ToArray();
            roundMgr.defenderSpawns = defSpawns.ToArray();
            roundMgr.spikeController = spike;
            roundMgr.localHero = hero;
            roundMgr.localWeapon = weapon;
            spike.roundManager = roundMgr;
            touchRouter.spikeController = spike;

            sysGo.AddComponent<BranchMobileHudOverlay>();
        }

        private static void SetupManilaDuskLighting()
        {
            var sunGo = new GameObject("Sun_ManilaDusk");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1.00f, 0.725f, 0.478f); // #FFB97A golden Manila Bay key
            sun.intensity = 2.4f;
            sun.shadows = LightShadows.Soft;
            sunGo.transform.rotation = Quaternion.Euler(25.0f, -130.0f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.45f, 0.49f, 0.68f);
            RenderSettings.ambientEquatorColor = new Color(0.56f, 0.50f, 0.52f);
            RenderSettings.ambientGroundColor = new Color(0.34f, 0.36f, 0.48f);
        }

        private static void CreateSmoothStairRamp(StairDto st, Transform parent, Material mat, int camColLayer)
        {
            Vector3 p0 = st.start.ToVector3();
            Vector3 p1 = st.end.ToVector3();
            Vector3 delta = p1 - p0;
            float horizRun = new Vector2(delta.x, delta.z).magnitude;
            float rise = delta.y;
            float slopeLen = Mathf.Sqrt(horizRun * horizRun + rise * rise);
            float pitchDeg = -Mathf.Atan2(rise, horizRun) * Mathf.Rad2Deg;
            float yawDeg = Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg;

            Vector3 mid = 0.5f * (p0 + p1);
            const float thickness = 0.28f;
            Quaternion rot = Quaternion.Euler(pitchDeg, yawDeg, 0f);
            Vector3 normalDown = rot * Vector3.down;

            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = st.id;
            go.transform.SetParent(parent, false);
            go.transform.position = mid + normalDown * (thickness * 0.5f);
            go.transform.rotation = rot;
            go.transform.localScale = new Vector3(st.width_m, thickness, slopeLen + 0.12f);
            go.isStatic = true;

            var mr = go.GetComponent<MeshRenderer>();
            if (mr != null && mat != null)
                mr.sharedMaterial = mat;

            // Smooth camera collision copy on ramp
            if (st.ramp_proxy_collider && camColLayer >= 0)
            {
                var proxy = new GameObject(st.id + "_RampProxy");
                proxy.transform.SetParent(go.transform, false);
                proxy.layer = camColLayer;
                proxy.AddComponent<BoxCollider>();
            }
        }

        private static GameObject CreateBox(
            string name, Transform parent, Vector3 center, Vector3 size, float yawDeg,
            Material mat, int layer, bool isStatic, bool addCollider)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.position = center;
            go.transform.rotation = Quaternion.Euler(0f, yawDeg, 0f);
            go.transform.localScale = size;
            go.layer = layer;
            go.isStatic = isStatic;

            if (!addCollider)
            {
                Collider col = go.GetComponent<Collider>();
                if (col != null)
                    UnityEngine.Object.DestroyImmediate(col);
            }

            var mr = go.GetComponent<MeshRenderer>();
            if (mr != null && mat != null)
                mr.sharedMaterial = mat;

            return go;
        }

        private static Transform CreateGroup(string name, Transform parent)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        private static void EnsureRequiredLayers()
        {
            UnityEngine.Object tagAsset = AssetDatabase.LoadMainAssetAtPath("ProjectSettings/TagManager.asset");
            if (tagAsset == null)
                return;

            var so = new SerializedObject(tagAsset);
            SerializedProperty layersProp = so.FindProperty("layers");
            if (layersProp == null || !layersProp.isArray)
                return;

            EnsureLayerAt(layersProp, 11, "CameraCollision");
            EnsureLayerAt(layersProp, 12, "Player");
            EnsureLayerAt(layersProp, 13, "EnemyHitbox");
            EnsureLayerAt(layersProp, 14, "TacticalSmoke");

            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        private static void EnsureLayerAt(SerializedProperty layersProp, int preferredSlot, string layerName)
        {
            for (int i = 0; i < layersProp.arraySize; i++)
            {
                if (layersProp.GetArrayElementAtIndex(i).stringValue == layerName)
                    return;
            }

            if (preferredSlot < layersProp.arraySize && string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(preferredSlot).stringValue))
            {
                layersProp.GetArrayElementAtIndex(preferredSlot).stringValue = layerName;
                return;
            }

            for (int i = 8; i < layersProp.arraySize; i++)
            {
                if (string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(i).stringValue))
                {
                    layersProp.GetArrayElementAtIndex(i).stringValue = layerName;
                    return;
                }
            }
        }

        private static Dictionary<string, Material> EnsureGreyboxMaterials()
        {
            Directory.CreateDirectory(GreyboxMatFolder);
            Shader lit = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            Shader unlit = Shader.Find("Universal Render Pipeline/Unlit") ?? lit;
            Shader barrierShader = Shader.Find("BRANCH/VFX/BuyBarrier") ?? unlit;

            var map = new Dictionary<string, Material>
            {
                ["Floor1896"] = GetOrCreateMat("M_GB_Floor1896", lit, new Color(0.62f, 0.56f, 0.48f, 1f)),
                ["Floor2026"] = GetOrCreateMat("M_GB_Floor2026", lit, new Color(0.45f, 0.47f, 0.51f, 1f)),
                ["SiteFloor"] = GetOrCreateMat("M_GB_SiteFloor", lit, new Color(0.68f, 0.56f, 0.44f, 1f)),
                ["HeavenDeck"] = GetOrCreateMat("M_GB_HeavenDeck", lit, new Color(0.58f, 0.54f, 0.56f, 1f)),
                ["SteelHeaven"] = GetOrCreateMat("M_GB_SteelHeaven", lit, new Color(0.40f, 0.47f, 0.56f, 1f)),
                ["UnderpassTile"] = GetOrCreateMat("M_GB_UnderpassTile", lit, new Color(0.54f, 0.60f, 0.62f, 1f)),
                ["UnderpassFascia"] = GetOrCreateMat("M_GB_UnderpassFascia", lit, new Color(0.24f, 0.26f, 0.30f, 1f)),
                ["StairRamp"] = GetOrCreateMat("M_GB_StairRamp", lit, new Color(0.56f, 0.54f, 0.52f, 1f)),
                ["Wall1896"] = GetOrCreateMat("M_GB_Wall1896", lit, new Color(0.76f, 0.67f, 0.55f, 1f)),
                ["Wall2026"] = GetOrCreateMat("M_GB_Wall2026", lit, new Color(0.66f, 0.68f, 0.70f, 1f)),
                ["WallMid"] = GetOrCreateMat("M_GB_WallMid", lit, new Color(0.70f, 0.66f, 0.62f, 1f)),
                ["ViaductConcrete"] = GetOrCreateMat("M_GB_ViaductConcrete", lit, new Color(0.58f, 0.60f, 0.64f, 1f)),
                ["CoverCrouch"] = GetOrCreateMat("M_GB_CoverCrouch", lit, new Color(0.64f, 0.58f, 0.46f, 1f)),
                ["CoverWallbang"] = GetOrCreateMat("M_GB_CoverWallbang", lit, new Color(0.66f, 0.48f, 0.32f, 1f)),
                ["CoverFullBlocker"] = GetOrCreateMat("M_GB_CoverFullBlocker", lit, new Color(0.52f, 0.50f, 0.48f, 1f)),
                ["OpenRail"] = GetOrCreateMat("M_GB_OpenRail", lit, new Color(0.32f, 0.36f, 0.40f, 1f)),
                ["VehicleJeepney"] = GetOrCreateMat("M_GB_VehicleJeepney", lit, new Color(0.74f, 0.22f, 0.22f, 1f)),
                ["VehicleTranvia"] = GetOrCreateMat("M_GB_VehicleTranvia", lit, new Color(0.48f, 0.26f, 0.16f, 1f)),
                ["LandmarkChurch"] = GetOrCreateMat("M_GB_LandmarkChurch", lit, new Color(0.80f, 0.72f, 0.60f, 1f)),
                ["ShutterDestructible"] = GetOrCreateMat("M_GB_ShutterDestructible", lit, new Color(0.88f, 0.68f, 0.20f, 1f)),
                ["BarrierGreen"] = GetOrCreateMat("M_GB_BarrierGreen", barrierShader, new Color(0.18f, 0.88f, 0.66f, 0.38f), transparent: true),
                ["BarrierRed"] = GetOrCreateMat("M_GB_BarrierRed", barrierShader, new Color(0.95f, 0.26f, 0.26f, 0.38f), transparent: true),
                ["SitePaint"] = GetOrCreateMat("M_GB_SitePaint", unlit, new Color(0.86f, 0.56f, 0.26f, 0.35f), transparent: true),
                ["PocketMarker"] = GetOrCreateMat("M_GB_PocketMarker", unlit, new Color(0.96f, 0.82f, 0.30f, 0.72f), transparent: true)
            };

            AssetDatabase.SaveAssets();
            return map;
        }

        private static Material GetOrCreateMat(string name, Shader shader, Color color, bool transparent = false)
        {
            string path = $"{GreyboxMatFolder}/{name}.mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            else if (shader != null && mat.shader != shader)
            {
                mat.shader = shader;
            }

            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 0.18f);

            if (transparent && mat.HasProperty("_Surface"))
            {
                mat.SetFloat("_Surface", 1f);
                mat.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
                mat.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
                mat.SetInt("_ZWrite", 0);
                mat.renderQueue = (int)RenderQueue.Transparent;
            }

            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static BranchZoneEra ParseEra(string eraStr, string zoneId)
        {
            if (zoneId == "B_Underpass") return BranchZoneEra.Underpass2026;
            if (zoneId == "Attacker_Spawn" || zoneId == "Sangang_Daan") return BranchZoneEra.AttackerStaging;
            if (zoneId == "Defender_Spawn") return BranchZoneEra.DefenderSpine;
            if (Enum.TryParse(eraStr, true, out BranchZoneEra parsed))
                return parsed;
            return BranchZoneEra.TimeForkMid;
        }

        private static void SetLayerRecursive(GameObject go, int layer)
        {
            go.layer = layer;
            for (int i = 0; i < go.transform.childCount; i++)
                SetLayerRecursive(go.transform.GetChild(i).gameObject, layer);
        }

        private static void WriteVerificationReport(bool passed, List<string> checks, List<string> issues)
        {
            var sb = new StringBuilder(1024);
            sb.AppendLine("{");
            sb.AppendLine($"  \"gate1_passed\": {(passed ? "true" : "false")},");
            sb.AppendLine("  \"checks\": [");
            for (int i = 0; i < checks.Count; i++)
                sb.AppendLine($"    \"{EscapeJson(checks[i])}\"{(i < checks.Count - 1 ? "," : "")}");
            sb.AppendLine("  ],");
            sb.AppendLine("  \"issues\": [");
            for (int i = 0; i < issues.Count; i++)
                sb.AppendLine($"    \"{EscapeJson(issues[i])}\"{(i < issues.Count - 1 ? "," : "")}");
            sb.AppendLine("  ]");
            sb.AppendLine("}");

            File.WriteAllText(ReportOutputPath, sb.ToString(), Encoding.UTF8);
            Debug.Log($"[BuildBranchV2Greybox] Gate-1 report written -> {ReportOutputPath}\n{sb}");
        }

        private static string EscapeJson(string s)
        {
            return string.IsNullOrEmpty(s) ? string.Empty : s.Replace("\\", "\\\\").Replace("\"", "\\\"");
        }
    }
}
#endif
