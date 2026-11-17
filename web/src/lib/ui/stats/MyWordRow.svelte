<script lang="ts">
	import Layers from '@lucide/svelte/icons/layers';
	import TextCursorInput from '@lucide/svelte/icons/text-cursor-input';
	import type { Word } from '$lib/content/types';
	import { m } from '$lib/paraglide/messages';
	import { formatInterval } from '$lib/domain/srs';
	import { intervalText } from '$lib/format';
	import { isSolid, type Mode } from '$lib/domain/stats';
	import type { LearningEntry } from '$lib/domain/types';
	import { go, href } from '$lib/nav';

	let { word, entry }: { word: Word; entry: LearningEntry } = $props();

	// Mode marks are the tab icons for now, until §9.1 of the UI spec picks the icons.
	const modes = [
		{ mode: 'forward' as Mode, icon: Layers, label: m.my_words_mode_forward() },
		{ mode: 'cloze' as Mode, icon: TextCursorInput, label: m.my_words_mode_cloze() }
	];

	/** The card learns where it was opened from the history entry, so Back from another tab still labels «‹» right. */
	function open(e: MouseEvent) {
		if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return; // new tab or window: a plain link
		e.preventDefault();
		void go(`/word/${word.id}`, { state: { from: 'my-words' } });
	}
</script>

<a class="row" href={href(`/word/${word.id}`)} onclick={open}>
	<span class="main">
		<span class="w">{word.word}</span>
		<small>{word.translations[0].text} · {word.level}</small>
	</span>
	{#each modes as md (md.mode)}
		{@const p = entry[md.mode]}
		{@const interval = p ? intervalText(formatInterval(p.intervalMs)) : ''}
		<span class="pill" class:ok={isSolid(entry, md.mode)}>
			<md.icon size={12} strokeWidth={2.2} />
			<span aria-hidden="true">{p ? interval : '—'}</span>
			<span class="sr-only">{p ? m.my_words_pill_interval({ mode: md.label, interval }) : m.my_words_pill_never({ mode: md.label })}</span>
		</span>
	{/each}
</a>

<style>
	.row {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 9px 0;
		border-bottom: 1px solid var(--border);
		color: var(--text);
	}
	.main {
		flex: 1;
		min-width: 0;
	}
	.w {
		font-size: 17px;
		font-weight: 600;
	}
	small {
		display: block;
		font-size: 14px;
		color: var(--text-3);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.pill {
		flex: none;
		display: flex;
		align-items: center;
		gap: 3px;
		min-width: 64px;
		padding: 3px 7px;
		border-radius: 8px;
		background: var(--surface-2);
		color: var(--text-3);
		font-size: 13px;
		white-space: nowrap;
	}
	.pill.ok {
		background: var(--success-soft);
		color: var(--success);
	}
</style>
