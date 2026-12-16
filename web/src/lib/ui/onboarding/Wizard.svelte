<script lang="ts">
	import { pushState } from '$app/navigation';
	import { page } from '$app/state';
	import { LEVELS, type Level } from '$lib/content/types';
	import { backToLanguageScreen } from '$lib/i18n/boot';
	import { href } from '$lib/nav';
	import { m } from '$lib/paraglide/messages';
	import { finishWizard, leaveReplay } from '$lib/state/onboarding.svelte';
	import ForgettingCurve from './ForgettingCurve.svelte';

	/** `first`: screens 2–6, the end adds the level's words. `replay` («Как это работает»): screens 2–5, adds nothing. */
	let { mode }: { mode: 'first' | 'replay' } = $props();

	const FIRST = 2;
	const last = $derived(mode === 'first' ? 6 : 5);
	/** The progress bars: all six screens on a first run; the replay shows only its own, 2–5. */
	const bars = $derived(mode === 'first' ? [1, 2, 3, 4, 5, 6] : [2, 3, 4, 5]);
	// While the step entries are unwound on the way out, the screen stays where it was.
	let frozen: number | null = $state(null);
	const step = $derived(frozen ?? Math.min(Math.max(page.state.wizardStep ?? FIRST, FIRST), last));

	let level: Level | null = $state(null);
	let leaving = $state(false);

	// The step entry keeps the wizard's own address: an empty URL would drop the «#/…» and Back would land on «/».
	const next = () => {
		if (leaving) return;
		pushState(href(page.route.id ?? '/welcome'), { wizardStep: step + 1 });
	};

	/**
	 * The steps are history entries of one navigation: left in place under «Добавить»/«Настройки» (which replaces only the top one),
	 * «Назад» would walk through dead entries, each showing the new page under the wizard's address. Step back to the first one.
	 */
	async function unwind() {
		const entries = step - FIRST;
		if (entries <= 0) return;
		frozen = step;
		const popped = new Promise<void>((resolve) => {
			addEventListener('popstate', () => resolve(), { once: true });
			setTimeout(resolve, 500);
		});
		history.go(-entries);
		await popped;
	}

	async function leave(action: () => Promise<void>) {
		if (leaving) return;
		leaving = true;
		try {
			await unwind();
			await action();
		} finally {
			leaving = false;
			frozen = null;
		}
	}

	// «Пропустить» and the replay's «Готово» are the same exit: the first run finishes without a level, the replay goes back.
	const exit = () => leave(mode === 'first' ? () => finishWizard(null) : leaveReplay);
	const start = () => leave(() => finishWizard(level));

	// Swipe: left → next step, right → previous. Plain pointer events; vertical moves and short drags do nothing.
	const SWIPE_MIN = 50;
	let from: { id: number; x: number; y: number } | null = null;
	let swipedAt = 0;

	function onDown(e: PointerEvent) {
		if (!e.isPrimary || e.button !== 0) return;
		from = { id: e.pointerId, x: e.clientX, y: e.clientY };
	}

	function onUp(e: PointerEvent) {
		if (!from || e.pointerId !== from.id) return;
		if (leaving) {
			from = null;
			return;
		}
		const dx = e.clientX - from.x;
		const dy = e.clientY - from.y;
		from = null;
		if (Math.abs(dx) < SWIPE_MIN || Math.abs(dx) < Math.abs(dy) * 1.5) return;
		swipedAt = Date.now();
		if (dx < 0 && step < last) next();
		else if (dx > 0 && step > FIRST) history.back();
		// The language screen comes before the app: the first run goes back to it, the replay has nothing before screen 2.
		else if (dx > 0 && mode === 'first') backToLanguageScreen();
	}

	// A swipe that starts and ends on a button must not also tap it.
	function onClickCapture(e: MouseEvent) {
		if (Date.now() - swipedAt < 100) {
			e.stopPropagation();
			e.preventDefault();
		}
	}

	const copy = $derived.by(() => {
		switch (step) {
			case 2:
				return { title: m.wizard_path_title(), text: '' };
			case 3:
				return { title: m.wizard_add_title(), text: m.wizard_add_text() };
			case 4:
				return { title: m.wizard_srs_title(), text: m.wizard_srs_text() };
			case 5:
				return { title: m.wizard_cloze_title(), text: m.wizard_cloze_text() };
			default:
				return { title: m.wizard_level_title(), text: m.wizard_level_text() };
		}
	});
</script>

<div
	class="wizard"
	role="presentation"
	onpointerdown={onDown}
	onpointerup={onUp}
	onpointercancel={() => (from = null)}
	onclickcapture={onClickCapture}
