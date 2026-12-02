import { Capacitor } from '@capacitor/core';

/** Inside the Android/iOS app: the dictionaries ship in the package, there is no service worker, storage has a durable copy. */
export const isNative: boolean = Capacitor.isNativePlatform();
