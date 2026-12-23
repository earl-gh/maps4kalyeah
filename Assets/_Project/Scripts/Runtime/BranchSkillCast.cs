using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Branch.Gameplay
{
    /// <summary>
    /// The two ways to aim a skill at a place.
    /// Map view, after Brimstone's Sky Smoke in VALORANT: a map opens round the hero with the reach of the skill drawn on it. Up to three taps
    /// set marks, a tap on a mark takes it away, Cast drops them all and each lands a second later. A mark is as wide as the real smoke.
    /// Far view, after the area ultimates of Marvel Rivals: the camera pulls back and up while the hero aims a circle on the ground,
    /// and stays out until the skill has landed. The fire button casts on release, so a drag on it still aims.
    /// The hero can walk in both.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchSkillCast : MonoBehaviour
    {
        public enum View { None, Map, Far }

        public static event Action<int> OnCast; // the slot whose skill went off

        [Header("References")]
        public DeadlockHeroController hero;
        public DeadlockCameraRig rig;
        public Font font;
        public Texture mapTexture;
        public float mapWorldHalfExtent = 48f;

        [Header("Map view")]
        public int mostMarks = 3;
        public float mapReach = 27f;
        public float mapShows = 31f;
        public float landingDelay = 1.0f;
        public float smokeDiameter = 8.2f, smokeHeight = 3.5f, smokeSeconds = 15f;

        [Header("Far view")]
        public float areaReach = 17f;
        public float areaDiameter = 16f, areaHeight = 3.4f, areaSeconds = 12f;
        public float areaDelay = 0.35f;

        private const float MapSide = 780f;
        private static readonly Color Ivory = new Color(0.96f, 0.94f, 0.88f, 1f), Teal = new Color(0.35f, 0.86f, 0.84f, 1f), Dark = new Color(0.07f, 0.09f, 0.13f, 0.94f);

        private readonly List<Vector3> _marks = new List<Vector3>();
        private readonly List<Image> _markViews = new List<Image>();
        private GameObject _mapUi, _farUi;
        private RawImage _map;
        private RectTransform _arrow;
        private Image _castButton;
        private Text _count;
        private Sprite _disc, _ring;
        private Transform _circle;
        private LineRenderer _edge;
        private MeshRenderer _fill;
        private int _slot;
        private bool _landing;

        public View Now { get; private set; }
        public int MarkCount => _marks.Count;
        public Vector3 AimPoint { get; private set; }
        public bool CanCastHere { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => OnCast = null;

        /// <summary>Opens the view of a skill. The same button closes it again.</summary>
        public void Toggle(View view, int slot)
        {
            if (Now == view)
            {
                Cancel();
                return;
            }
            Cancel();
            if (_landing || (hero != null && hero.IsBuyPhaseMovementLocked))
                return;
            _slot = slot;
            Now = view;
            if (view == View.Map)
                OpenMap();
            else
                OpenFar();
        }

        public void Cancel()
        {
            if (_landing)
                return;
            Close();
        }

        private void Close()
        {
            Now = View.None;
            _marks.Clear();
            if (_mapUi != null) _mapUi.SetActive(false);
            if (_farUi != null) _farUi.SetActive(false);
            if (_circle != null) _circle.gameObject.SetActive(false);
            if (rig != null) rig.SetFarView(false);
        }

        /// <summary>Casts what is aimed at now. True when a skill went off.</summary>
        public bool Confirm()
        {
            if (Now == View.Map && _marks.Count > 0)
            {
                foreach (Vector3 at in _marks)
                    StartCoroutine(Drop(at));
                OnCast?.Invoke(_slot);
                Close();
                return true;
            }
            if (Now == View.Far && CanCastHere && !_landing)
            {
                StartCoroutine(Land(AimPoint));
                OnCast?.Invoke(_slot);
                return true;
            }
            return false;
        }

        private IEnumerator Drop(Vector3 at)
        {
            Transform mark = Ring("Smoke_Landing", smokeDiameter * 0.5f, out LineRenderer line, out _);
            Lay(mark, line, at, smokeDiameter * 0.5f);
            DeadlockHeroController.EmitTacticalAudio(at, 24f, "SmokeIncoming");
            yield return new WaitForSeconds(landingDelay);
            BranchTacticalSmoke.SpawnSmoke(at, smokeSeconds, smokeDiameter, smokeHeight);
            DeadlockHeroController.EmitTacticalAudio(at, 28f, "SmokeBloom");
            foreach (Renderer r in mark.GetComponentsInChildren<Renderer>())
                Destroy(r.sharedMaterial);
            Destroy(mark.GetComponentInChildren<MeshFilter>().sharedMesh);
            Destroy(mark.gameObject);
        }

        private IEnumerator Land(Vector3 at)
        {
            _landing = true;
            yield return new WaitForSeconds(areaDelay);
            BranchTacticalSmoke.SpawnSmoke(at, areaSeconds, areaDiameter, areaHeight);
            DeadlockHeroController.EmitTacticalAudio(at, 40f, "Ultimate");
            yield return new WaitForSeconds(0.35f); // the camera stays out long enough to see it land
            _landing = false;
            Close();
        }

        private void OnDisable()
        {
            _landing = false;
            Close();
        }

        private void LateUpdate()
        {
            if (Now == View.Map)
                DrawMap();
            else if (Now == View.Far && !_landing)
                AimFar();
        }

        // Map view -----------------------------------------------------------------

        private void OpenMap()
        {
            if (_mapUi == null)
                BuildMap();
            _mapUi.SetActive(true);
            DrawMap();
        }

        private float PixelsPerMetre => MapSide * 0.5f / mapShows;

        private void DrawMap()
        {
            Vector3 me = hero.transform.position;
            float whole = 2f * mapWorldHalfExtent;
            _map.uvRect = new Rect((me.x - mapShows + mapWorldHalfExtent) / whole, (me.z - mapShows + mapWorldHalfExtent) / whole, 2f * mapShows / whole, 2f * mapShows / whole);
            _arrow.localRotation = Quaternion.Euler(0f, 0f, -(rig != null ? rig.Yaw : 0f));
            for (int i = 0; i < _markViews.Count; i++)
            {
                bool on = i < _marks.Count;
                if (_markViews[i].gameObject.activeSelf != on)
                    _markViews[i].gameObject.SetActive(on);
                if (on)
                    _markViews[i].rectTransform.anchoredPosition = new Vector2(_marks[i].x - me.x, _marks[i].z - me.z) * PixelsPerMetre;
            }
            _castButton.color = _marks.Count > 0 ? new Color(0.13f, 0.56f, 0.58f, 1f) : new Color(0.20f, 0.24f, 0.31f, 0.9f);
            string left = _marks.Count == 0 ? "Tap the map" : "Cast " + _marks.Count;
            if (_count.text != left)
                _count.text = left;
        }

        private void TapMap(PointerEventData tap)
        {
            if (RectTransformUtility.ScreenPointToLocalPointInRectangle(_map.rectTransform, tap.position, tap.pressEventCamera, out Vector2 p))
                Mark(hero.transform.position + new Vector3(p.x, 0f, p.y) / PixelsPerMetre);
        }

        /// <summary>Sets a mark at a place of the world, or takes away the one that is there already.</summary>
        public void Mark(Vector3 at)
        {
            if (Now != View.Map)
                return;
            for (int i = 0; i < _marks.Count; i++)
                if (Flat(_marks[i] - at).magnitude < smokeDiameter * 0.45f)
                {
                    _marks.RemoveAt(i);
                    return;
                }
            if (_marks.Count >= mostMarks)
                return;
            Vector3 way = Vector3.ClampMagnitude(Flat(at - hero.transform.position), mapReach);
            _marks.Add(Ground(hero.transform.position + way, hero.transform.position.y));
        }

        private static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0f, v.z);

        /// <summary>The floor under a spot of the map: the one nearest to the hero's own height, so a bridge over a street works from both.</summary>
        private static Vector3 Ground(Vector3 at, float height)
        {
            float best = float.MaxValue;
            Vector3 found = new Vector3(at.x, height, at.z);
            foreach (RaycastHit hit in Physics.RaycastAll(new Vector3(at.x, height + 9f, at.z), Vector3.down, 16f, 1 << 0, QueryTriggerInteraction.Ignore))
                if (hit.normal.y > 0.6f && Mathf.Abs(hit.point.y - height) < best)
                {
                    best = Mathf.Abs(hit.point.y - height);
                    found = hit.point;
                }
            return found;
        }

        // Far view -----------------------------------------------------------------

        private void OpenFar()
        {
            if (_farUi == null)
                BuildFar();
            _farUi.SetActive(true);
            if (_circle == null)
                _circle = Ring("Skill_Circle", areaDiameter * 0.5f, out _edge, out _fill);
            _circle.gameObject.SetActive(true);
            rig.SetFarView(true);
            AimFar();
        }

        private void AimFar()
        {
            Vector3 me = hero.transform.position, eye = rig.ActiveCameraWorldPos, look = rig.ActiveCameraForward;
            int solid = DeadlockCameraRig.BuildCameraCollisionMask();
            Vector3 aim;
            // The look starts beside the hero, so nothing behind them can catch it.
            Vector3 from = eye + look * Mathf.Max(0f, Vector3.Dot(me - eye, look));
            if (Physics.Raycast(from, look, out RaycastHit hit, 60f, solid, QueryTriggerInteraction.Ignore))
                aim = hit.point + Flat(hit.normal) * 0.3f; // against a wall the circle lies at its foot
            else
                aim = from + look * 60f;
            Vector3 way = Vector3.ClampMagnitude(Flat(aim - me), areaReach);
            AimPoint = Ground(me + way, aim.y > me.y + 1.5f && way.magnitude < areaReach ? aim.y : me.y);
            CanCastHere = !Physics.Linecast(me + Vector3.up * 1.6f, AimPoint + Vector3.up * 1.2f, solid, QueryTriggerInteraction.Ignore);
            Lay(_circle, _edge, AimPoint, areaDiameter * 0.5f);
            Color c = CanCastHere ? new Color(0.45f, 0.95f, 0.90f, 1f) : new Color(1f, 0.45f, 0.35f, 1f);
            _edge.startColor = _edge.endColor = c;
            _fill.sharedMaterial.color = new Color(c.r, c.g, c.b, 0.20f);
        }

        private const int Points = 40;

        private Transform Ring(string title, float radius, out LineRenderer line, out MeshRenderer fill)
        {
            var go = new GameObject(title);
            line = go.AddComponent<LineRenderer>();
            line.sharedMaterial = new Material(Shader.Find("Sprites/Default"));
            line.loop = true;
            line.positionCount = Points;
            line.widthMultiplier = 0.14f;
            line.alignment = LineAlignment.TransformZ;
            line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            line.startColor = line.endColor = Teal;
            go.transform.rotation = Quaternion.LookRotation(Vector3.down, Vector3.forward);

            var disc = new GameObject("Fill");
            disc.transform.SetParent(go.transform, false);
            var mesh = new Mesh { name = title };
            var at = new Vector3[Points + 1];
            var tri = new int[Points * 3];
            for (int i = 0; i < Points; i++)
            {
                float a = i * Mathf.PI * 2f / Points;
                at[i + 1] = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f) * radius;
                tri[i * 3 + 1] = i + 1;
                tri[i * 3 + 2] = (i + 1) % Points + 1;
            }
            mesh.vertices = at;
            mesh.triangles = tri;
            var white = new Color[at.Length];
            for (int i = 0; i < white.Length; i++) white[i] = Color.white; // the sprite shader multiplies by it
            mesh.colors = white;
            disc.AddComponent<MeshFilter>().sharedMesh = mesh;
            fill = disc.AddComponent<MeshRenderer>();
            fill.sharedMaterial = new Material(line.sharedMaterial) { color = new Color(0.35f, 0.86f, 0.84f, 0.2f) };
            fill.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go.transform;
        }

        /// <summary>Lays the circle on the ground. Its edge follows steps and kerbs.</summary>
        private static void Lay(Transform circle, LineRenderer line, Vector3 at, float radius)
        {
            circle.position = at + Vector3.up * 0.07f;
            for (int i = 0; i < Points; i++)
            {
                float a = i * Mathf.PI * 2f / Points;
                Vector3 p = at + new Vector3(Mathf.Cos(a) * radius, 0f, Mathf.Sin(a) * radius);
                if (Physics.Raycast(p + Vector3.up * 1.2f, Vector3.down, out RaycastHit hit, 2.4f, 1 << 0, QueryTriggerInteraction.Ignore))
                    p = hit.point;
                line.SetPosition(i, p + Vector3.up * 0.08f);
            }
        }

        // Screens ------------------------------------------------------------------

        private RectTransform Screen_(string title, int order)
        {
            var root = new GameObject(title);
            root.transform.SetParent(transform, false);
            var canvas = root.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            var scaler = root.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 864f);
            scaler.matchWidthOrHeight = 0.5f;
            root.AddComponent<GraphicRaycaster>();
            return (RectTransform)root.transform;
        }

        private void BuildMap()
        {
            RectTransform root = Screen_("BRANCH_MapView_Canvas", 60);
            _mapUi = root.gameObject;
            _disc = Round(false);
            _ring = Round(true);
            Image frame = Box("Frame", root, Vector2.zero, new Vector2(MapSide + 16f, MapSide + 16f), Dark, null);
            var go = new GameObject("Map");
            go.transform.SetParent(frame.transform, false);
            _map = go.AddComponent<RawImage>();
            _map.texture = mapTexture;
            _map.rectTransform.sizeDelta = new Vector2(MapSide, MapSide);
            go.AddComponent<RectMask2D>();
            var tap = go.AddComponent<EventTrigger>();
            On(tap, EventTriggerType.PointerClick, e => { if (e is PointerEventData p) TapMap(p); });

            float reach = 2f * mapReach * PixelsPerMetre;
            Box("Reach", go.transform, Vector2.zero, new Vector2(reach, reach), new Color(0.35f, 0.86f, 0.84f, 0.9f), _ring);
            for (int i = 0; i < mostMarks; i++)
            {
                float wide = smokeDiameter * PixelsPerMetre;
                Image m = Box("Mark", go.transform, Vector2.zero, new Vector2(wide, wide), new Color(0.62f, 0.78f, 0.95f, 0.72f), _disc);
                Box("Edge", m.transform, Vector2.zero, new Vector2(wide, wide), Color.white, _ring);
                Label(m.transform, (i + 1).ToString(), 34, Vector2.zero, wide);
                m.gameObject.SetActive(false);
                _markViews.Add(m);
            }
            _arrow = Box("Me", go.transform, Vector2.zero, new Vector2(24f, 24f), Teal, _disc).rectTransform;
            Box("Nose", _arrow, new Vector2(0f, 19f), new Vector2(7f, 18f), Teal, null);

            _castButton = Button("Btn_CastSmokes", root, new Vector2(566f, -70f), new Vector2(250f, 110f), () => Confirm(), out _count);
            Button("Btn_CancelMap", root, new Vector2(566f, 70f), new Vector2(250f, 88f), Cancel, out Text no);
            no.text = "Cancel";
        }

        private void BuildFar()
        {
            RectTransform root = Screen_("BRANCH_FarView_Canvas", 60);
            _farUi = root.gameObject;
            Label(root, "Drag to aim. Let go of the fire button to cast.", 26, new Vector2(0f, 300f), 900f);
            Button("Btn_CancelFar", root, new Vector2(0f, -330f), new Vector2(230f, 84f), Cancel, out Text no);
            no.text = "Cancel";
        }

        private Image Button(string title, Transform parent, Vector2 at, Vector2 size, Action action, out Text label)
        {
            Image box = Box(title, parent, at, size, new Color(0.20f, 0.24f, 0.31f, 0.95f), null);
            box.raycastTarget = true;
            On(box.gameObject.AddComponent<EventTrigger>(), EventTriggerType.PointerClick, _ => action());
            label = Label(box.transform, string.Empty, 30, Vector2.zero, size.x);
            return box;
        }

        private static void On(EventTrigger trigger, EventTriggerType type, UnityEngine.Events.UnityAction<BaseEventData> action)
        {
            var entry = new EventTrigger.Entry { eventID = type };
            entry.callback.AddListener(action);
            trigger.triggers.Add(entry);
        }

        private static Image Box(string title, Transform parent, Vector2 at, Vector2 size, Color colour, Sprite sprite)
        {
            var go = new GameObject(title);
            go.transform.SetParent(parent, false);
            var image = go.AddComponent<Image>();
            image.sprite = sprite;
            image.color = colour;
            image.raycastTarget = false;
            image.rectTransform.anchoredPosition = at;
            image.rectTransform.sizeDelta = size;
            return image;
        }

        private Text Label(Transform parent, string words, int size, Vector2 at, float wide)
        {
            var go = new GameObject("Label");
            go.transform.SetParent(parent, false);
            var text = go.AddComponent<Text>();
            text.font = font != null ? font : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.fontSize = size;
            text.alignment = TextAnchor.MiddleCenter;
            text.color = Ivory;
            text.raycastTarget = false;
            text.text = words;
            text.rectTransform.anchoredPosition = at;
            text.rectTransform.sizeDelta = new Vector2(wide, size * 1.8f);
            return text;
        }

        /// <summary>A soft-edged disc or ring, made here so the HUD needs no new picture.</summary>
        private static Sprite Round(bool hollow)
        {
            const int Side = 256;
            var picture = new Texture2D(Side, Side, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            var c = new Color32[Side * Side];
            for (int i = 0; i < c.Length; i++)
            {
                float d = new Vector2(i % Side - Side / 2 + 0.5f, i / Side - Side / 2 + 0.5f).magnitude;
                float a = Mathf.Clamp01(Side / 2 - 1.5f - d);
                if (hollow)
                    a *= Mathf.Clamp01(d - (Side / 2 - 5f));
                c[i] = new Color32(255, 255, 255, (byte)(a * 255f));
            }
            picture.SetPixels32(c);
            picture.Apply(false, true);
            return Sprite.Create(picture, new Rect(0, 0, Side, Side), Vector2.one * 0.5f, 100f);
        }
    }
}
