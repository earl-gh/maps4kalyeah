using System;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class TestReadOnlyMesh
{
    public static string Run()
    {
        var sb = new StringBuilder();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null || mf.sharedMesh.isReadable) continue;
            var m = mf.sharedMesh;
            try
            {
                using (var data = Mesh.AcquireReadOnlyMeshData(m))
                {
                    sb.AppendLine($"AcquireReadOnlyMeshData on non-readable '{m.name}': OK verts={data[0].vertexCount} subMeshes={data[0].subMeshCount}");
                }
            }
            catch (Exception ex)
            {
                sb.AppendLine($"AcquireReadOnlyMeshData on '{m.name}': ERR {ex.Message}");
            }
            // Also test AssetDatabase copy or Editor Mesh access
            sb.AppendLine($"  m.vertexCount={m.vertexCount}, uv2Len={m.uv2.Length}, vertsLen={m.vertices.Length}");
            break;
        }
        return sb.ToString();
    }
}
