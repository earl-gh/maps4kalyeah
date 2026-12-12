#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using Branch.Gameplay;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Branch.Editor
{
    /// <summary>
    /// Records a real GraphicsStateCollection (Assets/_Project/Settings/BRANCH_Vulkan.graphicsstate)
    /// across all BRANCH V2 materials, shaders, and live camera viewpoints, then binds it directly
    /// onto BranchPsoWarmup in Map_BRANCH_Master.unity so Vulkan startup warms every PSO progressively.
    /// </summary>
    public static class CaptureVulkanPso
    {
        public const string OutputPsoAssetPath = "Assets/_Project/Settings/BRANCH_Vulkan.graphicsstate";
        public const string MasterScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";

        [MenuItem("BRANCH/V2 Pipeline/Capture Vulkan GraphicsStateCollection PSOs")]
        public static void RunMenuCapture()
        {
            Debug.Log(RunCapture());
        }

        public static string RunCapture()
        {
            Scene scene = EditorSceneManager.GetActiveScene();
            if (!string.Equals(scene.path, MasterScenePath, StringComparison.OrdinalIgnoreCase) && File.Exists(MasterScenePath))
                scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);

            var gsc = new GraphicsStateCollection();
            bool tracingStarted = gsc.BeginTrace();

            int camPasses = 0;
            RenderTexture rt = new RenderTexture(640, 288, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.Create();

            try
            {
                // 1. Render across all scene cameras & key 76x76m tactical vantage points while tracing PSOs
                var viewPoints = new (Vector3 pos, Vector3 look)[]
                {
                    (new Vector3(  0.0f, 1.8f, -26.0f), new Vector3(  0.0f, 2.2f,  10.0f)), // Sangang-Daan -> Mid
                    (new Vector3(-22.0f, 1.8f, -14.0f), new Vector3(-22.0f, 2.0f,  14.0f)), // Calle Escolta -> A Site
                    (new Vector3(-16.0f, 5.2f,   6.0f), new Vector3(-24.0f, 1.2f,  12.0f)), // A Azotea -> A Site
                    (new Vector3(  0.0f, 5.2f,   6.0f), new Vector3(  0.0f, 1.5f, -12.0f)), // Mid Footbridge -> Mid Arcade
                    (new Vector3( 22.0f, 1.8f, -14.0f), new Vector3( 22.0f, 3.0f,  14.0f)), // B Avenida -> B Site LRT
                    (new Vector3( 31.0f, -0.4f,  6.0f), new Vector3( 31.0f, 0.2f,  18.0f)), // B Underpass interior
                    (new Vector3(  0.0f, 2.2f,  30.0f), new Vector3(  0.0f, 2.5f,   0.0f)), // Defender Spawn -> Bridge Gate
                };

                GameObject tempCamGo = new GameObject("__BRANCH_PSO_TraceCam");
                Camera traceCam = tempCamGo.AddComponent<Camera>();
                traceCam.fieldOfView = 56f;
                traceCam.nearClipPlane = 0.15f;
                traceCam.farClipPlane = 360f;
                traceCam.allowHDR = true;
                traceCam.allowMSAA = false;
                traceCam.targetTexture = rt;
                UniversalAdditionalCameraData uacd = traceCam.GetUniversalAdditionalCameraData();
                uacd.renderPostProcessing = true;

                try
                {
                    VolumeManager.instance.Update(traceCam.transform, ~0);
                    foreach (var vp in viewPoints)
                    {
                        tempCamGo.transform.position = vp.pos;
                        tempCamGo.transform.LookAt(vp.look, Vector3.up);
                        traceCam.Render();
                        camPasses++;
                    }
                }
                finally
                {
                    traceCam.targetTexture = null;
                    UnityEngine.Object.DestroyImmediate(tempCamGo);
                }
            }
            finally
            {
                if (tracingStarted && gsc.isTracing)
                    gsc.EndTrace();

                rt.Release();
                UnityEngine.Object.DestroyImmediate(rt);
            }

            // 2. Explicitly add variants from every BRANCH V2 material & Hero material so zero shaders are missed
            int matsAdded = 0;
            string[] searchDirs =
            {
                "Assets/_Project/Maps/BRANCH/Materials_V2",
                "Assets/_Project/Maps/BRANCH/Materials",
                "Assets/_Project/Characters/Materials"
            };

            var existingDirs = new List<string>();
            foreach (string d in searchDirs)
            {
                if (AssetDatabase.IsValidFolder(d))
                    existingDirs.Add(d);
            }

            if (existingDirs.Count > 0)
            {
                string[] matGuids = AssetDatabase.FindAssets("t:Material", existingDirs.ToArray());
                foreach (string guid in matGuids)
                {
                    string matPath = AssetDatabase.GUIDToAssetPath(guid);
                    Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                    if (mat == null || mat.shader == null) continue;
                    if (mat.shader.name.IndexOf("BRANCH/", StringComparison.OrdinalIgnoreCase) < 0 &&
                        mat.shader.name.IndexOf("Universal Render Pipeline", StringComparison.OrdinalIgnoreCase) < 0)
                        continue;

                    gsc.AddVariants(mat, 0);
                    matsAdded++;
                }
            }

            // 3. Save .graphicsstate file into Assets/_Project/Settings/ and import synchronously
            string dirName = Path.GetDirectoryName(OutputPsoAssetPath);
            if (!string.IsNullOrEmpty(dirName) && !Directory.Exists(dirName))
                Directory.CreateDirectory(dirName);

            bool saved = gsc.SaveToFile(OutputPsoAssetPath);
            AssetDatabase.ImportAsset(OutputPsoAssetPath, ImportAssetOptions.ForceSynchronousImport);

            GraphicsStateCollection asset = AssetDatabase.LoadAssetAtPath<GraphicsStateCollection>(OutputPsoAssetPath);

            // 4. Bind onto BranchPsoWarmup in the active scene (creating one if missing)
            int boundCount = 0;
            if (asset != null)
            {
                BranchPsoWarmup[] warmups = UnityEngine.Object.FindObjectsByType<BranchPsoWarmup>(FindObjectsInactive.Include);
                if (warmups == null || warmups.Length == 0)
                {
                    GameObject warmupGo = new GameObject("BRANCH_PsoWarmup");
                    SceneManager.MoveGameObjectToScene(warmupGo, scene);
                    var w = warmupGo.AddComponent<BranchPsoWarmup>();
                    w.graphicsStateCollection = asset;
                    w.psoBatchPerFrame = 8;
                    EditorUtility.SetDirty(w);
                    boundCount = 1;
                }
                else
                {
                    foreach (var w in warmups)
                    {
                        w.graphicsStateCollection = asset;
                        EditorUtility.SetDirty(w);
                        boundCount++;
                    }
                }

                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                AssetDatabase.SaveAssets();
            }

            var sb = new StringBuilder();
            sb.AppendLine("CaptureVulkanPso.RunCapture complete:");
            sb.AppendLine($"- Tracing started: {tracingStarted} | Camera passes: {camPasses} | Materials scanned: {matsAdded}");
            sb.AppendLine($"- Saved '{OutputPsoAssetPath}': {saved} (assetLoaded={asset != null})");
            sb.AppendLine($"- Variants recorded: {gsc.variantCount} | Total GraphicsStates: {gsc.totalGraphicsStateCount}");
            sb.AppendLine($"- Bound to BranchPsoWarmup instances: {boundCount}");
            return sb.ToString();
        }
    }
}
#endif
