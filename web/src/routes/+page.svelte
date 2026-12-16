<script lang="ts">
	import { onMount } from 'svelte';
	import { go } from '$lib/nav';
	import { rootTarget } from '$lib/onboarding';
	import { app } from '$lib/state/store.svelte';

	onMount(() => void go(rootTarget(app.settings.wizardDone), { replaceState: true }));
</script>
