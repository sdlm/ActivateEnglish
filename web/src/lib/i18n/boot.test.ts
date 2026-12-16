import { beforeEach, expect, test, vi } from 'vitest';
import { locale, resolveLocale } from './boot';
import type { Locale } from './locale';

const choose = vi.fn(async (_preselected: Locale | null) => 'hi' as const);
beforeEach(() => choose.mockClear());

test('a saved language wins, no chooser', async () => {
	expect(await resolveLocale({ chooseMark: () => null, read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).not.toHaveBeenCalled();
});

test('first run with a supported browser language asks, preselecting it', async () => {
	await resolveLocale({ chooseMark: () => null, read: () => null, languages: ['es-MX'], choose });
	expect(choose).toHaveBeenCalledExactlyOnceWith('es');
});

test('first run with a hidden browser language asks with nothing preselected', async () => {
	await resolveLocale({ chooseMark: () => null, read: () => null, languages: ['pt-BR'], choose });
	expect(choose).toHaveBeenCalledExactlyOnceWith(null);
});

test('first run with an unsupported browser language asks with nothing preselected', async () => {
	expect(await resolveLocale({ chooseMark: () => null, read: () => null, languages: ['de'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledExactlyOnceWith(null);
});

test('storage that throws is treated as empty', async () =>
	expect(
		await resolveLocale({
			chooseMark: () => null,
			read: () => {
				throw new Error('denied');
			},
			languages: ['es'],
			choose
		})
	).toBe('hi'));

test('after a wipe asks even with a saved language, preselecting the browser\'s', async () => {
	expect(await resolveLocale({ chooseMark: () => '1', read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledExactlyOnceWith('ru');
});

test('a wipe mark that cannot be read: the same as no wipe', async () => {
	expect(
		await resolveLocale({
			chooseMark: () => {
				throw new Error('denied');
			},
			read: () => '{"settings":{"language":"es"}}',
			languages: ['ru'],
			choose
		})
	).toBe('es');
	expect(choose).not.toHaveBeenCalled();
});

test('back from screen 2 asks with the language of the page picked', async () => {
	expect(await resolveLocale({ chooseMark: () => 'es', read: () => '{"settings":{"language":"es"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledExactlyOnceWith('es');
});

test('without a document the locale is ru', () => expect(locale).toBe('ru'));
