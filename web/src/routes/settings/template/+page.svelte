<script lang="ts">
	import { m } from '$lib/paraglide/messages';
	import NavBar from '$lib/ui/shell/NavBar.svelte';
	import TemplateEditor from '$lib/ui/template/TemplateEditor.svelte';
</script>

<main class="page grouped">
	<NavBar backLabel={m.settings_title()} fallback="/settings" />
	<h1 class="screen-title">{m.template_title()}</h1>
	<TemplateEditor />
</main>
