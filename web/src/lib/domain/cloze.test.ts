import { describe, expect, test } from 'vitest';
import { applyLetterHint, choices, isCorrect, knownLetters, linkWords, maxHintLetters, parseCloze, pickSentence, recordShow, ruledOut, sentenceWeights, typingState } from './cloze';

describe('parseCloze', () => {
	test('splits around the single gap', () => {
		expect(parseCloze('They {{deployed}} the fix overnight.')).toEqual({
			before: 'They ',
			answer: 'deployed',
			after: ' the fix overnight.'
		});
	});
	test('rejects zero or several gaps', () => {
		expect(() => parseCloze('No gap here.')).toThrow();
		expect(() => parseCloze('{{a}} and {{b}}')).toThrow();
	});
});

describe('isCorrect', () => {
	test('requires the exact form', () => {
		expect(isCorrect('deployed', 'deployed')).toBe(true);
		expect(isCorrect('deploy', 'deployed')).toBe(false);
	});
	test('ignores case and surrounding spaces', () => {
		expect(isCorrect('  Deployed ', 'deployed')).toBe(true);
	});
	test('treats typographic apostrophes and repeated spaces as equal', () => {
		expect(isCorrect('don’t', "don't")).toBe(true);
		expect(isCorrect('a  b', 'a b')).toBe(true);
	});
	test('any typo is an error', () => {
		expect(isCorrect('deplyed', 'deployed')).toBe(false);
	});
});

describe('typingState', () => {
	test('empty field is neutral', () => {
		expect(typingState('', 'deploy')).toBe('empty');
		expect(typingState('  ', 'deploy')).toBe('empty');
	});
	test('a prefix of the answer is on track', () => {
		expect(typingState('d', 'deploy')).toBe('ok');
		expect(typingState('de', 'deploy')).toBe('ok');
		expect(typingState('deploy', 'deploy')).toBe('ok');
	});
	test('a letter off the answer is wrong', () => {
		expect(typingState('des', 'deploy')).toBe('bad');
		expect(typingState('deploys', 'deploy')).toBe('bad');
	});
	test('trailing spaces after the full answer are fine', () => {
		expect(typingState('deploy ', 'deploy')).toBe('ok');
		expect(typingState('deploy  ', 'deploy')).toBe('ok');
	});
	test('a space inside a word is wrong', () => {
		expect(typingState('dep ', 'deploy')).toBe('bad');
	});
	test('multi-word answers accept the space between words', () => {
		expect(typingState('set ', 'set up')).toBe('ok');
		expect(typingState('set  u', 'set up')).toBe('ok');
		expect(typingState('set x', 'set up')).toBe('bad');
	});
	test('ignores case and typographic apostrophes', () => {
		expect(typingState('Don’', "don't")).toBe('ok');
	});
});

describe('choices', () => {
	test('contains the answer and all options exactly once', () => {
		const c = choices('deployed', ['installed', 'released', 'launched'], () => 0.3);
		expect([...c].sort()).toEqual(['deployed', 'installed', 'launched', 'released']);
	});
});

describe('linkWords', () => {
	const index = new Map([
		['deploy', 'deploy'],
		['deployed', 'deploy'],
		['servers', 'server']
	]);
	test('links base and inflected forms, merges plain text', () => {
		expect(linkWords('We deployed new servers today.', index)).toEqual([
			{ text: 'We ', wordId: null },
			{ text: 'deployed', wordId: 'deploy' },
			{ text: ' new ', wordId: null },
			{ text: 'servers', wordId: 'server' },
			{ text: ' today.', wordId: null }
		]);
	});
	test('matching ignores case', () => {
		expect(linkWords('Deploy it', index)[0]).toEqual({ text: 'Deploy', wordId: 'deploy' });
	});
});

describe('letter hint', () => {
	test('at most two letters, never the whole word', () => {
		expect(maxHintLetters('deployed')).toBe(2);
		expect(maxHintLetters('go')).toBe(1);
	});
	test('first letter into an empty field', () => {
		expect(applyLetterHint('deployed', '', '')).toEqual({ prefix: 'd', typed: '' });
	});
	test('second letter keeps typing that agrees with the prefix', () => {
		expect(applyLetterHint('deployed', 'd', 'epl')).toEqual({ prefix: 'de', typed: 'pl' });
	});
	test('typing that contradicts the prefix is cleared', () => {
		expect(applyLetterHint('deployed', '', 'xyz')).toEqual({ prefix: 'd', typed: '' });
	});
	test('correctly typed letters count as known, any case', () => {
		expect(knownLetters('deployed', '')).toBe(0);
		expect(knownLetters('deployed', 'x')).toBe(0);
		expect(knownLetters('deployed', 'D')).toBe(1);
		expect(knownLetters('deployed', 'dx')).toBe(1);
		expect(knownLetters('deployed', 'dep')).toBe(2);
		expect(knownLetters('go', 'go')).toBe(1);
	});
	test('a correctly typed first letter makes the hint reveal the second one', () => {
		expect(applyLetterHint('deployed', '', 'd')).toEqual({ prefix: 'de', typed: '' });
		expect(applyLetterHint('deployed', '', 'dx')).toEqual({ prefix: 'de', typed: '' });
		expect(applyLetterHint('deployed', '', 'depl')).toEqual({ prefix: 'de', typed: 'pl' });
	});
});

