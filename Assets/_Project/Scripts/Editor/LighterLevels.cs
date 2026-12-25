using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using Branch.Rendering;
using UnityEngine;

namespace Branch.Editor
{
    /// <summary>
    /// Makes the lighter detail levels of the map. The importer's own levels halve the triangles whatever that breaks, so half a window pane goes missing.
    /// Here a level stops as soon as a surface would move further than BranchVisibility.Errors allows, or lose its painted shade. Each new corner
    /// then takes texture, baked light and shade from the old surface it lies on, so nothing smears.
    /// </summary>
    public static class LighterLevels
    {
        // meshoptimizer 1.3, MIT licence. Built by .github/unity/meshopt/build.sh
        private const string Library = ".github/unity/meshopt/libmeshopt.so";
        private const uint Absolute = 4, Prune = 8;
        private const float Margin = 0.05f; // metres a surface may run past its piece of the light map: under one of its pixels
        private const float Far = 0.25f; // metres that light may be off: four of those pixels
        private const float Dim = 0.02f; // how far painted shade may be off, of 1. It darkens the foot of a wall, and a flat wall has points for nothing else
        private const int Channels = 9; // red, green and blue for each of the three ways a face can look
        private const float Box = 0.5f; // metres: how finely space is divided to look for surfaces

        [DllImport("libdl.so.2")] private static extern IntPtr dlopen(string file, int flags);
        [DllImport("libdl.so.2")] private static extern IntPtr dlsym(IntPtr library, string name);
        private delegate UIntPtr Simplify(int[] to, int[] from, UIntPtr count, Vector3[] at, UIntPtr points, UIntPtr stride, float[] shade, UIntPtr shadeStride, float[] weights, UIntPtr shades, IntPtr locked, UIntPtr target, float error, uint options, IntPtr result);
        private static Simplify _simplify;

        public sealed class Shape
        {
            public Vector3[] at, normal;
            public Vector4[] tangent;
            public Vector2[] uv, light;
            public Color[] shade;
            public int[] tri;
        }

        /// <summary>Gives an imported mesh its detail levels. Scale turns its units into metres. Only a lightmapped mesh needs levels that follow its light map.</summary>
        public static void AddTo(Mesh mesh, float scale, bool lightmapped)
        {
            if (mesh.subMeshCount != 1 || mesh.GetTopology(0) != MeshTopology.Triangles)
                return;
            Vector2[] layout = mesh.uv2;
            var s = new Shape { at = mesh.vertices, normal = mesh.normals, tangent = mesh.tangents, uv = mesh.uv, light = lightmapped ? layout : new Vector2[0], shade = mesh.colors, tri = mesh.triangles };
            List<int[]> levels = Make(s, scale);
            if (levels.Count == 0)
                return;
            Bounds box = mesh.bounds;
            mesh.indexFormat = s.at.Length > 65535 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16;
            mesh.vertices = s.at;
            mesh.normals = s.normal;
            if (s.tangent.Length > 0) mesh.tangents = s.tangent;
            if (s.uv.Length > 0) mesh.uv = s.uv;
            if (s.light.Length == 0 && layout.Length > 0) // lit by probes: the bake still reads the layout of the full shape
                Array.Resize(ref layout, s.at.Length);
            mesh.uv2 = s.light.Length > 0 ? s.light : layout;
            if (s.shade.Length > 0) mesh.colors32 = Array.ConvertAll(s.shade, c => (Color32)c); // four bytes a point, not sixteen
            var all = new List<int>(s.tri);
            var ranges = new List<MeshLodRange> { new MeshLodRange(0, (uint)s.tri.Length) };
            foreach (int[] level in levels)
            {
                if (level == null) // nothing worth saving since the level before
                {
                    ranges.Add(ranges[ranges.Count - 1]);
                    continue;
                }
                ranges.Add(new MeshLodRange((uint)all.Count, (uint)level.Length));
                all.AddRange(level);
            }
            mesh.SetIndices(all, MeshTopology.Triangles, 0, false);
            mesh.lodCount = ranges.Count;
            mesh.SetLods(ranges, 0);
            mesh.bounds = box;
        }

