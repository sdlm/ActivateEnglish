import { isLocale, type Locale } from '$lib/i18n/locale';

/** The Cache API bucket for dictionary files; the service worker's precache is a different one. */
export const CACHE_NAME = 'activateenglish-dictionaries';
/** localStorage: `Partial<Record<Locale, number>>`, when each language last launched the app. */
export const USED_KEY = 'activateenglish:dictionaries';

const WEEK = 7 * 24 * 3600 * 1000;

type Used = Partial<Record<Locale, number>>;

export interface CacheDeps {
	/** Undefined where there is no Cache API (insecure context, old browsers). */
	caches: CacheStorage | undefined;
	fetch: (url: string, init?: RequestInit) => Promise<Response>;
}

export interface CleanDeps extends CacheDeps {
	storage: Pick<Storage, 'getItem' | 'setItem'> | undefined;
	/** What relative dictionary URLs resolve against, to compare them with the cache's absolute keys. */
	base: string;
}

const browserDeps: CacheDeps = {
	get caches() {
		return typeof caches === 'undefined' ? undefined : caches;
	},
	fetch: (url, init) => fetch(url, init)
};

/** The cache bucket, or undefined when it cannot be opened: every caller then falls back to the network. */
async function openCache(deps: CacheDeps): Promise<Cache | undefined> {
	try {
		return await deps.caches?.open(CACHE_NAME);
	} catch {
		return undefined;
	}
}

/** Rejects with the abort reason (an AbortError by default) as soon as `signal` fires, whatever `promise` does. */
function rejectOnAbort<T>(promise: Promise<T>, signal: AbortSignal): Promise<T> {
	return new Promise<T>((resolve, reject) => {
		const onAbort = () => reject(signal.reason);
		signal.addEventListener('abort', onAbort, { once: true });
		promise.then(resolve, reject).finally(() => signal.removeEventListener('abort', onAbort));
	});
}

/** From the cache; otherwise from the network, and a successful answer is stored. Any Cache API failure means a plain fetch. */
export async function cachedFetch(url: string, deps: CacheDeps = browserDeps, signal?: AbortSignal): Promise<Response> {
	const cache = await openCache(deps);
	try {
		const hit = await cache?.match(url);
		if (hit) return hit;
	} catch {
		// A broken cache is a miss.
	}
	const res = await deps.fetch(url, signal ? { signal } : undefined);
	// A redirected 200 is likely a captive portal's page, not our file; never keep it.
	if (cache && res.ok && !res.redirected) {
		try {
			// The clone is read by the cache while the caller reads `res`.
			await cache.put(url, res.clone());
		} catch {
			// Quota or a failed write: the dictionary still loads, it is just not kept.
		}
	}
	return res;
}

/** Drops one file from the cache, e.g. an answer that stored fine but would not decode; never throws. */
export async function evictDictionary(url: string, deps: CacheDeps = browserDeps): Promise<void> {
	try {
		await (await openCache(deps))?.delete(url);
	} catch {
		// Nothing to drop it from.
	}
}

/** Resolves once the file is in the cache (or was already, or the cache is unusable); rejects on a network error, a non-OK answer or abort. */
export async function prefetchDictionary(url: string, signal: AbortSignal, deps: CacheDeps = browserDeps): Promise<void> {
	signal.throwIfAborted();
	const res = await rejectOnAbort(cachedFetch(url, deps, signal), signal);
	// Stored by now, if it could be; nobody reads this body. Not awaited: a cancel waits for the other half of a tee.
	void res.body?.cancel().catch(() => {});
	if (!res.ok) throw new Error(`HTTP ${res.status}`);
}

/** `words.<lang>.<hash>.br` → the language; null for anything else, languages outside LOCALES included. */
export function dictionaryLocale(url: string): Locale | null {
	const lang = /words\.([a-z]{2})\.[^/]*\.br$/.exec(url)?.[1];
	return isLocale(lang) ? lang : null;
}

/**
 * Cached entries to delete: everything but `currentUrl` that is another build of the current language,
 * a language not launched for a week (or never recorded), or not a dictionary of ours.
 */
export function staleDictionaries(cached: string[], currentUrl: string, used: Used, now: number): string[] {
	const current = dictionaryLocale(currentUrl);
	return cached.filter((url) => {
		if (url === currentUrl) return false;
		const locale = dictionaryLocale(url);
		if (locale === null || locale === current) return true;
		const last = used[locale];
		return last === undefined || now - last >= WEEK;
	});
}

const browserCleanDeps = (): CleanDeps => {
	let storage: Storage | undefined;
	try {
		storage = localStorage;
	} catch {
		// Blocked storage: no record of use, so other languages' files count as stale.
	}
	return { ...browserDeps, storage, base: location.href };
};

function readUsed(storage: CleanDeps['storage']): Used {
	try {
		const raw: unknown = JSON.parse(storage?.getItem(USED_KEY) ?? '{}');
		if (raw === null || typeof raw !== 'object') return {};
		const used: Used = {};
		for (const [key, value] of Object.entries(raw)) {
			if (isLocale(key) && typeof value === 'number') used[key] = value;
		}
		return used;
	} catch {
		return {};
	}
}

/** Notes that `current` launched the app now, then drops the cached dictionaries that are no longer needed. */
export async function cleanDictionaries(
	currentUrl: string,
	current: Locale,
	now: number,
	deps: CleanDeps = browserCleanDeps()
): Promise<void> {
	const used = readUsed(deps.storage);
	used[current] = now;
	try {
		deps.storage?.setItem(USED_KEY, JSON.stringify(used));
	} catch {
		// Nothing to write to; the cleanup below still works from what was read.
	}
	const cache = await openCache(deps);
	if (!cache) return;
	const requests = await cache.keys();
	const absolute = new URL(currentUrl, deps.base).href;
	const stale = new Set(staleDictionaries(requests.map((r) => r.url), absolute, used, now));
	await Promise.all(requests.filter((r) => stale.has(r.url)).map((r) => cache.delete(r)));
}
