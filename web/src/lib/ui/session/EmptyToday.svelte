<script lang="ts">
	import { intervalText } from '$lib/format';
	import { HOUR } from '$lib/domain/time';
	import { upcoming } from '$lib/domain/queue';
	import { formatInterval } from '$lib/domain/srs';
	import { href } from '$lib/nav';
	import { m } from '$lib/paraglide/messages';
	import LargeTitle from '$lib/ui/shell/LargeTitle.svelte';

	let {
		title,
		dueAts,
		extraTomorrow = 0
	}: {
		title: string;
		/** Due dates of the mode's words. */
		dueAts: number[];
		/** Added to «Завтра в очереди»: new words tomorrow's forward queue takes. */
		extraTomorrow?: number;
	} = $props();

	const next = $derived(upcoming(dueAts, Date.now()));
</script>

<LargeTitle {title} />
<div class="empty">
	<div class="check">✓</div>
	<h2>{m.empty_today_title()}</h2>
	{#if next.laterToday}
		<p>
			{next.laterToday.inMs < HOUR
				? m.empty_next_soon({ count: next.laterToday.count })
				: m.empty_next_in({ count: next.laterToday.count, interval: intervalText(formatInterval(next.laterToday.inMs)) })}
		</p>
	{/if}
	<p>{m.empty_tomorrow({ count: next.tomorrow + extraTomorrow })}</p>
	<a class="link" href={href('/add')}>{m.empty_add_words()}</a>
</div>

<style>
	.empty {
		padding-top: 64px;
		text-align: center;
	}
	.check {
		font-size: 48px;
		color: var(--success);
	}
	h2 {
		margin: 8px 0;
		font-size: 22px;
	}
	p {
		color: var(--text-2);
		font-size: 15px;
	}
	.link {
		display: inline-block;
		margin-top: 20px;
		padding: 10px 16px;
		border-radius: var(--radius);
		background: var(--accent-soft);
		font-size: 15px;
	}
</style>
