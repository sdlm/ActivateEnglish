import type { Locale } from '$lib/i18n/locale';

/** `other`: whatever else the dictionary has (preposition, pronoun, conjunction) — too few words for a part of their own. */
export type Pos = 'noun' | 'verb' | 'adjective' | 'adverb' | 'other';
export type Level = 'A1' | 'A2' | 'B1' | 'B2' | 'C1' | 'C2';
export type Register = 'neutral' | 'formal' | 'informal' | 'slang';

export const LEVELS: Level[] = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
export const POS_LIST: Pos[] = ['noun', 'verb', 'adjective', 'adverb', 'other'];

/** The dictionary's part of speech → the app's: the four main ones as they are, anything else is `other`. */
export function toPos(p: string): Pos {
	return (POS_LIST as string[]).includes(p) ? (p as Pos) : 'other';
}
export const REGISTERS: Register[] = ['neutral', 'formal', 'informal', 'slang'];

export interface ClozeSentence {
	/** Exactly one gap: "They {{deployed}} the fix overnight." */
	en: string;
	/** The sentence in the page's language. */
	text: string;
	/** Three wrong choices in the same grammatical form as the gap. */
	options: string[];
	/** Words that fit the gap as well as the answer, in the same form; shown as «Точно не» while typing. */
	alsoFits: string[];
}

export interface Word {
	/** = word.toLowerCase() */
	id: string;
	/** Dictionary form. */
	word: string;
	/** All other forms, irregular included: deploys, deployed, deploying. */
	forms: string[];
	pos: Pos;
	level: Level;
	register: Register;
	/** Lower = more frequent; used by «по частотности». */
	freqRank: number;
	/** Shares sum to 100. */
	translations: { text: string; share: number }[];
	/** In English. */
	definition: string;
	examples: { en: string; text: string }[];
	collocations: string[];
	/** note: when to prefer one over the other, in the page's language. */
	similar: { word: string; note: string }[];
	cloze: ClozeSentence[];
}

type PerLocale<T> = Partial<Record<Locale, T>>;

/** A record of `words.i18n.json`: the English part is shared, four fields carry a text per language. */
export interface I18nWord extends Omit<Word, 'translations' | 'examples' | 'similar' | 'cloze'> {
	translations: PerLocale<{ text: string; share: number }[]>;
	examples: ({ en: string } & PerLocale<string>)[];
	similar: { word: string; note: PerLocale<string> }[];
	cloze: ({ en: string; options: string[]; alsoFits: string[] } & PerLocale<string>)[];
}
