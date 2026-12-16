<script lang="ts">
	import ExternalLink from '@lucide/svelte/icons/external-link';
	import { asset } from '$app/paths';
	import { STORE_URL } from '$lib/about';
	import { m } from '$lib/paraglide/messages';
	import Sheet from '$lib/ui/shell/Sheet.svelte';

	let { onClose }: { onClose: () => void } = $props();
</script>

<!-- «Установить на телефон» on the web: the Google Play page as a QR code in the colours of the theme, and as a link. -->
<Sheet title={m.about_install()} onClose={onClose}>
	<div class="install">
		<img class="qr light" src={asset('/store-qr-light.svg')} alt="" width="200" height="200" />
		<img class="qr dark" src={asset('/store-qr-dark.svg')} alt="" width="200" height="200" />
		<p>{m.install_scan()}</p>
		<a class="store" href={STORE_URL} target="_blank" rel="noopener noreferrer">
			{m.install_open_store()}
			<ExternalLink size={16} />
			<span class="sr-only">{m.link_opens_new_tab()}</span>
		</a>
	</div>
</Sheet>

<style>
	.install {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12px;
		padding: 8px 0 4px;
		text-align: center;
	}
	.qr {
		width: 200px;
		height: 200px;
		border-radius: 8px;
	}
	/* The same switch as app.css: data-theme wins, else the system scheme. */
	.qr.dark {
		display: none;
	}
	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .qr.light {
			display: none;
		}
		:global(:root:not([data-theme='light'])) .qr.dark {
			display: block;
		}
	}
	:global(:root[data-theme='dark']) .qr.light {
		display: none;
	}
	:global(:root[data-theme='dark']) .qr.dark {
		display: block;
	}
	p {
		font-size: 15px;
		color: var(--text-2);
	}
	.store {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		min-height: 44px;
		color: var(--accent);
		font-size: 17px;
	}
</style>
