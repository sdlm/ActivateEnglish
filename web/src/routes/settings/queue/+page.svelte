<script lang="ts">
	import { formatFactor } from '$lib/domain/srs';
	import { DAY, HOUR } from '$lib/domain/time';
	import { m } from '$lib/paraglide/messages';
	import type { ClozeEntry, NewOrder } from '$lib/domain/types';
	import { app } from '$lib/state/store.svelte';
	import Group from '$lib/ui/controls/Group.svelte';
	import ListRow from '$lib/ui/controls/ListRow.svelte';
	import Segmented from '$lib/ui/controls/Segmented.svelte';
	import Stepper from '$lib/ui/controls/Stepper.svelte';
	import QueueDemo from '$lib/ui/settings/QueueDemo.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';

	const q = $derived(app.settings.queue);

	const orders: { value: NewOrder; label: string }[] = [
		{ value: 'first', label: m.queue_order_first() },
		{ value: 'mixed', label: m.queue_order_mixed() },
		{ value: 'last', label: m.queue_order_last() }
	];
	const clozeEntries: { value: ClozeEntry; label: string }[] = [
		{ value: 'afterForward', label: m.queue_entry_after_forward() },
		{ value: 'onAdd', label: m.queue_entry_on_add() }
	];
	const minimums = [
		{ value: HOUR, label: m.queue_min_1h() },
		{ value: 4 * HOUR, label: m.queue_min_4h() },
		{ value: DAY, label: m.queue_min_1d() }
	];
</script>

<main class="page grouped">
	<NavBar backLabel={m.settings_title()} fallback="/settings" />
	<h1 class="screen-title">{m.queue_title()}</h1>
	<Group label={m.queue_group_daily()}>
		<ListRow label={m.queue_new_per_day()}>
			<Stepper bind:value={q.newPerDay} min={0} max={50} label={m.queue_new_per_day()} />
		</ListRow>
		<!-- Three long labels do not fit next to the title on a phone: the control goes under it. -->
		<div class="stacked">
			<span>{m.queue_new_order()}</span>
			<Segmented label={m.queue_new_order()} options={orders} bind:value={q.newOrder} />
		</div>
	</Group>
	<Group label="Cloze">
		<div class="stacked">
			<span>{m.queue_cloze_words()}</span>
			<Segmented label={m.queue_cloze_words()} options={clozeEntries} bind:value={q.clozeEntry} />
		</div>
	</Group>
	<p class="note">{m.queue_cloze_note()}</p>
	<Group label={m.queue_group_intervals()}>
		<ListRow label={m.queue_on_success()} note={m.queue_factor_note()}>
			<Stepper bind:value={q.successFactor} min={1.1} max={5} step={0.1} decimals={1} format={formatFactor} label={m.queue_on_success()} />
		</ListRow>
		<ListRow label={m.queue_on_fail()} note={m.queue_factor_note()}>
			<Stepper bind:value={q.failFactor} min={0.1} max={1} step={0.1} decimals={1} format={formatFactor} label={m.queue_on_fail()} />
		</ListRow>
		<ListRow label={m.queue_min_interval()} note={m.queue_min_interval_note()}>
			<Segmented compact label={m.queue_min_interval()} options={minimums} bind:value={q.minIntervalMs} />
		</ListRow>
	</Group>
	<Group label={m.queue_group_demo()}>
		<QueueDemo settings={q} />
	</Group>
	<p class="note">{m.queue_demo_note()}</p>
</main>

<style>
	.stacked {
		padding: 12px 16px 0;
	}
	.stacked :global(.seg) {
		margin: 8px 0 10px;
	}
	.note {
		margin: 6px 16px 0;
		font-size: 13px;
		color: var(--text-3);
	}
</style>
