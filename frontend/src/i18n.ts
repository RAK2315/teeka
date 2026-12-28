import en from './i18n/en.json'
import hi from './i18n/hi.json'

export type Key = keyof typeof en
export type T = (key: Key, values?: Record<string, string | number>) => string
type Table = Record<Key, string>

const CODES = ['hi', 'bn', 'ta', 'te', 'mr', 'gu', 'kn', 'ml', 'pa', 'od', 'en'] as const
export type Language = `${(typeof CODES)[number]}-IN`
export type Ui = (typeof CODES)[number]

export const LANGUAGES: { code: Language; name: string }[] = [
  { code: 'hi-IN', name: 'हिन्दी' }, { code: 'bn-IN', name: 'বাংলা' }, { code: 'ta-IN', name: 'தமிழ்' }, { code: 'te-IN', name: 'తెలుగు' }, { code: 'mr-IN', name: 'मराठी' },
  { code: 'gu-IN', name: 'ગુજરાતી' }, { code: 'kn-IN', name: 'ಕನ್ನಡ' }, { code: 'ml-IN', name: 'മലയാളം' }, { code: 'pa-IN', name: 'ਪੰਜਾਬੀ' }, { code: 'od-IN', name: 'ଓଡ଼ିଆ' }, { code: 'en-IN', name: 'English' },
]

// Hindi and English come with the page. The others are fetched when they are chosen.
const files = import.meta.glob<{ default: Table }>(['./i18n/*.json', '!./i18n/en.json', '!./i18n/hi.json'])
const tables: Partial<Record<Ui, Table>> = { en, hi }

export async function load(ui: Ui) {
  tables[ui] ??= (await files[`./i18n/${ui}.json`]()).default
}

export const translator = (ui: Ui): T => (key, values = {}) =>
  (tables[ui]?.[key] ?? en[key] ?? '').replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? ''))
