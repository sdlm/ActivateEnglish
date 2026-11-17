import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, test } from 'vitest';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const CYRILLIC = /[А-Яа-яЁё]/;

/** Files whose Russian texts have not moved to the catalog yet; tasks 5–8 remove theirs. */
export const PENDING: string[] = [
	'src/lib/content/labels.ts',
	'src/lib/domain/forward-session.ts',
	'src/lib/domain/srs.ts',
	'src/lib/format.ts',
	'src/lib/state/template.ts',
	'src/lib/ui/add/FilterChips.svelte',
	'src/lib/ui/add/FilterSheet.svelte',
	'src/lib/ui/add/SearchBar.svelte',
	'src/lib/ui/add/WordRow.svelte',
	'src/lib/ui/card/LearnButton.svelte',
	'src/lib/ui/cloze/ChoiceGrid.svelte',
	'src/lib/ui/cloze/ClozeScreen.svelte',
	'src/lib/ui/cloze/ClozeSettingsForm.svelte',
	'src/lib/ui/controls/ListRow.svelte',
	'src/lib/ui/controls/SearchField.svelte',
	'src/lib/ui/controls/Stepper.svelte',
	'src/lib/ui/forward/ForwardCard.svelte',
	'src/lib/ui/forward/ForwardScreen.svelte',
	'src/lib/ui/forward/IntroCard.svelte',
	'src/lib/ui/session/EmptyToday.svelte',
	'src/lib/ui/session/SessionBar.svelte',
	'src/lib/ui/session/SessionSummary.svelte',
	'src/lib/ui/session/StreakBanner.svelte',
	'src/lib/ui/settings/QueueDemo.svelte',
	'src/lib/ui/shell/Sheet.svelte',
	'src/lib/ui/shell/TabBar.svelte',
	'src/lib/ui/stats/ActivityCalendar.svelte',
	'src/lib/ui/stats/MyWordRow.svelte',
	'src/lib/ui/stats/WordsBars.svelte',
	'src/lib/ui/stats/calendar-text.ts',
	'src/lib/ui/template/TemplateEditor.svelte',
	'src/routes/add/+page.svelte',
	'src/routes/review/cloze/+page.svelte',
	'src/routes/review/cloze/settings/+page.svelte',
	'src/routes/review/cloze/word/[id]/+page.svelte',
	'src/routes/review/forward/+page.svelte',
	'src/routes/review/forward/template/+page.svelte',
	'src/routes/settings/+page.svelte',
	'src/routes/settings/cloze/+page.svelte',
	'src/routes/settings/queue/+page.svelte',
	'src/routes/settings/stats/+page.svelte',
	'src/routes/settings/stats/words/+page.svelte',
	'src/routes/settings/template/+page.svelte',
	'src/routes/word/[id]/+page.svelte',
	'src/routes/word/[id]/template/+page.svelte'
];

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
	// Until Task 9 the boot-text table is Russian for every language.
	if (rel === 'src/app.html') text = text.replace(/\/\* boot-text \*\/[\s\S]*?\/\* \/boot-text \*\//, blank);
	if (rel === 'src/lib/i18n/locale.ts') text = text.replace("'Русский'", '');
	return stripComments(text)
		.split('\n')
		.flatMap((line, i) => (CYRILLIC.test(line) ? [`${rel}:${i + 1}`] : []));
}

const scanned = [...sourceFiles(join(ROOT, 'src')), join(ROOT, 'src/app.html')];

describe('no Cyrillic outside the message catalog', () => {
	test('source files', () => {
		const offenders = scanned.filter((f) => !PENDING.includes(relative(ROOT, f))).flatMap(cyrillicIn);
		expect(offenders).toEqual([]);
	});

	test('every PENDING file exists and still has Cyrillic', () => {
		for (const rel of PENDING) {
			expect(existsSync(join(ROOT, rel)), `${rel} does not exist`).toBe(true);
			expect(cyrillicIn(join(ROOT, rel)), `${rel} has no Cyrillic: remove it from PENDING`).not.toEqual([]);
		}
	});
});
