using Branch.Gameplay;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Rendering
{
    /// <summary>
    /// The seam between 1896 (west) and 2026 (east). It feeds the colour mood and the thin haze to the environment shader,
    /// and lets the screen edges shiver for a moment when the camera passes through. The centre of the screen, where a
    /// player aims, stays sharp, and enemies are never tinted.
    /// </summary>
    [ExecuteAlways]
    [DisallowMultipleComponent]
    public sealed class BranchTimeSeam : MonoBehaviour
    {
        private static readonly int EraId = Shader.PropertyToID("_BranchEra");
        private static readonly int VeilId = Shader.PropertyToID("_BranchEraVeil");

        [Tooltip("World x where the two years meet.")] public float seamX = -1.5f;
        [Tooltip("Metres on each side over which the mood changes.")] [Min(0.1f)] public float halfWidth = 6f;
        [Range(0f, 1f)] public float mood = 1f;
        [Range(0f, 0.2f)] public float veil = 0.07f;
        [ColorUsage(false)] public Color veilColor = new Color(0.80f, 0.88f, 0.93f);

        [Header("Crossing")]
        [Tooltip("Global volume whose weight rises and falls once per crossing. Optional.")] public Volume shiver;
        [Min(0.05f)] public float shiverSeconds = 0.45f;

        private Camera _camera;
        private UniversalAdditionalCameraData _cameraData;
        private float _side;
        private float _left;

        /// <summary>How strong the crossing effect is now, from 0 to 1.</summary>
        public float Shiver => _left <= 0f ? 0f : Mathf.Sin(Mathf.PI * Mathf.Clamp01(_left / shiverSeconds));

        private void OnEnable()
        {
            Apply();
            _side = 0f;
            _left = 0f;
            SetWeight(0f);
        }

        private void OnDisable()
        {
            Shader.SetGlobalVector(EraId, Vector4.zero);
            SetWeight(0f);
        }

        private void OnValidate()
        {
            if (isActiveAndEnabled)
                Apply();
        }

        public void Apply()
        {
            Shader.SetGlobalVector(EraId, new Vector4(seamX, halfWidth, mood, veil));
            Shader.SetGlobalColor(VeilId, veilColor.linear);
        }

        private void LateUpdate()
        {
            if (!Application.isPlaying)
                return;
            if (_camera == null)
            {
                _camera = Camera.main;
                if (_camera == null)
                    return;
                _camera.TryGetComponent(out _cameraData);
                _side = 0f;
            }

            // A small dead zone stops a player who strafes on the line from setting it off again and again.
            float x = _camera.transform.position.x - seamX;
            if (Mathf.Abs(x) > 0.35f)
            {
                float now = Mathf.Sign(x);
                if (_side != 0f && now != _side && _left <= 0f)
                    _left = shiverSeconds;
                _side = now;
            }

            if (_left <= 0f)
                return;
            _left -= Time.deltaTime;
            SetWeight(BranchPlayerSettings.ReducedCameraMotion ? 0f : Shiver);
            // Volumes on this project update only when a script asks, so the cost exists only while crossing.
            if (_cameraData != null)
                _camera.UpdateVolumeStack(_cameraData);
        }

        private void SetWeight(float weight)
        {
            if (shiver != null)
                shiver.weight = weight;
        }
    }
}
