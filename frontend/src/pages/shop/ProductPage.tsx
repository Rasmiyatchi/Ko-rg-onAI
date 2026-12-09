import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { CheckoutForm, FulfillmentSwitch, OfferCard } from '../../components/Checkout';
import { Alert, Badge, Card, Empty, Field, Modal, Page, Select, Spinner } from '../../components/ui';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useConfig, usePlaceName } from '../../lib/config';
import { useI18n } from '../../lib/i18n';
import { categoryLabel } from '../../lib/orders';
import type { Offer, Product } from '../../types';

const ProductPage: React.FC = () => {
  const { id } = useParams();
  const { t } = useI18n();
  const { user } = useAuth();
  const config = useConfig();
  const place = usePlaceName();
  const [product, setProduct] = useState<Product | null>(null);
  const [district, setDistrict] = useState(user?.district || config.districts[0]?.id || '');
  const [fulfillment, setFulfillment] = useState<'delivery' | 'pickup'>('delivery');
  const [offers, setOffers] = useState<Offer[] | null>(null);
  const [picked, setPicked] = useState<Offer | null>(null);

  useEffect(() => {
    api<Product>(`/api/products/${id}`).then(setProduct).catch(() => setProduct(null));
  }, [id]);
  useEffect(() => {
    let alive = true;
    setOffers(null);
    api<Offer[]>(`/api/products/${id}/offers?district=${district}&fulfillment=${fulfillment}`)
      .then((o) => alive && setOffers(o)).catch(() => alive && setOffers([]));
    return () => { alive = false; };
  }, [id, district, fulfillment]);

  if (!product) return <Spinner />;
  return (
    <Page>
      <Link to="/shop" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 mb-6"><ArrowLeft className="h-4 w-4" />{t('Katalog')}</Link>
      <Card className="p-6 md:p-8 mb-6">
        <Badge>{categoryLabel(t, product.category)}</Badge>
        <h1 className="text-3xl md:text-4xl font-black mt-3">{product.name}</h1>
        <dl className="grid sm:grid-cols-3 gap-4 mt-6 text-sm">
          <div><dt className="text-xs uppercase font-bold text-slate-400">{t("Ta'sir qiluvchi modda")}</dt><dd className="font-semibold">{product.active_substance || '—'}</dd></div>
          <div><dt className="text-xs uppercase font-bold text-slate-400">{t("Davlat ro'yxati raqami")}</dt><dd className="font-mono">{product.registry_no}</dd></div>
          <div><dt className="text-xs uppercase font-bold text-slate-400">{t("Ishlab chiqaruvchi / o'ram")}</dt><dd>{[product.manufacturer, product.pack_size].filter(Boolean).join(' · ') || '—'}</dd></div>
        </dl>
        <div className="mt-6"><Alert tone="red">{t("Dorini ishlatishdan oldin yorliqni o'qing va agronomga murojaat qiling.")}</Alert></div>
      </Card>
      <div className="grid sm:grid-cols-2 gap-3 mb-4">
        <Field label={t('Tumaningiz')}>
          <Select value={district} onChange={(e) => setDistrict(e.target.value)}>
            {config.districts.map((d) => <option key={d.id} value={d.id}>{place(d.id)}</option>)}
          </Select>
        </Field>
        <Field label={t('Qabul qilish usuli')}><FulfillmentSwitch value={fulfillment} onChange={setFulfillment} /></Field>
      </div>
      {offers === null ? <Spinner /> : offers.length === 0 ? (
        <Card><Empty title={t("Hozircha taklif yo'q")} text={t('Bu tumanga yetkazadigan tasdiqlangan dorixona topilmadi. "Olib ketish" ni tanlab ko\'ring.')} /></Card>
      ) : (
        <div className="space-y-3">{offers.map((o) => <OfferCard key={o.stock_id} offer={o} onPick={() => setPicked(o)} />)}</div>
      )}
      <Modal open={!!picked} onClose={() => setPicked(null)} title={t('Buyurtma')}>
        {picked && (user ? <CheckoutForm offer={picked} product={product} fulfillment={fulfillment} district={district} /> :
          <Alert tone="blue">{t('Buyurtma berish uchun tizimga kiring.')} <Link to={`/login?next=/shop/product/${product.id}`} className="font-bold underline">{t('Kirish')}</Link></Alert>)}
      </Modal>
    </Page>
  );
};

export default ProductPage;
