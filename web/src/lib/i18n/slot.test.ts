import { describe, expect, test } from 'vitest';
import { aroundSlot, SLOT } from './slot';

describe('aroundSlot', () => {
	test('splits around the slot', () => {
		expect(aroundSlot(`🔥 ещё ${SLOT} слов до стрика`)).toEqual(['🔥 ещё ', ' слов до стрика']);
	});

	test('slot at either end', () => {
		expect(aroundSlot(`${SLOT} शब्द`)).toEqual(['', ' शब्द']);
		expect(aroundSlot(`Faltan ${SLOT}`)).toEqual(['Faltan ', '']);
	});

	test('no slot: the text stays before', () => {
		expect(aroundSlot('Sin hueco')).toEqual(['Sin hueco', '']);
	});

	test('a repeated slot is dropped after the first split', () => {
		expect(aroundSlot(`a ${SLOT} b ${SLOT} c`)).toEqual(['a ', ' b  c']);
	});
});
