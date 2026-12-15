using System;
using System.Collections;
using FarmFuryArcade.Core;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace FarmFuryArcade.UI
{
    /// <summary>
    /// The neutral age screen (mixed audience, 1.0.3, 2026-12-15; same design as Cannonfire's after Google Play rejected
    /// Cannonfire 1.0.1 as 13+ for a listing that appeals to children). It asks for a year of birth without saying what
    /// any answer unlocks, starts blank (no pre-filled adult year) and has no skip. The answer is stored
    /// (<see cref="BirthYearKey"/>) and passed to <see cref="AdManager.SetAudience"/> on every launch; a player who may be
    /// under 13 gets child-directed ads and no consent / tracking prompts.
    ///
    /// Self-contained: it starts itself after the first scene loads (no scene wiring) and builds its own top-most canvas.
    /// Nothing happens when AdManager.ageGate is off.
    /// </summary>
    public class AgeGateScreen : MonoBehaviour
    {
        public const string BirthYearKey = "FFA_BirthYear";
        public const int AgeOfConsent = 13;
        private const int OldestYearSpan = 100;
        private const string FontPath = "Fonts & Materials/Bangers SDF";

        private static readonly Color Gold = new(1f, 0.84f, 0.25f, 1f);
        private static readonly Color Wood = new(0.62f, 0.38f, 0.17f, 1f);

        private TextMeshProUGUI _year;
        private Button _confirm;
        private int _value;   // 0 = nothing picked yet

        private static int ThisYear => DateTime.Now.Year;

        /// <summary>With only the year known, someone turning 13 later this year is still 12: the boundary year counts
        /// as a child.</summary>
        public static bool IsChild(int birthYear) => ThisYear - birthYear <= AgeOfConsent;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            var go = new GameObject("AgeGate");
            DontDestroyOnLoad(go);
            go.AddComponent<AgeGateScreen>();
        }

        private IEnumerator Start()
        {
            // AdManager lives in Game.unity; give it a moment if it isn't up yet.
            float giveUp = Time.realtimeSinceStartup + 5f;
            while (AdManager.Instance == null && Time.realtimeSinceStartup < giveUp) yield return null;
            var ads = AdManager.Instance;
            if (ads == null || !ads.AgeGate) { Destroy(gameObject); yield break; }

            int stored = PlayerPrefs.GetInt(BirthYearKey, 0);
            if (stored != 0)
            {
                ads.SetAudience(IsChild(stored));
                Destroy(gameObject);
                yield break;
            }
            Build();
        }

        private void Build()
        {
            var font = Resources.Load<TMP_FontAsset>(FontPath);

            var canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 32000;   // over every other canvas
            var scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 1f;
            gameObject.AddComponent<GraphicRaycaster>();

            var dim = NewRect("Backdrop", transform);
            dim.anchorMin = Vector2.zero; dim.anchorMax = Vector2.one; dim.offsetMin = dim.offsetMax = Vector2.zero;
            dim.gameObject.AddComponent<Image>().color = new Color(0.05f, 0.03f, 0.02f, 0.92f);   // blocks taps behind

            var question = Label(dim, "Question", "What year were you born?", 84, Gold, font);
            Place(question.rectTransform, new Vector2(0f, 250f), new Vector2(1500f, 120f));

            var box = NewRect("YearBox", dim);
            box.gameObject.AddComponent<Image>().color = new Color(0f, 0f, 0f, 0.6f);
            Place(box, new Vector2(0f, 60f), new Vector2(420f, 170f));
            _year = Label(box, "Year", "", 120, Color.white, font);
            Place(_year.rectTransform, Vector2.zero, new Vector2(420f, 170f));

            Step(dim, "<<", -10, -560f, font);
            Step(dim, "<", -1, -330f, font);
            Step(dim, ">", 1, 330f, font);
            Step(dim, ">>", 10, 560f, font);

            _confirm = MakeButton(dim, "OK", 64, font, Confirm);
            Place((RectTransform)_confirm.transform, new Vector2(0f, -170f), new Vector2(320f, 120f));
            var colors = _confirm.colors;
            colors.disabledColor = new Color(1f, 1f, 1f, 0.35f);
            _confirm.colors = colors;
            Refresh();
        }

        private void Step(Transform parent, string label, int delta, float x, TMP_FontAsset font)
        {
            var button = MakeButton(parent, label, 64, font, () => Nudge(delta));
            Place((RectTransform)button.transform, new Vector2(x, 60f), new Vector2(170f, 130f));
        }

        private void Nudge(int delta)
        {
            // From blank, the first press starts at this year (the youngest answer), never at an adult default.
            int next = _value == 0 ? ThisYear : _value + delta;
            _value = Mathf.Clamp(next, ThisYear - OldestYearSpan, ThisYear);
            Refresh();
        }

        private void Refresh()
        {
            _year.text = _value == 0 ? "- - - -" : _value.ToString();
            _confirm.interactable = _value != 0;
        }

        private void Confirm()
        {
            if (_value == 0) return;
            PlayerPrefs.SetInt(BirthYearKey, _value);
            PlayerPrefs.Save();
            AdManager.Instance?.SetAudience(IsChild(_value));
            Destroy(gameObject);
        }

        // ------------------------------------------------------------ tiny uGUI helpers

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static void Place(RectTransform rt, Vector2 position, Vector2 size)
        {
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }

        private static TextMeshProUGUI Label(Transform parent, string name, string text, float size, Color color, TMP_FontAsset font)
        {
            var t = NewRect(name, parent).gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) t.font = font;
            t.text = text;
            t.fontSize = size;
            t.color = color;
            t.alignment = TextAlignmentOptions.Center;
            t.raycastTarget = false;
            return t;
        }

        private static Button MakeButton(Transform parent, string label, float size, TMP_FontAsset font, Action onClick)
        {
            var rt = NewRect("Button_" + label, parent);
            rt.gameObject.AddComponent<Image>().color = Wood;
            var button = rt.gameObject.AddComponent<Button>();
            button.onClick.AddListener(() => onClick());
            var text = Label(rt, "Label", label, size, Color.white, font);
            var trt = text.rectTransform;
            trt.anchorMin = Vector2.zero; trt.anchorMax = Vector2.one; trt.offsetMin = trt.offsetMax = Vector2.zero;
            return button;
        }
    }
}
