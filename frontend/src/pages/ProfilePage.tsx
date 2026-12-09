import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Card, Field, Input, Page, PageHeader, Select, useErrorText } from '../components/ui';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useConfig } from '../lib/config';
import { useI18n } from '../lib/i18n';
import type { Crop, User } from '../types';

const ProfilePage: React.FC = () => {
  const { t, pick, tx, lang } = useI18n();
  const errText = useErrorText();
  const { user, setUser } = useAuth();
  const config = useConfig();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const first = params.get('first') === '1';
  const [crops, setCrops] = useState<Crop[]>([]);
  const [form, setForm] = useState({
    name: user?.name || '',
    phone: user?.phone || '',
    region: user?.region || config.pilot_region,
    district: user?.district || '',
    crops: user?.crops || [],
    farm_type: user?.farm_type || 'household',
  });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  const training = !!user?.consents?.some((c) => c.kind === 'training_use');

  useEffect(() => {
    api<Crop[]>('/api/crops').then(setCrops).catch(() => setCrops([]));
  }, []);
  if (!user) return null;

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      const u = await api<User>('/api/me', { method: 'PUT', json: { ...form, district: form.region === config.pilot_region ? form.district : '', language: lang } });
      setUser(u);
      if (first) navigate('/analyzer', { replace: true });
      else setMsg({ tone: 'emerald', text: t('Saqlandi.') });
    } catch (err) {
      setMsg({ tone: 'red', text: errText(err) });
    } finally {
      setBusy(false);
    }
  };

  const toggleTraining = async () => {
    try {
      setUser(await api<User>('/api/me/consents', { json: { kind: 'training_use', accepted: !training } }));
    } catch (err) {
      setMsg({ tone: 'red', text: errText(err) });
    }
  };

  const regionName = (r: { uz: string; ru: string }) => (lang === 'ru' ? r.ru : tx(r.uz));

  return (
    <Page>
      <PageHeader eyebrow={t('Profil')} title={first ? t("Ma'lumotlaringizni to'ldiring") : t('Mening profilim')} subtitle={first ? t("Hudud tashxislarni xaritada to'g'ri ko'rsatish va yaqin dorixonalarni topish uchun kerak.") : user.email || ''} />
      <div className="grid md:grid-cols-3 gap-6">
        <Card className="p-6 md:col-span-2">
          <form onSubmit={save} className="space-y-5">
            {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
            <div className="grid sm:grid-cols-2 gap-4">
              <Field label={t('Ismingiz')}>
                <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required maxLength={120} />
              </Field>
              <Field label={t('Telefon (ixtiyoriy)')} hint={t("Dorixona yetkazib berishda bog'lanishi uchun.")}>
                <Input type="tel" inputMode="tel" autoComplete="tel" placeholder="+998 90 123 45 67" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
              </Field>
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              <Field label={t('Viloyat')}>
                <Select value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value, district: '' })}>
                  {config.regions.map((r) => <option key={r.id} value={r.id}>{regionName(r)}</option>)}
                </Select>
              </Field>
              {form.region === config.pilot_region && (
                <Field label={t('Tuman')}>
                  <Select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} required>
                    <option value="">{t('Tanlang')}</option>
                    {config.districts.map((d) => <option key={d.id} value={d.id}>{regionName(d)}</option>)}
                  </Select>
                </Field>
              )}
            </div>
            <Field label={t("Xo'jalik turi")} hint={t("Ba'zi vositalar faqat fermer xo'jaliklari uchun ruxsat etilgan — tavsiyalar shunga qarab ko'rsatiladi.")}>
              <div className="grid grid-cols-2 gap-3">
                {(['household', 'farm'] as const).map((ft) => (
                  <button type="button" key={ft} onClick={() => setForm({ ...form, farm_type: ft })}
                    className={`p-4 rounded-2xl border-2 text-sm font-bold text-left ${form.farm_type === ft ? 'border-emerald-500 bg-emerald-50 text-emerald-800' : 'border-slate-200 text-slate-600'}`}>
                    {ft === 'household' ? t('Shaxsiy tomorqa') : t("Fermer xo'jaligi")}
                  </button>
                ))}
              </div>
            </Field>
            {crops.length > 0 && (
              <Field label={t('Ekinlaringiz')}>
                <div className="flex flex-wrap gap-2">
                  {crops.map((c) => {
                    const on = form.crops.includes(c.slug);
                    return (
                      <button type="button" key={c.slug} onClick={() => setForm({ ...form, crops: on ? form.crops.filter((x) => x !== c.slug) : [...form.crops, c.slug] })}
                        className={`px-4 py-2 rounded-xl text-sm font-bold border ${on ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white text-slate-600 border-slate-200'}`}>
                        {pick(c, 'name')}
                      </button>
                    );
                  })}
                </div>
              </Field>
            )}
            <Button type="submit" size="lg" loading={busy}>{first ? t('Davom etish') : t('Saqlash')}</Button>
          </form>
        </Card>
        <Card className="p-6 h-fit">
          <h3 className="font-black text-lg mb-3">{t('Roziliklar')}</h3>
          <ul className="text-sm space-y-2 text-slate-600 mb-4">
            {user.consents?.map((c) => (
              <li key={c.kind} className="flex justify-between gap-2">
                <span>{c.kind === 'external_ai' ? t('Tashqi AI xizmati') : c.kind === 'terms' ? t('Foydalanish shartlari') : t("Model o'qitish")}</span>
                <span className="text-slate-400">{new Date(c.accepted_at).toLocaleDateString()}</span>
              </li>
            ))}
          </ul>
          <Button variant="secondary" size="sm" onClick={toggleTraining}>
            {training ? t("Model o'qitish roziligini qaytarib olish") : t("Model o'qitishga rozilik berish")}
          </Button>
        </Card>
      </div>
    </Page>
  );
};

export default ProfilePage;
