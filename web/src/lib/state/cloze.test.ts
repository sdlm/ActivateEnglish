import { beforeEach, describe, expect, test } from 'vitest';
import { introduceForward, newEntry } from '$lib/domain/learning';
import { DAY, dayKey } from '$lib/domain/time';
import { answerCloze, cloze, ensureClozeSession, finishClozeSession, nextCloze, noteRuledOut, syncClozeView, useLetterHint } from './cloze.svelte';
import { app, resetDemo } from './store.svelte';

const today = () => app.activity[dayKey(Date.now())]?.counted ?? 0;
const introduced = () => app.activity[dayKey(Date.now())]?.introduced ?? 0;

/** Answer open words correctly until `id` is the current one. */
function answerUntil(id: string) {
	while (cloze.view!.wordId !== id) {
		answerCloze('correct', 'x');
		nextCloze();
	}
}

function start() {
	ensureClozeSession();
	syncClozeView();
	return app.sessions.cloze!;
}

beforeEach(() => {
	resetDemo();
	cloze.view = null;
	app.settings.cloze.onboarded = true;
});

describe('ensureClozeSession', () => {
	test('starts a session with the due Cloze words, oldest first', () => {
		expect(start().queue).toEqual(['eat', 'house', 'borrow']);
		expect(cloze.view?.wordId).toBe('eat');
	});

	test('no session before onboarding', () => {
		app.settings.cloze.onboarded = false;
		ensureClozeSession();
		expect(app.sessions.cloze).toBeNull();
	});

	test('a session from another day is replaced', () => {
		start();
		app.sessions.cloze!.day = '2000-01-01';
		app.sessions.cloze!.queue = ['house'];
		expect(start().queue).toEqual(['eat', 'house', 'borrow']);
	});

	test('words removed from learning are pruned', () => {
		start();
		delete app.learning.house;
		expect(start().queue).toEqual(['eat', 'borrow']);
	});

	test('a session that lost every word before an answer is dropped', () => {
		start();
		for (const id of ['eat', 'house', 'borrow']) delete app.learning[id];
		ensureClozeSession();
		expect(app.sessions.cloze).toBeNull();
	});
});

describe('answerCloze', () => {
	test('correct: grades with the success factor, counts for the streak, shows the closed view', () => {
		start();
		answerCloze('correct', 'eaten');
		expect(app.learning.eat.cloze!.intervalMs).toBe(2.5 * 2.5 * DAY);
		expect(today()).toBe(1);
		expect(cloze.view?.closed).toEqual({ outcome: 'correct', picked: 'eaten' });
		expect(app.sessions.cloze!.queue).toEqual(['house', 'borrow']);
	});

	test('giving up is a fail and also counts for the streak', () => {
		start();
		answerCloze('gaveUp', null);
		expect(app.learning.eat.cloze!.intervalMs).toBe(1.25 * DAY);
		expect(today()).toBe(1);
		expect(cloze.view?.closed?.outcome).toBe('gaveUp');
	});

	test('auto-advance skips the result screen only for a correct answer', () => {
		app.settings.cloze.autoAdvance = true;
		start();
		answerCloze('correct', 'x');
		expect(cloze.view?.wordId).toBe('house');
		expect(cloze.view?.closed).toBeNull();
		answerCloze('wrong', 'x');
		expect(cloze.view?.wordId).toBe('house');
		expect(cloze.view?.closed?.outcome).toBe('wrong');
	});

	test('a closed word cannot be answered twice', () => {
		start();
		answerCloze('wrong', 'x');
		answerCloze('correct', 'x');
		expect(app.sessions.cloze!.done).toHaveLength(1);
		expect(today()).toBe(1);
	});
});

