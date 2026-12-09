// Uzbek Latin -> Uzbek Cyrillic transliteration (official 1995 alphabet correspondence).
// Used to generate i18n/uz-Cyrl.json and to show API content (name_uz, symptoms_uz ...) in Cyrillic.

const MAP: Record<string, string> = {
  a: 'а', b: 'б', d: 'д', e: 'е', f: 'ф', g: 'г', h: 'ҳ', i: 'и', j: 'ж', k: 'к', l: 'л', m: 'м',
  n: 'н', o: 'о', p: 'п', q: 'қ', r: 'р', s: 'с', t: 'т', u: 'у', v: 'в', x: 'х', y: 'й', z: 'з',
  c: 'с', w: 'в',
};
const APOS = "'ʻʼ‘’`";
const KEEP = /^(AI|MOCK|DEMO|CSV|PDF|JPG|JPEG|PNG|ID|Gemini|Telegram|Click|Payme|ONNX|OTP|COD|URL|API|JSON)$/;
const isLetter = (ch: string) => /\p{L}/u.test(ch);

// Russian loanwords: Latin spelling loses "ц" (and "е"/"э" nuances), so letter-by-letter conversion is wrong.
// Stem -> Cyrillic stem; the rest of the word is converted normally. Extend when you find new cases.
const LOANS: [string, string][] = [
  ['ensiklopedi', 'энциклопеди'],
  ['fungitsid', 'фунгицид'],
  ['insektitsid', 'инсектицид'],
  ['gerbitsid', 'гербицид'],
  ['pestitsid', 'пестицид'],
  ['litsenzi', 'лицензи'],
  ['funksiya', 'функция'],
  ['konsentrik', 'концентрик'],
  ['dezinfeksiya', 'дезинфекция'],
  ['transliteratsiya', 'транслитерация'],
  ['kalibrovka', 'калибровка'],
];

function convertWord(w: string): string {
  if (KEEP.test(w)) return w;
  const lw = w.toLowerCase();
  for (const [lat, cyr] of LOANS) {
    if (lw.startsWith(lat)) {
      const head = w[0] !== w[0].toLowerCase() ? cyr[0].toUpperCase() + cyr.slice(1) : cyr;
      return head + convertWord(w.slice(lat.length));
    }
  }
  let out = '';
  for (let i = 0; i < w.length; i++) {
    const c = w[i];
    const lower = c.toLowerCase();
    const next = w[i + 1] ?? '';
    const nextL = next.toLowerCase();
    const upper = c !== lower;
    const up = (x: string) => (upper ? x.toUpperCase() : x);
    const prev = w[i - 1] ?? '';

    if ((lower === 'o' || lower === 'g') && next && APOS.includes(next)) {
      out += up(lower === 'o' ? 'ў' : 'ғ');
      i++;
      continue;
    }
    if (lower === 's' && nextL === 'h') { out += up('ш'); i++; continue; }
    if (lower === 'c' && nextL === 'h') { out += up('ч'); i++; continue; }
    if (lower === 'y' && nextL && 'oaue'.includes(nextL)) {
      const afterNext = w[i + 2] ?? '';
      if (!(nextL === 'o' && afterNext && APOS.includes(afterNext))) {
        out += up(({ o: 'ё', a: 'я', u: 'ю', e: 'е' } as Record<string, string>)[nextL]);
        i++;
        continue;
      }
    }
    if (lower === 'e' && (i === 0 || !isLetter(prev))) { out += up('э'); continue; }
    if (APOS.includes(c)) {
      out += isLetter(prev) && isLetter(next) ? 'ъ' : c;
      continue;
    }
    out += MAP[lower] ? up(MAP[lower]) : c;
  }
  return out;
}

export function latinToCyrillic(input: string | null | undefined): string {
  if (!input) return '';
  // keep {placeholders}, URLs and e-mails untouched
  return input
    .split(/(\{[^}]*\}|https?:\/\/\S+|\S+@\S+)/g)
    .map((part, i) => (i % 2 ? part : part.replace(/[\p{L}'ʻʼ‘’`]+/gu, convertWord)))
    .join('');
}
