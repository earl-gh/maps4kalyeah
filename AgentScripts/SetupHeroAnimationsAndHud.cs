using System;
using System.Collections.Generic;
using System.IO;
using Branch.Editor;
using Branch.Gameplay;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Ephemeral Unity Pipeline builder (outside Assets/ — zero domain reloads).
/// Run via:
///   unity command script run --file AgentScripts/SetupHeroAnimationsAndHud.cs --entry BranchHeroAnims.ApplyAll
///
/// 1. Reimports all 12 hero FBXs (C01_Narda..C12_Domeng) & 6 Wave 3A Anim_*.fbx clips as Generic
///    (CreateFromThisModel per hero, preserveHierarchy=true on Anim_*.fbx, optimizeGameObjects=true w/ 4 UE5 sockets).
/// 2. Reads all 80 template rest bone transforms from Anim_Idle_Loop.fbx and performs exact
///    world-space quaternion-delta conjugation retargeting onto each target hero's rest skeleton
///    (preserving exact bind pose & conjugating out neck_01's 179° flip and C08/C12's 177° limb-roll diffs!),
///    stripping scale & non-pelvis position curves while keeping Armature/root/pelvis position delta.
/// 3. Generates Assets/_Project/Characters/Animations/Retargeted/<Hero>_<Clip>.anim, builds
///    AC_DeadlockHero.controller (using C06_Paeng retargeted clips as base) + per-hero
///    AOC_<Hero>.overrideController, and wires all scene Animators with their own Generic Avatar.
/// 4. Attaches BranchMobileHudOverlay & BranchPsoWarmup, ensures Map_BRANCH_Master.unity is enabled at
///    EditorBuildSettings.scenes[0], and saves the scene cleanly.
/// </summary>
public static class BranchHeroAnims
{
    private const string SourceAnimDir = @"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Animations";
    private const string ModelsDir = "Assets/_Project/Characters/Models";
    private const string AnimsDir = "Assets/_Project/Characters/Animations";
    private const string RetargetedDir = AnimsDir + "/Retargeted";
    private const string AnimatorsDir = "Assets/_Project/Characters/Animators";
    private const string ControllerPath = AnimatorsDir + "/AC_DeadlockHero.controller";
    private const string MasterScenePath = "Assets/_Project/Maps/BRANCH/Scenes/Map_BRANCH_Master.unity";
    private const string RenderedMinimapPath = "Assets/_Project/Maps/BRANCH/Textures/UI/T_BRANCH_Minimap_Rendered.png";
    private const string BaseControllerHero = "C06_Paeng";

    private const float SampleFps = 30.0f;

    private static readonly string[] ClipFileNames =
    {
        "Anim_Idle_Loop.fbx",
        "Anim_Run_Loop.fbx",
        "Anim_Jump_Loop.fbx",
        "Anim_Dash.fbx",
        "Anim_ZiplineHang_Loop.fbx",
        "Anim_CrouchIdle_Loop.fbx"
    };

    private static readonly string[] TargetRetargetHeroes =
    {
        "C01_Narda",
        "C02_Jumong",
        "C06_Paeng",
        "C08_Karding",
        "C12_Domeng"
    };

    private sealed class BoneRestPose
    {
        public string fullPath;
        public string leafName;
        public Vector3 localPosition;
        public Quaternion localRotation;
        public Quaternion worldRotation;
    }

    private sealed class BoneSourceCurves
    {
        public AnimationCurve rx, ry, rz, rw;
        public AnimationCurve ex, ey, ez;
        public AnimationCurve px, py, pz;
    }

    [Serializable]
    private sealed class HeroAnimReport
    {
        public bool ok;
        public int heroesTotal;
        public int heroesGenericValid;
        public int templateBoneCount;
        public int clipsCopied;
        public int sourceClipsLoaded;
        public int retargetedClipsGenerated;
        public int overrideControllersCreated;
        public int animatorStateCount;
        public int sceneAnimatorsWired;
        public bool hudAttached;
        public bool psoWarmupAttached;
        public bool buildSettingsScene0Set;
        public string[] warnings;
    }

