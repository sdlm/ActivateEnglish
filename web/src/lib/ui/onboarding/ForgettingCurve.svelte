<script lang="ts">
	import { m } from '$lib/paraglide/messages';
</script>

<!-- Static picture: no animation, no numbers on the axes. Dashed — forgetting with no reviews; solid saw — with reviews. -->
<div class="chart">
	<svg viewBox="0 0 230 200" aria-hidden="true">
		<path class="without" d="M10 20 C40 150, 90 175, 220 185" />
		<path class="with" d="M10 20 C20 70,30 80,40 85 L40 20 C55 55,70 62,85 66 L85 20 C105 42,125 48,140 50 L140 20 C165 32,195 36,220 37" />
		<g class="dots"><circle cx="40" cy="20" r="4" /><circle cx="85" cy="20" r="4" /><circle cx="140" cy="20" r="4" /></g>
		<line class="axis" x1="10" y1="192" x2="220" y2="192" />
	</svg>
	<div class="legend">
		<span><i class="k-without"></i>{m.wizard_srs_without()}</span>
		<span><i class="k-with"></i>{m.wizard_srs_with()}</span>
	</div>
</div>

<style>
	.chart {
		width: 100%;
	}
	svg {
		display: block;
		width: 100%;
		max-height: 300px;
	}
	path {
		fill: none;
	}
	.without {
		stroke: var(--danger);
		stroke-width: 3;
		stroke-dasharray: 5 5;
	}
	.with {
		stroke: var(--accent);
		stroke-width: 4;
		stroke-linejoin: round;
	}
	.dots {
		fill: var(--accent);
	}
	.axis {
		stroke: var(--border);
	}
	.legend {
		display: flex;
		flex-wrap: wrap;
		gap: 4px 14px;
		margin-top: 8px;
		font-size: 12px;
		color: var(--text-2);
	}
	i {
		display: inline-block;
		width: 12px;
		height: 3px;
		margin-right: 5px;
		border-radius: 2px;
		vertical-align: middle;
	}
	.k-without {
		background: var(--danger);
	}
	.k-with {
		background: var(--accent);
	}
</style>
