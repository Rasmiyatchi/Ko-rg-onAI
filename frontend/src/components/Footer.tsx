import React from 'react';
import { Link } from 'react-router-dom';
import { Mail, Phone, Send } from 'lucide-react';
import { useI18n } from '../lib/i18n';
import { useConfig } from '../lib/config';
import { useContacts } from './contacts';

const Footer: React.FC = () => {
  const { t } = useI18n();
  const contacts = useContacts();
  const { pharmacy_enabled } = useConfig();
  return (
    <footer className="bg-slate-900 text-slate-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-14 pb-8">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10 mb-10">
          <div>
            <Link to="/" className="inline-block mb-4">
              <span className="font-black text-2xl text-white tracking-tight font-serif">
                Ko'rg'on <span className="text-emerald-400">AI</span>
              </span>
            </Link>
            <p className="text-slate-400 text-sm leading-relaxed">
              {t("Fermerlar uchun o'simlik kasalliklarini aniqlash va agronom tasdiqlagan tavsiyalar.")}
            </p>
          </div>
          <div>
            <h4 className="text-white font-bold mb-4">{t('Xizmatlar')}</h4>
            <ul className="space-y-2 text-sm">
              <li><Link to="/analyzer" className="hover:text-emerald-400">{t('AI Skaner')}</Link></li>
              <li><Link to="/encyclopedia" className="hover:text-emerald-400">{t('Ensiklopediya')}</Link></li>
              <li><Link to="/map" className="hover:text-emerald-400">{t('Xavf xaritasi')}</Link></li>
              {pharmacy_enabled && <li><Link to="/shop" className="hover:text-emerald-400">{t('Agro dorixona')}</Link></li>}
              {pharmacy_enabled && <li><Link to="/pharmacy/apply" className="hover:text-emerald-400">{t("Dorixonani ro'yxatdan o'tkazish")}</Link></li>}
            </ul>
          </div>
          <div>
            <h4 className="text-white font-bold mb-4">{t('Aloqa')}</h4>
            {contacts.any ? (
              <ul className="space-y-3 text-sm">
                {contacts.telegramUrl && (
                  <li><a href={contacts.telegramUrl} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 hover:text-emerald-400"><Send className="h-4 w-4" />@{contacts.telegram}</a></li>
                )}
                {contacts.phone && (
                  <li><a href={`tel:${contacts.phone}`} className="inline-flex items-center gap-2 hover:text-emerald-400"><Phone className="h-4 w-4" />{contacts.phone}</a></li>
                )}
                {contacts.email && (
                  <li><a href={`mailto:${contacts.email}`} className="inline-flex items-center gap-2 hover:text-emerald-400"><Mail className="h-4 w-4" />{contacts.email}</a></li>
                )}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">{t("Kontaktlar tez orada qo'shiladi.")}</p>
            )}
          </div>
        </div>
        <div className="pt-6 border-t border-slate-800 text-xs text-slate-500 flex flex-col md:flex-row justify-between gap-3">
          <p>© {new Date().getFullYear()} Ko'rg'on AI</p>
          <p>{t("AI tashxisi maslahat xarakteriga ega. Dorini ishlatishdan oldin yorliqni o'qing va agronomga murojaat qiling.")}</p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
