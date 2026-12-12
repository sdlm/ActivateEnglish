<script lang="ts">
	import Coffee from '@lucide/svelte/icons/coffee';
	import Flame from '@lucide/svelte/icons/flame';
	import Languages from '@lucide/svelte/icons/languages';
	import LayoutList from '@lucide/svelte/icons/layout-list';
	import SunMoon from '@lucide/svelte/icons/sun-moon';
	import Target from '@lucide/svelte/icons/target';
	import TextCursorInput from '@lucide/svelte/icons/text-cursor-input';
	import Timer from '@lucide/svelte/icons/timer';
	import { streakInfo } from '$lib/domain/streak';
	import { dayKey } from '$lib/domain/time';
	import { daysCount } from '$lib/format';
	import { locale } from '$lib/i18n/boot';
	import { LOCALE_NAMES } from '$lib/i18n/locale';
	import { href } from '$lib/nav';
	import { m } from '$lib/paraglide/messages';
	import { DEMO } from '$lib/state/demo';
	import type { Theme } from '$lib/state/schema';
	import { app, resetDemo, wipeData } from '$lib/state/store.svelte';
	import Group from '$lib/ui/controls/Group.svelte';
	import ListRow from '$lib/ui/controls/ListRow.svelte';
	import Segmented from '$lib/ui/controls/Segmented.svelte';
	import Stepper from '$lib/ui/controls/Stepper.svelte';
	import LargeTitle from '$lib/ui/shell/LargeTitle.svelte';

	const streak = $derived(streakInfo(app.activity, app.settings.dailyGoal, dayKey(Date.now())).current);

	const themes: { value: Theme; label: string }[] = [
		{ value: 'light', label: m.theme_light() },
		{ value: 'dark', label: m.theme_dark() },
		{ value: 'auto', label: m.theme_auto() }
	];

	function reset() {
		if (DEMO) {
			if (confirm(m.settings_reset_confirm())) resetDemo();
		} else if (confirm(m.settings_wipe_confirm())) void wipeData();
	}
</script>

<main class="page grouped">
	<LargeTitle title={m.settings_title()} />
	<Group>
		<ListRow icon={Flame} tone="warning" label={m.stats_title()} value={daysCount(streak)} href={href('/settings/stats')} />
	</Group>
	<Group label={m.settings_group_sessions()}>
		<ListRow icon={Target} tone="danger" label={m.settings_daily_goal()} note={m.settings_daily_goal_note()}>
			<Stepper bind:value={app.settings.dailyGoal} min={1} max={100} label={m.settings_daily_goal()} />
		</ListRow>
		<ListRow icon={Timer} tone="accent" label={m.queue_title()} value="SRS" href={href('/settings/queue')} />
	</Group>
	<Group label={m.settings_group_modes()}>
		<ListRow icon={LayoutList} tone="success" label={m.template_title()} href={href('/settings/template')} />
		<ListRow
			icon={TextCursorInput}
			tone="accent"
			label="Cloze"
			value={app.settings.cloze.answerMode === 'typing' ? m.settings_cloze_value_typing() : m.cloze_mode_choice()}
			href={href('/settings/cloze')}
		/>
	</Group>
	<Group label={m.settings_group_app()}>
		<ListRow icon={SunMoon} label={m.settings_theme()}>
			<Segmented compact label={m.settings_theme()} options={themes} bind:value={app.settings.theme} />
		</ListRow>
		<ListRow icon={Languages} label={m.settings_language()} value={LOCALE_NAMES[locale]} href={href('/settings/language')} />
		<ListRow icon={Coffee} tone="warning" label={m.settings_support()} href="https://buymeacoffee.com/activateenglish" external />
	</Group>
	<Group label={m.settings_group_data()}>
		<button type="button" class="danger" onclick={reset}>{DEMO ? m.settings_reset() : m.settings_wipe()}</button>
	</Group>
	<p class="version">{m.settings_version({ version: __APP_VERSION__ })}</p>
</main>

<style>
	.danger {
		display: block;
		width: 100%;
		min-height: 48px;
		padding: 12px 16px;
		text-align: left;
		color: var(--danger);
	}
	.danger:active {
		background: var(--surface-2);
	}
	.version {
		margin: 24px 0 8px;
		text-align: center;
		font-size: 13px;
		color: var(--text-3);
	}
</style>
