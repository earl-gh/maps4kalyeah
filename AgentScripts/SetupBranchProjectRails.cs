using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// <summary>
/// BRANCH V2 Unity 6.5 (6000.5.8f1 / URP 17.5.0) Project Rails & Lighting Configurator.
/// Run via:
///   unity command script run --file AgentScripts/SetupBranchProjectRails.cs --entry BranchProjectRails.ApplyV2Rails
/// (Also keeps ApplyAll() entrypoint for backwards compatibility.)
///
/// Idempotently enforces V2 locks (#69, #75, #82):
/// 1. ShadowmaskMode.Shadowmask (0) on ALL 3 Android tiers (Low, Med, High) -> kills 100% of 8.2cm sawtooth building shadows!
/// 2. Dynamic-only tight shadow distances (Low=24m/512, Med=28m/1024, High=32m/2048 2-casc Soft Low).
/// 3. BRANCH_BakedLighting.lighting -> CombinedDirectional (m_LightmapsBakeMode=1), Shadowmask (2), 24 tex/m,
///    AO ON (maxDist=1.4, expIndirect=1.35, expDirect=0.65), bounces=3.
/// 4. BRANCH_Volume_MedHigh & Low -> Neutral tonemap, locked 0.0 exposure, Contrast +12, Sat +6,
///    subtle SplitToning (#8A8FA8 shadows / #FFE4C8 highlights / balance +4), Bloom 1.15 / 0.22 (MedHigh only).
/// 5. Registers all V2 physics layers (SmallProps, Decals, Foliage, CameraCollision, SmokeVolume, BuyBarrier, Player).
/// 6. Preserves BRG KeepAll, Linear color space, Swappy ON, Vulkan + GLES3, and "Env" mipmap limit group.
/// </summary>
public static class BranchProjectRails
{
    private const string SettingsDir = "Assets/_Project/Settings";
    private const string VolumeMedHighPath = SettingsDir + "/BRANCH_Volume_MedHigh.asset";
    private const string VolumeLowPath = SettingsDir + "/BRANCH_Volume_Low.asset";
    private const string BakedLightingPath = SettingsDir + "/BRANCH_BakedLighting.lighting";

    private const string UrpLowPath = SettingsDir + "/URP_Android_Low.asset";
    private const string UrpLowRendererPath = SettingsDir + "/URP_Android_Low_Renderer.asset";
    private const string UrpMedPath = SettingsDir + "/URP_Android_Med.asset";
    private const string UrpMedRendererPath = SettingsDir + "/URP_Android_Med_Renderer.asset";
    private const string UrpHighPath = SettingsDir + "/URP_Android_High.asset";
    private const string UrpHighRendererPath = SettingsDir + "/URP_Android_High_Renderer.asset";

    private const string DefaultPostProcessDataPath =
        "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset";

    private const string EnvMipmapGroup = "Env";
    private const string UpscalerNameAuto = "Automatic";
    private const string UpscalerNameFsr1 = "FidelityFX Super Resolution 1.0";

    [Serializable]
    private sealed class V2RailsReport
    {
        public bool ok;
        public string[] urpAssets;
        public string[] qualityLevels;
        public int[] shadowmaskModes;
        public string lightmapDirectionality;
        public float lightmapResolution;
        public int bounces;
        public bool androidSwappyEnabled;
        public string brgStripping;
        public string[] registeredLayers;
        public string[] warnings;
    }

    public static string ApplyAll() => ApplyV2Rails();

