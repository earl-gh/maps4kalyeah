using System;
using Branch.Rendering;
using Unity.Cinemachine;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;

namespace Branch.Gameplay
{
    /// <summary>
    /// V2 Deadlock TPS Over-the-Shoulder (OTS) Camera Rig calibrated for 1.30m Filipino kid heroes
    /// on Android 20:9 and PC (Cinemachine 3.1.8, Unity 6.5).
    ///
    /// Canonical V2 Locks enforced unconditionally:
    /// - AvoidObstacles ALWAYS compiled unconditionally (zero preprocessor stripping!), CameraRadius = 0.20m,
    ///   DampingInto = 0.0s, DampingFrom = 0.22s, CameraCollision proxy layer mask.
    /// - vFOV 56 deg Hip -> 40 deg ADS (0.14s ease, 0.685x focal-length matched sensitivity).
    /// - Pivot y_p = 1.02m + s_y 0.16m (Crouch 0.72m + 0.14m); lateral s_x = +-0.48m Hip / +-0.46m ADS.
    /// - Pitch-Adaptive Boom: L = lerp(2.40, 1.50, ads); downward +12..+48 deg -> 1.22m,
    ///   upward -15..-48 deg -> 1.40m; clamp [-48, +56] deg so standing y_cam <= 2.13m ALWAYS.
    /// - V10 shoulder aim: 1.90m / 48 deg on held right mouse, left trigger or the AIM button. V or the scope button is ADS.
    /// - V10 speed feel: on dash or slide the hero pulls ahead and the camera catches up. Aim never lags.
    /// - Zero yaw/pitch SmoothDamp input lag. The shoulder side comes from BranchPlayerSettings, never from a key or HUD button.
    /// - Tight-wall Hero RSUV b3..7 Bayer 4x4 fade (1.15m -> 0.55m, full clip < 0.45m) via RendererUserValueAuthoring.
    /// </summary>
    [DefaultExecutionOrder(-10)] // the pivot moves before Cinemachine reads it, or the picture runs one frame behind the thumb
    [DisallowMultipleComponent]
    public sealed class DeadlockCameraRig : MonoBehaviour
    {
        [Header("References")]
        public CinemachineCamera cinemachineCamera;
        public CinemachineThirdPersonFollow thirdPersonFollow;
        public Transform cameraPivot;
        public RendererUserValueAuthoring heroRsuvAuthoring;

        [Header("V2 OTS Metrics (1.30m Hero)")]
        public float pivotHeight = 1.02f;
        public float shoulderYStanding = 0.16f;
        public float crouchPivotHeight = 0.72f;
        public float shoulderYCrouch = 0.14f;
        public float hipShoulderX = 0.48f;
        public float adsShoulderX = 0.46f;
        public float hipBoomDistance = 2.40f;
        public float adsBoomDistance = 1.50f;
        public float downwardMinBoom = 1.22f;
        public float upwardMinBoom = 1.40f;
        public float crouchUpwardMinBoom = 0.95f;

        [Header("FOV & ADS Zoom (Focal-Length Matched)")]
        public float hipFieldOfView = 56.0f;
        public float adsFieldOfView = 40.0f;
        public float adsEaseDuration = 0.14f;
        public float adsSensitivityMultiplier = 0.685f;

        [Header("V10 Shoulder Aim")]
        public float shoulderAimBoomDistance = 1.90f;
        public float shoulderAimFieldOfView = 48.0f;

        [Header("V10 Far View (aiming an area skill)")]
        [Tooltip("Metres behind the hero. The hero is small in the picture and the ground ahead is open, as in the area ultimates of Marvel Rivals.")]
        public float farBoomDistance = 5.4f;
        public float farPivotRise = 0.45f;
        public float farShoulderX = 0.20f;
        public float farFieldOfView = 60.0f;
        [Tooltip("Degrees the view tips down by itself, so the ground is in the middle.")] public float farTilt = 12.0f;
        [Tooltip("The map is only finished as seen from this height over the hero's feet or lower (HEIGHTS in corner/cull.py).")] public float farMostHeight = 3.9f;
        public float farOutSeconds = 0.32f, farBackSeconds = 0.40f;

        [Header("V10 Dash and Slide Speed Feel")]
        public float dashLagMetres = 0.60f;
        public float dashFovKick = 5.0f;
        public float slideLagMetres = 0.30f;
        public float slideFovKick = 3.0f;
        public float kickAttackSeconds = 0.08f;
        public float kickReleaseSeconds = 0.22f;

