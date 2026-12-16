import { App } from '@capacitor/app';
import { SystemBars, SystemBarsStyle } from '@capacitor/core';
import type { Theme } from '$lib/state/schema';

/** The screens each tab opens on; «‹» on them has nowhere to go, so the system «Назад» closes the app. */
const TAB_ROOTS = new Set(['/', '/add', '/review/forward', '/review/cloze', '/settings', '/welcome']);

/** The Android «Назад»: one step back, or out of the app from a tab's own screen with nothing open over it. */
export function backAction(routeId: string | null, state: App.PageState): 'back' | 'exit' {
	if (state.sheet || state.wizardStep) return 'back';
	return routeId !== null && TAB_ROOTS.has(routeId) ? 'exit' : 'back';
}

/** Dark bar icons on a light page and light ones on a dark page; «Авто» leaves it to the system, as app.css does. */
export function barStyle(theme: Theme): `${SystemBarsStyle}` {
	if (theme === 'auto') return SystemBarsStyle.Default;
	return theme === 'dark' ? SystemBarsStyle.Dark : SystemBarsStyle.Light;
}

export function applyBarStyle(theme: Theme): void {
	SystemBars.setStyle({ style: barStyle(theme) as SystemBarsStyle }).catch((e) => console.warn('SystemBars', e));
}

/** The app's own wiring around the page. `where` reads the current route, as the layout sees it. */
export function startNativeShell(where: () => { routeId: string | null; state: App.PageState }): void {
	void App.addListener('backButton', () => {
		const { routeId, state } = where();
		if (backAction(routeId, state) === 'exit') void App.exitApp();
		else history.back();
	});
}
