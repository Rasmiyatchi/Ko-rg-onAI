import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Phone, Star } from 'lucide-react';
import { OfferCard } from '../../components/Checkout';
import { Alert, Badge, Button, Card, Field, Modal, Page, Select, Spinner, Textarea, useErrorText } from '../../components/ui';
import { api } from '../../lib/api';
import { usePlaceName } from '../../lib/config';
import { dateTime, money } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { orderStatusLabel, orderStatusTone } from '../../lib/orders';
import type { Offer, Order } from '../../types';

interface Alt { product_id: number; name: string; qty: number; offers: Offer[] }

const OrderPage: React.FC = () => {
  const { id } = useParams();
  const { t, lang } = useI18n();
  const errText = useErrorText();
  const place = usePlaceName();
  const [o, setO] = useState<Order | null>(null);
  const [alts, setAlts] = useState<Alt[] | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [disputeOpen, setDisputeOpen] = useState(false);
  const [dispute, setDispute] = useState({ reason: 'not_delivered', description: '' });
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');

  const load = () => api<Order>(`/api/orders/${id}`).then((x) => {
    setO(x);
    if (x.status === 'rejected_by_pharmacy') api<Alt[]>(`/api/orders/${id}/alternatives`).then(setAlts).catch(() => setAlts([]));
  });
  useEffect(() => {
    load().catch((e) => setError(errText(e)));
    const timer = setInterval(() => load().catch(() => undefined), 15000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const act = async (path: string, json?: unknown) => {
    setBusy(true);
    setError('');
    try {
      await api(`/api/orders/${id}/${path}`, { method: 'POST', json: json ?? {} });
      await load();
    } catch (e) {
      setError(errText(e));
    } finally {
      setBusy(false);
    }
  };

  if (!o) return error ? <Page><Alert tone="red">{error}</Alert></Page> : <Spinner />;
  const reasons: Record<string, string> = {
    not_delivered: t('Yetkazilmadi'), expired: t("Mahsulot muddati o'tgan"), no_label: t("Yorlig'i yo'q"),
    wrong_item: t("Boshqa mahsulot keldi"), damaged: t('Shikastlangan'), other: t('Boshqa'),
  };

  return (
    <Page>
      <Link to="/orders" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{t('Buyurtmalarim')}</Link>
      <div className="flex flex-wrap items-center gap-3 mb-6">
        <h1 className="text-3xl font-black">{t('Buyurtma #{id}', { id: o.id })}</h1>
        <Badge tone={orderStatusTone(o.status)}>{orderStatusLabel(t, o.status, o.fulfillment)}</Badge>
      </div>
      {error && <div className="mb-4"><Alert tone="red">{error}</Alert></div>}

      <div className="grid md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <Card className="p-6">
            <table className="w-full text-sm">
              <tbody>
                {o.items.map((i) => (
                  <tr key={i.product_id} className="border-b border-slate-50">
                    <td className="py-2"><p className="font-bold">{i.name}</p><p className="text-xs text-slate-400 font-mono">{i.registry_no}</p></td>
                    <td className="py-2 text-right">×{i.qty}</td>
                    <td className="py-2 text-right font-semibold">{money(i.price_uzs * i.qty, lang)}</td>
                  </tr>
                ))}
                <tr><td className="pt-3" colSpan={2}>{t('Yetkazib berish')}</td><td className="pt-3 text-right">{money(o.delivery_fee_uzs, lang)}</td></tr>
                <tr><td className="pt-1 font-black" colSpan={2}>{t('Jami')}</td><td className="pt-1 text-right font-black text-lg">{money(o.total_uzs, lang)}</td></tr>
              </tbody>
            </table>
            <p className="text-xs text-slate-400 mt-3">{t("To'lov: yetkazib berilganda naqd pul.")}</p>
          </Card>

          {o.status === 'shipped' && (
            <Card className="p-6">
              <p className="mb-3 font-bold">{o.fulfillment === 'pickup' ? t('Mahsulotni olib ketdingizmi?') : t('Mahsulotni oldingizmi?')}</p>
              <Button onClick={() => act('confirm-delivery')} loading={busy}>{t('Ha, qabul qildim')}</Button>
            </Card>
          )}
          {o.status === 'created' && <Button variant="secondary" onClick={() => act('cancel')} loading={busy}>{t('Buyurtmani bekor qilish')}</Button>}
          {['delivered', 'paid_cash'].includes(o.status) && (
            <Card className="p-6 space-y-4">
              {!o.review ? (
                <div>
                  <p className="font-black mb-2">{t('Dorixonani baholang')}</p>
                  <div className="flex gap-1 mb-3">{[1, 2, 3, 4, 5].map((n) => (
                    <button key={n} onClick={() => setRating(n)} aria-label={`${n}`}><Star className={`h-7 w-7 ${n <= rating ? 'fill-amber-400 text-amber-400' : 'text-slate-300'}`} /></button>
                  ))}</div>
                  <Textarea value={comment} onChange={(e) => setComment(e.target.value)} placeholder={t('Izoh (ixtiyoriy)')} />
                  <Button className="mt-3" size="sm" onClick={() => act('review', { rating, comment })} loading={busy}>{t('Yuborish')}</Button>
                </div>
              ) : <p className="text-sm text-slate-600">{t('Bahoingiz: {r}/5', { r: o.review.rating })}</p>}
              {!o.dispute && <Button variant="ghost" size="sm" onClick={() => setDisputeOpen(true)}>{t('Muammo bormi?')}</Button>}
            </Card>
          )}
          {o.dispute && (
            <Alert tone="violet" title={t('Muammo: {r}', { r: reasons[o.dispute.reason] || o.dispute.reason })}>
              {o.dispute.description}
              {o.dispute.resolution_note && <p className="mt-1"><b>{t('Admin javobi')}:</b> {o.dispute.resolution_note}</p>}
            </Alert>
          )}
          {o.status === 'rejected_by_pharmacy' && (
            <Card className="p-6">
              <h3 className="font-black mb-1">{t('Boshqa dorixonalar')}</h3>
              <p className="text-sm text-slate-500 mb-4">{o.events?.slice(-1)[0]?.note === 'auto_timeout' ? t('Dorixona belgilangan vaqtda javob bermadi.') : t('Dorixona buyurtmani rad etdi.')}</p>
              {alts === null ? <Spinner /> : alts.every((a) => a.offers.length === 0) ? <p className="text-sm text-slate-500">{t('Hozircha boshqa taklif topilmadi.')}</p> : alts.map((a) => (
                <div key={a.product_id} className="space-y-2 mb-4">
                  <p className="font-bold">{a.name}</p>
                  {a.offers.map((of) => (
                    <Link key={of.stock_id} to={`/shop/product/${a.product_id}`}><OfferCard offer={of} /></Link>
                  ))}
                </div>
              ))}
            </Card>
          )}
        </div>
        <div className="space-y-6">
          <Card className="p-6 text-sm space-y-2">
            <p className="font-black text-base">{o.pharmacy?.name}</p>
            <p className="text-slate-500">{o.pharmacy?.address}</p>
            {o.pharmacy?.phone && <a href={`tel:${o.pharmacy.phone}`} className="inline-flex items-center gap-2 font-bold text-emerald-700"><Phone className="h-4 w-4" />{o.pharmacy.phone}</a>}
            <hr className="border-slate-100" />
            <p><span className="text-slate-400">{t('Usul')}:</span> {o.fulfillment === 'pickup' ? t('Olib ketish') : t('Yetkazib berish')}</p>
            <p><span className="text-slate-400">{t('Tuman')}:</span> {place(o.district)}</p>
            {o.address && <p><span className="text-slate-400">{t('Manzil')}:</span> {o.address}</p>}
            {o.eta_hours && <p><span className="text-slate-400">{t('Taxminiy muddat')}:</span> {t('{h} soat', { h: o.eta_hours })}</p>}
          </Card>
          <Card className="p-6">
            <p className="font-black mb-3">{t('Holatlar tarixi')}</p>
            <ol className="space-y-3 border-l-2 border-slate-100 pl-4">
              {(o.events || []).map((e, i) => (
                <li key={i} className="text-sm">
                  <p className="font-bold">{orderStatusLabel(t, e.status, o.fulfillment)}</p>
                  <p className="text-xs text-slate-400">{dateTime(e.created_at, lang)}{e.note && e.note !== 'auto_timeout' ? ` · ${e.note}` : ''}</p>
                </li>
              ))}
            </ol>
          </Card>
        </div>
      </div>

      <Modal open={disputeOpen} onClose={() => setDisputeOpen(false)} title={t('Muammo haqida xabar berish')}>
        <div className="space-y-4">
          <Field label={t('Sabab')}>
            <Select value={dispute.reason} onChange={(e) => setDispute({ ...dispute, reason: e.target.value })}>
              {Object.entries(reasons).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </Select>
          </Field>
          <Field label={t('Tafsilot')}><Textarea value={dispute.description} onChange={(e) => setDispute({ ...dispute, description: e.target.value })} /></Field>
          <Button onClick={async () => { await act('dispute', dispute); setDisputeOpen(false); }} loading={busy}>{t('Yuborish')}</Button>
        </div>
      </Modal>
    </Page>
  );
};

export default OrderPage;