        [Header("Shoulder Side Ease (set in Settings)")]
        public float shoulderSwapDuration = 0.18f;
        public float shoulderSwapCooldown = 0.35f;
        public float shoulderSwapAudioRadius = 6.0f;
        [Tooltip("OFF by default for competitive play. Gently biases shoulder near walls when NOT firing or ADS.")]
        public bool smartWallCornerAssist = false;

        [Header("Look & Pitch Clamp (Zero Input Lag)")]
        public float minPitch = -48.0f;
        public float maxPitch = 56.0f;
        public float mouseSensitivity = 0.13f;
        public float touchSensitivity = 0.18f;
        public float gamepadSensitivity = 145.0f;
        public bool lockCursorOnPlay = false;

        [Header("Spring-Arm Collision & Hero Bayer Fade")]
        public float nearClipPlane = 0.07f;
        public float farClipPlane = 450.0f;
        public float cameraRadius = 0.30f;
        public float dampingIntoCollision = 0.0f;
        public float dampingFromCollision = 0.18f;
        public Vector3 followDamping = new Vector3(0.01f, 0.04f, 0.02f);
        public float heroFadeStartDistance = 1.15f;
        public float heroFadeEndDistance = 0.55f;
        public float heroFullClipDistance = 0.45f;

        public static event Action<bool, Vector3, float> OnShoulderSwapped;

        private InputAction m_LookAction;
        private Camera m_CachedMainCamera;
        private float m_Yaw;
        private float m_Pitch;
        private float m_CurrentPivotHeight;
        private float m_CurrentShoulderY;
        private bool m_IsCrouching;

        // ADS state
        private bool m_IsAds;
        private bool m_ExternalAdsHeld;
        private float m_AdsBlend;

        // Shoulder aim state
        private bool m_IsShoulderAim;
        private bool m_ExternalShoulderAimHeld;
        private float m_ShoulderAimBlend;

        // Far view state
        private bool m_WantsFar;
        private float m_FarBlend;

        // Dash and slide feel: kick runs 0..1, the rest is what it is worth right now
        private DeadlockHeroController m_Hero;
        private BranchRoundManager m_BoundRoundManager;
        private float m_Kick;
        private float m_KickLag;
        private float m_KickFov;
        private Vector3 m_KickDirection;
        private Vector3 m_LastHeroPosition;

        // Shoulder swap state (1.0 = Right, 0.0 = Left)
        private bool m_TargetRightShoulder = true;
        private float m_CameraSide = 1.0f;
        private float m_SwapStartSide = 1.0f;
        private float m_SwapElapsed = 1.0f;
        private float m_SwapCooldownTimer;

        // Pending mobile touch look delta
        private Vector2 m_PendingTouchLookDelta;

        // Hero Bayer fade tracking
        private float m_ActualCameraDistance = 2.40f;
        private float m_LastAppliedHeroFade = 1.0f;
        private bool m_IsFiring;

        public float Yaw => m_Yaw;
        public float Pitch => m_Pitch;
        public bool IsAds => m_IsAds;
        public float AdsBlend => m_AdsBlend;
        public bool IsShoulderAim => m_IsShoulderAim && !m_IsAds;
        public bool IsAiming => m_IsAds || m_IsShoulderAim;
        public float ShoulderAimBlend => m_ShoulderAimBlend;
        public float SpeedKick => m_Kick;
        /// <summary>How far out the camera is for an area skill, 0 to 1.</summary>
        public float FarBlend => m_FarBlend;
        public float CameraSide => m_CameraSide;
        public bool IsRightShoulder => m_TargetRightShoulder;
        public float ShoulderSign => Mathf.Lerp(-1.0f, 1.0f, m_CameraSide);
        public float ActualCameraDistance => m_ActualCameraDistance;
        public float CurrentHeroFadeAlpha => m_LastAppliedHeroFade;

        public Vector3 PlanarForward
        {
            get
            {
                Vector3 fwd = Quaternion.Euler(0f, m_Yaw, 0f) * Vector3.forward;
                return fwd.normalized;
            }
        }

        public Vector3 PlanarRight
        {
            get
            {
                Vector3 right = Quaternion.Euler(0f, m_Yaw, 0f) * Vector3.right;
                return right.normalized;
            }
        }

