import type { Locale } from '$lib/paraglide/runtime';

/** A message file as parsed from JSON. */
export type Catalog = Record<string, unknown>;

/** `i18n/descriptions.json`: what each message is and where it is shown, for translators. */
export type Descriptions = Record<string, { where: string; params?: Record<string, string>; maxLength?: number }>;

/** Latin text that stays in Hindi messages. */
const HINDI_LATIN = ['Activate English', 'Google Play', 'Cloze', 'A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

/** The Cyrillic block, written as an escape so that this file passes the no-Cyrillic guard. */
const CYRILLIC = /[\u0400-\u04FF]/;
/** `{name}`, `{count: number}`, markup `{#b}`: everything in braces. */
const BRACES = /\{[^}]*\}/g;
const PLACEHOLDER = /\{\s*([A-Za-z_$][\w$]*)/g;

/**
 * Plural categories that ICU data disagrees on between engines, so a catalog may include them but need not.
 * `vi` is `['other']` in ICU 78 (Node 24, CI) and `['one','other']` in ICU 79 (Node 26, newer browsers).
 */
const OPTIONAL_PLURALS: Partial<Record<Locale, string[]>> = { vi: ['one'] };

type Variant = { text: string; match: Record<string, string> };
type Parsed = { variants: Variant[]; pluralSelectors: string[] };

const isObject = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === 'object' && !Array.isArray(v);

/**
 * A message is a string, or an array holding `{ declarations, selectors, match }`
 * (Paraglide's variants format; `match` keys look like `countPlural=one`).
 * Selectors declared as `local x = count: plural` are plural categories.
 */
function parse(message: unknown): Parsed | null {
	if (typeof message === 'string') return { variants: [{ text: message, match: {} }], pluralSelectors: [] };
	if (!Array.isArray(message) || message.length === 0) return null;
	const variants: Variant[] = [];
	const pluralSelectors: string[] = [];
	for (const item of message) {
		if (!isObject(item) || !isObject(item.match)) return null;
		for (const declaration of Array.isArray(item.declarations) ? item.declarations : []) {
			const local = typeof declaration === 'string' ? /^local\s+(\w+)\s*=.*:\s*plural\b(?!.*type\s*=\s*ordinal)/.exec(declaration) : null;
			if (local) pluralSelectors.push(local[1]);
		}
		for (const [key, text] of Object.entries(item.match)) {
			if (typeof text !== 'string') return null;
			const match: Record<string, string> = {};
			for (const part of key.split(',')) {
				const [selector, value] = part.split('=').map((s) => s.trim());
				match[selector] = value;
			}
			variants.push({ text, match });
		}
	}
	return { variants, pluralSelectors };
}

const placeholders = (parsed: Parsed): string[] => [...new Set(parsed.variants.flatMap((v) => [...v.text.matchAll(PLACEHOLDER)].map((m) => `{${m[1]}}`)))].sort();

/** Plural categories a message provides; `*` is `other`, a plain string is just `other`. */
function categories(parsed: Parsed): string[] {
	const found = new Set<string>(parsed.pluralSelectors.length ? [] : ['other']);
	for (const { match } of parsed.variants) {
		for (const selector of parsed.pluralSelectors) if (selector in match) found.add(match[selector] === '*' ? 'other' : match[selector]);
	}
	return [...found];
}

/**
 * Problems with the `other` catalog against the Russian one; empty means valid.
 * `descriptions` supplies `maxLength`.
 */
export function checkCatalog(ru: Catalog, other: Catalog, locale: Locale, descriptions: Descriptions = {}): string[] {
	const keys = (c: Catalog) => Object.keys(c).filter((k) => k !== '$schema');
	const errors: string[] = [];
	for (const key of keys(ru)) {
		if (!(key in other)) {
			errors.push(`missing key: ${key}`);
			continue;
		}
		errors.push(...checkMessage(key, ru[key], other[key], locale, descriptions[key]?.maxLength));
	}
	for (const key of keys(other)) if (!(key in ru)) errors.push(`extra key: ${key}`);
	return errors;
}

function checkMessage(key: string, ruMessage: unknown, message: unknown, locale: Locale, maxLength?: number): string[] {
	const ru = parse(ruMessage);
	const parsed = parse(message);
	if (!ru) return [`${key}: unsupported message format in ru`];
	if (!parsed) return [`${key}: unsupported message format`];
	const errors: string[] = [];

	const expected = placeholders(ru);
	const actual = placeholders(parsed);
	if (expected.join(', ') !== actual.join(', ')) errors.push(`${key}: placeholders ${expected.join(', ')} ≠ ${actual.join(', ')}`);

	const have = categories(parsed);
	if (ru.pluralSelectors.length === 0) {
		if (parsed.pluralSelectors.length > 0) errors.push(`${key}: unexpected plural`);
	} else {
		const optional = OPTIONAL_PLURALS[locale] ?? [];
		const intl = new Intl.PluralRules(locale).resolvedOptions().pluralCategories as string[];
		const need = intl.filter((c) => !optional.includes(c));
		const allowed = [...new Set([...intl, ...optional])];
		for (const c of need) if (!have.includes(c)) errors.push(`${key}: missing plural category ${c}`);
		for (const c of have) if (!allowed.includes(c)) errors.push(`${key}: extra plural category ${c}`);
	}

	const texts = parsed.variants.map((v) => v.text);
	if (texts.some((t) => t.trim() === '')) errors.push(`${key}: empty`);
	if (locale !== 'ru' && texts.some((t) => CYRILLIC.test(t))) errors.push(`${key}: Cyrillic`);
	if (locale === 'hi' && texts.some((t) => /[A-Za-z]/.test(withoutAllowedLatin(t)))) errors.push(`${key}: Latin text in Hindi`);
	if (maxLength !== undefined && texts.some((t) => t.replace(BRACES, '').length > maxLength)) errors.push(`${key}: longer than ${maxLength}`);
	return errors;
}

function withoutAllowedLatin(text: string): string {
	let rest = text.replace(BRACES, ' ');
	for (const word of HINDI_LATIN) rest = rest.replace(new RegExp(`(?<![A-Za-z0-9])${word}(?![A-Za-z0-9])`, 'g'), ' ');
	return rest;
}
