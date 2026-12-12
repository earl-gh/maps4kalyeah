using System;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class CheckSetTrianglesSig
{
    public static string Run()
    {
        var sb = new StringBuilder();
        foreach (var m in typeof(Mesh).GetMethods(BindingFlags.Public | BindingFlags.Instance))
        {
            if (m.Name != "SetTriangles" && m.Name != "GetTriangles") continue;
            var ps = m.GetParameters();
            if (ps.Length >= 3 && ps[0].ParameterType == typeof(System.Collections.Generic.List<int>) || (m.Name == "GetTriangles" && ps.Length == 3 && ps[0].ParameterType == typeof(int)))
            {
                var pStr = string.Join(", ", Array.ConvertAll(ps, p => $"{p.ParameterType.Name} {p.Name}"));
                sb.AppendLine($"  {m.ReturnType.Name} {m.Name}({pStr})");
            }
        }
        // Check why SM_Floor_1896_ASite_Plaza_V5 still had upSplits=2044 (check if UV2 actually changed or if UV0 differed!)
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/_Project/Maps/BRANCH/Foundations_V5/SM_Floor_1896_ASite_Plaza_V5.fbx");
        if (mesh != null)
        {
            using var da = Mesh.AcquireReadOnlyMeshData(mesh);
            var md = da[0];
            var uv0 = new Unity.Collections.NativeArray<Vector2>(md.vertexCount, Unity.Collections.Allocator.Temp);
            var uv2 = new Unity.Collections.NativeArray<Vector2>(md.vertexCount, Unity.Collections.Allocator.Temp);
            var verts = new Unity.Collections.NativeArray<Vector3>(md.vertexCount, Unity.Collections.Allocator.Temp);
            md.GetVertices(verts); md.GetUVs(0, uv0); md.GetUVs(1, uv2);
            for (int i = 0; i < Math.Min(9, md.vertexCount); i++)
                sb.AppendLine($"  v[{i}]={verts[i]:F2} uv0={uv0[i]:F3} uv2={uv2[i]:F3}");
            uv0.Dispose(); uv2.Dispose(); verts.Dispose();
        }
        return sb.ToString();
    }
}
