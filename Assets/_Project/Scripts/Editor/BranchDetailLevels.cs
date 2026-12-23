using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Branch.Rendering;
using UnityEngine;

namespace Branch.Editor
{
    /// <summary>
    /// The importer makes lighter detail levels by dropping triangles. This measures what each level really loses and
    /// finds the distance from which a player cannot see the loss. Where a place has too many triangles, the models that lose the
    /// fewest pixels for each triangle saved go first, so a small bolt gives way long before a wall does.
    /// </summary>
    internal static class BranchDetailLevels
    {
        private const float Pixel = 0.97e-3f;     // metres per metre of distance: one pixel of a picture 720 high in ADS, the closest zoom
        private const float Shift = 2.5f;         // pixels a surface may move
        private const float Hole = 20f;           // pixels in all that may move further than that or go missing
        private const float Spot = 0.008f;        // square metres that one sample stands for
        private const int MostSamples = 60000;
        private const long Budget = 225000;       // triangles of map in one view: the plan's 250,000 less the hero, the slingshot and effects
        private static readonly byte[] Distances = { 8, 10, 12, 14, 17, 20, 24, 28, 34, 40, 48, 58, 70 };
        private static readonly float[] Prices = { 0f, 0.06f, 0.12f, 0.25f, 0.5f, 1f, 2f, 4f, 8f }; // pixels that may be lost for each triangle saved

        public static void Fit(BranchVisibility v)
        {
            var clock = System.Diagnostics.Stopwatch.StartNew();
            int n = v.renderers.Length;
            v.middle = new byte[n * Prices.Length];
            v.far = new byte[n * Prices.Length];
            var counts = new long[n][];
            var jobs = new List<(int k, Vector3[] at, int[] full, int[][] lighter)>();
            for (int k = 0; k < n; k++)
            {
                Mesh mesh = v.renderers[k].GetComponent<MeshFilter>().sharedMesh;
                int levels = Mathf.Min(Mathf.Clamp(mesh.lodCount, 1, 3), Most(v.renderers[k].name));
                int[] Take(int level) => Enumerable.Range(0, mesh.subMeshCount).SelectMany(s => mesh.GetIndices(s, mesh.lodCount > 1 ? level : -1, true)).ToArray();
                int[][] all = Enumerable.Range(0, levels).Select(Take).ToArray();
                counts[k] = Enumerable.Range(0, 3).Select(l => (long)all[Mathf.Min(l, levels - 1)].Length / 3).ToArray();
                if (levels < 2)
                    continue;
                Matrix4x4 place = v.renderers[k].localToWorldMatrix;
                jobs.Add((k, mesh.vertices.Select(p => place.MultiplyPoint3x4(p)).ToArray(), all[0], all.Skip(1).ToArray()));
            }
            Parallel.ForEach(jobs, job =>
            {
                for (int level = 0; level < job.lighter.Length; level++)
                {
                    float[] lost = Lost(job.at, job.full, job.lighter[level]);
                    float saved = (job.full.Length - job.lighter[level].Length) / 3f;
                    for (int s = 0; s < Prices.Length && saved > 0f; s++)
                    {
                        int d = Array.FindIndex(lost, pixels => pixels <= Mathf.Max(Hole, Prices[s] * saved));
                        (level == 0 ? v.middle : v.far)[s * n + job.k] = d < 0 ? (byte)0 : Distances[d];
                    }
                }
            });
            byte[] near = v.middle.Take(n).ToArray(), away = v.far.Take(n).ToArray();
            Debug.Log($"[V10] Detail levels of {jobs.Count} models measured in {clock.Elapsed.TotalSeconds:F0} s; level 1 fits {near.Count(d => d > 0)} models, from {Median(near)} m, level 2 fits {away.Count(d => d > 0)}, from {Median(away)} m");
            KeepBudget(v, counts);
        }

        /// <summary>
        /// How many levels a model may ever use, also where the budget is tight. A lighter flat pane is half a pane, so windows always stay whole,
        /// and roof tiles stop at the middle level before leaves show through them.
        /// </summary>
        private static int Most(string model) =>
            model.Contains("__capiz") || model.Contains("__glass") || model.Contains("__paper") ? 1 : model.Contains("__teja") ? 2 : 3;

