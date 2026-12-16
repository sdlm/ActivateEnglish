import { describe, expect, test } from 'vitest';
import { aboutRows, feedbackHref } from './about';

describe('feedbackHref', () => {
	test('a letter to support with the version in the subject', () => {
		expect(feedbackHref('0.2.2')).toBe('mailto:support@activate-english.app?subject=Activate%20English%200.2.2');
	});
});

describe('aboutRows', () => {
	test('the app: feedback, share, rate', () => {
		expect(aboutRows(true)).toEqual(['feedback', 'share', 'rate']);
	});

	test('the web: feedback and install on the phone', () => {
		expect(aboutRows(false)).toEqual(['feedback', 'install']);
	});
});

