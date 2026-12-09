import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, Search, Sprout } from 'lucide-react';
import { Badge, Card, Empty, Input, Page, PageHeader, Spinner } from '../components/ui';
import { api } from '../lib/api';
import { useI18n } from '../lib/i18n';
import type { Crop, Disease } from '../types';

const CATEGORIES = ['vegetable', 'melon', 'fruit', 'berry', 'nut', 'grain', 'legume', 'technical', 'forage', 'herb'];
const catLabel = (t: (s: string) => string, c: string | null) =>
  ({
    vegetable: t('Sabzavot'), melon: t('Poliz'), fruit: t('Meva'), berry: t('Rezavor'), nut: t("Yong'oqmevali"),
    grain: t('Don'), legume: t('Dukkakli'), technical: t('Texnik'), forage: t('Yem-xashak'), herb: t("Ko'katlar"),
  } as Record<string, string>)[c || ''] || '';

const EncyclopediaPage: React.FC = () => {
  const { t, pick } = useI18n();
  const [crops, setCrops] = useState<Crop[] | null>(null);
  const [q, setQ] = useState('');
  const [cat, setCat] = useState('');
  const [hits, setHits] = useState<{ crops: Crop[]; diseases: Disease[] } | null>(null);

  useEffect(() => {
    api<Crop[]>('/api/crops').then(setCrops).catch(() => setCrops([]));
  }, []);
  useEffect(() => {
    if (!q.trim()) return setHits(null);
    const id = setTimeout(() => api<{ crops: Crop[]; diseases: Disease[] }>(`/api/search?q=${encodeURIComponent(q.trim())}`).then(setHits), 250);
    return () => clearTimeout(id);
  }, [q]);

  const list = useMemo(() => (crops || []).filter((c) => !cat || c.category === cat), [crops, cat]);
  const present = useMemo(() => CATEGORIES.filter((k) => (crops || []).some((c) => c.category === k)), [crops]);

  return (
    <Page wide>
      <PageHeader eyebrow={t('Agro bilimlar bazasi')} title={t("O'simliklar ensiklopediyasi")}
        subtitle={t("Kasalliklar, belgilari va agronom tasdiqlagan tavsiyalar. Qidiruv lotin va kirill alifbosida ishlaydi.")} />
      <div className="relative mb-8 max-w-xl">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("Qidiruv: bug'doy, фитофтороз, parsha...")} className="pl-12 py-4 rounded-2xl" />
      </div>

      {hits ? (
        <div className="space-y-6">
          {hits.crops.length === 0 && hits.diseases.length === 0 && <Card><Empty icon={<Search />} title={t('Hech narsa topilmadi')} /></Card>}
          {hits.crops.length > 0 && (
            <div className="flex flex-wrap gap-2">{hits.crops.map((c) => <Link key={c.slug} to={`/encyclopedia/${c.slug}`} className="px-4 py-2 rounded-xl bg-emerald-600 text-white font-bold">{pick(c, 'name')}</Link>)}</div>
          )}
          <div className="grid md:grid-cols-2 gap-3">
            {hits.diseases.map((d) => (
              <Link key={d.slug} to={`/disease/${d.slug}`} className="p-4 bg-white rounded-2xl border border-slate-100 hover:border-emerald-300">
                <p className="text-xs font-bold text-slate-400 uppercase">{pick(d.crop, 'name')}</p>
                <p className="font-black">{pick(d, 'name')}</p>
                {d.scientific_name && <p className="text-xs italic text-slate-400">{d.scientific_name}</p>}
              </Link>
            ))}
          </div>
        </div>
      ) : crops === null ? <Spinner /> : crops.length === 0 ? (
        <Card><Empty icon={<BookOpen />} title={t("Ensiklopediya hali to'ldirilmoqda")} text={t("Maqolalar agronom tomonidan tekshirilib, nashr qilingandan keyin shu yerda ko'rinadi.")} /></Card>
      ) : (
        <>
        {present.length > 1 && (
          <div className="flex flex-wrap gap-2 mb-6" role="group" aria-label={t('Toifa')}>
            {['', ...present].map((k) => (
              <button key={k || 'all'} onClick={() => setCat(k)} aria-pressed={cat === k}
                className={`px-4 py-2 rounded-xl text-sm font-bold ${cat === k ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'}`}>
                {k ? catLabel(t, k) : t('Hammasi ({n})', { n: crops.length })}
              </button>
            ))}
          </div>
        )}
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {list.map((c) => (
            <Link key={c.slug} to={`/encyclopedia/${c.slug}`} className="group bg-white rounded-3xl border border-slate-100 p-6 hover:shadow-xl hover:-translate-y-1 transition-all">
              <div className="h-12 w-12 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-4"><Sprout /></div>
              <h3 className="text-2xl font-black group-hover:text-emerald-700">{pick(c, 'name')}</h3>
              <div className="flex gap-2 mt-3">
                {c.category && <Badge>{catLabel(t, c.category)}</Badge>}
                <Badge tone="amber">{t('{n} ta kasallik', { n: c.disease_count ?? 0 })}</Badge>
              </div>
            </Link>
          ))}
        </div>
        </>
      )}
    </Page>
  );
};

export default EncyclopediaPage;
