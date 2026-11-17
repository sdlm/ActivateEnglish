import { describe, expect, test } from 'vitest';
import { m } from '$lib/paraglide/messages';
import { aroundSlot, SLOT } from './slot';

describe('session messages in Russian', () => {
	test.each([
		[1, '🔥 ещё ', ' слово до стрика'],
		[3, '🔥 ещё ', ' слова до стрика'],
		[5, '🔥 ещё ', ' слов до стрика'],
		[21, '🔥 ещё ', ' слово до стрика']
	])('streak goal for %i words: the number is a slot', (count, before, after) => {
		expect(aroundSlot(m.streak_goal_remaining({ count, number: SLOT }))).toEqual([before, after]);
	});

	test.each([
		[0, 'Стрик: 0 дней 🔥'],
		[1, 'Стрик: 1 день 🔥'],
		[2, 'Стрик: 2 дня 🔥'],
		[11, 'Стрик: 11 дней 🔥'],
		[21, 'Стрик: 21 день 🔥']
	])('session_streak(%i)', (count, want) => {
		expect(m.session_streak({ count })).toBe(want);
	});

	// Exactly one word is «Следующее»; every other count, 21 included, is «Следующие».
	test.each([
		[1, 'Следующее 1 слово'],
		[2, 'Следующие 2 слова'],
		[5, 'Следующие 5 слов'],
		[11, 'Следующие 11 слов'],
		[21, 'Следующие 21 слово'],
		[22, 'Следующие 22 слова']
	])('next words, %i', (count, head) => {
		expect(m.empty_next_soon({ count })).toBe(`${head} — меньше чем через час`);
		expect(m.empty_next_in({ count, interval: '3 ч' })).toBe(`${head} — через 3 ч`);
	});

	test('forward tap hint', () => {
		expect(m.forward_tap_hint({ block: 'примеры', opened: 1, total: 2 })).toBe('тап — показать примеры (1 / 2)');
	});

	test('ruled-out and right-answer lines put their bold part in the slot', () => {
		expect(aroundSlot(m.cloze_ruled_out({ words: SLOT }))).toEqual(['Точно не: ', '']);
		expect(aroundSlot(m.cloze_right_answer({ answer: SLOT }))).toEqual(['Правильно: ', '']);
	});
});
