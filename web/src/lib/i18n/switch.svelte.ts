import { STORAGE_KEY } from '$lib/state/persist';
import { app } from '$lib/state/store.svelte';
import type { Locale } from './locale';

/** The raw `vocabroutine:v1` blob. */
export interface BlobStorage {
	read(): string | null;
	write(json: string): void;
}

export interface SwitchDeps {
	storage: BlobStorage;
	reload(): void;
}

/**
 * Part B (preloading the new dictionary) drives this: `loading` while it downloads, `offline` when it cannot,
 * `target` is the language asked for. Part A reloads at once and leaves it idle.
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

const browserDeps: SwitchDeps = {
	storage: {
		read: () => localStorage.getItem(STORAGE_KEY),
		write: (json) => localStorage.setItem(STORAGE_KEY, json)
	},
	reload: () => location.reload()
};

/**
 * Picks the language of the next page load. `app` gets it too: the persistence effect re-saves the whole
 * in-memory state around a reload, and a stale language there would undo the blob written below.
 */
export async function chooseLanguage(next: Locale, deps: SwitchDeps = browserDeps): Promise<void> {
	app.settings.language = next;
	saveLanguage(next, deps.storage);
	deps.reload();
}
