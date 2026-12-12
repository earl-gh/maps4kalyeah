using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.AI;

public static class DiagnoseV51Issues
{
    public static string Run()
    {
        var sb = new StringBuilder();
        sb.AppendLine("=== 1. SHOT12 SOIL & SHOT10 SIDEWALK FLOOR MESHES ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var b = mr.bounds;
            bool inShot12 = b.min.x < -12 && b.max.x > -28 && b.min.z < 30 && b.max.z > 8 && b.max.y < 0.6f && b.min.y > -1.0f;
            bool inShot10 = b.min.x < 35 && b.max.x > 25 && b.min.z < -4 && b.max.z > -18 && b.max.y < 0.6f && b.min.y > -0.5f;
            if (!inShot12 && !inShot10) continue;
            var mf = mr.GetComponent<MeshFilter>();
            var m = mf ? mf.sharedMesh : null;
            int v = m ? m.vertexCount : 0;
            int t = m ? m.triangles.Length / 3 : 0;
            int uv2 = m ? m.uv2.Length : 0;
            int cols = m ? m.colors.Length : 0;
            int lods = m ? m.lodCount : 0;
            string nInfo = "no-norm";
            string tanInfo = "no-tan";
            if (m != null && m.isReadable)
            {
                if (m.normals.Length > 0)
                {
                    float minNy = 1f, maxNy = -1f, minNx = 1f, maxNx = -1f;
                    foreach (var n in m.normals)
                    {
                        if (n.y < minNy) minNy = n.y;
                        if (n.y > maxNy) maxNy = n.y;
                        if (n.x < minNx) minNx = n.x;
                        if (n.x > maxNx) maxNx = n.x;
                    }
                    nInfo = $"ny=[{minNy:F3}..{maxNy:F3}] nx=[{minNx:F3}..{maxNx:F3}]";
                }
                if (m.tangents.Length > 0)
                {
                    int wPos = 0, wNeg = 0;
                    foreach (var tg in m.tangents) { if (tg.w >= 0) wPos++; else wNeg++; }
                    tanInfo = $"tanW(+{wPos}/-{wNeg})";
                }
            }
            else if (m != null)
            {
                nInfo = "non-readable";
            }
            sb.AppendLine($"{(inShot12 ? "S12" : "   ")}|{(inShot10 ? "S10" : "   ")} | {mr.name} | parent={mr.transform.parent?.name} | bY=[{b.min.y:F4}..{b.max.y:F4}] | bX=[{b.min.x:F2}..{b.max.x:F2}] bZ=[{b.min.z:F2}..{b.max.z:F2}] | lm={mr.lightmapIndex} lmSO={mr.lightmapScaleOffset} | cast={mr.shadowCastingMode} | rcv={mr.receiveShadows} | mat={mr.sharedMaterial?.name} | v={v} t={t} lods={lods} uv2={uv2} col={cols} | {nInfo} {tanInfo}");
        }

        sb.AppendLine("\n=== 2. SHOT2 BOTICA AWNING & SIGN + SHOT1 ARCHES + SHOT6 KIOSK & PALMS + LAMPS + LIGHTSHAFTS ===");
        foreach (var tf in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None))
        {
            if (tf == null || !tf.gameObject.activeInHierarchy) continue;
            string n = tf.name;
            if (n.IndexOf("Awning", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Botica", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("TicketKiosk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("HeritageLamp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("LightShaft", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("ShopfrontArch", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("VistaPier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("BambooScaffolding", StringComparison.OrdinalIgnoreCase) >= 0 ||
                (n.IndexOf("Palm", StringComparison.OrdinalIgnoreCase) >= 0 && tf.position.x > 10f && tf.position.z > 10f))
            {
                var mr = tf.GetComponent<MeshRenderer>();
                string bStr = mr ? $"b=({mr.bounds.min:F2}..{mr.bounds.max:F2}) mats={string.Join(",", Array.ConvertAll(mr.sharedMaterials, x => x ? x.name : "null"))}" : "no-mr";
                sb.AppendLine($"  {n} | pos={tf.position:F2} rot={tf.eulerAngles:F1} | {bStr}");
            }
        }

        sb.AppendLine("\n=== 3. SHOT1 CENTER-RIGHT BLIND ARCH BUILDINGS (X in [-6..8], Z in [-10..4]) ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var b = mr.bounds;
            if (b.center.x > -8f && b.center.x < 8f && b.center.z > -16f && b.center.z < 4f && b.max.y > 1.5f && b.min.y < 3.5f)
                sb.AppendLine($"  {mr.name} | parent={mr.transform.parent?.name} | pos={mr.transform.position:F2} rot={mr.transform.eulerAngles:F1} | b=({b.min:F2}..{b.max:F2})");
        }

        sb.AppendLine("\n=== 4. B_UNDERPASS NORTH NAVMESH THRESHOLD PROBE (X=26..38, Z=20..32) ===");
        for (float z = 22f; z <= 31f; z += 1.5f)
        {
            var row = new StringBuilder($"  Z={z,4:F1}: ");
            for (float x = 26f; x <= 38f; x += 1.5f)
            {
                bool hit = NavMesh.SamplePosition(new Vector3(x, 0f, z), out NavMeshHit nh, 3.5f, NavMesh.AllAreas);
                row.Append(hit ? $"[{x:F0}:Y{nh.position.y:F1}] " : $"[{x:F0}:---] ");
            }
            sb.AppendLine(row.ToString());
        }
        // Check exact colliders overlapping X=27..37, Z=23..29, Y=-3..2
        sb.AppendLine("  Colliders in North Underpass threshold (X=27..37, Z=23..29):");
        foreach (var c in UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsSortMode.None))
        {
            if (!c.enabled || !c.gameObject.activeInHierarchy) continue;
            var b = c.bounds;
            if (b.max.x >= 27f && b.min.x <= 37f && b.max.z >= 23f && b.min.z <= 29f && b.min.y < 3.0f)
                sb.AppendLine($"    COL {c.name} (L{c.gameObject.layer}:{LayerMask.LayerToName(c.gameObject.layer)}) | b=({b.min:F2}..{b.max:F2})");
        }

        sb.AppendLine("\n=== 5. TOP DRAW-CALL & TRIANGLE CONSUMERS BY FOLDER ===");
        var folderStats = new Dictionary<string, (int mrs, int submeshes, int tris, int lodM, int batchSt)>();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var mf = mr.GetComponent<MeshFilter>();
            var m = mf ? mf.sharedMesh : null;
            if (m == null) continue;
            string folder = mr.transform.parent != null ? mr.transform.parent.name : "ROOT";
            if (mr.transform.parent != null && mr.transform.parent.parent != null && mr.transform.parent.parent.name == "BRANCH_V3_WorldArt")
                folder = mr.transform.parent.name;
            else if (mr.transform.parent != null && mr.transform.parent.parent != null && mr.transform.parent.parent.parent != null && mr.transform.parent.parent.parent.name == "BRANCH_V3_WorldArt")
                folder = mr.transform.parent.parent.name;
            int tris = m.triangles.Length / 3;
            int subs = m.subMeshCount;
            bool hasLod = m.lodCount > 1;
            bool isBatchSt = (UnityEditor.GameObjectUtility.GetStaticEditorFlags(mr.gameObject) & UnityEditor.StaticEditorFlags.BatchingStatic) != 0;
            folderStats.TryGetValue(folder, out var st);
            folderStats[folder] = (st.mrs + 1, st.submeshes + subs, st.tris + tris, st.lodM + (hasLod ? 1 : 0), st.batchSt + (isBatchSt ? 1 : 0));
        }
        var sorted = new List<KeyValuePair<string, (int mrs, int submeshes, int tris, int lodM, int batchSt)>>(folderStats);
        sorted.Sort((a, b) => b.Value.submeshes.CompareTo(a.Value.submeshes));
        foreach (var kv in sorted)
            sb.AppendLine($"  {kv.Key,-34} | MRs={kv.Value.mrs,3} | Subs={kv.Value.submeshes,4} | LOD0Tris={kv.Value.tris,7} | hasMeshLOD={kv.Value.lodM,3} | batchStatic={kv.Value.batchSt,3}");

        return sb.ToString();
    }
}
