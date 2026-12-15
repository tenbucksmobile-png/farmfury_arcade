using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;

namespace FarmFuryArcade.Core
{
    /// <summary>
    /// Privacy consent for a general-audience (not child-directed) game, run once at startup before ads and analytics
    /// (core 0.5.0, 2026-12-10).
    ///
    ///  - Google's User Messaging Platform (UMP) shows the consent message set up in AdMob > Privacy &amp; messaging
    ///    (GDPR for the EEA / UK / Switzerland, the US state regulations message) when the user's region needs it, and
    ///    stores the answer as IAB TCF / GPP strings that the ad SDKs read themselves. Outside those regions it shows
    ///    nothing. UMP ships inside Google Mobile Ads (LevelPlay's AdMob adapter); Editor/FarmFuryConsentDependencies.xml
    ///    pins it explicitly too.
    ///  - iOS: then Apple's App Tracking Transparency prompt (needs NSUserTrackingUsageDescription in Info.plist, which
    ///    each game's iOS post-build adds).
    ///
    /// A child-directed game calls <see cref="Begin"/> with childDirected = true: nothing is shown and everything is
    /// ready at once (the old behaviour). AdManager calls Begin from Awake; AnalyticsManager and AdManager wait on
    /// <see cref="WhenReady"/>. If UMP never answers (offline, SDK missing) the flow gives up after
    /// <see cref="TimeoutSeconds"/> and carries on, so ads and analytics are never blocked for good.
    /// </summary>
    public static class PrivacyConsent
    {
        /// <summary>AwaitingAudience (core 0.6.0): a mixed-audience game has not yet asked the player's age; everything
        /// that waits on <see cref="WhenReady"/> stays queued until the game calls <see cref="Begin"/>.</summary>
        public enum Stage { NotStarted, AwaitingAudience, Gathering, Ready }

        public const float TimeoutSeconds = 12f;

        public static Stage Status { get; private set; } = Stage.NotStarted;
        public static bool ChildDirected { get; private set; } = true;

        /// <summary>Raised on the main thread after the privacy options form closes (the answer may have changed).</summary>
        public static event Action Changed;

        private static readonly List<Action> Waiting = new();
        private static readonly ConcurrentQueue<Action> MainThread = new();
        private static float _deadline;

        /// <summary>Mixed audience (core 0.6.0): holds ads and analytics until the game knows the player's age and calls
        /// <see cref="Begin"/> (child-directed for a child, the consent flow for everyone else). Call before anything
        /// uses <see cref="WhenReady"/>; ignored once the flow has started.</summary>
        public static void AwaitAudience()
        {
            if (Status == Stage.NotStarted) Status = Stage.AwaitingAudience;
        }

        /// <summary>Starts the flow once; later calls are ignored.</summary>
        /// <param name="debugEea">Development builds only: pretend the device is in the EEA so the GDPR message shows.</param>
        /// <param name="testDeviceHashedId">UMP test device id (printed by UMP in logcat / the Xcode console).</param>
        public static void Begin(bool childDirected, bool debugEea = false, string testDeviceHashedId = null)
        {
            if (Status != Stage.NotStarted && Status != Stage.AwaitingAudience) return;
            ChildDirected = childDirected;
            if (childDirected || Application.isEditor)
            {
                // Through Finish, so anything queued while the age was unknown runs now.
                Status = Stage.Gathering;
                Finish();
                return;
            }
#if !(DEVELOPMENT_BUILD)
            debugEea = false;
#endif
            Status = Stage.Gathering;
            Pump.Ensure();
            _deadline = Time.realtimeSinceStartup + TimeoutSeconds;
            try
            {
                Native.Gather(debugEea, testDeviceHashedId ?? string.Empty);
            }
            catch (Exception e)
            {
                Debug.LogWarning($"[PrivacyConsent] Consent request failed: {e.Message}");
                AfterUmp();
            }
        }

        /// <summary>Runs <paramref name="action"/> once the flow is done (at once if it already is, or if
        /// <see cref="Begin"/> was never called).</summary>
        public static void WhenReady(Action action)
        {
            if (action == null) return;
            if (Status != Stage.Gathering && Status != Stage.AwaitingAudience) { action(); return; }
            Waiting.Add(action);
        }

