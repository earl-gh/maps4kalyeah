using System;
using System.Collections.Generic;
using System.Text;
using Unity.Collections;
using UnityEditor;
using UnityEngine;

public static class ProbeLodAndUv2Audit
{
    public static string Run()
    {
        var sb = new StringBuilder();
        var sample = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_1896_BahayNaBato_Std_4m.fbx");
        if (sample != null)
        {
            var c = sample.lodSelectionCurve;
            sb.AppendLine($"Sample MeshLOD: {sample.name} lodCount={sample.lodCount} curve=(slope={c.lodSlope:F4}, bias={c.lodBias:F4})");
            for (int l = 0; l < sample.lodCount; l++)
            {
                int totalT = 0;
                for (int s = 0; s < sample.subMeshCount; s++)
                    totalT += sample.GetTriangles(s, l, false).Length / 3;
                sb.AppendLine($"  LOD{l}: totalTris={totalT}");
            }
        }

        // Check ALL FBXs in Foundations_V5 & ModularKit_V3 for broken per-triangle UV2 splits on flat faces
        string[] dirs = new[] { "Assets/_Project/Maps/BRANCH/Foundations_V5", "Assets/_Project/Maps/BRANCH/ModularKit_V3" };
        int brokenCount = 0;
        foreach (string g in AssetDatabase.FindAssets("t:Model", dirs))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            var imp = AssetImporter.GetAtPath(p) as ModelImporter;
            if (imp == null || imp.generateSecondaryUV) continue;
            Mesh m = AssetDatabase.LoadAssetAtPath<Mesh>(p);
            if (m == null) continue;
            using var da = Mesh.AcquireReadOnlyMeshData(m);
            var md = da[0];
            if (!md.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord1) ||
                !md.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Normal)) continue;
            int vc = md.vertexCount;
            var verts = new NativeArray<Vector3>(vc, Allocator.Temp);
            var norms = new NativeArray<Vector3>(vc, Allocator.Temp);
            var uv2 = new NativeArray<Vector2>(vc, Allocator.Temp);
            md.GetVertices(verts); md.GetNormals(norms); md.GetUVs(1, uv2);
            var posNormToUv2 = new Dictionary<(Vector3Int, Vector3Int), Vector2>();
            int splits = 0;
            for (int i = 0; i < vc; i++)
            {
                var pk = new Vector3Int(Mathf.RoundToInt(verts[i].x * 100), Mathf.RoundToInt(verts[i].y * 100), Mathf.RoundToInt(verts[i].z * 100));
                var nk = new Vector3Int(Mathf.RoundToInt(norms[i].x * 10), Mathf.RoundToInt(norms[i].y * 10), Mathf.RoundToInt(norms[i].z * 10));
                if (posNormToUv2.TryGetValue((pk, nk), out Vector2 prev))
                {
                    if (Vector2.Distance(prev, uv2[i]) > 0.01f) splits++;
                }
                else posNormToUv2[(pk, nk)] = uv2[i];
            }
            verts.Dispose(); norms.Dispose(); uv2.Dispose();
            float ratio = vc > 0 ? (float)splits / vc : 0f;
            if (ratio > 0.15f)
            {
                brokenCount++;
                sb.AppendLine($"  BROKEN_UV2 ({ratio*100:F0}% split, {splits}/{vc}): {p}");
            }
        }
        sb.AppendLine($"Total broken per-triangle UV2 FBXs: {brokenCount}");
        return sb.ToString();
    }
}
