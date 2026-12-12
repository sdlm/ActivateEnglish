import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { app } from '$lib/state/store.svelte';
import { locale } from './boot';
import { LOCALES, type Locale } from './locale';
import { cancelLanguageSwitch, chooseLanguage, languageSwitch, rememberLanguage, saveLanguage, switchDepsFor, type SwitchDeps } from './switch.svelte';

const blob = {
	version: 1,
	settings: { theme: 'dark', language: 'ru', dailyGoal: 20 },
	learning: { w1: { wordId: 'w1', box: 3 } },
	activity: { '2026-11-17': { seconds: 60 } }
};

/** A fake localStorage cell. */
function cell(initial: string | null) {
	let value = initial;
	return {
		read: () => value,
		write: vi.fn((json: string) => {
			value = json;
		}),
		get value() {
			return value;
		}
	};
}

describe('saveLanguage', () => {
	test('writes the language into the blob and leaves the rest alone', () => {
		const storage = cell(JSON.stringify(blob));
		saveLanguage('es', storage);
		const saved = JSON.parse(storage.value!);
		expect(saved.settings.language).toBe('es');
		expect(saved.settings.theme).toBe('dark');
		expect(saved).toEqual({ ...blob, settings: { ...blob.settings, language: 'es' } });
	});

	test('a blob without a language gets one', () => {
		const { language: _, ...settings } = blob.settings;
		const storage = cell(JSON.stringify({ ...blob, settings }));
		saveLanguage('hi', storage);
		expect(JSON.parse(storage.value!).settings.language).toBe('hi');
	});

	test.each([
		['missing', undefined],
		['null', null],
		['a string', 'dark'],
		['an array', []]
	])('a blob whose settings are %s gets a settings object with the language', (_, settings) => {
		const { settings: _unused, ...rest } = blob;
		const storage = cell(JSON.stringify(settings === undefined ? rest : { ...rest, settings }));
		saveLanguage('es', storage);
		expect(JSON.parse(storage.value!)).toEqual({ ...rest, settings: { language: 'es' } });
	});

	test('nothing saved: nothing is written and nothing throws', () => {
		const storage = cell(null);
		expect(() => saveLanguage('es', storage)).not.toThrow();
		expect(storage.write).not.toHaveBeenCalled();
	});

	test.each([['not json'], ['null'], ['42'], ['[]']])('an unusable blob %s is left alone', (json) => {
		const storage = cell(json);
		expect(() => saveLanguage('es', storage)).not.toThrow();
		expect(storage.write).not.toHaveBeenCalled();
	});

	test('storage that throws on read or write does not throw', () => {
		const write = vi.fn();
		expect(() =>
			saveLanguage('es', {
				read: () => {
					throw new Error('blocked');
				},
				write
			})
		).not.toThrow();
		expect(write).not.toHaveBeenCalled();
		expect(() =>
			saveLanguage('es', {
				read: () => JSON.stringify(blob),
				write: () => {
					throw new Error('quota');
				}
			})
		).not.toThrow();
	});
});

describe('rememberLanguage', () => {
	beforeEach(() => {
		app.settings.language = 'ru';
	});

	test('updates the in-memory state and writes the blob', () => {
		// The persistence effect re-saves `app` around a reload: it must hold the new language, or it would undo the raw write.
		const storage = cell(JSON.stringify(blob));
		rememberLanguage('es', storage);
		expect(app.settings.language).toBe('es');
		expect(JSON.parse(storage.value!).settings.language).toBe('es');
	});

	test('still updates the in-memory state when the blob cannot be written', () => {
		rememberLanguage('es', cell(null));
		expect(app.settings.language).toBe('es');
	});
});

/** A prefetch the test resolves or rejects by hand. */
function pending() {
	let resolve!: () => void;
	let reject!: (e: unknown) => void;
	const promise = new Promise<void>((res, rej) => {
		resolve = res;
		reject = rej;
	});
	return { promise, resolve, reject };
}

/** Stub deps: every dictionary is a download, every prefetch waits for the test; `log` records the calls in order. */
function stubs() {
	const log: string[] = [];
	const calls: { url: string; signal: AbortSignal; done: ReturnType<typeof pending> }[] = [];
	const deps: SwitchDeps = {
		url: vi.fn((l: Locale) => `words.${l}.br`),
		prefetch: vi.fn((url: string, signal: AbortSignal) => {
			log.push(`prefetch ${url} while ${languageSwitch.status}`);
			const done = pending();
			calls.push({ url, signal, done });
			return done.promise;
		}),
		save: vi.fn((l: Locale) => log.push(`save ${l}`)),
		reload: vi.fn(() => void log.push('reload'))
	};
	return { deps, log, calls };
}

const abortError = () => new DOMException('aborted', 'AbortError');