        public Vector3 ActiveCameraWorldPos
        {
            get
            {
                Camera cam = GetMainCamera();
                if (cam != null)
                    return cam.transform.position;
                return cameraPivot != null ? cameraPivot.position : transform.position + Vector3.up * (pivotHeight + shoulderYStanding);
            }
        }

        public Vector3 ActiveCameraForward
        {
            get
            {
                Camera cam = GetMainCamera();
                if (cam != null)
                    return cam.transform.forward;
                return Quaternion.Euler(m_Pitch, m_Yaw, 0f) * Vector3.forward;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            OnShoulderSwapped = null;
        }

        private void Awake()
        {
            EnsurePivot();
            m_CurrentPivotHeight = pivotHeight;
            m_CurrentShoulderY = shoulderYStanding;
            m_Yaw = transform.eulerAngles.y;
            m_Pitch = 4.0f;
            m_TargetRightShoulder = BranchPlayerSettings.RightShoulder;
            m_CameraSide = m_SwapStartSide = m_TargetRightShoulder ? 1.0f : 0.0f;
            m_SwapElapsed = shoulderSwapDuration;
            m_Hero = GetComponent<DeadlockHeroController>();

            if (heroRsuvAuthoring == null)
                heroRsuvAuthoring = GetComponentInChildren<RendererUserValueAuthoring>();

            ConfigureCinemachine();
        }

        private void OnEnable()
        {
            BindInput();
            BranchPlayerSettings.Changed += HandleSettingsChanged;
            if (lockCursorOnPlay && Application.isPlaying)
            {
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }
        }

        private void OnDisable()
        {
            BranchPlayerSettings.Changed -= HandleSettingsChanged;
            if (m_BoundRoundManager != null)
                m_BoundRoundManager.OnPhaseChanged -= HandlePhaseChanged;
            m_BoundRoundManager = null;
            if (lockCursorOnPlay && Application.isPlaying)
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }
        }

        private void LateUpdate()
        {
            if (cameraPivot == null)
                return;

            float dt = Time.deltaTime;
            m_SwapCooldownTimer = Mathf.Max(0f, m_SwapCooldownTimer - dt);

            ReadLookInput(dt);
            BindRoundManager();
            UpdateAds(dt);
            m_FarBlend = Mathf.MoveTowards(m_FarBlend, m_WantsFar ? 1f : 0f, dt / Mathf.Max(0.01f, m_WantsFar ? farOutSeconds : farBackSeconds));
            UpdateShoulderSwap(dt);
            UpdateSpeedKick(dt);

            if (smartWallCornerAssist && !m_IsAds && !m_IsFiring && m_SwapCooldownTimer <= 0f)
                EvaluateSmartWallCornerAssist();

            float targetPivotH = m_IsCrouching ? crouchPivotHeight : pivotHeight;
            float targetShoulderY = m_IsCrouching ? shoulderYCrouch : shoulderYStanding;
            float dampT = 1f - Mathf.Exp(-16f * dt);
            m_CurrentPivotHeight = Mathf.Lerp(m_CurrentPivotHeight, targetPivotH, dampT);
            m_CurrentShoulderY = Mathf.Lerp(m_CurrentShoulderY, targetShoulderY, dampT);

            float far = BranchCameraFraming.Ease(m_FarBlend);
            cameraPivot.localPosition = new Vector3(0f, m_CurrentPivotHeight + farPivotRise * far, 0f);
            ApplySpeedLag();
            cameraPivot.rotation = Quaternion.Euler(ViewPitch, m_Yaw, 0f);

            ApplyRigDynamicMetrics();
            UpdateHeroTightWallFade();
        }

        public void SetCrouching(bool crouching)
        {
            m_IsCrouching = crouching;
        }

        public void SetFiringState(bool firing)
        {
            m_IsFiring = firing;
        }

        public void SetAds(bool active)
        {
            m_ExternalAdsHeld = active;
        }

        public void ToggleAds()
        {
            m_ExternalAdsHeld = !m_ExternalAdsHeld;
        }

        /// <summary>Pulls the camera out while an area skill is aimed, and lets it back in after.</summary>
        public void SetFarView(bool active)
        {
            m_WantsFar = active;
        }

        /// <summary>The pitch of the picture: the player's own, plus the tilt of the far view, never past the steepest look.</summary>
        private float ViewPitch => Mathf.Clamp(m_Pitch + farTilt * BranchCameraFraming.Ease(m_FarBlend), minPitch, maxPitch);