describe('nextCloze', () => {
	test('on an open word it is a skip: back of the queue, no streak, no grading', () => {
		start();
		const before = app.learning.eat.cloze;
		nextCloze();
		expect(app.sessions.cloze!.queue).toEqual(['house', 'borrow', 'eat']);
		expect(app.learning.eat.cloze).toEqual(before);
		expect(today()).toBe(0);
		expect(cloze.view?.wordId).toBe('house');
	});

	test('on a closed word it moves on; after the last word the view is empty (summary)', () => {
		start();
		for (let i = 0; i < 3; i++) {
			answerCloze('correct', 'x');
			nextCloze();
		}
		expect(cloze.view).toBeNull();
		expect(app.sessions.cloze!.done).toHaveLength(3);
	});
});

describe('useLetterHint', () => {
	test('reveals letters of the gap form, at most two', () => {
		start();
		const v = cloze.view!;
		useLetterHint();
		useLetterHint();
		useLetterHint();
		expect(v.prefix).toHaveLength(2);
		expect(v.typed).toBe('');
	});
	test('does nothing once the first two letters are typed correctly', () => {
		start();
		const v = cloze.view!;
		useLetterHint();
		useLetterHint();
		const two = v.prefix;
		v.prefix = '';
		v.typed = two;
		useLetterHint();
		expect(v.prefix).toBe('');
		expect(v.typed).toBe(two);
	});
});

describe('summary', () => {
	test('a finished session stays on its summary until «Готово»', () => {
		start();
		for (let i = 0; i < 3; i++) {
			answerCloze('correct', 'x');
			nextCloze();
		}
		ensureClozeSession();
		expect(app.sessions.cloze!.queue).toEqual([]);
		expect(app.sessions.cloze!.done).toHaveLength(3);
	});
});

describe('finishClozeSession', () => {
	test('starts a new session right away when words are due', () => {
		start();
		for (let i = 0; i < 3; i++) {
			answerCloze('correct', 'x');
			nextCloze();
		}
		app.learning.journey.cloze!.dueAt = Date.now() - 1000;
		finishClozeSession();
		expect(app.sessions.cloze!.queue).toEqual(['journey']);
		expect(cloze.view?.wordId).toBe('journey');
	});

	test('leaves no session when nothing is due', () => {
		start();
		for (let i = 0; i < 3; i++) {
			answerCloze('correct', 'x');
			nextCloze();
		}
		finishClozeSession();
		expect(app.sessions.cloze).toBeNull();
		expect(cloze.view).toBeNull();
	});
});

describe('noteRuledOut', () => {
	function typeInto(typed: string) {
		cloze.view!.typed = typed;
		noteRuledOut();
	}

	test('a new word starts with nothing ruled out', () => {
		start();
		expect(cloze.view!.ruledOut).toEqual([]);
	});

	test('a word shows once typed and stays when the input is erased', () => {
		start();
		cloze.view!.sentence = 0; // «She {{eats}} an apple every morning.», alsoFits: has
		typeInto('h');
		expect(cloze.view!.ruledOut).toEqual(['has']);
		typeInto('');
		typeInto('ha');
		expect(cloze.view!.ruledOut).toEqual(['has']);
	});

	test('letters revealed by the hint count as typed', () => {
		start();
		cloze.view!.sentence = 0;
		useLetterHint();
		typeInto('h');
		expect(cloze.view!.ruledOut).toEqual([]);
	});

	test('the next word starts over', () => {
		start();
		cloze.view!.sentence = 0;
		typeInto('h');
		nextCloze();
		expect(cloze.view!.wordId).toBe('house');
		expect(cloze.view!.ruledOut).toEqual([]);
	});

	test('a closed word is left alone', () => {
		start();
		cloze.view!.sentence = 0;
		answerCloze('wrong', 'x');
		typeInto('h');
		expect(cloze.view!.ruledOut).toEqual([]);
	});
});

