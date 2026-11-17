<script lang="ts">
	import { m } from '$lib/paraglide/messages';
	import Group from '$lib/ui/controls/Group.svelte';
	import Segmented from '$lib/ui/controls/Segmented.svelte';
	import Toggle from '$lib/ui/controls/Toggle.svelte';
	import { app } from '$lib/state/store.svelte';

	const modes = [
		{ value: 'typing' as const, label: m.cloze_mode_typing() },
		{ value: 'choice' as const, label: m.cloze_mode_choice() }
	];
</script>

<Group label={m.cloze_group_answer()}>
	<Segmented label={m.cloze_group_answer()} options={modes} bind:value={app.settings.cloze.answerMode} />
</Group>
<Group label={m.cloze_group_always()}>
	<Toggle label={m.cloze_show_translation()} note={m.cloze_show_translation_note()} bind:checked={app.settings.cloze.showTranslation} />
	<Toggle
		label={m.cloze_show_meta()}
		note={m.cloze_show_meta_note()}
		bind:checked={app.settings.cloze.showMeta}
	/>
</Group>
<Group label={m.cloze_group_transition()}>
	<Toggle
		label={m.cloze_auto_advance()}
		note={m.cloze_auto_advance_note()}
		bind:checked={app.settings.cloze.autoAdvance}
	/>
</Group>
