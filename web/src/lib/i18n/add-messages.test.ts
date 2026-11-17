import { describe, expect, test } from 'vitest';
import { m } from '$lib/paraglide/messages';

describe('«Добавить» messages in Russian', () => {
	test.each([
		[0, 'Показать 0 слов'],
		[1, 'Показать 1 слово'],
		[2, 'Показать 2 слова'],
		[11, 'Показать 11 слов'],
		[21, 'Показать 21 слово'],
		[22, 'Показать 22 слова'],
		[25, 'Показать 25 слов'],
		[112, 'Показать 112 слов']
	])('filter_show(%i)', (count, want) => {
		expect(m.filter_show({ count })).toBe(want);
	});

	test.each([
		[1, '1 слово'],
		[3, '3 слова'],
		[30, '30 слов'],
		[101, '101 слово']
	])('add_count_added(%i): the count, a non-breaking space, then «добавлено»', (count, words) => {
		expect(m.add_count_added({ count, added: 2 })).toBe(`${words} · добавлено 2`);
	});
});
