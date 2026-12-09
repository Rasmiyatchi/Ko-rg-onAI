import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Package } from 'lucide-react';
import { Badge, Card, Empty, Page, PageHeader, Spinner } from '../../components/ui';
import { api } from '../../lib/api';
import { dateTime, money } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { orderStatusLabel, orderStatusTone } from '../../lib/orders';
import type { Order } from '../../types';

const OrdersPage: React.FC = () => {
  const { t, lang } = useI18n();
  const [orders, setOrders] = useState<Order[] | null>(null);
  useEffect(() => {
    api<Order[]>('/api/orders').then(setOrders).catch(() => setOrders([]));
  }, []);
  return (
    <Page>
      <PageHeader eyebrow={t('Agro dorixona')} title={t('Buyurtmalarim')} />
      {orders === null ? <Spinner /> : orders.length === 0 ? (
        <Card><Empty icon={<Package />} title={t("Hali buyurtma yo'q")} action={<Link to="/shop" className="text-emerald-700 font-bold">{t('Katalogga o\'tish')}</Link>} /></Card>
      ) : (
        <div className="space-y-3">
          {orders.map((o) => (
            <Link key={o.id} to={`/orders/${o.id}`} className="flex flex-col sm:flex-row sm:items-center gap-2 p-5 bg-white rounded-2xl border border-slate-100 hover:border-emerald-300">
              <div className="flex-1">
                <p className="font-black">#{o.id} · {o.pharmacy?.name}</p>
                <p className="text-xs text-slate-400">{dateTime(o.created_at, lang)} · {o.items.map((i) => `${i.name} ×${i.qty}`).join(', ')}</p>
              </div>
              <Badge tone={orderStatusTone(o.status)}>{orderStatusLabel(t, o.status, o.fulfillment)}</Badge>
              <span className="font-black sm:w-32 sm:text-right">{money(o.total_uzs, lang)}</span>
            </Link>
          ))}
        </div>
      )}
    </Page>
  );
};

export default OrdersPage;