    public static string ApplyAll()
    {
        var warnings = new List<string>();

        EnsureDir(AnimsDir);
        EnsureDir(RetargetedDir);
        EnsureDir(AnimatorsDir);

        // 1. Reimport all 12 Hero FBXs as Generic (each hero keeps its own valid Generic Avatar + 4 exposed sockets).
        string[] heroAssets = CollectHeroModelAssets();
        int heroesValid = 0;
        for (int i = 0; i < heroAssets.Length; i++)
        {
            if (EnsureHeroGeneric(heroAssets[i], warnings))
                heroesValid++;
        }

        // 2. Copy & import all 6 Wave 3A locomotion FBXs as Generic w/ preserveHierarchy = true.
        int clipsCopied = 0;
        var sourceClips = new Dictionary<string, AnimationClip>(StringComparer.OrdinalIgnoreCase);

        for (int i = 0; i < ClipFileNames.Length; i++)
        {
            string fileName = ClipFileNames[i];
            string srcPath = Path.Combine(SourceAnimDir, fileName);
            string dstAsset = AnimsDir + "/" + fileName;

            if (!File.Exists(srcPath))
            {
                warnings.Add("Missing Wave 3A animation FBX: " + srcPath);
                continue;
            }

            if (CopyIfChanged(srcPath, Path.GetFullPath(dstAsset)))
                clipsCopied++;
        }

        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        for (int i = 0; i < ClipFileNames.Length; i++)
        {
            string fileName = ClipFileNames[i];
            string dstAsset = AnimsDir + "/" + fileName;
            var mi = AssetImporter.GetAtPath(dstAsset) as ModelImporter;
            if (mi == null)
            {
                warnings.Add("Could not get ModelImporter for " + dstAsset);
                continue;
            }

            ModelImportRules.ConfigureCharacterAnimation(mi);
            mi.SaveAndReimport();

            AnimationClip clip = LoadPrimaryAnimationClip(dstAsset);
            if (clip != null && (mi.clipAnimations == null || mi.clipAnimations.Length == 0 ||
                !string.Equals(clip.name, Path.GetFileNameWithoutExtension(fileName), StringComparison.OrdinalIgnoreCase)))
            {
                ModelImportRules.ConfigureAnimationClips(mi, dstAsset);
                mi.SaveAndReimport();
                clip = LoadPrimaryAnimationClip(dstAsset);
            }

            if (clip != null)
            {
                sourceClips[Path.GetFileNameWithoutExtension(fileName)] = clip;
            }
            else
            {
                warnings.Add("No Generic AnimationClip found in " + dstAsset);
            }
        }

        // 3. Read all 80 template rest bone transforms from Anim_Idle_Loop.fbx at root identity.
        string templateFbxPath = AnimsDir + "/Anim_Idle_Loop.fbx";
        Dictionary<string, BoneRestPose> templateByPath;
        Dictionary<string, BoneRestPose> templateByLeaf;
        int templateBoneCount = ReadPrefabBoneRestPoses(templateFbxPath, out templateByPath, out templateByLeaf, warnings);
        if (templateBoneCount < 20)
            warnings.Add($"Template FBX {templateFbxPath} yielded only {templateBoneCount} bones (expected ~80).");

        // 4. Retarget all 6 clips via exact world-space quaternion-delta conjugation for each target hero.
        var retargetedByHero = new Dictionary<string, Dictionary<string, AnimationClip>>(StringComparer.OrdinalIgnoreCase);
        int retargetedCount = 0;

        for (int h = 0; h < TargetRetargetHeroes.Length; h++)
        {
            string heroStem = TargetRetargetHeroes[h];
            string heroPath = ModelsDir + "/" + heroStem + ".fbx";
            if (!File.Exists(Path.GetFullPath(heroPath)))
            {
                warnings.Add("Target hero FBX not found: " + heroPath);
                continue;
            }

            if (!ReadHeroRestPosesSafe(heroPath, out var heroByPath, out var heroByLeaf, warnings))
                continue;

            var heroClips = new Dictionary<string, AnimationClip>(StringComparer.OrdinalIgnoreCase);
            foreach (var kv in sourceClips)
            {
                string clipKey = kv.Key;
                AnimationClip srcClip = kv.Value;
                string outAnimPath = $"{RetargetedDir}/{heroStem}_{clipKey}.anim";

                AnimationClip retargeted = GenerateRetargetedClip(
                    srcClip,
                    clipKey,
                    outAnimPath,
                    templateByPath,
                    templateByLeaf,
                    heroByPath,
                    heroByLeaf,
                    warnings);

                if (retargeted != null)
                {
                    heroClips[clipKey] = retargeted;
                    retargetedCount++;
                }
            }

            retargetedByHero[heroStem] = heroClips;
        }

        AssetDatabase.SaveAssets();

        // 5. Build base AC_DeadlockHero.controller using C06_Paeng retargeted clips + AOC_<Hero> overrides.
        Dictionary<string, AnimationClip> baseClips = retargetedByHero.ContainsKey(BaseControllerHero)
            ? retargetedByHero[BaseControllerHero]
            : sourceClips;

        AnimatorController baseController = BuildDeadlockAnimatorController(baseClips, out int stateCount, warnings);

        var overrideByHero = new Dictionary<string, AnimatorOverrideController>(StringComparer.OrdinalIgnoreCase);
        foreach (var kv in retargetedByHero)
        {
            AnimatorOverrideController aoc = BuildHeroOverrideController(kv.Key, baseController, baseClips, kv.Value);
            if (aoc != null)
                overrideByHero[kv.Key] = aoc;
        }

        // 6. Ensure Map_BRANCH_Master.unity is enabled at EditorBuildSettings.scenes[0].
        bool buildSettingsOk = EnsureMasterSceneAtBuildIndexZero();

        // 7. Open Map_BRANCH_Master.unity, wire all scene hero Animators (Generic Avatar + AOC_<Hero>) + HUD + PSO.
        int wiredAnimators = 0;
        bool hudAttached = false;
        bool psoAttached = false;

        if (File.Exists(Path.GetFullPath(MasterScenePath)))
        {
            Scene scene = EditorSceneManager.OpenScene(MasterScenePath, OpenSceneMode.Single);
            wiredAnimators = WireAllHeroAnimatorsInScene(scene, baseController, overrideByHero, warnings);
            AttachHudAndPsoSystems(scene, out hudAttached, out psoAttached);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, MasterScenePath);
        }
        else
        {
            warnings.Add("Master scene not found: " + MasterScenePath);
        }

