import { brotliCompressSync } from 'node:zlib';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { loadWords, type LoadDeps } from './load';
import {
	CACHE_NAME,
	USED_KEY,
	cachedFetch,
	cleanDictionaries,
	dictionaryLocale,
	evictDictionary,
	prefetchDictionary,
	staleDictionaries,
	type CacheDeps
} from './dictionary-cache';

const WEEK = 7 * 24 * 3600 * 1000;
const cur = '/a/words.es.NEW.br';
const BYTES: Uint8Array<ArrayBuffer> = new Uint8Array([1, 2, 3]);
const ok = () => new Response(BYTES, { status: 200 });

/** An in-memory Cache API; `failPut` makes every write throw like a full quota. */
function fakeCaches(opts: { failPut?: boolean; failOpen?: boolean; seed?: string[] } = {}) {
	const store = new Map<string, Uint8Array<ArrayBuffer>>((opts.seed ?? []).map((url) => [url, BYTES]));
	const cache = {
		match: async (url: string) => (store.has(url) ? new Response(store.get(url) ?? null) : undefined),
		put: async (url: string, res: Response) => {
			if (opts.failPut) throw new DOMException('quota', 'QuotaExceededError');
			store.set(url, new Uint8Array(await res.arrayBuffer()));
		},
		keys: async () => [...store.keys()].map((url) => ({ url })),
		delete: async (req: { url: string } | string) => store.delete(typeof req === 'string' ? req : req.url)
	};
	const caches = {
		open: async (name: string) => {
			if (opts.failOpen) throw new Error('insecure context');
			expect(name).toBe(CACHE_NAME);
			return cache;
		}
	} as unknown as CacheStorage;
	return { caches, store };
}

/** A fetch that counts calls and answers `respond()`. */
function fakeFetch(respond: () => Response | Promise<Response> = ok) {
	const calls: string[] = [];
	const fetch = async (url: string) => {
		calls.push(url);
		return respond();
	};
	return { fetch, calls };
}

describe('dictionaryLocale', () => {
	test('reads the language out of a built file name, with or without a path', () => {
		expect(dictionaryLocale('/ActivateEnglish/assets/words.hi.Ab3-x_9.br')).toBe('hi');
		expect(dictionaryLocale('https://x.dev/a/words.es.H.br')).toBe('es');
	});
	test('a language that is not in LOCALES, or not a dictionary at all, is null', () => {
		expect(dictionaryLocale('/a/words.pt.H.br')).toBeNull();
		expect(dictionaryLocale('/a/other.bin')).toBeNull();
		expect(dictionaryLocale('/a/words.ru.H.json')).toBeNull();
	});
});

describe('staleDictionaries', () => {
	test('other hashes of the current language, languages unused for a week, unknown entries', () => {
		const cached = [
			cur,
			'/a/words.es.OLD.br',
			'/a/words.ru.X.br',
			'/a/words.hi.Y.br',
			'/a/words.pt.Z.br',
			'/a/words.tr.Z.br',
			'/a/other.bin'
		];
		const used = { es: 1000, ru: 1000 - WEEK + 1, hi: 1000 - WEEK };
		expect(staleDictionaries(cached, cur, used, 1000).sort()).toEqual(
			['/a/other.bin', '/a/words.hi.Y.br', '/a/words.es.OLD.br', '/a/words.pt.Z.br', '/a/words.tr.Z.br'].sort()
		);
	});
	test('a language that was never recorded cannot be proven recent: stale', () => {
		expect(staleDictionaries(['/a/words.hi.Y.br'], cur, {}, 1000)).toEqual(['/a/words.hi.Y.br']);
	});
	test('the current file stays even when the language has no record yet', () => {
		expect(staleDictionaries([cur], cur, {}, 1000)).toEqual([]);
	});
});