        /// <summary>One list of corners for each error after the first. Null means the same as the level before. The shape gains the points they need.</summary>
        public static List<int[]> Make(Shape s, float scale)
        {
            var levels = new List<int[]>();
            int[] bare = Joined(s, out Vector3[] spots);
            float[] dim = Shades(s, bare, spots.Length);
            int[] sheet = Sheets(s.at.Length, s.tri);
            var corner = new Dictionary<(int place, int sheet), int>();
            for (int i = 0; i < bare.Length; i++)
                corner[(bare[i], sheet[s.tri[i]])] = s.tri[i];
            var lit = new Lit(s, bare);

            var own = new Dictionary<(int place, int from), int>();
            var find = new Finder(s.at, s.tri, BranchVisibility.Errors[BranchVisibility.Errors.Length - 1] / scale, Box / scale);

            // Parts whose new surface runs over a break in the light map: it would take its light from somewhere else.
            HashSet<int> Strays(int[] light, Vector3[] at, int[] parts, float error)
            {
                var set = new HashSet<int>();
                for (int t = 0; t < light.Length && s.light.Length > 0; t += 3)
                {
                    if (set.Contains(parts[light[t]]))
                        continue;
                    Vector3 a = at[light[t]], b = at[light[t + 1]], c = at[light[t + 2]];
                    Vector3 cross = Vector3.Cross(b - a, c - a), middle = (a + b + c) / 3f;
                    int from = find.Under(middle, cross.normalized, error);
                    bool stray = lit.Strays(light[t], a, from * 3, Margin / scale) || lit.Strays(light[t + 1], b, from * 3, Margin / scale) || lit.Strays(light[t + 2], c, from * 3, Margin / scale);
                    if (!stray && cross.magnitude * scale * scale > 0.1f) // smaller ones cannot be far off
                    {
                        Vector2 la = lit.At(light[t], a, from * 3), lb = lit.At(light[t + 1], b, from * 3), lc = lit.At(light[t + 2], c, from * 3);
                        foreach (var (u, v, w) in new[] { (0.34f, 0.33f, 0.33f), (0.6f, 0.2f, 0.2f), (0.2f, 0.6f, 0.2f), (0.2f, 0.2f, 0.6f), (0.45f, 0.45f, 0.1f), (0.1f, 0.45f, 0.45f), (0.45f, 0.1f, 0.45f) })
                        {
                            Vector3 p = a * u + b * v + c * w;
                            stray |= lit.Off(la * u + lb * v + lc * w, p, find.Under(p, cross.normalized, error) * 3) > Far / scale;
                        }
                    }
                    if (stray)
                        set.Add(parts[light[t]]);
                }
                return set;
            }

            var more = new More(s);
            int[] part = Sheets(spots.Length, bare);
            var span = new Dictionary<int, Bounds>();
            foreach (int i in bare)
            {
                Bounds b = span.TryGetValue(part[i], out Bounds old) ? old : new Bounds(spots[i], Vector3.zero);
                b.Encapsulate(spots[i]);
                span[part[i]] = b;
            }
            int before = s.tri.Length;
            for (int level = 1; level < BranchVisibility.Errors.Length; level++)
            {
                float error = BranchVisibility.Errors[level] / scale;
                int[] light = Run(bare, spots, dim, error);
                // The simplifier only estimates its error. Where the old surface shows a gap, that part gets a finer try, and stays whole if the gap remains.
                HashSet<int> gone = Gone(bare, light, spots, part, span, error, scale);
                gone.UnionWith(Strays(light, spots, part, error));
                List<int> kept = new List<int>();
                if (gone.Count > 0)
                {
                    int[] fine = Pick(Run(bare, spots, dim, error * 0.4f), part, gone, true).ToArray();
                    HashSet<int> whole = Gone(bare, fine, spots, part, span, error, scale);
                    whole.UnionWith(Strays(fine, spots, part, error));
                    whole.IntersectWith(gone);
                    light = Pick(light, part, gone, false).Concat(Pick(fine, part, whole, false)).ToArray();
                    for (int t = 0; t < bare.Length; t += 3)
                        if (whole.Contains(part[bare[t]]))
                            kept.AddRange(new[] { s.tri[t], s.tri[t + 1], s.tri[t + 2] });
                }
                if (light.Length + kept.Count > before * 0.85f)
                {
                    levels.Add(null);
                    continue;
                }
                before = light.Length + kept.Count;
                var made = new int[light.Length];
                for (int t = 0; t < light.Length; t += 3)
                {
                    Vector3 a = spots[light[t]], b = spots[light[t + 1]], c = spots[light[t + 2]];
                    Vector3 up = Vector3.Cross(b - a, c - a).normalized;
                    int from = find.Under((a + b + c) / 3f, up, error);
                    int home = sheet[s.tri[from * 3]];
                    for (int k = 0; k < 3; k++)
                    {
                        int p = light[t + k];
                        // On a thin roof a corner of the top may land on one of the underside, which has the wrong light and shade.
                        if ((!corner.TryGetValue((p, home), out int v) || Vector3.Dot(more.Normal(v), up) < 0.3f) && !own.TryGetValue((p, from), out v))
                            own[(p, from)] = v = more.Add(spots[p], from * 3, lit.At(p, spots[p], from * 3));
                        made[t + k] = v;
                    }
                }
                kept.AddRange(made);
                levels.Add(kept.ToArray());
            }
            more.Finish();
            while (levels.Count > 0 && levels[levels.Count - 1] == null)
                levels.RemoveAt(levels.Count - 1);
            return levels;
        }

