// The languages of the app: each has an interface catalog and a full dictionary.
export const LOCALES = ['ru', 'hi', 'id', 'es', 'pt', 'vi', 'tr'] as const;
export type Locale = (typeof LOCALES)[number];

/**
 * localStorage: the next launch asks for the language whatever is saved. «Очистить все данные» sets `1`;
 * «Назад» from the wizard's screen 2 sets the page's language, to be preselected.
 */
export const CHOOSE_LANGUAGE_KEY = 'activateenglish:choose-language';

/** Each language is named in itself, for the language picker. */
export const LOCALE_NAMES: Record<Locale, string> = {
	ru: 'Русский',
	hi: 'हिन्दी',
	id: 'Bahasa Indonesia',
	es: 'Español',
	pt: 'Português',
	vi: 'Tiếng Việt',
	tr: 'Türkçe'
};

export const isLocale = (v: unknown): v is Locale => typeof v === 'string' && (LOCALES as readonly string[]).includes(v);

/**
 * The saved language when it is valid, otherwise the first browser language
 * whose primary subtag (case-insensitive) is supported, otherwise null.
 */
export function detectLocale(saved: unknown, languages: readonly string[] | undefined): Locale | null {
	if (isLocale(saved)) return saved;
	for (const tag of languages ?? []) {
		if (typeof tag !== 'string') continue;
		const primary = tag.split('-')[0].toLowerCase();
		if (isLocale(primary)) return primary;
	}
	return null;
}

/** `settings.language` from the raw `activateenglish:v1` blob, without `parseState`. */
export function savedLanguage(json: string | null): Locale | null {
	if (!json) return null;
	try {
		const raw: unknown = JSON.parse(json);
		if (raw === null || typeof raw !== 'object') return null;
		const settings = (raw as Record<string, unknown>).settings;
		if (settings === null || typeof settings !== 'object') return null;
		const language = (settings as Record<string, unknown>).language;
		return isLocale(language) ? language : null;
	} catch {
		return null;
	}
}
