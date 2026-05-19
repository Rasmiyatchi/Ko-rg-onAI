import React, { useState } from "react";
import { X, Send, Phone, MapPin, User, Truck, CheckCircle2 } from "lucide-react";
import { Medicine } from "../services/medicineStore";

const TELEGRAM_USERNAME = "AbdulazizAlimov";

interface OrderModalProps {
  medicine: Medicine;
  diseaseContext?: { plant: string; disease: string } | null;
  onClose: () => void;
}

const OrderModal: React.FC<OrderModalProps> = ({ medicine, diseaseContext, onClose }) => {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [submitted, setSubmitted] = useState(false);

  const total = medicine.priceNumber * quantity;

  const isValid = name.trim().length >= 2 && phone.trim().length >= 9 && address.trim().length >= 5;

  const handleSubmit = () => {
    if (!isValid) return;

    const lines = [
      "Yangi buyurtma — Ko'rg'on AI Dorixona",
      "",
      `Mahsulot: ${medicine.name}`,
      `Soni: ${quantity} dona`,
      `Narxi: ${medicine.price}`,
      `Umumiy: ${total.toLocaleString("ru-RU")} so'm`,
      "",
      "Mijoz ma'lumotlari:",
      `F.I.SH: ${name}`,
      `Telefon: ${phone}`,
      `Manzil: ${address}`,
    ];

    if (diseaseContext) {
      lines.push("", "AI tashxis konteksti:");
      lines.push(`O'simlik: ${diseaseContext.plant}`);
      lines.push(`Kasallik: ${diseaseContext.disease}`);
    }

    const message = encodeURIComponent(lines.join("\n"));
    const url = `https://t.me/${TELEGRAM_USERNAME}?text=${message}`;

    setSubmitted(true);
    window.open(url, "_blank", "noopener,noreferrer");
  };

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-900/70 backdrop-blur-md animate-in fade-in duration-200"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-[2rem] shadow-2xl max-w-lg w-full max-h-[92vh] overflow-y-auto animate-in zoom-in-95 duration-300"
        onClick={(e) => e.stopPropagation()}
      >
        {submitted ? (
          <div className="p-10 text-center">
            <div className="w-20 h-20 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto mb-6 ring-8 ring-emerald-50">
              <CheckCircle2 className="w-10 h-10" />
            </div>
            <h3 className="text-2xl font-black text-slate-900 mb-3 font-serif">
              Buyurtma yuborildi!
            </h3>
            <p className="text-slate-500 mb-8 leading-relaxed">
              Telegram oynasi ochildi. Xabarni yuboring — operator 24 soat ichida siz bilan
              bog'lanib, yetkazib berish vaqti va to'lov usulini aniqlaydi.
            </p>
            <button
              onClick={onClose}
              className="w-full px-6 py-4 bg-slate-900 text-white font-black rounded-2xl hover:bg-slate-800 transition-all"
            >
              Yopish
            </button>
          </div>
        ) : (
          <>
            <div className="relative px-6 md:px-8 pt-6 pb-4 border-b border-slate-100">
              <button
                onClick={onClose}
                className="absolute top-5 right-5 w-9 h-9 rounded-full bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600 transition-colors"
                aria-label="Yopish"
              >
                <X className="w-5 h-5" />
              </button>
              <span className="inline-flex items-center gap-2 text-xs font-bold text-emerald-700 bg-emerald-50 px-3 py-1.5 rounded-full uppercase tracking-wider mb-3">
                <Truck className="w-3 h-3" />
                Buyurtma + yetkazib berish
              </span>
              <h3 className="text-xl md:text-2xl font-black text-slate-900 font-serif leading-tight">
                {medicine.name}
              </h3>
              <p className="text-sm text-slate-500 mt-1">{medicine.category}</p>
            </div>

            <div className="px-6 md:px-8 py-5 bg-slate-50/60 border-b border-slate-100">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">
                    Soni
                  </p>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                      className="w-9 h-9 rounded-xl bg-white border border-slate-200 hover:border-emerald-400 hover:text-emerald-600 font-black text-lg flex items-center justify-center transition-colors"
                      aria-label="Kamaytirish"
                    >
                      −
                    </button>
                    <span className="font-black text-lg w-10 text-center">{quantity}</span>
                    <button
                      onClick={() => setQuantity((q) => Math.min(99, q + 1))}
                      className="w-9 h-9 rounded-xl bg-white border border-slate-200 hover:border-emerald-400 hover:text-emerald-600 font-black text-lg flex items-center justify-center transition-colors"
                      aria-label="Ko'paytirish"
                    >
                      +
                    </button>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">
                    Umumiy
                  </p>
                  <p className="text-2xl font-black text-slate-900 font-serif">
                    {total.toLocaleString("ru-RU")} <span className="text-sm">so'm</span>
                  </p>
                </div>
              </div>
            </div>

            <div className="px-6 md:px-8 py-6 space-y-4">
              <div>
                <label className="text-xs font-black text-slate-600 uppercase tracking-wider mb-2 flex items-center gap-2">
                  <User className="w-3.5 h-3.5" /> F.I.SH
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Masalan: Aliyev Sardor"
                  className="w-full px-4 py-3 rounded-2xl border border-slate-200 focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition-all outline-none font-medium text-slate-900 placeholder:text-slate-400"
                />
              </div>

              <div>
                <label className="text-xs font-black text-slate-600 uppercase tracking-wider mb-2 flex items-center gap-2">
                  <Phone className="w-3.5 h-3.5" /> Telefon raqam
                </label>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+998 90 123 45 67"
                  className="w-full px-4 py-3 rounded-2xl border border-slate-200 focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition-all outline-none font-medium text-slate-900 placeholder:text-slate-400"
                />
              </div>

              <div>
                <label className="text-xs font-black text-slate-600 uppercase tracking-wider mb-2 flex items-center gap-2">
                  <MapPin className="w-3.5 h-3.5" /> Yetkazib berish manzili
                </label>
                <textarea
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  rows={2}
                  placeholder="Viloyat, tuman, ko'cha, uy raqami"
                  className="w-full px-4 py-3 rounded-2xl border border-slate-200 focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition-all outline-none font-medium text-slate-900 placeholder:text-slate-400 resize-none"
                />
              </div>

              <div className="bg-blue-50 border border-blue-100 rounded-2xl p-4 text-xs text-blue-800 leading-relaxed">
                <strong>Eslatma:</strong> "Buyurtmani yuborish" tugmasini bossangiz, Telegram
                ochiladi va xabar avtomatik to'ldirilgan bo'ladi —{" "}
                <strong>@{TELEGRAM_USERNAME}</strong>'ga yuboring. Operator 24 soat ichida
                bog'lanadi.
              </div>
            </div>

            <div className="px-6 md:px-8 pb-6 pt-2 flex flex-col sm:flex-row gap-3">
              <button
                onClick={onClose}
                className="px-5 py-3.5 rounded-2xl border-2 border-slate-200 text-slate-600 font-black hover:bg-slate-50 transition-all sm:w-auto"
              >
                Bekor qilish
              </button>
              <button
                onClick={handleSubmit}
                disabled={!isValid}
                className={`flex-1 px-6 py-3.5 rounded-2xl font-black flex items-center justify-center gap-2 transition-all ${
                  isValid
                    ? "bg-emerald-600 text-white hover:bg-emerald-700 shadow-lg shadow-emerald-200"
                    : "bg-slate-100 text-slate-400 cursor-not-allowed"
                }`}
              >
                <Send className="w-4 h-4" />
                Buyurtmani yuborish
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default OrderModal;
