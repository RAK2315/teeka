import bn from './i18n/bn.json'
import en from './i18n/en.json'
import hi from './i18n/hi.json'
import ta from './i18n/ta.json'

export type Language = 'hi-IN' | 'ta-IN' | 'bn-IN'
export type Ui = 'hi' | 'ta' | 'bn' | 'en'
export type Key = keyof typeof en
export type T = (key: Key, values?: Record<string, string | number>) => string

const tables: Record<Ui, Record<Key, string>> = { en, hi, ta, bn }

export const LANGUAGES: { code: Language; name: string }[] = [
  { code: 'hi-IN', name: 'हिन्दी' },
  { code: 'ta-IN', name: 'தமிழ்' },
  { code: 'bn-IN', name: 'বাংলা' },
]

export const translator = (ui: Ui): T => (key, values = {}) =>
  tables[ui][key].replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? ''))
