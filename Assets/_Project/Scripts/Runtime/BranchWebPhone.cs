#if UNITY_WEBGL && !UNITY_EDITOR
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Branch.Rendering
{
    /// <summary>The web page draws every pixel on a computer. A phone browser gets the draw size of the phone tier: its pixels are far smaller.</summary>
    internal static class BranchWebPhone
    {
        private const float PhoneScale = 0.9f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Apply()
        {
            if (Application.isMobilePlatform && UniversalRenderPipeline.asset != null)
                UniversalRenderPipeline.asset.renderScale = PhoneScale;
        }
    }
}
#endif
