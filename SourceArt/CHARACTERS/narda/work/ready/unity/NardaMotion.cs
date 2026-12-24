using System;

namespace Kalyeah.Characters.Narda
{
    /// <summary>
    /// The live parts of Narda: skirt, belt pouch, hair, arm clearance and the volume of knees and elbows.
    /// Plain math with no engine calls and no memory use after the start. Lengths are motion cm, z is up, the face looks along -y.
    /// Fill P and R for the body bones, set the ground, call Step, then read R for the cloth bones, Arm for the arms and Volume for the shapes.
    /// </summary>
    public sealed class NardaMotion
    {
        public struct V3
        {
            public float x, y, z;
            public V3(float a, float b, float c) { x = a; y = b; z = c; }
            public static V3 operator +(V3 a, V3 b) => new V3(a.x + b.x, a.y + b.y, a.z + b.z);
            public static V3 operator -(V3 a, V3 b) => new V3(a.x - b.x, a.y - b.y, a.z - b.z);
            public static V3 operator *(V3 a, float k) => new V3(a.x * k, a.y * k, a.z * k);
            public static float Dot(V3 a, V3 b) => a.x * b.x + a.y * b.y + a.z * b.z;
            public static V3 Cross(V3 a, V3 b) => new V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
            public float Len => MathF.Sqrt(x * x + y * y + z * z);
            public V3 Unit { get { float l = Len; return l > 0 ? this * (1 / l) : this; } }
        }

        /// <summary>A turn as a unit quaternion.</summary>
        public struct Q4
        {
            public float x, y, z, w;
            public Q4(float a, float b, float c, float d) { x = a; y = b; z = c; w = d; }
            public static readonly Q4 One = new Q4(0, 0, 0, 1);
            public static Q4 operator *(Q4 a, Q4 b) => new Q4(
                a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
                a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
                a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
                a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z);
            public static V3 operator *(Q4 q, V3 v)
            {
                var u = new V3(q.x, q.y, q.z);
                V3 t = V3.Cross(u, v) * 2;
                return v + t * q.w + V3.Cross(u, t);
            }
            public Q4 Inv => new Q4(-x, -y, -z, w);
            public static Q4 Turn(V3 axis, float degrees)
            {
                float h = degrees * Rad * .5f, s = MathF.Sin(h);
                axis = axis.Unit;
                return new Q4(axis.x * s, axis.y * s, axis.z * s, MathF.Cos(h));
            }
            /// <summary>The smallest turn that brings a to b.</summary>
            public static Q4 Swing(V3 a, V3 b)
            {
                a = a.Unit; b = b.Unit;
                V3 c = V3.Cross(a, b);
                float n = c.Len;
                return n < 1e-8f ? One : Turn(c, MathF.Atan2(n, V3.Dot(a, b)) / Rad);
            }
            public static Q4 Slerp(Q4 a, Q4 b, float t)
            {
                float d = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w, s = d < 0 ? -1 : 1;
                d = MathF.Min(MathF.Abs(d), 1);
                float ka = 1 - t, kb = t;
                if (d < .9995f)
                {
                    float g = MathF.Acos(d), k = 1 / MathF.Sin(g);
                    ka = MathF.Sin(ka * g) * k; kb = MathF.Sin(kb * g) * k;
                }
                kb *= s;
                var q = new Q4(a.x * ka + b.x * kb, a.y * ka + b.y * kb, a.z * ka + b.z * kb, a.w * ka + b.w * kb);
                float l = 1 / MathF.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
                return new Q4(q.x * l, q.y * l, q.z * l, q.w * l);
            }
            /// <summary>From three columns that stand square to each other.</summary>
            public static Q4 Frame(V3 a, V3 b, V3 c)
            {
                float t = a.x + b.y + c.z, s;
                if (t > 0) { s = MathF.Sqrt(t + 1) * 2; return new Q4((b.z - c.y) / s, (c.x - a.z) / s, (a.y - b.x) / s, s * .25f); }
                if (a.x > b.y && a.x > c.z) { s = MathF.Sqrt(1 + a.x - b.y - c.z) * 2; return new Q4(s * .25f, (b.x + a.y) / s, (c.x + a.z) / s, (b.z - c.y) / s); }
                if (b.y > c.z) { s = MathF.Sqrt(1 + b.y - a.x - c.z) * 2; return new Q4((b.x + a.y) / s, s * .25f, (c.y + b.z) / s, (c.x - a.z) / s); }
                s = MathF.Sqrt(1 + c.z - a.x - b.y) * 2; return new Q4((c.x + a.z) / s, (c.y + b.z) / s, s * .25f, (a.y - b.x) / s);
            }
        }

