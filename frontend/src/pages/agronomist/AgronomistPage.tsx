import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Plus } from 'lucide-react';
import { Alert, AuthImage, Badge, Button, Card, Empty, Field, Input, Modal, Page, PageHeader, Select, Spinner, Tabs, useErrorText } from '../../components/ui';
import { api } from '../../lib/api';
import { useConfig, usePlaceName } from '../../lib/config';
import { dateTime, pct } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import type { Crop, Diagnosis, Product } from '../../types';
import { OutcomeBadge } from '../HistoryPage';

const DiagnosesTab: React.FC<{ reviewOnly: boolean }> = ({ reviewOnly }) => {
  const { t, pick, lang } = useI18n();
  const place = usePlaceName();
  const [outcome, setOutcome] = useState('');
  const [data, setData] = useState<{ items: Diagnosis[]; total: number } | null>(null);
  useEffect(() => {
    setData(null);
    const p = new URLSearchParams({ size: '50' });
    if (reviewOnly) p.set('needs_review', 'true');
    if (outcome) p.set('outcome', outcome);
    let alive = true;
    api<{ items: Diagnosis[]; total: number }>(`/api/agronomist/diagnoses?${p}`)
      .then((d) => alive && setData(d)).catch(() => alive && setData({ items: [], total: 0 }));
    return () => { alive = false; };
  }, [reviewOnly, outcome]);
  return (
    <div>
      {!reviewOnly && (
        <Select value={outcome} onChange={(e) => setOutcome(e.target.value)} className="max-w-xs mb-4">
          <option value="">{t('Barcha natijalar')}</option>
          {['confident', 'uncertain', 'not_detected', 'not_plant', 'bad_quality'].map((o) => <option key={o} value={o}>{o}</option>)}
        </Select>
      )}
      {data === null ? <Spinner /> : data.items.length === 0 ? <Card><Empty title={reviewOnly ? t("Ko'rik navbati bo'sh") : t("Tashxis yo'q")} /></Card> : (
        <div className="space-y-2">
          {data.items.map((d) => (
            <Link key={d.id} to={`/agronomist/diagnoses/${d.id}`} className="flex items-center gap-4 p-3 pr-5 bg-white rounded-2xl border border-slate-100 hover:border-emerald-300">
              {d.image_ids[0] ? <AuthImage src={`/api/diagnoses/${d.id}/images/${d.image_ids[0]}`} alt="" className="h-14 w-14 rounded-xl object-cover" /> : <div className="h-14 w-14 rounded-xl bg-slate-100" />}
              <div className="flex-1 min-w-0">
                <p className="font-bold truncate">#{d.id} · {d.disease ? `${pick(d.crop, 'name')} — ${pick(d.disease, 'name')}` : '—'}</p>
                <p className="text-xs text-slate-400">{dateTime(d.created_at, lang)} · {place(d.district)} · {d.engine}{d.source === 'demo' ? ' · demo' : ''}</p>
              </div>
              <div className="flex flex-col items-end gap-1">
                <OutcomeBadge d={d} />
                <span className="text-xs text-slate-500">{pct(d.confidence)}{d.feedback_count ? ` · ✓${d.feedback_count}` : ''}</span>
              </div>
            </Link>
          ))}
          <p className="text-xs text-slate-400 pt-2">{t('Jami: {n}', { n: data.total })}</p>
        </div>
      )}
    </div>
  );
};