        AssetDatabase.SaveAssets();

        var report = new HeroAnimReport
        {
            ok = warnings.Count == 0
                 && heroesValid == 12
                 && sourceClips.Count == 6
                 && retargetedCount == TargetRetargetHeroes.Length * 6
                 && stateCount == 6
                 && wiredAnimators >= 8
                 && hudAttached
                 && psoAttached
                 && buildSettingsOk,
            heroesTotal = heroAssets.Length,
            heroesGenericValid = heroesValid,
            templateBoneCount = templateBoneCount,
            clipsCopied = clipsCopied,
            sourceClipsLoaded = sourceClips.Count,
            retargetedClipsGenerated = retargetedCount,
            overrideControllersCreated = overrideByHero.Count,
            animatorStateCount = stateCount,
            sceneAnimatorsWired = wiredAnimators,
            hudAttached = hudAttached,
            psoWarmupAttached = psoAttached,
            buildSettingsScene0Set = buildSettingsOk,
            warnings = warnings.ToArray()
        };

        return JsonUtility.ToJson(report, true);
    }

    private static string[] CollectHeroModelAssets()
    {
        var list = new List<string>(12);
        string fullDir = Path.GetFullPath(ModelsDir);
        if (!Directory.Exists(fullDir))
            return Array.Empty<string>();

        string[] files = Directory.GetFiles(fullDir, "C*.fbx", SearchOption.TopDirectoryOnly);
        Array.Sort(files, StringComparer.OrdinalIgnoreCase);

        for (int i = 0; i < files.Length; i++)
            list.Add(ModelsDir + "/" + Path.GetFileName(files[i]));

        return list.ToArray();
    }

    private static bool EnsureHeroGeneric(string heroPath, List<string> warnings)
    {
        var mi = AssetImporter.GetAtPath(heroPath) as ModelImporter;
        if (mi == null)
        {
            warnings.Add("Missing ModelImporter: " + heroPath);
            return false;
        }

        ModelImportRules.SuppressOptimizeGameObjects = false;
        ModelImportRules.ConfigureCharacterModel(mi);
        mi.SaveAndReimport();

        Avatar av = AssetDatabase.LoadAssetAtPath<Avatar>(heroPath);
        if (av == null || !av.isValid || av.isHuman)
        {
            warnings.Add($"Hero failed Generic Avatar validation: {heroPath} (valid={av != null && av.isValid}, human={av != null && av.isHuman})");
            return false;
        }

        return true;
    }

    private static bool ReadHeroRestPosesSafe(
        string heroPath,
        out Dictionary<string, BoneRestPose> byPath,
        out Dictionary<string, BoneRestPose> byLeaf,
        List<string> warnings)
    {
        int count = ReadPrefabBoneRestPoses(heroPath, out byPath, out byLeaf, warnings);
        if (count >= 20)
            return true;

        // Hero currently has optimizeGameObjects=true -> temporarily disable, read all 80 bone transforms, then restore!
        var mi = AssetImporter.GetAtPath(heroPath) as ModelImporter;
        if (mi == null)
        {
            warnings.Add("Missing ModelImporter while reading rest bones: " + heroPath);
            return false;
        }

        ModelImportRules.SuppressOptimizeGameObjects = true;
        try
        {
            mi.optimizeGameObjects = false;
            mi.SaveAndReimport();
            count = ReadPrefabBoneRestPoses(heroPath, out byPath, out byLeaf, warnings);
        }
        finally
        {
            ModelImportRules.SuppressOptimizeGameObjects = false;
            ModelImportRules.ConfigureCharacterModel(mi);
            mi.SaveAndReimport();
        }

        if (count < 20)
        {
            warnings.Add($"Hero {heroPath} only exposed {count} bones even with optimizeGameObjects=false.");
            return false;
        }

        return true;
    }

    private static int ReadPrefabBoneRestPoses(
        string fbxAssetPath,
        out Dictionary<string, BoneRestPose> byPath,
        out Dictionary<string, BoneRestPose> byLeaf,
        List<string> warnings)
    {
        byPath = new Dictionary<string, BoneRestPose>(128, StringComparer.OrdinalIgnoreCase);
        byLeaf = new Dictionary<string, BoneRestPose>(128, StringComparer.OrdinalIgnoreCase);

        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(fbxAssetPath);
        if (prefab == null)
        {
            warnings.Add("Could not load FBX prefab for bone rest poses: " + fbxAssetPath);
            return 0;
        }

        GameObject tempInst = UnityEngine.Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
        try
        {
            tempInst.transform.localScale = Vector3.one;
            Transform rootTr = tempInst.transform;
            Transform[] all = tempInst.GetComponentsInChildren<Transform>(true);

            for (int i = 0; i < all.Length; i++)
            {
                Transform tr = all[i];
                if (tr == rootTr)
                    continue;

                string relPath = AnimationUtility.CalculateTransformPath(tr, rootTr);
                var pose = new BoneRestPose
                {
                    fullPath = relPath,
                    leafName = tr.name,
                    localPosition = tr.localPosition,
                    localRotation = NormalizeQuat(tr.localRotation),
                    worldRotation = NormalizeQuat(tr.rotation)
                };

                byPath[relPath] = pose;
                if (!byLeaf.ContainsKey(tr.name))
                    byLeaf[tr.name] = pose;
            }
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(tempInst);
        }

        return byPath.Count;
    }

    private static AnimationClip GenerateRetargetedClip(
        AnimationClip srcClip,
        string clipKey,
        string outAssetPath,
        Dictionary<string, BoneRestPose> templateByPath,
        Dictionary<string, BoneRestPose> templateByLeaf,
        Dictionary<string, BoneRestPose> heroByPath,
        Dictionary<string, BoneRestPose> heroByLeaf,
        List<string> warnings)
    {
        if (srcClip == null)
            return null;

        bool shouldLoop = clipKey.IndexOf("_Loop", StringComparison.OrdinalIgnoreCase) >= 0;
        float length = Mathf.Max(srcClip.length, 1.0f / SampleFps);
        int frameCount = Mathf.Max(2, Mathf.RoundToInt(length * SampleFps) + 1);

        // Group incoming Transform curves by binding path.
        var grouped = new Dictionary<string, BoneSourceCurves>(96, StringComparer.OrdinalIgnoreCase);
        EditorCurveBinding[] bindings = AnimationUtility.GetCurveBindings(srcClip);
        for (int i = 0; i < bindings.Length; i++)
        {
            EditorCurveBinding b = bindings[i];
            if (b.type != typeof(Transform))
                continue;

            // Strip ALL m_LocalScale.* curves cleanly.
            if (b.propertyName.StartsWith("m_LocalScale", StringComparison.Ordinal))
                continue;

            if (!grouped.TryGetValue(b.path, out BoneSourceCurves sc))
            {
                sc = new BoneSourceCurves();
                grouped[b.path] = sc;
            }

            AnimationCurve curve = AnimationUtility.GetEditorCurve(srcClip, b);
            switch (b.propertyName)
            {
                case "m_LocalRotation.x": sc.rx = curve; break;
                case "m_LocalRotation.y": sc.ry = curve; break;
                case "m_LocalRotation.z": sc.rz = curve; break;
                case "m_LocalRotation.w": sc.rw = curve; break;
                case "localEulerAnglesRaw.x": sc.ex = curve; break;
                case "localEulerAnglesRaw.y": sc.ey = curve; break;
                case "localEulerAnglesRaw.z": sc.ez = curve; break;
                case "m_LocalPosition.x": sc.px = curve; break;
                case "m_LocalPosition.y": sc.py = curve; break;
                case "m_LocalPosition.z": sc.pz = curve; break;
            }
        }

        var dstClip = new AnimationClip
        {
            name = Path.GetFileNameWithoutExtension(outAssetPath),
            frameRate = SampleFps,
            legacy = false,
            wrapMode = shouldLoop ? WrapMode.Loop : WrapMode.Once
        };

        int rotBonesWritten = 0;
        bool pelvisPosWritten = false;

        foreach (var kv in grouped)
        {
            string srcPath = kv.Key;
            BoneSourceCurves sc = kv.Value;

            if (!TryResolveBone(srcPath, templateByPath, templateByLeaf, out BoneRestPose tBone))
                continue;
            if (!TryResolveBone(srcPath, heroByPath, heroByLeaf, out BoneRestPose hBone))
                continue;

            bool hasQuat = sc.rx != null && sc.ry != null && sc.rz != null && sc.rw != null;
            bool hasEuler = !hasQuat && sc.ex != null && sc.ey != null && sc.ez != null;

            if (hasQuat || hasEuler)
            {
                var kx = new Keyframe[frameCount];
                var ky = new Keyframe[frameCount];
                var kz = new Keyframe[frameCount];
                var kw = new Keyframe[frameCount];

                Quaternion invRT = Quaternion.Inverse(tBone.localRotation);
                Quaternion invWT = Quaternion.Inverse(tBone.worldRotation);
                Quaternion invWH = Quaternion.Inverse(hBone.worldRotation);
                Quaternion prevQ = hBone.localRotation;

                for (int f = 0; f < frameCount; f++)
                {
                    float t = (f == frameCount - 1) ? length : (f / SampleFps);
                    Quaternion qFbx = hasQuat
                        ? NormalizeQuat(new Quaternion(sc.rx.Evaluate(t), sc.ry.Evaluate(t), sc.rz.Evaluate(t), sc.rw.Evaluate(t)))
                        : NormalizeQuat(Quaternion.Euler(sc.ex.Evaluate(t), sc.ey.Evaluate(t), sc.ez.Evaluate(t)));

                    // Exact world-space quaternion-delta conjugation:
                    // deltaT = R_T^-1 * Q_fbx; worldDelta = W_T * deltaT * W_T^-1; deltaH = W_H^-1 * worldDelta * W_H; Q_H = R_H * deltaH
                    Quaternion deltaT = invRT * qFbx;
                    Quaternion worldDelta = tBone.worldRotation * deltaT * invWT;
                    Quaternion deltaH = invWH * worldDelta * hBone.worldRotation;
                    Quaternion qH = NormalizeQuat(hBone.localRotation * deltaH);

                    if (f > 0 && Quaternion.Dot(prevQ, qH) < 0f)
                        qH = new Quaternion(-qH.x, -qH.y, -qH.z, -qH.w);
                    prevQ = qH;

                    kx[f] = new Keyframe(t, qH.x);
                    ky[f] = new Keyframe(t, qH.y);
                    kz[f] = new Keyframe(t, qH.z);
                    kw[f] = new Keyframe(t, qH.w);
                }

                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalRotation.x", kx);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalRotation.y", ky);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalRotation.z", kz);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalRotation.w", kw);
                rotBonesWritten++;
            }

            // Keep m_LocalPosition ONLY on Armature/root/pelvis as P_H + (P_fbx - P_T); strip all child positions!
            bool isPelvis = string.Equals(hBone.leafName, "pelvis", StringComparison.OrdinalIgnoreCase);
            if (isPelvis && (sc.px != null || sc.py != null || sc.pz != null))
            {
                var kpx = new Keyframe[frameCount];
                var kpy = new Keyframe[frameCount];
                var kpz = new Keyframe[frameCount];

                for (int f = 0; f < frameCount; f++)
                {
                    float t = (f == frameCount - 1) ? length : (f / SampleFps);
                    Vector3 pFbx = new Vector3(
                        sc.px != null ? sc.px.Evaluate(t) : tBone.localPosition.x,
                        sc.py != null ? sc.py.Evaluate(t) : tBone.localPosition.y,
                        sc.pz != null ? sc.pz.Evaluate(t) : tBone.localPosition.z);

                    Vector3 pH = hBone.localPosition + (pFbx - tBone.localPosition);
                    kpx[f] = new Keyframe(t, pH.x);
                    kpy[f] = new Keyframe(t, pH.y);
                    kpz[f] = new Keyframe(t, pH.z);
                }

                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.x", kpx);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.y", kpy);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.z", kpz);
                pelvisPosWritten = true;
            }
        }

        if (rotBonesWritten == 0)
            warnings.Add($"Retargeted clip {outAssetPath} wrote 0 rotation bones (pelvisPos={pelvisPosWritten}).");

        AnimationClipSettings settings = AnimationUtility.GetAnimationClipSettings(dstClip);
        settings.loopTime = shouldLoop;
        settings.loopBlend = shouldLoop;
        settings.keepOriginalOrientation = true;
        settings.keepOriginalPositionY = true;
        settings.keepOriginalPositionXZ = true;
        settings.heightFromFeet = false;
        AnimationUtility.SetAnimationClipSettings(dstClip, settings);

        if (File.Exists(Path.GetFullPath(outAssetPath)))
            AssetDatabase.DeleteAsset(outAssetPath);

        AssetDatabase.CreateAsset(dstClip, outAssetPath);
        EditorUtility.SetDirty(dstClip);
        return dstClip;
    }

    private static void SetLinearCurve(AnimationClip clip, string path, string propertyName, Keyframe[] keys)
    {
        var curve = new AnimationCurve(keys);
        for (int i = 0; i < curve.length; i++)
        {
            AnimationUtility.SetKeyLeftTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
            AnimationUtility.SetKeyRightTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
        }

        EditorCurveBinding binding = EditorCurveBinding.FloatCurve(path, typeof(Transform), propertyName);
        AnimationUtility.SetEditorCurve(clip, binding, curve);
    }

    private static bool TryResolveBone(
        string bindingPath,
        Dictionary<string, BoneRestPose> byPath,
        Dictionary<string, BoneRestPose> byLeaf,
        out BoneRestPose pose)
    {
        if (byPath.TryGetValue(bindingPath, out pose))
            return true;

        int slash = bindingPath.LastIndexOf('/');
        string leaf = slash >= 0 ? bindingPath.Substring(slash + 1) : bindingPath;
        return byLeaf.TryGetValue(leaf, out pose);
    }

    private static Quaternion NormalizeQuat(Quaternion q)
    {
        float magSq = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w;
        if (magSq < 1e-10f)
            return Quaternion.identity;
        float inv = 1.0f / Mathf.Sqrt(magSq);
        return new Quaternion(q.x * inv, q.y * inv, q.z * inv, q.w * inv);
    }

    private static AnimationClip LoadPrimaryAnimationClip(string assetPath)
    {
        UnityEngine.Object[] subs = AssetDatabase.LoadAllAssetsAtPath(assetPath);
        for (int i = 0; i < subs.Length; i++)
        {
            if (subs[i] is AnimationClip clip && !clip.name.StartsWith("__preview__", StringComparison.OrdinalIgnoreCase))
                return clip;
        }
        return null;
    }

    private static AnimatorController BuildDeadlockAnimatorController(
        Dictionary<string, AnimationClip> clips,
        out int stateCount,
        List<string> warnings)
    {
        if (File.Exists(Path.GetFullPath(ControllerPath)))
            AssetDatabase.DeleteAsset(ControllerPath);

        AnimatorController ac = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);

        // Exact parameter contract matching DeadlockHeroController.cs!
        ac.AddParameter("Speed", AnimatorControllerParameterType.Float);
        ac.AddParameter(new AnimatorControllerParameter { name = "Grounded", type = AnimatorControllerParameterType.Bool, defaultBool = true });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsZiplining", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsCrouching", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter("DashTrigger", AnimatorControllerParameterType.Trigger);
        ac.AddParameter("JumpTrigger", AnimatorControllerParameterType.Trigger);

        AnimatorStateMachine sm = ac.layers[0].stateMachine;

        AnimatorState sIdle = AddState(sm, "Idle", GetClip(clips, "Anim_Idle_Loop", warnings), new Vector3(260, 120, 0));
        AnimatorState sRun = AddState(sm, "Run", GetClip(clips, "Anim_Run_Loop", warnings), new Vector3(540, 120, 0));
        AnimatorState sCrouch = AddState(sm, "CrouchIdle", GetClip(clips, "Anim_CrouchIdle_Loop", warnings), new Vector3(260, 260, 0));
        AnimatorState sJump = AddState(sm, "Jump", GetClip(clips, "Anim_Jump_Loop", warnings), new Vector3(540, -20, 0));
        AnimatorState sDash = AddState(sm, "Dash", GetClip(clips, "Anim_Dash", warnings), new Vector3(260, -20, 0));
        AnimatorState sZipline = AddState(sm, "ZiplineHang", GetClip(clips, "Anim_ZiplineHang_Loop", warnings), new Vector3(0, -20, 0));

        sm.defaultState = sIdle;
        stateCount = sm.states.Length;

        // Idle <-> Run
        var tIdleRun = sIdle.AddTransition(sRun);
        ConfigureSnappyTransition(tIdleRun, 0.10f);
        tIdleRun.AddCondition(AnimatorConditionMode.Greater, 0.25f, "Speed");

        var tRunIdle = sRun.AddTransition(sIdle);
        ConfigureSnappyTransition(tRunIdle, 0.10f);
        tRunIdle.AddCondition(AnimatorConditionMode.Less, 0.20f, "Speed");

        // Idle / Run <-> CrouchIdle
        var tIdleCrouch = sIdle.AddTransition(sCrouch);
        ConfigureSnappyTransition(tIdleCrouch, 0.08f);
        tIdleCrouch.AddCondition(AnimatorConditionMode.If, 0f, "IsCrouching");

        var tRunCrouch = sRun.AddTransition(sCrouch);
        ConfigureSnappyTransition(tRunCrouch, 0.08f);
        tRunCrouch.AddCondition(AnimatorConditionMode.If, 0f, "IsCrouching");

        var tCrouchIdle = sCrouch.AddTransition(sIdle);
        ConfigureSnappyTransition(tCrouchIdle, 0.08f);
        tCrouchIdle.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsCrouching");

        // AnyState -> ZiplineHang -> Idle
        var tAnyZip = sm.AddAnyStateTransition(sZipline);
        ConfigureSnappyTransition(tAnyZip, 0.08f);
        tAnyZip.canTransitionToSelf = false;
        tAnyZip.AddCondition(AnimatorConditionMode.If, 0f, "IsZiplining");

        var tZipIdle = sZipline.AddTransition(sIdle);
        ConfigureSnappyTransition(tZipIdle, 0.10f);
        tZipIdle.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsZiplining");

        // AnyState -> Dash -> Idle / Run
        var tAnyDash = sm.AddAnyStateTransition(sDash);
        ConfigureSnappyTransition(tAnyDash, 0.05f);
        tAnyDash.canTransitionToSelf = false;
        tAnyDash.AddCondition(AnimatorConditionMode.If, 0f, "DashTrigger");

        var tDashRun = sDash.AddTransition(sRun);
        tDashRun.hasExitTime = true;
        tDashRun.exitTime = 0.85f;
        tDashRun.hasFixedDuration = true;
        tDashRun.duration = 0.08f;
        tDashRun.AddCondition(AnimatorConditionMode.Greater, 0.25f, "Speed");

        var tDashIdle = sDash.AddTransition(sIdle);
        tDashIdle.hasExitTime = true;
        tDashIdle.exitTime = 0.85f;
        tDashIdle.hasFixedDuration = true;
        tDashIdle.duration = 0.08f;

        // AnyState -> Jump (Trigger) + Idle/Run -> Jump (Grounded == false) -> Idle/Run (Grounded == true)
        var tAnyJump = sm.AddAnyStateTransition(sJump);
        ConfigureSnappyTransition(tAnyJump, 0.06f);
        tAnyJump.canTransitionToSelf = false;
        tAnyJump.AddCondition(AnimatorConditionMode.If, 0f, "JumpTrigger");
        tAnyJump.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsZiplining");

        var tIdleAir = sIdle.AddTransition(sJump);
        ConfigureSnappyTransition(tIdleAir, 0.10f);
        tIdleAir.AddCondition(AnimatorConditionMode.IfNot, 0f, "Grounded");
        tIdleAir.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsZiplining");

        var tRunAir = sRun.AddTransition(sJump);
        ConfigureSnappyTransition(tRunAir, 0.10f);
        tRunAir.AddCondition(AnimatorConditionMode.IfNot, 0f, "Grounded");
        tRunAir.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsZiplining");

        var tJumpRun = sJump.AddTransition(sRun);
        ConfigureSnappyTransition(tJumpRun, 0.08f);
        tJumpRun.AddCondition(AnimatorConditionMode.If, 0f, "Grounded");
        tJumpRun.AddCondition(AnimatorConditionMode.Greater, 0.25f, "Speed");

        var tJumpIdle = sJump.AddTransition(sIdle);
        ConfigureSnappyTransition(tJumpIdle, 0.08f);
        tJumpIdle.AddCondition(AnimatorConditionMode.If, 0f, "Grounded");
        tJumpIdle.AddCondition(AnimatorConditionMode.Less, 0.25f, "Speed");

        EditorUtility.SetDirty(ac);
        return ac;
    }

    private static AnimatorOverrideController BuildHeroOverrideController(
        string heroStem,
        AnimatorController baseController,
        Dictionary<string, AnimationClip> baseClips,
        Dictionary<string, AnimationClip> heroClips)
    {
        string aocPath = $"{AnimatorsDir}/AOC_{heroStem}.overrideController";
        if (File.Exists(Path.GetFullPath(aocPath)))
            AssetDatabase.DeleteAsset(aocPath);

        var aoc = new AnimatorOverrideController(baseController)
        {
            name = "AOC_" + heroStem
        };

        var overrides = new List<KeyValuePair<AnimationClip, AnimationClip>>();
        aoc.GetOverrides(overrides);

        // Map base clip reference -> clipKey -> hero retargeted clip.
        var baseClipToKey = new Dictionary<AnimationClip, string>();
        foreach (var kv in baseClips)
        {
            if (kv.Value != null)
                baseClipToKey[kv.Value] = kv.Key;
        }

        for (int i = 0; i < overrides.Count; i++)
        {
            AnimationClip orig = overrides[i].Key;
            if (orig != null && baseClipToKey.TryGetValue(orig, out string key) &&
                heroClips.TryGetValue(key, out AnimationClip replacement) && replacement != null)
            {
                overrides[i] = new KeyValuePair<AnimationClip, AnimationClip>(orig, replacement);
            }
        }

        aoc.ApplyOverrides(overrides);
        AssetDatabase.CreateAsset(aoc, aocPath);
        EditorUtility.SetDirty(aoc);
        return aoc;
    }

    private static AnimatorState AddState(AnimatorStateMachine sm, string name, AnimationClip clip, Vector3 pos)
    {
        AnimatorState state = sm.AddState(name, pos);
        state.motion = clip;
        state.writeDefaultValues = true;
        state.iKOnFeet = false; // Generic rig
        return state;
    }

    private static void ConfigureSnappyTransition(AnimatorStateTransition tr, float duration)
    {
        tr.hasExitTime = false;
        tr.hasFixedDuration = true;
        tr.duration = duration;
    }

    private static AnimationClip GetClip(Dictionary<string, AnimationClip> map, string key, List<string> warnings)
    {
        if (map.TryGetValue(key, out AnimationClip clip) && clip != null)
            return clip;
        warnings.Add("Missing clip for Animator state: " + key);
        return null;
    }

    private static bool EnsureMasterSceneAtBuildIndexZero()
    {
        var updated = new List<EditorBuildSettingsScene>
        {
            new EditorBuildSettingsScene(MasterScenePath, true)
        };

        EditorBuildSettingsScene[] existing = EditorBuildSettings.scenes;
        if (existing != null)
        {
            for (int i = 0; i < existing.Length; i++)
            {
                if (existing[i] == null || string.IsNullOrEmpty(existing[i].path))
                    continue;
                if (string.Equals(existing[i].path, MasterScenePath, StringComparison.OrdinalIgnoreCase))
                    continue;
                updated.Add(existing[i]);
            }
        }

        EditorBuildSettings.scenes = updated.ToArray();
        return EditorBuildSettings.scenes.Length > 0
            && string.Equals(EditorBuildSettings.scenes[0].path, MasterScenePath, StringComparison.OrdinalIgnoreCase)
            && EditorBuildSettings.scenes[0].enabled;
    }

    private static int WireAllHeroAnimatorsInScene(
        Scene scene,
        AnimatorController baseController,
        Dictionary<string, AnimatorOverrideController> overrideByHero,
        List<string> warnings)
    {
        int wired = 0;
        GameObject[] roots = scene.GetRootGameObjects();
        var processed = new HashSet<Animator>();

        for (int r = 0; r < roots.Length; r++)
        {
            Animator[] animators = roots[r].GetComponentsInChildren<Animator>(true);
            for (int i = 0; i < animators.Length; i++)
            {
                Animator anim = animators[i];
                if (anim == null || !processed.Add(anim))
                    continue;

                string heroAssetPath = ResolveHeroAssetPath(anim.gameObject);
                if (string.IsNullOrEmpty(heroAssetPath))
                    continue;

                Avatar heroAvatar = AssetDatabase.LoadAssetAtPath<Avatar>(heroAssetPath);
                if (heroAvatar == null || !heroAvatar.isValid || heroAvatar.isHuman)
                {
                    warnings.Add($"Skipping Animator on {anim.gameObject.name}: missing valid Generic Avatar at {heroAssetPath}");
                    continue;
                }

                string heroStem = Path.GetFileNameWithoutExtension(heroAssetPath);
                RuntimeAnimatorController ctrl = overrideByHero.TryGetValue(heroStem, out AnimatorOverrideController aoc) && aoc != null
                    ? (RuntimeAnimatorController)aoc
                    : baseController;

                anim.avatar = heroAvatar;
                anim.runtimeAnimatorController = ctrl;
                anim.applyRootMotion = false;
                anim.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
                EditorUtility.SetDirty(anim);
                wired++;
            }
        }

        return wired;
    }

    private static string ResolveHeroAssetPath(GameObject go)
    {
        string prefabPath = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(go);
        if (!string.IsNullOrEmpty(prefabPath) &&
            prefabPath.Replace('\\', '/').StartsWith(ModelsDir + "/", StringComparison.OrdinalIgnoreCase))
        {
            return prefabPath.Replace('\\', '/');
        }

        string name = go.name;
        string[] heroAssets = CollectHeroModelAssets();
        for (int i = 0; i < heroAssets.Length; i++)
        {
            string stem = Path.GetFileNameWithoutExtension(heroAssets[i]);
            if (name.IndexOf(stem, StringComparison.OrdinalIgnoreCase) >= 0)
                return heroAssets[i];
        }

        return null;
    }

    private static void AttachHudAndPsoSystems(Scene scene, out bool hudAttached, out bool psoAttached)
    {
        DeadlockHeroController heroCtrl = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();

        GameObject sysRoot = null;
        GameObject[] roots = scene.GetRootGameObjects();
        for (int i = 0; i < roots.Length; i++)
        {
            if (roots[i].name == "BRANCH_RuntimeSystems")
            {
                sysRoot = roots[i];
                break;
            }
        }

        if (sysRoot == null)
            sysRoot = new GameObject("BRANCH_RuntimeSystems");

        BranchMobileHudOverlay hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
        if (hud == null)
            hud = sysRoot.AddComponent<BranchMobileHudOverlay>();

        hud.heroController = heroCtrl;
        hud.startVisible = true;
        hud.BuildHudIfNeeded();

        Texture minimapTex = AssetDatabase.LoadAssetAtPath<Texture>(RenderedMinimapPath);
        if (minimapTex != null)
            hud.SetMinimapTexture(minimapTex);

        EditorUtility.SetDirty(hud);
        hudAttached = hud != null && hud.hudCanvas != null;

        BranchPsoWarmup pso = UnityEngine.Object.FindAnyObjectByType<BranchPsoWarmup>();
        if (pso == null)
            pso = sysRoot.AddComponent<BranchPsoWarmup>();

        pso.targetAndroidQualityTier = 1;
        pso.lowTierSwapchainScale = 0.75f;
        pso.psoBatchPerFrame = 8;
        EditorUtility.SetDirty(pso);
        psoAttached = pso != null;
    }

    private static void EnsureDir(string assetDir)
    {
        string full = Path.GetFullPath(assetDir);
        if (!Directory.Exists(full))
            Directory.CreateDirectory(full);
    }

    private static bool CopyIfChanged(string srcPath, string dstPath)
    {
        if (File.Exists(dstPath))
        {
            var s = new FileInfo(srcPath);
            var d = new FileInfo(dstPath);
            if (s.Length == d.Length && s.LastWriteTimeUtc <= d.LastWriteTimeUtc)
                return false;
        }
        File.Copy(srcPath, dstPath, overwrite: true);
        return true;
    }
}
