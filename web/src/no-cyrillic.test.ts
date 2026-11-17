import { readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, test } from 'vitest';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const CYRILLIC = /[А-Яа-яЁё]/;

/** All source files are scanned except tests and generated code. */
function sourceFiles(dir: string): string[] {
	return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
		const path = join(dir, e.name);
		if (e.isDirectory()) return path === join(ROOT, 'src/lib/paraglide') ? [] : sourceFiles(path);
		return /\.(svelte|ts)$/.test(e.name) && !e.name.endsWith('.test.ts') ? [path] : [];
	});
}

const blank = (s: string) => s.replace(/[^\n]/g, ' ');

/** Code without comments, line numbers kept. A `//` right after `:` or a quote is not a comment (URLs). */
function stripComments(text: string): string {
	return text
		.replace(/\/\*[\s\S]*?\*\//g, blank)
		.replace(/<!--[\s\S]*?-->/g, blank)
		.replace(/(?<![:'"`\\])\/\/[^\n]*/g, '');
}

/** Cyrillic that is not allowed: `file:line` entries. Takes the file's exceptions into account. */
function cyrillicIn(file: string): string[] {
	const rel = relative(ROOT, file);
	let text = readFileSync(file, 'utf8');
	// In the boot-text table only the Russian entry may be Cyrillic.
	if (rel === 'src/app.html') text = text.replace(/\/\* boot-text \*\/[\s\S]*?\/\* \/boot-text \*\//, (table) => table.replace(/^(\s*ru: ).*$/m, (_, key) => key));
	if (rel === 'src/lib/i18n/locale.ts') text = text.replace("'Русский'", '');
	return stripComments(text)
		.split('\n')
		.flatMap((line, i) => (CYRILLIC.test(line) ? [`${rel}:${i + 1}`] : []));
}

const scanned = [...sourceFiles(join(ROOT, 'src')), join(ROOT, 'src/app.html')];

describe('no Cyrillic outside the message catalog', () => {
	test('source files', () => {
		const offenders = scanned.flatMap(cyrillicIn);
		expect(offenders).toEqual([]);
	});
});
