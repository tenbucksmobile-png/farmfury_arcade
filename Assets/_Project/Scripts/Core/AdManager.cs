using UnityEngine;
using Unity.Services.LevelPlay;
using FarmFuryArcade.Utilities;

namespace FarmFuryArcade.Core
{
    /// <summary>
    /// Wraps the LevelPlay Unity SDK (mediating AdMob + Unity Ads — see CLAUDE.md's monetisation
    /// section for why LevelPlay over AdMob-direct: a prior app's iOS ad fill was too thin on a
    /// single network, worse under child-directed treatment which excludes most personalized/
    /// programmatic demand). Parallel to AudioManager: one singleton on GameManagers, owns all SDK
    /// interaction so gameplay code never touches Unity.Services.LevelPlay directly.
    ///
    /// Audience (1.0.2, 2026-12-12, copied from com.farmfury.core 0.5.0 via Stampede 1.0.2): <see cref="childDirected"/>
    /// on marks every request child-directed (COPPA) with the device id opted out - the original behaviour, for Google
    /// Play's Families programme / Apple's Kids category. Arcade now targets 13+ (general audience, ads weren't filling
    /// child-directed), so the scene has it OFF: PrivacyConsent shows Google's consent message (UMP: GDPR / US states,
    /// only where the region needs it) and, on iOS, Apple's tracking prompt, and LevelPlay starts once that is done.
    /// SetMetaData calls must run before Init, per LevelPlay's own requirement.
    ///
    /// Rewarded and interstitial ads each auto-reload immediately after being shown/closed, so
    /// IsRewardedAdReady/IsInterstitialAdReady stay accurate for UI to poll before offering a
    /// "Watch Ad" option — never show a dead button.
    /// </summary>
    public class AdManager : Singleton<AdManager>
    {
        [Header("LevelPlay app key (per platform — from the LevelPlay dashboard's Apps page)")]
        [SerializeField] private string androidAppKey;
        [SerializeField] private string iosAppKey;

        [Header("Ad unit IDs (per platform — same dashboard, per app)")]
        [SerializeField] private string androidRewardedAdUnitId;
        [SerializeField] private string iosRewardedAdUnitId;
        [SerializeField] private string androidInterstitialAdUnitId;
        [SerializeField] private string iosInterstitialAdUnitId;
        [SerializeField] private string androidBannerAdUnitId;
        [SerializeField] private string iosBannerAdUnitId;

        [Tooltip("Enables LevelPlay's in-app test suite UI (SetMetaData \"is_test_suite\") in an " +
                 "Editor or Development Build only — see EnableTestSuite below, which forces this " +
                 "off in a release build regardless of what this Inspector value says. Toggle this " +
                 "freely for QA; it can no longer ship enabled by accident.")]
        [SerializeField] private bool enableTestSuite = true;

        [Tooltip("When enableTestSuite is active (Editor/Development Build only), also open " +
                 "LevelPlay's Test Suite screen automatically once init succeeds, to see each ad " +
                 "network's real load status. Untick to stop it popping up on every launch.")]
        [SerializeField] private bool autoLaunchTestSuite = true;

        [Header("Audience (1.0.2)")]
        [Tooltip("On: every ad request is child-directed (COPPA), no device id - for a game in Google Play's Families " +
                 "programme / Apple's Kids category. Off: general audience (13+): Google's consent message (UMP) and, " +
                 "on iOS, the App Tracking Transparency prompt run first, then ads may be personalised where allowed.")]
        [SerializeField] private bool childDirected = false;

        [Tooltip("Mixed audience (1.0.3): a neutral age screen (UI/AgeGateScreen) asks the player's year of birth on first " +
                 "launch and calls SetAudience. Until then ads and analytics wait. A child gets child-directed ads; " +
                 "everyone else the general-audience consent flow. Overrides childDirected. A new field, so existing " +
                 "scenes take this default (on).")]
        [SerializeField] private bool ageGate = true;

        [Tooltip("Development builds only: show the consent message as if the device were in the EEA.")]
        [SerializeField] private bool consentDebugEea;

