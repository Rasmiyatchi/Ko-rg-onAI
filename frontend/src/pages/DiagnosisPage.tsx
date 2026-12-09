import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertTriangle, ArrowLeft, Camera, CheckCircle2, CloudOff, HelpCircle, ImageOff, Printer, ShieldCheck, UserCheck } from 'lucide-react';
import Loading from '../components/Loading';
import TreatmentList from '../components/TreatmentList';
import { Alert, AuthImage, Badge, Button, Card, ConfidenceBar, Page, Spinner, useErrorText } from '../components/ui';
import { api } from '../lib/api';
import { dateTime, pct } from '../lib/format';
import { useI18n } from '../lib/i18n';
import type { Diagnosis } from '../types';

const Tips: React.FC = () => {
  const { t } = useI18n();
  return (
    <ul className="grid sm:grid-cols-3 gap-3 text-sm">
      {[t('Kasallangan bargni yaqindan oling'), t("Kunduzgi yorug'likda, soyasiz"), t("Telefonni qimirlatmang, fokusni kuting")].map((tip) => (
        <li key={tip} className="flex gap-2 items-start p-3 rounded-2xl bg-white border border-slate-100"><Camera className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />{tip}</li>
      ))}
    </ul>
  );
};

const DiagnosisPage: React.FC = () => {
  const { id } = useParams();
  const { t, pick, tx, lang } = useI18n();
  const errText = useErrorText();
  const [dx, setDx] = useState<Diagnosis | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let stop = false;
    let timer: number | undefined;
    const load = async () => {
      try {
        const d = await api<Diagnosis>(`/api/diagnoses/${id}`);
        if (stop) return;
        setDx(d);
        if (d.status === 'pending' || d.status === 'processing') timer = window.setTimeout(load, 1500);
      } catch (err) {
        if (!stop) setError(errText(err));
      }
    };
    load();
    return () => {
      stop = true;
      window.clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (error) return <Page><Alert tone="red">{error}</Alert></Page>;
  if (!dx) return <Spinner />;
  if (dx.status === 'pending' || dx.status === 'processing') return <Loading status={dx.status} />;

  const issueText: Record<string, string> = {
    too_dark: t("Rasm juda qorong'i"), too_bright: t("Rasm juda yorug'"), blurry: t('Rasm xira'), too_small: t("Rasm o'lchami juda kichik (kamida 224×224)"),
  };

  const header = (
    <div className="flex flex-wrap items-center justify-between gap-3 mb-6 no-print">
      <Link to="/history" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 hover:text-slate-900"><ArrowLeft className="h-4 w-4" />{t('Tarix')}</Link>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={() => window.print()}><Printer className="h-4 w-4" />{t('Chop etish')}</Button>
        <Link to="/analyzer"><Button size="sm">{t('Yangi tahlil')}</Button></Link>
      </div>
    </div>
  );

  const images = (
    <div className="grid grid-cols-3 gap-2">
      {dx.image_ids.map((iid) => <AuthImage key={iid} src={`/api/diagnoses/${dx.id}/images/${iid}`} alt="" className="aspect-square w-full object-cover rounded-2xl" />)}
    </div>
  );

  const meta = (
    <p className="text-xs text-slate-400 mt-6">
      #{dx.id} · {dateTime(dx.created_at, lang)} · {t('Dvigatel')}: {dx.engine}{dx.engine === 'mock' && ' (MOCK)'}
      {dx.cache_hit ? ` · ${t('keshdan')}` : dx.latency_ms ? ` · ${(dx.latency_ms / 1000).toFixed(1)} s` : ''}
    </p>
  );

  if (dx.status === 'failed') {
    const busy = dx.error_code === 'busy';
    return (
      <Page>
        {header}
        <Card className="p-8 text-center">
          <CloudOff className="h-12 w-12 text-amber-500 mx-auto mb-4" />
          <h1 className="text-2xl font-black mb-2">{busy ? t("Hozir band, bir necha daqiqadan keyin urinib ko'ring") : dx.error_code === 'unavailable' ? t('AI xizmati sozlanmagan') : t('Tahlil amalga oshmadi')}</h1>
          <p className="text-slate-500 mb-6">{t("Rasmlaringiz saqlandi. Birozdan so'ng qayta yuklang.")}</p>
          <Link to="/analyzer"><Button>{t("Qayta urinib ko'rish")}</Button></Link>
          {meta}
        </Card>
      </Page>
    );
  }

  if (dx.outcome === 'bad_quality' || dx.outcome === 'not_plant' || dx.outcome === 'not_detected') {
    const title = dx.outcome === 'bad_quality' ? t('Rasm sifati yetarli emas') : dx.outcome === 'not_plant' ? t("Rasmda o'simlik topilmadi") : t('Aniq aniqlanmadi');
    const text = dx.outcome === 'bad_quality'
      ? (dx.quality_issues || []).map((q) => issueText[q] || q).join(', ')
      : dx.outcome === 'not_plant' ? t("AI faqat o'simlik (barg, poya, meva) rasmlarini tahlil qiladi.")
        : t("Ishonch darajasi past — taxmin asosida dori tavsiya qilinmaydi. Yaxshiroq rasm oling yoki agronomga murojaat qiling.");
    return (
      <Page>
        {header}
        <Card className="p-8">
          <div className="flex gap-4 items-start mb-6">
            <div className="h-14 w-14 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center shrink-0">{dx.outcome === 'not_detected' ? <HelpCircle /> : <ImageOff />}</div>
            <div>
              <h1 className="text-2xl md:text-3xl font-black">{title}</h1>
              <p className="text-slate-500 mt-1">{text}</p>
            </div>
          </div>
          <div className="mb-6">{images}</div>
          <h3 className="font-black mb-3">{t('Yaxshiroq rasm olish uchun')}</h3>
          <Tips />
          {meta}
        </Card>
      </Page>
    );
  }

  if (dx.outcome === 'uncertain') {
    return (
      <Page>
        {header}
        <Card className="p-8">
          <div className="flex gap-4 items-start mb-6">
            <div className="h-14 w-14 rounded-2xl bg-violet-50 text-violet-600 flex items-center justify-center shrink-0"><UserCheck /></div>
            <div>
              <h1 className="text-2xl md:text-3xl font-black">{t('Aniq emas — ikki ehtimol')}</h1>
              <p className="text-slate-500 mt-1">{t("AI dvigatellari turli xulosaga keldi. Natija agronom ko'rigiga yuborildi; tasdiqlanmaguncha dori tavsiya qilinmaydi.")}</p>
            </div>
          </div>
          <div className="grid md:grid-cols-2 gap-6">
            <div>{images}</div>
            <div className="space-y-3">
              {(dx.predictions || []).slice(0, 2).map((p, i) => p.disease && (
                <Link key={i} to={`/disease/${p.disease.slug}`} className="block p-4 rounded-2xl border border-slate-100 hover:border-violet-300">
                  <div className="flex justify-between font-bold"><span>{pick(p.crop, 'name')} — {pick(p.disease, 'name')}</span><span>{pct(p.confidence)}</span></div>
                  <div className="mt-2"><ConfidenceBar value={p.confidence} tone="slate" /></div>
                </Link>
              ))}
            </div>
          </div>
          {meta}
        </Card>
      </Page>
    );
  }

  // confident
  const d = dx.disease!;
  const healthy = d.is_healthy;
  const tone = healthy ? 'emerald' : d.risk_level === 'high' ? 'red' : 'amber';
  const detail = dx.disease_detail;
  return (
    <Page wide>
      {header}
      <div className="grid lg:grid-cols-5 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <Card className="p-4">{images}</Card>
          <Card className="p-6">
            <div className="flex justify-between items-end mb-2">
              <span className="text-xs font-black uppercase tracking-wider text-slate-400">{t('AI ishonchi')}</span>
              <span className="text-3xl font-black">{pct(dx.confidence)}</span>
            </div>
            <ConfidenceBar value={dx.confidence || 0} tone={tone} />
            {dx.needs_review && <div className="mt-4"><Alert tone="violet" icon={<UserCheck className="h-5 w-5" />}>{t("Natija agronom tomonidan qo'shimcha tekshiriladi.")}</Alert></div>}
            {(dx.predictions || []).length > 1 && (
              <div className="mt-5">
                <p className="text-xs font-black uppercase tracking-wider text-slate-400 mb-2">{t('Boshqa ehtimollar')}</p>
                {(dx.predictions || []).slice(1).map((p, i) => p.disease && (
                  <div key={i} className="flex justify-between text-sm py-1"><span className="text-slate-600">{pick(p.disease, 'name')}</span><span className="font-bold text-slate-500">{pct(p.confidence)}</span></div>
                ))}
              </div>
            )}
            {dx.reasoning_short && <p className="mt-4 text-sm text-slate-500 italic">“{tx(dx.reasoning_short)}”</p>}
          </Card>
        </div>
        <div className="lg:col-span-3 space-y-6">
          <Card className="p-6 md:p-8">
            <div className="flex flex-wrap gap-2 mb-3">
              <Badge tone="slate">{pick(dx.crop, 'name')}</Badge>
              {!healthy && <Badge tone={tone}>{d.risk_level === 'high' ? t('Yuqori xavf') : d.risk_level === 'medium' ? t("O'rtacha xavf") : t('Past xavf')}</Badge>}
            </div>
            <h1 className="text-3xl md:text-4xl font-black flex items-center gap-3">
              {healthy ? <><ShieldCheck className="h-9 w-9 text-emerald-600" />{t("O'simlik sog'lom")}</> : <><AlertTriangle className={`h-9 w-9 ${tone === 'red' ? 'text-red-600' : 'text-amber-500'}`} />{pick(d, 'name')}</>}
            </h1>
            {d.scientific_name && !healthy && <p className="text-slate-400 italic mt-1">{d.scientific_name}</p>}
            {healthy ? (
              <p className="text-slate-600 mt-4">{t("Kasallik belgilari aniqlanmadi. Muntazam kuzatishni davom ettiring.")}</p>
            ) : detail ? (
              <div className="mt-5 grid sm:grid-cols-2 gap-4 text-sm">
                {detail.symptoms_uz && <div><p className="font-black mb-1">{t('Belgilari')}</p><p className="text-slate-600">{pick(detail, 'symptoms')}</p></div>}
                {detail.causes_uz && <div><p className="font-black mb-1">{t('Sabablari')}</p><p className="text-slate-600">{pick(detail, 'causes')}</p></div>}
              </div>
            ) : null}
            {!healthy && <Link to={`/disease/${d.slug}`} className="inline-block mt-4 text-sm font-bold text-emerald-700 hover:underline">{t("Ensiklopediyada batafsil →")}</Link>}
          </Card>
          {!healthy && (
            <Card className="p-6 md:p-8">
              <h2 className="text-2xl font-black mb-4 flex items-center gap-2"><CheckCircle2 className="h-6 w-6 text-emerald-600" />{t('Tavsiyalar')}</h2>
              <TreatmentList treatments={dx.treatments || []} state={dx.treatment_state} diagnosisId={dx.id} />
            </Card>
          )}
          {meta}
        </div>
      </div>
    </Page>
  );
};

export default DiagnosisPage;
