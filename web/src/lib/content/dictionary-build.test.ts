import { describe, expect, test } from 'vitest';
import { buildDictionaries } from './dictionary-build';
import { decodeWords } from './load';
import { projectWord } from './project';
import { LOCALES } from '../i18n/locale';
import mock from './words.json';
import type { I18nWord } from './types';

const words = mock as I18nWord[];

/** A copy of the mock with `locale` dropped from the record at `index` (its translations only: enough to be missing). */
function without(list: I18nWord[], index: number, locale: (typeof LOCALES)[number]): I18nWord[] {
	return list.map((w, i) => {
		if (i !== index) return w;
		const { [locale]: _gone, ...rest } = w.translations;
		return { ...w, translations: rest };
	});
}

describe('buildDictionaries', () => {
	test('gives one buffer per language', () => {
		const built = buildDictionaries(words);
		expect(Object.keys(built)).toEqual([...LOCALES]);
	});

	test.each(LOCALES)('the %s buffer decodes to the words projected to it', (locale) => {
		const built = buildDictionaries(words);
		expect(decodeWords(built[locale])).toEqual(words.map((w) => projectWord(w, locale)));
	});

	test('no buffer starts with `[`, or decodeWords would take it for plain JSON', () => {
		for (const buf of Object.values(buildDictionaries(words))) expect(buf[0]).not.toBe(0x5b);
	});

	test('names the language a record lacks', () => {
		expect(() => buildDictionaries(without(words, 0, 'es'))).toThrow('words.i18n.json: es missing in 1 record');
	});

	test('names every language with a gap, in LOCALES order', () => {
		const gappy = without(without(without(words, 0, 'es'), 1, 'hi'), 2, 'hi');
		expect(() => buildDictionaries(gappy)).toThrow('words.i18n.json: hi missing in 2 records; es missing in 1 record');
	});
});
