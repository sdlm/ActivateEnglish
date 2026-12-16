import { words } from '$lib/content';
import type { Level } from '$lib/content/types';
import { presetWords } from '$lib/domain/onboarding';
import { defaultFilters } from '$lib/domain/search';
import { go } from '$lib/nav';
import { search } from './search.svelte';
import { app, isLearning, toggleLearning } from './store.svelte';

/** True while `finishWizard` runs: `/welcome` must not redirect on its own then, the finish navigates itself. */
export const finishing = $state({ value: false });

/**
 * The wizard's end: put the level's most frequent free words into learning, point «Добавить» at that level
 * and mark the wizard done. `null` — the user skipped the level: nothing is added. No navigation here.
 * Idempotent: if the wizard is already done (a late history pop stranded the user on a step), the preset is not added
 * again; the filter still follows the chosen level.
 */
export function startLearning(level: Level | null, now: number = Date.now()): void {
	if (level && !app.settings.wizardDone) for (const id of presetWords(words, level, isLearning)) toggleLearning(id, now);
	search.query = '';
	search.open = false;
	search.filters = { ...defaultFilters(), levels: level ? [level] : [] };
	app.settings.wizardDone = true;
}

/** The last wizard step: start learning, then open «Добавить» in place of the wizard in history. */
export async function finishWizard(level: Level | null): Promise<void> {
	finishing.value = true;
	try {
		startLearning(level);
		await go('/add', { replaceState: true });
	} finally {
		finishing.value = false;
	}
}

/** Leaving the replayed wizard: back to «Настройки»; adds nothing and keeps the flag. */
export async function leaveReplay(): Promise<void> {
	await go('/settings', { replaceState: true });
}
