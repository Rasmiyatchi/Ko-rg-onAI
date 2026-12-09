import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ShieldCheck } from 'lucide-react';
import { Alert, Badge, Card, Page, PageHeader, Spinner } from '../components/ui';
import { api, ApiError } from '../lib/api';
import { useI18n } from '../lib/i18n';
import type { Crop } from '../types';

export const riskTone = (r: string) => (r === 'high' ? 'red' : r === 'medium' ? 'amber' : 'emerald') as 'red' | 'amber' | 'emerald';

const CropPage: React.FC = () => {
  const { crop: slug } = useParams();
  const { t, pick } = useI18n();
  const [crop, setCrop] = useState<Crop | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    api<Crop>(`/api/crops/${slug}`).then(setCrop).catch((e) => e instanceof ApiError && setMissing(true));
  }, [slug]);

  if (missing) return <Page><Alert tone="amber">{t('Topilmadi.')}</Alert></Page>;
  if (!crop) return <Spinner />;
  const risk = { high: t('Yuqori xavf'), medium: t("O'rtacha xavf"), low: t('Past xavf') };
  return (
    <Page>
      <Link to="/encyclopedia" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{t('Ensiklopediya')}</Link>
      <PageHeader title={pick(crop, 'name')} subtitle={pick(crop, 'description') || undefined} />
      <div className="grid md:grid-cols-2 gap-4">
        {(crop.diseases || []).map((d) => (
          <Link key={d.slug} to={`/disease/${d.slug}`}>
            <Card className="p-5 h-full hover:shadow-lg hover:border-emerald-200 transition-all">
              {d.is_healthy ? (
                <div className="flex items-center gap-3"><ShieldCheck className="text-emerald-600" /><span className="font-black">{t("Sog'lom o'simlik belgilari")}</span></div>
              ) : (
                <>
                  <div className="flex justify-between gap-2 mb-1">
                    <h3 className="font-black text-lg">{pick(d, 'name')}</h3>
                    <Badge tone={riskTone(d.risk_level)}>{risk[d.risk_level]}</Badge>
                  </div>
                  {d.scientific_name && <p className="text-xs italic text-slate-400">{d.scientific_name}</p>}
                  {d.kind !== 'disease' && <Badge tone="violet" className="mt-2">{({ pest: t('Zararkunanda'), virus: t('Virus'), parasite: t("Parazit o'simlik"), disorder: t('Fiziologik buzilish') } as Record<string, string>)[d.kind] || d.kind}</Badge>}
                </>
              )}
            </Card>
          </Link>
        ))}
      </div>
    </Page>
  );
};

export default CropPage;
