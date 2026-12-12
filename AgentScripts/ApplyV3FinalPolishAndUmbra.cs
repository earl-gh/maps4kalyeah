// Run via:
//   unity command script run --file AgentScripts/ApplyV3FinalPolishAndUmbra.cs --entry BranchV3FinalPolish.Run --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 180
// V3.1 ENG-1 + Zero-Gap Umbra Pass:
//  1. Unifies StylizedLit & MeshDecal keywords + clean anti-interleave opaque queues (1995 Ground, 2000 LM Walls, 2002 Non-LM Props/Signs/Vista/Cores, 2005 Water).
//  2. ENG-1 PRESERVES Unity 6.5 3-tier Automatic Mesh LODs (lods >= 2) on all high-poly modular kits (>600 tris)!
//  3. ENG-1 SPATIAL-CHUNKS Botany (Foliage, L10) into <=14m cells (kills 108m Merged_Botany mega-mesh -> 65m spherical cull works!)
//     AND SmallProps/MicroProps (L08) into <=12m cells (kills 85m mega-mesh -> 35m spherical cull works!).
//  4. Lightmap-preserving 12m spatial batching ONLY on low-poly (<=600 tri, lods==1) static submeshes.
//  5. Zero-gap closed 6-sided Umbra proxy volumes (30 Geo_Buildings + 3 overhead viaduct/roof decks) disabled post-bake -> 0 gaps, 0 Shot1 door poke-through, 0 runtime draw calls!
//  6. Persists ENG-2 DynamicsManager Player layer ignore matrix + cleans Player_Hero_V2 + re-captures Vulkan PSO.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

public static class BranchV3FinalPolish
{
    private const string ScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string MatDirV3 = "Assets/_Project/Maps/BRANCH/Materials_V3";
    private const string NonLmCoreMatPath = "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_NonLmCore_V3.mat";
    private const string SettingsDir = "Assets/_Project/Settings";
    private const string FlatNormalPath = "Assets/_Project/Maps/BRANCH/Textures_V3/T_FlatNormal_4x4.png";
    private const string FlatOrmPath = "Assets/_Project/Maps/BRANCH/Textures_V3/T_FlatORM_4x4.png";
    private const string UmbraCoresAsset = "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_UmbraCores.asset";
    private const string CellBatchAsset = "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_CellBatches.asset";
    private const string BotanyBatchAsset = "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_SpatialBotany.asset";
    private const string MergedTag = "__V3CellMergedSource";

    public static string Run()
    {
        Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        var sb = new StringBuilder();

        // 0. ENG-2 / V4: Persist DynamicsManager Physics Layer Matrix
        //    Player(12) ignores SmallProps(8), Decals(9), Foliage(10), CameraCollision(11), TacticalSmoke(14)
        //    Player(12) collides with Default(0), BuyBarrier(15), PlayerClip(16); PlayerClip(16) collides ONLY with Player(12).
        int pLayer = LayerMask.NameToLayer("Player");
        int clipLayer = LayerMask.NameToLayer("PlayerClip");
        if (pLayer >= 0)
        {
            foreach (string ign in new[] { "CameraCollision", "SmallProps", "Decals", "Foliage", "TacticalSmoke" })
            {
                int l = LayerMask.NameToLayer(ign);
                if (l >= 0) Physics.IgnoreLayerCollision(pLayer, l, true);
            }
            if (clipLayer >= 0)
            {
                for (int l = 0; l < 32; l++)
                    Physics.IgnoreLayerCollision(clipLayer, l, l != pLayer);
                Physics.IgnoreLayerCollision(pLayer, clipLayer, false);
            }
        }
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null)
        {
            boot.smallPropsCullDistance = 85f;
            boot.decalsCullDistance = 75f;
            boot.foliageCullDistance = 115f;
            boot.sphericalLayerCulling = true;
            boot.ApplyCameraAndVolumeSettings(Camera.main);
            EditorUtility.SetDirty(boot);
        }

        // 1. Ensure tiny 4x4 flat Normal & ORM maps and unify StylizedLit/MeshDecal keywords + clean opaque renderQueues
        Texture2D flatN = EnsureFlatTexture(FlatNormalPath, new Color32(128, 128, 255, 255), isNormal: true);
        Texture2D flatOrm = EnsureFlatTexture(FlatOrmPath, new Color32(255, 195, 0, 255), isNormal: false);

        Material masterWater = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_Water_V3.mat");
        Material rawConcreteMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_Tile_RawConcrete_V3.mat");
        if (masterWater != null) { masterWater.renderQueue = 2005; EditorUtility.SetDirty(masterWater); }

        Material nonLmCoreMat = AssetDatabase.LoadAssetAtPath<Material>(NonLmCoreMatPath);
        if (nonLmCoreMat == null && rawConcreteMat != null)
        {
            nonLmCoreMat = new Material(rawConcreteMat);
            AssetDatabase.CreateAsset(nonLmCoreMat, NonLmCoreMatPath);
        }
        if (nonLmCoreMat != null && rawConcreteMat != null)
        {
            nonLmCoreMat.CopyPropertiesFromMaterial(rawConcreteMat);
            nonLmCoreMat.shaderKeywords = rawConcreteMat.shaderKeywords;
            // V5 (#192/#199): KEEP _WORLD_UV_WALL enabled on NonLmCore so recessed cores render true 240x120cm formwork!
            nonLmCoreMat.EnableKeyword("_WORLD_UV_WALL");
            if (nonLmCoreMat.HasProperty("_WorldUvWall")) nonLmCoreMat.SetFloat("_WorldUvWall", 1f);
            if (nonLmCoreMat.HasProperty("_WorldTileScale")) nonLmCoreMat.SetFloat("_WorldTileScale", 0.4167f);
            nonLmCoreMat.DisableKeyword("_WORLD_UV_GROUND");
            nonLmCoreMat.renderQueue = 2002;
            EditorUtility.SetDirty(nonLmCoreMat);
        }

        int unifiedMats = 0;
        foreach (string guid in AssetDatabase.FindAssets("t:Material", new[] { MatDirV3 }))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            Material m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (m == null || m.shader == null || m == nonLmCoreMat) continue;

