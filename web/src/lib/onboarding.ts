/** Where the app opens: the wizard on a first run, «Добавить» once it is done. */
export function rootTarget(wizardDone: boolean): '/welcome' | '/add' {
	return wizardDone ? '/add' : '/welcome';
}
