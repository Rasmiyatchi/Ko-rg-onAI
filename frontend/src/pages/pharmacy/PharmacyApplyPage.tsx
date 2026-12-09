import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileCheck2 } from 'lucide-react';
import { Alert, Button, Card, Field, Input, Page, PageHeader, Select, Spinner, useErrorText } from '../../components/ui';
import { api, ApiError } from '../../lib/api';
import { useConfig, usePlaceName } from '../../lib/config';
import { useI18n } from '../../lib/i18n';
import type { PharmacyPrivate } from '../../types';

interface Doc { code: string; title_uz: string; title_ru: string | null; required: boolean }

const PharmacyApplyPage: React.FC = () => {
  const { t, lang, tx } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const place = usePlaceName();
  const [existing, setExisting] = useState<PharmacyPrivate | null | undefined>(undefined);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [files, setFiles] = useState<Record<string, File | null>>({});
  const [f, setF] = useState({ name: '', stir: '', address: '', district: '', phone: '', work_hours: '08:00–18:00', license_no: '', license_valid_until: '', delivery_mode: 'self' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api<PharmacyPrivate>('/api/pharmacy/me').then(setExisting).catch((e) => setExisting(e instanceof ApiError && e.status === 404 ? null : null));
    api<Doc[]>('/api/pharmacy/required-docs').then(setDocs).catch(() => setDocs([]));
  }, []);

  if (existing === undefined) return <Spinner />;
  if (existing && existing.status !== 'rejected') {
    return (
      <Page>
        <Card className="p-8 text-center">
          <FileCheck2 className="h-12 w-12 text-emerald-600 mx-auto mb-3" />
          <h1 className="text-2xl font-black mb-2">{existing.name}</h1>
          <p className="text-slate-500 mb-6">{existing.status === 'pending' ? t("Arizangiz administrator tomonidan ko'rib chiqilmoqda.") : t('Dorixonangiz tizimda ro\'yxatdan o\'tgan.')}</p>
          <Link to="/pharmacy"><Button>{t('Dorixona paneli')}</Button></Link>
        </Card>
      </Page>
    );
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    const form = new FormData();
    Object.entries(f).forEach(([k, v]) => form.append(k, v));
    for (const [code, file] of Object.entries(files)) {
      if (file) {
        form.append('doc_codes', code);
        form.append('files', file);
      }
    }
    try {
      setExisting(await api<PharmacyPrivate>('/api/pharmacies/apply', { form }));
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  };
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });

  return (
    <Page>
      <PageHeader eyebrow={t('Agro dorixona')} title={t("Dorixonani ro'yxatdan o'tkazish")}
        subtitle={t("Ariza administrator tomonidan tekshiriladi. Tasdiqlanmaguncha dorixona katalogda ko'rinmaydi va buyurtma qabul qila olmaydi.")} />
      {existing?.status === 'rejected' && <div className="mb-4"><Alert tone="red" title={t('Oldingi ariza rad etilgan')}>{existing.status_note}</Alert></div>}
      <Card className="p-6 md:p-8">
        <form onSubmit={submit} className="space-y-5">
          {error && <Alert tone="red">{error}</Alert>}
          <div className="grid sm:grid-cols-2 gap-4">
            <Field label={t('Dorixona nomi')}><Input value={f.name} onChange={set('name')} required /></Field>
            <Field label={t('STIR (9 raqam)')}><Input value={f.stir} onChange={set('stir')} pattern="\d{9}" required /></Field>
            <Field label={t('Manzil')} className="sm:col-span-2"><Input value={f.address} onChange={set('address')} required /></Field>
            <Field label={t('Tuman')}>
              <Select value={f.district} onChange={set('district')} required>
                <option value="">{t('Tanlang')}</option>
                {config.districts.map((d) => <option key={d.id} value={d.id}>{place(d.id)}</option>)}
              </Select>
            </Field>
            <Field label={t('Telefon')}><Input type="tel" value={f.phone} onChange={set('phone')} required /></Field>
            <Field label={t('Ish vaqti')}><Input value={f.work_hours} onChange={set('work_hours')} required /></Field>
            <Field label={t('Yetkazish rejimi')}>
              <Select value={f.delivery_mode} onChange={set('delivery_mode')}>
                <option value="self">{t("O'zimiz yetkazamiz")}</option>
                <option value="pickup">{t('Faqat olib ketish')}</option>
                <option value="partner">{t('Hamkor kuryer')}</option>
              </Select>
            </Field>
            <Field label={t('Litsenziya / ruxsatnoma raqami')}><Input value={f.license_no} onChange={set('license_no')} required /></Field>
            <Field label={t('Amal qilish muddati')}><Input type="date" value={f.license_valid_until} onChange={set('license_valid_until')} required /></Field>
          </div>
          <div className="space-y-3">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-500">{t('Hujjatlar (PDF, JPG, PNG — 10 MB gacha)')}</p>
            {docs.map((d) => (
              <label key={d.code} className="flex flex-col sm:flex-row sm:items-center gap-2 p-4 rounded-2xl border border-slate-200">
                <span className="flex-1 text-sm font-semibold">{lang === 'ru' && d.title_ru ? d.title_ru : tx(d.title_uz)} {d.required && <span className="text-red-500">*</span>}</span>
                <input type="file" accept="application/pdf,image/jpeg,image/png" required={d.required} onChange={(e) => setFiles({ ...files, [d.code]: e.target.files?.[0] || null })} className="text-sm" />
              </label>
            ))}
          </div>
          <Button type="submit" size="lg" loading={busy}>{t('Ariza yuborish')}</Button>
        </form>
      </Card>
    </Page>
  );
};

export default PharmacyApplyPage;
