using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
#if UNITY_EDITOR
using UnityEditor;
#endif

namespace Branch.Gameplay
{
    /// <summary>
    /// V7 Youngstars Held Object Enum:
    /// - Slingshot: Dried Guava Branch Slingshot (Tirador) for river-pebble combat.
    /// - Splitter:  Sharpened Dried Guava Branch Stake stabbed into Bridge A / Bridge B Ancestral Seals.
    /// </summary>
    public enum BranchHeldObjectType
    {
        Slingshot = 0,
        Splitter = 1
    }

    /// <summary>
    /// V7 Dried Guava Slingshot (Tirador) & Sharpened Guava Splitter Runtime Attachment + Gun Purger:
    /// - Aggressively removes ANY legacy tactical rifle / firearm GameObjects from hero skeletons.
    /// - Supports clean held-object switching between SM_Weapon_GuavaSlingshot_V6 (#232) and
    ///   SM_Weapon_Splitter_GuavaBranch_V7 (#275) during BOTH CODM Buy-Phase Freeze AND Active Round.
    /// - Provides exact-metric procedural fallbacks when either FBX is not yet imported/bound so compilation
    ///   and Play Mode never break.
    /// - Spawns/manages the upright stabbed Dried Guava Splitter in Bridge A / Bridge B Ancestral Seals
    ///   at exact #275 metrics (Euler(180, yaw, 0) tip-down, worldY = floorY + 0.175m).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchSlingshotAttachment : MonoBehaviour
    {
        public const string DefaultSlingshotAssetPath = "Assets/_Project/Maps/BRANCH/Props_V3/SM_Weapon_GuavaSlingshot_V6.fbx";
        public const string LegacySlingshotAssetPath = "Assets/_Project/Maps/BRANCH/Models/Props_V3/SM_Weapon_GuavaSlingshot_V6.fbx";
        public const string EquippedSlingshotObjectName = "Equipped_GuavaSlingshot_V6";

        public const string DefaultSplitterAssetPath = "Assets/_Project/Maps/BRANCH/Props_V3/SM_Weapon_Splitter_GuavaBranch_V7.fbx";
        public const string LegacySplitterAssetPath = "Assets/_Project/Maps/BRANCH/Models/Props_V3/SM_Weapon_Splitter_GuavaBranch_V7.fbx";
        public const string EquippedSplitterObjectName = "Equipped_GuavaSplitter_V7";
        public const string StabbedSplitterObjectName = "Stabbed_GuavaSplitter_V7";

        // Exact #232 Slingshot offsets (Unity local, pivot = grip center)
        public static readonly Vector3 PebbleLaunchLocalOffset = new Vector3(0.0f, 0.138f, 0.025f);
        public static readonly Vector3 PouchRestLocalOffset = new Vector3(0.0f, 0.132f, -0.088f);

        // Exact #275 Splitter offsets (Unity local: Y in [-0.140, +0.240], L = 0.380m, grip pivot = (0,0,0))
        public static readonly Vector3 SplitterTipLocalOffset = new Vector3(0.0f, 0.240f, 0.0f);
        public static readonly Vector3 SplitterPommelLocalOffset = new Vector3(0.0f, -0.140f, 0.0f);
        public const float StabbedSplitterFloorOffsetY = 0.175f;

        private static readonly string[] ForbiddenGunTokens =
        {
            "TacticalRifle",
            "EquippedRifle",
            "Weapon_Rifle",
            "AssaultRifle",
            "Rifle",
            "Shotgun",
            "Pistol",
            "Submachine",
            "MachineGun"
        };

        private static readonly string[] RightHandBoneNames =
        {
            "hand_r",
            "RightHand",
            "mixamorig:RightHand",
            "Hand_R"
        };

        private static readonly string[] LeftHandBoneNames =
        {
            "hand_l",
            "LeftHand",
            "mixamorig:LeftHand",
            "Hand_L"
        };

        [Header("V6/V7 Dried Guava Weapon & Splitter Assets")]
        [Tooltip("Assign SM_Weapon_GuavaSlingshot_V6.fbx for standalone builds; auto-resolved in Editor.")]
        public GameObject slingshotPrefab;
        [Tooltip("Assign SM_Weapon_Splitter_GuavaBranch_V7.fbx for standalone builds; auto-resolved in Editor.")]
        public GameObject splitterPrefab;
        [Tooltip("Optional material override for slingshot; leaves FBX materials intact when null.")]
        public Material overrideMaterial;

        [Header("TPS OTS Grip & Orientation Calibration")]
        [Tooltip("True = attach to hand_r (reads cleanly in Right-Shoulder OTS & Shot8); falls back to hand_l if missing.")]
        public bool preferRightHandSocket = true;
        public Vector3 handGripLocalOffset = new Vector3(0.018f, 0.028f, 0.042f);
        public Vector3 aimEulerOffset = new Vector3(2.0f, -6.0f, 0.0f);
        public Vector3 splitterGripLocalOffset = new Vector3(0.016f, 0.015f, 0.040f);
        public Vector3 splitterAimEulerOffset = new Vector3(14.0f, -8.0f, 0.0f);
        public float maxDrawPullbackMeters = 0.030f;
        public float slingshotVisualScale = 1.0f;

        private GameObject m_CurrentHeroVisual;
        private Transform m_ActiveHandSocket;
        private GameObject m_SlingshotInstance;
        private GameObject m_SplitterInstance;
        private GameObject m_StabbedSplitterWorldInstance;
        private Transform m_LaunchAnchor;
        private Transform m_PouchAnchor;
        private Transform m_ProceduralPouchVisual;
        private Transform m_ProceduralBandLeft;
        private Transform m_ProceduralBandRight;
        private BranchHeldObjectType m_HeldObject = BranchHeldObjectType.Slingshot;
        private bool m_UsingFbxModel;
        private bool m_UsingFbxSplitterModel;
        private bool m_VisualsVisible = true;
        private int m_PurgedGunCount;

        private readonly List<Material> m_ProceduralMaterials = new List<Material>(10);
        private readonly List<GameObject> m_PurgeBuffer = new List<GameObject>(8);

        public BranchHeldObjectType HeldItem => m_HeldObject;
        public bool HasGunEquipped => DetectAnyGunUnderHierarchy();
        public bool HasSlingshotEquipped => m_HeldObject == BranchHeldObjectType.Slingshot && m_SlingshotInstance != null && m_SlingshotInstance.activeInHierarchy;
        public bool HasSplitterEquipped => m_HeldObject == BranchHeldObjectType.Splitter && m_SplitterInstance != null && m_SplitterInstance.activeInHierarchy;
        public bool HasStabbedWorldSplitterActive => m_StabbedSplitterWorldInstance != null && m_StabbedSplitterWorldInstance.activeInHierarchy;
        public bool UsingFbxSlingshotModel => m_UsingFbxModel;
        public bool UsingFbxSplitterModel => m_UsingFbxSplitterModel;
        public int PurgedGunCount => m_PurgedGunCount;
        public Transform SlingshotTransform => m_SlingshotInstance != null ? m_SlingshotInstance.transform : null;
        public Transform SplitterTransform => m_SplitterInstance != null ? m_SplitterInstance.transform : null;
        public Transform StabbedSplitterTransform => m_StabbedSplitterWorldInstance != null ? m_StabbedSplitterWorldInstance.transform : null;
        public Transform LaunchAnchor => m_LaunchAnchor;
        public Transform PouchAnchor => m_PouchAnchor;

        public Vector3 GetWorldLaunchPosition(Vector3 fallbackWorldPos)
        {
            if (m_LaunchAnchor != null && m_SlingshotInstance != null && m_SlingshotInstance.activeInHierarchy)
                return m_LaunchAnchor.position;
            if (m_SlingshotInstance != null && m_SlingshotInstance.activeInHierarchy)
                return m_SlingshotInstance.transform.TransformPoint(PebbleLaunchLocalOffset);
            return fallbackWorldPos;
        }

        private void Awake()
        {
            ResolvePrefabsIfNeeded();
        }

        private void OnDestroy()
        {
            if (m_StabbedSplitterWorldInstance != null)
            {
                SafeDestroy(m_StabbedSplitterWorldInstance);
                m_StabbedSplitterWorldInstance = null;
            }

            for (int i = 0; i < m_ProceduralMaterials.Count; i++)
            {
                if (m_ProceduralMaterials[i] != null)
                    SafeDestroy(m_ProceduralMaterials[i]);
            }
            m_ProceduralMaterials.Clear();
        }

        /// <summary>
        /// Purges ALL legacy rifle/gun meshes under the hero and ensures BOTH SM_Weapon_GuavaSlingshot_V6
        /// and SM_Weapon_Splitter_GuavaBranch_V7 (or exact-metric procedural fallbacks) are cleanly attached
        /// to the active hand socket with visibility matching HeldItem.
        /// </summary>
        public void EnsureAttachedForHero(GameObject activeHeroVisual, Transform visualRootFallback, bool visible = true)
        {
            m_VisualsVisible = visible;
            Transform purgeRoot = visualRootFallback != null ? visualRootFallback : transform;
            PurgeAllGunsUnder(purgeRoot);

            GameObject targetHero = activeHeroVisual != null ? activeHeroVisual : (visualRootFallback != null ? visualRootFallback.gameObject : gameObject);
            if (m_CurrentHeroVisual == targetHero && m_SlingshotInstance != null && m_SplitterInstance != null && m_ActiveHandSocket != null)
            {
                ApplyHeldVisibility(visible);
                return;
            }

            // Clean up any stale attachments on an inactive hero variant
            if (m_SlingshotInstance != null)
            {
                SafeDestroy(m_SlingshotInstance);
                m_SlingshotInstance = null;
                m_LaunchAnchor = null;
                m_PouchAnchor = null;
                m_ProceduralPouchVisual = null;
                m_ProceduralBandLeft = null;
                m_ProceduralBandRight = null;
            }
            if (m_SplitterInstance != null)
            {
                SafeDestroy(m_SplitterInstance);
                m_SplitterInstance = null;
            }

            m_CurrentHeroVisual = targetHero;
            m_ActiveHandSocket = ResolveHandSocket(targetHero.transform);
            Transform parentTransform = m_ActiveHandSocket != null ? m_ActiveHandSocket : targetHero.transform;

            // Remove any pre-existing duplicates on this socket
            Transform existingSling = parentTransform.Find(EquippedSlingshotObjectName);
            if (existingSling != null)
                SafeDestroy(existingSling.gameObject);
            Transform existingSplitter = parentTransform.Find(EquippedSplitterObjectName);
            if (existingSplitter != null)
                SafeDestroy(existingSplitter.gameObject);

            ResolvePrefabsIfNeeded();

            // 1. Dried Guava Slingshot (Tirador)
            if (slingshotPrefab != null)
            {
                m_SlingshotInstance = Instantiate(slingshotPrefab, parentTransform);
                m_SlingshotInstance.name = EquippedSlingshotObjectName;
                m_UsingFbxModel = true;
                StripCollidersAndConfigureRenderers(m_SlingshotInstance, allowOverrideMat: true);
            }
            else
            {
                m_SlingshotInstance = BuildProceduralGuavaSlingshot(parentTransform);
                m_UsingFbxModel = false;
            }

            m_SlingshotInstance.transform.localPosition = handGripLocalOffset;
            m_SlingshotInstance.transform.localRotation = Quaternion.Euler(aimEulerOffset);
            m_SlingshotInstance.transform.localScale = Vector3.one * Mathf.Max(0.25f, slingshotVisualScale);
            EnsureAnchors(m_SlingshotInstance.transform);

            // 2. Sharpened Dried Guava Splitter (Bridge Ancestral Seal Stake)
            if (splitterPrefab != null)
            {
                m_SplitterInstance = Instantiate(splitterPrefab, parentTransform);
                m_SplitterInstance.name = EquippedSplitterObjectName;
                m_UsingFbxSplitterModel = true;
                StripCollidersAndConfigureRenderers(m_SplitterInstance, allowOverrideMat: false);
            }
            else
            {
                m_SplitterInstance = BuildProceduralGuavaSplitter(parentTransform, EquippedSplitterObjectName);
                m_UsingFbxSplitterModel = false;
            }

            m_SplitterInstance.transform.localPosition = splitterGripLocalOffset;
            m_SplitterInstance.transform.localRotation = Quaternion.Euler(splitterAimEulerOffset);
            m_SplitterInstance.transform.localScale = Vector3.one * Mathf.Max(0.25f, slingshotVisualScale);

            ApplyHeldVisibility(visible);
        }

        public void SetHeldObject(BranchHeldObjectType item)
        {
            m_HeldObject = item;
            ApplyHeldVisibility(m_VisualsVisible);
        }

        public void SetVisible(bool visible)
        {
            m_VisualsVisible = visible;
            ApplyHeldVisibility(visible);
        }

        /// <summary>
        /// Aligns the active held object (Slingshot or Splitter) upright (+Y) and forward (+Z) along aimForward
        /// independently of UE5 bone roll, with dynamic rubber-band pullback while drawing the slingshot pouch.
        /// </summary>
        public void UpdateSlingshotPose(Vector3 aimForward, float drawTension01, bool visible)
        {
            m_VisualsVisible = visible;
            ApplyHeldVisibility(visible);
            if (!visible)
                return;

            Vector3 fwd = aimForward;
            if (fwd.sqrMagnitude < 1e-4f)
                fwd = transform.forward;
            else
                fwd.Normalize();

            if (m_HeldObject == BranchHeldObjectType.Splitter)
            {
                if (m_SplitterInstance == null)
                    return;

                Quaternion splitRot = Quaternion.LookRotation(fwd, Vector3.up) * Quaternion.Euler(splitterAimEulerOffset);
                if (m_ActiveHandSocket != null)
                {
                    Vector3 gripPos = m_ActiveHandSocket.position + splitRot * splitterGripLocalOffset;
                    m_SplitterInstance.transform.SetPositionAndRotation(gripPos, splitRot);
                }
                else
                {
                    Vector3 fallbackPos = transform.position + Vector3.up * 0.86f + splitRot * new Vector3(0.20f, 0.0f, 0.34f);
                    m_SplitterInstance.transform.SetPositionAndRotation(fallbackPos, splitRot);
                }
                return;
            }

            if (m_SlingshotInstance == null)
                return;

            Quaternion aimRot = Quaternion.LookRotation(fwd, Vector3.up) * Quaternion.Euler(aimEulerOffset);
            float draw = Mathf.Clamp01(drawTension01);

            if (m_ActiveHandSocket != null)
            {
                Vector3 gripPos = m_ActiveHandSocket.position
                    + aimRot * new Vector3(handGripLocalOffset.x, handGripLocalOffset.y, handGripLocalOffset.z - draw * maxDrawPullbackMeters);
                m_SlingshotInstance.transform.SetPositionAndRotation(gripPos, aimRot);
            }
            else
            {
                Vector3 fallbackPos = transform.position
                    + Vector3.up * 0.88f
                    + aimRot * new Vector3(0.20f, 0.0f, 0.34f - draw * maxDrawPullbackMeters);
                m_SlingshotInstance.transform.SetPositionAndRotation(fallbackPos, aimRot);
            }

            // Animate procedural rubber-band pouch draw when using fallback visual
            if (!m_UsingFbxModel && m_ProceduralPouchVisual != null)
            {
                Vector3 pouchPos = PouchRestLocalOffset + new Vector3(0f, -0.008f * draw, -0.068f * draw);
                m_ProceduralPouchVisual.localPosition = pouchPos;
                UpdateProceduralBand(m_ProceduralBandLeft, new Vector3(-0.052f, 0.156f, 0.020f), pouchPos);
                UpdateProceduralBand(m_ProceduralBandRight, new Vector3(0.052f, 0.156f, 0.020f), pouchPos);
            }
        }

        /// <summary>
        /// Spawns or updates the upright stabbed Dried Guava Splitter vertically tip-down into the Bridge A / Bridge B
        /// Ancestral Seal at exact #275 metrics: Euler(180, yaw, 0) + worldY = floorY + 0.175m (6.5cm embedded tip, 31.5cm exposed!).
        /// </summary>
        public void UpdateStabbedWorldSplitter(Transform parentContainer, Vector3 floorWorldPos, bool active, float yawDeg = 24f)
        {
            if (!active)
            {
                if (m_StabbedSplitterWorldInstance != null && m_StabbedSplitterWorldInstance.activeSelf)
                    m_StabbedSplitterWorldInstance.SetActive(false);
                return;
            }

            if (m_StabbedSplitterWorldInstance == null)
            {
                ResolvePrefabsIfNeeded();
                Transform host = parentContainer != null ? parentContainer : transform.parent;
                if (splitterPrefab != null)
                {
                    m_StabbedSplitterWorldInstance = Instantiate(splitterPrefab, host);
                    m_StabbedSplitterWorldInstance.name = StabbedSplitterObjectName;
                    StripCollidersAndConfigureRenderers(m_StabbedSplitterWorldInstance, allowOverrideMat: false);
                }
                else
                {
                    m_StabbedSplitterWorldInstance = BuildProceduralGuavaSplitter(host, StabbedSplitterObjectName);
                }
            }

            // Exact #275 stabbed tip-down pose into the 0.022m Ancestral Seal crack
            Vector3 stabbedPos = new Vector3(floorWorldPos.x, floorWorldPos.y + StabbedSplitterFloorOffsetY, floorWorldPos.z);
            Quaternion stabbedRot = Quaternion.Euler(180f, yawDeg, 0f);
            m_StabbedSplitterWorldInstance.transform.SetPositionAndRotation(stabbedPos, stabbedRot);
            m_StabbedSplitterWorldInstance.transform.localScale = Vector3.one;
            if (!m_StabbedSplitterWorldInstance.activeSelf)
                m_StabbedSplitterWorldInstance.SetActive(true);
        }

        public int PurgeAllGunsUnder(Transform root)
        {
            if (root == null)
                return 0;

            m_PurgeBuffer.Clear();
            Transform[] all = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                Transform t = all[i];
                if (t == null || t == root)
                    continue;
                if (IsForbiddenGunName(t.name))
                    m_PurgeBuffer.Add(t.gameObject);
            }

            int removed = 0;
            for (int i = 0; i < m_PurgeBuffer.Count; i++)
            {
                GameObject go = m_PurgeBuffer[i];
                if (go == null)
                    continue;
                go.SetActive(false);
                SafeDestroy(go);
                removed++;
            }

            m_PurgeBuffer.Clear();
            m_PurgedGunCount += removed;
            return removed;
        }

