import { beforeEach, expect, test, vi } from 'vitest';
import { locale, resolveLocale } from './boot';

const choose = vi.fn(async () => 'vi' as const);
beforeEach(() => choose.mockClear());

test('saved language wins, no chooser', async () => {
	expect(await resolveLocale({ read: () => '{"settings":{"language":"hi"}}', languages: ['ru'], choose })).toBe('hi');
	expect(choose).not.toHaveBeenCalled();
});

test('browser language when nothing is saved', async () =>
	expect(await resolveLocale({ read: () => null, languages: ['pt-BR'], choose })).toBe('pt'));

test('chooser when the browser language is not supported', async () =>
	expect(await resolveLocale({ read: () => null, languages: ['de'], choose })).toBe('vi'));

test('storage that throws is treated as empty', async () =>
	expect(
		await resolveLocale({
			read: () => {
				throw new Error('denied');
			},
			languages: ['tr'],
			choose
		})
	).toBe('tr'));

test('without a document the locale is ru', () => expect(locale).toBe('ru'));
