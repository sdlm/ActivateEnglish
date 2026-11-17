import { describe, expect, test } from 'vitest';
import { intervalText } from '$lib/format';
import { demoPipeline, formatFactor, formatInterval, nextInterval } from './srs';
import { DAY, HOUR } from './time';
import type { Result, SrsSettings } from './types';

const base: SrsSettings = { successFactor: 2.5, failFactor: 0.5, minIntervalMs: DAY };

function run(min: number, history: string): string[] {
	const s = { ...base, minIntervalMs: min };
	let iv = min;
	const out = [text(iv)];
	for (const ch of history) {
		iv = nextInterval(iv, (ch === '1' ? 'success' : 'fail') as Result, s);
		out.push(text(iv));
	}
	return out;
}

const text = (ms: number) => intervalText(formatInterval(ms));

describe('nextInterval', () => {
	test('success multiplies by successFactor', () => {
		expect(nextInterval(DAY, 'success', base)).toBe(2.5 * DAY);
	});
	test('fail multiplies by failFactor instead of resetting', () => {
		expect(nextInterval(10 * DAY, 'fail', base)).toBe(5 * DAY);
	});
	test('never drops below the minimum interval', () => {
		expect(nextInterval(DAY, 'fail', base)).toBe(DAY);
	});
});

describe('demo scenarios from 07-settings.html', () => {
	test('min 1 h, ✓✓✓✓✗✓ crosses from hours to days and back', () => {
		expect(run(HOUR, '111101')).toEqual(['1 ч', '3 ч', '6 ч', '16 ч', '2 дн', '20 ч', '2 дн']);
	});
	test('min 1 d, ✓✓✗✓✓', () => {
		expect(run(DAY, '11011')).toEqual(['1 дн', '3 дн', '6 дн', '3 дн', '8 дн', '20 дн']);
	});
});

describe('demoPipeline', () => {
	test('starts at the minimum interval; each step shows previous › factor › next', () => {
		const { startMs, steps } = demoPipeline([true, true, false], base);
		expect(startMs).toBe(DAY);
		expect(steps.map((st) => [st.ok, text(st.prevMs), formatFactor(st.factor), text(st.nextMs)])).toEqual([
			[true, '1 дн', '×2,5', '3 дн'],
			[true, '3 дн', '×2,5', '6 дн'],
			[false, '6 дн', '×0,5', '3 дн']
		]);
	});

	test('min 1 h, ✓✓✓✓✗✓: the same chain as in 07-settings.html', () => {
		const { steps } = demoPipeline([true, true, true, true, false, true], { ...base, minIntervalMs: HOUR });
		expect(steps.map((st) => text(st.nextMs))).toEqual(['3 ч', '6 ч', '16 ч', '2 дн', '20 ч', '2 дн']);
	});

	test('no answers: only the start', () => {
		expect(demoPipeline([], base)).toEqual({ startMs: DAY, steps: [] });
	});
});

describe('formatInterval', () => {
	test('a value and a unit, not text', () => {
		expect(formatInterval(5 * HOUR)).toEqual({ value: '5', unit: 'h' });
		expect(formatInterval(3 * DAY)).toEqual({ value: '3', unit: 'd' });
		expect(formatInterval(45 * DAY)).toEqual({ value: '1,5', unit: 'mo' });
		expect(formatInterval(400 * DAY)).toEqual({ value: '1,1', unit: 'y' });
	});
	test('months and years use one decimal with a comma', () => {
		expect(text(45 * DAY)).toBe('1,5 мес');
		expect(text(30 * DAY)).toBe('1 мес');
		expect(text(400 * DAY)).toBe('1,1 г');
	});
	test('rounds first, then picks the unit', () => {
		expect(text(23.6 * HOUR)).toBe('1 дн');
		expect(text(29.7 * DAY)).toBe('1 мес');
		expect(text(364 * DAY)).toBe('1 г');
	});
});

describe('formatFactor', () => {
	test('always one decimal', () => {
		expect(formatFactor(2.5)).toBe('×2,5');
		expect(formatFactor(1)).toBe('×1,0');
	});
});
