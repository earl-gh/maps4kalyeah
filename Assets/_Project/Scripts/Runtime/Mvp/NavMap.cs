using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Kalyeah.Mvp
{
    /// <summary>Places to stand about a metre apart, steps between them and who sees whom. Written by SourceArt/BRANCH_V10/export_nav.py.</summary>
    public sealed class NavMap
    {
        public sealed class Way { public int Like; public int[] Stops; }
        public sealed class Site { public int[] Plants, Gates; public Way[] Ways; public Vector2[] Poly; }

        public readonly int Count;
        public readonly Vector3[] At;
        public readonly string[] Names;
        public readonly int[][] Holds = new int[3][]; // site A, site B, middle
        public readonly Site[] Sites = new Site[2];
        public readonly Vector2[][] Spawns = new Vector2[2][]; // Breakers, Keepers
        public readonly Vector2[][] Barriers;
        /// <summary>Walking distance from the place of the last Flood.</summary>
        public readonly float[] Far;

        readonly byte[] m_Zone, m_See;
        readonly int m_Row;
        readonly int[] m_Start, m_Came;
        readonly ushort[] m_To;
        readonly float[] m_Long;
        readonly Dictionary<int, int>[] m_Cell = { new Dictionary<int, int>(), new Dictionary<int, int>() };
        readonly int[] m_Heap;
        readonly float[] m_Key;
        int m_Size;

        public NavMap(byte[] data)
        {
            var r = new BinaryReader(new MemoryStream(data));
            if (new string(r.ReadChars(4)) != "KNV1")
                throw new InvalidDataException("not a nav file");
            int n = Count = r.ReadInt32(), steps = r.ReadInt32();
            m_Row = r.ReadInt32();
            At = new Vector3[n];
            Far = new float[n];
            m_Came = new int[n];
            m_Start = new int[n + 1];
            m_To = new ushort[steps];
            m_Long = new float[steps];
            m_Heap = new int[steps + 1];
            m_Key = new float[steps + 1];
            for (int i = 0; i < n; i++)
            {
                At[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
            }
            m_Zone = r.ReadBytes(n);
            for (int i = 0; i <= n; i++) m_Start[i] = r.ReadInt32();
            for (int i = 0; i < steps; i++) m_To[i] = r.ReadUInt16();
            for (int i = 0; i < n; i++)
                for (int k = m_Start[i]; k < m_Start[i + 1]; k++)
                    m_Long[k] = Vector3.Distance(At[i], At[m_To[k]]);
            for (int i = 0; i < n; i++)
                if (Links(i) > 0) // a place without steps is inside a wall
                    m_Cell[At[i].y > 2f ? 1 : 0][Cell(At[i].x, At[i].z)] = i; // two levels at most: the street and the bridge over it
            m_See = r.ReadBytes(m_Row * n);
            Names = new string[r.ReadByte()];
            for (int i = 0; i < Names.Length; i++) Names[i] = r.ReadString();
            for (int i = 0; i < 3; i++) Holds[i] = Places(r);
            for (int i = 0; i < 2; i++)
            {
                var s = Sites[i] = new Site { Plants = Places(r), Gates = Places(r), Ways = new Way[r.ReadByte()] };
                for (int k = 0; k < s.Ways.Length; k++) s.Ways[k] = new Way { Like = r.ReadByte(), Stops = Places(r) };
                s.Poly = Points(r, r.ReadByte());
            }
            for (int i = 0; i < 2; i++) Spawns[i] = Points(r, KalyeahMatch.TeamSize);
            Barriers = new Vector2[r.ReadByte()][];
            for (int i = 0; i < Barriers.Length; i++) Barriers[i] = Points(r, 2);
        }

        static int[] Places(BinaryReader r)
        {
            var a = new int[r.ReadByte()];
            for (int i = 0; i < a.Length; i++) a[i] = r.ReadUInt16();
            return a;
        }

        static Vector2[] Points(BinaryReader r, int n)
        {
            var a = new Vector2[n];
            for (int i = 0; i < n; i++) a[i] = new Vector2(r.ReadSingle(), r.ReadSingle());
            return a;
        }

        static int Cell(float x, float z) => Mathf.RoundToInt(x) * 256 + Mathf.RoundToInt(z);

        public bool Sees(int a, int b) => (m_See[a * m_Row + (b >> 3)] >> (b & 7) & 1) != 0;
        public string ZoneName(Vector3 p) { int i = Nearest(p); return i < 0 ? "" : Names[m_Zone[i]]; }

        /// <summary>The place nearest to a point, or -1 when there is none within about two metres.</summary>
        public int Nearest(Vector3 p)
        {
            int best = -1;
            float least = 6f;
            for (int level = 0; level < 2; level++)
                for (int dx = -2; dx <= 2; dx++)
                    for (int dz = -2; dz <= 2; dz++)
                        if (m_Cell[level].TryGetValue(Cell(p.x + dx, p.z + dz), out int i))
                        {
                            float d = (At[i] - p).sqrMagnitude;
                            if (d < least) { least = d; best = i; }
                        }
            return best;
        }

        /// <summary>True when a straight walk from a to b stays on ground that can be walked.</summary>
        public bool Straight(Vector3 a, Vector3 b)
        {
            float d = Vector3.Distance(a, b);
            int last = Nearest(a);
            for (float s = 0.5f; s < d; s += 0.5f)
            {
                Vector3 p = Vector3.Lerp(a, b, s / d);
                int i = Nearest(p);
                if (i < 0 || Mathf.Abs(At[i].y - p.y) > 0.7f || (At[i].x - p.x) * (At[i].x - p.x) + (At[i].z - p.z) * (At[i].z - p.z) > 0.56f)
                    return false;
                if (i != last && last >= 0 && !Linked(last, i))
                    return false; // a thin wall stands between the two
                last = i;
            }
            return true;
        }

        public static bool Inside(Vector2[] poly, Vector3 p)
        {
            bool r = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
                if (poly[i].y > p.z != poly[j].y > p.z && p.x < (poly[j].x - poly[i].x) * (p.z - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)
                    r = !r;
            return r;
        }

        /// <summary>The bridge a point belongs to, where the Splitter can be planted: 0, 1, or -1.</summary>
        public int SiteAt(Vector3 p) => p.y > 1.5f || p.y < -0.6f ? -1 : Inside(Sites[0].Poly, p) ? 0 : Inside(Sites[1].Poly, p) ? 1 : -1;

        /// <summary>Fills Far with the walking distance from a place. Stops early when a goal is given and reached.</summary>
        public void Flood(int from, int goal = -1)
        {
            for (int i = 0; i < Count; i++) Far[i] = float.PositiveInfinity;
            Far[from] = 0;
            m_Came[from] = -1;
            m_Size = 0;
            Push(from, 0);
            while (m_Size > 0)
            {
                int a = m_Heap[1];
                float key = m_Key[1];
                Pop();
                if (a == goal) return;
                float rest = goal < 0 ? 0 : Vector3.Distance(At[a], At[goal]);
                if (key > Far[a] + rest + 1e-3f) continue;
                for (int k = m_Start[a]; k < m_Start[a + 1]; k++)
                {
                    int b = m_To[k];
                    float d = Far[a] + m_Long[k];
                    if (d >= Far[b] - 1e-4f) continue;
                    Far[b] = d;
                    m_Came[b] = a;
                    Push(b, goal < 0 ? d : d + Vector3.Distance(At[b], At[goal]));
                }
            }
        }

        /// <summary>The places from one to another, without the first. Empty when there is no way.</summary>
        public void Path(int from, int to, List<int> path)
        {
            Flood(from, to);
            int first = path.Count;
            if (float.IsInfinity(Far[to])) return;
            for (int i = to; i != from; i = m_Came[i]) path.Add(i);
            path.Reverse(first, path.Count - first);
        }

        public int Links(int a) => m_Start[a + 1] - m_Start[a];
        bool Linked(int a, int b)
        {
            for (int k = m_Start[a]; k < m_Start[a + 1]; k++)
                if (m_To[k] == b) return true;
            return false;
        }

        public int Link(int a, int k) => m_To[m_Start[a] + k];

        void Push(int v, float key)
        {
            int i = ++m_Size;
            for (; i > 1 && m_Key[i >> 1] > key; i >>= 1) { m_Heap[i] = m_Heap[i >> 1]; m_Key[i] = m_Key[i >> 1]; }
            m_Heap[i] = v;
            m_Key[i] = key;
        }

        void Pop()
        {
            int v = m_Heap[m_Size];
            float key = m_Key[m_Size--];
            int i = 1;
            for (int c; (c = i * 2) <= m_Size; i = c)
            {
                if (c < m_Size && m_Key[c + 1] < m_Key[c]) c++;
                if (m_Key[c] >= key) break;
                m_Heap[i] = m_Heap[c];
                m_Key[i] = m_Key[c];
            }
            m_Heap[i] = v;
            m_Key[i] = key;
        }
    }
}
