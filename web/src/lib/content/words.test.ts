import { describe, expect, test } from 'vitest';
import { parseCloze } from '$lib/domain/cloze';
import { LOCALES, type Locale } from '$lib/i18n/locale';
import { words } from './index';
import { missingLanguages, projectWord } from './project';
import raw from './words.json';
import { LEVELS, POS_LIST, REGISTERS, type I18nWord } from './types';

const lc = (s: string) => s.toLowerCase();
const records = raw as I18nWord[];

// The note starts with the word as a whole word, like content/src/content/translate/rules.py: the Spanish «implementar» does not start with `implement`.
const startsWithWord = (note: string, word: string) => new RegExp(`^${word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{M}\\p{N}_])`, 'iu').test(note);

const CYRILLIC = /[\u0400-\u04FF]/;
const DEVANAGARI = /[\u0900-\u097F]/;

describe('words.json: set', () => {
	test('has 30 words with unique ids equal to the lower-cased word', () => {
		expect(words).toHaveLength(30);
		expect(new Set(words.map((w) => w.id)).size).toBe(words.length);
		for (const w of words) expect(w.id).toBe(lc(w.word));
	});

	test('every filter value returns several words', () => {
		for (const level of LEVELS) expect(words.filter((w) => w.level === level).length, level).toBeGreaterThanOrEqual(3);
		// The mock has no «другое» word: only the full dictionary does.
		for (const pos of POS_LIST.filter((p) => p !== 'other')) expect(words.filter((w) => w.pos === pos).length, pos).toBeGreaterThanOrEqual(3);
		for (const reg of REGISTERS) expect(words.filter((w) => w.register === reg).length, reg).toBeGreaterThanOrEqual(2);
	});

	test('translations go by share, largest first (search rows show the first)', () => {
		for (const w of words) {
			const shares = w.translations.map((t) => t.share);
			expect(shares, w.id).toEqual([...shares].sort((a, b) => b - a));
		}
	});

	test('no form belongs to two words', () => {
		const owner = new Map<string, string>();
		for (const w of words) {
			for (const f of [w.word, ...w.forms]) {
				const prev = owner.get(lc(f));
				expect(prev === undefined || prev === w.id, `${f}: ${prev} vs ${w.id}`).toBe(true);
				owner.set(lc(f), w.id);
			}
		}
	});
});

describe('words.json: i18n form', () => {
	test('the records are the same words, in the same order, as the page shows', () => {
		expect(records.map((r) => r.id)).toEqual(words.map((w) => w.id));
	});

	test('every record has every language of the app', () => {
		expect(missingLanguages(records)).toEqual({});
	});

	test('no record has a language key outside LOCALES', () => {
		const known = new Set<string>(LOCALES);
		const stray = (keys: string[], skip: string[]) => keys.filter((k) => !skip.includes(k) && !known.has(k));
		for (const r of records) {
			expect(stray(Object.keys(r.translations), []), `${r.id}: translations`).toEqual([]);
			for (const e of r.examples) expect(stray(Object.keys(e), ['en']), `${r.id}: ${e.en}`).toEqual([]);
			for (const s of r.similar) expect(stray(Object.keys(s.note), []), `${r.id}: ${s.word}`).toEqual([]);
			for (const c of r.cloze) expect(stray(Object.keys(c), ['en', 'options', 'alsoFits']), `${r.id}: ${c.en}`).toEqual([]);
		}
	});
});

/** The record in one language; fails with a readable message (not at collection time) when the language is missing. */
function project(record: I18nWord, locale: Locale) {
	expect(missingLanguages([record]), `${record.id} lacks a language`).not.toHaveProperty(locale);
	return projectWord(record, locale);
}