        private static int Median(byte[] all)
        {
            byte[] used = all.Where(d => d > 0).OrderBy(d => d).ToArray();
            return used.Length == 0 ? 0 : used[used.Length / 2];
        }

        /// <summary>How many pixels of the model go missing or move too far with the lighter level, at each distance.</summary>
        private static float[] Lost(Vector3[] at, int[] full, int[] light)
        {
            if (light.Length == 0 || light.Length >= full.Length)
                return Distances.Select(_ => float.MaxValue).ToArray();
            float area = 0f;
            for (int i = 0; i < full.Length; i += 3)
                area += Vector3.Cross(at[full[i + 1]] - at[full[i]], at[full[i + 2]] - at[full[i]]).magnitude * 0.5f;
            float spot = Mathf.Max(Spot, area / MostSamples);
            float reach = Distances[Distances.Length - 1] * Pixel * Shift;
            var near = new Grid(at, light, reach);
            var off = new int[Distances.Length]; // samples that moved too far to be missed at each distance
            var random = new System.Random(1);
            float owed = (float)random.NextDouble() * spot;
            for (int i = 0; i < full.Length; i += 3)
            {
                Vector3 a = at[full[i]], b = at[full[i + 1]], c = at[full[i + 2]];
                Vector3 normal = Vector3.Cross(b - a, c - a);
                owed += normal.magnitude * 0.5f;
                normal = normal.normalized;
                while (owed >= spot)
                {
                    owed -= spot;
                    float s = Mathf.Sqrt((float)random.NextDouble()), t = (float)random.NextDouble();
                    float moved = near.Distance(a * (1f - s) + b * (s * (1f - t)) + c * (s * t), normal);
                    for (int d = 0; d < Distances.Length && moved > Distances[d] * Pixel * Shift; d++)
                        off[d]++;
                }
            }
            return Distances.Select((d, i) => off[i] * spot / (d * Pixel * d * Pixel)).ToArray();
        }

        /// <summary>
        /// Walks through every cell, looks round, and counts the triangles in view. Where the budget breaks, the cell becomes thriftier.
        /// </summary>
        private static void KeepBudget(BranchVisibility v, long[][] counts)
        {
            BranchVisibility.Table t = JsonUtility.FromJson<BranchVisibility.Table>(v.table.text);
            Bounds[] box = v.renderers.Select(r => r.bounds).ToArray();
            v.thrift = new byte[t.cells.Length];
            var worst = new long[t.cells.Length];
            Matrix4x4 lens = Matrix4x4.Perspective(56f, 2.22f, 0.07f, 450f);
            var planes = new Plane[6];
            for (int cell = 0; cell < t.cells.Length; cell++)
            {
                if (string.IsNullOrEmpty(t.cells[cell]))
                    continue;
                byte[] bits = Convert.FromBase64String(t.cells[cell]);
                Vector3 centre = BranchVisibility.Centre(t, cell);
                int[] seen = Enumerable.Range(0, box.Length).Where(k => (bits[k >> 3] & (1 << (k & 7))) != 0).ToArray();
                float[] away = seen.Select(k => BranchVisibility.Away(t, box[k], centre)).ToArray();
                var views = new List<int[]>();
                for (int yaw = 0; yaw < 360; yaw += 30)
                {
                    Matrix4x4 eye = Matrix4x4.Scale(new Vector3(1f, 1f, -1f)) * Matrix4x4.TRS(centre, Quaternion.Euler(0f, yaw, 0f), Vector3.one).inverse;
                    GeometryUtility.CalculateFrustumPlanes(lens * eye, planes);
                    views.Add(Enumerable.Range(0, seen.Length).Where(i => GeometryUtility.TestPlanesAABB(planes, box[seen[i]])).ToArray());
                }
                for (byte s = 0; s < Prices.Length; s++)
                {
                    v.thrift[cell] = s;
                    int step = s * box.Length;
                    worst[cell] = views.Max(view => view.Sum(i => counts[seen[i]][BranchVisibility.Level(away[i], v.middle[step + seen[i]], v.far[step + seen[i]])]));
                    if (worst[cell] <= Budget)
                        break;
                }
            }
            long[] used = worst.Where(w => w > 0).OrderBy(w => w).ToArray();
            Debug.Log($"[V10] Worst view per cell: median {used[used.Length / 2]}, heaviest {used[used.Length - 1]} triangles of map; cells per step of thrift {string.Join(" ", Enumerable.Range(0, Prices.Length).Select(s => v.thrift.Where((h, c) => h == s && worst[c] > 0).Count()))}, {used.Count(w => w > Budget)} stay above {Budget}");
        }

