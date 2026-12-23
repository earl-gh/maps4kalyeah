using System;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

namespace Branch.Editor
{
    /// <summary>Builds the player that films the map, for Linux, with the look of the web build. Copied into Assets by the film workflow only.</summary>
    public static class BranchFilmBuild
    {
        public static void Run()
        {
            // The steps of the web build that decide how the map looks.
            foreach (string step in new[] { "UseProbeGroups", "DrawFullSizeOnWeb" })
                (typeof(BranchV10Corner).GetMethod(step, BindingFlags.NonPublic | BindingFlags.Static) ?? throw new MissingMethodException(step)).Invoke(null, null);
            // No built-in smoothing: the film averages many pictures of its own.
            var tier = new SerializedObject(AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Med.asset"));
            tier.FindProperty("m_MSAA").intValue = 1;
            tier.ApplyModifiedPropertiesWithoutUndo();
            // The Medium tier is kept from computers. Here it is the only one, so the player has its shaders and nothing else.
            var settings = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
            SerializedProperty levels = settings.FindProperty("m_QualitySettings");
            for (int i = 0; i < levels.arraySize; i++)
            {
                SerializedProperty not = levels.GetArrayElementAtIndex(i).FindPropertyRelative("excludedTargetPlatforms");
                not.ClearArray();
                if (i == 1)
                    continue;
                not.InsertArrayElementAtIndex(0);
                not.GetArrayElementAtIndex(0).stringValue = "Standalone";
            }
            SerializedProperty first = settings.FindProperty("m_PerPlatformDefaultQuality");
            for (int i = 0; i < first.arraySize; i++)
                if (first.GetArrayElementAtIndex(i).FindPropertyRelative("first").stringValue == "Standalone")
                    first.GetArrayElementAtIndex(i).FindPropertyRelative("second").intValue = 1;
            settings.ApplyModifiedPropertiesWithoutUndo();
            QualitySettings.SetQualityLevel(1, true);
            AssetDatabase.SaveAssets();

            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new[] { GraphicsDeviceType.OpenGLCore });
            PlayerSettings.runInBackground = true;
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { BranchV10Corner.ScenePath },
                target = BuildTarget.StandaloneLinux64,
                locationPathName = "Builds/Player/film.x86_64",
                options = BuildOptions.CompressWithLz4
            });
            Debug.Log($"[V10 FILM] player: {report.summary.result}, {report.summary.totalSize / 1e6:F0} MB, {report.summary.totalTime.TotalSeconds:F0} s");
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException("The film player was not built.");
        }
    }
}
