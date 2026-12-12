using System.Collections.Generic;
using UnityEngine;

namespace Branch.Gameplay
{
    /// <summary>
    /// V2 Tall Anti-Peek Tactical Smoke Orb (Diameter = 8.2m, Height >= 3.40m).
    /// Solves TPS smoke exploits cleanly:
    /// - Exceeds jump-apex downward-pitch camera height (3.18m) so nobody can look OVER smoke.
    /// - Checks BOTH heroEyePos AND MainCamera.position every frame -> triggers 0.08s opaque viewport blind
    ///   (zero "hide body inside smoke while sticking floating OTS camera outside").
    /// - Provides zero-GC analytic segment-vs-smoke check (DoesSegmentCrossSmoke) to suppress enemy outlines,
    ///   health bars, minimap icons, and red reticle highlights across smoke.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchTacticalSmoke : MonoBehaviour
    {
        public static readonly List<BranchTacticalSmoke> ActiveSmokes = new List<BranchTacticalSmoke>(12);

        public static float CurrentViewportBlind01 { get; private set; }
        public static bool IsLocalViewerInsideSmoke { get; private set; }
        private static DeadlockHeroController s_CachedHero;

        [Header("V2 Anti-Peek Smoke Metrics")]
        public float smokeDiameter = 8.20f;
        public float smokeHeight = 3.50f;
        public float durationSeconds = 15.0f;
        public float bloomDuration = 0.28f;
        public float fadeOutDuration = 0.65f;
        public float viewportBlindFadeSeconds = 0.08f;

        private float m_Age;
        private float m_CurrentScale01;
        private Transform m_VisualDome;

        public float EffectiveRadius => (smokeDiameter * 0.5f) * m_CurrentScale01;
        public float EffectiveHeight => Mathf.Max(3.40f, smokeHeight) * m_CurrentScale01;
        public float TimeRemaining => Mathf.Max(0f, durationSeconds - m_Age);
        public bool IsActiveVolume => m_CurrentScale01 > 0.35f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            ActiveSmokes.Clear();
            CurrentViewportBlind01 = 0f;
            IsLocalViewerInsideSmoke = false;
            s_CachedHero = null;
        }

        private void Awake()
        {
            m_VisualDome = transform.Find("SmokeDomeVisual");
            EnsureVisualGeometry();
        }

        private void OnEnable()
        {
            if (!ActiveSmokes.Contains(this))
                ActiveSmokes.Add(this);
            m_Age = 0f;
            m_CurrentScale01 = 0.1f;
        }

        private void OnDisable()
        {
            ActiveSmokes.Remove(this);
            if (ActiveSmokes.Count == 0)
            {
                CurrentViewportBlind01 = 0f;
                IsLocalViewerInsideSmoke = false;
            }
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            m_Age += dt;

            if (m_Age >= durationSeconds)
            {
                Destroy(gameObject);
                return;
            }

            if (m_Age < bloomDuration && bloomDuration > 0.001f)
            {
                float u = Mathf.Clamp01(m_Age / bloomDuration);
                m_CurrentScale01 = 1f - Mathf.Pow(1f - u, 3f);
            }
            else if (durationSeconds - m_Age < fadeOutDuration && fadeOutDuration > 0.001f)
            {
                m_CurrentScale01 = Mathf.Clamp01((durationSeconds - m_Age) / fadeOutDuration);
            }
            else
            {
                m_CurrentScale01 = 1.0f;
            }

            if (m_VisualDome != null)
            {
                float d = smokeDiameter * m_CurrentScale01;
                float h = Mathf.Max(3.40f, smokeHeight) * m_CurrentScale01;
                m_VisualDome.localScale = new Vector3(d, h, d);
                m_VisualDome.localPosition = new Vector3(0f, h * 0.48f, 0f);
            }

            // First active smoke in registry updates shared viewport blind once per frame
            if (ActiveSmokes.Count > 0 && ActiveSmokes[0] == this)
                UpdateLocalViewerBlindState(dt);
        }

        public bool ContainsPoint(Vector3 worldPoint)
        {
            if (!IsActiveVolume)
                return false;

            Vector3 basePos = transform.position;
            float dy = worldPoint.y - basePos.y;
            if (dy < -0.20f || dy > EffectiveHeight)
                return false;

            float dx = worldPoint.x - basePos.x;
            float dz = worldPoint.z - basePos.z;
            float r = EffectiveRadius;
            return (dx * dx + dz * dz) <= (r * r);
        }

