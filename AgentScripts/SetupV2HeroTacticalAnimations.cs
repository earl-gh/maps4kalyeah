using System;
using System.Collections.Generic;
using System.IO;
using Branch.Editor;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

/// <summary>
/// V2 Gate 4 Tactical Hero Animation Retargeter & Animator Controller Builder (outside Assets/ — zero domain reloads).
/// Run via `@unity-tech`:
///   unity command script run --file AgentScripts/SetupV2HeroTacticalAnimations.cs --entry BranchV2HeroAnims.ApplyAll
///
/// 1. Reimports all 12 repaired Hero FBXs (C01_Narda..C12_Domeng, exact 1.300m atomic bone scale, cleaned weights,
///    tucked C08_Karding cape <= +-0.28m) as Generic (CreateFromThisModel, optimizeGameObjects=true, 4 UE5 sockets).
/// 2. Reimports all 12 V2 Generic Tactical Animation FBXs as Generic w/ preserveHierarchy=true.
/// 3. Performs exact world-space quaternion-delta conjugation + pelvis hips-height-ratio scaled translation
///    (ZERO scale curves, ZERO non-pelvis translation curves!) generating 12 x 12 = 144 crisp Generic .anim clips
///    in Assets/_Project/Characters/Animations/Retargeted/<Hero>_<Clip>.anim.
/// 4. Builds AC_DeadlockHero.controller with 2D Freeform Directional Strafe Blend Tree (MoveRight, MoveForward)
///    + Walk_Silent + Aim_ADS + CrouchIdle + CrouchWalk + Jump + Vault_Low + Plant_Defuse, and creates
///    AOC_<Hero>.overrideController for all 12 heroes!
/// </summary>
public static class BranchV2HeroAnims
{
    private const string SourceAnimDir = @"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Animations";
    private const string ModelsDir = "Assets/_Project/Characters/Models";
    private const string AnimsDir = "Assets/_Project/Characters/Animations";
    private const string RetargetedDir = AnimsDir + "/Retargeted";
    private const string AnimatorsDir = "Assets/_Project/Characters/Animators";
    private const string ControllerPath = AnimatorsDir + "/AC_DeadlockHero.controller";
    private const string BaseControllerHero = "C01_Narda";
    private const float SampleFps = 30.0f;

    private static readonly string[] ClipFileNames =
    {
        "Anim_CombatIdle_Loop.fbx",
        "Anim_Run_Fwd_Loop.fbx",
        "Anim_Run_Back_Loop.fbx",
        "Anim_Run_Left_Loop.fbx",
        "Anim_Run_Right_Loop.fbx",
        "Anim_Walk_Silent_Loop.fbx",
        "Anim_CrouchIdle_Loop.fbx",
        "Anim_CrouchWalk_Loop.fbx",
        "Anim_Aim_ADS_Loop.fbx",
        "Anim_Jump.fbx",
        "Anim_Vault_Low.fbx",
        "Anim_Plant_Defuse_Loop.fbx"
    };

    private static readonly string[] AllTwelveHeroes =
    {
        "C01_Narda", "C02_Jumong", "C03_Inggo", "C04_Jopay",
        "C05_Oriang", "C06_Paeng", "C07_Kikay", "C08_Karding",
        "C09_Manoy", "C10_Tere", "C11_Pamela", "C12_Domeng"
    };

    private sealed class BoneRestPose
    {
        public string fullPath;
        public string leafName;
        public Vector3 localPosition;
        public Vector3 worldPosition;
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
    private sealed class V2HeroAnimReport
    {
        public bool ok;
        public int heroesValid;
        public int sourceClipsLoaded;
        public int retargetedClipsGenerated;
        public int overrideControllersCreated;
        public int animatorStateCount;
        public string[] warnings;
    }

