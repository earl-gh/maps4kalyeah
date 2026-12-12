#if UNITY_EDITOR
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.SceneManagement;

namespace Branch.EditorTools
{
    public static class BranchProjectHealthCheck
    {
        private const string MasterScene = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
        private const string ReportPath = @"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\unity_health_verify.txt";

        [MenuItem("BRANCH/Tools/Run Memory & Health Check")]
        public static void VerifyInteractive()
        {
            string report = RunAudit(openMasterScene: false);
            UnityEngine.Debug.Log(report);
        }

        public static void VerifyBatch()
        {
            string report = RunAudit(openMasterScene: true);
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            File.WriteAllText(ReportPath, report, Encoding.UTF8);
            UnityEngine.Debug.Log(report);
        }

        private static string RunAudit(bool openMasterScene)
        {
            if (openMasterScene)
                EditorSceneManager.OpenScene(MasterScene, OpenSceneMode.Single);

            Scene scene = SceneManager.GetActiveScene();
            int missingScripts = 0;
            int missingMeshes = 0;
            int pinkMaterials = 0;
            int totalRenderers = 0;

            foreach (GameObject root in scene.GetRootGameObjects())
            {
                foreach (Transform tf in root.GetComponentsInChildren<Transform>(true))
                {
                    missingScripts += GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(tf.gameObject);
                    var mf = tf.GetComponent<MeshFilter>();
                    var mr = tf.GetComponent<MeshRenderer>();
                    if (mr != null && mr.enabled)
                    {
                        totalRenderers++;
                        if (mf != null && mf.sharedMesh == null)
                            missingMeshes++;
                        var mats = mr.sharedMaterials;
                        for (int i = 0; i < mats.Length; i++)
                        {
                            var m = mats[i];
                            if (m == null || m.shader == null || m.shader.name == "Hidden/InternalErrorShader")
                                pinkMaterials++;
                        }
                    }
                }
            }

            // Verify all 12 AnimatorOverrideControllers and their bound AnimationClips
            string[] aocGuids = AssetDatabase.FindAssets("t:AnimatorOverrideController", new[] { "Assets/_Project/Characters/Animators" });
            int validAocs = 0, validClips = 0, brokenClips = 0;
            var overrides = new System.Collections.Generic.List<System.Collections.Generic.KeyValuePair<AnimationClip, AnimationClip>>();
            foreach (string g in aocGuids)
            {
                var aoc = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(AssetDatabase.GUIDToAssetPath(g));
                if (aoc == null) continue;
                validAocs++;
                overrides.Clear();
                aoc.GetOverrides(overrides);
                foreach (var kv in overrides)
                {
                    var clip = kv.Value != null ? kv.Value : kv.Key;
                    if (clip == null || clip.length <= 0.01f || clip.empty)
                        brokenClips++;
                    else
                        validClips++;
                }
            }

            // Verify static baked cell batches are non-readable (zero duplicate CPU RAM!)
            int readableBakedMeshes = 0;
            string[] batchAssets =
            {
                "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_CellBatches.asset",
                "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_SpatialBotany.asset",
                "Assets/_Project/Maps/BRANCH/Prefabs/BRANCH_V3_ProceduralMeshes.asset"
            };
            foreach (string bp in batchAssets)
            {
                foreach (var obj in AssetDatabase.LoadAllAssetsAtPath(bp))
                {
                    if (obj is Mesh m && m.isReadable)
                        readableBakedMeshes++;
                }
            }

            var proc = Process.GetCurrentProcess();
            double workingSetMb = proc.WorkingSet64 / (1024.0 * 1024.0);
            double peakWorkingSetMb = proc.PeakWorkingSet64 / (1024.0 * 1024.0);
            double unityAllocMb = Profiler.GetTotalAllocatedMemoryLong() / (1024.0 * 1024.0);

            var sb = new StringBuilder();
            sb.AppendLine("=== BRANCH PROJECT HEALTH & MEMORY CHECK ===");
            sb.AppendLine($"Scene: {scene.path}");
            sb.AppendLine($"ActiveMeshRenderers: {totalRenderers}");
            sb.AppendLine($"MissingScripts: {missingScripts}");
            sb.AppendLine($"MissingMeshes: {missingMeshes}");
            sb.AppendLine($"PinkOrMissingMaterials: {pinkMaterials}");
            sb.AppendLine($"LightmapsLoaded: {LightmapSettings.lightmaps.Length}");
            sb.AppendLine($"AnimatorOverrideControllers: {validAocs} | ValidClips: {validClips} | BrokenClips: {brokenClips}");
            sb.AppendLine($"ReadableBakedMeshesRemaining: {readableBakedMeshes}");
            sb.AppendLine($"UnityAllocatedRAM_MB: {unityAllocMb:F1}");
            sb.AppendLine($"ProcessWorkingSet_MB: {workingSetMb:F1}");
            sb.AppendLine($"ProcessPeakWorkingSet_MB: {peakWorkingSetMb:F1}");
            return sb.ToString();
        }
    }
}
#endif