        [Tooltip("UMP test device hashed id for consentDebugEea (UMP prints it in logcat / the Xcode console).")]
        [SerializeField] private string consentTestDeviceId;

        /// <summary>True when this player's ads run child-directed (childDirected, or a child's answer to the age gate).</summary>
        public bool ChildDirected => _childDirected;

        /// <summary>True when the age screen must run and call <see cref="SetAudience"/>.</summary>
        public bool AgeGate => ageGate;

        private bool _childDirected;
        private bool _audienceSet;

        [Tooltip("Levels between forced interstitials, per the GDD's 5-8 range.")]
        [SerializeField] private int interstitialLevelInterval = 6;

        /// <summary>Audit finding F6.3: enableTestSuite used to be a plain, never-automatically-
        /// gated Inspector bool — a release build could ship with LevelPlay's test-ad UI still
        /// active (zero real revenue, and a potential ad-network policy issue) if nobody remembered
        /// to flip it by hand. This compiles the release build's answer to a hardcoded false, so
        /// there's no longer a manual step to forget.</summary>
        private bool EnableTestSuite =>
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            enableTestSuite;
#else
            false;
#endif

        public bool IsInitialized { get; private set; }

        private LevelPlayRewardedAd _rewardedAd;
        private LevelPlayInterstitialAd _interstitialAd;
        private LevelPlayBannerAd _bannerAd;

        private static string AppKey =>
#if UNITY_IOS
            Instance != null ? Instance.iosAppKey : null;
#else
            Instance != null ? Instance.androidAppKey : null;
#endif

        private string RewardedAdUnitId =>
#if UNITY_IOS
            iosRewardedAdUnitId;
#else
            androidRewardedAdUnitId;
#endif

        private string InterstitialAdUnitId =>
#if UNITY_IOS
            iosInterstitialAdUnitId;
#else
            androidInterstitialAdUnitId;
#endif

        private string BannerAdUnitId =>
#if UNITY_IOS
            iosBannerAdUnitId;
#else
            androidBannerAdUnitId;
#endif

        protected override void Awake()
        {
            base.Awake();
            if (Instance != this) return;
            // Awake, so AnalyticsManager (which waits on the same flow) never starts before the audience is known.
            if (ageGate)
            {
                _childDirected = true;   // the safe answer until the player says otherwise
                PrivacyConsent.AwaitAudience();
                return;
            }
            _childDirected = childDirected;
            _audienceSet = true;
            PrivacyConsent.Begin(childDirected, consentDebugEea, consentTestDeviceId);
        }

        /// <summary>Mixed audience (ageGate on): the answer to the neutral age screen. A child gets child-directed ads
        /// with no device id and no consent prompts; anyone else the general-audience consent flow. First call wins.</summary>
        public void SetAudience(bool isChild)
        {
            if (!ageGate || _audienceSet) return;
            _audienceSet = true;
            _childDirected = isChild;
            PrivacyConsent.Begin(isChild, consentDebugEea, consentTestDeviceId);
        }

        private void Start()
        {
            PrivacyConsent.WhenReady(InitLevelPlay);
        }