describe.each(records.map((r) => [r.id, r] as const))('words.json: %s', (_id, record) => {
	test('card blocks are complete', () => {
		const w = project(record, 'ru');
		expect(LEVELS).toContain(w.level);
		expect(POS_LIST).toContain(w.pos);
		expect(REGISTERS).toContain(w.register);
		expect(w.freqRank).toBeGreaterThan(0);
		expect(w.forms).not.toContain(w.word);
		expect(w.translations.length).toBeGreaterThanOrEqual(1);
		expect(w.translations.reduce((sum, t) => sum + t.share, 0)).toBe(100);
		expect(w.definition.length).toBeGreaterThan(10);
		expect(w.examples.length).toBeGreaterThanOrEqual(3);
		expect(w.examples.length).toBeLessThanOrEqual(4);
		expect(w.collocations.length).toBeGreaterThanOrEqual(3);
		expect(w.similar.length).toBeGreaterThanOrEqual(2);
		for (const s of w.similar) {
			expect(s.note.length).toBeGreaterThan(10);
			// The card prints «word — note», so the note must not start with the word again.
			expect(startsWithWord(s.note, s.word), `${w.id}: ${s.note}`).toBe(false);
		}
	});

	test('cloze sentences: one gap in a known form, three distinct wrong options', () => {
		const w = project(record, 'ru');
		expect(w.cloze.length).toBe(5);
		const allowed = [w.word, ...w.forms].map(lc);
		for (const c of w.cloze) {
			const { answer } = parseCloze(c.en);
			expect(allowed, c.en).toContain(lc(answer));
			expect(c.text.length).toBeGreaterThan(0);
			expect(c.options).toHaveLength(3);
			expect(new Set(c.options.map(lc)).size).toBe(3);
			expect(c.options.map(lc)).not.toContain(lc(answer));
			expect(c.alsoFits.length, c.en).toBeLessThanOrEqual(7);
			const fits = c.alsoFits.map(lc);
			expect(new Set(fits).size, c.en).toBe(fits.length);
			for (const f of c.alsoFits) {
				expect(f, c.en).toMatch(/^[A-Za-z]+(?:'[A-Za-z]+)?$/);
				expect(allowed, c.en).not.toContain(lc(f));
				expect(c.options.map(lc), c.en).not.toContain(lc(f));
			}
		}
	});

	test('forms are plain words that the sentence tokenizer can link', () => {
		const w = project(record, 'ru');
		for (const f of [w.word, ...w.forms]) expect(f, f).toMatch(/^[A-Za-z]+(?:'[A-Za-z]+)?$/);
	});

	test('cloze sentences do not repeat the card examples', () => {
		const w = project(record, 'ru');
		const examples = w.examples.map((e) => lc(e.en));
		for (const c of w.cloze) {
			const { before, answer, after } = parseCloze(c.en);
			expect(examples, c.en).not.toContain(lc(before + answer + after));
		}
	});
});

// The rules of data/README.md for every language of the app. Russian keeps the words.json rules: no cap, no script check.
describe.each(records.flatMap((r) => LOCALES.map((l) => [r.id, l, r] as const)))('words.json: %s in %s', (_id, locale, record) => {
	const script = (text: string) => {
		if (locale === 'ru') return;
		expect(text, text).not.toMatch(CYRILLIC);
		if (locale === 'hi') expect(text, text).toMatch(DEVANAGARI);
		else expect(text, text).not.toMatch(DEVANAGARI);
	};

	test('translations: 1-4 distinct texts, integer shares over 0 that sum to 100, largest first', () => {
		const w = project(record, locale);
		expect(w.translations.length).toBeGreaterThanOrEqual(1);
		if (locale !== 'ru') expect(w.translations.length).toBeLessThanOrEqual(4);
		const texts = w.translations.map((t) => t.text);
		for (const t of texts) {
			expect(t.length).toBeGreaterThan(0);
			script(t);
		}
		expect(new Set(texts).size).toBe(texts.length);
		const shares = w.translations.map((t) => t.share);
		for (const s of shares) expect(Number.isInteger(s) && s > 0, String(s)).toBe(true);
		expect(shares.reduce((a, b) => a + b, 0)).toBe(100);
		expect(shares).toEqual([...shares].sort((a, b) => b - a));
	});

	test('example and Cloze translations are non-empty without braces', () => {
		const w = project(record, locale);
		for (const text of [...w.examples.map((e) => e.text), ...w.cloze.map((c) => c.text)]) {
			expect(text.length).toBeGreaterThan(0);
			expect(text).not.toMatch(/[{}]/);
			script(text);
		}
	});

	test('similar notes are longer than 10 characters and do not start with the word', () => {
		const w = project(record, locale);
		for (const s of w.similar) {
			expect(s.note.length).toBeGreaterThan(10);
			expect(startsWithWord(s.note, s.word), s.note).toBe(false);
			script(s.note);
		}
	});
});
