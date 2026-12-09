import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Plus } from 'lucide-react';
import { Alert, Badge, Button, Card, Field, Input, Page, Select, Spinner, Textarea, useErrorText } from '../../components/ui';
import { api } from '../../lib/api';
import { useConfig } from '../../lib/config';
import { useI18n } from '../../lib/i18n';
import type { Disease, Product, Treatment } from '../../types';

const EMPTY_T: Partial<Treatment> = { method: 'agrotechnical', title_uz: '', applicable_to: 'both', sort_order: 0 };

const TreatmentEditor: React.FC<{ tr: Partial<Treatment>; diseaseId: number; products: Product[]; onChange: () => void }> = ({ tr, diseaseId, products, onChange }) => {
  const { t } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const [f, setF] = useState<Partial<Treatment>>(tr);
  const [links, setLinks] = useState<number[]>(tr.product_ids || []);
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  const isNew = !tr.id;
  const set = (k: keyof Treatment) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setF({ ...f, [k]: k === 'sort_order' ? Number(e.target.value) : e.target.value });

  const run = async (fn: () => Promise<unknown>, ok: string, reload = false) => {
    setMsg(null);
    try {
      const res = await fn();
      if (res && typeof res === 'object' && 'status' in (res as object)) setF((cur) => ({ ...cur, ...(res as Partial<Treatment>) }));
      setMsg({ tone: 'emerald', text: ok });
      if (reload) onChange();
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  const payload = () => {
    const { id, status, product_ids, disease_id, ...rest } = f as Treatment;
    return { ...rest, disease_id: diseaseId };
  };
  const statusTone = f.status === 'approved' ? 'emerald' : f.status === 'rejected' ? 'red' : 'amber';
  const chem = f.method !== 'agrotechnical';

  return (
    <Card className="p-5 space-y-3">
      <div className="flex items-center gap-2">
        {!isNew && <Badge tone={statusTone}>{f.status}</Badge>}
        <span className="font-black">{isNew ? t('Yangi tavsiya') : f.title_uz}</span>
      </div>
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      <div className="grid sm:grid-cols-3 gap-3">
        <Field label={t('Usul')}>
          <Select value={f.method} onChange={set('method')}>
            <option value="agrotechnical">{t('Agrotexnik')}</option>
            <option value="biological">{t('Biologik')}</option>
            <option value="chemical">{t('Kimyoviy')}</option>
          </Select>
        </Field>
        <Field label={t("Kim uchun")}>
          <Select value={f.applicable_to} onChange={set('applicable_to')}>
            <option value="both">{t('Hammasi')}</option>
            <option value="household">{t('Shaxsiy tomorqa')}</option>
            <option value="farm">{t("Fermer xo'jaligi")}</option>
          </Select>
        </Field>
        <Field label={t('Tartib')}><Input type="number" value={f.sort_order ?? 0} onChange={set('sort_order')} /></Field>
      </div>
      <div className="grid sm:grid-cols-2 gap-3">
        <Field label={t('Sarlavha (uz)')}><Input value={f.title_uz || ''} onChange={set('title_uz')} /></Field>
        <Field label={t('Sarlavha (ru)')}><Input value={f.title_ru || ''} onChange={set('title_ru')} /></Field>
        <Field label={t('Tavsif (uz)')}><Textarea value={f.description_uz || ''} onChange={set('description_uz')} /></Field>
        <Field label={t('Tavsif (ru)')}><Textarea value={f.description_ru || ''} onChange={set('description_ru')} /></Field>
      </div>
      {chem && (
        <>
          <Alert tone="red">{t("Doza va qo'llash tartibini faqat mahsulot yorlig'idan ko'chiring. Ro'yxat raqamisiz kimyoviy vosita fermerga ko'rsatilmaydi.")}</Alert>
          <div className="grid sm:grid-cols-3 gap-3">
            <Field label={t('Vosita nomi')}><Input value={f.product_name || ''} onChange={set('product_name')} /></Field>
            <Field label={t("Ta'sir qiluvchi modda")}><Input value={f.active_substance || ''} onChange={set('active_substance')} /></Field>
            <Field label={t("Davlat ro'yxati raqami")}><Input value={f.registry_no || ''} onChange={set('registry_no')} /></Field>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <Field label={t('Yorliqdagi doza')}><Textarea value={f.dosage || ''} onChange={set('dosage')} /></Field>
            <Field label={t("Qo'llash tartibi")}><Textarea value={f.application || ''} onChange={set('application')} /></Field>
            <Field label={t('Ehtiyot choralari')}><Textarea value={f.precautions || ''} onChange={set('precautions')} /></Field>
          </div>
          {config.pharmacy_enabled && !isNew && (
            <Field label={t("Katalogdagi mahsulotlar (\"Sotib olish\" uchun)")}>
              <div className="flex flex-wrap gap-2">
                {products.map((p) => {
                  const on = links.includes(p.id);
                  return <button key={p.id} type="button" onClick={() => setLinks(on ? links.filter((x) => x !== p.id) : [...links, p.id])}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${on ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white border-slate-200'}`}>{p.name} · {p.registry_no}</button>;
                })}
              </div>
              <Button size="sm" variant="secondary" className="mt-2" onClick={() => run(() => api(`/api/agronomist/treatments/${tr.id}/products`, { method: 'PUT', json: { product_ids: links } }), t('Saqlandi.'))}>{t("Bog'lanishni saqlash")}</Button>
            </Field>
          )}
        </>
      )}
      <div className="flex flex-wrap gap-2 pt-2">
        {isNew ? (
          <Button size="sm" onClick={() => run(() => api('/api/agronomist/treatments', { json: payload() }), t('Yaratildi (qoralama).'), true)}>{t('Yaratish')}</Button>
        ) : (
          <>
            <Button size="sm" variant="secondary" onClick={() => run(() => api(`/api/agronomist/treatments/${tr.id}`, { method: 'PUT', json: payload() }), t("Saqlandi. O'zgartirilgan yozuv qayta tasdiqlanishi kerak."))}>{t('Saqlash')}</Button>
            {f.status !== 'approved' && <Button size="sm" onClick={() => run(() => api(`/api/agronomist/treatments/${tr.id}/approve`, { method: 'POST' }), t('Tasdiqlandi — fermerlarga ko\'rinadi.'))}>{t('Tasdiqlash')}</Button>}
            {f.status !== 'rejected' && <Button size="sm" variant="ghost" onClick={() => run(() => api(`/api/agronomist/treatments/${tr.id}/reject`, { method: 'POST' }), t('Rad etildi.'))}>{t('Rad etish')}</Button>}
            <Button size="sm" variant="ghost" className="text-red-600" onClick={() => window.confirm(t("O'chirilsinmi?")) && run(() => api(`/api/agronomist/treatments/${tr.id}`, { method: 'DELETE' }), t("O'chirildi."), true)}>{t("O'chirish")}</Button>
          </>
        )}
      </div>
    </Card>
  );
};

const DiseaseEditorPage: React.FC = () => {
  const { id } = useParams();
  const { t, pick } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const [d, setD] = useState<Disease | null>(null);
  const [f, setF] = useState<Partial<Disease>>({});
  const [products, setProducts] = useState<Product[]>([]);
  const [adding, setAdding] = useState(false);
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  const [rev, setRev] = useState(0);

  const load = () => api<Disease>(`/api/agronomist/diseases/${id}`).then((x) => { setD(x); setF(x); setRev((r) => r + 1); });
  useEffect(() => {
    load();
    if (config.pharmacy_enabled) api<Product[]>('/api/agronomist/products').then(setProducts).catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);
  if (!d) return <Spinner />;

  const set = (k: keyof Disease) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const save = async () => {
    setMsg(null);
    try {
      const body = {
        name_uz: f.name_uz, name_ru: f.name_ru, name_en: f.name_en, scientific_name: f.scientific_name,
        symptoms_uz: f.symptoms_uz, symptoms_ru: f.symptoms_ru, causes_uz: f.causes_uz, causes_ru: f.causes_ru,
        season_uz: f.season_uz, season_ru: f.season_ru, risk_level: f.risk_level,
        similar: typeof f.similar === 'string' ? (f.similar as string).split(',').map((s) => s.trim()).filter(Boolean) : f.similar,
      };
      await api(`/api/agronomist/diseases/${d.id}`, { method: 'PUT', json: body });
      setMsg({ tone: 'emerald', text: t('Saqlandi.') });
      load();
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  const publish = async (published: boolean) => {
    setMsg(null);
    try {
      await api(`/api/agronomist/diseases/${d.id}/publish`, { json: { published } });
      load();
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };

  return (
    <Page wide>
      <Link to="/agronomist?tab=encyclopedia" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{t('Ensiklopediya')}</Link>
      <div className="flex flex-wrap items-center gap-3 mb-6">
        <h1 className="text-3xl font-black">{pick(d.crop, 'name')} — {d.is_healthy ? t("Sog'lom") : pick(d, 'name')}</h1>
        <Badge tone={d.status === 'published' ? 'emerald' : 'amber'}>{d.status}</Badge>
        <span className="font-mono text-xs text-slate-400">{d.slug}</span>
        <div className="ml-auto">
          {d.status === 'published'
            ? <Button variant="secondary" onClick={() => publish(false)}>{t('Nashrdan olish')}</Button>
            : <Button onClick={() => publish(true)}>{t('Nashr qilish')}</Button>}
        </div>
      </div>
      {msg && <div className="mb-4"><Alert tone={msg.tone}>{msg.text}</Alert></div>}
      <div className="grid xl:grid-cols-2 gap-6">
        <Card className="p-6 space-y-3 h-fit">
          <div className="grid sm:grid-cols-3 gap-3">
            <Field label={t('Nomi (uz)')}><Input value={f.name_uz || ''} onChange={set('name_uz')} /></Field>
            <Field label={t('Nomi (ru)')}><Input value={f.name_ru || ''} onChange={set('name_ru')} /></Field>
            <Field label={t('Nomi (en)')}><Input value={f.name_en || ''} onChange={set('name_en')} /></Field>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label={t('Ilmiy nomi')}><Input value={f.scientific_name || ''} onChange={set('scientific_name')} /></Field>
            <Field label={t('Xavf darajasi')}>
              <Select value={f.risk_level} onChange={set('risk_level')}>
                <option value="low">{t('Past')}</option><option value="medium">{t("O'rtacha")}</option><option value="high">{t('Yuqori')}</option>
              </Select>
            </Field>
          </div>
          {(['symptoms', 'causes'] as const).map((k) => (
            <div key={k} className="grid sm:grid-cols-2 gap-3">
              <Field label={k === 'symptoms' ? t('Belgilari (uz)') : t('Sabablari (uz)')}><Textarea rows={4} value={(f as any)[`${k}_uz`] || ''} onChange={set(`${k}_uz` as keyof Disease)} /></Field>
              <Field label={k === 'symptoms' ? t('Belgilari (ru)') : t('Sabablari (ru)')}><Textarea rows={4} value={(f as any)[`${k}_ru`] || ''} onChange={set(`${k}_ru` as keyof Disease)} /></Field>
            </div>
          ))}
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label={t('Mavsum (uz)')}><Input value={f.season_uz || ''} onChange={set('season_uz')} /></Field>
            <Field label={t('Mavsum (ru)')}><Input value={f.season_ru || ''} onChange={set('season_ru')} /></Field>
          </div>
          <Field label={t("O'xshash kasalliklar (identifikatorlar, vergul bilan)")}>
            <Input value={Array.isArray(f.similar) ? f.similar.join(', ') : (f.similar as any) || ''} onChange={(e) => setF({ ...f, similar: e.target.value as any })} />
          </Field>
          <Button onClick={save}>{t('Saqlash')}</Button>
        </Card>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-black">{t('Tavsiyalar')}</h2>
            <Button size="sm" variant="secondary" onClick={() => setAdding(true)}><Plus className="h-4 w-4" />{t("Qo'shish")}</Button>
          </div>
          {adding && <TreatmentEditor key={`new-${rev}`} tr={EMPTY_T} diseaseId={d.id} products={products} onChange={() => { setAdding(false); load(); }} />}
          {(d.treatments || []).map((tr) => <TreatmentEditor key={tr.id} tr={tr} diseaseId={d.id} products={products} onChange={load} />)}
        </div>
      </div>
    </Page>
  );
};

export default DiseaseEditorPage;
