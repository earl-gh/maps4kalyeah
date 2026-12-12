using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Branch.Gameplay
{
    public enum BranchSpikeState
    {
        Carried = 0,
        Planting = 1,
        Planted = 2,
        Defusing = 3,
        Defused = 4,
        Detonated = 5
    }

    [Serializable]
    public struct BranchSiteZoneBounds
    {
        public string siteId;
        public string displayName;
        public Vector3 center;
        public Vector3 size;
        public Vector3 safePocketPos;
        public Vector3 defaultPocketPos;
        public Vector3 openPocketPos;

        public bool ContainsPoint(Vector3 worldPos)
        {
            Vector3 d = worldPos - center;
            Vector3 half = size * 0.5f;
            return Mathf.Abs(d.x) <= half.x
                && Mathf.Abs(d.y) <= half.y
                && Mathf.Abs(d.z) <= half.z;
        }
    }

    /// <summary>
    /// V2 Valorant Spike Plant & Defuse Controller (P0-7):
    /// - Site A (1896 Plaza) & Site B (LRT Carriedo) bounds with Safe/Default/Open pockets.
    /// - 4.0s Plant / 7.0s Defuse (3.5s persisted half-checkpoint!) / 45.0s Detonation (29.0m blast radius).
    /// - Emits 60.0m Spike plant/defuse tap audio cue + drives diegetic pulsing ground ring.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchSpikeController : MonoBehaviour
    {
        public static BranchSpikeController Instance { get; private set; }

        public event Action<BranchSpikeState, string> OnSpikeStateChanged;
        public event Action<Vector3, float, bool> OnSpikeTapAudio;
        public event Action<Vector3, float> OnSpikeDetonatedBlast;

        [Header("V2 Spike Metrics (Lock #6)")]
        public float plantDuration = 4.0f;
        public float defuseDuration = 7.0f;
        public float halfDefuseCheckpoint = 3.5f;
        public float detonateDuration = 45.0f;
        public float blastRadius = 29.0f;
        public float tapAudioRadius = 60.0f;
        public float defuseInteractRadius = 2.4f;

        [Header("Site A & Site B Plant Zones")]
        public BranchSiteZoneBounds[] siteZones =
        {
            new BranchSiteZoneBounds
            {
                siteId = "A",
                displayName = "A Site · 1896 Plaza",
                center = new Vector3(-24.65f, 2.11f, 17.50f),
                size = new Vector3(14.30f, 3.50f, 16.80f),
                safePocketPos = new Vector3(-26.9f, 0.36f, 16.6f),
                defaultPocketPos = new Vector3(-29.8f, 0.36f, 21.2f),
                openPocketPos = new Vector3(-24.6f, 0.36f, 13.0f)
            },
            new BranchSiteZoneBounds
            {
                siteId = "B",
                displayName = "B Site · LRT Carriedo",
                center = new Vector3(24.30f, 2.11f, 15.60f),
                size = new Vector3(12.70f, 3.50f, 14.30f),
                safePocketPos = new Vector3(23.8f, 0.36f, 14.0f),
                defaultPocketPos = new Vector3(22.1f, 0.36f, 20.6f),
                openPocketPos = new Vector3(28.0f, 0.36f, 14.6f)
            }
        };

        [Header("References")]
        public DeadlockHeroController heroController;
        public BranchRoundManager roundManager;

        private InputAction m_InteractAction;
        private BranchSpikeState m_State = BranchSpikeState.Carried;
        private float m_PlantProgress;
        private float m_DefuseProgress;
        private float m_SavedDefuseCheckpoint;
        private float m_DetonateTimeRemaining;
        private string m_PlantedSiteId = string.Empty;
        private Vector3 m_PlantedPosition;
        private bool m_ExternalInteractHeld;
        private bool m_WasHoldingAction;

        // Diegetic planted spike visual & pulse ring
        private GameObject m_SpikeVisualRoot;
        private Transform m_PulseRingTransform;
        private float m_PulsePhase;

        public BranchSpikeState State => m_State;
        public float DetonateTimeRemaining => m_DetonateTimeRemaining;
        public string PlantedSiteId => m_PlantedSiteId;
        public Vector3 PlantedPosition => m_PlantedPosition;
        public bool HalfDefuseCheckpointReached => m_SavedDefuseCheckpoint >= halfDefuseCheckpoint - 0.01f;

        public float ActionProgress01
        {
            get
            {
                if (m_State == BranchSpikeState.Planting)
                    return plantDuration > 0.01f ? Mathf.Clamp01(m_PlantProgress / plantDuration) : 1f;
                if (m_State == BranchSpikeState.Defusing)
                    return defuseDuration > 0.01f ? Mathf.Clamp01(m_DefuseProgress / defuseDuration) : 1f;
                return 0f;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            Instance = null;
        }

        private void Awake()
        {
            Instance = this;
            if (heroController == null)
                heroController = FindAnyObjectByType<DeadlockHeroController>();
            if (roundManager == null)
                roundManager = FindAnyObjectByType<BranchRoundManager>();

            EnsureDiegeticSpikeVisual();
            if (m_SpikeVisualRoot != null)
                m_SpikeVisualRoot.SetActive(false);
        }

        private void OnEnable()
        {
            InputActionAsset actions = InputSystem.actions;
            if (actions != null)
            {
                m_InteractAction = actions.FindAction("Player/Interact", false);
                if (m_InteractAction != null && !m_InteractAction.enabled)
                    m_InteractAction.Enable();
            }
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)
                return;

            if (m_State == BranchSpikeState.Planted || m_State == BranchSpikeState.Defusing)
            {
                m_DetonateTimeRemaining = Mathf.Max(0f, m_DetonateTimeRemaining - dt);
                UpdateDiegeticPulseRing(dt);

                if (m_DetonateTimeRemaining <= 0f)
                {
                    Detonate();
                    return;
                }
            }

            if (heroController == null)
                return;

            bool holdingInteract = IsInteractHeld();
            Vector3 heroPos = heroController.transform.position;

            // Phase gate: only allow plant/defuse once round is Live or SpikePlanted
            bool roundAllowsSpike = roundManager == null ||
                                    roundManager.CurrentPhase == BranchRoundPhase.Live ||
                                    roundManager.CurrentPhase == BranchRoundPhase.SpikePlanted;

            if (!roundAllowsSpike)
            {
                ReleaseActiveChannel();
                return;
            }

            if (m_State == BranchSpikeState.Carried || m_State == BranchSpikeState.Planting)
            {
                if (holdingInteract && CanPlant(heroPos, out string siteId))
                {
                    if (!m_WasHoldingAction)
                    {
                        m_State = BranchSpikeState.Planting;
                        heroController.SetMovementLocked(true, isPlantOrDefuse: true);
                        EmitTapAudio(heroPos, isDefuseTap: false);
                        OnSpikeStateChanged?.Invoke(m_State, siteId);
                    }

                    m_WasHoldingAction = true;
                    m_PlantProgress += dt;
                    if (m_PlantProgress >= plantDuration)
                        CompletePlant(heroPos, siteId);
                }
                else if (m_State == BranchSpikeState.Planting)
                {
                    m_PlantProgress = 0f;
                    m_State = BranchSpikeState.Carried;
                    m_WasHoldingAction = false;
                    heroController.SetMovementLocked(false, false);
                    OnSpikeStateChanged?.Invoke(m_State, string.Empty);
                }
            }
            else if (m_State == BranchSpikeState.Planted || m_State == BranchSpikeState.Defusing)
            {
                if (holdingInteract && CanDefuse(heroPos))
                {
                    if (!m_WasHoldingAction)
                    {
                        m_State = BranchSpikeState.Defusing;
                        m_DefuseProgress = m_SavedDefuseCheckpoint;
                        heroController.SetMovementLocked(true, isPlantOrDefuse: true);
                        EmitTapAudio(m_PlantedPosition, isDefuseTap: true);
                        OnSpikeStateChanged?.Invoke(m_State, m_PlantedSiteId);
                    }

                    m_WasHoldingAction = true;
                    m_DefuseProgress += dt;
                    if (m_DefuseProgress >= halfDefuseCheckpoint)
                        m_SavedDefuseCheckpoint = halfDefuseCheckpoint;

                    if (m_DefuseProgress >= defuseDuration)
                        CompleteDefuse();
                }
                else if (m_State == BranchSpikeState.Defusing)
                {
                    m_DefuseProgress = m_SavedDefuseCheckpoint;
                    m_State = BranchSpikeState.Planted;
                    m_WasHoldingAction = false;
                    heroController.SetMovementLocked(false, false);
                    OnSpikeStateChanged?.Invoke(m_State, m_PlantedSiteId);
                }
            }
        }

        public void SetInteractHeld(bool held)
        {
            m_ExternalInteractHeld = held;
        }

        public bool IsHeroInPlantZone(Vector3 worldPos, out string siteId)
        {
            if (siteZones != null)
            {
                for (int i = 0; i < siteZones.Length; i++)
                {
                    if (siteZones[i].ContainsPoint(worldPos + Vector3.up * 0.5f))
                    {
                        siteId = siteZones[i].siteId;
                        return true;
                    }
                }
            }

            siteId = string.Empty;
            return false;
        }

        public bool CanPlant(Vector3 worldPos, out string siteId)
        {
            if (m_State != BranchSpikeState.Carried && m_State != BranchSpikeState.Planting)
            {
                siteId = string.Empty;
                return false;
            }
            if (heroController != null && !heroController.IsGrounded)
            {
                siteId = string.Empty;
                return false;
            }
            return IsHeroInPlantZone(worldPos, out siteId);
        }

        public bool CanDefuse(Vector3 worldPos)
        {
            if (m_State != BranchSpikeState.Planted && m_State != BranchSpikeState.Defusing)
                return false;

            // Prevent floor-through defuse exploit from B Underpass (-1.80m is only 2.16m below +0.36m B Site!)
            if (Mathf.Abs(worldPos.y - m_PlantedPosition.y) > 1.25f)
                return false;

            Vector2 planarDelta = new Vector2(worldPos.x - m_PlantedPosition.x, worldPos.z - m_PlantedPosition.z);
            if (planarDelta.magnitude > defuseInteractRadius)
                return false;

            // Require unobstructed line-of-sight from hero chest/eye to planted Spike core
            Vector3 probeFrom = worldPos + Vector3.up * 0.75f;
            Vector3 probeTo = m_PlantedPosition + Vector3.up * 0.25f;
            int solidMask = 1 << 0; // Default world geometry
            if (Physics.Linecast(probeFrom, probeTo, solidMask, QueryTriggerInteraction.Ignore))
                return false;

            return true;
        }

        /// <summary>
        /// Contextual HUD prompt string for BranchMobileHudOverlay (empty when no Spike action available).
        /// </summary>
        public string GetContextualPrompt(Vector3 heroPos)
        {
            if (m_State == BranchSpikeState.Planting)
                return $"PLANTING SPIKE... {(ActionProgress01 * 100f):0}%";
            if (m_State == BranchSpikeState.Defusing)
                return $"DEFUSING SPIKE... {(ActionProgress01 * 100f):0}%";
            if (CanPlant(heroPos, out string site))
                return $"[HOLD] PLANT SPIKE ({site} SITE)";
            if (CanDefuse(heroPos))
                return HalfDefuseCheckpointReached ? "[HOLD] DEFUSE SPIKE (HALF)" : "[HOLD] DEFUSE SPIKE";
            return string.Empty;
        }

        public void ResetForNewRound()
        {
            ReleaseActiveChannel();
            m_State = BranchSpikeState.Carried;
            m_PlantProgress = 0f;
            m_DefuseProgress = 0f;
            m_SavedDefuseCheckpoint = 0f;
            m_DetonateTimeRemaining = detonateDuration;
            m_PlantedSiteId = string.Empty;
            if (m_SpikeVisualRoot != null)
                m_SpikeVisualRoot.SetActive(false);
            OnSpikeStateChanged?.Invoke(m_State, string.Empty);
        }

        private void CompletePlant(Vector3 heroPos, string siteId)
        {
            m_State = BranchSpikeState.Planted;
            m_PlantProgress = plantDuration;
            m_SavedDefuseCheckpoint = 0f;
            m_DetonateTimeRemaining = detonateDuration;
            m_PlantedSiteId = siteId;
            m_PlantedPosition = heroPos;
            m_WasHoldingAction = false;

            if (heroController != null)
                heroController.SetMovementLocked(false, false);

            EnsureDiegeticSpikeVisual();
            if (m_SpikeVisualRoot != null)
            {
                m_SpikeVisualRoot.transform.position = m_PlantedPosition;
                m_SpikeVisualRoot.SetActive(true);
            }

            EmitTapAudio(m_PlantedPosition, isDefuseTap: false);
            OnSpikeStateChanged?.Invoke(m_State, m_PlantedSiteId);
            if (roundManager != null)
                roundManager.NotifySpikePlanted();
        }

        private void CompleteDefuse()
        {
            m_State = BranchSpikeState.Defused;
            m_DefuseProgress = defuseDuration;
            m_WasHoldingAction = false;

            if (heroController != null)
                heroController.SetMovementLocked(false, false);
            if (m_SpikeVisualRoot != null)
                m_SpikeVisualRoot.SetActive(false);

            OnSpikeStateChanged?.Invoke(m_State, m_PlantedSiteId);
            if (roundManager != null)
                roundManager.NotifySpikeDefused();
        }

        private void Detonate()
        {
            m_State = BranchSpikeState.Detonated;
            m_DetonateTimeRemaining = 0f;
            m_WasHoldingAction = false;

            if (heroController != null)
                heroController.SetMovementLocked(false, false);
            if (m_SpikeVisualRoot != null)
                m_SpikeVisualRoot.SetActive(false);

            OnSpikeDetonatedBlast?.Invoke(m_PlantedPosition, blastRadius);
            DeadlockHeroController.EmitTacticalAudio(m_PlantedPosition, 90.0f, "SpikeBlast");
            OnSpikeStateChanged?.Invoke(m_State, m_PlantedSiteId);
            if (roundManager != null)
                roundManager.NotifySpikeDetonated();
        }

        private void ReleaseActiveChannel()
        {
            if (m_WasHoldingAction && heroController != null)
                heroController.SetMovementLocked(false, false);
            m_WasHoldingAction = false;
        }

        private void EmitTapAudio(Vector3 pos, bool isDefuseTap)
        {
            OnSpikeTapAudio?.Invoke(pos, tapAudioRadius, isDefuseTap);
            DeadlockHeroController.EmitTacticalAudio(pos, tapAudioRadius, isDefuseTap ? "SpikeDefuseTap" : "SpikePlantTap");
        }

        private bool IsInteractHeld()
        {
            if (m_ExternalInteractHeld)
                return true;
            Keyboard kb = Keyboard.current;
            if (kb != null && kb.digit4Key.isPressed)
                return true;
            return m_InteractAction != null && m_InteractAction.IsPressed();
        }

        private void EnsureDiegeticSpikeVisual()
        {
            if (m_SpikeVisualRoot != null)
                return;

            m_SpikeVisualRoot = new GameObject("Diegetic_PlantedSpike");
            m_SpikeVisualRoot.transform.SetParent(transform, false);

            GameObject core = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            core.name = "SpikeCore";
            core.transform.SetParent(m_SpikeVisualRoot.transform, false);
            core.transform.localPosition = new Vector3(0f, 0.25f, 0f);
            core.transform.localScale = new Vector3(0.24f, 0.25f, 0.24f);
            Collider c1 = core.GetComponent<Collider>();
            if (c1 != null) Destroy(c1);

            GameObject ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "SpikePulseRing";
            ring.transform.SetParent(m_SpikeVisualRoot.transform, false);
            ring.transform.localPosition = new Vector3(0f, 0.03f, 0f);
            ring.transform.localScale = new Vector3(1.2f, 0.015f, 1.2f);
            Collider c2 = ring.GetComponent<Collider>();
            if (c2 != null) Destroy(c2);

            Shader unlit = Shader.Find("Universal Render Pipeline/Unlit");
            if (unlit != null)
            {
                var coreMat = new Material(unlit);
                if (coreMat.HasProperty("_BaseColor"))
                    coreMat.SetColor("_BaseColor", new Color(0.95f, 0.24f, 0.22f, 1f));
                core.GetComponent<MeshRenderer>().sharedMaterial = coreMat;

                var ringMat = new Material(unlit);
                if (ringMat.HasProperty("_BaseColor"))
                    ringMat.SetColor("_BaseColor", new Color(1.0f, 0.45f, 0.18f, 0.85f));
                ring.GetComponent<MeshRenderer>().sharedMaterial = ringMat;
            }

            m_PulseRingTransform = ring.transform;
        }

        private void UpdateDiegeticPulseRing(float dt)
        {
            if (m_PulseRingTransform == null)
                return;

            float pulseHz = m_DetonateTimeRemaining <= 5f ? 5.5f
                          : (m_DetonateTimeRemaining <= 10f ? 3.0f : 1.2f);
            m_PulsePhase += dt * pulseHz * Mathf.PI * 2f;
            float s = Mathf.Lerp(1.0f, 2.4f, 0.5f + 0.5f * Mathf.Sin(m_PulsePhase));
            m_PulseRingTransform.localScale = new Vector3(s, 0.015f, s);
        }
    }
}
