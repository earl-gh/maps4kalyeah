using System;
using System.Text;
using Unity.Collections;
using UnityEditor;
using UnityEngine;

public static class InspectMeshUv2Normals
{
    public static string Run()
    {
        var sb = new StringBuilder();
        string[] paths = new[]
        {
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_ASite_Plaza_V5.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_SangangDaan_West_V5.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_CalleEscolta_V5.fbx",
            "Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_ACloister_V5.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_DPWH_YB4m.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_RedWhite4m.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_Granite4m.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_DroppedRamp.fbx",
            "Assets/_Project/Maps/BRANCH/ModularKit_V3/SM_Street_CurbBullnose_KanalGrate.fbx"
        };

        foreach (string p in paths)
        {
            Mesh m = AssetDatabase.LoadAssetAtPath<Mesh>(p);
            if (m == null) { sb.AppendLine($"{p}: NULL"); continue; }
            using var dataArr = Mesh.AcquireReadOnlyMeshData(m);
            var md = dataArr[0];
            int vc = md.vertexCount;
            var verts = new NativeArray<Vector3>(vc, Allocator.Temp);
            var norms = new NativeArray<Vector3>(vc, Allocator.Temp);
            var uv0 = new NativeArray<Vector2>(vc, Allocator.Temp);
            var uv2 = new NativeArray<Vector2>(vc, Allocator.Temp);
            md.GetVertices(verts);
            if (md.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Normal)) md.GetNormals(norms);
            if (md.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0)) md.GetUVs(0, uv0);
            bool hasUv2 = md.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord1);
            if (hasUv2) md.GetUVs(1, uv2);

            var tris = new NativeArray<int>((int)md.GetSubMesh(0).indexCount, Allocator.Temp);
            md.GetIndices(tris, 0);

            // Check UV2 bounding box, triangle continuity across shared world vertices, and normal tilt
            float minU2 = 999, maxU2 = -999, minV2 = 999, maxV2 = -999;
            float minNy = 1f, maxNy = -1f;
            int splitUv2Verts = 0, splitNormVerts = 0;
            var posToUv2 = new System.Collections.Generic.Dictionary<Vector3Int, Vector2>();
            var posToNorm = new System.Collections.Generic.Dictionary<Vector3Int, Vector3>();
            int upVerts = 0;

            for (int i = 0; i < vc; i++)
            {
                Vector3 n = norms[i];
                if (n.y > 0.7f)
                {
                    upVerts++;
                    if (n.y < minNy) minNy = n.y;
                    if (n.y > maxNy) maxNy = n.y;
                    var key = new Vector3Int(Mathf.RoundToInt(verts[i].x * 200), Mathf.RoundToInt(verts[i].y * 200), Mathf.RoundToInt(verts[i].z * 200));
                    if (hasUv2)
                    {
                        Vector2 u = uv2[i];
                        if (u.x < minU2) minU2 = u.x; if (u.x > maxU2) maxU2 = u.x;
                        if (u.y < minV2) minV2 = u.y; if (u.y > maxV2) maxV2 = u.y;
                        if (posToUv2.TryGetValue(key, out Vector2 prevU))
                        {
                            if (Vector2.Distance(prevU, u) > 0.005f) splitUv2Verts++;
                        }
                        else posToUv2[key] = u;
                    }
                    if (posToNorm.TryGetValue(key, out Vector3 prevN))
                    {
                        if (Vector3.Dot(prevN, n) < 0.999f) splitNormVerts++;
                    }
                    else posToNorm[key] = n;
                }
            }

            // Sample first 4 upward-facing triangles
            var samples = new StringBuilder();
            int shown = 0;
            for (int k = 0; k < tris.Length && shown < 4; k += 3)
            {
                int a = tris[k], b = tris[k+1], c = tris[k+2];
                if (norms[a].y > 0.7f && norms[b].y > 0.7f && norms[c].y > 0.7f)
                {
                    samples.Append($"T{k/3}[v0={verts[a]:F2} n0={norms[a]:F2} u2=({uv2[a].x:F3},{uv2[a].y:F3})..({uv2[b].x:F3},{uv2[b].y:F3})..({uv2[c].x:F3},{uv2[c].y:F3})] ");
                    shown++;
                }
            }

            sb.AppendLine($"{System.IO.Path.GetFileName(p)} | vc={vc} t0={tris.Length/3} hasUv2={hasUv2} upV={upVerts} uniqUpPos={posToNorm.Count} splitUv2={splitUv2Verts} splitNorm={splitNormVerts} upNy=[{minNy:F3}..{maxNy:F3}] uv2=[{minU2:F2}..{maxU2:F2},{minV2:F2}..{maxV2:F2}]");
            sb.AppendLine($"   {samples}");

            verts.Dispose(); norms.Dispose(); uv0.Dispose(); uv2.Dispose(); tris.Dispose();
        }
        return sb.ToString();
    }
}
