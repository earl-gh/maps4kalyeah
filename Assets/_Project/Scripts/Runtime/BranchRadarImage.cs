using UnityEngine;
using UnityEngine.UI;

namespace Branch.Gameplay
{
    /// <summary>
    /// A round window on the map picture. It turns and moves the picture inside the window, so no mask is needed and each pixel is drawn once.
    /// The picture has north at its top and the origin of the world in its middle.
    /// </summary>
    public sealed class BranchRadarImage : RawImage
    {
        private const int Sides = 48;

        private Vector2 _centre = new Vector2(0.5f, 0.5f);
        private float _yaw;

        /// <summary>Puts a place in the middle of the window and a direction at its top. The window shows as many metres as the whole picture.</summary>
        public void Turn(Vector3 place, float yaw, float halfMetres)
        {
            var centre = new Vector2(0.5f + place.x / (2f * halfMetres), 0.5f + place.z / (2f * halfMetres));
            if ((centre - _centre).sqrMagnitude < 1e-7f && Mathf.Abs(Mathf.DeltaAngle(yaw, _yaw)) < 0.1f)
                return; // standing still costs nothing
            _centre = centre;
            _yaw = yaw;
            SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            Rect r = GetPixelAdjustedRect();
            float turn = _yaw * Mathf.Deg2Rad;
            vh.AddVert(r.center, color, _centre);
            for (int i = 0; i < Sides; i++)
            {
                float a = 2f * Mathf.PI * i / Sides;
                // On the screen the point lies at angle a from the top. In the world the same point lies further round by the player's own direction.
                vh.AddVert(r.center + new Vector2(Mathf.Sin(a) * r.width, Mathf.Cos(a) * r.height) * 0.5f, color,
                    _centre + new Vector2(Mathf.Sin(a + turn), Mathf.Cos(a + turn)) * 0.5f);
                vh.AddTriangle(0, i + 1, (i + 1) % Sides + 1);
            }
        }
    }
}
