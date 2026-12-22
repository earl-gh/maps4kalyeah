using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;

namespace Branch.Gameplay
{
    public enum BranchPenetrationTier
    {
        Tier1Indestructible = 1,
        Tier2MediumWallbang = 2,
        Tier3HighPenSoft = 3
    }

    /// <summary>
    /// V6 Dried Guava Slingshot (Tirador) Dual-Raycast Convergence & River-Pebble (Bato/Holen) Launch System:
    /// - ZERO guns, ZERO muzzle flash, ZERO magazine/reload clutter (25/75 rifle system completely removed!).
    /// - Stage 1: Camera aim ray from MainCamera.position along MainCamera.forward (clamped >= 2.5m).
    /// - Stage 2: Mirrored slingshot fork release ray from BranchSlingshotAttachment.LaunchAnchor (0, 0.138, 0.025)
    ///   toward aimPoint -> preserves Obstruction Red-X when cover blocks the slingshot arc!
    /// - Stage 3: Launches pooled 3D river pebbles (bato) strictly from the slingshot Y-fork center toward the
    ///   converged OTS reticle with organic rubber-band snap audio and full destructible-shutter impact support.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchWeaponConvergence : MonoBehaviour
    {
        public static event Action<Vector3, Vector3, bool, bool> OnWeaponShot;
        public static event Action<Vector3, Vector3> OnPebbleLaunched;

        [Header("References")]
        public DeadlockHeroController heroController;
        public DeadlockCameraRig cameraRig;
        public BranchRoundManager roundManager;
        public BranchSlingshotAttachment slingshotAttachment;
        [Tooltip("Optional hand anchor fallback when slingshot attachment anchor is unavailable.")]
        public Transform rightHandMuzzleAnchor;

        [Header("Slingshot Fork Calibration (1.30m Hero)")]
        public float standingMuzzleHeight = 0.96f;
        public float crouchMuzzleHeight = 0.62f;
        public float muzzleLateralOffset = 0.18f;
        public float muzzleForwardOffset = 0.36f;
        public float minConvergenceDistance = 2.50f;
        public float maxAimDistance = 120.0f;
        public float obstructionDeltaThreshold = 0.35f;

        [Header("Dried Guava Slingshot (Tirador) Pebble Stats")]
        public float baseDamage = 42.0f;
        [Tooltip("Rhythmic slingshot draw-and-release cadence (pebbles per second).")]
        public float slingshotReleaseRate = 2.85f;
        public float pebbleFlightSpeed = 76.0f;
        public float slingshotDrawSpeed = 6.5f;
        public BranchPenetrationTier weaponPenetration = BranchPenetrationTier.Tier2MediumWallbang;
        public float slingshotSnapAudioRadius = 14.0f;

        [Header("Reticle Tension & Spread Readout")]
        public float baseCrosshairSpreadPx = 4.5f;
        public float maxRecoilBloomPx = 14.0f;
        public float recoilBloomPerShotPx = 2.4f;
        public float recoilRecoveryPxPerSec = 28.0f;

        private const int PebblePoolSize = 6;

        private struct ActivePebbleVisual
        {
            public GameObject Go;
            public Vector3 StartPos;
            public Vector3 EndPos;
            public float Elapsed;
            public float Duration;
            public bool Active;
        }

        private readonly RaycastHit[] m_PenHits = new RaycastHit[16];
        private readonly ActivePebbleVisual[] m_PebblePool = new ActivePebbleVisual[PebblePoolSize];
        private Material m_PebbleMat;
        private int m_NextPoolIndex;

        private InputAction m_AttackAction;
        private Camera m_CachedMainCam;

        private float m_NextFireTime;
        private float m_RecoilBloomPx;
        private float m_SlingshotDraw01;
        private int m_PebblesLaunchedCount;
        private bool m_ExternalTriggerHeld;

        // Live Dual-Raycast state for HUD & Combat
        private bool m_IsObstructed;
        private bool m_SightlineBlockedBySmoke;
        private Vector3 m_AimWorldPoint;
        private Vector3 m_MuzzleWorldPos;
        private Vector3 m_ObstructionWorldPos;
        private Vector3 m_ObstructionScreenPos;

        public bool IsObstructed => m_IsObstructed;
        public bool SightlineBlockedBySmoke => m_SightlineBlockedBySmoke;
        public Vector3 AimWorldPoint => m_AimWorldPoint;
        public Vector3 ActiveMuzzleWorldPos => m_MuzzleWorldPos;
        public Vector3 ActiveLaunchWorldPos => m_MuzzleWorldPos;
        public Vector3 ObstructionWorldPos => m_ObstructionWorldPos;
        public Vector3 ObstructionScreenPos => m_ObstructionScreenPos;

        // V6/V7 Slingshot & Splitter State + QA Hooks (ZERO Gun / Magazine / Reload!)
        public bool HasGunEquipped => false;
        public bool HasSlingshotEquipped => heroController == null ? true : heroController.HasSlingshotEquipped;
        public bool HasSplitterEquipped => heroController != null && heroController.HasSplitterEquipped;
        public BranchHeldObjectType HeldItem => heroController != null ? heroController.HeldItem : BranchHeldObjectType.Slingshot;
        public bool IsBuyPhaseFireLocked => roundManager != null ? roundManager.IsBuyPhaseMovementLocked : BranchRoundManager.IsGlobalBuyPhaseMovementLocked;
        public float SlingshotDraw01 => m_SlingshotDraw01;
        public int PebblesLaunchedCount => m_PebblesLaunchedCount;
        public string EquippedWeaponDisplayName => (heroController != null && heroController.IsHoldingSplitter)
            ? "SPLITTER"
            : ((heroController != null && heroController.IsMeleeEquipped) ? "HANDS" : "TIRADOR");
        public string PouchReadoutText => (heroController != null && heroController.IsHoldingSplitter) ? "BRIDGE" : "BATO";

        // Backward-compatible read-only properties for legacy callers (never exposes 25/75 gun ammo)
        public int CurrentAmmo => 1;
        public int MaxAmmo => 1;
        public int ReserveAmmo => 0;
        public bool IsReloading => false;
        public float ReloadProgress01 => 0f;

        public float CurrentCrosshairSpreadPx
        {
            get
            {
                float moveMult = heroController != null ? heroController.CurrentSpreadMultiplier : 1f;
                float adsMult = cameraRig == null ? 1f : cameraRig.IsAds ? 0.72f : cameraRig.IsShoulderAim ? 0.86f : 1f;
                float drawTighten = Mathf.Lerp(1.0f, 0.84f, m_SlingshotDraw01);
                return (baseCrosshairSpreadPx * moveMult + m_RecoilBloomPx) * adsMult * drawTighten;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            OnWeaponShot = null;
            OnPebbleLaunched = null;
        }

        private void Awake()
        {
            if (heroController == null)
                heroController = GetComponent<DeadlockHeroController>();
            if (cameraRig == null)
                cameraRig = GetComponent<DeadlockCameraRig>();
            if (roundManager == null)
                roundManager = FindAnyObjectByType<BranchRoundManager>();
            if (slingshotAttachment == null)
                slingshotAttachment = GetComponent<BranchSlingshotAttachment>();

            InitializePebblePool();
        }

        private void OnEnable()
        {
            InputActionAsset actions = InputSystem.actions;
            if (actions != null)
            {
                m_AttackAction = actions.FindAction("Player/Attack", false);
                if (m_AttackAction != null && !m_AttackAction.enabled)
                    m_AttackAction.Enable();
            }
        }

        private void OnDestroy()
        {
            for (int i = 0; i < m_PebblePool.Length; i++)
            {
                if (m_PebblePool[i].Go != null)
                {
                    if (Application.isPlaying)
                        Destroy(m_PebblePool[i].Go);
                    else
                        DestroyImmediate(m_PebblePool[i].Go);
                    m_PebblePool[i].Go = null;
                }
            }

            if (m_PebbleMat != null)
            {
                if (Application.isPlaying)
                    Destroy(m_PebbleMat);
                else
                    DestroyImmediate(m_PebbleMat);
                m_PebbleMat = null;
            }
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            m_RecoilBloomPx = Mathf.Max(0f, m_RecoilBloomPx - recoilRecoveryPxPerSec * dt);
            UpdatePooledPebbleVisuals(dt);

            bool canLaunchPebble = !IsBuyPhaseFireLocked &&
                                   (heroController == null || (!heroController.IsHoldingSplitter && !heroController.IsMeleeEquipped));

            bool wantsFire = canLaunchPebble && m_ExternalTriggerHeld;
            if (canLaunchPebble && !wantsFire && m_AttackAction != null && m_AttackAction.IsPressed())
            {
                InputControl ctrl = m_AttackAction.activeControl;
                if (ctrl == null || !(ctrl.device is Touchscreen))
                    wantsFire = true;
            }

            // Smooth rubber-band pouch draw animation while pulling trigger or aiming down focus (locked to 0 during Buy Phase / Splitter!)
            float targetDraw = !canLaunchPebble ? 0.0f : (wantsFire ? 1.0f : (cameraRig != null && cameraRig.IsAiming ? 0.45f : 0.0f));
            m_SlingshotDraw01 = Mathf.MoveTowards(m_SlingshotDraw01, targetDraw, slingshotDrawSpeed * dt);

            if (cameraRig != null)
                cameraRig.SetFiringState(wantsFire);

            EvaluateConvergence();

            if (wantsFire)
                FireWeapon();
        }

        public void SetTriggerHeld(bool held)
        {
            m_ExternalTriggerHeld = held;
        }

        /// <summary>
        /// Slingshot pouch is continuously pebble-fed (no gun reload cycle). Kept as clean no-op for API compatibility.
        /// </summary>
        public void StartReload()
        {
            m_SlingshotDraw01 = 0f;
        }

        public void ResetAmmoForNewRound()
        {
            m_RecoilBloomPx = 0f;
            m_SlingshotDraw01 = 0f;
            m_NextFireTime = 0f;
            for (int i = 0; i < m_PebblePool.Length; i++)
            {
                m_PebblePool[i].Active = false;
                if (m_PebblePool[i].Go != null)
                    m_PebblePool[i].Go.SetActive(false);
            }
        }

        /// <summary>
        /// Evaluates Stage 1 (Camera Aim Ray >= 2.5m clamp) + Stage 2 (Slingshot Fork Clearance Ray)
        /// and updates IsObstructed / ObstructionScreenPos for HUD Red-X rendering.
        /// </summary>
        public void EvaluateConvergence()
        {
            Camera cam = GetMainCamera();
            Vector3 camPos = cameraRig != null ? cameraRig.ActiveCameraWorldPos : (cam != null ? cam.transform.position : transform.position + Vector3.up * 1.18f);
            Vector3 camFwd = cameraRig != null ? cameraRig.ActiveCameraForward : (cam != null ? cam.transform.forward : transform.forward);
            int hitMask = BuildWeaponRaycastMask();

            // Stage 1: Camera Aim Ray (clamped >= 2.5m so near objects never bend pebbles backward)
            float camHitDist = maxAimDistance;
            if (Physics.Raycast(camPos, camFwd, out RaycastHit camHit, maxAimDistance, hitMask, QueryTriggerInteraction.Ignore))
                camHitDist = camHit.distance;

            float clampedDist = Mathf.Max(minConvergenceDistance, camHitDist);
            m_AimWorldPoint = camPos + camFwd * clampedDist;
            m_SightlineBlockedBySmoke = BranchTacticalSmoke.DoesSegmentCrossSmoke(camPos, m_AimWorldPoint);

            // Stage 2: Mirrored Slingshot Y-Fork Clearance Ray
            m_MuzzleWorldPos = ComputeSlingshotLaunchWorldPos();
            Vector3 forkToAim = m_AimWorldPoint - m_MuzzleWorldPos;
            float forkTargetDist = forkToAim.magnitude;
            if (forkTargetDist < 0.05f)
            {
                m_IsObstructed = false;
                return;
            }

            Vector3 launchDir = forkToAim / forkTargetDist;
            if (Physics.Raycast(m_MuzzleWorldPos, launchDir, out RaycastHit forkHit, forkTargetDist, hitMask, QueryTriggerInteraction.Ignore))
            {
                if (forkHit.distance < forkTargetDist - obstructionDeltaThreshold)
                {
                    m_IsObstructed = true;
                    m_ObstructionWorldPos = forkHit.point;
                    m_ObstructionScreenPos = cam != null ? cam.WorldToScreenPoint(forkHit.point) : Vector3.zero;
                    return;
                }
            }

            m_IsObstructed = false;
            m_ObstructionWorldPos = m_AimWorldPoint;
            m_ObstructionScreenPos = Vector3.zero;
        }

        /// <summary>
        /// Releases a smooth river pebble (bato) strictly from the slingshot Y-fork center toward the OTS reticle
        /// with zero gun muzzle flash, organic band-snap audio, pooled 3D stone flight, and shutter impact damage.
        /// </summary>
        public bool FireWeapon()
        {
            if (IsBuyPhaseFireLocked)
                return false;
            if (Time.time < m_NextFireTime)
                return false;
            if (heroController != null && (heroController.IsWeaponLowered || heroController.IsMeleeEquipped || heroController.IsHoldingSplitter))
                return false;

            EvaluateConvergence();

            float rate = Mathf.Max(0.5f, slingshotReleaseRate);
            m_NextFireTime = Time.time + (1f / rate);
            m_RecoilBloomPx = Mathf.Min(maxRecoilBloomPx, m_RecoilBloomPx + recoilBloomPerShotPx);
            m_SlingshotDraw01 = 0.08f; // Snap rubber band forward on release
            m_PebblesLaunchedCount++;

            DeadlockHeroController.EmitTacticalAudio(m_MuzzleWorldPos, slingshotSnapAudioRadius, "SlingshotSnap");

            Vector3 dir = (m_AimWorldPoint - m_MuzzleWorldPos).normalized;
            dir = ApplySlingshotSpread(dir);

            int hitMask = BuildWeaponRaycastMask();
            int hitCount = Physics.RaycastNonAlloc(m_MuzzleWorldPos, dir, m_PenHits, maxAimDistance, hitMask, QueryTriggerInteraction.Ignore);

            if (hitCount > 1)
                SortHitsByDistance(hitCount);

            float remainingDamage = baseDamage;
            Vector3 finalHitPos = m_MuzzleWorldPos + dir * maxAimDistance;
            bool penetratedAny = false;
            bool hitDestructible = false;

            for (int i = 0; i < hitCount; i++)
            {
                RaycastHit hit = m_PenHits[i];
                finalHitPos = hit.point;

                // Destructible Shutter: river pebble strikes shatter wood/rolap shutters cleanly!
                BranchDestructibleShutter shutter = hit.collider.GetComponentInParent<BranchDestructibleShutter>();
                if (shutter != null && !shutter.IsDestroyed)
                {
                    hitDestructible = true;
                    shutter.ApplyDamage(remainingDamage, hit.point);
                    remainingDamage *= shutter.intactPenetrationMultiplier;
                    penetratedAny = true;
                    if (remainingDamage < 4.0f)
                        break;
                    continue;
                }

                BranchPenetrationTier surfaceTier = ClassifySurfacePenetration(hit.collider);
                if (surfaceTier == BranchPenetrationTier.Tier1Indestructible)
                    break;

                if (surfaceTier == BranchPenetrationTier.Tier2MediumWallbang)
                {
                    if ((int)weaponPenetration < (int)BranchPenetrationTier.Tier2MediumWallbang)
                        break;
                    remainingDamage *= 0.50f;
                    penetratedAny = true;
                }
                else if (surfaceTier == BranchPenetrationTier.Tier3HighPenSoft)
                {
                    remainingDamage *= 0.72f;
                    penetratedAny = true;
                }

                if (remainingDamage < 4.0f)
                    break;
            }

            SpawnPooledPebbleVisual(m_MuzzleWorldPos, finalHitPos);
            OnPebbleLaunched?.Invoke(m_MuzzleWorldPos, finalHitPos);
            OnWeaponShot?.Invoke(m_MuzzleWorldPos, finalHitPos, penetratedAny, hitDestructible);
            return true;
        }

        private Vector3 ComputeSlingshotLaunchWorldPos()
        {
            float shoulderSign = cameraRig != null ? cameraRig.ShoulderSign : 1.0f;

            if (slingshotAttachment == null && heroController != null)
                slingshotAttachment = heroController.SlingshotAttachment;

            if (slingshotAttachment != null && slingshotAttachment.HasSlingshotEquipped)
            {
                Vector3 rawWorld = slingshotAttachment.GetWorldLaunchPosition(transform.position + Vector3.up * standingMuzzleHeight);
                Vector3 localPt = transform.InverseTransformPoint(rawWorld);
                localPt.x = Mathf.Abs(localPt.x) * shoulderSign;
                return transform.TransformPoint(localPt);
            }

            if (rightHandMuzzleAnchor != null)
            {
                Vector3 localHand = transform.InverseTransformPoint(rightHandMuzzleAnchor.position);
                localHand.x = Mathf.Abs(localHand.x) * shoulderSign;
                return transform.TransformPoint(localHand);
            }

            bool lowStance = heroController != null && (heroController.IsCrouching || heroController.IsSliding);
            float launchY = lowStance ? crouchMuzzleHeight : standingMuzzleHeight;
            return transform.position
                 + Vector3.up * launchY
                 + transform.right * (muzzleLateralOffset * shoulderSign)
                 + transform.forward * muzzleForwardOffset;
        }

        private Vector3 ApplySlingshotSpread(Vector3 baseDir)
        {
            float moveMult = heroController != null ? heroController.CurrentSpreadMultiplier : 1.0f;
            float spreadDeg = (moveMult <= 1.01f ? 0.06f : (moveMult - 1.0f) * 1.15f) + (m_RecoilBloomPx * 0.03f);
            if (cameraRig != null && cameraRig.IsAds)
                spreadDeg *= 0.62f;
            else if (cameraRig != null && cameraRig.IsShoulderAim)
                spreadDeg *= 0.80f;

            if (spreadDeg <= 0.04f)
                return baseDir;

            Vector2 jitter = UnityEngine.Random.insideUnitCircle * spreadDeg;
            Quaternion rot = Quaternion.Euler(jitter.y, jitter.x, 0f);
            return (rot * baseDir).normalized;
        }

        private void InitializePebblePool()
        {
            Shader sh = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (sh == null) sh = Shader.Find("Universal Render Pipeline/Unlit");
            if (sh != null)
            {
                m_PebbleMat = new Material(sh) { name = "Mat_Slingshot_RiverPebble_V6" };
                if (m_PebbleMat.HasProperty("_BaseColor"))
                    m_PebbleMat.SetColor("_BaseColor", new Color(0.56f, 0.58f, 0.62f, 1f));
                if (m_PebbleMat.HasProperty("_Smoothness"))
                    m_PebbleMat.SetFloat("_Smoothness", 0.35f);
            }

            for (int i = 0; i < PebblePoolSize; i++)
            {
                GameObject pebble = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                pebble.name = $"V6_RiverPebble_Pool_{i}";
                pebble.transform.localScale = new Vector3(0.036f, 0.028f, 0.036f);
                Collider col = pebble.GetComponent<Collider>();
                if (col != null)
                {
                    if (Application.isPlaying) Destroy(col);
                    else DestroyImmediate(col);
                }

                MeshRenderer mr = pebble.GetComponent<MeshRenderer>();
                if (mr != null)
                {
                    if (m_PebbleMat != null) mr.sharedMaterial = m_PebbleMat;
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.receiveShadows = false;
                }

                pebble.SetActive(false);
                m_PebblePool[i] = new ActivePebbleVisual
                {
                    Go = pebble,
                    Active = false
                };
            }
        }

        private void SpawnPooledPebbleVisual(Vector3 startPos, Vector3 endPos)
        {
            if (m_PebblePool.Length == 0)
                return;

            int idx = m_NextPoolIndex;
            m_NextPoolIndex = (m_NextPoolIndex + 1) % m_PebblePool.Length;

            ActivePebbleVisual slot = m_PebblePool[idx];
            if (slot.Go == null)
                return;

            float dist = Vector3.Distance(startPos, endPos);
            float dur = Mathf.Clamp(dist / Mathf.Max(20f, pebbleFlightSpeed), 0.025f, 0.45f);
            slot.StartPos = startPos;
            slot.EndPos = endPos;
            slot.Elapsed = 0f;
            slot.Duration = dur;
            slot.Active = true;
            slot.Go.transform.position = startPos;
            slot.Go.SetActive(true);
            m_PebblePool[idx] = slot;
        }

        private void UpdatePooledPebbleVisuals(float dt)
        {
            for (int i = 0; i < m_PebblePool.Length; i++)
            {
                ActivePebbleVisual slot = m_PebblePool[i];
                if (!slot.Active || slot.Go == null)
                    continue;

                slot.Elapsed += dt;
                float u = slot.Duration > 0.001f ? Mathf.Clamp01(slot.Elapsed / slot.Duration) : 1f;
                // Crisp slingshot stone trajectory with tiny graceful arc peak
                Vector3 pos = Vector3.Lerp(slot.StartPos, slot.EndPos, u);
                pos.y += Mathf.Sin(u * Mathf.PI) * Mathf.Min(0.14f, Vector3.Distance(slot.StartPos, slot.EndPos) * 0.006f);
                slot.Go.transform.position = pos;

                if (u >= 1f)
                {
                    slot.Active = false;
                    slot.Go.SetActive(false);
                }

                m_PebblePool[i] = slot;
            }
        }

        private static BranchPenetrationTier ClassifySurfacePenetration(Collider col)
        {
            if (col == null)
                return BranchPenetrationTier.Tier1Indestructible;

            string n = col.gameObject.name.ToLowerInvariant();
            if (n.Contains("sawali") || n.Contains("capiz") || n.Contains("glass") || n.Contains("plywood") || n.Contains("wood_soft"))
                return BranchPenetrationTier.Tier3HighPenSoft;
            if (n.Contains("cargo") || n.Contains("crate") || n.Contains("kiosk") || n.Contains("wing") || n.Contains("counter") ||
                n.Contains("press") || n.Contains("rolap") || n.Contains("opaque60pct") || n.Contains("wallbang"))
                return BranchPenetrationTier.Tier2MediumWallbang;

            return BranchPenetrationTier.Tier1Indestructible;
        }

        private void SortHitsByDistance(int count)
        {
            for (int i = 1; i < count; i++)
            {
                RaycastHit key = m_PenHits[i];
                int j = i - 1;
                while (j >= 0 && m_PenHits[j].distance > key.distance)
                {
                    m_PenHits[j + 1] = m_PenHits[j];
                    j--;
                }
                m_PenHits[j + 1] = key;
            }
        }

        private int BuildWeaponRaycastMask()
        {
            int mask = ~0;
            mask &= ~(1 << gameObject.layer);
            string[] ignored = { "Ignore Raycast", "UI", "SmallProps", "CameraCollision", "TacticalSmoke", "Decals", "Foliage", "PlayerClip" };
            for (int i = 0; i < ignored.Length; i++)
            {
                int idx = LayerMask.NameToLayer(ignored[i]);
                if (idx >= 0)
                    mask &= ~(1 << idx);
            }
            return mask;
        }

        private Camera GetMainCamera()
        {
            if (m_CachedMainCam == null)
                m_CachedMainCam = Camera.main;
            return m_CachedMainCam;
        }
    }
}
