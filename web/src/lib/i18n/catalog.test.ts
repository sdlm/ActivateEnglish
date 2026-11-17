import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'vitest';
import descriptions from '../../../i18n/descriptions.json';
import { checkCatalog, type Catalog, type Descriptions } from './catalog-check';
import { LOCALES, type Locale } from './locale';

/** A plural message in the Paraglide variants format. */
const plural = (match: Record<string, string>, input = 'count'): unknown => [
	{
		declarations: [`input ${input}`, `local ${input}Plural = ${input}: plural`],
		selectors: [`${input}Plural`],
		match
	}
];

const ruPlural = plural({
	'countPlural=one': '{count} слово',
	'countPlural=few': '{count} слова',
	'countPlural=many': '{count} слов',
	'countPlural=*': '{count} слова'
});

describe('checkCatalog', () => {
	test('a catalog that matches the Russian one has no errors', () => {
		expect(checkCatalog({ a: 'Привет, {name}', b: ruPlural }, { a: 'Hola, {name}', b: plural({ 'countPlural=one': '{count} palabra', 'countPlural=many': '{count} de palabras', 'countPlural=*': '{count} palabras' }) }, 'es')).toEqual([]);
	});

	test('a missing key', () => {
		expect(checkCatalog({ queue_title: 'Очередь' }, {}, 'es')).toEqual(['missing key: queue_title']);
	});

	test('an extra key', () => {
		expect(checkCatalog({}, { foo: 'x' }, 'es')).toEqual(['extra key: foo']);
	});

	test('$schema is not a message', () => {
		expect(checkCatalog({ $schema: 'a', k: 'ф' }, { $schema: 'b', k: 'x' }, 'es')).toEqual([]);
	});

	test('different placeholders', () => {
		expect(checkCatalog({ cloze_left: 'Осталось {count}' }, { cloze_left: 'Quedan {n}' }, 'es')).toEqual(['cloze_left: placeholders {count} ≠ {n}']);
	});

	test('placeholders inside plural variants are compared as a union', () => {
		const ru = plural({ 'countPlural=one': 'Одно слово', 'countPlural=*': '{count} слов' });
		const es = plural({ 'countPlural=one': '{count} palabra', 'countPlural=many': '{count} de palabras', 'countPlural=*': '{count} palabras' });
		expect(checkCatalog({ k: ru }, { k: es }, 'es')).toEqual([]);
	});

	test('es has no variant for the category many', () => {
		const es = plural({ 'countPlural=one': '{count} palabra', 'countPlural=*': '{count} palabras' });
		expect(checkCatalog({ words_count: ruPlural }, { words_count: es }, 'es')).toEqual(['words_count: missing plural category many']);
	});

	// Not `vi`: its categories depend on the ICU data (CLDR 48 gave it `one`), `id` has only `other` everywhere.
	test('id has no plural category one', () => {
		const id = plural({ 'countPlural=one': '{count} kata', 'countPlural=*': '{count} kata' });
		expect(checkCatalog({ words_count: ruPlural }, { words_count: id }, 'id')).toEqual(['words_count: extra plural category one']);
	});

	// `one` is optional for vi: ICU 78 (CI) has only `other`, ICU 79 has `one` too.
	test('vi passes with only other, or with one and other, and rejects few', () => {
		const vi = (match: Record<string, string>) => checkCatalog({ words_count: ruPlural }, { words_count: plural(match) }, 'vi');
		expect(vi({ 'countPlural=*': '{count} từ' })).toEqual([]);
		expect(vi({ 'countPlural=one': '{count} từ', 'countPlural=*': '{count} từ' })).toEqual([]);
		expect(vi({ 'countPlural=few': '{count} từ', 'countPlural=*': '{count} từ' })).toEqual(['words_count: extra plural category few']);
	});

	test('a single-category language may use a plain string for a plural message', () => {
		expect(checkCatalog({ words_count: ruPlural }, { words_count: '{count} kata' }, 'id')).toEqual([]);
	});

	test('a plain string is not enough where the language has several categories', () => {
		expect(checkCatalog({ words_count: ruPlural }, { words_count: '{count} palabras' }, 'es')).toEqual(['words_count: missing plural category one', 'words_count: missing plural category many']);
	});

	test('a plural message where the Russian one is plain', () => {
		expect(checkCatalog({ k: 'Слово {count}' }, { k: plural({ 'countPlural=one': '{count} palabra', 'countPlural=*': '{count} palabras' }) }, 'es')).toEqual(['k: unexpected plural']);
	});

	test('exact-number selectors are not plural categories', () => {
		const exact = [
			{
				declarations: ['input count', 'local countExact = count', 'local countPlural = count: plural'],
				selectors: ['countExact', 'countPlural'],
				match: { 'countExact=0, countPlural=*': 'Ничего', 'countExact=*, countPlural=one': '{count} слово', 'countExact=*, countPlural=few': '{count} слова', 'countExact=*, countPlural=many': '{count} слов', 'countExact=*, countPlural=*': '{count} слова' }
			}
		];
		expect(checkCatalog({ k: exact }, { k: exact }, 'ru')).toEqual([]);
	});

	test('a message of an unsupported shape', () => {
		expect(checkCatalog({ x: 'Да' }, { x: 42 }, 'es')).toEqual(['x: unsupported message format']);
		expect(checkCatalog({ x: 'Да' }, { x: [{ match: { '*': 1 } }] }, 'es')).toEqual(['x: unsupported message format']);
		expect(checkCatalog({ x: 7 }, { x: 'Sí' }, 'es')).toEqual(['x: unsupported message format in ru']);
	});

	test('an empty string', () => {
		expect(checkCatalog({ x: 'Да' }, { x: '' }, 'es')).toEqual(['x: empty']);
	});

	test('Cyrillic outside ru', () => {
		expect(checkCatalog({ x: 'Да' }, { x: 'Sí да' }, 'es')).toEqual(['x: Cyrillic']);
	});

	test('Latin text in Hindi, except the allowed words and placeholders', () => {
		expect(checkCatalog({ x: 'Да {count}' }, { x: 'VocabRoutine Cloze A1 B2 C1 {count} हाँ' }, 'hi')).toEqual([]);
		expect(checkCatalog({ x: 'Да' }, { x: 'हाँ OK' }, 'hi')).toEqual(['x: Latin text in Hindi']);
		expect(checkCatalog({ x: 'Да' }, { x: 'हाँ Clozed' }, 'hi')).toEqual(['x: Latin text in Hindi']);
	});

	test('Latin text is fine outside Hindi', () => {
		expect(checkCatalog({ x: 'Да' }, { x: 'Sí' }, 'es')).toEqual([]);
	});

	test('longer than maxLength, placeholders not counted', () => {
		const described: Descriptions = { x: { where: 'a button', maxLength: 12 } };
		expect(checkCatalog({ x: 'Да' }, { x: 'Una palabra larga' }, 'es', described)).toEqual(['x: longer than 12']);
		expect(checkCatalog({ x: 'Да {count}' }, { x: '{count} palabras' }, 'es', described)).toEqual([]);
	});
});

const read = (path: string): Catalog => JSON.parse(readFileSync(new URL(`../../../${path}`, import.meta.url), 'utf8'));
const ru = read('messages/ru.json');
const keys = (c: Catalog) => Object.keys(c).filter((k) => k !== '$schema');

describe('descriptions', () => {
	test('every ru message has a description and the other way round', () => {
		expect(Object.keys(descriptions).sort()).toEqual(keys(ru).sort());
	});

	test('every description says where the text is shown', () => {
		for (const [key, d] of Object.entries(descriptions)) expect(d.where, key).toBeTruthy();
	});
});

describe('message files', () => {
	for (const locale of LOCALES.filter((l): l is Exclude<Locale, 'ru'> => l !== 'ru')) {
		const catalog = read(`messages/${locale}.json`);
		// Until the translations land (Task 9) the files are `{}`.
		test.skipIf(keys(catalog).length === 0)(`${locale}.json is valid`, () => {
			expect(checkCatalog(ru, catalog, locale, descriptions as Descriptions)).toEqual([]);
		});
	}
});