describe('cachedFetch', () => {
	test('cache hit skips the network', async () => {
		const { caches } = fakeCaches({ seed: ['/a/words.es.H.br'] });
		const net = fakeFetch();
		const res = await cachedFetch('/a/words.es.H.br', { caches, fetch: net.fetch });
		expect(new Uint8Array(await res.arrayBuffer())).toEqual(BYTES);
		expect(net.calls).toEqual([]);
	});
	test('a miss fetches and stores; the next call is served from the cache', async () => {
		const { caches, store } = fakeCaches();
		const net = fakeFetch();
		const deps: CacheDeps = { caches, fetch: net.fetch };
		const res = await cachedFetch('/a/words.es.H.br', deps);
		expect(new Uint8Array(await res.arrayBuffer())).toEqual(BYTES);
		expect(store.has('/a/words.es.H.br')).toBe(true);
		await cachedFetch('/a/words.es.H.br', deps);
		expect(net.calls).toHaveLength(1);
	});
	test('a non-OK response is returned but not stored', async () => {
		const { caches, store } = fakeCaches();
		const net = fakeFetch(() => new Response('gone', { status: 404 }));
		const res = await cachedFetch('/a/words.es.H.br', { caches, fetch: net.fetch });
		expect(res.status).toBe(404);
		expect(store.size).toBe(0);
	});
	test('caches.open throws → plain fetch result', async () => {
		const { caches } = fakeCaches({ failOpen: true });
		const net = fakeFetch();
		const res = await cachedFetch('/a/words.es.H.br', { caches, fetch: net.fetch });
		expect(new Uint8Array(await res.arrayBuffer())).toEqual(BYTES);
	});
	test('no Cache API at all (insecure context) → plain fetch result', async () => {
		const net = fakeFetch();
		const res = await cachedFetch('/a/words.es.H.br', { caches: undefined, fetch: net.fetch });
		expect(new Uint8Array(await res.arrayBuffer())).toEqual(BYTES);
	});
	test('cache.put throws (quota) → the response is still returned whole', async () => {
		const { caches } = fakeCaches({ failPut: true });
		const net = fakeFetch();
		const res = await cachedFetch('/a/words.es.H.br', { caches, fetch: net.fetch });
		expect(new Uint8Array(await res.arrayBuffer())).toEqual(BYTES);
	});
	test('a network error still rejects: the caller retries', async () => {
		const { caches } = fakeCaches();
		const fetch = async () => {
			throw new TypeError('offline');
		};
		await expect(cachedFetch('/a/words.es.H.br', { caches, fetch })).rejects.toThrow('offline');
	});
});

describe('a stored answer that will not decode', () => {
	beforeEach(() => {
		vi.spyOn(console, 'warn').mockImplementation(() => {});
	});
	afterEach(() => {
		vi.restoreAllMocks();
	});

	const WORDS = [{ id: 'go', word: 'go' }];
	const GOOD = new Uint8Array(brotliCompressSync(Buffer.from(JSON.stringify(WORDS))));

	test('a captive portal page stored under the URL is dropped, and the retry reaches the network', async () => {
		const { caches, store } = fakeCaches();
		let online = false;
		const net = fakeFetch(() => (online ? new Response(GOOD) : new Response('<html>portal</html>')));
		const deps: LoadDeps = {
			fetch: (url) => cachedFetch(url, { caches, fetch: net.fetch }),
			discard: (url) => evictDictionary(url, { caches, fetch: net.fetch }),
			wait: async () => {
				online = true; // the network is back by the time the retry runs
			},
			onRetry: () => {},
			reloadOnce: () => {}
		};
		expect(await loadWords('/a/words.es.H.br', deps)).toEqual(WORDS);
		expect(net.calls).toHaveLength(2);
		expect(store.get('/a/words.es.H.br')).toEqual(GOOD);
	});

	test('a redirected 200 is returned but never stored', async () => {
		const { caches, store } = fakeCaches();
		const redirected = () => {
			const res = new Response('<html>portal</html>');
			Object.defineProperty(res, 'redirected', { value: true });
			return res;
		};
		const net = fakeFetch(redirected);
		const res = await cachedFetch('/a/words.es.H.br', { caches, fetch: net.fetch });
		expect(res.status).toBe(200);
		expect(store.size).toBe(0);
	});
});

