import { describe, expect, it } from 'vitest';
import { latinToCyrillic } from './translit';

describe('latinToCyrillic', () => {
  it.each([
    ["Ko'rg'on AI", 'Кўрғон AI'],
    ["Bug'doy", 'Буғдой'],
    ['Shaftoli', 'Шафтоли'],
    ['choy', 'чой'],
    ["Yo'q", 'Йўқ'],
    ['yangi', 'янги'],
    ['eng yaxshi', 'энг яхши'],
    ["ma'lumot", 'маълумот'],
    ['Fitoftoroz', 'Фитофтороз'],
    ['{n} ta tashxis', '{n} та ташхис'],
    ['yer', 'ер'],
    ['Yuqori', 'Юқори'],
    ["O'simliklar ensiklopediyasi", 'Ўсимликлар энциклопедияси'],
    ['Fungitsid', 'Фунгицид'],
    ['Litsenziya muddati', 'Лицензия муддати'],
    ['ketsa', 'кетса'],
  ])('%s -> %s', (src, expected) => {
    expect(latinToCyrillic(src)).toBe(expected);
  });
});
