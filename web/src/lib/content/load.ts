import { decompress } from 'brotli/decompress';
import { m } from '$lib/paraglide/messages';
import { isNative } from '$lib/platform';
import { cachedFetch, evictDictionary } from './dictionary-cache';
import type { Word } from './types';

const RELOADED_KEY = 'activateenglish:words-reloaded';

export interface LoadDeps {
	fetch: (url: string) => Promise<Response>;
	/** Resolves after `ms`, or sooner when the network comes back. */
	wait: (ms: number) => Promise<void>;
	/** Forgets what a failed attempt stored, so the next one goes to the network instead of the same bad answer. */
	discard: (url: string) => Promise<void>;
	/** An attempt failed; another one follows. */
	onRetry: () => void;
	/** The file is gone: this page belongs to an older build. Reloads at most once per URL and session. */
	reloadOnce: (url: string) => void;
}

const webDeps: LoadDeps = {
	fetch: (url) => cachedFetch(url),
	discard: (url) => evictDictionary(url),
	wait: (ms) =>
		new Promise((resolve) => {
			const done = () => {
				clearTimeout(timer);
				removeEventListener('online', done);
				resolve();
			};
			const timer = setTimeout(done, ms);
			addEventListener('online', done);
		}),
	onRetry: () => {
		const boot = document.getElementById('boot');
		if (boot) boot.textContent = m.boot_retry();
	},
	reloadOnce: (url) => {
		try {
			// Keyed by URL: the same missing file never reloads twice, a newer build's file may.
			if (sessionStorage.getItem(RELOADED_KEY) === url) return;
			sessionStorage.setItem(RELOADED_KEY, url);
		} catch {
			return; // No storage, no guard against a reload loop: keep retrying instead.
		}
		location.reload();
	}
};

/**
 * The app reads its dictionaries from the package: no Cache API to keep or drop them in,
 * and a missing file is not a newer build to reload into.
 */
const nativeDeps: LoadDeps = {
	...webDeps,
	fetch: (url) => fetch(url),
	discard: async () => {},
	reloadOnce: () => {}
};

export const loadDepsFor = (native: boolean): LoadDeps => (native ? nativeDeps : webDeps);

const browserDeps = loadDepsFor(isNative);

/** Pause before the next attempt: 1, 2, 4, 8, 16, then 30 s. */
export function retryDelay(attempt: number): number {
	return Math.min(1000 * 2 ** attempt, 30_000);
}

/** Brotli-compressed JSON array → words; plain JSON too, when the host already decoded it. Throws on anything else. */
export function decodeWords(bytes: Uint8Array): Word[] {
	// Our lgwin-24 brotli stream starts with a byte whose low nibble is 0xF, so it is never `[` (0x5B).
	const json = bytes[0] === 0x5b ? bytes : decompress(bytes);
	const words: unknown = JSON.parse(new TextDecoder().decode(json));
	if (!Array.isArray(words)) throw new Error('the dictionary holds no list');
	return words as Word[];
}

/** Fetches the dictionary until it arrives whole: the app has nothing to show without it. */
export async function loadWords(url: string, deps: LoadDeps = browserDeps): Promise<Word[]> {
	for (let attempt = 0; ; attempt++) {
		let answered = false;
		try {
			const res = await deps.fetch(url);
			answered = true;
			if (res.status === 404) deps.reloadOnce(url);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			return decodeWords(new Uint8Array(await res.arrayBuffer()));
		} catch (e) {
			console.warn('loadWords', e);
			// A body that arrived but would not decode may sit in the cache (a portal's page): drop it before retrying.
			if (answered) await deps.discard(url);
			deps.onRetry();
			await deps.wait(retryDelay(attempt));
		}
	}
}
