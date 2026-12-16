import { CHOOSE_LANGUAGE_KEY, LOCALES, LOCALE_NAMES, detectLocale, isLocale, savedLanguage, type Locale } from './locale';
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
	/**
	 * The mark that asks for the language screen whatever is saved: a language (back from the wizard's screen 2, preselected)
	 * or anything else (a wipe: the browser's language preselected). Null: no mark. May throw where storage is blocked.
	 */
	chooseMark(): string | null;
	/** Asks the user (screen 1 of the wizard), `preselected` already picked. */
	choose(preselected: Locale | null): Promise<Locale>;
}

/** The saved language; else, on a first run, after a wipe or back from screen 2, the user's pick. */
export async function resolveLocale(deps: BootDeps): Promise<Locale> {
	let mark: string | null = null;
	try {
		mark = deps.chooseMark();
	} catch {
		// Private mode: no mark to remember.
	}
	if (mark !== null) return deps.choose(isLocale(mark) ? mark : detectLocale(null, deps.languages));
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
/** After a tap on a language «Дальше» counts down this many seconds, then goes on by itself. */
const COUNTDOWN = 3;
const SWIPE_MIN = 50;

/**
 * Draws the wizard's first screen into `#boot`; resolves with the picked language and puts the loading text back.
 * Nothing picked: no «Дальше», no swipe, a tap on a language is the way on. A language picked: «Дальше» and a swipe left go on;
 * a tap on a language also starts a countdown on «Дальше» that goes on by itself.
 */
function chooseInPage(preselected: Locale | null): Promise<Locale> {
	const boot = document.getElementById('boot');
	if (!boot) return Promise.resolve(preselected ?? 'ru');
	hideSplash();
	return new Promise((resolve) => {
		let picked = preselected;
		let left = 0;
		let timer: ReturnType<typeof setInterval> | undefined;
		boot.className = 'lang-choice';
		boot.innerHTML = ICON;
		const buttons = new Map<Locale, HTMLButtonElement>();
		const next = document.createElement('button');
		next.type = 'button';
		next.className = 'lc-next';
		const render = () => {
			for (const [code, button] of buttons) button.setAttribute('aria-pressed', String(code === picked));
			next.hidden = picked === null;
			if (picked !== null) next.textContent = m.wizard_next({}, { locale: picked }) + (left > 0 ? ` · ${left}` : '');
		};
		const go = () => {
			if (picked === null) return;
			clearInterval(timer);
			boot.className = '';
			boot.textContent = m.boot_loading({}, { locale: picked });
			resolve(picked);
		};
		for (const code of LOCALES) {
			const button = document.createElement('button');
			button.type = 'button';
			button.textContent = LOCALE_NAMES[code];
			button.lang = code;
			button.addEventListener('click', () => {
				picked = code;
				left = COUNTDOWN;
				clearInterval(timer);
				timer = setInterval(() => {
					left -= 1;
					if (left > 0) render();
					else go();
				}, 1000);
				render();
			});
			buttons.set(code, button);
			boot.append(button);
		}
		next.addEventListener('click', go);
		// Swipe left goes on, as on the wizard's other screens; only once a language is picked.
		let from: { id: number; x: number; y: number } | null = null;
		boot.addEventListener('pointerdown', (e) => {
			if (e.isPrimary && e.button === 0) from = { id: e.pointerId, x: e.clientX, y: e.clientY };
		});
		boot.addEventListener('pointerup', (e) => {
			if (!from || e.pointerId !== from.id) return;
			const dx = e.clientX - from.x;
			const dy = e.clientY - from.y;
			from = null;
			if (dx <= -SWIPE_MIN && Math.abs(dx) >= Math.abs(dy) * 1.5) go();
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

/** Back from the wizard's screen 2 to the language screen: it comes before the app, so the page reloads onto it, this language picked. */
export function backToLanguageScreen(): void {
	try {
		localStorage.setItem(CHOOSE_LANGUAGE_KEY, locale);
	} catch {
		// Blocked storage: the reload lands on screen 2 again, nothing lost.
	}
	location.reload();
}

const browserDeps: BootDeps = {
	read: () => localStorage.getItem(STORAGE_KEY),
	get languages() {
		return navigator.languages;
	},
	chooseMark: () => localStorage.getItem(CHOOSE_LANGUAGE_KEY),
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
