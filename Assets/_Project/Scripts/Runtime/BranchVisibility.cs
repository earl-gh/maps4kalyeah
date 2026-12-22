using System;
using UnityEngine;

namespace Branch.Rendering
{
    /// <summary>
    /// Draws only what the camera can see from where it stands. The table is worked out in Blender (corner/visible.py):
    /// the map in cells of a few metres on two levels, one bit per renderer. Work is done only when the camera enters another cell.
    /// Models far from the cell use the lighter detail levels that the importer made. They change only with the cell, so nothing flickers.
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

        [Tooltip("Metres from which a model uses detail level 1.")] [Min(4f)] public float middle = 14f;
        [Tooltip("Metres from which a model uses detail level 2.")] [Min(8f)] public float far = 28f;
        [Tooltip("For checks: draw the parts that the table hides.")] public bool hideNothing;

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
                _levels[k] = renderers[k].TryGetComponent(out MeshFilter f) && f.sharedMesh != null ? Mathf.Min(f.sharedMesh.lodCount, Levels(renderers[k].name)) : 1;
            }
            _bits = new byte[_table.cells.Length][];
            for (int i = 0; i < _bits.Length; i++)
                _bits[i] = string.IsNullOrEmpty(_table.cells[i]) ? null : Convert.FromBase64String(_table.cells[i]);
        }

        /// <summary>
        /// How many detail levels a model may use. The importer thins a flat pane by dropping one of its two triangles,
        /// so window panes always stay whole, and roof tiles stop at the middle level before leaves show through them.
        /// </summary>
        private static int Levels(string model) =>
            model.Contains("__capiz") || model.Contains("__glass") || model.Contains("__paper") ? 1 : model.Contains("__teja") ? 2 : int.MaxValue;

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
            Vector3 centre = default;
            if (bits != null)
            {
                int flat = cell % (_table.nx * _table.nz);
                centre = new Vector3(_table.x0 + (flat / _table.nz + 0.5f) * _table.cell, cell == flat ? 1.6f : 5f, _table.z0 + (flat % _table.nz + 0.5f) * _table.cell);
            }
            float half = _table == null ? 0f : _table.cell * 0.71f; // the camera may stand in a corner of the cell
            for (int k = 0; k < renderers.Length; k++)
            {
                if (renderers[k] == null)
                    continue;
                renderers[k].forceRenderingOff = !hideNothing && bits != null && (bits[k >> 3] & (1 << (k & 7))) == 0;
                if (_levels == null)
                    continue;
                float away = bits == null ? 0f : Mathf.Sqrt(_box[k].SqrDistance(centre)) - half;
                renderers[k].forceMeshLod = (short)(_levels[k] < 2 ? 0 : away < middle ? -1 : Mathf.Min(away < far ? 1 : 2, _levels[k] - 1));
            }
        }
    }
}
