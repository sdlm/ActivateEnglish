<script lang="ts">
	import { untrack } from 'svelte';
	import { go } from '$lib/nav';
	import { rootTarget } from '$lib/onboarding';
	import { finishing } from '$lib/state/onboarding.svelte';
	import { app } from '$lib/state/store.svelte';
	import { hideTabBarWhile } from '$lib/state/ui.svelte';
	import Wizard from '$lib/ui/onboarding/Wizard.svelte';

	hideTabBarWhile();

	// The wizard is done but this page is on screen (Back from «Добавить» landed on its old entry, or a late history pop
	// cancelled the finish's navigation): nothing to show here any more. Not while the finish itself is navigating.
	$effect(() => {
		if (finishing.value) return;
		const target = rootTarget(app.settings.wizardDone);
		if (target !== '/welcome') untrack(() => void go(target, { replaceState: true }));
	});
</script>

<Wizard mode="first" />
