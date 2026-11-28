import { describe, expect, test } from 'vitest';
import { blockInline, blockLabel, levelsLabel, POS_ABBR, posChip, posChipValue, posLabel, registerChip, registerLabel, sortLabel } from './labels';
import { POS_LIST, toPos } from './types';

describe('levelsLabel', () => {
	test.each([
		[[], null],
		[['B2'], 'B2'],
		[['B2', 'C1'], 'B2–C1'],
		[['C1', 'A2', 'B1', 'B2'], 'A2–C1'],
		[['A1', 'B2'], 'A1, B2'],
		[['A1', 'A2', 'C2'], 'A1, A2, C2']
	] as const)('%j → %s', (levels, label) => {
		expect(levelsLabel(levels)).toBe(label);
	});
});

describe('posChipValue', () => {
	test('none, one, several', () => {
		expect(posChipValue([])).toBeNull();
		expect(posChipValue(['verb'])).toBe('Глагол');
		expect(posChipValue(['noun', 'verb', 'adverb'])).toBe('Сущ. +2');
	});
});

describe('toPos', () => {
	test('the dictionary\'s rarer parts of speech go to «другое»', () => {
		for (const p of ['preposition', 'pronoun', 'conjunction', 'determiner']) expect(toPos(p), p).toBe('other');
		for (const p of POS_LIST) expect(toPos(p)).toBe(p);
	});

	test('every part of speech has a tag, a chip and an abbreviation', () => {
		for (const p of POS_LIST) {
			expect(posLabel(p), p).toBeTruthy();
			expect(posChip(p), p).toBeTruthy();
			expect(POS_ABBR[p], p).toBeTypeOf('string');
		}
		expect(posLabel('other')).toBe('другое');
		expect(posChip('other')).toBe('Другое');
	});
});

describe('labels are functions of the current language', () => {
	test('part of speech and register', () => {
		expect(posLabel('noun')).toBe('существительное');
		expect(posLabel('adverb')).toBe('наречие');
		expect(registerLabel('informal')).toBe('разговорный');
		expect(posChip('adjective')).toBe('Прил.');
		expect(registerChip('slang')).toBe('Сленг');
	});

	test('blocks, and the same block inside a sentence', () => {
		expect(blockLabel('translations')).toBe('Переводы');
		expect(blockLabel('similar')).toBe('Похожие слова');
		expect(blockInline('translations')).toBe('переводы');
		expect(blockInline('similar')).toBe('похожие слова');
	});

	test('sort order', () => {
		expect([sortLabel('freq'), sortLabel('alpha'), sortLabel('random')]).toEqual(['По частотности', 'А–Я', 'Случайно']);
	});
});
