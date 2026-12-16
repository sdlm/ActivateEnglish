import { wordById } from '$lib/content';
import { isLocale } from '$lib/i18n/locale';
import { DEMO } from './demo';
import { defaultSettings, emptyState, type AppState } from './schema';
import type { ClozeSession } from '$lib/domain/cloze-session';
import type { ForwardSession, ForwardStepKind } from '$lib/domain/forward-session';
import type { SessionClock } from '$lib/domain/session';
import type { LearningEntry } from '$lib/domain/types';
import { makeSeed } from './seed';
import { normalizeTemplate } from './template';

export const STORAGE_KEY = 'activateenglish:v1';

const isObj = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === 'object' && !Array.isArray(v);

function isSession(v: unknown): v is SessionClock & Record<string, unknown> {
	return (
		isObj(v) &&
		typeof v.day === 'string' &&
		typeof v.startedAt === 'number' &&
		typeof v.lastActiveAt === 'number' &&
		typeof v.elapsedMs === 'number' &&
		typeof v.total === 'number' &&
		Array.isArray(v.queue) &&
		Array.isArray(v.done)
	);
}

function isClozeSession(v: unknown): v is ClozeSession {
	return isSession(v) && (v.queue as unknown[]).every((q) => typeof q === 'string');
}

/** A Record, so a new step kind does not compile until it is listed here. */
const STEP_KINDS: Record<ForwardStepKind, true> = { new: true, review: true, repeat: true };

const isStep = (q: unknown): boolean =>
	isObj(q) && typeof q.wordId === 'string' && typeof q.kind === 'string' && Object.hasOwn(STEP_KINDS, q.kind);

function isForwardSession(v: unknown): v is ForwardSession {
	return isSession(v) && Array.isArray(v.revealed) && (v.queue as unknown[]).every(isStep);
}

/**
 * Restore state saved by an earlier run. Missing, unreadable or foreign data
 * yields a fresh state: empty, or demo data in a `VITE_DEMO=1` build. Settings are
 * merged over defaults, so new settings added in later versions get their default values.
 */
export function parseState(
	json: string | null,
	now: number,
	fresh: (now: number) => AppState = DEMO ? makeSeed : () => emptyState()
): AppState {
	if (!json) return fresh(now);
	try {
		const raw = JSON.parse(json);
		if (!isObj(raw) || raw.version !== 1 || !isObj(raw.learning) || !isObj(raw.activity)) return fresh(now);
		const d = defaultSettings();
		const s: Record<string, any> = isObj(raw.settings) ? raw.settings : {};
		const sessions: Record<string, unknown> = isObj(raw.sessions) ? raw.sessions : {};
		const learning: Record<string, LearningEntry> = {};
		for (const [key, value] of Object.entries(raw.learning)) {
			if (wordById.has(key) && isObj(value) && value.wordId === key) learning[key] = value as unknown as LearningEntry;
		}
		const settings: AppState['settings'] = {
			...d,
			...s,
			cloze: { ...d.cloze, ...s.cloze },
			queue: { ...d.queue, ...s.queue },
			template: normalizeTemplate(s.template)
		};
		// No default language: absent means the user has not picked one yet.
		if (!isLocale(s.language)) delete settings.language;
		// A save without the flag predates the wizard: those users skip it.
		settings.wizardDone = typeof s.wizardDone === 'boolean' ? s.wizardDone : true;
		return {
			version: 1,
			learning,
			settings,
			activity: raw.activity as AppState['activity'],
			sessions: {
				forward: isForwardSession(sessions.forward) ? sessions.forward : null,
				cloze: isClozeSession(sessions.cloze) ? sessions.cloze : null
			}
		};
	} catch {
		return fresh(now);
	}
}
