import { dictionaryUrl } from '$lib/content';
import { isNative } from '$lib/platform';
import { mirror as appMirror, type Mirror } from '$lib/state/durable';
import { prefetchDictionary } from '$lib/content/dictionary-cache';
import { STORAGE_KEY } from '$lib/state/persist';
import { app } from '$lib/state/store.svelte';
import { locale } from './boot';
import type { Locale } from './locale';

/** The raw `activateenglish:v1` blob. */
export interface BlobStorage {
	read(): string | null;
	write(json: string): void;
}

export interface SwitchDeps {
	/** The language's dictionary file; null when the words are bundled and there is nothing to download. */
	url(l: Locale): string | null;
	/** Resolves once the file is in the cache; rejects on a network error or abort. */
	prefetch(url: string, signal: AbortSignal): Promise<void>;
	/** Keeps the choice for the next page load. */
	save(l: Locale): void;
	reload(): void | Promise<void>;
}

/**
 * The language screen shows this: `loading` while the chosen language's dictionary downloads (and until the reload),
 * `offline` when it could not, `target` is the language asked for.
 */
export const languageSwitch: { status: 'idle' | 'loading' | 'offline'; target: Locale | null } = $state({
	status: 'idle',
	target: null
});

/**
 * Writes `settings.language` straight into the saved blob, synchronously: the persistence effect
 * may not run before `location.reload()`. Nothing saved, or a blob that is not an object: nothing is written.
 * A storage that throws (private mode, quota) is the same as nothing saved; the in-memory state still holds the choice.
 */
export function saveLanguage(next: Locale, storage: BlobStorage): void {
	try {
		const json = storage.read();
		if (!json) return;
		const raw: unknown = JSON.parse(json);
		if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return;
		const blob = raw as Record<string, unknown>;
		const settings = blob.settings !== null && typeof blob.settings === 'object' && !Array.isArray(blob.settings) ? blob.settings : {};
		storage.write(JSON.stringify({ ...blob, settings: { ...settings, language: next } }));
	} catch {
		// Unreadable blob or blocked storage: nothing to keep the choice in, the reload picks the browser language.
	}
}

/** localStorage, and the app's durable copy first: a blocked localStorage must not cost the app the choice. */
const storageFor = (mirror: Mirror | null): BlobStorage => ({
	read: () => localStorage.getItem(STORAGE_KEY),
	write: (json) => {
		mirror?.write(json);
		localStorage.setItem(STORAGE_KEY, json);
	}
});

const browserStorage = storageFor(appMirror);

/**
 * The choice for the next page load. `app` gets it too: the persistence effect re-saves the whole
 * in-memory state around a reload, and a stale language there would undo the blob written by saveLanguage.
 */
export function rememberLanguage(next: Locale, storage: BlobStorage = browserStorage): void {
	app.settings.language = next;
	saveLanguage(next, storage);
}

/** In the app every language's dictionary is in the package: nothing to download before the reload. */
export const switchDepsFor = (native: boolean, mirror: Mirror | null = appMirror): SwitchDeps => ({
	url: native ? () => null : dictionaryUrl,
	prefetch: (url, signal) => prefetchDictionary(url, signal),
	save: (l) => rememberLanguage(l, storageFor(mirror)),
	// The durable copy is written before the page goes: the reload must not land on the old language.
	reload: async () => {
		await mirror?.flush();
		location.reload();
	}
});

const browserDeps = switchDepsFor(isNative);

/** The switch in progress; a newer choice or a cancel aborts it, and an aborted one never saves or reloads. */
let current: AbortController | null = null;

/** Stops the download in progress, if any, and puts the screen back as it was. */
export function cancelLanguageSwitch(): void {
	current?.abort();
	current = null;
	languageSwitch.status = 'idle';
	languageSwitch.target = null;
}

/**
 * Downloads the new language's dictionary into the cache first, so the reload does not land on a page without words,
 * then saves the choice and reloads. The last choice wins: an earlier one still downloading is aborted.
 * Choosing the page's own language only cancels a switch in progress.
 */
export async function chooseLanguage(next: Locale, deps: SwitchDeps = browserDeps): Promise<void> {
	cancelLanguageSwitch();
	if (next === locale) return;
	const url = deps.url(next);
	if (url !== null) {
		const controller = new AbortController();
		current = controller;
		languageSwitch.status = 'loading';
		languageSwitch.target = next;
		try {
			await deps.prefetch(url, controller.signal);
		} catch {
			if (current === controller) {
				current = null;
				languageSwitch.status = 'offline';
			}
			return;
		}
		if (current !== controller) return;
		// Still `loading`: the indicator stays until the page goes.
		current = null;
	}
	deps.save(next);
	await deps.reload();
}