        private void InitLevelPlay()
        {
            if (this == null) return;
            if (string.IsNullOrEmpty(androidAppKey) && string.IsNullOrEmpty(iosAppKey))
            {
                Debug.LogWarning("[AdManager] No LevelPlay app key configured for either platform — " +
                                 "ads disabled until real IDs are wired in (see CLAUDE.md's monetisation plan).");
                return;
            }

            // Must run before Init — see class doc comment.
            if (_childDirected)
            {
                LevelPlay.SetMetaData("is_child_directed", "true");
                LevelPlay.SetMetaData("is_deviceid_optout", "true");
            }
            else
            {
                LevelPlay.SetMetaData("is_child_directed", "false");
                // Networks that read the IAB TCF string get the full answer from UMP; this is LevelPlay's own flag.
                if (PrivacyConsent.GdprApplies)
                {
                    LevelPlayPrivacySettings.SetGDPRConsent(PrivacyConsent.StorageConsentGiven);
                }
                if (!PrivacyConsent.CanRequestAds)
                {
                    Debug.LogWarning("[AdManager] The consent answer doesn't allow ad requests; ads stay off this session.");
                    return;
                }
            }
            if (EnableTestSuite)
            {
                LevelPlay.SetMetaData("is_test_suite", "enable");
            }

            LevelPlay.OnInitSuccess += HandleInitSuccess;
            LevelPlay.OnInitFailed += HandleInitFailed;
            // Audit finding C8.2: this SDK boundary call had no containment — a malformed native
            // response or SDK misbehavior here would have propagated as an unhandled exception with
            // no crash reporting (C8.3) to ever surface it. Ads simply stay uninitialized on
            // failure rather than crashing the app.
            try
            {
                LevelPlay.Init(AppKey);
            }
            catch (System.Exception e)
            {
                Debug.LogError($"[AdManager] LevelPlay.Init threw: {e}");
            }
        }

        private void OnDestroy()
        {
            LevelPlay.OnInitSuccess -= HandleInitSuccess;
            LevelPlay.OnInitFailed -= HandleInitFailed;
        }

        private void HandleInitSuccess(LevelPlayConfiguration configuration)
        {
            IsInitialized = true;
            Debug.Log("[AdManager] LevelPlay initialized.");
            CreateRewardedAd();
            CreateInterstitialAd();
            CreateBannerAd();

            // QA diagnostic (Development Builds/Editor only — EnableTestSuite is hard-false in a
            // release build): a persistent "509 Mediation No fill" gives no per-network reason in
            // logcat, but LevelPlay's own Test Suite screen shows each network's real status/error.
            if (EnableTestSuite && autoLaunchTestSuite)
            {
                try { LevelPlay.LaunchTestSuite(); }
                catch (System.Exception e) { Debug.LogWarning($"[AdManager] LaunchTestSuite failed: {e.Message}"); }
            }
        }

        private void HandleInitFailed(LevelPlayInitError error)
        {
            IsInitialized = false;
            Debug.LogError($"[AdManager] LevelPlay init failed: {error}");
        }

        // ---- Rewarded ---------------------------------------------------------------------------

        /// <summary>Audit finding C6.1: the only place either ad type's LoadAd() was ever called
        /// again was inside OnAdClosed — which requires a full successful show-and-close cycle to
        /// fire. A single failed FIRST load (cold network, a momentary ad-network outage right at
        /// app start) left that ad type dead — IsRewardedAdReady/IsInterstitialAdReady false — for
        /// the rest of the session, with no error surfaced to the player (the "never show a dead
        /// button" logic just correctly hides the option) and no path to recovery short of
        /// restarting the app. Exponential backoff (5s/10s/20s/40s, capped at 60s, retrying
        /// indefinitely at the cap rather than giving up) fixes this for both ad types
        /// independently; the retry chain resets to the base delay the moment a load actually
        /// succeeds, via OnAdLoaded.</summary>
        private const float AdRetryBaseDelaySeconds = 5f;
        private const float AdRetryMaxDelaySeconds = 60f;

        private Coroutine _rewardedRetryRoutine;
        private float _rewardedRetryDelay = AdRetryBaseDelaySeconds;
        private Coroutine _interstitialRetryRoutine;
        private float _interstitialRetryDelay = AdRetryBaseDelaySeconds;
        private Coroutine _bannerRetryRoutine;
        private float _bannerRetryDelay = AdRetryBaseDelaySeconds;

        private System.Collections.IEnumerator RetryLoadAfterDelay(System.Action loadAction, float delaySeconds)
        {
            yield return new WaitForSecondsRealtime(delaySeconds);
            loadAction?.Invoke();
        }

