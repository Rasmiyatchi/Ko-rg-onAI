import React, { useState } from "react";
import { ChevronDown } from "lucide-react";
import { useContacts } from "./contacts";

const items = [
  {
    q: "Ko'rg'on AI qanday ishlaydi?",
    a: "Bargning yaqindan olingan tiniq rasmini yuklang. AI kasallikni aniqlaydi va ishonch darajasini ko'rsatadi. Davolash tavsiyalari faqat hamkor agronom tasdiqlagan bazadan olinadi — AI dori yoki doza o'ylab topmaydi.",
  },
  {
    q: "Natija qanchalik aniq?",
    a: "Har bir natijada ishonch darajasi ko'rsatiladi. Ishonch past bo'lsa, tizim \"aniq aniqlanmadi\" deydi va taxmin asosida dori tavsiya qilmaydi. Noaniq holatlar agronom ko'rigiga yuboriladi. Aniqlik ko'rsatkichlari pilot davomida haqiqiy dala rasmlarida o'lchanadi.",
  },
  {
    q: "Qaysi ekinlar qo'llab-quvvatlanadi?",
    a: "Pilot bosqichida (Toshkent viloyati): pomidor, kartoshka, olma, uzum, bodring va bug'doy. Ro'yxat hamkor agronom bilan birga kengaytiriladi.",
  },
  {
    q: "Internet bo'lmasa ishlaydimi?",
    a: "Hozircha tahlil uchun internet kerak.",
  },
  {
    q: "To'lov qanday?",
    a: "Pilot davrida tashxis xizmati bepul. Agro-dorixonadan buyurtma qilsangiz, to'lov yetkazib berilganda naqd amalga oshiriladi. Onlayn to'lov keyinroq qo'shiladi.",
  },
  {
    q: "Ma'lumotlarim xavfsizmi?",
    a: "Rasmingiz tashxis uchun tashqi AI xizmatiga (Google Gemini) yuboriladi — buning uchun ro'yxatdan o'tishda roziligingiz so'raladi. Rasmdagi joylashuv (GPS) va boshqa metama'lumotlar olib tashlanadi, ism va email manzilingiz AI xizmatiga yuborilmaydi. Rasmlaringizni faqat siz, agronom va administrator ko'ra oladi.",
  },
  {
    q: "Xato tashxis qo'yilsa nima bo'ladi?",
    a: "Agronom noaniq holatlarni ko'rib chiqadi va natijani belgilaydi; bu belgilar modelni yaxshilash uchun ishlatiladi. Dorini ishlatishdan oldin doim yorliqni o'qing va agronomga murojaat qiling.",
  },
  {
    q: "Katta xo'jaliklar va kompaniyalar uchun nima bor?",
    a: "API orqali ulanish va maxsus yechimlar rejalashtirilgan. Batafsil ma'lumot uchun biz bilan bog'laning.",
  },
];

const FAQ: React.FC = () => {
  const contacts = useContacts();
  const contactUrl = contacts.telegramUrl || (contacts.email ? `mailto:${contacts.email}` : contacts.phone ? `tel:${contacts.phone}` : "");
  const [openIdx, setOpenIdx] = useState<number | null>(0);

  return (
    <section className="py-24 relative z-10 bg-white">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-14">
          <span className="text-emerald-600 font-bold uppercase tracking-wider text-sm">
            Savol va javoblar
          </span>
          <h2 className="text-4xl md:text-5xl font-black text-slate-900 mt-4 mb-6 font-serif tracking-tight">
            Tez-tez beriladigan <br className="hidden md:block" />
            <span className="text-emerald-600 italic">savollar</span>
          </h2>
          <p className="text-slate-500 text-lg font-light max-w-2xl mx-auto">
            Foydalanuvchilarimiz ko'p beradigan savollarga javoblar.
          </p>
        </div>

        <div className="space-y-3">
          {items.map((item, idx) => {
            const isOpen = openIdx === idx;
            return (
              <div
                key={idx}
                className={`rounded-2xl border transition-all overflow-hidden ${
                  isOpen
                    ? "bg-emerald-50/40 border-emerald-200"
                    : "bg-white border-slate-100 hover:border-slate-200"
                }`}
              >
                <button
                  onClick={() => setOpenIdx(isOpen ? null : idx)}
                  className="w-full flex items-center justify-between gap-4 text-left p-5 md:p-6 font-bold text-slate-900"
                  aria-expanded={isOpen}
                >
                  <span className="text-base md:text-lg">{item.q}</span>
                  <ChevronDown
                    className={`w-5 h-5 text-emerald-600 shrink-0 transition-transform duration-300 ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>
                <div
                  className={`grid transition-all duration-300 ease-out ${
                    isOpen
                      ? "grid-rows-[1fr] opacity-100"
                      : "grid-rows-[0fr] opacity-0"
                  }`}
                >
                  <div className="overflow-hidden">
                    <div className="px-5 md:px-6 pb-5 md:pb-6 text-slate-600 leading-relaxed">
                      {item.a}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {contactUrl && (
          <div className="mt-10 text-center p-6 rounded-2xl bg-emerald-50/60 border border-emerald-100">
            <p className="text-slate-700 mb-4 font-medium">
              Javobingizni topa olmadingizmi? Biz bilan bog'laning.
            </p>
            <a
              href={contactUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-6 py-3 bg-emerald-600 text-white font-bold rounded-2xl shadow-lg shadow-emerald-200 hover:bg-emerald-700 transition-all"
            >
              Savol berish →
            </a>
          </div>
        )}
      </div>
    </section>
  );
};

export default FAQ;
