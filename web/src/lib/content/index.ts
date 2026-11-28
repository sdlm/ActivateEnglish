import { locale } from '$lib/i18n/boot'; // first: the dictionary loads once the language is known
import { dictionaryUrl, loadDictionary } from './source';
import { toPos, type Word } from './types';

/** Through here, not ./source directly: `--mode data` swaps ./source only for this module's imports. */
export { dictionaryUrl };

/** Where this page's dictionary file lives; null while the words are bundled. */
export const dictionaryFile: string | null = dictionaryUrl(locale);

// The dictionary has more parts of speech than the app shows: an unknown one would break every label of the word.
export const words: Word[] = (await loadDictionary(locale)).map((w) => ({ ...w, pos: toPos(w.pos) }));

export const wordById: Map<string, Word> = new Map(words.map((w) => [w.id, w]));

/** Lower-cased word and every form → word id. */
export function buildFormIndex(list: Word[]): Map<string, string> {
	const index = new Map<string, string>();
	for (const w of list) {
		for (const f of [w.word, ...w.forms]) index.set(f.toLowerCase(), w.id);
	}
	return index;
}

export const formIndex = buildFormIndex(words);
