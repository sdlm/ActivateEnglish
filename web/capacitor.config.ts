import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
	// Never change after the first upload to a store: another id is another app.
	appId: 'app.activateenglish.vocabroutine',
	appName: 'VocabRoutine',
	webDir: 'build',
	server: {
		// NEVER CHANGE hostname or the schemes: they are the WebView's origin, and a new origin
		// starts with an empty localStorage for every user (the durable copy would then be all that is left).
		hostname: 'localhost',
		androidScheme: 'https'
	},
	plugins: {
		// The launch screen stays until the page has something to show (lib/native/splash.ts), not over an empty WebView.
		SplashScreen: { launchAutoHide: false, launchFadeOutDuration: 200 }
	}
};

export default config;