        /// <summary>
        /// Corners that meet in one place share a point, whatever their texture. The front and the back of a flat sheet stay apart:
        /// joined, they look like a box without thickness, and leaves, panes and roofs go missing.
        /// </summary>
        private static int[] Joined(Shape s, out Vector3[] spots)
        {
            var known = new Dictionary<Vector3, int>();
            var place = new int[s.tri.Length];
            for (int i = 0; i < place.Length; i++)
                if (!known.TryGetValue(s.at[s.tri[i]], out place[i]))
                    known[s.at[s.tri[i]]] = place[i] = known.Count;
            Vector3 Normal(int t) => Vector3.Cross(s.at[s.tri[t + 1]] - s.at[s.tri[t]], s.at[s.tri[t + 2]] - s.at[s.tri[t]]).normalized;
            var edges = new Dictionary<(int, int), List<int>>(); // first corner of every edge that runs this way
            var pairs = new List<int>();
            int Next(int i) => i % 3 == 2 ? i - 2 : i + 1;
            for (int i = 0; i < place.Length; i++)
            {
                var way = (place[i], place[Next(i)]);
                if (!edges.TryGetValue(way, out List<int> list))
                    edges[way] = list = new List<int>();
                list.Add(i);
            }
            for (int i = 0; i < place.Length; i++)
                if (edges.TryGetValue((place[Next(i)], place[i]), out List<int> others))
                    foreach (int j in others)
                        if (i < j && Vector3.Dot(Normal(i - i % 3), Normal(j - j % 3)) > -0.9f)
                            pairs.AddRange(new[] { i, Next(j), i, Next(i), j, j });
            int[] top = Sheets(place.Length, pairs);
            var number = new Dictionary<int, int>();
            var at = new List<Vector3>();
            for (int i = 0; i < place.Length; i++)
            {
                if (!number.TryGetValue(top[i], out place[i]))
                {
                    number[top[i]] = place[i] = at.Count;
                    at.Add(s.at[s.tri[i]]);
                }
            }
            spots = at.ToArray();
            return place;
        }

