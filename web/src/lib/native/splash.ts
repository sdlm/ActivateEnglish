import { SplashScreen } from '@capacitor/splash-screen';
import { isNative } from '$lib/platform';

/** The page shows something of its own now (the language list or the app): the launch screen goes. Safe to call twice. */
export function hideSplash(): void {
	if (isNative) SplashScreen.hide().catch((e) => console.warn('SplashScreen', e));
}
