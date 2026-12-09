// Small dependency-free SVG charts for the admin dashboard.
// Colors: emerald-600 + violet, checked with the dataviz palette validator on the white card surface
// (lightness band, chroma, colour-blind separation, contrast: all pass). The app has no dark theme.
import React, { useEffect, useRef, useState } from 'react';
import { BarChart3, Table2 } from 'lucide-react';
import { Card } from '../../components/ui';
import { useI18n } from '../../lib/i18n';

export const SERIES = ['#059669', '#6a4ce2'] as const;
const GRID = '#e2e8f0';
const AXIS = '#cbd5e1';
const INK2 = '#64748b'; // slate-500: axis ticks, legend, secondary text

export function compact(n: number): string {
  const a = Math.abs(n);
  if (a >= 1e9) return `${+(n / 1e9).toFixed(1)}B`;
  if (a >= 1e6) return `${+(n / 1e6).toFixed(1)}M`;
  if (a >= 1e4) return `${+(n / 1e3).toFixed(a >= 1e5 ? 0 : 1)}K`;
  return n.toLocaleString('ru-RU').replace(/ /g, ' ');
}

export const shortDate = (iso: string) => `${iso.slice(8, 10)}.${iso.slice(5, 7)}`;

function niceScale(max: number, target = 4): { top: number; ticks: number[] } {
  const m = max > 0 ? max : 1;
  const raw = m / target;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = Math.max(1, [1, 2, 5, 10].map((k) => k * mag).find((s) => s >= raw) ?? 10 * mag);
  const top = Math.ceil(m / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= top + 1e-9; v += step) ticks.push(v);
  return { top, ticks };
}

function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    setW(el.clientWidth);
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

/** Column segment with a 4px rounded data end; square where it meets the baseline / the segment below. */
function barPath(x: number, y: number, w: number, h: number, r: number): string {
  const rr = Math.max(0, Math.min(r, w / 2, h));
  return `M${x},${y + h}V${y + rr}A${rr},${rr} 0 0 1 ${x + rr},${y}H${x + w - rr}A${rr},${rr} 0 0 1 ${x + w},${y + rr}V${y + h}Z`;
}

export interface Series { name: string; color: string }
export interface ColumnDatum { key: string; label: string; values: number[] }

export const Legend: React.FC<{ series: Series[] }> = ({ series }) => (
  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs" style={{ color: INK2 }}>
    {series.map((s) => (
      <span key={s.name} className="inline-flex items-center gap-1.5">
        <span className="inline-block h-2.5 w-2.5 rounded-[3px]" style={{ background: s.color }} />
        {s.name}
      </span>
    ))}
  </div>
);

/** Stacked columns over days. Hover / arrow keys show every series of the day in one tooltip. */
export const ColumnChart: React.FC<{
  data: ColumnDatum[];
  series: Series[];
  ariaLabel: string;
  height?: number;
  format?: (n: number) => string;
}> = ({ data, series, ariaLabel, height = 180, format = compact }) => {
  const { t } = useI18n();
  const [ref, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<number | null>(null);
  const left = 44;
  const right = 8;
  const top = 10;
  const axisBand = 24;
  const plotW = Math.max(0, width - left - right);
  const n = data.length;
  const totals = data.map((d) => d.values.reduce((a, b) => a + b, 0));
  const { top: yMax, ticks } = niceScale(Math.max(0, ...totals));
  const y = (v: number) => top + height - (v / yMax) * height;
  const band = n ? plotW / n : 0;
  const barW = Math.min(24, Math.max(2, band * 0.66));
  const step = n <= 8 ? 1 : Math.ceil(n / 6);
  const multi = series.length > 1;

  const onKey = (e: React.KeyboardEvent) => {
    if (!n) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      const d = e.key === 'ArrowLeft' ? -1 : 1;
      setActive((a) => Math.min(n - 1, Math.max(0, (a ?? n - 1) + (a == null ? 0 : d))));
    }
  };

  const tip = active != null && data[active] ? data[active] : null;
  const tipX = active != null ? left + active * band + band / 2 : 0;
  return (
    <div ref={ref} className="relative w-full select-none">
      {width > 0 && (
        <svg
          width={width}
          height={top + height + axisBand}
          role="img"
          aria-label={ariaLabel}
          tabIndex={0}
          onKeyDown={onKey}
          onFocus={() => setActive((a) => a ?? n - 1)}
          onBlur={() => setActive(null)}
          onPointerLeave={() => setActive(null)}
          className="outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 rounded-lg"
        >
          {ticks.map((v) => (
            <g key={v}>
              <line x1={left} x2={width - right} y1={y(v)} y2={y(v)} stroke={v === 0 ? AXIS : GRID} strokeWidth={1} shapeRendering="crispEdges" />
              <text x={left - 8} y={y(v)} dy="0.32em" textAnchor="end" fontSize={11} fill={INK2} style={{ fontVariantNumeric: 'tabular-nums' }}>{format(v)}</text>
            </g>
          ))}
          {data.map((d, i) => {
            const x = left + i * band + (band - barW) / 2;
            let acc = 0;
            const lastNonZero = d.values.reduce((last, v, k) => (v > 0 ? k : last), -1);
            return (
              <g key={d.key} opacity={active == null || active === i ? 1 : 0.45}>
                {d.values.map((v, k) => {
                  if (v <= 0) return null;
                  const h = (v / yMax) * height;
                  const gap = acc > 0 ? 2 : 0; // 2px surface gap between stacked segments
                  const segTop = top + height - acc - h;
                  acc += h;
                  if (h - gap < 0.5) return null;
                  return <path key={k} d={barPath(x, segTop, barW, h - gap, k === lastNonZero ? 4 : 0)} fill={series[k]?.color} />;
                })}
              </g>
            );
          })}
          {data.map((d, i) => (i % step === (n - 1) % step ? (
            <text key={d.key} x={left + i * band + band / 2} y={top + height + 16} textAnchor="middle" fontSize={11} fill={INK2}>{d.label}</text>
          ) : null))}
          {data.map((d, i) => (
            <rect key={d.key} x={left + i * band} y={top} width={band} height={height} fill="transparent" onPointerEnter={() => setActive(i)} onPointerDown={() => setActive(i)} />
          ))}
        </svg>
      )}
      {tip && (
        <div
          className="pointer-events-none absolute top-0 z-10 min-w-[140px] rounded-xl bg-white px-3 py-2 text-xs shadow-xl ring-1 ring-slate-900/10"
          style={{ left: Math.min(Math.max(tipX - 70, 0), Math.max(0, width - 150)) }}
          role="status"
        >
          <p className="mb-1" style={{ color: INK2 }}>{tip.label}</p>
          {series.map((s, k) => (
            <p key={s.name} className="flex items-center gap-2 py-0.5">
              <span className="inline-block h-0.5 w-3 rounded" style={{ background: s.color }} />
              <b className="text-slate-900">{format(tip.values[k] || 0)}</b>
              <span style={{ color: INK2 }}>{s.name}</span>
            </p>
          ))}
          {multi && <p className="mt-1 border-t border-slate-100 pt-1" style={{ color: INK2 }}>{t('Jami')}: <b className="text-slate-900">{format(tip.values.reduce((a, b) => a + b, 0))}</b></p>}
        </div>
      )}
    </div>
  );
};

