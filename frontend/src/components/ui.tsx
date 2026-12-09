import React, { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { ApiError, fetchBlobUrl } from '../lib/api';
import { useI18n } from '../lib/i18n';

type Tone = 'emerald' | 'amber' | 'red' | 'slate' | 'blue' | 'violet';
const toneCls: Record<Tone, string> = {
  emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  amber: 'bg-amber-50 text-amber-700 border-amber-200',
  red: 'bg-red-50 text-red-700 border-red-200',
  slate: 'bg-slate-100 text-slate-700 border-slate-200',
  blue: 'bg-sky-50 text-sky-700 border-sky-200',
  violet: 'bg-violet-50 text-violet-700 border-violet-200',
};

export const Badge: React.FC<{ tone?: Tone; children: React.ReactNode; className?: string }> = ({ tone = 'slate', children, className = '' }) => (
  <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[11px] font-bold uppercase tracking-wide ${toneCls[tone]} ${className}`}>{children}</span>
);

type BtnVariant = 'primary' | 'secondary' | 'danger' | 'ghost' | 'dark';
const btnCls: Record<BtnVariant, string> = {
  primary: 'bg-emerald-600 text-white hover:bg-emerald-700 shadow-lg shadow-emerald-600/20',
  secondary: 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50',
  danger: 'bg-red-600 text-white hover:bg-red-700',
  ghost: 'text-slate-600 hover:bg-slate-100',
  dark: 'bg-slate-900 text-white hover:bg-slate-800',
};

export const Button: React.FC<React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: BtnVariant; size?: 'sm' | 'md' | 'lg'; loading?: boolean }> = ({
  variant = 'primary', size = 'md', loading, className = '', children, disabled, ...rest
}) => {
  const sz = size === 'sm' ? 'px-3 py-1.5 text-xs rounded-lg' : size === 'lg' ? 'px-7 py-4 text-base rounded-2xl' : 'px-5 py-2.5 text-sm rounded-xl';
  return (
    <button
      {...rest}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 font-bold transition-all disabled:opacity-50 disabled:cursor-not-allowed ${sz} ${btnCls[variant]} ${className}`}
    >
      {loading && <span className="h-4 w-4 rounded-full border-2 border-current border-t-transparent animate-spin" />}
      {children}
    </button>
  );
};

export const Card: React.FC<{ className?: string; children: React.ReactNode }> = ({ className = '', children }) => (
  <div className={`bg-white rounded-3xl border border-slate-100 shadow-sm ${className}`}>{children}</div>
);

export const Spinner: React.FC<{ className?: string }> = ({ className = '' }) => (
  <div className={`flex justify-center py-16 ${className}`}>
    <div className="h-10 w-10 rounded-full border-4 border-emerald-200 border-t-emerald-600 animate-spin" />
  </div>
);

export const Empty: React.FC<{ icon?: React.ReactNode; title: string; text?: string; action?: React.ReactNode }> = ({ icon, title, text, action }) => (
  <div className="text-center py-16 px-6">
    {icon && <div className="mx-auto mb-4 h-14 w-14 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center">{icon}</div>}
    <h3 className="text-lg font-black text-slate-800">{title}</h3>
    {text && <p className="text-slate-500 mt-1 max-w-md mx-auto">{text}</p>}
    {action && <div className="mt-5">{action}</div>}
  </div>
);

