<script lang="ts">
	import Check from '@lucide/svelte/icons/check';
	import { locale } from '$lib/i18n/boot';
	import { LOCALES, LOCALE_NAMES, type Locale } from '$lib/i18n/locale';
	import { chooseLanguage } from '$lib/i18n/switch.svelte';
	import { m } from '$lib/paraglide/messages';
	import Group from '$lib/ui/controls/Group.svelte';
	import ListRow from '$lib/ui/controls/ListRow.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';

	// The current language does nothing on a tap; another one reloads the page in that language.
	function pick(code: Locale) {
		if (code !== locale) void chooseLanguage(code);
	}
</script>

<main class="page grouped">
	<NavBar backLabel={m.nav_back()} fallback="/settings" />
	<h1 class="screen-title">{m.language_title()}</h1>
	<Group>
		{#each LOCALES as code (code)}
			<ListRow label={LOCALE_NAMES[code]} onclick={() => pick(code)}>
				{#if code === locale}<span class="check"><Check size={20} /></span>{/if}
			</ListRow>
		{/each}
	</Group>
</main>

<style>
	.check {
		display: flex;
		color: var(--accent);
	}
</style>
