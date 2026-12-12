// V6 Phase 4 Step 1:
// 1. Triggers AssetDatabase.Refresh() & reimports all new V6 textures, shaders, materials & FBXs.
// 2. Configures ModelImporter on all new *_V6.fbx meshes (MeshLOD 3-tier, vertex colors, bakeAxisConversion, non-readable, no anim/cam/light).
// 3. Binds T_Foliage_ManilaSmallLeaves_V6_BC & _N onto M_BRANCH_Foliage_SmallLeaf_V6.mat (_BumpScale=0.26), preserving Bougainvillea V3_BC on M_BRANCH_Foliage_V3.mat.
// 4. Verifies all V6 materials, shaders & FBXs loaded cleanly with 0 errors.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class ImportAndSyncV6Assets
{
    public static string RefreshOnly()
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        return "ASSET_DATABASE_REFRESHED";
    }

    public static string ConfigureAndVerify()
    {
        var sb = new StringBuilder();
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        // 1. Ensure clean ModelImporter settings on all new V6 FBXs (and updated V3/V4/V5 FBXs)
        string[] fbxDirs =
        {
            "Assets/_Project/Maps/BRANCH/Foundations_V5",
            "Assets/_Project/Maps/BRANCH/FoliageVista_V3",
            "Assets/_Project/Maps/BRANCH/Props_V3",
            "Assets/_Project/Maps/BRANCH/Landmarks_V3",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3"
        };
        int configuredFbx = 0, totalV6Fbx = 0;
        foreach (string guid in AssetDatabase.FindAssets("t:Model", fbxDirs))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            bool isV6 = p.IndexOf("_V6", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        p.IndexOf("V6_", StringComparison.OrdinalIgnoreCase) >= 0;
            if (!isV6) continue;
            totalV6Fbx++;
            var imp = AssetImporter.GetAtPath(p) as ModelImporter;
            if (imp == null) continue;
            bool isSignOrWeapon = p.IndexOf("Sign", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  p.IndexOf("Slingshot", StringComparison.OrdinalIgnoreCase) >= 0;
            bool dirty = false;
            if (imp.importAnimation) { imp.importAnimation = false; dirty = true; }
            if (imp.importCameras)   { imp.importCameras = false; dirty = true; }
            if (imp.importLights)    { imp.importLights = false; dirty = true; }
            if (!imp.bakeAxisConversion) { imp.bakeAxisConversion = true; dirty = true; }
            if (!imp.importVertexColors) { imp.importVertexColors = true; dirty = true; }
            if (imp.isReadable)      { imp.isReadable = false; dirty = true; }
            if (!isSignOrWeapon && !imp.generateMeshLods)
            {
                imp.generateMeshLods = true;
                imp.maximumMeshLod = 2;
                dirty = true;
            }
            if (dirty)
            {
                imp.SaveAndReimport();
                configuredFbx++;
            }
        }
        sb.AppendLine($"V6 FBXs discovered: {totalV6Fbx}, ModelImporter updated: {configuredFbx}.");

        // 2. Reimport T_Foliage_ManilaSmallLeaves_V6_{BC,N} so TextureImportRules.cs V6 ASTC 6x6 rule applies cleanly
        const string leafBcPath = "Assets/_Project/Maps/BRANCH/Textures_V3/T_Foliage_ManilaSmallLeaves_V6_BC.png";
        const string leafNPath  = "Assets/_Project/Maps/BRANCH/Textures_V3/T_Foliage_ManilaSmallLeaves_V6_N.png";
        if (File.Exists(leafBcPath)) AssetDatabase.ImportAsset(leafBcPath, ImportAssetOptions.ForceUpdate);
        if (File.Exists(leafNPath))  AssetDatabase.ImportAsset(leafNPath, ImportAssetOptions.ForceUpdate);

        // 3. Bind T_Foliage_ManilaSmallLeaves_V6_{BC,N} to M_BRANCH_Foliage_SmallLeaf_V6.mat
        const string leafMatPath = "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_Foliage_SmallLeaf_V6.mat";
        Material leafMat = AssetDatabase.LoadAssetAtPath<Material>(leafMatPath);
        Texture2D leafBc = AssetDatabase.LoadAssetAtPath<Texture2D>(leafBcPath);
        Texture2D leafN  = AssetDatabase.LoadAssetAtPath<Texture2D>(leafNPath);
        if (leafMat != null && leafBc != null && leafN != null)
        {
            leafMat.SetTexture("_BaseMap", leafBc);
            leafMat.SetTexture("_BumpMap", leafN);
            leafMat.SetFloat("_BumpScale", 0.26f);
            leafMat.EnableKeyword("_ALPHATEST_ON");
            EditorUtility.SetDirty(leafMat);
            sb.AppendLine($"Bound {leafBc.name} & {leafN.name} onto {leafMat.name} (_BumpScale=0.26).");
        }
        else
        {
            sb.AppendLine($"WARNING: Missing leaf binding! mat={leafMat != null}, bc={leafBc != null}, n={leafN != null}");
        }

        // Verify V6 BuyBarrier + FloorCrack + TreePlanterSoil + Foliage_V3 materials
        foreach (string mp in new[]
        {
            "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_BuyBarrier_V3.mat",
            "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_VFX_BuyBarrier_FloorCrack_V6.mat",
            "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_TreePlanterSoil_V6.mat",
            "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_Foliage_V3.mat",
            "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_Foliage_SmallLeaf_V6.mat"
        })
        {
            Material m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null) sb.AppendLine($"  MISSING MAT: {mp}");
            else sb.AppendLine($"  MAT OK: {m.name} | shader={m.shader?.name} | q={m.renderQueue} | baseTex={(m.HasProperty("_BaseMap") ? m.GetTexture("_BaseMap")?.name : "n/a")}");
        }

        // Verify key new V6 FBXs load cleanly
        string[] requiredFbx =
        {
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Weapon_GuavaSlingshot_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_2026_LRT1_UnfinishedTerminus_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_2026_LRT1_ShoringTower_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_2026_LRT1_RebarStarterPier_V6.fbx",
            "Assets/_Project/Maps/BRANCH/FoliageVista_V3/SM_Vista_2026_TowerCrane_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_1896_TranviaTrack_BuriedCurveEnd_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_1896_Tranvia_EstacionBufferStop_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx",
            "Assets/_Project/Maps/BRANCH/FoliageVista_V3/SM_Foliage_Tree_Acacia_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_TreePlanter_1896_StoneRing_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_TreePlanter_2026_ConcretePit_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_TreeSoilPatch_Organic_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Stair_AShort_SouthUp_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Stair_AShort_MidLink_Down_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Stair_AShort_ImprentaDown_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_AShort_Entresuelo_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Stair_BShort_MarketDown_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Stair_BShort_SiteBUp_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_BShort_SunkenGallery_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Cover_MidArcade_NorthDogleg_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_AShort_SouthVestibule_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_Imprenta_Elevated_V6.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Prop_V6_5LaneSigns_Kit.fbx"
        };
        int missing = 0;
        foreach (string f in requiredFbx)
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(f);
            if (go == null) { sb.AppendLine($"  MISSING FBX: {f}"); missing++; }
        }
        sb.AppendLine($"Required V6 FBX check: {requiredFbx.Length - missing}/{requiredFbx.Length} OK (missing={missing}).");

        AssetDatabase.SaveAssets();
        return sb.ToString();
    }
}
