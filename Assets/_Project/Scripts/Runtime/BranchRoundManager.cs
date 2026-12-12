using System;
using System.Collections.Generic;
using UnityEngine;

namespace Branch.Gameplay
{
    public enum BranchRoundPhase
    {
        BuyPhase = 0,
        Live = 1,
        SpikePlanted = 2,
        PostRound = 3
    }

    public enum BranchTeam
    {
        Attacker = 0,
        Defender = 1
    }

    /// <summary>
    /// V7 Youngstars (Breakers vs. Keepers) 5v5 Round Loop Manager w/ CODM-Style Buy-Phase Freeze:
    /// - Replaces physical Buy Barriers with a CODM-style pre-round Buy-Phase Freeze (0 physical barriers required!):
    ///     * IsBuyPhaseMovementLocked == true during BuyPhase -> freezes hero translation at spawn while keeping
    ///       360-deg camera look-around and Slingshot <-> Splitter held-object switching 100% unlocked!
    /// - Enforces Keepers (Defenders) spawns strictly in Defender Spawn North (Z = +29.5..+33.0), >= 12-18m
    ///   outside BOTH Bridge A and Bridge B plant zones (closer than Breakers at Z = -24.5..-27.0, NEVER inside a site!).
    /// - Coordinates the upright stabbed Dried Guava Splitter (SM_Weapon_Splitter_GuavaBranch_V7) visual in the
    ///   Bridge A / Bridge B Ancestral Seal on plant and removal on Keeper pull/reset.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchRoundManager : MonoBehaviour
    {
        public static BranchRoundManager Instance { get; private set; }

        public event Action<BranchRoundPhase, float> OnPhaseChanged;
        public event Action<int, int, int> OnScoreChanged;
        public event Action<BranchTeam, string> OnRoundEnded;

        // Canonical V7 Spawns: Keepers strictly North (Z = +30.5..+31.8, >= 17m from Bridge A & B centers), Breakers South (Z = -25.2..-26.2).
        public static readonly Vector3[] CanonicalKeeperSpawns =
        {
            new Vector3(-13.5f, 0.0f, 30.5f),
            new Vector3( -6.5f, 0.0f, 31.2f),
            new Vector3(  0.0f, 0.0f, 31.8f),
            new Vector3(  6.5f, 0.0f, 31.2f),
            new Vector3( 13.5f, 0.0f, 30.5f)
        };

        public static readonly Vector3[] CanonicalBreakerSpawns =
        {
            new Vector3( -7.5f, 0.0f, -25.2f),
            new Vector3( -3.8f, 0.0f, -25.8f),
            new Vector3(  0.0f, 0.0f, -26.2f),
            new Vector3(  3.8f, 0.0f, -25.8f),
            new Vector3(  7.5f, 0.0f, -25.2f)
        };

        private static readonly Vector3 FallbackBridgeACenter = new Vector3(-24.65f, 0.36f, 17.50f);
        private static readonly Vector3 FallbackBridgeBCenter = new Vector3( 24.30f, 0.36f, 15.60f);

        [Header("V7 Round Timers")]
        public float buyPhaseDuration = 30.0f;
        public float pistolBuyPhaseDuration = 45.0f;
        public bool usePistolTimerOnRoundOne = false;
        public float liveRoundDuration = 100.0f;
        public float spikePlantedDuration = 45.0f;
        public float postRoundDuration = 7.0f;
        public int roundsToWin = 13;

        [Header("V7 CODM Buy-Phase Freeze (Zero Physical Buy Barriers Required)")]
        [Tooltip("V7 default = false (CODM-style pre-round freeze replaces physical barrier walls; 0 barriers works cleanly!).")]
        public bool usePhysicalBuyBarriers = false;
        [Tooltip("Locks hero translation during BuyPhase while keeping 360-deg look & Slingshot/Splitter switching unlocked.")]
        public bool freezeMovementDuringBuyPhase = true;

        [Header("Optional Legacy Physical Buy Barriers (Empty = 0 Barriers in V7)")]
        public List<GameObject> attackerBuyBarriers = new List<GameObject>();
        public List<GameObject> defenderBuyBarriers = new List<GameObject>();

        [Header("Team Spawn Transforms (Breakers = Attacker, Keepers = Defender)")]
        public Transform[] attackerSpawns;
        public Transform[] defenderSpawns;

        [Header("Linked Systems")]
        public BranchSpikeController spikeController;
        public DeadlockHeroController localHero;
        public BranchWeaponConvergence localWeapon;
        public BranchTeam localPlayerTeam = BranchTeam.Attacker;

        private BranchRoundPhase m_CurrentPhase = BranchRoundPhase.BuyPhase;
        private float m_PhaseTimeRemaining;
        private int m_RoundNumber = 1;
        private int m_AttackerScore;
        private int m_DefenderScore;
        private int m_AttackerAlive = 5;
        private int m_DefenderAlive = 5;
        private BranchTeam m_LastWinner = BranchTeam.Attacker;
        private string m_LastWinReason = string.Empty;

        public BranchRoundPhase CurrentPhase => m_CurrentPhase;
        public float PhaseTimeRemaining => m_PhaseTimeRemaining;
        public int RoundNumber => m_RoundNumber;
        public int AttackerScore => m_AttackerScore;
        public int DefenderScore => m_DefenderScore;
        public int AttackerAliveCount => m_AttackerAlive;
        public int DefenderAliveCount => m_DefenderAlive;
        public bool IsBuyPhaseMovementLocked => freezeMovementDuringBuyPhase && m_CurrentPhase == BranchRoundPhase.BuyPhase;
        public static bool IsGlobalBuyPhaseMovementLocked => Instance != null && Instance.IsBuyPhaseMovementLocked;
        public bool AreBuyBarriersActive => m_CurrentPhase == BranchRoundPhase.BuyPhase;
        public int ActiveBuyBarrierCount => CountActiveBuyBarriers();
        public float DefenderSpawnDistanceToNearestSite => ComputeDefenderSpawnDistanceToNearestSite();
        public BranchTeam LastWinner => m_LastWinner;
        public string LastWinReason => m_LastWinReason;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            Instance = null;
        }

