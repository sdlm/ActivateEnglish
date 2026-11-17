<script lang="ts">
	import { m } from '$lib/paraglide/messages';
	import { hideTabBarWhile } from '$lib/state/ui.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';
	import TemplateEditor from '$lib/ui/template/TemplateEditor.svelte';

	hideTabBarWhile();
</script>

<main class="page grouped">
	<NavBar backLabel={m.nav_session()} fallback="/review/forward" />
	<h1 class="screen-title">{m.template_title()}</h1>
	<TemplateEditor />
</main>