        private void CreateRewardedAd()
        {
            if (string.IsNullOrEmpty(RewardedAdUnitId))
            {
                Debug.LogWarning("[AdManager] No rewarded ad unit ID configured for this platform.");
                return;
            }

            _rewardedAd = new LevelPlayRewardedAd(RewardedAdUnitId);
            _rewardedAd.OnAdLoaded += (LevelPlayAdInfo info) => _rewardedRetryDelay = AdRetryBaseDelaySeconds;
            _rewardedAd.OnAdLoadFailed += (LevelPlayAdError error) =>
            {
                Debug.LogWarning($"[AdManager] Rewarded ad failed to load: {error} — retrying in {_rewardedRetryDelay}s.");
                if (_rewardedRetryRoutine != null)
                {
                    StopCoroutine(_rewardedRetryRoutine);
                }
                _rewardedRetryRoutine = StartCoroutine(RetryLoadAfterDelay(() => _rewardedAd.LoadAd(), _rewardedRetryDelay));
                _rewardedRetryDelay = Mathf.Min(_rewardedRetryDelay * 2f, AdRetryMaxDelaySeconds);
            };
            _rewardedAd.OnAdDisplayFailed += (LevelPlayAdInfo info, LevelPlayAdError error) =>
                Debug.LogWarning($"[AdManager] Rewarded ad failed to display: {error}");
            _rewardedAd.OnAdClosed += (LevelPlayAdInfo info) => _rewardedAd.LoadAd();

            _rewardedAd.LoadAd();
        }

        public bool IsRewardedAdReady => _rewardedAd != null && _rewardedAd.IsAdReady();

        /// <summary>Seconds to wait for LevelPlay's OnAdRewarded/OnAdClosed callbacks before giving
        /// up on a shown rewarded ad. Audit finding F5.6: without this, a hung SDK callback (rare,
        /// but a real network/SDK edge case) left onResult never firing at all — and two of the
        /// three call sites pre-disabled their own button before calling this method, so a single
        /// hung callback permanently disabled that button (the skip-cooldown one, for the rest of
        /// the session, since nothing ever re-enables it). This timeout guarantees onResult always
        /// fires, so any caller that reacts to it (re-enabling its button in the false case) can no
        /// longer get stuck.</summary>
        /// Since 2026-12-16 (as core 0.6.1 / Stampede): an ad gets AdOpenTimeoutSeconds to start showing (OnAdDisplayed),
        /// then AdMaxShowSeconds to close - the old single 8 s timeout also ran while a 15-30 s video played. All
        /// timers count only time the game is running (AdTimeoutFallback).
        private const float AdOpenTimeoutSeconds = 8f;
        private const float AdMaxShowSeconds = 150f;
        private const float LateRewardGraceSeconds = 1.5f;
        private const float MaxTimeoutStep = 0.1f;

