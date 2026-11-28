import { expect, test } from 'vitest';
import { detectLocale, isLocale, LOCALES, LOCALE_NAMES, savedLanguage } from './locale';

test.each([
	['es', ['ru-RU'], 'es'], // saved wins
	['en', ['es-MX', 'ru'], 'es'], // unknown saved → browser
	[123, ['ES-mx'], 'es'], // junk saved, case-insensitive subtag
	['ES', ['hi'], 'hi'], // saved is matched exactly
	[null, ['zh-Hant-TW', 'hi-IN', 'ru'], 'hi'], // first supported in order
	['pt', ['ru'], 'ru'], // a hidden language saved earlier is treated as absent
	['pt', [], null],
	[null, ['pt-BR'], null], // a hidden language in the browser is not detected
	[null, ['pt-BR', 'es-MX'], 'es'],
	[null, ['english', 'de'], null],
	[null, [], null],
	[null, undefined, null]
])('detectLocale(%j, %j) → %j', (saved, langs, want) => expect(detectLocale(saved, langs)).toBe(want));

test('savedLanguage reads settings.language from the raw blob', () => {
	expect(savedLanguage(JSON.stringify({ version: 1, settings: { language: 'hi' } }))).toBe('hi');
	for (const bad of [null, '', '{', '[]', '{"settings":{"language":"en"}}', '{"settings":{"language":"tr"}}', '{"settings":null}']) expect(savedLanguage(bad)).toBeNull();
});

test('the locale list and names', () => {
	expect(LOCALES).toEqual(['ru', 'hi', 'es']);
	expect(LOCALE_NAMES).toEqual({ ru: 'Русский', hi: 'हिन्दी', es: 'Español' });
	expect(isLocale('es')).toBe(true);
	for (const bad of ['en', 'ES', 'pt', 'tr', 5, null, undefined, {}]) expect(isLocale(bad)).toBe(false);
});
