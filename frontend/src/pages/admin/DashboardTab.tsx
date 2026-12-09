import React, { useEffect, useRef, useState } from 'react';
import { Card, Spinner } from '../../components/ui';
import { api } from '../../lib/api';
import { useConfig, usePlaceName } from '../../lib/config';
import { money, pct } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { BarList, ChartCard, ColumnChart, SERIES, compact, shortDate } from './charts';
import { outcomeLabel, roleLabel, verdictLabel } from './labels';

interface Analytics {
  days: number;
  totals: {
    diagnoses: number; confident_share: number | null; new_users: number; users_total: number;
    needs_review: number; avg_latency_ms: number | null; cache_hit_share: number | null;
  };
  diagnoses_per_day: { date: string; total: number; confident: number }[];
  users_per_day: { date: string; count: number }[];
  orders_per_day: { date: string; orders: number; revenue_uzs: number }[];
  outcomes: Record<string, number>;
  engines: Record<string, number>;
  top_diseases: { disease_id: number; slug: string; name_uz: string; name_ru: string | null; count: number }[];
  districts: { district: string; count: number }[];
}

const RANGES = [7, 30, 90];

const Stat: React.FC<{ label: string; value: React.ReactNode; hint?: string }> = ({ label, value, hint }) => (
  <Card className="p-5">
    <p className="text-xs font-bold text-slate-500">{label}</p>
    <p className="text-2xl font-black mt-1 text-slate-900">{value ?? '—'}</p>
    {hint && <p className="text-xs text-slate-400 mt-0.5">{hint}</p>}
  </Card>
);

const sorted = (d?: Record<string, number>) => Object.entries(d || {}).sort((a, b) => b[1] - a[1]);

