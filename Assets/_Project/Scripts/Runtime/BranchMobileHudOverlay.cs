using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;
#if UNITY_EDITOR
using UnityEditor;
#endif

namespace Branch.Gameplay
{
    /// <summary>
    /// V6 VALORANT-Mobile × CODM 20:9 Tactical HUD Overlay (1920x864 Reference Canvas):
    /// - Strict 4-Pass Un-Interleaved uGUI Batch Architecture (<= 5 total HUD SetPass!):
    ///     Pass 1: Layer_RadarMasked      (zero-stencil circular 2D minimap -> 1 SetPass)
    ///     Pass 2: Layer_AtlasGraphics    (ALL frosted buttons, scoreboard, portraits, vitals glass, 3 skills -> 1 SetPass)
    ///     Pass 3: Layer_V6CustomIcons    (ONE SDF-antialiased 512x256 V6 icon sheet: Guava Slingshot, Fire, Crouch/Slide, Jump -> 1 SetPass)
    ///     Pass 4: Layer_AllHudText       (ALL 2x-supersampled Inter-SemiBold.ttf labels -> 1 SetPass)
    /// - V6 Strict Requirements:
    ///     1. EXACTLY 3 SKILL BUTTONS ONLY: Skill 1 (Q), Skill 2 (E), Ultimate (X golden orb w/ 5 charge pips) — 4th skill DELETED!
    ///     2. ZERO GUNS / ZERO RIFLE SILHOUETTE / ZERO 25/75 MAGAZINE / ZERO RELOAD / ZERO CLIMB BUTTON!
    ///     3. Bottom weapon pill displays crisp VALORANT-styled Guava Slingshot (Tirador) icon + river-pebble (Bato) pouch readout.
    ///     4. Ergonomic right-thumb movement cluster: Fire (Slingshot Pull/Release), ADS/Focus, Shoulder-Swap,
    ///        Jump (shows JUMP / SLIDE JUMP), and Crouch/Slide (dynamically swaps SLIDE icon+label while sprinting & CROUCH while walking!).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchMobileHudOverlay : MonoBehaviour
    {
        public const string DefaultAtlasAssetPath = "Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png";
        public const string DefaultMinimapAssetPath = "Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png";
        public const string DefaultFontAssetPath = "Assets/_Project/UI/Fonts/Inter-SemiBold.ttf";
        public const int ExactSkillSlotCount = 3;

        private const float RefWidth = 1920f;
        private const float RefHeight = 864f;
        private const float MinSafeLeftRightPx = 56f;
        private const float MinSafeTopPx = 20f;
        private const float MinSafeBottomPx = 28f;
        private const float MinimapDisplaySizePx = 210f;

        // Tactical Palette (VALORANT Mobile Glassmorphic × Manila Golden Dusk)
        private static readonly Color ColIvory = new Color(0.96f, 0.97f, 0.99f, 1.00f);
        private static readonly Color ColSubtleText = new Color(0.76f, 0.82f, 0.89f, 0.92f);
        private static readonly Color ColTeal = new Color(0.22f, 0.84f, 0.98f, 1.00f);
        private static readonly Color ColTealSoft = new Color(0.56f, 0.93f, 1.00f, 1.00f);
        private static readonly Color ColCoral = new Color(0.96f, 0.34f, 0.39f, 1.00f);
        private static readonly Color ColAmberGold = new Color(0.99f, 0.82f, 0.42f, 1.00f);
        private static readonly Color ColGlassNormal = new Color(1.00f, 1.00f, 1.00f, 0.98f);
        private static readonly Color ColGlassActive = new Color(0.62f, 0.95f, 1.00f, 1.00f);
        private static readonly Color ColGlassPressed = new Color(1.00f, 0.90f, 0.68f, 1.00f);
        private static readonly Color ColSmokeBlind = new Color(0.09f, 0.12f, 0.17f, 1.00f);
        private static readonly Color ColFlashBlind = new Color(1.00f, 0.99f, 0.95f, 1.00f);

        private static readonly string[] HeroBadgeNames =
        {
            "Badge_Hero_0",
            "Badge_Hero_1",
            "Badge_Hero_2",
            "Badge_Hero_3",
            "Badge_Hero_4"
        };

        private struct SpriteSliceSpec
        {
            public string Name;
            public int X, Y, W, H;
            public Vector4 Border;

            public SpriteSliceSpec(string name, int x, int y, int w, int h, float bl = 0f, float bb = 0f, float br = 0f, float bt = 0f)
            {
                Name = name;
                X = x;
                Y = y;
                W = w;
                H = h;
                Border = new Vector4(bl, bb, br, bt);
            }
        }

        // Exact 1:1 Unity bottom-left pixel rects matching T_UI_BRANCH_MobileHUD_Atlas.png (gun/rifle/reload slices retired in V6!).
        private static readonly SpriteSliceSpec[] AtlasSlices =
        {
            new SpriteSliceSpec("Thumbstick_Base",      8,   776, 240, 240),
            new SpriteSliceSpec("Radar_Mask_Circle",    264, 776, 240, 240),
            new SpriteSliceSpec("Radar_Frame_Bezel",    520, 776, 240, 240),
            new SpriteSliceSpec("Btn_Fire_Glass",       776, 856, 160, 160),
            new SpriteSliceSpec("Thumbstick_Knob",      944, 944,  72,  72),

            new SpriteSliceSpec("Btn_Circle_Glass",     8,   632, 128, 128),
            new SpriteSliceSpec("Btn_Ult_Glass",        144, 632, 128, 128),
            new SpriteSliceSpec("Radial_Fill_Ring",     280, 632, 128, 128),
            new SpriteSliceSpec("Minimap_Footstep_Ring",416, 632, 128, 128),
            new SpriteSliceSpec("Minimap_ViewCone",     552, 632, 128, 128),
            new SpriteSliceSpec("Btn_Pill_Glass",       688, 664, 160,  96, 48f,  0f, 48f,  0f),
            new SpriteSliceSpec("Panel_Chamfer_Glass",  856, 664, 160,  96, 22f, 22f, 22f, 22f),
            new SpriteSliceSpec("Bar_Fill_Clean",       688, 624, 160,  32,  8f,  0f,  8f,  0f),
            new SpriteSliceSpec("Minimap_PlayerArrow",  856, 592,  64,  64),
            new SpriteSliceSpec("Minimap_SpikeIcon",    928, 592,  64,  64),

            new SpriteSliceSpec("Scoreboard_Plate",     8,   488, 640,  96),
            new SpriteSliceSpec("Portrait_Slot_Alive",  656, 512,  64,  72, 10f, 10f, 10f, 10f),
            new SpriteSliceSpec("Portrait_Slot_Dead",   728, 512,  64,  72, 10f, 10f, 10f, 10f),
            new SpriteSliceSpec("Icon_Agent_Bust",      800, 520,  64,  64),
            new SpriteSliceSpec("Icon_Shield_Armor",    872, 520,  64,  64),
            new SpriteSliceSpec("Icon_Heart_HP",        944, 520,  64,  64),

            new SpriteSliceSpec("Icon_ADS_Scope",       112, 376,  96,  96),
            new SpriteSliceSpec("Icon_Shoulder_Swap",   216, 392, 112,  80),
            new SpriteSliceSpec("Icon_Spike_Plant",     752, 376,  96,  96),

            new SpriteSliceSpec("Icon_Ability_1_Smoke", 8,   264,  96,  96),
            new SpriteSliceSpec("Icon_Ability_2_Flash", 112, 264,  96,  96),
            new SpriteSliceSpec("Icon_Ability_X_Ult",   320, 264,  96,  96),
            new SpriteSliceSpec("Icon_SilentWalk",      424, 296,  64,  64),
            new SpriteSliceSpec("Icon_BuyShop",         496, 296,  64,  64),
            new SpriteSliceSpec("Crosshair_Tick_H",     568, 336,  48,  24),
            new SpriteSliceSpec("Crosshair_Tick_V",     624, 312,  24,  48),
            new SpriteSliceSpec("Crosshair_CenterDot",  656, 336,  24,  24),
            new SpriteSliceSpec("Marker_RedX_Obstruct", 696, 264,  96,  96),
            new SpriteSliceSpec("Pip_Charge_Diamond",   800, 328,  32,  32),
            new SpriteSliceSpec("Pip_Shoulder_LR",      840, 312,  48,  48),
            new SpriteSliceSpec("Icon_Shutter_Break",   896, 264,  96,  96),

            new SpriteSliceSpec("Screen_Vignette_Mask", 12,   20, 224, 224),
            new SpriteSliceSpec("Gradient_Bottom_Bar",  256, 152, 256,  96, 24f,  0f, 24f,  0f),
            new SpriteSliceSpec("Icon_Sound_Silent",    256,  72,  64,  64),
            new SpriteSliceSpec("Icon_Sound_Loud",      328,  72,  64,  64),
            new SpriteSliceSpec("Icon_AutoRun",         400,  72,  64,  64),
            new SpriteSliceSpec("Banner_Alert_Plate",   528, 160, 480,  88, 48f,  0f, 48f,  0f),
            new SpriteSliceSpec("Icon_Team_Attacker",   528,  80,  64,  64),
            new SpriteSliceSpec("Icon_Team_Defender",   600,  80,  64,  64),
            new SpriteSliceSpec("Solid_Soft_White",     680, 104,  32,  32,  8f,  8f,  8f,  8f),
            new SpriteSliceSpec("Badge_Hero_0",         728,  88,  56,  56),
            new SpriteSliceSpec("Badge_Hero_1",         792,  88,  56,  56),
            new SpriteSliceSpec("Badge_Hero_2",         856,  88,  56,  56),
            new SpriteSliceSpec("Badge_Hero_3",         920,  88,  56,  56),
            new SpriteSliceSpec("Badge_Hero_4",         728,  16,  56,  56)
        };

        [Header("V6 Visual Assets (Single Atlas + 2D Minimap)")]
        public Texture2D hudAtlasTexture;
        public Texture minimapTexture;
        public Font hudFont;
        [Tooltip("Half-span in meters of T_BRANCH_V2_Minimap_2D.png (locked 1:1 to 48.0m -> 96m span).")]
        public float minimapWorldHalfExtent = 48.0f;

        [Header("Gameplay System References (Auto-Discovered)")]
        public DeadlockHeroController heroController;
        public DeadlockCameraRig cameraRig;
        public BranchWeaponConvergence weaponConvergence;
        public BranchRoundManager roundManager;
        public BranchSpikeController spikeController;
        public BranchTouchInputRouter touchInputRouter;

        [Header("HUD State & Ergonomics")]
        public string currentZoneName = string.Empty;
        public bool startVisible = true;
        public bool showUpperLeftClawFire = true;
        [Range(0.25f, 1.0f)]
        public float leftShoulderAdsRightArcAlpha = 0.42f;
        public float thumbstickMaxRadius = 82f;

        [Header("Player Vitals Display (Hooked for Combat Damage Systems)")]
        [Range(0, 100)] public int displayHealth = 100;
        [Range(0, 50)]  public int displayArmor = 50;

        // Cached runtime sprites sliced from single 1024^2 atlas + single 512x256 V6 custom SDF icon sheet
        private readonly Dictionary<string, Sprite> m_Sprites = new Dictionary<string, Sprite>(64);
        private readonly Dictionary<string, Sprite> m_V6Sprites = new Dictionary<string, Sprite>(8);
        private readonly List<Sprite> m_CreatedSprites = new List<Sprite>(72);
        private Texture2D m_FallbackTex;
        private Texture2D m_V6IconsTex;

        // Root & Safe Area
        public Canvas hudCanvas;
        private RectTransform m_CanvasRect;
        private RectTransform m_SafeAreaRect;
        private Rect m_LastSafeArea;
        private Vector2Int m_LastScreenSize;

        // Full-Screen Tactical Blind Overlays (Smoke & Flash)
        private Image m_SmokeVignetteImg;
        private Image m_SmokeCoreImg;
        private Image m_FlashBlindImg;

        // Top-Left Tactical Radar & Callout
        public RawImage minimapImage;
        private RectTransform m_PlayerArrowRt;
        private RectTransform m_PlayerConeRt;
        private RectTransform m_FootstepRingRt;
        private Image m_FootstepRingImg;
        private RectTransform m_MinimapSpikeRt;
        private Image m_MinimapSpikeImg;
        private GameObject m_ZoneCalloutPillGo;
        private Text m_ZoneCalloutText;
        private Image m_ZoneAudioBadgeImg;

        // Top-Center 5v5 Scoreboard & Urgent Alert Banner
        private Text m_AtkScoreText;
        private Text m_DefScoreText;
        private Text m_TimerText;
        private Text m_PhaseMiniText;
        private readonly Image[] m_AtkPortraitFrames = new Image[5];
        private readonly Image[] m_AtkPortraitBusts = new Image[5];
        private readonly Image[] m_DefPortraitFrames = new Image[5];
        private readonly Image[] m_DefPortraitBusts = new Image[5];
        private GameObject m_PhaseBannerGo;
        private Text m_PhaseBannerText;
        private Image m_PhaseBannerIcon;

        // Bottom-Left Floating Concentric Thumbstick & Non-Bubbling Sibling Walk/AutoRun Pill
        private RectTransform m_ThumbTouchZone;
        private RectTransform m_ThumbBaseRt;
        private RectTransform m_ThumbKnobRt;
        private Image m_ThumbKnobImg;
        private Image m_WalkLockBadgeBg;
        private Image m_WalkLockIconImg;
        private Text m_WalkLockLabel;
        private Vector2 m_ThumbRestPos;
        private bool m_ThumbActive;
        private bool m_WalkLocked;
        private bool m_AutoRunLocked;
        private int m_ThumbPointerId = int.MinValue;

        // Bottom-Right Tactical Combat Arc + Exact 3-Skill Radial Arc (ZERO Reload / ZERO Climb / ZERO 4th Skill!)
        private CanvasGroup m_RightArcCanvasGroup;
        private CanvasGroup m_RightArcV6IconGroup;
        private CanvasGroup m_RightArcTextGroup;
        private Image m_FireBtnBg;
        private RectTransform m_FireBtnRt;
        private RectTransform m_FireIconRt;
        private Image m_ClawFireBtnBg;
        private RectTransform m_ClawFireIconRt;
        private Image m_AdsBtnBg;
        private Image m_SwapBtnBg;
        private Image m_SwapLeftPip;
        private Image m_SwapRightPip;
        private Text m_SwapLeftLabel;
        private Text m_SwapRightLabel;
        private Image m_JumpBtnBg;
        private Image m_JumpIconImg;
        private Text m_JumpLabel;
        private Image m_CrouchSlideBtnBg;
        private Image m_CrouchSlideIconImg;
        private Text m_CrouchSlideLabel;
        private Image m_SplitterBtnBg;
        private Image m_SplitterIconImg;
        private Text m_SplitterLabel;
        private bool m_IsSlideButtonMode;

        // EXACTLY 3 Skills (0 = Skill 1 [Q], 1 = Skill 2 [E], 2 = Ultimate [X]) — 4th skill COMPLETELY DELETED!
        private readonly Image[] m_SkillRadialFills = new Image[ExactSkillSlotCount];
        private readonly Image[] m_SkillFrameBgs = new Image[ExactSkillSlotCount];
        private readonly Image[] m_SkillIcons = new Image[ExactSkillSlotCount];
        private readonly Text[] m_SkillCooldownTexts = new Text[ExactSkillSlotCount];
        private readonly float[] m_LocalSkillCooldownTimers = new float[ExactSkillSlotCount];
        private readonly float[] m_LocalSkillCooldownMax = { 16f, 12f, 45f };

        // Bottom-Center-Right Backed Frosted Vitals & Guava Slingshot (Tirador) Pill
        private Text m_HpText;
        private Text m_ArmorText;
        private Image m_HpBarFill;
        private Image m_ArmorBarFill;
        private Image m_DrawTensionBarFill;
        private Image m_WeaponSilhouetteImg;
        private Image m_PebblePouchBadgeImg;
        private Text m_WeaponNameText;
        private Text m_PouchReadoutText;

        // Center Crosshair, Red-X Obstruction & Contextual Prompt Pill
        private CanvasGroup m_CrosshairGroup;
        private RectTransform m_CrossTickTop;
        private RectTransform m_CrossTickBot;
        private RectTransform m_CrossTickLeft;
        private RectTransform m_CrossTickRight;
        private RectTransform m_RedXMarkerRt;
        private Image m_RedXMarkerImg;

        private GameObject m_ContextPillGo;
        private Image m_ContextIconImg;
        private Text m_ContextPromptText;
        private Image m_ContextProgressFill;
        private bool m_ContextIsSpikeAction;

        // State & Zero-GC Formatters
        private readonly StringBuilder m_Sb = new StringBuilder(64);
        private bool m_IsVisible = true;
        private int m_LastTimerSeconds = -1;
        private BranchRoundPhase m_LastRoundPhase = (BranchRoundPhase)(-1);
        private int m_LastAtkScore = -1;
        private int m_LastDefScore = -1;
        private int m_LastAtkAlive = -1;
        private int m_LastDefAlive = -1;
        private bool m_LastMeleeEquipped;
        private bool m_LastDrawingSlingshot;
        private BranchHeldObjectType m_LastHeldItem = BranchHeldObjectType.Slingshot;
        private float m_SmoothedSpreadPx = 6f;
        private float m_SmoothedRightAlpha = 1f;
        private Vector3 m_LastBridgeZoneHeroPos;
        private bool m_HasSyncedBridgeZoneFromHero;

        // Public Runtime & Automated Play Mode QA Properties (V6 + V7 Lore & CODM Buy-Phase Freeze + V8 Bridge-Only Callout)
        public bool IsVisible => m_IsVisible;
        public bool IsWalkLocked => m_WalkLocked;
        public bool IsAutoRunLocked => m_AutoRunLocked;
        public int ActiveSkillCount => CountActiveSkillButtons();
        public bool HasGunEquipped => heroController != null && heroController.HasGunEquipped;
        public bool HasSlingshotEquipped => heroController != null ? heroController.HasSlingshotEquipped : true;
        public bool HasSplitterEquipped => heroController != null && heroController.HasSplitterEquipped;
        public bool ClimbingEnabled => heroController != null && heroController.ClimbingEnabled;
        public bool HasGunIconOnHud => false;
        public bool HasSlingshotIconOnHud => m_WeaponSilhouetteImg != null && m_WeaponSilhouetteImg.gameObject.activeInHierarchy;
        public bool HasSplitterButtonOnHud => m_SplitterBtnBg != null && m_SplitterBtnBg.gameObject.activeInHierarchy;
        public bool HasReloadButtonOnHud => false;
        public bool HasClimbButtonOnHud => false;
        public bool IsZoneCalloutPillVisible =>
            (m_ZoneCalloutPillGo != null && m_ZoneCalloutPillGo.activeInHierarchy) ||
            (m_ZoneCalloutText != null && m_ZoneCalloutText.gameObject.activeInHierarchy);
        public string ActiveZoneCalloutText =>
            (m_ZoneCalloutText != null && m_ZoneCalloutText.gameObject.activeInHierarchy) ? m_ZoneCalloutText.text : string.Empty;
        public bool HasForbiddenPlaceCalloutOnHud
        {
            get
            {
                if (!IsZoneCalloutPillVisible)
                    return false;
                string active = ActiveZoneCalloutText;
                return !string.Equals(active, BranchZoneCallout.BridgeALabel, StringComparison.Ordinal) &&
                       !string.Equals(active, BranchZoneCallout.BridgeBLabel, StringComparison.Ordinal);
            }
        }
        public bool IsBuyPhaseMovementLocked => (roundManager != null && roundManager.IsBuyPhaseMovementLocked) || (heroController != null && heroController.IsBuyPhaseMovementLocked);
        public bool CanRotateDuringBuyPhase => heroController == null || heroController.CanRotateDuringBuyPhase;
        public BranchHeldObjectType HeldItem => heroController != null ? heroController.HeldItem : BranchHeldObjectType.Slingshot;
        public float DefenderSpawnDistanceToNearestSite => roundManager != null ? roundManager.DefenderSpawnDistanceToNearestSite : -1f;
        public int ActiveBuyBarrierCount => roundManager != null ? roundManager.ActiveBuyBarrierCount : 0;
        public bool IsSlideButtonMode => m_IsSlideButtonMode;
        public string CrouchSlideButtonLabel => m_CrouchSlideLabel != null ? m_CrouchSlideLabel.text : string.Empty;
        public string JumpButtonLabel => m_JumpLabel != null ? m_JumpLabel.text : string.Empty;
        public string WeaponPanelPrimaryLabel => m_WeaponNameText != null ? m_WeaponNameText.text : string.Empty;
        public string WeaponPanelPouchLabel => m_PouchReadoutText != null ? m_PouchReadoutText.text : string.Empty;
        public string CurrentPhaseBannerText => (m_PhaseBannerGo != null && m_PhaseBannerGo.activeInHierarchy && m_PhaseBannerText != null) ? m_PhaseBannerText.text : string.Empty;

        public bool SwitchHeldObject(BranchHeldObjectType item)
        {
            if (touchInputRouter != null)
                return touchInputRouter.SwitchHeldObject(item);
            return heroController != null && heroController.SwitchHeldObject(item);
        }

        private void Awake()
        {
            ResolveDefaultAssets();
            AutoBindSystems();
            BuildHudIfNeeded();
            EnsureEventSystem();

            SetVisible(startVisible);
            if (minimapTexture != null)
                SetMinimapTexture(minimapTexture);

            m_HasSyncedBridgeZoneFromHero = false;
            SyncBridgeZoneCalloutFromHero(force: true);

            ApplySafeArea(force: true);
            RefreshScoreboard(force: true);
            RefreshVitalsAndSlingshotPanel(force: true);
            RefreshWalkAutoRunVisual();
        }

        private void OnEnable()
        {
            BranchZoneCallout.OnZoneChanged += HandleZoneChanged;
        }

        private void OnDisable()
        {
            BranchZoneCallout.OnZoneChanged -= HandleZoneChanged;
        }

        private void OnDestroy()
        {
            for (int i = 0; i < m_CreatedSprites.Count; i++)
            {
                if (m_CreatedSprites[i] != null)
                    SafeDestroyObject(m_CreatedSprites[i]);
            }
            m_CreatedSprites.Clear();
            m_Sprites.Clear();
            m_V6Sprites.Clear();

            if (m_FallbackTex != null)
            {
                SafeDestroyObject(m_FallbackTex);
                m_FallbackTex = null;
            }
            if (m_V6IconsTex != null)
            {
                SafeDestroyObject(m_V6IconsTex);
                m_V6IconsTex = null;
            }
        }

#if UNITY_EDITOR
        private void OnValidate()
        {
            ResolveDefaultAssets();
        }
#endif

        private void Update()
        {
            Keyboard kb = Keyboard.current;
            if (kb != null && kb.hKey.wasPressedThisFrame)
                SetVisible(!m_IsVisible);

            if (!m_IsVisible || hudCanvas == null)
                return;

            float dt = Time.unscaledDeltaTime;
            ApplySafeArea(force: false);
            UpdateAutoRunFeed();
            UpdateLocalSkillTimers(dt);
            UpdateMinimapLiveState(dt);
            RefreshScoreboard(force: false);
            UpdateCombatArcStates(dt);
            RefreshVitalsAndSlingshotPanel(force: false);
            UpdateCrosshairAndRedX(dt);
            UpdateContextualPrompt();
            UpdateSmokeAndFlashBlinds();
        }

        // =====================================================================
        // PUBLIC RUNTIME API
        // =====================================================================

        public void SetVisible(bool visible)
        {
            m_IsVisible = visible;
            if (hudCanvas != null)
                hudCanvas.enabled = visible;
        }

        /// <summary>
        /// V8 Bridge-Only HUD Callout: shows ZoneCalloutPill + ZoneCalloutLabel STRICTLY for
        /// "BRIDGE A" or "BRIDGE B". Any non-site place name (Sangang-Daan, Calle Escolta,
        /// Mid Arcade, Carriedo, Spawns, etc.) or empty string hides both cleanly.
        /// </summary>
        public void SetZoneCallout(string zoneName)
        {
            string bridgeOnly = BranchZoneCallout.FilterHudBridgeLabel(zoneName);
            bool showBridgePill = !string.IsNullOrEmpty(bridgeOnly);
            currentZoneName = showBridgePill ? bridgeOnly : string.Empty;

            if (m_ZoneCalloutText != null)
                m_ZoneCalloutText.text = currentZoneName;

            SetZoneCalloutPillVisible(showBridgePill);
        }

        private void SetZoneCalloutPillVisible(bool visible)
        {
            if (m_ZoneCalloutPillGo != null && m_ZoneCalloutPillGo.activeSelf != visible)
                m_ZoneCalloutPillGo.SetActive(visible);
            if (m_ZoneCalloutText != null && m_ZoneCalloutText.gameObject.activeSelf != visible)
                m_ZoneCalloutText.gameObject.SetActive(visible);
        }

        private void SyncBridgeZoneCalloutFromHero(bool force)
        {
            if (heroController != null)
            {
                Vector3 heroPos = heroController.transform.position;
                if (!force && m_HasSyncedBridgeZoneFromHero && (heroPos - m_LastBridgeZoneHeroPos).sqrMagnitude <= 0.0025f)
                    return;

                m_LastBridgeZoneHeroPos = heroPos;
                m_HasSyncedBridgeZoneFromHero = true;
                SetZoneCallout(ResolveBridgeLabelForHeroPos(heroPos));
                return;
            }

            if (force || !m_HasSyncedBridgeZoneFromHero)
            {
                m_HasSyncedBridgeZoneFromHero = true;
                SetZoneCallout(BranchZoneCallout.CurrentZoneName);
            }
        }

        private string ResolveBridgeLabelForHeroPos(Vector3 heroPos)
        {
            if (spikeController != null && spikeController.IsHeroInPlantZone(heroPos, out string siteId))
            {
                string fromSpike = BranchZoneCallout.FilterHudBridgeLabel(siteId);
                if (!string.IsNullOrEmpty(fromSpike))
                    return fromSpike;
            }

            return BranchZoneCallout.ResolveBridgeLabelAtPosition(heroPos + new Vector3(0f, 0.65f, 0f));
        }

        public void SetMinimapTexture(Texture tex)
        {
            minimapTexture = tex;
            if (minimapImage != null && tex != null)
            {
                minimapImage.texture = tex;
                minimapImage.color = Color.white;
            }
        }

        public void SetVitals(int health, int armor)
        {
            displayHealth = Mathf.Clamp(health, 0, 100);
            displayArmor = Mathf.Clamp(armor, 0, 50);
            RefreshVitalsAndSlingshotPanel(force: true);
        }

        public void ForceRebuildHud()
        {
            Transform stale = transform.Find("Canvas_BranchMobileHUD");
            if (stale != null)
                SafeDestroyObject(stale.gameObject);
            hudCanvas = null;
            m_SafeAreaRect = null;
            minimapImage = null;
            m_ZoneCalloutPillGo = null;
            m_ZoneCalloutText = null;
            m_HasSyncedBridgeZoneFromHero = false;
            BuildHudIfNeeded();
            SyncBridgeZoneCalloutFromHero(force: true);
            ApplySafeArea(force: true);
            RefreshScoreboard(force: true);
            RefreshVitalsAndSlingshotPanel(force: true);
            RefreshWalkAutoRunVisual();
        }

        public void BuildHudIfNeeded()
        {
            // Automatically upgrade any stale V3/V5/V6/V7 HUD canvas lacking V8 bridge-only callout handle or Btn_Splitter!
            bool hasV8Canvas = hudCanvas != null && m_SafeAreaRect != null && minimapImage != null &&
                               m_ZoneCalloutPillGo != null &&
                               m_SafeAreaRect.Find("Layer_V6CustomIcons") != null &&
                               m_SafeAreaRect.Find("Layer_AtlasGraphics/BottomRight_CombatArc/Btn_Splitter") != null;
            if (hasV8Canvas)
                return;

            Transform stale = transform.Find("Canvas_BranchMobileHUD");
            if (stale != null)
                SafeDestroyObject(stale.gameObject);

            ResolveDefaultAssets();
            SliceAtlasSprites();
            EnsureV6CustomIconSheet();

            Font font = hudFont != null ? hudFont : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");

            // 1. Root 20:9 Reference Canvas (1920x864, 0 extra cameras!)
            var canvasGo = new GameObject("Canvas_BranchMobileHUD");
            canvasGo.transform.SetParent(transform, false);
            hudCanvas = canvasGo.AddComponent<Canvas>();
            hudCanvas.renderMode = RenderMode.ScreenSpaceOverlay;
            hudCanvas.sortingOrder = 50;
            m_CanvasRect = canvasGo.GetComponent<RectTransform>();

            var scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(RefWidth, RefHeight);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            canvasGo.AddComponent<GraphicRaycaster>();

            // 2. Strict 4-Pass Un-Interleaved Sibling Order (4 total HUD SetPass <= 5 budget!):
            //   [0] Layer_RadarMasked      (zero-stencil circular minimap)
            //   [1] Layer_AtlasGraphics    (ALL T_UI_BRANCH_MobileHUD_Atlas Images -> 1 SetPass)
            //   [2] Layer_V6CustomIcons    (ALL crisp SDF V6 Slingshot/Fire/Crouch-Slide/Jump icons -> 1 SetPass)
            //   [3] Layer_AllHudText       (ALL 2x-supersampled Inter-SemiBold Text -> 1 SetPass)
            var safeGo = new GameObject("SafeAreaRoot");
            safeGo.transform.SetParent(canvasGo.transform, false);
            m_SafeAreaRect = safeGo.AddComponent<RectTransform>();
            m_SafeAreaRect.anchorMin = Vector2.zero;
            m_SafeAreaRect.anchorMax = Vector2.one;
            m_SafeAreaRect.offsetMin = new Vector2(MinSafeLeftRightPx, MinSafeBottomPx);
            m_SafeAreaRect.offsetMax = new Vector2(-MinSafeLeftRightPx, -MinSafeTopPx);

            RectTransform radarMaskLayer = CreateStretchRect("Layer_RadarMasked", m_SafeAreaRect);
            RectTransform atlasLayer     = CreateStretchRect("Layer_AtlasGraphics", m_SafeAreaRect);
            RectTransform v6IconLayer    = CreateStretchRect("Layer_V6CustomIcons", m_SafeAreaRect);
            RectTransform textLayer      = CreateStretchRect("Layer_AllHudText", m_SafeAreaRect);

            BuildTopLeftRadar(radarMaskLayer, atlasLayer, textLayer, font);
            BuildTopCenterScoreboard(atlasLayer, textLayer, font);
            BuildBottomLeftThumbstick(atlasLayer, v6IconLayer, textLayer, font);
            BuildBottomRightCombatAnd3SkillArc(atlasLayer, v6IconLayer, textLayer, font);
            BuildBackedVitalsAndSlingshotPill(atlasLayer, v6IconLayer, textLayer, font);
            BuildCenterReticleAndContext(atlasLayer, textLayer, font);
            BuildFullScreenBlindOverlays(atlasLayer);
        }

        private int CountActiveSkillButtons()
        {
            int count = 0;
            for (int i = 0; i < m_SkillFrameBgs.Length; i++)
            {
                if (m_SkillFrameBgs[i] != null && m_SkillFrameBgs[i].gameObject.activeSelf)
                    count++;
            }
            return count > 0 ? count : ExactSkillSlotCount;
        }

        // =====================================================================
        // HUD CLUSTER BUILDERS (ZERO INTERLEAVED TEXT/IMAGE BATCH BREAKS!)
        // =====================================================================

        private void BuildFullScreenBlindOverlays(Transform atlasLayer)
        {
            m_SmokeCoreImg = CreateAtlasImage("Overlay_SmokeCore", atlasLayer, "Solid_Soft_White",
                Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(240f, 160f),
                new Color(ColSmokeBlind.r, ColSmokeBlind.g, ColSmokeBlind.b, 0f), raycast: false);
            m_SmokeCoreImg.gameObject.SetActive(false);

            m_SmokeVignetteImg = CreateAtlasImage("Overlay_SmokeVignette", atlasLayer, "Screen_Vignette_Mask",
                Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(240f, 160f),
                new Color(0.14f, 0.19f, 0.26f, 0f), raycast: false);
            m_SmokeVignetteImg.gameObject.SetActive(false);

            m_FlashBlindImg = CreateAtlasImage("Overlay_FlashBlind", atlasLayer, "Solid_Soft_White",
                Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(240f, 160f),
                new Color(ColFlashBlind.r, ColFlashBlind.g, ColFlashBlind.b, 0f), raycast: false);
            m_FlashBlindImg.gameObject.SetActive(false);
        }

        private void BuildTopLeftRadar(Transform radarMaskLayer, Transform atlasLayer, Transform textLayer, Font font)
        {
            const float calloutPillW = 236f;
            const float calloutPillH = 34f;
            const float radarTotalH = MinimapDisplaySizePx + 42f;

            RectTransform radarMaskRoot = CreateEmptyRect("TopLeft_RadarMaskRoot", radarMaskLayer,
                new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f),
                new Vector2(6f, -2f), new Vector2(calloutPillW, radarTotalH));

            RectTransform radarCircle = CreateEmptyRect("RadarCircle", radarMaskRoot,
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                Vector2.zero, new Vector2(MinimapDisplaySizePx, MinimapDisplaySizePx));

            var mapGo = new GameObject("MinimapRawImage");
            mapGo.transform.SetParent(radarCircle, false);
            RectTransform mapRt = mapGo.AddComponent<RectTransform>();
            mapRt.anchorMin = Vector2.zero;
            mapRt.anchorMax = Vector2.one;
            mapRt.offsetMin = Vector2.zero;
            mapRt.offsetMax = Vector2.zero;
            minimapImage = mapGo.AddComponent<RawImage>();
            minimapImage.raycastTarget = false;
            minimapImage.texture = minimapTexture;
            minimapImage.color = minimapTexture != null ? Color.white : new Color(0.08f, 0.12f, 0.18f, 0.94f);

            RectTransform radarChromeRoot = CreateEmptyRect("TopLeft_RadarChrome", atlasLayer,
                new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f),
                new Vector2(6f, -2f), new Vector2(calloutPillW, radarTotalH));

