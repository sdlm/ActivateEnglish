import { describe, expect, test } from 'vitest';
import { missingLanguages, projectWord } from './project';
import type { I18nWord } from './types';

// The `house` record of data/README.md, with Spanish in place of the example's second language: it has ru and es only.
const house: I18nWord = {
	id: 'house',
	word: 'house',
	forms: ['houses'],
	pos: 'noun',
	level: 'A1',
	register: 'neutral',
	freqRank: 165,
	translations: {
		ru: [
			{ text: 'дом', share: 85 },
			{ text: 'жильё', share: 15 }
		],
		es: [{ text: 'casa', share: 100 }]
	},
	definition: 'A building where people live, usually one family or a small group.',
	examples: [{ en: 'Our house has three bedrooms.', ru: 'В нашем доме три спальни.', es: 'Nuestra casa tiene tres dormitorios.' }],
	collocations: ['buy a house', 'move house', 'house party'],
	similar: [
		{
			word: 'home',
			note: {
				ru: 'место, где ты живёшь и чувствуешь себя своим; house — просто здание, не обязательно родное.',
				es: 'el lugar donde vives y te sientes a gusto; en español las dos son «casa», pero house es solo el edificio.'
			}
		}
	],
	cloze: [
		{
			en: 'Most {{houses}} in this village have red roofs.',
			ru: 'У большинства домов в этой деревне красные крыши.',
			es: 'La mayoría de las casas de este pueblo tienen techos rojos.',
			options: ['rooms', 'gardens', 'doors'],
			alsoFits: ['homes', 'buildings']
		}
	]
};

/** What `house` lacks, once per record. */
const gaps = (n: number) => ({ hi: n, id: n, pt: n, vi: n, tr: n });

const english = {
	id: 'house',
	word: 'house',
	forms: ['houses'],
	pos: 'noun',
	level: 'A1',
	register: 'neutral',
	freqRank: 165,
	definition: 'A building where people live, usually one family or a small group.',
	collocations: ['buy a house', 'move house', 'house party']
};

describe('projectWord', () => {
	test('picks the language into the neutral flat record', () => {
		expect(projectWord(house, 'es')).toEqual({
			...english,
			translations: [{ text: 'casa', share: 100 }],
			examples: [{ en: 'Our house has three bedrooms.', text: 'Nuestra casa tiene tres dormitorios.' }],
			similar: [{ word: 'home', note: expect.stringContaining('casa') }],
			cloze: [
				{
					en: 'Most {{houses}} in this village have red roofs.',
					text: 'La mayoría de las casas de este pueblo tienen techos rojos.',
					options: ['rooms', 'gardens', 'doors'],
					alsoFits: ['homes', 'buildings']
				}
			]
		});
	});

	test('no language keys leak into examples and cloze', () => {
		const ru = projectWord(house, 'ru');
		expect(Object.keys(ru.examples[0])).toEqual(['en', 'text']);
		expect(Object.keys(ru.cloze[0])).toEqual(['en', 'text', 'options', 'alsoFits']);
		expect(ru.translations).toEqual(house.translations.ru);
	});

	test('a language the record lacks throws with the id', () => {
		expect(() => projectWord(house, 'hi')).toThrow('house: no hi');
	});

	test('a language missing from only one of the four fields throws too', () => {
		const noNote: I18nWord = { ...house, similar: [{ word: 'home', note: { ru: house.similar[0].note.ru } }] };
		expect(() => projectWord(noNote, 'es')).toThrow('house: no es');
		const noTranslation: I18nWord = { ...house, translations: { ru: house.translations.ru } };
		expect(() => projectWord(noTranslation, 'es')).toThrow('house: no es');
		const noExample: I18nWord = { ...house, examples: [{ en: 'Our house has three bedrooms.', ru: 'В нашем доме три спальни.' }] };
		expect(() => projectWord(noExample, 'es')).toThrow('house: no es');
		const noCloze: I18nWord = { ...house, cloze: [{ ...house.cloze[0], es: undefined }] };
		expect(() => projectWord(noCloze, 'es')).toThrow('house: no es');
	});

	test('keys of a language that is not in LOCALES are ignored, never leaked', () => {
		const withDe = {
			...house,
			translations: { ...house.translations, de: [{ text: 'Haus', share: 100 }] },
			examples: [{ ...house.examples[0], de: 'Unser Haus hat drei Schlafzimmer.' }],
			similar: [{ word: 'home', note: { ...house.similar[0].note, de: 'der Ort, an dem du wohnst.' } }],
			cloze: [{ ...house.cloze[0], de: 'Die meisten Häuser in diesem Dorf haben rote Dächer.' }]
		} as unknown as I18nWord;
		const flat = projectWord(withDe, 'es');
		expect(flat).toEqual(projectWord(house, 'es'));
		expect(JSON.stringify(flat)).not.toMatch(/"de"|Haus|Unser|wohnst|Dächer/);
		expect(missingLanguages([withDe])).toEqual(gaps(1));
	});
});

describe('missingLanguages', () => {
	test('counts the records without each language, non-zero only, in LOCALES order', () => {
		expect(missingLanguages([house])).toEqual(gaps(1));
		expect(missingLanguages([house, house, { ...house, translations: { ru: house.translations.ru } }])).toEqual({ ...gaps(3), es: 1 });
		expect(missingLanguages([])).toEqual({});
	});

	test('a language that is missing from just one field counts the record', () => {
		expect(missingLanguages([{ ...house, cloze: [{ ...house.cloze[0], es: undefined }] }])).toEqual({ ...gaps(1), es: 1 });
	});
});
