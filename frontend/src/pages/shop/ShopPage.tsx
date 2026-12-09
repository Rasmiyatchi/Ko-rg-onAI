import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PackageOpen, Search, ShieldCheck } from 'lucide-react';
import { Alert, Badge, Card, Empty, Input, Page, PageHeader, Select, Spinner } from '../../components/ui';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useConfig, usePlaceName } from '../../lib/config';
import { money } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { categoryLabel } from '../../lib/orders';
import type { Product } from '../../types';

const CATS = ['', 'fungicide', 'insecticide', 'herbicide', 'fertilizer', 'biological', 'other'];

const ShopPage: React.FC = () => {
  const { t, lang } = useI18n();
  const { user } = useAuth();
  const config = useConfig();
  const place = usePlaceName();
  const [q, setQ] = useState('');
  const [cat, setCat] = useState('');
  const [items, setItems] = useState<Product[] | null>(null);

  useEffect(() => {
    const id = setTimeout(() => {
      const p = new URLSearchParams();
      if (q.trim()) p.set('q', q.trim());
      if (cat) p.set('category', cat);
      api<Product[]>(`/api/products?${p}`).then(setItems).catch(() => setItems([]));
    }, 250);
    return () => clearTimeout(id);
  }, [q, cat]);

  return (
    <Page wide>
      <PageHeader eyebrow={t('Agro dorixona')} title={t("Tasdiqlangan dorixonalardan xarid")}
        subtitle={t("Faqat litsenziyasi tekshirilgan dorixonalar va davlat ro'yxatidan o'tgan vositalar.")} />
      <div className="mb-6"><Alert tone="blue" icon={<ShieldCheck className="h-5 w-5" />}>{t("Qaysi vosita kerakligini bilish uchun avval tashxis qo'ying: tavsiyadagi \"Sotib olish\" tugmasi mos mahsulotlarni ko'rsatadi.")}</Alert></div>
      <div className="flex flex-col sm:flex-row gap-3 mb-8">
        <div className="relative flex-1">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
          <Input className="pl-12" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("Vosita yoki ta'sir qiluvchi modda")} />
        </div>
        <Select value={cat} onChange={(e) => setCat(e.target.value)} className="sm:w-60">
          {CATS.map((c) => <option key={c} value={c}>{c ? categoryLabel(t, c) : t('Barcha toifalar')}</option>)}
        </Select>
      </div>
      {items === null ? <Spinner /> : items.length === 0 ? (
        <Card><Empty icon={<PackageOpen />} title={t('Mahsulot topilmadi')} text={t("Hozircha tasdiqlangan dorixonalarda mos mahsulot yo'q.")} /></Card>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {items.map((p) => (
            <Link key={p.id} to={`/shop/product/${p.id}`} className="group bg-white rounded-3xl border border-slate-100 p-6 hover:shadow-xl transition-all flex flex-col">
              <div className="flex justify-between gap-2 mb-3">
                <Badge>{categoryLabel(t, p.category)}</Badge>
                <Badge tone="emerald">{t('{n} ta taklif', { n: p.offers_count ?? 0 })}</Badge>
              </div>
              <h3 className="text-xl font-black group-hover:text-emerald-700">{p.name}</h3>
              {p.active_substance && <p className="text-sm text-slate-500 mt-1">{p.active_substance}</p>}
              <p className="text-xs text-slate-400 mt-1 font-mono">{t("Ro'yxat raqami")}: {p.registry_no}</p>
              <div className="mt-auto pt-4 text-lg font-black text-emerald-700">{t('{p} dan', { p: money(p.min_price_uzs, lang) })}</div>
            </Link>
          ))}
        </div>
      )}
      {user?.district && <p className="text-xs text-slate-400 mt-6">{t('Sizning tumaningiz: {d}', { d: place(user.district) })}</p>}
      {config.pharmacy_enabled && <p className="text-xs text-slate-400 mt-1"><Link to="/pharmacy/apply" className="underline">{t("Dorixona egasimisiz? Ro'yxatdan o'ting")}</Link></p>}
    </Page>
  );
};

export default ShopPage;
