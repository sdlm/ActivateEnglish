/**
 * The app's page in Google Play: «Оценить», «Поделиться» and «Установить на телефон» all point here.
 * The QR codes in static/store-qr-{light,dark}.svg encode it (made with segno, error level M, border 2);
 * remake them if it changes.
 */
export const STORE_URL = 'https://play.google.com/store/apps/details?id=app.activateenglish';

/** The support address of the privacy policy and the store listing. */
export const SUPPORT_EMAIL = 'support@activate-english.app';

/** «Написать нам»: a new letter to support, its subject carrying the app version. */
export function feedbackHref(version: string): string {
	return `mailto:${SUPPORT_EMAIL}?subject=${encodeURIComponent(`Activate English ${version}`)}`;
}

export type AboutRow = 'feedback' | 'share' | 'rate' | 'install';

/** The app shares and rates itself in Google Play; the web version offers to install it on the phone instead. */
export function aboutRows(native: boolean): AboutRow[] {
	return native ? ['feedback', 'share', 'rate'] : ['feedback', 'install'];
}
