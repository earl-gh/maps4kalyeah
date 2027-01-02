using UnityEngine;

namespace Kalyeah
{
    /// <summary>
    /// Mixes recorded clips into one pose: Begin, Add for every clip, End. Hips and legs, and the body above them, have their own shares,
    /// so a hero can run one way and aim another. Turns are mixed in hero space: the aim does not swing with the hips.
    /// </summary>
    public sealed class HeroPose
    {
        public readonly HeroData data;
        readonly float[] m_Turn;   // 4 per bone
        readonly float[] m_Place;  // 3 per bone that has its own place
        float m_Low, m_Up;
        public readonly Quaternion[] turn;
        public readonly Vector3[] place;
        readonly float[] m_LookUp, m_LookDown; // turn from looking ahead to looking 40 degrees up or down
        const float K = 1f / 32767f;

        public HeroPose(HeroData d)
        {
            data = d;
            m_Turn = new float[d.bones * 4];
            m_Place = new float[(d.free + 1) * 3];
            turn = new Quaternion[d.bones];
            place = new Vector3[d.bones];
            m_LookUp = Difference(d.clips["look_up"], d.clips["idle"]);
            m_LookDown = Difference(d.clips["look_dn"], d.clips["idle"]);
        }

        float[] Difference(HeroData.Clip a, HeroData.Clip b)
        {
            var o = new float[data.bones * 4];
            for (int i = 0; i < data.bones; i++)
            {
                Quaternion r = Read(b, i), q = Read(a, i) * new Quaternion(-r.x, -r.y, -r.z, r.w);
                float s = q.w < 0f ? -1f : 1f;
                o[i * 4] = q.x * s; o[i * 4 + 1] = q.y * s; o[i * 4 + 2] = q.z * s; o[i * 4 + 3] = q.w * s;
            }
            return o;
        }

        static Quaternion Read(HeroData.Clip c, int bone) =>
            new Quaternion(c.turns[bone * 4] * K, c.turns[bone * 4 + 1] * K, c.turns[bone * 4 + 2] * K, c.turns[bone * 4 + 3] * K);

        public void Begin()
        {
            System.Array.Clear(m_Turn, 0, m_Turn.Length);
            System.Array.Clear(m_Place, 0, m_Place.Length);
            m_Low = m_Up = 0f;
        }

        /// <summary>Seconds into the clip; loops go round, others stay on their last picture.</summary>
        public void Add(HeroData.Clip c, float time, float low, float up)
        {
            if (low <= 0.001f && up <= 0.001f)
                return;
            float f = time * c.fps;
            if (c.loop) { f %= c.frames; if (f < 0f) f += c.frames; }
            else f = Mathf.Clamp(f, 0f, c.frames - 1);
            int a = (int)f;
            if (a >= c.frames) a = c.frames - 1;
            int b = a + 1 < c.frames ? a + 1 : c.loop ? 0 : a;
            float u = f - a;
            int n = data.bones, body = n - data.free;
            short[] t = c.turns;
            int ia = a * n * 4, ib = b * n * 4;
            float[] sum = m_Turn;
            bool[] upper = data.upper;
            for (int i = 0; i < n; i++, ia += 4, ib += 4)
            {
                float w = upper[i] ? up : low;
                if (w <= 0.001f)
                    continue;
                float ax = t[ia], ay = t[ia + 1], az = t[ia + 2], aw = t[ia + 3], bx = t[ib], by = t[ib + 1], bz = t[ib + 2], bw = t[ib + 3];
                float v = ax * bx + ay * by + az * bz + aw * bw < 0f ? -u : u, o = 1f - u;
                float x = ax * o + bx * v, y = ay * o + by * v, z = az * o + bz * v, q = aw * o + bw * v;
                int k = i * 4;
                float s = sum[k] * x + sum[k + 1] * y + sum[k + 2] * z + sum[k + 3] * q < 0f ? -w * K : w * K;
                sum[k] += x * s; sum[k + 1] += y * s; sum[k + 2] += z * s; sum[k + 3] += q * s;
            }
            short[] p = c.places;
            int pa = a * (data.free + 1) * 3, pb = b * (data.free + 1) * 3;
            for (int i = 0; i <= data.free; i++, pa += 3, pb += 3)
            {
                float w = (i == 0 ? low : upper[body + i - 1] ? up : low) * c.placeScale;
                m_Place[i * 3] += (p[pa] * (1f - u) + p[pb] * u) * w;
                m_Place[i * 3 + 1] += (p[pa + 1] * (1f - u) + p[pb + 1] * u) * w;
                m_Place[i * 3 + 2] += (p[pa + 2] * (1f - u) + p[pb + 2] * u) * w;
            }
            m_Low += low;
            m_Up += up;
        }