const DashboardTab: React.FC = () => {
  const { t, lang, tx } = useI18n();
  const config = useConfig();
  const place = usePlaceName();
  const [days, setDays] = useState(30);
  const [a, setA] = useState<Analytics | null>(null);
  const [o, setO] = useState<any>(null);
  const [m, setM] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const current = useRef(0);

  useEffect(() => {
    api('/api/admin/overview').then(setO).catch(() => setO({}));
    if (config.pharmacy_enabled) api('/api/admin/metrics').then(setM).catch(() => null);
  }, [config.pharmacy_enabled]);
  useEffect(() => {
    const id = ++current.current;
    setLoading(true);
    api<Analytics>(`/api/admin/analytics?days=${days}`)
      .then((r) => id === current.current && setA(r))
      .finally(() => id === current.current && setLoading(false));
  }, [days]);

  if (!a) return <Spinner />;
  const dx = a.diagnoses_per_day.map((d) => ({ key: d.date, label: shortDate(d.date), values: [d.confident, d.total - d.confident] }));
  const dxSeries = [{ name: t('Aniq tashxis'), color: SERIES[0] }, { name: t('Noaniq yoki aniqlanmagan'), color: SERIES[1] }];
  const users = a.users_per_day.map((d) => ({ key: d.date, label: shortDate(d.date), values: [d.count] }));
  const orders = a.orders_per_day.map((d) => ({ key: d.date, label: shortDate(d.date), values: [d.orders] }));
  const revenue = a.orders_per_day.reduce((s, d) => s + d.revenue_uzs, 0);
  const diseaseName = (d: Analytics['top_diseases'][number]) => (lang === 'ru' ? d.name_ru || d.name_uz : tx(d.name_uz));
  const period = t('Oxirgi {n} kun', { n: days });

  return (
    <div className={`space-y-6 transition-opacity ${loading ? 'opacity-60' : ''}`}>
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label={t('Davr')}>
        {RANGES.map((r) => (
          <button
            key={r}
            onClick={() => setDays(r)}
            aria-pressed={days === r}
            className={`px-4 py-2 rounded-xl text-sm font-bold ${days === r ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'}`}
          >
            {t('{n} kun', { n: r })}
          </button>
        ))}
        <span className="text-xs text-slate-400 ml-1">{t("Demo statistika (xarita uchun yaratilgan) hisobga olinmaydi.")}</span>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <Stat label={t('Tashxislar')} value={compact(a.totals.diagnoses)} hint={period} />
        <Stat label={t('Aniq tashxis ulushi')} value={pct(a.totals.confident_share)} hint={period} />
        <Stat label={t('Yangi foydalanuvchilar')} value={compact(a.totals.new_users)} hint={t('Jami: {n}', { n: a.totals.users_total })} />
        <Stat label={t("Ko'rik kutmoqda")} value={a.totals.needs_review} hint={t('Agronom tekshiruvi')} />
        <Stat label={t("O'rtacha kechikish")} value={a.totals.avg_latency_ms == null ? '—' : a.totals.avg_latency_ms < 1000 ? `${a.totals.avg_latency_ms} ms` : `${(a.totals.avg_latency_ms / 1000).toFixed(1)} s`} hint={t('Keshdan: {p}', { p: pct(a.totals.cache_hit_share) })} />
      </div>

      <ChartCard
        title={t('Kunlik tashxislar')}
        subtitle={period}
        legend={dxSeries}
        table={{ columns: [t('Sana'), t('Aniq tashxis'), t('Noaniq yoki aniqlanmagan'), t('Jami')], rows: a.diagnoses_per_day.map((d) => [d.date, d.confident, d.total - d.confident, d.total]) }}
      >
        <ColumnChart data={dx} series={dxSeries} ariaLabel={t('Kunlik tashxislar')} />
      </ChartCard>

      <div className="grid lg:grid-cols-2 gap-4">
        <ChartCard
          title={t("Yangi foydalanuvchilar (kunlik)")}
          subtitle={period}
          table={{ columns: [t('Sana'), t('Yangi')], rows: a.users_per_day.map((d) => [d.date, d.count]) }}
        >
          <ColumnChart data={users} series={[{ name: t('Yangi foydalanuvchilar'), color: SERIES[0] }]} ariaLabel={t('Yangi foydalanuvchilar')} height={140} />
        </ChartCard>
        <ChartCard
          title={t('Eng ko\'p uchragan kasalliklar')}
          subtitle={t('Aniq tashxislar, {p}', { p: period.toLowerCase() })}
          table={{ columns: [t('Kasallik'), t('Soni')], rows: a.top_diseases.map((d) => [diseaseName(d), d.count]) }}
        >
          <BarList items={a.top_diseases.map((d) => ({ key: d.slug, label: diseaseName(d), value: d.count }))} empty={t("Hali ma'lumot yo'q")} />
        </ChartCard>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        <ChartCard title={t('Tashxis natijalari')} subtitle={period} table={{ columns: [t('Natija'), t('Soni')], rows: sorted(a.outcomes).map(([k, v]) => [outcomeLabel(t, k), v]) }}>
          <BarList items={sorted(a.outcomes).map(([k, v]) => ({ key: k, label: outcomeLabel(t, k), value: v }))} empty={t("Hali ma'lumot yo'q")} />
        </ChartCard>
        <ChartCard title={t('Tumanlar')} subtitle={period} table={{ columns: [t('Tuman'), t('Soni')], rows: a.districts.map((d) => [place(d.district), d.count]) }}>
          <BarList items={a.districts.map((d) => ({ key: d.district, label: place(d.district), value: d.count }))} empty={t("Hali ma'lumot yo'q")} />
        </ChartCard>
        <ChartCard title={t('Dvigatellar')} subtitle={period} table={{ columns: [t('Dvigatel'), t('Soni')], rows: sorted(a.engines) }}>
          <BarList items={sorted(a.engines).map(([k, v]) => ({ key: k, label: k, value: v }))} empty={t("Hali ma'lumot yo'q")} />
        </ChartCard>
      </div>

      {config.pharmacy_enabled && (
        <div className="grid lg:grid-cols-3 gap-4">
          <ChartCard
            className="lg:col-span-2"
            title={t('Kunlik buyurtmalar')}
            subtitle={t('{p}. Yakunlangan savdo: {m}', { p: period, m: money(revenue, lang) })}
            table={{ columns: [t('Sana'), t('Buyurtma'), t('Savdo')], rows: a.orders_per_day.map((d) => [d.date, d.orders, money(d.revenue_uzs, lang)]) }}
          >
            <ColumnChart data={orders} series={[{ name: t('Buyurtmalar'), color: SERIES[0] }]} ariaLabel={t('Kunlik buyurtmalar')} height={140} />
          </ChartCard>
          {m && (
            <Card className="p-5 space-y-2 text-sm">
              <p className="font-black mb-1">{t("Pilot ko'rsatkichlari (TZ 7.10)")}</p>
              {[
                [t('Tashxis → buyurtma'), pct(m.diagnosis_to_order_conversion)],
                [t('Qabul vaqti (daq.)'), m.avg_accept_minutes ?? '—'],
                [t('Yetkazish (soat)'), m.avg_delivery_hours ?? '—'],
                [t('Nizolar ulushi'), pct(m.dispute_share)],
                [t("O'rtacha chek"), m.avg_check_uzs ? money(m.avg_check_uzs, lang) : '—'],
              ].map(([k, v]) => <div key={String(k)} className="flex justify-between gap-3"><span className="text-slate-500">{k}</span><b>{v}</b></div>)}
            </Card>
          )}
        </div>
      )}

      {o && (
        <div className="grid md:grid-cols-2 gap-4">
          <ChartCard title={t('Foydalanuvchilar rollar bo\'yicha')} subtitle={t('Barcha vaqt')} table={{ columns: [t('Rol'), t('Soni')], rows: sorted(o.users_by_role).map(([k, v]) => [roleLabel(t, k), v]) }}>
            <BarList items={sorted(o.users_by_role).map(([k, v]) => ({ key: k, label: roleLabel(t, k), value: v }))} empty="—" />
          </ChartCard>
          <ChartCard title={t('Agronom baholari')} subtitle={t('Barcha vaqt')} table={{ columns: [t('Baho'), t('Soni')], rows: sorted(o.feedback_by_verdict).map(([k, v]) => [verdictLabel(t, k), v]) }}>
            <BarList items={sorted(o.feedback_by_verdict).map(([k, v]) => ({ key: k, label: verdictLabel(t, k), value: v }))} empty={t("Hali baho berilmagan")} />
          </ChartCard>
        </div>
      )}

      {o && (
        <Card className="p-5">
          <p className="font-black mb-1">{t('Gemini kalitlari')}</p>
          <p className="text-xs text-slate-400 mb-3">{t("Tartib bo'yicha ishlatiladi: biri limitga yetsa yoki yaroqsiz bo'lsa, keyingisiga o'tiladi.")}</p>
          {(o.gemini_keys || []).length === 0 ? (
            <p className="text-sm text-red-600">{t("Kalit sozlanmagan (.env: GEMINI_API_KEY).")}</p>
          ) : (
            <KeyBadges keys={o.gemini_keys} />
          )}
        </Card>
      )}
    </div>
  );
};

export const KeyBadges: React.FC<{ keys: { label: string; status: string; seconds_left: number }[] }> = ({ keys }) => {
  const { t } = useI18n();
  return (
    <div className="flex flex-wrap gap-2">
      {keys.map((k) => (
        <span key={k.label} className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-bold ${k.status === 'ok' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : k.status === 'invalid' ? 'bg-red-50 text-red-700 border-red-200' : 'bg-amber-50 text-amber-700 border-amber-200'}`}>
          <span aria-hidden>{k.status === 'ok' ? '✓' : k.status === 'invalid' ? '✕' : '⏳'}</span>
          {k.label} · {k.status === 'ok' ? t('ishlayapti') : k.status === 'invalid' ? t('yaroqsiz') : t('limit, {m} daq.', { m: Math.ceil(k.seconds_left / 60) })}
        </span>
      ))}
    </div>
  );
};

export default DashboardTab;