        public void SetShoulderAim(bool active)
        {
            m_ExternalShoulderAimHeld = active;
        }

        private void HandleSettingsChanged()
        {
            // During a live round the choice is saved and waits, so nobody can use it as a peek button.
            BranchRoundManager rounds = BranchRoundManager.Instance;
            if (rounds == null || rounds.CurrentPhase == BranchRoundPhase.BuyPhase)
                SetShoulder(BranchPlayerSettings.RightShoulder, bypassCooldown: true);
        }

        private void HandlePhaseChanged(BranchRoundPhase phase, float seconds)
        {
            if (phase == BranchRoundPhase.BuyPhase)
                SetShoulder(BranchPlayerSettings.RightShoulder, bypassCooldown: true);
        }

        private void BindRoundManager()
        {
            BranchRoundManager rounds = BranchRoundManager.Instance;
            if (rounds == m_BoundRoundManager)
                return;
            if (m_BoundRoundManager != null)
                m_BoundRoundManager.OnPhaseChanged -= HandlePhaseChanged;
            m_BoundRoundManager = rounds;
            if (rounds != null)
                rounds.OnPhaseChanged += HandlePhaseChanged;
        }

        private void UpdateSpeedKick(float dt)
        {
            bool dashing = m_Hero != null && m_Hero.IsSignatureDashing;
            bool sliding = m_Hero != null && m_Hero.IsSliding;
            bool wanted = (dashing || sliding) && !IsAiming && !BranchPlayerSettings.ReducedCameraMotion;
            if (wanted)
            {
                Vector3 step = transform.position - m_LastHeroPosition;
                step.y = 0f;
                if (step.sqrMagnitude > 1e-6f)
                    m_KickDirection = step.normalized;
                m_KickLag = dashing ? dashLagMetres : slideLagMetres;
                m_KickFov = dashing ? dashFovKick : slideFovKick;
            }
            m_LastHeroPosition = transform.position;
            m_Kick = BranchCameraFraming.StepKick(m_Kick, wanted ? 1f : 0f, dt, kickAttackSeconds, kickReleaseSeconds);
        }

        /// <summary>
        /// Holds the pivot back along the hero's path, never through a wall. Rotation is untouched, so aim cannot lag.
        /// </summary>
        private void ApplySpeedLag()
        {
            float lag = m_KickLag * BranchCameraFraming.Ease(m_Kick);
            if (lag < 0.001f)
                return;
            Vector3 from = cameraPivot.position;
            Vector3 back = -m_KickDirection;
            if (Physics.SphereCast(from, 0.12f, back, out RaycastHit hit, lag, BuildCameraCollisionMask(), QueryTriggerInteraction.Ignore))
                lag = Mathf.Max(0f, hit.distance - 0.02f);
            cameraPivot.position = from + back * lag;
        }

        public bool SetShoulder(bool rightShoulder, bool bypassCooldown = false)
        {
            if (rightShoulder == m_TargetRightShoulder)
                return false;
            if (!bypassCooldown && m_SwapCooldownTimer > 0f)
                return false;

            m_TargetRightShoulder = rightShoulder;
            m_SwapStartSide = m_CameraSide;
            m_SwapElapsed = 0f;
            m_SwapCooldownTimer = shoulderSwapCooldown;

            OnShoulderSwapped?.Invoke(m_TargetRightShoulder, transform.position, shoulderSwapAudioRadius);
            DeadlockHeroController.EmitTacticalAudio(transform.position, shoulderSwapAudioRadius, "ShoulderSwap");
            return true;
        }

        /// <summary>
        /// Routes mobile touch-drag or fire-drag screen pixel deltas directly into camera aim with
        /// focal-length matched ADS sensitivity scaling (0.685x) and zero input lag.
        /// </summary>
        public void AddLookDelta(Vector2 pixelDelta, bool isTouch = true)
        {
            if (isTouch)
            {
                m_PendingTouchLookDelta += pixelDelta;
            }
            else
            {
                float sens = mouseSensitivity * GetCurrentSensitivityMultiplier();
                m_Yaw = NormalizeAngle360(m_Yaw + pixelDelta.x * sens);
                m_Pitch = Mathf.Clamp(m_Pitch - pixelDelta.y * sens, minPitch, maxPitch);
            }
        }

