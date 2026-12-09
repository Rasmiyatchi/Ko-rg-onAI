// Super admin only (backend: /api/superadmin/*): system status, runtime settings, audit log, CSV export.
import React, { useEffect, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2, ChevronLeft, ChevronRight, Download, RotateCcw, Send, XCircle } from 'lucide-react';
import { Alert, Badge, Button, Card, Empty, Field, Input, Select, Spinner, Textarea, useErrorText } from '../../components/ui';
import { api, ApiError, tokenStore } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useConfig } from '../../lib/config';
import { dateTime } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { KeyBadges } from './DashboardTab';
import { AUDIT_GROUPS, auditLabel, roleLabel } from './labels';

// ---------------------------------------------------------------- System
const Health: React.FC<{ ok: boolean | undefined; label?: string }> = ({ ok, label }) => {
  const { t } = useI18n();
  return ok ? (
    <span className="inline-flex items-center gap-1 text-emerald-700 font-bold"><CheckCircle2 className="h-4 w-4" />{label || t('Ishlayapti')}</span>
  ) : (
    <span className="inline-flex items-center gap-1 text-red-700 font-bold"><XCircle className="h-4 w-4" />{label || t('Xato')}</span>
  );
};

const Rows: React.FC<{ rows: [string, React.ReactNode][] }> = ({ rows }) => (
  <dl className="space-y-1.5 text-sm">
    {rows.map(([k, v]) => (
      <div key={k} className="flex justify-between gap-3">
        <dt className="text-slate-500">{k}</dt>
        <dd className="font-semibold text-right break-all">{v ?? '—'}</dd>
      </div>
    ))}
  </dl>
);

