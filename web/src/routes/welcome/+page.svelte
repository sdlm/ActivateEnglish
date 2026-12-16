<script lang="ts">
	import { onMount } from 'svelte';
	import { go } from '$lib/nav';
	import { rootTarget } from '$lib/onboarding';
	import { app } from '$lib/state/store.svelte';
	import { hideTabBarWhile } from '$lib/state/ui.svelte';
	import Wizard from '$lib/ui/onboarding/Wizard.svelte';

	hideTabBarWhile();

	// «Назад» from «Добавить» after the wizard lands on its old history entry: nothing to show there any more.
	onMount(() => {
		const target = rootTarget(app.settings.wizardDone);
		if (target !== '/welcome') void go(target, { replaceState: true });
	});
</script>

<Wizard mode="first" />
