import React, { useEffect, useState } from 'react';
import { CircleMarker, MapContainer, Popup, TileLayer, Tooltip } from 'react-leaflet';
import { AlertTriangle, Info } from 'lucide-react';
import DemoBadge from '../components/DemoBadge';
import { Alert, Badge, Card, Page, PageHeader, Select, Spinner } from '../components/ui';
import { api } from '../lib/api';
import { useConfig, usePlaceName } from '../lib/config';
import { useI18n } from '../lib/i18n';
import type { Disease } from '../types';

interface DistrictStat {
  id: string; uz: string; ru: string; lat: number; lng: number; total: number;
  risk: 'high' | 'medium' | 'low' | 'none';
  top: { disease: Disease; count: number }[];
}

const COLORS = { high: '#ef4444', medium: '#f59e0b', low: '#10b981', none: '#94a3b8' };

const MapPage: React.FC = () => {
  const { t, pick } = useI18n();
  const place = usePlaceName();
  const config = useConfig();
  const [weeks, setWeeks] = useState(4);
  const [data, setData] = useState<DistrictStat[] | null>(null);

  useEffect(() => {
    let alive = true;
    setData(null);
    api<{ districts: DistrictStat[] }>(`/api/map/summary?weeks=${weeks}`)
      .then((r) => alive && setData(r.districts)).catch(() => alive && setData([]));
    return () => { alive = false; };
  }, [weeks]);

  const sorted = (data || []).filter((d) => d.total > 0).sort((a, b) => b.total - a.total);
  const riskLabel = { high: t('Yuqori'), medium: t("O'rtacha"), low: t('Past'), none: t("Ma'lumot yo'q") };

  return (
    <Page wide>
      <PageHeader eyebrow={t('Toshkent viloyati · pilot')} title={t('Hududiy xavf xaritasi')}
        subtitle={t("Tumanlar bo'yicha aniqlangan kasalliklar soni (ishonchli tashxislar asosida). Ob-havo ma'lumotlari keyingi bosqichda qo'shiladi.")}
        actions={
          <Select value={weeks} onChange={(e) => setWeeks(Number(e.target.value))} className="w-auto">
            {[1, 4, 8, 12].map((w) => <option key={w} value={w}>{t('Oxirgi {n} hafta', { n: w })}</option>)}
          </Select>
        } />
      {config.env !== 'prod' && <div className="mb-4 flex items-center gap-2"><DemoBadge label={t('Pilot: dastlabki ma\'lumotlar')} /><span className="text-xs text-slate-400">{t('Lokal demo rejimida sintetik statistika ishlatiladi.')}</span></div>}
      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 h-[520px] p-2 overflow-hidden">
          {data === null ? <Spinner /> : (
            <MapContainer center={[41.1, 69.4]} zoom={8} scrollWheelZoom={false} style={{ height: '100%', width: '100%' }}>
              <TileLayer url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png" attribution="&copy; OpenStreetMap &copy; CARTO" />
              {data.map((d) => (
                <CircleMarker key={d.id} center={[d.lat, d.lng]} radius={d.total ? Math.min(28, 8 + d.total * 1.5) : 6}
                  pathOptions={{ color: COLORS[d.risk], fillColor: COLORS[d.risk], fillOpacity: 0.55, weight: 2 }}>
                  <Tooltip direction="top">{place(d.id)}</Tooltip>
                  <Popup>
                    <p className="font-black mb-1">{place(d.id)}</p>
                    <p className="text-xs mb-2">{t('Jami: {n}', { n: d.total })} · {riskLabel[d.risk]}</p>
                    {d.top.map((x) => <p key={x.disease.slug} className="text-xs">{pick(x.disease, 'name')}: <b>{x.count}</b></p>)}
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          )}
        </Card>
        <div className="space-y-4">
          <Card className="p-6">
            <h3 className="font-black text-lg mb-4 flex items-center gap-2"><AlertTriangle className="h-5 w-5 text-red-500" />{t("Eng ko'p qayd etilgan tumanlar")}</h3>
            {sorted.length === 0 ? <p className="text-sm text-slate-500">{t("Tanlangan davrda ma'lumot yo'q.")}</p> : (
              <ol className="space-y-3">
                {sorted.slice(0, 7).map((d, i) => (
                  <li key={d.id} className="flex items-start gap-3">
                    <span className="h-7 w-7 rounded-lg bg-slate-900 text-white text-xs font-black flex items-center justify-center shrink-0">{i + 1}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between"><span className="font-bold">{place(d.id)}</span><span className="font-black">{d.total}</span></div>
                      <p className="text-xs text-slate-500 truncate">{d.top.map((x) => pick(x.disease, 'name')).join(', ')}</p>
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </Card>
          <Card className="p-6">
            <div className="flex flex-wrap gap-2">
              {(['high', 'medium', 'low', 'none'] as const).map((r) => <Badge key={r} tone={r === 'high' ? 'red' : r === 'medium' ? 'amber' : r === 'low' ? 'emerald' : 'slate'}>{riskLabel[r]}</Badge>)}
            </div>
            <div className="mt-4"><Alert tone="blue" icon={<Info className="h-5 w-5" />}>{t("Xavf darajasi oddiy hisob: 10+ holat — yuqori, 3+ — o'rtacha. Tuman markazlari taxminiy.")}</Alert></div>
          </Card>
        </div>
      </div>
    </Page>
  );
};

export default MapPage;
