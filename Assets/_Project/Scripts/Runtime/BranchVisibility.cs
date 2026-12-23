using System;
using UnityEngine;

namespace Branch.Rendering
{
    /// <summary>
    /// Draws only what the camera can see from where it stands. The table is worked out in Blender (corner/visible.py):
    /// the map in cells of a few metres on two levels, one bit per renderer. Work is done only when the camera enters another cell.
    /// Models far from the cell use the lighter detail levels that the importer made. They change only with the cell, so nothing flickers.
    /// A lighter level drops whole triangles, so each model says from how far away its own loss is too small to see (BranchDetailLevels).
    /// Outside the table everything is drawn, so a gap can cost speed but never hide a player's cover.
    /// </summary>
    [DefaultExecutionOrder(200)] // after the camera has moved, so a new cell is never one frame late
    [DisallowMultipleComponent]
    public sealed class BranchVisibility : MonoBehaviour
    {
        [Serializable]
        public sealed class Table
        {
            public float cell, splitY, x0, z0;
            public int nx, nz;
            public string[] names, cells;
        }

        public TextAsset table;
        [Tooltip("In the order of the names in the table.")] public Renderer[] renderers;

        [Tooltip("Metres from which each model may use detail level 1. Zero: never.")] public float[] middle;
        [Tooltip("Metres from which each model may use detail level 2. Zero: never.")] public float[] far;
        [Tooltip("Per cell, how much sooner the lighter levels start, so the heaviest places stay in the triangle budget. One: not at all.")] public float[] hurry;
        [Tooltip("For checks: draw the parts that the table hides.")] public bool hideNothing;
        [Tooltip("For checks: draw every model at full detail.")] public bool fullDetail;

        private Table _table;
        private Bounds[] _box;
        private byte[][] _bits;
        private Camera _camera;
        private int _shown = int.MinValue;

        /// <summary>Index of the cell that is drawn now, or -1 when everything is drawn.</summary>
        public int Cell => _shown;

        private void Awake()
        {
            _table = JsonUtility.FromJson<Table>(table.text);
            if (_table.names.Length != renderers.Length || _table.cells.Length != 2 * _table.nx * _table.nz)
                throw new InvalidOperationException("The visibility table does not fit this scene. Export again.");
            _box = new Bounds[renderers.Length];
            for (int k = 0; k < renderers.Length; k++)
                _box[k] = renderers[k].bounds;
            _bits = new byte[_table.cells.Length][];
            for (int i = 0; i < _bits.Length; i++)
                _bits[i] = string.IsNullOrEmpty(_table.cells[i]) ? null : Convert.FromBase64String(_table.cells[i]);
        }

        /// <summary>The middle of a cell, at the height of a player's eyes.</summary>
        public static Vector3 Centre(Table t, int cell)
        {
            int flat = cell % (t.nx * t.nz);
            return new Vector3(t.x0 + (flat / t.nz + 0.5f) * t.cell, cell == flat ? 1.6f : 5f, t.z0 + (flat % t.nz + 0.5f) * t.cell);
        }

        /// <summary>Metres to the nearest side of a model from anywhere in the cell. The camera may stand in a corner of it.</summary>
        public static float Away(Table t, Bounds box, Vector3 centre) => Mathf.Sqrt(box.SqrDistance(centre)) - t.cell * 0.71f;

        public static int Level(float away, float middle, float far, float hurry) =>
            far > 0f && away >= far * hurry ? 2 : middle > 0f && away >= middle * hurry ? 1 : 0;

        private void OnDisable() => Show(-1);

        /// <summary>Draws the current cell again after a setting changed.</summary>
        public void Redraw(Vector3 eye)
        {
            _shown = int.MinValue;
            Refresh(eye);
        }

        private void LateUpdate()
        {
            if (_camera == null)
                _camera = Camera.main;
            if (_camera != null)
                Refresh(_camera.transform.position);
        }

        public void Refresh(Vector3 eye)
        {
            int i = Mathf.FloorToInt((eye.x - _table.x0) / _table.cell);
            int j = Mathf.FloorToInt((eye.z - _table.z0) / _table.cell);
            bool outside = i < 0 || j < 0 || i >= _table.nx || j >= _table.nz;
            int cell = outside ? -1 : ((eye.y > _table.splitY ? _table.nx : 0) + i) * _table.nz + j;
            Show(cell >= 0 && _bits[cell] == null ? -1 : cell);
        }

        private void Show(int cell)
        {
            if (cell == _shown)
                return;
            _shown = cell;
            byte[] bits = cell < 0 ? null : _bits[cell];
            Vector3 centre = bits == null ? default : Centre(_table, cell);
            float sooner = bits == null || hurry == null || hurry.Length == 0 ? 1f : hurry[cell];
            for (int k = 0; k < renderers.Length; k++)
            {
                if (renderers[k] == null)
                    continue;
                renderers[k].forceRenderingOff = !hideNothing && bits != null && (bits[k >> 3] & (1 << (k & 7))) == 0;
                if (_box == null)
                    continue;
                // Never minus one: that lets the engine thin a model by its size on screen, and faces go missing right in front of the player.
                renderers[k].forceMeshLod = (short)(fullDetail || bits == null || middle == null || k >= middle.Length ? 0 : Level(Away(_table, _box[k], centre), middle[k], far[k], sooner));
            }
        }
    }
}
