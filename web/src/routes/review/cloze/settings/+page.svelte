<script lang="ts">
	import { m } from '$lib/paraglide/messages';
	import { hideTabBarWhile } from '$lib/state/ui.svelte';
	import ClozeSettingsForm from '$lib/ui/cloze/ClozeSettingsForm.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';

	hideTabBarWhile();
</script>

<main class="page grouped">
	<NavBar backLabel={m.nav_session()} fallback="/review/cloze" />
	<h1 class="screen-title">{m.cloze_settings_title()}</h1>
	<p class="screen-sub">{m.cloze_settings_paused()}</p>
	<ClozeSettingsForm />
</main>