        /// <summary>Triangles sorted into boxes of space, to find the nearest one that faces the same way.</summary>
        private sealed class Grid
        {
            private readonly Vector3[] _at;
            private readonly int[] _tri;
            private readonly Vector3[] _normal;
            private readonly float _side, _reach;
            private readonly Dictionary<(int, int, int), List<int>> _cells = new Dictionary<(int, int, int), List<int>>();

            public Grid(Vector3[] at, int[] tri, float reach)
            {
                _at = at;
                _tri = tri;
                _reach = reach;
                _side = 0.5f;
                _normal = new Vector3[tri.Length / 3];
                for (int i = 0; i < _normal.Length; i++)
                {
                    Vector3 a = at[tri[i * 3]], b = at[tri[i * 3 + 1]], c = at[tri[i * 3 + 2]];
                    _normal[i] = Vector3.Cross(b - a, c - a).normalized;
                    if (_normal[i] == Vector3.zero)
                        continue;
                    Vector3 lo = Vector3.Min(a, Vector3.Min(b, c)) - Vector3.one * reach, hi = Vector3.Max(a, Vector3.Max(b, c)) + Vector3.one * reach;
                    var (x0, y0, z0) = Key(lo);
                    var (x1, y1, z1) = Key(hi);
                    for (int x = x0; x <= x1; x++)
                        for (int y = y0; y <= y1; y++)
                            for (int z = z0; z <= z1; z++)
                            {
                                // A large slanted triangle touches only the boxes along its plane.
                                Vector3 middle = new Vector3(x + 0.5f, y + 0.5f, z + 0.5f) * _side;
                                if (Mathf.Abs(Vector3.Dot(_normal[i], middle - a)) > _side * 0.87f + reach)
                                    continue;
                                if (!_cells.TryGetValue((x, y, z), out List<int> list))
                                    _cells[(x, y, z)] = list = new List<int>();
                                list.Add(i);
                            }
                }
            }

            private (int, int, int) Key(Vector3 p) => (Mathf.FloorToInt(p.x / _side), Mathf.FloorToInt(p.y / _side), Mathf.FloorToInt(p.z / _side));

            /// <summary>Metres to the nearest triangle that faces the same way, or a large number when none is in reach.</summary>
            public float Distance(Vector3 p, Vector3 normal)
            {
                float best = _reach * _reach * 1.01f;
                if (_cells.TryGetValue(Key(p), out List<int> list))
                    foreach (int i in list)
                        if (Vector3.Dot(_normal[i], normal) > 0.3f)
                            best = Mathf.Min(best, (Closest(p, _at[_tri[i * 3]], _at[_tri[i * 3 + 1]], _at[_tri[i * 3 + 2]]) - p).sqrMagnitude);
                return Mathf.Sqrt(best);
            }

            /// <summary>The point of a triangle nearest to p (Ericson, Real-Time Collision Detection).</summary>
            private static Vector3 Closest(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
            {
                Vector3 ab = b - a, ac = c - a, ap = p - a;
                float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap);
                if (d1 <= 0f && d2 <= 0f) return a;
                Vector3 bp = p - b;
                float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp);
                if (d3 >= 0f && d4 <= d3) return b;
                float vc = d1 * d4 - d3 * d2;
                if (vc <= 0f && d1 >= 0f && d3 <= 0f) return a + ab * (d1 / (d1 - d3));
                Vector3 cp = p - c;
                float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp);
                if (d6 >= 0f && d5 <= d6) return c;
                float vb = d5 * d2 - d1 * d6;
                if (vb <= 0f && d2 >= 0f && d6 <= 0f) return a + ac * (d2 / (d2 - d6));
                float va = d3 * d6 - d5 * d4;
                if (va <= 0f && d4 - d3 >= 0f && d5 - d6 >= 0f) return b + (c - b) * ((d4 - d3) / (d4 - d3 + (d5 - d6)));
                float all = 1f / (va + vb + vc);
                return a + ab * (vb * all) + ac * (vc * all);
            }
        }
    }
}
