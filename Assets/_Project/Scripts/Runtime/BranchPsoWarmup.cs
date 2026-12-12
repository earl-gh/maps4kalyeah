using System.Collections;
using Unity.Jobs;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Gameplay
{
    /// <summary>
    /// Contract E Android startup & Vulkan PSO warmup controller:
    /// - Selects target Android quality tier (Low=0, Med=1, High=2) on device.
    /// - Scales swapchain to 0.75x via Screen.SetResolution on Android_Low so URP 17.5 Tile-Only Mode +
    ///   OnTilePostProcessFeature stays 100% on-tile at RenderScale=1.0 with 44% fewer shaded pixels.
    /// - Forces VolumeManager.instance.Update (required by VolumeFrameworkUpdateMode.ViaScripting).
    /// - Progressively warms GraphicsStateCollection PSOs (8 per frame) to prevent mid-fight Vulkan hitches
    ///   without risking Android ANR timeouts.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchPsoWarmup : MonoBehaviour
    {
        [Header("Android Tier & Swapchain")]
        [Tooltip("-1 keeps current tier; 0 = Android_Low, 1 = Android_Med, 2 = Android_High.")]
        public int targetAndroidQualityTier = 1;
        public bool applyTierInEditor = false;
        [Range(0.5f, 1.0f)] public float lowTierSwapchainScale = 0.75f;

        [Header("Vulkan GraphicsStateCollection Prewarm")]
        public GraphicsStateCollection graphicsStateCollection;
        [Range(1, 32)] public int psoBatchPerFrame = 8;

        private bool m_IsWarmedUp;

        public bool IsWarmedUp => m_IsWarmedUp;
        public int CompletedWarmupCount => graphicsStateCollection != null ? graphicsStateCollection.completedWarmupCount : 0;
        public int TotalGraphicsStateCount => graphicsStateCollection != null ? graphicsStateCollection.totalGraphicsStateCount : 0;

        private IEnumerator Start()
        {
            ApplyAndroidTierAndSwapchain();
            ForceVolumeUpdate();

            if (graphicsStateCollection != null && !graphicsStateCollection.isWarmedUp)
            {
                int totalStates = graphicsStateCollection.totalGraphicsStateCount;
                if (totalStates > 0)
                {
                    int batch = Mathf.Max(1, psoBatchPerFrame);
                    int maxSteps = Mathf.CeilToInt((float)totalStates / batch) + 4;
                    int steps = 0;
                    int lastCompleted = -1;
                    int stallFrames = 0;

                    while (!graphicsStateCollection.isWarmedUp && steps < maxSteps && stallFrames < 2)
                    {
                        JobHandle handle = graphicsStateCollection.WarmUpProgressively(batch, default);
                        yield return null;
                        handle.Complete();

                        steps++;
                        int nowCompleted = graphicsStateCollection.completedWarmupCount;
                        if (nowCompleted <= lastCompleted)
                            stallFrames++;
                        else
                            stallFrames = 0;
                        lastCompleted = nowCompleted;
                    }
                }
                else if (graphicsStateCollection.variantCount > 0)
                {
                    // Editor / variant-only collection: run one warmup pass without looping per-frame.
                    JobHandle handle = graphicsStateCollection.WarmUp(default);
                    yield return null;
                    handle.Complete();
                }
            }

            m_IsWarmedUp = true;
        }

        public void ApplyAndroidTierAndSwapchain()
        {
            bool shouldApplyTier = applyTierInEditor;
#if UNITY_ANDROID && !UNITY_EDITOR
            shouldApplyTier = true;
#endif
            if (shouldApplyTier && targetAndroidQualityTier >= 0 && targetAndroidQualityTier < QualitySettings.names.Length)
            {
                QualitySettings.SetQualityLevel(targetAndroidQualityTier, true);
            }

#if UNITY_ANDROID && !UNITY_EDITOR
            int activeTier = QualitySettings.GetQualityLevel();
            if (activeTier == 0 && lowTierSwapchainScale < 0.99f)
            {
                int targetW = Mathf.Max(640, Mathf.RoundToInt(Display.main.systemWidth * lowTierSwapchainScale));
                int targetH = Mathf.Max(360, Mathf.RoundToInt(Display.main.systemHeight * lowTierSwapchainScale));
                Screen.SetResolution(targetW, targetH, FullScreenMode.FullScreenWindow);
            }
#endif
        }

        public void ForceVolumeUpdate()
        {
            Camera cam = Camera.main;
            if (cam == null)
                cam = FindAnyObjectByType<Camera>();

            if (cam != null)
            {
                LayerMask mask = ~0;
                if (cam.TryGetComponent<UniversalAdditionalCameraData>(out var uacd))
                    mask = uacd.volumeLayerMask;
                VolumeManager.instance.Update(cam.transform, mask);
            }
            else
            {
                VolumeManager.instance.Update(null, ~0);
            }
        }
    }
}