        /// <summary>Shows a rewarded ad if one's ready. onResult fires exactly once, always — true
        /// only if LevelPlay actually granted the reward (OnAdRewarded); false if the ad was closed
        /// early, failed to display, wasn't ready to show at all, or the SDK never called back within
        /// RewardedAdTimeoutSeconds. Callers should gate their own reward logic on this rather than
        /// assuming ShowAd() succeeding means the reward was earned — a player can close a rewarded
        /// ad before it finishes.</summary>
        public void ShowRewardedAd(string placementName, System.Action<bool> onResult)
        {
            if (!IsRewardedAdReady)
            {
                onResult?.Invoke(false);
                return;
            }

            bool rewarded = false;
            bool closed = false;
            bool resolved = false;
            Coroutine timeoutRoutine = null;

            void Watch(float seconds)
            {
                if (timeoutRoutine != null) { StopCoroutine(timeoutRoutine); }
                timeoutRoutine = StartCoroutine(AdTimeoutFallback(() => Resolve(rewarded), seconds));
            }

            void Resolve(bool result)
            {
                if (resolved)
                {
                    return;
                }
                resolved = true;
                _rewardedAd.OnAdRewarded -= HandleRewarded;
                _rewardedAd.OnAdClosed -= HandleClosed;
                _rewardedAd.OnAdDisplayed -= HandleDisplayed;
                _rewardedAd.OnAdDisplayFailed -= HandleDisplayFailed;
                if (timeoutRoutine != null)
                {
                    StopCoroutine(timeoutRoutine);
                }
                // Only a confirmed-granted reward counts as a real ad exposure — a closed-early/
                // failed ad shouldn't inflate ad_shown counts.
                if (result)
                {
                    AnalyticsManager.Instance?.LogAdShown("rewarded", placementName);
                }
                onResult?.Invoke(result);
            }

            void HandleRewarded(LevelPlayAdInfo info, LevelPlayReward reward)
            {
                rewarded = true;
                if (closed) { Resolve(true); }   // the reward came after the close
            }
            // LevelPlay doesn't promise OnAdRewarded arrives before OnAdClosed: a close waits briefly for it.
            void HandleClosed(LevelPlayAdInfo info)
            {
                closed = true;
                if (rewarded) { Resolve(true); } else { Watch(LateRewardGraceSeconds); }
            }
            void HandleDisplayed(LevelPlayAdInfo info) => Watch(AdMaxShowSeconds);
            void HandleDisplayFailed(LevelPlayAdInfo info, LevelPlayAdError error) => Resolve(false);

            _rewardedAd.OnAdRewarded += HandleRewarded;
            _rewardedAd.OnAdClosed += HandleClosed;
            _rewardedAd.OnAdDisplayed += HandleDisplayed;
            _rewardedAd.OnAdDisplayFailed += HandleDisplayFailed;
            Watch(AdOpenTimeoutSeconds);
            try
            {
                _rewardedAd.ShowAd(placementName: placementName);
            }
            catch (System.Exception e)
            {
                // C8.2 — the timeout coroutine already started above still resolves this call
                // correctly (false) if ShowAd throws instead of calling back normally.
                Debug.LogError($"[AdManager] ShowRewardedAd threw: {e}");
            }
        }

        // Counts only time the game is actually running (unscaled: the game is frozen, timeScale 0, behind the ad).
        // On Android the ad is its own activity and Unity is stopped while it shows; LevelPlay's callbacks
        // (displayed / rewarded / closed) queue until Unity resumes. A wall-clock wait (WaitForSecondsRealtime) had
        // long expired by then, fired on the first resumed frame - ahead of the queued callbacks - and resolved the
        // ad as failed: the reward was dropped (found in Cannonfire 2026-12-16, fixed there in core 0.6.1). Each
        // frame adds at most MaxTimeoutStep, so the jump across the pause counts as one short step.
        private System.Collections.IEnumerator AdTimeoutFallback(System.Action onTimeout, float seconds)
        {
            float elapsed = 0f;
            while (elapsed < seconds)
            {
                yield return null;
                elapsed += Mathf.Min(Time.unscaledDeltaTime, MaxTimeoutStep);
            }
            onTimeout?.Invoke();
        }

        // ---- Interstitial ------------------------------------------------------------------------

        private void CreateInterstitialAd()
        {
            if (string.IsNullOrEmpty(InterstitialAdUnitId))
            {
                Debug.LogWarning("[AdManager] No interstitial ad unit ID configured for this platform.");
                return;
            }

            _interstitialAd = new LevelPlayInterstitialAd(InterstitialAdUnitId);
            _interstitialAd.OnAdLoaded += (LevelPlayAdInfo info) => _interstitialRetryDelay = AdRetryBaseDelaySeconds;
            _interstitialAd.OnAdLoadFailed += (LevelPlayAdError error) =>
            {
                Debug.LogWarning($"[AdManager] Interstitial failed to load: {error} — retrying in {_interstitialRetryDelay}s.");
                if (_interstitialRetryRoutine != null)
                {
                    StopCoroutine(_interstitialRetryRoutine);
                }
                _interstitialRetryRoutine = StartCoroutine(RetryLoadAfterDelay(() => _interstitialAd.LoadAd(), _interstitialRetryDelay));
                _interstitialRetryDelay = Mathf.Min(_interstitialRetryDelay * 2f, AdRetryMaxDelaySeconds);
            };
            _interstitialAd.OnAdDisplayFailed += (LevelPlayAdInfo info, LevelPlayAdError error) =>
                Debug.LogWarning($"[AdManager] Interstitial failed to display: {error}");
            _interstitialAd.OnAdClosed += (LevelPlayAdInfo info) => _interstitialAd.LoadAd();

            _interstitialAd.LoadAd();
        }

