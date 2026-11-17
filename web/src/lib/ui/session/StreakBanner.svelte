<script lang="ts">
	import { untrack } from 'svelte';
	import { aroundSlot, SLOT } from '$lib/i18n/slot';
	import { m } from '$lib/paraglide/messages';
	import { streakInfo } from '$lib/domain/streak';
	import { dayKey } from '$lib/domain/time';
	import { app } from '$lib/state/store.svelte';
	import { greetingVisible, noteStreakCard } from '$lib/state/streak-greeting.svelte';

	/** Any value that changes when a new card opens. */
	let { card }: { card: unknown } = $props();

	const info = $derived(streakInfo(app.activity, app.settings.dailyGoal, dayKey(Date.now())));
	/** The text around the bold number. */
	const remaining = $derived(aroundSlot(m.streak_goal_remaining({ count: info.remainingToday, number: SLOT })));

	$effect.pre(() => {
		const c = card;
		const reached = info.goalReachedToday;
		untrack(() => noteStreakCard(c, reached));
	});
</script>

{#if !info.goalReachedToday}
	<div class="goal">{remaining[0]}<b>{info.remainingToday}</b>{remaining[1]}</div>
{:else if greetingVisible()}
	<div class="goal done">{m.streak_goal_reached()}</div>
{/if}

<style>
	.goal {
		padding: 6px 12px;
		border-radius: var(--radius);
		background: var(--warning-soft);
		color: var(--warning);
		font-size: 14px;
		text-align: center;
	}
	.goal.done {
		background: var(--success-soft);
		color: var(--success);
	}
</style>