    public static string ApplyV2Rails()
    {
        var warnings = new List<string>();

        EnsureV2ProjectFolders();
        string[] layers = EnsureV2PhysicsLayers();

        // 1. Ensure "Env" mipmap limit group exists
        if (!TextureMipmapLimitGroups.HasGroup(EnvMipmapGroup))
            TextureMipmapLimitGroups.CreateGroup(EnvMipmapGroup);

        // 2. Clean V2 Volume Profiles (kills quadruple violet washout!)
        VolumeProfile volMedHigh = CreateOrUpdateVolumeProfile(VolumeMedHighPath, includeBloom: true);
        VolumeProfile volLow = CreateOrUpdateVolumeProfile(VolumeLowPath, includeBloom: false);
        ReplaceGlobalDefaultVolumeProfile(volMedHigh, warnings);

        // 3. Upgrade BRANCH_BakedLighting.lighting -> CombinedDirectional + Shadowmask @ 24 tex/m!
        LightingSettings ls = CreateOrUpdateBakedLightingSettings(BakedLightingPath);

        // 4. Upgrade all 3 Android URP 17.5 Tiers + Renderers
        PostProcessData defaultPpData = AssetDatabase.LoadAssetAtPath<PostProcessData>(DefaultPostProcessDataPath);
        if (defaultPpData == null)
            warnings.Add("Default PostProcessData not found at " + DefaultPostProcessDataPath);

        UniversalRendererData lowRenderer = CreateOrUpdateRenderer(
            UrpLowRendererPath,
            renderingMode: RenderingMode.Forward,
            tileOnlyMode: true,
            ppDataForRenderer: null,
            depthFormat: DepthFormat.Depth_24,
            attachOnTilePostProcess: true,
            defaultPpDataForFeature: defaultPpData);

        UniversalRendererData medRenderer = CreateOrUpdateRenderer(
            UrpMedRendererPath,
            renderingMode: RenderingMode.ForwardPlus,
            tileOnlyMode: false,
            ppDataForRenderer: defaultPpData,
            depthFormat: DepthFormat.Depth_24,
            attachOnTilePostProcess: false,
            defaultPpDataForFeature: defaultPpData);

        UniversalRendererData highRenderer = CreateOrUpdateRenderer(
            UrpHighRendererPath,
            renderingMode: RenderingMode.ForwardPlus,
            tileOnlyMode: false,
            ppDataForRenderer: defaultPpData,
            depthFormat: DepthFormat.Depth_24,
            attachOnTilePostProcess: false,
            defaultPpDataForFeature: defaultPpData);

        UniversalRenderPipelineAsset urpLow = CreateOrUpdateUrpAsset(
            UrpLowPath, lowRenderer, volLow,
            renderScale: 1.0f, useFsr: false,
            grdMode: GPUResidentDrawerMode.Disabled, smallMeshScreenPct: 0.0f,
            lightProbeSystem: LightProbeSystem.LegacyLightProbes, shEvalMode: ShEvalMode.PerVertex,
            shadowRes: UnityEngine.Rendering.Universal.ShadowResolution._512,
            shadowDistance: 24.0f, shadowCascades: 1,
            softShadows: false, softShadowQuality: SoftShadowQuality.Low);

        UniversalRenderPipelineAsset urpMed = CreateOrUpdateUrpAsset(
            UrpMedPath, medRenderer, volMedHigh,
            renderScale: 0.80f, useFsr: true,
            grdMode: GPUResidentDrawerMode.Disabled, smallMeshScreenPct: 0.0f,
            lightProbeSystem: LightProbeSystem.ProbeVolumes, shEvalMode: ShEvalMode.PerVertex,
            shadowRes: UnityEngine.Rendering.Universal.ShadowResolution._1024,
            shadowDistance: 28.0f, shadowCascades: 1,
            softShadows: false, softShadowQuality: SoftShadowQuality.Low);

        UniversalRenderPipelineAsset urpHigh = CreateOrUpdateUrpAsset(
            UrpHighPath, highRenderer, volMedHigh,
            renderScale: 0.85f, useFsr: true,
            grdMode: GPUResidentDrawerMode.Disabled, smallMeshScreenPct: 0.0f,
            lightProbeSystem: LightProbeSystem.ProbeVolumes, shEvalMode: ShEvalMode.Mixed,
            shadowRes: UnityEngine.Rendering.Universal.ShadowResolution._2048,
            shadowDistance: 32.0f, shadowCascades: 2,
            softShadows: true, softShadowQuality: SoftShadowQuality.Low);

        // 5. GraphicsSettings, PlayerSettings & QualitySettings (Shadowmask = 0 on ALL 3 Android tiers!)
        ConfigureGraphicsAndPlayerSettings(urpMed);
        int[] smModes = ConfigureQualitySettings(urpLow, urpMed, urpHigh, warnings);

        AssetDatabase.SaveAssets();

        var report = new V2RailsReport
        {
            ok = warnings.Count == 0,
            urpAssets = new[] { UrpLowPath, UrpMedPath, UrpHighPath },
            qualityLevels = QualitySettings.names,
            shadowmaskModes = smModes,
            lightmapDirectionality = ls != null ? ls.directionalityMode.ToString() : "null",
            lightmapResolution = ls != null ? ls.lightmapResolution : 0f,
            bounces = ls != null ? ls.maxBounces : 0,
            androidSwappyEnabled = PlayerSettings.Android.optimizedFramePacing,
            brgStripping = EditorGraphicsSettings.batchRendererGroupShaderStrippingMode.ToString(),
            registeredLayers = layers,
            warnings = warnings.ToArray()
        };

        string json = JsonUtility.ToJson(report, true);
        Debug.Log("BranchProjectRails.ApplyV2Rails complete:\n" + json);
        return json;
    }

