import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, Phone, Plus, Trash2, Upload } from 'lucide-react';
import { Alert, Badge, Button, Card, Empty, Field, Input, Page, PageHeader, Select, Spinner, Tabs, useErrorText } from '../../components/ui';
import { api, ApiError } from '../../lib/api';
import { useConfig, usePlaceName } from '../../lib/config';
import { dateTime, money, todayIso } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { orderStatusLabel, orderStatusTone } from '../../lib/orders';
import type { Order, PharmacyPrivate, Product } from '../../types';

// ------------------------------------------------------------------ orders
const OrdersTab: React.FC<{ verified: boolean }> = ({ verified }) => {
  const { t, lang } = useI18n();
  const errText = useErrorText();
  const place = usePlaceName();
  const [filter, setFilter] = useState('created,paid');
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [error, setError] = useState('');
  const current = useRef(filter);
  current.current = filter;
  // A response for a filter the user has already left must not overwrite the visible list.
  const load = useCallback(
    () => api<Order[]>(`/api/pharmacy/orders?status=${filter}`).then((rows) => {
      if (current.current === filter) setOrders(rows);
    }),
    [filter],
  );
  useEffect(() => {
    setOrders(null);
    load().catch(() => setOrders([]));
    const id = setInterval(() => load().catch(() => undefined), 20000);
    return () => clearInterval(id);
  }, [load]);

  const act = async (o: Order, path: string, json?: unknown) => {
    setError('');
    try {
      await api(`/api/pharmacy/orders/${o.id}/${path}`, { method: 'POST', json: json ?? {} });
      await load();
    } catch (e) {
      setError(errText(e));
    }
  };
  const next: Record<string, [string, string]> = {
    accepted: ['preparing', t('Tayyorlashni boshlash')],
    preparing: ['shipped', t("Jo'natildi / tayyor")],
    delivered: ['paid_cash', t("Naqd pul olindi")],
  };
  const filters = [
    { id: 'created,paid', label: t('Yangi') },
    { id: 'accepted,preparing,shipped,delivered', label: t('Jarayonda') },
    { id: 'paid_cash,resolved', label: t('Yakunlangan') },
    { id: 'rejected_by_pharmacy,cancelled,dispute,refunded', label: t('Bekor / nizo') },
  ];
  return (
    <div>
      <Tabs tabs={filters} value={filter} onChange={setFilter} />
      {error && <div className="mb-4"><Alert tone="red">{error}</Alert></div>}
      {!verified && <div className="mb-4"><Alert tone="amber">{t('Dorixona tasdiqlanmaguncha buyurtma qabul qilib bo\'lmaydi.')}</Alert></div>}
      {orders === null ? <Spinner /> : orders.length === 0 ? <Card><Empty title={t("Buyurtma yo'q")} /></Card> : (
        <div className="space-y-3">
          {orders.map((o) => (
            <Card key={o.id} className="p-5">
              <div className="flex flex-wrap items-center gap-2 mb-3">
                <span className="font-black">#{o.id}</span>
                <Badge tone={orderStatusTone(o.status)}>{orderStatusLabel(t, o.status, o.fulfillment)}</Badge>
                <Badge>{o.fulfillment === 'pickup' ? t('Olib ketish') : t('Yetkazib berish')}</Badge>
                <span className="text-xs text-slate-400 ml-auto">{dateTime(o.created_at, lang)}</span>
              </div>
              <ul className="text-sm mb-3">{o.items.map((i) => <li key={i.product_id}>{i.name} <span className="font-mono text-xs text-slate-400">({i.registry_no})</span> × <b>{i.qty}</b> — {money(i.price_uzs * i.qty, lang)}</li>)}</ul>
              <div className="text-sm text-slate-600 flex flex-wrap gap-x-6 gap-y-1">
                <a href={`tel:${o.phone}`} className="inline-flex items-center gap-1 font-bold text-emerald-700"><Phone className="h-4 w-4" />{o.phone}</a>
                <span>{place(o.district)}{o.address ? `, ${o.address}` : ''}</span>
                <span className="font-black">{t('Jami')}: {money(o.total_uzs, lang)}</span>
                <span className="text-slate-400">{t('Komissiya')}: {money(o.platform_fee_uzs, lang)}</span>
              </div>
              {o.comment && <p className="text-sm text-slate-500 mt-2">💬 {o.comment}</p>}
              <div className="flex flex-wrap gap-2 mt-4">
                {['created', 'paid'].includes(o.status) && (
                  <>
                    {o.accept_deadline && <span className="inline-flex items-center gap-1 text-xs text-amber-700"><Clock className="h-4 w-4" />{t('Javob berish muddati')}: {dateTime(o.accept_deadline, lang)}</span>}
                    <Button size="sm" disabled={!verified} onClick={() => act(o, 'accept')}>{t('Qabul qilish')}</Button>
                    <Button size="sm" variant="secondary" onClick={() => { const note = window.prompt(t('Rad etish sababi')) ?? undefined; act(o, 'reject', { note }); }}>{t('Rad etish')}</Button>
                  </>
                )}
                {next[o.status] && <Button size="sm" onClick={() => act(o, 'status', { status: next[o.status][0] })}>{next[o.status][1]}</Button>}
                {o.status === 'shipped' && <span className="text-xs text-slate-500">{t('Mijoz qabul qilganini tasdiqlashini kutmoqda.')}</span>}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

// ------------------------------------------------------------------ stock
interface StockRow { product_id: number; name: string; registry_no: string; price_uzs: number; qty: number; is_active: boolean }

const StockTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const [rows, setRows] = useState<StockRow[] | null>(null);
  const [catalog, setCatalog] = useState<Product[]>([]);
  const [add, setAdd] = useState('');
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  const [report, setReport] = useState<{ rows_updated: number; products_created: number; errors: { row: number; error: string }[] } | null>(null);

  const load = () => api<any[]>('/api/pharmacy/stock').then((s) => setRows(s.map((x) => ({ product_id: x.product.id, name: x.product.name, registry_no: x.product.registry_no, price_uzs: x.price_uzs, qty: x.qty, is_active: x.is_active }))));
  useEffect(() => {
    load();
    api<Product[]>('/api/pharmacy/catalog').then(setCatalog).catch(() => undefined);
  }, []);

  const save = async () => {
    setMsg(null);
    try {
      await api('/api/pharmacy/stock', { method: 'PUT', json: (rows || []).map(({ product_id, price_uzs, qty, is_active }) => ({ product_id, price_uzs, qty, is_active })) });
      await load();
      setMsg({ tone: 'emerald', text: t('Saqlandi.') });
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  const importCsv = async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    try {
      setReport(await api('/api/pharmacy/stock/import', { form }));
      await load();
      api<Product[]>('/api/pharmacy/catalog').then(setCatalog);
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  const upd = (i: number, patch: Partial<StockRow>) => setRows((r) => r!.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  if (rows === null) return <Spinner />;
  const available = catalog.filter((p) => !rows.some((r) => r.product_id === p.id));
  return (
    <div className="space-y-4">
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      <Card className="p-5 flex flex-col md:flex-row gap-3 md:items-end">
        <Field label={t("Katalogdan qo'shish")} className="flex-1">
          <Select value={add} onChange={(e) => setAdd(e.target.value)}>
            <option value="">{t('Tanlang')}</option>
            {available.map((p) => <option key={p.id} value={p.id}>{p.name} — {p.registry_no}</option>)}
          </Select>
        </Field>
        <Button variant="secondary" disabled={!add} onClick={() => {
          const p = catalog.find((x) => x.id === Number(add));
          if (p) setRows([...rows, { product_id: p.id, name: p.name, registry_no: p.registry_no, price_uzs: 0, qty: 0, is_active: true }]);
          setAdd('');
        }}><Plus className="h-4 w-4" />{t("Qo'shish")}</Button>
        <label className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-slate-200 bg-white font-bold text-sm cursor-pointer hover:bg-slate-50">
          <Upload className="h-4 w-4" />{t('CSV import')}
          <input type="file" accept=".csv,text/csv" hidden onChange={(e) => e.target.files?.[0] && importCsv(e.target.files[0])} />
        </label>
      </Card>
      <p className="text-xs text-slate-400">{t("CSV ustunlari: name, registry_no, price, qty. Ro'yxat raqamisiz qatorlar qabul qilinmaydi.")}</p>
      {report && (
        <Alert tone={report.errors.length ? 'amber' : 'emerald'} title={t('Import natijasi')}>
          {t("{u} qator yangilandi, {c} yangi mahsulot.", { u: report.rows_updated, c: report.products_created })}
          {report.errors.map((e) => <div key={e.row}>{t('{r}-qator', { r: e.row })}: {e.error}</div>)}
        </Alert>
      )}
      <Card className="overflow-x-auto">
        {rows.length === 0 ? <Empty title={t("Qoldiq bo'sh")} /> : (
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-400 text-left">
              <tr><th className="p-4">{t('Mahsulot')}</th><th className="p-4">{t("Narx (so'm)")}</th><th className="p-4">{t('Qoldiq')}</th><th className="p-4">{t('Faol')}</th><th /></tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={r.product_id} className="border-t border-slate-50">
                  <td className="p-4"><p className="font-bold">{r.name}</p><p className="font-mono text-xs text-slate-400">{r.registry_no}</p></td>
                  <td className="p-4 w-40"><Input type="number" min={0} value={r.price_uzs} onChange={(e) => upd(i, { price_uzs: Number(e.target.value) })} /></td>
                  <td className="p-4 w-28"><Input type="number" min={0} value={r.qty} onChange={(e) => upd(i, { qty: Number(e.target.value) })} /></td>
                  <td className="p-4"><input type="checkbox" className="h-5 w-5 accent-emerald-600" checked={r.is_active} onChange={(e) => upd(i, { is_active: e.target.checked })} /></td>
                  <td className="p-4"><button onClick={() => upd(i, { is_active: false, qty: 0 })} className="text-slate-400 hover:text-red-600" aria-label="remove"><Trash2 className="h-4 w-4" /></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Button onClick={save}>{t('Saqlash')}</Button>
    </div>
  );
};

// ------------------------------------------------------------------ delivery zones
const ZonesTab: React.FC<{ pharmacy: PharmacyPrivate; onSaved: (p: PharmacyPrivate) => void }> = ({ pharmacy, onSaved }) => {
  const { t } = useI18n();
  const errText = useErrorText();
  const config = useConfig();
  const place = usePlaceName();
  const [zones, setZones] = useState(pharmacy.zones);
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  const upd = (i: number, k: string, v: string | number) => setZones(zones.map((z, j) => (j === i ? { ...z, [k]: v } : z)));
  const save = async () => {
    try {
      onSaved(await api<PharmacyPrivate>('/api/pharmacy/zones', { method: 'PUT', json: zones }));
      setMsg({ tone: 'emerald', text: t('Saqlandi.') });
    } catch (e) {
      setMsg({ tone: 'red', text: errText(e) });
    }
  };
  return (
    <div className="space-y-4">
      {pharmacy.delivery_mode === 'pickup' && <Alert tone="amber">{t('Yetkazish rejimi "faqat olib ketish" — zonalar ishlatilmaydi.')}</Alert>}
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      {zones.map((z, i) => (
        <Card key={i} className="p-4 grid grid-cols-2 md:grid-cols-5 gap-3 items-end">
          <Field label={t('Tuman')} className="col-span-2">
            <Select value={z.district} onChange={(e) => upd(i, 'district', e.target.value)}>
              {config.districts.map((d) => <option key={d.id} value={d.id}>{place(d.id)}</option>)}
            </Select>
          </Field>
          <Field label={t("Yetkazish narxi")}><Input type="number" min={0} value={z.fee_uzs} onChange={(e) => upd(i, 'fee_uzs', Number(e.target.value))} /></Field>
          <Field label={t('Minimal buyurtma')}><Input type="number" min={0} value={z.min_order_uzs} onChange={(e) => upd(i, 'min_order_uzs', Number(e.target.value))} /></Field>
          <div className="flex gap-2 items-end">
            <Field label={t('Soat')} className="flex-1"><Input type="number" min={1} value={z.eta_hours} onChange={(e) => upd(i, 'eta_hours', Number(e.target.value))} /></Field>
            <button onClick={() => setZones(zones.filter((_, j) => j !== i))} className="p-3 text-slate-400 hover:text-red-600" aria-label="remove"><Trash2 className="h-4 w-4" /></button>
          </div>
        </Card>
      ))}
      <div className="flex gap-2">
        <Button variant="secondary" onClick={() => setZones([...zones, { district: config.districts.find((d) => !zones.some((z) => z.district === d.id))?.id || config.districts[0].id, fee_uzs: 0, min_order_uzs: 0, eta_hours: 24 }])}><Plus className="h-4 w-4" />{t("Zona qo'shish")}</Button>
        <Button onClick={save}>{t('Saqlash')}</Button>
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ reports
const ReportsTab: React.FC = () => {
  const { t, lang } = useI18n();
  const [from, setFrom] = useState(todayIso(-7));
  const [to, setTo] = useState(todayIso());
  const [r, setR] = useState<any>(null);
  useEffect(() => {
    api(`/api/pharmacy/reports?from=${from}&to=${to}`).then(setR).catch(() => setR(null));
  }, [from, to]);
  const s = r?.summary;
  return (
    <div className="space-y-4">
      <div className="flex gap-3 max-w-md">
        <Field label={t('Dan')} className="flex-1"><Input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
        <Field label={t('Gacha')} className="flex-1"><Input type="date" value={to} onChange={(e) => setTo(e.target.value)} /></Field>
      </div>
      {!r ? <Spinner /> : (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              [t('Yakunlangan buyurtmalar'), s.orders_count],
              [t('Tushum'), money(s.gross_uzs, lang)],
              [t('Platforma komissiyasi'), money(s.platform_fee_uzs, lang)],
              [t('Dorixonaga qoladi'), money(s.amount_uzs, lang)],
            ].map(([k, v]) => <Card key={k as string} className="p-5"><p className="text-xs uppercase font-bold text-slate-400">{k}</p><p className="text-2xl font-black mt-1">{v}</p></Card>)}
          </div>
          {s.cash_uzs > 0 && <Alert tone="blue">{t("Naqd to'lovlarda pul dorixonada qoladi; komissiya platformaga alohida o'tkaziladi.")}</Alert>}
          <Card className="p-5">
            <p className="font-black mb-2">{t('Reyting')}: {r.rating_avg} ({r.rating_count})</p>
            {r.reviews.map((rv: any, i: number) => <p key={i} className="text-sm text-slate-600 py-1 border-t border-slate-50">{'★'.repeat(rv.rating)} {rv.comment}</p>)}
          </Card>
        </>
      )}
    </div>
  );
};

// ------------------------------------------------------------------ profile
const ProfileTab: React.FC<{ pharmacy: PharmacyPrivate; onSaved: (p: PharmacyPrivate) => void }> = ({ pharmacy, onSaved }) => {
  const { t } = useI18n();
  const errText = useErrorText();
  const [f, setF] = useState({ phone: pharmacy.phone, work_hours: pharmacy.work_hours, delivery_mode: pharmacy.delivery_mode });
  const [msg, setMsg] = useState<{ tone: 'emerald' | 'red'; text: string } | null>(null);
  return (
    <Card className="p-6 space-y-4 max-w-xl">
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      <dl className="grid grid-cols-2 gap-3 text-sm">
        <div><dt className="text-xs text-slate-400 uppercase font-bold">STIR</dt><dd>{pharmacy.stir}</dd></div>
        <div><dt className="text-xs text-slate-400 uppercase font-bold">{t('Litsenziya')}</dt><dd>{pharmacy.license_no} · {pharmacy.license_valid_until}</dd></div>
      </dl>
      <Field label={t('Telefon')}><Input value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} /></Field>
      <Field label={t('Ish vaqti')}><Input value={f.work_hours} onChange={(e) => setF({ ...f, work_hours: e.target.value })} /></Field>
      <Field label={t('Yetkazish rejimi')}>
        <Select value={f.delivery_mode} onChange={(e) => setF({ ...f, delivery_mode: e.target.value as PharmacyPrivate['delivery_mode'] })}>
          <option value="self">{t("O'zimiz yetkazamiz")}</option>
          <option value="pickup">{t('Faqat olib ketish')}</option>
          <option value="partner">{t('Hamkor kuryer')}</option>
        </Select>
      </Field>
      <Button onClick={async () => {
        try {
          onSaved(await api<PharmacyPrivate>('/api/pharmacy/me', { method: 'PUT', json: f }));
          setMsg({ tone: 'emerald', text: t('Saqlandi.') });
        } catch (e) {
          setMsg({ tone: 'red', text: errText(e) });
        }
      }}>{t('Saqlash')}</Button>
    </Card>
  );
};

// ------------------------------------------------------------------ page
const PharmacyPanel: React.FC = () => {
  const { t } = useI18n();
  const [ph, setPh] = useState<PharmacyPrivate | null | undefined>(undefined);
  const [tab, setTab] = useState('orders');
  useEffect(() => {
    api<PharmacyPrivate>('/api/pharmacy/me').then(setPh).catch((e) => setPh(e instanceof ApiError && e.status === 404 ? null : null));
  }, []);
  if (ph === undefined) return <Spinner />;
  if (ph === null) {
    return <Page><Card><Empty title={t("Sizda ro'yxatdan o'tgan dorixona yo'q")} action={<Link to="/pharmacy/apply"><Button>{t('Ariza topshirish')}</Button></Link>} /></Card></Page>;
  }
  const statusText: Record<string, [string, 'amber' | 'emerald' | 'red']> = {
    pending: [t("Ariza ko'rib chiqilmoqda — tasdiqlanmaguncha katalogda ko'rinmaysiz va buyurtma qabul qila olmaysiz."), 'amber'],
    verified: [t('Tasdiqlangan'), 'emerald'],
    rejected: [t('Ariza rad etilgan'), 'red'],
    suspended: [t("Faoliyat to'xtatilgan (litsenziya muddati yoki administrator qarori)."), 'red'],
  };
  const [text, tone] = statusText[ph.status];
  return (
    <Page wide>
      <PageHeader eyebrow={t('Dorixona paneli')} title={ph.name} subtitle={ph.address} />
      {ph.status !== 'verified' && <div className="mb-6"><Alert tone={tone} title={text}>{ph.status_note}</Alert></div>}
      <Tabs value={tab} onChange={setTab} tabs={[
        { id: 'orders', label: t('Buyurtmalar') }, { id: 'stock', label: t('Katalog va qoldiq') },
        { id: 'zones', label: t('Yetkazish zonalari') }, { id: 'reports', label: t('Hisobot') }, { id: 'profile', label: t("Ma'lumotlar") },
      ]} />
      {tab === 'orders' && <OrdersTab verified={ph.status === 'verified'} />}
      {tab === 'stock' && <StockTab />}
      {tab === 'zones' && <ZonesTab pharmacy={ph} onSaved={setPh} />}
      {tab === 'reports' && <ReportsTab />}
      {tab === 'profile' && <ProfileTab pharmacy={ph} onSaved={setPh} />}
    </Page>
  );
};

export default PharmacyPanel;
