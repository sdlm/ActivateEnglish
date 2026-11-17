import type { Interval } from '$lib/domain/srs';
import { m } from '$lib/paraglide/messages';

/** «3 слова»: the number with its noun in the plural form of the current language. */
export const wordsCount = (n: number): string => m.words_count({ count: n });

/** «3 дня». */
export const daysCount = (n: number): string => m.days_count({ count: n });

/** «3 ч», «1,5 мес»: a repetition interval from `formatInterval`. */
export function intervalText({ value, unit }: Interval): string {
	switch (unit) {
		case 'h':
			return m.interval_h({ value });
		case 'd':
			return m.interval_d({ value });
		case 'mo':
			return m.interval_mo({ value });
		case 'y':
			return m.interval_y({ value });
	}
}

/** Time in the app: «23 ч»; under an hour «45 мин». */
export function formatTotalTime(seconds: number): string {
	const minutes = Math.round(seconds / 60);
	return minutes >= 60 ? m.time_hours({ count: Math.round(seconds / 3600) }) : m.time_minutes({ count: minutes });
}

/** «16 мин». */
export function formatMinutes(seconds: number): string {
	return m.time_minutes({ count: Math.round(seconds / 60) });
}

/** Session time as m:ss. */
export function formatDuration(ms: number): string {
	const total = Math.round(ms / 1000);
	return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
}
