import type { SortOrder } from '$lib/domain/search';
import { m } from '$lib/paraglide/messages';
import type { BlockId } from '$lib/state/schema';
import { LEVELS, type Level, type Pos, type Register, type Word } from './types';

// Every label is a function of the current language: the catalog is not ready while this module loads.

const POS_LABEL: Record<Pos, () => string> = {
	noun: () => m.pos_noun(),
	verb: () => m.pos_verb(),
	adjective: () => m.pos_adjective(),
	adverb: () => m.pos_adverb(),
	other: () => m.pos_other()
};

const REGISTER_LABEL: Record<Register, () => string> = {
	neutral: () => m.register_neutral(),
	formal: () => m.register_formal(),
	informal: () => m.register_informal(),
	slang: () => m.register_slang()
};

const BLOCK_LABEL: Record<BlockId, () => string> = {
	translations: () => m.block_translations(),
	definition: () => m.block_definition(),
	examples: () => m.block_examples(),
	collocations: () => m.block_collocations(),
	similar: () => m.block_similar()
};

const BLOCK_INLINE: Record<BlockId, () => string> = {
	translations: () => m.block_inline_translations(),
	definition: () => m.block_inline_definition(),
	examples: () => m.block_inline_examples(),
	collocations: () => m.block_inline_collocations(),
	similar: () => m.block_inline_similar()
};

const POS_CHIP: Record<Pos, () => string> = {
	noun: () => m.pos_chip_noun(),
	verb: () => m.pos_chip_verb(),
	adjective: () => m.pos_chip_adjective(),
	adverb: () => m.pos_chip_adverb(),
	other: () => m.pos_chip_other()
};

const REGISTER_CHIP: Record<Register, () => string> = {
	neutral: () => m.register_chip_neutral(),
	formal: () => m.register_chip_formal(),
	informal: () => m.register_chip_informal(),
	slang: () => m.register_chip_slang()
};

const SORT_LABEL: Record<SortOrder, () => string> = {
	freq: () => m.sort_freq(),
	alpha: () => m.sort_alpha(),
	random: () => m.sort_random()
};

export const posLabel = (p: Pos): string => POS_LABEL[p]();
export const registerLabel = (r: Register): string => REGISTER_LABEL[r]();
/** «Переводы»: the block title. */
export const blockLabel = (id: BlockId): string => BLOCK_LABEL[id]();
/** «переводы»: the block name inside a phrase, not a lower-cased title. */
export const blockInline = (id: BlockId): string => BLOCK_INLINE[id]();
/** Filter chips and sheets. */
export const posChip = (p: Pos): string => POS_CHIP[p]();
export const registerChip = (r: Register): string => REGISTER_CHIP[r]();
export const sortLabel = (s: SortOrder): string => SORT_LABEL[s]();

/** Card tags and the Cloze «Мета» hint: part of speech · level · register. */
export function metaTags(w: Word): string[] {
	return [posLabel(w.pos), w.level, registerLabel(w.register)];
}

/** Search row: «deploy v.». */
export const POS_ABBR: Record<Pos, string> = { noun: 'n.', verb: 'v.', adjective: 'adj.', adverb: 'adv.', other: '' };

/** Level chip value: «B2», a run «B2–C1», otherwise a list «A1, B2». Null when any level fits. */
export function levelsLabel(levels: readonly Level[]): string | null {
	if (levels.length === 0) return null;
	const idx = levels.map((l) => LEVELS.indexOf(l)).sort((a, b) => a - b);
	const run = idx.every((v, i) => i === 0 || v === idx[i - 1] + 1);
	if (levels.length > 1 && run) return `${LEVELS[idx[0]]}–${LEVELS[idx[idx.length - 1]]}`;
	return idx.map((i) => LEVELS[i]).join(', ');
}

/** Part-of-speech chip value: «Глагол», or «Глагол +1» for several. Null when any part fits. */
export function posChipValue(pos: readonly Pos[]): string | null {
	if (pos.length === 0) return null;
	return pos.length === 1 ? posChip(pos[0]) : `${posChip(pos[0])} +${pos.length - 1}`;
}
