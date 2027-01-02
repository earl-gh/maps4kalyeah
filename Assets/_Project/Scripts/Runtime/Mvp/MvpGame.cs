using System;
using System.Collections.Generic;
using Branch.Gameplay;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace Kalyeah.Mvp
{
    /// <summary>The five against five on the real map: bodies, pictures, stones and the Splitter around the rules in Battle.</summary>
    [DefaultExecutionOrder(-50)]
    [DisallowMultipleComponent]
    public sealed class MvpGame : MonoBehaviour, IGround
    {
        [Serializable] public class HeroArt { public string name; public TextAsset data; public Texture2D colour, relief; }

        const float RunSpeed = 6.1f, BackSpeed = 3.73f, CreepSpeed = 1.33f;
        static readonly Quaternion Held = new Quaternion(.1378f, -.5995f, -.1057f, .7813f); // turn of the Splitter in the hand of who kneels (PLANTAT in plant.js)

        public TextAsset nav;
        public HeroArt[] heroes;
        public Material heroLook, blobLook, stoneLook, barrierLook, puffLook, trailLook, splitterLook;
        public Mesh ball;
        public Mesh[] splitterMeshes;
        public DeadlockHeroController player;
        public DeadlockCameraRig rig;
        public BranchTouchInputRouter touch;
        public MvpHud hud;

        public static MvpGame Instance { get; private set; }
        public Battle Battle { get; private set; }
        public KalyeahMatch Match => Battle.Match;
        /// <summary>The fighter of this phone.</summary>
        public int Me { get; private set; } = -1;
        /// <summary>Whose shoulder the camera looks over: this fighter, or a teammate after being eliminated.</summary>
        public int Watched { get; private set; }
        public bool Running => Battle != null;
        public string NameOf(int i) => i == Me ? "You" : heroes[i % 5].name;
        public FighterState Mine => Battle.Fighters[Me];
        public HeroView View(int i) => m_Views[i];
        public bool IsSliding(int i) => m_Bodies[i].IsSliding;

        // what the player holds down, from buttons or keys
        [NonSerialized] public bool FireHeld, WorkHeld, AimOn;

        public event Action<int, Vector3> Hurt; // part, from where

        readonly DeadlockHeroController[] m_Bodies = new DeadlockHeroController[10];
        readonly HeroView[] m_Views = new HeroView[10];
        readonly Transform[] m_Stones = new Transform[24];
        readonly TrailRenderer[] m_Trails = new TrailRenderer[24];
        readonly List<GameObject> m_Barriers = new List<GameObject>();
        HeroData[] m_Data;
        Mesh[][] m_Meshes;
        NavMap m_Nav;
        Camera m_Camera;
        Transform m_Splitter;
        Vector3 m_StuckAt;
        Quaternion m_StuckTurn = Held;
        Material m_SplitterLook;
        ParticleSystem m_Puff;
        int m_Mask;
        float m_OutFor;
        static readonly int Glow = Shader.PropertyToID("_EmissionColor");

        void Awake()
        {
            Instance = this;
            m_Nav = new NavMap(nav.bytes);
            m_Data = new HeroData[heroes.Length];
            m_Meshes = new Mesh[heroes.Length][];
            int most = 0;
            for (int i = 0; i < heroes.Length; i++)
            {
                m_Data[i] = new HeroData(heroes[i].data.bytes);
                m_Meshes[i] = HeroView.Meshes(m_Data[i], heroes[i].name);
                most = Mathf.Max(most, m_Data[i].bones);
            }
            HeroBones.Make(most);
            m_Mask = ~0;
            foreach (string layer in new[] { "Player", "Ignore Raycast", "UI", "SmallProps", "CameraCollision", "TacticalSmoke", "Decals", "Foliage", "PlayerClip", "EnemyHitbox" })
                if (LayerMask.NameToLayer(layer) >= 0) m_Mask &= ~(1 << LayerMask.NameToLayer(layer));
            int own = player.gameObject.layer;
            Physics.IgnoreLayerCollision(own, own, true); // heroes do not push each other
            MakeProps();
        }

        void OnDestroy() { if (Instance == this) Instance = null; }

        void MakeProps()
        {
            m_Splitter = new GameObject("Splitter").transform;
            m_SplitterLook = new Material(splitterLook);
            m_Splitter.gameObject.AddComponent<MeshFilter>().sharedMesh = splitterMeshes[0];
            m_Splitter.gameObject.AddComponent<MeshRenderer>().sharedMaterial = m_SplitterLook;
            m_Splitter.gameObject.SetActive(false);
            for (int i = 0; i < m_Stones.Length; i++)
            {
                var g = new GameObject("Stone_" + i);
                g.transform.SetParent(transform, false);
                g.transform.localScale = Vector3.one * 0.045f; // a little larger than in the hand, so it can be seen in flight
                g.AddComponent<MeshFilter>().sharedMesh = ball;
                g.AddComponent<MeshRenderer>().sharedMaterial = stoneLook;
                TrailRenderer t = m_Trails[i] = g.AddComponent<TrailRenderer>();
                t.sharedMaterial = trailLook;
                t.time = 0.09f;
                t.startWidth = 0.035f;
                t.endWidth = 0f;
                t.startColor = new Color(1, 1, 1, 0.5f);
                t.endColor = new Color(1, 1, 1, 0);
                t.emitting = false;
                m_Stones[i] = g.transform;
                g.SetActive(false);
            }
            var p = new GameObject("Puff");
            p.transform.SetParent(transform, false);
            m_Puff = p.AddComponent<ParticleSystem>();
            m_Puff.Stop();
            var main = m_Puff.main;
            main.playOnAwake = false;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.25f, 0.55f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 1.3f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 160;
            main.gravityModifier = -0.03f;
            var emission = m_Puff.emission;
            emission.enabled = false;
            var shape = m_Puff.shape;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = 0.06f;
            var size = m_Puff.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, 0.5f, 1, 1.5f));
            var fade = m_Puff.colorOverLifetime;
            fade.enabled = true;
            var g2 = new Gradient();
            g2.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(0.7f, 0), new GradientAlphaKey(0, 1) });
            fade.color = g2;
            m_Puff.GetComponent<ParticleSystemRenderer>().sharedMaterial = puffLook;

            int layer = LayerMask.NameToLayer("BuyBarrier");
            foreach (Vector2[] b in m_Nav.Barriers)
            {
                var g = GameObject.CreatePrimitive(PrimitiveType.Cube);
                g.name = "Buy_Barrier";
                g.layer = Mathf.Max(0, layer);
                Vector3 a = new Vector3(b[0].x, 0, b[0].y), c = new Vector3(b[1].x, 0, b[1].y);
                g.transform.SetParent(transform, false);
                g.transform.SetPositionAndRotation((a + c) / 2 + Vector3.up * 1.6f, Quaternion.LookRotation(Vector3.Cross(c - a, Vector3.up)));
                g.transform.localScale = new Vector3((c - a).magnitude, 3.2f, 0.12f);
                g.GetComponent<MeshRenderer>().sharedMaterial = barrierLook;
                g.SetActive(false);
                m_Barriers.Add(g);
            }
        }

        void Puff(Vector3 at, int count, float size, Color color)
        {
            m_Puff.transform.position = at;
            m_Puff.Emit(new ParticleSystem.EmitParams { position = at, startColor = color, applyShapeToPosition = true, startSize = size }, count);
        }

        // ---- start of a match

        /// <summary>Starts a match with the picked hero. The other nine are bots, and both teams have the same five.</summary>
        public void Begin(int hero, int seed)
        {
            if (Running) return;
            Me = Watched = hero;
            m_Camera = Camera.main;
            Battle = new Battle(this, m_Nav, new System.Random(seed).Next(2), Me, seed);
            for (int i = 0; i < 10; i++) m_Bodies[i] = i == Me ? player : NewBody(i);
            for (int i = 0; i < 10; i++)
            {
                DeadlockHeroController c = m_Bodies[i];
                c.rifleRunSpeed = RunSpeed;
                c.backRunSpeed = BackSpeed;
                c.crouchSpeed = CreepSpeed;
                var root = new GameObject("Hero_" + heroes[i % 5].name) { layer = c.gameObject.layer }.transform;
                root.SetParent(c.transform, false);
                var look = new Material(heroLook) { name = heroes[i % 5].name + i };
                look.SetTexture("_BaseMap", heroes[i % 5].colour);
                look.SetTexture("_BumpMap", heroes[i % 5].relief);
                bool friend = i / 5 == Me / 5;
                // both teams have the same heroes: the other team wears a red edge
                look.SetColor("_RimColor", i == Me ? new Color(1, .805f, .565f) : friend ? new Color(.35f, .75f, .95f) : new Color(1f, .13f, .09f));
                look.SetFloat("_RimStrength", i == Me ? .26f : friend ? .30f : .75f);
                m_Views[i] = new HeroView(root, m_Data[i % 5], m_Meshes[i % 5], look, new Material(blobLook), ball, stoneLook, i);
            }
            Battle.StoneHit += StoneHit;
            Match.Eliminated += Eliminated;
            Match.RoundStarted += RoundStarted;
            Battle.StartRound();
            RoundStarted();
        }

        DeadlockHeroController NewBody(int i)
        {
            var g = new GameObject("Bot_" + i) { layer = player.gameObject.layer };
            g.SetActive(false); // the settings must be there before it wakes up
            var body = g.AddComponent<CharacterController>();
            body.height = 1.3f;
            body.radius = 0.3f;
            body.center = new Vector3(0, .65f, 0);
            var c = g.AddComponent<DeadlockHeroController>();
            c.movesOnly = true;
            c.readsKeys = false;
            c.signatureAbilityEnabled = false;
            g.SetActive(true);
            return c;
        }

        public void Again() => SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);

        void RoundStarted()
        {
            Watched = Me;
            m_OutFor = 0;
            foreach (HeroView v in m_Views) v.Reset();
            foreach (GameObject b in m_Barriers) b.SetActive(true);
        }

        // ---- what Battle asks of the scene

        public bool Blocked(Vector3 a, Vector3 b, out Vector3 at)
        {
            bool hit = Physics.Linecast(a, b, out RaycastHit h, m_Mask, QueryTriggerInteraction.Ignore);
            at = hit ? h.point : b;
            return hit;
        }

        public void Place(int i, Vector3 at, float yaw)
        {
            DeadlockHeroController c = m_Bodies[i];
            c.enabled = true;
            c.SetMovementLocked(false);
            c.SetCrouchExternal(false);
            if (Physics.Raycast(at + Vector3.up * 1.5f, Vector3.down, out RaycastHit h, 4, m_Mask, QueryTriggerInteraction.Ignore)) at = h.point;
            c.TeleportTo(at + Vector3.up * .03f, Quaternion.Euler(0, yaw, 0));
            if (i == Me) rig.SetYawPitch(yaw, 4);
        }

        void StoneHit(int by, int who, int part, Vector3 at)
        {
            if (who < 0) { Puff(at, 5, .07f, new Color(.85f, .80f, .74f)); return; }
            m_Views[who].Flash();
            Puff(at, 7, .06f, new Color(1, .96f, .85f)); // dust and light, never blood
            if (by == Me) hud.Hit(part, !Match.Players[who].Alive);
            if (who == Me) Hurt?.Invoke(part, Battle.Fighters[by].Pos);
        }

        void Eliminated(int who, int by)
        {
            Puff(Battle.Fighters[who].Pos + Vector3.up * .4f, 26, .22f, new Color(.93f, .90f, .96f));
            m_Bodies[who].SetMovementLocked(true);
            if (who == Me) { m_OutFor = 0; FireHeld = WorkHeld = false; }
        }

        // ---- every frame

        void Update()
        {
            if (!Running) return;
            float dt = Mathf.Min(Time.deltaTime, .1f);
            if (Match.Phase != MatchPhase.Buy && m_Barriers.Count > 0 && m_Barriers[0].activeSelf)
                foreach (GameObject b in m_Barriers) b.SetActive(false);
            for (int i = 0; i < 10; i++)
            {
                FighterState f = Battle.Fighters[i];
                if (!Match.Players[i].Alive) { f.Vel = Vector3.zero; continue; }
                DeadlockHeroController c = m_Bodies[i];
                f.Pos = c.transform.position;
                f.Vel = new Vector3(c.Velocity.x, 0, c.Velocity.z);
                f.Crouching = c.IsCrouching;
                f.Head = m_Views[i].Head;
                f.Spread = c.CurrentSpreadMultiplier * (i == Me ? AimOn || rig.IsAiming ? .14f : .28f : .2f);
            }
            if (Match.Players[Me].Alive) ReadPlayer(); else Watch(dt);
            Battle.Tick(dt);
            for (int i = 0; i < 10; i++)
            {
                DeadlockHeroController c = m_Bodies[i];
                FighterState f = Battle.Fighters[i];
                if (!Match.Players[i].Alive) continue;
                bool works = Match.Worker == i || i == Me && WorkHeld && (Battle.CanPlant(i) || Battle.CanPull(i));
                c.SetMovementLocked(works, works);
                c.rifleRunSpeed = RunSpeed * Battle.SpeedOf(i);
                if (i == Me) continue;
                c.transform.rotation = Quaternion.Euler(0, f.Yaw, 0);
                Vector3 m = Quaternion.Euler(0, -f.Yaw, 0) * f.Move;
                c.SetSyntheticInput(new Vector2(m.x, m.z), false, f.Crouch);
                if (f.Jump) c.TryJump();
                if (f.Slide) c.TryStartSlide();
            }
        }

        void ReadPlayer()
        {
            FighterState f = Mine;
            Keyboard k = Keyboard.current;
            Mouse mouse = Mouse.current;
            bool locked = Cursor.lockState == CursorLockMode.Locked;
            f.Fire = FireHeld || locked && mouse != null && mouse.leftButton.isPressed;
            f.Aim = AimOn || rig.IsAiming;
            f.Work = WorkHeld || k != null && (k.eKey.isPressed || k.fKey.isPressed);
            if (k != null && k.rKey.wasPressedThisFrame) f.Sling.Reload();
            if (k != null && k.gKey.wasPressedThisFrame) Battle.Drop(Me);
            if (k != null && (k.eKey.wasPressedThisFrame || k.eKey.wasReleasedThisFrame)) WorkHeld = k.eKey.isPressed;
            f.Yaw = rig.Yaw;
            f.Pitch = rig.Pitch;
            f.AimAt = UnderCrosshair(f);
        }

        /// <summary>The point the player looks at: an enemy or a wall, seen past the own hero.</summary>
        Vector3 UnderCrosshair(FighterState f)
        {
            Vector3 eye = m_Camera.transform.position, look = m_Camera.transform.forward;
            float skip = Mathf.Max(0, Vector3.Dot(f.Head - eye, look)) + .35f; // nothing between the camera and the hero counts
            Vector3 a = eye + look * skip, b = a + look * 90;
            if (Physics.Raycast(a, look, out RaycastHit h, 90, m_Mask, QueryTriggerInteraction.Ignore)) b = h.point;
            float near = 2;
            for (int i = Me < 5 ? 5 : 0, n = 0; n < 5; n++, i++)
                if (Match.Players[i].Alive && Sling.Meets(a, b, Battle.Fighters[i].Pos, Battle.Fighters[i].Head, out float share) > 0 && share < near) near = share;
            return near <= 1 ? Vector3.Lerp(a, b, near) : b;
        }

        /// <summary>After being eliminated the camera goes to a living teammate. The own body travels along without being seen or touched.</summary>
        void Watch(float dt)
        {
            m_OutFor += dt;
            if (m_OutFor < 1.4f) return;
            if (player.enabled) { player.enabled = false; player.GetComponent<CharacterController>().enabled = false; }
            if (Watched == Me || !Match.Players[Watched].Alive) WatchNext();
            if (Watched == Me) return;
            Vector3 to = m_Bodies[Watched].transform.position;
            player.transform.position = (player.transform.position - to).sqrMagnitude > 25 ? to : Vector3.Lerp(player.transform.position, to, 1 - Mathf.Exp(-20 * dt));
            rig.SetCrouching(Battle.Fighters[Watched].Crouching);
        }

        public void WatchNext()
        {
            int first = Me / 5 * 5;
            for (int k = 1; k <= 5; k++)
            {
                int i = first + (Watched - first + k) % 5;
                if (i == Me || !Match.Players[i].Alive) continue;
                Watched = i;
                rig.SetYawPitch(Battle.Fighters[i].Yaw, 6);
                return;
            }
        }

        void LateUpdate()
        {
            if (!Running) return;
            float dt = Mathf.Min(Time.deltaTime, .1f);
            Vector3 eye = m_Camera.transform.position, look = m_Camera.transform.forward;
            bool planting = Match.Worker >= 0 && Match.Phase == MatchPhase.Action, pulling = Match.Worker >= 0 && Match.Phase == MatchPhase.Planted;
            for (int i = 0; i < 10; i++)
            {
                HeroView v = m_Views[i];
                if (v.Gone && !Match.Players[i].Alive) continue;
                FighterState f = Battle.Fighters[i];
                DeadlockHeroController c = m_Bodies[i];
                bool alive = Match.Players[i].Alive, works = Match.Worker == i;
                if (alive)
                {
                    // who pulls kneels right at the handle: only the picture moves, not the body
                    Vector3 at = c.transform.position;
                    Quaternion turn = c.transform.rotation;
                    if (works && pulling)
                    {
                        Vector3 to = Battle.SplitterPos - at;
                        to.y = 0;
                        if (to.sqrMagnitude > .01f)
                        {
                            float y = at.y;
                            turn = Quaternion.LookRotation(to);
                            at = m_StuckAt - turn * v.Splitter;
                            at.y = y;
                        }
                    }
                    float s = 1 - Mathf.Exp(-(works ? 10 : 24) * dt);
                    v.Root.position = (v.Root.position - at).sqrMagnitude > 1.6f ? at : works || (v.Root.position - at).sqrMagnitude > .0025f && Match.Phase == MatchPhase.Planted && !c.IsSliding && f.Vel.sqrMagnitude < .1f ? Vector3.Lerp(v.Root.position, at, s) : at;
                    v.Root.rotation = works ? Quaternion.Slerp(v.Root.rotation, turn, s) : turn;
                }
                Vector3 floor = v.Root.position, up = Vector3.up;
                Vector3 d = v.Root.position - eye;
                bool seen = Vector3.Dot(d, look) > -1.5f && d.sqrMagnitude < 6400;
                if (seen && Physics.Raycast(v.Root.position + Vector3.up * .4f, Vector3.down, out RaycastHit h, 3, m_Mask, QueryTriggerInteraction.Ignore)) { floor = h.point; up = h.normal; }
                float work = !works ? 0 : planting ? Match.Work / KalyeahMatch.PlantTime : Match.Work / KalyeahMatch.PullTime;
                v.SetNear(i == Me && alive ? rig.CurrentHeroFadeAlpha : 1);
                v.Tick(dt, f, new HeroView.Body { Grounded = c.IsGrounded, Sliding = c.IsSliding, Crouching = f.Crouching, Alive = alive, Planting = works && planting, Pulling = works && pulling, Work = work, GroundAt = floor, GroundUp = up }, eye, seen);
            }
            HeroBones.Send();
            ShowStones();
            ShowSplitter(planting, pulling);
        }

        void ShowStones()
        {
            for (int i = 0; i < m_Stones.Length; i++)
            {
                ref Battle.Stone s = ref Battle.Stones[i];
                Transform t = m_Stones[i];
                if (s.Live)
                {
                    if (!t.gameObject.activeSelf || s.Age < .02f && !m_Trails[i].emitting)
                    {
                        t.position = s.From;
                        t.gameObject.SetActive(true);
                        m_Trails[i].Clear();
                        m_Trails[i].emitting = true;
                    }
                    t.position = s.At;
                }
                else if (t.gameObject.activeSelf) { m_Trails[i].emitting = false; t.gameObject.SetActive(false); }
            }
        }

        void ShowSplitter(bool planting, bool pulling)
        {
            SplitterState s = Match.Splitter;
            bool ours = Match.IsBreaker(Me);
            // Keepers do not see a Splitter that lies on the ground
            bool show = s == SplitterState.Ground ? ours : true;
            if (m_Splitter.gameObject.activeSelf != show) m_Splitter.gameObject.SetActive(show);
            if (!show) return;
            float glow = 1;
            Vector3 at = Battle.SplitterPos;
            if (s == SplitterState.Carried && !planting)
            {
                Transform back = m_Views[Match.Carrier].Back;
                m_Splitter.SetPositionAndRotation(back.position, back.rotation);
            }
            else if (s == SplitterState.Ground)
                m_Splitter.SetPositionAndRotation(at + Vector3.up * .07f, Quaternion.Euler(0, 40, 84)); // it lies on its side
            else
            {
                float lift = planting ? .14f * (1 - Match.Work / KalyeahMatch.PlantTime) : pulling ? .14f * Match.Work / KalyeahMatch.PullTime : s == SplitterState.Pulled ? .14f : 0;
                if (planting || pulling)
                {
                    HeroView v = m_Views[Match.Worker];
                    if (planting) m_StuckAt = v.Root.TransformPoint(v.Splitter);
                    // the handle turns into the hand that takes it
                    m_StuckTurn = planting ? v.Root.rotation * Held : Quaternion.Slerp(m_StuckTurn, v.Root.rotation * Held, 1 - Mathf.Exp(-10 * Time.deltaTime));
                }
                m_Splitter.SetPositionAndRotation(m_StuckAt + Vector3.up * lift, m_StuckTurn);
                if (s == SplitterState.Planted)
                {
                    float left = Mathf.Max(0, Match.TimeLeft);
                    glow = 1 + 1.4f * Pulse(left);
                }
            }
            m_SplitterLook.SetColor(Glow, Color.white * (1.24f * glow));
        }

        /// <summary>The beat of a planted Splitter: once a second at first, five times at the end.</summary>
        public static float Pulse(float left)
        {
            // the sum of the beats up to now, so the beat never jumps when it gets quicker
            float t = KalyeahMatch.CrackTime - left, beats = t + 4f * t * t * t / (3f * KalyeahMatch.CrackTime * KalyeahMatch.CrackTime);
            float u = Mathf.Repeat(beats, 1);
            return Mathf.Pow(1 - u, 2.2f);
        }
    }
}