>
	{#if step < 6}
		<button type="button" class="skip" onclick={exit}>{m.wizard_skip()}</button>
	{/if}

	<div class="visual" class:levels={step === 6}>
		{#if step === 2}
			<div class="card"><b>1 · {m.wizard_path_add()}</b><span class="note">{m.wizard_path_add_note({ word: 'obvious' })}</span></div>
			<div class="card shift1"><b>2 · {m.wizard_path_review()}</b><span class="note">{m.wizard_path_review_note()}</span></div>
			<div class="card shift2 hot"><b>3 · {m.wizard_path_recall()}</b><span class="note">{m.wizard_path_recall_note()}</span></div>
		{:else if step === 3}
			<div class="card row"><span><b>time</b> <small>A1</small></span><span class="check">✓</span></div>
			<div class="card row picked"><span><b>obvious</b> <small>B1</small></span><span class="learn">{m.learn_add()}</span></div>
			<div class="card row dim"><span><b>notion</b> <small>B2</small></span><span class="note">{m.learn_add()}</span></div>
		{:else if step === 4}
			<ForgettingCurve />
		{:else if step === 5}
			<div class="card sentence">It’s <span class="gap">obvious</span> that your English is getting better.</div>
			<div class="card translation">{m.wizard_cloze_translation()}</div>
		{:else}
			<div class="grid">
				{#each LEVELS as l (l)}
					<button type="button" aria-pressed={level === l} onclick={() => (level = level === l ? null : l)}>{l}</button>
				{/each}
			</div>
		{/if}
	</div>

	<div class="body">
		<h1>{copy.title}</h1>
		{#if copy.text}<p>{copy.text}</p>{/if}
	</div>

	<div class="foot">
		{#if step < 6}
			<div class="bars" aria-hidden="true">
				{#each bars as n (n)}<i class:on={n === step}></i>{/each}
			</div>
			<button type="button" class="go" onclick={step === last ? exit : next}>{step === last ? m.wizard_done() : m.wizard_next()}</button>
		{:else}
			<button type="button" class="go wide" onclick={start}>{m.wizard_start()}</button>
		{/if}
	</div>
</div>

<style>
	.wizard {
		position: relative;
		display: flex;
		flex-direction: column;
		box-sizing: border-box;
		max-width: 420px;
		min-height: 100dvh;
		margin: 0 auto;
		padding: 0 22px calc(var(--safe-bottom) + 20px);
		background: var(--bg-grouped);
		color: var(--text);
		/* Horizontal drags reach the swipe handler instead of the browser. */
		touch-action: pan-y;
		user-select: none;
		-webkit-user-select: none;
	}
	.skip {
		position: absolute;
		top: calc(var(--safe-top) + 8px);
		right: 8px;
		padding: 10px 14px;
		font-size: 15px;
		font-weight: 600;
		color: var(--accent);
	}
	.visual {
		display: flex;
		flex-direction: column;
		gap: 10px;
		padding-top: calc(var(--safe-top) + 64px);
	}
	.visual.levels {
		padding-top: calc(var(--safe-top) + 72px);
	}
	.card {
		display: flex;
		flex-direction: column;
		gap: 2px;
		padding: 16px 18px;
		border-radius: 18px;
		background: var(--surface);
		font-size: 17px;
	}
	.card.row {
		flex-direction: row;
		align-items: center;
		justify-content: space-between;
	}
	.note {
		font-size: 14px;
		color: var(--text-2);
	}
	.shift1 {
		margin-left: 16px;
	}
	.shift2 {
		margin-left: 32px;
	}
	.hot {
		background: var(--accent);
		color: #fff;
	}
	.hot .note {
		color: #fff;
		opacity: 0.9;
	}
	small {
		font-size: 13px;
		color: var(--text-2);
	}
	.check {
		font-weight: 700;
		color: var(--accent);
	}
	.picked {
		outline: 2px solid var(--accent);
	}
	.learn {
		padding: 3px 12px;
		border-radius: 10px;
		background: var(--accent);
		color: #fff;
		font-size: 14px;
		font-weight: 700;
	}
	.dim {
		opacity: 0.6;
	}
	.sentence {
		/* Running text, not the card's flex column: the word stays in the line and only it is underlined. */
		display: block;
		padding-top: 18px;
		padding-bottom: 18px;
		font-size: 20px;
		font-weight: 700;
		line-height: 1.35;
	}
	.gap {
		color: var(--accent);
		border-bottom: 3px solid var(--accent);
	}
	.translation {
		font-size: 14px;
		color: var(--text-2);
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 10px;
	}
	.grid button {
		padding: 24px 0;
		border: 2px solid transparent;
		border-radius: 16px;
		background: var(--surface);
		font-size: 22px;
		font-weight: 800;
		text-align: center;
	}
	.grid button[aria-pressed='true'] {
		border-color: var(--accent);
		color: var(--accent);
	}
	.body {
		padding-top: 24px;
	}
	h1 {
		margin: 0 0 10px;
		font-size: 27px;
		font-weight: 800;
		line-height: 1.14;
		letter-spacing: -0.02em;
	}
	p {
		margin: 0;
		font-size: 16px;
		line-height: 1.45;
		color: var(--text-2);
	}
	.foot {
		display: flex;
		align-items: center;
		gap: 12px;
		margin-top: auto;
		padding-top: 24px;
	}
	.bars {
		display: flex;
		flex: 1;
		gap: 4px;
	}
	.bars i {
		flex: 1;
		height: 4px;
		border-radius: 2px;
		background: var(--border);
	}
	.bars i.on {
		background: var(--accent);
	}
	.go {
		padding: 13px 20px;
		border-radius: 16px;
		background: var(--accent);
		color: #fff;
		font-size: 15px;
		font-weight: 700;
	}
	.go.wide {
		flex: 1;
		padding: 15px 20px;
		text-align: center;
	}
</style>
