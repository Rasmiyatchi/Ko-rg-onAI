// gettext-style i18n: the key IS the Uzbek Latin text. scripts/i18n.mjs extracts every t() call
// into i18n/uz-Latn.json and generates i18n/uz-Cyrl.json; i18n/ru.json is translated by hand.
import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import ru from '../i18n/ru.json';
import cyrl from '../i18n/uz-Cyrl.json';
import { latinToCyrillic } from './translit';

export type Lang = 'uz-Latn' | 'uz-Cyrl' | 'ru';
export const LANGS: { id: Lang; label: string }[] = [
  { id: 'uz-Latn', label: "O'zb" },
  { id: 'uz-Cyrl', label: 'Ўзб' },
  { id: 'ru', label: 'Рус' },
];

type Params = Record<string, string | number | null | undefined>;
const RU = ru as Record<string, string>;
const CYRL = cyrl as Record<string, string>;

function interpolate(s: string, params?: Params) {
  if (!params) return s;
  return s.replace(/\{(\w+)\}/g, (_, k) => (params[k] ?? '').toString());
}

export function translate(lang: Lang, key: string, params?: Params): string {
  let s = key;
  if (lang === 'ru') s = RU[key] || key;
  else if (lang === 'uz-Cyrl') s = CYRL[key] || latinToCyrillic(key);
  return interpolate(s, params);
}

const LANG_KEY = 'korgon_lang';
function initialLang(): Lang {
  try {
    const v = localStorage.getItem(LANG_KEY);
    if (v === 'uz-Latn' || v === 'uz-Cyrl' || v === 'ru') return v;
  } catch {
    /* storage unavailable */
  }
  return 'uz-Latn';
}

interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: string, params?: Params) => string;
  /** Localized field of an API object: pick(disease, 'name') -> name_ru / name_uz (Cyrillic transliterated). */
  pick: (obj: any, field: string) => string;
  /** Uzbek text from the API shown in the current script. */
  tx: (uzText: string | null | undefined) => string;
}

const I18nContext = createContext<Ctx | null>(null);

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Lang>(initialLang);
  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try {
      localStorage.setItem(LANG_KEY, l);
    } catch {
      /* ignore */
    }
    document.documentElement.lang = l === 'ru' ? 'ru' : 'uz';
  }, []);
  const value = useMemo<Ctx>(() => {
    const tx = (s: string | null | undefined) => (s ? (lang === 'uz-Cyrl' ? latinToCyrillic(s) : s) : '');
    return {
      lang,
      setLang,
      t: (key, params) => translate(lang, key, params),
      tx,
      pick: (obj, field) => {
        if (!obj) return '';
        if (lang === 'ru' && obj[`${field}_ru`]) return obj[`${field}_ru`];
        return tx(obj[`${field}_uz`] ?? obj[field] ?? '');
      },
    };
  }, [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

/** Marks a string for extraction (scripts/i18n.mjs) where t() is called later with a variable. */
export const tk = (s: string) => s;

export function useI18n(): Ctx {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('I18nProvider missing');
  return ctx;
}