        public void SetYawPitch(float yaw, float pitch)
        {
            m_Yaw = NormalizeAngle360(yaw);
            m_Pitch = Mathf.Clamp(pitch, minPitch, maxPitch);

            if (cameraPivot != null)
                cameraPivot.rotation = Quaternion.Euler(ViewPitch, m_Yaw, 0f);
            ApplyRigDynamicMetrics();
        }

        public void NotifyWarped(Vector3 positionDelta)
        {
            if (cinemachineCamera != null && cameraPivot != null)
                cinemachineCamera.OnTargetObjectWarped(cameraPivot, positionDelta);
        }

        public void BindActiveHeroRsuv(RendererUserValueAuthoring rsuv)
        {
            heroRsuvAuthoring = rsuv;
            m_LastAppliedHeroFade = -1f; // force refresh on next LateUpdate
        }

        /// <summary>
        /// Analytical pitch-adaptive boom length for any pitch angle & ADS blend (used at runtime and in Gate-1 verification).
        /// </summary>
        public float ComputePitchAdaptiveBoom(float pitchDeg, float adsBlend, float aimBlend = 0f)
        {
            float baseL = BranchCameraFraming.Blend(hipBoomDistance, shoulderAimBoomDistance, adsBoomDistance, aimBlend, adsBlend);

            // Downward look (+12..+48 deg): pull boom inward to <= 1.22m so standing y_cam <= 2.13m ALWAYS.
            if (pitchDeg > 12.0f)
            {
                float tDown = Mathf.InverseLerp(12.0f, 48.0f, pitchDeg);
                float smoothDown = tDown * tDown * (3f - 2f * tDown);
                float maxAllowedDown = Mathf.Lerp(hipBoomDistance, downwardMinBoom, smoothDown);
                baseL = Mathf.Min(baseL, maxAllowedDown);
            }
            // Upward look (-15..-48 deg): pull boom inward to 1.40m (standing) or 0.95m (crouching, #193 V5 floor anti-clip!).
            else if (pitchDeg < -12.0f)
            {
                float startPitch = m_IsCrouching ? -12.0f : -15.0f;
                float minUp = m_IsCrouching ? crouchUpwardMinBoom : upwardMinBoom;
                if (pitchDeg < startPitch)
                {
                    float tUp = Mathf.InverseLerp(startPitch, -48.0f, pitchDeg);
                    float smoothUp = tUp * tUp * (3f - 2f * tUp);
                    float maxAllowedUp = Mathf.Lerp(hipBoomDistance, minUp, smoothUp);
                    baseL = Mathf.Min(baseL, maxAllowedUp);
                }
            }

            return baseL;
        }

        /// <summary>
        /// Evaluates standing camera world height delta above hero feet at any pitch angle for automated Gate-1 verification.
        /// </summary>
        public float EvaluateStandingCameraHeightAtPitch(float pitchDeg, float adsBlend = 0f)
        {
            float rad = pitchDeg * Mathf.Deg2Rad;
            float boom = ComputePitchAdaptiveBoom(pitchDeg, adsBlend);
            return pivotHeight + shoulderYStanding * Mathf.Cos(rad) + boom * Mathf.Sin(rad);
        }

