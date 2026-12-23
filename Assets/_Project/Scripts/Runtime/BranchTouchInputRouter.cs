using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.EnhancedTouch;
using EnhancedTouch = UnityEngine.InputSystem.EnhancedTouch.Touch;
using InputTouchPhase = UnityEngine.InputSystem.TouchPhase;

namespace Branch.Gameplay
{
    /// <summary>
    /// V6 Android 20:9 Multi-Finger Touch Input Arbitrator (ZERO legacy UnityEngine.Input!):
    /// Uses UnityEngine.InputSystem.EnhancedTouch exclusively to arbitrate:
    /// - Left-screen virtual thumbstick (0..60% = Silent Walk 3.0 m/s, > 65% = Sprint 5.2 m/s).
    /// - Right-screen free drag-to-aim look pad -> routed directly to DeadlockCameraRig.AddLookDelta.
    /// - Drag-to-aim Slingshot Pull/Release Primary Fire button hooks.
    /// - Clean public hooks for BranchMobileHudOverlay: ADS/Focus, Shoulder Aim, Crouch/Slide,
    ///   Jump/Slide-Jump (ZERO climbing/vaulting, ZERO gun reload!), Spike Plant/Defuse,
    ///   and EXACTLY 3 Skills (0 = Skill 1 [Q], 1 = Skill 2 [E], 2 = Ultimate [X]).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchTouchInputRouter : MonoBehaviour
    {
        public const int ExactSkillCount = 3;

        public static BranchTouchInputRouter Instance { get; private set; }
        public static event Action<int> OnSkillActivated;

        [Header("References")]
        public DeadlockCameraRig cameraRig;
        public DeadlockHeroController heroController;
        public BranchWeaponConvergence weaponConvergence;
        public BranchSpikeController spikeController;
        public BranchFlashEvaluator flashEvaluator;
        [Tooltip("Aims skill 1 on the map and the ultimate from the far view. Without it both land straight ahead.")]
        public BranchSkillCast skillCast;

        public const float ReferenceScreenHeight = 864.0f;

        [Header("Touch Arbitration Zones")]
        [Range(0.25f, 0.65f)]
        [Tooltip("Touches starting to the right of this normalized screen X (and not on UI buttons) drive camera look.")]
        public float rightLookZoneMinNormalizedX = 0.45f;
        public float touchLookSensitivityScale = 1.0f;

        private readonly List<RaycastResult> m_UiRaycastResults = new List<RaycastResult>(8);
        private PointerEventData m_UiProbeEventData;
        private EventSystem m_CachedEventSystem;

        private int m_ActiveLookFingerIndex = -1;
        private int m_ActiveFireDragPointerId = int.MinValue;
        private bool m_AdsToggled;
        private bool m_ShoulderAimToggled;

        public bool HasActiveLookTouch => m_ActiveLookFingerIndex >= 0;
        public bool IsAdsToggled => m_AdsToggled;
        public int ActiveSkillCount => ExactSkillCount;
        public bool ClimbingEnabled => false;
        public bool IsBuyPhaseMovementLocked => heroController != null ? heroController.IsBuyPhaseMovementLocked : BranchRoundManager.IsGlobalBuyPhaseMovementLocked;
        public bool CanRotateDuringBuyPhase => true;
        public BranchHeldObjectType HeldItem => heroController != null ? heroController.HeldItem : BranchHeldObjectType.Slingshot;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            Instance = null;
            OnSkillActivated = null;
        }

        private void Awake()
        {
            Instance = this;
            AutoBindReferences();
        }

        private void OnEnable()
        {
            if (!EnhancedTouchSupport.enabled)
                EnhancedTouchSupport.Enable();
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            ProcessEnhancedTouchLookPad();
        }

        // =====================================================================
        // PUBLIC HUD HOOKS FOR BranchMobileHudOverlay (V6 SLINGSHOT + 3-SKILL + SLIDE-JUMP)
        // =====================================================================