describe('prefetchDictionary', () => {
	test('resolves once the file is in the cache', async () => {
		const { caches, store } = fakeCaches();
		const net = fakeFetch();
		await prefetchDictionary('/a/words.hi.H.br', new AbortController().signal, { caches, fetch: net.fetch });
		expect(store.has('/a/words.hi.H.br')).toBe(true);
	});
	test('resolves without the network when it is already cached', async () => {
		const { caches } = fakeCaches({ seed: ['/a/words.hi.H.br'] });
		const net = fakeFetch();
		await prefetchDictionary('/a/words.hi.H.br', new AbortController().signal, { caches, fetch: net.fetch });
		expect(net.calls).toEqual([]);
	});
	test('rejects on a network error and on a non-OK answer', async () => {
		const { caches } = fakeCaches();
		const signal = new AbortController().signal;
		const down = async () => {
			throw new TypeError('offline');
		};
		await expect(prefetchDictionary('/a/words.hi.H.br', signal, { caches, fetch: down })).rejects.toThrow('offline');
		const gone = fakeFetch(() => new Response('', { status: 404 }));
		await expect(prefetchDictionary('/a/words.hi.H.br', signal, { caches, fetch: gone.fetch })).rejects.toThrow('404');
	});
	test('rejects with AbortError when aborted mid-flight, even if the fetch ignores the signal', async () => {
		const { caches } = fakeCaches();
		const controller = new AbortController();
		const hang = () => new Promise<Response>(() => {});
		const promise = prefetchDictionary('/a/words.hi.H.br', controller.signal, { caches, fetch: hang });
		controller.abort();
		await expect(promise).rejects.toMatchObject({ name: 'AbortError' });
	});
	test('an already aborted signal rejects before any request', async () => {
		const { caches } = fakeCaches();
		const net = fakeFetch();
		const controller = new AbortController();
		controller.abort();
		await expect(
			prefetchDictionary('/a/words.hi.H.br', controller.signal, { caches, fetch: net.fetch })
		).rejects.toMatchObject({ name: 'AbortError' });
		expect(net.calls).toEqual([]);
	});
});

describe('cleanDictionaries', () => {
	function storageOf(initial?: string) {
		const data = new Map<string, string>(initial === undefined ? [] : [[USED_KEY, initial]]);
		return {
			data,
			storage: { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) }
		};
	}
	const base = 'https://x.dev/ActivateEnglish/';
	const url = (name: string) => `${base}assets/${name}`;

	test('marks the language as used and removes what went stale', async () => {
		const now = 5 * WEEK;
		const seed = [url('words.es.NEW.br'), url('words.es.OLD.br'), url('words.ru.R.br'), url('words.hi.H.br')];
		const { caches, store } = fakeCaches({ seed });
		const { data, storage } = storageOf(JSON.stringify({ ru: now - 1000, hi: now - 2 * WEEK }));
		await cleanDictionaries('assets/words.es.NEW.br', 'es', now, { caches, fetch: fakeFetch().fetch, storage, base });
		expect([...store.keys()].sort()).toEqual([url('words.es.NEW.br'), url('words.ru.R.br')].sort());
		expect(JSON.parse(data.get(USED_KEY)!)).toEqual({ ru: now - 1000, hi: now - 2 * WEEK, es: now });
	});
	test('unreadable saved times count as none; storage and cache failures do not throw', async () => {
		const { caches, store } = fakeCaches({ seed: [url('words.hi.H.br')] });
		const { storage } = storageOf('not json');
		await cleanDictionaries('assets/words.es.NEW.br', 'es', 1000, { caches, fetch: fakeFetch().fetch, storage, base });
		expect(store.has(url('words.hi.H.br'))).toBe(false);
		const broken = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); } };
		await cleanDictionaries('assets/words.es.NEW.br', 'es', 1000, { caches: undefined, fetch: fakeFetch().fetch, storage: broken, base });
	});
});
