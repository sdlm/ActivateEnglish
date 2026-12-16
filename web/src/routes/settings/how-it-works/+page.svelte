<script lang="ts">
	import { hideTabBarWhile } from '$lib/state/ui.svelte';
	import Wizard from '$lib/ui/onboarding/Wizard.svelte';

	hideTabBarWhile();
</script>

<Wizard mode="replay" />