        public void ConfigureCinemachine()
        {
            EnsurePivot();

            Camera mainCam = GetMainCamera();
            if (mainCam != null && mainCam.GetComponent<CinemachineBrain>() == null)
                mainCam.gameObject.AddComponent<CinemachineBrain>();

            if (cinemachineCamera == null)
                cinemachineCamera = FindAnyObjectByType<CinemachineCamera>();

            if (cinemachineCamera != null)
            {
                cinemachineCamera.Target.TrackingTarget = cameraPivot;
                var lens = cinemachineCamera.Lens;
                lens.FieldOfView = hipFieldOfView;
                lens.NearClipPlane = nearClipPlane;
                lens.FarClipPlane = farClipPlane;
                cinemachineCamera.Lens = lens;

                if (thirdPersonFollow == null)
                    thirdPersonFollow = cinemachineCamera.GetComponent<CinemachineThirdPersonFollow>();
                if (thirdPersonFollow == null)
                    thirdPersonFollow = cinemachineCamera.gameObject.AddComponent<CinemachineThirdPersonFollow>();

                // V5 Bulletproof 4-Stage Anti-Clip Extension (post-Body: Pivot->Hand->Cam + ComputePenetration + FloorClamp + 4-Corner!)
                var antiClip = cinemachineCamera.GetComponent<BranchCameraAntiClipExtension>();
                if (antiClip == null)
                    antiClip = cinemachineCamera.gameObject.AddComponent<BranchCameraAntiClipExtension>();
                antiClip.cameraRadius = cameraRadius;
                antiClip.collisionMask = BuildCameraCollisionMask();
                antiClip.dampingFromCollision = dampingFromCollision;
                antiClip.EnsureInitialized();
            }

            if (mainCam != null)
            {
                mainCam.nearClipPlane = nearClipPlane;
                mainCam.farClipPlane = farClipPlane;
            }

            if (thirdPersonFollow != null)
            {
                // ShoulderOffset.y = 0 and VerticalArmLength = shoulderY so vertical arm rotates
                // with targetRot (cos(pitch)) in CinemachineThirdPersonFollow.cs:327 -> exact y_cam <= 2.13m!
                thirdPersonFollow.ShoulderOffset = new Vector3(hipShoulderX, 0.0f, 0f);
                thirdPersonFollow.VerticalArmLength = shoulderYStanding;
                thirdPersonFollow.CameraSide = m_CameraSide;
                thirdPersonFollow.CameraDistance = hipBoomDistance;
                thirdPersonFollow.Damping = followDamping;

                // UNCONDITIONAL AvoidObstacles (zero preprocessor guards!)
                thirdPersonFollow.AvoidObstacles = new CinemachineThirdPersonFollow.ObstacleSettings
                {
                    Enabled = true,
                    CollisionFilter = BuildCameraCollisionMask(),
                    IgnoreTag = "Player",
                    CameraRadius = cameraRadius,
                    DampingIntoCollision = dampingIntoCollision,
                    DampingFromCollision = dampingFromCollision
                };
            }
        }

        public static LayerMask BuildCameraCollisionMask()
        {
            int camProxyLayer = LayerMask.NameToLayer("CameraCollision");
            int playerClipLayer = LayerMask.NameToLayer("PlayerClip");
            int mask = 1 << 0; // Default layer
            if (camProxyLayer >= 0)
                mask |= (1 << camProxyLayer);
            if (playerClipLayer >= 0)
                mask |= (1 << playerClipLayer);

            // Exclude non-blocking visual/gameplay layers explicitly
            string[] ignored = { "Ignore Raycast", "UI", "SmallProps", "Decals", "Foliage", "Player", "TacticalSmoke", "EnemyHitbox" };
            for (int i = 0; i < ignored.Length; i++)
            {
                int idx = LayerMask.NameToLayer(ignored[i]);
                if (idx >= 0)
                    mask &= ~(1 << idx);
            }

            return mask;
        }

        private void ApplyRigDynamicMetrics()
        {
            if (cinemachineCamera != null)
            {
                var lens = cinemachineCamera.Lens;
                lens.FieldOfView = BranchCameraFraming.Blend(hipFieldOfView, shoulderAimFieldOfView, adsFieldOfView, m_ShoulderAimBlend, m_AdsBlend)
                    + m_KickFov * BranchCameraFraming.Ease(m_Kick);
                lens.FieldOfView = Mathf.Lerp(lens.FieldOfView, farFieldOfView, BranchCameraFraming.Ease(m_FarBlend));
                cinemachineCamera.Lens = lens;
            }

            if (thirdPersonFollow != null)
            {
                float far = BranchCameraFraming.Ease(m_FarBlend);
                float sx = Mathf.Lerp(Mathf.Lerp(hipShoulderX, adsShoulderX, m_AdsBlend), farShoulderX, far);
                thirdPersonFollow.ShoulderOffset = new Vector3(sx, 0.0f, 0f);
                thirdPersonFollow.VerticalArmLength = m_CurrentShoulderY;
                thirdPersonFollow.CameraSide = m_CameraSide;
                thirdPersonFollow.CameraDistance = Mathf.Lerp(ComputePitchAdaptiveBoom(m_Pitch, m_AdsBlend, m_ShoulderAimBlend), FarBoom(ViewPitch), far);
                thirdPersonFollow.Damping = followDamping;
            }
        }