            RectTransform radarIconsRoot = CreateEmptyRect("TopLeft_RadarIcons", radarChromeRoot,
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                Vector2.zero, new Vector2(MinimapDisplaySizePx, MinimapDisplaySizePx));

            m_FootstepRingImg = CreateAtlasImage("FootstepAudioRing", radarIconsRoot, "Minimap_Footstep_Ring",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(88f, 88f), new Color(1f, 1f, 1f, 0f), raycast: false);
            m_FootstepRingRt = m_FootstepRingImg.rectTransform;

            Image coneImg = CreateAtlasImage("PlayerViewCone", radarIconsRoot, "Minimap_ViewCone",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(58f, 58f), new Color(0.75f, 1f, 0.96f, 0.85f), raycast: false);
            m_PlayerConeRt = coneImg.rectTransform;

            m_MinimapSpikeImg = CreateAtlasImage("MinimapSpikeMarker", radarIconsRoot, "Minimap_SpikeIcon",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(22f, 22f), Color.white, raycast: false);
            m_MinimapSpikeRt = m_MinimapSpikeImg.rectTransform;
            m_MinimapSpikeImg.gameObject.SetActive(false);

            Image arrowImg = CreateAtlasImage("PlayerArrow", radarIconsRoot, "Minimap_PlayerArrow",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(18f, 18f), Color.white, raycast: false);
            m_PlayerArrowRt = arrowImg.rectTransform;