        /// <summary>
        /// Parts with a gap, where the old surface has no new surface near it: a long part that lost two fifths of itself, or any parts that
        /// together leave a patch large enough to be seen. Many small blocks are a wall, so each alone does not count.
        /// </summary>
        private static HashSet<int> Gone(int[] bare, int[] light, Vector3[] at, int[] part, Dictionary<int, Bounds> span, float error, float scale)
        {
            var near = new Finder(at, light, error * 2f, Box / scale);
            var random = new System.Random(1);
            var size = new Dictionary<int, float>();
            var lost = new Dictionary<int, float>();
            var patch = new Dictionary<Vector3Int, (float area, HashSet<int> parts)>();
            float spot = Mathf.Max(error * error * 4f, 4e-4f / (scale * scale)), owed = 0f;
            for (int t = 0; t < bare.Length; t += 3)
            {
                Vector3 a = at[bare[t]], b = at[bare[t + 1]], c = at[bare[t + 2]], cross = Vector3.Cross(b - a, c - a);
                float area = cross.magnitude * 0.5f;
                int home = part[bare[t]];
                size[home] = (size.TryGetValue(home, out float sum) ? sum : 0f) + area;
                // A small face still gets its chance, and a huge one is sampled a thousand times at most.
                float each = Mathf.Max(spot, area / 1000f);
                // Paving lies 8 mm over the ground: a part this thin may move by half its thickness, or it sinks into what is under it.
                Vector3 wide = span[home].size;
                float thin = Mathf.Min(wide.x, Mathf.Min(wide.y, wide.z));
                float reach = thin * scale < 0.03f && area * scale * scale > 0.02f ? Mathf.Min(error * 2f, Mathf.Max(thin * 0.5f, 0.002f / scale)) : error * 2f;
                for (owed += area; owed >= each; owed -= each)
                {
                    float u = Mathf.Sqrt((float)random.NextDouble()), v = (float)random.NextDouble();
                    Vector3 p = a * (1f - u) + b * (u * (1f - v)) + c * (u * v);
                    if (near.Has(p, cross.normalized, reach))
                        continue;
                    lost[home] = (lost.TryGetValue(home, out float l) ? l : 0f) + each;
                    Vector3Int block = Vector3Int.FloorToInt(p / (8f * error));
                    if (!patch.TryGetValue(block, out var q))
                        q.parts = new HashSet<int>();
                    q.parts.Add(home);
                    patch[block] = (q.area + each, q.parts);
                }
            }
            var gone = new HashSet<int>(lost.Where(p => span[p.Key].size.magnitude > 4f * error && p.Value > size[p.Key] * 0.4f).Select(p => p.Key));
            foreach (var q in patch.Values)
                if (q.area > error * error * 24f)
                    gone.UnionWith(q.parts);
            return gone;
        }

        private static IEnumerable<int> Pick(int[] tri, int[] part, HashSet<int> set, bool within) => tri.Where((_, i) => set.Contains(part[tri[i - i % 3]]) == within);

        /// <summary>
        /// The painted shade of every joined point, once for each way its faces look: a wall is dark where it meets a pale ceiling, and one mean of
        /// both would hide that from the simplifier. A way with no face there takes the mean of the whole point.
        /// </summary>
        private static float[] Shades(Shape s, int[] bare, int points)
        {
            var sum = new Vector3[points * 3];
            var count = new int[points * 3];
            for (int i = 0; i < bare.Length && s.shade.Length > 0; i++)
            {
                int t = i - i % 3;
                Vector3 n = Vector3.Cross(s.at[s.tri[t + 1]] - s.at[s.tri[t]], s.at[s.tri[t + 2]] - s.at[s.tri[t]]);
                float x = Mathf.Abs(n.x), y = Mathf.Abs(n.y), z = Mathf.Abs(n.z);
                int way = bare[i] * 3 + (x >= y && x >= z ? 0 : y >= z ? 1 : 2);
                Color c = s.shade[s.tri[i]];
                sum[way] += new Vector3(c.r, c.g, c.b);
                count[way]++;
            }
            var all = new float[points * Channels];
            for (int i = 0; i < points; i++)
            {
                Vector3 mean = (sum[i * 3] + sum[i * 3 + 1] + sum[i * 3 + 2]) / Mathf.Max(count[i * 3] + count[i * 3 + 1] + count[i * 3 + 2], 1);
                for (int k = 0; k < 3; k++)
                {
                    Vector3 c = count[i * 3 + k] > 0 ? sum[i * 3 + k] / count[i * 3 + k] : mean;
                    (all[i * Channels + k * 3], all[i * Channels + k * 3 + 1], all[i * Channels + k * 3 + 2]) = (c.x, c.y, c.z);
                }
            }
            return all;
        }