        /// <summary>Whether ads may be requested (UMP's canRequestAds). Always true when child-directed or when UMP
        /// failed, as before this flow existed.</summary>
        public static bool CanRequestAds
        {
            get
            {
                if (ChildDirected || Application.isEditor) return true;
                try { return Native.CanRequestAds(); } catch { return true; }
            }
        }

        /// <summary>True when GDPR applies to this user (IAB TCF string written by UMP).</summary>
        public static bool GdprApplies
        {
            get
            {
                if (ChildDirected || Application.isEditor) return false;
                try { return Native.GdprApplies(); } catch { return false; }
            }
        }

        /// <summary>TCF purpose 1 (store and/or access information on a device) granted, or GDPR does not apply.</summary>
        public static bool StorageConsentGiven
        {
            get
            {
                if (!GdprApplies) return true;
                try
                {
                    string purposes = Native.PurposeConsents();
                    return !string.IsNullOrEmpty(purposes) && purposes[0] == '1';
                }
                catch { return false; }
            }
        }

        /// <summary>Analytics may collect data: child-directed (as before), or the user's region doesn't need
        /// consent, or they gave it.</summary>
        public static bool AnalyticsAllowed => ChildDirected || StorageConsentGiven;

        /// <summary>Google requires a way back into the consent form when this is true (show a "Privacy choices"
        /// button, e.g. on the Legal page).</summary>
        public static bool PrivacyOptionsRequired
        {
            get
            {
                if (ChildDirected || Application.isEditor || Status != Stage.Ready) return false;
                try { return Native.PrivacyOptionsStatus() == 1; } catch { return false; }
            }
        }

        /// <summary>Opens UMP's privacy options form; <paramref name="onClosed"/> runs on the main thread after.</summary>
        public static void ShowPrivacyOptions(Action onClosed = null)
        {
            if (!PrivacyOptionsRequired) { onClosed?.Invoke(); return; }
            Pump.Ensure();
            try
            {
                Native.ShowPrivacyOptions(() =>
                {
                    Changed?.Invoke();
                    onClosed?.Invoke();
                });
            }
            catch (Exception e)
            {
                Debug.LogWarning($"[PrivacyConsent] Privacy options failed: {e.Message}");
                onClosed?.Invoke();
            }
        }

        // ---- flow -----------------------------------------------------------------------------------------------

        private static void AfterUmp()
        {
            if (Status != Stage.Gathering) return;
#if UNITY_IOS && !UNITY_EDITOR
            try { Native.RequestTracking(Finish); return; }
            catch (Exception e) { Debug.LogWarning($"[PrivacyConsent] ATT request failed: {e.Message}"); }
#endif
            Finish();
        }

        private static void Finish()
        {
            if (Status != Stage.Gathering) return;
            Status = Stage.Ready;
            Debug.Log($"[PrivacyConsent] Ready. canRequestAds={CanRequestAds} gdpr={GdprApplies} storageConsent={StorageConsentGiven}");
            var actions = Waiting.ToArray();
            Waiting.Clear();
            foreach (var action in actions)
            {
                try { action(); }
                catch (Exception e) { Debug.LogException(e); }
            }
        }

        /// <summary>Native callbacks arrive on other threads; everything runs on Unity's main thread.</summary>
        private static void Post(Action action) => MainThread.Enqueue(action);

        private sealed class Pump : MonoBehaviour
        {
            private static Pump _instance;

            public static void Ensure()
            {
                if (_instance != null) return;
                var go = new GameObject("PrivacyConsentPump") { hideFlags = HideFlags.HideAndDontSave };
                DontDestroyOnLoad(go);
                _instance = go.AddComponent<Pump>();
            }

            private void Update()
            {
                while (MainThread.TryDequeue(out var action))
                {
                    try { action(); }
                    catch (Exception e) { Debug.LogException(e); }
                }
                if (Status == Stage.Gathering && Time.realtimeSinceStartup > _deadline)
                {
                    Debug.LogWarning("[PrivacyConsent] No answer from the consent SDK in time; carrying on.");
                    Finish();
                }
            }
        }