/** Ranked horizontal bars, one hue; every value is printed at the bar tip. */
export const BarList: React.FC<{ items: { key: string; label: string; value: number }[]; color?: string; format?: (n: number) => string; empty: string }> = ({
  items, color = SERIES[0], format = compact, empty,
}) => {
  const max = Math.max(0, ...items.map((i) => i.value));
  if (!items.length || max === 0) return <p className="text-sm" style={{ color: INK2 }}>{empty}</p>;
  return (
    <ul className="space-y-2">
      {items.map((i) => (
        <li key={i.key} className="grid grid-cols-[minmax(0,9rem)_1fr] sm:grid-cols-[minmax(0,12rem)_1fr] items-center gap-3 text-sm">
          <span className="truncate text-slate-600" title={i.label}>{i.label}</span>
          <span className="flex items-center gap-2 min-w-0">
            <span className="h-3 rounded-r-[4px] shrink-0" style={{ width: `${Math.max(1, (i.value / max) * 82)}%`, background: color }} />
            <b className="text-slate-900" style={{ fontVariantNumeric: 'tabular-nums' }}>{format(i.value)}</b>
          </span>
        </li>
      ))}
    </ul>
  );
};

/** Card that owns a chart's title, legend and its table-view twin. */
export const ChartCard: React.FC<{
  title: string;
  subtitle?: string;
  legend?: Series[];
  table: { columns: string[]; rows: (string | number)[][] };
  children: React.ReactNode;
  className?: string;
}> = ({ title, subtitle, legend, table, children, className = '' }) => {
  const { t } = useI18n();
  const [asTable, setAsTable] = useState(false);
  return (
    <Card className={`p-5 ${className}`}>
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="min-w-0">
          <p className="font-black">{title}</p>
          {subtitle && <p className="text-xs" style={{ color: INK2 }}>{subtitle}</p>}
        </div>
        <button
          type="button"
          onClick={() => setAsTable((v) => !v)}
          className="shrink-0 inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-bold text-slate-500 hover:bg-slate-100"
          aria-pressed={asTable}
        >
          {asTable ? <BarChart3 className="h-3.5 w-3.5" /> : <Table2 className="h-3.5 w-3.5" />}
          {asTable ? t('Grafik') : t('Jadval')}
        </button>
      </div>
      {legend && legend.length > 1 && !asTable && <div className="mb-2"><Legend series={legend} /></div>}
      {asTable ? (
        <div className="max-h-72 overflow-auto">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-white text-left text-xs uppercase text-slate-400">
              <tr>{table.columns.map((c, i) => <th key={c} className={`py-1.5 pr-3 ${i ? 'text-right' : ''}`}>{c}</th>)}</tr>
            </thead>
            <tbody style={{ fontVariantNumeric: 'tabular-nums' }}>
              {table.rows.map((r, i) => (
                <tr key={i} className="border-t border-slate-50">
                  {r.map((v, j) => <td key={j} className={`py-1 pr-3 ${j ? 'text-right' : 'text-slate-600'}`}>{v}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : children}
    </Card>
  );
};