        /// <summary>The far boom, shorter for a steep look down, so the camera never rises above what the map was made for.</summary>
        private float FarBoom(float pitch)
        {
            float rise = farMostHeight - (m_CurrentPivotHeight + farPivotRise + m_CurrentShoulderY);
            float up = Mathf.Sin(Mathf.Max(0f, pitch) * Mathf.Deg2Rad);
            return pitch < -4f ? Mathf.Lerp(farBoomDistance, upwardMinBoom, Mathf.InverseLerp(-4f, -30f, pitch)) : Mathf.Min(farBoomDistance, rise / Mathf.Max(up, 0.01f));
        }

        private void UpdateAds(float dt)
        {
            bool aimHeld = m_ExternalShoulderAimHeld;
            Mouse mouse = Mouse.current;
            if (mouse != null && mouse.rightButton.isPressed)
                aimHeld = true;

            Gamepad pad = Gamepad.current;
            if (pad != null && pad.leftTrigger.ReadValue() > 0.35f)
                aimHeld = true;

            aimHeld &= !m_WantsFar;
            m_IsShoulderAim = aimHeld;
            m_IsAds = m_ExternalAdsHeld && !m_WantsFar;
            float target = m_IsAds ? 1f : 0f;
            float rate = adsEaseDuration > 0.001f ? (1f / adsEaseDuration) : 100f;
            m_AdsBlend = Mathf.MoveTowards(m_AdsBlend, target, rate * dt);
            m_ShoulderAimBlend = Mathf.MoveTowards(m_ShoulderAimBlend, aimHeld ? 1f : 0f, rate * dt);
        }

        private void UpdateShoulderSwap(float dt)
        {
            float targetSide = m_TargetRightShoulder ? 1.0f : 0.0f;
            if (m_SwapElapsed < shoulderSwapDuration && shoulderSwapDuration > 0.001f)
            {
                m_SwapElapsed = Mathf.Min(shoulderSwapDuration, m_SwapElapsed + dt);
                float u = m_SwapElapsed / shoulderSwapDuration;
                // Smooth cubic ease-in-out
                float eased = u < 0.5f
                    ? 4f * u * u * u
                    : 1f - Mathf.Pow(-2f * u + 2f, 3f) * 0.5f;
                m_CameraSide = Mathf.Lerp(m_SwapStartSide, targetSide, eased);
            }
            else
            {
                m_CameraSide = targetSide;
            }
        }

        private void EvaluateSmartWallCornerAssist()
        {
            Vector3 origin = cameraPivot.position;
            Vector3 right = PlanarRight;
            LayerMask mask = BuildCameraCollisionMask();

            bool rightBlocked = Physics.Raycast(origin, right, 0.55f, mask, QueryTriggerInteraction.Ignore);
            bool leftBlocked = Physics.Raycast(origin, -right, 0.55f, mask, QueryTriggerInteraction.Ignore);

            if (m_TargetRightShoulder && rightBlocked && !leftBlocked)
            {
                if (!Physics.Raycast(origin, -right, 1.40f, mask, QueryTriggerInteraction.Ignore))
                    SetShoulder(false);
            }
            else if (!m_TargetRightShoulder && leftBlocked && !rightBlocked)
            {
                if (!Physics.Raycast(origin, right, 1.40f, mask, QueryTriggerInteraction.Ignore))
                    SetShoulder(true);
            }
        }

        private void UpdateHeroTightWallFade()
        {
            Camera cam = GetMainCamera();
            Vector3 camPos = cam != null ? cam.transform.position : cameraPivot.position - ActiveCameraForward * ComputePitchAdaptiveBoom(m_Pitch, m_AdsBlend, m_ShoulderAimBlend);
            m_ActualCameraDistance = Vector3.Distance(camPos, cameraPivot.position);

            float fadeAlpha;
            if (m_ActualCameraDistance <= heroFullClipDistance)
            {
                fadeAlpha = 0.0f;
            }
            else if (m_ActualCameraDistance >= heroFadeStartDistance)
            {
                fadeAlpha = 1.0f;
            }
            else
            {
                // Smooth ramp from 1.15m -> 0.55m, dropping steeply to full clip at 0.45m
                float t = Mathf.InverseLerp(heroFullClipDistance, heroFadeStartDistance, m_ActualCameraDistance);
                float endT = Mathf.InverseLerp(heroFullClipDistance, heroFadeStartDistance, heroFadeEndDistance);
                fadeAlpha = t <= endT
                    ? Mathf.Lerp(0.0f, 0.12f, t / Mathf.Max(0.001f, endT))
                    : Mathf.Lerp(0.12f, 1.0f, (t - endT) / Mathf.Max(0.001f, 1f - endT));
            }

            if (heroRsuvAuthoring != null && Mathf.Abs(fadeAlpha - m_LastAppliedHeroFade) > 0.008f)
            {
                m_LastAppliedHeroFade = fadeAlpha;
                heroRsuvAuthoring.SetHeroLocalFade(fadeAlpha);
            }
            else if (heroRsuvAuthoring == null)
            {
                m_LastAppliedHeroFade = fadeAlpha;
            }
        }