    public static string ApplyAll()
    {
        var warnings = new List<string>();
        EnsureDir(AnimsDir);
        EnsureDir(RetargetedDir);
        EnsureDir(AnimatorsDir);

        // 1. Reimport all 12 repaired Hero FBXs as Generic (preserving exact .meta GUIDs!).
        int heroesValid = 0;
        for (int i = 0; i < AllTwelveHeroes.Length; i++)
        {
            string heroPath = $"{ModelsDir}/{AllTwelveHeroes[i]}.fbx";
            if (!File.Exists(Path.GetFullPath(heroPath)))
            {
                warnings.Add("Missing Hero FBX: " + heroPath);
                continue;
            }
            if (EnsureHeroGeneric(heroPath, warnings))
                heroesValid++;
        }

        // 2. Sync & import all 12 V2 Generic tactical animation FBXs.
        var sourceClips = new Dictionary<string, AnimationClip>(StringComparer.OrdinalIgnoreCase);
        for (int i = 0; i < ClipFileNames.Length; i++)
        {
            string fileName = ClipFileNames[i];
            string srcPath = Path.Combine(SourceAnimDir, fileName);
            string dstAsset = AnimsDir + "/" + fileName;
            if (File.Exists(srcPath))
                CopyIfChanged(srcPath, Path.GetFullPath(dstAsset));
        }

        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

        for (int i = 0; i < ClipFileNames.Length; i++)
        {
            string fileName = ClipFileNames[i];
            string dstAsset = AnimsDir + "/" + fileName;
            var mi = AssetImporter.GetAtPath(dstAsset) as ModelImporter;
            if (mi == null)
            {
                warnings.Add("Missing ModelImporter: " + dstAsset);
                continue;
            }

            ModelImportRules.ConfigureCharacterAnimation(mi);
            mi.SaveAndReimport();

            AnimationClip clip = LoadPrimaryAnimationClip(dstAsset);
            string stem = Path.GetFileNameWithoutExtension(fileName);
            if (clip != null && (mi.clipAnimations == null || mi.clipAnimations.Length == 0 ||
                !string.Equals(clip.name, stem, StringComparison.OrdinalIgnoreCase)))
            {
                ModelImportRules.ConfigureAnimationClips(mi, dstAsset);
                mi.SaveAndReimport();
                clip = LoadPrimaryAnimationClip(dstAsset);
            }

            if (clip != null)
                sourceClips[stem] = clip;
            else
                warnings.Add("No Generic AnimationClip found in " + dstAsset);
        }

        // 3. Read canonical 80-bone TRUE Rest A-Pose template from C01_Narda.fbx!
        // (Anim_CombatIdle_Loop.fbx stores Frame 1 CombatIdle inside its FBX scene transform; reading it as rest pose
        // would subtract CombatIdle out of itself into static A-Pose! C01_Narda.fbx holds the true canonical Rest A-Pose.)
        string templateFbxPath = ModelsDir + "/C01_Narda.fbx";
        if (!ReadHeroRestPosesSafe(templateFbxPath, out var templateByPath, out var templateByLeaf, warnings))
            warnings.Add($"Canonical rest-pose template {templateFbxPath} failed to load >=20 bones.");

        float templatePelvisH = templateByLeaf.TryGetValue("pelvis", out var tPelv)
            ? Mathf.Max(0.15f, tPelv.worldPosition.y)
            : 0.6827f;

        // 4. Retarget all 12 clips onto ALL 12 heroes (144 clean Generic .anim clips).
        var retargetedByHero = new Dictionary<string, Dictionary<string, AnimationClip>>(StringComparer.OrdinalIgnoreCase);
        int retargetedCount = 0;

        for (int h = 0; h < AllTwelveHeroes.Length; h++)
        {
            string heroStem = AllTwelveHeroes[h];
            string heroPath = $"{ModelsDir}/{heroStem}.fbx";
            if (!ReadHeroRestPosesSafe(heroPath, out var heroByPath, out var heroByLeaf, warnings))
                continue;

            float heroPelvisH = heroByLeaf.TryGetValue("pelvis", out var hPelv)
                ? Mathf.Max(0.15f, hPelv.worldPosition.y)
                : templatePelvisH;
            float hipsScaleRatio = Mathf.Clamp(heroPelvisH / templatePelvisH, 0.70f, 1.30f);

            var heroClips = new Dictionary<string, AnimationClip>(StringComparer.OrdinalIgnoreCase);
            foreach (var kv in sourceClips)
            {
                string clipKey = kv.Key;
                string outAnimPath = $"{RetargetedDir}/{heroStem}_{clipKey}.anim";
                AnimationClip retargeted = GenerateRetargetedClip(
                    kv.Value,
                    clipKey,
                    outAnimPath,
                    templateByPath,
                    templateByLeaf,
                    heroByPath,
                    heroByLeaf,
                    hipsScaleRatio,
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

        // 5. Build V2 Tactical AC_DeadlockHero.controller + 12 per-hero AOC_<Hero>.overrideController assets.
        Dictionary<string, AnimationClip> baseClips = retargetedByHero.ContainsKey(BaseControllerHero)
            ? retargetedByHero[BaseControllerHero]
            : sourceClips;

        AnimatorController baseController = BuildTacticalAnimatorController(baseClips, out int stateCount, warnings);

        int aocCount = 0;
        foreach (var kv in retargetedByHero)
        {
            if (BuildHeroOverrideController(kv.Key, baseController, baseClips, kv.Value) != null)
                aocCount++;
        }

        AssetDatabase.SaveAssets();

        var report = new V2HeroAnimReport
        {
            ok = warnings.Count == 0
                 && heroesValid == 12
                 && sourceClips.Count == 12
                 && retargetedCount == 144
                 && aocCount == 12,
            heroesValid = heroesValid,
            sourceClipsLoaded = sourceClips.Count,
            retargetedClipsGenerated = retargetedCount,
            overrideControllersCreated = aocCount,
            animatorStateCount = stateCount,
            warnings = warnings.ToArray()
        };

        return JsonUtility.ToJson(report, true);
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
            warnings.Add($"Hero failed Generic Avatar validation: {heroPath}");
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
            warnings.Add($"Hero {heroPath} only exposed {count} bones.");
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
            warnings.Add("Could not load FBX prefab: " + fbxAssetPath);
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
                    worldPosition = tr.position,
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
        float hipsScaleRatio,
        List<string> warnings)
    {
        if (srcClip == null)
            return null;

        bool shouldLoop = clipKey.IndexOf("_Loop", StringComparison.OrdinalIgnoreCase) >= 0;
        float length = Mathf.Max(srcClip.length, 1.0f / SampleFps);
        int frameCount = Mathf.Max(2, Mathf.RoundToInt(length * SampleFps) + 1);

        var grouped = new Dictionary<string, BoneSourceCurves>(96, StringComparer.OrdinalIgnoreCase);
        EditorCurveBinding[] bindings = AnimationUtility.GetCurveBindings(srcClip);
        for (int i = 0; i < bindings.Length; i++)
        {
            EditorCurveBinding b = bindings[i];
            if (b.type != typeof(Transform))
                continue;
            // NEVER scale bones!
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

                    // Exact rest-pose world-space quaternion-delta conjugation:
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

            // Keep m_LocalPosition STRICTLY on pelvis ONLY, scaled by hips-height ratio (ZERO limb translation!)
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

                    Vector3 pH = hBone.localPosition + (pFbx - tBone.localPosition) * hipsScaleRatio;
                    kpx[f] = new Keyframe(t, pH.x);
                    kpy[f] = new Keyframe(t, pH.y);
                    kpz[f] = new Keyframe(t, pH.z);
                }

                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.x", kpx);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.y", kpy);
                SetLinearCurve(dstClip, hBone.fullPath, "m_LocalPosition.z", kpz);
            }
        }

        if (rotBonesWritten == 0)
            warnings.Add($"Retargeted clip {outAssetPath} wrote 0 rotation bones.");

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

    private static AnimatorController BuildTacticalAnimatorController(
        Dictionary<string, AnimationClip> clips,
        out int stateCount,
        List<string> warnings)
    {
        if (File.Exists(Path.GetFullPath(ControllerPath)))
            AssetDatabase.DeleteAsset(ControllerPath);

        AnimatorController ac = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);

        // V2 Valorant x Deadlock Tactical Animator Parameters (1:1 exact match to DeadlockHeroController.cs!)
        ac.AddParameter("Speed", AnimatorControllerParameterType.Float);
        ac.AddParameter("MoveForward", AnimatorControllerParameterType.Float);
        ac.AddParameter("MoveRight", AnimatorControllerParameterType.Float);
        ac.AddParameter(new AnimatorControllerParameter { name = "Grounded", type = AnimatorControllerParameterType.Bool, defaultBool = true });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsCrouching", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsSilentWalking", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsAds", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsVaulting", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter(new AnimatorControllerParameter { name = "IsPlanting", type = AnimatorControllerParameterType.Bool, defaultBool = false });
        ac.AddParameter("JumpTrigger", AnimatorControllerParameterType.Trigger);
        ac.AddParameter("VaultTrigger", AnimatorControllerParameterType.Trigger);

        AnimatorStateMachine sm = ac.layers[0].stateMachine;

        // 2D Freeform Directional Combat-Strafe Blend Tree (CombatIdle + Run_Fwd/Back/Left/Right)
        var bt = new BlendTree
        {
            name = "BT_CombatStrafe",
            blendType = BlendTreeType.FreeformDirectional2D,
            blendParameter = "MoveRight",
            blendParameterY = "MoveForward",
            useAutomaticThresholds = false
        };
        AssetDatabase.AddObjectToAsset(bt, ac);

        bt.AddChild(GetClip(clips, "Anim_CombatIdle_Loop", warnings), new Vector2(0f, 0f));
        bt.AddChild(GetClip(clips, "Anim_Run_Fwd_Loop", warnings), new Vector2(0f, 1f));
        bt.AddChild(GetClip(clips, "Anim_Run_Back_Loop", warnings), new Vector2(0f, -1f));
        bt.AddChild(GetClip(clips, "Anim_Run_Left_Loop", warnings), new Vector2(-1f, 0f));
        bt.AddChild(GetClip(clips, "Anim_Run_Right_Loop", warnings), new Vector2(1f, 0f));

        AnimatorState sLocomotion = sm.AddState("Locomotion", new Vector3(280, 120, 0));
        sLocomotion.motion = bt;
        sLocomotion.writeDefaultValues = true;
        sLocomotion.iKOnFeet = false;

        AnimatorState sWalkSilent = AddState(sm, "Walk_Silent", GetClip(clips, "Anim_Walk_Silent_Loop", warnings), new Vector3(560, 120, 0));
        AnimatorState sAimAds = AddState(sm, "Aim_ADS", GetClip(clips, "Anim_Aim_ADS_Loop", warnings), new Vector3(560, 220, 0));
        AnimatorState sCrouchIdle = AddState(sm, "CrouchIdle", GetClip(clips, "Anim_CrouchIdle_Loop", warnings), new Vector3(280, 280, 0));
        AnimatorState sCrouchWalk = AddState(sm, "CrouchWalk", GetClip(clips, "Anim_CrouchWalk_Loop", warnings), new Vector3(560, 320, 0));
        AnimatorState sJump = AddState(sm, "Jump", GetClip(clips, "Anim_Jump", warnings), new Vector3(280, -40, 0));
        AnimatorState sVaultLow = AddState(sm, "Vault_Low", GetClip(clips, "Anim_Vault_Low", warnings), new Vector3(560, -40, 0));
        AnimatorState sPlantDefuse = AddState(sm, "Plant_Defuse", GetClip(clips, "Anim_Plant_Defuse_Loop", warnings), new Vector3(20, 220, 0));

        sm.defaultState = sLocomotion;
        stateCount = sm.states.Length;

        // Locomotion <-> Walk_Silent
        var tLocoWalk = sLocomotion.AddTransition(sWalkSilent);
        ConfigureSnappyTransition(tLocoWalk, 0.10f);
        tLocoWalk.AddCondition(AnimatorConditionMode.If, 0f, "IsSilentWalking");
        tLocoWalk.AddCondition(AnimatorConditionMode.Greater, 0.25f, "Speed");

        var tWalkLoco1 = sWalkSilent.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tWalkLoco1, 0.10f);
        tWalkLoco1.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsSilentWalking");

