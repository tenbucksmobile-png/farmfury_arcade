using FarmFuryArcade.Core;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace FarmFuryArcade.UI
{
    /// <summary>Legal hub — reached from Settings' Policies.png icon (2026-08-27). Houses links to
    /// the Privacy Policy and Terms of Use.
    ///
    /// Both open published draft pages (external Artifact URLs, not in-app content — there's no
    /// web view in this project, so this is a plain Application.OpenURL hand-off to the device
    /// browser). Audit finding F9.6: Terms of Use previously had no drafted content and stayed
    /// non-interactable with a "Coming Soon" label; it now points at a real draft (paired with the
    /// Privacy Policy, same design system, same "Draft — pending legal review" status) the same way
    /// Privacy Policy always has.
    ///
    /// 1.0.2 (general audience, as com.farmfury.core 0.5.0): a third "Privacy Choices" button reopens Google's consent
    /// form (UMP), shown only when the user's region requires it (PrivacyConsent.PrivacyOptionsRequired). It is a
    /// runtime copy of the Terms of Use plaque (its layout slot included), so the scene needs no rebuild.</summary>
    public class LegalScreen : MonoBehaviour
    {
        [SerializeField] private Button privacyPolicyButton;
        [SerializeField] private Button termsOfUseButton;
        [SerializeField] private Button closeButton;

        // Studio-owned hosting (2026-09-20): plain static pages in public_html on farmfurygames.com,
        // replacing the private claude.ai artifact links. Both still marked "Draft — pending legal
        // review" on their own pages. The same Privacy Policy URL is what App Store Connect and
        // Play Console's Privacy Policy field must hold — keep all three in sync.
        private const string PrivacyPolicyUrl = "https://www.farmfurygames.com/privacy/";
        private const string TermsOfUseUrl = "https://www.farmfurygames.com/terms/";

        private Button _privacyChoicesButton;

        private void OnEnable()
        {
            if (_privacyChoicesButton != null)
            {
                _privacyChoicesButton.transform.parent.gameObject.SetActive(PrivacyConsent.PrivacyOptionsRequired);
            }
        }

        private void Awake()
        {
            BuildPrivacyChoicesButton();
            if (closeButton != null)
            {
                closeButton.onClick.AddListener(() => gameObject.SetActive(false));
            }
            if (privacyPolicyButton != null)
            {
                privacyPolicyButton.onClick.AddListener(() => Application.OpenURL(PrivacyPolicyUrl));
            }
            if (termsOfUseButton != null)
            {
                termsOfUseButton.onClick.AddListener(() => Application.OpenURL(TermsOfUseUrl));
            }
        }

        private void BuildPrivacyChoicesButton()
        {
            if (termsOfUseButton == null) return;
            // Copy the Terms of Use slot (the plaque sits centred in a layout slot) before any listener is added.
            Transform slot = termsOfUseButton.transform.parent;
            GameObject copy = Instantiate(slot.gameObject, slot.parent, false);
            copy.name = "PrivacyChoicesButtonSlot";
            copy.transform.SetSiblingIndex(slot.GetSiblingIndex() + 1);
            _privacyChoicesButton = copy.GetComponentInChildren<Button>(true);
            _privacyChoicesButton.name = "PrivacyChoicesButton";
            _privacyChoicesButton.onClick.RemoveAllListeners();
            _privacyChoicesButton.onClick.AddListener(() => PrivacyConsent.ShowPrivacyOptions());
            var label = _privacyChoicesButton.GetComponentInChildren<TMP_Text>(true);
            if (label != null) label.text = "Privacy Choices";
            copy.SetActive(PrivacyConsent.PrivacyOptionsRequired);
        }
    }
}
