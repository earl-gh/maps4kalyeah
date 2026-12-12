using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class LocateV31P0Objects
{
    public static string Run()
    {
        var sb = new StringBuilder();

        // 1. Check TagManager layers + Physics.GetIgnoreLayerCollision for Player(12)
        sb.AppendLine("=== LAYERS & PHYSICS MATRIX (Player vs all) ===");
        int playerLayer = LayerMask.NameToLayer("Player");
        for (int i = 0; i < 32; i++)
        {
            string ln = LayerMask.LayerToName(i);
            if (!string.IsNullOrEmpty(ln))
                sb.AppendLine($"  L{i:D2} '{ln}' ignoreWithPlayer={Physics.GetIgnoreLayerCollision(playerLayer >= 0 ? playerLayer : 12, i)}");
        }

        // 2. Shot 6 floating bush under LRT girder (13_Botany or any foliage near X=[14..32], Y>2.5, Z=[6..28])
        sb.AppendLine("=== SHOT 6 FLOATING FOLIAGE NEAR LRT (X=12..34, Y>2.0) ===");
        foreach (var tr in UnityEngine.Object.FindObjectsByType<Transform>())
        {
            string n = tr.name;
            if (n.IndexOf("Bush", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Fern", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Vine", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Boug", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Botany", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Foliage", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Pako", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Balete", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                if (tr.position.x > 12f || tr.name.Contains("Merged_Botany"))
                    sb.AppendLine($"  {n} pos={tr.position} rot={tr.eulerAngles} active={tr.gameObject.activeInHierarchy}");
            }
        }

        // 3. Signs & Murals & Decals (Shot1 BAWAL, Shot2 SASTRERIA/BOTICA/Brick, Shot5 BeigePatch/Banners, Shot6/7 Posters)
        sb.AppendLine("=== SIGNAGE & DECALS ===");
        foreach (string folder in new[] { "BRANCH_V3_WorldArt/11_Signage_3D_V3", "BRANCH_V3_WorldArt/12_Murals_Weathering_Decals", "BRANCH_V3_WorldArt/09_Curbs_Rails_Sidewalks_Water" })
        {
            var go = GameObject.Find(folder);
            if (go == null) { sb.AppendLine("  MISSING: " + folder); continue; }
            sb.AppendLine($"  [{folder}] children={go.transform.childCount}");
            foreach (Transform c in go.transform)
            {
                var mr = c.GetComponentInChildren<MeshRenderer>();
                string bStr = mr != null ? $"boundsCenter={mr.bounds.center} boundsSz={mr.bounds.size} en={mr.enabled}" : "noMR";
                sb.AppendLine($"    {c.name} pos={c.position} rot={c.eulerAngles} {bStr}");
            }
        }

        // 4. Shot 3 dark teal/white-striped wall behind Fountain (X=[-32..-16], Z=[14..32])
        sb.AppendLine("=== SHOT 3 OBJECTS BEHIND FOUNTAIN (X=-32..-16, Z=15..32) ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
            var bc = mr.bounds.center;
            if (bc.x >= -32f && bc.x <= -16f && bc.z >= 15f && bc.z <= 32f && bc.y >= -0.5f && bc.y <= 6.0f)
            {
                string matN = mr.sharedMaterial != null ? mr.sharedMaterial.name : "null";
                sb.AppendLine($"  {mr.name} pos={mr.transform.position} bc={bc} bsz={mr.bounds.size} mat={matN}");
            }
        }

        // 5. Shot 8 BuyBarriers (all)
        sb.AppendLine("=== BUY BARRIERS ===");
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>())
        {
            if (mr.name.IndexOf("BuyBarrier", StringComparison.OrdinalIgnoreCase) >= 0 ||
                (mr.sharedMaterial != null && mr.sharedMaterial.name.IndexOf("BuyBarrier", StringComparison.OrdinalIgnoreCase) >= 0))
            {
                sb.AppendLine($"  {mr.name} pos={mr.transform.position} rot={mr.transform.eulerAngles} scale={mr.transform.lossyScale} bc={mr.bounds.center} bsz={mr.bounds.size}");
            }
        }

        // 6. Lights near LRT blue roof (TopDown white leak dots)
        sb.AppendLine("=== LIGHTS IN SCENE ===");
        foreach (var l in UnityEngine.Object.FindObjectsByType<Light>())
        {
            sb.AppendLine($"  {l.name} type={l.type} mode={l.lightmapBakeType} pos={l.transform.position} int={l.intensity:F2} range={l.range:F1} col={l.color} en={l.enabled}");
        }

        // 7. Hero rig hand_r world rotations check
        sb.AppendLine("=== HERO RIG MODELS & RIFLE ===");
        var rifleFbx = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Maps/BRANCH/Props_V3/SM_Weapon_TacticalRifle_V3.fbx");
        if (rifleFbx != null)
        {
            foreach (var mf in rifleFbx.GetComponentsInChildren<MeshFilter>(true))
                sb.AppendLine($"  RifleMesh '{mf.name}': boundsCenter={mf.sharedMesh.bounds.center} boundsSize={mf.sharedMesh.bounds.size} verts={mf.sharedMesh.vertexCount}");
        }

        return sb.ToString();
    }
}
