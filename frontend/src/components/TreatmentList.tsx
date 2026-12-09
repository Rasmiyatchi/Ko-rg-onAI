import React, { useState } from 'react';
import { AlertTriangle, FlaskConical, Leaf, ShoppingCart, Sprout } from 'lucide-react';
import { useConfig } from '../lib/config';
import { useI18n } from '../lib/i18n';
import type { Treatment } from '../types';
import { Alert, Badge, Button } from './ui';
import { TreatmentBuyModal } from './Checkout';

const icons = { agrotechnical: Sprout, biological: Leaf, chemical: FlaskConical };

/** Approved treatments only (the backend never sends anything else). Rule 10.4: warning on every recommendation. */
const TreatmentList: React.FC<{ treatments: Treatment[]; state: 'ready' | 'not_prepared' | null | undefined; diagnosisId?: number }> = ({ treatments, state, diagnosisId }) => {
  const { t, lang, tx } = useI18n();
  const { pharmacy_enabled } = useConfig();
  const [buying, setBuying] = useState<Treatment | null>(null);
  const loc = (uz: string | null, ru: string | null) => (lang === 'ru' && ru ? ru : tx(uz));
  const methodLabel = { agrotechnical: t('Agrotexnik'), biological: t('Biologik'), chemical: t('Kimyoviy') };

  if (state === 'not_prepared' || treatments.length === 0) {
    return <Alert tone="amber" icon={<AlertTriangle className="h-5 w-5" />} title={t('Tavsiya hali tayyorlanmagan')}>{t('Agronomga murojaat qiling.')}</Alert>;
  }
  return (
    <div className="space-y-3">
      <Alert tone="red" icon={<AlertTriangle className="h-5 w-5" />}>
        <span className="font-bold">{t("Dorini ishlatishdan oldin yorliqni o'qing va agronomga murojaat qiling.")}</span>
      </Alert>
      {treatments.map((tr) => {
        const Icon = icons[tr.method];
        return (
          <div key={tr.id} className="rounded-2xl border border-slate-100 bg-white p-5">
            <div className="flex items-start gap-3">
              <div className={`h-10 w-10 shrink-0 rounded-xl flex items-center justify-center ${tr.method === 'chemical' ? 'bg-red-50 text-red-600' : 'bg-emerald-50 text-emerald-600'}`}><Icon className="h-5 w-5" /></div>
              <div className="flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <Badge tone={tr.method === 'chemical' ? 'red' : tr.method === 'biological' ? 'blue' : 'emerald'}>{methodLabel[tr.method]}</Badge>
                  {tr.applicable_to !== 'both' && <Badge tone="slate">{tr.applicable_to === 'farm' ? t("Fermer xo'jaligi uchun") : t('Tomorqa uchun')}</Badge>}
                </div>
                <h4 className="font-black text-slate-900">{loc(tr.title_uz, tr.title_ru)}</h4>
                {tr.description_uz && <p className="text-sm text-slate-600 mt-1">{loc(tr.description_uz, tr.description_ru)}</p>}
                {tr.method !== 'agrotechnical' && tr.product_name && (
                  <dl className="mt-3 grid sm:grid-cols-2 gap-x-6 gap-y-2 text-sm">
                    <div><dt className="text-xs uppercase font-bold text-slate-400">{t('Vosita')}</dt><dd className="font-semibold">{tr.product_name}</dd></div>
                    {tr.active_substance && <div><dt className="text-xs uppercase font-bold text-slate-400">{t("Ta'sir qiluvchi modda")}</dt><dd>{tr.active_substance}</dd></div>}
                    {tr.registry_no && <div><dt className="text-xs uppercase font-bold text-slate-400">{t("Davlat ro'yxati raqami")}</dt><dd className="font-mono">{tr.registry_no}</dd></div>}
                    {tr.dosage && <div><dt className="text-xs uppercase font-bold text-slate-400">{t('Yorliqdagi doza')}</dt><dd>{tr.dosage}</dd></div>}
                    {tr.application && <div className="sm:col-span-2"><dt className="text-xs uppercase font-bold text-slate-400">{t("Qo'llash tartibi")}</dt><dd>{tr.application}</dd></div>}
                    {tr.precautions && <div className="sm:col-span-2"><dt className="text-xs uppercase font-bold text-slate-400">{t('Ehtiyot choralari')}</dt><dd>{tr.precautions}</dd></div>}
                  </dl>
                )}
                {pharmacy_enabled && tr.method !== 'agrotechnical' && tr.registry_no && (
                  <Button size="sm" className="mt-4 no-print" onClick={() => setBuying(tr)}><ShoppingCart className="h-4 w-4" />{t('Sotib olish')}</Button>
                )}
              </div>
            </div>
          </div>
        );
      })}
      {buying && <TreatmentBuyModal treatment={buying} diagnosisId={diagnosisId} onClose={() => setBuying(null)} />}
    </div>
  );
};

export default TreatmentList;