export const PageHeader: React.FC<{ eyebrow?: string; title: React.ReactNode; subtitle?: string; actions?: React.ReactNode }> = ({ eyebrow, title, subtitle, actions }) => (
  <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
    <div>
      {eyebrow && <span className="inline-block text-[11px] font-black uppercase tracking-[0.2em] text-emerald-600 mb-2">{eyebrow}</span>}
      <h1 className="text-3xl md:text-4xl font-black text-slate-900 tracking-tight">{title}</h1>
      {subtitle && <p className="text-slate-500 mt-2 max-w-2xl">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
  </div>
);

export const Page: React.FC<{ children: React.ReactNode; wide?: boolean }> = ({ children, wide }) => (
  <div className={`${wide ? 'max-w-7xl' : 'max-w-5xl'} mx-auto px-4 sm:px-6 py-10 md:py-14`}>{children}</div>
);

export const Field: React.FC<{ label: string; hint?: string; children: React.ReactNode; className?: string }> = ({ label, hint, children, className = '' }) => (
  <label className={`block ${className}`}>
    <span className="block text-xs font-bold uppercase tracking-wide text-slate-500 mb-1.5">{label}</span>
    {children}
    {hint && <span className="block text-xs text-slate-400 mt-1">{hint}</span>}
  </label>
);

const inputCls = 'w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition';
export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>((p, ref) => (
  <input ref={ref} {...p} className={`${inputCls} ${p.className || ''}`} />
));
export const Textarea: React.FC<React.TextareaHTMLAttributes<HTMLTextAreaElement>> = (p) => (
  <textarea rows={3} {...p} className={`${inputCls} ${p.className || ''}`} />
);
export const Select: React.FC<React.SelectHTMLAttributes<HTMLSelectElement>> = ({ children, ...p }) => (
  <select {...p} className={`${inputCls} ${p.className || ''}`}>{children}</select>
);

export const Alert: React.FC<{ tone?: Tone; title?: string; children?: React.ReactNode; icon?: React.ReactNode }> = ({ tone = 'amber', title, children, icon }) => (
  <div className={`rounded-2xl border p-4 flex gap-3 ${toneCls[tone]}`}>
    {icon && <div className="shrink-0 mt-0.5">{icon}</div>}
    <div className="text-sm">
      {title && <p className="font-black mb-0.5">{title}</p>}
      {children}
    </div>
  </div>
);

export const Modal: React.FC<{ open: boolean; onClose: () => void; title: string; children: React.ReactNode; wide?: boolean }> = ({ open, onClose, title, children, wide }) => {
  useEffect(() => {
    if (!open) return;
    const h = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[100] bg-slate-900/50 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        className={`bg-white w-full ${wide ? 'sm:max-w-3xl' : 'sm:max-w-lg'} max-h-[92vh] overflow-y-auto rounded-t-3xl sm:rounded-3xl shadow-2xl`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 bg-white/95 backdrop-blur border-b border-slate-100 px-6 py-4 flex items-center justify-between">
          <h3 className="font-black text-lg text-slate-900">{title}</h3>
          <button onClick={onClose} className="p-2 rounded-xl hover:bg-slate-100" aria-label="close"><X className="h-5 w-5" /></button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
};

export const Tabs: React.FC<{ tabs: { id: string; label: string; count?: number | null }[]; value: string; onChange: (id: string) => void }> = ({ tabs, value, onChange }) => (
  <div className="flex gap-2 overflow-x-auto pb-2 mb-6 -mx-1 px-1">
    {tabs.map((tb) => (
      <button
        key={tb.id}
        onClick={() => onChange(tb.id)}
        className={`px-5 py-2.5 rounded-xl font-bold text-sm whitespace-nowrap transition-all ${value === tb.id ? 'bg-slate-900 text-white shadow-lg' : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'}`}
      >
        {tb.label}
        {tb.count ? <span className={`ml-2 px-1.5 py-0.5 rounded-md text-[10px] ${value === tb.id ? 'bg-white/20' : 'bg-emerald-100 text-emerald-700'}`}>{tb.count}</span> : null}
      </button>
    ))}
  </div>
);

export const ConfidenceBar: React.FC<{ value: number; tone?: 'emerald' | 'amber' | 'red' | 'slate' }> = ({ value, tone = 'emerald' }) => {
  const color = { emerald: 'bg-emerald-500', amber: 'bg-amber-500', red: 'bg-red-500', slate: 'bg-slate-400' }[tone];
  return (
    <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
      <div className={`h-full rounded-full ${color} transition-all duration-700`} style={{ width: `${Math.round(Math.max(0, Math.min(1, value)) * 100)}%` }} />
    </div>
  );
};

/** <img> for endpoints that require the Authorization header. */
export const AuthImage: React.FC<{ src: string; alt: string; className?: string }> = ({ src, alt, className }) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let revoked = false;
    let current: string | null = null;
    fetchBlobUrl(src).then((u) => {
      if (revoked) URL.revokeObjectURL(u);
      else {
        current = u;
        setUrl(u);
      }
    }).catch(() => setUrl(null));
    return () => {
      revoked = true;
      if (current) URL.revokeObjectURL(current);
    };
  }, [src]);
  return url ? <img src={url} alt={alt} className={className} /> : <div className={`bg-slate-100 animate-pulse ${className || ''}`} />;
};

export function useErrorText() {
  const { t } = useI18n();
  return (err: unknown): string => {
    const code = err instanceof ApiError ? err.code : 'generic';
    const extra = err instanceof ApiError ? err.extra : {};
    const map: Record<string, string> = {
      network: t("Server bilan aloqa yo'q. Internetni tekshiring."),
      unauthorized: t('Iltimos, tizimga qayta kiring.'),
      forbidden: t("Bu amal uchun ruxsat yo'q."),
      not_found: t('Topilmadi.'),
      rate_limited: t("Juda ko'p so'rov. {s} soniyadan keyin urinib ko'ring.", { s: extra.retry_after ?? 60 }),
      invalid_phone: t("Telefon raqam noto'g'ri. Masalan: 90 123 45 67"),
      invalid_email: t("Email manzil noto'g'ri. Masalan: ism@gmail.com"),
      email_send_failed: t("Xat yuborilmadi. Birozdan keyin qayta urinib ko'ring."),
      phone_required: t('Yetkazib berish uchun telefon raqamingizni kiriting.'),
      otp_expired: t("Kod muddati tugagan. Yangi kod so'rang."),
      otp_invalid: t("Kod noto'g'ri."),
      otp_too_many_attempts: t("Urinishlar ko'p bo'ldi. Yangi kod so'rang."),
      consent_required: t('Davom etish uchun rozilik kerak.'),
      user_blocked: t('Hisobingiz bloklangan. Administratorga murojaat qiling.'),
      too_large: t('Rasm hajmi juda katta (maks. 10 MB).'),
      not_image: t('Fayl rasm emas yoki buzilgan.'),
      unsupported_format: t("Bu rasm formati qo'llab-quvvatlanmaydi. JPG yoki PNG yuklang."),
      too_many_images: t("Rasmlar soni ko'p (maks. {n}).", { n: extra.max ?? 5 }),
      no_images: t('Kamida bitta rasm tanlang.'),
      busy: t("Hozir band, bir necha daqiqadan keyin urinib ko'ring."),
      chat_unavailable: t('AI Agronom hozircha sozlanmagan.'),
      chat_failed: t("AI javob bera olmadi. Qayta urinib ko'ring."),
      pharmacy_unavailable: t('Dorixona hozir buyurtma qabul qilmaydi.'),
      pharmacy_not_verified: t("Dorixona tasdiqlanmagan — buyurtma qabul qilib bo'lmaydi."),
      insufficient_stock: t("Omborda yetarli mahsulot yo'q."),
      district_not_served: t('Bu dorixona sizning tumaningizga yetkazmaydi.'),
      below_min_order: t('Minimal buyurtma summasidan kam.'),
      address_required: t('Yetkazish manzilini kiriting.'),
      payment_method_unavailable: t("Hozircha faqat naqd to'lov (yetkazilganda)."),
      invalid_transition: t("Bu holatda bunday amal mumkin emas."),
      registry_no_required: t("Davlat ro'yxati raqami majburiy."),
      dosage_required: t('Yorliqdagi doza majburiy.'),
      product_name_required: t('Vosita nomi majburiy.'),
      title_required: t('Sarlavha majburiy.'),
      symptoms_required: t('Nashr qilish uchun belgilar (simptomlar) kerak.'),
      slug_exists: t('Bu identifikator band.'),
      invalid_slug: t("Identifikator faqat lotin kichik harf, raqam va '-' dan iborat bo'lsin."),
      already_applied: t('Siz allaqachon ariza topshirgansiz.'),
      documents_missing: t('Majburiy hujjatlar yuklanmagan.'),
      license_expired: t('Litsenziya muddati tugagan.'),
      invalid_document_type: t("Hujjat PDF, JPG yoki PNG bo'lishi kerak."),
      document_too_large: t('Hujjat hajmi juda katta.'),
      csv_columns_required: t('CSV ustunlari: name, registry_no, price, qty'),
      not_delivered_yet: t('Buyurtma hali yetkazilmagan.'),
      already_reviewed: t('Siz allaqachon baho bergansiz.'),
      cannot_demote_self: t("O'zingizni admin rolidan chiqara olmaysiz."),
      registration_closed: t("Yangi ro'yxatdan o'tish vaqtincha yopiq. Mavjud hisob bilan kiring."),
      superadmin_required: t("Adminlarni faqat super admin boshqaradi."),
      email_exists: t("Bu email bilan foydalanuvchi allaqachon bor."),
      invalid_role: t("Rol noto'g'ri."),
      chat_disabled: t("AI Agronom vaqtincha o'chirilgan."),
      invalid_period: t("Davr noto'g'ri: boshlanish sanasi tugashdan keyin."),
      unknown_setting: t("Noma'lum sozlama."),
      invalid_value: t("Qiymat noto'g'ri."),
      out_of_range: t("Qiymat ruxsat etilgan oraliqdan tashqarida."),
      too_long: t("Matn juda uzun."),
      invalid_crop: t("Bunday ekin ro'yxatda yo'q."),
      validation: t("Ma'lumotlar to'liq yoki to'g'ri emas."),
      unknown_product: t("Mahsulot topilmadi."),
      registry_no_exists: t("Bu ro'yxat raqami bilan mahsulot bor."),
    };
    return map[code] || t("Xatolik yuz berdi. Qayta urinib ko'ring.");
  };
}
