import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapPin, Star, Store, Truck } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { useConfig, usePlaceName } from '../lib/config';
import { money } from '../lib/format';
import { useI18n } from '../lib/i18n';
import type { Offer, Order, Product, Treatment } from '../types';
import { Alert, Badge, Button, Empty, Field, Input, Modal, Select, Spinner, Textarea, useErrorText } from './ui';

export const FulfillmentSwitch: React.FC<{ value: 'delivery' | 'pickup'; onChange: (v: 'delivery' | 'pickup') => void }> = ({ value, onChange }) => {
  const { t } = useI18n();
  return (
    <div className="grid grid-cols-2 gap-2">
      {(['delivery', 'pickup'] as const).map((v) => (
        <button key={v} type="button" onClick={() => onChange(v)}
          className={`flex items-center justify-center gap-2 p-3 rounded-xl border-2 text-sm font-bold ${value === v ? 'border-emerald-500 bg-emerald-50 text-emerald-800' : 'border-slate-200 text-slate-600'}`}>
          {v === 'delivery' ? <Truck className="h-4 w-4" /> : <Store className="h-4 w-4" />}
          {v === 'delivery' ? t('Yetkazib berish') : t('Olib ketish')}
        </button>
      ))}
    </div>
  );
};

export const OfferCard: React.FC<{ offer: Offer; onPick?: () => void }> = ({ offer, onPick }) => {
  const { t, lang } = useI18n();
  const place = usePlaceName();
  return (
    <div className="flex flex-col sm:flex-row sm:items-center gap-3 p-4 rounded-2xl border border-slate-100 bg-white">
      <div className="flex-1 min-w-0">
        <p className="font-black text-slate-900 truncate">{offer.pharmacy.name}</p>
        <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5"><MapPin className="h-3 w-3" />{place(offer.pharmacy.district)} · {offer.pharmacy.address}</p>
        <div className="flex flex-wrap gap-2 mt-2">
          {offer.pharmacy.rating_count > 0 && <Badge tone="amber"><Star className="h-3 w-3" />{offer.pharmacy.rating_avg.toFixed(1)}</Badge>}
          {offer.can_deliver && <Badge tone="emerald"><Truck className="h-3 w-3" />{offer.delivery_fee_uzs ? money(offer.delivery_fee_uzs, lang) : t('bepul')} · {t('{h} soat', { h: offer.eta_hours ?? '' })}</Badge>}
          {offer.distance_km != null && <Badge tone="slate">{offer.distance_km} km</Badge>}
          <Badge tone="slate">{t('Qoldiq: {n}', { n: offer.qty_available })}</Badge>
        </div>
      </div>
      <div className="flex sm:flex-col items-center sm:items-end justify-between gap-2">
        <span className="text-xl font-black text-emerald-700">{money(offer.price_uzs, lang)}</span>
        {onPick && <Button size="sm" onClick={onPick}>{t('Tanlash')}</Button>}
      </div>
    </div>
  );
};

export const CheckoutForm: React.FC<{ offer: Offer; product: Product; fulfillment: 'delivery' | 'pickup'; district: string; diagnosisId?: number; onBack?: () => void }> = ({
  offer, product, fulfillment, district, diagnosisId, onBack,
}) => {
  const { t, lang } = useI18n();
  const errText = useErrorText();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [qty, setQty] = useState(1);
  const [address, setAddress] = useState('');
  const [phone, setPhone] = useState(user?.phone || '');
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const subtotal = offer.price_uzs * qty;
  const fee = fulfillment === 'delivery' ? offer.delivery_fee_uzs || 0 : 0;
  const belowMin = fulfillment === 'delivery' && offer.min_order_uzs != null && subtotal < offer.min_order_uzs;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const o = await api<Order>('/api/orders', {
        json: { pharmacy_id: offer.pharmacy.id, items: [{ product_id: product.id, qty }], fulfillment, district, address, phone, comment, diagnosis_id: diagnosisId, payment_method: 'cash' },
      });
      navigate(`/orders/${o.id}`);
    } catch (err) {
      setError(errText(err));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="p-4 rounded-2xl bg-slate-50">
        <p className="font-black">{product.name}</p>
        <p className="text-xs text-slate-500">{t("Ro'yxat raqami")}: <span className="font-mono">{product.registry_no}</span> · {offer.pharmacy.name}</p>
      </div>
      {error && <Alert tone="red">{error}</Alert>}
      <div className="grid grid-cols-2 gap-4">
        <Field label={t('Soni')}>
          <Input type="number" min={1} max={offer.qty_available} value={qty} onChange={(e) => setQty(Math.max(1, Math.min(offer.qty_available, Number(e.target.value) || 1)))} />
        </Field>
        <Field label={t('Telefon')}>
          <Input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} required />
        </Field>
      </div>
      {fulfillment === 'delivery' ? (
        <Field label={t('Yetkazish manzili')}>
          <Textarea value={address} onChange={(e) => setAddress(e.target.value)} required placeholder={t("Qishloq/mahalla, ko'cha, uy")} />
        </Field>
      ) : (
        <Alert tone="blue">{t('Olib ketish manzili: {a}', { a: offer.pharmacy.address })} · {offer.pharmacy.work_hours}</Alert>
      )}
      <Field label={t('Izoh (ixtiyoriy)')}><Input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={500} /></Field>
      <div className="rounded-2xl border border-slate-100 p-4 text-sm space-y-1">
        <div className="flex justify-between"><span>{t('Mahsulot')}</span><span>{money(subtotal, lang)}</span></div>
        <div className="flex justify-between"><span>{t('Yetkazib berish')}</span><span>{money(fee, lang)}</span></div>
        <div className="flex justify-between font-black text-base pt-2 border-t border-slate-100"><span>{t('Jami')}</span><span>{money(subtotal + fee, lang)}</span></div>
        <p className="text-xs text-slate-400 pt-1">{t("To'lov: yetkazib berilganda naqd pul.")}</p>
      </div>
      {belowMin && <Alert tone="amber">{t('Minimal buyurtma: {m}', { m: money(offer.min_order_uzs, lang) })}</Alert>}
      <div className="flex gap-2">
        {onBack && <Button type="button" variant="secondary" onClick={onBack}>{t('Orqaga')}</Button>}
        <Button type="submit" className="flex-1" loading={busy} disabled={belowMin}>{t('Buyurtma berish')}</Button>
      </div>
    </form>
  );
};

