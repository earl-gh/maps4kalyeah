using System;
using UnityEngine;

namespace Branch.Rendering
{
    /// <summary>
    /// Draws only what the camera can see from where it stands. The table is worked out in Blender (corner/visible.py):
    /// the map in cells of a few metres on two levels, one bit per renderer. Work is done only when the camera enters another cell.
    /// Outside the table everything is drawn, so a gap can cost speed but never hide a player's cover.
    /// </summary>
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

        private Table _table;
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
            _bits = new byte[_table.cells.Length][];
            for (int i = 0; i < _bits.Length; i++)
                _bits[i] = string.IsNullOrEmpty(_table.cells[i]) ? null : Convert.FromBase64String(_table.cells[i]);
        }

        private void OnDisable() => Show(-1);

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
            for (int k = 0; k < renderers.Length; k++)
                if (renderers[k] != null)
                    renderers[k].forceRenderingOff = bits != null && (bits[k >> 3] & (1 << (k & 7))) == 0;
        }
    }
}