export const SystemTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const { user } = useAuth();
  const [s, setS] = useState<any>(null);
  const [error, setError] = useState('');
  const [to, setTo] = useState(user?.email || '');
  const [sending, setSending] = useState(false);
  const [mailResult, setMailResult] = useState<{ ok: boolean; reason: string | null } | null>(null);
  const load = () => api('/api/superadmin/system').then(setS).catch((e) => setError(errText(e)));
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const sendTest = async () => {
    setSending(true);
    setMailResult(null);
    try {
      setMailResult(await api('/api/superadmin/system/test-email', { json: { to } }));
    } catch (e) {
      setError(errText(e));
    } finally {
      setSending(false);
    }
  };
  const mailReason = (r: string | null) => ({
    auth_failed: t("Login yoki App password noto'g'ri (SMTP_USER / SMTP_PASSWORD)."),
    connection_failed: t("SMTP serverga ulanib bo'lmadi (SMTP_HOST / SMTP_PORT / internet)."),
    rejected: t('Server manzilni qabul qilmadi.'),
    send_failed: t('Xat yuborilmadi.'),
  } as Record<string, string>)[r || ''] || r || '';

  if (error && !s) return <Alert tone="red">{error}</Alert>;
  if (!s) return <Spinner />;
  const c = s.counts;
  return (
    <div className="space-y-4">
      {error && <Alert tone="red">{error}</Alert>}
      <div className="flex justify-end"><Button size="sm" variant="secondary" onClick={load}><RotateCcw className="h-4 w-4" />{t('Yangilash')}</Button></div>
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        <Card className="p-5">
          <p className="font-black mb-3">{t('Ilova')}</p>
          <Rows rows={[
            [t('Versiya'), s.app.version],
            [t('Muhit'), <Badge key="env" tone={s.app.env === 'prod' ? 'emerald' : 'amber'}>{s.app.env}</Badge>],
            [t('Dorixona moduli'), s.app.pharmacy_enabled ? t('Yoqilgan') : t("O'chirilgan")],
            [t("Demo ma'lumotlar"), s.app.seed_demo ? t('Yoqilgan') : t("O'chirilgan")],
          ]} />
        </Card>
        <Card className="p-5">
          <p className="font-black mb-3">{t("Ma'lumotlar bazasi")}</p>
          <Rows rows={[
            [t('Holat'), <Health key="db" ok={s.database.ok} />],
            [t('Turi'), s.database.dialect],
            [t('Hajmi'), s.database.size_mb != null ? `${s.database.size_mb} MB` : '—'],
          ]} />
        </Card>
        <Card className="p-5">
          <p className="font-black mb-3">{t('Navbat (Redis)')}</p>
          <Rows rows={[
            [t('Holat'), s.redis.configured ? <Health key="r" ok={s.redis.ok} /> : t('Sozlanmagan (sinxron rejim)')],
            [t('Navbatda'), s.redis.queue_length],
            [t('Xato bilan tugagan'), s.redis.failed_jobs],
            [t('Ishchilar (worker)'), s.redis.workers],
          ]} />
        </Card>
        <Card className="p-5 md:col-span-2">
          <p className="font-black mb-3">{t('AI tashxis')}</p>
          <Rows rows={[
            [t('Dvigatel'), s.ai.engine],
            [t('Gemini modeli'), s.ai.gemini_model],
            [t('Prompt versiyasi'), s.ai.prompt_version],
            [t('Lokal model'), s.ai.local_model || t("Yo'q")],
            [t('Ishonch chegaralari'), `${s.ai.thresholds.low} / ${s.ai.thresholds.high}`],
          ]} />
          <p className="text-xs font-bold text-slate-500 mt-4 mb-2">{t('Gemini kalitlari')}</p>
          {s.ai.gemini_keys.length ? <KeyBadges keys={s.ai.gemini_keys} /> : <p className="text-sm text-red-600">{t("Kalit sozlanmagan (.env: GEMINI_API_KEY).")}</p>}
        </Card>
        <Card className="p-5">
          <p className="font-black mb-3">{t('Pochta (kirish kodlari)')}</p>
          <Rows rows={[
            [t('Holat'), <Health key="m" ok={s.email.configured} label={s.email.configured ? t('Sozlangan') : t('Sozlanmagan')} />],
            [t('Provayder'), s.email.provider],
            ['SMTP', s.email.host ? `${s.email.host}:${s.email.port} (${s.email.security})` : '—'],
            [t('Login'), s.email.user],
            [t('Kimdan'), s.email.from],
          ]} />
          {s.email.dev_echo && <p className="text-xs text-amber-700 mt-2 flex gap-1"><AlertTriangle className="h-4 w-4 shrink-0" />{t("OTP_DEV_ECHO yoqilgan: kod javobda qaytadi. Prod'da o'chiring.")}</p>}
          <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); sendTest(); }}>
            <Input type="email" required value={to} onChange={(e) => setTo(e.target.value)} aria-label={t('Test xat manzili')} />
            <Button type="submit" size="sm" loading={sending}><Send className="h-4 w-4" />{t('Test')}</Button>
          </form>
          {mailResult && (
            <div className="mt-2 text-sm">
              {mailResult.ok ? <Health ok label={t('Xat yuborildi. Pochtani tekshiring.')} /> : <><Health ok={false} label={t('Yuborilmadi')} /><p className="text-slate-600 mt-1">{mailReason(mailResult.reason)}</p></>}
            </div>
          )}
        </Card>
      </div>
      <Card className="p-5">
        <p className="font-black mb-3">{t('Hajmlar')}</p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          {[
            [t('Foydalanuvchilar'), c.users],
            [t('Tashxislar'), c.diagnoses],
            [t('Tashxislar (24 soat)'), c.diagnoses_24h],
            [t('Xatolar (24 soat)'), c.failed_24h],
            [t('Rasmlar'), c.images],
            [t('Ekinlar (nashr / jami)'), `${c.crops_published} / ${c.crops_total}`],
            [t('Kasalliklar (nashr / jami)'), `${c.diseases_published} / ${c.diseases_total}`],
            [t('Davolash (tasdiq / jami)'), `${c.treatments_approved} / ${c.treatments_total}`],
          ].map(([k, v]) => (
            <div key={String(k)}><p className="text-xs text-slate-500">{k}</p><p className="text-lg font-black">{v}</p></div>
          ))}
        </div>
      </Card>
    </div>
  );
};

// ---------------------------------------------------------------- Settings
interface SettingRow { key: string; value: any; overridden: boolean; default: any; type: 'str' | 'bool' | 'int' | 'float'; min: number | null; max: number | null }

