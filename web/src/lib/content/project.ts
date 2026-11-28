// Relative, not `$lib`: dictionary-build.ts pulls this file into vite.config.ts, which has no alias.
import { LOCALES, type Locale } from '../i18n/locale';
import type { I18nWord, Word } from './types';

/** The record has the language in every one of the four fields that carry it. */
function hasLocale(w: I18nWord, locale: Locale): boolean {
	return (
		w.translations[locale] !== undefined &&
		w.examples.every((e) => typeof e[locale] === 'string') &&
		w.similar.every((s) => typeof s.note[locale] === 'string') &&
		w.cloze.every((c) => typeof c[locale] === 'string')
	);
}

/** The flat record the app works with, in one language. Keys of other languages never get into it. */
export function projectWord(w: I18nWord, locale: Locale): Word {
	if (!hasLocale(w, locale)) throw new Error(`${w.id}: no ${locale}`);
	return {
		...w,
		translations: w.translations[locale]!,
		examples: w.examples.map((e) => ({ en: e.en, text: e[locale]! })),
		similar: w.similar.map((s) => ({ word: s.word, note: s.note[locale]! })),
		cloze: w.cloze.map((c) => ({ en: c.en, text: c[locale]!, options: c.options, alsoFits: c.alsoFits }))
	};
}

/** How many records lack each language; only the languages with a gap. */
export function missingLanguages(words: I18nWord[]): Partial<Record<Locale, number>> {
	const missing: Partial<Record<Locale, number>> = {};
	for (const locale of LOCALES) {
		const count = words.filter((w) => !hasLocale(w, locale)).length;
		if (count) missing[locale] = count;
	}
	return missing;
}
