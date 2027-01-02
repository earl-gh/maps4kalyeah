using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Kalyeah.Mvp
{
    /// <summary>The bones of all heroes in one picture, sent to the graphics chip once a frame.</summary>
    public static class HeroBones
    {
        const int Rows = 10;
        static Texture2D s_Picture;
        static float[] s_Values;
        static int s_Wide;
        static bool s_New;
        static readonly int Id = Shader.PropertyToID("_HeroBones");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Clear() { s_Picture = null; s_Values = null; }

        public static void Make(int bones)
        {
            s_Wide = bones * 3;
            s_Values = new float[s_Wide * Rows * 4];
            s_Picture = new Texture2D(s_Wide, Rows, TextureFormat.RGBAFloat, false, true) { name = "Hero_Bones", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            Shader.SetGlobalTexture(Id, s_Picture);
        }

        public static void Write(HeroPose pose, int row) { pose.Write(s_Values, row * s_Wide * 4); s_New = true; }

        public static void Send()
        {
            if (!s_New || s_Picture == null) return;
            s_New = false;
            s_Picture.SetPixelData(s_Values, 0);
            s_Picture.Apply(false, false);
        }
    }

    /// <summary>One hero on the screen: picks and mixes the recorded clips from what the fighter does.</summary>
    public sealed class HeroView
    {
        const float JogSpeed = 3.73f, RunSpeed = 6.14f, CreepSpeed = 1.33f, NearDetail = 9f, MiddleDetail = 20f;
        static readonly string[] Jogs = { "F", "FR", "R", "BR", "B", "BL", "L", "FL" }, Runs = { "F", "FR", "R", null, null, null, "L", "FL" }, Creeps = { "F", "R", "B", "L" };

        public readonly Transform Root;
        public readonly HeroPose Pose;
        public Vector3 Head { get; private set; }
        public Vector3 Chest => Root.TransformPoint(Pose.place[m_Chest]);
        public Vector3 Hand => Root.TransformPoint(Pose.At(m_HandR, m_Data.stone));
        public Vector3 Splitter => m_Data.splitter;
        public bool StoneShown { get; private set; }
        public Transform Back { get; } // the Splitter hangs here while it is carried
        public bool Gone => m_Gone >= 1f;

        readonly HeroData m_Data;
        readonly Mesh[] m_Meshes;
        readonly MeshFilter m_Filter;
        readonly MeshRenderer m_Renderer, m_Stone, m_Blob;
        readonly Material m_Look, m_BlobLook;
        readonly HeroData.Clip[] m_Jog = new HeroData.Clip[8], m_Run = new HeroData.Clip[8], m_Creep = new HeroData.Clip[4];
        readonly HeroData.Clip m_Idle, m_Crouch, m_Jump, m_Leap, m_Slide, m_Down, m_Mid, m_Up, m_Reload, m_Plant;
        readonly int m_HandR, m_HeadBone, m_Chest, m_FootL, m_FootR, m_Row;
        readonly float[] m_Dir = new float[8];
        float m_Time, m_Phase, m_Low, m_Move, m_Fast, m_Air, m_Land = 1, m_Arms, m_Slides, m_SlideTime, m_Kneel, m_Gone, m_Flash, m_Pitch, m_AirTime, m_LeapShare, m_ReloadShare, m_Near = 1;
        bool m_OnScreen, m_WasGrounded = true;
        int m_Detail = -1, m_Skip;
        static readonly int RowId = Shader.PropertyToID("_Row"), FadeId = Shader.PropertyToID("_Fade"), FlashId = Shader.PropertyToID("_Flash"),
            LeftId = Shader.PropertyToID("_FootL"), RightId = Shader.PropertyToID("_FootR"), BodyId = Shader.PropertyToID("_Body");

        static readonly VertexAttributeDescriptor[] Layout =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.Tangent, VertexAttributeFormat.SNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 2),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord2, VertexAttributeFormat.UNorm8, 4),
        };

        /// <summary>The three meshes of a hero, shared by both teams.</summary>
        public static Mesh[] Meshes(HeroData d, string name)
        {
            var made = new Mesh[d.lods.Length];
            for (int i = 0; i < made.Length; i++)
            {
                HeroData.Lod l = d.lods[i];
                var m = made[i] = new Mesh { name = $"{name}_{i}", hideFlags = HideFlags.DontSave };
                m.SetVertexBufferParams(l.count, Layout);
                m.SetVertexBufferData(l.points, 0, 0, l.points.Length);
                m.SetIndexBufferParams(l.triangles.Length, IndexFormat.UInt16);
                m.SetIndexBufferData(l.triangles, 0, 0, l.triangles.Length);
                m.SetSubMesh(0, new SubMeshDescriptor(0, l.triangles.Length), MeshUpdateFlags.DontRecalculateBounds);
                m.bounds = new Bounds(new Vector3(0, .65f, 0), new Vector3(2.4f, 2f, 2.4f));
                m.UploadMeshData(true);
            }
            return made;
        }

        public HeroView(Transform root, HeroData data, Mesh[] meshes, Material look, Material blob, Mesh stone, Material stoneLook, int row)
        {
            Root = root;
            m_Data = data;
            m_Meshes = meshes;
            m_Row = row;
            Pose = new HeroPose(data);
            for (int i = 0; i < 8; i++)
            {
                m_Jog[i] = data.clips["jog_" + Jogs[i]];
                m_Run[i] = Runs[i] == null ? m_Jog[i] : data.clips["run_" + Runs[i]];
            }
            for (int i = 0; i < 4; i++) m_Creep[i] = data.clips["creep_" + Creeps[i]];
            m_Idle = data.clips["idle"]; m_Crouch = data.clips["crouch"]; m_Jump = data.clips["jump"]; m_Leap = data.clips["leap"]; m_Slide = data.clips["slide"];
            m_Down = data.clips["shoot_dn"]; m_Mid = data.clips["shoot_mid"]; m_Up = data.clips["shoot_up"]; m_Reload = data.clips["reload"]; m_Plant = data.clips["plant"];
            m_HandR = data.Find("hand_r"); m_HeadBone = data.Find("head"); m_FootL = data.Find("foot_l"); m_FootR = data.Find("foot_r");
            m_Chest = data.Find("spine_03") >= 0 ? data.Find("spine_03") : data.parent[data.Find("neck_01")];
            m_Filter = root.gameObject.AddComponent<MeshFilter>();
            m_Renderer = Draws(root.gameObject, m_Look = look);
            m_Look.SetFloat(RowId, row);
            var b = new GameObject("Shadow") { layer = root.gameObject.layer };
            b.transform.SetParent(root, false);
            b.AddComponent<MeshFilter>().sharedMesh = Floor();
            m_Blob = Draws(b, m_BlobLook = blob);
            var s = new GameObject("Stone") { layer = root.gameObject.layer };
            s.transform.SetParent(root, false);
            s.transform.localScale = Vector3.one * 0.028f;
            s.AddComponent<MeshFilter>().sharedMesh = stone;
            m_Stone = Draws(s, stoneLook);
            Back = new GameObject("Back") { layer = root.gameObject.layer }.transform;
            Back.SetParent(root, false);
            m_Time = row * 0.37f;
            Reset();
        }

        static MeshRenderer Draws(GameObject go, Material look)
        {
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = look;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.BlendProbes;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return r;
        }

        static Mesh s_Floor;
        static Mesh Floor()
        {
            if (s_Floor != null) return s_Floor;
            s_Floor = new Mesh { name = "Blob", hideFlags = HideFlags.DontSave };
            s_Floor.vertices = new[] { new Vector3(-.75f, 0, -.75f), new Vector3(-.75f, 0, .75f), new Vector3(.75f, 0, .75f), new Vector3(.75f, 0, -.75f) };
            s_Floor.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            s_Floor.bounds = new Bounds(Vector3.zero, new Vector3(1.5f, .5f, 1.5f));
            return s_Floor;
        }

        public void Reset()
        {
            m_Gone = m_Flash = m_Low = m_Move = m_Fast = m_Air = m_Arms = m_Slides = m_Kneel = 0;
            m_Land = 1;
            m_Skip = 0;
            m_WasGrounded = true;
            Show(true);
        }

        void Show(bool on) { m_Renderer.enabled = m_Blob.enabled = on; if (!on) m_Stone.enabled = StoneShown = false; }

        public void Flash() => m_Flash = 1;
        /// <summary>1 is a whole hero. Used when the camera is pressed against the player's own hero.</summary>
        public void SetNear(float share) => m_Near = share;

        static float To(float now, float want, float rate, float dt) => Mathf.Lerp(now, want, 1 - Mathf.Exp(-rate * dt));
        static float Ramp(float a, float b, float x) { x = Mathf.Clamp01((x - a) / (b - a)); return x * x * (3 - 2 * x); }

        public struct Body
        {
            public bool Grounded, Sliding, Crouching, Alive, Planting, Pulling;
            public float Work; // 0 to 1
            public Vector3 GroundAt, GroundUp;
        }

        public void Tick(float dt, FighterState f, in Body b, Vector3 camera, bool onScreen)
        {
            if (!b.Alive)
            {
                if (m_Gone >= 1) return;
                m_Gone = Mathf.Min(1, m_Gone + dt / .55f);
                if (m_Gone >= 1) { Show(false); return; }
            }
            m_Time += dt;
            Vector3 v = Quaternion.Inverse(Root.rotation) * f.Vel;
            float speed = Mathf.Sqrt(v.x * v.x + v.z * v.z);

            // ---- how much of each move
            m_Low = To(m_Low, b.Crouching && !b.Sliding || !b.Alive ? 1 : 0, 12, dt);
            m_Move = To(m_Move, Ramp(.2f, 1.1f, speed), 14, dt);
            m_Fast = To(m_Fast, Ramp(3.9f, 5.8f, speed), 10, dt);
            m_Slides = To(m_Slides, b.Sliding ? 1 : 0, b.Sliding ? 22 : 10, dt);
            m_SlideTime = b.Sliding ? m_SlideTime + dt : m_Slides < .02f ? 0 : m_SlideTime + dt;
            bool kneel = b.Planting || b.Pulling;
            m_Kneel = To(m_Kneel, kneel ? 1 : 0, 12, dt);
            if (b.Grounded)
            {
                if (!m_WasGrounded && m_AirTime > .12f) m_Land = 0;
                m_AirTime = 0;
                m_Air = To(m_Air, 0, 16, dt);
            }
            else
            {
                if (m_WasGrounded) m_LeapShare = Ramp(1.5f, 4.5f, speed);
                m_AirTime += dt;
                if (m_AirTime > .06f) m_Air = To(m_Air, 1, 22, dt);
            }
            m_WasGrounded = b.Grounded;
            m_Land = Mathf.Min(1, m_Land + dt / .27f);

            // which way the legs go: between the two nearest of eight directions, softly
            if (speed > .25f)
            {
                float a = Mathf.Repeat(Mathf.Atan2(v.x, v.z) / (Mathf.PI * 2) * 8, 8);
                int k = (int)a % 8;
                float u = a - (int)a, sum = 0;
                for (int i = 0; i < 8; i++)
                {
                    m_Dir[i] = To(m_Dir[i], i == k ? 1 - u : i == (k + 1) % 8 ? u : 0, 13, dt);
                    sum += m_Dir[i];
                }
                if (sum > .001f) for (int i = 0; i < 8; i++) m_Dir[i] /= sum;
                float stride = Mathf.Lerp(Mathf.Lerp(JogSpeed * m_Jog[0].Length, RunSpeed * m_Run[0].Length, m_Fast), CreepSpeed * m_Creep[0].Length, m_Low);
                m_Phase = Mathf.Repeat(m_Phase + speed * dt / stride, 1);
            }

            Sling s = f.Sling;
            bool arms = s.Phase != SlingPhase.Down && !kneel && b.Alive;
            m_Arms = To(m_Arms, arms ? 1 : 0, arms ? 20 : 8, dt);
            m_ReloadShare = To(m_ReloadShare, s.Phase == SlingPhase.Reload ? 1 : 0, 14, dt);
            m_Pitch = To(m_Pitch, Mathf.Clamp(-f.Pitch / 38f, -1.2f, 1.2f), 18, dt);
            if (m_Flash > 0) m_Flash = Mathf.Max(0, m_Flash - dt * 7);

            // ---- far heroes move in fewer pictures, hidden ones only keep their place
            float away = (camera - Root.position).sqrMagnitude;
            int every = !onScreen ? 6 : away > 900 ? 3 : away > 300 ? 2 : 1;
            if (onScreen && !m_OnScreen) m_Skip = 0; // comes into view: no old pose
            m_OnScreen = onScreen;
            if (m_Skip-- > 0 && m_Detail >= 0) { Head = Root.TransformPoint(Pose.place[m_HeadBone]) + Vector3.up * .05f; return; }
            m_Skip = every - 1;

            Pose.Begin();
            float low = 1, up = 1; // what is left for the moves below
            Over(m_Plant, (b.Pulling ? 1 - b.Work : b.Work) * m_Plant.Length, m_Kneel, 1, ref low, ref up);
            // arms: reload, or the shot by height
            float load = m_Arms * m_ReloadShare;
            Over(m_Reload, 27 / 30f + (s.Phase == SlingPhase.Reload ? s.T : Sling.ReloadTime) / Sling.ReloadTime * (80 / 30f), load, 0, ref low, ref up);
            float shot = s.Phase == SlingPhase.Raise ? s.T / Sling.RaiseTime * .633f : s.Phase == SlingPhase.After ? 20 / 30f + s.T : .633f;
            float aim = Mathf.Clamp01(m_Arms - load) * up, tilt = Mathf.Clamp(m_Pitch, -1, 1);
            Pose.Add(m_Mid, shot, 0, aim * (1 - Mathf.Abs(tilt)));
            Pose.Add(tilt > 0 ? m_Up : m_Down, shot, 0, aim * Mathf.Abs(tilt));
            up -= aim;
            Over(m_Slide, Mathf.Min(m_SlideTime * 1.45f, 1.34f), m_Slides, 1, ref low, ref up);
            float hop = m_Air > .01f || m_AirTime > 0 ? 2 / 30f + Mathf.Min(m_AirTime, .62f) : 22 / 30f + m_Land * .25f, air = Mathf.Max(m_Air, (1 - m_Land) * .8f);
            if (b.Grounded && m_Land < 1) hop = 22 / 30f + m_Land * .25f;
            Over(m_Leap, hop, air * m_LeapShare, 1, ref low, ref up);
            Over(m_Jump, hop, air, 1, ref low, ref up);
            float stand = 1 - m_Move, high = 1 - m_Low;
            Pose.Add(m_Idle, m_Time, low * stand * high, up * stand * high);
            Pose.Add(m_Crouch, m_Time, low * stand * m_Low, up * stand * m_Low);
            for (int i = 0; i < 8; i++)
            {
                float d = m_Dir[i] * m_Move;
                if (d < .003f) continue;
                float jog = m_Run[i] == m_Jog[i] ? 1 : 1 - m_Fast;
                Loop(m_Jog[i], d * high * jog, low, up);
                Loop(m_Run[i], d * high * (1 - jog), low, up);
                int q = i / 2;
                if (i % 2 == 0) Loop(m_Creep[q], d * m_Low, low, up);
                else { Loop(m_Creep[q], d * m_Low * .5f, low, up); Loop(m_Creep[(q + 1) % 4], d * m_Low * .5f, low, up); }
            }
            Pose.End(m_Pitch * .95f * Mathf.Clamp01(1 - m_Arms - m_Kneel));
            HeroBones.Write(Pose, m_Row);

            Head = Root.TransformPoint(Pose.place[m_HeadBone]) + Vector3.up * .05f;
            int detail = away < NearDetail * NearDetail ? 0 : away < MiddleDetail * MiddleDetail ? 1 : 2;
            if (detail != m_Detail) m_Filter.sharedMesh = m_Meshes[m_Detail = detail];
            m_Look.SetFloat(FadeId, Mathf.Min(1 - m_Gone, m_Near));
            m_Look.SetFloat(FlashId, m_Flash * .45f);

            // the stone between the fingers
            StoneShown = m_Arms > .6f && m_Near > .5f && (s.Phase == SlingPhase.Drawn || s.Phase == SlingPhase.Raise && shot > .17f || s.Phase == SlingPhase.After && s.T > .4f);
            m_Stone.enabled = StoneShown;
            if (StoneShown) m_Stone.transform.localPosition = Pose.At(m_HandR, m_Data.stone);
            Back.localPosition = Pose.At(m_Chest, new Vector3(.02f, .02f, -.155f));
            Back.localRotation = Pose.turn[m_Chest] * Quaternion.Euler(0, 180, 28);

            // shadow on the ground
            Transform g = m_Blob.transform;
            g.SetPositionAndRotation(b.GroundAt + b.GroundUp * .012f, Quaternion.FromToRotation(Vector3.up, b.GroundUp) * Root.rotation);
            float lift = Mathf.Max(0, Root.position.y - b.GroundAt.y);
            m_BlobLook.SetVector(LeftId, Ground(Pose.place[m_FootL], lift, .07f));
            m_BlobLook.SetVector(RightId, Ground(Pose.place[m_FootR], lift, .07f));
            m_BlobLook.SetVector(BodyId, Ground(Pose.place[0], lift - .15f * m_Gone, Pose.place[0].y));
        }

        static Vector4 Ground(Vector3 p, float lift, float own) => new Vector4(p.x, p.z, Mathf.Max(0, p.y + lift - own), 0);

        void Loop(HeroData.Clip c, float share, float low, float up) => Pose.Add(c, m_Phase * c.Length, share * low, share * up);

        /// <summary>A move that lies over the others and takes its share from them.</summary>
        void Over(HeroData.Clip c, float time, float share, float legs, ref float low, ref float up)
        {
            share = Mathf.Clamp01(share);
            if (share < .003f) return;
            Pose.Add(c, time, low * share * legs, up * share);
            low *= 1 - share * legs;
            up *= 1 - share;
        }
    }
}
