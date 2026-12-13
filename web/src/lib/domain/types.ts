export type Result = 'success' | 'fail';

export interface SrsSettings {
	successFactor: number;
	failFactor: number;
	minIntervalMs: number;
}

export type NewOrder = 'first' | 'mixed' | 'last';

/** «Слова в Cloze»: after the forward interval reaches the threshold, or right after adding. */
export type ClozeEntry = 'afterForward' | 'onAdd';

export interface QueueSettings extends SrsSettings {
	newPerDay: number;
	newOrder: NewOrder;
	clozeEntry: ClozeEntry;
}

export interface ModeProgress {
	intervalMs: number;
	dueAt: number;
}

export interface LearningEntry {
	wordId: string;
	addedAt: number;
	/** First «Новое слово» screen in forward mode; null until shown. Kept for history: the daily limit counts DayActivity.introduced. */
	forwardIntroducedAt: number | null;
	forward: ModeProgress | null;
	/** Moment the word became available for Cloze; null until then. */
	clozeEnteredAt: number | null;
	cloze: ModeProgress | null;
	/** Which Cloze sentences were shown and when; absent until the first show. */
	clozeShows?: ClozeShows;
}

/** Every time a word appears on the Cloze screen counts as a show, answered or not. */
export interface ClozeShows {
	/** Shows of this word so far. */
	count: number;
	/** last[i]: number of the show (1-based) at which sentence i was last shown; 0 or missing means never. */
	last: number[];
}

export interface DayActivity {
	/** Words counted toward the daily goal. */
	counted: number;
	/** Seconds the app was visible. */
	seconds: number;
	/** New words shown in forward mode («Новое слово»). Missing in days saved before plan 5. */
	introduced?: number;
}

/** Keyed by dayKey(). */
export type Activity = Record<string, DayActivity>;
