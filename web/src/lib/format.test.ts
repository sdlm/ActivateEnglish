import { describe, expect, test } from 'vitest';
import { daysCount, formatDuration, formatMinutes, formatTotalTime, intervalText, wordsCount } from './format';

describe('wordsCount', () => {
	test.each([
		[0, '0 слов'],
		[1, '1 слово'],
		[2, '2 слова'],
		[5, '5 слов'],
		[11, '11 слов'],
		[21, '21 слово'],
		[22, '22 слова'],
		[25, '25 слов'],
		[111, '111 слов'],
		[112, '112 слов']
	])('wordsCount(%i)', (n, want) => {
		expect(wordsCount(n)).toBe(want);
	});
});

describe('daysCount', () => {
	test.each([
		[0, '0 дней'],
		[1, '1 день'],
		[2, '2 дня'],
		[5, '5 дней'],
		[11, '11 дней'],
		[21, '21 день'],
		[22, '22 дня'],
		[25, '25 дней'],
		[111, '111 дней'],
		[112, '112 дней']
	])('daysCount(%i)', (n, want) => {
		expect(daysCount(n)).toBe(want);
	});
});

describe('intervalText', () => {
	test('a unit after the value', () => {
		expect(intervalText({ value: '3', unit: 'h' })).toBe('3 ч');
		expect(intervalText({ value: '2', unit: 'd' })).toBe('2 дн');
		expect(intervalText({ value: '1,5', unit: 'mo' })).toBe('1,5 мес');
		expect(intervalText({ value: '1,1', unit: 'y' })).toBe('1,1 г');
	});
});

describe('formatDuration', () => {
	test('minutes and zero-padded seconds', () => {
		expect(formatDuration(400_000)).toBe('6:40');
		expect(formatDuration(5_000)).toBe('0:05');
	});
});

describe('formatTotalTime / formatMinutes', () => {
	test('hours from one hour up, minutes below', () => {
		expect(formatTotalTime(23 * 3600 + 1200)).toBe('23 ч');
		expect(formatTotalTime(3600)).toBe('1 ч');
		expect(formatTotalTime(2700)).toBe('45 мин');
		expect(formatTotalTime(0)).toBe('0 мин');
		expect(formatTotalTime(3599)).toBe('1 ч');
		expect(formatTotalTime(3569)).toBe('59 мин');
	});

	test('minutes are rounded', () => {
		expect(formatMinutes(16 * 60 + 29)).toBe('16 мин');
		expect(formatMinutes(16 * 60 + 31)).toBe('17 мин');
	});
});