        public bool IsInterstitialAdReady => _interstitialAd != null && _interstitialAd.IsAdReady();

        /// <summary>Called from GameManager.LoadLevel — increments SaveManager's rolling level
        /// counter and shows an interstitial once it reaches interstitialLevelInterval, resetting
        /// the counter either way (so a skipped/unready ad doesn't mean the NEXT check fires
        /// immediately). Deliberately never called while GameState.Playing (LoadLevel always runs
        /// between levels, never mid-run) and respects SaveManager.AdsRemoved.
        ///
        /// <paramref name="onReady"/> fires exactly once, either back-to-back on the same frame (no
        /// interstitial was due, wasn't ready, or ads are removed) or once a shown interstitial
        /// actually closes (including a failed display, so a frozen caller — GameManager.LoadLevel
        /// freezes Time.timeScale around this call — can never hang waiting on an ad that never
        /// shows). GameManager relies on this to gate the start of gameplay behind the ad instead of
        /// letting the level run in the background underneath it.</summary>
        public void NotifyLevelLoaded(System.Action onReady)
        {
            if (SaveManager.Instance == null || SaveManager.Instance.AdsRemoved)
            {
                onReady?.Invoke();
                return;
            }

            int count = SaveManager.Instance.LevelsSinceLastInterstitial + 1;
            if (count < interstitialLevelInterval)
            {
                SaveManager.Instance.SetLevelsSinceLastInterstitial(count);
                onReady?.Invoke();
                return;
            }

            SaveManager.Instance.SetLevelsSinceLastInterstitial(0);
            if (!IsInterstitialAdReady)
            {
                onReady?.Invoke();
                return;
            }

            bool resolved = false;
            Coroutine timeoutRoutine = null;

            void Resolve()
            {
                if (resolved)
                {
                    return;
                }
                resolved = true;
                _interstitialAd.OnAdClosed -= HandleClosed;
                _interstitialAd.OnAdDisplayFailed -= HandleDisplayFailed;
                _interstitialAd.OnAdDisplayed -= HandleDisplayed;
                if (timeoutRoutine != null)
                {
                    StopCoroutine(timeoutRoutine);
                }
                onReady?.Invoke();
            }

            void HandleClosed(LevelPlayAdInfo info)
            {
                // Only OnAdClosed (not OnAdDisplayFailed) means it actually showed — matches
                // ShowRewardedAd's own "only a confirmed exposure counts" convention above.
                AnalyticsManager.Instance?.LogAdShown("interstitial", "between_levels");
                Resolve();
            }
            void HandleDisplayFailed(LevelPlayAdInfo info, LevelPlayAdError error) => Resolve();
            void HandleDisplayed(LevelPlayAdInfo info) => StartWatch(AdMaxShowSeconds);

            void StartWatch(float seconds)
            {
                if (timeoutRoutine != null) { StopCoroutine(timeoutRoutine); }
                timeoutRoutine = StartCoroutine(AdTimeoutFallback(Resolve, seconds));
            }

            _interstitialAd.OnAdClosed += HandleClosed;
            _interstitialAd.OnAdDisplayFailed += HandleDisplayFailed;
            _interstitialAd.OnAdDisplayed += HandleDisplayed;
            // Same class of gap ShowRewardedAd's own RewardedAdTimeoutSeconds already closed
            // (found 2026-09-08 while investigating an Editor Play-mode report that an interstitial
            // "won't let me close it") — mediation SDKs generally have no real native ad surface to
            // render in the Unity Editor at all, so OnAdClosed/OnAdDisplayFailed can simply never
            // fire there; without a timeout, GameManager.LoadLevel's Time.timeScale = 0 freeze
            // (which wraps this whole call) never lifts and the game is stuck with nothing to
            // click, indistinguishable from "the ad won't close." This guarantees onReady always
            // fires within InterstitialAdTimeoutSeconds regardless of what the SDK does.
            StartWatch(AdOpenTimeoutSeconds);
            try
            {
                _interstitialAd.ShowAd();
            }
            catch (System.Exception e)
            {
                // C8.2 — the caller (GameManager.LoadLevel) freezes Time.timeScale around this
                // whole call and is relying on onReady firing no matter what; a thrown exception
                // here without this catch would have soft-locked the game frozen forever.
                Debug.LogError($"[AdManager] Interstitial ShowAd threw: {e}");
                Resolve();
            }
        }

