import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CalendarDays, Microscope, Search } from 'lucide-react';
import TreatmentList from '../components/TreatmentList';
import { Alert, Badge, Card, Page, Spinner } from '../components/ui';
import { api } from '../lib/api';
import { useI18n } from '../lib/i18n';
import type { Disease } from '../types';
import { riskTone } from './CropPage';

const DiseasePage: React.FC = () => {
  const { slug } = useParams();
  const { t, pick } = useI18n();
  const [d, setD] = useState<Disease | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    setD(null);
    api<Disease>(`/api/diseases/${slug}`).then(setD).catch(() => setMissing(true));
  }, [slug]);

  if (missing) return <Page><Alert tone="amber">{t('Topilmadi.')}</Alert></Page>;
  if (!d) return <Spinner />;
  const risk = { high: t('Yuqori xavf'), medium: t("O'rtacha xavf"), low: t('Past xavf') };
  const Section: React.FC<{ icon: React.ReactNode; title: string; text: string }> = ({ icon, title, text }) =>
    text ? (
      <div className="flex gap-4">
        <div className="h-10 w-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">{icon}</div>
        <div><h3 className="font-black mb-1">{title}</h3><p className="text-slate-600 leading-relaxed">{text}</p></div>
      </div>
    ) : null;

  return (
    <Page>
      <Link to={d.crop ? `/encyclopedia/${d.crop.slug}` : '/encyclopedia'} className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{pick(d.crop, 'name')}</Link>
      <Card className="p-6 md:p-10 mb-6">
        <div className="flex flex-wrap gap-2 mb-3">
          <Badge>{pick(d.crop, 'name')}</Badge>
          {!d.is_healthy && <Badge tone={riskTone(d.risk_level)}>{risk[d.risk_level]}</Badge>}
        </div>
        <h1 className="text-3xl md:text-5xl font-black tracking-tight">{d.is_healthy ? t("Sog'lom o'simlik") : pick(d, 'name')}</h1>
        {d.scientific_name && <p className="italic text-slate-400 mt-2">{d.scientific_name}{d.name_en ? ` · ${d.name_en}` : ''}</p>}
        <div className="mt-8 space-y-6">
          <Section icon={<Search className="h-5 w-5" />} title={t('Belgilari')} text={pick(d, 'symptoms')} />
          <Section icon={<Microscope className="h-5 w-5" />} title={t('Sabablari')} text={pick(d, 'causes')} />
          <Section icon={<CalendarDays className="h-5 w-5" />} title={t('Mavsum')} text={pick(d, 'season')} />
        </div>
        {(d.similar_diseases || []).length > 0 && (
          <div className="mt-8">
            <p className="text-xs font-black uppercase tracking-wider text-slate-400 mb-2">{t("O'xshash kasalliklar")}</p>
            <div className="flex flex-wrap gap-2">
              {d.similar_diseases!.map((s) => <Link key={s.slug} to={`/disease/${s.slug}`} className="px-3 py-1.5 rounded-xl bg-slate-100 text-sm font-bold hover:bg-emerald-50">{pick(s, 'name')}</Link>)}
            </div>
          </div>
        )}
      </Card>
      {!d.is_healthy && (
        <Card className="p-6 md:p-10">
          <h2 className="text-2xl font-black mb-4">{t('Tavsiyalar')}</h2>
          <TreatmentList treatments={d.treatments || []} state={d.treatment_state} />
        </Card>
      )}
    </Page>
  );
};

export default DiseasePage;
