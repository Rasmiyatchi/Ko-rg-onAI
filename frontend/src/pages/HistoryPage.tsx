import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { History, ScanLine } from 'lucide-react';
import { AuthImage, Badge, Button, Card, Empty, Page, PageHeader, Spinner } from '../components/ui';
import { api } from '../lib/api';
import { dateTime, pct } from '../lib/format';
import { useI18n } from '../lib/i18n';
import type { Diagnosis } from '../types';

export const OutcomeBadge: React.FC<{ d: Diagnosis }> = ({ d }) => {
  const { t } = useI18n();
  if (d.status === 'failed') return <Badge tone="red">{t('Xatolik')}</Badge>;
  if (d.status !== 'done') return <Badge tone="blue">{t('Jarayonda')}</Badge>;
  const map: Record<string, [string, 'emerald' | 'amber' | 'red' | 'slate' | 'violet']> = {
    confident: [d.disease?.is_healthy ? t("Sog'lom") : t('Aniqlandi'), d.disease?.is_healthy ? 'emerald' : 'amber'],
    uncertain: [t('Aniq emas'), 'violet'],
    not_detected: [t('Aniqlanmadi'), 'slate'],
    not_plant: [t("O'simlik emas"), 'slate'],
    bad_quality: [t('Sifatsiz rasm'), 'red'],
  };
  const [label, tone] = map[d.outcome || ''] || ['—', 'slate'];
  return <Badge tone={tone}>{label}</Badge>;
};

const HistoryPage: React.FC = () => {
  const { t, pick, lang } = useI18n();
  const [items, setItems] = useState<Diagnosis[] | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  useEffect(() => {
    api<{ items: Diagnosis[]; total: number }>(`/api/diagnoses?page=${page}&size=20`).then((r) => {
      setItems((prev) => (page === 1 ? r.items : [...(prev || []), ...r.items]));
      setTotal(r.total);
    });
  }, [page]);

  return (
    <Page>
      <PageHeader eyebrow={t('Tarix')} title={t('Tashxislar tarixi')} subtitle={t("Faqat siz o'z tashxislaringizni ko'rasiz.")}
        actions={<Link to="/analyzer"><Button><ScanLine className="h-4 w-4" />{t('Yangi tahlil')}</Button></Link>} />
      {items === null ? <Spinner /> : items.length === 0 ? (
        <Card><Empty icon={<History />} title={t("Hali tashxis yo'q")} text={t("Birinchi rasmingizni yuklang — natija shu yerda saqlanadi.")} /></Card>
      ) : (
        <div className="space-y-3">
          {items.map((d) => (
            <Link key={d.id} to={`/diagnoses/${d.id}`} className="flex items-center gap-4 p-3 pr-5 bg-white rounded-2xl border border-slate-100 hover:border-emerald-300 hover:shadow-md transition-all">
              {d.image_ids[0] ? <AuthImage src={`/api/diagnoses/${d.id}/images/${d.image_ids[0]}`} alt="" className="h-16 w-16 rounded-xl object-cover shrink-0" /> : <div className="h-16 w-16 rounded-xl bg-slate-100 shrink-0" />}
              <div className="flex-1 min-w-0">
                <p className="font-black truncate">{d.disease ? `${pick(d.crop, 'name')} — ${pick(d.disease, 'name')}` : d.crop ? pick(d.crop, 'name') : t('Tashxis #{id}', { id: d.id })}</p>
                <p className="text-xs text-slate-400">{dateTime(d.created_at, lang)}</p>
              </div>
              <div className="flex flex-col items-end gap-1">
                <OutcomeBadge d={d} />
                {d.confidence != null && d.outcome === 'confident' && <span className="text-xs font-bold text-slate-500">{pct(d.confidence)}</span>}
              </div>
            </Link>
          ))}
          {items.length < total && <div className="text-center pt-4"><Button variant="secondary" onClick={() => setPage((p) => p + 1)}>{t("Ko'proq")}</Button></div>}
        </div>
      )}
    </Page>
  );
};

export default HistoryPage;