        public bool DetectAnyGunUnderHierarchy()
        {
            Transform[] all = GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < all.Length; i++)
            {
                Transform t = all[i];
                if (t == null || t == transform)
                    continue;
                if (IsForbiddenGunName(t.name) && t.gameObject.activeInHierarchy)
                    return true;
            }
            return false;
        }

        private void ApplyHeldVisibility(bool visible)
        {
            bool showSling = visible && m_HeldObject == BranchHeldObjectType.Slingshot;
            bool showSplitter = visible && m_HeldObject == BranchHeldObjectType.Splitter;

            if (m_SlingshotInstance != null && m_SlingshotInstance.activeSelf != showSling)
                m_SlingshotInstance.SetActive(showSling);
            if (m_SplitterInstance != null && m_SplitterInstance.activeSelf != showSplitter)
                m_SplitterInstance.SetActive(showSplitter);
        }

        private static bool IsForbiddenGunName(string objName)
        {
            if (string.IsNullOrEmpty(objName))
                return false;
            if (objName.IndexOf("Slingshot", StringComparison.OrdinalIgnoreCase) >= 0 ||
                objName.IndexOf("Tirador", StringComparison.OrdinalIgnoreCase) >= 0 ||
                objName.IndexOf("Splitter", StringComparison.OrdinalIgnoreCase) >= 0)
                return false;

            for (int i = 0; i < ForbiddenGunTokens.Length; i++)
            {
                if (objName.IndexOf(ForbiddenGunTokens[i], StringComparison.OrdinalIgnoreCase) >= 0)
                    return true;
            }
            return false;
        }

        private void ResolvePrefabsIfNeeded()
        {
            if (slingshotPrefab == null)
            {
                slingshotPrefab = Resources.Load<GameObject>("SM_Weapon_GuavaSlingshot_V6");
#if UNITY_EDITOR
                if (slingshotPrefab == null)
                    slingshotPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(DefaultSlingshotAssetPath);
                if (slingshotPrefab == null)
                    slingshotPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(LegacySlingshotAssetPath);
                if (slingshotPrefab == null)
                {
                    string[] guids = AssetDatabase.FindAssets("SM_Weapon_GuavaSlingshot t:Model");
                    for (int i = 0; i < guids.Length; i++)
                    {
                        GameObject candidate = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guids[i]));
                        if (candidate != null)
                        {
                            slingshotPrefab = candidate;
                            break;
                        }
                    }
                }
