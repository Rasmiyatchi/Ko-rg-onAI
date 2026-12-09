import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { Alert, AuthImage, Badge, Button, Card, Field, Page, Select, Spinner, Textarea, useErrorText } from '../../components/ui';
import { api } from '../../lib/api';
import { usePlaceName } from '../../lib/config';
import { dateTime, pct } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import type { Crop, Diagnosis } from '../../types';
import { OutcomeBadge } from '../HistoryPage';

const ReviewPage: React.FC = () => {
  const { id } = useParams();
  const { t, pick, lang } = useI18n();
  const errText = useErrorText();
  const place = usePlaceName();
  const [dx, setDx] = useState<Diagnosis | null>(null);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [verdict, setVerdict] = useState('correct');
  const [diseaseId, setDiseaseId] = useState('');
  const [comment, setComment] = useState('');
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);

  const load = () => api<Diagnosis>(`/api/agronomist/diagnoses/${id}`).then(setDx);
  useEffect(() => {
    load();
    api<Crop[]>('/api/agronomist/crops').then(setCrops);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (!dx) return <Spinner />;
  const verdicts = { correct: t("To'g'ri"), incorrect: t("Noto'g'ri"), other_disease: t('Boshqa kasallik') };
  const submit = async () => {
    try {
      await api(`/api/agronomist/diagnoses/${dx.id}/feedback`, { json: { verdict, correct_disease_id: verdict === 'other_disease' ? Number(diseaseId) : null, comment } });
      setMsg({ tone: 'emerald', text: t('Baho saqlandi.') });
      setComment('');
      load();
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  const engines = Object.entries(dx.engine_details || {}).filter(([k]) => k !== 'route');

  return (
    <Page wide>
      <Link to="/agronomist" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{t('Agronom paneli')}</Link>
      <div className="flex flex-wrap items-center gap-3 mb-6">
        <h1 className="text-3xl font-black">{t('Tashxis #{id}', { id: dx.id })}</h1>
        <OutcomeBadge d={dx} />
        {dx.needs_review && <Badge tone="violet">{t("Ko'rik kerak")}</Badge>}
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="space-y-4">
          <Card className="p-4 grid grid-cols-2 gap-2">
            {dx.image_ids.map((iid) => <AuthImage key={iid} src={`/api/diagnoses/${dx.id}/images/${iid}`} alt="" className="w-full aspect-square object-cover rounded-2xl" />)}
            {dx.image_ids.length === 0 && <p className="text-sm text-slate-400 col-span-2 p-4">{t("Rasm yo'q (demo yozuv).")}</p>}
          </Card>
          <Card className="p-5 text-sm space-y-1">
            <p><span className="text-slate-400">{t('Sana')}:</span> {dateTime(dx.created_at, lang)}</p>
            <p><span className="text-slate-400">{t('Tuman')}:</span> {place(dx.district) || '—'}</p>
            <p><span className="text-slate-400">{t('Dvigatel')}:</span> {dx.engine} · <span className="font-mono text-xs">{dx.engine_version}</span></p>
            <p><span className="text-slate-400">{t('Kechikish')}:</span> {dx.latency_ms ?? '—'} ms {dx.cache_hit && `· ${t('keshdan')}`}</p>
            {dx.engine_details?.route && <p><span className="text-slate-400">{t("Marshrut")}:</span> {dx.engine_details.route}</p>}
            {dx.reasoning_short && <p className="italic text-slate-500 pt-2">“{dx.reasoning_short}”</p>}
          </Card>
        </div>
        <div className="space-y-4">
          <Card className="p-5">
            <p className="font-black mb-3">{t('Natija (top-3)')}</p>
            {(dx.predictions || []).map((p, i) => (
              <div key={i} className="flex justify-between text-sm py-1.5 border-b border-slate-50"><span>{p.disease ? `${pick(p.crop, 'name')} — ${pick(p.disease, 'name')}` : 'unknown'}</span><b>{pct(p.confidence)}</b></div>
            ))}
            {engines.map(([name, e]: [string, any]) => (
              <div key={name} className="mt-4">
                <p className="text-xs uppercase font-bold text-slate-400 mb-1">{name} {e.error && <Badge tone="red">{e.error}</Badge>}</p>
                {(e.top_k || []).map((p: any, i: number) => <div key={i} className="flex justify-between text-xs py-0.5"><span className="font-mono">{p.disease_id}</span><span>{pct(p.confidence)}</span></div>)}
              </div>
            ))}
          </Card>
          <Card className="p-5 space-y-3">
            <p className="font-black">{t('Agronom bahosi')}</p>
            {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
            <div className="grid grid-cols-3 gap-2">
              {Object.entries(verdicts).map(([k, v]) => (
                <button key={k} onClick={() => setVerdict(k)} className={`p-3 rounded-xl border-2 text-sm font-bold ${verdict === k ? 'border-emerald-500 bg-emerald-50' : 'border-slate-200'}`}>{v}</button>
              ))}
            </div>
            {verdict === 'other_disease' && (
              <Field label={t("To'g'ri kasallik")}>
                <Select value={diseaseId} onChange={(e) => setDiseaseId(e.target.value)}>
                  <option value="">{t('Tanlang')}</option>
                  {crops.map((c) => (
                    <optgroup key={c.id} label={pick(c, 'name')}>
                      {(c.diseases || []).map((d) => <option key={d.id} value={d.id}>{d.is_healthy ? t("Sog'lom") : pick(d, 'name')}</option>)}
                    </optgroup>
                  ))}
                </Select>
              </Field>
            )}
            <Textarea value={comment} onChange={(e) => setComment(e.target.value)} placeholder={t('Izoh (ixtiyoriy)')} />
            <Button onClick={submit} disabled={verdict === 'other_disease' && !diseaseId}>{t('Saqlash')}</Button>
            {(dx.feedback || []).length > 0 && (
              <div className="pt-3 border-t border-slate-100 text-sm space-y-1">
                {dx.feedback!.map((f) => <p key={f.id}><Badge>{verdicts[f.verdict as keyof typeof verdicts] || f.verdict}</Badge> <span className="text-slate-500">{dateTime(f.created_at, lang)}</span> {f.comment}</p>)}
              </div>
            )}
          </Card>
        </div>
      </div>
    </Page>
  );
};

export default ReviewPage;
