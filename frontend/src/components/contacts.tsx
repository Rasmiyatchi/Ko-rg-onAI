import { useConfig } from '../lib/config';

/** Public contacts come from backend config (CONTACT_TELEGRAM / CONTACT_PHONE / CONTACT_EMAIL / PAYMENT_URL). */
export function useContacts() {
  const { contacts, payment_url } = useConfig();
  const handle = (contacts.telegram || '').replace(/^@/, '').trim();
  return {
    telegram: handle,
    telegramUrl: handle ? `https://t.me/${handle}` : '',
    phone: contacts.phone || '',
    email: contacts.email || '',
    paymentUrl: payment_url || '',
    any: Boolean(handle || contacts.phone || contacts.email),
  };
}
