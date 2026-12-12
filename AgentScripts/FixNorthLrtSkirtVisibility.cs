using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class FixNorthLrtSkirtVisibility
{
    public static string Run()
    {
        var sb = new StringBuilder();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            if (!mr.name.StartsWith("V51_NorthLRT_")) continue;
            var mf = mr.GetComponent<MeshFilter>();
            var fl = GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
            sb.AppendLine($"BEFORE {mr.name}: flags={fl} mesh={(mf && mf.sharedMesh ? mf.sharedMesh.name + " tris=" + (mf.sharedMesh.triangles.Length/3) : "NULL")} pos={mr.transform.position:F2} b={mr.bounds.min:F2}..{mr.bounds.max:F2}");
            // Clear OccludeeStatic so distant vista ground skirts extending outside 104m OcclusionArea are NEVER culled by Umbra!
            fl &= ~StaticEditorFlags.OccludeeStatic;
            GameObjectUtility.SetStaticEditorFlags(mr.gameObject, fl);
            // Lift ground skirts cleanly to Y=-0.12m top (still below Y=0.00 playable floor, solidly under Z=50/68 VistaPier_Deep_V5!)
            if (mr.name.Contains("ManilaGroundSkirt"))
                mr.transform.position = new Vector3(mr.transform.position.x, -0.27f, mr.transform.position.z);
            EditorUtility.SetDirty(mr.gameObject);
        }
        Scene sc = SceneManager.GetActiveScene();
        EditorSceneManager.MarkSceneDirty(sc);
        EditorSceneManager.SaveScene(sc, "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity");
        sb.AppendLine("Saved Map_BRANCH_Master.unity cleanly (isDirty=" + sc.isDirty + ").");
        return sb.ToString();
    }
}
