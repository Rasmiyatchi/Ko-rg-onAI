import React, { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, ImageIcon, Info, Sparkles, Trash2, Upload } from 'lucide-react';
import { CropPicker, cropUnsupported } from '../components/CropPicker';
import { Alert, Button, Page, useErrorText } from '../components/ui';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useConfig } from '../lib/config';
import { useI18n } from '../lib/i18n';
import { prepareImage } from '../lib/image';

const SAMPLES = [
  { url: '/demo-samples/potato-blight.jpg', label: 'Kartoshka' },
  { url: '/demo-samples/grape-mildew.jpg', label: 'Uzum' },
  { url: '/demo-samples/apple-scab.jpg', label: 'Olma' },
  { url: '/demo-samples/healthy-leaf.jpg', label: "Sog'lom barg" },
];

interface Picked { file: File; preview: string }

const LAST_CROP_KEY = 'korgon_last_crop'; // per-browser convenience only

const AnalyzerPage: React.FC = () => {
  const { t, tx } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const { user } = useAuth();
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);
  const camRef = useRef<HTMLInputElement>(null);
  const [picked, setPicked] = useState<Picked[]>([]);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [crop, setCropState] = useState<string | null>(() => {
    try {
      return localStorage.getItem(LAST_CROP_KEY) || null;
    } catch {
      return null;
    }
  });
  const setCrop = (slug: string | null) => {
    setCropState(slug);
    try {
      if (slug) localStorage.setItem(LAST_CROP_KEY, slug);
      else localStorage.removeItem(LAST_CROP_KEY);
    } catch {
      /* storage unavailable: the choice lives for this page view only */
    }
  };
  const unsupported = cropUnsupported(crop, config);
  const max = config.limits.max_images;

  const add = (files: FileList | File[]) => {
    setError('');
    const list = Array.from(files).filter((f) => f.type.startsWith('image/'));
    if (!list.length) return setError(t('Fayl rasm emas yoki buzilgan.'));
    setPicked((prev) => [...prev, ...list.map((file) => ({ file, preview: URL.createObjectURL(file) }))].slice(0, max));
  };

  const addSample = async (url: string) => {
    const blob = await (await fetch(url)).blob();
    add([new File([blob], url.split('/').pop() || 'sample.jpg', { type: blob.type || 'image/jpeg' })]);
  };

  const submit = async () => {
    if (!picked.length) return;
    setBusy(true);
    setError('');
    try {
      const form = new FormData();
      for (const p of picked) form.append('images', await prepareImage(p.file));
      if (user?.district) form.append('district', user.district);
      if (crop) form.append('crop', crop);
      const r = await api<{ id: number }>('/api/diagnoses', { form });
      navigate(`/diagnoses/${r.id}`);
    } catch (err) {
      setError(errText(err));
      setBusy(false);
    }
  };

  return (
    <Page>
      <div className="text-center mb-10">
        <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-emerald-50 text-emerald-700 text-xs font-black uppercase tracking-wider mb-4">
          <Sparkles className="h-4 w-4" /> {t('AI Skaner')}
        </span>
        <h1 className="text-4xl md:text-5xl font-black tracking-tight">{t("O'simlik rasmini yuklang")}</h1>
        <p className="text-slate-500 mt-3 max-w-xl mx-auto">{t("Bitta o'simlikning 1–{n} ta tiniq rasmini tanlang: kasallangan barg yaqindan, yaxshi yorug'likda.", { n: max })}</p>
      </div>

      {!config.engine_available && (
        <div className="mb-6"><Alert tone="red" title={t('AI xizmati sozlanmagan')}>{t(".env faylida GEMINI_API_KEY va GEMINI_MODEL ni to'ldiring, so'ng backendni qayta ishga tushiring.")}</Alert></div>
      )}
      {error && <div className="mb-6"><Alert tone="red">{error}</Alert></div>}

      <CropPicker value={crop} onChange={setCrop} />

      <h2 className="text-lg font-black mb-3">{t('2. Rasmni yuklang')}</h2>
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); add(e.dataTransfer.files); }}
        className={`border-2 border-dashed rounded-[2rem] p-8 md:p-12 text-center transition-all ${drag ? 'border-emerald-500 bg-emerald-50' : 'border-slate-300 bg-white'}`}
      >
        <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={(e) => e.target.files && add(e.target.files)} />
        <input ref={camRef} type="file" accept="image/*" capture="environment" hidden onChange={(e) => e.target.files && add(e.target.files)} />
        {picked.length === 0 ? (
          <>
            <div className="mx-auto mb-5 h-20 w-20 rounded-3xl bg-emerald-600 text-white flex items-center justify-center shadow-xl shadow-emerald-600/30"><Upload className="h-9 w-9" /></div>
            <h3 className="text-xl font-black mb-1">{t('Rasmni bu yerga tashlang')}</h3>
            <p className="text-slate-500 text-sm mb-6">{t('yoki quyidagi tugmalardan foydalaning')}</p>
          </>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3 mb-6">
            {picked.map((p, i) => (
              <div key={p.preview} className="relative aspect-square rounded-2xl overflow-hidden bg-slate-100 group">
                <img src={p.preview} alt="" className="w-full h-full object-cover" />
                <button onClick={() => setPicked(picked.filter((_, j) => j !== i))} className="absolute top-2 right-2 p-1.5 rounded-lg bg-white/90 text-red-600 shadow" aria-label="remove"><Trash2 className="h-4 w-4" /></button>
              </div>
            ))}
          </div>
        )}
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Button variant="secondary" onClick={() => fileRef.current?.click()} disabled={picked.length >= max}><ImageIcon className="h-4 w-4" />{t('Faylni tanlash')}</Button>
          <Button variant="secondary" onClick={() => camRef.current?.click()} disabled={picked.length >= max}><Camera className="h-4 w-4" />{t('Kamera')}</Button>
          {picked.length > 0 && <Button size="lg" onClick={submit} loading={busy} disabled={!config.engine_available || unsupported}>{t('Tahlil qilish')}</Button>}
        </div>
      </div>

      <div className="mt-8 grid md:grid-cols-2 gap-6">
        <div className="bg-sky-50 border border-sky-100 rounded-3xl p-6 flex gap-4">
          <Info className="h-6 w-6 text-sky-600 shrink-0" />
          <div className="text-sm text-sky-900 space-y-1">
            <p className="font-black">{t('Yaxshi natija uchun')}</p>
            <p>{t("Kasallangan bargni yaqindan, kunduzgi yorug'likda, fokusda suratga oling. Bitta tahlilda faqat bitta o'simlik bo'lsin.")}</p>
            <p>{t("Rasmdan joylashuv (GPS) ma'lumotlari olib tashlanadi.")}</p>
          </div>
        </div>
        <div className="bg-white border border-slate-100 rounded-3xl p-6">
          <p className="font-black text-sm mb-1">{t('Namuna rasm bilan sinab ko\'ring')}</p>
          <p className="text-xs text-slate-400 mb-3">{t("Bu rasmlar AI yordamida yaratilgan — haqiqiy dala rasmlari emas.")}</p>
          <div className="grid grid-cols-4 gap-2">
            {SAMPLES.map((s) => (
              <button key={s.url} onClick={() => addSample(s.url)} className="rounded-xl overflow-hidden border border-slate-100 hover:ring-2 hover:ring-emerald-400 text-left">
                <img src={s.url} alt={s.label} className="aspect-square object-cover w-full" loading="lazy" />
                <span className="block text-[10px] font-bold text-slate-600 px-1.5 py-1 truncate">{tx(s.label)}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </Page>
  );
};

export default AnalyzerPage;
