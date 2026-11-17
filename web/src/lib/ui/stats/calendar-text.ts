import type { Calendar, CalendarDay } from '$lib/domain/calendar';
import { formatMinutes, wordsCount } from '$lib/format';
import { m } from '$lib/paraglide/messages';

const MONTH = [
	() => m.month_short_1(),
	() => m.month_short_2(),
	() => m.month_short_3(),
	() => m.month_short_4(),
	() => m.month_short_5(),
	() => m.month_short_6(),
	() => m.month_short_7(),
	() => m.month_short_8(),
	() => m.month_short_9(),
	() => m.month_short_10(),
	() => m.month_short_11(),
	() => m.month_short_12()
];
/** Sunday first, like `Date.getDay()`. */
const WEEKDAY = [
	() => m.weekday_short_0(),
	() => m.weekday_short_1(),
	() => m.weekday_short_2(),
	() => m.weekday_short_3(),
	() => m.weekday_short_4(),
	() => m.weekday_short_5(),
	() => m.weekday_short_6()
];

const parts = (key: string) => key.split('-').map(Number);

/** «12 окт»: row labels. */
export function shortDate(key: string): string {
	const [, month, day] = parts(key);
	return m.date_short({ day, month: MONTH[month - 1]() });
}

/** «Сб, 24 окт»: the tapped day. */
export function dayName(key: string): string {
	const [y, month, day] = parts(key);
	return m.date_with_weekday({ weekday: WEEKDAY[new Date(y, month - 1, day).getDay()](), date: shortDate(key) });
}

export interface DayFact {
	text: string;
	tone?: 'ok' | 'miss' | 'streak';
}

/** The line under the calendar: minutes, words, the goal, the streak. */
export function dayFacts(d: CalendarDay, goal: number): DayFact[] {
	const g = Math.max(1, goal);
	const facts: DayFact[] = [{ text: formatMinutes(d.seconds) }, { text: wordsCount(d.counted) }];
	if (d.counted >= g) facts.push({ text: m.day_fact_goal_done(), tone: 'ok' });
	else if (d.state === 'today') facts.push({ text: m.day_fact_to_goal({ count: g - d.counted }), tone: 'miss' });
	else facts.push({ text: m.day_fact_goal_missed(), tone: 'miss' });
	if (d.streakDay !== null) facts.push({ text: m.day_fact_in_streak(), tone: 'streak' });
	return facts;
}

/** The line that replaces the streak pill when every day on the calendar is in the streak. */
export function allInStreakText(kind: NonNullable<Calendar['allInStreak']>): string {
	return kind === 'from-start' ? m.all_in_streak_from_start() : m.all_in_streak_visible();
}