        public void SetVirtualStickMove(Vector2 normalizedStick, bool silentWalkLock = false)
        {
            if (heroController != null)
                heroController.SetMobileMoveInput(normalizedStick, silentWalkLock);
        }

        public void ReleaseVirtualStick(bool preserveSilentWalkLock = false)
        {
            if (heroController != null)
            {
                heroController.ClearSyntheticInput();
                if (preserveSilentWalkLock)
                    heroController.SetSilentWalkLock(true);
            }
        }

        public void OnFireButtonDown(int pointerId = -1)
        {
            m_ActiveFireDragPointerId = pointerId;
            if (skillCast != null && skillCast.Now != BranchSkillCast.View.None)
                return; // a skill is being aimed: the button casts it on release
            if (weaponConvergence != null)
                weaponConvergence.SetTriggerHeld(true);
        }

        public void OnFireButtonDrag(Vector2 screenPixelDelta)
        {
            if (cameraRig != null && screenPixelDelta.sqrMagnitude > 1e-4f)
                cameraRig.AddLookDelta(NormalizeTouchLookDelta(screenPixelDelta), isTouch: true);
        }

        public void OnFireButtonUp(int pointerId = -1)
        {
            if (pointerId == -1 || pointerId == m_ActiveFireDragPointerId)
                m_ActiveFireDragPointerId = int.MinValue;
            if (weaponConvergence != null)
                weaponConvergence.SetTriggerHeld(false);
            if (skillCast != null && skillCast.Now == BranchSkillCast.View.Far)
                skillCast.Confirm();
        }

        public void OnAdsButtonPressed()
        {
            m_AdsToggled = !m_AdsToggled;
            if (cameraRig != null)
                cameraRig.SetAds(m_AdsToggled);
        }

        public void SetAdsHeld(bool held)
        {
            m_AdsToggled = held;
            if (cameraRig != null)
                cameraRig.SetAds(held);
        }

        /// <summary>V10 AIM button: tap to raise shoulder aim, tap again to lower it.</summary>
        public void OnShoulderAimPressed()
        {
            m_ShoulderAimToggled = !m_ShoulderAimToggled;
            if (cameraRig != null)
                cameraRig.SetShoulderAim(m_ShoulderAimToggled);
        }

        /// <summary>
        /// V6 Crouch / Slide button: triggers Tactical Slide while sprinting, or toggles Crouch while stationary/walking.
        /// </summary>
        public void OnCrouchSlidePressed()
        {
            if (heroController != null)
                heroController.TryTriggerCrouchOrSlide();
        }

        public void OnCrouchTogglePressed()
        {
            OnCrouchSlidePressed();
        }

        public void SetCrouchHeld(bool held)
        {
            if (heroController != null)
                heroController.SetCrouchExternal(held);
        }

        /// <summary>
        /// V6 Jump / Slide-Jump button: triggers Slide-Jump when sliding, or responsive Jump otherwise (ZERO climbing!).
        /// </summary>
        public void OnJumpPressed()
        {
            if (heroController != null)
                heroController.TryJump();
        }

        /// <summary>
        /// Backward-compatible alias for legacy callers — strictly routes to Jump / Slide-Jump (ZERO climbing/vaulting!).
        /// </summary>
        public void OnJumpVaultPressed()
        {
            OnJumpPressed();
        }

        /// <summary>
        /// Slingshot has no gun reload; kept as clean no-op for legacy API compatibility.
        /// </summary>
        public void OnReloadPressed()
        {
            if (weaponConvergence != null)
                weaponConvergence.StartReload();
        }

        public void OnMeleeSwapPressed()
        {
            if (heroController != null)
                heroController.ToggleMeleeWeapon();
        }

        /// <summary>
        /// V7 Held-Object Switching (ALWAYS unlocked during CODM Buy-Phase Freeze AND Active Round!):
        /// Slingshot (Tirador) <-> Sharpened Dried Guava Splitter.
        /// </summary>
        public bool SwitchHeldObject(BranchHeldObjectType item)
        {
            return heroController != null && heroController.SwitchHeldObject(item);
        }