#endif
            }

            if (splitterPrefab == null)
            {
                splitterPrefab = Resources.Load<GameObject>("SM_Weapon_Splitter_GuavaBranch_V7");
#if UNITY_EDITOR
                if (splitterPrefab == null)
                    splitterPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(DefaultSplitterAssetPath);
                if (splitterPrefab == null)
                    splitterPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(LegacySplitterAssetPath);
                if (splitterPrefab == null)
                {
                    string[] guids = AssetDatabase.FindAssets("SM_Weapon_Splitter_GuavaBranch t:Model");
                    for (int i = 0; i < guids.Length; i++)
                    {
                        GameObject candidate = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guids[i]));
                        if (candidate != null)
                        {
                            splitterPrefab = candidate;
                            break;
                        }
                    }
                }
#endif
            }
        }

        private Transform ResolveHandSocket(Transform heroRoot)
        {
            if (heroRoot == null)
                return null;

            string[] primary = preferRightHandSocket ? RightHandBoneNames : LeftHandBoneNames;
            string[] secondary = preferRightHandSocket ? LeftHandBoneNames : RightHandBoneNames;

            Transform found = FindDeepBone(heroRoot, primary);
            if (found != null)
                return found;

            return FindDeepBone(heroRoot, secondary);
        }

        private static Transform FindDeepBone(Transform root, string[] names)
        {
            Transform[] all = root.GetComponentsInChildren<Transform>(true);
            for (int n = 0; n < names.Length; n++)
            {
                for (int i = 0; i < all.Length; i++)
                {
                    if (all[i] != null && string.Equals(all[i].name, names[n], StringComparison.OrdinalIgnoreCase))
                        return all[i];
                }
            }
            return null;
        }

        private void StripCollidersAndConfigureRenderers(GameObject instance, bool allowOverrideMat)
        {
            Collider[] cols = instance.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < cols.Length; i++)
            {
                if (cols[i] != null)
                    SafeDestroy(cols[i]);
            }

            MeshRenderer[] renderers = instance.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer mr = renderers[i];
                if (mr == null)
                    continue;
                if (allowOverrideMat && overrideMaterial != null)
                    mr.sharedMaterial = overrideMaterial;
                mr.shadowCastingMode = ShadowCastingMode.On;
                mr.receiveShadows = true;
            }
        }

        private void EnsureAnchors(Transform slingshotRoot)
        {
            m_LaunchAnchor = slingshotRoot.Find("Slingshot_LaunchAnchor");
            if (m_LaunchAnchor == null)
            {
                var launchGo = new GameObject("Slingshot_LaunchAnchor");
                launchGo.transform.SetParent(slingshotRoot, false);
                launchGo.transform.localPosition = PebbleLaunchLocalOffset;
                launchGo.transform.localRotation = Quaternion.identity;
                m_LaunchAnchor = launchGo.transform;
            }

            m_PouchAnchor = slingshotRoot.Find("Slingshot_PouchAnchor");
            if (m_PouchAnchor == null)
            {
                var pouchGo = new GameObject("Slingshot_PouchAnchor");
                pouchGo.transform.SetParent(slingshotRoot, false);
                pouchGo.transform.localPosition = PouchRestLocalOffset;
                pouchGo.transform.localRotation = Quaternion.identity;
                m_PouchAnchor = pouchGo.transform;
            }
        }

        /// <summary>
        /// Exact-metric procedural fallback matching #232:
        /// H = 0.240m (Y = -0.075..+0.165), Y-fork spread = 0.110m (X = -0.055..+0.055),
        /// depth = 0.130m (Z = -0.095..+0.035), pivot (0,0,0) = grip center, +Y up, +Z forward.
        /// </summary>
        private GameObject BuildProceduralGuavaSlingshot(Transform parent)
        {
            var root = new GameObject(EquippedSlingshotObjectName);
            root.transform.SetParent(parent, false);

            Material guavaWoodMat = CreateStylizedMaterial("Mat_GuavaWood_Fallback", new Color(0.55f, 0.39f, 0.25f, 1f), 0.72f);
            Material twineWrapMat = CreateStylizedMaterial("Mat_TwineWrap_Fallback", new Color(0.28f, 0.21f, 0.15f, 1f), 0.85f);
            Material rubberBandMat = CreateStylizedMaterial("Mat_RubberBand_Fallback", new Color(0.76f, 0.34f, 0.18f, 1f), 0.55f);
            Material leatherMat = CreateStylizedMaterial("Mat_LeatherPouch_Fallback", new Color(0.24f, 0.15f, 0.10f, 1f), 0.68f);
            Material pebbleMat = CreateStylizedMaterial("Mat_RiverPebble_Fallback", new Color(0.45f, 0.48f, 0.52f, 1f), 0.60f);

            CreateCylinderSegment(root.transform, "Guava_Stem",
                new Vector3(0.0f, -0.075f, -0.004f), new Vector3(0.0f, 0.042f, 0.004f), 0.0155f, guavaWoodMat);

            Vector3 forkBase = new Vector3(0.0f, 0.038f, 0.004f);
            Vector3 leftMid = new Vector3(-0.036f, 0.102f, 0.015f);
            Vector3 leftTip = new Vector3(-0.052f, 0.162f, 0.022f);
            Vector3 rightMid = new Vector3(0.036f, 0.102f, 0.015f);
            Vector3 rightTip = new Vector3(0.052f, 0.162f, 0.022f);

            CreateCylinderSegment(root.transform, "Guava_ForkL_Lower", forkBase, leftMid, 0.0135f, guavaWoodMat);
            CreateCylinderSegment(root.transform, "Guava_ForkL_Upper", leftMid, leftTip, 0.0115f, guavaWoodMat);
            CreateCylinderSegment(root.transform, "Guava_ForkR_Lower", forkBase, rightMid, 0.0135f, guavaWoodMat);
            CreateCylinderSegment(root.transform, "Guava_ForkR_Upper", rightMid, rightTip, 0.0115f, guavaWoodMat);

            CreateCylinderSegment(root.transform, "Twine_GripWrap",
                new Vector3(0.0f, -0.028f, -0.001f), new Vector3(0.0f, 0.018f, 0.002f), 0.0172f, twineWrapMat);
            CreateCylinderSegment(root.transform, "Twine_TipL",
                new Vector3(-0.049f, 0.146f, 0.020f), new Vector3(-0.053f, 0.160f, 0.022f), 0.0132f, twineWrapMat);
            CreateCylinderSegment(root.transform, "Twine_TipR",
                new Vector3(0.049f, 0.146f, 0.020f), new Vector3(0.053f, 0.160f, 0.022f), 0.0132f, twineWrapMat);

            var pouchHolder = new GameObject("LeatherPouch_Group");
            pouchHolder.transform.SetParent(root.transform, false);
            pouchHolder.transform.localPosition = PouchRestLocalOffset;
            m_ProceduralPouchVisual = pouchHolder.transform;

            GameObject pouch = CreatePrimitiveNoCollider(PrimitiveType.Cube, "LeatherPouch", pouchHolder.transform, leatherMat);
            pouch.transform.localPosition = new Vector3(0f, 0f, -0.004f);
            pouch.transform.localScale = new Vector3(0.032f, 0.026f, 0.012f);

            GameObject pebble = CreatePrimitiveNoCollider(PrimitiveType.Sphere, "RiverPebble_Bato", pouchHolder.transform, pebbleMat);
            pebble.transform.localPosition = new Vector3(0f, 0f, 0.006f);
            pebble.transform.localScale = new Vector3(0.023f, 0.020f, 0.021f);

            m_ProceduralBandLeft = CreateCylinderSegment(root.transform, "RubberBand_L",
                new Vector3(-0.052f, 0.156f, 0.020f), PouchRestLocalOffset, 0.0042f, rubberBandMat).transform;
            m_ProceduralBandRight = CreateCylinderSegment(root.transform, "RubberBand_R",
                new Vector3(0.052f, 0.156f, 0.020f), PouchRestLocalOffset, 0.0042f, rubberBandMat).transform;

            return root;
        }

        /// <summary>
        /// Exact-metric procedural fallback matching #275 SM_Weapon_Splitter_GuavaBranch_V7:
        /// L = 0.380m (Y = -0.140..+0.240), grip pivot (0,0,0), braided hemp wrap (-0.065..+0.065),
        /// pruned twig nubs, whittled chisel tip (+0.240), and glowing cyan rift vein (+0.110..+0.228)!
        /// </summary>
        private GameObject BuildProceduralGuavaSplitter(Transform parent, string rootName)
        {
            var root = new GameObject(rootName);
            root.transform.SetParent(parent, false);

            Material guavaWoodMat = CreateStylizedMaterial("Mat_SplitterGuava_Fallback", new Color(0.54f, 0.38f, 0.24f, 1f), 0.78f);
            Material whittledWoodMat = CreateStylizedMaterial("Mat_SplitterWhittled_Fallback", new Color(0.76f, 0.64f, 0.46f, 1f), 0.72f);
            Material abacaWrapMat = CreateStylizedMaterial("Mat_SplitterAbaca_Fallback", new Color(0.32f, 0.25f, 0.17f, 1f), 0.88f);
            Material riftGlowMat = CreateUnlitGlowMaterial("Mat_SplitterRiftVein_Fallback", new Color(0.30f, 0.89f, 1.00f, 1f));

            // Main gnarled shaft (-0.140 .. +0.140)
            CreateCylinderSegment(root.transform, "Splitter_Pommel",
                new Vector3(0.002f, -0.140f, 0.0f), new Vector3(0.0f, -0.060f, 0.002f), 0.0165f, guavaWoodMat);
            CreateCylinderSegment(root.transform, "Splitter_GripCore",
                new Vector3(0.0f, -0.065f, 0.002f), new Vector3(-0.002f, 0.068f, 0.0f), 0.0175f, abacaWrapMat);
            CreateCylinderSegment(root.transform, "Splitter_UpperShaft",
                new Vector3(-0.002f, 0.065f, 0.0f), new Vector3(0.002f, 0.155f, 0.001f), 0.0145f, guavaWoodMat);

            // Small pruned guava twig nubs
            CreateCylinderSegment(root.transform, "Splitter_TwigNubL",
                new Vector3(-0.004f, -0.088f, 0.001f), new Vector3(-0.032f, -0.062f, 0.008f), 0.0068f, guavaWoodMat);
            CreateCylinderSegment(root.transform, "Splitter_TwigNubR",
                new Vector3(0.004f, 0.082f, -0.002f), new Vector3(0.028f, 0.112f, -0.010f), 0.0058f, guavaWoodMat);

            // Whittled tapered chisel-sharp stake tip (+0.145 .. +0.240)
            CreateCylinderSegment(root.transform, "Splitter_ChiselBase",
                new Vector3(0.002f, 0.145f, 0.001f), new Vector3(0.001f, 0.205f, 0.0f), 0.0105f, whittledWoodMat);
            CreateCylinderSegment(root.transform, "Splitter_ChiselTip",
                new Vector3(0.001f, 0.200f, 0.0f), new Vector3(0.0f, 0.240f, 0.0f), 0.0045f, whittledWoodMat);

            // Glowing cyan carved rift vein (+0.110 .. +0.228) along +Z / -Z faces
            GameObject riftVein = CreatePrimitiveNoCollider(PrimitiveType.Cube, "Splitter_RiftVein", root.transform, riftGlowMat);
            riftVein.transform.localPosition = new Vector3(0.0f, 0.168f, 0.0f);
            riftVein.transform.localScale = new Vector3(0.0055f, 0.118f, 0.022f);

            return root;
        }

        private static void UpdateProceduralBand(Transform band, Vector3 fromLocal, Vector3 toLocal)
        {
            if (band == null)
                return;

            Vector3 delta = toLocal - fromLocal;
            float len = delta.magnitude;
            if (len < 0.002f)
                return;

            band.localPosition = (fromLocal + toLocal) * 0.5f;
            band.localRotation = Quaternion.FromToRotation(Vector3.up, delta / len);
            band.localScale = new Vector3(0.0084f, len * 0.5f, 0.0084f);
        }

        private GameObject CreateCylinderSegment(Transform parent, string partName, Vector3 a, Vector3 b, float radius, Material mat)
        {
            GameObject go = CreatePrimitiveNoCollider(PrimitiveType.Cylinder, partName, parent, mat);
            Vector3 delta = b - a;
            float len = Mathf.Max(0.004f, delta.magnitude);
            go.transform.localPosition = (a + b) * 0.5f;
            go.transform.localRotation = Quaternion.FromToRotation(Vector3.up, delta / len);
            go.transform.localScale = new Vector3(radius * 2f, len * 0.5f, radius * 2f);
            return go;
        }

        private static GameObject CreatePrimitiveNoCollider(PrimitiveType type, string partName, Transform parent, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = partName;
            go.transform.SetParent(parent, false);
            Collider col = go.GetComponent<Collider>();
            if (col != null)
                SafeDestroy(col);

            MeshRenderer mr = go.GetComponent<MeshRenderer>();
            if (mr != null)
            {
                if (mat != null)
                    mr.sharedMaterial = mat;
                mr.shadowCastingMode = ShadowCastingMode.On;
                mr.receiveShadows = true;
            }
            return go;
        }

        private Material CreateStylizedMaterial(string matName, Color albedo, float roughness)
        {
            Shader sh = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (sh == null)
                sh = Shader.Find("Universal Render Pipeline/Lit");
            if (sh == null)
                sh = Shader.Find("Universal Render Pipeline/Unlit");
            if (sh == null)
                return null;

            var mat = new Material(sh) { name = matName };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", albedo);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", Mathf.Clamp01(1f - roughness));
            m_ProceduralMaterials.Add(mat);
            return mat;
        }

        private Material CreateUnlitGlowMaterial(string matName, Color glowColor)
        {
            Shader sh = Shader.Find("Universal Render Pipeline/Unlit");
            if (sh == null)
                sh = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (sh == null)
                return null;

            var mat = new Material(sh) { name = matName };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", glowColor);
            m_ProceduralMaterials.Add(mat);
            return mat;
        }

        private static void SafeDestroy(UnityEngine.Object obj)
        {
            if (obj == null)
                return;
            if (Application.isPlaying)
                Destroy(obj);
            else
                DestroyImmediate(obj);
        }
    }
}