        // ---- platform bridges -----------------------------------------------------------------------------------

        private static class Native
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            private const string Ump = "com.google.android.ump.UserMessagingPlatform";

            private static AndroidJavaObject Activity =>
                new AndroidJavaClass("com.unity3d.player.UnityPlayer").GetStatic<AndroidJavaObject>("currentActivity");

            private static AndroidJavaObject Info(AndroidJavaObject activity) =>
                new AndroidJavaClass(Ump).CallStatic<AndroidJavaObject>("getConsentInformation", activity);

            public static void Gather(bool debugEea, string testId)
            {
                var activity = Activity;
                activity.Call("runOnUiThread", new AndroidJavaRunnable(() =>
                {
                    try
                    {
                        var builder = new AndroidJavaObject("com.google.android.ump.ConsentRequestParameters$Builder");
                        builder.Call<AndroidJavaObject>("setTagForUnderAgeOfConsent", false);
                        if (debugEea)
                        {
                            var debug = new AndroidJavaObject("com.google.android.ump.ConsentDebugSettings$Builder", activity);
                            debug.Call<AndroidJavaObject>("setDebugGeography", 1);   // DEBUG_GEOGRAPHY_EEA
                            if (!string.IsNullOrEmpty(testId)) debug.Call<AndroidJavaObject>("addTestDeviceHashedId", testId);
                            builder.Call<AndroidJavaObject>("setConsentDebugSettings", debug.Call<AndroidJavaObject>("build"));
                        }
                        Info(activity).Call("requestConsentInfoUpdate", activity, builder.Call<AndroidJavaObject>("build"),
                            new UpdateSuccess(activity), new UpdateFailure());
                    }
                    catch (Exception e)
                    {
                        Debug.LogWarning($"[PrivacyConsent] UMP unavailable: {e.Message}");
                        Post(AfterUmp);
                    }
                }));
            }

            private sealed class UpdateSuccess : AndroidJavaProxy
            {
                private readonly AndroidJavaObject _activity;
                public UpdateSuccess(AndroidJavaObject activity)
                    : base("com.google.android.ump.ConsentInformation$OnConsentInfoUpdateSuccessListener") => _activity = activity;

                // Called on Android's UI thread, where loadAndShowConsentFormIfRequired must run.
                public void onConsentInfoUpdateSuccess()
                {
                    try
                    {
                        new AndroidJavaClass(Ump).CallStatic("loadAndShowConsentFormIfRequired", _activity,
                            new FormDismissed(() => Post(AfterUmp)));
                    }
                    catch (Exception e)
                    {
                        Debug.LogWarning($"[PrivacyConsent] Consent form failed: {e.Message}");
                        Post(AfterUmp);
                    }
                }
            }

            private sealed class UpdateFailure : AndroidJavaProxy
            {
                public UpdateFailure() : base("com.google.android.ump.ConsentInformation$OnConsentInfoUpdateFailureListener") { }

                public void onConsentInfoUpdateFailure(AndroidJavaObject error)
                {
                    Debug.LogWarning($"[PrivacyConsent] Consent info update failed: {Message(error)}");
                    Post(AfterUmp);
                }
            }

            private sealed class FormDismissed : AndroidJavaProxy
            {
                private readonly Action _done;
                public FormDismissed(Action done) : base("com.google.android.ump.ConsentForm$OnConsentFormDismissedListener") => _done = done;

                public void onConsentFormDismissed(AndroidJavaObject error)
                {
                    if (error != null) Debug.LogWarning($"[PrivacyConsent] Consent form: {Message(error)}");
                    _done();
                }
            }

            private static string Message(AndroidJavaObject formError)
            {
                try { return formError?.Call<string>("getMessage") ?? "(none)"; } catch { return "(unknown)"; }
            }

            public static bool CanRequestAds() => Info(Activity).Call<bool>("canRequestAds");