        public void OnSelectSlingshotPressed()
        {
            if (heroController != null)
                heroController.SwitchHeldObject(BranchHeldObjectType.Slingshot);
        }

        public void OnSelectSplitterPressed()
        {
            if (heroController != null)
                heroController.SwitchHeldObject(BranchHeldObjectType.Splitter);
        }

        public void OnToggleSplitterPressed()
        {
            if (heroController != null)
                heroController.ToggleHeldObject();
        }

        public void OnInteractHoldChanged(bool held)
        {
            if (spikeController != null)
                spikeController.SetInteractHeld(held);
        }

        /// <summary>
        /// V6 Exact 3-Skill Routing ONLY (2 Abilities + 1 Ultimate — ZERO 4th skill!):
        /// - 0 = Skill 1 (Q): Tactical Smoke
        /// - 1 = Skill 2 (E): Pop Flash / Signature Utility
        /// - 2 = Ultimate (X): Manila-Sun Ultimate
        /// </summary>
        public bool OnAbilityPressed(int slotIndex)
        {
            if (slotIndex < 0 || slotIndex >= ExactSkillCount)
                return false;

            switch (slotIndex)
            {
                case 0:
                    if (skillCast != null)
                    {
                        skillCast.Toggle(BranchSkillCast.View.Map, slotIndex);
                        return false; // it goes off when the player confirms
                    }
                    DeploySmokeAhead();
                    break;
                case 1:
                    if (heroController != null && heroController.signatureAbilityEnabled)
                        heroController.TryUseSignatureAbility();
                    else
                        TriggerPopFlashAhead();
                    break;
                case 2:
                    if (skillCast != null)
                    {
                        skillCast.Toggle(BranchSkillCast.View.Far, slotIndex);
                        return false;
                    }
                    TriggerUltimateAbility();
                    break;
            }

            OnSkillActivated?.Invoke(slotIndex);
            return true;
        }

        public void DeploySmokeAhead(float forwardDistance = 7.5f)
        {
            if (heroController == null)
                return;

            Vector3 fwd = cameraRig != null ? cameraRig.PlanarForward : heroController.transform.forward;
            Vector3 targetPos = heroController.transform.position + fwd * forwardDistance;
            if (Physics.Raycast(targetPos + Vector3.up * 3.0f, Vector3.down, out RaycastHit hit, 8.0f, 1 << 0, QueryTriggerInteraction.Ignore))
                targetPos = hit.point;
            else
                targetPos.y = heroController.transform.position.y;

            BranchTacticalSmoke.SpawnSmoke(targetPos, 15.0f, 8.20f, 3.50f);
            DeadlockHeroController.EmitTacticalAudio(targetPos, 28.0f, "SmokeBloom");
        }

        public void TriggerPopFlashAhead(float forwardDistance = 8.0f)
        {
            if (heroController == null || flashEvaluator == null)
                return;

            Vector3 fwd = cameraRig != null ? cameraRig.ActiveCameraForward : heroController.transform.forward;
            Vector3 flashPos = heroController.HeroEyeWorldPos + fwd * forwardDistance;
            flashEvaluator.EvaluateFlash(flashPos);
        }

        public void TriggerUltimateAbility()
        {
            if (heroController == null)
                return;

            Vector3 fwd = cameraRig != null ? cameraRig.PlanarForward : heroController.transform.forward;
            Vector3 ultPos = heroController.transform.position + fwd * 9.0f;
            if (Physics.Raycast(ultPos + Vector3.up * 3.0f, Vector3.down, out RaycastHit hit, 8.0f, 1 << 0, QueryTriggerInteraction.Ignore))
                ultPos = hit.point;
            else
                ultPos.y = heroController.transform.position.y;

            BranchTacticalSmoke.SpawnSmoke(ultPos, 15.0f, 8.60f, 3.60f);
            DeadlockHeroController.EmitTacticalAudio(ultPos, 40.0f, "UltimateManilaSun");
        }

