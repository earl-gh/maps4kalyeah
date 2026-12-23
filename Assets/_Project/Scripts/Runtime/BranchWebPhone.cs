using Branch.Gameplay;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Rendering
{
    /// <summary>
    /// Keeps the web page smooth on a phone. At the start it draws the whole map once, so no shader is built in the middle of a fight.
    /// After that it watches the frame rate: when it falls it draws fewer pixels, when there is room it draws more. Buttons and text stay sharp.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchWebPhone : MonoBehaviour
    {
        private static readonly float[] Scales = { 1f, 0.9f, 0.8f, 0.72f, 0.64f, 0.56f, 0.5f };
        private const float Window = 0.75f, Low = 52f, Good = 57.5f, Hitch = 0.25f;

        private int _step = 2, _slow, _fine, _frames, _downs;
        private float _time, _rest = 4f, _rateBefore, _patience = 1f; // every change shows as a short stop, so each failed try doubles the wait for the next
        private readonly float[] _failedAt = new float[Scales.Length];

        /// <summary>Frames a second and the share of pixels, for the settings window. Empty outside a phone browser.</summary>
        public static string Readout { get; private set; } = string.Empty;

#if UNITY_WEBGL && !UNITY_EDITOR
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Begin()
        {
            WarmUp();
            if (Application.isMobilePlatform && UniversalRenderPipeline.asset != null)
                new GameObject("Web_Phone").AddComponent<BranchWebPhone>();
        }
#endif

        /// <summary>Draws every model once into a tiny hidden picture. A browser builds a shader at its first use, and each one stops the game for a moment.</summary>
        public static void WarmUp()
        {
            var table = FindAnyObjectByType<BranchVisibility>();
            var smoke = BranchTacticalSmoke.SpawnSmoke(new Vector3(0f, 2f, 0f), 0.05f);
            var tiny = new RenderTexture(64, 64, 24, RenderTextureFormat.ARGB32);
            var go = new GameObject("Warm_Up");
            var cam = go.AddComponent<Camera>();
            cam.enabled = false;
            cam.orthographic = true;
            cam.orthographicSize = 80f;
            cam.nearClipPlane = 1f;
            cam.farClipPlane = 400f;
            cam.targetTexture = tiny;
            go.transform.SetPositionAndRotation(new Vector3(0f, 120f, 0f), Quaternion.Euler(90f, 0f, 0f));
            if (table != null)
            {
                table.hideNothing = true;
                table.Redraw(new Vector3(9999f, 0f, 9999f));
            }
            var request = new RenderPipeline.StandardRequest { destination = tiny };
            if (RenderPipeline.SupportsRenderRequest(cam, request))
                RenderPipeline.SubmitRenderRequest(cam, request);
            if (table != null)
            {
                table.hideNothing = false;
                Camera main = Camera.main;
                table.Redraw(main != null ? main.transform.position : Vector3.zero);
            }
            cam.targetTexture = null;
            Destroy(go);
            Destroy(tiny);
            Destroy(smoke.gameObject);
        }

        private void Awake()
        {
            UniversalRenderPipeline.asset.msaaSampleCount = 2; // half the edge samples: on a small sharp screen the difference hardly shows
            for (int i = 0; i < _failedAt.Length; i++)
                _failedAt[i] = float.NegativeInfinity;
            Apply(_step);
        }

        private void Apply(int step)
        {
            _step = step;
            UniversalRenderPipeline.asset.renderScale = Scales[step];
            _rest = 0.5f; // the change itself costs a moment
            _slow = _fine = 0;
        }

        private void Update()
        {
            float dt = Time.unscaledDeltaTime;
            if (dt > Hitch)
                return; // the player left the page, or something loaded
            if (_rest > 0f)
            {
                _rest -= dt;
                _time = _frames = 0;
                return;
            }
            _time += dt;
            _frames++;
            if (_time < Window)
                return;
            float rate = _frames / _time;
            _time = _frames = 0;
            Readout = $"{rate:F0} frames a second, {Scales[_step] * 100f:F0}% of the pixels";
            Judge(rate, Time.unscaledTime);
        }

        /// <summary>One look at the frame rate. Kept apart from the clock so that a check can play it through.</summary>
        public int Judge(float rate, float now)
        {
            _slow = rate < Low ? _slow + 1 : 0;
            _fine = rate >= Good ? _fine + 1 : 0;
            if (_downs >= 2 && rate < Low)
            {
                // Two steps down brought nothing, so the pixels are not what is slow. Give the picture back.
                if (rate < _rateBefore * 1.08f)
                {
                    int back = Mathf.Max(0, _step - _downs);
                    for (int i = _step; i > back; i--)
                        _failedAt[i] = now;
                    _downs = 0;
                    _patience *= 2f;
                    Apply(back);
                    return _step;
                }
                _downs = 0;
            }
            if (_slow >= 2 && _step < Scales.Length - 1 && now - _failedAt[_step + 1] > 45f * _patience)
            {
                if (_downs == 0)
                    _rateBefore = rate;
                _downs++;
                if (_step < 2 || !float.IsNegativeInfinity(_failedAt[_step]))
                    _patience *= 2f;
                _failedAt[_step] = now; // this many pixels were too many; do not come back too soon
                Apply(_step + 1);
            }
            else if (_fine >= 8 && _step > 0 && now - _failedAt[_step - 1] > 45f * _patience)
            {
                _downs = 0;
                Apply(_step - 1);
            }
            else if (rate >= Low)
            {
                _downs = 0;
            }
            return _step;
        }
    }
}
