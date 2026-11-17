import { expect, test } from 'vitest';
import { detectLocale, isLocale, LOCALES, LOCALE_NAMES, savedLanguage } from './locale';

test.each([
	['pt', ['ru-RU'], 'pt'], // saved wins
	['en', ['es-MX', 'ru'], 'es'], // unknown saved → browser
	[123, ['PT-br'], 'pt'], // junk saved, case-insensitive subtag
	['PT', ['vi'], 'vi'], // saved is matched exactly
	[null, ['zh-Hant-TW', 'tr-TR', 'ru'], 'tr'], // first supported in order
	[null, ['english', 'de'], null],
	[null, [], null],
	[null, undefined, null]
])('detectLocale(%j, %j) → %j', (saved, langs, want) => expect(detectLocale(saved, langs)).toBe(want));

test('savedLanguage reads settings.language from the raw blob', () => {
	expect(savedLanguage(JSON.stringify({ version: 1, settings: { language: 'hi' } }))).toBe('hi');
	for (const bad of [null, '', '{', '[]', '{"settings":{"language":"en"}}', '{"settings":null}']) expect(savedLanguage(bad)).toBeNull();
});

test('the locale list and names', () => {
	expect(LOCALES).toEqual(['ru', 'hi', 'id', 'es', 'pt', 'vi', 'tr']);
	expect(LOCALE_NAMES).toEqual({
		ru: 'Русский',
		hi: 'हिन्दी',
		id: 'Bahasa Indonesia',
		es: 'Español',
		pt: 'Português',
		vi: 'Tiếng Việt',
		tr: 'Türkçe'
	});
	expect(isLocale('es')).toBe(true);
	for (const bad of ['en', 'ES', 5, null, undefined, {}]) expect(isLocale(bad)).toBe(false);
});
