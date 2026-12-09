import React, { useEffect, useState } from 'react';
import { Leaf } from 'lucide-react';
import { useI18n } from '../lib/i18n';

const Loading: React.FC<{ status?: string }> = ({ status }) => {
  const { t } = useI18n();
  const messages = [t('Rasm sifati tekshirilmoqda...'), t('AI barg belgilarini tahlil qilmoqda...'), t('Natija tayyorlanmoqda...')];
  const [step, setStep] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setStep((s) => (s + 1) % messages.length), 2200);
    return () => clearInterval(id);
  }, [messages.length]);
  return (
    <div className="flex flex-col items-center justify-center min-h-[55vh] py-16 px-4 text-center">
      <div className="relative mb-10">
        <div className="w-28 h-28 border-4 border-emerald-100 rounded-full animate-spin border-t-emerald-600" />
        <Leaf className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 h-10 w-10 text-emerald-600 animate-pulse" />
      </div>
      <h2 className="text-2xl font-black text-slate-800 mb-2">{t('Tahlil ketmoqda')}</h2>
      <p className="text-emerald-600 font-medium h-6">{messages[step]}</p>
      {status === 'pending' && <p className="text-xs text-slate-400 mt-4">{t('Navbatda turibdi — odatda bir necha soniya.')}</p>}
    </div>
  );
};

export default Loading;
