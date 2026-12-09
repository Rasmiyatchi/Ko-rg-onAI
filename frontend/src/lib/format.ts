import type { Lang } from './i18n';

export function money(n: number | null | undefined, lang: Lang): string {
  const v = Math.round(n || 0).toLocaleString('ru-RU').replace(/ /g, ' ');
  return lang === 'ru' ? `${v} сум` : lang === 'uz-Cyrl' ? `${v} сўм` : `${v} so'm`;
}

export function dateTime(iso: string | null | undefined, lang: Lang): string {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleString(lang === 'ru' ? 'ru-RU' : 'uz-UZ', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  });
}

export function pct(x: number | null | undefined): string {
  return x == null ? '—' : `${Math.round(x * 100)}%`;
}

export function todayIso(offsetDays = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}
