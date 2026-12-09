import React, { useEffect, useRef, useState } from 'react';
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { ExternalLink, KeyRound, Mail, ShieldCheck } from 'lucide-react';
import { Alert, Button, Card, Field, Input, useErrorText } from '../components/ui';
import { api, ApiError } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useConfig } from '../lib/config';
import { useI18n } from '../lib/i18n';
import type { User } from '../types';

/** Only same-site paths are allowed as a post-login redirect (no "//host", no backslashes). */
export function safeNext(raw: string | null): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) return '/analyzer';
  return raw;
}

const LoginPage: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const { user, signIn } = useAuth();
  const { dev_mailbox_url: mailbox, registration_open: registrationOpen } = useConfig();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = safeNext(params.get('next'));

  const [step, setStep] = useState<'email' | 'code' | 'consent'>('email');
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [devCode, setDevCode] = useState<string | null>(null);
  const [consents, setConsents] = useState({ external_ai: false, terms: false, training_use: false });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [cooldown, setCooldown] = useState(0);
  const codeRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (cooldown <= 0) return;
    const id = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(id);
  }, [cooldown]);

  if (user) return <Navigate to={user.profile_complete ? next : '/profile?first=1'} replace />;

  const requestCode = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setBusy(true);
    setError('');
    try {
      const r = await api<{ dev_code?: string }>('/api/auth/otp/request', { json: { email: email.trim() } });
      setDevCode(r.dev_code ?? null);
      setStep('code');
      setCooldown(60);
      setTimeout(() => codeRef.current?.focus(), 50);
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  };

  const verify = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setBusy(true);
    setError('');
    const accepted = Object.entries(consents).filter(([, v]) => v).map(([k]) => k);
    try {
      const r = await api<{ token: string; user: User }>('/api/auth/otp/verify', { json: { email: email.trim(), code, consents: accepted } });
      signIn(r.token, r.user);
      navigate(r.user.profile_complete ? next : '/profile?first=1', { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.code === 'consent_required') setStep('consent');
      else setError(errText(err));
    } finally {
      setBusy(false);
    }
  };

  const Check: React.FC<{ k: keyof typeof consents; children: React.ReactNode; optional?: boolean }> = ({ k, children, optional }) => (
    <label className="flex gap-3 items-start p-4 rounded-2xl border border-slate-200 hover:border-emerald-300 cursor-pointer">
      <input type="checkbox" className="mt-1 h-5 w-5 accent-emerald-600" checked={consents[k]} onChange={(e) => setConsents((c) => ({ ...c, [k]: e.target.checked }))} />
      <span className="text-sm text-slate-700 leading-relaxed">
        {children} {optional && <span className="text-slate-400">({t('ixtiyoriy')})</span>}
      </span>
    </label>
  );

  return (
    <div className="max-w-md mx-auto px-4 py-16">
      <Card className="p-8">
        <div className="h-14 w-14 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-6">
          {step === 'email' ? <Mail /> : step === 'code' ? <KeyRound /> : <ShieldCheck />}
        </div>
        <h1 className="text-3xl font-black mb-2">{step === 'consent' ? t("Ro'yxatdan o'tish") : t('Tizimga kirish')}</h1>
        <p className="text-slate-500 mb-6 text-sm">
          {step === 'email' && t('Email manzilingizni kiriting — tasdiqlash kodini xat orqali yuboramiz.')}
          {step === 'code' && t('{email} manziliga yuborilgan 6 xonali kodni kiriting. Xat kelmasa, Spam papkasini tekshiring.', { email: email.trim() })}
          {step === 'consent' && t('Xizmatdan foydalanish uchun quyidagilarga roziligingiz kerak.')}
        </p>

        {error && <div className="mb-4"><Alert tone="red">{error}</Alert></div>}

        {step === 'email' && !registrationOpen && (
          <div className="mb-4"><Alert tone="amber">{t("Yangi ro'yxatdan o'tish vaqtincha yopiq. Mavjud hisob bilan kirishingiz mumkin.")}</Alert></div>
        )}

        {step === 'email' && (
          <form onSubmit={requestCode} className="space-y-4">
            <Field label="Email">
              <Input type="email" inputMode="email" autoComplete="email" placeholder="ism@gmail.com" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={254} />
            </Field>
            <Button type="submit" className="w-full" size="lg" loading={busy}>{t('Kod olish')}</Button>
          </form>
        )}

        {step === 'code' && (
          <form onSubmit={verify} className="space-y-4">
            {devCode && (
              <Alert tone="blue" title={t('Dev rejim')}>
                {t('Kod: {code}', { code: devCode })}
                {mailbox && <a href={mailbox} target="_blank" rel="noopener noreferrer" className="ml-2 inline-flex items-center gap-1 font-bold underline">{t("Xatni ko'rish")}<ExternalLink className="h-3 w-3" /></a>}
              </Alert>
            )}
            <Field label={t('Tasdiqlash kodi')}>
              <Input ref={codeRef} inputMode="numeric" autoComplete="one-time-code" maxLength={6} placeholder="••••••" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} required className="text-center text-2xl tracking-[0.5em] font-black" />
            </Field>
            <Button type="submit" className="w-full" size="lg" loading={busy} disabled={code.length < 6}>{t('Kirish')}</Button>
            <div className="flex justify-between text-sm">
              <button type="button" className="text-slate-500 hover:text-slate-800" onClick={() => { setStep('email'); setCode(''); }}>{t("Emailni o'zgartirish")}</button>
              <button type="button" className="text-emerald-600 font-bold disabled:text-slate-300" disabled={cooldown > 0} onClick={() => requestCode()}>
                {cooldown > 0 ? t('Qayta yuborish ({s})', { s: cooldown }) : t('Qayta yuborish')}
              </button>
            </div>
          </form>
        )}

        {step === 'consent' && (
          <form onSubmit={verify} className="space-y-3">
            <Check k="external_ai">{t("Roziman: rasmlarim tashxis uchun tashqi AI xizmatiga (Google Gemini) yuboriladi. Rasmdan joylashuv (GPS) va boshqa metama'lumotlar olib tashlanadi, ism va email manzilim yuborilmaydi.")}</Check>
            <Check k="terms">{t("Foydalanish shartlariga roziman: AI tashxisi maslahat xarakteriga ega; dorini ishlatishdan oldin yorliqni o'qiyman va agronomga murojaat qilaman.")}</Check>
            <Check k="training_use" optional>{t("Agronom tasdiqlagan rasmlarim Ko'rg'on AI modelini yaxshilash uchun ishlatilishiga roziman.")}</Check>
            <Button type="submit" className="w-full mt-2" size="lg" loading={busy} disabled={!consents.external_ai || !consents.terms}>{t('Davom etish')}</Button>
          </form>
        )}
      </Card>
    </div>
  );
};

export default LoginPage;
