import { describe, expect, test } from 'vitest';
import { backAction, barStyle } from './shell';

describe('backAction', () => {
	test('a tab root closes the app', () => {
		for (const id of ['/', '/add', '/review/forward', '/review/cloze', '/settings']) expect(backAction(id, {})).toBe('exit');
	});

	test('nested screens and the word card go one step back', () => {
		for (const id of ['/word/[id]', '/settings/queue', '/settings/language', '/settings/stats', '/settings/template', '/settings/cloze'])
			expect(backAction(id, {})).toBe('back');
		expect(backAction('/word/[id]', { from: 'my-words' })).toBe('back');
	});

	test('an open filter sheet on «Добавить» is closed, not the app', () => {
		expect(backAction('/add', { sheet: 'level' as never })).toBe('back');
	});

	test('the wizard goes back to the language screen from screen 2 and pages back from the later steps', () => {
		expect(backAction('/welcome', {})).toBe('language');
		expect(backAction('/welcome', { wizardStep: 3 })).toBe('back');
	});

	test('the replayed wizard goes back', () => {
		expect(backAction('/settings/how-it-works', {})).toBe('back');
	});

	test('an unknown route goes back', () => {
		expect(backAction(null, {})).toBe('back');
	});
});

describe('barStyle', () => {
	test('a fixed theme fixes the bar icons; «Авто» follows the system, as the page does', () => {
		expect(barStyle('dark')).toBe('DARK');
		expect(barStyle('light')).toBe('LIGHT');
		expect(barStyle('auto')).toBe('DEFAULT');
	});
});
