using System;
using Branch.Rendering;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Branch.Gameplay
{
    /// <summary>
    /// V6 Deadlock TPS × VALORANT × CODM/Fortnite Movement Tactical Hero Controller for 1.30m Filipino kid heroes (C01-C12):
    ///
    /// Canonical V6 Locks:
    /// - Combat-strafe yaw ALWAYS locked to cameraRig.PlanarForward (turnSpeed = 22f, NEVER desiredDir!).
    /// - Signed MoveForward / MoveRight fed cleanly to Animator for 4-way strafe blend tree.
    /// - STRICTLY NO CLIMBING: All ledge-climb, mantle, and auto/low-vault mechanics are completely disabled (ClimbingEnabled == false).
    /// - Crouch / Slide (C / LeftCtrl / Mobile Crouch-Slide):
    ///     * Stationary or walking -> toggles/holds Crouch (0.85m capsule, camera shoulder dip, ceiling headroom check before standing).
    ///     * Sprinting while grounded -> CODM / Fortnite Tactical Slide (8.0 m/s burst, 0.68s smooth quadratic deceleration down to crouch speed,
    ///       low 0.85m capsule, gentle steering authority, 0.45s cooldown to prevent slide-spam).
    /// - Jump (Space / Mobile Jump): Responsive 1.05m jump with 0.12s coyote time and 0.12s jump buffer (S3 zero foot glitch!).
    /// - Slide-Jump (Jump during active Slide): Immediately cancels slide into an athletic momentum-preserving Slide-Jump
    ///   (~1.22x sprint horizontal boost), smoothly restores standing capsule when headroom is clear, and keeps crisp air-strafe control.
    /// - Weapon: Dried Guava Branch Slingshot (Tirador) via BranchSlingshotAttachment — ALL guns/rifles purged!
    /// - Preserves all V4/V5 S2/S3 automated physics, stair-traversal, anti-tunneling, and contact shadow verification contracts.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    [DisallowMultipleComponent]
    public sealed class DeadlockHeroController : MonoBehaviour
    {
        [Header("References")]
        public DeadlockCameraRig cameraRig;
        public BranchRoundManager roundManager;
        public Transform visualRoot;
        public GameObject[] heroVisualInstances;
        [Tooltip("The five against five: another script draws the hero and its slingshot and runs the round.")]
        public bool movesOnly = false;
        [Tooltip("Off for a hero that a bot moves.")]
        public bool readsKeys = true;

        [Header("Hero Capsule & Gravity (1.30m Stand / 0.85m Crouch & Slide / r = 0.30m)")]
        public float standingHeight = 1.30f;
        public float crouchHeight = 0.85f;
        public float capsuleRadius = 0.30f;
        public float standingEyeHeight = 1.17f;
        public float crouchEyeHeight = 0.76f;
        public float gravity = -20.0f;

        [Header("V6 Tactical Locomotion Speeds")]
        [Tooltip("Primary sprint speed with Dried Guava Slingshot equipped.")]
        public float rifleRunSpeed = 5.2f;
        [Tooltip("Most speed for running backwards. 0: as fast as forwards.")]
        public float backRunSpeed = 0f;
        public float meleeRunSpeed = 6.4f;
        public float silentWalkSpeed = 3.0f;
        public float crouchSpeed = 2.4f;
        [Tooltip("How fast the hero reaches the wanted speed, per second. 14 gives 63% after 0.07 s and all of it after 0.2 s: quick, but with a rise.")]
        public float groundResponse = 14.0f;
        [Tooltip("The same for letting go of the stick or turning back.")]
        public float stopResponse = 13.0f;
        public float airAccel = 14.0f;
        public float airControl = 0.45f;
        public float turnSpeed = 22.0f;
        public float accurateSpeedDeadzone = 1.45f;
        public float crouchSpreadMultiplier = 0.85f;
        public float mobileSilentWalkStickThreshold = 0.60f;
        [Tooltip("The stick reaches full run at this share of its way.")]
        public float mobileFullRunStick = 0.92f;

        [Header("V6 Jump, Coyote Time & Jump Buffer (STRICTLY NO CLIMBING!)")]
        public bool enableClimbing = false;
        [HideInInspector] public float lowVaultMaxHeight = 0.0f;
        public float jumpHeight = 1.05f;
        public float coyoteTime = 0.12f;
        public float jumpBufferTime = 0.12f;

        [Header("V6 Crouch / Slide & Slide-Jump (CODM / Fortnite Style)")]
        public float slideStartSpeed = 8.0f;
        public float slideEndSpeed = 2.6f;
        public float slideDuration = 0.68f;
        public float slideCooldown = 0.45f;
        [Tooltip("Minimum grounded horizontal speed required to trigger a Tactical Slide instead of Crouch.")]
        public float slideMinTriggerSpeed = 4.1f;
        public float slideSteerDegreesPerSec = 55.0f;
        public float slideAudioRadius = 18.0f;
        [Range(1.15f, 1.30f)]
        public float slideJumpSpeedMultiplier = 1.22f;
        public float slideJumpHeightMultiplier = 1.06f;
        public float slideJumpAirControl = 0.60f;
        public float slideVisualLeanPitchDeg = -18.0f;

        [Header("Footstep Audio Emitter")]
        public float footstepStrideLength = 1.55f;
        public float defaultFootstepRadius = 24.0f;

        [Header("Pluggable Hero Signature Ability Slot (Skill 2 Optional Dash)")]
        [Tooltip("Disabled globally for pure tactical discipline; enable per Duelist hero kit.")]
        public bool signatureAbilityEnabled = false;
        public int signatureMaxCharges = 1;
        public float signatureCooldown = 12.0f;
        public float signatureDashDistance = 6.0f;
        public float signatureDashDuration = 0.42f;
        [Tooltip("Zero keeps the slingshot up: the hero aims and shoots during the dash. More lowers it for the dash and this long after.")]
        public float signatureWeaponDelay = 0f;
        public float signatureAudioRadius = 30.0f;

        /// <summary>
        /// Global tactical sound bus (worldPosition, audioRadiusMeters, eventKind).
        /// </summary>
        public static event Action<Vector3, float, string> OnTacticalAudioEmitted;
        public event Action<BranchHeldObjectType> OnHeldObjectChanged;

        private CharacterController m_Controller;
        private BranchSlingshotAttachment m_SlingshotAttachment;
        private BranchWeaponConvergence m_WeaponConvergence;
        private Animator m_ActiveAnimator;
        private BranchHeroBody m_Body;
        private bool m_HasAnimSpeed;
        private bool m_HasAnimMoveForward;
        private bool m_HasAnimMoveRight;
        private bool m_HasAnimGrounded;
        private bool m_HasAnimCrouching;
        private bool m_HasAnimSilentWalk;
        private bool m_HasAnimAds;
        private bool m_HasAnimVaulting;
        private bool m_HasAnimPlanting;
        private bool m_HasAnimJumpTrigger;

        private static readonly int AnimSpeedHash = Animator.StringToHash("Speed");
        private static readonly int AnimMoveForwardHash = Animator.StringToHash("MoveForward");
        private static readonly int AnimMoveRightHash = Animator.StringToHash("MoveRight");
        private static readonly int AnimGroundedHash = Animator.StringToHash("Grounded");
        private static readonly int AnimIsCrouchingHash = Animator.StringToHash("IsCrouching");
        private static readonly int AnimIsSilentWalkHash = Animator.StringToHash("IsSilentWalking");
        private static readonly int AnimIsAdsHash = Animator.StringToHash("IsAds");
        private static readonly int AnimIsVaultingHash = Animator.StringToHash("IsVaulting");
        private static readonly int AnimIsPlantingHash = Animator.StringToHash("IsPlanting");
        private static readonly int AnimJumpTriggerHash = Animator.StringToHash("JumpTrigger");

        private InputAction m_MoveAction;
        private InputAction m_JumpAction;
        private InputAction m_CrouchAction;
        private InputAction m_WalkAction;

        private Vector3 m_Velocity;
        private Vector3 m_GroundNormal = Vector3.up;
        private Vector3 m_LastGroundPoint;
        private Vector3 m_LastSafeGroundedPos;
        private bool m_HasLastSafePos;
        private float m_CoyoteTimer;
        private float m_JumpBufferTimer;
        private bool m_IsGrounded;
        private bool m_IsCrouching;
        private bool m_IsSilentWalking;
        private bool m_IsMeleeEquipped;
        private bool m_MovementLocked;
        private bool m_IsPlantingOrDefusing;
        private float m_WeaponLoweredTimer;
        private float m_StrideDistanceAccum;
        private float m_CurrentAudibleFootstepRadius;

        // V6 Slide & Slide-Jump state
        private bool m_IsSliding;
        private bool m_IsSlideJumping;
        private float m_SlideElapsed;
        private float m_SlideCooldownTimer;
        private Vector3 m_SlideDir = Vector3.forward;
        private float m_CurrentSlideLeanPitch;

        // V4 Anti-Penetration & Slope-Projected Contact Shadow
        private readonly Collider[] m_OverlapBuf = new Collider[12];
        private Transform m_ActiveContactShadow;
        private Vector3 m_ContactShadowBaseScale = new Vector3(1.05f, 1.15f, 1.0f);
        private const float MaxFrameDeltaTime = 1f / 30f;
        private const float MaxCatchUp = 0.12f; // a slow phone still moves at full speed; a long hitch does not throw the hero across the map
        private const float MaxSubStepHoriz = 0.15f;
        private const float PlayableHalfExtent = 38.075f;
        private const float PlayableMinY = -2.25f;

        // Signature Ability state (Duelist slot only)
        private int m_SignatureCharges;
        private float m_SignatureCooldownTimer;
        private bool m_IsSignatureDashing;
        private float m_SignatureDashTimer;
        private Vector3 m_SignatureDashDir;
        private float m_DashAskedTimer; // a press just before the dash is ready still counts

        // V7 Held Object & Buy-Phase QA Override
        private BranchHeldObjectType m_HeldObject = BranchHeldObjectType.Slingshot;
        private bool m_BypassBuyPhaseFreezeForQaStep;

        // Active hero visual index (0=C06_Paeng, 1=C08_Karding, 2=C12_Domeng, 3=C02_Jumong)
        private int m_ActiveHeroIndex;

        // Mobile & synthetic input overrides
        private bool m_UseExternalMove;
        private Vector2 m_ExternalMove;
        private bool m_ExternalSilentWalkLock;
        private bool m_ExternalCrouch;
        private bool m_CrouchToggled;

        public bool IsGrounded => m_IsGrounded;
        public bool IsCrouching => m_IsCrouching;
        public bool IsSliding => m_IsSliding;
        public bool IsSlideJumping => m_IsSlideJumping;
        public bool IsSprinting => m_IsGrounded && !m_IsCrouching && !m_IsSliding && !m_IsSilentWalking && HorizontalSpeed >= slideMinTriggerSpeed;
        public bool CanStartSlideNow => CanStartSlide();
        public float SlideCooldownRemaining => m_SlideCooldownTimer;
        public float SlideNormalizedProgress => m_IsSliding && slideDuration > 0.01f ? Mathf.Clamp01(m_SlideElapsed / slideDuration) : 0f;
        public bool ClimbingEnabled => false;
        public bool IsVaulting => false;
        public bool IsBuyPhaseMovementLocked => ResolveBuyPhaseMovementLocked();
        public bool CanRotateDuringBuyPhase => true;
        public BranchHeldObjectType HeldItem => m_HeldObject;
        public bool IsHoldingSplitter => m_HeldObject == BranchHeldObjectType.Splitter;
        public bool IsSilentWalking => m_IsSilentWalking;
        public bool IsMeleeEquipped => m_IsMeleeEquipped;
        public bool IsSignatureDashing => m_IsSignatureDashing;
        public bool IsWeaponLowered => m_IsPlantingOrDefusing || m_WeaponLoweredTimer > 0f;
        public bool HasGunEquipped => m_SlingshotAttachment != null && m_SlingshotAttachment.HasGunEquipped;
        public bool HasSlingshotEquipped => !m_IsMeleeEquipped && m_HeldObject == BranchHeldObjectType.Slingshot && m_SlingshotAttachment != null && m_SlingshotAttachment.HasSlingshotEquipped;
        public bool HasSplitterEquipped => !m_IsMeleeEquipped && m_HeldObject == BranchHeldObjectType.Splitter && m_SlingshotAttachment != null && m_SlingshotAttachment.HasSplitterEquipped;
        public BranchSlingshotAttachment SlingshotAttachment => m_SlingshotAttachment;
        public Vector3 Velocity => m_Velocity;
        public float HorizontalSpeed => new Vector2(m_Velocity.x, m_Velocity.z).magnitude;
        public bool IsMovementAccurate => m_IsGrounded && !m_IsSliding && HorizontalSpeed <= accurateSpeedDeadzone;
        public float CurrentAudibleFootstepRadius => m_CurrentAudibleFootstepRadius;
        public int ActiveHeroIndex => m_ActiveHeroIndex;
        public int SignatureCharges => m_SignatureCharges;
        public float SignatureCooldownRemaining => m_SignatureCooldownTimer;

        public Vector3 HeroEyeWorldPos =>
            transform.position + Vector3.up * ((m_IsCrouching || m_IsSliding) ? crouchEyeHeight : standingEyeHeight);

        public float CurrentSpreadMultiplier
        {
            get
            {
                if (!m_IsGrounded)
                    return m_IsSlideJumping ? 2.65f : 3.60f;
                if (m_IsSliding)
                    return 1.35f; // Mobile tactical slide firing discipline
                if (m_IsCrouching)
                    return crouchSpreadMultiplier;
                if (HorizontalSpeed <= accurateSpeedDeadzone)
                    return 1.00f;
                return Mathf.Lerp(1.00f, 2.35f, Mathf.InverseLerp(accurateSpeedDeadzone, rifleRunSpeed, HorizontalSpeed));
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            OnTacticalAudioEmitted = null;
        }

        public static void EmitTacticalAudio(Vector3 worldPos, float radiusMeters, string kind)
        {
            if (radiusMeters > 0f)
                OnTacticalAudioEmitted?.Invoke(worldPos, radiusMeters, kind);
        }

        private void OnValidate()
        {
            // Strict V6 lock: climbing is permanently disabled.
            enableClimbing = false;
            lowVaultMaxHeight = 0.0f;
            coyoteTime = Mathf.Max(0.12f, coyoteTime);
            jumpBufferTime = Mathf.Max(0.12f, jumpBufferTime);
            slideDuration = Mathf.Clamp(slideDuration, 0.25f, 1.50f);
            slideCooldown = Mathf.Max(0.10f, slideCooldown);
            slideStartSpeed = Mathf.Max(crouchSpeed + 1.0f, slideStartSpeed);
            slideEndSpeed = Mathf.Clamp(slideEndSpeed, 1.5f, slideStartSpeed);
            slideJumpSpeedMultiplier = Mathf.Clamp(slideJumpSpeedMultiplier, 1.15f, 1.30f);
        }

        private void Awake()
        {
            enableClimbing = false;
            lowVaultMaxHeight = 0.0f;
            coyoteTime = Mathf.Max(0.12f, coyoteTime);
            jumpBufferTime = Mathf.Max(0.12f, jumpBufferTime);

            m_Controller = GetComponent<CharacterController>();
            ConfigureCapsule(standingHeight);
            m_SignatureCharges = Mathf.Max(0, signatureMaxCharges);

            if (cameraRig == null)
                cameraRig = GetComponent<DeadlockCameraRig>();

            if (!movesOnly)
            {
                if (roundManager == null)
                    roundManager = FindAnyObjectByType<BranchRoundManager>();

                if (m_WeaponConvergence == null)
                    m_WeaponConvergence = GetComponent<BranchWeaponConvergence>();

                m_SlingshotAttachment = GetComponent<BranchSlingshotAttachment>();
                if (m_SlingshotAttachment == null)
                    m_SlingshotAttachment = gameObject.AddComponent<BranchSlingshotAttachment>();
            }

            if (visualRoot == null)
                visualRoot = transform.Find("VisualRoot");

            ApplyVisualRootSkinOffset();

            if ((heroVisualInstances == null || heroVisualInstances.Length == 0) && visualRoot != null)
            {
                int count = visualRoot.childCount;
                heroVisualInstances = new GameObject[count];
                for (int i = 0; i < count; i++)
                    heroVisualInstances[i] = visualRoot.GetChild(i).gameObject;
            }

            if (heroVisualInstances != null && heroVisualInstances.Length > 0)
                SwitchHero(0);
            else
                EnsureSlingshotEquipped();

            // Frame-1 ground truth probe (fixes Shot8 AIRBORNE-while-standing bug!)
            Physics.SyncTransforms();
            m_IsGrounded = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
            if (m_IsGrounded)
            {
                m_CoyoteTimer = coyoteTime;
                RecordSafeGroundedPosition();
            }
            UpdateStepOffsetForGroundState();
        }

        private void OnEnable()
        {
            BindInputs();
        }

        private void Start()
        {
            Physics.SyncTransforms();
            m_IsGrounded = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
            if (m_IsGrounded)
            {
                m_CoyoteTimer = coyoteTime;
                RecordSafeGroundedPosition();
            }
            UpdateStepOffsetForGroundState();
            UpdateContactShadowProjection();
            EnsureSlingshotEquipped();
            BranchZoneCallout.ResolveZoneAtPosition(transform.position + Vector3.up * 0.65f);
        }

        private void Update()
        {
            // Slow frames are played as several short steps, so a wall is never jumped through and the hero never runs in slow motion.
            float dt = Mathf.Min(Time.deltaTime, MaxCatchUp);
            if (dt <= 0f)
                return;

            m_JumpBufferTimer = Mathf.Max(0f, m_JumpBufferTimer - dt);
            m_WeaponLoweredTimer = Mathf.Max(0f, m_WeaponLoweredTimer - dt);
            m_SlideCooldownTimer = Mathf.Max(0f, m_SlideCooldownTimer - dt);

            if (m_SignatureCooldownTimer > 0f)
            {
                m_SignatureCooldownTimer = Mathf.Max(0f, m_SignatureCooldownTimer - dt);
                if (m_SignatureCooldownTimer <= 0f && m_SignatureCharges < signatureMaxCharges)
                    m_SignatureCharges++;
            }
            if (m_DashAskedTimer > 0f)
            {
                m_DashAskedTimer -= dt;
                if (m_SignatureCharges > 0 && !m_IsSignatureDashing)
                    TryUseSignatureAbility();
            }

            if (roundManager == null && !movesOnly)
                roundManager = FindAnyObjectByType<BranchRoundManager>();

            // V7 CODM-Style Buy-Phase Freeze: LOCK all translation, KEEP 360-deg camera look & Slingshot <-> Splitter switching UNLOCKED!
            if (IsBuyPhaseMovementLocked)
            {
                m_Velocity.x = 0f;
                m_Velocity.z = 0f;
                m_IsSliding = false;
                m_IsSlideJumping = false;
                m_JumpBufferTimer = 0f;
                m_CurrentAudibleFootstepRadius = 0f;

                if (!m_IsGrounded)
                {
                    m_Velocity.y += gravity * dt;
                    m_Controller.Move(new Vector3(0f, m_Velocity.y * dt, 0f));
                    m_IsGrounded = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
                    if (m_IsGrounded)
                        m_Velocity.y = -2.0f;
                }
                else
                {
                    m_Velocity.y = -2.0f;
                }

                UpdateCombatFacing(dt);
                UpdateAnimator();
                return;
            }

            ReadDiscreteActions();
            UpdateCrouchState();
            for (int steps = Mathf.CeilToInt(dt / MaxFrameDeltaTime - 0.001f), i = 0; i < steps; i++)
                UpdateTacticalMovement(dt / steps);
            UpdateCombatFacing(dt);
            UpdateFootstepAudio(dt);
            UpdateAnimator();
        }

        private void LateUpdate()
        {
            UpdateContactShadowProjection();
            UpdateSlideVisualLean(Time.deltaTime);
            SyncEquippedWeaponVisuals();
        }

        public void SetSyntheticInput(Vector2 move, bool silentWalk = false, bool crouch = false)
        {
            m_UseExternalMove = true;
            m_ExternalMove = Vector2.ClampMagnitude(move, 1f);
            m_ExternalSilentWalkLock = silentWalk;
            m_ExternalCrouch = crouch;
        }

        public void SetMobileMoveInput(Vector2 stickNormalized, bool silentWalkLock = false)
        {
            m_UseExternalMove = true;
            m_ExternalMove = Vector2.ClampMagnitude(stickNormalized, 1f);
            m_ExternalSilentWalkLock = silentWalkLock;
        }

        public void ClearSyntheticInput()
        {
            m_UseExternalMove = false;
            m_ExternalMove = Vector2.zero;
            m_ExternalSilentWalkLock = false;
            m_ExternalCrouch = false;
        }

        public void SetMovementLocked(bool locked, bool isPlantOrDefuse = false)
        {
            m_MovementLocked = locked;
            m_IsPlantingOrDefusing = locked && isPlantOrDefuse;
            if (locked)
            {
                m_IsSliding = false;
                m_Velocity.x = 0f;
                m_Velocity.z = 0f;
            }
        }

        public void SetMeleeEquipped(bool melee)
        {
            m_IsMeleeEquipped = melee;
            SyncEquippedWeaponVisuals();
        }

        public void ToggleMeleeWeapon()
        {
            m_IsMeleeEquipped = !m_IsMeleeEquipped;
            SyncEquippedWeaponVisuals();
        }

        public bool SwitchHeldObject(BranchHeldObjectType item)
        {
            m_HeldObject = item;
            m_IsMeleeEquipped = false;
            if (m_SlingshotAttachment == null)
                EnsureSlingshotEquipped();
            if (m_SlingshotAttachment != null)
                m_SlingshotAttachment.SetHeldObject(m_HeldObject);
            SyncEquippedWeaponVisuals();
            OnHeldObjectChanged?.Invoke(m_HeldObject);
            return true;
        }

        public bool ToggleHeldObject()
        {
            return SwitchHeldObject(m_HeldObject == BranchHeldObjectType.Slingshot
                ? BranchHeldObjectType.Splitter
                : BranchHeldObjectType.Slingshot);
        }

        public void EnsureSlingshotEquipped()
        {
            if (movesOnly)
                return;
            if (m_SlingshotAttachment == null)
            {
                m_SlingshotAttachment = GetComponent<BranchSlingshotAttachment>();
                if (m_SlingshotAttachment == null)
                    m_SlingshotAttachment = gameObject.AddComponent<BranchSlingshotAttachment>();
            }

            GameObject activeHero = GetActiveHeroVisual();
            m_SlingshotAttachment.SetHeldObject(m_HeldObject);
            m_SlingshotAttachment.EnsureAttachedForHero(activeHero, visualRoot, visible: !m_IsMeleeEquipped);
        }

        public void SyncEquippedWeaponVisuals()
        {
            if (movesOnly)
                return;
            if (m_SlingshotAttachment == null)
                EnsureSlingshotEquipped();

            if (m_SlingshotAttachment != null)
            {
                // Purge any legacy guns that an external scene script might have attached
                if (m_SlingshotAttachment.HasGunEquipped)
                    m_SlingshotAttachment.PurgeAllGunsUnder(visualRoot != null ? visualRoot : transform);

                bool hasActiveItem = m_HeldObject == BranchHeldObjectType.Splitter
                    ? m_SlingshotAttachment.HasSplitterEquipped
                    : m_SlingshotAttachment.HasSlingshotEquipped;
                if (!hasActiveItem && !m_IsMeleeEquipped)
                    EnsureSlingshotEquipped();

                m_SlingshotAttachment.SetHeldObject(m_HeldObject);

                Vector3 aimForward = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
                if (cameraRig != null)
                {
                    Vector3 camFwd = cameraRig.ActiveCameraForward;
                    if (camFwd.sqrMagnitude > 1e-4f)
                        aimForward = Vector3.Slerp(aimForward, camFwd.normalized, 0.35f).normalized;
                }
                float draw01 = (m_HeldObject == BranchHeldObjectType.Slingshot && m_WeaponConvergence != null)
                    ? m_WeaponConvergence.SlingshotDraw01
                    : 0f;
                m_SlingshotAttachment.UpdateSlingshotPose(aimForward, draw01, visible: !m_IsMeleeEquipped);
            }
        }

        /// <summary>
        /// V6 Crouch / Slide context action (C / LeftCtrl / Mobile Crouch-Slide button):
        /// - Sprinting while grounded -> triggers CODM/Fortnite Tactical Slide!
        /// - Active slide -> cancels slide cleanly into Crouch (or stands if headroom clear).
        /// - Stationary or walking -> toggles Crouch cleanly.
        /// </summary>
        public bool TryTriggerCrouchOrSlide()
        {
            if (m_MovementLocked || (!m_BypassBuyPhaseFreezeForQaStep && IsBuyPhaseMovementLocked))
                return false;

            if (m_IsSliding)
            {
                EndSlide(enterCrouch: true);
                m_CrouchToggled = true;
                return true;
            }

            if (CanStartSlide())
                return TryStartSlide();

            m_CrouchToggled = !m_CrouchToggled;
            UpdateCrouchState();
            return true;
        }

        public void ToggleCrouch()
        {
            TryTriggerCrouchOrSlide();
        }

        public void SetCrouchExternal(bool crouch)
        {
            if (crouch && CanStartSlide())
            {
                TryStartSlide();
                return;
            }
            m_CrouchToggled = crouch;
            if (!crouch && m_IsSliding)
                EndSlide(enterCrouch: false);
            UpdateCrouchState();
        }

        public void SetSilentWalkLock(bool locked)
        {
            m_ExternalSilentWalkLock = locked;
        }

        /// <summary>
        /// Starts a CODM/Fortnite Tactical Slide immediately (also callable by Play Mode automated QA!).
        /// </summary>
        public bool TryStartSlide(Vector3? overrideWorldDir = null)
        {
            if (m_MovementLocked || (!m_BypassBuyPhaseFreezeForQaStep && IsBuyPhaseMovementLocked) || !m_IsGrounded || m_IsSliding || m_SlideCooldownTimer > 0f)
                return false;

            Vector3 dir;
            if (overrideWorldDir.HasValue)
            {
                dir = new Vector3(overrideWorldDir.Value.x, 0f, overrideWorldDir.Value.z);
            }
            else
            {
                dir = new Vector3(m_Velocity.x, 0f, m_Velocity.z);
                if (dir.sqrMagnitude < 0.25f)
                    dir = ComputeCameraRelativeDirection(GetMoveInput());
            }

            if (dir.sqrMagnitude < 1e-4f)
                dir = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
            dir.y = 0f;
            if (dir.sqrMagnitude < 1e-4f)
                dir = Vector3.forward;
            dir.Normalize();

            m_IsSliding = true;
            m_IsSlideJumping = false;
            m_IsCrouching = true;
            m_IsSilentWalking = false;
            m_CrouchToggled = false;
            m_SlideElapsed = 0f;
            m_SlideDir = dir;

            m_Velocity.x = m_SlideDir.x * slideStartSpeed;
            m_Velocity.z = m_SlideDir.z * slideStartSpeed;

            ConfigureCapsule(crouchHeight);
            if (cameraRig != null)
                cameraRig.SetCrouching(true);

            EmitTacticalAudio(transform.position, slideAudioRadius, "Slide");
            return true;
        }

        /// <summary>
        /// V6 Jump & Slide-Jump (Space / Mobile Jump button) — STRICTLY NO CLIMBING OR VAULTING!
        /// Pressing Jump while Sliding immediately cancels the slide into a momentum-preserving Slide-Jump.
        /// </summary>
        public bool TryJump()
        {
            if (m_MovementLocked || (!m_BypassBuyPhaseFreezeForQaStep && IsBuyPhaseMovementLocked))
                return false;

            // 1. CODM / Fortnite SLIDE-JUMP: Pressing Jump during an active Slide!
            if (m_IsSliding && (m_IsGrounded || m_CoyoteTimer > 0f))
            {
                Vector3 desiredDir = ComputeCameraRelativeDirection(GetMoveInput());
                Vector3 launchDir = m_SlideDir;
                if (desiredDir.sqrMagnitude > 0.04f)
                    launchDir = (m_SlideDir * 0.80f + desiredDir.normalized * 0.20f).normalized;

                m_IsSliding = false;
                m_SlideCooldownTimer = slideCooldown;
                m_IsSlideJumping = true;
                m_IsGrounded = false;
                m_CoyoteTimer = 0f;
                m_JumpBufferTimer = 0f;
                m_CrouchToggled = false;

                // Restore standing capsule height cleanly if ceiling headroom is clear
                if (HasHeadroomToStand())
                {
                    m_IsCrouching = false;
                    ConfigureCapsule(standingHeight);
                    if (cameraRig != null)
                        cameraRig.SetCrouching(false);
                }

                float sprintRef = Mathf.Max(rifleRunSpeed, 5.2f);
                float minBoost = sprintRef * Mathf.Clamp(slideJumpSpeedMultiplier, 1.18f, 1.25f);
                float maxBoost = sprintRef * 1.25f;
                float boostSpeed = Mathf.Clamp(Mathf.Max(HorizontalSpeed, minBoost), minBoost, maxBoost);

                m_Velocity.x = launchDir.x * boostSpeed;
                m_Velocity.z = launchDir.z * boostSpeed;
                m_Velocity.y = Mathf.Sqrt(2f * Mathf.Abs(gravity) * (jumpHeight * slideJumpHeightMultiplier));

                UpdateStepOffsetForGroundState();
                TriggerAnim(AnimJumpTriggerHash, m_HasAnimJumpTrigger);
                EmitTacticalAudio(transform.position, 20.0f, "SlideJump");
                return true;
            }

            // 2. Responsive Tactical Jump with 0.12s Coyote Time & 0.12s Jump Buffer (ZERO climbing/vaulting!)
            if (m_IsGrounded || m_CoyoteTimer > 0f)
            {
                m_IsGrounded = false;
                m_IsSlideJumping = false;
                m_CoyoteTimer = 0f;
                m_JumpBufferTimer = 0f;

                if (m_IsCrouching && HasHeadroomToStand())
                {
                    m_IsCrouching = false;
                    m_CrouchToggled = false;
                    ConfigureCapsule(standingHeight);
                    if (cameraRig != null)
                        cameraRig.SetCrouching(false);
                }

                m_Velocity.y = Mathf.Sqrt(2f * Mathf.Abs(gravity) * jumpHeight);
                UpdateStepOffsetForGroundState();
                TriggerAnim(AnimJumpTriggerHash, m_HasAnimJumpTrigger);
                EmitTacticalAudio(transform.position, 14.0f, "Jump");
                return true;
            }

            m_JumpBufferTimer = jumpBufferTime;
            return false;
        }

        /// <summary>
        /// Backward-compatible alias for legacy callers — strictly routes to TryJump() with ZERO climbing/vaulting!
        /// </summary>
        public bool TryJumpOrLowVault()
        {
            return TryJump();
        }

        /// <summary>
        /// Pluggable Duelist Signature Ability hook (Skill 2 optional dash).
        /// </summary>
        public bool TryUseSignatureAbility()
        {
            if (!signatureAbilityEnabled || m_MovementLocked || m_IsSignatureDashing)
                return false;
            if (m_SignatureCharges <= 0)
            {
                if (m_DashAskedTimer <= 0f && m_SignatureCooldownTimer < 0.2f)
                    m_DashAskedTimer = 0.2f;
                return false;
            }
            m_DashAskedTimer = 0f;

            if (m_IsSliding)
                EndSlide(enterCrouch: false);

            Vector2 moveInput = GetMoveInput();
            Vector3 dashDir = ComputeCameraRelativeDirection(moveInput);
            if (dashDir.sqrMagnitude < 0.01f)
                dashDir = cameraRig != null ? cameraRig.PlanarForward : transform.forward;

            m_SignatureCharges--;
            if (m_SignatureCooldownTimer <= 0f)
                m_SignatureCooldownTimer = signatureCooldown;

            m_SignatureDashDir = dashDir.normalized;
            m_IsSignatureDashing = true;
            m_SignatureDashTimer = signatureDashDuration;
            if (signatureWeaponDelay > 0f)
                m_WeaponLoweredTimer = Mathf.Max(m_WeaponLoweredTimer, signatureDashDuration + signatureWeaponDelay);
            EmitTacticalAudio(transform.position, signatureAudioRadius, "SignatureAbility");
            return true;
        }

        public void NotifyEliminationForSignatureReset()
        {
            if (signatureAbilityEnabled && m_SignatureCharges < signatureMaxCharges)
            {
                m_SignatureCharges = signatureMaxCharges;
                m_SignatureCooldownTimer = 0f;
            }
        }

        public void TeleportTo(Vector3 worldPosition, Quaternion worldRotation)
        {
            Vector3 oldPos = transform.position;
            m_Controller.enabled = false;
            transform.SetPositionAndRotation(worldPosition, worldRotation);
            m_Controller.enabled = true;
            Physics.SyncTransforms();

            m_Velocity = Vector3.zero;
            m_IsSliding = false;
            m_IsSlideJumping = false;
            m_SlideElapsed = 0f;
            m_SlideCooldownTimer = 0f;
            m_IsSignatureDashing = false;
            m_CurrentSlideLeanPitch = 0f;
            if (visualRoot != null)
                visualRoot.localRotation = Quaternion.identity;

            m_IsGrounded = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
            m_CoyoteTimer = m_IsGrounded ? coyoteTime : 0f;
            UpdateStepOffsetForGroundState();
            if (m_IsGrounded)
                RecordSafeGroundedPosition();
            UpdateContactShadowProjection();

            if (cameraRig != null)
            {
                cameraRig.SetYawPitch(worldRotation.eulerAngles.y, 4.0f);
                cameraRig.NotifyWarped(worldPosition - oldPos);
            }

            BranchZoneCallout.ResolveZoneAtPosition(worldPosition + Vector3.up * 0.65f);
        }

        public void SwitchHero(int index)
        {
            if (heroVisualInstances == null || heroVisualInstances.Length == 0)
                return;

            int clamped = Mathf.Clamp(index, 0, heroVisualInstances.Length - 1);
            m_ActiveHeroIndex = clamped;

            for (int i = 0; i < heroVisualInstances.Length; i++)
            {
                if (heroVisualInstances[i] != null)
                    heroVisualInstances[i].SetActive(i == clamped);
            }

            GameObject activeGo = heroVisualInstances[clamped];
            CacheAnimatorParams(activeGo != null ? activeGo.GetComponentInChildren<Animator>() : null);
            CacheActiveContactShadow(activeGo);

            if (activeGo != null)
            {
                var rsuv = activeGo.GetComponentInChildren<RendererUserValueAuthoring>();
                if (rsuv != null)
                {
                    rsuv.Apply();
                    if (cameraRig != null)
                        cameraRig.BindActiveHeroRsuv(rsuv);
                }
            }
            UpdateContactShadowProjection();
            EnsureSlingshotEquipped();
            SyncEquippedWeaponVisuals();
        }

        private GameObject GetActiveHeroVisual()
        {
            if (heroVisualInstances != null && m_ActiveHeroIndex >= 0 && m_ActiveHeroIndex < heroVisualInstances.Length)
                return heroVisualInstances[m_ActiveHeroIndex];
            return null;
        }

        private void BindInputs()
        {
            InputActionAsset actions = InputSystem.actions;
            if (actions == null || !readsKeys)
                return;

            m_MoveAction = EnableAction(actions, "Player/Move");
            m_JumpAction = EnableAction(actions, "Player/Jump");
            m_CrouchAction = EnableAction(actions, "Player/Crouch");
            m_WalkAction = EnableAction(actions, "Player/Sprint");
        }

        private static InputAction EnableAction(InputActionAsset asset, string path)
        {
            InputAction action = asset.FindAction(path, false);
            if (action != null && !action.enabled)
                action.Enable();
            return action;
        }

        private Vector2 GetMoveInput()
        {
            if (m_MovementLocked)
                return Vector2.zero;
            if (m_UseExternalMove)
                return m_ExternalMove;
            return m_MoveAction != null ? m_MoveAction.ReadValue<Vector2>() : Vector2.zero;
        }

        private bool IsSilentWalkRequested(Vector2 moveInput)
        {
            if (m_ExternalSilentWalkLock)
                return true;

            // Mobile concentric thumbstick inner ring (0..60% deflection = 3.0 m/s 0 dB Silent Walk!)
            if (m_UseExternalMove && moveInput.sqrMagnitude > 0.0025f && moveInput.magnitude <= mobileSilentWalkStickThreshold)
                return true;

            return m_WalkAction != null && m_WalkAction.IsPressed();
        }

        /// <summary>The stick is not a switch: a small push walks slowly, a full push runs. Up to 60% of its way the steps stay silent.</summary>
        private float StickSpeed(float push, float most)
        {
            const float Dead = 0.10f, Slowest = 1.2f;
            float speed = push <= mobileSilentWalkStickThreshold
                ? Mathf.Lerp(Slowest, silentWalkSpeed, Mathf.InverseLerp(Dead, mobileSilentWalkStickThreshold, push))
                : Mathf.Lerp(silentWalkSpeed, m_IsMeleeEquipped ? meleeRunSpeed : rifleRunSpeed, Mathf.InverseLerp(mobileSilentWalkStickThreshold, mobileFullRunStick, push));
            return Mathf.Min(speed, most);
        }

        private bool CanStartSlide()
        {
            if (m_MovementLocked || !m_IsGrounded || m_IsSliding || m_IsCrouching || m_IsSilentWalking)
                return false;
            if (m_SlideCooldownTimer > 0f)
                return false;
            return HorizontalSpeed >= slideMinTriggerSpeed;
        }

        private bool HasHeadroomToStand()
        {
            Vector3 headOrigin = transform.position + Vector3.up * crouchHeight;
            float checkDist = standingHeight - crouchHeight + 0.05f;
            int mask = BuildEnvironmentMask();
            return !Physics.SphereCast(headOrigin, capsuleRadius * 0.88f, Vector3.up, out _, checkDist, mask, QueryTriggerInteraction.Ignore);
        }

        private bool IsCrouchDesired()
        {
            if (m_IsSliding || m_IsPlantingOrDefusing)
                return true;
            if (m_ExternalCrouch || m_CrouchToggled)
                return true;
            return false;
        }

        private bool ResolveBuyPhaseMovementLocked()
        {
            if (roundManager != null)
                return roundManager.IsBuyPhaseMovementLocked;
            return BranchRoundManager.IsGlobalBuyPhaseMovementLocked;
        }

        private void ReadDiscreteActions()
        {
            if (m_JumpAction != null && m_JumpAction.WasPressedThisFrame())
                TryJump();
            if (m_CrouchAction != null && m_CrouchAction.WasPressedThisFrame())
                TryTriggerCrouchOrSlide();
        }

        private void EndSlide(bool enterCrouch)
        {
            m_IsSliding = false;
            m_SlideCooldownTimer = slideCooldown;

            if (!enterCrouch && !m_ExternalCrouch && !m_IsPlantingOrDefusing && HasHeadroomToStand())
            {
                m_IsCrouching = false;
                m_CrouchToggled = false;
                ConfigureCapsule(standingHeight);
                if (cameraRig != null)
                    cameraRig.SetCrouching(false);
            }
            else
            {
                m_IsCrouching = true;
                ConfigureCapsule(crouchHeight);
                if (cameraRig != null)
                    cameraRig.SetCrouching(true);
            }
        }

        private void UpdateCrouchState()
        {
            if (m_IsSliding)
                return;

            bool wantsCrouch = IsCrouchDesired();
            if (wantsCrouch == m_IsCrouching)
                return;

            if (!wantsCrouch && !HasHeadroomToStand())
                return;

            m_IsCrouching = wantsCrouch;
            ConfigureCapsule(m_IsCrouching ? crouchHeight : standingHeight);
            if (cameraRig != null)
                cameraRig.SetCrouching(m_IsCrouching);
        }

        private void UpdateTacticalMovement(float dt)
        {
            bool wasGrounded = m_IsGrounded;
            Vector2 moveInput = GetMoveInput();
            Vector3 desiredDir = ComputeCameraRelativeDirection(moveInput);
            bool hasInput = desiredDir.sqrMagnitude > 0.0025f;
            float preMoveSpeed = 0f;

            if (m_IsSignatureDashing)
            {
                m_SignatureDashTimer -= dt;
                // Starts hard and runs out into a run, or into a walk when the stick is free. The area under the line is the dash distance.
                float length = Mathf.Max(0.05f, signatureDashDuration);
                float end = hasInput ? rifleRunSpeed : silentWalkSpeed;
                float start = 2f * signatureDashDistance / length - end;
                float middle = Mathf.Clamp01(1f - (m_SignatureDashTimer + 0.5f * dt) / length); // half way through this step, so the distance holds at any frame rate
                float dashVel = Mathf.Lerp(start, end, middle);
                if (hasInput) // a little steering, as in a slide
                    m_SignatureDashDir = Vector3.RotateTowards(m_SignatureDashDir, desiredDir.normalized, slideSteerDegreesPerSec * Mathf.Deg2Rad * dt, 0f).normalized;
                m_Velocity.x = m_SignatureDashDir.x * dashVel;
                m_Velocity.z = m_SignatureDashDir.z * dashVel;
                m_Velocity.y = m_IsGrounded ? -2.0f : m_Velocity.y + gravity * 0.5f * dt;
                if (m_SignatureDashTimer <= 0f)
                    m_IsSignatureDashing = false;
            }
            else if (m_IsSliding)
            {
                m_SlideElapsed += dt;
                float u = slideDuration > 0.01f ? Mathf.Clamp01(m_SlideElapsed / slideDuration) : 1f;
                // Smooth CODM / Fortnite quadratic deceleration from slideStartSpeed -> slideEndSpeed
                float decelCurve = (1f - u) * (1f - u);
                float slideSpeed = Mathf.Lerp(slideEndSpeed, slideStartSpeed, decelCurve);
                preMoveSpeed = slideSpeed;

                // Gentle steering authority during active slide
                if (hasInput && slideSteerDegreesPerSec > 0.01f)
                {
                    Vector3 flatWish = new Vector3(desiredDir.x, 0f, desiredDir.z).normalized;
                    if (flatWish.sqrMagnitude > 1e-4f)
                    {
                        float maxRad = slideSteerDegreesPerSec * Mathf.Deg2Rad * dt;
                        m_SlideDir = Vector3.RotateTowards(m_SlideDir, flatWish, maxRad, 0f).normalized;
                    }
                }

                m_Velocity.x = m_SlideDir.x * slideSpeed;
                m_Velocity.z = m_SlideDir.z * slideSpeed;
                if (m_IsGrounded && m_Velocity.y <= 0f)
                    m_Velocity.y = -2.0f;
                else
                    m_Velocity.y += gravity * dt;

                if (m_SlideElapsed >= slideDuration)
                {
                    bool keepCrouched = m_ExternalCrouch || m_IsPlantingOrDefusing;
                    EndSlide(enterCrouch: keepCrouched);
                }
            }
            else
            {
                m_IsSilentWalking = !m_IsCrouching && IsSilentWalkRequested(moveInput);
                float baseMaxSpeed = m_IsMeleeEquipped ? meleeRunSpeed : rifleRunSpeed;
                float targetSpeed = m_IsCrouching
                    ? crouchSpeed
                    : (m_IsSilentWalking ? silentWalkSpeed : baseMaxSpeed);
                if (m_UseExternalMove && hasInput)
                    targetSpeed = StickSpeed(moveInput.magnitude, targetSpeed);
                if (backRunSpeed > 0f && moveInput.y < -0.35f * moveInput.magnitude)
                    targetSpeed = Mathf.Min(targetSpeed, backRunSpeed);

                Vector3 currentHoriz = new Vector3(m_Velocity.x, 0f, m_Velocity.z);
                Vector3 nextHoriz;

                if (!m_IsGrounded && m_IsSlideJumping)
                {
                    // Preserve Slide-Jump horizontal momentum with crisp air-strafe control!
                    float curMag = currentHoriz.magnitude;
                    float airTargetSpeed = Mathf.Max(targetSpeed, curMag);
                    Vector3 targetHoriz = hasInput ? desiredDir.normalized * airTargetSpeed : currentHoriz;
                    float rate = airAccel * slideJumpAirControl;
                    nextHoriz = Vector3.MoveTowards(currentHoriz, targetHoriz, rate * dt);
                }
                else
                {
                    Vector3 targetHoriz = hasInput ? desiredDir.normalized * targetSpeed : Vector3.zero;
                    bool isStoppingOrReversing = !hasInput || Vector3.Dot(currentHoriz, targetHoriz) < 0f;
                    if (m_IsGrounded)
                    {
                        // Quick at first and soft at the end, like a body with weight. The small steady part finishes the move.
                        nextHoriz = Vector3.Lerp(currentHoriz, targetHoriz, 1f - Mathf.Exp(-(isStoppingOrReversing ? stopResponse : groundResponse) * dt));
                        nextHoriz = Vector3.MoveTowards(nextHoriz, targetHoriz, 3f * dt);
                    }
                    else
                    {
                        nextHoriz = Vector3.MoveTowards(currentHoriz, targetHoriz, airAccel * airControl * dt);
                    }
                }

                m_Velocity.x = nextHoriz.x;
                m_Velocity.z = nextHoriz.z;

                if (m_IsGrounded && m_Velocity.y <= 0f)
                    m_Velocity.y = -2.0f;
                else
                    m_Velocity.y += gravity * dt;
            }

            Vector3 frameMove = m_Velocity * dt;
            if (m_IsGrounded && m_Velocity.y <= 0f)
            {
                // Full Uphill + Downhill slope projection (preserves projected.y BOTH > 0 and < 0 -> zero uphill climb stutter!)
                Vector3 horiz = new Vector3(frameMove.x, 0f, frameMove.z);
                if (horiz.sqrMagnitude > 1e-8f)
                {
                    Vector3 projected = Vector3.ProjectOnPlane(horiz, m_GroundNormal);
                    if (projected.sqrMagnitude > 1e-8f)
                        projected = projected.normalized * horiz.magnitude;
                    frameMove.x = projected.x;
                    frameMove.z = projected.z;
                    frameMove.y = projected.y >= 0f ? projected.y : (projected.y - 0.015f);
                }
                else
                {
                    frameMove.y = -2.0f * dt;
                }
            }

            Vector3 preMovePos = transform.position;
            UpdateStepOffsetForGroundState();
            CollisionFlags flags = MoveWithAntiTunneling(frameMove);
            ResolveAntiPenetrationAndBounds();

            // Cancel slide cleanly if hero slammed squarely into a solid wall/barrier
            if (m_IsSliding && m_SlideElapsed > 0.08f && preMoveSpeed > 0.5f)
            {
                Vector3 actualDelta = transform.position - preMovePos;
                float actualHoriz = new Vector2(actualDelta.x, actualDelta.z).magnitude;
                if (actualHoriz < preMoveSpeed * dt * 0.22f)
                    EndSlide(enterCrouch: m_ExternalCrouch);
            }

            bool probeHit = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
            bool hitGround = ((flags & CollisionFlags.Below) != 0 || m_Controller.isGrounded || probeHit) && m_Velocity.y <= 0.1f;

            // Downhill stair snap: keeps high-speed sprint/slide over stair tops grounded with ZERO airborne flicker frames!
            if (!hitGround && wasGrounded && m_Velocity.y <= 0.1f)
            {
                int mask = BuildEnvironmentMask();
                float probeRadius = capsuleRadius * 0.88f;
                Vector3 snapOrigin = transform.position + Vector3.up * (probeRadius + 0.04f);
                float maxSnapDist = 0.26f + m_Controller.skinWidth;
                if (Physics.SphereCast(snapOrigin, probeRadius, Vector3.down, out RaycastHit snapHit, maxSnapDist, mask, QueryTriggerInteraction.Ignore))
                {
                    Vector3 faceNorm = snapHit.normal;
                    if (Physics.Raycast(snapHit.point + Vector3.up * 0.08f, Vector3.down, out RaycastHit rayHit, 0.20f, mask, QueryTriggerInteraction.Ignore))
                        faceNorm = rayHit.normal;

                    if (Vector3.Angle(faceNorm, Vector3.up) <= m_Controller.slopeLimit)
                    {
                        float dropDist = Mathf.Max(0f, (transform.position.y - snapHit.point.y) - m_Controller.skinWidth + 0.005f);
                        if (dropDist > 0.001f && dropDist <= 0.28f)
                        {
                            m_Controller.Move(Vector3.down * dropDist);
                            probeHit = ProbeGround(out m_GroundNormal, out m_LastGroundPoint);
                            hitGround = probeHit || m_Controller.isGrounded;
                        }
                    }
                }
            }

            if (hitGround)
            {
                m_IsGrounded = true;
                m_IsSlideJumping = false;
                m_CoyoteTimer = coyoteTime;
                RecordSafeGroundedPosition();
                UpdateStepOffsetForGroundState();
                if (m_JumpBufferTimer > 0f)
                    TryJump();
            }
            else
            {
                m_IsGrounded = false;
                m_GroundNormal = Vector3.up;
                m_CoyoteTimer = Mathf.Max(0f, m_CoyoteTimer - dt);
                // If sliding off a drop and coyote window expires, transition cleanly into airborne momentum
                if (m_IsSliding && m_CoyoteTimer <= 0f)
                    EndSlide(enterCrouch: false);
                UpdateStepOffsetForGroundState();
                if ((flags & CollisionFlags.Above) != 0 && m_Velocity.y > 0f)
                    m_Velocity.y = 0f;
            }
        }

        private CollisionFlags MoveWithAntiTunneling(Vector3 frameMove)
        {
            float horizMag = new Vector2(frameMove.x, frameMove.z).magnitude;
            if (horizMag <= MaxSubStepHoriz && !m_IsSignatureDashing && !m_IsSliding)
                return m_Controller.Move(frameMove);

            // Sub-step high-speed movement / Tactical Slide / Signature Dash in <= 0.15m CapsuleCast-guarded slices!
            int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Max(horizMag, Mathf.Abs(frameMove.y)) / MaxSubStepHoriz), 1, 16);
            Vector3 remaining = frameMove;
            CollisionFlags combined = CollisionFlags.None;
            int mask = BuildEnvironmentMask();
            float castRadius = Mathf.Max(0.05f, capsuleRadius - 0.015f);
            float skin = m_Controller.skinWidth;

            for (int s = 0; s < steps; s++)
            {
                Vector3 slice = remaining / (steps - s);
                Vector3 horizSlice = new Vector3(slice.x, 0f, slice.z);
                float hDist = horizSlice.magnitude;
                if (hDist > 1e-4f)
                {
                    Vector3 p1 = transform.position + Vector3.up * (capsuleRadius + 0.03f);
                    Vector3 p2 = transform.position + Vector3.up * Mathf.Max(capsuleRadius + 0.05f, m_Controller.height - capsuleRadius);
                    Vector3 hDir = horizSlice / hDist;

                    if (Physics.CapsuleCast(p1, p2, castRadius, hDir, out RaycastHit hit, hDist + skin, mask, QueryTriggerInteraction.Ignore))
                    {
                        float allowed = Mathf.Max(0f, hit.distance - skin);
                        Vector3 safeHoriz = hDir * allowed;
                        Vector3 leftover = horizSlice - safeHoriz;
                        Vector3 wallNormHoriz = new Vector3(hit.normal.x, 0f, hit.normal.z);
                        if (wallNormHoriz.sqrMagnitude > 1e-4f)
                        {
                            wallNormHoriz.Normalize();
                            Vector3 slid = Vector3.ProjectOnPlane(leftover, wallNormHoriz);
                            slice.x = safeHoriz.x + slid.x * 0.5f;
                            slice.z = safeHoriz.z + slid.z * 0.5f;
                            float vn = Vector3.Dot(new Vector3(m_Velocity.x, 0f, m_Velocity.z), wallNormHoriz);
                            if (vn < 0f)
                            {
                                m_Velocity.x -= wallNormHoriz.x * vn;
                                m_Velocity.z -= wallNormHoriz.z * vn;
                            }
                        }
                        else
                        {
                            slice.x = safeHoriz.x;
                            slice.z = safeHoriz.z;
                        }
                    }
                }

                combined |= m_Controller.Move(slice);
                remaining -= (frameMove / steps);
            }
            return combined;
        }

        private void ResolveAntiPenetrationAndBounds()
        {
            int mask = BuildEnvironmentMask();
            float coreRadius = Mathf.Max(0.05f, capsuleRadius - 0.02f);

            for (int iter = 0; iter < 3; iter++)
            {
                Vector3 p1 = transform.position + Vector3.up * capsuleRadius;
                Vector3 p2 = transform.position + Vector3.up * Mathf.Max(capsuleRadius + 0.02f, m_Controller.height - capsuleRadius);
                int hits = Physics.OverlapCapsuleNonAlloc(p1, p2, coreRadius, m_OverlapBuf, mask, QueryTriggerInteraction.Ignore);
                bool pushed = false;
                for (int i = 0; i < hits; i++)
                {
                    Collider other = m_OverlapBuf[i];
                    if (other == null || other == m_Controller || other.isTrigger)
                        continue;
                    if (Physics.ComputePenetration(
                            m_Controller, transform.position, transform.rotation,
                            other, other.transform.position, other.transform.rotation,
                            out Vector3 depenDir, out float depenDist) && depenDist > 0.002f)
                    {
                        m_Controller.Move(depenDir * (depenDist + 0.002f));
                        pushed = true;
                    }
                }
                if (!pushed)
                    break;
            }

            Vector3 pos = transform.position;
            bool outOfBounds = Mathf.Abs(pos.x) > PlayableHalfExtent ||
                               Mathf.Abs(pos.z) > PlayableHalfExtent ||
                               pos.y < PlayableMinY;
            if (outOfBounds && m_HasLastSafePos)
            {
                m_Controller.enabled = false;
                transform.position = m_LastSafeGroundedPos;
                m_Controller.enabled = true;
                Physics.SyncTransforms();
                m_Velocity = Vector3.zero;
                m_IsSignatureDashing = false;
                m_IsSliding = false;
                m_IsSlideJumping = false;
            }
        }

        private void RecordSafeGroundedPosition()
        {
            Vector3 pos = transform.position;
            if (Mathf.Abs(pos.x) > 37.75f || Mathf.Abs(pos.z) > 37.75f || pos.y < -1.85f)
                return;

            int mask = BuildEnvironmentMask();
            Vector3 p1 = pos + Vector3.up * capsuleRadius;
            Vector3 p2 = pos + Vector3.up * Mathf.Max(capsuleRadius + 0.02f, m_Controller.height - capsuleRadius);
            int hits = Physics.OverlapCapsuleNonAlloc(p1, p2, capsuleRadius * 0.90f, m_OverlapBuf, mask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < hits; i++)
            {
                if (m_OverlapBuf[i] != null && m_OverlapBuf[i] != m_Controller && !m_OverlapBuf[i].isTrigger)
                    return;
            }
            m_LastSafeGroundedPos = pos;
            m_HasLastSafePos = true;
        }

        private void UpdateCombatFacing(float dt)
        {
            // LOCKED TPS COMBAT RULE: ALWAYS face cameraRig.PlanarForward (NEVER desiredDir!)
            Vector3 aimForward = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
            if (aimForward.sqrMagnitude > 0.001f)
            {
                Quaternion targetRot = Quaternion.LookRotation(aimForward, Vector3.up);
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRot, 1f - Mathf.Exp(-turnSpeed * dt));
            }
        }

        private void UpdateSlideVisualLean(float dt)
        {
            if (visualRoot == null)
                return;

            float targetPitch = m_IsSliding && m_Body == null ? slideVisualLeanPitchDeg : 0f;
            float lerpT = 1f - Mathf.Exp(-14f * Mathf.Max(0.001f, dt));
            m_CurrentSlideLeanPitch = Mathf.Lerp(m_CurrentSlideLeanPitch, targetPitch, lerpT);
            if (Mathf.Abs(m_CurrentSlideLeanPitch) < 0.05f && !m_IsSliding)
                m_CurrentSlideLeanPitch = 0f;

            visualRoot.localRotation = Quaternion.Euler(m_CurrentSlideLeanPitch, 0f, 0f);
        }

        private void UpdateFootstepAudio(float dt)
        {
            if (m_IsSliding)
            {
                m_CurrentAudibleFootstepRadius = slideAudioRadius;
                return;
            }

            bool audible = m_IsGrounded && !m_IsCrouching && !m_IsSilentWalking &&
                           HorizontalSpeed > (silentWalkSpeed + 0.25f);

            if (!audible)
            {
                m_CurrentAudibleFootstepRadius = 0f;
                return;
            }

            float zoneRadius = BranchZoneCallout.CurrentFootstepRadius > 1f
                ? BranchZoneCallout.CurrentFootstepRadius
                : defaultFootstepRadius;
            m_CurrentAudibleFootstepRadius = zoneRadius;

            m_StrideDistanceAccum += HorizontalSpeed * dt;
            if (m_StrideDistanceAccum >= footstepStrideLength)
            {
                m_StrideDistanceAccum -= footstepStrideLength;
                string kind = zoneRadius >= 29.0f ? "FootstepMetal" : "Footstep";
                EmitTacticalAudio(transform.position, zoneRadius, kind);
            }
        }

        private bool ProbeGround(out Vector3 normal, out Vector3 hitPoint)
        {
            normal = Vector3.up;
            hitPoint = transform.position - Vector3.up * (m_Controller != null ? m_Controller.skinWidth : 0.02f);
            float probeRadius = capsuleRadius * 0.90f;
            float skin = m_Controller != null ? m_Controller.skinWidth : 0.02f;
            Vector3 sphereOrigin = transform.position + Vector3.up * (probeRadius + 0.06f);
            float probeDist = 0.06f + (capsuleRadius - probeRadius) + skin + 0.14f;
            int mask = BuildEnvironmentMask();

            if (!Physics.SphereCast(sphereOrigin, probeRadius, Vector3.down, out RaycastHit sphereHit, probeDist, mask, QueryTriggerInteraction.Ignore))
                return false;

            hitPoint = sphereHit.point;
            // Stage 2: Tight vertical Raycast directly above sphereHit.point for TRUE flat triangle normal (eliminates box-corner edge distortion!)
            Vector3 rayStart = sphereHit.point + Vector3.up * 0.08f;
            if (Physics.Raycast(rayStart, Vector3.down, out RaycastHit faceHit, 0.20f, mask, QueryTriggerInteraction.Ignore))
            {
                normal = faceHit.normal;
                hitPoint = faceHit.point;
            }
            else
            {
                normal = sphereHit.normal;
            }

            return Vector3.Angle(normal, Vector3.up) <= m_Controller.slopeLimit + 2f;
        }

        private int m_EnvironmentMask;

        private int BuildEnvironmentMask()
        {
            // 100% synced with DynamicsManager.asset Player ignore matrix + INCLUDES Layer 16 PlayerClip!
            if (m_EnvironmentMask != 0)
                return m_EnvironmentMask; // asked many times a frame, and looking up names is slow
            int mask = ~0;
            mask &= ~(1 << gameObject.layer);
            string[] ignored = { "Ignore Raycast", "UI", "SmallProps", "Decals", "Foliage", "CameraCollision", "EnemyHitbox", "TacticalSmoke" };
            for (int i = 0; i < ignored.Length; i++)
            {
                int idx = LayerMask.NameToLayer(ignored[i]);
                if (idx >= 0)
                    mask &= ~(1 << idx);
            }
            m_EnvironmentMask = mask;
            return mask;
        }

        private Vector3 ComputeCameraRelativeDirection(Vector2 moveInput)
        {
            if (moveInput.sqrMagnitude < 1e-5f)
                return Vector3.zero;

            Vector3 fwd = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
            Vector3 right = cameraRig != null ? cameraRig.PlanarRight : transform.right;
            Vector3 dir = fwd * moveInput.y + right * moveInput.x;
            return dir.sqrMagnitude > 1f ? dir.normalized : dir;
        }

        private void ConfigureCapsule(float height)
        {
            if (m_Controller == null)
                return;

            m_Controller.height = height;
            m_Controller.radius = capsuleRadius;
            m_Controller.center = new Vector3(0f, height * 0.5f, 0f);
            m_Controller.slopeLimit = 46f;
            m_Controller.skinWidth = 0.020f;
            m_Controller.minMoveDistance = 0f;
            UpdateStepOffsetForGroundState();
            ApplyVisualRootSkinOffset();
        }

        private void UpdateStepOffsetForGroundState()
        {
            if (m_Controller == null)
                return;
            // Clamp stepOffset = 0.05m while airborne (prevents mid-jump edge pops) and up to 0.38m grounded!
            m_Controller.stepOffset = m_IsGrounded
                ? Mathf.Min(0.38f, m_Controller.height * 0.35f)
                : 0.05f;
        }

        private void ApplyVisualRootSkinOffset()
        {
            if (visualRoot == null)
                return;
            float skin = m_Controller != null ? m_Controller.skinWidth : 0.020f;
            Vector3 lp = visualRoot.localPosition;
            lp.y = -skin;
            visualRoot.localPosition = lp;
        }

        private void CacheActiveContactShadow(GameObject activeHeroGo)
        {
            m_ActiveContactShadow = null;
            if (activeHeroGo != null)
            {
                foreach (Transform t in activeHeroGo.GetComponentsInChildren<Transform>(true))
                {
                    if (t != null && (t.name == "HeroContactShadow_V3" || t.name == "__ContactShadow"))
                    {
                        m_ActiveContactShadow = t;
                        m_ContactShadowBaseScale = t.localScale;
                        return;
                    }
                }
            }
            foreach (Transform t in GetComponentsInChildren<Transform>(true))
            {
                if (t != null && (t.name == "HeroContactShadow_V3" || t.name == "__ContactShadow"))
                {
                    m_ActiveContactShadow = t;
                    m_ContactShadowBaseScale = t.localScale;
                    return;
                }
            }
        }

        private void UpdateContactShadowProjection()
        {
            if (movesOnly)
                return;
            if (m_ActiveContactShadow == null)
            {
                GameObject activeGo = GetActiveHeroVisual();
                CacheActiveContactShadow(activeGo);
                if (m_ActiveContactShadow == null)
                    return;
            }

            // Project HeroContactShadow smoothly onto real ground plane at groundY + 0.008m along slope normal!
            int mask = BuildEnvironmentMask();
            Vector3 rayOrigin = transform.position + Vector3.up * 0.35f;
            if (Physics.Raycast(rayOrigin, Vector3.down, out RaycastHit hit, 1.80f, mask, QueryTriggerInteraction.Ignore))
            {
                float heightAbove = Mathf.Max(0f, (transform.position.y - m_Controller.skinWidth) - hit.point.y);
                m_ActiveContactShadow.position = new Vector3(transform.position.x, hit.point.y, transform.position.z) + hit.normal * 0.008f;
                m_ActiveContactShadow.rotation = Quaternion.FromToRotation(Vector3.up, hit.normal) * Quaternion.Euler(90f, transform.eulerAngles.y, 0f);
                float scaleFade = Mathf.Lerp(1.0f, 0.55f, Mathf.Clamp01(heightAbove / 1.10f));
                m_ActiveContactShadow.localScale = new Vector3(m_ContactShadowBaseScale.x * scaleFade, m_ContactShadowBaseScale.y * scaleFade, 1f);
            }
        }

        private void CacheAnimatorParams(Animator anim)
        {
            m_ActiveAnimator = anim;
            m_Body = anim != null ? GetComponent<BranchHeroBody>() : null;
            m_HasAnimSpeed = false;
            m_HasAnimMoveForward = false;
            m_HasAnimMoveRight = false;
            m_HasAnimGrounded = false;
            m_HasAnimCrouching = false;
            m_HasAnimSilentWalk = false;
            m_HasAnimAds = false;
            m_HasAnimVaulting = false;
            m_HasAnimPlanting = false;
            m_HasAnimJumpTrigger = false;

            if (anim == null || anim.runtimeAnimatorController == null)
                return;

            AnimatorControllerParameter[] parameters = anim.parameters;
            for (int i = 0; i < parameters.Length; i++)
            {
                int hash = parameters[i].nameHash;
                if (hash == AnimSpeedHash) m_HasAnimSpeed = true;
                else if (hash == AnimMoveForwardHash) m_HasAnimMoveForward = true;
                else if (hash == AnimMoveRightHash) m_HasAnimMoveRight = true;
                else if (hash == AnimGroundedHash) m_HasAnimGrounded = true;
                else if (hash == AnimIsCrouchingHash) m_HasAnimCrouching = true;
                else if (hash == AnimIsSilentWalkHash) m_HasAnimSilentWalk = true;
                else if (hash == AnimIsAdsHash) m_HasAnimAds = true;
                else if (hash == AnimIsVaultingHash) m_HasAnimVaulting = true;
                else if (hash == AnimIsPlantingHash) m_HasAnimPlanting = true;
                else if (hash == AnimJumpTriggerHash) m_HasAnimJumpTrigger = true;
            }
        }

        private void UpdateAnimator()
        {
            if (m_ActiveAnimator == null || !m_ActiveAnimator.isActiveAndEnabled)
                return;

            Vector3 horizVel = new Vector3(m_Velocity.x, 0f, m_Velocity.z);
            float invNorm = 1f / Mathf.Max(0.1f, rifleRunSpeed);
            float localFwd = Mathf.Clamp(Vector3.Dot(horizVel, transform.forward) * invNorm, -1.25f, 1.25f);
            float localRight = Mathf.Clamp(Vector3.Dot(horizVel, transform.right) * invNorm, -1.25f, 1.25f);

            if (m_Body != null && m_Body.isActiveAndEnabled)
            {
                // The body script turns the hips, bends the knees and drops into the dash. The clips give a run, a stand and the aim.
                m_Body.Drive(Time.deltaTime);
                bool low = m_IsSignatureDashing || m_IsSliding;
                float run = low ? 0f : m_Body.RunForward;
                if (m_HasAnimSpeed) m_ActiveAnimator.SetFloat(AnimSpeedHash, Mathf.Abs(run) * rifleRunSpeed);
                if (m_HasAnimMoveForward) m_ActiveAnimator.SetFloat(AnimMoveForwardHash, run);
                if (m_HasAnimMoveRight) m_ActiveAnimator.SetFloat(AnimMoveRightHash, 0f);
                if (m_HasAnimGrounded) m_ActiveAnimator.SetBool(AnimGroundedHash, m_IsGrounded || low);
                if (m_HasAnimCrouching) m_ActiveAnimator.SetBool(AnimIsCrouchingHash, false);
                if (m_HasAnimSilentWalk) m_ActiveAnimator.SetBool(AnimIsSilentWalkHash, false);
                if (m_HasAnimAds) m_ActiveAnimator.SetBool(AnimIsAdsHash, low || (cameraRig != null && cameraRig.IsAiming));
                if (m_HasAnimVaulting) m_ActiveAnimator.SetBool(AnimIsVaultingHash, false);
                if (m_HasAnimPlanting) m_ActiveAnimator.SetBool(AnimIsPlantingHash, m_IsPlantingOrDefusing);
                return;
            }

            if (m_HasAnimSpeed)
                m_ActiveAnimator.SetFloat(AnimSpeedHash, horizVel.magnitude);
            if (m_HasAnimMoveForward)
                m_ActiveAnimator.SetFloat(AnimMoveForwardHash, localFwd);
            if (m_HasAnimMoveRight)
                m_ActiveAnimator.SetFloat(AnimMoveRightHash, localRight);
            if (m_HasAnimGrounded)
                m_ActiveAnimator.SetBool(AnimGroundedHash, m_IsGrounded);
            if (m_HasAnimCrouching)
                m_ActiveAnimator.SetBool(AnimIsCrouchingHash, m_IsCrouching || m_IsSliding);
            if (m_HasAnimSilentWalk)
                m_ActiveAnimator.SetBool(AnimIsSilentWalkHash, m_IsSilentWalking);
            if (m_HasAnimAds)
                m_ActiveAnimator.SetBool(AnimIsAdsHash, cameraRig != null && cameraRig.IsAiming);
            if (m_HasAnimVaulting)
                m_ActiveAnimator.SetBool(AnimIsVaultingHash, false);
            if (m_HasAnimPlanting)
                m_ActiveAnimator.SetBool(AnimIsPlantingHash, m_IsPlantingOrDefusing);
        }

        private void TriggerAnim(int hash, bool hasParam)
        {
            if (m_ActiveAnimator != null && hasParam && m_ActiveAnimator.isActiveAndEnabled)
                m_ActiveAnimator.SetTrigger(hash);
        }

        // =====================================================================
        // V4 / V6 AUTOMATED PHYSICS, COLLISION & MOVEMENT QA VERIFICATION HOOKS
        // =====================================================================

        public int GetEnvironmentMask() => BuildEnvironmentMask();

        public bool DebugProbeGround(out Vector3 normal, out Vector3 hitPoint) => ProbeGround(out normal, out hitPoint);

        public Transform GetContactShadowTransform() => m_ActiveContactShadow;

        public float GetHeroSoleWorldY()
        {
            if (visualRoot != null)
            {
                var smrs = visualRoot.GetComponentsInChildren<SkinnedMeshRenderer>(false);
                float minY = float.MaxValue;
                for (int i = 0; i < smrs.Length; i++)
                {
                    if (smrs[i] != null && smrs[i].enabled)
                        minY = Mathf.Min(minY, smrs[i].bounds.min.y);
                }
                if (minY < float.MaxValue)
                    return minY;
                return visualRoot.position.y;
            }
            return transform.position.y - (m_Controller != null ? m_Controller.skinWidth : 0.02f);
        }

        /// <summary>
        /// Deterministic Play Mode test helper for V6/V7 Crouch, Slide, Jump, Slide-Jump & CODM Buy-Phase Freeze QA.
        /// Set respectBuyPhaseFreeze=true to verify 0.000m translation lock during BuyPhase while 360-deg look stays active!
        /// </summary>
        public void StepSimulationForQa(Vector3 worldWishDir, bool triggerCrouchOrSlide, bool triggerJump, float rawDt, bool respectBuyPhaseFreeze = false)
        {
            float dt = Mathf.Min(Mathf.Max(rawDt, 0.001f), MaxFrameDeltaTime);
            m_JumpBufferTimer = Mathf.Max(0f, m_JumpBufferTimer - dt);
            m_SlideCooldownTimer = Mathf.Max(0f, m_SlideCooldownTimer - dt);

            if (respectBuyPhaseFreeze && IsBuyPhaseMovementLocked)
            {
                m_Velocity.x = 0f;
                m_Velocity.z = 0f;
                m_IsSliding = false;
                m_IsSlideJumping = false;
                UpdateCombatFacing(dt);
                Physics.SyncTransforms();
                UpdateContactShadowProjection();
                return;
            }

            m_BypassBuyPhaseFreezeForQaStep = !respectBuyPhaseFreeze;
            try
            {
                Vector3 horizDir = new Vector3(worldWishDir.x, 0f, worldWishDir.z);
                if (horizDir.sqrMagnitude > 1e-4f)
                    horizDir.Normalize();

                Vector3 fwd = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
                Vector3 right = cameraRig != null ? cameraRig.PlanarRight : transform.right;
                fwd.y = 0f; if (fwd.sqrMagnitude > 1e-4f) fwd.Normalize(); else fwd = Vector3.forward;
                right.y = 0f; if (right.sqrMagnitude > 1e-4f) right.Normalize(); else right = Vector3.right;

                Vector2 localMove = horizDir.sqrMagnitude > 1e-4f
                    ? new Vector2(Vector3.Dot(horizDir, right), Vector3.Dot(horizDir, fwd))
                    : Vector2.zero;

                SetMobileMoveInput(localMove, silentWalkLock: false);
                if (triggerCrouchOrSlide)
                    TryTriggerCrouchOrSlide();
                if (triggerJump)
                    TryJump();

                UpdateCrouchState();
                UpdateTacticalMovement(dt);
                Physics.SyncTransforms();
                UpdateContactShadowProjection();
            }
            finally
            {
                m_BypassBuyPhaseFreezeForQaStep = false;
            }
        }

        public bool RunVerificationStep(
            Vector3 worldWishDir,
            bool meleeEquipped,
            bool wantsCrouch,
            bool triggerDash,
            bool triggerVault,
            float rawDt)
        {
            float dt = Mathf.Min(Mathf.Max(rawDt, 0.001f), MaxFrameDeltaTime);
            m_IsMeleeEquipped = meleeEquipped;
            m_SlideCooldownTimer = Mathf.Max(0f, m_SlideCooldownTimer - dt);

            Vector3 horizDir = new Vector3(worldWishDir.x, 0f, worldWishDir.z);
            if (horizDir.sqrMagnitude > 1e-4f)
                horizDir.Normalize();

            Vector3 fwd = cameraRig != null ? cameraRig.PlanarForward : transform.forward;
            Vector3 right = cameraRig != null ? cameraRig.PlanarRight : transform.right;
            fwd.y = 0f; if (fwd.sqrMagnitude > 1e-4f) fwd.Normalize(); else fwd = Vector3.forward;
            right.y = 0f; if (right.sqrMagnitude > 1e-4f) right.Normalize(); else right = Vector3.right;

            Vector2 localMove = horizDir.sqrMagnitude > 1e-4f
                ? new Vector2(Vector3.Dot(horizDir, right), Vector3.Dot(horizDir, fwd))
                : Vector2.zero;

            SetSyntheticInput(localMove, silentWalk: false, crouch: wantsCrouch);

            // V6: Climbing/vaulting is strictly disabled (triggerVault always returns false cleanly).
            bool vaultStarted = false;

            if (triggerDash && horizDir.sqrMagnitude > 1e-4f)
            {
                m_IsSignatureDashing = true;
                m_SignatureDashTimer = signatureDashDuration;
                m_SignatureDashDir = horizDir;
                m_Velocity.x = horizDir.x * (signatureDashDistance / Mathf.Max(0.05f, signatureDashDuration));
                m_Velocity.z = horizDir.z * (signatureDashDistance / Mathf.Max(0.05f, signatureDashDuration));
            }

            UpdateCrouchState();
            UpdateTacticalMovement(dt);

            Physics.SyncTransforms();
            UpdateContactShadowProjection();
            return vaultStarted;
        }
    }
}
