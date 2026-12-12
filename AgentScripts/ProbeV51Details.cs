using System;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class ProbeV51Details
{
    public static string Run()
    {
        var sb = new StringBuilder();
        sb.AppendLine("=== 1. UNITY 6000.5 MESH LOD API ===");
        foreach (var mi in typeof(Mesh).GetMembers(BindingFlags.Public | BindingFlags.Instance))
        {
            if (mi.Name.IndexOf("Lod", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mi.Name.IndexOf("Indices", StringComparison.OrdinalIgnoreCase) >= 0 ||
                mi.Name.IndexOf("Triangles", StringComparison.OrdinalIgnoreCase) >= 0)
                sb.AppendLine($"  Mesh.{mi}");
        }
        foreach (var mi in typeof(MeshUtility).GetMethods(BindingFlags.Public | BindingFlags.Static))
        {
            if (mi.Name.IndexOf("Lod", StringComparison.OrdinalIgnoreCase) >= 0)
                sb.AppendLine($"  MeshUtility.{mi}");
        }

        sb.AppendLine("\n=== 2. HERITAGE LAMP BOUNDS & VOLADA CORBELS & TURNSTILE SPLITTER ===");
        var lampMesh = AssetDatabase.LoadAssetAtPath<Mesh>("Assets/_Project/Maps/BRANCH/Props_V3/SM_Prop_HeritageLamp_1896_V3.fbx");
        if (lampMesh != null) sb.AppendLine($"  HeritageLamp local bounds: min={lampMesh.bounds.min:F3} max={lampMesh.bounds.max:F3}");

        var boticaWall = GameObject.Find("BRANCH_V3_WorldArt/01_Architecture_1896");
        if (boticaWall != null)
        {
            foreach (Transform t in boticaWall.transform)
            {
                if (Mathf.Abs(t.position.x - (-18.4f)) < 1.5f && Mathf.Abs(t.position.z - (-9.8f)) < 3.0f)
                {
                    var mr = t.GetComponentInChildren<MeshRenderer>();
                    sb.AppendLine($"  Near Botica: {t.name} pos={t.position:F2} rot={t.eulerAngles:F0} b={(mr ? $"{mr.bounds.min:F2}..{mr.bounds.max:F2}" : "none")}");
                }
            }
        }

        // Check TurnstileSplitter visual & collider
        foreach (var go in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include))
        {
            if (go.name.IndexOf("Turnstile", StringComparison.OrdinalIgnoreCase) >= 0 ||
                go.name.IndexOf("TicketKiosk", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                var mr = go.GetComponent<MeshRenderer>();
                var col = go.GetComponent<Collider>();
                sb.AppendLine($"  {go.name} (parent={go.parent?.name}) pos={go.position:F2} rot={go.eulerAngles:F0} mr={(mr!=null)} col={(col!=null)} b={(mr ? $"{mr.bounds.min:F2}..{mr.bounds.max:F2}" : col ? $"{col.bounds.min:F2}..{col.bounds.max:F2}" : "none")}");
            }
        }

        // Check FakeInterior_2026_V5 material properties
        var fiMat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Maps/BRANCH/Materials_V3/M_BRANCH_FakeInterior_2026_V5.mat");
        if (fiMat != null)
            sb.AppendLine($"  M_BRANCH_FakeInterior_2026_V5: shader={fiMat.shader?.name} q={fiMat.renderQueue} color={(fiMat.HasProperty("_RoomColor") ? fiMat.GetColor("_RoomColor").ToString() : "n/a")} emiss={(fiMat.HasProperty("_EmissiveBoost") ? fiMat.GetFloat("_EmissiveBoost").ToString("F2") : "n/a")}");

        // Check ALL FBXs in Foundations_V5 & ModularKit_V3 for splitUv2 > 20% of up-facing vertices
        sb.AppendLine("\n=== 3. ALL FBXS WITH generateSecondaryUV=false IN FOUNDATIONS_V5 & MODULARKIT_V3 ===");
        string[] dirs = new[] { "Assets/_Project/Maps/BRANCH/Foundations_V5", "Assets/_Project/Maps/BRANCH/ModularKit_V3" };
        int genFalse = 0;
        foreach (string g in AssetDatabase.FindAssets("t:Model", dirs))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            var imp = AssetImporter.GetAtPath(p) as ModelImporter;
            if (imp != null && !imp.generateSecondaryUV) genFalse++;
        }
        sb.AppendLine($"  Models with generateSecondaryUV=false in Foundations_V5 + ModularKit_V3: {genFalse}");

        return sb.ToString();
    }
}
