// Runs in vite.config.ts (Node, bundled by esbuild, no `$lib` alias): keep the imports relative.
import { brotliCompressSync, constants } from 'node:zlib';
import { LOCALES, type Locale } from '../i18n/locale';
import { missingLanguages, projectWord } from './project';
import type { I18nWord } from './types';

/** The error text for records that lack a language, or null when every record has all of LOCALES. */
function gapsMessage(words: I18nWord[]): string | null {
	const missing = missingLanguages(words);
	const parts = LOCALES.filter((l) => missing[l]).map((l) => `${l} missing in ${missing[l]} ${missing[l] === 1 ? 'record' : 'records'}`);
	return parts.length ? `words.i18n.json: ${parts.join('; ')}` : null;
}

/** One brotli file per language: that language's words as JSON without indentation. Throws when a record lacks a language. */
export function buildDictionaries(words: I18nWord[]): Record<Locale, Buffer> {
	const gaps = gapsMessage(words);
	if (gaps) throw new Error(gaps);
	const built = {} as Record<Locale, Buffer>;
	for (const locale of LOCALES) {
		const json = Buffer.from(JSON.stringify(words.map((w) => projectWord(w, locale))));
		built[locale] = brotliCompressSync(json, {
			params: {
				[constants.BROTLI_PARAM_MODE]: constants.BROTLI_MODE_TEXT,
				[constants.BROTLI_PARAM_QUALITY]: constants.BROTLI_MAX_QUALITY,
				// Keep 24: decodeWords in load.ts tells an already-decoded body by a leading `[`, which a 24-bit-window stream never starts with.
				[constants.BROTLI_PARAM_LGWIN]: constants.BROTLI_MAX_WINDOW_BITS,
				[constants.BROTLI_PARAM_SIZE_HINT]: json.length
			}
		});
	}
	return built;
}
