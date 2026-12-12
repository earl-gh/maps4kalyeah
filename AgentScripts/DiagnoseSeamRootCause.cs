using System;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class DiagnoseSeamRootCause
{
    public static string Run()
    {
        var sb = new StringBuilder();

        // 1. Inspect FBX ModelImporter settings + raw vertex/normal/tangent/uv2 of SM_Floor_1896_* and Sidewalk FBXs
        string[] paths = AssetDatabase.FindAssets("t:Model", new[] { "Assets/_Project/Maps/BRANCH/Models_V3" });
        sb.AppendLine("=== A. FLOOR & SIDEWALK FBX IMPORTER & GEOMETRY AUDIT ===");
        foreach (string g in paths)
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            if (p.IndexOf("Floor_1896", StringComparison.OrdinalIgnoreCase) < 0 &&
                p.IndexOf("Sidewalk", StringComparison.OrdinalIgnoreCase) < 0 &&
                p.IndexOf("Curb", StringComparison.OrdinalIgnoreCase) < 0 &&
                p.IndexOf("Fountain", StringComparison.OrdinalIgnoreCase) < 0)
                continue;
            var imp = AssetImporter.GetAtPath(p) as ModelImporter;
            Mesh m = AssetDatabase.LoadAssetAtPath<Mesh>(p);
            string meshInfo = "null";
            if (m != null)
            {
                bool wasRead = m.isReadable;
                int v = m.vertexCount;
                int t = m.triangles.Length / 3;
                int uv2 = m.uv2.Length;
                int col = m.colors.Length;
                string detail = "";
                if (wasRead)
                {
                    // Check how many unique vertex positions vs total vertices (flat shaded check!)
                    var posSet = new System.Collections.Generic.HashSet<Vector3Int>();
                    var verts = m.vertices;
                    var norms = m.normals;
                    var tangs = m.tangents;
                    var u2 = m.uv2;
                    int badTan = 0, flippedNy = 0, flatTriCount = 0;
                    for (int i = 0; i < verts.Length; i++)
                    {
                        posSet.Add(new Vector3Int(Mathf.RoundToInt(verts[i].x * 100), Mathf.RoundToInt(verts[i].y * 100), Mathf.RoundToInt(verts[i].z * 100)));
                        if (i < norms.Length && norms[i].y < 0.995f && norms[i].y > 0.5f) flippedNy++;
                        if (i < tangs.Length && (Mathf.Abs(tangs[i].x) + Mathf.Abs(tangs[i].y) + Mathf.Abs(tangs[i].z)) < 0.01f) badTan++;
                    }
                    // Check triangle normal differences between adjacent triangles sharing same XY
                    var tris = m.triangles;
                    float maxTanDotDiff = 0f;
                    int sampleCheck = Mathf.Min(tris.Length, 300);
                    string sampleTans = "";
                    for (int k = 0; k < Mathf.Min(18, tris.Length); k += 3)
                    {
                        int a = tris[k], b = tris[k+1], c = tris[k+2];
                        Vector3 na = norms.Length > a ? norms[a] : Vector3.up;
                        Vector4 ta = tangs.Length > a ? tangs[a] : Vector4.zero;
                        Vector2 ua = u2.Length > a ? u2[a] : Vector2.zero;
                        Vector2 ub = u2.Length > b ? u2[b] : Vector2.zero;
                        Vector2 uc = u2.Length > c ? u2[c] : Vector2.zero;
                        float uv2Area = Mathf.Abs((ub.x - ua.x)*(uc.y - ua.y) - (uc.x - ua.x)*(ub.y - ua.y)) * 0.5f;
                        if (k < 12) sampleTans += $"[n={na:F2} t=({ta.x:F2},{ta.y:F2},{ta.z:F2},{ta.w:F0}) uv2A={uv2Area:F5}] ";
                    }
                    detail = $"uniqPos={posSet.Count} tilNy={flippedNy} badTan={badTan} {sampleTans}";
                }
                else detail = "non-readable";
                meshInfo = $"v={v} t={t} lods={m.lodCount} uv2={uv2} col={col} {detail}";
            }
            string impInfo = imp != null
                ? $"norm={imp.importNormals} tan={imp.importTangents} genUV2={imp.generateSecondaryUV} packMargin={imp.secondaryUVPackMargin:F1} angleDist={imp.secondaryUVAngleDistortion:F1} genLods={imp.generateMeshLods} read={imp.isReadable}"
                : "no-imp";
            sb.AppendLine($"  {System.IO.Path.GetFileName(p)} | {impInfo}\n    {meshInfo}");
        }

        // 2. List ALL merged source objects in Shot10 sidewalk region (X=26..31, Z=-19..1, Y<0.6)
        sb.AppendLine("\n=== B. ALL RENDERERS (ENABLED + __V3CellMergedSource) IN SHOT10 SIDEWALK (X=26..31, Z=-19..1, Y<0.6) ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            var b = mr.bounds;
            if (b.max.x < 26f || b.min.x > 31f || b.max.z < -19f || b.min.z > 1f || b.max.y > 0.7f || b.min.y < -0.6f) continue;
            var mf = mr.GetComponent<MeshFilter>();
            string mName = mf && mf.sharedMesh ? mf.sharedMesh.name : "null";
            int lm = mr.lightmapIndex;
            sb.AppendLine($"  en={mr.enabled} act={mr.gameObject.activeInHierarchy} | {mr.name} | parent={mr.transform.parent?.name} | pos={mr.transform.position:F2} rot={mr.transform.eulerAngles:F0} scale={mr.transform.lossyScale:F2} | bX=[{b.min.x:F2}..{b.max.x:F2}] bY=[{b.min.y:F3}..{b.max.y:F3}] bZ=[{b.min.z:F2}..{b.max.z:F2}] | lm={lm} | mesh={mName}");
        }

        // 3. List ALL Geo_Floors and Floor_* in 1896 West region (X<2, Y<0.6)
        sb.AppendLine("\n=== C. ALL FLOORS IN 1896 WEST (X<2, Y<0.6) ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            var b = mr.bounds;
            if (b.min.x > 2f || b.max.y > 0.6f || b.min.y < -0.6f) continue;
            if (mr.name.IndexOf("Floor", StringComparison.OrdinalIgnoreCase) < 0 &&
                mr.name.IndexOf("Geo_Floor", StringComparison.OrdinalIgnoreCase) < 0 &&
                (mr.transform.parent == null || mr.transform.parent.name.IndexOf("Floor", StringComparison.OrdinalIgnoreCase) < 0))
                continue;
            sb.AppendLine($"  en={mr.enabled} act={mr.gameObject.activeInHierarchy} | {mr.name} | parent={mr.transform.parent?.name} | bX=[{b.min.x:F2}..{b.max.x:F2}] bY=[{b.min.y:F4}..{b.max.y:F4}] bZ=[{b.min.z:F2}..{b.max.z:F2}] | lm={mr.lightmapIndex} | mat={mr.sharedMaterial?.name}");
        }

        // 4. Check Directional Light & Shadow Bias settings
        sb.AppendLine("\n=== D. LIGHTS & LIGHTMAP SETTINGS ===");
        foreach (var l in UnityEngine.Object.FindObjectsByType<Light>())
            sb.AppendLine($"  Light {l.name}: type={l.type} mode={l.lightmapBakeType} intensity={l.intensity:F2} shadowBias={l.shadowBias:F3} normBias={l.shadowNormalBias:F3} rot={l.transform.eulerAngles:F1}");
        sb.AppendLine($"  LightmapSettings.lightmapsMode = {LightmapSettings.lightmapsMode}, count = {LightmapSettings.lightmaps.Length}");

        // 5. Check Shot6 Palm positions & Shot2 BOTICA awning/sign
        sb.AppendLine("\n=== E. SHOT6 PALMS (X in [20..36], Z in [0..26]) ===");
        var art = GameObject.Find("BRANCH_V3_WorldArt/13_Botany_DualEraVista");
        if (art != null)
        {
            foreach (Transform c in art.transform)
                sb.AppendLine($"  Botany child: {c.name} pos={c.position:F2}");
        }

        return sb.ToString();
    }
}
