import { tk } from '../../lib/i18n';
import type { Role } from '../../types';

type T = (s: string, p?: Record<string, string | number>) => string;

export const ALL_ROLES: Role[] = ['farmer', 'agronomist', 'pharmacy_owner', 'admin', 'superadmin'];

export function roleLabel(t: T, role: string): string {
  const map: Record<string, string> = {
    farmer: t('Fermer'),
    agronomist: t('Agronom'),
    pharmacy_owner: t('Dorixona egasi'),
    admin: t('Admin'),
    superadmin: t('Super admin'),
  };
  return map[role] || role;
}

export function outcomeLabel(t: T, outcome: string): string {
  const map: Record<string, string> = {
    confident: t('Aniq tashxis'),
    uncertain: t('Noaniq'),
    not_detected: t('Aniqlanmadi'),
    not_plant: t("O'simlik emas"),
    bad_quality: t('Sifatsiz rasm'),
    pending: t('Jarayonda'),
  };
  return map[outcome] || outcome;
}

export function verdictLabel(t: T, v: string): string {
  const map: Record<string, string> = { correct: t("To'g'ri"), incorrect: t("Noto'g'ri"), other_disease: t('Boshqa kasallik') };
  return map[v] || v;
}

const AUDIT: Record<string, string> = {
  'user.create': tk("Foydalanuvchi yaratildi"),
  'user.update': tk("Foydalanuvchi o'zgartirildi"),
  'settings.update': tk("Sozlamalar o'zgartirildi"),
  'settings.required_docs': tk("Dorixona hujjatlari ro'yxati o'zgardi"),
  'crop.publish': tk("Ekin nashr qilindi"),
  'crop.unpublish': tk("Ekin nashrdan olindi"),
  'disease.publish': tk("Kasallik nashr qilindi"),
  'disease.unpublish': tk("Kasallik nashrdan olindi"),
  'treatment.approve': tk("Davolash tasdiqlandi"),
  'treatment.reject': tk("Davolash rad etildi"),
  'treatment.delete': tk("Davolash o'chirildi"),
  'analog.approve': tk("Analog tasdiqlandi"),
  'analog.delete': tk("Analog o'chirildi"),
  'pharmacy.verified': tk("Dorixona tasdiqlandi"),
  'pharmacy.rejected': tk("Dorixona rad etildi"),
  'pharmacy.suspended': tk("Dorixona to'xtatildi"),
  'pharmacy.commission': tk("Dorixona komissiyasi o'zgardi"),
  'product.create': tk("Mahsulot qo'shildi"),
  'product.update': tk("Mahsulot o'zgartirildi"),
  'dispute.resolve': tk("Nizo hal qilindi"),
  'payout.generate': tk("Hisob-kitob yaratildi"),
  'payout.mark_paid': tk("Hisob-kitob to'landi"),
  export: tk("Ma'lumot eksport qilindi"),
  'system.test_email': tk("Test xat yuborildi"),
};

export function auditLabel(t: T, action: string): string {
  return AUDIT[action] ? t(AUDIT[action]) : action;
}

/** Prefixes for the audit filter (the backend matches action LIKE 'prefix%'). */
export const AUDIT_GROUPS: { prefix: string; label: string }[] = [
  { prefix: 'user.', label: tk('Foydalanuvchilar') },
  { prefix: 'settings.', label: tk('Sozlamalar') },
  { prefix: 'crop.', label: tk('Ekinlar') },
  { prefix: 'disease.', label: tk('Kasalliklar') },
  { prefix: 'treatment.', label: tk('Davolash usullari') },
  { prefix: 'analog.', label: tk('Analoglar') },
  { prefix: 'pharmacy.', label: tk('Dorixonalar') },
  { prefix: 'product.', label: tk('Mahsulotlar') },
  { prefix: 'dispute.', label: tk('Nizolar') },
  { prefix: 'payout.', label: tk('Hisob-kitob') },
  { prefix: 'export', label: tk('Eksport') },
  { prefix: 'system.', label: tk('Tizim') },
];
