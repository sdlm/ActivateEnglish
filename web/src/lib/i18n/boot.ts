import { CHOOSE_LANGUAGE_KEY, LOCALES, LOCALE_NAMES, detectLocale, savedLanguage, type Locale } from './locale';
import { setLocale } from '$lib/paraglide/runtime';
import { m } from '$lib/paraglide/messages';
import { hideSplash } from '$lib/native/splash';
import { restoreAppState } from '$lib/state/durable';

/** Mirrors STORAGE_KEY in state/persist.ts, which cannot be imported here: it leads back through content to this module. */
const STORAGE_KEY = 'activateenglish:v1';

export interface BootDeps {
	/** The raw saved app state; may throw where storage is blocked. */
	read(): string | null;
	languages: readonly string[] | undefined;
	/** The user wiped their data: ask, whatever is saved or the browser says. May throw where storage is blocked. */
	mustChoose(): boolean;
	/** Asks the user (screen 1 of the wizard), the browser's language, when it is one of ours, already picked. */
	choose(preselected: Locale | null): Promise<Locale>;
}

/** The saved language; else, on a first run or after a wipe, the user's pick, with the browser's language preselected. */
export async function resolveLocale(deps: BootDeps): Promise<Locale> {
	let mustChoose = false;
	try {
		mustChoose = deps.mustChoose();
	} catch {
		// Private mode: no wipe to remember.
	}
	if (mustChoose) return deps.choose(detectLocale(null, deps.languages));
	let json: string | null = null;
	try {
		json = deps.read();
	} catch {
		// Private mode: the same as nothing saved.
	}
	return savedLanguage(json) ?? (await deps.choose(detectLocale(null, deps.languages)));
}

/** Lucide «languages», inlined: this runs before any component exists. */
const ICON =
	'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
	'<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg>';

const BAR_COUNT = 6;

/** Draws the wizard's first screen into `#boot`; resolves on «Дальше» with the picked language and puts the loading text back. */
function chooseInPage(preselected: Locale | null): Promise<Locale> {
	const boot = document.getElementById('boot');
	if (!boot) return Promise.resolve(preselected ?? 'ru');
	hideSplash();
	return new Promise((resolve) => {
		let picked = preselected;
		boot.className = 'lang-choice';
		boot.innerHTML = ICON;
		const buttons = new Map<Locale, HTMLButtonElement>();
		const next = document.createElement('button');
		next.type = 'button';
		next.className = 'lc-next';
		const render = () => {
			for (const [code, button] of buttons) button.setAttribute('aria-pressed', String(code === picked));
			next.disabled = picked === null;
			next.textContent = picked === null ? '→' : m.wizard_next({}, { locale: picked });
		};
		for (const code of LOCALES) {
			const button = document.createElement('button');
			button.type = 'button';
			button.textContent = LOCALE_NAMES[code];
			button.lang = code;
			button.addEventListener('click', () => {
				picked = code;
				render();
			});
			buttons.set(code, button);
			boot.append(button);
		}
		next.addEventListener('click', () => {
			if (picked === null) return;
			boot.className = '';
			boot.textContent = m.boot_loading({}, { locale: picked });
			resolve(picked);
		});
		const bars = document.createElement('div');
		bars.className = 'lc-bars';
		for (let i = 0; i < BAR_COUNT; i++) {
			const bar = document.createElement('i');
			if (i === 0) bar.className = 'on';
			bars.append(bar);
		}
		const foot = document.createElement('div');
		foot.className = 'lc-foot';
		foot.append(bars, next);
		boot.append(foot);
		render();
	});
}

const browserDeps: BootDeps = {
	read: () => localStorage.getItem(STORAGE_KEY),
	get languages() {
		return navigator.languages;
	},
	mustChoose: () => localStorage.getItem(CHOOSE_LANGUAGE_KEY) !== null,
	// The pick is saved with the state (store.svelte.ts): a launch after this one need not ask again.
	choose: async (preselected) => {
		const picked = await chooseInPage(preselected);
		try {
			localStorage.removeItem(CHOOSE_LANGUAGE_KEY);
		} catch {
			// Blocked storage held no mark either.
		}
		return picked;
	}
};

/** The language of this page: fixed for its lifetime, a change reloads. */
// The app: a WebView storage wiped by the OS gets the durable copy back before anything reads it.
if (typeof document !== 'undefined') {
	// Never stuck behind the launch screen, whatever happens on the way to the first screen.
	setTimeout(hideSplash, 5000);
	await restoreAppState();
}

export const locale: Locale = typeof document === 'undefined' ? 'ru' : await resolveLocale(browserDeps);

if (typeof document !== 'undefined') {
	setLocale(locale, { reload: false });
	document.documentElement.lang = locale;
	const boot = document.getElementById('boot');
	if (boot && !boot.className) boot.textContent = m.boot_loading();
}