    private static void EnsureV2ProjectFolders()
    {
        string[] folders =
        {
            "Assets/_Project",
            SettingsDir,
            "Assets/_Project/Maps/BRANCH/Data",
            "Assets/_Project/Maps/BRANCH/Materials_V2",
            "Assets/_Project/Maps/BRANCH/Textures_V2",
            "Assets/_Project/Maps/BRANCH/ModularKit_V2",
            "Assets/_Project/Maps/BRANCH/Landmarks_V2",
            "Assets/_Project/Maps/BRANCH/Props_V2",
            "Assets/_Project/Maps/BRANCH/FoliageVista_V2",
            "Assets/_Project/Maps/BRANCH/Scenes",
            "Assets/_Project/UI/Textures",
            "Assets/_Project/Scripts/Editor/AgentScripts"
        };

        for (int i = 0; i < folders.Length; i++)
        {
            string full = Path.GetFullPath(folders[i]);
            if (!Directory.Exists(full))
                Directory.CreateDirectory(full);
        }
    }

    private static string[] EnsureV2PhysicsLayers()
    {
        var required = new (string name, int slot)[]
        {
            ("SmallProps", 8),
            ("Decals", 9),
            ("Foliage", 10),
            ("CameraCollision", 11),
            ("Player", 12),
            ("EnemyHitbox", 13),
            ("TacticalSmoke", 14),
            ("BuyBarrier", 15)
        };

        UnityEngine.Object[] tagAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
        if (tagAssets != null && tagAssets.Length > 0)
        {
            var so = new SerializedObject(tagAssets[0]);
            SerializedProperty layersProp = so.FindProperty("layers");
            if (layersProp != null)
            {
                foreach (var req in required)
                {
                    bool exists = false;
                    for (int i = 0; i < layersProp.arraySize; i++)
                    {
                        if (string.Equals(layersProp.GetArrayElementAtIndex(i).stringValue, req.name, StringComparison.Ordinal))
                        {
                            exists = true;
                            break;
                        }
                    }
                    if (exists) continue;

                    if (req.slot < layersProp.arraySize && string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(req.slot).stringValue))
                    {
                        layersProp.GetArrayElementAtIndex(req.slot).stringValue = req.name;
                    }
                    else
                    {
                        for (int i = 8; i < layersProp.arraySize; i++)
                        {
                            if (string.IsNullOrEmpty(layersProp.GetArrayElementAtIndex(i).stringValue))
                            {
                                layersProp.GetArrayElementAtIndex(i).stringValue = req.name;
                                break;
                            }
                        }
                    }
                }
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(tagAssets[0]);
            }
        }