        private void Awake()
        {
            Instance = this;
            AutoDiscoverReferences();
            EnsureKeeperSpawnsOutsideBridgeSites();
            if (!usePhysicalBuyBarriers)
                DisableAllPhysicalBuyBarriers();

            if (spikeController != null)
                spikeController.OnSpikeStateChanged += HandleSplitterStateChanged;
        }

        private void Start()
        {
            EnsureKeeperSpawnsOutsideBridgeSites();
            StartRound(1, warpHeroToSpawn: false);
        }

        private void OnDestroy()
        {
            if (spikeController != null)
                spikeController.OnSpikeStateChanged -= HandleSplitterStateChanged;
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f)
                return;

            m_PhaseTimeRemaining = Mathf.Max(0f, m_PhaseTimeRemaining - dt);

            switch (m_CurrentPhase)
            {
                case BranchRoundPhase.BuyPhase:
                    if (m_PhaseTimeRemaining <= 0f)
                        EnterPhase(BranchRoundPhase.Live, liveRoundDuration);
                    break;

                case BranchRoundPhase.Live:
                    if (m_PhaseTimeRemaining <= 0f)
                        AwardRound(BranchTeam.Defender, "Bridge Sealed");
                    break;

                case BranchRoundPhase.SpikePlanted:
                    // BranchSpikeController drives exact rift-breach countdown; fallback guard here.
                    if (m_PhaseTimeRemaining <= 0f && (spikeController == null || spikeController.State != BranchSpikeState.Defused))
                        NotifySpikeDetonated();
                    break;

                case BranchRoundPhase.PostRound:
                    if (m_PhaseTimeRemaining <= 0f)
                        StartRound(m_RoundNumber + 1, warpHeroToSpawn: true);
                    break;
            }
        }

        public void StartRound(int roundNumber, bool warpHeroToSpawn = true)
        {
            m_RoundNumber = Mathf.Max(1, roundNumber);
            m_AttackerAlive = 5;
            m_DefenderAlive = 5;

            BranchDestructibleShutter.ResetAllShutters();
            BranchTacticalSmoke.ClearAllSmokes();

            if (spikeController != null)
                spikeController.ResetForNewRound();
            if (localWeapon != null)
                localWeapon.ResetAmmoForNewRound();

            SyncStabbedSplitterVisual(active: false, Vector3.zero);

            if (warpHeroToSpawn && localHero != null)
            {
                GetSpawnPose(localPlayerTeam, 0, out Vector3 spawnPos, out Quaternion spawnRot);
                localHero.TeleportTo(spawnPos, spawnRot);
            }

            if (localHero != null)
                localHero.SwitchHeldObject(BranchHeldObjectType.Slingshot);

            float buyDur = (m_RoundNumber == 1 && usePistolTimerOnRoundOne) ? pistolBuyPhaseDuration : buyPhaseDuration;
            EnterPhase(BranchRoundPhase.BuyPhase, buyDur);
        }

        /// <summary>
        /// Immediately ends Buy-Phase Freeze (and drops any optional physical barriers) and enters Live phase.
        /// </summary>
        public void SkipBuyPhaseNow()
        {
            if (m_CurrentPhase == BranchRoundPhase.BuyPhase)
                EnterPhase(BranchRoundPhase.Live, liveRoundDuration);
        }

        public void NotifySpikePlanted()
        {
            if (spikeController != null)
                SyncStabbedSplitterVisual(active: true, spikeController.PlantedPosition);

            if (localHero != null && localHero.HeldItem == BranchHeldObjectType.Splitter)
                localHero.SwitchHeldObject(BranchHeldObjectType.Slingshot);

            if (m_CurrentPhase != BranchRoundPhase.Live)
                return;
            EnterPhase(BranchRoundPhase.SpikePlanted, spikePlantedDuration);
        }

        public void NotifySpikeDefused()
        {
            SyncStabbedSplitterVisual(active: false, Vector3.zero);
            if (m_CurrentPhase == BranchRoundPhase.PostRound)
                return;
            AwardRound(BranchTeam.Defender, "Splitter Pulled");
        }

        public void NotifySpikeDetonated()
        {
            SyncStabbedSplitterVisual(active: false, Vector3.zero);
            if (m_CurrentPhase == BranchRoundPhase.PostRound)
                return;
            AwardRound(BranchTeam.Attacker, "Bridge Rift Opened");
        }

        public void SetAliveCounts(int attackersAlive, int defendersAlive)
        {
            m_AttackerAlive = Mathf.Clamp(attackersAlive, 0, 5);
            m_DefenderAlive = Mathf.Clamp(defendersAlive, 0, 5);
        }

        public void GetSpawnPose(BranchTeam team, int slot, out Vector3 position, out Quaternion rotation)
        {
            Transform tr = GetSpawnTransform(team, slot);
            if (tr != null)
            {
                position = tr.position;
                rotation = tr.rotation;
                return;
            }

            Vector3[] fallback = team == BranchTeam.Defender ? CanonicalKeeperSpawns : CanonicalBreakerSpawns;
            int idx = Mathf.Clamp(slot, 0, fallback.Length - 1);
            position = fallback[idx];
            rotation = team == BranchTeam.Defender ? Quaternion.Euler(0f, 180f, 0f) : Quaternion.identity;
        }

        /// <summary>
        /// Enforces the V7 rule that Keepers (Defenders) ALWAYS spawn strictly outside Bridge A & Bridge B
        /// in Defender Spawn North (Z = +29.5..+33.0, >= 12-18m from both plant centers).
        /// </summary>
        public void EnsureKeeperSpawnsOutsideBridgeSites()
        {
            if (defenderSpawns == null || defenderSpawns.Length == 0)
                return;

            for (int i = 0; i < defenderSpawns.Length; i++)
            {
                Transform tr = defenderSpawns[i];
                if (tr == null)
                    continue;

                Vector3 p = tr.position;
                bool insideSite = IsInsideAnyBridgeSite(p);
                bool tooFarSouth = p.z < 29.0f;
                if (insideSite || tooFarSouth)
                {
                    Vector3 safePos = CanonicalKeeperSpawns[i % CanonicalKeeperSpawns.Length];
                    tr.position = safePos;
                    tr.rotation = Quaternion.Euler(0f, 180f, 0f);
                }
            }
        }

        private void HandleSplitterStateChanged(BranchSpikeState newState, string siteId)
        {
            if (newState == BranchSpikeState.Planting)
            {
                if (localHero != null)
                    localHero.SwitchHeldObject(BranchHeldObjectType.Splitter);
            }
            else if (newState == BranchSpikeState.Planted && spikeController != null)
            {
                SyncStabbedSplitterVisual(active: true, spikeController.PlantedPosition);
                if (localHero != null && localHero.HeldItem == BranchHeldObjectType.Splitter)
                    localHero.SwitchHeldObject(BranchHeldObjectType.Slingshot);
            }
            else if (newState == BranchSpikeState.Defused || newState == BranchSpikeState.Detonated || newState == BranchSpikeState.Carried)
            {
                SyncStabbedSplitterVisual(active: false, Vector3.zero);
            }
        }

        private void SyncStabbedSplitterVisual(bool active, Vector3 worldPos)
        {
            BranchSlingshotAttachment att = localHero != null ? localHero.SlingshotAttachment : null;
            if (att == null)
                att = FindAnyObjectByType<BranchSlingshotAttachment>();

            Transform parent = spikeController != null ? spikeController.transform : transform;
            if (att != null)
                att.UpdateStabbedWorldSplitter(parent, worldPos, active);

            // Replace legacy red cylinder core on Diegetic_PlantedSpike with the stabbed Dried Guava Splitter
            // and tint the pulse ring cool icy-cyan (#4CE2FF) to match Bridge A / B Ancestral Seals!
            if (spikeController != null)
            {
                Transform legacyRoot = spikeController.transform.Find("Diegetic_PlantedSpike");
                if (legacyRoot != null)
                {
                    Transform legacyCore = legacyRoot.Find("SpikeCore");
                    if (legacyCore != null && legacyCore.gameObject.activeSelf)
                        legacyCore.gameObject.SetActive(false);

                    Transform pulseRing = legacyRoot.Find("SpikePulseRing");
                    if (pulseRing != null)
                    {
                        MeshRenderer mr = pulseRing.GetComponent<MeshRenderer>();
                        if (mr != null && mr.sharedMaterial != null && mr.sharedMaterial.HasProperty("_BaseColor"))
                            mr.sharedMaterial.SetColor("_BaseColor", new Color(0.30f, 0.89f, 1.00f, 0.78f));
                    }
                }
            }
        }

        private void AwardRound(BranchTeam winner, string reason)
        {
            if (winner == BranchTeam.Attacker)
                m_AttackerScore++;
            else
                m_DefenderScore++;

            m_LastWinner = winner;
            m_LastWinReason = reason;
            OnScoreChanged?.Invoke(m_AttackerScore, m_DefenderScore, m_RoundNumber);
            OnRoundEnded?.Invoke(winner, reason);

            EnterPhase(BranchRoundPhase.PostRound, postRoundDuration);
        }

        private void EnterPhase(BranchRoundPhase nextPhase, float duration)
        {
            m_CurrentPhase = nextPhase;
            m_PhaseTimeRemaining = Mathf.Max(0f, duration);
            SetBuyBarriersEnabled(usePhysicalBuyBarriers && nextPhase == BranchRoundPhase.BuyPhase);
            OnPhaseChanged?.Invoke(m_CurrentPhase, m_PhaseTimeRemaining);
        }

        private void SetBuyBarriersEnabled(bool enabledState)
        {
            SetBarrierListEnabled(attackerBuyBarriers, enabledState);
            SetBarrierListEnabled(defenderBuyBarriers, enabledState);
        }

        private void DisableAllPhysicalBuyBarriers()
        {
            SetBarrierListEnabled(attackerBuyBarriers, false);
            SetBarrierListEnabled(defenderBuyBarriers, false);

            GameObject barrierGo = GameObject.Find("BuyBarriers");
            if (barrierGo != null && barrierGo.activeSelf)
                barrierGo.SetActive(false);
        }

        private int CountActiveBuyBarriers()
        {
            int active = 0;
            if (attackerBuyBarriers != null)
            {
                for (int i = 0; i < attackerBuyBarriers.Count; i++)
                {
                    if (attackerBuyBarriers[i] != null && attackerBuyBarriers[i].activeInHierarchy)
                        active++;
                }
            }
            if (defenderBuyBarriers != null)
            {
                for (int i = 0; i < defenderBuyBarriers.Count; i++)
                {
                    if (defenderBuyBarriers[i] != null && defenderBuyBarriers[i].activeInHierarchy)
                        active++;
                }
            }
            return active;
        }

        private bool IsInsideAnyBridgeSite(Vector3 worldPos)
        {
            if (spikeController != null && spikeController.siteZones != null && spikeController.siteZones.Length > 0)
            {
                for (int i = 0; i < spikeController.siteZones.Length; i++)
                {
                    if (spikeController.siteZones[i].ContainsPoint(worldPos + Vector3.up * 0.5f))
                        return true;
                }
            }
            return false;
        }

        private float ComputeDefenderSpawnDistanceToNearestSite()
        {
            float minDist = float.MaxValue;
            bool checkedAny = false;

            if (defenderSpawns != null && defenderSpawns.Length > 0)
            {
                for (int i = 0; i < defenderSpawns.Length; i++)
                {
                    if (defenderSpawns[i] == null)
                        continue;
                    checkedAny = true;
                    minDist = Mathf.Min(minDist, ComputeMinPlanarDistanceToBridgeSites(defenderSpawns[i].position));
                }
            }

            if (!checkedAny)
            {
                for (int i = 0; i < CanonicalKeeperSpawns.Length; i++)
                    minDist = Mathf.Min(minDist, ComputeMinPlanarDistanceToBridgeSites(CanonicalKeeperSpawns[i]));
            }

            return minDist < float.MaxValue ? minDist : 0f;
        }

        private float ComputeMinPlanarDistanceToBridgeSites(Vector3 worldPos)
        {
            float best = float.MaxValue;
            if (spikeController != null && spikeController.siteZones != null && spikeController.siteZones.Length > 0)
            {
                for (int i = 0; i < spikeController.siteZones.Length; i++)
                {
                    Vector3 c = spikeController.siteZones[i].center;
                    float d = Vector2.Distance(new Vector2(worldPos.x, worldPos.z), new Vector2(c.x, c.z));
                    if (d < best)
                        best = d;
                }
                return best;
            }

            float dA = Vector2.Distance(new Vector2(worldPos.x, worldPos.z), new Vector2(FallbackBridgeACenter.x, FallbackBridgeACenter.z));
            float dB = Vector2.Distance(new Vector2(worldPos.x, worldPos.z), new Vector2(FallbackBridgeBCenter.x, FallbackBridgeBCenter.z));
            return Mathf.Min(dA, dB);
        }

        private static void SetBarrierListEnabled(List<GameObject> barriers, bool enabledState)
        {
            if (barriers == null)
                return;
            for (int i = 0; i < barriers.Count; i++)
            {
                if (barriers[i] != null)
                    barriers[i].SetActive(enabledState);
            }
        }

        private Transform GetSpawnTransform(BranchTeam team, int slot)
        {
            Transform[] arr = team == BranchTeam.Attacker ? attackerSpawns : defenderSpawns;
            if (arr == null || arr.Length == 0)
                return null;
            return arr[Mathf.Clamp(slot, 0, arr.Length - 1)];
        }

        private void AutoDiscoverReferences()
        {
            if (spikeController == null)
                spikeController = FindAnyObjectByType<BranchSpikeController>();
            if (localHero == null)
                localHero = FindAnyObjectByType<DeadlockHeroController>();
            if (localWeapon == null && localHero != null)
                localWeapon = localHero.GetComponent<BranchWeaponConvergence>();

            // V7: Only discover physical BuyBarriers when explicitly opted in (CODM Buy-Phase Freeze uses 0 barriers!).
            if (usePhysicalBuyBarriers && attackerBuyBarriers.Count == 0 && defenderBuyBarriers.Count == 0)
            {
                GameObject barrierGo = GameObject.Find("BuyBarriers");
                Transform barrierRoot = barrierGo != null ? barrierGo.transform : null;
                if (barrierRoot != null)
                {
                    for (int i = 0; i < barrierRoot.childCount; i++)
                    {
                        GameObject go = barrierRoot.GetChild(i).gameObject;
                        if (go.name.StartsWith("BuyBarrier_Green_", StringComparison.OrdinalIgnoreCase))
                            attackerBuyBarriers.Add(go);
                        else if (go.name.StartsWith("BuyBarrier_Red_", StringComparison.OrdinalIgnoreCase))
                            defenderBuyBarriers.Add(go);
                    }
                }
            }
        }
    }
}