        private void ReadLookInput(float dt)
        {
            float sensMult = GetCurrentSensitivityMultiplier();

            // 1. Mobile touch-drag / fire-drag deltas (always immediate, zero smoothing!)
            if (m_PendingTouchLookDelta.sqrMagnitude > 1e-6f)
            {
                float tSens = touchSensitivity * sensMult;
                m_Yaw = NormalizeAngle360(m_Yaw + m_PendingTouchLookDelta.x * tSens);
                m_Pitch = Mathf.Clamp(m_Pitch - m_PendingTouchLookDelta.y * tSens, minPitch, maxPitch);
                m_PendingTouchLookDelta = Vector2.zero;
            }

            // 2. Direct Desktop/Editor mouse look (immune to Windows touchscreen hijacking <Pointer>/delta!)
            Mouse mouse = Mouse.current;
            bool consumedMouse = false;
            if (mouse != null && (Application.isEditor || !Application.isMobilePlatform))
            {
                bool cursorLocked = Cursor.lockState == CursorLockMode.Locked;
                bool dragOrbitHeld = mouse.rightButton.isPressed ||
                                     mouse.middleButton.isPressed;
                if (cursorLocked || dragOrbitHeld)
                {
                    Vector2 mDelta = mouse.delta.ReadValue();
                    if (mDelta.sqrMagnitude > 1e-6f)
                    {
                        float mSens = mouseSensitivity * sensMult;
                        m_Yaw = NormalizeAngle360(m_Yaw + mDelta.x * mSens);
                        m_Pitch = Mathf.Clamp(m_Pitch - mDelta.y * mSens, minPitch, maxPitch);
                        consumedMouse = true;
                    }
                }
            }

            if (consumedMouse || m_LookAction == null)
                return;

            Vector2 delta = m_LookAction.ReadValue<Vector2>();
            if (delta.sqrMagnitude < 1e-6f)
                return;

            InputControl activeControl = m_LookAction.activeControl;
            if (activeControl != null && (activeControl.device is Touchscreen || activeControl.device is Mouse))
                return; // Touch handled by BranchTouchInputRouter; Mouse handled directly above!

            float gSens = gamepadSensitivity * sensMult * dt;
            m_Yaw = NormalizeAngle360(m_Yaw + delta.x * gSens);
            m_Pitch = Mathf.Clamp(m_Pitch - delta.y * gSens, minPitch, maxPitch);
        }

        private float GetCurrentSensitivityMultiplier()
        {
            float shoulder = BranchCameraFraming.Sensitivity(hipFieldOfView, shoulderAimFieldOfView);
            return BranchCameraFraming.Blend(1.0f, shoulder, adsSensitivityMultiplier, m_ShoulderAimBlend, m_AdsBlend);
        }

        private void EnsurePivot()
        {
            if (cameraPivot != null)
                return;

            Transform found = transform.Find("CameraPivot");
            if (found == null)
            {
                var pivotGo = new GameObject("CameraPivot");
                pivotGo.transform.SetParent(transform, false);
                found = pivotGo.transform;
            }

            cameraPivot = found;
            cameraPivot.localPosition = new Vector3(0f, pivotHeight, 0f);
        }

        private Camera GetMainCamera()
        {
            if (m_CachedMainCamera == null)
                m_CachedMainCamera = Camera.main;
            return m_CachedMainCamera;
        }

        private void BindInput()
        {
            InputActionAsset actions = InputSystem.actions;
            if (actions != null)
            {
                m_LookAction = actions.FindAction("Player/Look", false);
                if (m_LookAction != null && !m_LookAction.enabled)
                    m_LookAction.Enable();
            }
        }

        private static float NormalizeAngle360(float angle)
        {
            angle %= 360f;
            if (angle < 0f)
                angle += 360f;
            return angle;
        }
    }
}
