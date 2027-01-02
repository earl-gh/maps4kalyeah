using System;
using System.Collections.Generic;
using Branch.Gameplay;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Kalyeah.Mvp
{
    /// <summary>A button of the HUD: tells when a finger comes down, moves and leaves.</summary>
    public sealed class MvpButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IDragHandler
    {
        public Action<PointerEventData> Down, Up, Drag;
        int m_Finger = int.MinValue;

        public void OnPointerDown(PointerEventData e) { if (m_Finger != int.MinValue) return; m_Finger = e.pointerId; Down?.Invoke(e); }
        public void OnPointerUp(PointerEventData e) { if (e.pointerId != m_Finger) return; m_Finger = int.MinValue; Up?.Invoke(e); }
        public void OnDrag(PointerEventData e) { if (e.pointerId == m_Finger) Drag?.Invoke(e); }
        void OnDisable() { if (m_Finger == int.MinValue) return; m_Finger = int.MinValue; Up?.Invoke(null); }
    }

    /// <summary>
    /// The HUD, traced from SourceArt/HUD/hud_reference.png. All places are pixels of that picture (2400 x 1080, from the top left).
    /// What stands left, in the middle or right in the picture keeps its distance to that side on every screen.
    /// </summary>
    [DisallowMultipleComponent, DefaultExecutionOrder(150)] // names over heads are placed after the camera has moved
    public sealed class MvpHud : MonoBehaviour
    {
        [Serializable] class Rects { public Cut[] rects; }
        [Serializable] class Cut { public string name; public int x, y, w, h; public float cx, cy; }

        const float Wide = 2400, High = 1080, LeastWide = 1900, MapScale = 3.36f, MapX = 178.3f, MapY = 167.7f, FeedTime = 8;
        static readonly Color Gray = new Color(1, 1, 1, .28f), Off = new Color(1, 1, 1, .38f), Ally = new Color(.45f, .84f, 1f), Enemy = new Color(1f, .42f, .36f), Own = new Color(1f, .84f, .55f),
            Panel = new Color(.07f, .08f, .11f, .93f), Idle = new Color(.20f, .22f, .27f, 1), Chosen = new Color(.13f, .50f, .55f, 1);
        static readonly string[] Words = { "TAGGED", "TAGGED", "DOUBLE", "TRIPLE", "FOUR", "ALL FIVE" };

        public MvpGame game;
        public Texture2D atlas, map;
        public TextAsset rects;
        public Font thin, middle, bold; // 500, 600, 700
        public BranchSettingsPanel settings;

        struct Feed { public GameObject Row; public Image By, Who; public Text Word; public float Until; }

        readonly Dictionary<string, Cut> m_Cuts = new Dictionary<string, Cut>();
        readonly Dictionary<string, Sprite> m_Sprites = new Dictionary<string, Sprite>();
        readonly RectTransform[] m_Sides = new RectTransform[9]; // still, changing, moving times left, middle, right
        readonly Feed[] m_Feed = new Feed[3];
        readonly List<(int by, int who, int count, float until)> m_Tags = new List<(int, int, int, float)>();
        readonly int[] m_Tagged = new int[10];
        readonly Text[] m_Names = new Text[4], m_Floating = new Text[4];
        readonly Image[] m_NameIcons = new Image[4], m_Dots = new Image[4];
        readonly Text[] m_Armor = new Text[2];
        readonly Image[] m_ArmorBox = new Image[2], m_Pick = new Image[5];
        readonly bool[] m_Was = new bool[4];
        RectTransform m_Root, m_Knob, m_Me, m_View, m_MapSplitter, m_Reticle, m_Beat;
        Text m_Timer, m_ScoreL, m_ScoreR, m_Health, m_Shield, m_Ammo, m_Zone, m_Banner, m_Small, m_Money, m_EndText;
        Image m_ArcL, m_ArcR, m_ReticleImage, m_Hand, m_Drop, m_Aim, m_BeatImage;
        GameObject m_Live, m_Buy, m_Start, m_End;
        int m_Picked, m_LastTime = -1, m_LastAmmo = -1, m_LastHealth = -1, m_LastArmor = -1, m_LastMoney = -1, m_LastScore = -1;
        string m_LastZone;
        float m_Hit, m_Hurt, m_BannerFor, m_ZoneTick;
        Color m_HitColor;
        Vector2 m_Size;
        Rect m_Safe;

        public bool PanelOpen => m_Start.activeSelf || m_End.activeSelf || m_Buy.activeSelf || settings != null && settings.IsOpen;

        // ---- building

        void Awake()
        {
            if (FindAnyObjectByType<EventSystem>() == null)
                new GameObject("EventSystem", typeof(EventSystem), typeof(UnityEngine.InputSystem.UI.InputSystemUIInputModule));
            foreach (Cut c in JsonUtility.FromJson<Rects>(rects.text).rects) m_Cuts[c.name] = c;
            var g = new GameObject("HUD_Canvas");
            g.transform.SetParent(transform, false);
            var canvas = g.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 20;
            g.AddComponent<GraphicRaycaster>();
            m_Root = (RectTransform)g.transform;
            m_Live = Layer("Live", m_Root, false).gameObject;
            string[] layers = { "Still", "Changing", "Moving" }, sides = { "Left", "Middle", "Right" };
            for (int i = 0; i < 9; i++)
            {
                if (i % 3 == 0) m_Layer = Layer(layers[i / 3], m_Live.transform, true);
                var r = m_Sides[i] = new GameObject(sides[i % 3]).AddComponent<RectTransform>();
                r.SetParent(m_Layer, false);
                float x = i % 3 * .5f;
                r.anchorMin = r.anchorMax = r.pivot = new Vector2(x, 1);
                r.sizeDelta = new Vector2(Wide, High);
            }
            BuildStill();
            BuildChanging();
            BuildMoving();
            BuildPanels();
            m_Live.SetActive(false);
            Fit();
        }

        Transform m_Layer;

        RectTransform Layer(string name, Transform parent, bool own)
        {
            var r = new GameObject(name).AddComponent<RectTransform>();
            r.SetParent(parent, false);
            r.anchorMin = Vector2.zero;
            r.anchorMax = Vector2.one;
            r.offsetMin = r.offsetMax = Vector2.zero;
            if (own) { r.gameObject.AddComponent<Canvas>(); r.gameObject.AddComponent<GraphicRaycaster>(); }
            return r;
        }

        /// <summary>Scales the picture to the height of the screen and keeps the sides out of a notch.</summary>
        void Fit()
        {
            m_Size = new Vector2(Screen.width, Screen.height);
            m_Safe = Screen.safeArea;
            float scale = Mathf.Max(.1f, Mathf.Min(m_Size.y / High, m_Size.x / LeastWide));
            m_Root.GetComponent<Canvas>().scaleFactor = scale;
            float l = m_Safe.xMin / scale, r = (m_Size.x - m_Safe.xMax) / scale;
            // the picture already leaves 47 pixels at the sides
            for (int i = 0; i < 9; i++)
                m_Sides[i].anchoredPosition = new Vector2(i % 3 == 0 ? Mathf.Max(0, l - 30) : i % 3 == 2 ? -Mathf.Max(0, r - 30) : 0, 0);
        }

        Sprite Get(string name)
        {
            if (m_Sprites.TryGetValue(name, out Sprite s)) return s;
            Cut c = m_Cuts[name];
            float edge = name == "soft" ? 31 : 0;
            return m_Sprites[name] = Sprite.Create(atlas, new Rect(c.x, atlas.height - c.y - c.h, c.w, c.h), Vector2.one / 2, 100, 0, SpriteMeshType.FullRect, Vector4.one * edge);
        }

        RectTransform Side(int layer, float x) => m_Sides[layer * 3 + (x < 800 ? 0 : x > 1600 ? 2 : 1)];

        static void Put(RectTransform r, float x, float y, float w, float h)
        {
            r.anchorMin = r.anchorMax = new Vector2(0, 1);
            r.pivot = Vector2.one / 2;
            r.anchoredPosition = new Vector2(x, -y);
            r.sizeDelta = new Vector2(w, h);
        }

        Image Pic(Transform parent, string sprite, float x, float y, float w, float h, Color color)
        {
            var i = new GameObject(sprite).AddComponent<Image>();
            i.transform.SetParent(parent, false);
            i.sprite = Get(sprite);
            i.color = color;
            i.raycastTarget = false;
            if (sprite == "soft") i.type = Image.Type.Sliced;
            Put(i.rectTransform, x, y, w, h);
            return i;
        }

        /// <summary>A piece of the picture at its own place.</summary>
        Image Own_(int layer, string name) { Cut c = m_Cuts[name]; return Pic(Side(layer, c.cx), name, c.cx, c.cy, c.w, c.h, Color.white); }

        void Shade(float x0, float y0, float x1, float y1, float strength = .34f)
        {
            Image i = Pic(Side(0, (x0 + x1) / 2), "soft", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, new Color(0, 0, 0, strength));
            if (x1 - x0 == y1 - y0) i.type = Image.Type.Simple; // round
        }

        void Line(float x, float y, float w, float h) => Pic(m_Sides[1], "white", x, y, w, h, new Color(1, 1, 1, .19f));

        /// <summary>Text with its baseline at y. Barlow stands 1.0 of its size over the line box top.</summary>
        static Text Say(Transform parent, Font font, int size, float x, float y, TextAnchor side, Color color, string words = "")
        {
            var t = new GameObject("Text").AddComponent<Text>();
            t.transform.SetParent(parent, false);
            t.font = font;
            t.fontSize = size;
            t.color = color;
            t.alignment = side;
            t.raycastTarget = false;
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            t.text = words;
            RectTransform r = t.rectTransform;
            r.anchorMin = r.anchorMax = new Vector2(0, 1);
            r.pivot = new Vector2(side == TextAnchor.UpperLeft ? 0 : side == TextAnchor.UpperRight ? 1 : .5f, 1);
            r.anchoredPosition = new Vector2(x, size - y);
            r.sizeDelta = new Vector2(600, size * 1.3f);
            return t;
        }

        static void Dark(Text t) { var s = t.gameObject.AddComponent<Shadow>(); s.effectColor = new Color(0, 0, 0, .55f); s.effectDistance = new Vector2(1.5f, -1.5f); }

        MvpButton Press(Transform parent, float x, float y, float w, float h, Action<PointerEventData> down, Action<PointerEventData> up = null, bool looks = false)
        {
            Image i = Pic(parent, "white", x, y, w, h, Color.clear);
            i.raycastTarget = true;
            var b = i.gameObject.AddComponent<MvpButton>();
            b.Down = down;
            b.Up = up;
            if (looks) b.Drag = e => { if (game.touch != null) game.touch.OnFireButtonDrag(e.delta); };
            return b;
        }

        void BuildStill()
        {
            // not in the picture: soft dark behind the white lines, because the map is bright and the picture is not
            foreach (string n in new[] { "crouch", "jump", "aim", "hand", "ult", "skill1", "skill2", "fire", "drop", "reload" })
            {
                Cut c = m_Cuts[n];
                float r = c.w * .62f, y = n.StartsWith("skill") ? c.cy - 8 : c.cy;
                Shade(c.cx - r, y - r, c.cx + r, y + r, .42f);
            }
            Shade(110, 680, 394, 964, .30f);
            Shade(40, 22, 332, 346);
            Shade(1030, 24, 1370, 124, .5f);
            Shade(1030, 940, 1370, 1040, .5f);
            Shade(2054, 16, 2376, 88);
            foreach (float y in new[] { 127.5f, 181.5f, 235.5f, 289.5f }) Shade(2064, y - 30, 2364, y + 30, .42f);

            foreach (string n in new[] { "crouch", "jump", "fire", "reload", "stick", "top", "bottom", "settings", "sound", "mic", "chat", "plus", "shield" }) Own_(0, n);
            foreach (string n in new[] { "ult", "skill1", "skill2" }) Own_(0, n).color = Off; // in their place, but there are no skills yet
            var m = new GameObject("Map").AddComponent<RawImage>();
            m.transform.SetParent(m_Sides[0], false);
            m.texture = map;
            m.raycastTarget = false;
            Put(m.rectTransform, MapX, MapY, 81.92f * MapScale, 81.92f * MapScale);
            for (int i = 0; i < 4; i++) { Cut c = m_Cuts["row"]; Pic(m_Sides[2], "row", c.cx, c.cy + 54 * i, c.w, c.h, Color.white); }
            Line(1200, 312, 2, 384);
            Line(1200, 781, 2, 310);
            float side = Wide; // the long lines reach the edge of any screen
            Line(1164 - side / 2, 540, side, 2);
            Line(1236 + side / 2, 540, side, 2);
        }

        void BuildChanging()
        {
            RectTransform l = m_Sides[3], c = m_Sides[4], r = m_Sides[5];
            m_Aim = Own_(1, "aim");
            m_Hand = Own_(1, "hand");
            m_Drop = Own_(1, "drop");
            m_Timer = Say(c, bold, 51, 1200, 85, TextAnchor.UpperCenter, Color.white);
            m_ScoreL = Say(c, thin, 51, 1097, 85, TextAnchor.UpperCenter, Color.white);
            m_ScoreR = Say(c, thin, 51, 1303, 85, TextAnchor.UpperCenter, Color.white);
            m_Health = Say(c, bold, 51, 1178, 1016, TextAnchor.UpperRight, Color.white);
            m_Shield = Say(c, bold, 51, 1289, 1016, TextAnchor.UpperRight, Color.white);
            m_Ammo = Say(c, bold, 32, 1200, 615, TextAnchor.UpperCenter, Color.white);
            m_Ammo.supportRichText = true;
            Dark(m_Ammo);
            m_Zone = Say(l, middle, 32, 185.5f, 333, TextAnchor.UpperCenter, new Color(.96f, .96f, .96f));
            for (int i = 0; i < 3; i++)
            {
                float y = 374.5f + 54 * i;
                var row = new GameObject("Feed").AddComponent<RectTransform>();
                row.SetParent(l, false);
                Put(row, Wide / 2, High / 2, Wide, High);
                Pic(row, "soft", 185.5f, y, 276, 62, new Color(0, 0, 0, .42f));
                Pic(row, "feed", 185.5f, y, 255, 47, Color.white);
                m_Feed[i] = new Feed
                {
                    Row = row.gameObject, By = Pic(row, "person", 82, y, 28, 29, Color.white), Who = Pic(row, "person", 290, y, 28, 29, Color.white),
                    Word = Say(row, bold, 27, 186, y + 9.5f, TextAnchor.UpperCenter, new Color(.96f, .96f, .96f)),
                };
                row.gameObject.SetActive(false);
            }
            for (int i = 0; i < 4; i++)
            {
                m_NameIcons[i] = Pic(r, "friend", 2103.5f, 127.5f + 54 * i, 29, 29, Color.white);
                m_Names[i] = Say(r, middle, 28, 2130, 137 + 54 * i, TextAnchor.UpperLeft, new Color(.96f, .96f, .96f));
            }
            m_Banner = Say(c, bold, 58, 1200, 236, TextAnchor.UpperCenter, Color.white);
            m_Small = Say(c, middle, 32, 1200, 282, TextAnchor.UpperCenter, new Color(1, 1, 1, .92f));
            Dark(m_Banner);
            Dark(m_Small);
        }

        void BuildMoving()
        {
            RectTransform l = m_Sides[6], c = m_Sides[7], r = m_Sides[8];
            Cut a = m_Cuts["arcL"], b = m_Cuts["arcR"];
            Pic(c, "arcL", a.cx, a.cy, a.w, a.h, Gray);
            Pic(c, "arcR", b.cx, b.cy, b.w, b.h, Color.white); // gray in the picture already
            m_ArcL = Fill(Pic(c, "arcL", a.cx, a.cy, a.w, a.h, Color.white));
            m_ArcR = Fill(Pic(c, "arcL", b.cx, b.cy, a.w, a.h, Color.white)); // the white half again, turned over
            m_ArcR.rectTransform.localScale = new Vector3(-1, 1, 1);
            m_ArcR.fillOrigin = (int)Image.OriginHorizontal.Right;
            m_ReticleImage = Own_(2, "reticle");
            m_Reticle = m_ReticleImage.rectTransform;
            Cut s = m_Cuts["splitter"];
            m_BeatImage = Pic(c, "splitter", 1200, 66, s.w, s.h, Color.white);
            m_Beat = m_BeatImage.rectTransform;
            m_Knob = Own_(2, "knob").rectTransform;
            m_View = Pic(l, "view", 0, 0, 124, 124, Color.white).rectTransform;
            for (int i = 0; i < 4; i++) m_Dots[i] = Pic(l, "knob", 0, 0, 12, 12, Ally);
            m_MapSplitter = Pic(l, "splitter", 0, 0, 20, 21, Own).rectTransform;
            m_Me = Pic(l, "knob", 0, 0, 18, 18, Color.white).rectTransform;
            for (int i = 0; i < 4; i++)
            {
                m_Floating[i] = Say(Layer("Name", m_Layer, false), middle, 24, 0, 0, TextAnchor.UpperCenter, Ally);
                m_Floating[i].rectTransform.anchorMin = m_Floating[i].rectTransform.anchorMax = Vector2.zero;
                Dark(m_Floating[i]);
            }

            // ---- where fingers go; larger than the pictures
            MvpButton stick = Press(l, 300, 800, 600, 560, Steer, _ => LetGo());
            stick.Drag = Steer;
            Press(l, 450, 180, 150, 150, _ => { if (game.touch != null) game.touch.OnCrouchSlidePressed(); });
            Press(l, 616, 180, 150, 150, _ => { if (game.touch != null) game.touch.OnJumpPressed(); });
            Press(r, 1950, 180, 150, 150, _ => game.AimOn = !game.AimOn, null, true);
            Press(r, 2240, 425, 150, 150, _ => { if (game.Match.Phase == MatchPhase.Buy) ShowBuy(!m_Buy.activeSelf); else game.WorkHeld = true; }, _ => game.WorkHeld = false);
            Press(r, 1855, 957, 140, 140, _ => game.Battle.Drop(game.Me));
            Press(r, 2009, 957, 140, 140, _ => game.Mine.Sling.Reload());
            Press(r, 2196, 861, 200, 200, e => { if (game.Match.Players[game.Me].Alive) game.FireHeld = true; else game.WatchNext(); }, _ => game.FireHeld = false, true);
            Press(r, 2094, 51, 76, 76, _ => { if (settings != null) settings.Show(!settings.IsOpen); });
        }

        static Image Fill(Image i) { i.type = Image.Type.Filled; i.fillMethod = Image.FillMethod.Horizontal; i.fillAmount = 0; return i; }

        void Steer(PointerEventData e)
        {
            RectTransformUtility.ScreenPointToLocalPointInRectangle((RectTransform)m_Knob.parent, e.position, null, out Vector2 at);
            Vector2 d = Vector2.ClampMagnitude(at - new Vector2(252 - ((RectTransform)m_Knob.parent).pivot.x * Wide, -822), 82);
            m_Knob.anchoredPosition = new Vector2(252, -822) + d;
            if (game.touch != null) game.touch.SetVirtualStickMove(d.magnitude < 9 ? Vector2.zero : d / 82);
        }

        void LetGo()
        {
            m_Knob.anchoredPosition = new Vector2(252, -822);
            if (game.touch != null) game.touch.ReleaseVirtualStick();
        }

        // ---- panels: pick a hero, buy, end of the match

        Image Window(string name, float w, float h, out GameObject g)
        {
            RectTransform layer = Layer(name, m_Root, true);
            g = layer.gameObject;
            Image i = Pic(layer, "white", 0, 0, w, h, Panel);
            i.raycastTarget = true;
            i.rectTransform.anchorMin = i.rectTransform.anchorMax = Vector2.one / 2;
            i.rectTransform.anchoredPosition = Vector2.zero;
            return i;
        }

        Image Choice(Transform parent, float x, float y, float w, float h, string words, int size, Action tap)
        {
            Image i = Pic(parent, "white", x, y, w, h, Idle);
            i.raycastTarget = true;
            i.gameObject.AddComponent<MvpButton>().Down = _ => tap();
            Say(i.transform, middle, size, w / 2, h / 2 + size * .35f, TextAnchor.UpperCenter, Color.white, words);
            return i;
        }

        void BuildPanels()
        {
            Transform w = Window("Start", 1180, 560, out m_Start).transform;
            Say(w, bold, 58, 590, 92, TextAnchor.UpperCenter, Color.white, "PICK YOUR HERO");
            Say(w, middle, 30, 590, 142, TextAnchor.UpperCenter, new Color(1, 1, 1, .7f), "Both teams play the same five. Bots play the other nine.");
            for (int i = 0; i < 5; i++)
            {
                int k = i;
                m_Pick[i] = Choice(w, 150 + 220 * i, 265, 200, 130, game.heroes[i].name, 38, () => { m_Picked = k; Picked(); });
            }
            Choice(w, 590, 446, 420, 110, "START", 48, () => Go(m_Picked, Environment.TickCount)).color = Chosen;
            Picked();

            w = Window("Buy", 1000, 560, out m_Buy).transform;
            Say(w, bold, 46, 40, 72, TextAnchor.UpperLeft, Color.white, "BUY PHASE");
            m_Money = Say(w, bold, 46, 880, 72, TextAnchor.UpperRight, Own);
            Choice(w, 950, 54, 80, 80, "X", 40, () => ShowBuy(false));
            Say(w, middle, 30, 250, 136, TextAnchor.UpperCenter, new Color(1, 1, 1, .7f), "Armor");
            Say(w, middle, 30, 750, 136, TextAnchor.UpperCenter, new Color(1, 1, 1, .7f), "Skills");
            for (int i = 0; i < 2; i++)
            {
                bool full = i == 1;
                m_ArmorBox[i] = Choice(w, 250, 230 + 165 * i, 420, 145, "", 36, () => { game.Match.TapArmor(game.Me, full); ShowMoney(); });
                m_Armor[i] = m_ArmorBox[i].GetComponentInChildren<Text>();
                m_Armor[i].rectTransform.anchoredPosition += new Vector2(0, 20);
                Image no = Choice(w, 750, 230 + 165 * i, 420, 145, "Not in this version", 32, () => { });
                no.color = new Color(.2f, .22f, .27f, .45f);
            }
            Say(w, middle, 28, 500, 528, TextAnchor.UpperCenter, new Color(1, 1, 1, .7f), "Tap a bought item again to sell it. The hand button opens this again.");
            m_Buy.SetActive(false);

            w = Window("End", 900, 440, out m_End).transform;
            m_EndText = Say(w, bold, 64, 450, 150, TextAnchor.UpperCenter, Color.white);
            Choice(w, 450, 320, 420, 110, "PLAY AGAIN", 46, () => game.Again()).color = Chosen;
            m_End.SetActive(false);
        }

        void Picked() { for (int i = 0; i < 5; i++) m_Pick[i].color = i == m_Picked ? Chosen : Idle; }

        public void Go(int hero, int seed)
        {
            if (game.Running) return;
            m_Start.SetActive(false);
            m_Live.SetActive(true);
            game.Begin(hero, seed);
            Branch.Rendering.BranchWebPhone.WarmUp(); // everything is drawn once now, not in the middle of a fight
            game.Match.RoundStarted += NewRound;
            game.Match.PhaseChanged += NewPhase;
            game.Match.RoundEnded += RoundOver;
            game.Match.Eliminated += Tagged;
            game.Hurt += (part, from) => m_Hurt = 1;
            for (int n = 0, i = 0; i < 5; i++)
                if (i != game.Me) { m_Names[n].text = m_Floating[n].text = game.NameOf(i); n++; }
            NewRound();
        }

        public void ShowBuy(bool open)
        {
            m_Buy.SetActive(open);
            if (!open) return;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            ShowMoney();
        }

        void ShowMoney()
        {
            MatchPlayer p = game.Match.Players[game.Me];
            m_Money.text = p.Tansan + " Tansan";
            for (int i = 0; i < 2; i++)
            {
                int price = i == 1 ? KalyeahMatch.FullPrice : KalyeahMatch.LitePrice, armor = i == 1 ? KalyeahMatch.FullArmor : KalyeahMatch.LiteArmor;
                bool bought = p.PaidForArmor == price, can = bought || p.Tansan + p.PaidForArmor >= price && p.ArmorBefore < armor;
                m_ArmorBox[i].color = bought ? Chosen : Idle;
                m_Armor[i].text = (i == 1 ? "Full Armor" : "Lite Armor") + "  +" + armor + "\n" + (bought ? "Bought" : price + " Tansan");
                m_Armor[i].color = can ? Color.white : Off;
            }
        }

        // ---- what happens

        public void Hit(int part, bool gone) { m_Hit = gone ? 1.6f : 1; m_HitColor = gone ? Enemy : part == 2 ? Own : Color.white; }

        void Tell(string large, string small, float time) { m_Banner.text = large; m_Small.text = small; m_BannerFor = time; }

        void NewRound()
        {
            Array.Clear(m_Tagged, 0, 10);
            m_Tags.Clear();
            game.AimOn = false;
            KalyeahMatch m = game.Match;
            bool breaks = m.IsBreaker(game.Me);
            Tell(m.SuddenDeath ? "SUDDEN DEATH" : m.Overtime ? "OVERTIME" : "ROUND " + m.Round,
                breaks ? "You are a Breaker. Plant the Splitter at a Bridge." : "You are a Keeper. Guard the Bridges.", 6);
            for (int i = 0; i < 4; i++) m_Was[i] = false;
            m_LastScore = -1;
            ShowBuy(true);
        }

        void NewPhase()
        {
            MatchPhase p = game.Match.Phase;
            if (p != MatchPhase.Buy) ShowBuy(false);
            if (p == MatchPhase.Action) Tell("GO", "", 1.5f);
            if (p == MatchPhase.Planted) Tell("SPLITTER PLANTED", game.Match.IsBreaker(game.Me) ? "Guard it until the Bridge cracks." : "Find it and hold the hand to pull it out.", 3.5f);
            m_LastTime = -1;
        }

        void RoundOver(RoundEnd how, int winner)
        {
            bool won = winner == game.Me / 5;
            string why = how == RoundEnd.BridgeCracked ? "The Bridge cracked." : how == RoundEnd.Pulled ? "The Splitter was pulled." : how == RoundEnd.TimeUp ? "Time is up." :
                how == RoundEnd.KeepersOut ? "All Keepers are out." : "All Breakers are out.";
            Tell(won ? "ROUND WON" : "ROUND LOST", why, 6);
            m_LastScore = -1;
            if (game.Match.Winner < 0) return;
            m_End.SetActive(true);
            m_EndText.text = won ? "YOUR TEAM WINS" : "THE OTHER TEAM WINS";
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
        }

        void Tagged(int who, int by)
        {
            if (by < 0) return;
            m_Tags.Insert(0, (by, who, ++m_Tagged[by], Time.time + FeedTime));
            if (m_Tags.Count > 3) m_Tags.RemoveAt(3);
            ShowFeed();
        }

        Color Side(int i) => i == game.Me ? Own : i / 5 == game.Me / 5 ? Ally : Enemy;

        void ShowFeed()
        {
            for (int i = 0; i < 3; i++)
            {
                bool on = i < m_Tags.Count;
                if (m_Feed[i].Row.activeSelf != on) m_Feed[i].Row.SetActive(on);
                if (!on) continue;
                m_Feed[i].By.color = Side(m_Tags[i].by);
                m_Feed[i].Who.color = Side(m_Tags[i].who);
                m_Feed[i].Word.text = Words[Mathf.Min(m_Tags[i].count, 5)];
            }
        }

        // ---- every frame

        void Update()
        {
            if (m_Size.x != Screen.width || m_Size.y != Screen.height || m_Safe != Screen.safeArea) Fit();
            if (!game.Running) return;
            KalyeahMatch m = game.Match;
            Keyboard k = Keyboard.current;
            Mouse mouse = Mouse.current;
            if (k != null && k.bKey.wasPressedThisFrame && m.Phase == MatchPhase.Buy) ShowBuy(!m_Buy.activeSelf);
            if (mouse != null && mouse.leftButton.wasPressedThisFrame && !Application.isMobilePlatform && Cursor.lockState != CursorLockMode.Locked && !PanelOpen
                && EventSystem.current != null && !EventSystem.current.IsPointerOverGameObject())
                Cursor.lockState = CursorLockMode.Locked; // a click into the game takes the mouse, Escape gives it back

            float dt = Time.deltaTime;
            if (m_Tags.Count > 0 && m_Tags[m_Tags.Count - 1].until < Time.time) { m_Tags.RemoveAt(m_Tags.Count - 1); ShowFeed(); }
            if (m_BannerFor > 0 && (m_BannerFor -= dt) <= 0) m_Banner.text = m_Small.text = "";
            bool alive = m.Players[game.Me].Alive;
            if (!alive && m_BannerFor <= 0 && game.Watched != game.Me) Tell("", "You are out. Watching " + game.NameOf(game.Watched) + ".", 1);

            // top: after a plant the beating Splitter stands where the time was
            bool planted = m.Phase == MatchPhase.Planted;
            if (m_BeatImage.enabled != planted) m_BeatImage.enabled = planted;
            if (planted)
            {
                float p = MvpGame.Pulse(m.TimeLeft);
                m_Beat.localScale = Vector3.one * (1 + .32f * p);
                m_BeatImage.color = Color.Lerp(Color.white, Enemy, p);
            }
            int time = planted ? -2 : Mathf.CeilToInt(Mathf.Max(0, m.TimeLeft));
            if (time != m_LastTime) { m_LastTime = time; m_Timer.text = planted ? "" : $"{time / 60:00}:{time % 60:00}"; }
            int us = game.Me / 5, score = m.Score[us] * 100 + m.Score[1 - us];
            if (score != m_LastScore) { m_LastScore = score; m_ScoreL.text = m.Score[us].ToString(); m_ScoreR.text = m.Score[1 - us].ToString(); }

            // bottom and middle show the one that is watched
            MatchPlayer me = m.Players[game.Watched];
            FighterState f = game.Battle.Fighters[game.Watched];
            if (me.Health != m_LastHealth) { m_LastHealth = me.Health; m_Health.text = me.Health.ToString(); }
            if (me.Armor != m_LastArmor) { m_LastArmor = me.Armor; m_Shield.text = me.Armor.ToString(); }
            if (m_Buy.activeSelf && me.Tansan != m_LastMoney) { m_LastMoney = me.Tansan; ShowMoney(); }
            if (m_Hurt >= 0) { m_Hurt = m_Hurt == 0 ? -1 : Mathf.Max(0, m_Hurt - dt * 2.2f); m_Health.color = Color.Lerp(Color.white, Enemy, m_Hurt); }
            if (f.Sling.Ammo != m_LastAmmo) { m_LastAmmo = f.Sling.Ammo; m_Ammo.text = $"{m_LastAmmo} <color=#FFFFFF55>/ {Sling.Pouch}</color>"; }

            // the two halves under the crosshair: how far the band is drawn, or the reload, or the work at the Splitter
            bool works = m.Worker == game.Watched;
            Sling s = f.Sling;
            float full = works ? m.Work / (planted ? KalyeahMatch.PullTime : KalyeahMatch.PlantTime) : s.Phase == SlingPhase.Raise ? s.T / Sling.RaiseTime :
                s.Phase == SlingPhase.Drawn ? 1 : s.Phase == SlingPhase.After ? s.T / Sling.CycleTime : s.Phase == SlingPhase.Reload ? s.T / Sling.ReloadTime : 0;
            m_ArcL.fillAmount = Mathf.Clamp01(full * 2);
            m_ArcR.fillAmount = Mathf.Clamp01(full * 2 - 1);
            m_Hit = Mathf.Max(0, m_Hit - dt * 4);
            m_Reticle.localScale = Vector3.one * (1 + .35f * m_Hit);
            m_ReticleImage.color = Color.Lerp(Color.white, m_HitColor, m_Hit * 2);

            // buttons that can do nothing now are dim
            Dim(m_Hand, alive && (m.Phase == MatchPhase.Buy || game.Battle.CanPlant(game.Me) || game.Battle.CanPull(game.Me)));
            Dim(m_Drop, alive && m.Carrier == game.Me);
            Color aim = game.AimOn ? Own : Color.white;
            if (m_Aim.color != aim) m_Aim.color = aim;

            ShowMap(f);
        }

        void LateUpdate() { if (game.Running) ShowNames(game.Match); }

        static void Dim(Image i, bool on) { Color c = on ? Color.white : Off; if (i.color != c) i.color = c; }

        static Vector2 OnMap(Vector3 p) => new Vector2(MapX + p.x * MapScale, -(MapY - p.z * MapScale));

        void ShowMap(FighterState f)
        {
            m_Me.anchoredPosition = m_View.anchoredPosition = OnMap(f.Pos);
            m_View.localRotation = Quaternion.Euler(0, 0, -(game.Watched == game.Me ? game.rig.Yaw : f.Yaw));
            KalyeahMatch m = game.Match;
            for (int n = 0, i = 0; i < 5; i++)
            {
                if (i == game.Me) continue;
                bool on = m.Players[i].Alive && i != game.Watched;
                if (m_Dots[n].enabled != on) m_Dots[n].enabled = on;
                if (on) m_Dots[n].rectTransform.anchoredPosition = OnMap(game.Battle.Fighters[i].Pos);
                n++;
            }
            bool show = m.IsBreaker(game.Me) && m.Splitter != SplitterState.Cracked && !(m.Splitter == SplitterState.Carried && m.Carrier == game.Watched);
            if (m_MapSplitter.gameObject.activeSelf != show) m_MapSplitter.gameObject.SetActive(show);
            if (show) m_MapSplitter.anchoredPosition = OnMap(game.Battle.SplitterPos) + (m.Splitter == SplitterState.Carried ? new Vector2(0, 14) : Vector2.zero);
            if ((m_ZoneTick -= Time.deltaTime) > 0) return;
            m_ZoneTick = .25f;
            string zone = game.Battle.Nav.ZoneName(f.Pos);
            if (zone != m_LastZone && !string.IsNullOrEmpty(zone)) m_Zone.text = m_LastZone = zone;
        }

        public void ShowNames(KalyeahMatch m)
        {
            Camera cam = Camera.main;
            float scale = m_Root.GetComponent<Canvas>().scaleFactor;
            for (int n = 0, i = 0; i < 5; i++)
            {
                if (i == game.Me) continue;
                bool alive = m.Players[i].Alive;
                if (alive != m_Was[n])
                {
                    m_Was[n] = alive;
                    m_NameIcons[n].color = alive ? Ally : Off;
                    m_Names[n].color = alive ? new Color(.96f, .96f, .96f) : Off;
                }
                Vector3 at = cam.WorldToScreenPoint(game.View(i).Root.position + Vector3.up * 1.52f);
                bool on = alive && at.z > 1.5f && i != game.Watched;
                if (m_Floating[n].enabled != on) m_Floating[n].enabled = on;
                if (on) m_Floating[n].rectTransform.anchoredPosition = new Vector2(at.x / scale, at.y / scale + 20);
                n++;
            }
        }
    }
}