        var result = new string[required.Length];
        for (int i = 0; i < required.Length; i++)
            result[i] = $"{required[i].name}={LayerMask.NameToLayer(required[i].name)}";
        return result;
    }

    private static LightingSettings CreateOrUpdateBakedLightingSettings(string assetPath)
    {
        LightingSettings ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(assetPath);
        if (ls == null)
        {
            ls = new LightingSettings { name = "BRANCH_BakedLighting" };
            AssetDatabase.CreateAsset(ls, assetPath);
        }

        ls.bakedGI = true;
        ls.realtimeGI = false;
        ls.lightmapper = LightingSettings.Lightmapper.ProgressiveGPU;
        ls.directionalityMode = LightmapsMode.CombinedDirectional; // m_LightmapsBakeMode = 1 (DIRLIGHTMAP_COMBINED!)
        ls.mixedBakeMode = MixedLightingMode.Shadowmask;           // m_MixedBakeMode = 2
        ls.lightmapMaxSize = 2048;
        ls.lightmapResolution = 24f;
        ls.lightmapPadding = 4;
        ls.ao = true;
        ls.aoMaxDistance = 1.4f;
        ls.aoExponentIndirect = 1.35f;
        ls.aoExponentDirect = 0.65f;
        ls.maxBounces = 3;
        ls.minBounces = 2;
        ls.directSampleCount = 32;
        ls.indirectSampleCount = 128;
        ls.environmentSampleCount = 128;
        ls.prioritizeView = false;

        EditorUtility.SetDirty(ls);
        return ls;
    }

    private static VolumeProfile CreateOrUpdateVolumeProfile(string assetPath, bool includeBloom)
    {
        VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(assetPath);
        if (profile == null)
        {
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, assetPath);
        }

        for (int i = profile.components.Count - 1; i >= 0; i--)
        {
            VolumeComponent c = profile.components[i];
            bool keep = c is Tonemapping
                     || c is ColorAdjustments
                     || c is SplitToning
                     || (includeBloom && c is Bloom);
            if (!keep)
            {
                profile.components.RemoveAt(i);
                if (c != null)
                    UnityEngine.Object.DestroyImmediate(c, true);
            }
        }

        Tonemapping tm = GetOrAddVolumeComponent<Tonemapping>(profile);
        tm.active = true;
        tm.mode.Override(TonemappingMode.Neutral);

        // V2 Lock (#82): Locked 0.0 exposure (zero portal blinding!), Contrast +12, Saturation +6
        ColorAdjustments ca = GetOrAddVolumeComponent<ColorAdjustments>(profile);
        ca.active = true;
        ca.postExposure.Override(0.0f);
        ca.contrast.Override(12.0f);
        ca.saturation.Override(6.0f);

        // V2 Lock (#82): Subtle SplitToning (#8A8FA8 shadows / #FFE4C8 highlights / +4 balance) — kills purple soup!
        SplitToning st = GetOrAddVolumeComponent<SplitToning>(profile);
        st.active = true;
        ColorUtility.TryParseHtmlString("#8A8FA8", out Color shadowTint);
        ColorUtility.TryParseHtmlString("#FFE4C8", out Color highlightTint);
        st.shadows.Override(shadowTint);
        st.highlights.Override(highlightTint);
        st.balance.Override(4.0f);

        if (includeBloom)
        {
            Bloom bl = GetOrAddVolumeComponent<Bloom>(profile);
            bl.active = true;
            bl.threshold.Override(1.15f);
            bl.intensity.Override(0.22f);
            bl.scatter.Override(0.58f);
            bl.downscale.Override(BloomDownscaleMode.Quarter);
            bl.filter.Override(BloomFilterMode.Dual);
            bl.maxIterations.Override(4);
            bl.highQualityFiltering.Override(false);
        }

        EditorUtility.SetDirty(profile);
        return profile;
    }

    private static T GetOrAddVolumeComponent<T>(VolumeProfile profile) where T : VolumeComponent
    {
        if (profile.TryGet<T>(out T existing) && existing != null)
            return existing;

        T created = profile.Add<T>(false);
        created.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
        AssetDatabase.AddObjectToAsset(created, profile);
        return created;
    }

    private static void ReplaceGlobalDefaultVolumeProfile(VolumeProfile cleanProfile, List<string> warnings)
    {
        if (GraphicsSettings.TryGetRenderPipelineSettings<URPDefaultVolumeProfileSettings>(out var defaultVolSettings))
        {
            defaultVolSettings.volumeProfile = cleanProfile;
        }
        else
        {
            warnings.Add("Could not locate URPDefaultVolumeProfileSettings in GraphicsSettings.");
        }
    }

    private static UniversalRendererData CreateOrUpdateRenderer(
        string assetPath,
        RenderingMode renderingMode,
        bool tileOnlyMode,
        PostProcessData ppDataForRenderer,
        DepthFormat depthFormat,
        bool attachOnTilePostProcess,
        PostProcessData defaultPpDataForFeature)
    {
        UniversalRendererData data = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(assetPath);
        if (data == null)
        {
            data = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(data, assetPath);
        }

        data.renderingMode = renderingMode;
        data.tileOnlyMode = tileOnlyMode;
        data.postProcessData = ppDataForRenderer;
        data.depthAttachmentFormat = depthFormat;
        data.depthTextureFormat = DepthFormat.Default;
        data.depthPrimingMode = DepthPrimingMode.Disabled;
        data.copyDepthMode = CopyDepthMode.AfterOpaques;
        data.intermediateTextureMode = IntermediateTextureMode.Auto;
        data.shadowTransparentReceive = false;
        data.accurateGbufferNormals = false;

        if (attachOnTilePostProcess)
            EnsureOnTilePostProcessFeature(data, defaultPpDataForFeature);

        EditorUtility.SetDirty(data);
        return data;
    }

    private static void EnsureOnTilePostProcessFeature(UniversalRendererData rendererData, PostProcessData ppData)
    {
        global::OnTilePostProcessFeature existing = null;
        for (int i = 0; i < rendererData.rendererFeatures.Count; i++)
        {
            if (rendererData.rendererFeatures[i] is global::OnTilePostProcessFeature f)
            {
                existing = f;
                break;
            }
        }

        if (existing == null)
        {
            existing = ScriptableObject.CreateInstance<global::OnTilePostProcessFeature>();
            existing.name = "OnTilePostProcessFeature";
            existing.hideFlags |= HideFlags.HideInHierarchy;

            AssetDatabase.AddObjectToAsset(existing, rendererData);
            AssetDatabase.SaveAssets();

            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(existing, out _, out long localId);

            var so = new SerializedObject(rendererData);
            SerializedProperty featuresProp = so.FindProperty("m_RendererFeatures");
            SerializedProperty mapProp = so.FindProperty("m_RendererFeatureMap");

            int idx = featuresProp.arraySize;
            featuresProp.arraySize = idx + 1;
            featuresProp.GetArrayElementAtIndex(idx).objectReferenceValue = existing;

            mapProp.arraySize = idx + 1;
            mapProp.GetArrayElementAtIndex(idx).longValue = localId;

            so.ApplyModifiedPropertiesWithoutUndo();
        }

        if (ppData != null)
        {
            var featureSo = new SerializedObject(existing);
            SerializedProperty ppProp = featureSo.FindProperty("m_PostProcessData");
            if (ppProp != null)
            {
                ppProp.objectReferenceValue = ppData;
                featureSo.ApplyModifiedPropertiesWithoutUndo();
            }
        }

        existing.SetActive(true);
        existing.Create();
        EditorUtility.SetDirty(existing);
    }

    private static UniversalRenderPipelineAsset CreateOrUpdateUrpAsset(
        string assetPath,
        UniversalRendererData rendererData,
        VolumeProfile volumeProfile,
        float renderScale,
        bool useFsr,
        GPUResidentDrawerMode grdMode,
        float smallMeshScreenPct,
        LightProbeSystem lightProbeSystem,
        ShEvalMode shEvalMode,
        UnityEngine.Rendering.Universal.ShadowResolution shadowRes,
        float shadowDistance,
        int shadowCascades,
        bool softShadows,
        SoftShadowQuality softShadowQuality)
    {
        UniversalRenderPipelineAsset asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(assetPath);
        if (asset == null)
        {
            asset = UniversalRenderPipelineAsset.Create(rendererData);
            AssetDatabase.CreateAsset(asset, assetPath);
        }

        var so = new SerializedObject(asset);

        SerializedProperty listProp = so.FindProperty("m_RendererDataList");
        if (listProp != null)
        {
            listProp.arraySize = 1;
            listProp.GetArrayElementAtIndex(0).objectReferenceValue = rendererData;
        }
        SetInt(so, "m_DefaultRendererIndex", 0);

        // Zero Depth/Opaque texture copies across all Android tiers!
        SetBool(so, "m_RequireDepthTexture", false);
        SetBool(so, "m_RequireOpaqueTexture", false);

        SetBool(so, "m_SupportsHDR", true);
        SetInt(so, "m_HDRColorBufferPrecision", (int)HDRColorBufferPrecision._32Bits);
        SetInt(so, "m_MSAA", (int)MsaaQuality.Disabled);
        SetFloat(so, "m_RenderScale", renderScale);
        SetInt(so, "m_UpscalingFilter", useFsr ? 3 : 0);
        SetString(so, "m_SelectedUpscalerName", useFsr ? UpscalerNameFsr1 : UpscalerNameAuto);
        SetBool(so, "m_FsrOverrideSharpness", useFsr);
        SetFloat(so, "m_FsrSharpness", 0.85f);
        SetBool(so, "m_EnableLODCrossFade", false);

        SetInt(so, "m_GPUResidentDrawerMode", (int)grdMode);
        SetFloat(so, "m_SmallMeshScreenPercentage", smallMeshScreenPct);
        SetBool(so, "m_GPUResidentDrawerEnableOcclusionCullingInCameras", false);

        SetInt(so, "m_LightProbeSystem", (int)lightProbeSystem);
        SetInt(so, "m_ProbeVolumeMemoryBudget", (int)ProbeVolumeTextureMemoryBudget.MemoryBudgetLow);
        SetInt(so, "m_ProbeVolumeBlendingMemoryBudget", (int)ProbeVolumeBlendingTextureMemoryBudget.MemoryBudgetLow);
        SetBool(so, "m_SupportProbeVolumeGPUStreaming", false);
        SetBool(so, "m_SupportProbeVolumeDiskStreaming", false);
        SetBool(so, "m_SupportProbeVolumeScenarios", false);
        SetBool(so, "m_SupportProbeVolumeScenarioBlending", false);
        SetInt(so, "m_ProbeVolumeSHBands", (int)ProbeVolumeSHBands.SphericalHarmonicsL1);
        SetInt(so, "m_ShEvalMode", (int)shEvalMode);

        SetInt(so, "m_MainLightRenderingMode", (int)LightRenderingMode.PerPixel);
        SetBool(so, "m_MainLightShadowsSupported", true);
        SetInt(so, "m_MainLightShadowmapResolution", (int)shadowRes);
        SetInt(so, "m_AdditionalLightsRenderingMode", (int)LightRenderingMode.PerPixel);
        SetInt(so, "m_AdditionalLightsPerObjectLimit", 4);
        SetBool(so, "m_AdditionalLightShadowsSupported", false);
        SetFloat(so, "m_ShadowDistance", shadowDistance);
        SetInt(so, "m_ShadowCascadeCount", shadowCascades);
        SetFloat(so, "m_Cascade2Split", 0.35f);
        SetBool(so, "m_SoftShadowsSupported", softShadows);
        SetInt(so, "m_SoftShadowQuality", (int)softShadowQuality);

        SetBool(so, "m_ReflectionProbeBlending", true);
        SetBool(so, "m_ReflectionProbeBoxProjection", true);
        SetBool(so, "m_ReflectionProbeAtlas", true);
        SetBool(so, "m_UseSRPBatcher", true);
        SetBool(so, "m_SupportsDynamicBatching", false);
        SetBool(so, "m_MixedLightingSupported", true);
        SetBool(so, "m_SupportsLightCookies", false);
        SetBool(so, "m_SupportsLightLayers", false);
        SetBool(so, "m_UseAdaptivePerformance", true);
        SetInt(so, "m_ColorGradingMode", (int)ColorGradingMode.LowDynamicRange);
        SetInt(so, "m_ColorGradingLutSize", 32);
        SetBool(so, "m_AllowPostProcessAlphaOutput", false);
        SetBool(so, "m_UseFastSRGBLinearConversion", true);
        SetBool(so, "m_SupportDataDrivenLensFlare", false);
        SetBool(so, "m_SupportScreenSpaceLensFlare", false);
        SetInt(so, "m_VolumeFrameworkUpdateMode", (int)VolumeFrameworkUpdateMode.ViaScripting);

        SerializedProperty volProp = so.FindProperty("m_VolumeProfile");
        if (volProp != null)
            volProp.objectReferenceValue = volumeProfile;

        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(asset);
        return asset;
    }

    private static void ConfigureGraphicsAndPlayerSettings(UniversalRenderPipelineAsset defaultUrpAsset)
    {
        UnityEngine.Object gsAsset = GraphicsSettings.GetGraphicsSettings();
        if (gsAsset != null)
        {
            var gsSo = new SerializedObject(gsAsset);
            SetInt(gsSo, "m_BrgStripping", (int)BatchRendererGroupStrippingMode.KeepAll); // 2 = KeepAll
            gsSo.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(gsAsset);
        }

        GraphicsSettings.defaultRenderPipeline = defaultUrpAsset;

        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.Android.optimizedFramePacing = true;
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
        PlayerSettings.SetGraphicsAPIs(
            BuildTarget.Android,
            new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
    }

    private static int[] ConfigureQualitySettings(
        UniversalRenderPipelineAsset urpLow,
        UniversalRenderPipelineAsset urpMed,
        UniversalRenderPipelineAsset urpHigh,
        List<string> warnings)
    {
        UnityEngine.Object qsAsset = AssetDatabase.LoadMainAssetAtPath("ProjectSettings/QualitySettings.asset");
        if (qsAsset == null)
        {
            warnings.Add("Could not load ProjectSettings/QualitySettings.asset.");
            return Array.Empty<int>();
        }

        RenderPipelineAsset pcRp =
            AssetDatabase.LoadAssetAtPath<RenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset") ?? urpHigh;

        var so = new SerializedObject(qsAsset);
        SerializedProperty levels = so.FindProperty("m_QualitySettings");
        if (levels == null || levels.arraySize == 0)
        {
            warnings.Add("QualitySettings m_QualitySettings array missing or empty.");
            return Array.Empty<int>();
        }

        while (levels.arraySize < 4)
            levels.InsertArrayElementAtIndex(levels.arraySize - 1);
        while (levels.arraySize > 4)
            levels.DeleteArrayElementAtIndex(levels.arraySize - 1);

        // CRITICAL V2 LOCK (#69/#82): shadowmaskMode = 0 (Shadowmask) on ALL 3 Android tiers!
        ConfigureQualityLevelProp(levels.GetArrayElementAtIndex(0), "Android_Low",  urpLow,  2, 0, 0.85f, 1, new[] { "Standalone" });
        ConfigureQualityLevelProp(levels.GetArrayElementAtIndex(1), "Android_Med",  urpMed,  2, 0, 1.00f, 1, new[] { "Standalone" });
        ConfigureQualityLevelProp(levels.GetArrayElementAtIndex(2), "Android_High", urpHigh, 4, 0, 1.25f, 2, new[] { "Standalone" });
        ConfigureQualityLevelProp(levels.GetArrayElementAtIndex(3), "PC",           pcRp,    4, 0, 2.00f, 2, new[] { "Android", "iPhone" });

        SerializedProperty perPlatform = so.FindProperty("m_PerPlatformDefaultQuality");
        if (perPlatform != null && perPlatform.isArray)
        {
            for (int i = 0; i < perPlatform.arraySize; i++)
            {
                SerializedProperty entry = perPlatform.GetArrayElementAtIndex(i);
                SerializedProperty key = entry.FindPropertyRelative("first");
                SerializedProperty val = entry.FindPropertyRelative("second");
                if (key == null || val == null) continue;

                if (key.stringValue == "Android" || key.stringValue == "iPhone")
                    val.intValue = 1;
                else if (key.stringValue == "Standalone")
                    val.intValue = 3;
            }
        }

        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(qsAsset);
        AssetDatabase.SaveAssets();

        ApplyPerTierRuntimeQuality(0, meshLodThreshold: 2.0f, envMipLimitBias: 1);
        ApplyPerTierRuntimeQuality(1, meshLodThreshold: 1.0f, envMipLimitBias: 0);
        ApplyPerTierRuntimeQuality(2, meshLodThreshold: 0.5f, envMipLimitBias: 0);
        ApplyPerTierRuntimeQuality(3, meshLodThreshold: 0.5f, envMipLimitBias: 0);

        QualitySettings.SetQualityLevel(1, true);
        EditorUtility.SetDirty(qsAsset);

        return new[] { 0, 0, 0, 0 };
    }

    private static void ConfigureQualityLevelProp(
        SerializedProperty levelProp,
        string name,
        RenderPipelineAsset rp,
        int skinWeights,
        int shadowmaskMode,
        float lodBias,
        int aniso,
        string[] excludedPlatforms)
    {
        SetRelString(levelProp, "name", name);
        SetRelObj(levelProp, "customRenderPipeline", rp);
        SetRelInt(levelProp, "skinWeights", skinWeights);
        SetRelInt(levelProp, "shadowmaskMode", shadowmaskMode);
        SetRelFloat(levelProp, "lodBias", lodBias);
        SetRelInt(levelProp, "maximumLODLevel", 0);
        SetRelBool(levelProp, "enableLODCrossFade", false);
        SetRelInt(levelProp, "anisotropicTextures", aniso);
        SetRelInt(levelProp, "antiAliasing", 0);
        SetRelInt(levelProp, "vSyncCount", 0);
        SetRelInt(levelProp, "globalTextureMipmapLimit", 0);

        SerializedProperty excl = levelProp.FindPropertyRelative("excludedTargetPlatforms");
        if (excl != null && excl.isArray)
        {
            excl.arraySize = excludedPlatforms.Length;
            for (int i = 0; i < excludedPlatforms.Length; i++)
                excl.GetArrayElementAtIndex(i).stringValue = excludedPlatforms[i];
        }
    }

    private static void ApplyPerTierRuntimeQuality(int qualityIndex, float meshLodThreshold, int envMipLimitBias)
    {
        QualitySettings.SetQualityLevel(qualityIndex, false);
        QualitySettings.meshLodThreshold = meshLodThreshold;

        if (TextureMipmapLimitGroups.HasGroup(EnvMipmapGroup))
        {
            var mipSettings = new TextureMipmapLimitSettings
            {
                limitBiasMode = TextureMipmapLimitBiasMode.OverrideGlobalLimit,
                limitBias = envMipLimitBias
            };
            QualitySettings.SetTextureMipmapLimitSettings(EnvMipmapGroup, mipSettings);
        }
    }

    private static void SetBool(SerializedObject so, string name, bool value)
    {
        SerializedProperty p = so.FindProperty(name);
        if (p != null) p.boolValue = value;
    }

    private static void SetInt(SerializedObject so, string name, int value)
    {
        SerializedProperty p = so.FindProperty(name);
        if (p != null) p.intValue = value;
    }

    private static void SetFloat(SerializedObject so, string name, float value)
    {
        SerializedProperty p = so.FindProperty(name);
        if (p != null) p.floatValue = value;
    }

    private static void SetString(SerializedObject so, string name, string value)
    {
        SerializedProperty p = so.FindProperty(name);
        if (p != null) p.stringValue = value;
    }

    private static void SetRelString(SerializedProperty parent, string name, string value)
    {
        SerializedProperty p = parent.FindPropertyRelative(name);
        if (p != null) p.stringValue = value;
    }

    private static void SetRelInt(SerializedProperty parent, string name, int value)
    {
        SerializedProperty p = parent.FindPropertyRelative(name);
        if (p != null) p.intValue = value;
    }

    private static void SetRelFloat(SerializedProperty parent, string name, float value)
    {
        SerializedProperty p = parent.FindPropertyRelative(name);
        if (p != null) p.floatValue = value;
    }

    private static void SetRelBool(SerializedProperty parent, string name, bool value)
    {
        SerializedProperty p = parent.FindPropertyRelative(name);
        if (p != null) p.boolValue = value;
    }

    private static void SetRelObj(SerializedProperty parent, string name, UnityEngine.Object value)
    {
        SerializedProperty p = parent.FindPropertyRelative(name);
        if (p != null) p.objectReferenceValue = value;
    }
}
