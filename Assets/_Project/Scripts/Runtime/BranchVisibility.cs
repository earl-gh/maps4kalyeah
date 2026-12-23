using System;
using UnityEngine;

namespace Branch.Rendering
{
    /// <summary>
    /// Draws only what the camera can see from where it stands. The table is worked out in Blender (corner/visible.py):
    /// the map in cells of a few metres on two levels, one bit per renderer. Work is done only when the camera enters another cell.
    /// Models far from the cell use lighter detail levels, each only from where its error is too small to see. They change only with the cell, so nothing flickers.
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

        /// <summary>Metres that a surface may have moved in each detail level (Editor/LighterLevels.cs makes them).</summary>
        public static readonly float[] Errors = { 0f, 0.012f, 0.03f, 0.07f, 0.15f };
        private const float Unseen = 3e-3f; // of the distance: 2 pixels of a picture 720 high, 3 in ADS, the closest zoom

        [Tooltip("For checks: draw the parts that the table hides.")] public bool hideNothing;
        [Tooltip("For checks: draw every model at full detail.")] public bool fullDetail;

        private Table _table;
        private Bounds[] _box;
        private int[] _levels;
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
            _levels = new int[renderers.Length];
            for (int k = 0; k < renderers.Length; k++)
            {
                _box[k] = renderers[k].bounds;
                _levels[k] = renderers[k].TryGetComponent(out MeshFilter f) ? f.sharedMesh.lodCount : 1;
            }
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

        /// <summary>The lightest level whose error nobody can see from this far.</summary>
        public static int Level(float away, int levels)
        {
            int level = 0;
            while (level + 1 < levels && Errors[level + 1] <= away * Unseen)
                level++;
            return level;
        }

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
            bool whole = fullDetail || bits == null;
            for (int k = 0; k < renderers.Length; k++)
            {
                if (renderers[k] == null)
                    continue;
                renderers[k].forceRenderingOff = !hideNothing && bits != null && (bits[k >> 3] & (1 << (k & 7))) == 0;
                if (_box == null)
                    continue;
                // Never minus one: that lets the engine thin a model by its size on screen, and faces go missing right in front of the player.
                renderers[k].forceMeshLod = (short)(whole ? 0 : Level(Away(_table, _box[k], centre), _levels[k]));
            }
        }
    }
}