export const SettingsTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const [rows, setRows] = useState<SettingRow[] | null>(null);
  const [draft, setDraft] = useState<Record<string, any>>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const load = () => api<SettingRow[]>('/api/superadmin/settings').then((r) => { setRows(r); setDraft({}); });
  useEffect(() => { load().catch((e) => setError(errText(e))); /* eslint-disable-next-line */ }, []);

  const META: Record<string, { label: string; hint?: string; multiline?: boolean; step?: number }> = {
    contact_telegram: { label: t('Telegram (yordam)'), hint: t('Masalan: korgon_support') },
    contact_phone: { label: t('Telefon (yordam)') },
    contact_email: { label: t('Email (yordam)') },
    payment_url: { label: t("Obuna to'lov havolasi") },
    announcement_uz: { label: t("E'lon (o'zbekcha)"), hint: t("Saytning yuqorisida hammaga ko'rinadi. Bo'sh = e'lon yo'q."), multiline: true },
    announcement_ru: { label: t("E'lon (ruscha)"), hint: t("Bo'sh bo'lsa, o'zbekcha matn ko'rsatiladi."), multiline: true },
    registration_open: { label: t("Yangi ro'yxatdan o'tish ochiq"), hint: t("O'chirilsa, faqat mavjud hisoblar kira oladi.") },
    chat_enabled: { label: t('AI Agronom chat yoqilgan') },
    commission_rate: { label: t('Platforma komissiyasi (umumiy)'), hint: t('0.05 = 5%. Dorixonaning shaxsiy stavkasi ustun turadi.'), step: 0.01 },
    order_accept_timeout_min: { label: t('Buyurtmani qabul qilish muddati (daq.)'), hint: t('Dorixona shu vaqt ichida javob bermasa, buyurtma bekor qilinadi.') },
    rate_diagnosis_per_min: { label: t('Tashxis limiti (daqiqada, bir foydalanuvchiga)') },
    rate_chat_per_min: { label: t('Chat limiti (daqiqada, bir foydalanuvchiga)') },
  };
  const GROUPS: [string, string[]][] = [
    [t('Aloqa'), ['contact_telegram', 'contact_phone', 'contact_email', 'payment_url']],
    [t("E'lon"), ['announcement_uz', 'announcement_ru']],
    [t('Kirish va funksiyalar'), ['registration_open', 'chat_enabled']],
    [t('Dorixona'), ['commission_rate', 'order_accept_timeout_min']],
    [t('Limitlar'), ['rate_diagnosis_per_min', 'rate_chat_per_min']],
  ];

  const save = async (values: Record<string, any>) => {
    setSaving(true);
    setError('');
    setSaved(false);
    try {
      setRows(await api<SettingRow[]>('/api/superadmin/settings', { method: 'PUT', json: { values } }));
      setDraft({});
      setSaved(true);
    } catch (e) {
      const key = e instanceof ApiError ? e.extra.key : '';
      setError(`${key && META[key] ? `${META[key].label}: ` : ''}${errText(e)}`);
    } finally {
      setSaving(false);
    }
  };

  if (error && !rows) return <Alert tone="red">{error}</Alert>;
  if (!rows) return <Spinner />;
  const byKey = Object.fromEntries(rows.map((r) => [r.key, r]));
  const dirty = Object.keys(draft).length > 0;
  const valueOf = (r: SettingRow) => (r.key in draft ? draft[r.key] : r.value);
  const setVal = (r: SettingRow, v: any) => setDraft((d) => ({ ...d, [r.key]: v }));
  const fmtDefault = (r: SettingRow) => (r.type === 'bool' ? (r.default ? t('yoqilgan') : t("o'chirilgan")) : r.default === '' || r.default == null ? t("bo'sh") : String(r.default));

  const submit = () => {
    const values: Record<string, any> = {};
    for (const [k, v] of Object.entries(draft)) {
      const r = byKey[k];
      values[k] = r.type === 'int' || r.type === 'float' ? (v === '' ? null : Number(v)) : v;
    }
    save(values);
  };

  return (
    <div className="space-y-4 pb-24">
      <Alert tone="blue">{t(".env dagi qiymatlar standart hisoblanadi; bu yerda saqlangan qiymat ularni qayta ishga tushirmasdan almashtiradi. Maxfiy kalitlar (Gemini, SMTP, JWT) faqat .env da.")}</Alert>
      {error && <Alert tone="red">{error}</Alert>}
      {saved && !dirty && <Alert tone="emerald">{t("Saqlandi. Foydalanuvchilar o'zgarishni sahifani yangilaganda ko'radi.")}</Alert>}
      {GROUPS.map(([title, keys]) => (
        <Card key={title} className="p-5">
          <p className="font-black mb-4">{title}</p>
          <div className="space-y-4">
            {keys.filter((k) => byKey[k]).map((k) => {
              const r = byKey[k];
              const meta = META[k] || { label: k };
              const v = valueOf(r);
              const reset = r.overridden && !(k in draft) && (
                <button type="button" onClick={() => save({ [k]: null })} className="text-xs font-bold text-slate-500 hover:text-slate-900 inline-flex items-center gap-1">
                  <RotateCcw className="h-3 w-3" />{t('Standartga qaytarish')}
                </button>
              );
              const hint = [meta.hint, t('Standart (.env): {v}', { v: fmtDefault(r) })].filter(Boolean).join(' · ');
              if (r.type === 'bool') {
                return (
                  <div key={k} className="flex items-start justify-between gap-4">
                    <label className="flex items-start gap-3 cursor-pointer">
                      <input type="checkbox" className="mt-1 h-4 w-4 accent-emerald-600" checked={!!v} onChange={(e) => setVal(r, e.target.checked)} />
                      <span><span className="font-semibold text-sm">{meta.label}</span><span className="block text-xs text-slate-400">{hint}</span></span>
                    </label>
                    {reset}
                  </div>
                );
              }
              return (
                <Field key={k} label={meta.label} hint={hint}>
                  <div className="flex gap-2 items-start">
                    {meta.multiline ? (
                      <Textarea value={v ?? ''} maxLength={300} rows={2} onChange={(e) => setVal(r, e.target.value)} />
                    ) : (
                      <Input
                        value={v ?? ''}
                        type={r.type === 'str' ? 'text' : 'number'}
                        step={r.type === 'float' ? meta.step || 0.01 : 1}
                        min={r.min ?? undefined}
                        max={r.max ?? undefined}
                        onChange={(e) => setVal(r, e.target.value)}
                      />
                    )}
                    <span className="pt-2.5 shrink-0">{reset}</span>
                  </div>
                </Field>
              );
            })}
          </div>
        </Card>
      ))}
      {dirty && (
        <div className="fixed bottom-4 inset-x-4 sm:inset-x-auto sm:right-6 z-40 flex items-center gap-3 rounded-2xl bg-slate-900 text-white px-4 py-3 shadow-2xl">
          <span className="text-sm font-semibold">{t("{n} ta o'zgarish saqlanmagan", { n: Object.keys(draft).length })}</span>
          <Button size="sm" variant="ghost" className="text-white hover:bg-white/10" onClick={() => setDraft({})}>{t('Bekor qilish')}</Button>
          <Button size="sm" loading={saving} onClick={submit}>{t('Saqlash')}</Button>
        </div>
      )}
    </div>
  );
};

