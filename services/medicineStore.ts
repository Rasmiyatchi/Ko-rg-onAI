export interface Medicine {
  id: number;
  name: string;
  category: string;
  price: string;
  priceNumber: number;
  image: string;
  description: string;
  usage: string;
  rating: number;
  badge?: string;
  // Lowercase keywords for matching against AI-detected disease name
  diseaseKeywords: string[];
  // Lowercase keywords for matching against AI-detected plant name (optional bonus)
  cropKeywords: string[];
}

export const MEDICINES: Medicine[] = [
  {
    id: 1,
    name: "Fungitsid Topaz",
    category: "Kasalliklarga qarshi",
    price: "45 000 so'm",
    priceNumber: 45000,
    image: "/images/topaz.png",
    description:
      "Uzum va olma daraxtlaridagi oidium va parsha kasalliklariga qarshi samarali tizimli fungitsid.",
    usage: "10 litr suvga 5 ml qo'shib purkaladi.",
    rating: 4.8,
    badge: "Ko'p sotilgan",
    diseaseKeywords: ["oidium", "parsha", "kul kasalligi", "un-shudring", "kukunli"],
    cropKeywords: ["uzum", "olma"],
  },
  {
    id: 2,
    name: "Insektitsid Karate",
    category: "Zararkunandalarga qarshi",
    price: "38 000 so'm",
    priceNumber: 38000,
    image: "/images/karate.png",
    description:
      "Shira, trips va boshqa so'ruvchi zararkunandalarni tezda yo'q qiladi.",
    usage: "Hektariga 0.2 litr me'yorida qo'llaniladi.",
    rating: 4.5,
    diseaseKeywords: ["shira", "trips", "kana", "zararkunanda", "qo'ng'iz", "tunlam", "biti"],
    cropKeywords: [],
  },
  {
    id: 3,
    name: "Gerbitsid Uragan",
    category: "Begona o'tlarga qarshi",
    price: "95 000 so'm",
    priceNumber: 95000,
    image: "/images/uragan.png",
    description:
      "Barcha turdagi begona o'tlarni ildizi bilan qurituvchi kuchli vosita.",
    usage: "O'simliklar o'suv davrida qo'llaniladi.",
    rating: 4.9,
    badge: "Yangi",
    diseaseKeywords: ["begona o't", "yovvoyi o't"],
    cropKeywords: [],
  },
  {
    id: 4,
    name: "Biostimulyator Gummat",
    category: "O'g'itlar",
    price: "25 000 so'm",
    priceNumber: 25000,
    image: "/images/gummat.png",
    description:
      "O'simliklarning o'sishini tezlashtiradi va immunitetini oshiradi.",
    usage: "Har 10 kunda bir marta bargdan oziqlantiriladi.",
    rating: 4.7,
    diseaseKeywords: ["zaiflik", "rivojlanish", "sariq"],
    cropKeywords: [],
  },
  {
    id: 5,
    name: "Mis kuporosi",
    category: "Kasalliklarga qarshi",
    price: "15 000 so'm",
    priceNumber: 15000,
    image: "/images/miskuporosi.png",
    description:
      "Fitoftoroz, mildyu va boshqa zamburug'li kasalliklarning oldini olish uchun klassik mis asosli vosita.",
    usage: "Kuzda va erta bahorda 1% eritma bilan ishlov beriladi.",
    rating: 4.6,
    badge: "Chegirma: 10%",
    diseaseKeywords: [
      "fitoftoroz",
      "fitoftora",
      "mildyu",
      "milyu",
      "zamburugʻ",
      "zamburug'",
      "bakterial",
      "klyasterosporioz",
      "antraknoz",
    ],
    cropKeywords: ["pomidor", "kartoshka", "uzum"],
  },
  {
    id: 6,
    name: "Nitroammofoska",
    category: "O'g'itlar",
    price: "8 000 so'm/kg",
    priceNumber: 8000,
    image: "/images/nitroammofoska.png",
    description:
      "Azot, fosfor va kaliyli kompleks o'g'it. Barcha ekinlar uchun.",
    usage: "Ekishdan oldin tuproqqa solinadi.",
    rating: 4.8,
    diseaseKeywords: [],
    cropKeywords: [],
  },
  {
    id: 7,
    name: "Ridomil Gold MZ",
    category: "Kasalliklarga qarshi",
    price: "85 000 so'm",
    priceNumber: 85000,
    image: "/images/miskuporosi.png",
    description:
      "Kartoshka va pomidordagi fitoftoroz, alternarioz hamda uzumdagi mildyu kasalliklariga qarshi maxsus tizimli fungitsid.",
    usage: "10 litr suvga 25 g qo'shib purkaladi, har 10-14 kunda takrorlanadi.",
    rating: 4.9,
    badge: "Tavsiya etamiz",
    diseaseKeywords: [
      "fitoftoroz",
      "fitoftora",
      "mildyu",
      "milyu",
      "alternarioz",
      "makrosporioz",
    ],
    cropKeywords: ["kartoshka", "pomidor", "uzum"],
  },
];

export const CATEGORIES = [
  "Barchasi",
  "Kasalliklarga qarshi",
  "Zararkunandalarga qarshi",
  "O'g'itlar",
  "Begona o'tlarga qarshi",
];

const normalize = (s: string): string =>
  s
    .toLowerCase()
    .replace(/['ʼʻ`'']/g, "")
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();

export function findMedicinesForDisease(
  diseaseName: string,
  plant: string,
  limit: number = 3,
): Medicine[] {
  const d = normalize(diseaseName);
  const p = normalize(plant);

  if (!d) return [];

  const scored = MEDICINES.map((m) => {
    let score = 0;

    for (const kw of m.diseaseKeywords) {
      const k = normalize(kw);
      if (k && d.includes(k)) score += 10;
    }

    if (score > 0) {
      for (const ck of m.cropKeywords) {
        const k = normalize(ck);
        if (k && p.includes(k)) score += 3;
      }
    }

    return { medicine: m, score };
  });

  return scored
    .filter((s) => s.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((s) => s.medicine);
}
