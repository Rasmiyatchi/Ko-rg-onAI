import React, { createContext, useContext, useEffect, useState } from 'react';
import type { AppConfig, Place } from '../types';
import { api } from './api';
import { useI18n } from './i18n';

const ConfigContext = createContext<AppConfig | null>(null);

export const ConfigProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api<AppConfig>('/api/config').then(setConfig).catch(() => setFailed(true));
  }, []);
  if (failed) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 text-center">
        <div className="max-w-md">
          <h1 className="text-2xl font-black mb-2">Ko'rg'on AI</h1>
          <p className="text-slate-600">Server bilan aloqa yo'q. Backend ishga tushganini tekshiring (docker compose up).</p>
        </div>
      </div>
    );
  }
  if (!config) {
    return <div className="min-h-screen flex items-center justify-center"><div className="h-10 w-10 rounded-full border-4 border-emerald-200 border-t-emerald-600 animate-spin" /></div>;
  }
  return <ConfigContext.Provider value={config}>{children}</ConfigContext.Provider>;
};

export function useConfig(): AppConfig {
  const c = useContext(ConfigContext);
  if (!c) throw new Error('ConfigProvider missing');
  return c;
}

/** Name of a region / district id in the current language. */
export function usePlaceName() {
  const config = useConfig();
  const { lang, tx } = useI18n();
  return (id: string | null | undefined) => {
    if (!id) return '';
    const p: Place | undefined = config.districts.find((d) => d.id === id) || config.regions.find((r) => r.id === id);
    if (!p) return id;
    return lang === 'ru' ? p.ru : tx(p.uz);
  };
}
