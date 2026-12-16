import { expect, test } from 'vitest';
import { rootTarget } from './onboarding';

test('the root opens the wizard until it is done, then «Добавить»', () => {
	expect(rootTarget(false)).toBe('/welcome');
	expect(rootTarget(true)).toBe('/add');
});
