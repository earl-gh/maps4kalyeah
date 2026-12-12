using System;
using UnityEngine;

namespace Branch.Gameplay
{
    /// <summary>
    /// V2 TPS Flash & Soft-LoS UI Gating Evaluator (P0-7):
    /// 1. Hybrid Head + Camera Flash Check:
    ///      blindFactor = max(0.85 * dot(headFwd, toFlash), 1.0 * dot(camFwd, toFlash))
    ///    Unoccluded by solid walls OR active BranchTacticalSmoke volumes -> prevents looking around
    ///    corners at a flash with the OTS camera without being blinded!
    /// 2. Soft LoS UI Gating (NO SCUM mesh pop-in):
    ///    Enemy 3D meshes render smoothly at all times, while overhead tags, health bars, minimap
    ///    spot icons, and aim-assist gate strictly on unobstructed true heroEyePos LoS (y = 1.17m / 0.76m)
    ///    NOT crossing smoke!
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchFlashEvaluator : MonoBehaviour
    {
        public static BranchFlashEvaluator Instance { get; private set; }
        public static float CurrentFlashBlind01 { get; private set; }

        public static event Action<float> OnFlashTriggered;

        [Header("References")]
        public DeadlockHeroController heroController;
        public DeadlockCameraRig cameraRig;

        [Header("Hybrid Flash Parameters")]
        public float headWeight = 0.85f;
        public float cameraWeight = 1.00f;
        public float minimumBlindDot = 0.15f;
        public float fullBlindHoldFraction = 0.45f;
        public float defaultFlashDuration = 2.0f;
        public float defaultFlashMaxRange = 36.0f;

        private float m_FlashPeakIntensity;
        private float m_FlashRemaining;
        private float m_FlashTotalDuration;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            Instance = null;
            CurrentFlashBlind01 = 0f;
            OnFlashTriggered = null;
        }

        private void Awake()
        {
            Instance = this;
            if (heroController == null)
                heroController = GetComponent<DeadlockHeroController>();
            if (cameraRig == null)
                cameraRig = GetComponent<DeadlockCameraRig>();
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            if (m_FlashRemaining <= 0f)
            {
                CurrentFlashBlind01 = 0f;
                return;
            }

            m_FlashRemaining = Mathf.Max(0f, m_FlashRemaining - Time.deltaTime);
            float elapsedFrac = m_FlashTotalDuration > 0.001f
                ? 1f - (m_FlashRemaining / m_FlashTotalDuration)
                : 1f;

            if (elapsedFrac <= fullBlindHoldFraction)
            {
                CurrentFlashBlind01 = m_FlashPeakIntensity;
            }
            else
            {
                float decayT = Mathf.InverseLerp(fullBlindHoldFraction, 1f, elapsedFrac);
                CurrentFlashBlind01 = m_FlashPeakIntensity * (1f - decayT * decayT);
            }
        }

        /// <summary>
        /// Evaluates a flash detonation at flashWorldPos using Hybrid Head + Camera facing check.
        /// Returns computed blind factor in [0, 1].
        /// </summary>
        public float EvaluateFlash(Vector3 flashWorldPos, float maxDuration = -1f, float maxRange = -1f)
        {
            float range = maxRange > 0f ? maxRange : defaultFlashMaxRange;
            float duration = maxDuration > 0f ? maxDuration : defaultFlashDuration;

            Vector3 eyePos = heroController != null
                ? heroController.HeroEyeWorldPos
                : transform.position + Vector3.up * 1.17f;
            Vector3 headFwd = heroController != null ? heroController.transform.forward : transform.forward;

            Vector3 camPos = cameraRig != null ? cameraRig.ActiveCameraWorldPos : eyePos;
            Vector3 camFwd = cameraRig != null ? cameraRig.ActiveCameraForward : headFwd;

            float headScore = ComputeDirectionalExposure(eyePos, headFwd, flashWorldPos, range);
            float camScore = ComputeDirectionalExposure(camPos, camFwd, flashWorldPos, range);
            float blindFactor = Mathf.Max(headWeight * headScore, cameraWeight * camScore);

            if (blindFactor <= 0.05f)
                return 0f;

            float effectiveDur = Mathf.Lerp(0.35f, duration, blindFactor);
            if (blindFactor >= CurrentFlashBlind01 || effectiveDur > m_FlashRemaining)
            {
                m_FlashPeakIntensity = Mathf.Clamp01(blindFactor);
                m_FlashTotalDuration = effectiveDur;
                m_FlashRemaining = effectiveDur;
                CurrentFlashBlind01 = m_FlashPeakIntensity;
                OnFlashTriggered?.Invoke(m_FlashPeakIntensity);
            }

            return blindFactor;
        }

        /// <summary>
        /// Soft LoS UI Gating: returns true ONLY when true hero eye-line (y = 1.17m / 0.76m) has
        /// unobstructed sightline to targetWorldPos AND does not cross any active BranchTacticalSmoke!
        /// Use this to gate enemy overhead tags, health bars, minimap spot dots, and aim magnetism
        /// while keeping 3D enemy meshes smoothly visible inside frustum (zero SCUM pop-in!).
        /// </summary>
        public static bool HasTrueHeroEyeLoS(Vector3 heroEyePos, Vector3 targetWorldPos, LayerMask solidWallMask)
        {
            if (BranchTacticalSmoke.DoesSegmentCrossSmoke(heroEyePos, targetWorldPos))
                return false;

            Vector3 delta = targetWorldPos - heroEyePos;
            float dist = delta.magnitude;
            if (dist < 0.05f)
                return true;

            if (Physics.Raycast(heroEyePos, delta / dist, dist - 0.08f, solidWallMask, QueryTriggerInteraction.Ignore))
                return false;

            return true;
        }

        public bool CanShowEnemyUiTag(Vector3 enemyChestOrHeadPos)
        {
            Vector3 eyePos = heroController != null
                ? heroController.HeroEyeWorldPos
                : transform.position + Vector3.up * 1.17f;
            return HasTrueHeroEyeLoS(eyePos, enemyChestOrHeadPos, BuildOcclusionMask());
        }

        private float ComputeDirectionalExposure(Vector3 viewerPos, Vector3 viewerFwd, Vector3 flashPos, float maxRange)
        {
            Vector3 toFlash = flashPos - viewerPos;
            float dist = toFlash.magnitude;
            if (dist > maxRange || dist < 0.05f)
                return 0f;

            Vector3 dir = toFlash / dist;
            float rawDot = Vector3.Dot(viewerFwd.normalized, dir);
            if (rawDot < minimumBlindDot)
                return 0f;

            // Occluded by solid geometry or active smoke volume?
            if (BranchTacticalSmoke.DoesSegmentCrossSmoke(viewerPos, flashPos))
                return 0f;
            if (Physics.Raycast(viewerPos, dir, dist - 0.1f, BuildOcclusionMask(), QueryTriggerInteraction.Ignore))
                return 0f;

            float distAtten = Mathf.Clamp01(1f - Mathf.InverseLerp(maxRange * 0.55f, maxRange, dist));
            float angleFactor = Mathf.InverseLerp(minimumBlindDot, 0.85f, rawDot);
            return Mathf.Clamp01(angleFactor * Mathf.Lerp(0.35f, 1.0f, distAtten));
        }

        private LayerMask BuildOcclusionMask()
        {
            int mask = 1 << 0; // Default world geometry
            int camCol = LayerMask.NameToLayer("CameraCollision");
            if (camCol >= 0)
                mask |= (1 << camCol);
            return mask;
        }
    }
}