        public bool IntersectsSegment(Vector3 a, Vector3 b)
        {
            if (!IsActiveVolume)
                return false;

            // Check vertical slab overlap first
            float minY = transform.position.y - 0.15f;
            float maxY = transform.position.y + EffectiveHeight;
            if ((a.y < minY && b.y < minY) || (a.y > maxY && b.y > maxY))
                return false;

            // Closest point on XZ segment to smoke cylinder center
            Vector2 p0 = new Vector2(a.x, a.z);
            Vector2 p1 = new Vector2(b.x, b.z);
            Vector2 c = new Vector2(transform.position.x, transform.position.z);
            Vector2 ab = p1 - p0;
            float abLenSq = ab.sqrMagnitude;
            float t = abLenSq > 1e-6f ? Mathf.Clamp01(Vector2.Dot(c - p0, ab) / abLenSq) : 0f;
            Vector2 closestXZ = p0 + ab * t;
            float r = EffectiveRadius;
            if ((closestXZ - c).sqrMagnitude > r * r)
                return false;

            float yAtT = Mathf.Lerp(a.y, b.y, t);
            return yAtT >= minY && yAtT <= maxY;
        }

        public static bool DoesSegmentCrossSmoke(Vector3 a, Vector3 b)
        {
            for (int i = 0; i < ActiveSmokes.Count; i++)
            {
                BranchTacticalSmoke smoke = ActiveSmokes[i];
                if (smoke != null && smoke.IntersectsSegment(a, b))
                    return true;
            }
            return false;
        }

        public static bool IsPointInsideAnySmoke(Vector3 worldPos)
        {
            for (int i = 0; i < ActiveSmokes.Count; i++)
            {
                BranchTacticalSmoke smoke = ActiveSmokes[i];
                if (smoke != null && smoke.ContainsPoint(worldPos))
                    return true;
            }
            return false;
        }

        public static BranchTacticalSmoke SpawnSmoke(Vector3 worldPos, float duration = 15.0f, float diameter = 8.20f, float height = 3.50f)
        {
            var go = new GameObject("VFX_BranchTacticalSmoke");
            go.transform.position = worldPos;
            int smokeLayer = LayerMask.NameToLayer("TacticalSmoke");
            if (smokeLayer >= 0)
                go.layer = smokeLayer;

            var smoke = go.AddComponent<BranchTacticalSmoke>();
            smoke.durationSeconds = duration;
            smoke.smokeDiameter = diameter;
            smoke.smokeHeight = Mathf.Max(3.40f, height);
            return smoke;
        }

        public static void ClearAllSmokes()
        {
            for (int i = ActiveSmokes.Count - 1; i >= 0; i--)
            {
                if (ActiveSmokes[i] != null)
                    Destroy(ActiveSmokes[i].gameObject);
            }
            ActiveSmokes.Clear();
            CurrentViewportBlind01 = 0f;
            IsLocalViewerInsideSmoke = false;
        }

        private void UpdateLocalViewerBlindState(float dt)
        {
            bool inside = false;
            Camera mainCam = Camera.main;
            if (mainCam != null && IsPointInsideAnySmoke(mainCam.transform.position))
                inside = true;

            if (!inside)
            {
                if (s_CachedHero == null)
                    s_CachedHero = FindAnyObjectByType<DeadlockHeroController>();
                if (s_CachedHero != null && IsPointInsideAnySmoke(s_CachedHero.HeroEyeWorldPos))
                    inside = true;
            }

            IsLocalViewerInsideSmoke = inside;
            float rate = viewportBlindFadeSeconds > 0.001f ? (1f / viewportBlindFadeSeconds) : 25f;
            CurrentViewportBlind01 = Mathf.MoveTowards(CurrentViewportBlind01, inside ? 1f : 0f, rate * dt);
        }

        private void EnsureVisualGeometry()
        {
            if (m_VisualDome != null)
                return;

            GameObject dome = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            dome.name = "SmokeDomeVisual";
            dome.transform.SetParent(transform, false);
            Collider col = dome.GetComponent<Collider>();
            if (col != null)
                Destroy(col); // Analytic cylinder/dome checks avoid Physics capsule snagging

            var mr = dome.GetComponent<MeshRenderer>();
            if (mr != null)
            {
                Shader smokeShader = Shader.Find("BRANCH/VFX/TacticalSmoke");
                if (smokeShader == null)
                    smokeShader = Shader.Find("Universal Render Pipeline/Unlit");
                if (smokeShader != null)
                {
                    var mat = new Material(smokeShader);
                    if (mat.HasProperty("_BaseColor"))
                        mat.SetColor("_BaseColor", new Color(0.24f, 0.27f, 0.34f, 0.94f));
                    mr.sharedMaterial = mat;
                }
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            m_VisualDome = dome.transform;
        }
    }
}
