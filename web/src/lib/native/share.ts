import { Share } from '@capacitor/share';
import { STORE_URL } from '$lib/about';

/** «Поделиться»: the system share sheet with a line about the app and its Google Play link. Closing the sheet is no error. */
export function shareApp(text: string, dialogTitle: string): void {
	Share.share({ text, url: STORE_URL, dialogTitle }).catch((e) => console.warn('Share', e));
}
