// Diagnoses why SceneView showed nothing and focuses Unity Scene View cleanly on Map #1: BRANCH.
// Run via:
//   unity command script run --file AgentScripts/FocusSceneViewOnBranch.cs --entry BranchSceneViewFix.DiagnoseAndFocus --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 60

using System;
using System.Text;
using Branch.Gameplay;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class BranchSceneViewFix
{
    public static string DiagnoseAndFocus()
    {
        var sb = new StringBuilder();
        Scene active = SceneManager.GetActiveScene();
        sb.AppendLine($"ActiveScene: '{active.path}' (loaded={active.isLoaded}, roots={active.rootCount}, isPlaying={Application.isPlaying})");

        if (string.IsNullOrEmpty(active.path) || !active.path.EndsWith("Map_BRANCH_Master.unity", StringComparison.OrdinalIgnoreCase))
        {
            if (!active.isDirty && !Application.isPlaying)
            {
                EditorSceneManager.OpenScene("Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity", OpenSceneMode.Single);
                active = SceneManager.GetActiveScene();
                sb.AppendLine($"Opened master scene: '{active.path}'");
            }
        }

        // 1. Check & un-maximize GameView if it was covering SceneView
        var gvType = typeof(EditorWindow).Assembly.GetType("UnityEditor.GameView");
        if (gvType != null)
        {
            var gvs = Resources.FindObjectsOfTypeAll(gvType);
            foreach (var obj in gvs)
            {
                if (obj is EditorWindow gv && gv.maximized)
                {
                    sb.AppendLine("FOUND_CAUSE: GameView was maximized (hiding SceneView) -> un-maximizing.");
                    gv.maximized = false;
                }
            }
        }

        // 2. Check layer visibility & SceneVisibilityManager hidden objects
        sb.AppendLine($"Before Tools.visibleLayers = 0x{Tools.visibleLayers:X8}");
        if (Tools.visibleLayers != -1)
        {
            sb.AppendLine("FOUND_CAUSE: Some layers were hidden in Tools.visibleLayers -> restoring all layers (~0).");
            Tools.visibleLayers = ~0;
        }
        SceneVisibilityManager.instance.ShowAll();

        // 3. Ensure BRANCH_V3_WorldArt is active & fog/lightmaps are pushed
        GameObject v3Art = GameObject.Find("BRANCH_V3_WorldArt");
        sb.AppendLine($"BRANCH_V3_WorldArt found={(v3Art != null)}, activeInHierarchy={(v3Art != null && v3Art.activeInHierarchy)}");
        if (v3Art != null && !v3Art.activeSelf)
        {
            sb.AppendLine("FOUND_CAUSE: BRANCH_V3_WorldArt was inactive -> activating.");
            v3Art.SetActive(true);
        }

        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();
        if (boot != null)
        {
            BranchSceneBootstrap.RestoreBakedCellBatchLightmaps();
            boot.PushHeightFogGlobals();
        }

        // 4. Diagnose & fix ALL SceneView windows (or open one if none exist)
        var views = Resources.FindObjectsOfTypeAll<SceneView>();
        if (views == null || views.Length == 0)
        {
            sb.AppendLine("FOUND_CAUSE: No SceneView window was open -> opening SceneView.");
            SceneView created = EditorWindow.GetWindow<SceneView>();
            views = new[] { created };
        }

        SceneView mainSv = SceneView.lastActiveSceneView ?? views[0];
        for (int i = 0; i < views.Length; i++)
        {
            SceneView sv = views[i];
            if (sv == null) continue;
            bool camEnabledBefore = sv.camera != null && sv.camera.enabled;
            float farBefore = sv.camera != null ? sv.camera.farClipPlane : -1f;
            sb.AppendLine($"SceneView[{i}] BEFORE: pivot={sv.pivot}, size={sv.size:F2}, rot={sv.rotation.eulerAngles}, 2D={sv.in2DMode}, ortho={sv.orthographic}, camEnabled={camEnabledBefore}, farClip={farBefore:F1}, lighting={sv.sceneLighting}");

            if (!camEnabledBefore && sv.camera != null)
            {
                sb.AppendLine($"FOUND_CAUSE: SceneView[{i}].camera.enabled was FALSE -> re-enabling!");
                sv.camera.enabled = true;
            }
            if (sv.in2DMode)
            {
                sb.AppendLine($"FOUND_CAUSE: SceneView[{i}] was in 2D mode -> switching to 3D.");
                sv.in2DMode = false;
            }

            sv.orthographic = false;
            sv.sceneLighting = true;
            sv.drawGizmos = true;
            sv.cameraSettings.nearClip = 0.25f;
            sv.cameraSettings.farClip = 1500f;
            sv.cameraSettings.dynamicClip = true;
            sv.cameraSettings.fieldOfView = 60f;
            if (sv.camera != null)
            {
                sv.camera.enabled = true;
                sv.camera.cullingMask = ~0;
            }

            // Frame the entire BRANCH map cleanly from a scenic South-Southwest elevated 3/4 angle!
            Vector3 targetPivot = new Vector3(0f, 3.0f, 2.0f);
            Quaternion targetRot = Quaternion.Euler(34f, 18f, 0f);
            sv.LookAtDirect(targetPivot, targetRot, 44.0f);
            sv.Repaint();
            sb.AppendLine($"SceneView[{i}] AFTER:  pivot={sv.pivot}, size={sv.size:F2}, rot={sv.rotation.eulerAngles}, camEnabled={(sv.camera != null && sv.camera.enabled)}");
        }

        if (mainSv != null)
        {
            if (v3Art != null) Selection.activeGameObject = v3Art;
            mainSv.Focus();
            mainSv.Repaint();
        }
        SceneView.RepaintAll();
        return sb.ToString();
    }
}
