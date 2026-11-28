import { readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { LOCALES, detectLocale, savedLanguage } from '$lib/i18n/locale';
import { m } from '$lib/paraglide/messages';

const html = readFileSync(new URL('./app.html', import.meta.url), 'utf8');
const src = html.match(/<script id="boot-locale">([\s\S]*?)<\/script>/)?.[1] ?? '';
const table: Record<string, string> = new Function(
	`return ${src.match(/\/\* boot-text \*\/([\s\S]*?)\/\* \/boot-text \*\//)?.[1] ?? 'null'}`
)();

/** Runs the inline script against stubs; returns what it left on <html> and #boot. */
function run(read: () => string | null, languages: string[] | undefined) {
	const boot = { textContent: '' };
	const root = { lang: 'ru' };
	const document = { documentElement: root, getElementById: (id: string) => (id === 'boot' ? boot : null) };
	new Function('localStorage', 'navigator', 'document', src)({ getItem: read }, { languages }, document);
	return { lang: root.lang, text: boot.textContent };
}

test('the text table matches the catalog', () => {
	for (const l of LOCALES) expect(table[l]).toBe(m.boot_loading({}, { locale: l }));
});

const cases: [string | null, string[] | undefined][] = [
	['{"settings":{"language":"hi"}}', ['ru']],
	[null, ['pt-BR']],
	[null, ['PT-br']],
	['{"settings":{"language":"en"}}', ['es-MX']],
	['{', ['hi-IN']],
	['{"settings":{"language":"tr"}}', ['es']],
	[null, ['de']],
	[null, []],
	[null, undefined]
];
test.each(cases)('same rules as detectLocale: saved %j, browser %j', (json, languages) => {
	const locale = detectLocale(savedLanguage(json), languages);
	expect(run(() => json, languages)).toEqual({ lang: locale ?? 'ru', text: locale ? table[locale] : '' });
});

test('storage that throws falls back to the browser language', () => {
	expect(
		run(() => {
			throw new Error('denied');
		}, ['hi-IN'])
	).toEqual({ lang: 'hi', text: table.hi });
});
