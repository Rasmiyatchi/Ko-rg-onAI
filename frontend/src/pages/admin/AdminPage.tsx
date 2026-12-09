import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { FileText, Plus } from 'lucide-react';
import { Alert, Badge, Button, Card, Empty, Field, Input, Modal, Page, PageHeader, Select, Spinner, Tabs, Textarea, useErrorText } from '../../components/ui';
import { useAuth } from '../../lib/auth';
import { api, fetchBlobUrl } from '../../lib/api';
import { useConfig, usePlaceName } from '../../lib/config';
import { dateTime, money, todayIso } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { categoryLabel, orderStatusLabel, orderStatusTone } from '../../lib/orders';
import type { Order, PharmacyPrivate, Product } from '../../types';
import DashboardTab from './DashboardTab';
import { AuditTab, ExportTab, SettingsTab, SystemTab } from './SuperAdminTabs';
import UsersTab from './UsersTab';

const PharmaciesTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const place = usePlaceName();
  const [status, setStatus] = useState('pending');
  const [items, setItems] = useState<PharmacyPrivate[] | null>(null);
  const [open, setOpen] = useState<PharmacyPrivate | null>(null);
  const [note, setNote] = useState('');
  const [rate, setRate] = useState('');
  const [error, setError] = useState('');
  const load = () => api<PharmacyPrivate[]>(`/api/admin/pharmacies?status=${status}`).then(setItems);
  useEffect(() => { setItems(null); load(); /* eslint-disable-next-line */ }, [status]);
  const act = async (p: PharmacyPrivate, action: string) => {
    try {
      await api(`/api/admin/pharmacies/${p.id}/${action}`, { json: { note } });
      setOpen(null);
      setNote('');
      load();
    } catch (e) {
      setError(errText(e));
    }
  };
  const openDoc = async (p: PharmacyPrivate, docId: number) => window.open(await fetchBlobUrl(`/api/admin/pharmacies/${p.id}/documents/${docId}`), '_blank');
  return (
    <div>
      <Tabs value={status} onChange={setStatus} tabs={['pending', 'verified', 'suspended', 'rejected'].map((s) => ({ id: s, label: s }))} />
      {!items ? <Spinner /> : items.length === 0 ? <Card><Empty title={t("Ro'yxat bo'sh")} /></Card> : (
        <div className="space-y-2">
          {items.map((p) => (
            <button key={p.id} onClick={() => { setOpen(p); setRate(p.commission_rate == null ? '' : String(p.commission_rate)); setError(''); }} className="w-full text-left flex items-center gap-3 p-4 bg-white rounded-2xl border border-slate-100 hover:border-emerald-300">
              <div className="flex-1"><p className="font-black">{p.name}</p><p className="text-xs text-slate-400">{place(p.district)} · STIR {p.stir} · {t('Litsenziya')}: {p.license_no} ({p.license_valid_until})</p></div>
              <Badge tone={p.status === 'verified' ? 'emerald' : p.status === 'pending' ? 'amber' : 'red'}>{p.status}</Badge>
            </button>
          ))}
        </div>
      )}
      <Modal open={!!open} onClose={() => setOpen(null)} title={open?.name || ''} wide>
        {open && (
          <div className="space-y-4 text-sm">
            {error && <Alert tone="red">{error}</Alert>}
            <dl className="grid sm:grid-cols-2 gap-3">
              {[[t('Manzil'), `${place(open.district)}, ${open.address}`], ['STIR', open.stir], [t('Telefon'), open.phone], [t('Ish vaqti'), open.work_hours],
                [t('Litsenziya'), `${open.license_no} · ${open.license_valid_until}`], [t('Yetkazish'), open.delivery_mode]].map(([k, v]) => (
                <div key={k}><dt className="text-xs uppercase font-bold text-slate-400">{k}</dt><dd>{v}</dd></div>
              ))}
            </dl>
            <div>
              <p className="text-xs uppercase font-bold text-slate-400 mb-2">{t('Hujjatlar')}</p>
              {open.documents.map((d) => <Button key={d.id} size="sm" variant="secondary" className="mr-2 mb-2" onClick={() => openDoc(open, d.id)}><FileText className="h-4 w-4" />{d.doc_code}: {d.filename}</Button>)}
            </div>
            <Alert tone="blue">{t("Tekshiring: hujjat haqiqiy, faoliyat turi agro-kimyo savdosiga mos, muddati amal qiladi.")}</Alert>
            <Field label={t('Izoh (dorixonaga ko\'rinadi)')}><Textarea value={note} onChange={(e) => setNote(e.target.value)} /></Field>
            <div className="flex flex-wrap gap-2">
              {open.status !== 'verified' && <Button onClick={() => act(open, 'verify')}>{t('Tasdiqlash')}</Button>}
              {open.status === 'pending' && <Button variant="danger" onClick={() => act(open, 'reject')}>{t('Rad etish')}</Button>}
              {open.status === 'verified' && <Button variant="danger" onClick={() => act(open, 'suspend')}>{t("To'xtatish")}</Button>}
            </div>
            <div className="flex gap-2 items-end pt-3 border-t border-slate-100">
              <Field label={t("Shaxsiy komissiya (0–0.5, bo'sh = umumiy)")} className="flex-1"><Input type="number" step="0.01" min={0} max={0.5} value={rate} onChange={(e) => setRate(e.target.value)} /></Field>
              <Button variant="secondary" onClick={async () => { try { await api(`/api/admin/pharmacies/${open.id}/commission`, { method: 'PUT', json: { rate: rate === '' ? null : Number(rate) } }); load(); setOpen(null); } catch (e) { setError(errText(e)); } }}>{t('Saqlash')}</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

const ProductsTab: React.FC = () => {
  const { t } = useI18n();
  const errText = useErrorText();
  const [items, setItems] = useState<Product[] | null>(null);
  const [edit, setEdit] = useState<Partial<Product> | null>(null);
  const [error, setError] = useState('');
  const load = () => api<Product[]>('/api/admin/products').then(setItems);
  useEffect(() => { load(); }, []);
  const save = async () => {
    setError('');
    try {
      const body = { name: edit!.name, registry_no: edit!.registry_no, active_substance: edit!.active_substance, manufacturer: edit!.manufacturer, pack_size: edit!.pack_size, category: edit!.category || 'other', is_active: edit!.is_active ?? true };
      await api(edit!.id ? `/api/admin/products/${edit!.id}` : '/api/admin/products', { method: edit!.id ? 'PUT' : 'POST', json: body });
      setEdit(null);
      load();
    } catch (e) {
      setError(errText(e));
    }
  };
  const set = (k: keyof Product) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setEdit({ ...edit, [k]: e.target.value });
  return (
    <div className="space-y-4">
      <Button size="sm" onClick={() => { setEdit({ category: 'fungicide', is_active: true }); setError(''); }}><Plus className="h-4 w-4" />{t('Mahsulot')}</Button>
      {!items ? <Spinner /> : (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-400 text-left"><tr><th className="p-3">{t('Nomi')}</th><th className="p-3">{t("Ro'yxat raqami")}</th><th className="p-3">{t('Modda')}</th><th className="p-3">{t('Toifa')}</th><th /></tr></thead>
            <tbody>{items.map((p) => (
              <tr key={p.id} className={`border-t border-slate-50 ${p.is_active ? '' : 'opacity-50'}`}>
                <td className="p-3 font-bold">{p.name}</td><td className="p-3 font-mono">{p.registry_no}</td><td className="p-3">{p.active_substance}</td><td className="p-3">{categoryLabel(t, p.category)}</td>
                <td className="p-3"><Button size="sm" variant="ghost" onClick={() => { setEdit(p); setError(''); }}>{t('Tahrirlash')}</Button></td>
              </tr>
            ))}</tbody>
          </table>
        </Card>
      )}
      <Modal open={!!edit} onClose={() => setEdit(null)} title={edit?.id ? t('Mahsulotni tahrirlash') : t('Yangi mahsulot')}>
        {edit && (
          <div className="space-y-3">
            {error && <Alert tone="red">{error}</Alert>}
            <Field label={t('Nomi')}><Input value={edit.name || ''} onChange={set('name')} /></Field>
            <Field label={t("Davlat ro'yxati raqami (majburiy)")}><Input value={edit.registry_no || ''} onChange={set('registry_no')} /></Field>
            <Field label={t("Ta'sir qiluvchi modda")}><Input value={edit.active_substance || ''} onChange={set('active_substance')} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t('Ishlab chiqaruvchi')}><Input value={edit.manufacturer || ''} onChange={set('manufacturer')} /></Field>
              <Field label={t("O'ram")}><Input value={edit.pack_size || ''} onChange={set('pack_size')} /></Field>
            </div>
            <Field label={t('Toifa')}>
              <Select value={edit.category} onChange={set('category')}>
                {['fungicide', 'insecticide', 'herbicide', 'fertilizer', 'biological', 'other'].map((c) => <option key={c} value={c}>{categoryLabel(t, c)}</option>)}
              </Select>
            </Field>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={edit.is_active ?? true} onChange={(e) => setEdit({ ...edit, is_active: e.target.checked })} />{t('Faol')}</label>
            <Button onClick={save}>{t('Saqlash')}</Button>
          </div>
        )}
      </Modal>
    </div>
  );
};

const DisputesTab: React.FC = () => {
  const { t, lang } = useI18n();
  const [items, setItems] = useState<any[] | null>(null);
  const [notes, setNotes] = useState<Record<number, string>>({});
  const load = () => api<any[]>('/api/admin/disputes').then(setItems);
  useEffect(() => { load(); }, []);
  const resolve = async (id: number, resolution: string) => {
    await api(`/api/admin/disputes/${id}/resolve`, { json: { resolution, note: notes[id] || '' } });
    load();
  };
  if (!items) return <Spinner />;
  return items.length === 0 ? <Card><Empty title={t("Ochiq nizolar yo'q")} /></Card> : (
    <div className="space-y-3">
      {items.map((d) => (
        <Card key={d.id} className="p-5 space-y-2">
          <div className="flex flex-wrap gap-2 items-center"><b>{t('Buyurtma #{id}', { id: d.order?.id })}</b><Badge tone="violet">{d.reason}</Badge><span className="text-xs text-slate-400">{dateTime(d.created_at, lang)}</span></div>
          <p className="text-sm">{d.description}</p>
          <p className="text-xs text-slate-500">{d.order?.pharmacy?.name} · {d.order?.items.map((i: any) => `${i.name} ×${i.qty}`).join(', ')} · {money(d.order?.total_uzs, lang)} · {d.order?.phone}</p>
          <Textarea placeholder={t('Qaror izohi')} value={notes[d.id] || ''} onChange={(e) => setNotes({ ...notes, [d.id]: e.target.value })} />
          <div className="flex gap-2"><Button size="sm" onClick={() => resolve(d.id, 'resolved')}>{t('Hal qilindi')}</Button><Button size="sm" variant="danger" onClick={() => resolve(d.id, 'refunded')}>{t('Pul qaytarildi')}</Button></div>
        </Card>
      ))}
    </div>
  );
};

const PayoutsTab: React.FC = () => {
  const { t, lang } = useI18n();
  const [items, setItems] = useState<any[] | null>(null);
  const [from, setFrom] = useState(todayIso(-7));
  const [to, setTo] = useState(todayIso(-1));
  const load = () => api<any[]>('/api/admin/payouts').then(setItems);
  useEffect(() => { load(); }, []);
  return (
    <div className="space-y-4">
      <Card className="p-5 flex flex-wrap gap-3 items-end">
        <Field label={t('Dan')}><Input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
        <Field label={t('Gacha')}><Input type="date" value={to} onChange={(e) => setTo(e.target.value)} /></Field>
        <Button onClick={async () => { await api('/api/admin/payouts/generate', { json: { period_from: from, period_to: to } }); load(); }}>{t('Hisobot yaratish')}</Button>
        <p className="text-xs text-slate-400 w-full">{t("Har dushanba o'tgan hafta uchun avtomatik yaratiladi. Naqd buyurtmalarda pul dorixonada qoladi — komissiya undiriladi.")}</p>
      </Card>
      {!items ? <Spinner /> : items.length === 0 ? <Card><Empty title={t("Hisobotlar yo'q")} /></Card> : (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-400 text-left"><tr><th className="p-3">{t('Dorixona')}</th><th className="p-3">{t('Davr')}</th><th className="p-3">{t('Buyurtma')}</th><th className="p-3">{t('Tushum')}</th><th className="p-3">{t('Komissiya')}</th><th className="p-3">{t('Dorixonaga')}</th><th className="p-3">{t('Holat')}</th></tr></thead>
            <tbody>{items.map((p) => (
              <tr key={p.id} className="border-t border-slate-50">
                <td className="p-3 font-bold">{p.pharmacy_name}</td><td className="p-3">{p.period_from} – {p.period_to}</td><td className="p-3">{p.orders_count}</td>
                <td className="p-3">{money(p.gross_uzs, lang)}</td><td className="p-3">{money(p.platform_fee_uzs, lang)}</td><td className="p-3">{money(p.amount_uzs, lang)}</td>
                <td className="p-3">{p.status === 'paid' ? <Badge tone="emerald">{t("Hisob-kitob qilindi")}</Badge> : <Button size="sm" variant="secondary" onClick={async () => { await api(`/api/admin/payouts/${p.id}/mark-paid`, { method: 'POST' }); load(); }}>{t('Belgilash')}</Button>}</td>
              </tr>
            ))}</tbody>
          </table>
        </Card>
      )}
    </div>
  );
};

const OrdersTab: React.FC = () => {
  const { t, lang } = useI18n();
  const [items, setItems] = useState<Order[] | null>(null);
  useEffect(() => { api<Order[]>('/api/admin/orders').then(setItems); }, []);
  if (!items) return <Spinner />;
  return items.length === 0 ? <Card><Empty title={t("Buyurtma yo'q")} /></Card> : (
    <Card className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-xs uppercase text-slate-400 text-left"><tr><th className="p-3">#</th><th className="p-3">{t('Sana')}</th><th className="p-3">{t('Dorixona')}</th><th className="p-3">{t('Summa')}</th><th className="p-3">{t('Komissiya')}</th><th className="p-3">{t('Holat')}</th></tr></thead>
        <tbody>{items.map((o) => (
          <tr key={o.id} className="border-t border-slate-50">
            <td className="p-3">{o.id}</td><td className="p-3">{dateTime(o.created_at, lang)}</td><td className="p-3">{o.pharmacy?.name}</td>
            <td className="p-3">{money(o.total_uzs, lang)}</td><td className="p-3">{money(o.platform_fee_uzs, lang)}</td>
            <td className="p-3"><Badge tone={orderStatusTone(o.status)}>{orderStatusLabel(t, o.status, o.fulfillment)}</Badge></td>
          </tr>
        ))}</tbody>
      </table>
    </Card>
  );
};

const AdminPage: React.FC = () => {
  const { t } = useI18n();
  const config = useConfig();
  const { user } = useAuth();
  const isSuper = user?.role === 'superadmin';
  const [params, setParams] = useSearchParams();
  const tabs = [
    { id: 'overview', label: t("Ko'rsatkichlar") },
    { id: 'users', label: t('Foydalanuvchilar') },
    ...(config.pharmacy_enabled ? [
      { id: 'pharmacies', label: t('Dorixonalar') }, { id: 'products', label: t('Mahsulotlar') },
      { id: 'orders', label: t('Buyurtmalar') }, { id: 'disputes', label: t('Nizolar') }, { id: 'payouts', label: t('Hisob-kitob') },
    ] : []),
    ...(isSuper ? [
      { id: 'system', label: t('Tizim') }, { id: 'settings', label: t('Sozlamalar') },
      { id: 'audit', label: t('Audit jurnali') }, { id: 'export', label: t('Eksport') },
    ] : []),
  ];
  const requested = params.get('tab') || 'overview';
  const tab = tabs.some((x) => x.id === requested) ? requested : 'overview';
  return (
    <Page wide>
      <PageHeader eyebrow={isSuper ? t('Super admin') : t('Admin panel')} title={t('Boshqaruv')} />
      <Tabs tabs={tabs} value={tab} onChange={(id) => setParams({ tab: id })} />
      {tab === 'overview' && <DashboardTab />}
      {tab === 'users' && <UsersTab />}
      {tab === 'system' && <SystemTab />}
      {tab === 'settings' && <SettingsTab />}
      {tab === 'audit' && <AuditTab />}
      {tab === 'export' && <ExportTab />}
      {tab === 'pharmacies' && <PharmaciesTab />}
      {tab === 'products' && <ProductsTab />}
      {tab === 'orders' && <OrdersTab />}
      {tab === 'disputes' && <DisputesTab />}
      {tab === 'payouts' && <PayoutsTab />}
    </Page>
  );
};

export default AdminPage;
