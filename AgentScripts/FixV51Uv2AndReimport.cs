// V5.1 Pre-Pass:
// 1. Force-reimports @hero-props-artist's #213 SM_Prop_BambooScaffolding_4m_V3.fbx (preserving .meta GUID!).
// 2. Fixes P1-B 45-deg diagonal triangle lightmap UV2 seam root cause by enabling Unity planar chart generation
//    (generateSecondaryUV = true) on Foundations_V5 (12), CurbBullnose (6), EraSeam (1), TranviaTrack (4), and ASite Fountain (1).
// 3. Tunes M_BRANCH_VFX_LightShaft_V5.mat for gentle golden-hour visibility + creates shared M_BRANCH_WarmInteriorGlow_V5.mat (q=2007, 0 textures).

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Unity.Collections;
using UnityEditor;
using UnityEngine;

public static class FixV51Uv2AndReimport
{
    public static string Run()
    {
        var sb = new StringBuilder();

        // 1. Force-reimport updated BambooScaffolding FBX (#213 tarp clearance fix)
        const string bambooPath = "Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_BambooScaffolding_4m_V3.fbx";
        if (File.Exists(bambooPath))
        {
            AssetDatabase.ImportAsset(bambooPath, ImportAssetOptions.ForceUpdate);
            sb.AppendLine($"Reimported {bambooPath} (preserved .meta GUID).");
        }

        // 2. Fix broken per-triangle Blender UV2 splits on floors, curbs/sidewalks, tracks, foundations & fountain
        var targets = new List<string>();
        foreach (string g in AssetDatabase.FindAssets("t:Model", new[] { "Assets/_Project/Maps/BRANCH/Foundations_V5" }))
            targets.Add(AssetDatabase.GUIDToAssetPath(g));

        string[] extraPatterns = new[]
        {
            "SM_Street_CurbBullnose_",
            "SM_Street_EraSeam_",
            "SM_1896_TranviaTrack_",
            "SM_Hero_ASite_Fountain_"
        };
        foreach (string g in AssetDatabase.FindAssets("t:Model", new[] { "Assets/_Project/Maps/BRANCH/ModularKit_V3", "Assets/_Project/Maps/BRANCH/Landmarks_V3" }))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            string fn = Path.GetFileName(p);
            foreach (string pat in extraPatterns)
            {
                if (fn.StartsWith(pat, StringComparison.OrdinalIgnoreCase))
                {
                    targets.Add(p);
                    break;
                }
            }
        }

        int fixedUv2 = 0;
        foreach (string p in targets)
        {
            var imp = AssetImporter.GetAtPath(p) as ModelImporter;
            if (imp == null) continue;
            bool need = !imp.generateSecondaryUV || imp.secondaryUVMarginMethod != ModelImporterSecondaryUVMarginMethod.Calculate;
            imp.generateSecondaryUV = true;
            imp.secondaryUVHardAngle = 88f;
            imp.secondaryUVAngleDistortion = 8f;
            imp.secondaryUVAreaDistortion = 15f;
            imp.secondaryUVMarginMethod = ModelImporterSecondaryUVMarginMethod.Calculate;
            imp.secondaryUVMinLightmapResolution = 40f;
            imp.secondaryUVMinObjectScale = 1f;
            if (need)
            {
                imp.SaveAndReimport();
                fixedUv2++;
            }
        }
        sb.AppendLine($"Enabled Unity planar generateSecondaryUV on {fixedUv2}/{targets.Count} floor/sidewalk/foundation/fountain FBXs.");

        // Verify splitUv2 dropped to ~0 on ASite Plaza & CurbBullnose top faces!
        foreach (string checkPath in new[]
        {
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_ASite_Plaza_V5.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_SangangDaan_West_V5.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_DPWH_YB4m.fbx"
        })
        {
            Mesh m = AssetDatabase.LoadAssetAtPath<Mesh>(checkPath);
            if (m == null) continue;
            using var da = Mesh.AcquireReadOnlyMeshData(m);
            var md = da[0];
            int vc = md.vertexCount;
            var verts = new NativeArray<Vector3>(vc, Allocator.Temp);
            var norms = new NativeArray<Vector3>(vc, Allocator.Temp);
            var uv2 = new NativeArray<Vector2>(vc, Allocator.Temp);
            md.GetVertices(verts); md.GetNormals(norms); md.GetUVs(1, uv2);
            var map = new Dictionary<Vector3Int, Vector2>();
            int upSplits = 0, upV = 0;
            for (int i = 0; i < vc; i++)
            {
                if (norms[i].y < 0.85f) continue;
                upV++;
                var k = new Vector3Int(Mathf.RoundToInt(verts[i].x * 200), Mathf.RoundToInt(verts[i].y * 200), Mathf.RoundToInt(verts[i].z * 200));
                if (map.TryGetValue(k, out Vector2 prev))
                {
                    if (Vector2.Distance(prev, uv2[i]) > 0.005f) upSplits++;
                }
                else map[k] = uv2[i];
            }
            verts.Dispose(); norms.Dispose(); uv2.Dispose();
            sb.AppendLine($"  UV2 Verify {Path.GetFileName(checkPath)}: vc={vc}, upV={upV}, upSplits={upSplits} (was 87..2044!)");
        }

        // 3. Tune M_BRANCH_VFX_LightShaft_V5.mat for soft, visible Manila dusk sunbeams in Shot3/Shot5
        const string shaftMatPath = "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_VFX_LightShaft_V5.mat";
        Material shaftMat = AssetDatabase.LoadAssetAtPath<Material>(shaftMatPath);
        if (shaftMat != null)
        {
            shaftMat.SetColor("_BeamColor", new Color(1.15f, 0.86f, 0.52f, 1.0f));
            shaftMat.SetFloat("_BeamAlpha", 0.17f);
            shaftMat.SetFloat("_ViewFadePower", 0.90f);
            shaftMat.SetFloat("_ProxFadeStart", 3.0f);
            shaftMat.SetFloat("_ProxFadeRange", 6.0f);
            shaftMat.renderQueue = 3005;
            EditorUtility.SetDirty(shaftMat);
            sb.AppendLine("Tuned M_BRANCH_VFX_LightShaft_V5.mat (_BeamAlpha=0.17, _ViewFadePower=0.90).");
        }

        // 4. Create zero-texture shared M_BRANCH_WarmInteriorGlow_V5.mat (q=2007) for HeritageLamp amber globes
        const string glowMatPath = "Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_WarmInteriorGlow_V5.mat";
        Shader unlitShader = Shader.Find("Universal Render Pipeline/Unlit");
        if (unlitShader != null)
        {
            Material glowMat = AssetDatabase.LoadAssetAtPath<Material>(glowMatPath);
            if (glowMat == null)
            {
                glowMat = new Material(unlitShader) { name = "M_BRANCH_WarmInteriorGlow_V5" };
                AssetDatabase.CreateAsset(glowMat, glowMatPath);
            }
            else glowMat.shader = unlitShader;
            glowMat.SetColor("_BaseColor", new Color(1.38f, 0.94f, 0.44f, 1.0f));
            glowMat.renderQueue = 2007;
            EditorUtility.SetDirty(glowMat);
            sb.AppendLine("Prepared M_BRANCH_WarmInteriorGlow_V5.mat (q=2007, 0 textures, warm dusk amber).");
        }

        AssetDatabase.SaveAssets();
        return sb.ToString();
    }
}