const EncyclopediaTab: React.FC = () => {
  const { t, pick } = useI18n();
  const errText = useErrorText();
  const navigate = useNavigate();
  const [crops, setCrops] = useState<Crop[] | null>(null);
  const [newCrop, setNewCrop] = useState<{ slug: string; name_uz: string; name_ru: string } | null>(null);
  const [newDisease, setNewDisease] = useState<{ slug: string; crop_id: number; name_uz: string } | null>(null);
  const [error, setError] = useState('');
  const load = () => api<Crop[]>('/api/agronomist/crops').then(setCrops);
  useEffect(() => { load(); }, []);

  const publishCrop = async (c: Crop) => {
    await api(`/api/agronomist/crops/${c.id}/publish`, { json: { published: c.status !== 'published' } });
    load();
  };
  if (!crops) return <Spinner />;
  return (
    <div className="space-y-4">
      <Alert tone="blue">{t("Kasallik farmerlarga ko'rinishi uchun ham ekin, ham kasallik nashr qilingan bo'lishi kerak. Tavsiyalar alohida tasdiqlanadi.")}</Alert>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={() => setNewCrop({ slug: '', name_uz: '', name_ru: '' })}><Plus className="h-4 w-4" />{t('Ekin')}</Button>
        <Button variant="secondary" size="sm" onClick={() => setNewDisease({ slug: '', crop_id: crops[0]?.id, name_uz: '' })}><Plus className="h-4 w-4" />{t('Kasallik')}</Button>
      </div>
      {crops.map((c) => (
        <Card key={c.id} className="p-5">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <h3 className="text-xl font-black">{pick(c, 'name')}</h3>
              <Badge tone={c.status === 'published' ? 'emerald' : 'amber'}>{c.status}</Badge>
            </div>
            <Button size="sm" variant={c.status === 'published' ? 'secondary' : 'primary'} onClick={() => publishCrop(c)}>
              {c.status === 'published' ? t('Nashrdan olish') : t('Nashr qilish')}
            </Button>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
            {(c.diseases || []).map((d) => (
              <Link key={d.id} to={`/agronomist/diseases/${d.id}`} className="flex items-center justify-between gap-2 p-3 rounded-xl border border-slate-100 hover:border-emerald-300 text-sm">
                <span className="truncate font-semibold">{d.is_healthy ? t("Sog'lom") : pick(d, 'name')}</span>
                <Badge tone={d.status === 'published' ? 'emerald' : 'amber'}>{d.status}</Badge>
              </Link>
            ))}
          </div>
        </Card>
      ))}
      <Modal open={!!newCrop} onClose={() => setNewCrop(null)} title={t("Yangi ekin")}>
        {newCrop && (
          <div className="space-y-3">
            {error && <Alert tone="red">{error}</Alert>}
            <Field label={t('Identifikator (lotin, masalan: melon)')}><Input value={newCrop.slug} onChange={(e) => setNewCrop({ ...newCrop, slug: e.target.value })} /></Field>
            <Field label={t('Nomi (uz)')}><Input value={newCrop.name_uz} onChange={(e) => setNewCrop({ ...newCrop, name_uz: e.target.value })} /></Field>
            <Field label={t('Nomi (ru)')}><Input value={newCrop.name_ru} onChange={(e) => setNewCrop({ ...newCrop, name_ru: e.target.value })} /></Field>
            <Button onClick={async () => { try { await api('/api/agronomist/crops', { json: newCrop }); setNewCrop(null); setError(''); load(); } catch (e) { setError(errText(e)); } }}>{t('Yaratish')}</Button>
          </div>
        )}
      </Modal>
      <Modal open={!!newDisease} onClose={() => setNewDisease(null)} title={t('Yangi kasallik')}>
        {newDisease && (
          <div className="space-y-3">
            {error && <Alert tone="red">{error}</Alert>}
            <Field label={t('Ekin')}>
              <Select value={newDisease.crop_id} onChange={(e) => setNewDisease({ ...newDisease, crop_id: Number(e.target.value) })}>
                {crops.map((c) => <option key={c.id} value={c.id}>{pick(c, 'name')}</option>)}
              </Select>
            </Field>
            <Field label={t('Identifikator (masalan: tomato-grey-mold)')}><Input value={newDisease.slug} onChange={(e) => setNewDisease({ ...newDisease, slug: e.target.value })} /></Field>
            <Field label={t('Nomi (uz)')}><Input value={newDisease.name_uz} onChange={(e) => setNewDisease({ ...newDisease, name_uz: e.target.value })} /></Field>
            <Button onClick={async () => { try { const d = await api<{ id: number }>('/api/agronomist/diseases', { json: newDisease }); navigate(`/agronomist/diseases/${d.id}`); } catch (e) { setError(errText(e)); } }}>{t('Yaratish')}</Button>
          </div>
        )}
      </Modal>
    </div>
  );
};

interface Analog { id: number; product: Product | null; analog: Product | null; approved: boolean }

const AnalogsTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const [items, setItems] = useState<Analog[] | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [pair, setPair] = useState({ product_id: '', analog_product_id: '' });
  const [error, setError] = useState('');
  const load = () => api<Analog[]>('/api/agronomist/analogs').then(setItems);
  useEffect(() => {
    load();
    api<Product[]>('/api/agronomist/products').then(setProducts);
  }, []);
  if (!items) return <Spinner />;
  return (
    <div className="space-y-4">
      <Alert tone="blue">{t("Analog — xuddi shu ta'sir qiluvchi moddali boshqa mahsulot. Fermerga faqat siz tasdiqlagan analoglar taklif qilinadi.")}</Alert>
      {error && <Alert tone="red">{error}</Alert>}
      <Card className="p-5 grid md:grid-cols-3 gap-3 items-end">
        {(['product_id', 'analog_product_id'] as const).map((k) => (
          <Field key={k} label={k === 'product_id' ? t('Asosiy mahsulot') : t('Analog')}>
            <Select value={pair[k]} onChange={(e) => setPair({ ...pair, [k]: e.target.value })}>
              <option value="">{t('Tanlang')}</option>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.active_substance || '—'})</option>)}
            </Select>
          </Field>
        ))}
        <Button disabled={!pair.product_id || !pair.analog_product_id} onClick={async () => {
          try { await api('/api/agronomist/analogs', { json: { product_id: Number(pair.product_id), analog_product_id: Number(pair.analog_product_id) } }); setPair({ product_id: '', analog_product_id: '' }); load(); } catch (e) { setError(errText(e)); }
        }}>{t('Tasdiqlab qo\'shish')}</Button>
      </Card>
      {items.length === 0 ? <Card><Empty title={t("Analoglar yo'q")} /></Card> : items.map((a) => (
        <Card key={a.id} className="p-4 flex flex-wrap items-center gap-3">
          <span className="font-bold">{a.product?.name}</span><span className="text-slate-400">↔</span><span className="font-bold">{a.analog?.name}</span>
          <Badge tone={a.approved ? 'emerald' : 'amber'}>{a.approved ? t('Tasdiqlangan') : t('Kutilmoqda')}</Badge>
          <div className="ml-auto flex gap-2">
            {!a.approved && <Button size="sm" onClick={async () => { await api(`/api/agronomist/analogs/${a.id}/approve`, { method: 'POST' }); load(); }}>{t('Tasdiqlash')}</Button>}
            <Button size="sm" variant="ghost" onClick={async () => { await api(`/api/agronomist/analogs/${a.id}`, { method: 'DELETE' }); load(); }}>{t("O'chirish")}</Button>
          </div>
        </Card>
      ))}
    </div>
  );
};

const AgronomistPage: React.FC = () => {
  const { t } = useI18n();
  const config = useConfig();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'review';
  const [stats, setStats] = useState<any>(null);
  useEffect(() => {
    api('/api/agronomist/stats').then(setStats).catch(() => undefined);
  }, [tab]);
  const tabs = [
    { id: 'review', label: t("Ko'rik navbati"), count: stats?.needs_review },
    { id: 'all', label: t('Barcha tashxislar') },
    { id: 'encyclopedia', label: t('Ensiklopediya va tavsiyalar'), count: stats ? stats.diseases_draft + stats.treatments_draft : null },
    ...(config.pharmacy_enabled ? [{ id: 'analogs', label: t('Analoglar'), count: stats?.analogs_pending }] : []),
  ];
  return (
    <Page wide>
      <PageHeader eyebrow={t('Agronom paneli')} title={t('Tashxislar va bilimlar bazasi')} />
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[
            [t('Jami tashxislar'), stats.diagnoses_total],
            [t("Ko'rik kutmoqda"), stats.needs_review],
            [t('Agronom bilan mos kelish'), stats.agreement_rate == null ? '—' : pct(stats.agreement_rate)],
            [t('Tasdiq kutayotgan tavsiyalar'), stats.treatments_draft],
          ].map(([k, v]) => <Card key={k as string} className="p-5"><p className="text-xs uppercase font-bold text-slate-400">{k}</p><p className="text-3xl font-black mt-1">{v}</p></Card>)}
        </div>
      )}
      <Tabs tabs={tabs} value={tab} onChange={(id) => setParams({ tab: id })} />
      {tab === 'review' && <DiagnosesTab reviewOnly />}
      {tab === 'all' && <DiagnosesTab reviewOnly={false} />}
      {tab === 'encyclopedia' && <EncyclopediaTab />}
      {tab === 'analogs' && <AnalogsTab />}
    </Page>
  );
};

export default AgronomistPage;
