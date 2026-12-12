/** A build for testers (`VITE_DEMO=1`): a first run gets demo words and a streak, and the «Настройки» button re-seeds them instead of wiping all data. */
export const DEMO: boolean = import.meta.env.VITE_DEMO === '1';