        // ---- Banner ------------------------------------------------------------------------------

        /// <summary>Unlike Rewarded/Interstitial (one-shot, reload-after-close), a banner is loaded
        /// ONCE and then just shown/hidden in place (ShowAd/HideAd toggle visibility of the same
        /// already-loaded ad, no reload needed) — so screens that want a banner while they're open
        /// (Pause, Game Over — see PauseMenuController/LevelFailedController) just call
        /// ShowBanner()/HideBanner() around their own Show/Close, same convention every other
        /// per-screen ad call already uses. BottomCenter placement, respectRespectSafeArea so it
        /// never renders under a device notch/home-indicator area (same reasoning SafeArea.cs
        /// already documents for the rest of Gameplay HUD), displayOnLoad false since we want
        /// explicit control over when it's actually visible rather than it popping up the instant
        /// the very first load completes (which could be well before Pause/Game Over are ever
        /// shown).</summary>
        private void CreateBannerAd()
        {
            if (string.IsNullOrEmpty(BannerAdUnitId))
            {
                Debug.LogWarning("[AdManager] No banner ad unit ID configured for this platform.");
                return;
            }

            var config = new LevelPlayBannerAd.Config.Builder()
                .SetSize(LevelPlayAdSize.BANNER)
                .SetPosition(LevelPlayBannerPosition.BottomCenter)
                .SetDisplayOnLoad(false)
                .SetRespectSafeArea(true)
                .Build();

            _bannerAd = new LevelPlayBannerAd(BannerAdUnitId, config);
            _bannerAd.OnAdLoaded += (LevelPlayAdInfo info) =>
            {
                IsBannerAdReady = true;
                _bannerRetryDelay = AdRetryBaseDelaySeconds;
            };
            _bannerAd.OnAdLoadFailed += (LevelPlayAdError error) =>
            {
                Debug.LogWarning($"[AdManager] Banner ad failed to load: {error} — retrying in {_bannerRetryDelay}s.");
                if (_bannerRetryRoutine != null)
                {
                    StopCoroutine(_bannerRetryRoutine);
                }
                _bannerRetryRoutine = StartCoroutine(RetryLoadAfterDelay(() => _bannerAd.LoadAd(), _bannerRetryDelay));
                _bannerRetryDelay = Mathf.Min(_bannerRetryDelay * 2f, AdRetryMaxDelaySeconds);
            };
            _bannerAd.OnAdDisplayFailed += (LevelPlayAdInfo info, LevelPlayAdError error) =>
                Debug.LogWarning($"[AdManager] Banner ad failed to display: {error}");

            _bannerAd.LoadAd();
        }

        public bool IsBannerAdReady { get; private set; }

        /// <summary>Shows the banner (loading it first if this is the very first call and the
        /// initial load hasn't completed yet — harmless no-op if it's already loaded/showing).
        /// Safe to call even if ads never initialized (e.g. no app key configured yet) — just does
        /// nothing, same "never show a dead placement" convention as every other ad entry point.</summary>
        public void ShowBanner()
        {
            if (_bannerAd == null || !IsBannerAdReady)
            {
                return;
            }
            _bannerAd.ShowAd();
        }

        /// <summary>Hides the banner without destroying/reloading it — call on every screen that
        /// shows one when that screen closes (Pause resume/quit, Game Over play/home), so it never
        /// lingers on top of gameplay or another screen.</summary>
        public void HideBanner()
        {
            _bannerAd?.HideAd();
        }
    }
}
