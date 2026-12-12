import { expect, test, vi } from 'vitest';
import { CHOOSE_LANGUAGE_KEY } from '$lib/i18n/locale';
import { STORAGE_KEY } from './persist';
import { app, resetDemo, wipeData } from './store.svelte';

test('the language of the page is in the settings after start and after a reset', () => {
	expect(app.settings.language).toBe('ru');
	app.settings.language = 'hi';
	resetDemo();
	expect(app.settings.language).toBe('ru');
});

test('wipeData: removes the saved state and its durable copy, marks the chooser, then reloads', async () => {
	const order: string[] = [];
	const local = new Map<string, string>([[STORAGE_KEY, '{"version":1}']]);
	await wipeData({
		local: {
			removeItem: (k) => void local.delete(k),
			setItem: (k, v) => void local.set(k, v)
		},
		mirror: { write: () => {}, flush: async () => {}, clear: async () => void order.push('clear') },
		reload: () => order.push('reload')
	});
	expect(local.has(STORAGE_KEY)).toBe(false);
	expect(local.get(CHOOSE_LANGUAGE_KEY)).toBe('1');
	expect(order).toEqual(['clear', 'reload']);
});

test('wipeData: a storage that throws still reloads', async () => {
	const reload = vi.fn();
	const fail = () => {
		throw new Error('blocked');
	};
	await wipeData({ local: { removeItem: fail, setItem: fail }, mirror: null, reload });
	expect(reload).toHaveBeenCalledOnce();
});
