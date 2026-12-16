/// <reference types="vite-plugin-pwa/client" />

declare global {
	interface ImportMetaEnv {
		/** `1` builds the tester version: demo data on a first run, and the data button re-seeds it (lib/state/demo.ts). */
		readonly VITE_DEMO?: string;
	}

	/** `version` from package.json, set by `define` in vite.config.ts. */
	const __APP_VERSION__: string;

	namespace App {
		interface PageState {
			/** Open filter sheet on «Добавить»: a history entry, so the system «Назад» closes it. */
			sheet?: import('$lib/domain/search').SheetPart;
			/** Word card opened from «Мои слова»: its «‹» and «Учить» follow that list, not «Добавить». */
			from?: 'my-words';
			/** Onboarding wizard screen, 2–6: a history entry per step, so the system «Назад» goes to the previous one. */
			wizardStep?: number;
		}
	}
}

export {};
