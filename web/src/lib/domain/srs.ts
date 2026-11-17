import { getLocale } from '$lib/paraglide/runtime';
import { DAY, HOUR } from './time';
import type { Result, SrsSettings } from './types';

export function nextInterval(prevMs: number, result: Result, s: SrsSettings): number {
	const k = result === 'success' ? s.successFactor : s.failFactor;
	return Math.max(s.minIntervalMs, prevMs * k);
}

export interface DemoStep {
	ok: boolean;
	prevMs: number;
	factor: number;
	nextMs: number;
}

/**
 * «Как это работает» in «Очередь»: the word is added with the minimum interval,
 * then every answer multiplies it. `answers`: true for «Вспомнил».
 */
export function demoPipeline(answers: readonly boolean[], s: SrsSettings): { startMs: number; steps: DemoStep[] } {
	let iv = s.minIntervalMs;
	const steps = answers.map((ok) => {
		const prevMs = iv;
		iv = nextInterval(iv, ok ? 'success' : 'fail', s);
		return { ok, prevMs, factor: ok ? s.successFactor : s.failFactor, nextMs: iv };
	});
	return { startMs: s.minIntervalMs, steps };
}

/** Number with one decimal at most, in the decimal separator of the current language. */
function decimal(v: number, fixed = false): string {
	const digits = fixed ? { minimumFractionDigits: 1, maximumFractionDigits: 1 } : { maximumFractionDigits: 1 };
	return v.toLocaleString(getLocale(), digits);
}

/** A repetition interval before it becomes text (`intervalText` in format.ts). */
export interface Interval {
	value: string;
	unit: 'h' | 'd' | 'mo' | 'y';
}

/** Same rules as the demo in 07-settings.html. Rounds first, then picks the unit. */
export function formatInterval(ms: number): Interval {
	const hours = Math.round(ms / HOUR);
	if (hours < 24) return { value: String(hours), unit: 'h' };
	const days = Math.round(ms / DAY);
	if (days < 30) return { value: String(days), unit: 'd' };
	const months = Math.round((ms / DAY / 30) * 10) / 10;
	if (months < 12) return { value: decimal(months), unit: 'mo' };
	const years = Math.round((ms / DAY / 365) * 10) / 10;
	return { value: decimal(years), unit: 'y' };
}

export function formatFactor(k: number): string {
	return `×${decimal(k, true)}`;
}
