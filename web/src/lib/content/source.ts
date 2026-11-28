import type { Locale } from '$lib/i18n/locale';
import raw from './words.json';
import { projectWord } from './project';
import type { I18nWord, Word } from './types';

/** The dictionary in one language; here the 30 mock words, projected. */
export async function loadDictionary(locale: Locale): Promise<Word[]> {
	return (raw as I18nWord[]).map((w) => projectWord(w, locale));
}

/** Where the language's dictionary file is fetched from; null while the words are bundled. */
export function dictionaryUrl(_locale: Locale): string | null {
	return null;
}
