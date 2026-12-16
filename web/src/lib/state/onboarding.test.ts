import { beforeEach, describe, expect, test } from 'vitest';
import { words } from '$lib/content';
import { presetWords } from '$lib/domain/onboarding';
import { defaultFilters } from '$lib/domain/search';
import { startLearning } from './onboarding.svelte';
import { search } from './search.svelte';
import { app, isLearning, resetDemo, toggleLearning } from './store.svelte';

const NOW = Date.UTC(2026, 11, 16);

beforeEach(() => {
	resetDemo();
	search.query = '';
	search.open = false;
	search.filters = defaultFilters();
	app.settings.wizardDone = false;
});

describe('startLearning', () => {
	test('with a level: the preset is learning, the filter is that level, the wizard is done', () => {
		const expected = presetWords(words, 'B1', isLearning);
		const before = Object.keys(app.learning);
		expect(expected.length).toBeGreaterThan(0); // the demo dictionary has few free B1 words

		startLearning('B1', NOW);

		expect(Object.keys(app.learning).sort()).toEqual([...before, ...expected].sort());
		expect(search.filters.levels).toEqual(['B1']);
		expect(search.filters.onlyNew).toBe(true);
		expect(app.settings.wizardDone).toBe(true);
	});

	test('without a level: nothing is added, no level filter', () => {
		const before = { ...app.learning };

		startLearning(null, NOW);

		expect(app.learning).toEqual(before);
		expect(search.filters.levels).toEqual([]);
		expect(app.settings.wizardDone).toBe(true);
	});

	test('a word already learning stays learning', () => {
		const top = words.filter((w) => w.level === 'B1').sort((a, b) => a.freqRank - b.freqRank)[0].id;
		delete app.learning[top];
		toggleLearning(top, NOW - 5000);
		const addedAt = app.learning[top].addedAt;

		startLearning('B1', NOW);

		expect(isLearning(top)).toBe(true);
		expect(app.learning[top].addedAt).toBe(addedAt);
	});

	test('clears the query', () => {
		search.query = 'x';
		search.open = true;

		startLearning('B1', NOW);

		expect(search.query).toBe('');
		expect(search.open).toBe(false);
	});

	test('already done (a second «Начать» after a stranded wizard): no second preset, the filter follows the level', () => {
		startLearning('B1', NOW);
		const after = { ...app.learning };
		search.filters = defaultFilters();

		startLearning('B1', NOW + 1000);

		expect(app.learning).toEqual(after);
		expect(search.filters.levels).toEqual(['B1']);
		expect(app.settings.wizardDone).toBe(true);
	});
});