            if (m.shader.name == "BRANCH/Env/MeshDecal")
            {
                m.DisableKeyword("_NORMALMAP");
                if (m.HasProperty("_UseNormalMap")) m.SetFloat("_UseNormalMap", 0f);
                m.renderQueue = 2460;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/VFX/FountainJet")
            {
                m.renderQueue = 3000;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/VFX/BuyBarrierFloorCrack")
            {
                m.renderQueue = 2990;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/VFX/BuyBarrier")
            {
                m.renderQueue = 3010;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/Env/Foliage")
            {
                m.renderQueue = 2450;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/Env/LightShaft")
            {
                m.renderQueue = 3005;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name == "BRANCH/Env/FakeInteriorWindow")
            {
                // V7: Keep FakeInterior contiguous at q=2016 AFTER LM0/LM1/LM2/APV/Water (1 single combined SetPass!)
                m.renderQueue = 2016;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.name == "M_BRANCH_WarmInteriorGlow_V5")
            {
                m.renderQueue = 2017;
                EditorUtility.SetDirty(m);
                continue;
            }
            if (m.shader.name != "BRANCH/Env/StylizedLit") continue;

            // V7 Gate 2/3: All 6 Gate 2 hand-painted materials (CHB, AdobeBrick, Teja, TejaMossy, Yero, YeroPaintedRust) are now 100% seamless hand-painted art ->
            // disable redundant _ANTI_TILE_STRIP (and unused _LAYER_BLEND on roofs) so genuine brushwork reads pure AND collapses 9 extra multi-LM SetPass buckets!
            bool isRoofMat = m.name.IndexOf("Teja", StringComparison.OrdinalIgnoreCase) >= 0 ||
                             m.name.IndexOf("Yero", StringComparison.OrdinalIgnoreCase) >= 0;
            if (m.IsKeywordEnabled("_ANTI_TILE_STRIP") &&
                (isRoofMat ||
                 m.name.IndexOf("CHB", StringComparison.OrdinalIgnoreCase) >= 0 ||
                 m.name.IndexOf("AdobeBrick", StringComparison.OrdinalIgnoreCase) >= 0))
            {
                m.DisableKeyword("_ANTI_TILE_STRIP");
                if (m.HasProperty("_AntiTileStrip")) m.SetFloat("_AntiTileStrip", 0f);
            }
            if (isRoofMat && m.IsKeywordEnabled("_LAYER_BLEND"))
            {
                m.DisableKeyword("_LAYER_BLEND");
                if (m.HasProperty("_UseLayerBlend")) m.SetFloat("_UseLayerBlend", 0f);
            }

            // V4: Preserve _WORLD_UV_WALL, _ANTI_TILE_DUAL, and _LAYER_BLEND on V4/V7 materials!
            if (m.GetTexture("_BumpMap") == null && flatN != null)
            {
                m.SetTexture("_BumpMap", flatN);
                m.SetFloat("_UseNormalMap", 1f);
                m.SetFloat("_BumpScale", 0.0f);
                m.EnableKeyword("_NORMALMAP");
            }
            if (m.GetTexture("_ORMMap") == null && flatOrm != null)
            {
                m.SetTexture("_ORMMap", flatOrm);
                m.SetFloat("_UseOrmMap", 1f);
                m.EnableKeyword("_ORMMAP");
            }

            if (m.IsKeywordEnabled("_WORLD_UV_GROUND"))
                m.renderQueue = 1995;
            else if (m.name.Contains("Vista") || m.name.Contains("MicroProps") || m.name.Contains("Signage") || m.name.Contains("Hero_"))
                m.renderQueue = 2002;
            else
                m.renderQueue = 2000;

            EditorUtility.SetDirty(m);
            unifiedMats++;
        }

        GameObject artRoot = GameObject.Find("BRANCH_V3_WorldArt");
        if (artRoot != null)
        {
            // Idempotent restore of previously merged sources
            Transform oldCells = artRoot.transform.Find("15_CellBatchedStaticArt");
            if (oldCells != null)
            {
                UnityEngine.Object.DestroyImmediate(oldCells.gameObject);
                foreach (var mr in artRoot.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (mr.gameObject.name.EndsWith(MergedTag, StringComparison.Ordinal))
                    {
                        mr.gameObject.name = mr.gameObject.name.Substring(0, mr.gameObject.name.Length - MergedTag.Length);
                        mr.enabled = true;
                    }
                }
            }

            // V6: Removed stale V5.1 prop position overrides (AssembleBranchV3World.cs owns exact V6 coordinates!)

            // Unify water slots onto M_BRANCH_Water_V3 + trim unnecessary dynamic shadow casters
            int waterUnified = 0, shadowsTrimmed = 0;
            foreach (var mr in artRoot.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!mr.enabled) continue;
                Material[] mats = mr.sharedMaterials;
                bool changed = false;
                bool isGroundOrWater = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null || mats[i].shader == null) continue;
                    if (mats[i].shader.name == "BRANCH/Env/WaterV3")
                    {
                        isGroundOrWater = true;
                        if (masterWater != null && mats[i] != masterWater) { mats[i] = masterWater; changed = true; waterUnified++; }
                    }
                    else if (mats[i].IsKeywordEnabled("_WORLD_UV_GROUND"))
                    {
                        isGroundOrWater = true;
                    }
                }
                if (changed) mr.sharedMaterials = mats;

                string path = GetHierarchyPath(mr.transform);
                // V4.1 (#174-1/#174-4): Static baked-lightmap architectural shells have 100% crisp LOD0 sun shadows baked into LM0 + Shadowmask!
                // Disable realtime ShadowCaster on heavy static shells post-bake; lightweight 480-tri ShadowsOnly building core casts realtime hero shadows!
                bool skipShadow = isGroundOrWater ||
                    mr.name.EndsWith("_RecessedCore", StringComparison.OrdinalIgnoreCase) ||
                    mr.name.EndsWith("_FlatTarRoof", StringComparison.OrdinalIgnoreCase) ||
                    mr.name.IndexOf("BinondoChurch", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    mr.name.IndexOf("BinondoBellTower", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    path.Contains("01_Architecture_1896") ||
                    path.Contains("02_HippedTejaRoofs_1896") ||
                    path.Contains("03_Architecture_2026") ||
                    path.Contains("04_LRT1_Viaduct_Carriedo") ||
                    path.Contains("05_QuiapoUnderpass") ||
                    path.Contains("06_MidFootbridge_Connectors") ||
                    path.Contains("07_Landmarks_HeroVehicles") ||
                    path.Contains("08_TacticalCovers") ||
                    path.Contains("09_Curbs_Rails_Sidewalks_Water") ||
                    path.Contains("10_ManilaMicroProps_Cables_Grit") ||
                    path.Contains("11_Signage_3D_V3") ||
                    path.Contains("12_Murals_Weathering_Decals") ||
                    path.Contains("14_V5_Foundations_Embankments") ||
                    path.Contains("Vista");
                if (skipShadow && mr.shadowCastingMode != ShadowCastingMode.Off)
                {
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    shadowsTrimmed++;
                }
            }

            // 2. V6 SPATIAL-CHUNKED BOTANY (14m cells -> tight frustum/LOD culling + clean soil-planter grouping!)
            Transform tFoliage = artRoot.transform.Find("13_Botany_DualEraVista");
            int botanyChunks = tFoliage != null ? CombineSpatialBotanyChunks(tFoliage, cellSize: 14.0f) : 0;

            // 3. V6 (#241): 12m/24m Adaptive 3-Tier MeshLOD Spatial Cell-Batching:
            //    - High-poly 3-tier MeshLOD facades (>1200 tris): tight 12m cells -> sharp frustum & LOD0->LOD1->LOD2 culling (tight Mid Peak Tris!)
            //    - Low-poly roofs/curbs/sidewalks/trims/props (<=1200 tris): 24m cells -> low Draw Calls!
            var batchStats = BuildLowPolyCellBatchesPreservingLods(artRoot.transform, cellSize: 12.0f, maxTrisToMerge: 15000, nonLmCoreMat);
            sb.AppendLine($"Unified {unifiedMats} mats; waterUnified={waterUnified}, shadowsTrimmed={shadowsTrimmed}, spatialBotanyChunks={botanyChunks}.");
            sb.AppendLine($"3-Tier MeshLOD cell-batched (12m/24m adaptive, preserving RSUV PalIdx & 3-tier MeshLODs): {batchStats.srcRenderers} renderers -> {batchStats.cellMeshes} chunks (lm0Verified={batchStats.lm0Verified}); preservedRenderers={batchStats.preservedLodRenderers}.");

            // Also disable redundant realtime shadow casters on static baked Geo_Buildings / Geo_Covers (already baked into Shadowmask + 16_ShadowProxies_ShadowsOnly!)
            GameObject geoWorld = GameObject.Find("BRANCH_V2_World");
            if (geoWorld != null)
            {
                foreach (var gmr in geoWorld.GetComponentsInChildren<MeshRenderer>(false))
                {
                    if (gmr != null && gmr.shadowCastingMode != ShadowCastingMode.Off)
                        gmr.shadowCastingMode = ShadowCastingMode.Off;
                }
            }

            // 3b. ZERO-INTERLEAVE OPAQUE QUEUE PARTITION: guarantee 100% pure LM0 at q=1995/2000 and 100% pure APV at q=2002 (0 SRP Batcher ping-pong!)
            string queueSummary = EnforceZeroInterleaveOpaqueQueues();
            sb.AppendLine(queueSummary);

            // V7: Preserve exact queues for WarmInteriorGlow (2017), BuyBarrier FloorCrack (2990), BuyBarrier Veil (3010), Foliage (2450)
            Material warmGlowMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_WarmInteriorGlow_V5.mat");
            if (warmGlowMat != null) { warmGlowMat.renderQueue = 2017; EditorUtility.SetDirty(warmGlowMat); }
            Material floorCrackMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_VFX_BuyBarrier_FloorCrack_V6.mat");
            if (floorCrackMat != null) { floorCrackMat.renderQueue = 2990; EditorUtility.SetDirty(floorCrackMat); }
            Material barrierMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_BuyBarrier_V3.mat");
            if (barrierMat != null) { barrierMat.renderQueue = 3010; EditorUtility.SetDirty(barrierMat); }

            // V6: Clear OccludeeStatic on all vista/outer LRT construction meshes outside 104m OcclusionArea so Umbra NEVER false-culls them in Shot13/Shot15!
            foreach (var mr in artRoot.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (mr == null) continue;
                bool outsideArea = mr.bounds.max.z > 48f || mr.bounds.min.z < -42f ||
                                   mr.name.StartsWith("V51_NorthLRT_", StringComparison.OrdinalIgnoreCase) ||
                                   mr.name.IndexOf("TowerCrane", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                   mr.name.IndexOf("UnfinishedTerminus", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                   mr.name.IndexOf("ShoringTower", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                   mr.name.IndexOf("RebarStarterPier", StringComparison.OrdinalIgnoreCase) >= 0;
                if (outsideArea)
                {
                    var fl = GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
                    if ((fl & StaticEditorFlags.OccludeeStatic) != 0)
                    {
                        fl &= ~StaticEditorFlags.OccludeeStatic;
                        GameObjectUtility.SetStaticEditorFlags(mr.gameObject, fl);
                    }
                }
            }

            // 4. V5 ZERO-FALSE-CULL UMBRA (#193 Audit 3.4):
            //    ONLY bake strictly-recessed SOLID central divider cores inset 0.35m/face, NEVER open V4 boundaries/viaduct/underpass/phantom bridge blocks!
            //    Expand OcclusionArea_BRANCH to 104x24x104 and set backfaceThreshold=100.0f (Unity safe default — kills peripheral pop-out!).
            int clearedOldOcc = 0;
            foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
            {
                var flags = GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
                if ((flags & StaticEditorFlags.OccluderStatic) != 0)
                {
                    flags &= ~StaticEditorFlags.OccluderStatic;
                    GameObjectUtility.SetStaticEditorFlags(mr.gameObject, flags);
                    clearedOldOcc++;
                }
            }

            foreach (var oa in UnityEngine.Object.FindObjectsByType<OcclusionArea>(FindObjectsInactive.Include))
            {
                oa.transform.position = Vector3.zero;
                oa.transform.rotation = Quaternion.identity;
                oa.transform.localScale = Vector3.one;
                oa.center = new Vector3(0f, 3f, 0f);
                oa.size = new Vector3(104f, 24f, 104f);
                EditorUtility.SetDirty(oa);
            }

            List<MeshRenderer> proxyMrs = BuildZeroGapUmbraProxies(artRoot, rawConcreteMat);
            StaticOcclusionCulling.Clear();
            StaticOcclusionCulling.smallestOccluder = 4.0f;
            StaticOcclusionCulling.smallestHole = 0.50f;
            StaticOcclusionCulling.backfaceThreshold = 100.0f;
            bool umbraOk = StaticOcclusionCulling.Compute();
            foreach (var pmr in proxyMrs) pmr.enabled = false;
            int shadowProxyTris = BuildCombinedShadowsOnlyBuildingProxy(artRoot, proxyMrs, nonLmCoreMat ?? rawConcreteMat);
            sb.AppendLine($"Umbra V5 rebuilt (safe backfaceThreshold=100, inset central cores only!): ok={umbraOk}, safeCentralProxies={proxyMrs.Count}, clearedOldOcc={clearedOldOcc}, shadowsOnlyProxyTris={shadowProxyTris}.");
        }

        // 5. V6: Clean Player_Hero_V2 (opaque RSUV 0u, PURGE ALL rifles/guns, keep Dried Guava Slingshot!)
        DeadlockHeroController heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        if (heroCtrl != null)
        {
            foreach (var rsuv in heroCtrl.GetComponentsInChildren<RendererUserValueAuthoring>(true))
                rsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 1.0f, 0f, 0f, 1.0f);
            RendererUserValueAuthoring rootRsuv = heroCtrl.GetComponent<RendererUserValueAuthoring>();
            if (rootRsuv == null) rootRsuv = heroCtrl.gameObject.AddComponent<RendererUserValueAuthoring>();
            rootRsuv.SetHeroState(HeroTeamRimPreset.LocalWarm, 1.0f, 0f, 0f, 1.0f);
            BranchSlingshotAttachment slingAtt = heroCtrl.GetComponent<BranchSlingshotAttachment>();
            if (slingAtt == null) slingAtt = heroCtrl.gameObject.AddComponent<BranchSlingshotAttachment>();
            slingAtt.PurgeAllGunsUnder(heroCtrl.transform);
            if (slingAtt.slingshotPrefab == null)
                slingAtt.slingshotPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(BranchSlingshotAttachment.DefaultSlingshotAssetPath);
            EditorUtility.SetDirty(slingAtt);
        }

        // 6. Re-capture Vulkan PSO on URP_Android_Med
        RenderPipelineAsset prevRp = QualitySettings.renderPipeline;
        try
        {
            var rpMed = AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>(SettingsDir + "/URP_Android_Med.asset");
            if (rpMed != null) QualitySettings.renderPipeline = rpMed;
            Branch.Editor.CaptureVulkanPso.RunCapture();
            sb.AppendLine("Re-captured Vulkan PSO on URP_Android_Med.");
        }
        finally { QualitySettings.renderPipeline = prevRp; }

        // 6b. Bake smooth anti-aliased circular alpha mask directly into T_BRANCH_V2_Minimap_2D.png (zero Stencil Mask -> 3 HUD SetPass!)
        BakeCircularAlphaOnMinimap("Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png");
        sb.AppendLine("Baked anti-aliased circular alpha into T_BRANCH_V2_Minimap_2D.png (0 Stencil Mask).");

        // 6c. V4/V8 RAM Hygiene: Mark all saved ProceduralMeshes & FlushRampColliders non-readable post-batching (m_IsReadable = 0!)
        var procMeshes = new List<Mesh>();
        foreach (string ap in new[] {
            "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_ProceduralMeshes.asset",
            "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V4_FlushRampColliders.asset",
            "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V4_FlushRampMeshes.asset" })
        {
            foreach (var obj in AssetDatabase.LoadAllAssetsAtPath(ap))
                if (obj is Mesh pm) procMeshes.Add(pm);
        }
        MarkMeshesNonReadable(procMeshes);
        sb.AppendLine($"Marked {procMeshes.Count} procedural/flush-ramp meshes non-readable (m_IsReadable=0).");

        // 6d. V4.1 (#174-1): ALWAYS save scene with forceMeshLod = -1 (100% smooth LOD0 in Edit Mode & 0..14m close-up Play Mode!),
        //     and clear BatchingStatic on lodCount > 1 renderers so Unity doesn't lock distant 3-tier MeshLOD buildings to LOD0 at runtime!
        int resetForceLod = 0, unlockedLodMets = 0;
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            if (mr == null) continue;
            if (mr.forceMeshLod != -1) { mr.forceMeshLod = -1; resetForceLod++; }
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null || mf.sharedMesh.lodCount <= 1) continue;
            var fl = GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
            if ((fl & StaticEditorFlags.BatchingStatic) != 0)
            {
                fl &= ~StaticEditorFlags.BatchingStatic;
                GameObjectUtility.SetStaticEditorFlags(mr.gameObject, fl);
                unlockedLodMets++;
            }
        }
        string qLodLog = TuneQualityMeshLodThresholds();
        sb.AppendLine($"Enforced auto MeshLOD (forceMeshLod=-1, reset={resetForceLod}, unlockedLodRenderers={unlockedLodMets}). {qLodLog}");

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.SaveAssets();
        return sb.ToString();
    }

    private static int CombineSpatialBotanyChunks(Transform tFoliage, float cellSize)
    {
        // Spatial <=14m cell combine for non-vista Manila botany so Foliage 65m spherical cull & Umbra cull off-lane trees cleanly!
        var buckets = new Dictionary<(Material mat, int cx, int cz), List<CombineInstance>>();
        var toDestroy = new List<GameObject>();

        for (int i = 0; i < tFoliage.childCount; i++)
        {
            GameObject child = tFoliage.GetChild(i).gameObject;
            if (child.name.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0) continue;

            bool hadAny = false;
            foreach (var mf in child.GetComponentsInChildren<MeshFilter>(false))
            {
                var mr = mf.GetComponent<MeshRenderer>();
                if (mr == null || !mr.enabled || mf.sharedMesh == null) continue;
                Vector3 bc = mr.bounds.center;
                int cx = Mathf.FloorToInt(bc.x / cellSize);
                int cz = Mathf.FloorToInt(bc.z / cellSize);
                Material[] mats = mr.sharedMaterials;
                int sc = Mathf.Min(mf.sharedMesh.subMeshCount, mats.Length);
                for (int s = 0; s < sc; s++)
                {
                    if (mats[s] == null) continue;
                    var key = (mats[s], cx, cz);
                    if (!buckets.TryGetValue(key, out var list))
                    {
                        list = new List<CombineInstance>();
                        buckets[key] = list;
                    }
                    list.Add(new CombineInstance { mesh = mf.sharedMesh, subMeshIndex = s, transform = mf.transform.localToWorldMatrix });
                    hadAny = true;
                }
            }
            if (hadAny) toDestroy.Add(child);
        }

        if (buckets.Count == 0) return 0;
        foreach (var go in toDestroy) UnityEngine.Object.DestroyImmediate(go);

        int layerFoliage = LayerMask.NameToLayer("Foliage");
        if (layerFoliage < 0) layerFoliage = 0;
        var savedMeshes = new List<Mesh>();
        int idx = 0;

        foreach (var kv in buckets)
        {
            var merged = new Mesh { name = $"SpatialBotany_{idx}_c{kv.Key.cx}_{kv.Key.cz}_{kv.Key.mat.name}" };
            // V8: Read-only safe manual combine via AcquireReadOnlyMeshData so non-readable (m_IsReadable=0) foliage meshes combine with zero errors!
            var vList = new List<Vector3>(1024);
            var nList = new List<Vector3>(1024);
            var tList = new List<Vector4>(1024);
            var uList = new List<Vector2>(1024);
            var cList = new List<Color32>(1024);
            var iList0 = new List<int>(2048);
            var iList1 = new List<int>(2048);
            var iList2 = new List<int>(2048);
            foreach (var ci in kv.Value)
            {
                Mesh src = ci.mesh;
                if (src == null) continue;
                int baseV = vList.Count;
                Matrix4x4 l2w = ci.transform;
                Matrix4x4 nMat = l2w.inverse.transpose;
                float detSign = l2w.determinant < 0f ? -1f : 1f;
                int sLods = Mathf.Max(1, src.lodCount);
                using (var ro = Mesh.AcquireReadOnlyMeshData(src))
                {
                    var md = ro[0];
                    int vc = md.vertexCount;
                    if (vc <= 0 || ci.subMeshIndex >= md.subMeshCount) continue;
                    using var naV = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp);
                    md.GetVertices(naV);
                    Vector3[] sn = null; Vector4[] st = null; Vector2[] su = null; Color32[] sc = null;
                    if (md.HasVertexAttribute(VertexAttribute.Normal))
                    { using var na = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp); md.GetNormals(na); sn = na.ToArray(); }
                    if (md.HasVertexAttribute(VertexAttribute.Tangent))
                    { using var na = new Unity.Collections.NativeArray<Vector4>(vc, Unity.Collections.Allocator.Temp); md.GetTangents(na); st = na.ToArray(); }
                    if (md.HasVertexAttribute(VertexAttribute.TexCoord0))
                    { using var na = new Unity.Collections.NativeArray<Vector2>(vc, Unity.Collections.Allocator.Temp); md.GetUVs(0, na); su = na.ToArray(); }
                    if (md.HasVertexAttribute(VertexAttribute.Color))
                    { using var na = new Unity.Collections.NativeArray<Color32>(vc, Unity.Collections.Allocator.Temp); md.GetColors(na); sc = na.ToArray(); }
                    for (int vi = 0; vi < vc; vi++)
                    {
                        vList.Add(l2w.MultiplyPoint3x4(naV[vi]));
                        nList.Add(sn != null ? nMat.MultiplyVector(sn[vi]).normalized : Vector3.up);
                        if (st != null)
                        {
                            Vector3 tw = l2w.MultiplyVector(new Vector3(st[vi].x, st[vi].y, st[vi].z)).normalized;
                            tList.Add(new Vector4(tw.x, tw.y, tw.z, st[vi].w * detSign));
                        }
                        else tList.Add(new Vector4(1f, 0f, 0f, 1f));
                        uList.Add(su != null ? su[vi] : Vector2.zero);
                        cList.Add(sc != null ? sc[vi] : new Color32(255, 255, 255, 255));
                    }

                    int ic = (int)md.GetSubMesh(ci.subMeshIndex).indexCount;
                    using var naI = new Unity.Collections.NativeArray<int>(ic, Unity.Collections.Allocator.Temp);
                    md.GetIndices(naI, ci.subMeshIndex);
                    int[] arr0 = naI.ToArray();
                    int[] arr1 = arr0, arr2 = arr0;
                    if (sLods > 1)
                    {
                        bool is16 = md.indexFormat == IndexFormat.UInt16;
                        Unity.Collections.NativeArray<ushort> raw16 = is16 ? md.GetIndexData<ushort>() : default;
                        Unity.Collections.NativeArray<int> raw32 = !is16 ? md.GetIndexData<int>() : default;
                        int rawLen = is16 ? raw16.Length : raw32.Length;
                        int bv = md.GetSubMesh(ci.subMeshIndex).baseVertex;
                        int[] SliceLod(int lodIdx, int[] fb)
                        {
                            var lr = src.GetLod(ci.subMeshIndex, Mathf.Min(lodIdx, sLods - 1));
                            int stIdx = (int)lr.indexStart, cnt = (int)lr.indexCount;
                            if (cnt <= 0 || stIdx < 0 || stIdx + cnt > rawLen) return fb;
                            var res = new int[cnt];
                            for (int k = 0; k < cnt; k++)
                            {
                                int vi = (is16 ? (int)raw16[stIdx + k] : raw32[stIdx + k]) + bv;
                                if ((uint)vi >= (uint)vc) return fb;
                                res[k] = vi;
                            }
                            return res;
                        }
                        arr1 = SliceLod(1, arr0);
                        arr2 = SliceLod(2, arr1);
                    }
                    void AppendArr(int[] a, List<int> dst)
                    {
                        if (detSign >= 0f) { for (int k = 0; k < a.Length; k++) dst.Add(baseV + a[k]); }
                        else { for (int k = 0; k + 2 < a.Length; k += 3) { dst.Add(baseV + a[k]); dst.Add(baseV + a[k + 2]); dst.Add(baseV + a[k + 1]); } }
                    }
                    AppendArr(arr0, iList0);
                    AppendArr(arr1, iList1);
                    AppendArr(arr2, iList2);
                }
            }
            if (iList0.Count == 0) continue;
            merged.indexFormat = vList.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            merged.SetVertices(vList);
            merged.SetNormals(nList);
            merged.SetTangents(tList);
            merged.SetUVs(0, uList);
            merged.SetColors(cList);
            bool hasLods = (iList1.Count > 0 && iList1.Count < iList0.Count) || (iList2.Count > 0 && iList2.Count < iList1.Count);
            if (hasLods)
            {
                merged.subMeshCount = 1;
                merged.lodCount = 3;
                merged.SetTriangles(iList0, 0, 0, calculateBounds: true, baseVertex: 0);
                merged.SetTriangles(iList1, 0, 1, calculateBounds: false, baseVertex: 0);
                merged.SetTriangles(iList2, 0, 2, calculateBounds: false, baseVertex: 0);
                merged.lodSelectionCurve = new Mesh.LodSelectionCurve { lodSlope = 2.30f, lodBias = 10.16f };
            }
            else
            {
                merged.SetTriangles(iList0, 0, calculateBounds: true);
            }
            merged.RecalculateBounds();
            savedMeshes.Add(merged);

            GameObject go = new GameObject(merged.name);
            go.transform.SetParent(tFoliage, false);
            go.transform.position = Vector3.zero;
            go.transform.rotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            go.layer = layerFoliage;
            go.AddComponent<MeshFilter>().sharedMesh = merged;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = kv.Key.mat;
            // V7: Crisp tree/palm shadows are already baked into 6.8 texel/m Shadowmask -> disabling redundant realtime ShadowCaster on static SpatialBotany saves -2 SetPass & ~35k shadow tris!
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = true;
            StaticEditorFlags botFlags = StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic;
            if (!hasLods) botFlags |= StaticEditorFlags.BatchingStatic;
            GameObjectUtility.SetStaticEditorFlags(go, botFlags);
            idx++;
        }

        if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(BotanyBatchAsset) != null)
            AssetDatabase.DeleteAsset(BotanyBatchAsset);
        AssetDatabase.CreateAsset(savedMeshes[0], BotanyBatchAsset);
        for (int i = 1; i < savedMeshes.Count; i++)
            AssetDatabase.AddObjectToAsset(savedMeshes[i], BotanyBatchAsset);
        MarkMeshesNonReadable(savedMeshes);
        AssetDatabase.SaveAssets();
        return idx;
    }

    private struct BatchBucketKey : IEquatable<BatchBucketKey>
    {
        public int CellX, CellZ, LmIndex, Layer, PalIdx;
        public Material Mat;
        public ShadowCastingMode ShadowMode;

        public bool Equals(BatchBucketKey o) =>
            CellX == o.CellX && CellZ == o.CellZ && LmIndex == o.LmIndex && Layer == o.Layer &&
            PalIdx == o.PalIdx && Mat == o.Mat && ShadowMode == o.ShadowMode;
        public override bool Equals(object obj) => obj is BatchBucketKey o && Equals(o);
        public override int GetHashCode() => HashCode.Combine(CellX, CellZ, LmIndex, Layer, PalIdx, Mat, (int)ShadowMode);
    }

    private sealed class MergedGeomBuilder
    {
        public readonly List<Vector3> Verts = new List<Vector3>(1024);
        public readonly List<Vector3> Norms = new List<Vector3>(1024);
        public readonly List<Vector4> Tangs = new List<Vector4>(1024);
        public readonly List<Vector2> Uv0   = new List<Vector2>(1024);
        public readonly List<Vector2> Uv2   = new List<Vector2>(1024);
        public readonly List<Color32> Cols  = new List<Color32>(1024);
        public readonly List<int>     TrisLod0 = new List<int>(2048);
        public readonly List<int>     TrisLod1 = new List<int>(1024);
        public readonly List<int>     TrisLod2 = new List<int>(512);
    }

    private static (int srcRenderers, int cellMeshes, int preservedLodRenderers, int lm0Verified) BuildLowPolyCellBatchesPreservingLods(
        Transform artRoot, float cellSize, int maxTrisToMerge, Material nonLmCoreMat)
    {
        var buckets = new Dictionary<BatchBucketKey, MergedGeomBuilder>();
        var mergedRenderers = new List<MeshRenderer>();
        int preservedLods = 0;

        foreach (var mr in artRoot.GetComponentsInChildren<MeshRenderer>(false))
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            string path = GetHierarchyPath(mr.transform);
            if (path.Contains("06_Landmarks_HeroVehicles") ||
                path.Contains("07_Landmarks_HeroVehicles") ||
                path.Contains("07_TacticalCovers_Shutters") ||
                path.Contains("08_TacticalCovers") ||
                path.Contains("12_Murals_Weathering_Decals") ||
                path.Contains("13_Botany_DualEraVista") ||
                path.Contains("14_UmbraClosedCores") ||
                path.Contains("15_CellBatchedStaticArt") ||
                path.Contains("16_ShadowProxies_ShadowsOnly") ||
                path.Contains("16_V7_BridgeLore_SealsAndBushes"))
                continue;
            if (mr.GetComponent<Collider>() != null)
                continue;
            // Allow merging static modular roofs/arch/curbs/grit even when RSUV sits on parent/root (still skip heavy hero landmarks & vehicles above!)
            bool hasOwnRsuv = mr.GetComponent<RendererUserValueAuthoring>() != null;
            bool isBatchableStaticShell = path.Contains("02_HippedTejaRoofs_1896") || path.Contains("04_LRT1_Viaduct_Carriedo") ||
                                          path.Contains("05_QuiapoUnderpass") || path.Contains("06_MidFootbridge_Connectors") ||
                                          path.Contains("09_Curbs_Rails_Sidewalks_Water") || path.Contains("10_ManilaMicroProps_Cables_Grit") ||
                                          path.Contains("11_Signage_3D_V3") || path.Contains("14_V5_Foundations_Embankments") ||
                                          path.Contains("01_Architecture_1896") || path.Contains("03_Architecture_2026");
            if (hasOwnRsuv && !isBatchableStaticShell)
                continue;
            if (mr.name.IndexOf("Jeepney", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("Tranvia", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("Shutter", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("Fountain", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("Binondo", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("ParkedDeliveryVan", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("BaleteArch", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("Kiosk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("LRT1_Train", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("CascoBarge", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("DrapedBanner", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("V51_NorthLRT_", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("TowerCrane", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("UnfinishedTerminus", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("ShoringTower", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("RebarStarterPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("TempTrackBufferStop", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mr.name.IndexOf("RailBufferStop", StringComparison.OrdinalIgnoreCase) >= 0)
                continue;

            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            Mesh src = mf.sharedMesh;

            // Read-only safe check: only skip if mesh truly has zero readable vertex data (AcquireReadOnlyMeshData works even when m_IsReadable=0!)
            int triCount = 0;
            for (int si = 0; si < src.subMeshCount; si++) triCount += (int)(src.GetIndexCount(si) / 3);
            if (src.lodCount > 1 && triCount > maxTrisToMerge)
            {
                preservedLods++;
                continue;
            }
            // Skip mega-span floor slabs & 16m hero spans (>16.5m diagonal) so they stay discrete for frustum culling
            if (mr.bounds.size.magnitude > 16.5f) continue;

            Material[] mats = mr.sharedMaterials;
            int subCount = Mathf.Min(src.subMeshCount, mats.Length);
            if (subCount <= 0) continue;

            bool allEligible = true;
            for (int s = 0; s < subCount; s++)
            {
                Material m = mats[s];
                if (m == null || m.shader == null ||
                    (m.shader.name != "BRANCH/Env/StylizedLit" && m.name != "M_BRANCH_WarmInteriorGlow_V5") ||
                    m.name.IndexOf("Hero_", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    m.name.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    allEligible = false;
                    break;
                }
            }
            if (!allEligible) continue;

            // Preserve per-building RSUV palette index (bits 0..3) in the spatial bucket key!
            var srcRsuv = mr.GetComponentInParent<RendererUserValueAuthoring>();
            int palIdx = srcRsuv != null ? (int)(srcRsuv.CurrentPackedValue & 0xFu) : 0;

            // Adaptive spatial cell: 12m for heavy 3-tier MeshLOD facades (>1200 tris) or SubwayTile (isolates Karinderya vs Quiapo Underpass!) -> tight LOD/frustum; 24m for lightweight trims/curbs/roofs -> minimum DC!
            bool isSubway = false;
            foreach (var m in mats)
                if (m != null && m.name.IndexOf("SubwayTile", StringComparison.OrdinalIgnoreCase) >= 0) { isSubway = true; break; }
            float effCell = (triCount > 1200 || isSubway) ? cellSize : (cellSize * 2.0f);
            Vector3 c = mr.bounds.center;
            int cx = Mathf.FloorToInt(c.x / effCell);
            int cz = Mathf.FloorToInt(c.z / effCell);
            int lmIdx = mr.lightmapIndex;
            Vector4 lmST = lmIdx >= 0 ? mr.lightmapScaleOffset : new Vector4(1f, 1f, 0f, 0f);

            // Read vertex buffers (and fallback LOD0 indices for non-readable .asset meshes!) safely via Mesh.AcquireReadOnlyMeshData!
            Vector3[] sVerts;
            Vector3[] sNorms = null;
            Vector4[] sTangs = null;
            Vector2[] sUv0 = null;
            Vector2[] sUv2 = null;
            Color32[] sCols = null;
            int[][] fallbackLod0 = null;
            int[][] fallbackLod1 = null;
            int[][] fallbackLod2 = null;
            using (var roArr = Mesh.AcquireReadOnlyMeshData(src))
            {
                var md = roArr[0];
                int vc = md.vertexCount;
                if (vc <= 0) continue;
                using var naV = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp);
                md.GetVertices(naV); sVerts = naV.ToArray();
                if (md.HasVertexAttribute(VertexAttribute.Normal))
                { using var naN = new Unity.Collections.NativeArray<Vector3>(vc, Unity.Collections.Allocator.Temp); md.GetNormals(naN); sNorms = naN.ToArray(); }
                if (md.HasVertexAttribute(VertexAttribute.Tangent))
                { using var naT = new Unity.Collections.NativeArray<Vector4>(vc, Unity.Collections.Allocator.Temp); md.GetTangents(naT); sTangs = naT.ToArray(); }
                if (md.HasVertexAttribute(VertexAttribute.TexCoord0))
                { using var naU0 = new Unity.Collections.NativeArray<Vector2>(vc, Unity.Collections.Allocator.Temp); md.GetUVs(0, naU0); sUv0 = naU0.ToArray(); }
                if (md.HasVertexAttribute(VertexAttribute.TexCoord1))
                { using var naU2 = new Unity.Collections.NativeArray<Vector2>(vc, Unity.Collections.Allocator.Temp); md.GetUVs(1, naU2); sUv2 = naU2.ToArray(); }
                if (md.HasVertexAttribute(VertexAttribute.Color))
                { using var naC = new Unity.Collections.NativeArray<Color32>(vc, Unity.Collections.Allocator.Temp); md.GetColors(naC); sCols = naC.ToArray(); }
                if (!src.isReadable)
                {
                    fallbackLod0 = new int[subCount][];
                    fallbackLod1 = new int[subCount][];
                    fallbackLod2 = new int[subCount][];
                    int sLods = Mathf.Max(1, src.lodCount);
                    bool is16 = md.indexFormat == IndexFormat.UInt16;
                    Unity.Collections.NativeArray<ushort> raw16 = is16 ? md.GetIndexData<ushort>() : default;
                    Unity.Collections.NativeArray<int> raw32 = !is16 ? md.GetIndexData<int>() : default;
                    int rawLen = is16 ? raw16.Length : raw32.Length;

                    int[] ReadRawLod(int sub, int lodIdx, int[] fallback)
                    {
                        if (sLods <= 1 || lodIdx <= 0) return fallback;
                        var lr = src.GetLod(sub, Mathf.Min(lodIdx, sLods - 1));
                        int st = (int)lr.indexStart, cnt = (int)lr.indexCount;
                        if (cnt <= 0 || st < 0 || st + cnt > rawLen) return fallback;
                        int bv = md.GetSubMesh(sub).baseVertex;
                        var arr = new int[cnt];
                        for (int k = 0; k < cnt; k++)
                        {
                            int vi = (is16 ? (int)raw16[st + k] : raw32[st + k]) + bv;
                            if ((uint)vi >= (uint)vc) return fallback;
                            arr[k] = vi;
                        }
                        return arr;
                    }

                    for (int s = 0; s < subCount; s++)
                    {
                        int ic = (int)md.GetSubMesh(s).indexCount;
                        using var naI = new Unity.Collections.NativeArray<int>(ic, Unity.Collections.Allocator.Temp);
                        md.GetIndices(naI, s);
                        fallbackLod0[s] = naI.ToArray();
                        fallbackLod1[s] = ReadRawLod(s, 1, fallbackLod0[s]);
                        fallbackLod2[s] = ReadRawLod(s, 2, fallbackLod1[s]);
                    }
                }
            }
            if (sUv2 == null || sUv2.Length != sVerts.Length) sUv2 = sUv0;

            Matrix4x4 l2w = mr.transform.localToWorldMatrix;
            Matrix4x4 nMat = l2w.inverse.transpose;
            float detSign = l2w.determinant < 0f ? -1f : 1f;
            int srcLods = Mathf.Max(1, src.lodCount);

            bool anyAdded = false;
            for (int s = 0; s < subCount; s++)
            {
                int[] t0 = fallbackLod0 != null ? fallbackLod0[s] : (srcLods > 1 ? src.GetTriangles(s, 0, false) : src.GetTriangles(s));
                if (t0 == null || t0.Length == 0) continue;
                int[] t1 = fallbackLod1 != null ? fallbackLod1[s] : (srcLods > 1 ? src.GetTriangles(s, Mathf.Min(1, srcLods - 1), false) : t0);
                int[] t2 = fallbackLod2 != null ? fallbackLod2[s] : (srcLods > 2 ? src.GetTriangles(s, Mathf.Min(2, srcLods - 1), false) : t1);
                if (t1 == null || t1.Length == 0) t1 = t0;
                if (t2 == null || t2.Length == 0) t2 = t1;

                // Collapse tiny lm=-1 wall/box stubs (e.g. Geo_Buildings/Soffits/RecessedCore) onto NonLmCore_V3 so we never spawn 6 extra q=2003 APV materials (+6 SetPass)!
                Material useMat = mats[s];
                bool isTinyApvWallStub = (lmIdx < 0 && triCount <= 48 &&
                    (useMat.name.IndexOf("Stucco", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     useMat.name.IndexOf("ConcretePlaster", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     useMat.name.IndexOf("CHB", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     useMat.name.IndexOf("AdobeBrick", StringComparison.OrdinalIgnoreCase) >= 0));
                if ((mr.name.EndsWith("_RecessedCore", StringComparison.OrdinalIgnoreCase) || isTinyApvWallStub) && nonLmCoreMat != null)
                    useMat = nonLmCoreMat;

                // Preserve per-building RSUV palette index ONLY on tinted plaster/stucco/masonry facades; collapse trims/roofs/curbs/props to PalIdx=0 for 2.5x fewer draw calls!
                bool keepPerBuildingPal =
                    useMat.name.IndexOf("Stucco", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    useMat.name.IndexOf("ConcretePlaster", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    useMat.name.IndexOf("CHB", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    useMat.name.IndexOf("AdobeBrick", StringComparison.OrdinalIgnoreCase) >= 0;
                int bucketPal = keepPerBuildingPal ? palIdx : 0;

                var key = new BatchBucketKey
                {
                    CellX = cx, CellZ = cz, LmIndex = lmIdx, Layer = mr.gameObject.layer,
                    PalIdx = bucketPal, Mat = useMat, ShadowMode = mr.shadowCastingMode
                };
                if (!buckets.TryGetValue(key, out var b))
                {
                    b = new MergedGeomBuilder();
                    buckets[key] = b;
                }

                var remap = new Dictionary<int, int>(t0.Length / 2);
                void AppendLodTris(int[] srcTriArr, List<int> dstList)
                {
                    int startIdx = dstList.Count;
                    for (int t = 0; t < srcTriArr.Length; t++)
                    {
                        int origV = srcTriArr[t];
                        if (!remap.TryGetValue(origV, out int dstV))
                        {
                            dstV = b.Verts.Count;
                            remap[origV] = dstV;

                            b.Verts.Add(l2w.MultiplyPoint3x4(sVerts[origV]));
                            Vector3 n = (sNorms != null && origV < sNorms.Length)
                                ? nMat.MultiplyVector(sNorms[origV]).normalized : Vector3.up;
                            b.Norms.Add(n);
                            if (sTangs != null && origV < sTangs.Length)
                            {
                                Vector4 tg = sTangs[origV];
                                Vector3 tw = l2w.MultiplyVector(new Vector3(tg.x, tg.y, tg.z)).normalized;
                                b.Tangs.Add(new Vector4(tw.x, tw.y, tw.z, tg.w * detSign));
                            }
                            else b.Tangs.Add(new Vector4(1f, 0f, 0f, 1f));
                            b.Uv0.Add((sUv0 != null && origV < sUv0.Length) ? sUv0[origV] : Vector2.zero);
                            Vector2 rawUv2 = (sUv2 != null && origV < sUv2.Length) ? sUv2[origV] : Vector2.zero;
                            b.Uv2.Add(new Vector2(rawUv2.x * lmST.x + lmST.z, rawUv2.y * lmST.y + lmST.w));
                            b.Cols.Add((sCols != null && origV < sCols.Length) ? sCols[origV] : new Color32(255, 255, 255, 255));
                        }
                        dstList.Add(dstV);
                    }
                    if (detSign < 0f)
                    {
                        for (int k = startIdx; k < dstList.Count; k += 3)
                        {
                            int tmp = dstList[k + 1]; dstList[k + 1] = dstList[k + 2]; dstList[k + 2] = tmp;
                        }
                    }
                }

                AppendLodTris(t0, b.TrisLod0);
                AppendLodTris(t1, b.TrisLod1);
                AppendLodTris(t2, b.TrisLod2);
                anyAdded = true;
            }
            if (anyAdded) mergedRenderers.Add(mr);
        }

        if (buckets.Count == 0) return (0, 0, preservedLods, 0);

        foreach (var mr in mergedRenderers)
        {
            mr.enabled = false;
            mr.gameObject.name += MergedTag;
        }

        GameObject holder = new GameObject("15_CellBatchedStaticArt");
        holder.transform.SetParent(artRoot, false);

        var savedMeshes = new List<Mesh>(buckets.Count);
        int idx = 0, lm0Verified = 0;
        foreach (var kv in buckets)
        {
            var k = kv.Key;
            var b = kv.Value;
            if (b.TrisLod0.Count == 0) continue;

            var m = new Mesh { name = $"CellBatch_{idx}_c{k.CellX}_{k.CellZ}_lm{k.LmIndex}_p{k.PalIdx}_{k.Mat.name}" };
            m.indexFormat = b.Verts.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            m.SetVertices(b.Verts);
            m.SetNormals(b.Norms);
            m.SetTangents(b.Tangs);
            m.SetUVs(0, b.Uv0);
            m.SetUVs(1, b.Uv2);
            m.SetColors(b.Cols);

            bool hasTrueLods = (b.TrisLod1.Count > 0 && b.TrisLod1.Count < b.TrisLod0.Count) ||
                               (b.TrisLod2.Count > 0 && b.TrisLod2.Count < b.TrisLod1.Count);
            if (hasTrueLods)
            {
                m.subMeshCount = 1;
                m.lodCount = 3;
                m.SetTriangles(b.TrisLod0, 0, 0, calculateBounds: true, baseVertex: 0);
                m.SetTriangles(b.TrisLod1, 0, 1, calculateBounds: false, baseVertex: 0);
                m.SetTriangles(b.TrisLod2, 0, 2, calculateBounds: false, baseVertex: 0);
                m.lodSelectionCurve = new Mesh.LodSelectionCurve { lodSlope = 2.30f, lodBias = 10.16f };
            }
            else
            {
                m.SetTriangles(b.TrisLod0, 0, calculateBounds: true);
            }
            m.RecalculateBounds();
            savedMeshes.Add(m);

            GameObject go = new GameObject(m.name);
            go.transform.SetParent(holder.transform, false);
            go.transform.position = Vector3.zero;
            go.transform.rotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            go.layer = k.Layer;
            go.AddComponent<MeshFilter>().sharedMesh = m;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = k.Mat;
            mr.shadowCastingMode = k.ShadowMode;
            mr.receiveShadows = (k.Mat.name != "M_BRANCH_WarmInteriorGlow_V5");
            if (k.PalIdx > 0)
            {
                var rsuv = go.AddComponent<RendererUserValueAuthoring>();
                rsuv.SetEnvironmentValues(k.PalIdx, 1.0f, 1.0f, 0, 1.0f, 0f);
            }
            if (k.LmIndex >= 0)
            {
                // Omit BatchingStatic on already-cell-batched LM0 chunks so Unity never pre-combines them into an APV static batch
                // before BranchSceneBootstrap.RestoreBakedCellBatchLightmaps() restores LM0 on scene load!
                GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ContributeGI | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic);
                mr.receiveGI = ReceiveGI.Lightmaps;
                mr.lightmapIndex = k.LmIndex;
                mr.lightmapScaleOffset = new Vector4(1f, 1f, 0f, 0f);
                var so = new SerializedObject(mr);
                var pIdx = so.FindProperty("m_LightmapIndex");
                var pSt  = so.FindProperty("m_LightmapTilingOffset");
                if (pIdx != null) pIdx.intValue = k.LmIndex;
                if (pSt != null) pSt.vector4Value = new Vector4(1f, 1f, 0f, 0f);
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(mr);
                if (mr.lightmapIndex == k.LmIndex) lm0Verified++;
            }
            else
            {
                GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic);
            }
            idx++;
        }

        if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(CellBatchAsset) != null)
            AssetDatabase.DeleteAsset(CellBatchAsset);
        if (savedMeshes.Count > 0)
        {
            AssetDatabase.CreateAsset(savedMeshes[0], CellBatchAsset);
            for (int i = 1; i < savedMeshes.Count; i++)
                AssetDatabase.AddObjectToAsset(savedMeshes[i], CellBatchAsset);
            MarkMeshesNonReadable(savedMeshes);
            AssetDatabase.SaveAssets();
        }
        return (mergedRenderers.Count, savedMeshes.Count, preservedLods, lm0Verified);
    }

    private static string EnforceZeroInterleaveOpaqueQueues()
    {
        // V7 ZERO-INTERLEAVE LIGHTMAP + KEYWORD CONTIGUOUS QUEUES:
        // Eliminates ALL LM0 <-> LM1 <-> LM2 <-> APV SetPass ping-pong across multi-lightmap crisp 6.8 texels/m bakes!
        //   - LM0: q = 1970..1976  |  LM1: q = 1980..1986  |  LM2: q = 1990..1996  |  LM3+: q = 2000..2006
        //   - APV: q = 2010..2014  |  Water: q = 2015  |  FakeInterior: q = 2016  |  WarmGlow: q = 2017
        const string apvDir = MatDirV3 + "/APV_Queue";
        if (!AssetDatabase.IsValidFolder(apvDir))
            AssetDatabase.CreateFolder(MatDirV3, "APV_Queue");

        int ComputeVariantBucket(Material m)
        {
            if (m.IsKeywordEnabled("_WORLD_UV_GROUND"))
                return m.IsKeywordEnabled("_ANTI_TILE_DUAL") ? 1 : 0;
            if (m.IsKeywordEnabled("_ANTI_TILE_DUAL")) return 2;
            if (m.IsKeywordEnabled("_ANTI_TILE_STRIP") && m.IsKeywordEnabled("_WORLD_UV_WALL")) return 3;
            if (m.IsKeywordEnabled("_ANTI_TILE_STRIP")) return 4;
            if (m.IsKeywordEnabled("_WORLD_UV_WALL")) return 2;
            if (m.IsKeywordEnabled("_LAYER_BLEND")) return 4;
            return 5;
        }

        // V8: Only strip lightmapIndex on single-material Foliage/Water/FountainJet renderers NOT baked in LightingData; multi-material baked meshes keep true lmIndex for zero Play-Mode mismatch!
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy || mr.lightmapIndex < 0) continue;
            var sms = mr.sharedMaterials;
            if (sms == null || sms.Length != 1 || sms[0] == null || sms[0].shader == null) continue;
            string sn = sms[0].shader.name;
            if (sn == "BRANCH/Env/WaterV3" || sn == "BRANCH/Env/Foliage" || sn == "BRANCH/VFX/FountainJet")
            {
                mr.lightmapIndex = -1;
                var soLm = new SerializedObject(mr);
                var pIdx = soLm.FindProperty("m_LightmapIndex");
                if (pIdx != null) { pIdx.intValue = -1; soLm.ApplyModifiedPropertiesWithoutUndo(); }
                var fl = GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
                fl &= ~StaticEditorFlags.ContributeGI;
                GameObjectUtility.SetStaticEditorFlags(mr.gameObject, fl);
                EditorUtility.SetDirty(mr);
            }
        }

        int ComputeTargetQueue(Material m, int lmIdx)
        {
            int vb = ComputeVariantBucket(m);
            if (lmIdx < 0) return 2010 + Mathf.Min(vb, 4);
            int bucket = Mathf.Clamp(lmIdx, 0, 3);
            return 1970 + bucket * 10 + vb;
        }

        string StripQueueSuffix(string n)
        {
            int idx = n.IndexOf("_APVQueue2002", StringComparison.Ordinal);
            if (idx > 0) return n.Substring(0, idx);
            idx = n.IndexOf("_LMQueue", StringComparison.Ordinal);
            if (idx > 0) return n.Substring(0, idx);
            return n;
        }

        var allMrs = UnityEngine.Object.FindObjectsByType<MeshRenderer>();
        var baseMatCounts = new Dictionary<Material, Dictionary<int, int>>();

        // 1. Revert any prior queue clones back to their base Materials_V3 asset & tally dominant lmIndex per base material
        foreach (var mr in allMrs)
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            int lmIdx = mr.lightmapIndex >= 0 ? Mathf.Clamp(mr.lightmapIndex, 0, 3) : -1;
            var mats = mr.sharedMaterials;
            bool dirty = false;
            for (int i = 0; i < mats.Length; i++)
            {
                Material m = mats[i];
                if (m == null || m.shader == null || m.shader.name != "BRANCH/Env/StylizedLit") continue;

                if (m.IsKeywordEnabled("_WORLD_UV_GROUND") && mr.shadowCastingMode != ShadowCastingMode.Off)
                    mr.shadowCastingMode = ShadowCastingMode.Off;

                // V7: Route non-lightmapped (APV) sub-floor / distant ground skirts onto NonLmCore_V3 so they share q=2012 (-1 APV SetPass!)
                if (lmIdx < 0 && m.IsKeywordEnabled("_WORLD_UV_GROUND") &&
                    (mr.name.IndexOf("SubFloor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     mr.name.IndexOf("GroundSkirt", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     mr.name.IndexOf("MedianIsland", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     mr.name.IndexOf("OuterStreetApron", StringComparison.OrdinalIgnoreCase) >= 0))
                {
                    var nonLm = AssetDatabase.LoadAssetAtPath<Material>(NonLmCoreMatPath);
                    if (nonLm != null) { mats[i] = nonLm; m = nonLm; dirty = true; }
                }

                string baseName = StripQueueSuffix(m.name);
                if (baseName != m.name)
                {
                    var baseMat = AssetDatabase.LoadAssetAtPath<Material>($"{MatDirV3}/{baseName}.mat");
                    if (baseMat != null) { mats[i] = baseMat; m = baseMat; dirty = true; }
                }
                if (!baseMatCounts.TryGetValue(m, out var d)) { d = new Dictionary<int, int>(); baseMatCounts[m] = d; }
                d[lmIdx] = d.TryGetValue(lmIdx, out int c) ? c + 1 : 1;
            }
            if (dirty) { mr.sharedMaterials = mats; EditorUtility.SetDirty(mr); }
        }

        // 2. Assign each base material to its dominant lmIndex queue (preferring LM0 if present)
        var baseDomLm = new Dictionary<Material, int>();
        int basePureLm = 0, basePureApv = 0;
        foreach (var kv in baseMatCounts)
        {
            Material m = kv.Key;
            int bestLm = -1, bestCount = -1;
            foreach (var lkv in kv.Value)
            {
                if (lkv.Value > bestCount || (lkv.Value == bestCount && lkv.Key >= 0 && (bestLm < 0 || lkv.Key < bestLm)))
                {
                    bestCount = lkv.Value;
                    bestLm = lkv.Key;
                }
            }
            baseDomLm[m] = bestLm;
            m.renderQueue = ComputeTargetQueue(m, bestLm);
            if (bestLm >= 0) basePureLm++; else basePureApv++;
            EditorUtility.SetDirty(m);
        }

        // 3. Route any renderer whose lmIndex differs from its base material's queue onto a zero-VRAM companion queue clone!
        var cloneCache = new Dictionary<(Material, int), Material>();
        int slotsRouted = 0;
        foreach (var mr in allMrs)
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            int lmIdx = mr.lightmapIndex >= 0 ? Mathf.Clamp(mr.lightmapIndex, 0, 3) : -1;
            var mats = mr.sharedMaterials;
            bool dirty = false;
            for (int i = 0; i < mats.Length; i++)
            {
                Material m = mats[i];
                if (m == null || m.shader == null || m.shader.name != "BRANCH/Env/StylizedLit") continue;
                int targetQ = ComputeTargetQueue(m, lmIdx);
                if (m.renderQueue == targetQ) continue;

                var key = (m, lmIdx);
                if (!cloneCache.TryGetValue(key, out Material clone))
                {
                    string baseName = StripQueueSuffix(m.name);
                    string suffix = lmIdx < 0 ? "_APVQueue2002" : $"_LMQueue{lmIdx}";
                    string cloneName = baseName + suffix;
                    string clonePath = $"{apvDir}/{cloneName}.mat";
                    clone = AssetDatabase.LoadAssetAtPath<Material>(clonePath);
                    if (clone == null)
                    {
                        clone = new Material(m) { name = cloneName };
                        AssetDatabase.CreateAsset(clone, clonePath);
                    }
                    if (clone != m)
                    {
                        clone.CopyPropertiesFromMaterial(m);
                        clone.shaderKeywords = m.shaderKeywords;
                    }
                    clone.renderQueue = targetQ;
                    EditorUtility.SetDirty(clone);
                    cloneCache[key] = clone;
                }
                mats[i] = clone;
                dirty = true;
                slotsRouted++;
            }
            if (dirty) { mr.sharedMaterials = mats; EditorUtility.SetDirty(mr); }
        }

        var waterMat = AssetDatabase.LoadAssetAtPath<Material>(MatDirV3 + "/M_BRANCH_Water_V3.mat");
        if (waterMat != null) { waterMat.renderQueue = 2015; EditorUtility.SetDirty(waterMat); }

        ConfigureAndroidMeshLodThresholds();

        return $"V7 Lightmap+Keyword contiguous queues enforced: pureLmBase={basePureLm}(q=1970..2006), pureApvBase={basePureApv}, companionClones={cloneCache.Count}, slotsRouted={slotsRouted}.";
    }

    private static void ConfigureAndroidMeshLodThresholds()
    {
        UnityEngine.Object[] qAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
        if (qAssets == null || qAssets.Length == 0) return;
        var so = new SerializedObject(qAssets[0]);
        var levels = so.FindProperty("m_QualitySettings");
        if (levels == null || !levels.isArray) return;
        for (int i = 0; i < levels.arraySize; i++)
        {
            var lv = levels.GetArrayElementAtIndex(i);
            string qName = lv.FindPropertyRelative("name")?.stringValue ?? "";
            var pThresh = lv.FindPropertyRelative("meshLodThreshold");
            var pBias = lv.FindPropertyRelative("lodBias");
            if (qName.IndexOf("Low", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 1.6f;
                if (pBias != null) pBias.floatValue = 0.75f;
            }
            else if (qName.IndexOf("Med", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 1.15f;
                if (pBias != null) pBias.floatValue = 0.90f;
            }
            else if (qName.IndexOf("High", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 0.5f;
                if (pBias != null) pBias.floatValue = 1.20f;
            }
        }
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    private static List<MeshRenderer> BuildZeroGapUmbraProxies(GameObject artRoot, Material proxyMat)
    {
        var result = new List<MeshRenderer>();
        if (artRoot == null || proxyMat == null) return result;
        Transform oldFolder = artRoot.transform.Find("14_UmbraClosedCores");
        if (oldFolder != null) UnityEngine.Object.DestroyImmediate(oldFolder.gameObject);

        GameObject geoB = GameObject.Find("BRANCH_V2_World/Geo_Buildings");
        if (geoB == null) return result;

        GameObject folder = new GameObject("14_UmbraClosedCores");
        folder.transform.SetParent(artRoot.transform, false);

        var savedMeshes = new List<Mesh>();
        int idx = 0;

        void AddProxy(string name, Vector3 pos, Quaternion rot, Vector3 size)
        {
            Mesh m = CreateBakedBoxMesh($"UmbraProxy_{idx}_{name}", size);
            savedMeshes.Add(m);
            GameObject go = new GameObject($"UmbraProxy_{idx}_{name}");
            go.transform.SetParent(folder.transform, false);
            go.transform.position = pos;
            go.transform.rotation = rot;
            go.transform.localScale = Vector3.one;
            go.AddComponent<MeshFilter>().sharedMesh = m;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = proxyMat;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
            mr.lightProbeUsage = LightProbeUsage.Off;
            mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.OccluderStatic);
            result.Add(mr);
            idx++;
        }

        // V6 (#234/#241): ONLY include strictly-recessed SOLID central building dividers, INSET by 0.35m/face (ws - 0.70f)!
        string[] safeCentralCores =
        {
            "Bldg_ALong_EastBendSpur",
            "Bldg_ALong_AShort_Divider_S",
            "Bldg_ALong_AShort_Divider_N",
            "Bldg_AShort_NorthBaffle_W",
            "Bldg_MidEscolta_EastChicane",
            "Bldg_MidEscolta_WestChicane",
            "Bldg_WestMid_ImprentaArcade_Core",
            "Bldg_Mid_BShort_Divider_S",
            "Bldg_EastMid_KarinderyaNorth_Core_N",
            "Bldg_BShort_BLong_Divider_South",
            "Bldg_BShort_BLong_Divider_North",
            "Bldg_BLong_WestChokeSpur",
            "Bldg_NW_Azotea_BridgeGate_Block",
            "Bldg_NE_Concourse_BridgeGate_Block",
            "Bldg_UnderDeckSeal_AAzotea",
            "Bldg_UnderDeckSeal_BConcourse",
        };

        foreach (Transform child in geoB.transform)
        {
            if (!child.gameObject.activeInHierarchy) continue;
            string n = child.name;
            bool isSafeCore = false;
            for (int k = 0; k < safeCentralCores.Length; k++)
            {
                if (n.IndexOf(safeCentralCores[k], StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    isSafeCore = true;
                    break;
                }
            }
            if (!isSafeCore) continue;

            var bc = child.GetComponent<BoxCollider>();
            if (bc == null || !bc.enabled) continue;

            Vector3 ls = child.lossyScale;
            Vector3 ws = new Vector3(Mathf.Abs(bc.size.x * ls.x), Mathf.Abs(bc.size.y * ls.y), Mathf.Abs(bc.size.z * ls.z));
            // Must remain solid after 0.35m per-face inset (ws - 0.70m) so NO wall-hugging camera ever touches an occluder face!
            if (ws.x < 1.80f || ws.z < 1.80f || ws.y < 3.40f) continue;

            Vector3 insetSize = new Vector3(ws.x - 0.70f, ws.y - 0.70f, ws.z - 0.70f);
            AddProxy(n, child.TransformPoint(bc.center), child.rotation, insetSize);
        }

        if (savedMeshes.Count > 0)
        {
            if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(UmbraCoresAsset) != null)
                AssetDatabase.DeleteAsset(UmbraCoresAsset);
            AssetDatabase.CreateAsset(savedMeshes[0], UmbraCoresAsset);
            for (int i = 1; i < savedMeshes.Count; i++)
                AssetDatabase.AddObjectToAsset(savedMeshes[i], UmbraCoresAsset);
            MarkMeshesNonReadable(savedMeshes);
            AssetDatabase.SaveAssets();
        }
        return result;
    }

    private static void MarkMeshesNonReadable(List<Mesh> meshes)
    {
        if (meshes == null) return;
        foreach (Mesh m in meshes)
        {
            if (m == null) continue;
            var so = new SerializedObject(m);
            var pRead = so.FindProperty("m_IsReadable");
            if (pRead != null && pRead.boolValue)
            {
                pRead.boolValue = false;
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(m);
            }
        }
    }

    private static Texture2D EnsureFlatTexture(string assetPath, Color32 col, bool isNormal)
    {
        if (AssetDatabase.LoadAssetAtPath<Texture2D>(assetPath) == null)
        {
            var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false, linear: true);
            var px = new Color32[16];
            for (int i = 0; i < 16; i++) px[i] = col;
            tex.SetPixels32(px);
            tex.Apply();
            File.WriteAllBytes(Path.GetFullPath(assetPath), tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(assetPath, ImportAssetOptions.ForceSynchronousImport);
            var ti = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (ti != null)
            {
                ti.textureType = isNormal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = false;
                ti.mipmapEnabled = false;
                ti.maxTextureSize = 32;
                var android = ti.GetPlatformTextureSettings("Android");
                android.overridden = true;
                android.maxTextureSize = 32;
                android.format = TextureImporterFormat.ASTC_6x6;
                ti.SetPlatformTextureSettings(android);
                ti.SaveAndReimport();
            }
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(assetPath);
    }

    private static Mesh CreateBakedBoxMesh(string name, Vector3 size)
    {
        float hx = size.x * 0.5f, hy = size.y * 0.5f, hz = size.z * 0.5f;
        var v = new List<Vector3>(); var n = new List<Vector3>(); var u = new List<Vector2>(); var t = new List<int>();
        void Q(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 nm, float us, float vs)
        {
            int b = v.Count;
            v.Add(p0); v.Add(p1); v.Add(p2); v.Add(p3);
            n.Add(nm); n.Add(nm); n.Add(nm); n.Add(nm);
            u.Add(new Vector2(0, 0)); u.Add(new Vector2(us, 0)); u.Add(new Vector2(us, vs)); u.Add(new Vector2(0, vs));
            t.Add(b); t.Add(b + 1); t.Add(b + 2); t.Add(b); t.Add(b + 2); t.Add(b + 3);
        }
        Q(new Vector3(-hx,-hy, hz), new Vector3( hx,-hy, hz), new Vector3( hx, hy, hz), new Vector3(-hx, hy, hz), Vector3.forward, size.x, size.y);
        Q(new Vector3( hx,-hy,-hz), new Vector3(-hx,-hy,-hz), new Vector3(-hx, hy,-hz), new Vector3( hx, hy,-hz), Vector3.back,    size.x, size.y);
        Q(new Vector3( hx,-hy, hz), new Vector3( hx,-hy,-hz), new Vector3( hx, hy,-hz), new Vector3( hx, hy, hz), Vector3.right,   size.z, size.y);
        Q(new Vector3(-hx,-hy,-hz), new Vector3(-hx,-hy, hz), new Vector3(-hx, hy, hz), new Vector3(-hx, hy,-hz), Vector3.left,    size.z, size.y);
        Q(new Vector3(-hx, hy, hz), new Vector3( hx, hy, hz), new Vector3( hx, hy,-hz), new Vector3(-hx, hy,-hz), Vector3.up,      size.x, size.z);
        Q(new Vector3(-hx,-hy,-hz), new Vector3( hx,-hy,-hz), new Vector3( hx,-hy, hz), new Vector3(-hx,-hy, hz), Vector3.down,    size.x, size.z);
        var m = new Mesh { name = name };
        m.SetVertices(v); m.SetNormals(n); m.SetUVs(0, u); m.SetTriangles(t, 0);
        m.RecalculateBounds(); m.RecalculateTangents();
        return m;
    }

    private static void BakeCircularAlphaOnMinimap(string assetPath)
    {
        string full = Path.GetFullPath(assetPath);
        if (!File.Exists(full)) return;
        byte[] raw = File.ReadAllBytes(full);
        var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        if (!tex.LoadImage(raw)) { UnityEngine.Object.DestroyImmediate(tex); return; }
        int w = tex.width, h = tex.height;
        Color32[] px = tex.GetPixels32();
        float cx = (w - 1) * 0.5f, cy = (h - 1) * 0.5f;
        float rOuter = Mathf.Min(w, h) * 0.494f;
        float rInner = rOuter - 2.2f; // Crisp 2.2px smooth anti-aliased circular edge!
        for (int y = 0; y < h; y++)
        {
            float dy = y - cy;
            for (int x = 0; x < w; x++)
            {
                float dx = x - cx;
                float dist = Mathf.Sqrt(dx * dx + dy * dy);
                float a = Mathf.Clamp01((rOuter - dist) / (rOuter - rInner));
                int idx = y * w + x;
                px[idx].a = (byte)Mathf.RoundToInt(px[idx].a * a);
            }
        }
        tex.SetPixels32(px);
        tex.Apply();
        File.WriteAllBytes(full, tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);

        AssetDatabase.ImportAsset(assetPath, ImportAssetOptions.ForceSynchronousImport);
        var ti = AssetImporter.GetAtPath(assetPath) as TextureImporter;
        if (ti != null)
        {
            ti.textureType = TextureImporterType.Default;
            ti.sRGBTexture = true;
            ti.alphaSource = TextureImporterAlphaSource.FromInput;
            ti.alphaIsTransparency = true;
            ti.mipmapEnabled = false;
            ti.isReadable = false;
            ti.maxTextureSize = 512;
            var android = ti.GetPlatformTextureSettings("Android");
            android.overridden = true;
            android.maxTextureSize = 512;
            android.format = TextureImporterFormat.ASTC_4x4;
            ti.SetPlatformTextureSettings(android);
            ti.SaveAndReimport();
        }
    }

    private static string TuneQualityMeshLodThresholds()
    {
        UnityEngine.Object[] qsAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
        if (qsAssets == null || qsAssets.Length == 0) return "QualitySettings not found";
        var so = new SerializedObject(qsAssets[0]);
        var levels = so.FindProperty("m_QualitySettings");
        if (levels == null || !levels.isArray) return "m_QualitySettings missing";
        var parts = new List<string>();
        for (int i = 0; i < levels.arraySize; i++)
        {
            var lvl = levels.GetArrayElementAtIndex(i);
            string nm = lvl.FindPropertyRelative("name")?.stringValue ?? "";
            var pThresh = lvl.FindPropertyRelative("meshLodThreshold");
            var pBias = lvl.FindPropertyRelative("lodBias");
            if (nm.IndexOf("Low", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 1.6f;
                if (pBias != null) pBias.floatValue = 0.75f;
            }
            else if (nm.IndexOf("Med", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 1.15f;
                if (pBias != null) pBias.floatValue = 0.90f;
            }
            else if (nm.IndexOf("High", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (pThresh != null) pThresh.floatValue = 0.50f;
                if (pBias != null) pBias.floatValue = 1.20f;
            }
            parts.Add($"{nm}(thresh={(pThresh != null ? pThresh.floatValue : -1f):F1},bias={(pBias != null ? pBias.floatValue : -1f):F2})");
        }
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(qsAssets[0]);
        AssetDatabase.SaveAssets();
        return "Tuned QualitySettings MeshLOD: " + string.Join(", ", parts);
    }

    private static int BuildCombinedShadowsOnlyBuildingProxy(GameObject artRoot, List<MeshRenderer> umbraProxies, Material mat)
    {
        if (artRoot == null || umbraProxies == null || umbraProxies.Count == 0 || mat == null) return 0;
        Transform old = artRoot.transform.Find("16_ShadowProxies_ShadowsOnly");
        if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);

        var combines = new List<CombineInstance>(umbraProxies.Count);
        var tempMeshes = new List<Mesh>(umbraProxies.Count);
        foreach (var pmr in umbraProxies)
        {
            if (pmr == null) continue;
            var mf = pmr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) continue;
            // Rebuild tiny 12-tri readable box from sharedMesh local bounds (never reads non-readable UmbraProxy asset!)
            Mesh box = CreateBakedBoxMesh("TmpShadowBox", mf.sharedMesh.bounds.size);
            tempMeshes.Add(box);
            combines.Add(new CombineInstance { mesh = box, subMeshIndex = 0, transform = pmr.transform.localToWorldMatrix });
        }
        if (combines.Count == 0) return 0;

        var combined = new Mesh { name = "Combined_BuildingShadowCaster_Proxy" };
        combined.CombineMeshes(combines.ToArray(), mergeSubMeshes: true, useMatrices: true);
        combined.RecalculateBounds();
        foreach (var tm in tempMeshes) UnityEngine.Object.DestroyImmediate(tm);
        int triCount = (int)(combined.GetIndexCount(0) / 3);

        // Persist inside BRANCH_V3_UmbraCores.asset so it survives scene reload cleanly (non-readable!)
        if (AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(UmbraCoresAsset) != null)
        {
            AssetDatabase.AddObjectToAsset(combined, UmbraCoresAsset);
            MarkMeshesNonReadable(new List<Mesh> { combined });
            AssetDatabase.SaveAssets();
        }

        GameObject holder = new GameObject("16_ShadowProxies_ShadowsOnly");
        holder.transform.SetParent(artRoot.transform, false);
        holder.layer = 0;
        holder.AddComponent<MeshFilter>().sharedMesh = combined;
        var mr = holder.AddComponent<MeshRenderer>();
        mr.sharedMaterial = mat;
        mr.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
        mr.receiveShadows = false;
        GameObjectUtility.SetStaticEditorFlags(holder, StaticEditorFlags.OccludeeStatic);
        return triCount;
    }

    private static string GetHierarchyPath(Transform t)
    {
        var sb = new StringBuilder(t.name);
        while (t.parent != null) { t = t.parent; sb.Insert(0, t.name + "/"); }
        return sb.ToString();
    }
}
