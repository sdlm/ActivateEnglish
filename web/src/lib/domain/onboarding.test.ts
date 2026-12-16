import { describe, expect, test } from 'vitest';
import { words } from '$lib/content';
import type { Level, Word } from '$lib/content/types';
import { PRESET_SIZE, presetWords } from './onboarding';

const word = (id: string, level: Level, freqRank: number): Word => ({ ...words[0], id, word: id, level, freqRank });
const levelWords = (level: Level, count: number): Word[] =>
	Array.from({ length: count }, (_, i) => word(`${level}-${i + 1}`, level, i + 1));
const none = () => false;

describe('presetWords', () => {
	test('takes the most frequent words of the level', () => {
		// shuffled input: the order must come from freqRank, not from the array
		const all = [...levelWords('B1', 25).reverse(), ...levelWords('A1', 3)];
		const ids = presetWords(all, 'B1', none);
		expect(PRESET_SIZE).toBe(20);
		expect(ids).toEqual(Array.from({ length: 20 }, (_, i) => `B1-${i + 1}`));
	});

	test('skips words already learning', () => {
		const learning = new Set(['B1-1', 'B1-2']);
		const ids = presetWords(levelWords('B1', 25), 'B1', (id) => learning.has(id));
		expect(ids).toHaveLength(20);
		expect(ids[0]).toBe('B1-3');
		expect(ids[19]).toBe('B1-22');
	});

	test('returns what there is when the level has fewer than 20 free words', () => {
		expect(presetWords(levelWords('B1', 5), 'B1', none)).toHaveLength(5);
	});

	test('size 0 or no words of the level gives []', () => {
		expect(presetWords(levelWords('B1', 25), 'B1', none, 0)).toEqual([]);
		expect(presetWords(levelWords('B1', 25), 'C2', none)).toEqual([]);
	});

	test('does not reorder the input', () => {
		const all = levelWords('B1', 3).reverse();
		presetWords(all, 'B1', none);
		expect(all.map((w) => w.id)).toEqual(['B1-3', 'B1-2', 'B1-1']);
	});
});
