import { beforeEach, expect, test, vi } from 'vitest';
import { locale, resolveLocale } from './boot';

const choose = vi.fn(async () => 'hi' as const);
beforeEach(() => choose.mockClear());

test('saved language wins, no chooser', async () => {
	expect(await resolveLocale({ mustChoose: () => false, read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).not.toHaveBeenCalled();
});

test('browser language when nothing is saved', async () =>
	expect(await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['es-MX'], choose })).toBe('es'));

test('chooser when the browser language is hidden', async () =>
	expect(await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['pt-BR'], choose })).toBe('hi'));

test('chooser when the browser language is not supported', async () =>
	expect(await resolveLocale({ mustChoose: () => false, read: () => null, languages: ['de'], choose })).toBe('hi'));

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
	).toBe('es'));

test('after a wipe: chooser, even with a saved and a browser language', async () => {
	expect(await resolveLocale({ mustChoose: () => true, read: () => '{"settings":{"language":"es"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).toHaveBeenCalledOnce();
});

test('a wipe mark that cannot be read: no chooser', async () =>
	expect(
		await resolveLocale({
			mustChoose: () => {
				throw new Error('denied');
			},
			read: () => null,
			languages: ['es'],
			choose
		})
	).toBe('es'));

test('without a document the locale is ru', () => expect(locale).toBe('ru'));
