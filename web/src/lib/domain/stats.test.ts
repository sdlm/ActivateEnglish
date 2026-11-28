import { describe, expect, test } from 'vitest';
import { wordById } from '$lib/content';
import type { Word } from '$lib/content/types';
import type { Locale } from '$lib/i18n/locale';
import { newEntry } from './learning';
import { activityTotals, findMyWords, isSolid, SOLID_MS, wordCounts } from './stats';
import { DAY } from './time';
import type { Activity, LearningEntry } from './types';

function entry(id: string, addedAt: number, forwardDays: number | null, clozeDays: number | null): LearningEntry {
	return {
		...newEntry(id, addedAt),
		forward: forwardDays === null ? null : { intervalMs: forwardDays * DAY, dueAt: 0 },
		cloze: clozeDays === null ? null : { intervalMs: clozeDays * DAY, dueAt: 0 }
	};
}

const entries = [
	entry('deploy', 3, 12, 9),
	entry('house', 1, 8, 2),
	entry('cheap', 2, 3, null),
	entry('chill', 4, null, null)
];
const ids = (list: { id: string }[]) => list.map((w) => w.id);

describe('isSolid / wordCounts', () => {
	test('solid means an interval of at least 7 days in that mode', () => {
		expect(isSolid(entry('x', 0, 7, null), 'forward')).toBe(true);
		expect(isSolid({ ...entry('x', 0, null, null), forward: { intervalMs: SOLID_MS - 1, dueAt: 0 } }, 'forward')).toBe(false);
		expect(isSolid(entry('x', 0, 30, null), 'cloze')).toBe(false);
	});

	test('three independent counts', () => {
		expect(wordCounts(entries)).toEqual({ added: 4, forward: 2, cloze: 1 });
		expect(wordCounts([])).toEqual({ added: 0, forward: 0, cloze: 0 });
	});
});

describe('findMyWords', () => {
	test('newest first', () => {
		expect(ids(findMyWords(entries, 'all', '', wordById, 'ru'))).toEqual(['chill', 'deploy', 'cheap', 'house']);
	});

	test('filters by mode', () => {
		expect(ids(findMyWords(entries, 'forward', '', wordById, 'ru'))).toEqual(['deploy', 'house']);
		expect(ids(findMyWords(entries, 'cloze', '', wordById, 'ru'))).toEqual(['deploy']);
	});

	test('the query matches the word or a translation, ignoring case', () => {
		expect(ids(findMyWords(entries, 'all', ' DEP ', wordById, 'ru'))).toEqual(['deploy']);
		const ru = wordById.get('house')!.translations[0].text.slice(0, 3).toUpperCase();
		expect(ids(findMyWords(entries, 'all', ru, wordById, 'ru'))).toContain('house');
	});

	// Turkish is hidden for now (not a `Locale`), but the search must stay locale-aware for when it is switched on.
	test('a Turkish query is lower-cased the Turkish way', () => {
		const city = (id: string, text: string): Word => ({ ...wordById.get('house')!, id, word: id, translations: [{ text, share: 100 }] });
		const words = new Map([['a', city('a', 'İstanbul')], ['b', city('b', 'ısparta')]]);
		const found = (query: string, locale: Locale) => ids(findMyWords([entry('a', 2, null, null), entry('b', 1, null, null)], 'all', query, words, locale));
		expect(found('istanbul', 'tr' as Locale)).toEqual(['a']);
		expect(found('ISPARTA', 'tr' as Locale)).toEqual(['b']);
		// The same queries in Russian do not hit the Turkish letters.
		expect(found('istanbul', 'ru')).toEqual([]);
	});

	test('skips entries of unknown words', () => {
		expect(findMyWords([entry('nope', 1, 1, null)], 'all', '', wordById, 'ru')).toEqual([]);
	});
});

describe('activityTotals', () => {
	test('days with any activity, total and average seconds', () => {
		const a: Activity = {
			'2026-10-18': { counted: 10, seconds: 600 },
			'2026-10-19': { counted: 0, seconds: 0 },
			'2026-10-20': { counted: 2, seconds: 1200 }
		};
		expect(activityTotals(a)).toEqual({ days: 2, seconds: 1800, avgSeconds: 900 });
	});

	test('empty history', () => {
		expect(activityTotals({})).toEqual({ days: 0, seconds: 0, avgSeconds: 0 });
	});
});
