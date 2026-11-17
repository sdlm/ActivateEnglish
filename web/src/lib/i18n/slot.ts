/**
 * A message with a styled part (a bold number, a list of bold words) takes this character as the value of
 * that placeholder; the markup then splits the finished text around it. The phrase stays one message, so a
 * translation may put the part anywhere in it. A private-use character never appears in real texts.
 */
export const SLOT = '\uE000';

/**
 * Text before and after the slot; the whole text and '' when the translation has no slot.
 * A translation that repeats the placeholder still has one slot: the later ones are dropped.
 */
export function aroundSlot(text: string): [before: string, after: string] {
	const i = text.indexOf(SLOT);
	return i < 0 ? [text, ''] : [text.slice(0, i), text.slice(i + SLOT.length).replaceAll(SLOT, '')];
}