            CreateAtlasImage("RadarBezel", radarChromeRoot, "Radar_Frame_Bezel",
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, 4f), new Vector2(MinimapDisplaySizePx + 8f, MinimapDisplaySizePx + 8f),
                Color.white, raycast: false);

            Image calloutBg = CreatePillImage("ZoneCalloutPill", radarChromeRoot,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(0f, 0f), new Vector2(calloutPillW, calloutPillH), new Color(1f, 1f, 1f, 0.94f), raycast: false);
            m_ZoneCalloutPillGo = calloutBg.gameObject;

            m_ZoneAudioBadgeImg = CreateAtlasImage("AudioFootprintIcon", calloutBg.transform, "Icon_Sound_Silent",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(16f, 0f), new Vector2(16f, 16f), ColTealSoft, raycast: false);

            RectTransform radarTextRoot = CreateEmptyRect("TopLeft_RadarText", textLayer,
                new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f),
                new Vector2(6f, -2f), new Vector2(calloutPillW, radarTotalH));

            m_ZoneCalloutText = CreateStyledText("ZoneCalloutLabel", radarTextRoot, font, 14, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(11f, 0f), new Vector2(194f, calloutPillH), string.Empty);

            // V8 HUD Cleanup: Hide callout pill & label by default; shown ONLY inside BRIDGE A or BRIDGE B.
            m_ZoneCalloutPillGo.SetActive(false);
            m_ZoneCalloutText.gameObject.SetActive(false);
        }

        private void BuildTopCenterScoreboard(Transform atlasLayer, Transform textLayer, Font font)
        {
            const float plateW = 556f;
            const float plateH = 84f;

            Image plate = CreateAtlasImage("TopCenter_Scoreboard", atlasLayer, "Scoreboard_Plate",
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, 2f), new Vector2(plateW, plateH), Color.white, raycast: false);

            for (int i = 0; i < 5; i++)
            {
                float x = -236f + i * 30f;
                Image slot = CreateAtlasImage($"AtkPortrait_{i}", plate.transform, "Portrait_Slot_Alive",
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(x, 6f), new Vector2(28f, 36f), new Color(0.75f, 0.96f, 1.00f, 0.98f),
                    raycast: false, sliced: true);
                Image bust = CreateAtlasImage("Bust", slot.transform, HeroBadgeNames[i % HeroBadgeNames.Length],
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(0f, -1f), new Vector2(23f, 26f), Color.white, raycast: false);
                m_AtkPortraitFrames[i] = slot;
                m_AtkPortraitBusts[i] = bust;
            }

            CreateAtlasImage("AtkTeamCrest", plate.transform, "Icon_Team_Attacker",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-60f, 6f), new Vector2(16f, 16f), ColTealSoft, raycast: false);

            CreateAtlasImage("DefTeamCrest", plate.transform, "Icon_Team_Defender",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(60f, 6f), new Vector2(16f, 16f), ColCoral, raycast: false);

            for (int i = 0; i < 5; i++)
            {
                float x = 116f + i * 30f;
                Image slot = CreateAtlasImage($"DefPortrait_{i}", plate.transform, "Portrait_Slot_Alive",
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(x, 6f), new Vector2(28f, 36f), new Color(1.00f, 0.72f, 0.75f, 0.98f),
                    raycast: false, sliced: true);
                Image bust = CreateAtlasImage("Bust", slot.transform, HeroBadgeNames[(4 - i) % HeroBadgeNames.Length],
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(0f, -1f), new Vector2(23f, 26f), Color.white, raycast: false);
                m_DefPortraitFrames[i] = slot;
                m_DefPortraitBusts[i] = bust;
            }

            Image banner = CreateAtlasImage("TopCenter_PhaseBanner", atlasLayer, "Banner_Alert_Plate",
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, -92f), new Vector2(364f, 36f), new Color(1f, 1f, 1f, 0.96f),
                raycast: false, sliced: true);
            banner.pixelsPerUnitMultiplier = 88f / 36f;
            m_PhaseBannerGo = banner.gameObject;

            m_PhaseBannerIcon = CreateAtlasImage("BannerIcon", banner.transform, "Icon_Spike_Plant",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(30f, 0f), new Vector2(18f, 18f), ColCoral, raycast: false);

            RectTransform scoreTextRoot = CreateEmptyRect("TopCenter_ScoreboardText", textLayer,
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, 2f), new Vector2(plateW, plateH));

            m_AtkScoreText = CreateStyledText("AtkScore", scoreTextRoot, font, 26, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-82f, 6f), new Vector2(36f, 38f), "0");

            m_TimerText = CreateStyledText("RoundTimer", scoreTextRoot, font, 25, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, 9f), new Vector2(102f, 34f), "0:30");

            m_PhaseMiniText = CreateStyledText("PhaseTag", scoreTextRoot, font, 12, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColTealSoft,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, -17f), new Vector2(100f, 22f), "BUY · R1");

            m_DefScoreText = CreateStyledText("DefScore", scoreTextRoot, font, 26, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(82f, 6f), new Vector2(36f, 38f), "0");

            // V7 Youngstars Faction Micro-Tags (BREAKERS vs KEEPERS) tucked cleanly under each portrait wing
            CreateStyledText("TeamTag_Breakers", scoreTextRoot, font, 10, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColTealSoft,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-176f, -21f), new Vector2(116f, 16f), "BREAKERS");

            CreateStyledText("TeamTag_Keepers", scoreTextRoot, font, 10, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColCoral,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(176f, -21f), new Vector2(116f, 16f), "KEEPERS");

            m_PhaseBannerText = CreateStyledText("BannerText", textLayer, font, 14, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(8f, -92f), new Vector2(316f, 36f), string.Empty);

            m_PhaseBannerGo.SetActive(false);
            m_PhaseBannerText.gameObject.SetActive(false);
        }

        private void BuildBottomLeftThumbstick(Transform atlasLayer, Transform v6IconLayer, Transform textLayer, Font font)
        {
            m_ThumbTouchZone = CreateEmptyRect("BottomLeft_ThumbTouchZone", atlasLayer,
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0f, 0f),
                new Vector2(4f, 4f), new Vector2(316f, 234f));

            Image touchCatcher = m_ThumbTouchZone.gameObject.AddComponent<Image>();
            touchCatcher.sprite = GetSprite("Solid_Soft_White");
            touchCatcher.color = new Color(1f, 1f, 1f, 0.004f);
            touchCatcher.raycastTarget = true;

            m_ThumbRestPos = new Vector2(114f, 114f);

            Image baseImg = CreateAtlasImage("Thumbstick_Base", m_ThumbTouchZone, "Thumbstick_Base",
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0.5f, 0.5f),
                m_ThumbRestPos, new Vector2(196f, 196f), new Color(1f, 1f, 1f, 0.88f), raycast: false);
            m_ThumbBaseRt = baseImg.rectTransform;

            m_ThumbKnobImg = CreateAtlasImage("Thumbstick_Knob", m_ThumbBaseRt, "Thumbstick_Knob",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(68f, 68f), ColIvory, raycast: false);
            m_ThumbKnobRt = m_ThumbKnobImg.rectTransform;

            var trig = m_ThumbTouchZone.gameObject.AddComponent<EventTrigger>();
            AddEventTrigger(trig, EventTriggerType.PointerDown, OnThumbPointerDown);
            AddEventTrigger(trig, EventTriggerType.Drag, OnThumbDrag);
            AddEventTrigger(trig, EventTriggerType.PointerUp, OnThumbPointerUp);

            // Non-bubbling sibling Walk / Auto-Run Pill
            m_WalkLockBadgeBg = CreatePillImage("Btn_WalkLock", atlasLayer,
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0.5f, 0.5f),
                new Vector2(118f, 264f), new Vector2(112f, 32f), new Color(1f, 1f, 1f, 0.94f), raycast: true);
            m_WalkLockIconImg = CreateAtlasImage("WalkIcon", m_WalkLockBadgeBg.transform, "Icon_SilentWalk",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(14f, 0f), new Vector2(17f, 17f), ColTealSoft, raycast: false);

            var walkTrig = m_WalkLockBadgeBg.gameObject.AddComponent<EventTrigger>();
            AddEventTrigger(walkTrig, EventTriggerType.PointerDown, _ => m_WalkLockBadgeBg.rectTransform.localScale = new Vector3(0.94f, 0.94f, 1f));
            AddEventTrigger(walkTrig, EventTriggerType.PointerUp, _ =>
            {
                m_WalkLockBadgeBg.rectTransform.localScale = Vector3.one;
                OnWalkLockButtonTapped();
            });

            m_WalkLockLabel = CreateStyledText("WalkLabel", textLayer, font, 13, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0.5f, 0.5f),
                new Vector2(130f, 264f), new Vector2(76f, 30f), "WALK");

            // Optional Upper-Left Claw Fire Button (uses crisp V6 Slingshot Fire icon — ZERO bullet!)
            if (showUpperLeftClawFire)
            {
                Vector2 clawPos = new Vector2(96f, 388f);
                m_ClawFireBtnBg = CreateAtlasImage("Btn_ClawFire_Left", atlasLayer, "Btn_Circle_Glass",
                    new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0.5f, 0.5f),
                    clawPos, new Vector2(78f, 78f), new Color(1f, 1f, 1f, 0.96f), raycast: true);

                Image clawIcon = CreateV6IconImage("Icon_ClawFire_Slingshot", v6IconLayer, "V6_Icon_SlingshotFire",
                    new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0.5f, 0.5f),
                    clawPos, new Vector2(46f, 46f), ColIvory);
                m_ClawFireIconRt = clawIcon.rectTransform;

                WireFireDragButton(m_ClawFireBtnBg.gameObject, m_ClawFireBtnBg, m_ClawFireBtnBg.rectTransform, m_ClawFireIconRt);
            }
        }

        private void BuildBottomRightCombatAnd3SkillArc(Transform atlasLayer, Transform v6IconLayer, Transform textLayer, Font font)
        {
            // Unified Right-Thumb Combat + EXACT 3-Skill Radial Arc (ZERO Reload / ZERO Climb / ZERO 4th Skill!)
            RectTransform arcRoot = CreateEmptyRect("BottomRight_CombatArc", atlasLayer,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(1f, 0f),
                Vector2.zero, new Vector2(420f, 540f));
            m_RightArcCanvasGroup = arcRoot.gameObject.AddComponent<CanvasGroup>();
            m_RightArcCanvasGroup.alpha = 1f;

            RectTransform arcV6Root = CreateEmptyRect("BottomRight_CombatArcV6Icons", v6IconLayer,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(1f, 0f),
                Vector2.zero, new Vector2(420f, 540f));
            m_RightArcV6IconGroup = arcV6Root.gameObject.AddComponent<CanvasGroup>();
            m_RightArcV6IconGroup.blocksRaycasts = false;
            m_RightArcV6IconGroup.interactable = false;

            RectTransform arcTextRoot = CreateEmptyRect("BottomRight_CombatArcText", textLayer,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(1f, 0f),
                Vector2.zero, new Vector2(420f, 540f));
            m_RightArcTextGroup = arcTextRoot.gameObject.AddComponent<CanvasGroup>();
            m_RightArcTextGroup.blocksRaycasts = false;
            m_RightArcTextGroup.interactable = false;

            // 1. PRIMARY FIRE — SLINGSHOT PULL / RELEASE (120x120, Drag-to-Aim, ZERO bullet icon!)
            Vector2 firePos = new Vector2(-186f, 182f);
            m_FireBtnBg = CreateAtlasImage("Btn_Fire_Primary", arcRoot, "Btn_Fire_Glass",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                firePos, new Vector2(120f, 120f), ColGlassNormal, raycast: true);
            m_FireBtnRt = m_FireBtnBg.rectTransform;

            Image fireIcon = CreateV6IconImage("Icon_Fire_Slingshot", arcV6Root, "V6_Icon_SlingshotFire",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                firePos, new Vector2(70f, 70f), ColIvory);
            m_FireIconRt = fireIcon.rectTransform;
            WireFireDragButton(m_FireBtnBg.gameObject, m_FireBtnBg, m_FireBtnRt, m_FireIconRt);

            // 2. ADS / FOCUS ZOOM (82x82)
            m_AdsBtnBg = CreateCircleActionButton("Btn_ADS", arcRoot, "Icon_ADS_Scope",
                new Vector2(-64f, 336f), 82f, 46f, () =>
                {
                    if (touchInputRouter != null) touchInputRouter.OnAdsButtonPressed();
                    else if (cameraRig != null) cameraRig.ToggleAds();
                });

            // 3. SHOULDER-SWAP <-> CAPSULE PILL (98x46)
            m_SwapBtnBg = CreatePillImage("Btn_ShoulderSwap", arcRoot,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                new Vector2(-186f, 314f), new Vector2(98f, 46f), ColGlassNormal, raycast: true);
            CreateAtlasImage("Icon_Swap", m_SwapBtnBg.transform, "Icon_Shoulder_Swap",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(34f, 24f), ColIvory, raycast: false);

            m_SwapLeftPip = CreateAtlasImage("Pip_L", m_SwapBtnBg.transform, "Pip_Shoulder_LR",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-28f, -8f), new Vector2(7f, 7f), ColSubtleText, raycast: false);
            m_SwapRightPip = CreateAtlasImage("Pip_R", m_SwapBtnBg.transform, "Pip_Shoulder_LR",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(28f, -8f), new Vector2(7f, 7f), ColTeal, raycast: false);
            WirePointerClick(m_SwapBtnBg.gameObject, () =>
            {
                if (touchInputRouter != null) touchInputRouter.OnShoulderSwapPressed();
                else if (cameraRig != null) cameraRig.ToggleShoulder();
            });

            m_SwapLeftLabel = CreateStyledText("Lbl_L", arcTextRoot, font, 11, FontStyle.Normal, TextAnchor.MiddleCenter, ColSubtleText,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f), new Vector2(-214f, 320f), new Vector2(18f, 18f), "L");
            m_SwapRightLabel = CreateStyledText("Lbl_R", arcTextRoot, font, 11, FontStyle.Normal, TextAnchor.MiddleCenter, ColTealSoft,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f), new Vector2(-158f, 320f), new Vector2(18f, 18f), "R");

            // 4. JUMP / SLIDE-JUMP (76x76 — ZERO climb/vault!)
            Vector2 jumpPos = new Vector2(-64f, 206f);
            m_JumpBtnBg = CreateAtlasImage("Btn_Jump", arcRoot, "Btn_Circle_Glass",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                jumpPos, new Vector2(76f, 76f), ColGlassNormal, raycast: true);
            m_JumpIconImg = CreateV6IconImage("Icon_Jump", arcV6Root, "V6_Icon_Jump",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                jumpPos + new Vector2(0f, 5f), new Vector2(40f, 40f), ColIvory);
            WireTouchPressButton(m_JumpBtnBg.gameObject, m_JumpBtnBg.rectTransform, m_JumpIconImg.rectTransform, () =>
            {
                if (touchInputRouter != null) touchInputRouter.OnJumpPressed();
                else if (heroController != null) heroController.TryJump();
            }, triggerOnDown: true);

            m_JumpLabel = CreateStyledText("Lbl_Jump", arcTextRoot, font, 10, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColSubtleText,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                jumpPos + new Vector2(0f, -21f), new Vector2(70f, 16f), "JUMP");

            // 5. CROUCH / SLIDE (78x78 — dynamically swaps SLIDE when sprinting & CROUCH when walking!)
            Vector2 crouchPos = new Vector2(-64f, 78f);
            m_CrouchSlideBtnBg = CreateAtlasImage("Btn_CrouchSlide", arcRoot, "Btn_Circle_Glass",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                crouchPos, new Vector2(78f, 78f), ColGlassNormal, raycast: true);
            m_CrouchSlideIconImg = CreateV6IconImage("Icon_CrouchSlide", arcV6Root, "V6_Icon_Crouch",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                crouchPos + new Vector2(0f, 6f), new Vector2(40f, 40f), ColIvory);
            WireTouchPressButton(m_CrouchSlideBtnBg.gameObject, m_CrouchSlideBtnBg.rectTransform, m_CrouchSlideIconImg.rectTransform, () =>
            {
                if (touchInputRouter != null) touchInputRouter.OnCrouchSlidePressed();
                else if (heroController != null) heroController.TryTriggerCrouchOrSlide();
            }, triggerOnDown: true);

            m_CrouchSlideLabel = CreateStyledText("Lbl_CrouchSlide", arcTextRoot, font, 10, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColSubtleText,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                crouchPos + new Vector2(0f, -21f), new Vector2(68f, 16f), "CROUCH");

            // 6. V7 SPLITTER QUICK-EQUIP BUTTON ([4] SPLITTER — toggles Slingshot <-> Sharpened Guava Splitter!)
            Vector2 splitterPos = new Vector2(-186f, 68f);
            m_SplitterBtnBg = CreateAtlasImage("Btn_Splitter", arcRoot, "Btn_Circle_Glass",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                splitterPos, new Vector2(68f, 68f), ColGlassNormal, raycast: true);
            m_SplitterIconImg = CreateV6IconImage("Icon_Splitter", arcV6Root, "V6_Icon_GuavaSplitter",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                splitterPos + new Vector2(0f, 5f), new Vector2(38f, 38f), ColIvory);
            WireTouchPressButton(m_SplitterBtnBg.gameObject, m_SplitterBtnBg.rectTransform, m_SplitterIconImg.rectTransform, () =>
            {
                if (touchInputRouter != null) touchInputRouter.OnToggleSplitterPressed();
                else if (heroController != null) heroController.ToggleHeldObject();
            }, triggerOnDown: true);

            m_SplitterLabel = CreateStyledText("Lbl_Splitter", arcTextRoot, font, 9, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColSubtleText,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                splitterPos + new Vector2(0f, -19f), new Vector2(66f, 15f), "SPLITTER");

            CreateStyledText("KeyTag_Splitter4", arcTextRoot, font, 10, FontStyle.Normal,
                TextAnchor.MiddleCenter, ColTealSoft,
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                splitterPos + new Vector2(24f, 22f), new Vector2(18f, 16f), "4");

            // --- EXACTLY 3 SKILLS ONLY (2 ABILITIES + 1 ULTIMATE — 4TH SKILL DELETED!) ---
            Vector2[] skillArcPos =
            {
                new Vector2(-316f, 202f), // Skill 1 (Q): Ability 1 (Tactical Smoke)
                new Vector2(-288f, 322f), // Skill 2 (E): Ability 2 (Pop Flash / Utility)
                new Vector2(-186f, 424f)  // Skill 3 (X): Ultimate Orb/Diamond w/ Charge Pips
            };
            string[] skillIcons = { "Icon_Ability_1_Smoke", "Icon_Ability_2_Flash", "Icon_Ability_X_Ult" };
            string[] skillKeys  = { "Q", "E", "X" };
            string[] skillNames = { "Btn_Skill_1", "Btn_Skill_2", "Btn_Skill_Ultimate" };

            for (int i = 0; i < ExactSkillSlotCount; i++)
            {
                int slotIdx = i;
                bool isUlt = i == 2;
                float size = isUlt ? 70f : 62f;
                Vector2 pos = skillArcPos[i];

                Image bg = CreateAtlasImage(skillNames[i], arcRoot,
                    isUlt ? "Btn_Ult_Glass" : "Btn_Circle_Glass",
                    new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                    pos, new Vector2(size, size),
                    isUlt ? new Color(1f, 0.97f, 0.88f, 0.98f) : ColGlassNormal, raycast: true);

                Image abIcon = CreateAtlasImage("Icon", bg.transform, skillIcons[i],
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    Vector2.zero, new Vector2(isUlt ? 36f : 32f, isUlt ? 36f : 32f), isUlt ? ColAmberGold : ColIvory, raycast: false);

                Image radial = CreateRadialRingOverlay("CooldownRing", bg.transform, size, isUlt ? ColAmberGold : ColTeal);
                radial.fillAmount = 1f;

                int pipCount = isUlt ? 5 : 2;
                float pipSpacing = isUlt ? 8.5f : 10f;
                float pipSpan = (pipCount - 1) * pipSpacing;
                for (int p = 0; p < pipCount; p++)
                {
                    float px = -pipSpan * 0.5f + p * pipSpacing;
                    CreateAtlasImage($"Pip_{p}", bg.transform, "Pip_Charge_Diamond",
                        new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0.5f),
                        new Vector2(px, -8f), new Vector2(7f, 7f), isUlt ? ColAmberGold : ColTealSoft, raycast: false);
                }

                // Keycap tag (Q / E / X) + Cooldown countdown strictly in Pass 4 (Layer_AllHudText)
                CreateStyledText($"KeyTag_{skillKeys[i]}", arcTextRoot, font, 10, FontStyle.Normal,
                    TextAnchor.MiddleCenter, isUlt ? ColAmberGold : ColTealSoft,
                    new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                    pos + new Vector2(size * 0.36f, -size * 0.34f), new Vector2(20f, 16f), skillKeys[i]);

                Text cdTxt = CreateStyledText($"CooldownText_{skillKeys[i]}", arcTextRoot, font, 16, FontStyle.Normal,
                    TextAnchor.MiddleCenter, ColIvory,
                    new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                    pos, new Vector2(size, size), string.Empty);
                cdTxt.gameObject.SetActive(false);

                m_SkillFrameBgs[i] = bg;
                m_SkillIcons[i] = abIcon;
                m_SkillRadialFills[i] = radial;
                m_SkillCooldownTexts[i] = cdTxt;

                WirePointerClick(bg.gameObject, () => TriggerSkillSlot(slotIdx));
            }
        }

        private void BuildBackedVitalsAndSlingshotPill(Transform atlasLayer, Transform v6IconLayer, Transform textLayer, Font font)
        {
            // VALORANT-Styled Frosted Dark-Glass Vitals & Guava Slingshot (Tirador) Panel
            // Positioned cleanly at bottom-center-right (x = +96px, 344x58px) -> ZERO overlap on C06_Paeng's legs!
            const float vitalsCenterX = 96f;
            const float vitalsW = 344f;
            const float vitalsH = 58f;

            Image barBg = CreateAtlasImage("BottomCenter_VitalsSlingshotBar", atlasLayer, "Gradient_Bottom_Bar",
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(vitalsCenterX, 16f), new Vector2(vitalsW, vitalsH), new Color(1f, 1f, 1f, 0.96f),
                raycast: true, sliced: true);
            barBg.pixelsPerUnitMultiplier = 96f / vitalsH;
            WirePointerClick(barBg.gameObject, () =>
            {
                if (touchInputRouter != null) touchInputRouter.OnSelectSlingshotPressed();
                else if (heroController != null) heroController.SwitchHeldObject(BranchHeldObjectType.Slingshot);
            });

            CreateAtlasImage("Icon_Armor", barBg.transform, "Icon_Shield_Armor",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(28f, 7f), new Vector2(16f, 16f), ColTealSoft, raycast: false);

            CreateAtlasImage("Icon_HP", barBg.transform, "Icon_Heart_HP",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(82f, 7f), new Vector2(16f, 16f), ColIvory, raycast: false);

            CreateAtlasImage("VitalsDivider", barBg.transform, "Solid_Soft_White",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-12f, 0f), new Vector2(1.5f, 34f), new Color(0.85f, 0.92f, 0.98f, 0.28f), raycast: false);

            Image hpTrack = CreateAtlasImage("HpTrack", barBg.transform, "Bar_Fill_Clean",
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0f, 0.5f),
                new Vector2(20f, 12f), new Vector2(124f, 4f), new Color(1f, 1f, 1f, 0.20f), raycast: false, sliced: true);
            m_HpBarFill = CreateAtlasImage("HpFill", hpTrack.transform, "Bar_Fill_Clean",
                Vector2.zero, Vector2.one, new Vector2(0f, 0.5f), Vector2.zero, Vector2.zero, ColIvory, raycast: false);
            m_HpBarFill.type = Image.Type.Filled;
            m_HpBarFill.fillMethod = Image.FillMethod.Horizontal;
            m_HpBarFill.fillAmount = 1f;

            Image armTrack = CreateAtlasImage("ArmorTrack", barBg.transform, "Bar_Fill_Clean",
                new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0f, 0.5f),
                new Vector2(20f, 18f), new Vector2(46f, 3f), new Color(0.5f, 0.95f, 1.0f, 0.24f), raycast: false, sliced: true);
            m_ArmorBarFill = CreateAtlasImage("ArmorFill", armTrack.transform, "Bar_Fill_Clean",
                Vector2.zero, Vector2.one, new Vector2(0f, 0.5f), Vector2.zero, Vector2.zero, ColTealSoft, raycast: false);
            m_ArmorBarFill.type = Image.Type.Filled;
            m_ArmorBarFill.fillMethod = Image.FillMethod.Horizontal;
            m_ArmorBarFill.fillAmount = 1f;

            // Slingshot band-tension subtle bar under Tirador weapon readout
            Image drawTrack = CreateAtlasImage("SlingshotTensionTrack", barBg.transform, "Bar_Fill_Clean",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(1f, 0.5f),
                new Vector2(-20f, 12f), new Vector2(146f, 3.5f), new Color(1f, 1f, 1f, 0.16f), raycast: false, sliced: true);
            m_DrawTensionBarFill = CreateAtlasImage("SlingshotTensionFill", drawTrack.transform, "Bar_Fill_Clean",
                Vector2.zero, Vector2.one, new Vector2(0f, 0.5f), Vector2.zero, Vector2.zero, ColAmberGold, raycast: false);
            m_DrawTensionBarFill.type = Image.Type.Filled;
            m_DrawTensionBarFill.fillMethod = Image.FillMethod.Horizontal;
            m_DrawTensionBarFill.fillAmount = 0.28f;

            // Pass 3 (Layer_V6CustomIcons): Crisp VALORANT-styled Guava Slingshot (Tirador) + River Pebble Pouch icon!
            RectTransform vitalsV6Root = CreateEmptyRect("BottomCenter_VitalsV6Icons", v6IconLayer,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(vitalsCenterX, 16f), new Vector2(vitalsW, vitalsH));

            m_WeaponSilhouetteImg = CreateV6IconImage("GuavaSlingshotIcon", vitalsV6Root, "V6_Icon_GuavaSlingshot",
                new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-132f, 3f), new Vector2(64f, 38f), ColIvory);

            m_PebblePouchBadgeImg = CreateV6IconImage("PebblePouchIcon", vitalsV6Root, "V6_Icon_PebblePouch",
                new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-90f, -5f), new Vector2(16f, 16f), ColTealSoft);

            // Pass 4: Vitals & Slingshot/Pebble Labels in Layer_AllHudText (ZERO 25/75 magazine counter!)
            RectTransform vitalsTextRoot = CreateEmptyRect("BottomCenter_VitalsSlingshotText", textLayer,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(vitalsCenterX, 16f), new Vector2(vitalsW, vitalsH));

            m_ArmorText = CreateStyledText("ArmorVal", vitalsTextRoot, font, 15, FontStyle.Bold,
                TextAnchor.MiddleLeft, ColTealSoft,
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(40f, 7f), new Vector2(34f, 22f), "50");

            m_HpText = CreateStyledText("HpVal", vitalsTextRoot, font, 22, FontStyle.Bold,
                TextAnchor.MiddleLeft, ColIvory,
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(94f, 7f), new Vector2(52f, 26f), "100");

            m_WeaponNameText = CreateStyledText("SlingshotName", vitalsTextRoot, font, 14, FontStyle.Bold,
                TextAnchor.MiddleLeft, ColIvory,
                new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(-96f, 10f), new Vector2(82f, 20f), "TIRADOR");

            m_PouchReadoutText = CreateStyledText("PebblePouchReadout", vitalsTextRoot, font, 12, FontStyle.Normal,
                TextAnchor.MiddleLeft, ColTealSoft,
                new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(0f, 0.5f),
                new Vector2(-79f, -5f), new Vector2(68f, 18f), "INF BATO");
        }

        private void BuildCenterReticleAndContext(Transform atlasLayer, Transform textLayer, Font font)
        {
            RectTransform xhairRoot = CreateEmptyRect("Center_DynamicCrosshair", atlasLayer,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(64f, 64f));
            m_CrosshairGroup = xhairRoot.gameObject.AddComponent<CanvasGroup>();
            m_CrosshairGroup.blocksRaycasts = false;
            m_CrosshairGroup.interactable = false;

            m_CrossTickTop   = CreateAtlasImage("Tick_Top",   xhairRoot, "Crosshair_Tick_V", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f),  new Vector2(8f, 16f), Color.white, raycast: false).rectTransform;
            m_CrossTickBot   = CreateAtlasImage("Tick_Bot",   xhairRoot, "Crosshair_Tick_V", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -10f), new Vector2(8f, 16f), Color.white, raycast: false).rectTransform;
            m_CrossTickLeft  = CreateAtlasImage("Tick_Left",  xhairRoot, "Crosshair_Tick_H", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-10f, 0f), new Vector2(16f, 8f), Color.white, raycast: false).rectTransform;
            m_CrossTickRight = CreateAtlasImage("Tick_Right", xhairRoot, "Crosshair_Tick_H", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(10f, 0f),  new Vector2(16f, 8f), Color.white, raycast: false).rectTransform;
            CreateAtlasImage("CenterDot", xhairRoot, "Crosshair_CenterDot", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(7f, 7f), new Color(1f, 1f, 1f, 0.92f), raycast: false);

            m_RedXMarkerImg = CreateAtlasImage("Marker_SlingshotObstruction_RedX", atlasLayer, "Marker_RedX_Obstruct",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(40f, 40f), Color.white, raycast: false);
            m_RedXMarkerRt = m_RedXMarkerImg.rectTransform;
            m_RedXMarkerImg.gameObject.SetActive(false);

            Image ctxBg = CreatePillImage("CenterBottom_ContextPill", atlasLayer,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0.5f),
                new Vector2(0f, 172f), new Vector2(310f, 46f), new Color(1f, 1f, 1f, 0.96f), raycast: true);
            m_ContextPillGo = ctxBg.gameObject;

            m_ContextIconImg = CreateAtlasImage("ContextIcon", ctxBg.transform, "Icon_Spike_Plant",
                new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(28f, 0f), new Vector2(26f, 26f), ColAmberGold, raycast: false);

            Image progTrack = CreateAtlasImage("ContextProgTrack", ctxBg.transform, "Bar_Fill_Clean",
                new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0f),
                new Vector2(0f, 6f), new Vector2(-46f, 4f), new Color(1f, 1f, 1f, 0.18f), raycast: false, sliced: true);
            m_ContextProgressFill = CreateAtlasImage("ContextProgFill", progTrack.transform, "Bar_Fill_Clean",
                Vector2.zero, Vector2.one, new Vector2(0f, 0.5f), Vector2.zero, Vector2.zero, ColAmberGold, raycast: false);
            m_ContextProgressFill.type = Image.Type.Filled;
            m_ContextProgressFill.fillMethod = Image.FillMethod.Horizontal;
            m_ContextProgressFill.fillAmount = 0f;

            var ctxTrig = ctxBg.gameObject.AddComponent<EventTrigger>();
            AddEventTrigger(ctxTrig, EventTriggerType.PointerDown, _ =>
            {
                if (m_ContextIsSpikeAction)
                    SetSpikeInteractHeld(true);
            });
            AddEventTrigger(ctxTrig, EventTriggerType.PointerUp, _ => SetSpikeInteractHeld(false));
            AddEventTrigger(ctxTrig, EventTriggerType.PointerExit, _ => SetSpikeInteractHeld(false));

            m_ContextPromptText = CreateStyledText("ContextLabel", textLayer, font, 14, FontStyle.Bold,
                TextAnchor.MiddleCenter, ColIvory,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0.5f),
                new Vector2(14f, 175f), new Vector2(268f, 36f), "[HOLD] STAB SPLITTER · BRIDGE A");

            m_ContextPillGo.SetActive(false);
            m_ContextPromptText.gameObject.SetActive(false);
        }

        // =====================================================================
        // LIVE FRAME UPDATES
        // =====================================================================

        private void ApplySafeArea(bool force)
        {
            if (m_SafeAreaRect == null || m_CanvasRect == null)
                return;

            Rect safe = Screen.safeArea;
            var screenSize = new Vector2Int(Screen.width, Screen.height);
            if (!force && safe == m_LastSafeArea && screenSize == m_LastScreenSize)
                return;

            m_LastSafeArea = safe;
            m_LastScreenSize = screenSize;

            float sw = Mathf.Max(1f, Screen.width);
            float sh = Mathf.Max(1f, Screen.height);
            float canvasW = m_CanvasRect.rect.width > 10f ? m_CanvasRect.rect.width : RefWidth;
            float canvasH = m_CanvasRect.rect.height > 10f ? m_CanvasRect.rect.height : RefHeight;

            float hwLeft = (safe.xMin / sw) * canvasW;
            float hwRight = ((sw - safe.xMax) / sw) * canvasW;
            float hwBottom = (safe.yMin / sh) * canvasH;
            float hwTop = ((sh - safe.yMax) / sh) * canvasH;

            float left = Mathf.Max(MinSafeLeftRightPx, hwLeft);
            float right = Mathf.Max(MinSafeLeftRightPx, hwRight);
            float bottom = Mathf.Max(MinSafeBottomPx, hwBottom);
            float top = Mathf.Max(MinSafeTopPx, hwTop);

            m_SafeAreaRect.anchorMin = Vector2.zero;
            m_SafeAreaRect.anchorMax = Vector2.one;
            m_SafeAreaRect.offsetMin = new Vector2(left, bottom);
            m_SafeAreaRect.offsetMax = new Vector2(-right, -top);
        }

        private void UpdateAutoRunFeed()
        {
            if (!m_AutoRunLocked || m_ThumbActive)
                return;

            if (touchInputRouter != null)
                touchInputRouter.SetVirtualStickMove(Vector2.up, silentWalkLock: false);
            else if (heroController != null)
                heroController.SetMobileMoveInput(Vector2.up, silentWalkLock: false);
        }

        private void UpdateMinimapLiveState(float dt)
        {
            if (heroController == null || m_PlayerArrowRt == null)
                return;

            Vector3 heroPos = heroController.transform.position;
            Vector2 mapPos = WorldToMinimapLocalPos(heroPos);
            m_PlayerArrowRt.anchoredPosition = mapPos;

            float yaw = cameraRig != null ? cameraRig.Yaw : heroController.transform.eulerAngles.y;
            Quaternion rotZ = Quaternion.Euler(0f, 0f, -yaw);
            m_PlayerArrowRt.localRotation = rotZ;

            if (m_PlayerConeRt != null)
            {
                m_PlayerConeRt.anchoredPosition = mapPos;
                m_PlayerConeRt.localRotation = rotZ;
            }

            float radiusM = heroController.CurrentAudibleFootstepRadius;
            if (m_FootstepRingImg != null && m_FootstepRingRt != null)
            {
                m_FootstepRingRt.anchoredPosition = mapPos;
                float targetAlpha = radiusM > 1f ? 0.85f : 0f;
                if (radiusM > 1f)
                {
                    float diamPx = (2f * radiusM / Mathf.Max(1f, 2f * minimapWorldHalfExtent)) * MinimapDisplaySizePx;
                    m_FootstepRingRt.sizeDelta = new Vector2(diamPx, diamPx);
                }

                Color c = m_FootstepRingImg.color;
                c.a = Mathf.MoveTowards(c.a, targetAlpha, dt * 6.0f);
                m_FootstepRingImg.color = c;
            }

            SyncBridgeZoneCalloutFromHero(force: false);

            if (m_ZoneAudioBadgeImg != null && m_ZoneAudioBadgeImg.gameObject.activeInHierarchy)
            {
                bool audible = radiusM > 1f;
                m_ZoneAudioBadgeImg.sprite = GetSprite(audible ? "Icon_Sound_Loud" : "Icon_Sound_Silent");
                m_ZoneAudioBadgeImg.color = audible ? ColAmberGold : ColTealSoft;
            }

            if (m_MinimapSpikeImg != null && m_MinimapSpikeRt != null)
            {
                bool showSpike = spikeController != null &&
                                 (spikeController.State == BranchSpikeState.Planted ||
                                  spikeController.State == BranchSpikeState.Defusing);
                if (m_MinimapSpikeImg.gameObject.activeSelf != showSpike)
                    m_MinimapSpikeImg.gameObject.SetActive(showSpike);

                if (showSpike)
                {
                    m_MinimapSpikeRt.anchoredPosition = WorldToMinimapLocalPos(spikeController.PlantedPosition);
                    float pulse = 1.0f + 0.16f * Mathf.Sin(Time.unscaledTime * 7.0f);
                    m_MinimapSpikeRt.localScale = new Vector3(pulse, pulse, 1f);
                }
            }
        }

        private void RefreshScoreboard(bool force)
        {
            if (m_TimerText == null)
                return;

            BranchRoundPhase phase = roundManager != null ? roundManager.CurrentPhase : BranchRoundPhase.Live;
            float timeRem = roundManager != null ? roundManager.PhaseTimeRemaining : 100f;
            if (phase == BranchRoundPhase.SpikePlanted && spikeController != null)
                timeRem = spikeController.DetonateTimeRemaining;

            int secInt = Mathf.CeilToInt(Mathf.Max(0f, timeRem));
            if (force || secInt != m_LastTimerSeconds || phase != m_LastRoundPhase)
            {
                m_LastTimerSeconds = secInt;
                int mins = secInt / 60;
                int secs = secInt % 60;

                m_Sb.Clear();
                if (phase == BranchRoundPhase.SpikePlanted)
                {
                    if (secInt < 10) m_Sb.Append('0');
                    m_Sb.Append(secInt);
                    m_Sb.Append('s');
                }
                else
                {
                    m_Sb.Append(mins);
                    m_Sb.Append(':');
                    if (secs < 10) m_Sb.Append('0');
                    m_Sb.Append(secs);
                }
                m_TimerText.text = m_Sb.ToString();
                m_TimerText.color = phase == BranchRoundPhase.SpikePlanted
                    ? (secInt <= 10 ? ColCoral : ColAmberGold)
                    : (secInt <= 10 && phase == BranchRoundPhase.Live ? ColCoral : ColIvory);
            }

            if (force || phase != m_LastRoundPhase)
            {
                m_LastRoundPhase = phase;
                int roundNum = roundManager != null ? roundManager.RoundNumber : 1;

                if (m_PhaseMiniText != null)
                {
                    switch (phase)
                    {
                        case BranchRoundPhase.BuyPhase:
                            m_PhaseMiniText.text = $"BUY · R{roundNum}";
                            m_PhaseMiniText.color = ColTealSoft;
                            break;
                        case BranchRoundPhase.SpikePlanted:
                            string site = spikeController != null && !string.IsNullOrEmpty(spikeController.PlantedSiteId)
                                ? spikeController.PlantedSiteId : "A";
                            m_PhaseMiniText.text = $"BRIDGE {site}";
                            m_PhaseMiniText.color = ColCoral;
                            break;
                        case BranchRoundPhase.PostRound:
                            m_PhaseMiniText.text = $"END · R{roundNum}";
                            m_PhaseMiniText.color = ColAmberGold;
                            break;
                        default:
                            m_PhaseMiniText.text = $"ROUND {roundNum}";
                            m_PhaseMiniText.color = ColAmberGold;
                            break;
                    }
                }

                UpdateUrgentPhaseBanner(phase);
            }

            int atkScore = roundManager != null ? roundManager.AttackerScore : 0;
            int defScore = roundManager != null ? roundManager.DefenderScore : 0;
            if (force || atkScore != m_LastAtkScore)
            {
                m_LastAtkScore = atkScore;
                if (m_AtkScoreText != null) m_AtkScoreText.text = atkScore.ToString();
            }
            if (force || defScore != m_LastDefScore)
            {
                m_LastDefScore = defScore;
                if (m_DefScoreText != null) m_DefScoreText.text = defScore.ToString();
            }

            int atkAlive = roundManager != null ? roundManager.AttackerAliveCount : 5;
            int defAlive = roundManager != null ? roundManager.DefenderAliveCount : 5;
            if (force || atkAlive != m_LastAtkAlive)
            {
                m_LastAtkAlive = atkAlive;
                RefreshPortraitRow(m_AtkPortraitFrames, m_AtkPortraitBusts, atkAlive, isAttacker: true);
            }
            if (force || defAlive != m_LastDefAlive)
            {
                m_LastDefAlive = defAlive;
                RefreshPortraitRow(m_DefPortraitFrames, m_DefPortraitBusts, defAlive, isAttacker: false);
            }
        }

        private void UpdateUrgentPhaseBanner(BranchRoundPhase phase)
        {
            if (m_PhaseBannerGo == null || m_PhaseBannerText == null)
                return;

            // V7 CODM Buy-Phase Freeze Banner (compact cool-cyan pill below scoreboard; hidden during Live combat!)
            if (phase == BranchRoundPhase.Live)
            {
                m_PhaseBannerGo.SetActive(false);
                m_PhaseBannerText.gameObject.SetActive(false);
                return;
            }

            m_PhaseBannerGo.SetActive(true);
            m_PhaseBannerText.gameObject.SetActive(true);

            if (phase == BranchRoundPhase.BuyPhase)
            {
                m_PhaseBannerText.text = "BUY PHASE — LOOK & EQUIP";
                m_PhaseBannerText.color = ColTealSoft;
                if (m_PhaseBannerIcon != null)
                {
                    m_PhaseBannerIcon.sprite = GetSprite("Icon_Team_Attacker");
                    m_PhaseBannerIcon.color = ColTealSoft;
                }
            }
            else if (phase == BranchRoundPhase.SpikePlanted)
            {
                string site = spikeController != null && !string.IsNullOrEmpty(spikeController.PlantedSiteId)
                    ? spikeController.PlantedSiteId : "A";
                m_PhaseBannerText.text = $"SPLITTER STABBED · BRIDGE {site}";
                m_PhaseBannerText.color = ColCoral;
                if (m_PhaseBannerIcon != null)
                {
                    m_PhaseBannerIcon.sprite = GetSprite("Icon_Spike_Plant");
                    m_PhaseBannerIcon.color = ColCoral;
                }
            }
            else if (phase == BranchRoundPhase.PostRound)
            {
                string winner = roundManager != null && roundManager.LastWinner == BranchTeam.Defender ? "KEEPERS WIN" : "BREAKERS WIN";
                string reason = roundManager != null && !string.IsNullOrEmpty(roundManager.LastWinReason)
                    ? roundManager.LastWinReason.ToUpperInvariant() : "ROUND COMPLETE";
                m_PhaseBannerText.text = $"{winner} · {reason}";
                m_PhaseBannerText.color = ColAmberGold;
                if (m_PhaseBannerIcon != null)
                {
                    m_PhaseBannerIcon.sprite = GetSprite(roundManager != null && roundManager.LastWinner == BranchTeam.Defender
                        ? "Icon_Team_Defender" : "Icon_Team_Attacker");
                    m_PhaseBannerIcon.color = ColAmberGold;
                }
            }
        }

        private void RefreshPortraitRow(Image[] frames, Image[] busts, int aliveCount, bool isAttacker)
        {
            Sprite aliveSprite = GetSprite("Portrait_Slot_Alive");
            Sprite deadSprite = GetSprite("Portrait_Slot_Dead");
            Color aliveTint = isAttacker ? new Color(0.75f, 0.96f, 1.00f, 0.96f) : new Color(1.00f, 0.72f, 0.75f, 0.96f);

            for (int i = 0; i < 5; i++)
            {
                bool alive = i < aliveCount;
                if (frames[i] != null)
                {
                    frames[i].sprite = alive ? aliveSprite : deadSprite;
                    frames[i].color = alive ? aliveTint : new Color(0.72f, 0.76f, 0.82f, 0.70f);
                }
                if (busts[i] != null)
                    busts[i].enabled = alive;
            }
        }

        private void UpdateCombatArcStates(float dt)
        {
            bool isAds = cameraRig != null && cameraRig.IsAds;
            bool isRightShoulder = cameraRig == null || cameraRig.IsRightShoulder;
            bool isCrouching = heroController != null && heroController.IsCrouching;
            bool isSliding = heroController != null && heroController.IsSliding;
            bool isSlideJumping = heroController != null && heroController.IsSlideJumping;
            bool showSlidePrompt = isSliding || (heroController != null && heroController.CanStartSlideNow);

            float targetAlpha = (!isRightShoulder && isAds) ? leftShoulderAdsRightArcAlpha : 1.0f;
            m_SmoothedRightAlpha = Mathf.MoveTowards(m_SmoothedRightAlpha, targetAlpha, dt * 6.5f);
            if (m_RightArcCanvasGroup != null) m_RightArcCanvasGroup.alpha = m_SmoothedRightAlpha;
            if (m_RightArcV6IconGroup != null) m_RightArcV6IconGroup.alpha = m_SmoothedRightAlpha;
            if (m_RightArcTextGroup != null) m_RightArcTextGroup.alpha = m_SmoothedRightAlpha;

            if (m_AdsBtnBg != null) m_AdsBtnBg.color = isAds ? ColGlassActive : ColGlassNormal;

            // Dynamic Crouch / Slide visual icon & label feedback!
            m_IsSlideButtonMode = showSlidePrompt;
            if (m_CrouchSlideBtnBg != null)
            {
                m_CrouchSlideBtnBg.color = isSliding
                    ? ColGlassPressed
                    : (isCrouching || showSlidePrompt ? ColGlassActive : ColGlassNormal);
            }
            if (m_CrouchSlideIconImg != null)
            {
                m_CrouchSlideIconImg.sprite = GetV6Sprite(showSlidePrompt ? "V6_Icon_Slide" : "V6_Icon_Crouch");
                m_CrouchSlideIconImg.color = isSliding ? ColAmberGold : (showSlidePrompt ? ColTealSoft : ColIvory);
            }
            if (m_CrouchSlideLabel != null)
            {
                string targetLbl = showSlidePrompt ? "SLIDE" : "CROUCH";
                if (m_CrouchSlideLabel.text != targetLbl)
                    m_CrouchSlideLabel.text = targetLbl;
                m_CrouchSlideLabel.color = isSliding ? ColAmberGold : (showSlidePrompt ? ColTealSoft : ColSubtleText);
            }

            // Dynamic Jump / Slide-Jump highlight while actively sliding!
            if (m_JumpBtnBg != null)
                m_JumpBtnBg.color = (isSliding || isSlideJumping) ? ColGlassPressed : ColGlassNormal;
            if (m_JumpIconImg != null)
                m_JumpIconImg.color = (isSliding || isSlideJumping) ? ColAmberGold : ColIvory;
            if (m_JumpLabel != null)
            {
                string jumpLbl = isSliding ? "SLIDE JMP" : "JUMP";
                if (m_JumpLabel.text != jumpLbl)
                    m_JumpLabel.text = jumpLbl;
                m_JumpLabel.color = (isSliding || isSlideJumping) ? ColAmberGold : ColSubtleText;
            }

            // V7 Splitter quick-equip active highlight (works during Buy-Phase Freeze AND Active Round!)
            bool holdingSplitter = heroController != null && heroController.IsHoldingSplitter;
            if (m_SplitterBtnBg != null)
                m_SplitterBtnBg.color = holdingSplitter ? ColGlassActive : ColGlassNormal;
            if (m_SplitterIconImg != null)
                m_SplitterIconImg.color = holdingSplitter ? ColTealSoft : ColIvory;
            if (m_SplitterLabel != null)
                m_SplitterLabel.color = holdingSplitter ? ColAmberGold : ColSubtleText;

            if (m_SwapLeftPip != null && m_SwapRightPip != null)
            {
                m_SwapLeftPip.color  = !isRightShoulder ? ColTeal : new Color(0.55f, 0.62f, 0.72f, 0.45f);
                m_SwapRightPip.color =  isRightShoulder ? ColTeal : new Color(0.55f, 0.62f, 0.72f, 0.45f);
            }
            if (m_SwapLeftLabel != null && m_SwapRightLabel != null)
            {
                m_SwapLeftLabel.color  = !isRightShoulder ? ColTealSoft : ColSubtleText;
                m_SwapRightLabel.color =  isRightShoulder ? ColTealSoft : ColSubtleText;
            }
        }

        private void UpdateLocalSkillTimers(float dt)
        {
            for (int i = 0; i < ExactSkillSlotCount; i++)
            {
                float rem = m_LocalSkillCooldownTimers[i];
                float maxCd = m_LocalSkillCooldownMax[i];

                if (i == 1 && heroController != null && heroController.signatureAbilityEnabled)
                {
                    rem = heroController.SignatureCooldownRemaining;
                    maxCd = Mathf.Max(0.1f, heroController.signatureCooldown);
                }
                else if (rem > 0f)
                {
                    rem = Mathf.Max(0f, rem - dt);
                    m_LocalSkillCooldownTimers[i] = rem;
                }

                bool cooling = rem > 0.05f;
                bool isUlt = i == 2;

                if (m_SkillRadialFills[i] != null)
                {
                    m_SkillRadialFills[i].fillAmount = cooling ? Mathf.Clamp01(1f - rem / Mathf.Max(0.1f, maxCd)) : 1f;
                    m_SkillRadialFills[i].color = cooling
                        ? new Color(0.65f, 0.72f, 0.82f, 0.75f)
                        : (isUlt ? ColAmberGold : ColTeal);
                }

                if (m_SkillCooldownTexts[i] != null)
                {
                    if (m_SkillCooldownTexts[i].gameObject.activeSelf != cooling)
                        m_SkillCooldownTexts[i].gameObject.SetActive(cooling);
                    if (cooling)
                        m_SkillCooldownTexts[i].text = Mathf.CeilToInt(rem).ToString();
                }

                if (m_SkillFrameBgs[i] != null)
                {
                    Color c = m_SkillFrameBgs[i].color;
                    c.a = cooling ? 0.86f : 0.98f;
                    m_SkillFrameBgs[i].color = c;
                }

                if (m_SkillIcons[i] != null)
                {
                    Color ic = m_SkillIcons[i].color;
                    ic.a = cooling ? 0.60f : 1.00f;
                    m_SkillIcons[i].color = ic;
                }
            }
        }

        private void RefreshVitalsAndSlingshotPanel(bool force)
        {
            bool melee = heroController != null && heroController.IsMeleeEquipped;
            BranchHeldObjectType held = heroController != null ? heroController.HeldItem : BranchHeldObjectType.Slingshot;
            bool holdingSplitter = !melee && held == BranchHeldObjectType.Splitter;
            float draw01 = (!holdingSplitter && weaponConvergence != null) ? weaponConvergence.SlingshotDraw01 : 0f;
            bool drawing = !melee && !holdingSplitter && draw01 > 0.18f;

            if (m_DrawTensionBarFill != null)
            {
                m_DrawTensionBarFill.fillAmount = melee ? 0f : (holdingSplitter ? 1.0f : Mathf.Lerp(0.28f, 1.0f, draw01));
                m_DrawTensionBarFill.color = holdingSplitter ? ColTeal : (drawing ? ColAmberGold : ColTealSoft);
            }

            if (force || melee != m_LastMeleeEquipped || drawing != m_LastDrawingSlingshot || held != m_LastHeldItem)
            {
                m_LastMeleeEquipped = melee;
                m_LastDrawingSlingshot = drawing;
                m_LastHeldItem = held;

                if (m_WeaponNameText != null)
                {
                    m_WeaponNameText.text = melee ? "HANDS" : (holdingSplitter ? "SPLITTER" : (drawing ? "DRAWN" : "TIRADOR"));
                    m_WeaponNameText.color = holdingSplitter ? ColTealSoft : (drawing ? ColAmberGold : ColIvory);
                }
                if (m_PouchReadoutText != null)
                {
                    m_PouchReadoutText.text = melee ? "SPRINT" : (holdingSplitter ? "BRIDGE" : "INF BATO");
                    m_PouchReadoutText.color = holdingSplitter ? ColAmberGold : (drawing ? ColAmberGold : ColTealSoft);
                }
                if (m_WeaponSilhouetteImg != null)
                {
                    m_WeaponSilhouetteImg.sprite = GetV6Sprite(holdingSplitter ? "V6_Icon_GuavaSplitter" : "V6_Icon_GuavaSlingshot");
                    m_WeaponSilhouetteImg.rectTransform.sizeDelta = holdingSplitter ? new Vector2(44f, 44f) : new Vector2(64f, 38f);
                    m_WeaponSilhouetteImg.color = holdingSplitter ? ColTealSoft : (drawing ? ColAmberGold : ColIvory);
                }
                if (m_PebblePouchBadgeImg != null)
                {
                    m_PebblePouchBadgeImg.enabled = !melee && !holdingSplitter;
                    m_PebblePouchBadgeImg.color = drawing ? ColAmberGold : ColTealSoft;
                }
            }

            if (force)
            {
                if (m_HpText != null) m_HpText.text = displayHealth.ToString();
                if (m_ArmorText != null) m_ArmorText.text = displayArmor.ToString();
                if (m_HpBarFill != null) m_HpBarFill.fillAmount = Mathf.Clamp01(displayHealth / 100f);
                if (m_ArmorBarFill != null) m_ArmorBarFill.fillAmount = Mathf.Clamp01(displayArmor / 50f);
            }
        }

        private void UpdateCrosshairAndRedX(float dt)
        {
            if (m_CrosshairGroup == null)
                return;

            float targetSpread = weaponConvergence != null ? weaponConvergence.CurrentCrosshairSpreadPx : 4.5f;
            targetSpread = Mathf.Clamp(targetSpread, 3.5f, 26f);
            m_SmoothedSpreadPx = Mathf.Lerp(m_SmoothedSpreadPx, targetSpread, 1f - Mathf.Exp(-24f * dt));

            float offset = 5f + m_SmoothedSpreadPx;
            if (m_CrossTickTop != null)   m_CrossTickTop.anchoredPosition   = new Vector2(0f, offset);
            if (m_CrossTickBot != null)   m_CrossTickBot.anchoredPosition   = new Vector2(0f, -offset);
            if (m_CrossTickLeft != null)  m_CrossTickLeft.anchoredPosition  = new Vector2(-offset, 0f);
            if (m_CrossTickRight != null) m_CrossTickRight.anchoredPosition = new Vector2(offset, 0f);

            bool obstructed = weaponConvergence != null && weaponConvergence.IsObstructed;
            m_CrosshairGroup.alpha = obstructed ? 0.45f : 1.0f;

            if (m_RedXMarkerImg != null && m_RedXMarkerRt != null)
            {
                bool showRedX = obstructed && weaponConvergence.ObstructionScreenPos.z > 0.05f;
                if (m_RedXMarkerImg.gameObject.activeSelf != showRedX)
                    m_RedXMarkerImg.gameObject.SetActive(showRedX);

                if (showRedX && m_SafeAreaRect != null)
                {
                    Vector2 screenPt = new Vector2(weaponConvergence.ObstructionScreenPos.x, weaponConvergence.ObstructionScreenPos.y);
                    if (RectTransformUtility.ScreenPointToLocalPointInRectangle(m_SafeAreaRect, screenPt, null, out Vector2 localPt))
                        m_RedXMarkerRt.anchoredPosition = localPt;
                }
            }
        }

        private void UpdateContextualPrompt()
        {
            if (m_ContextPillGo == null || heroController == null)
                return;

            Vector3 heroPos = heroController.transform.position;

            if (spikeController != null)
            {
                string lorePrompt = FormatSplitterContextPrompt(spikeController, heroPos);
                if (!string.IsNullOrEmpty(lorePrompt))
                {
                    m_ContextIsSpikeAction = true;
                    SetContextPillActive(true);
                    if (m_ContextIconImg != null)
                    {
                        m_ContextIconImg.sprite = GetSprite("Icon_Spike_Plant");
                        m_ContextIconImg.color = ColAmberGold;
                    }
                    if (m_ContextPromptText != null) m_ContextPromptText.text = lorePrompt;
                    if (m_ContextProgressFill != null)
                    {
                        m_ContextProgressFill.fillAmount = spikeController.ActionProgress01;
                        m_ContextProgressFill.color = spikeController.State == BranchSpikeState.Defusing ? ColTeal : ColAmberGold;
                    }
                    return;
                }
            }

            m_ContextIsSpikeAction = false;
            BranchDestructibleShutter aimedShutter = FindAimedIntactShutter(heroPos);
            if (aimedShutter != null)
            {
                SetContextPillActive(true);
                if (m_ContextIconImg != null)
                {
                    m_ContextIconImg.sprite = GetSprite("Icon_Shutter_Break");
                    m_ContextIconImg.color = ColAmberGold;
                }
                if (m_ContextPromptText != null)
                    m_ContextPromptText.text = $"[SLING] BREAK SHUTTER · {Mathf.CeilToInt(aimedShutter.CurrentHealth)} HP";
                if (m_ContextProgressFill != null)
                {
                    float hpFrac = aimedShutter.maxHealth > 0f ? Mathf.Clamp01(aimedShutter.CurrentHealth / aimedShutter.maxHealth) : 0f;
                    m_ContextProgressFill.fillAmount = hpFrac;
                    m_ContextProgressFill.color = ColAmberGold;
                }
                return;
            }

            SetContextPillActive(false);
        }

        private static string FormatSplitterContextPrompt(BranchSpikeController sc, Vector3 heroPos)
        {
            if (sc == null)
                return string.Empty;
            if (sc.State == BranchSpikeState.Planting)
                return $"STABBING SPLITTER... {(sc.ActionProgress01 * 100f):0}%";
            if (sc.State == BranchSpikeState.Defusing)
                return $"PULLING SPLITTER... {(sc.ActionProgress01 * 100f):0}%";
            if (sc.CanPlant(heroPos, out string site))
                return $"[HOLD] STAB SPLITTER · BRIDGE {site}";
            if (sc.CanDefuse(heroPos))
                return sc.HalfDefuseCheckpointReached ? "[HOLD] PULL SPLITTER (HALF)" : "[HOLD] PULL SPLITTER";
            return string.Empty;
        }

        private void SetContextPillActive(bool active)
        {
            if (m_ContextPillGo != null && m_ContextPillGo.activeSelf != active)
                m_ContextPillGo.SetActive(active);
            if (m_ContextPromptText != null && m_ContextPromptText.gameObject.activeSelf != active)
                m_ContextPromptText.gameObject.SetActive(active);
        }

        private void UpdateSmokeAndFlashBlinds()
        {
            float smokeBlind = BranchTacticalSmoke.CurrentViewportBlind01;
            bool showSmoke = smokeBlind > 0.005f;
            if (m_SmokeCoreImg != null)
            {
                if (m_SmokeCoreImg.gameObject.activeSelf != showSmoke)
                    m_SmokeCoreImg.gameObject.SetActive(showSmoke);
                if (showSmoke)
                    m_SmokeCoreImg.color = new Color(ColSmokeBlind.r, ColSmokeBlind.g, ColSmokeBlind.b, smokeBlind * 0.94f);
            }
            if (m_SmokeVignetteImg != null)
            {
                if (m_SmokeVignetteImg.gameObject.activeSelf != showSmoke)
                    m_SmokeVignetteImg.gameObject.SetActive(showSmoke);
                if (showSmoke)
                    m_SmokeVignetteImg.color = new Color(0.18f, 0.24f, 0.32f, smokeBlind * 0.98f);
            }

            float flashBlind = BranchFlashEvaluator.CurrentFlashBlind01;
            bool showFlash = flashBlind > 0.005f;
            if (m_FlashBlindImg != null)
            {
                if (m_FlashBlindImg.gameObject.activeSelf != showFlash)
                    m_FlashBlindImg.gameObject.SetActive(showFlash);
                if (showFlash)
                    m_FlashBlindImg.color = new Color(ColFlashBlind.r, ColFlashBlind.g, ColFlashBlind.b, Mathf.Clamp01(flashBlind));
            }
        }

        // =====================================================================
        // TOUCH & INTERACTION HANDLERS
        // =====================================================================

        private void OnWalkLockButtonTapped()
        {
            if (m_AutoRunLocked)
            {
                m_AutoRunLocked = false;
                if (m_ThumbKnobRt != null) m_ThumbKnobRt.anchoredPosition = Vector2.zero;
                if (m_ThumbKnobImg != null) m_ThumbKnobImg.color = ColIvory;
                ReleaseStickPreservingWalkLock();
            }
            else
            {
                m_WalkLocked = !m_WalkLocked;
                if (heroController != null)
                    heroController.SetSilentWalkLock(m_WalkLocked);
            }

            RefreshWalkAutoRunVisual();
        }

        private void OnThumbPointerDown(BaseEventData baseData)
        {
            if (!(baseData is PointerEventData ped) || m_ThumbTouchZone == null || m_ThumbBaseRt == null)
                return;

            m_ThumbActive = true;
            m_ThumbPointerId = ped.pointerId;
            if (m_AutoRunLocked)
            {
                m_AutoRunLocked = false;
                RefreshWalkAutoRunVisual();
            }

            if (RectTransformUtility.ScreenPointToLocalPointInRectangle(m_ThumbTouchZone, ped.position, ped.pressEventCamera, out Vector2 localPt))
            {
                float cx = Mathf.Clamp(localPt.x, 94f, m_ThumbTouchZone.rect.width - 94f);
                float cy = Mathf.Clamp(localPt.y, 94f, m_ThumbTouchZone.rect.height - 94f);
                m_ThumbBaseRt.anchoredPosition = new Vector2(cx, cy);
                UpdateThumbstickFromPointer(ped);
            }
        }

        private void OnThumbDrag(BaseEventData baseData)
        {
            if (!m_ThumbActive || !(baseData is PointerEventData ped))
                return;
            if (m_ThumbPointerId != int.MinValue && ped.pointerId != m_ThumbPointerId)
                return;
            UpdateThumbstickFromPointer(ped);
        }

        private void OnThumbPointerUp(BaseEventData baseData)
        {
            if (baseData is PointerEventData ped && m_ThumbPointerId != int.MinValue && ped.pointerId != m_ThumbPointerId)
                return;

            m_ThumbActive = false;
            m_ThumbPointerId = int.MinValue;

            if (m_ThumbBaseRt != null) m_ThumbBaseRt.anchoredPosition = m_ThumbRestPos;

            if (m_AutoRunLocked)
            {
                if (m_ThumbKnobRt != null) m_ThumbKnobRt.anchoredPosition = new Vector2(0f, thumbstickMaxRadius);
                if (m_ThumbKnobImg != null) m_ThumbKnobImg.color = ColAmberGold;
                UpdateAutoRunFeed();
                return;
            }

            if (m_ThumbKnobRt != null) m_ThumbKnobRt.anchoredPosition = Vector2.zero;
            if (m_ThumbKnobImg != null) m_ThumbKnobImg.color = ColIvory;

            ReleaseStickPreservingWalkLock();
        }

        private void ReleaseStickPreservingWalkLock()
        {
            if (touchInputRouter != null)
            {
                touchInputRouter.ReleaseVirtualStick(preserveSilentWalkLock: m_WalkLocked);
            }
            else if (heroController != null)
            {
                heroController.ClearSyntheticInput();
                if (m_WalkLocked)
                    heroController.SetSilentWalkLock(true);
            }
        }

        private void UpdateThumbstickFromPointer(PointerEventData ped)
        {
            if (m_ThumbBaseRt == null)
                return;

            if (RectTransformUtility.ScreenPointToLocalPointInRectangle(m_ThumbBaseRt, ped.position, ped.pressEventCamera, out Vector2 localPt))
            {
                bool inAutoRunDetent = localPt.y > thumbstickMaxRadius * 1.25f && Mathf.Abs(localPt.x) < thumbstickMaxRadius * 0.48f;
                if (inAutoRunDetent)
                {
                    if (!m_AutoRunLocked || m_WalkLocked)
                    {
                        m_AutoRunLocked = true;
                        m_WalkLocked = false;
                        RefreshWalkAutoRunVisual();
                    }
                }
                else if (m_AutoRunLocked && localPt.y < thumbstickMaxRadius * 0.90f)
                {
                    m_AutoRunLocked = false;
                    RefreshWalkAutoRunVisual();
                }

                Vector2 clamped = Vector2.ClampMagnitude(localPt, thumbstickMaxRadius);
                if (m_ThumbKnobRt != null)
                    m_ThumbKnobRt.anchoredPosition = clamped;

                Vector2 norm = clamped / Mathf.Max(1f, thumbstickMaxRadius);
                float mag = norm.magnitude;

                bool inSilentZone = !m_AutoRunLocked && (m_WalkLocked || (mag > 0.05f && mag <= 0.60f));
                if (m_ThumbKnobImg != null)
                    m_ThumbKnobImg.color = m_AutoRunLocked ? ColAmberGold : (inSilentZone ? ColTealSoft : ColIvory);

                if (touchInputRouter != null)
                    touchInputRouter.SetVirtualStickMove(norm, silentWalkLock: m_WalkLocked && !m_AutoRunLocked);
                else if (heroController != null)
                    heroController.SetMobileMoveInput(norm, silentWalkLock: m_WalkLocked && !m_AutoRunLocked);
            }
        }

        private void RefreshWalkAutoRunVisual()
        {
            if (m_WalkLockBadgeBg != null)
            {
                m_WalkLockBadgeBg.color = m_AutoRunLocked
                    ? ColGlassPressed
                    : (m_WalkLocked ? ColGlassActive : new Color(1f, 1f, 1f, 0.94f));
            }
            if (m_WalkLockIconImg != null)
            {
                m_WalkLockIconImg.sprite = GetSprite(m_AutoRunLocked ? "Icon_AutoRun" : "Icon_SilentWalk");
                m_WalkLockIconImg.color = m_AutoRunLocked ? ColAmberGold : ColTealSoft;
            }
            if (m_WalkLockLabel != null)
            {
                m_WalkLockLabel.text = m_AutoRunLocked ? "AUTO" : (m_WalkLocked ? "SILENT" : "WALK");
                m_WalkLockLabel.color = m_AutoRunLocked ? ColAmberGold : (m_WalkLocked ? ColTealSoft : ColIvory);
            }
        }

        private void TriggerSkillSlot(int slotIndex)
        {
            if (slotIndex < 0 || slotIndex >= ExactSkillSlotCount)
                return;
            if (m_LocalSkillCooldownTimers[slotIndex] > 0.05f)
                return;

            if (touchInputRouter != null)
                touchInputRouter.OnAbilityPressed(slotIndex);
            else if (slotIndex == 1 && heroController != null && heroController.signatureAbilityEnabled)
                heroController.TryUseSignatureAbility();

            if (slotIndex != 1 || heroController == null || !heroController.signatureAbilityEnabled)
                m_LocalSkillCooldownTimers[slotIndex] = m_LocalSkillCooldownMax[slotIndex];
        }

        private void SetSpikeInteractHeld(bool held)
        {
            if (touchInputRouter != null)
                touchInputRouter.OnInteractHoldChanged(held);
            else if (spikeController != null)
                spikeController.SetInteractHeld(held);
        }

        private void WireFireDragButton(GameObject targetGo, Image bgImg, RectTransform scaleRt, RectTransform iconScaleRt)
        {
            var trig = targetGo.AddComponent<EventTrigger>();
            AddEventTrigger(trig, EventTriggerType.PointerDown, data =>
            {
                int pid = data is PointerEventData ped ? ped.pointerId : -1;
                if (touchInputRouter != null) touchInputRouter.OnFireButtonDown(pid);
                else if (weaponConvergence != null) weaponConvergence.SetTriggerHeld(true);

                if (bgImg != null) bgImg.color = ColGlassPressed;
                if (scaleRt != null) scaleRt.localScale = new Vector3(0.93f, 0.93f, 1f);
                if (iconScaleRt != null) iconScaleRt.localScale = new Vector3(0.93f, 0.93f, 1f);
            });
            AddEventTrigger(trig, EventTriggerType.Drag, data =>
            {
                if (data is PointerEventData ped && ped.delta.sqrMagnitude > 1e-4f)
                {
                    if (touchInputRouter != null) touchInputRouter.OnFireButtonDrag(ped.delta);
                    else if (cameraRig != null) cameraRig.AddLookDelta(ped.delta, isTouch: true);
                }
            });
            AddEventTrigger(trig, EventTriggerType.PointerUp, data =>
            {
                int pid = data is PointerEventData ped ? ped.pointerId : -1;
                if (touchInputRouter != null) touchInputRouter.OnFireButtonUp(pid);
                else if (weaponConvergence != null) weaponConvergence.SetTriggerHeld(false);

                if (bgImg != null) bgImg.color = ColGlassNormal;
                if (scaleRt != null) scaleRt.localScale = Vector3.one;
                if (iconScaleRt != null) iconScaleRt.localScale = Vector3.one;
            });
        }

        private static void WireTouchPressButton(
            GameObject targetGo, RectTransform bgScaleRt, RectTransform iconScaleRt,
            UnityAction onPressed, bool triggerOnDown)
        {
            var trig = targetGo.AddComponent<EventTrigger>();
            AddEventTrigger(trig, EventTriggerType.PointerDown, _ =>
            {
                if (bgScaleRt != null) bgScaleRt.localScale = new Vector3(0.92f, 0.92f, 1f);
                if (iconScaleRt != null) iconScaleRt.localScale = new Vector3(0.92f, 0.92f, 1f);
                if (triggerOnDown)
                    onPressed?.Invoke();
            });
            AddEventTrigger(trig, EventTriggerType.PointerUp, _ =>
            {
                if (bgScaleRt != null) bgScaleRt.localScale = Vector3.one;
                if (iconScaleRt != null) iconScaleRt.localScale = Vector3.one;
                if (!triggerOnDown)
                    onPressed?.Invoke();
            });
        }

        private Image CreateCircleActionButton(
            string name, Transform parent, string iconSpriteName,
            Vector2 posFromBottomRight, float diameter, float iconSize,
            UnityAction onPressed, bool triggerOnDown = false)
        {
            Image bg = CreateAtlasImage(name, parent, "Btn_Circle_Glass",
                new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0.5f),
                posFromBottomRight, new Vector2(diameter, diameter), ColGlassNormal, raycast: true);

            CreateAtlasImage("Icon", bg.transform, iconSpriteName,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(iconSize, iconSize), ColIvory, raycast: false);

            WireTouchPressButton(bg.gameObject, bg.rectTransform, null, onPressed, triggerOnDown);
            return bg;
        }

        private Image CreateRadialRingOverlay(string name, Transform parent, float size, Color color)
        {
            Image img = CreateAtlasImage(name, parent, "Radial_Fill_Ring",
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(size, size), color, raycast: false);
            img.type = Image.Type.Filled;
            img.fillMethod = Image.FillMethod.Radial360;
            img.fillOrigin = (int)Image.Origin360.Top;
            img.fillClockwise = true;
            return img;
        }

        private Image CreatePillImage(
            string name, Transform parent,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta, Color color, bool raycast)
        {
            Image img = CreateAtlasImage(name, parent, "Btn_Pill_Glass",
                anchorMin, anchorMax, pivot, anchoredPos, sizeDelta, color, raycast: raycast, sliced: true);
            img.pixelsPerUnitMultiplier = 96f / Mathf.Max(16f, sizeDelta.y);
            return img;
        }

        // =====================================================================
        // V6 CRISP SDF VECTOR ICON SHEET (SINGLE 512x256 TEXTURE -> +1 SETPASS!)
        // Generates VALORANT-grade anti-aliased icons for Guava Slingshot (Tirador),
        // Slingshot Fire, Crouch (gunless), Tactical Slide, Jump (climbless), & Pebbles.
        // =====================================================================

        private void EnsureV6CustomIconSheet()
        {
            if (m_V6IconsTex != null && m_V6Sprites.Count > 0)
                return;

            const int texW = 512;
            const int texH = 256;
            m_V6IconsTex = new Texture2D(texW, texH, TextureFormat.RGBA32, mipChain: false, linear: false)
            {
                name = "T_UI_BRANCH_V6_SlingshotIcons",
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp
            };

            Color32[] pixels = new Color32[texW * texH];

            // Tile layout (Unity bottom-left origin):
            //   [0, 128, 192, 128] -> V6_Icon_GuavaSlingshot (wide weapon-panel Tirador silhouette!)
            //   [192, 128, 128, 128] -> V6_Icon_SlingshotFire (primary fire pull/release slingshot + pebble!)
            //   [320, 128, 128, 128] -> V6_Icon_Crouch (clean athletic crouch silhouette, zero gun!)
            //   [0, 0, 128, 128] -> V6_Icon_Slide (dynamic CODM/Fortnite tactical slide + speed lines!)
            //   [128, 0, 128, 128] -> V6_Icon_Jump (clean upward jump silhouette, zero climb/vault bar!)
            //   [256, 0, 128, 128] -> V6_Icon_PebblePouch (crisp 3-pebble bato cluster!)
            //   [384, 0, 128, 128] -> V6_Icon_GuavaSplitter (V7 sharpened dried-guava Splitter stake w/ rift vein -> 0 extra SetPass!)
            RasterizeSdfTile(pixels, texW, 0,   128, 192, 128, EvalGuavaSlingshotSdf, overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 192, 128, 128, 128, EvalSlingshotFireSdf,  overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 320, 128, 128, 128, EvalCrouchSdf,         overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 0,   0,   128, 128, EvalSlideSdf,          overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 128, 0,   128, 128, EvalJumpSdf,           overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 256, 0,   128, 128, EvalPebblePouchSdf,    overlayAccent: false);
            RasterizeSdfTile(pixels, texW, 384, 0,   128, 128, EvalGuavaSplitterSdf,  overlayAccent: true);

            m_V6IconsTex.SetPixels32(pixels);
            m_V6IconsTex.Apply(updateMipmaps: false, makeNoLongerReadable: true);

            RegisterV6Sprite("V6_Icon_GuavaSlingshot", new Rect(2,   130, 188, 124));
            RegisterV6Sprite("V6_Icon_SlingshotFire",  new Rect(194, 130, 124, 124));
            RegisterV6Sprite("V6_Icon_Crouch",         new Rect(322, 130, 124, 124));
            RegisterV6Sprite("V6_Icon_Slide",          new Rect(2,   2,   124, 124));
            RegisterV6Sprite("V6_Icon_Jump",           new Rect(130, 2,   124, 124));
            RegisterV6Sprite("V6_Icon_PebblePouch",    new Rect(258, 2,   124, 124));
            RegisterV6Sprite("V6_Icon_GuavaSplitter",  new Rect(386, 2,   124, 124));
        }

        private void RegisterV6Sprite(string name, Rect rect)
        {
            Sprite sp = Sprite.Create(m_V6IconsTex, rect, new Vector2(0.5f, 0.5f), 100f, 0u, SpriteMeshType.FullRect);
            sp.name = "SP_" + name;
            m_V6Sprites[name] = sp;
            m_CreatedSprites.Add(sp);
        }

        private Sprite GetV6Sprite(string name)
        {
            return m_V6Sprites.TryGetValue(name, out Sprite sp) ? sp : null;
        }

        private Image CreateV6IconImage(
            string name, Transform parent, string v6SpriteName,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = sizeDelta;

            var img = go.AddComponent<Image>();
            img.sprite = GetV6Sprite(v6SpriteName);
            img.color = color;
            img.raycastTarget = false;
            return img;
        }

        private delegate void SdfIconEvaluator(Vector2 p, out float dPrimary, out float dAccent);

        private static void RasterizeSdfTile(Color32[] dst, int texW, int ox, int oy, int w, int h, SdfIconEvaluator eval, bool overlayAccent = false)
        {
            float halfW = w * 0.5f;
            float halfH = h * 0.5f;
            float invScale = 1f / Mathf.Min(halfW, halfH);
            float aaWidth = 1.65f * invScale;
            float shadowSoft = 5.2f * invScale;
            Vector2 shadowOff = new Vector2(-2.0f * invScale, 2.8f * invScale);

            for (int y = 0; y < h; y++)
            {
                int row = (oy + y) * texW + ox;
                float ny = (y + 0.5f - halfH) * invScale;
                for (int x = 0; x < w; x++)
                {
                    float nx = (x + 0.5f - halfW) * invScale;
                    Vector2 p = new Vector2(nx, ny);

                    eval(p, out float dMain, out float dAccent);
                    eval(p + shadowOff, out float dShMain, out float dShAcc);

                    float dSh = Mathf.Min(dShMain, dShAcc);
                    float shadowA = (1f - SmoothStep(-shadowSoft * 0.35f, shadowSoft, dSh)) * 0.55f;
                    float mainA = 1f - SmoothStep(-aaWidth * 0.5f, aaWidth * 0.5f, dMain);
                    float accA = 1f - SmoothStep(-aaWidth * 0.5f, aaWidth * 0.5f, dAccent);

                    float r = 0.03f, g = 0.05f, b = 0.09f, a = shadowA;

                    if (!overlayAccent && accA > 0.001f)
                        BlendOver(ref r, ref g, ref b, ref a, 0.84f, 0.91f, 0.96f, accA * 0.88f);

                    if (mainA > 0.001f)
                    {
                        float shade = Mathf.Clamp01(0.92f + 0.08f * ny);
                        BlendOver(ref r, ref g, ref b, ref a, shade, shade, Mathf.Min(1f, shade + 0.02f), mainA);
                    }

                    if (overlayAccent && accA > 0.001f)
                        BlendOver(ref r, ref g, ref b, ref a, 0.34f, 0.90f, 1.00f, accA * 0.94f);

                    dst[row + x] = new Color32(
                        (byte)Mathf.Clamp(Mathf.RoundToInt(r * 255f), 0, 255),
                        (byte)Mathf.Clamp(Mathf.RoundToInt(g * 255f), 0, 255),
                        (byte)Mathf.Clamp(Mathf.RoundToInt(b * 255f), 0, 255),
                        (byte)Mathf.Clamp(Mathf.RoundToInt(a * 255f), 0, 255));
                }
            }
        }

        private static void BlendOver(ref float dr, ref float dg, ref float db, ref float da, float sr, float sg, float sb, float sa)
        {
            float outA = sa + da * (1f - sa);
            if (outA <= 1e-5f)
            {
                dr = dg = db = da = 0f;
                return;
            }
            dr = (sr * sa + dr * da * (1f - sa)) / outA;
            dg = (sg * sa + dg * da * (1f - sa)) / outA;
            db = (sb * sa + db * da * (1f - sa)) / outA;
            da = outA;
        }

        /// <summary>
        /// Wide weapon-card silhouette: angled dried-guava Y-branch slingshot (Tirador) + twin pulled rubber bands + leather pouch + pebble!
        /// Tile coords: X in [-1.5, +1.5], Y in [-1.0, +1.0].
        /// </summary>
        private static void EvalGuavaSlingshotSdf(Vector2 p, out float dMain, out float dAccent)
        {
            // Organic gnarled dried-guava Y-fork tilted heroically toward upper-right
            float stem = SdSegment(p, new Vector2(-0.18f, -0.66f), new Vector2(0.18f, -0.08f)) - 0.105f;
            float forkUpper = Mathf.Min(
                SdSegment(p, new Vector2(0.16f, -0.10f), new Vector2(0.42f, 0.36f)) - 0.088f,
                SdSegment(p, new Vector2(0.42f, 0.36f), new Vector2(0.68f, 0.62f)) - 0.074f);
            float forkLower = Mathf.Min(
                SdSegment(p, new Vector2(0.16f, -0.10f), new Vector2(0.64f, -0.14f)) - 0.088f,
                SdSegment(p, new Vector2(0.64f, -0.14f), new Vector2(0.98f, 0.04f)) - 0.074f);
            // Braided twine lashing rings on prong tips
            float wrap1 = SdSegment(p, new Vector2(0.56f, 0.56f), new Vector2(0.68f, 0.48f)) - 0.048f;
            float wrap2 = SdSegment(p, new Vector2(0.88f, 0.06f), new Vector2(0.96f, -0.06f)) - 0.048f;
            // Stitched leather pouch cradling pebble pulled cleanly back-left
            Vector2 pouchCenter = new Vector2(-0.78f, 0.24f);
            float pouch = SdSegment(p, pouchCenter + new Vector2(-0.08f, -0.11f), pouchCenter + new Vector2(0.06f, 0.11f)) - 0.095f;
            float pebble = SdCircle(p, pouchCenter + new Vector2(0.10f, 0.03f), 0.115f);

            dMain = Mathf.Min(Mathf.Min(stem, Mathf.Min(forkUpper, forkLower)), Mathf.Min(Mathf.Min(wrap1, wrap2), Mathf.Min(pouch, pebble)));

            // Twin taut rubber bands connecting prong tips back to leather pouch + subtle launch streak
            float bandTop = SdSegment(p, new Vector2(0.64f, 0.58f), pouchCenter + new Vector2(0.03f, 0.08f)) - 0.034f;
            float bandBot = SdSegment(p, new Vector2(0.94f, 0.02f), pouchCenter + new Vector2(-0.02f, -0.08f)) - 0.034f;
            float arcJet = SdSegment(p, new Vector2(0.84f, 0.34f), new Vector2(1.22f, 0.54f)) - 0.026f;
            dAccent = Mathf.Min(Mathf.Min(bandTop, bandBot), arcJet);
        }

        /// <summary>
        /// Primary Fire button icon: upright bold dried-guava Y-fork slingshot launching a river pebble!
        /// </summary>
        private static void EvalSlingshotFireSdf(Vector2 p, out float dMain, out float dAccent)
        {
            float stem = SdSegment(p, new Vector2(0.0f, -0.74f), new Vector2(0.0f, -0.14f)) - 0.110f;
            float forkL = Mathf.Min(
                SdSegment(p, new Vector2(0.0f, -0.16f), new Vector2(-0.36f, 0.14f)) - 0.092f,
                SdSegment(p, new Vector2(-0.36f, 0.14f), new Vector2(-0.46f, 0.54f)) - 0.078f);
            float forkR = Mathf.Min(
                SdSegment(p, new Vector2(0.0f, -0.16f), new Vector2(0.36f, 0.14f)) - 0.092f,
                SdSegment(p, new Vector2(0.36f, 0.14f), new Vector2(0.46f, 0.54f)) - 0.078f);

            // Flying smooth river pebble centered cleanly above the fork
            float pebble = SdCircle(p, new Vector2(0.0f, 0.56f), 0.155f);
            dMain = Mathf.Min(Mathf.Min(stem, Mathf.Min(forkL, forkR)), pebble);

            // Taut V-bands snapping upward + twin launch speed chevrons
            float bandL = SdSegment(p, new Vector2(-0.44f, 0.48f), new Vector2(-0.11f, 0.24f)) - 0.036f;
            float bandR = SdSegment(p, new Vector2(0.44f, 0.48f), new Vector2(0.11f, 0.24f)) - 0.036f;
            float pouch = SdSegment(p, new Vector2(-0.12f, 0.24f), new Vector2(0.12f, 0.24f)) - 0.055f;
            float jetL = SdSegment(p, new Vector2(-0.16f, 0.78f), new Vector2(0.0f, 0.88f)) - 0.026f;
            float jetR = SdSegment(p, new Vector2(0.16f, 0.78f), new Vector2(0.0f, 0.88f)) - 0.026f;
            dAccent = Mathf.Min(Mathf.Min(Mathf.Min(bandL, bandR), pouch), Mathf.Min(jetL, jetR));
        }

        /// <summary>
        /// Clean athletic Crouch silhouette (ZERO gun/rifle!).
        /// </summary>
        private static void EvalCrouchSdf(Vector2 p, out float dMain, out float dAccent)
        {
            float head = SdCircle(p, new Vector2(0.08f, 0.44f), 0.165f);
            float torso = SdSegment(p, new Vector2(0.02f, 0.24f), new Vector2(-0.16f, -0.14f)) - 0.115f;
            float arm = SdSegment(p, new Vector2(0.04f, 0.14f), new Vector2(0.32f, -0.06f)) - 0.068f;
            float frontThigh = SdSegment(p, new Vector2(-0.12f, -0.14f), new Vector2(0.24f, -0.22f)) - 0.085f;
            float frontShin = SdSegment(p, new Vector2(0.24f, -0.22f), new Vector2(0.24f, -0.60f)) - 0.074f;
            float backKnee = SdSegment(p, new Vector2(-0.16f, -0.16f), new Vector2(-0.34f, -0.58f)) - 0.080f;
            float backFoot = SdSegment(p, new Vector2(-0.34f, -0.58f), new Vector2(-0.52f, -0.60f)) - 0.064f;

            dMain = Mathf.Min(head, Mathf.Min(torso, Mathf.Min(arm, Mathf.Min(frontThigh, Mathf.Min(frontShin, Mathf.Min(backKnee, backFoot))))));

            // Downward crouch chevron cue above silhouette
            float chevL = SdSegment(p, new Vector2(-0.22f, 0.78f), new Vector2(0.0f, 0.64f)) - 0.032f;
            float chevR = SdSegment(p, new Vector2(0.22f, 0.78f), new Vector2(0.0f, 0.64f)) - 0.032f;
            dAccent = Mathf.Min(chevL, chevR);
        }

        /// <summary>
        /// Dynamic CODM / Fortnite Tactical Slide silhouette with speed-lines!
        /// </summary>
        private static void EvalSlideSdf(Vector2 p, out float dMain, out float dAccent)
        {
            float head = SdCircle(p, new Vector2(-0.38f, 0.24f), 0.155f);
            float torso = SdSegment(p, new Vector2(-0.26f, 0.08f), new Vector2(0.04f, -0.26f)) - 0.105f;
            float backArm = SdSegment(p, new Vector2(-0.24f, 0.04f), new Vector2(-0.56f, -0.22f)) - 0.062f;
            float leadLeg = SdSegment(p, new Vector2(0.06f, -0.28f), new Vector2(0.68f, -0.44f)) - 0.080f;
            float tuckedThigh = SdSegment(p, new Vector2(0.02f, -0.30f), new Vector2(0.28f, -0.54f)) - 0.075f;
            float tuckedShin = SdSegment(p, new Vector2(0.28f, -0.54f), new Vector2(-0.08f, -0.58f)) - 0.068f;

            dMain = Mathf.Min(head, Mathf.Min(torso, Mathf.Min(backArm, Mathf.Min(leadLeg, Mathf.Min(tuckedThigh, tuckedShin)))));

            // Crisp angled slide speed lines + ground skid streak
            float s1 = SdSegment(p, new Vector2(-0.78f, 0.42f), new Vector2(-0.18f, 0.42f)) - 0.028f;
            float s2 = SdSegment(p, new Vector2(-0.82f, 0.18f), new Vector2(-0.56f, 0.18f)) - 0.024f;
            float skid = SdSegment(p, new Vector2(-0.62f, -0.68f), new Vector2(0.68f, -0.68f)) - 0.026f;
            dAccent = Mathf.Min(Mathf.Min(s1, s2), skid);
        }

        /// <summary>
        /// Clean athletic Jump silhouette leaping upward (ZERO vault/climb step bar!).
        /// </summary>
        private static void EvalJumpSdf(Vector2 p, out float dMain, out float dAccent)
        {
            float head = SdCircle(p, new Vector2(0.06f, 0.46f), 0.155f);
            float torso = SdSegment(p, new Vector2(0.02f, 0.28f), new Vector2(-0.08f, -0.10f)) - 0.105f;
            float armUp = SdSegment(p, new Vector2(0.04f, 0.22f), new Vector2(0.34f, 0.42f)) - 0.064f;
            float armBack = SdSegment(p, new Vector2(-0.02f, 0.18f), new Vector2(-0.34f, 0.06f)) - 0.062f;
            float frontKnee = SdSegment(p, new Vector2(-0.06f, -0.10f), new Vector2(0.28f, -0.12f)) - 0.080f;
            float frontShin = SdSegment(p, new Vector2(0.28f, -0.12f), new Vector2(0.18f, -0.46f)) - 0.070f;
            float backLeg = SdSegment(p, new Vector2(-0.10f, -0.12f), new Vector2(-0.36f, -0.52f)) - 0.076f;

            dMain = Mathf.Min(head, Mathf.Min(torso, Mathf.Min(armUp, Mathf.Min(armBack, Mathf.Min(frontKnee, Mathf.Min(frontShin, backLeg))))));

            // Dual upward jump boost chevrons beneath feet
            float c1L = SdSegment(p, new Vector2(-0.24f, -0.66f), new Vector2(0.0f, -0.52f)) - 0.030f;
            float c1R = SdSegment(p, new Vector2(0.24f, -0.66f), new Vector2(0.0f, -0.52f)) - 0.030f;
            float c2L = SdSegment(p, new Vector2(-0.18f, -0.82f), new Vector2(0.0f, -0.71f)) - 0.025f;
            float c2R = SdSegment(p, new Vector2(0.18f, -0.82f), new Vector2(0.0f, -0.71f)) - 0.025f;
            dAccent = Mathf.Min(Mathf.Min(c1L, c1R), Mathf.Min(c2L, c2R));
        }

        /// <summary>
        /// Crisp 3-river-pebble (bato) cluster badge for the Tirador pouch readout.
        /// </summary>
        private static void EvalPebblePouchSdf(Vector2 p, out float dMain, out float dAccent)
        {
            float p1 = SdCircle(p, new Vector2(-0.28f, -0.22f), 0.28f);
            float p2 = SdCircle(p, new Vector2(0.28f, -0.20f), 0.26f);
            float p3 = SdCircle(p, new Vector2(0.0f, 0.28f), 0.29f);
            dMain = Mathf.Min(p1, Mathf.Min(p2, p3));
            dAccent = 10f;
        }

        /// <summary>
        /// V7 Sharpened Dried Guava Branch Splitter stake silhouette: gnarled guava branch shaft, pruned twig stub,
        /// smoothly tapered whittled chisel point, braided abaca grip wraps & inlaid glowing cyan rift vein!
        /// </summary>
        private static void EvalGuavaSplitterSdf(Vector2 p, out float dMain, out float dAccent)
        {
            // Organic slightly curved guava wood stake with smooth continuous whittled taper to razor-sharp tip (+0.74, +0.76)
            float pommel = SdTaperedSegment(p, new Vector2(-0.68f, -0.66f), new Vector2(-0.22f, -0.24f), 0.122f, 0.114f);
            float midShaft = SdTaperedSegment(p, new Vector2(-0.22f, -0.24f), new Vector2(0.14f, 0.12f), 0.114f, 0.106f);
            float chiselStake = SdTaperedSegment(p, new Vector2(0.14f, 0.12f), new Vector2(0.76f, 0.76f), 0.106f, 0.016f);

            // Authentic pruned guava twig nub jutting organically off lower shaft
            float twigStub = SdTaperedSegment(p, new Vector2(-0.34f, -0.34f), new Vector2(-0.58f, -0.04f), 0.068f, 0.044f);

            dMain = Mathf.Min(Mathf.Min(pommel, midShaft), Mathf.Min(chiselStake, twigStub));

            // Braided abaca grip wrap bands + glowing cyan inlaid rift vein along the whittled stake tip!
            float wrap1 = SdSegment(p, new Vector2(-0.22f, -0.06f), new Vector2(-0.06f, -0.24f)) - 0.025f;
            float wrap2 = SdSegment(p, new Vector2(-0.10f, 0.06f), new Vector2(0.06f, -0.12f)) - 0.025f;
            float riftVein = SdTaperedSegment(p, new Vector2(0.18f, 0.16f), new Vector2(0.64f, 0.64f), 0.032f, 0.012f);
            dAccent = Mathf.Min(Mathf.Min(wrap1, wrap2), riftVein);
        }

        private static float SdTaperedSegment(Vector2 p, Vector2 a, Vector2 b, float rA, float rB)
        {
            Vector2 pa = p - a;
            Vector2 ba = b - a;
            float denom = Vector2.Dot(ba, ba);
            float h = denom > 1e-6f ? Mathf.Clamp01(Vector2.Dot(pa, ba) / denom) : 0f;
            return (pa - ba * h).magnitude - Mathf.Lerp(rA, rB, h);
        }

        private static float SdCircle(Vector2 p, Vector2 center, float r)
        {
            return (p - center).magnitude - r;
        }

        private static float SdSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 pa = p - a;
            Vector2 ba = b - a;
            float denom = Vector2.Dot(ba, ba);
            float h = denom > 1e-6f ? Mathf.Clamp01(Vector2.Dot(pa, ba) / denom) : 0f;
            return (pa - ba * h).magnitude;
        }

        private static float SmoothStep(float edge0, float edge1, float x)
        {
            float t = Mathf.Clamp01((x - edge0) / Mathf.Max(1e-5f, edge1 - edge0));
            return t * t * (3f - 2f * t);
        }

        // =====================================================================
        // HELPERS & COORDINATE MATH
        // =====================================================================

        private Vector2 WorldToMinimapLocalPos(Vector3 worldPos)
        {
            float half = Mathf.Max(1f, minimapWorldHalfExtent);
            float nx = Mathf.Clamp(worldPos.x / half, -1f, 1f);
            float nz = Mathf.Clamp(worldPos.z / half, -1f, 1f);
            float halfPx = MinimapDisplaySizePx * 0.5f;
            return Vector2.ClampMagnitude(new Vector2(nx * halfPx, nz * halfPx), halfPx * 0.86f);
        }

        private BranchDestructibleShutter FindAimedIntactShutter(Vector3 heroPos)
        {
            var shutters = BranchDestructibleShutter.ActiveShutters;
            if (shutters == null || shutters.Count == 0)
                return null;

            Vector3 aimPt = weaponConvergence != null ? weaponConvergence.AimWorldPoint : heroPos;
            BranchDestructibleShutter best = null;
            float bestDistSq = 100f;

            for (int i = 0; i < shutters.Count; i++)
            {
                BranchDestructibleShutter sh = shutters[i];
                if (sh == null || sh.IsDestroyed)
                    continue;

                Vector3 sp = sh.transform.position;
                float heroDistSq = (sp - heroPos).sqrMagnitude;
                if (heroDistSq > 81f)
                    continue;

                float aimDistSq = (aimPt - sp).sqrMagnitude;
                if (aimDistSq <= 6.8f && heroDistSq < bestDistSq)
                {
                    bestDistSq = heroDistSq;
                    best = sh;
                }
            }
            return best;
        }

        private void HandleZoneChanged(string zoneName, BranchZoneEra _)
        {
            SetZoneCallout(zoneName);
        }

        private void SliceAtlasSprites()
        {
            if (m_Sprites.Count > 0)
                return;

            Texture2D tex = hudAtlasTexture;
            if (tex == null)
            {
                m_FallbackTex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                m_FallbackTex.SetPixels(new[] { Color.white, Color.white, Color.white, Color.white });
                m_FallbackTex.Apply();
                tex = m_FallbackTex;
            }

            bool fullAtlas = tex.width >= 1024 && tex.height >= 1024;
            float scaleX = tex.width / 1024f;
            float scaleY = tex.height / 1024f;

            for (int i = 0; i < AtlasSlices.Length; i++)
            {
                SpriteSliceSpec s = AtlasSlices[i];
                Rect r = fullAtlas
                    ? new Rect(s.X * scaleX, s.Y * scaleY, s.W * scaleX, s.H * scaleY)
                    : new Rect(0f, 0f, tex.width, tex.height);
                Vector4 border = fullAtlas
                    ? new Vector4(s.Border.x * scaleX, s.Border.y * scaleY, s.Border.z * scaleX, s.Border.w * scaleY)
                    : Vector4.zero;

                Sprite sp = Sprite.Create(tex, r, new Vector2(0.5f, 0.5f), 100f, 0u, SpriteMeshType.FullRect, border);
                sp.name = "SP_" + s.Name;
                m_Sprites[s.Name] = sp;
                m_CreatedSprites.Add(sp);
            }
        }

        private Sprite GetSprite(string sliceName)
        {
            return m_Sprites.TryGetValue(sliceName, out Sprite sp) ? sp : null;
        }

        private Image CreateAtlasImage(
            string name, Transform parent, string spriteName,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta, Color color,
            bool raycast = false, bool sliced = false)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = sizeDelta;

            var img = go.AddComponent<Image>();
            img.sprite = GetSprite(spriteName);
            img.color = color;
            img.raycastTarget = raycast;
            if (sliced)
                img.type = Image.Type.Sliced;
            return img;
        }

        private static RectTransform CreateStretchRect(string name, Transform parent)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            return rt;
        }

        private static RectTransform CreateEmptyRect(
            string name, Transform parent,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = sizeDelta;
            return rt;
        }

        private static Text CreateStyledText(
            string name, Transform parent, Font font, int fontSize, FontStyle style,
            TextAnchor alignment, Color color,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
            Vector2 anchoredPos, Vector2 sizeDelta, string content)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = sizeDelta * 2f;
            rt.localScale = new Vector3(0.5f, 0.5f, 1f);

            var txt = go.AddComponent<Text>();
            txt.font = font;
            txt.fontSize = fontSize * 2;
            bool isPreBoldFont = font != null && (font.name.IndexOf("SemiBold", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                                  font.name.IndexOf("Bold", StringComparison.OrdinalIgnoreCase) >= 0);
            txt.fontStyle = isPreBoldFont ? FontStyle.Normal : style;
            txt.alignment = alignment;
            txt.color = color;
            txt.text = content;
            txt.raycastTarget = false;
            txt.horizontalOverflow = HorizontalWrapMode.Overflow;
            txt.verticalOverflow = VerticalWrapMode.Overflow;

            var shadow = go.AddComponent<Shadow>();
            shadow.effectColor = new Color(0.01f, 0.02f, 0.05f, 0.94f);
            shadow.effectDistance = new Vector2(1.8f, -2.0f);
            return txt;
        }

        private static void WirePointerClick(GameObject go, UnityAction callback)
        {
            var trig = go.GetComponent<EventTrigger>();
            if (trig == null) trig = go.AddComponent<EventTrigger>();
            AddEventTrigger(trig, EventTriggerType.PointerClick, _ => callback?.Invoke());
        }

        private static void AddEventTrigger(
            EventTrigger trigger,
            EventTriggerType type,
            UnityAction<BaseEventData> callback)
        {
            var entry = new EventTrigger.Entry { eventID = type };
            entry.callback.AddListener(callback);
            trigger.triggers.Add(entry);
        }

        private static void SafeDestroyObject(UnityEngine.Object obj)
        {
            if (obj == null)
                return;
            if (Application.isPlaying)
                Destroy(obj);
            else
                DestroyImmediate(obj);
        }

        private void EnsureEventSystem()
        {
            if (EventSystem.current != null || FindAnyObjectByType<EventSystem>() != null)
                return;

            var esGo = new GameObject("EventSystem");
            esGo.AddComponent<EventSystem>();
            esGo.AddComponent<InputSystemUIInputModule>();
        }

        private void AutoBindSystems()
        {
            if (heroController == null) heroController = FindAnyObjectByType<DeadlockHeroController>();
            if (cameraRig == null) cameraRig = FindAnyObjectByType<DeadlockCameraRig>();
            if (weaponConvergence == null) weaponConvergence = FindAnyObjectByType<BranchWeaponConvergence>();
            if (roundManager == null) roundManager = FindAnyObjectByType<BranchRoundManager>();
            if (spikeController == null) spikeController = FindAnyObjectByType<BranchSpikeController>();
            if (touchInputRouter == null) touchInputRouter = FindAnyObjectByType<BranchTouchInputRouter>();
        }

        private void ResolveDefaultAssets()
        {
#if UNITY_EDITOR
            if (hudAtlasTexture == null)
                hudAtlasTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(DefaultAtlasAssetPath);
            if (minimapTexture == null)
                minimapTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(DefaultMinimapAssetPath);
            if (hudFont == null)
                hudFont = AssetDatabase.LoadAssetAtPath<Font>(DefaultFontAssetPath);
#endif
        }
    }
}