// ---------------------------------------------------------------- Audit log
interface AuditItem {
  id: number; action: string; target_type: string | null; target_id: number | null; details: Record<string, any>; created_at: string;
  actor: { id: number; name: string | null; email: string | null; role: string } | null;
}

const detailText = (d: Record<string, any>) =>
  Object.entries(d || {}).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : typeof v === 'object' && v ? JSON.stringify(v) : String(v)}`).join(' · ');

export const AuditTab: React.FC = () => {
  const { t, lang } = useI18n();
  const errText = useErrorText();
  const [action, setAction] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<{ total: number; items: AuditItem[] } | null>(null);
  const [error, setError] = useState('');
  const current = useRef(0);
  useEffect(() => {
    const id = ++current.current;
    api<{ total: number; items: AuditItem[] }>(`/api/superadmin/audit?action=${encodeURIComponent(action)}&page=${page}`)
      .then((r) => id === current.current && setData(r))
      .catch((e) => id === current.current && setError(errText(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [action, page]);
  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3 items-center">
        <Select value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }} className="max-w-[260px]" aria-label={t('Amal turi')}>
          <option value="">{t('Barcha amallar')}</option>
          {AUDIT_GROUPS.map((g) => <option key={g.prefix} value={g.prefix}>{t(g.label)}</option>)}
        </Select>
        <p className="text-xs text-slate-400">{t("Xodimlarning muhim amallari: rol o'zgarishi, nashr, tasdiqlash, sozlamalar, eksport.")}</p>
      </div>
      {error && <Alert tone="red">{error}</Alert>}
      {!data ? <Spinner /> : data.items.length === 0 ? <Card><Empty title={t("Yozuvlar yo'q")} /></Card> : (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-400 text-left">
              <tr><th className="p-3">{t('Vaqt')}</th><th className="p-3">{t('Kim')}</th><th className="p-3">{t('Amal')}</th><th className="p-3">{t('Obyekt')}</th><th className="p-3">{t('Tafsilotlar')}</th></tr>
            </thead>
            <tbody>
              {data.items.map((i) => (
                <tr key={i.id} className="border-t border-slate-50 align-top">
                  <td className="p-3 whitespace-nowrap text-slate-500">{dateTime(i.created_at, lang)}</td>
                  <td className="p-3">
                    {i.actor ? (<><p className="font-semibold">{i.actor.name || i.actor.email}</p><p className="text-xs text-slate-400">{roleLabel(t, i.actor.role)}</p></>) : <span className="text-slate-400">{t('Tizim')}</span>}
                  </td>
                  <td className="p-3"><p className="font-semibold">{auditLabel(t, i.action)}</p><p className="text-xs text-slate-400 font-mono">{i.action}</p></td>
                  <td className="p-3 whitespace-nowrap">{i.target_type ? `${i.target_type}${i.target_id != null ? ` #${i.target_id}` : ''}` : '—'}</td>
                  <td className="p-3 text-xs text-slate-600 max-w-md break-words">{detailText(i.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="p-3 flex items-center justify-between text-xs text-slate-400">
            <span>{t('Jami: {n}', { n: data.total })}</span>
            {pages > 1 && (
              <span className="flex items-center gap-2">
                <Button size="sm" variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)} aria-label={t('Oldingi')}><ChevronLeft className="h-4 w-4" /></Button>
                {page} / {pages}
                <Button size="sm" variant="ghost" disabled={page >= pages} onClick={() => setPage(page + 1)} aria-label={t('Keyingi')}><ChevronRight className="h-4 w-4" /></Button>
              </span>
            )}
          </div>
        </Card>
      )}
    </div>
  );
};

// ---------------------------------------------------------------- Export
async function download(path: string, fallbackName: string) {
  const token = tokenStore.get();
  const res = await fetch(path, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!res.ok) throw new ApiError(res.status, res.status === 403 ? 'forbidden' : `http_${res.status}`);
  const name = /filename="([^"]+)"/.exec(res.headers.get('content-disposition') || '')?.[1] || fallbackName;
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const ExportTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const items = [
    { kind: 'users', title: t('Foydalanuvchilar'), text: t('Email, telefon, ism, rol, tuman, holat, sana.'), personal: true },
    { kind: 'diagnoses', title: t('Tashxislar'), text: t("Sana, tuman, ekin, kasallik, ishonch, natija, dvigatel. Rasmlar va shaxsiy ma'lumot yo'q.") },
    ...(config.pharmacy_enabled ? [{ kind: 'orders', title: t('Buyurtmalar'), text: t('Holat, dorixona, tuman, summalar, komissiya.') }] : []),
  ];
  const run = async (kind: string) => {
    setBusy(kind);
    setError('');
    try {
      await download(`/api/superadmin/export/${kind}.csv`, `korgon-${kind}.csv`);
    } catch (e) {
      setError(errText(e));
    } finally {
      setBusy('');
    }
  };
  return (
    <div className="space-y-4">
      <Alert tone="amber" title={t("Shaxsiy ma'lumotlar")}>{t("Eksport audit jurnaliga yoziladi. Fayllarni xavfsiz saqlang va uchinchi shaxslarga bermang.")}</Alert>
      {error && <Alert tone="red">{error}</Alert>}
      <div className="grid md:grid-cols-3 gap-4">
        {items.map((i) => (
          <Card key={i.kind} className="p-5 flex flex-col gap-3">
            <div className="flex-1">
              <p className="font-black">{i.title}{i.personal && <Badge tone="amber" className="ml-2">{t('Shaxsiy')}</Badge>}</p>
              <p className="text-sm text-slate-500 mt-1">{i.text}</p>
            </div>
            <Button variant="secondary" loading={busy === i.kind} onClick={() => run(i.kind)}><Download className="h-4 w-4" />CSV</Button>
          </Card>
        ))}
      </div>
      <p className="text-xs text-slate-400">{t("CSV fayl Excel'da to'g'ridan-to'g'ri ochiladi (UTF-8).")}</p>
    </div>
  );
};
