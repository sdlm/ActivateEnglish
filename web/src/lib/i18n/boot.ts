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
	/** Asks the user: nothing was saved and the browser language is not one of ours. */
	choose(): Promise<Locale>;
}

/** The user's pick after a wipe, else the saved language, else the browser's, else the user's pick. */
export async function resolveLocale(deps: BootDeps): Promise<Locale> {
	let mustChoose = false;
	try {
		mustChoose = deps.mustChoose();
	} catch {
		// Private mode: no wipe to remember.
	}
	if (mustChoose) return deps.choose();
	let json: string | null = null;
	try {
		json = deps.read();
	} catch {
		// Private mode: the same as nothing saved.
	}
	return detectLocale(savedLanguage(json), deps.languages) ?? (await deps.choose());
}

/** Lucide «languages», inlined: this runs before any component exists. */
const ICON =
	'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
	'<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg>';

/** Draws the language list into `#boot`; resolves on a tap and puts the loading text back. */
function chooseInPage(): Promise<Locale> {
	const boot = document.getElementById('boot');
	if (!boot) return Promise.resolve('ru');
	hideSplash();
	return new Promise((resolve) => {
		boot.className = 'lang-choice';
		boot.innerHTML = ICON;
		for (const code of LOCALES) {
			const button = document.createElement('button');
			button.type = 'button';
			button.textContent = LOCALE_NAMES[code];
			button.lang = code;
			button.addEventListener('click', () => {
				boot.className = '';
				boot.textContent = m.boot_loading({}, { locale: code });
				resolve(code);
			});
			boot.append(button);
		}
	});
}

const browserDeps: BootDeps = {
	read: () => localStorage.getItem(STORAGE_KEY),
	get languages() {
		return navigator.languages;
	},
	mustChoose: () => localStorage.getItem(CHOOSE_LANGUAGE_KEY) !== null,
	// The pick is saved with the state (store.svelte.ts): a launch after this one need not ask again.
	choose: async () => {
		const picked = await chooseInPage();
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