        private static int[] Run(int[] tri, Vector3[] at, float[] shade, float error)
        {
            if (_simplify == null)
            {
                IntPtr library = dlopen(Path.GetFullPath(Library), 2);
                if (library == IntPtr.Zero)
                    throw new DllNotFoundException(Library + " runs on Linux only. The map is imported on GitHub.");
                _simplify = Marshal.GetDelegateForFunctionPointer<Simplify>(dlsym(library, "meshopt_simplifyWithAttributes"));
            }
            // The library shrinks the shape to a size of 1 and weighs shade against that, so shade that is off by Dim counts as much as the whole error.
            var box = new Bounds(at[0], Vector3.zero);
            foreach (Vector3 p in at)
                box.Encapsulate(p);
            float weight = error / (Dim * Mathf.Sqrt(3f) * Mathf.Max(box.size.x, box.size.y, box.size.z));
            var to = new int[tri.Length];
            int n = (int)_simplify(to, tri, (UIntPtr)tri.Length, at, (UIntPtr)at.Length, (UIntPtr)12, shade, (UIntPtr)(Channels * 4), Enumerable.Repeat(weight, Channels).ToArray(), (UIntPtr)Channels, IntPtr.Zero, UIntPtr.Zero, error, Absolute | Prune, IntPtr.Zero);
            Array.Resize(ref to, n);
            return to;
        }

        /// <summary>Triangles that share points form one sheet: texture and light run over it without a break.</summary>
        private static int[] Sheets(int points, IReadOnlyList<int> tri)
        {
            var up = new int[points];
            for (int i = 0; i < points; i++)
                up[i] = i;
            int Top(int i)
            {
                while (up[i] != i)
                    i = up[i] = up[up[i]];
                return i;
            }
            for (int t = 0; t < tri.Count; t += 3)
            {
                up[Top(tri[t + 1])] = Top(tri[t]);
                up[Top(tri[t + 2])] = Top(tri[t]);
            }
            for (int i = 0; i < points; i++)
                up[i] = Top(i);
            return up;
        }

        /// <summary>How much of the second and the third corner of an old triangle makes up a place in its plane.</summary>
        private static (float v, float w) Share(Shape s, int t, Vector3 p)
        {
            Vector3 a = s.at[s.tri[t]], ab = s.at[s.tri[t + 1]] - a, ac = s.at[s.tri[t + 2]] - a, ap = p - a;
            float bb = Vector3.Dot(ab, ab), bc = Vector3.Dot(ab, ac), cc = Vector3.Dot(ac, ac), pb = Vector3.Dot(ap, ab), pc = Vector3.Dot(ap, ac);
            float area = bb * cc - bc * bc;
            return area > 0f ? ((cc * pb - bc * pc) / area, (bb * pc - bc * pb) / area) : (0f, 0f);
        }

        /// <summary>Where a place lies on the light map. Stones that touch often share one piece of it, though each has its own texture.</summary>
        private sealed class Lit
        {
            private readonly Shape _s;
            private readonly int[] _piece;
            private readonly Dictionary<(int place, int piece), Vector2> _at = new Dictionary<(int, int), Vector2>();
            private readonly Dictionary<int, Rect> _edge = new Dictionary<int, Rect>();