        /// <summary>How the arm of one side turns: first the forearm around the elbow, then the whole arm around the shoulder.</summary>
        public struct ArmTurn { public Q4 Elbow, Shoulder; public float Bend, Open; }

        const float Rad = MathF.PI / 180;
        const int Panels = 8, Levels = 4;

        /// <summary>World place and turn of every bone in NardaRigData.Names. The turn counts from the rest pose.</summary>
        public readonly V3[] P;
        public readonly Q4[] R;
        /// <summary>Left arm, right arm.</summary>
        public readonly ArmTurn[] Arm = new ArmTurn[2];
        /// <summary>Weight 0 to 1 of the shapes Fix_Knee_L, Fix_Knee_R, Fix_Elbow_L, Fix_Elbow_R.</summary>
        public readonly float[] Volume = new float[4];
        /// <summary>Ground under the hero as a plane: height at x 0, y 0 and the slope along x and y.</summary>
        public float GroundHeight, GroundSlopeX, GroundSlopeY;
        /// <summary>The least opening of the arms while moving, degrees. The baked clips already hold it, so it is 0 on top of them.</summary>
        public float ArmBase;

        // ---- rest data
        readonly int pelvis, spine1, spine5, neck1, neck2, head;
        readonly int[] arm = new int[6], leg = new int[6], body;
        readonly V3[] rest;
        readonly V3[,] line = new V3[Panels, Levels + 1];
        readonly float[,] length = new float[Panels, Levels], fold0 = new float[Panels, Levels];
        readonly V3[] out0 = new V3[Panels], ballAt, hairAt = new V3[9], touchAt;
        readonly float[] ballR;
        readonly bool[] ballFoot;
        readonly V3[,] mid0 = new V3[Panels, Levels];
        readonly Q4[,] off = new Q4[Panels, Levels];

        // ---- state
        bool started;
        readonly float[,] fold = new float[Panels, Levels], foldV = new float[Panels, Levels], side = new float[Panels, Levels], sideV = new float[Panels, Levels];
        V3 lastPelvis, vel, slow, hairSlow, hairVel;
        float lastYaw, yawRate, pouch;
        readonly V3[] hairO = new V3[6], hairV = new V3[6], hairLast = new V3[6], hairLag = new V3[6];
        readonly V3[] lastP, toP;
        readonly Q4[] lastR, toR;
        readonly float[,] armS = new float[2, 6];

        // ---- work
        readonly V3[,] pt = new V3[Panels, Levels + 1], mid = new V3[Panels, Levels];
        readonly V3[] dir = new V3[Panels], ball;
        readonly float[] need = new float[Panels], hang = new float[Panels], held = new float[Panels], add = new float[Panels], tent = new float[Panels], tent2 = new float[Panels];
        readonly V3[] tA = new V3[64], tB = new V3[64], tC = new V3[64], tN = new V3[64], tM = new V3[64], touch, touchE;
        readonly float[] tR = new float[64], touch0;
        float sign;

