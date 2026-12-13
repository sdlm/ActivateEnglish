import { wordById } from '$lib/content';
import { applyLetterHint, choices, knownLetters, maxHintLetters, parseCloze, pickSentence, recordShow, ruledOut } from '$lib/domain/cloze';
import {
	appendWords,
	closeWord,
	isNewInCloze,
	outcomeResult,
	pruneSession,
	skipWord,
	startClozeSession,
	type ClozeOutcome,
	type ClozeSession
} from '$lib/domain/cloze-session';
import { enterCloze, gradeCloze } from '$lib/domain/learning';
import { availableWords } from '$lib/domain/queue';
import { dayKey } from '$lib/domain/time';
import { app, countForStreak, countIntroduction, slotsUsedToday } from './store.svelte';

/**
 * What the screen shows for one word. Kept in memory only: it survives opening
 * a card or the settings and coming back, but not a reload.
 */
export interface ClozeView {
	/** Ties the view to its session; a reset or a new session invalidates it. */
	sessionStartedAt: number;
	wordId: string;
	/** Index in word.cloze. */
	sentence: number;
	/** Answer and options, shuffled once, for «4 слова». */
	choices: string[];
	/** Letters revealed by the hint; they cannot be erased. */
	prefix: string;
	typed: string;
	/** alsoFits words shown as «Точно не», in the order they appeared; they stay until the next word. */
	ruledOut: string[];
	hints: { translation: boolean; meta: boolean };
	/** Set once the word is closed. `picked` is the typed text or the chosen option. */
	closed: { outcome: ClozeOutcome; picked: string | null } | null;
}

export const cloze: { view: ClozeView | null } = $state({ view: null });

export function dueClozeWords(now: number = Date.now()): string[] {
	return availableWords('cloze', Object.values(app.learning), app.settings.queue, now, slotsUsedToday(now))
		.map((i) => i.wordId)
		.filter((id) => wordById.has(id));
}

/**
 * Called when the Cloze tab opens and after onboarding: drops a session from another day.
 * Today's session follows `dueClozeWords`: words no longer available leave, words that became available
 * and are not yet in the session go to the end. A session that lost every word before its first answer
 * is dropped; a new one starts when words are due.
 */
export function ensureClozeSession(now: number = Date.now()): void {
	const available = dueClozeWords(now);
	const s = app.sessions.cloze;
	if (s && s.day === dayKey(now)) {
		const keep = new Set(available);
		const pruned = pruneSession(s, (id) => keep.has(id));
		const inSession = new Set([...pruned.queue, ...pruned.done.map((r) => r.wordId)]);
		const synced = appendWords(pruned, available.filter((id) => !inSession.has(id)));
		if (synced.queue.length > 0 || synced.done.length > 0) {
			if (synced !== s) app.sessions.cloze = synced;
			return;
		}
	}
	const queue = app.settings.cloze.onboarded ? available : [];
	app.sessions.cloze = queue.length ? startClozeSession(queue, now) : null;
}

/** A fresh view of the word counts as a show: the sentence is drawn by its history, which records it. */
function newView(s: ClozeSession, wordId: string): ClozeView {
	const word = wordById.get(wordId)!;
	const entry = app.learning[wordId];
	const sentence = pickSentence(word.cloze.length, entry?.clozeShows);
	if (entry) app.learning[wordId] = { ...entry, clozeShows: recordShow(entry.clozeShows, sentence) };
	const c = word.cloze[sentence];
	return {
		sessionStartedAt: s.startedAt,
		wordId,
		sentence,
		choices: choices(parseCloze(c.en).answer, c.options),
		prefix: '',
		typed: '',
		ruledOut: [],
		hints: { translation: false, meta: false },
		closed: null
	};
}

/** Make `cloze.view` match the session: keep a closed view until «Дальше», else show the current word. */
export function syncClozeView(): void {
	const s = app.sessions.cloze;
	const v = cloze.view;
	if (!s) {
		cloze.view = null;
		return;
	}
	if (v && v.sessionStartedAt === s.startedAt && (v.closed || v.wordId === s.queue[0])) return;
	cloze.view = s.queue.length ? newView(s, s.queue[0]) : null;
}

/** Close the current word: grade it, count it for the streak, record it in the session. */
export function answerCloze(outcome: ClozeOutcome, picked: string | null, now: number = Date.now()): void {
	const s = app.sessions.cloze;
	const v = cloze.view;
	if (!s || !v || v.closed || v.wordId !== s.queue[0]) return;
	const entry = app.learning[v.wordId];
	if (!entry) {
		app.sessions.cloze = pruneSession(s, (id) => id in app.learning && wordById.has(id));
		cloze.view = null;
		syncClozeView();
		return;
	}
	const first = entry.cloze === null;
	const isNew = first || isNewInCloze(entry);
	const entered = first ? enterCloze(entry, now, app.settings.queue) : entry;
	app.learning[v.wordId] = gradeCloze(entered, outcomeResult(outcome), now, app.settings.queue);
	app.sessions.cloze = closeWord(s, outcome, isNew, now);
	// Any first answer of a word not seen in forward either takes one of today's new-word slots.
	if (first && entry.forward === null) countIntroduction(now);
	else countForStreak(now);
	if (outcome === 'correct' && app.settings.cloze.autoAdvance) {
		cloze.view = null;
		syncClozeView();
	} else {
		v.closed = { outcome, picked };
	}
}

/** «Дальше»: on an open word it is a skip (the word comes back today), on a closed one it moves on. */
export function nextCloze(now: number = Date.now()): void {
	const s = app.sessions.cloze;
	const v = cloze.view;
	if (!s || !v) return;
	if (!v.closed && s.queue[0] === v.wordId) app.sessions.cloze = skipWord(s, now);
	cloze.view = null;
	syncClozeView();
}

export function useLetterHint(): void {
	const v = cloze.view;
	if (!v || v.closed) return;
	const word = wordById.get(v.wordId)!;
	const answer = parseCloze(word.cloze[v.sentence].en).answer;
	if (knownLetters(answer, v.prefix + v.typed) >= maxHintLetters(answer)) return;
	const next = applyLetterHint(answer, v.prefix, v.typed);
	v.prefix = next.prefix;
	v.typed = next.typed;
}

/** Adds the alsoFits words the current input points to; words already shown stay. */
export function noteRuledOut(): void {
	const v = cloze.view;
	if (!v || v.closed) return;
	const c = wordById.get(v.wordId)!.cloze[v.sentence];
	for (const w of ruledOut(v.prefix + v.typed, parseCloze(c.en).answer, c.alsoFits)) {
		if (!v.ruledOut.includes(w)) v.ruledOut.push(w);
	}
}

export function useHint(kind: 'translation' | 'meta'): void {
	if (cloze.view) cloze.view.hints[kind] = true;
}

/** «Готово» on the session summary. */
export function finishClozeSession(): void {
	app.sessions.cloze = null;
	cloze.view = null;
	ensureClozeSession();
	syncClozeView();
}
