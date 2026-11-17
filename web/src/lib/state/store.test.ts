import { expect, test } from 'vitest';
import { app, resetDemo } from './store.svelte';

test('the language of the page is in the settings after start and after a reset', () => {
	expect(app.settings.language).toBe('ru');
	app.settings.language = 'hi';
	resetDemo();
	expect(app.settings.language).toBe('ru');
});