        public NardaMotion()
        {
            string[] names = NardaRigData.Names;
            int n = names.Length;
            P = new V3[n]; R = new Q4[n]; lastP = new V3[n]; lastR = new Q4[n]; toP = new V3[n]; toR = new Q4[n];
            for (int i = 0; i < n; i++) R[i] = Q4.One;
            rest = Points(NardaRigData.Rest);
            int Id(string b) => Array.IndexOf(names, b);
            pelvis = Id("pelvis"); spine1 = Id("spine_01"); spine5 = Id("spine_05"); neck1 = Id("neck_01"); neck2 = Id("neck_02"); head = Id("head");
            string[] a = { "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r" }, l = { "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r" };
            for (int i = 0; i < 6; i++) { arm[i] = Id(a[i]); leg[i] = Id(l[i]); }
            body = new int[NardaRigData.SkirtStart];
            for (int i = 0; i < body.Length; i++) body[i] = i;

            V3[] s = Points(NardaRigData.Skirt);
            for (int i = 0; i < Panels; i++)
            {
                for (int j = 0; j <= Levels; j++) line[i, j] = s[i * 5 + j];
                out0[i] = new V3(line[i, 4].x - line[i, 0].x, line[i, 4].y - line[i, 0].y, 0).Unit;
                for (int j = 0; j < Levels; j++)
                {
                    V3 d = line[i, j + 1] - line[i, j];
                    length[i, j] = d.Len;
                    fold0[i, j] = MathF.Atan2(V3.Dot(d, out0[i]), -d.z) / Rad;
                    mid0[i, j] = (line[i, j] + line[i, j + 1]) * .5f;
                }
            }
            Array.Copy(line, pt, line.Length);
            Frames(Q4.One);
            for (int i = 0; i < Panels; i++) for (int j = 0; j < Levels; j++) off[i, j] = R[NardaRigData.SkirtStart + i * Levels + j].Inv;

            int m = NardaRigData.BallBone.Length;
            ballAt = new V3[m]; ballR = new float[m]; ballFoot = new bool[m]; ball = new V3[m];
            for (int i = 0; i < m; i++)
            {
                int b = NardaRigData.BallBone[i];
                float[] q = NardaRigData.Ball;
                ballAt[i] = new V3(q[i * 4], q[i * 4 + 1], q[i * 4 + 2]) - rest[b];
                ballR[i] = q[i * 4 + 3];
                ballFoot[i] = names[b][0] == 'f' || names[b][0] == 'b';
            }
            hairAt = Points(NardaRigData.Hair);
            touchAt = Points(NardaRigData.Touch);
            touch = new V3[touchAt.Length]; touchE = new V3[touchAt.Length]; touch0 = new float[touchAt.Length];
        }

