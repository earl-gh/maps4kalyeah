using UnityEngine;

namespace Branch.Gameplay
{
    /// <summary>
    /// Pure camera maths for hip, shoulder aim, ADS and the dash and slide speed feel.
    /// Holds no scene state, so the V10 checks can prove it without entering Play Mode.
    /// </summary>
    public static class BranchCameraFraming
    {
        /// <summary>Hip to shoulder aim to ADS. ADS always wins over shoulder aim.</summary>
        public static float Blend(float hip, float shoulder, float ads, float aimBlend, float adsBlend)
        {
            return Mathf.Lerp(Mathf.Lerp(hip, shoulder, Mathf.Clamp01(aimBlend)), ads, Mathf.Clamp01(adsBlend));
        }

        /// <summary>Look speed that keeps the same feel on screen when the view zooms.</summary>
        public static float Sensitivity(float hipFov, float fov)
        {
            return Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad) / Mathf.Tan(hipFov * 0.5f * Mathf.Deg2Rad);
        }

        /// <summary>
        /// Moves a 0..1 kick toward its target. The hero jumps ahead in attack seconds,
        /// and the camera catches up in release seconds. Frame rate does not change the timing.
        /// </summary>
        public static float StepKick(float kick, float target, float dt, float attack, float release)
        {
            float seconds = target > kick ? attack : release;
            return Mathf.MoveTowards(kick, target, dt / Mathf.Max(0.001f, seconds));
        }

        /// <summary>Slow start and slow end for a 0..1 value.</summary>
        public static float Ease(float t)
        {
            t = Mathf.Clamp01(t);
            return t * t * (3f - 2f * t);
        }
    }
}
