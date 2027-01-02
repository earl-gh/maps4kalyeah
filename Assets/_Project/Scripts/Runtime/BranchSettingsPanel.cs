using UnityEngine;
using UnityEngine.UI;

namespace Branch.Gameplay
{
    /// <summary>
    /// Settings: camera shoulder (Left or Right) and reduced camera motion. Opens with the menu button.
    /// A shoulder change made during a live round waits for the next round.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BranchSettingsPanel : MonoBehaviour
    {
        private static readonly Color Panel = new Color(0.07f, 0.09f, 0.13f, 0.94f);
        private static readonly Color Idle = new Color(0.20f, 0.24f, 0.31f, 1f);
        private static readonly Color Chosen = new Color(0.13f, 0.56f, 0.58f, 1f);
        private static readonly Color Ivory = new Color(0.96f, 0.94f, 0.88f, 1f);

        public Font font;
        [Tooltip("Off where the HUD has its own button for this window.")]
        public bool ownButton = true;

        private GameObject m_Window;
        private Image m_Left, m_Right, m_Motion;
        private Text m_MotionLabel, m_Speed;

        public bool IsOpen => m_Window != null && m_Window.activeSelf;

        private void Awake()
        {
            if (font == null)
                font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            Build();
            Show(false);
        }

        public void Show(bool open)
        {
            m_Window.SetActive(open);
            if (open && Cursor.lockState == CursorLockMode.Locked)
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }
            Refresh();
        }

        private void Update()
        {
            if (IsOpen && m_Speed.text != Rendering.BranchWebPhone.Readout)
                m_Speed.text = Rendering.BranchWebPhone.Readout;
        }

        private void Refresh()
        {
            bool right = BranchPlayerSettings.RightShoulder;
            m_Left.color = right ? Idle : Chosen;
            m_Right.color = right ? Chosen : Idle;
            m_Motion.color = BranchPlayerSettings.ReducedCameraMotion ? Chosen : Idle;
            m_MotionLabel.text = BranchPlayerSettings.ReducedCameraMotion ? "Reduced camera motion: On" : "Reduced camera motion: Off";
        }

        private void Build()
        {
            var root = new GameObject("BRANCH_Settings_Canvas");
            root.transform.SetParent(transform, false);
            var canvas = root.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 80;
            var scaler = root.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 864f);
            scaler.matchWidthOrHeight = 0.5f;
            root.AddComponent<GraphicRaycaster>();

            if (ownButton)
                MenuButton(root.transform);

            Image window = Box("Window", root.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(760f, 470f), Panel);
            m_Window = window.gameObject;
            Label(window.transform, "Settings", 40, new Vector2(0f, 180f));
            Label(window.transform, "Camera shoulder", 26, new Vector2(0f, 112f));
            m_Left = Choice(window.transform, "Left", new Vector2(-170f, 48f), 300f, () => BranchPlayerSettings.RightShoulder = false);
            m_Right = Choice(window.transform, "Right", new Vector2(170f, 48f), 300f, () => BranchPlayerSettings.RightShoulder = true);
            Label(window.transform, "A change during a round starts next round.", 20, new Vector2(0f, -14f));
            m_Motion = Choice(window.transform, string.Empty, new Vector2(0f, -80f), 640f, () => BranchPlayerSettings.ReducedCameraMotion = !BranchPlayerSettings.ReducedCameraMotion);
            m_MotionLabel = m_Motion.GetComponentInChildren<Text>();
            m_Speed = Label(window.transform, string.Empty, 20, new Vector2(0f, 146f));
            Choice(window.transform, "Close", new Vector2(0f, -178f), 300f, () => Show(false));
        }

        private void MenuButton(Transform root)
        {
            // Menu button: three bars, 80 units wide so a thumb can hit it, inside the notch-safe area.
            Rect safe = Screen.safeArea;
            float inset = Screen.width > 0 ? (Screen.width - safe.xMax) / Screen.width * 1920f : 0f;
            Image menu = Box("Btn_Settings", root, new Vector2(1f, 1f), new Vector2(-60f - inset, -56f), new Vector2(80f, 80f), new Color(0.07f, 0.09f, 0.13f, 0.55f));
            for (int i = -1; i <= 1; i++)
                Box("Bar", menu.transform, new Vector2(0.5f, 0.5f), new Vector2(0f, i * 13f), new Vector2(38f, 5f), Ivory).raycastTarget = false;
            Click(menu, () => Show(!IsOpen));
        }

        private Image Choice(Transform parent, string text, Vector2 at, float width, UnityEngine.Events.UnityAction action)
        {
            Image box = Box("Btn_" + text, parent, new Vector2(0.5f, 0.5f), at, new Vector2(width, 76f), Idle);
            Label(box.transform, text, 26, Vector2.zero);
            Click(box, () => { action(); Refresh(); });
            return box;
        }

        private static void Click(Image box, UnityEngine.Events.UnityAction action)
        {
            var button = box.gameObject.AddComponent<Button>();
            button.targetGraphic = box;
            button.navigation = new Navigation { mode = Navigation.Mode.None };
            button.onClick.AddListener(action);
        }

        private static Image Box(string name, Transform parent, Vector2 anchor, Vector2 at, Vector2 size, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var image = go.AddComponent<Image>();
            image.color = color;
            RectTransform rt = image.rectTransform;
            rt.anchorMin = rt.anchorMax = anchor;
            rt.anchoredPosition = at;
            rt.sizeDelta = size;
            return image;
        }

        private Text Label(Transform parent, string content, int size, Vector2 at)
        {
            var go = new GameObject("Label");
            go.transform.SetParent(parent, false);
            var text = go.AddComponent<Text>();
            text.font = font;
            text.fontSize = size;
            text.alignment = TextAnchor.MiddleCenter;
            text.color = Ivory;
            text.raycastTarget = false;
            text.text = content;
            text.rectTransform.anchoredPosition = at;
            text.rectTransform.sizeDelta = new Vector2(700f, 60f);
            return text;
        }
    }
}