            public Lit(Shape s, int[] bare)
            {
                _s = s;
                if (s.light.Length == 0)
                    return;
                var joined = new List<int>(s.tri);
                var first = new Dictionary<(Vector3, Vector2), int>();
                for (int i = 0; i < s.at.Length; i++)
                {
                    if (first.TryGetValue((s.at[i], s.light[i]), out int j))
                        joined.AddRange(new[] { i, j, j });
                    else
                        first[(s.at[i], s.light[i])] = i;
                }
                _piece = Sheets(s.at.Length, joined);
                for (int i = 0; i < bare.Length; i++)
                {
                    int v = s.tri[i], piece = _piece[v];
                    Vector2 l = s.light[v];
                    _at[(bare[i], piece)] = l;
                    _edge[piece] = _edge.TryGetValue(piece, out Rect r)
                        ? Rect.MinMaxRect(Mathf.Min(r.xMin, l.x), Mathf.Min(r.yMin, l.y), Mathf.Max(r.xMax, l.x), Mathf.Max(r.yMax, l.y))
                        : new Rect(l, Vector2.zero);
                }
            }

            private Vector2 Beyond(Vector3 p, int t)
            {
                (float v, float w) = Share(_s, t, p);
                Vector2 a = _s.light[_s.tri[t]];
                return a + (_s.light[_s.tri[t + 1]] - a) * v + (_s.light[_s.tri[t + 2]] - a) * w;
            }

            public bool Strays(int place, Vector3 p, int t, float margin)
            {
                int piece = _piece[_s.tri[t]];
                if (_at.ContainsKey((place, piece)))
                    return false;
                Vector2 l = Beyond(p, t);
                Rect r = _edge[piece];
                float wide = (_s.light[_s.tri[t + 1]] - _s.light[_s.tri[t]]).magnitude / Mathf.Max((_s.at[_s.tri[t + 1]] - _s.at[_s.tri[t]]).magnitude, 1e-9f) * margin;
                return l.x < r.xMin - wide || l.y < r.yMin - wide || l.x > r.xMax + wide || l.y > r.yMax + wide;
            }

            /// <summary>How far away the place is from which a surface would take its light.</summary>
            public float Off(Vector2 light, Vector3 p, int t)
            {
                float wide = (_s.light[_s.tri[t + 1]] - _s.light[_s.tri[t]]).magnitude / Mathf.Max((_s.at[_s.tri[t + 1]] - _s.at[_s.tri[t]]).magnitude, 1e-9f);
                return (light - Beyond(p, t)).magnitude / Mathf.Max(wide, 1e-9f);
            }

            public Vector2 At(int place, Vector3 p, int t)
            {
                if (_s.light.Length == 0)
                    return default;
                int piece = _piece[_s.tri[t]];
                if (_at.TryGetValue((place, piece), out Vector2 l))
                    return l;
                l = Beyond(p, t);
                Rect r = _edge[piece];
                return new Vector2(Mathf.Clamp(l.x, r.xMin, r.xMax), Mathf.Clamp(l.y, r.yMin, r.yMax));
            }
        }

        /// <summary>New points, each worked out from the old triangle that its surface lies on.</summary>
        private sealed class More
        {
            private readonly Shape _s;
            private readonly List<Vector3> _at, _normal;
            private readonly List<Vector4> _tangent;
            private readonly List<Vector2> _uv, _light;
            private readonly List<Color> _shade;

            public More(Shape s)
            {
                _s = s;
                _at = new List<Vector3>(s.at);
                _normal = new List<Vector3>(s.normal);
                _tangent = new List<Vector4>(s.tangent);
                _uv = new List<Vector2>(s.uv);
                _light = new List<Vector2>(s.light);
                _shade = new List<Color>(s.shade);
            }

            public Vector3 Normal(int i) => _normal[i];

