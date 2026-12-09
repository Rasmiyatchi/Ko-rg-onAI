import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { ChevronDown, LogOut, Megaphone, Menu, User as UserIcon, X } from 'lucide-react';
import { useAuth } from '../lib/auth';
import { useConfig } from '../lib/config';
import { LANGS, useI18n } from '../lib/i18n';

interface Item { to: string; label: string; show: boolean }

const DISMISS_KEY = 'korgon_announcement_dismissed';

/** Announcement set by the super admin (Sozlamalar). Each viewer can hide the current text. */
const Announcement: React.FC = () => {
  const { t, lang, tx } = useI18n();
  const config = useConfig();
  const text = (lang === 'ru' ? config.announcement?.ru || config.announcement?.uz : tx(config.announcement?.uz)) || '';
  const [hidden, setHidden] = useState(() => {
    try {
      return localStorage.getItem(DISMISS_KEY) === text;
    } catch {
      return false;
    }
  });
  if (!text.trim() || hidden) return null;
  const hide = () => {
    setHidden(true);
    try {
      localStorage.setItem(DISMISS_KEY, text);
    } catch {
      /* storage unavailable: hidden for this page view only */
    }
  };
  return (
    <div className="bg-sky-600 text-white text-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-2 flex items-start gap-3">
        <Megaphone className="h-4 w-4 mt-0.5 shrink-0" aria-hidden />
        <p className="flex-1 font-semibold whitespace-pre-line">{text}</p>
        <button onClick={hide} className="shrink-0 p-0.5 rounded hover:bg-white/20" aria-label={t('Yopish')}><X className="h-4 w-4" /></button>
      </div>
    </div>
  );
};

const Navigation: React.FC = () => {
  const { t, lang, setLang } = useI18n();
  const { user, signOut } = useAuth();
  const config = useConfig();
  const loc = useLocation();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setOpen(false);
    setMenu(false);
  }, [loc.pathname]);
  useEffect(() => {
    const h = (e: MouseEvent) => menuRef.current && !menuRef.current.contains(e.target as Node) && setMenu(false);
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);

  const role = user?.role;
  const isAdmin = role === 'admin' || role === 'superadmin';
  const main: Item[] = [
    { to: '/analyzer', label: t('AI Skaner'), show: true },
    { to: '/encyclopedia', label: t('Ensiklopediya'), show: true },
    { to: '/map', label: t('Xavf xaritasi'), show: true },
    { to: '/agronom', label: t('AI Agronom'), show: config.chat_enabled },
    { to: '/shop', label: t('Agro dorixona'), show: config.pharmacy_enabled },
  ];
  const personal: Item[] = [
    { to: '/history', label: t('Tashxislar tarixi'), show: !!user },
    { to: '/orders', label: t('Buyurtmalarim'), show: !!user && config.pharmacy_enabled },
    { to: '/profile', label: t('Profil'), show: !!user },
    { to: '/agronomist', label: t('Agronom paneli'), show: role === 'agronomist' || isAdmin },
    { to: '/pharmacy', label: t('Dorixona paneli'), show: config.pharmacy_enabled && (role === 'pharmacy_owner' || isAdmin) },
    { to: '/admin', label: role === 'superadmin' ? t('Super admin panel') : t('Admin panel'), show: isAdmin },
  ];

  const linkCls = ({ isActive }: { isActive: boolean }) =>
    `px-3.5 py-2 rounded-xl text-sm font-bold transition-all ${isActive ? 'bg-emerald-50 text-emerald-700' : 'text-slate-600 hover:text-emerald-600 hover:bg-slate-50'}`;

  const langSwitch = (
    <div className="flex rounded-xl border border-slate-200 overflow-hidden text-xs font-bold">
      {LANGS.map((l) => (
        <button key={l.id} onClick={() => setLang(l.id)} className={`px-2.5 py-1.5 ${lang === l.id ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-slate-50'}`}>
          {l.label}
        </button>
      ))}
    </div>
  );

  return (
    <header className="sticky top-0 z-50 bg-white/90 backdrop-blur-xl border-b border-slate-200 shadow-sm">
      {config.engine_is_mock && (
        <div className="bg-amber-400 text-amber-950 text-center text-xs font-bold py-1 px-3">
          {t("MOCK rejimi: tashxislar sinov uchun soxta. Haqiqiy tahlil uchun .env da DIAGNOSIS_ENGINE=gemini qiling.")}
        </div>
      )}
      <Announcement />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-[72px] items-center gap-4">
          <Link to="/" className="shrink-0">
            <span className="font-black text-2xl text-slate-900 tracking-tight font-serif">
              Ko'rg'on <span className="text-emerald-600">AI</span>
            </span>
          </Link>
          <nav className="hidden xl:flex items-center gap-1">
            {main.filter((i) => i.show).map((i) => (
              <NavLink key={i.to} to={i.to} className={linkCls}>{i.label}</NavLink>
            ))}
          </nav>
          <div className="hidden xl:flex items-center gap-3">
            {langSwitch}
            {user ? (
              <div className="relative" ref={menuRef}>
                <button onClick={() => setMenu((m) => !m)} className="flex items-center gap-2 pl-2 pr-3 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-sm font-bold text-slate-700">
                  <span className="h-7 w-7 rounded-lg bg-emerald-600 text-white flex items-center justify-center"><UserIcon className="h-4 w-4" /></span>
                  <span className="max-w-[140px] truncate">{user.name || user.email}</span>
                  <ChevronDown className="h-4 w-4" />
                </button>
                {menu && (
                  <div className="absolute right-0 mt-2 w-60 bg-white rounded-2xl shadow-2xl border border-slate-100 p-2">
                    {personal.filter((i) => i.show).map((i) => (
                      <Link key={i.to} to={i.to} className="block px-3 py-2.5 rounded-xl text-sm font-semibold text-slate-700 hover:bg-slate-50">{i.label}</Link>
                    ))}
                    <button onClick={() => { signOut(); navigate('/'); }} className="w-full flex items-center gap-2 px-3 py-2.5 rounded-xl text-sm font-semibold text-red-600 hover:bg-red-50">
                      <LogOut className="h-4 w-4" /> {t('Chiqish')}
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <Link to="/login" className="bg-emerald-600 text-white px-5 py-2.5 rounded-xl font-bold text-sm shadow-lg shadow-emerald-200 hover:bg-emerald-700">{t('Kirish')}</Link>
            )}
          </div>
          <button className="xl:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100" onClick={() => setOpen((o) => !o)} aria-label="menu">
            {open ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>
      {open && (
        <div className="xl:hidden border-t border-slate-100 bg-white px-4 pt-3 pb-6 space-y-1 shadow-lg max-h-[calc(100vh-72px)] overflow-y-auto">
          {[...main, ...personal].filter((i) => i.show).map((i) => (
            <NavLink key={i.to} to={i.to} className={({ isActive }) => `block px-4 py-3 rounded-xl font-bold ${isActive ? 'bg-emerald-50 text-emerald-700' : 'text-slate-700 hover:bg-slate-50'}`}>{i.label}</NavLink>
          ))}
          <div className="pt-3 flex items-center justify-between gap-3">
            {langSwitch}
            {user ? (
              <button onClick={() => { signOut(); navigate('/'); }} className="px-4 py-2.5 rounded-xl bg-red-50 text-red-600 font-bold text-sm">{t('Chiqish')}</button>
            ) : (
              <Link to="/login" className="px-5 py-2.5 rounded-xl bg-emerald-600 text-white font-bold text-sm">{t('Kirish')}</Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
};

export default Navigation;