describe('chooseLanguage', () => {
	afterEach(() => {
		cancelLanguageSwitch();
	});

	test('the page is in ru, so es and hi are other languages', () => {
		expect(locale).toBe('ru');
	});

	test('downloads the dictionary while loading, then saves and reloads, in that order', async () => {
		const { deps, log, calls } = stubs();
		const done = chooseLanguage('es', deps);
		expect(languageSwitch).toEqual({ status: 'loading', target: 'es' });
		expect(deps.save).not.toHaveBeenCalled();
		calls[0].done.resolve();
		await done;
		expect(log).toEqual(['prefetch words.es.br while loading', 'save es', 'reload']);
	});

	test('a bundled dictionary (no url): saves and reloads at once, without a download', async () => {
		const { deps, log } = stubs();
		deps.url = vi.fn(() => null);
		await chooseLanguage('es', deps);
		expect(deps.prefetch).not.toHaveBeenCalled();
		expect(log).toEqual(['save es', 'reload']);
	});

	test('a failed download: offline for that language, nothing saved, no reload', async () => {
		const { deps, calls } = stubs();
		const done = chooseLanguage('es', deps);
		calls[0].done.reject(new TypeError('Failed to fetch'));
		await done;
		expect(languageSwitch).toEqual({ status: 'offline', target: 'es' });
		expect(deps.save).not.toHaveBeenCalled();
		expect(deps.reload).not.toHaveBeenCalled();
	});

	test('cancel while downloading: the download is aborted, idle, and a late answer saves nothing and does not reload', async () => {
		const { deps, calls } = stubs();
		const done = chooseLanguage('es', deps);
		cancelLanguageSwitch();
		expect(calls[0].signal.aborted).toBe(true);
		expect(languageSwitch).toEqual({ status: 'idle', target: null });
		calls[0].done.resolve();
		await done;
		expect(deps.save).not.toHaveBeenCalled();
		expect(deps.reload).not.toHaveBeenCalled();
		expect(languageSwitch).toEqual({ status: 'idle', target: null });
	});

	test('cancel, then the aborted download rejects: still idle, not offline', async () => {
		const { deps, calls } = stubs();
		const done = chooseLanguage('es', deps);
		cancelLanguageSwitch();
		calls[0].done.reject(abortError());
		await done;
		expect(languageSwitch).toEqual({ status: 'idle', target: null });
		expect(deps.reload).not.toHaveBeenCalled();
	});

	test('a second choice while the first downloads: the first is aborted, one reload, into the last choice', async () => {
		const { deps, log, calls } = stubs();
		const first = chooseLanguage('es', deps);
		const second = chooseLanguage('hi', deps);
		expect(calls[0].signal.aborted).toBe(true);
		expect(languageSwitch).toEqual({ status: 'loading', target: 'hi' });
		// The first download answering late (or failing) must not win or show offline.
		calls[0].done.resolve();
		await first;
		expect(deps.reload).not.toHaveBeenCalled();
		expect(languageSwitch).toEqual({ status: 'loading', target: 'hi' });
		calls[1].done.resolve();
		await second;
		expect(deps.save).toHaveBeenCalledTimes(1);
		expect(deps.reload).toHaveBeenCalledTimes(1);
		expect(log.slice(-2)).toEqual(['save hi', 'reload']);
	});

	test('a second choice after the first failed: starts over from offline', async () => {
		const { deps, calls } = stubs();
		const first = chooseLanguage('es', deps);
		calls[0].done.reject(new TypeError('Failed to fetch'));
		await first;
		const second = chooseLanguage('hi', deps);
		expect(languageSwitch).toEqual({ status: 'loading', target: 'hi' });
		calls[1].done.resolve();
		await second;
		expect(deps.save).toHaveBeenCalledWith('hi');
		expect(deps.reload).toHaveBeenCalledTimes(1);
	});

	test('the current language: nothing happens', async () => {
		const { deps } = stubs();
		await chooseLanguage(locale, deps);
		expect(deps.url).not.toHaveBeenCalled();
		expect(deps.prefetch).not.toHaveBeenCalled();
		expect(deps.save).not.toHaveBeenCalled();
		expect(deps.reload).not.toHaveBeenCalled();
		expect(languageSwitch).toEqual({ status: 'idle', target: null });
	});

	test('the current language while another downloads: the switch is cancelled, the page stays as it is', async () => {
		const { deps, calls } = stubs();
		const done = chooseLanguage('es', deps);
		await chooseLanguage(locale, deps);
		expect(calls[0].signal.aborted).toBe(true);
		expect(languageSwitch).toEqual({ status: 'idle', target: null });
		calls[0].done.resolve();
		await done;
		expect(deps.reload).not.toHaveBeenCalled();
	});
});

describe('switchDepsFor(native)', () => {
	test('native: url is null for every locale', () => {
		for (const l of LOCALES) expect(switchDepsFor(true).url(l)).toBeNull();
	});

	test('native: switching never downloads and never reports offline', async () => {
		const other = LOCALES.find((l) => l !== locale)!;
		const deps = { ...switchDepsFor(true), prefetch: vi.fn(), save: vi.fn(), reload: vi.fn() };
		await chooseLanguage(other, deps);
		expect(deps.prefetch).not.toHaveBeenCalled();
		expect(languageSwitch.status).toBe('idle');
		expect(deps.save).toHaveBeenCalledWith(other);
		expect(deps.reload).toHaveBeenCalled();
	});
});

describe('switchDepsFor reload', () => {
	afterEach(() => vi.unstubAllGlobals());

	test('waits for the durable copy before the page goes', async () => {
		const log: string[] = [];
		vi.stubGlobal('location', { reload: () => log.push('reload') });
		const mirror = {
			write: vi.fn(),
			flush: vi.fn(async () => {
				await Promise.resolve();
				log.push('flushed');
			}),
			clear: vi.fn(async () => {})
		};
		await switchDepsFor(true, mirror).reload();
		expect(log).toEqual(['flushed', 'reload']);
	});

	test('the saved language reaches the mirror', () => {
		const mirror = { write: vi.fn(), flush: vi.fn(async () => {}), clear: vi.fn(async () => {}) };
		const storage = { getItem: () => JSON.stringify(blob), setItem: vi.fn() };
		vi.stubGlobal('localStorage', storage);
		switchDepsFor(true, mirror).save('es');
		expect(JSON.parse(mirror.write.mock.calls[0][0]).settings.language).toBe('es');
	});
});