        /// <summary>pitch: -1 looks 40 degrees down, 1 looks 40 degrees up, for the part above the hips.</summary>
        public void End(float pitch = 0f)
        {
            HeroData d = data;
            int body = d.Body;
            float[] look = pitch > 0f ? m_LookUp : m_LookDown;
            float lw = Mathf.Min(Mathf.Abs(pitch), 1.3f);
            for (int i = 0; i < d.bones; i++)
            {
                int k = i * 4;
                float x = m_Turn[k], y = m_Turn[k + 1], z = m_Turn[k + 2], w = m_Turn[k + 3];
                float l = 1f / Mathf.Max(1e-9f, Mathf.Sqrt(x * x + y * y + z * z + w * w));
                var q = new Quaternion(x * l, y * l, z * l, w * l);
                if (i < body && lw > 0.01f && d.upper[i])
                {
                    float gx = look[k] * lw, gy = look[k + 1] * lw, gz = look[k + 2] * lw, gw = 1f + (look[k + 3] - 1f) * lw;
                    float g = 1f / Mathf.Sqrt(gx * gx + gy * gy + gz * gz + gw * gw);
                    q = new Quaternion(gx * g, gy * g, gz * g, gw * g) * q;
                }
                int p = d.parent[i];
                if (i == 0)
                {
                    float s = 1f / Mathf.Max(m_Low, 1e-4f);
                    place[0] = new Vector3(m_Place[0] * s, m_Place[1] * s, m_Place[2] * s);
                    turn[0] = q;
                }
                else if (i < body)
                {
                    turn[i] = q;
                    place[i] = place[p] + turn[p] * (d.rest[i] - d.rest[p]);
                }
                else
                {
                    int f = (i - body + 1) * 3;
                    float s = 1f / Mathf.Max(d.upper[i] ? m_Up : m_Low, 1e-4f);
                    turn[i] = turn[p] * q;
                    place[i] = place[p] + turn[p] * new Vector3(m_Place[f] * s, m_Place[f + 1] * s, m_Place[f + 2] * s);
                }
            }
        }

        /// <summary>A place fixed to a bone in the rest picture, now, in hero space.</summary>
        public Vector3 At(int bone, Vector3 fromBone) => place[bone] + turn[bone] * fromBone;

        /// <summary>Three rows of four numbers for every bone, as the shader reads them.</summary>
        public void Write(float[] to, int at)
        {
            for (int i = 0; i < data.bones; i++, at += 12)
            {
                Quaternion q = turn[i];
                Vector3 r = data.rest[i], p = place[i];
                float x2 = q.x + q.x, y2 = q.y + q.y, z2 = q.z + q.z;
                float xx = q.x * x2, yy = q.y * y2, zz = q.z * z2, xy = q.x * y2, xz = q.x * z2, yz = q.y * z2, wx = q.w * x2, wy = q.w * y2, wz = q.w * z2;
                float a = 1f - yy - zz, b = xy - wz, c = xz + wy;
                to[at] = a; to[at + 1] = b; to[at + 2] = c; to[at + 3] = p.x - (a * r.x + b * r.y + c * r.z);
                a = xy + wz; b = 1f - xx - zz; c = yz - wx;
                to[at + 4] = a; to[at + 5] = b; to[at + 6] = c; to[at + 7] = p.y - (a * r.x + b * r.y + c * r.z);
                a = xz - wy; b = yz + wx; c = 1f - xx - yy;
                to[at + 8] = a; to[at + 9] = b; to[at + 10] = c; to[at + 11] = p.z - (a * r.x + b * r.y + c * r.z);
            }
        }
    }
}
