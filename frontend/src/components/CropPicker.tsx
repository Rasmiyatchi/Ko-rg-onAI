// Step 1 of the scanner: the farmer says which crop it is. The engines then answer only among that crop's
// diseases (a smaller closed list is answered more accurately), and the page says honestly what our own model
// can recognise on that crop and what it has not been trained on yet.
import React, { useEffect, useMemo, useState } from 'react';
import { ChevronDown, Cpu, HelpCircle } from 'lucide-react';
import { Alert } from './ui';
import { api } from '../lib/api';
import { useConfig } from '../lib/config';
import { useI18n } from '../lib/i18n';
import type { Crop } from '../types';

const Chip: React.FC<{ selected: boolean; disabled?: boolean; onClick: () => void; children: React.ReactNode; title?: string }> = ({
  selected, disabled, onClick, children, title,
}) => (
  <button
    type="button"
    onClick={onClick}
    disabled={disabled}
    title={title}
    aria-pressed={selected}
    className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl text-sm font-bold border transition-all disabled:opacity-40 disabled:cursor-not-allowed ${
      selected ? 'bg-emerald-600 border-emerald-600 text-white shadow-lg shadow-emerald-600/20' : 'bg-white border-slate-200 text-slate-700 hover:border-emerald-400'
    }`}
  >
    {children}
  </button>
);

export const CropPicker: React.FC<{ value: string | null; onChange: (slug: string | null) => void }> = ({ value, onChange }) => {
  const { t, pick } = useI18n();
  const config = useConfig();
  const [crops, setCrops] = useState<Crop[] | null>(null);
  const [detail, setDetail] = useState<Crop | null>(null);
  const [showOthers, setShowOthers] = useState(false);
  const known = config.model?.crops || {};
  const canOther = config.gemini_available || config.engine === 'mock';

  useEffect(() => {
    api<Crop[]>('/api/crops').then(setCrops).catch(() => setCrops([]));
  }, []);
  useEffect(() => {
    if (!value) return setDetail(null);
    let alive = true;
    api<Crop>(`/api/crops/${value}`).then((c) => alive && setDetail(c)).catch(() => alive && setDetail(null));
    return () => {
      alive = false;
    };
  }, [value]);

  const byName = (a: Crop, b: Crop) => pick(a, 'name').localeCompare(pick(b, 'name'));
  const modelCrops = useMemo(() => (crops || []).filter((c) => known[c.slug]).sort(byName), [crops, known]); // eslint-disable-line react-hooks/exhaustive-deps
  const otherCrops = useMemo(() => (crops || []).filter((c) => !known[c.slug]).sort(byName), [crops, known]); // eslint-disable-line react-hooks/exhaustive-deps
  const selectedIsOther = !!value && !known[value];

  useEffect(() => {
    if (selectedIsOther) setShowOthers(true);
  }, [selectedIsOther]);

  const knownIds = new Set(value ? known[value] || [] : []);
  const knownDiseases = (detail?.diseases || []).filter((d) => knownIds.has(d.slug));
  const notTrained = (detail?.diseases || []).filter((d) => !knownIds.has(d.slug) && !d.is_healthy);
  const label = (d: { name_uz: string; name_ru: string | null; is_healthy: boolean }) => (d.is_healthy ? t("Sog'lom") : pick(d, 'name'));

  return (
    <section className="mb-8">
      <h2 className="text-lg font-black mb-1">{t('1. Ekinni tanlang')}</h2>
      <p className="text-sm text-slate-500 mb-4">
        {t("Ekinni tanlasangiz, AI faqat shu ekin kasalliklari orasidan qidiradi — natija aniqroq bo'ladi.")}
      </p>

      {config.model && modelCrops.length > 0 && (
        <>
          <p className="text-xs font-black uppercase tracking-wide text-emerald-700 mb-2 inline-flex items-center gap-1.5">
            <Cpu className="h-4 w-4" aria-hidden /> {t("O'z modelimiz taniydi (v{v})", { v: config.model.version })}
          </p>
          <div className="flex flex-wrap gap-2 mb-4">
            {modelCrops.map((c) => (
              <Chip key={c.slug} selected={value === c.slug} onClick={() => onChange(c.slug)}>
                {pick(c, 'name')}
                <span className={`text-[11px] px-1.5 py-0.5 rounded-md ${value === c.slug ? 'bg-white/20' : 'bg-emerald-50 text-emerald-700'}`}>
                  {t('{n} ta holat', { n: known[c.slug].length })}
                </span>
              </Chip>
            ))}
          </div>
        </>
      )}

      <div className="flex flex-wrap gap-2 items-center">
        <Chip selected={value === null} onClick={() => onChange(null)}>
          <HelpCircle className="h-4 w-4" aria-hidden /> {t("Bilmayman / boshqa")}
        </Chip>
        {otherCrops.length > 0 && (
          <button type="button" onClick={() => setShowOthers((v) => !v)} aria-expanded={showOthers}
            className="inline-flex items-center gap-1 px-3 py-2 text-sm font-bold text-slate-500 hover:text-slate-800">
            {t('Boshqa ekinlar ({n})', { n: otherCrops.length })}
            <ChevronDown className={`h-4 w-4 transition-transform ${showOthers ? 'rotate-180' : ''}`} aria-hidden />
          </button>
        )}
      </div>

      {showOthers && otherCrops.length > 0 && (
        <div className="mt-3 p-4 rounded-2xl bg-slate-50 border border-slate-100">
          <p className="text-xs text-slate-500 mb-3">
            {canOther
              ? t("Bu ekinlarni o'z modelimiz hali bilmaydi — ular Gemini orqali tekshiriladi.")
              : t("Bu ekinlarni o'z modelimiz hali bilmaydi, Gemini esa sozlanmagan (.env: GEMINI_API_KEY) — hozircha tahlil qilib bo'lmaydi.")}
          </p>
          <div className="flex flex-wrap gap-2">
            {otherCrops.map((c) => (
              <Chip key={c.slug} selected={value === c.slug} disabled={!canOther} onClick={() => onChange(c.slug)}>
                {pick(c, 'name')}
              </Chip>
            ))}
          </div>
        </div>
      )}

      {value && detail && (
        <div className="mt-4">
          {knownDiseases.length > 0 ? (
            <Alert tone="emerald" title={t("Model {crop} bo'yicha taniydi:", { crop: pick(detail, 'name') })}>
              <p>{knownDiseases.map(label).join(' · ')}</p>
              {notTrained.length > 0 && (
                <p className="mt-1 text-xs">
                  {t("Hali o'rgatilmagan: {list}. Bunday rasm noaniq chiqadi yoki agronomga yuboriladi.", {
                    list: notTrained.map(label).join(', '),
                  })}
                </p>
              )}
            </Alert>
          ) : (
            <Alert tone={canOther ? 'blue' : 'amber'}>
              {canOther
                ? t("{crop} o'z modelimizda hali yo'q — tahlil Gemini orqali bo'ladi.", { crop: pick(detail, 'name') })
                : t("{crop} o'z modelimizda hali yo'q va Gemini sozlanmagan — tahlil ishlamaydi.", { crop: pick(detail, 'name') })}
            </Alert>
          )}
        </div>
      )}
    </section>
  );
};

/** True when the chosen crop cannot be analysed at all (not in our model and no Gemini). */
export function cropUnsupported(value: string | null, config: ReturnType<typeof useConfig>): boolean {
  return !!value && !(config.model?.crops || {})[value] && !config.gemini_available && config.engine !== 'mock';
}
