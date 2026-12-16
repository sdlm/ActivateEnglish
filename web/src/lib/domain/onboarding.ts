import type { Level, Word } from '$lib/content/types';

/** How many words the wizard adds for the chosen level. */
export const PRESET_SIZE = 20;

/** Ids of the `size` most frequent words of `level` that are not in learning yet, most frequent first. */
export function presetWords(
	words: readonly Word[],
	level: Level,
	isLearning: (id: string) => boolean,
	size = PRESET_SIZE
): string[] {
	return words
		.filter((w) => w.level === level && !isLearning(w.id))
		.sort((a, b) => a.freqRank - b.freqRank)
		.slice(0, Math.max(0, size))
		.map((w) => w.id);
}
