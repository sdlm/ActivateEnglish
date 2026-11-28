<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';
	import { locale } from '$lib/i18n/boot';
	import { LOCALES, LOCALE_NAMES, type Locale } from '$lib/i18n/locale';
	import { cancelLanguageSwitch, chooseLanguage, languageSwitch } from '$lib/i18n/switch.svelte';
	import { m } from '$lib/paraglide/messages';
	import Group from '$lib/ui/controls/Group.svelte';
	import ListRow from '$lib/ui/controls/ListRow.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';

	// Another language downloads its dictionary, then reloads the page in it; a tap on another row starts over,
	// a tap on the current one cancels. Until the reload everything here stays in the page's language.
	function pick(code: Locale) {
		void chooseLanguage(code);
	}
</script>

<main class="page grouped">
	<NavBar backLabel={m.nav_back()} fallback="/settings" />
	<h1 class="screen-title">{m.language_title()}</h1>
	<Group>
		{#each LOCALES as code (code)}
			<ListRow label={LOCALE_NAMES[code]} onclick={() => pick(code)}>
				{#if languageSwitch.status === 'loading' && languageSwitch.target === code}
					<span class="spinner"><LoaderCircle size={20} /></span>
				{:else if code === locale}
					<span class="check"><Check size={20} /></span>
				{/if}
			</ListRow>
		{/each}
	</Group>
	{#if languageSwitch.status === 'loading'}
		<div class="status">
			<p>{m.language_loading()}</p>
			<button type="button" class="cancel" onclick={cancelLanguageSwitch}>{m.language_cancel()}</button>
		</div>
	{:else if languageSwitch.status === 'offline'}
		<div class="status">
			<p class="offline">{m.language_offline()}</p>
		</div>
	{/if}
</main>

<style>
	.check,
	.spinner {
		display: flex;
		color: var(--accent);
	}
	.spinner {
		animation: spin 1s linear infinite;
	}
	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.spinner {
			animation: none;
		}
	}
	.status {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		margin: 8px 16px 0;
		font-size: 13px;
		color: var(--text-3);
	}
	.offline {
		color: var(--danger);
	}
	.cancel {
		flex: none;
		min-height: 44px;
		padding: 0 4px;
		font-size: 15px;
		color: var(--accent);
		touch-action: manipulation;
	}
</style>
