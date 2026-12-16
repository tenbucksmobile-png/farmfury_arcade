#if UNITY_IOS
using System.IO;
using UnityEditor;
using UnityEditor.Callbacks;
using UnityEngine;

/// <summary>
/// Xcode 27.2 (iOS 27 SDK, Apple's April 2027 minimum) only builds deployment targets 15.0 - 27.2. Several ad SDK
/// pods (UnityAds resources, IronSourceSDK privacy bundle, IronSourceAdQualitySDK, ...) still declare 12.0 / 13.0, so
/// "ARCHIVE FAILED" in Build Automation (iOS build 7, 2026-12-15). This adds a CocoaPods post_install hook that lifts
/// every pod target to the app's own minimum (PlayerSettings.iOS.targetOSVersionString, 15.0).
///
/// Runs at order 45: after the Mobile Dependency Resolver writes the Podfile (BUILD_ORDER_GEN_PODFILE = 40) and before
/// it runs pod install (BUILD_ORDER_INSTALL_PODS = 50). Build Automation's own pod install reads the same Podfile.
/// </summary>
public static class PodfileDeploymentTarget
{
    const string Marker = "# FarmFury: pod deployment target";

    [PostProcessBuild(45)]
    public static void OnPostprocessBuild(BuildTarget target, string outputPath)
    {
        if (target != BuildTarget.iOS) return;
        string podfile = Path.Combine(outputPath, "Podfile");
        if (!File.Exists(podfile))
        {
            Debug.LogWarning("[PodfileDeploymentTarget] No Podfile at " + podfile + " - pods keep their own targets.");
            return;
        }

        string text = File.ReadAllText(podfile);
        if (text.Contains(Marker)) return;

        // CocoaPods allows one post_install hook: join an existing one (using its variable name), else add ours.
        int hook = text.IndexOf("post_install do |");
        string installer = "installer";
        if (hook >= 0)
        {
            int open = hook + "post_install do |".Length;
            int close = text.IndexOf('|', open);
            if (close > open) installer = text.Substring(open, close - open).Trim();
        }

        string minimum = PlayerSettings.iOS.targetOSVersionString;
        string body =
            "  " + Marker + "\n" +
            "  " + installer + ".pods_project.targets.each do |t|\n" +
            "    t.build_configurations.each do |config|\n" +
            "      if config.build_settings['IPHONEOS_DEPLOYMENT_TARGET'].to_f < " + minimum + "\n" +
            "        config.build_settings['IPHONEOS_DEPLOYMENT_TARGET'] = '" + minimum + "'\n" +
            "      end\n" +
            "    end\n" +
            "  end\n";

        if (hook >= 0)
        {
            int lineEnd = text.IndexOf('\n', hook);
            text = text.Insert(lineEnd + 1, body);
        }
        else
        {
            text = text.TrimEnd() + "\n\npost_install do |installer|\n" + body + "end\n";
        }
        File.WriteAllText(podfile, text);
        Debug.Log("[PodfileDeploymentTarget] Pod deployment targets raised to iOS " + minimum + ".");
    }
}
#endif