            public int Add(Vector3 p, int t, Vector2 light)
            {
                int a = _s.tri[t], b = _s.tri[t + 1], c = _s.tri[t + 2];
                (float v, float w) = Share(_s, t, p);
                // Texture runs on past the old edge. Shade and direction stay as they were at the edge.
                float v1 = Mathf.Clamp01(v), w1 = Mathf.Clamp(w, 0f, 1f - v1);
                _at.Add(p);
                _normal.Add((_s.normal[a] * (1f - v1 - w1) + _s.normal[b] * v1 + _s.normal[c] * w1).normalized);
                if (_s.tangent.Length > 0)
                    _tangent.Add(_s.tangent[a]);
                if (_s.uv.Length > 0)
                    _uv.Add(_s.uv[a] + (_s.uv[b] - _s.uv[a]) * v + (_s.uv[c] - _s.uv[a]) * w);
                if (_s.light.Length > 0)
                    _light.Add(light);
                if (_s.shade.Length > 0)
                    _shade.Add(_s.shade[a] * (1f - v1 - w1) + _s.shade[b] * v1 + _s.shade[c] * w1);
                return _at.Count - 1;
            }

            public void Finish()
            {
                if (_at.Count == _s.at.Length)
                    return;
                _s.at = _at.ToArray();
                _s.normal = _normal.ToArray();
                _s.tangent = _tangent.ToArray();
                _s.uv = _uv.ToArray();
                _s.light = _light.ToArray();
                _s.shade = _shade.ToArray();
            }
        }

        /// <summary>The old triangles sorted into boxes of space, to find the one that a new surface lies on.</summary>
        private sealed class Finder
        {
            private readonly Vector3[] _at;
            private readonly int[] _tri;
            private readonly Vector3[] _normal;
            private readonly float[] _size;
            private readonly float _side;
            private readonly Dictionary<(int, int, int), List<int>> _cells = new Dictionary<(int, int, int), List<int>>();

            public Finder(Vector3[] at, int[] tri, float reach, float side)
            {
                _at = at;
                _tri = tri;
                _side = side;
                _normal = new Vector3[tri.Length / 3];
                _size = new float[tri.Length / 3];
                for (int i = 0; i < _normal.Length; i++)
                {
                    Vector3 a = at[tri[i * 3]], b = at[tri[i * 3 + 1]], c = at[tri[i * 3 + 2]];
                    Vector3 cross = Vector3.Cross(b - a, c - a);
                    _size[i] = cross.magnitude;
                    _normal[i] = _size[i] > 0f ? cross / _size[i] : Vector3.zero;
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

            public bool Has(Vector3 p, Vector3 normal, float reach)
            {
                if (_cells.TryGetValue(Key(p), out List<int> list))
                    foreach (int i in list)
                        if (Vector3.Dot(_normal[i], normal) > 0.3f && Away(p, i) <= reach)
                            return true;
                return false;
            }

            /// <summary>The largest of the triangles nearest to p that face its way: a wall, not the narrow bevel beside it.</summary>
            public int Under(Vector3 p, Vector3 normal, float error)
            {
                int best = 0;
                if (!_cells.TryGetValue(Key(p), out List<int> list))
                    return best;
                foreach (float turn in new[] { 0.7f, 0f, -2f })
                {
                    float near = float.MaxValue, most = -1f;
                    foreach (int i in list)
                        if (Vector3.Dot(_normal[i], normal) > turn)
                            near = Mathf.Min(near, Away(p, i));
                    if (near == float.MaxValue)
                        continue;
                    foreach (int i in list)
                        if (_size[i] > most && Vector3.Dot(_normal[i], normal) > turn && Away(p, i) <= near + error * 0.25f)
                            (best, most) = (i, _size[i]);
                    return best;
                }
                return best;
            }

            private float Away(Vector3 p, int i) => (Closest(p, _at[_tri[i * 3]], _at[_tri[i * 3 + 1]], _at[_tri[i * 3 + 2]]) - p).magnitude;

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
