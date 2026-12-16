import { beforeEach, expect, test, vi } from 'vitest';
import { locale, resolveLocale } from './boot';
import type { Locale } from './locale';

const choose = vi.fn(async (_preselected: Locale | null) => 'hi' as const);
beforeEach(() => choose.mockClear());

test('a saved language wins, no chooser', async () => {
	expect(await resolveLocale({ mustChoose: () => false, read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).not.toHaveBeenCalled();
});

test('first run with a supported browser language asks, preselecting it', async () => {
	await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['es-MX'], choose });
	expect(choose).toHaveBeenCalledExactlyOnceWith('es');
});

test('first run with a hidden browser language asks with nothing preselected', async () => {
	await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['pt-BR'], choose });
	expect(choose).toHaveBeenCalledExactlyOnceWith(null);
});

test('first run with an unsupported browser language asks with nothing preselected', async () => {
	expect(await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['de'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledExactlyOnceWith(null);
});

test('storage that throws is treated as empty', async () =>
	expect(
		await resolveLocale({
			mustChoose: () => false,
			read: () => {
				throw new Error('denied');
			},
			languages: ['es'],
			choose
		})
	).toBe('hi'));

test('after a wipe asks even with a saved language, preselecting the browser\'s', async () => {
	expect(await resolveLocale({ mustChoose: () => true, read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledExactlyOnceWith('ru');
});

test('a wipe mark that cannot be read: the same as no wipe', async () => {
	expect(
		await resolveLocale({
			mustChoose: () => {
				throw new Error('denied');
			},
			read: () => '{"settings":{"language":"es"}}',
			languages: ['ru'],
			choose
		})
	).toBe('es');
	expect(choose).not.toHaveBeenCalled();
});

test('without a document the locale is ru', () => expect(locale).toBe('ru'));
