import { locale } from '$lib/i18n/boot';
import { CHOOSE_LANGUAGE_KEY } from '$lib/i18n/locale';
import { newEntry } from '$lib/domain/learning';
import { bumpActivity, streakInfo } from '$lib/domain/streak';
import { dayKey } from '$lib/domain/time';
import { mirror, type Mirror } from './durable';
import { parseState, STORAGE_KEY } from './persist';
import type { AppState } from './schema';
import { makeSeed } from './seed';

function read(): string | null {
	try {
		return localStorage.getItem(STORAGE_KEY);
	} catch {
		return null;
	}
}

export const app: AppState = $state(parseState(read(), Date.now()));
// The language of this page is the saved one: a first run or a chooser pick is written down here.
app.settings.language = locale;

/** The day the app opened on, if its goal was already reached then: «Стрик засчитан» greets only a goal reached in this run. */
export const reachedAtLaunch: string | null = (() => {
	const day = dayKey(Date.now());
	return streakInfo(app.activity, app.settings.dailyGoal, day).goalReachedToday ? day : null;
})();

/** Set by wipeData: from then on nothing is saved, so the page cannot write the old state back before it reloads. */
let wiped = false;

/** Persist every change. Called once from the root layout. */
export function startPersistence(): void {
	$effect(() => {
		const json = JSON.stringify(app);
		if (wiped) return;
		mirror?.write(json);
		try {
			localStorage.setItem(STORAGE_KEY, json);
		} catch {
			// Private mode or quota: the prototype keeps working in memory.
		}
	});
}

export function isLearning(wordId: string): boolean {
	return wordId in app.learning;
}

/** A second toggle of the same word sooner than this is the second tap of a double tap. */
const TOGGLE_GUARD_MS = 400;
let lastToggle = { wordId: '', at: 0 };

/**
 * Tap on a search row or «Учить»: add the word, or remove it with all its progress.
 * A double tap would remove the word and add it back as new, silently wiping the progress,
 * so a repeat toggle of the same word within 400 ms is ignored. Returns whether it toggled.
 */
export function toggleLearning(wordId: string, now: number = Date.now()): boolean {
	const sinceLast = now - lastToggle.at;
	if (wordId === lastToggle.wordId && sinceLast >= 0 && sinceLast < TOGGLE_GUARD_MS) return false;
	lastToggle = { wordId, at: now };
	if (isLearning(wordId)) delete app.learning[wordId];
	else app.learning[wordId] = newEntry(wordId, now);
	return true;
}

export function addSeconds(seconds: number): void {
	app.activity = bumpActivity(app.activity, dayKey(Date.now()), { seconds });
}

export function countForStreak(now: number = Date.now()): void {
	app.activity = bumpActivity(app.activity, dayKey(now), { counted: 1 });
}

/** A word seen for the first time on either screen: counts for the streak and takes one of today's new-word slots. */
export function countIntroduction(now: number = Date.now()): void {
	app.activity = bumpActivity(app.activity, dayKey(now), { counted: 1, introduced: 1 });
}

/** New-word slots taken today on both screens; removing a word does not give its slot back. */
export function slotsUsedToday(now: number = Date.now()): number {
	return app.activity[dayKey(now)]?.introduced ?? 0;
}

/** Back to the demo seed in the current language: a state-reset helper for tests; the settings page wipes instead. */
export function resetDemo(): void {
	Object.assign(app, makeSeed(Date.now()));
	app.settings.language = locale;
	lastToggle = { wordId: '', at: 0 };
}

export interface WipeDeps {
	local: Pick<Storage, 'removeItem' | 'setItem'>;
	/** The app's durable copy; null on the site. */
	mirror: Mirror | null;
	reload(): void;
}

// Without the hash: a first run starts on the start screen, not in «Настройки».
const browserWipe = (): WipeDeps => ({ local: localStorage, mirror, reload: () => location.replace(location.pathname) });

/**
 * «Очистить все данные»: words, progress, settings and the language are gone, here and in the app's durable copy;
 * the reload opens on the language chooser, as a first run would, but asks whatever the browser language.
 */
export async function wipeData(deps: WipeDeps = browserWipe()): Promise<void> {
	wiped = true;
	try {
		deps.local.removeItem(STORAGE_KEY);
		deps.local.setItem(CHOOSE_LANGUAGE_KEY, '1');
	} catch {
		// Blocked storage held nothing to wipe.
	}
	await deps.mirror?.clear();
	deps.reload();
}