        var tWalkLoco2 = sWalkSilent.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tWalkLoco2, 0.10f);
        tWalkLoco2.AddCondition(AnimatorConditionMode.Less, 0.20f, "Speed");

        // Locomotion <-> Aim_ADS (when standing still & aiming)
        var tLocoAds = sLocomotion.AddTransition(sAimAds);
        ConfigureSnappyTransition(tLocoAds, 0.10f);
        tLocoAds.AddCondition(AnimatorConditionMode.If, 0f, "IsAds");
        tLocoAds.AddCondition(AnimatorConditionMode.Less, 0.35f, "Speed");

        var tAdsLoco1 = sAimAds.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tAdsLoco1, 0.10f);
        tAdsLoco1.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsAds");

        var tAdsLoco2 = sAimAds.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tAdsLoco2, 0.10f);
        tAdsLoco2.AddCondition(AnimatorConditionMode.Greater, 0.45f, "Speed");

        // Locomotion / Walk_Silent / Aim_ADS <-> CrouchIdle <-> CrouchWalk
        foreach (var st in new[] { sLocomotion, sWalkSilent, sAimAds })
        {
            var tToCrouch = st.AddTransition(sCrouchIdle);
            ConfigureSnappyTransition(tToCrouch, 0.08f);
            tToCrouch.AddCondition(AnimatorConditionMode.If, 0f, "IsCrouching");
        }

        var tCrouchToWalk = sCrouchIdle.AddTransition(sCrouchWalk);
        ConfigureSnappyTransition(tCrouchToWalk, 0.10f);
        tCrouchToWalk.AddCondition(AnimatorConditionMode.Greater, 0.25f, "Speed");

        var tCrouchWalkToIdle = sCrouchWalk.AddTransition(sCrouchIdle);
        ConfigureSnappyTransition(tCrouchWalkToIdle, 0.10f);
        tCrouchWalkToIdle.AddCondition(AnimatorConditionMode.Less, 0.20f, "Speed");

        foreach (var st in new[] { sCrouchIdle, sCrouchWalk })
        {
            var tStand = st.AddTransition(sLocomotion);
            ConfigureSnappyTransition(tStand, 0.08f);
            tStand.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsCrouching");
        }

        // AnyState -> Plant_Defuse -> Locomotion
        var tAnyPlant = sm.AddAnyStateTransition(sPlantDefuse);
        ConfigureSnappyTransition(tAnyPlant, 0.10f);
        tAnyPlant.canTransitionToSelf = false;
        tAnyPlant.AddCondition(AnimatorConditionMode.If, 0f, "IsPlanting");

        var tPlantExit = sPlantDefuse.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tPlantExit, 0.10f);
        tPlantExit.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsPlanting");

        // AnyState -> Vault_Low -> Locomotion
        var tAnyVault = sm.AddAnyStateTransition(sVaultLow);
        ConfigureSnappyTransition(tAnyVault, 0.05f);
        tAnyVault.canTransitionToSelf = false;
        tAnyVault.AddCondition(AnimatorConditionMode.If, 0f, "VaultTrigger");

        var tVaultExit = sVaultLow.AddTransition(sLocomotion);
        tVaultExit.hasExitTime = false;
        tVaultExit.hasFixedDuration = true;
        tVaultExit.duration = 0.06f;
        tVaultExit.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsVaulting");

        var tVaultAutoExit = sVaultLow.AddTransition(sLocomotion);
        tVaultAutoExit.hasExitTime = true;
        tVaultAutoExit.exitTime = 0.92f;
        tVaultAutoExit.hasFixedDuration = true;
        tVaultAutoExit.duration = 0.06f;

        // AnyState -> Jump -> Locomotion
        var tAnyJump = sm.AddAnyStateTransition(sJump);
        ConfigureSnappyTransition(tAnyJump, 0.06f);
        tAnyJump.canTransitionToSelf = false;
        tAnyJump.AddCondition(AnimatorConditionMode.If, 0f, "JumpTrigger");

        var tJumpLand = sJump.AddTransition(sLocomotion);
        ConfigureSnappyTransition(tJumpLand, 0.08f);
        tJumpLand.AddCondition(AnimatorConditionMode.If, 0f, "Grounded");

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

        var aoc = new AnimatorOverrideController(baseController) { name = "AOC_" + heroStem };
        var overrides = new List<KeyValuePair<AnimationClip, AnimationClip>>();
        aoc.GetOverrides(overrides);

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
                heroClips.TryGetValue(key, out AnimationClip repl) && repl != null)
            {
                overrides[i] = new KeyValuePair<AnimationClip, AnimationClip>(orig, repl);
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
        state.iKOnFeet = false;
        return state;
    }

    private static void ConfigureSnappyTransition(AnimatorStateTransition tr, float duration)
    {
        tr.hasExitTime = false;
        tr.hasFixedDuration = true;
        tr.duration = duration;
        tr.offset = 0f;
    }

    private static AnimationClip GetClip(Dictionary<string, AnimationClip> dict, string key, List<string> warnings)
    {
        if (dict.TryGetValue(key, out AnimationClip clip) && clip != null)
            return clip;
        warnings.Add("Missing clip for Animator state: " + key);
        return null;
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

    private static void EnsureDir(string assetDir)
    {
        string full = Path.GetFullPath(assetDir);
        if (!Directory.Exists(full))
            Directory.CreateDirectory(full);
    }

    private static bool CopyIfChanged(string srcFull, string dstFull)
    {
        if (File.Exists(dstFull))
        {
            var a = new FileInfo(srcFull);
            var b = new FileInfo(dstFull);
            if (a.Length == b.Length && a.LastWriteTimeUtc == b.LastWriteTimeUtc)
                return false;
        }
        File.Copy(srcFull, dstFull, true);
        return true;
    }
}