        private void ProcessEnhancedTouchLookPad()
        {
            var touches = EnhancedTouch.activeTouches;
            int count = touches.Count;
            if (count == 0)
            {
                m_ActiveLookFingerIndex = -1;
                return;
            }

            float minLookX = Screen.width * rightLookZoneMinNormalizedX;
            bool activeLookStillAlive = false;

            for (int i = 0; i < count; i++)
            {
                EnhancedTouch t = touches[i];
                int fingerIdx = t.finger.index;
                InputTouchPhase phase = t.phase;

                if (m_ActiveFireDragPointerId != int.MinValue &&
                    (t.touchId == m_ActiveFireDragPointerId || fingerIdx == m_ActiveFireDragPointerId))
                {
                    if (fingerIdx == m_ActiveLookFingerIndex)
                        m_ActiveLookFingerIndex = -1;
                    continue;
                }

                if (fingerIdx == m_ActiveLookFingerIndex)
                {
                    if (phase == InputTouchPhase.Ended || phase == InputTouchPhase.Canceled)
                    {
                        m_ActiveLookFingerIndex = -1;
                    }
                    else
                    {
                        activeLookStillAlive = true;
                        if (phase == InputTouchPhase.Moved && cameraRig != null)
                            cameraRig.AddLookDelta(NormalizeTouchLookDelta(t.delta), isTouch: true);
                    }
                }
                else if (m_ActiveLookFingerIndex < 0 && phase == InputTouchPhase.Began)
                {
                    if (t.screenPosition.x >= minLookX && !IsTouchOverBlockingUi(t.touchId, t.screenPosition))
                    {
                        m_ActiveLookFingerIndex = fingerIdx;
                        activeLookStillAlive = true;
                    }
                }
            }

            if (!activeLookStillAlive)
                m_ActiveLookFingerIndex = -1;
        }

        private Vector2 NormalizeTouchLookDelta(Vector2 rawPixelDelta)
        {
            float dpiNorm = ReferenceScreenHeight / Mathf.Max(240.0f, (float)Screen.height);
            return rawPixelDelta * (dpiNorm * touchLookSensitivityScale);
        }

        private bool IsTouchOverBlockingUi(int touchId, Vector2 screenPosition)
        {
            EventSystem es = EventSystem.current;
            if (es == null)
                return false;

            if (es.IsPointerOverGameObject(touchId))
                return true;

            if (m_UiProbeEventData == null || m_CachedEventSystem != es)
            {
                m_CachedEventSystem = es;
                m_UiProbeEventData = new PointerEventData(es);
            }

            m_UiProbeEventData.position = screenPosition;
            m_UiRaycastResults.Clear();
            es.RaycastAll(m_UiProbeEventData, m_UiRaycastResults);
            return m_UiRaycastResults.Count > 0;
        }

        private void AutoBindReferences()
        {
            if (heroController == null)
                heroController = GetComponent<DeadlockHeroController>();
            if (heroController == null)
                heroController = FindAnyObjectByType<DeadlockHeroController>();

            if (cameraRig == null)
                cameraRig = GetComponent<DeadlockCameraRig>();
            if (cameraRig == null)
                cameraRig = FindAnyObjectByType<DeadlockCameraRig>();

            if (weaponConvergence == null)
                weaponConvergence = GetComponent<BranchWeaponConvergence>();
            if (weaponConvergence == null)
                weaponConvergence = FindAnyObjectByType<BranchWeaponConvergence>();

            if (spikeController == null)
                spikeController = FindAnyObjectByType<BranchSpikeController>();

            if (flashEvaluator == null)
                flashEvaluator = GetComponent<BranchFlashEvaluator>();
            if (flashEvaluator == null)
                flashEvaluator = FindAnyObjectByType<BranchFlashEvaluator>();
        }
    }
}
