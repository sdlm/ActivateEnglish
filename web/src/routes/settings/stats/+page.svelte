<script lang="ts">
	import { calendar, streakRange } from '$lib/domain/calendar';
	import { activityTotals, wordCounts } from '$lib/domain/stats';
	import { streakInfo } from '$lib/domain/streak';
	import { dayKey } from '$lib/domain/time';
	import { formatMinutes, formatTotalTime } from '$lib/format';
	import { m } from '$lib/paraglide/messages';
	import { app } from '$lib/state/store.svelte';
	import NavBar from '$lib/ui/shell/NavBar.svelte';
	import ActivityCalendar from '$lib/ui/stats/ActivityCalendar.svelte';
	import WordsBars from '$lib/ui/stats/WordsBars.svelte';

	// Re-read with every activity change (the time tracker writes every 15 s), so midnight moves the calendar.
	const today = $derived.by(() => (app.activity, dayKey(Date.now())));
	const streak = $derived(streakInfo(app.activity, app.settings.dailyGoal, today));
	const totals = $derived(activityTotals(app.activity));
	const counts = $derived(wordCounts(Object.values(app.learning)));
	const cal = $derived(calendar(app.activity, today, streakRange(streak, today)));
</script>

<main class="page">
	<NavBar backLabel={m.settings_title()} fallback="/settings" />
	<h1 class="screen-title">{m.stats_title()}</h1>

	<section class="card">
		<div class="streak">
			<span class="n">🔥 {streak.current}</span>
			<span class="t">{m.streak_days_in_a_row({ count: streak.current })}<br />{m.stats_streak_record({ record: streak.record })}</span>
		</div>
		<ActivityCalendar {cal} goal={app.settings.dailyGoal} />
	</section>

	<div class="kpis">
		<div class="kpi"><b>{totals.days}</b><span>{m.stats_days_of_practice({ count: totals.days })}</span></div>
		<div class="kpi"><b>{formatTotalTime(totals.seconds)}</b><span>{m.stats_in_app()}</span></div>
		<div class="kpi"><b>{formatMinutes(totals.avgSeconds)}</b><span>{m.stats_avg_per_day()}</span></div>
	</div>

	<section class="card">
		<h2>{m.stats_words_heading()}</h2>
		<WordsBars {counts} />
	</section>
</main>

<style>
	.card {
		margin-top: 12px;
		padding: 14px 16px;
		border-radius: 16px;
		background: var(--surface-2);
	}
	.streak {
		display: flex;
		align-items: center;
		gap: 14px;
	}
	.streak .n {
		font-size: 40px;
		font-weight: 800;
		line-height: 1;
	}
	.streak .t {
		font-size: 14px;
		color: var(--text-2);
	}
	.kpis {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 8px;
		margin-top: 8px;
	}
	.kpi {
		padding: 12px 6px;
		border-radius: 14px;
		background: var(--surface-2);
		text-align: center;
	}
	.kpi b {
		display: block;
		font-size: 20px;
	}
	.kpi span {
		font-size: 12px;
		color: var(--text-3);
	}
	h2 {
		margin-bottom: 4px;
		font-size: 13px;
		font-weight: 400;
		color: var(--text-3);
		text-transform: uppercase;
		letter-spacing: 0.4px;
	}
</style>
