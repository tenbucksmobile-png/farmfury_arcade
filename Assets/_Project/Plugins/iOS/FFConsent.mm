// iOS bridge for FarmFury.Shared.Monetisation.PrivacyConsent (core 0.5.0): Google UMP (the consent message from
// AdMob > Privacy & messaging) and Apple's App Tracking Transparency prompt. UMP comes with Google Mobile Ads
// (LevelPlay's AdMob adapter pod) and is pinned in Editor/FarmFuryConsentDependencies.xml.
#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#import <AppTrackingTransparency/AppTrackingTransparency.h>
#include <UserMessagingPlatform/UserMessagingPlatform.h>

typedef void (*FFConsentCallback)(int code);

extern UIViewController *UnityGetGLViewController(void);

static char *FFConsentCopy(NSString *value)
{
    const char *utf8 = [(value ?: @"") UTF8String];
    char *copy = (char *)malloc(strlen(utf8) + 1);
    strcpy(copy, utf8);
    return copy;
}

extern "C" {

void FFConsent_Gather(int debugEea, const char *testDeviceId, FFConsentCallback done)
{
    UMPRequestParameters *parameters = [[UMPRequestParameters alloc] init];
    parameters.tagForUnderAgeOfConsent = NO;
    if (debugEea)
    {
        UMPDebugSettings *debug = [[UMPDebugSettings alloc] init];
        debug.geography = UMPDebugGeographyEEA;
        if (testDeviceId != NULL && strlen(testDeviceId) > 0)
            debug.testDeviceIdentifiers = @[ [NSString stringWithUTF8String:testDeviceId] ];
        parameters.debugSettings = debug;
    }

    dispatch_async(dispatch_get_main_queue(), ^{
        [UMPConsentInformation.sharedInstance
            requestConsentInfoUpdateWithParameters:parameters
                                 completionHandler:^(NSError *_Nullable requestError) {
            if (requestError != nil)
            {
                NSLog(@"[PrivacyConsent] consent info update failed: %@", requestError.localizedDescription);
                done(1);
                return;
            }
            [UMPConsentForm loadAndPresentIfRequiredFromViewController:UnityGetGLViewController()
                                                     completionHandler:^(NSError *_Nullable formError) {
                if (formError != nil)
                    NSLog(@"[PrivacyConsent] consent form failed: %@", formError.localizedDescription);
                done(formError != nil ? 2 : 0);
            }];
        }];
    });
}

int FFConsent_CanRequestAds(void)
{
    return UMPConsentInformation.sharedInstance.canRequestAds ? 1 : 0;
}

// 0 unknown, 1 required, 2 not required (UMPPrivacyOptionsRequirementStatus).
int FFConsent_PrivacyOptionsStatus(void)
{
    return (int)UMPConsentInformation.sharedInstance.privacyOptionsRequirementStatus;
}

void FFConsent_ShowPrivacyOptions(FFConsentCallback done)
{
    dispatch_async(dispatch_get_main_queue(), ^{
        [UMPConsentForm presentPrivacyOptionsFormFromViewController:UnityGetGLViewController()
                                                  completionHandler:^(NSError *_Nullable formError) {
            done(formError != nil ? 1 : 0);
        }];
    });
}

// Calls back with the ATTrackingManagerAuthorizationStatus (0 not determined, 1 restricted, 2 denied,
// 3 authorized), or 3 before iOS 14 where there is no prompt.
void FFConsent_RequestTracking(FFConsentCallback done)
{
    if (@available(iOS 14, *))
    {
        dispatch_async(dispatch_get_main_queue(), ^{
            [ATTrackingManager requestTrackingAuthorizationWithCompletionHandler:^(ATTrackingManagerAuthorizationStatus status) {
                done((int)status);
            }];
        });
    }
    else
    {
        done(3);
    }
}

int FFConsent_GdprApplies(void)
{
    return (int)[[NSUserDefaults standardUserDefaults] integerForKey:@"IABTCF_gdprApplies"];
}

char *FFConsent_PurposeConsents(void)
{
    return FFConsentCopy([[NSUserDefaults standardUserDefaults] stringForKey:@"IABTCF_PurposeConsents"]);
}

}
