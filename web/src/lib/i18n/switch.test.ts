import { beforeEach, describe, expect, test, vi } from 'vitest';
import { app } from '$lib/state/store.svelte';
import { chooseLanguage, saveLanguage } from './switch.svelte';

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

describe('chooseLanguage', () => {
	beforeEach(() => {
		app.settings.language = 'ru';
	});

	test('writes the blob, updates the in-memory state and reloads, in that order', async () => {
		const storage = cell(JSON.stringify(blob));
		const order: string[] = [];
		const write = storage.write;
		storage.write = vi.fn((json: string) => {
			order.push('write');
			write(json);
		});
		const reload = vi.fn(() => {
			order.push(`reload with ${app.settings.language}`);
		});
		await chooseLanguage('es', { storage, reload });
		// The persistence effect re-saves `app`: it must already hold the new language, or it would undo the raw write.
		expect(app.settings.language).toBe('es');
		expect(JSON.parse(storage.value!).settings.language).toBe('es');
		expect(reload).toHaveBeenCalledTimes(1);
		expect(order).toEqual(['write', 'reload with es']);
	});

	test('still reloads when the blob cannot be written', async () => {
		const reload = vi.fn();
		await chooseLanguage('es', { storage: cell(null), reload });
		expect(app.settings.language).toBe('es');
		expect(reload).toHaveBeenCalledTimes(1);
	});
});