            public static int PrivacyOptionsStatus()
            {
                string name = Info(Activity).Call<AndroidJavaObject>("getPrivacyOptionsRequirementStatus").Call<string>("name");
                return name == "REQUIRED" ? 1 : name == "NOT_REQUIRED" ? 2 : 0;
            }

            private static AndroidJavaObject Prefs() =>
                new AndroidJavaClass("android.preference.PreferenceManager")
                    .CallStatic<AndroidJavaObject>("getDefaultSharedPreferences", Activity);

            public static bool GdprApplies() => Prefs().Call<int>("getInt", "IABTCF_gdprApplies", 0) == 1;

            public static string PurposeConsents() => Prefs().Call<string>("getString", "IABTCF_PurposeConsents", "");

            public static void ShowPrivacyOptions(Action onClosed)
            {
                var activity = Activity;
                activity.Call("runOnUiThread", new AndroidJavaRunnable(() =>
                {
                    try
                    {
                        new AndroidJavaClass(Ump).CallStatic("showPrivacyOptionsForm", activity,
                            new FormDismissed(() => Post(onClosed)));
                    }
                    catch (Exception e)
                    {
                        Debug.LogWarning($"[PrivacyConsent] Privacy options form failed: {e.Message}");
                        Post(onClosed);
                    }
                }));
            }
#elif UNITY_IOS && !UNITY_EDITOR
            private delegate void Callback(int code);

            [DllImport("__Internal")] private static extern void FFConsent_Gather(int debugEea, string testDeviceId, Callback done);
            [DllImport("__Internal")] private static extern int FFConsent_CanRequestAds();
            [DllImport("__Internal")] private static extern int FFConsent_PrivacyOptionsStatus();
            [DllImport("__Internal")] private static extern void FFConsent_ShowPrivacyOptions(Callback done);
            [DllImport("__Internal")] private static extern void FFConsent_RequestTracking(Callback done);
            [DllImport("__Internal")] private static extern int FFConsent_GdprApplies();
            [DllImport("__Internal")] private static extern string FFConsent_PurposeConsents();

            private static Action _optionsClosed;
            private static Action _trackingDone;

            public static void Gather(bool debugEea, string testId) => FFConsent_Gather(debugEea ? 1 : 0, testId, OnGathered);

            [AOT.MonoPInvokeCallback(typeof(Callback))]
            private static void OnGathered(int code)
            {
                if (code != 0) Debug.LogWarning($"[PrivacyConsent] UMP finished with error {code}.");
                Post(AfterUmp);
            }

            public static void RequestTracking(Action done)
            {
                _trackingDone = done;
                FFConsent_RequestTracking(OnTracking);
            }

            [AOT.MonoPInvokeCallback(typeof(Callback))]
            private static void OnTracking(int status)
            {
                Debug.Log($"[PrivacyConsent] ATT status {status}.");
                Post(() => { var done = _trackingDone; _trackingDone = null; done?.Invoke(); });
            }

            public static bool CanRequestAds() => FFConsent_CanRequestAds() != 0;
            public static int PrivacyOptionsStatus() => FFConsent_PrivacyOptionsStatus();
            public static bool GdprApplies() => FFConsent_GdprApplies() == 1;
            public static string PurposeConsents() => FFConsent_PurposeConsents();

            public static void ShowPrivacyOptions(Action onClosed)
            {
                _optionsClosed = onClosed;
                FFConsent_ShowPrivacyOptions(OnOptionsClosed);
            }

            [AOT.MonoPInvokeCallback(typeof(Callback))]
            private static void OnOptionsClosed(int code)
            {
                Post(() => { var done = _optionsClosed; _optionsClosed = null; done?.Invoke(); });
            }
#else
            public static void Gather(bool debugEea, string testId) => Post(AfterUmp);
            public static bool CanRequestAds() => true;
            public static int PrivacyOptionsStatus() => 2;
            public static bool GdprApplies() => false;
            public static string PurposeConsents() => string.Empty;
            public static void ShowPrivacyOptions(Action onClosed) => Post(onClosed);
#endif
#if !(UNITY_IOS && !UNITY_EDITOR)
            public static void RequestTracking(Action done) => done();
#endif
        }
    }
}