describe('ruledOut', () => {
	const fits = ['stopped', 'blocked'];

	test('nothing while the input is empty or still on the answer', () => {
		expect(ruledOut('', 'suspended', fits)).toEqual([]);
		expect(ruledOut('s', 'suspended', fits)).toEqual([]);
		expect(ruledOut('suspended ', 'suspended', fits)).toEqual([]);
	});

	test('a word shows once the input leaves the answer and still starts the word', () => {
		expect(ruledOut('st', 'suspended', fits)).toEqual(['stopped']);
		expect(ruledOut('stopped', 'suspended', fits)).toEqual(['stopped']);
		expect(ruledOut('b', 'suspended', fits)).toEqual(['blocked']);
	});

	test('nothing when the input starts no word', () => {
		expect(ruledOut('stoppedx', 'suspended', fits)).toEqual([]);
		expect(ruledOut('x', 'suspended', fits)).toEqual([]);
	});

	test('the first letter is enough when the word starts differently', () => {
		expect(ruledOut('w', 'strange', ['weird', 'odd'])).toEqual(['weird']);
		expect(ruledOut('o', 'strange', ['weird', 'odd'])).toEqual(['odd']);
	});

	test('several words for one input, in alsoFits order', () => {
		expect(ruledOut('g', 'happy', ['great', 'sad', 'glad'])).toEqual(['great', 'glad']);
	});

	test('ignores case and typographic apostrophes', () => {
		expect(ruledOut('W', 'strange', ['weird'])).toEqual(['weird']);
		expect(ruledOut('don’', 'never', ["don't"])).toEqual(["don't"]);
	});
});

describe('sentenceWeights', () => {
	test('nothing shown: all equal', () => {
		expect(sentenceWeights(4)).toEqual([1, 1, 1, 1]);
	});

	test('last shown is 0, the one before is lower than older ones, unseen are highest', () => {
		let h = recordShow(undefined, 2); // show 1
		h = recordShow(h, 0); // show 2
		h = recordShow(h, 1); // show 3
		const w = sentenceWeights(5, h);
		expect(w[1]).toBe(0); // last
		expect(w[0]).toBeCloseTo(1 / 2); // the one before
		expect(w[2]).toBeCloseTo(2 / 3); // older
		expect(w[3]).toBe(1);
		expect(w[4]).toBe(1);
	});

	test('weight grows with age but stays below unseen', () => {
		let h = recordShow(undefined, 0);
		for (let i = 0; i < 50; i++) h = recordShow(h, 1 + (i % 2));
		const w = sentenceWeights(4, h);
		expect(w[0]).toBeGreaterThan(w[1]);
		expect(w[0]).toBeLessThan(w[3]);
	});

	test('history longer than the sentence list is ignored past its end', () => {
		const h = recordShow(recordShow(undefined, 7), 1);
		expect(sentenceWeights(3, h)).toEqual([1, 0, 1]);
	});
});

describe('pickSentence', () => {
	test('never repeats the last sentence', () => {
		let h = recordShow(undefined, 0);
		for (let i = 0; i < 200; i++) {
			const last = h.last.indexOf(h.count);
			const next = pickSentence(3, h);
			expect(next).not.toBe(last);
			h = recordShow(h, next);
		}
	});

	test('picks by weight', () => {
		const h = recordShow(recordShow(undefined, 0), 1); // weights [0.5, 0, 1]
		expect(pickSentence(3, h, () => 0)).toBe(0);
		expect(pickSentence(3, h, () => 0.3)).toBe(0); // 0.45 < 0.5
		expect(pickSentence(3, h, () => 0.4)).toBe(2); // 0.6 > 0.5
		expect(pickSentence(3, h, () => 0.999)).toBe(2);
	});

	test('a single sentence is shown every time', () => {
		expect(pickSentence(1, recordShow(undefined, 0))).toBe(0);
	});
});

describe('recordShow', () => {
	test('counts shows and keeps the last show of each sentence', () => {
		let h = recordShow(undefined, 1);
		h = recordShow(h, 0);
		h = recordShow(h, 1);
		expect(h).toEqual({ count: 3, last: [2, 3] });
	});

	test('does not mutate the previous history', () => {
		const a = recordShow(undefined, 0);
		recordShow(a, 1);
		expect(a).toEqual({ count: 1, last: [1] });
	});
});
