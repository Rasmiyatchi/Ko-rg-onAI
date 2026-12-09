type T = (s: string, p?: Record<string, string | number>) => string;
type Tone = 'emerald' | 'amber' | 'red' | 'slate' | 'blue' | 'violet';

export function orderStatusLabel(t: T, status: string, fulfillment?: string): string {
  const map: Record<string, string> = {
    created: t('Yangi — dorixona javobini kutmoqda'),
    awaiting_payment: t("To'lov kutilmoqda"),
    paid: t("To'langan"),
    accepted: t('Qabul qilindi'),
    preparing: t('Tayyorlanmoqda'),
    shipped: fulfillment === 'pickup' ? t('Olib ketishga tayyor') : t("Yo'lda"),
    delivered: t('Yetkazildi'),
    paid_cash: t("Yakunlandi (naqd to'landi)"),
    rejected_by_pharmacy: t('Dorixona rad etdi'),
    cancelled: t('Bekor qilindi'),
    dispute: t("Muammo ko'rib chiqilmoqda"),
    resolved: t('Muammo hal qilindi'),
    refunded: t('Pul qaytarildi'),
  };
  return map[status] || status;
}

export function orderStatusTone(status: string): Tone {
  if (['rejected_by_pharmacy', 'cancelled', 'refunded'].includes(status)) return 'red';
  if (['dispute'].includes(status)) return 'violet';
  if (['delivered', 'paid_cash', 'resolved'].includes(status)) return 'emerald';
  if (['created', 'awaiting_payment'].includes(status)) return 'amber';
  return 'blue';
}

export function categoryLabel(t: T, c: string): string {
  return ({ fungicide: t('Fungitsid'), insecticide: t('Insektitsid'), herbicide: t('Gerbitsid'), fertilizer: t("O'g'it"), biological: t('Biologik'), other: t('Boshqa') } as Record<string, string>)[c] || c;
}
