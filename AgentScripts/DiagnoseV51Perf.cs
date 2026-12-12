using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;

public static class DiagnoseV51Perf
{
    public static string Run()
    {
        var sb = new StringBuilder();
        var holder = GameObject.Find("BRANCH_V3_WorldArt/15_CellBatchedStaticArt");
        int totalChunks = 0, chunksWithLods = 0, totalL0 = 0, totalL1 = 0, totalL2 = 0, lmNeg = 0;
        var matCounts = new Dictionary<string, int>();
        var apvMats = new HashSet<string>();

        if (holder != null)
        {
            foreach (var mr in holder.GetComponentsInChildren<MeshRenderer>(false))
            {
                totalChunks++;
                var mf = mr.GetComponent<MeshFilter>();
                var m = mf ? mf.sharedMesh : null;
                if (m == null) continue;
                if (mr.lightmapIndex < 0) lmNeg++;
                int lods = m.lodCount;
                if (lods > 1)
                {
                    chunksWithLods++;
                    totalL0 += (int)(m.GetLod(0, 0).indexCount / 3);
                    totalL1 += (int)(m.GetLod(0, 1).indexCount / 3);
                    totalL2 += (int)(m.GetLod(0, Math.Min(2, lods - 1)).indexCount / 3);
                }
                else
                {
                    int t = (int)(m.GetIndexCount(0) / 3);
                    totalL0 += t; totalL1 += t; totalL2 += t;
                }
                string mn = mr.sharedMaterial ? $"{mr.sharedMaterial.name}(q={mr.sharedMaterial.renderQueue},lm={mr.lightmapIndex})" : "null";
                matCounts[mn] = matCounts.TryGetValue(mn, out int c) ? c + 1 : 1;
            }
        }
        sb.AppendLine($"CellBatches: total={totalChunks}, withLods={chunksWithLods}, lmNeg={lmNeg}, L0={totalL0}, L1={totalL1}, L2={totalL2}");

        // Count ALL active MRs in scene and their exact DrawCalls & Materials & Queues
        int totalMrs = 0, totalSubs = 0, shadowCasters = 0, lmNegTotal = 0;
        var queueBuckets = new Dictionary<string, (int mrs, int subs, int tris)>();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var mf = mr.GetComponent<MeshFilter>();
            var m = mf ? mf.sharedMesh : null;
            if (m == null) continue;
            totalMrs++;
            totalSubs += m.subMeshCount;
            if (mr.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) shadowCasters++;
            if (mr.lightmapIndex < 0) lmNegTotal++;
            var mats = mr.sharedMaterials;
            for (int s = 0; s < Math.Min(m.subMeshCount, mats.Length); s++)
            {
                var mat = mats[s];
                string qk = mat != null ? $"q={mat.renderQueue:D4}|{(mr.lightmapIndex>=0?"LM":"APV")}|{mat.name}" : "null";
                int t = (int)(m.GetIndexCount(s) / 3);
                queueBuckets.TryGetValue(qk, out var st);
                queueBuckets[qk] = (st.mrs + 1, st.subs + 1, st.tris + t);
            }
        }
        sb.AppendLine($"ALL ACTIVE MRs: mrs={totalMrs}, subs={totalSubs}, shadowCasters={shadowCasters}, lmNeg={lmNegTotal}, uniqueQueueMatLm={queueBuckets.Count}");
        foreach (var kv in queueBuckets.OrderBy(k => k.Key))
            sb.AppendLine($"  {kv.Key,-66} | subs={kv.Value.subs,3} | L0tris={kv.Value.tris,7}");

        // Also check Mid camera ClosestPoint distances to all CellBatches with lodCount > 1!
        Vector3 midCam = new Vector3(1.5f, 3.5f, -33.2f);
        int lt12 = 0, b12_19 = 0, gt19 = 0;
        int tLt12 = 0, t12_19 = 0, tGt19 = 0;
        if (holder != null)
        {
            foreach (var mr in holder.GetComponentsInChildren<MeshRenderer>(false))
            {
                var mf = mr.GetComponent<MeshFilter>();
                var m = mf ? mf.sharedMesh : null;
                if (m == null) continue;
                float d = Vector3.Distance(midCam, mr.bounds.ClosestPoint(midCam));
                int t0 = (int)(m.GetIndexCount(0) / 3);
                if (d < 12f) { lt12++; tLt12 += t0; }
                else if (d < 19.5f) { b12_19++; t12_19 += t0; }
                else { gt19++; tGt19 += t0; }
            }
        }
        sb.AppendLine($"From Mid(1.5,3.5,-33.2): <12m={lt12}({tLt12}t), 12..19.5m={b12_19}({t12_19}t), >19.5m={gt19}({tGt19}t)");
        return sb.ToString();
    }
}