interface OfferGroup { product: Product; is_analog: boolean; analog_of: Product | null; offers: Offer[] }

export const TreatmentBuyModal: React.FC<{ treatment: Treatment; diagnosisId?: number; onClose: () => void }> = ({ treatment, diagnosisId, onClose }) => {
  const { t, tx } = useI18n();
  const { user } = useAuth();
  const config = useConfig();
  const place = usePlaceName();
  const [district, setDistrict] = useState(user?.district || config.districts[0]?.id || '');
  const [fulfillment, setFulfillment] = useState<'delivery' | 'pickup'>('delivery');
  const [groups, setGroups] = useState<OfferGroup[] | null>(null);
  const [picked, setPicked] = useState<{ offer: Offer; product: Product } | null>(null);

  useEffect(() => {
    let alive = true;
    setGroups(null);
    api<OfferGroup[]>(`/api/treatments/${treatment.id}/offers?district=${district}&fulfillment=${fulfillment}`)
      .then((g) => alive && setGroups(g)).catch(() => alive && setGroups([]));
    return () => { alive = false; };
  }, [treatment.id, district, fulfillment]);

  if (!user) {
    return <Modal open onClose={onClose} title={t('Sotib olish')}><Alert tone="blue">{t('Buyurtma berish uchun tizimga kiring.')}</Alert></Modal>;
  }
  return (
    <Modal open onClose={onClose} title={tx(treatment.product_name) || t('Sotib olish')} wide>
      {picked ? (
        <CheckoutForm offer={picked.offer} product={picked.product} fulfillment={fulfillment} district={district} diagnosisId={diagnosisId} onBack={() => setPicked(null)} />
      ) : (
        <div className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label={t('Tumaningiz')}>
              <Select value={district} onChange={(e) => setDistrict(e.target.value)}>
                {config.districts.map((d) => <option key={d.id} value={d.id}>{place(d.id)}</option>)}
              </Select>
            </Field>
            <Field label={t('Qabul qilish usuli')}><FulfillmentSwitch value={fulfillment} onChange={setFulfillment} /></Field>
          </div>
          {groups === null ? <Spinner /> : groups.length === 0 ? (
            <Empty title={t('Hozircha sotuvda yo\'q')} text={t('Tanlangan tumanda bu vositani sotadigan tasdiqlangan dorixona topilmadi.')} />
          ) : groups.map((g) => (
            <div key={g.product.id} className="space-y-2">
              <div className="flex items-center gap-2">
                <p className="font-black">{g.product.name}</p>
                {g.is_analog && <Badge tone="violet">{t('Agronom tasdiqlagan analog')}</Badge>}
              </div>
              {g.is_analog && g.analog_of && <p className="text-xs text-slate-500">{t('{name} topilmadi — xuddi shu ta\'sir qiluvchi moddali analog.', { name: g.analog_of.name })}</p>}
              {g.offers.map((o) => <OfferCard key={o.stock_id} offer={o} onPick={() => setPicked({ offer: o, product: g.product })} />)}
            </div>
          ))}
        </div>
      )}
    </Modal>
  );
};