        static V3[] Points(float[] f)
        {
            var o = new V3[f.Length / 3];
            for (int i = 0; i < o.Length; i++) o[i] = new V3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2]);
            return o;
        }

        /// <summary>Forget all speed. Use it after a teleport or when the hero comes back into view.</summary>
        public void Reset() { started = false; }

        /// <summary>One picture. Slow pictures are cut in smaller steps so cloth and hair act the same at 30 and at 60 a second.</summary>
        public void Step(float dt)
        {
            dt = MathF.Max(MathF.Min(dt, .05f), .001f);
            if (!started) Begin();
            int n = Math.Clamp((int)MathF.Ceiling(dt * 60 - .25f), 1, 3);
            float h = dt / n;
            if (n > 1) foreach (int b in body) { toP[b] = P[b]; toR[b] = R[b]; }
            for (int k = 1; k <= n; k++)
            {
                if (n > 1)
                {
                    float t = (float)k / n;
                    foreach (int b in body) { P[b] = lastP[b] + (toP[b] - lastP[b]) * t; R[b] = k == n ? toR[b] : Q4.Slerp(lastR[b], toR[b], t); }
                }
                Cloth(h);
                Hair(h);
            }
            foreach (int b in body) { lastP[b] = P[b]; lastR[b] = R[b]; }
            Arms(dt, n);
            Volumes();
        }

        void Begin()
        {
            started = true;
            Array.Copy(fold0, fold, fold.Length);
            Array.Clear(foldV, 0, foldV.Length); Array.Clear(side, 0, side.Length); Array.Clear(sideV, 0, sideV.Length); Array.Clear(armS, 0, armS.Length);
            Array.Clear(hairO, 0, 6); Array.Clear(hairV, 0, 6); Array.Clear(hairLag, 0, 6);
            lastPelvis = P[pelvis]; vel = slow = hairVel = hairSlow = default;
            lastYaw = Yaw(R[pelvis]); yawRate = 0; pouch = 0; sign = 0;
            foreach (int b in body) { lastP[b] = P[b]; lastR[b] = R[b]; }
            hairFirst = true;
        }
        bool hairFirst;

        static float Yaw(Q4 q) { V3 x = q * new V3(1, 0, 0); return MathF.Atan2(x.y, x.x); }
        static float Clamp(float v, float a, float b) => v < a ? a : v > b ? b : v;
        static float Smooth(float t) { t = Clamp(t, 0, 1); return t * t * (3 - 2 * t); }
        static float Follow(float dt, float rate) => 1 - MathF.Exp(-dt * rate);

        // ---- skirt: 8 panels of 4 bones. A panel hangs down, legs and floor lift it as far as they need and no further, then it falls back with weight
        const float Floor = 5.5f, Gap = 3, Lead = 2, HardSide = .7f, Kick = .35f, FootGap = -4, FrontExtra = 20, Flare = .6f, Cone = .6f, Flat = .7f, Cap = 98, Tent = 12, FollowPelvis = .35f, Wind = .012f, Push = .0035f, Spring = 24, Damp = .9f, Fastest = 900, Sway = .010f, Look = .3f, Full = .5f, NearK = .8f;
        static readonly float[] kPel = { 1, .7f, .4f, .2f }, kWind = { .5f, .9f, 1.1f, 1.2f }, kFall = { .3f, .6f, 1, 1 }, kSpring = { 1.1f, 1, .9f, .85f }, share = { 1, 1, .3f, 1, 1, 1, .3f, 1 };

        void Cloth(float dt)
        {
            Q4 rp = R[pelvis];
            V3 pp = P[pelvis];
            float yaw = Yaw(rp), sy = MathF.Sin(yaw), cy = MathF.Cos(yaw), ground = Ground(pp.x, pp.y);
            for (int i = 0; i < ball.Length; i++) { int b = NardaRigData.BallBone[i]; ball[i] = P[b] + R[b] * ballAt[i]; }
            V3 v = (pp - lastPelvis) * (1 / dt);
            lastPelvis = pp;
            float k1 = Follow(dt, 18);
            vel += (v - vel) * k1;
            V3 push = (vel - slow) * 6;
            slow += (vel - slow) * Follow(dt, 6);
            float dy = yaw - lastYaw;
            dy -= 2 * MathF.PI * MathF.Round(dy / 2 / MathF.PI);
            lastYaw = yaw;
            yawRate += (dy / dt / Rad - yawRate) * k1;
            for (int i = 0; i < Panels; i++)
            {
                V3 o = out0[i];
                dir[i] = new V3(cy * o.x - sy * o.y, sy * o.x + cy * o.y, 0);
                pt[i, 0] = pp + rp * (line[i, 0] - rest[pelvis]);
            }
            // one bone level after the other, so that neighbours can hold each other up like a tent
            for (int j = 0; j < Levels; j++)
            {
                for (int i = 0; i < Panels; i++)
                {
                    V3 o = dir[i], p = pt[i, j], pd = rp * (line[i, j + 1] - line[i, j]);
                    float L = length[i, j], pa = MathF.Atan2(V3.Dot(pd, o), -pd.z) / Rad;
                    float h = fold0[i, j] * Flare + (pa - fold0[i, j]) * FollowPelvis * kPel[j] - (V3.Dot(vel, o) * Wind + V3.Dot(push, o) * Push) * kWind[j]
                        + Clamp(vel.z < 0 ? -vel.z * .05f : 0, 0, 22) * kFall[j] + MathF.Min(MathF.Abs(yawRate) * .03f, 14);
                    h = Clamp(h, j > 0 ? -14 : -4, 52);
                    float n = Lift(o, p, L, h, Top(o, j, sy, cy), Below(i, j), ground);
                    float floor = Ground(p.x + o.x * L * .7f, p.y + o.y * L * .7f) + Floor;
                    n = MathF.Max(n, MathF.Acos(Clamp((p.z - floor) / L, -.15f, 1)) / Rad);
                    need[i] = n; hang[i] = h; held[i] = MathF.Max(n, h); add[i] = 0;
                }
                for (int i = 0; i < Panels; i++)
                {
                    int k = (i + 1) % Panels;
                    V3 o = (dir[i] + dir[k]).Unit, p = (pt[i, j] + pt[k, j]) * .5f;
                    float d = Lift(o, p, (length[i, j] + length[k, j]) / 2, (hang[i] + hang[k]) / 2, Top(o, j, sy, cy), Below(i, j), ground) - (held[i] + held[k]) / 2;
                    if (d <= 0) continue;
                    // the lower of two neighbours rises first, both rise only when that is not enough
                    bool low = held[i] < held[k];
                    float all = d * 2, first = MathF.Min(all, MathF.Abs(held[i] - held[k])), rest2 = all - first, a = share[i] / (share[i] + share[k]);
                    add[i] = MathF.Max(add[i], (low ? first : 0) + rest2 * a); add[k] = MathF.Max(add[k], (low ? 0 : first) + rest2 * (1 - a));
                }
                for (int i = 0; i < Panels; i++) if (add[i] > 0) need[i] = MathF.Min(held[i] + add[i], Top(dir[i], j, sy, cy));
                for (int i = 0; i < Panels; i++) { int a = (i + 1) % Panels, b = (i + 7) % Panels; tent[i] = MathF.Max(need[i], (MathF.Max(need[a], hang[a]) + MathF.Max(need[b], hang[b])) / 2 - Tent); }
                for (int i = 0; i < Panels; i++) tent2[i] = MathF.Max(tent[i], (tent[(i + 1) % Panels] + tent[(i + 7) % Panels]) / 2 - Tent);
                for (int i = 0; i < Panels; i++)
                {
                    float A = fold[i, j], V = foldV[i, j], w = Spring * kSpring[j], h = dt / 2;
                    for (int q = 0; q < 2; q++) { V += (w * w * (MathF.Max(hang[i], tent2[i] + Lead) - A) - 2 * Damp * w * V) * h; V = Clamp(V, -Fastest, Fastest); A += V * h; }
                    if (A < need[i]) { float q = (need[i] - A) * (i == 2 || i == 6 ? HardSide : 1); V = MathF.Max(V, MathF.Min(q / dt * Kick, 400)); A += q; }
                    float top = Top(dir[i], j, sy, cy);
                    if (A > top) { A = top; V = MathF.Min(V, 0); }
                    fold[i, j] = A; foldV[i, j] = V;
                    V3 o = dir[i], wd = new V3(-o.y, o.x, 0);
                    float tg = Clamp(-(V3.Dot(vel, wd) * Sway) * (.5f + .25f * j) - yawRate * .02f * (.4f + .3f * j), -24, 24);
                    sideV[i, j] += (140 * (tg - side[i, j]) - 16 * sideV[i, j]) * dt;
                    side[i, j] += sideV[i, j] * dt;
                    float ca = MathF.Cos(A * Rad), sa = MathF.Sin(A * Rad), y = side[i, j] * Rad, c = MathF.Cos(y), s = MathF.Sin(y) * MathF.Max(ca, .2f);
                    pt[i, j + 1] = pt[i, j] + new V3(o.x * sa * c + wd.x * s, o.y * sa * c + wd.y * s, -ca * c).Unit * length[i, j];
                }
            }
            Frames(rp);
            for (int i = 0; i < Panels; i++) for (int j = 0; j < Levels; j++) R[NardaRigData.SkirtStart + i * Levels + j] *= off[i, j];
            // the pouch hangs on the belt and rides on the front right panels
            V3 po = (dir[7] + dir[0] * .6f).Unit;
            float g = MathF.Max(fold[7, 0], fold[0, 0] * .9f) - fold0[7, 0];
            pouch += (Clamp(g * .62f, -6, 52) - pouch) * Follow(dt, 22);
            R[NardaRigData.Pouch] = Q4.Turn(V3.Cross(new V3(0, 0, -1), po), pouch) * rp;
        }

        float Ground(float x, float y) => GroundHeight + GroundSlopeX * x + GroundSlopeY * y;
        static float Top(V3 o, int j, float sy, float cy) => Cap + (j < 3 ? FrontExtra * Smooth((o.x * sy - o.y * cy) * 1.4f) : 0);
        float Below(int i, int j) { float s = 0; for (; j < Levels; j++) s += length[i, j]; return s; }

        /// <summary>The angle a panel piece needs so that no leg passes through it, seen in the plane of the panel.</summary>
        float Lift(V3 o, V3 p, float L, float h, float cap, float rem, float ground)
        {
            float n = -40, lk = MathF.Max(rem / L - 1, .01f) + Look, steep = MathF.Sqrt(1 - Flat * Flat), reach = L * (1 + lk);
            // a ball further away than this can not touch the piece, whatever its size
            reach = reach * reach / (1 - NearK * NearK);
            for (int i = 0; i < ball.Length; i++)
            {
                V3 q = ball[i];
                float x = q.x - p.x, y = q.y - p.y, dz = p.z - q.z;
                float a = x * o.x + y * o.y;
                if (a * a + dz * dz > reach) continue;
                float b = MathF.Abs(-x * o.y + y * o.x);
                float r = ballR[i] + Gap - (ballFoot[i] ? FootGap * Smooth((q.z - 10 - ground) / 14) : 0);
                float e = b < Flat * r ? MathF.Sqrt(r * r - b * b) : r * steep - (b - Flat * r) * Cone, d = MathF.Sqrt(a * a + dz * dz);
                if (d == 0) d = .01f;
                if (e > d * NearK) e = d * NearK;
                float far = MathF.Sqrt(MathF.Max(d * d - e * MathF.Abs(e), 0)) / L;
                if (far > 1 + lk) continue;
                float g = (MathF.Atan2(a, dz) + MathF.Asin(Clamp(e / d, -1, 1))) / Rad;
                if (g > 170) continue;
                float u = h + (MathF.Min(g, cap) - h) * (1 - Smooth((far - 1 - lk * Full) / (lk * (1 - Full))));
                if (u > n) n = u;
            }
            return n;
        }

        void Frames(Q4 rp)
        {
            for (int i = 0; i < Panels; i++) for (int j = 0; j < Levels; j++) mid[i, j] = (pt[i, j] + pt[i, j + 1]) * .5f;
            for (int i = 0; i < Panels; i++)
                for (int j = 0; j < Levels; j++)
                {
                    int a = (i + 1) % Panels, b = (i + 7) % Panels;
                    V3 d = (pt[i, j + 1] - pt[i, j]).Unit, t = (mid[a, j] - mid[b, j]) + rp * (mid0[a, j] - mid0[b, j]) * .6f;
                    t = (t - d * V3.Dot(d, t)).Unit;
                    R[NardaRigData.SkirtStart + i * Levels + j] = Q4.Frame(t, d, V3.Cross(t, d));
                }
        }

        // ---- hair: three locks of two bones. They rest where head, neck and chest put them, lag a little, swing once and settle
        const float HairSpring = 12, HairDamp = .5f, HairWind = .003f, HairPush = .004f, HairLag = .5f, HairMost = 7, HairBack = .7f;

        void Hair(float dt)
        {
            V3 pp = P[pelvis], back = R[spine5] * new V3(0, 1, 0);
            if (hairFirst) hairLastPelvis = pp;
            V3 v = (pp - hairLastPelvis) * (1 / dt);
            hairLastPelvis = pp;
            hairVel += (v - hairVel) * Follow(dt, 18);
            V3 push = (hairVel - hairSlow) * 9;
            hairSlow += (hairVel - hairSlow) * Follow(dt, 9);
            for (int c = 0; c < 3; c++)
            {
                V3 prev = At(head, hairAt[c * 3]);
                for (int k = 1; k < 3; k++)
                {
                    int n = c * 3 + k, s = c * 2 + k - 1;
                    float[] f = NardaRigData.HairFollow;
                    V3 to = At(head, hairAt[n]) * f[n * 4] + At(neck2, hairAt[n]) * f[n * 4 + 1] + At(neck1, hairAt[n]) * f[n * 4 + 2] + At(spine5, hairAt[n]) * f[n * 4 + 3];
                    V3 rel = to - pp, lv = hairFirst ? default : (rel - hairLast[s]) * (1 / dt);
                    hairLast[s] = rel;
                    if (hairFirst) hairLag[s] = lv;
                    hairLag[s] += (lv - hairLag[s]) * Follow(dt, 20);
                    // hairO is how far the joint is away from its place. Turning of the head, speed and pushes move it, the spring brings it back
                    float w = HairSpring / (k == 1 ? .75f : 1), most = k == 1 ? HairMost * .5f : HairMost;
                    V3 wind = new V3(hairVel.x, hairVel.y, Clamp(hairVel.z, -500, 500)) * (-HairWind * k);
                    hairV[s] += ((wind - hairO[s]) * (w * w) + hairV[s] * (-2 * HairDamp * w) + push * (-HairPush * k)) * dt;
                    hairO[s] += hairV[s] * dt + hairLag[s] * (-dt * HairLag);
                    float l = hairO[s].Len;
                    if (l > most) { hairO[s] *= most / l; hairV[s] *= .8f; }
                    float into = V3.Dot(hairO[s], back);
                    if (into < HairBack)
                    {
                        hairO[s] += back * (HairBack - into);
                        float vi = V3.Dot(hairV[s], back);
                        if (vi < 0) hairV[s] -= back * vi;
                    }
                    V3 bone = hairAt[n] - hairAt[n - 1], d = (to + hairO[s] - prev).Unit;
                    Q4 rf = Q4.Slerp(R[head], R[spine5], k == 1 ? .35f : .7f);
                    R[NardaRigData.HairStart + s] = Q4.Swing(rf * bone, d) * rf;
                    prev += d * bone.Len;
                }
            }
            hairFirst = false;
        }
        V3 hairLastPelvis;
        V3 At(int b, V3 p) => P[b] + R[b] * (p - rest[b]);

        // ---- arms: hands and slingshot stay out of the skirt by the smallest turn of shoulder and elbow that clears the real cloth and the body
        const float Pad = 5.5f, OpenMost = 35, BendMost = 48, BendCost = .6f, Miss = 12, Folded = 112, Fast = 40, ArmSpring = 28, SlowOpen = .5f, SlowBend = 5, Torso = 8, HeadSize = 19;

        void Arms(float dt, int steps)
        {
            float yaw = Yaw(R[pelvis]), s0 = 0;
            V3 pc = P[pelvis];
            for (int i = 0, t = 0; i < Panels; i++)
                for (int j = 0; j < Levels; j++)
                    for (int k = 0; k < 2; k++, t++)
                    {
                        int n = (i + 1) % Panels;
                        V3 a = pt[i, j], b = k == 0 ? pt[n, j] : pt[n, j + 1], c = k == 0 ? pt[n, j + 1] : pt[i, j + 1], m = (a + b + c) * (1 / 3f), no = V3.Cross(b - a, c - a);
                        float l = no.Len;
                        tA[t] = a; tB[t] = b; tC[t] = c; tM[t] = m; tN[t] = no * (-1 / (l > 0 ? l : 1));
                        tR[t] = MathF.Max((a - m).Len, MathF.Max((b - m).Len, (c - m).Len));
                        s0 += (m.x - pc.x) * tN[t].x + (m.y - pc.y) * tN[t].y;
                    }
            if (sign == 0) sign = s0 > 0 ? 1 : -1;
            V3 c0 = P[spine1], cu = P[spine5] - c0, hc = P[head] + R[head] * new V3(0, -2, 8);
            float cl = V3.Dot(cu, cu);
            for (int q = 0; q < 2; q++)
            {
                V3 A = P[arm[q * 3]], E = P[arm[q * 3 + 1]], W = P[arm[q * 3 + 2]], u = E - A, av = V3.Cross(u, W - E);
                float[] ea = NardaRigData.ElbowAxis;
                av = av.Len > 1 ? av.Unit : (R[arm[q * 3]] * new V3(ea[q * 3], ea[q * 3 + 1], ea[q * 3 + 2])).Unit;
                float bend = MathF.Acos(Clamp(V3.Dot(u.Unit, (W - E).Unit), -1, 1)) / Rad, most = MathF.Min(BendMost, MathF.Max(Folded - bend, 0));
                float sx = (q == 0 ? 1 : -1) * .94f, sy = -.34f;
                V3 cx = V3.Cross((W - A).Unit, new V3(MathF.Cos(yaw) * sx - MathF.Sin(yaw) * sy, MathF.Sin(yaw) * sx + MathF.Cos(yaw) * sy, .25f)), ax = cx.Unit;
                float fade = Smooth(cx.Len / .75f);
                int from = q == 0 ? 0 : NardaRigData.TouchLeft, to = q == 0 ? NardaRigData.TouchLeft : touch.Length;
                for (int i = from; i < to; i++) { int b = NardaRigData.TouchBone[i]; touch[i] = P[b] + R[b] * touchAt[i]; touch0[i] = MathF.Min(Body(touch[i], c0, cu, cl, hc) - TouchR, 0); }
                float bo = 0, bf = 0, p0 = Depth(from, to, A, E, Q4.One, Q4.One, c0, cu, cl, hc, 1e9f);
                if (p0 > .2f)
                {
                    float best = p0 * Miss;
                    for (int y = 0; y < 6; y++)
                    {
                        float f = most * y / 5;
                        if (y > 0 && most <= 0) break;
                        Q4 qf = Q4.Turn(av, f);
                        for (int x = 0; x < 6; x++)
                        {
                            float o = OpenMost * x / 5, cost = o + f * BendCost;
                            if (cost >= best) break;
                            if (x + y == 0) continue;
                            cost += Depth(from, to, A, E, Q4.Turn(ax, o * fade), qf, c0, cu, cl, hc, (best - cost) / Miss) * Miss;
                            if (cost < best) { best = cost; bo = o; bf = f; }
                        }
                    }
                }
                bo = MathF.Max(bo, ArmBase * Smooth(MathF.Sqrt(vel.x * vel.x + vel.y * vel.y) / 120));
                float open = 0, fold = 0;
                for (int k = 0; k < steps; k++) { open = Ease(q, 0, bo, SlowOpen, dt / steps); fold = MathF.Min(Ease(q, 3, bf, SlowBend, dt / steps), most); }
                open *= fade;
                Arm[q] = new ArmTurn { Bend = fold, Open = open, Elbow = fold > .05f ? Q4.Turn(av, fold) : Q4.One, Shoulder = open > .05f ? Q4.Turn(ax, open) : Q4.One };
            }
        }
        const float TouchR = .3f;

        float Ease(int q, int k, float goal, float slowRate, float dt)
        {
            armS[q, k + 2] += (goal - armS[q, k + 2]) * Follow(dt, goal > armS[q, k + 2] ? Fast : slowRate);
            armS[q, k + 1] += ((armS[q, k + 2] - armS[q, k]) * ArmSpring * ArmSpring - armS[q, k + 1] * 2 * ArmSpring) * dt;
            return armS[q, k] = MathF.Max(armS[q, k] + armS[q, k + 1] * dt, 0);
        }

        static float Body(V3 p, V3 c0, V3 cu, float cl, V3 hc)
        {
            float t = Clamp(V3.Dot(p - c0, cu) / cl, 0, 1);
            return MathF.Min((p - (c0 + cu * t)).Len - Torso, (p - hc).Len - HeadSize);
        }

        /// <summary>How deep the worst point sits in cloth or body. Stops as soon as it is worse than the limit.</summary>
        float Depth(int from, int to, V3 A, V3 E, Q4 qo, Q4 qf, V3 c0, V3 cu, float cl, V3 hc, float limit)
        {
            float worst = 0;
            for (int i = from; i < to && worst < limit; i++)
            {
                V3 x = A + qo * (E + qf * (touch[i] - E) - A);
                worst = MathF.Max(worst, touch0[i] - (Body(x, c0, cu, cl, hc) - TouchR));
                worst = MathF.Max(worst, TouchR + Pad - Distance(x));
            }
            return worst;
        }

        /// <summary>Distance to the cloth, plus outside and minus inside. 99 when nothing is near.</summary>
        float Distance(V3 p)
        {
            float b = 1e9f, sg = 1, le = 0;
            for (int t = 0; t < 64; t++)
            {
                V3 m = p - tM[t];
                float reach = MathF.Min(b, 16) + tR[t];
                if (m.x * m.x + m.y * m.y + m.z * m.z > reach * reach) continue;
                V3 r = p - Nearest(p, tA[t], tB[t], tC[t]);
                float d = r.Len, e = V3.Dot(r, tN[t]) * sign;
                if (d < b - .05f || (d < b + .05f && MathF.Abs(e) > MathF.Abs(le))) { b = d; le = e; sg = e < 0 ? -1 : 1; }
            }
            return b > 900 ? 99 : b * sg;
        }

        static V3 Nearest(V3 p, V3 a, V3 b, V3 c)
        {
            V3 ab = b - a, ac = c - a, ap = p - a;
            float d1 = V3.Dot(ab, ap), d2 = V3.Dot(ac, ap);
            if (d1 <= 0 && d2 <= 0) return a;
            V3 bp = p - b;
            float d3 = V3.Dot(ab, bp), d4 = V3.Dot(ac, bp);
            if (d3 >= 0 && d4 <= d3) return b;
            float vc = d1 * d4 - d3 * d2;
            if (vc <= 0 && d1 >= 0 && d3 <= 0) return a + ab * (d1 / (d1 - d3));
            V3 cp = p - c;
            float d5 = V3.Dot(ab, cp), d6 = V3.Dot(ac, cp);
            if (d6 >= 0 && d5 <= d6) return c;
            float vb = d5 * d2 - d1 * d6;
            if (vb <= 0 && d2 >= 0 && d6 <= 0) return a + ac * (d2 / (d2 - d6));
            float va = d3 * d6 - d5 * d4;
            if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return b + (c - b) * ((d4 - d3) / (d4 - d3 + d5 - d6));
            float k = 1 / (va + vb + vc);
            return a + ab * (vb * k) + ac * (vc * k);
        }

        // ---- knees and elbows keep their volume: four small shapes that grow with the bend
        void Volumes()
        {
            for (int k = 0; k < 4; k++)
            {
                bool knee = k < 2;
                int[] c = knee ? leg : arm;
                int o = (k & 1) * 3;
                V3 a = P[c[o]], b = P[c[o + 1]], e = P[c[o + 2]];
                if (!knee) e = b + Arm[k & 1].Elbow * (e - b);
                float t = MathF.Max(MathF.Acos(Clamp(V3.Dot((b - a).Unit, (e - b).Unit), -1, 1)) / Rad - NardaRigData.RestBend[k], 0);
                Volume[k] = MathF.Min((1 - MathF.Cos(t * Rad)) / (1 - MathF.Cos((knee ? 120 : 110) * Rad)), 1.3f) * (knee ? .65f : .8f);
            }
        }
    }
}
