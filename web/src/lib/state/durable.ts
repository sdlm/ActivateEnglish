import { App } from '@capacitor/app';
import { Preferences } from '@capacitor/preferences';
import { isNative } from '$lib/platform';

/**
 * The app keeps its state in localStorage, as the site does, and a second copy here: the OS may wipe a WebView's
 * storage when the device runs low on space, but not the app's own preferences.
 */
export interface DurableStore {
	get(key: string): Promise<string | null>;
	set(key: string, value: string): Promise<void>;
	remove(key: string): Promise<void>;
}

export interface Mirror {
	/** Keeps `json` as the next value to store; stores it once writes pause for the mirror's delay. */
	write(json: string): void;
	/** Stores the pending value now; resolves once it is stored, or failed to be. */
	flush(): Promise<void>;
	/** Drops the pending value and removes the stored copy, after a store already on its way; never throws. */
	clear(): Promise<void>;
}

/** Mirrors STORAGE_KEY in state/persist.ts, which cannot be imported here: it leads back through content to i18n/boot. */
const STORAGE_KEY = 'activateenglish:v1';
const DELAY_MS = 500;

/**
 * Puts the durable copy back into an empty localStorage, before anything reads it. A non-empty localStorage is the
 * newer copy and is left alone. Returns whether it restored; never throws.
 */
export async function restoreFromDurable(
	local: Pick<Storage, 'getItem' | 'setItem'>,
	durable: DurableStore,
	key: string
): Promise<boolean> {
	try {
		if (local.getItem(key) !== null) return false;
		const saved = await durable.get(key);
		if (saved === null) return false;
		local.setItem(key, saved);
		return true;
	} catch (e) {
		console.warn('restoreFromDurable', e);
		return false;
	}
}

/** Every save of the app state would be a bridge call: the mirror keeps only the last one of a burst. */
export function createMirror(durable: DurableStore, key: string, delayMs: number): Mirror {
	let pending: string | null = null;
	let timer: ReturnType<typeof setTimeout> | undefined;
	let storing: Promise<void> = Promise.resolve();

	async function flush(): Promise<void> {
		clearTimeout(timer);
		timer = undefined;
		if (pending === null) return;
		const value = pending;
		pending = null;
		storing = durable.set(key, value).catch((e) => console.warn('mirror', e));
		await storing;
	}

	async function clear(): Promise<void> {
		clearTimeout(timer);
		timer = undefined;
		pending = null;
		await storing;
		try {
			await durable.remove(key);
		} catch (e) {
			console.warn('mirror clear', e);
		}
	}

	return {
		write(json) {
			pending = json;
			clearTimeout(timer);
			timer = setTimeout(() => void flush(), delayMs);
		},
		flush,
		clear
	};
}

export const preferencesStore: DurableStore = {
	get: async (key) => (await Preferences.get({ key })).value,
	set: (key, value) => Preferences.set({ key, value }),
	remove: (key) => Preferences.remove({ key })
};

/** Puts the durable copy back where the WebView storage lost it. Call once, before the state is first read. */
export const restoreAppState = (): Promise<boolean> =>
	isNative ? restoreFromDurable(localStorage, preferencesStore, STORAGE_KEY) : Promise.resolve(false);

function nativeMirror(): Mirror {
	const mirror = createMirror(preferencesStore, STORAGE_KEY, DELAY_MS);
	// Android may kill a paused app at any moment: a change still waiting for the delay is stored before that.
	void App.addListener('pause', () => void mirror.flush());
	document.addEventListener('visibilitychange', () => {
		if (document.visibilityState === 'hidden') void mirror.flush();
	});
	return mirror;
}

/** The app's mirror of the saved state; null on the site, which has only localStorage. */
export const mirror: Mirror | null = isNative && typeof document !== 'undefined' ? nativeMirror() : null;
