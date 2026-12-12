import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { createMirror, restoreFromDurable, type DurableStore } from './durable';
import { parseState } from './persist';
import { emptyState } from './schema';

const KEY = 'activateenglish:v1';

/** Preferences on a Map; `set` resolves on the next tick, like the bridge. */
function fakeDurable(initial: Record<string, string> = {}) {
	const data = new Map(Object.entries(initial));
	return {
		data,
		get: vi.fn(async (key: string) => data.get(key) ?? null),
		set: vi.fn(async (key: string, value: string) => {
			await Promise.resolve();
			data.set(key, value);
		}),
		remove: vi.fn(async (key: string) => {
			await Promise.resolve();
			data.delete(key);
		})
	} satisfies DurableStore & { data: Map<string, string> };
}

function fakeLocal(initial: Record<string, string> = {}) {
	const data = new Map(Object.entries(initial));
	return { data, getItem: (k: string) => data.get(k) ?? null, setItem: vi.fn((k: string, v: string) => void data.set(k, v)) };
}

describe('restoreFromDurable', () => {
	test('restores into an empty localStorage', async () => {
		const local = fakeLocal();
		expect(await restoreFromDurable(local, fakeDurable({ [KEY]: '{"version":1}' }), KEY)).toBe(true);
		expect(local.getItem(KEY)).toBe('{"version":1}');
	});

	test('never overwrites a non-empty localStorage, even when the durable copy differs', async () => {
		const local = fakeLocal({ [KEY]: 'local' });
		expect(await restoreFromDurable(local, fakeDurable({ [KEY]: 'durable' }), KEY)).toBe(false);
		expect(local.getItem(KEY)).toBe('local');
		expect(local.setItem).not.toHaveBeenCalled();
	});

	test('nothing in the durable copy: nothing restored', async () => {
		const local = fakeLocal();
		expect(await restoreFromDurable(local, fakeDurable(), KEY)).toBe(false);
		expect(local.setItem).not.toHaveBeenCalled();
	});

	test('a broken JSON is restored as is, and parses to an empty state', async () => {
		const local = fakeLocal();
		expect(await restoreFromDurable(local, fakeDurable({ [KEY]: '{oops' }), KEY)).toBe(true);
		expect(local.getItem(KEY)).toBe('{oops');
		expect(parseState(local.getItem(KEY), 0, () => emptyState())).toEqual(emptyState());
	});

	test('a durable store that throws: false, no throw', async () => {
		const durable: DurableStore = { get: () => Promise.reject(new Error('no bridge')), set: async () => {}, remove: async () => {} };
		expect(await restoreFromDurable(fakeLocal(), durable, KEY)).toBe(false);
	});

	test('a localStorage that throws: false, no throw', async () => {
		const local = { getItem: () => { throw new Error('blocked'); }, setItem: () => {} };
		expect(await restoreFromDurable(local, fakeDurable({ [KEY]: 'x' }), KEY)).toBe(false);
	});
});

describe('createMirror', () => {
	beforeEach(() => vi.useFakeTimers());
	afterEach(() => vi.useRealTimers());

	test('three writes within the delay: one set, with the last value', async () => {
		const durable = fakeDurable();
		const mirror = createMirror(durable, KEY, 500);
		mirror.write('a');
		await vi.advanceTimersByTimeAsync(100);
		mirror.write('b');
		await vi.advanceTimersByTimeAsync(100);
		mirror.write('c');
		await vi.advanceTimersByTimeAsync(499);
		expect(durable.set).not.toHaveBeenCalled();
		await vi.advanceTimersByTimeAsync(1);
		expect(durable.set).toHaveBeenCalledOnce();
		expect(durable.set).toHaveBeenCalledWith(KEY, 'c');
	});

	test('flush writes the pending value at once and resolves after the set lands', async () => {
		const durable = fakeDurable();
		const mirror = createMirror(durable, KEY, 500);
		mirror.write('x');
		await mirror.flush();
		expect(durable.data.get(KEY)).toBe('x');
		await vi.advanceTimersByTimeAsync(1000);
		expect(durable.set).toHaveBeenCalledOnce();
	});

	test('flush with nothing pending: no set', async () => {
		const durable = fakeDurable();
		await createMirror(durable, KEY, 500).flush();
		expect(durable.set).not.toHaveBeenCalled();
	});

	test('a set that rejects: flush still resolves', async () => {
		const durable: DurableStore = { get: async () => null, set: () => Promise.reject(new Error('full')), remove: async () => {} };
		const mirror = createMirror(durable, KEY, 500);
		mirror.write('x');
		await expect(mirror.flush()).resolves.toBeUndefined();
	});

	test('clear drops the pending value and removes the durable copy', async () => {
		const durable = fakeDurable({ [KEY]: 'old' });
		const mirror = createMirror(durable, KEY, 500);
		mirror.write('x');
		await mirror.clear();
		await vi.advanceTimersByTimeAsync(1000);
		await mirror.flush();
		expect(durable.set).not.toHaveBeenCalled();
		expect(durable.data.has(KEY)).toBe(false);
	});

	test('clear waits for a set already on its way: the copy it lands is removed', async () => {
		const durable = fakeDurable();
		const mirror = createMirror(durable, KEY, 500);
		mirror.write('x');
		const flushing = mirror.flush();
		await mirror.clear();
		await flushing;
		expect(durable.data.has(KEY)).toBe(false);
	});

	test('a remove that rejects: clear still resolves', async () => {
		const durable: DurableStore = { get: async () => null, set: async () => {}, remove: () => Promise.reject(new Error('no bridge')) };
		await expect(createMirror(durable, KEY, 500).clear()).resolves.toBeUndefined();
	});
});