describe('«Слова в Cloze»', () => {
	test('«После прямого»: a word with forward interval ≥ 7 days comes in, a shorter one does not', () => {
		app.learning.reliable.forward = { intervalMs: 7 * DAY, dueAt: Date.now() + DAY };
		expect(start().queue).toContain('reliable');
		expect(app.sessions.cloze!.queue).not.toContain('guy');
	});

	test('«Сразу»: words seen in forward and never seen words come as new, by adding', () => {
		app.settings.queue.clozeEntry = 'onAdd';
		app.settings.queue.newOrder = 'last';
		expect(start().queue).toEqual([
			'eat', 'house', 'borrow',
			'often', 'cheap', 'improve', 'deploy', 'outcome', 'reliable', 'purchase', 'guy',
			'thorough', 'mitigate', 'chill', 'awesome'
		]);
	});

	test('«Сразу»: a word seen in forward takes no slot; the first answer of a never seen word takes one', () => {
		app.settings.queue.clozeEntry = 'onAdd';
		app.settings.queue.newOrder = 'first';
		start();
		expect(cloze.view!.wordId).toBe('often');
		answerUntil('thorough');
		expect(app.learning.often.cloze).not.toBeNull();
		expect(app.sessions.cloze!.done[0]).toEqual({ wordId: 'often', outcome: 'correct', isNew: true });
		expect(introduced()).toBe(0);
		answerCloze('wrong', 'x');
		expect(app.learning.thorough.clozeEnteredAt).not.toBeNull();
		expect(app.sessions.cloze!.done.at(-1)).toEqual({ wordId: 'thorough', outcome: 'wrong', isNew: true });
		expect(introduced()).toBe(1);
	});

	test('«Сразу»: a word introduced in forward today takes no second slot', () => {
		app.settings.queue.clozeEntry = 'onAdd';
		app.settings.queue.newOrder = 'first';
		app.settings.queue.newPerDay = 1;
		app.learning.thorough = introduceForward(app.learning.thorough, Date.now(), app.settings.queue);
		app.activity[dayKey(Date.now())] = { counted: 1, seconds: 0, introduced: 1 };
		const queue = start().queue;
		expect(queue).toContain('thorough');
		expect(queue).not.toContain('mitigate');
		answerUntil('thorough');
		answerCloze('correct', 'x');
		expect(introduced()).toBe(1);
	});

	test('a word added mid-session goes to the end of the queue', () => {
		app.settings.queue.clozeEntry = 'onAdd';
		const s = start();
		app.learning.dope = newEntry('dope', Date.now());
		ensureClozeSession();
		expect(app.sessions.cloze!.queue.at(-1)).toBe('dope');
		expect(app.sessions.cloze!.total).toBe(s.total + 1);
	});

	test('switching back to «После прямого» drops unseen words from the session', () => {
		app.settings.queue.clozeEntry = 'onAdd';
		start();
		app.settings.queue.clozeEntry = 'afterForward';
		ensureClozeSession();
		syncClozeView();
		expect(app.sessions.cloze!.queue).toEqual(['eat', 'house', 'borrow']);
		expect(cloze.view?.wordId).toBe('eat');
	});
});

describe('sentence choice', () => {
	test('every show is recorded and the next show never repeats the last sentence', () => {
		start();
		const v = cloze.view!;
		expect(app.learning[v.wordId].clozeShows).toEqual({ count: 1, last: lastOf(v.sentence, 1) });
		// skip all words so `eat` comes back
		const id = v.wordId;
		const first = v.sentence;
		do nextCloze();
		while (cloze.view!.wordId !== id);
		expect(cloze.view!.sentence).not.toBe(first);
		expect(app.learning[id].clozeShows!.count).toBe(2);
	});

	test('reopening the screen keeps the open view and does not count a show', () => {
		start();
		const id = cloze.view!.wordId;
		syncClozeView();
		expect(app.learning[id].clozeShows!.count).toBe(1);
	});
});

function lastOf(i: number, show: number): number[] {
	const a: number[] = Array(i).fill(0);
	a[i] = show;
	return a;
}
