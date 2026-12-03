import { paraglideVitePlugin } from '@inlang/paraglide-js';
import { sveltekit } from '@sveltejs/kit/vite';
import { SvelteKitPWA } from '@vite-pwa/sveltekit';
import { existsSync, readFileSync } from 'node:fs';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';
import { buildDictionaries } from './src/lib/content/dictionary-build';
import { LOCALES } from './src/lib/i18n/locale';

/** Path prefix of the site: `/ActivateEnglish` on GitHub Pages, empty at the root. Mirrors svelte.config.js. */
const base = process.env.BASE_PATH ?? '';

/** Shown at the bottom of «Настройки»: bump `version` in package.json with every release. */
const { version } = JSON.parse(readFileSync(new URL('package.json', import.meta.url), 'utf8'));

const DICTIONARY = '\0dictionary-source';

/**
 * `--mode data` swaps the 30 mock words for the assembled ../data/words.i18n.json: the module `./source`
 * that lib/content/index.ts imports is replaced by a virtual one.
 * `vite dev` imports the file as is and projects it on the client; `vite build` ships one brotli file per language
 * (`words.<lang>.<hash>.br`) that the client fetches and decodes.
 */
function dictionarySource(mode: string, command: 'build' | 'serve'): Plugin {
	const file = new URL('../data/words.i18n.json', import.meta.url).pathname;
	// Per build: the server and the client bundle each must swap, so one cannot cover for the other.
	const swapped = new Set<string>();
	return {
		name: 'dictionary-source',
		enforce: 'pre',
		resolveId(id, importer) {
			if (mode !== 'data' || id !== './source' || !importer?.endsWith('/lib/content/index.ts')) return;
			swapped.add(this.environment.name);
			return DICTIONARY;
		},
		transform(code, id) {
			// The swap above is keyed on this import; if index.ts stops making it, fail instead of serving the mock.
			if (mode === 'data' && command === 'serve' && id.endsWith('/lib/content/index.ts') && !/['"]\.\/source['"]/.test(code))
				this.error('--mode data: lib/content/index.ts no longer imports ./source, the dictionary would be the mock');
		},
		buildEnd(error) {
			// A data build whose bundle never swapped ./source would ship the 30 mock words without a word of warning.
			if (!error && mode === 'data' && command === 'build' && !swapped.has(this.environment.name))
				this.error(`--mode data: ./source was not replaced by the dictionary in the ${this.environment.name} build, it would ship the mock words`);
		},
		load(id, options) {
			if (id !== DICTIONARY) return;
			// The hash router has no SSR: the server bundle never shows a word.
			if (options?.ssr) return 'export const loadDictionary = async () => [];\nexport const dictionaryUrl = () => null;';
			if (!existsSync(file)) this.error('data/words.i18n.json not found: run assemble in content/');
			if (command === 'serve') {
				return [
					`import raw from ${JSON.stringify(file)};`,
					`import { projectWord } from '$lib/content/project';`,
					'export const loadDictionary = async (locale) => raw.map((w) => projectWord(w, locale));',
					'export const dictionaryUrl = () => null;'
				].join('\n');
			}
			const built = buildDictionaries(JSON.parse(readFileSync(file, 'utf8')));
			const urls = LOCALES.map((locale) => {
				const ref = this.emitFile({ type: 'asset', name: `words.${locale}.br`, source: built[locale] });
				return `${locale}: import.meta.ROLLUP_FILE_URL_${ref}`;
			});
			return [
				`import { loadWords } from '$lib/content/load';`,
				`const urls = { ${urls.join(', ')} };`,
				'export const dictionaryUrl = (locale) => urls[locale];',
				'export const loadDictionary = (locale) => loadWords(urls[locale]);'
			].join('\n');
		}
	};
}

export default defineConfig(({ mode, command }) => ({
	define: { __APP_VERSION__: JSON.stringify(version) },
	plugins: [
		dictionarySource(mode, command),
		paraglideVitePlugin({
			project: './project.inlang',
			outdir: './src/lib/paraglide',
			emitTsDeclarations: true,
			// The locale is chosen once at boot (lib/i18n/boot.ts) and kept in a global; the hash router has no URL locale.
			strategy: ['globalVariable', 'baseLocale']
		}),
		sveltekit(),
		SvelteKitPWA({
			registerType: 'autoUpdate',
			// Without it the precache lists `/`, which is outside the site under a path prefix, and the worker never installs.
			kit: { base: `${base}/` },
			// Registered manually in +layout.svelte: with the hash router there is no SSR to inject it.
			injectRegister: false,
			manifest: {
				name: 'Activate English',
				short_name: 'Activate English',
				lang: 'ru',
				start_url: './',
				scope: './',
				display: 'standalone',
				background_color: '#ffffff',
				theme_color: '#ffffff',
				icons: [
					{ src: 'icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
					{ src: 'icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
					{ src: 'icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
				]
			},
			workbox: {
				// No `br`: each language's words.<lang>.<hash>.br (~1.7–1.8 MB) goes to the app's own Cache API
				// bucket (lib/content/dictionary-cache.ts), so the precache holds one language, not all of them.
				globPatterns: ['**/*.{js,css,html,svg,json,webmanifest}'],
				// The privacy policy is a page for the stores, not part of the app: it is not kept offline.
				globIgnores: ['**/privacy.html'],
				// injectRegister: false keeps the plugin from setting these; without them «autoUpdate»
				// waits until every tab and the installed app are closed.
				skipWaiting: true,
				clientsClaim: true
			},
			devOptions: { enabled: false }
		})
	],
	server: { fs: { allow: ['../data'] } },
	test: { include: ['src/**/*.test.ts'] }
}));
