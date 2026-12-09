import React, { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, UserPlus } from 'lucide-react';
import { Alert, Badge, Button, Card, Field, Input, Modal, Select, Spinner, useErrorText } from '../../components/ui';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { usePlaceName } from '../../lib/config';
import { dateTime } from '../../lib/format';
import { useI18n } from '../../lib/i18n';
import { ADMIN_ROLES, type Role, type User } from '../../types';
import { ALL_ROLES, roleLabel } from './labels';

type Row = User & { created_at?: string };

const UsersTab: React.FC = () => {
  const { t, lang } = useI18n();
  const errText = useErrorText();
  const place = usePlaceName();
  const { user: me } = useAuth();
  const isSuper = me?.role === 'superadmin';
  // admins manage ordinary roles; only the super admin may grant or change admin roles (backend enforces this too)
  const assignable: Role[] = isSuper ? ALL_ROLES : ALL_ROLES.filter((r) => !ADMIN_ROLES.includes(r));
  const [q, setQ] = useState('');
  const [role, setRole] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<{ items: Row[]; total: number } | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [create, setCreate] = useState<{ email: string; name: string; role: Role } | null>(null);
  const [saving, setSaving] = useState(false);
  const current = useRef(0);

  const load = () => {
    const id = ++current.current;
    return api<{ items: Row[]; total: number }>(`/api/admin/users?q=${encodeURIComponent(q)}&role=${role}&page=${page}`)
      .then((r) => id === current.current && setData(r))
      .catch((e) => id === current.current && setError(errText(e)));
  };
  useEffect(() => {
    const h = setTimeout(load, 250);
    return () => clearTimeout(h);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, role, page]);
  useEffect(() => setPage(1), [q, role]);

  const update = async (u: Row, body: object) => {
    setError('');
    setNotice('');
    try {
      await api(`/api/admin/users/${u.id}`, { method: 'PUT', json: body });
      load();
    } catch (e) {
      setError(errText(e));
    }
  };
  const submit = async () => {
    if (!create) return;
    setSaving(true);
    setError('');
    try {
      const u = await api<Row>('/api/admin/users', { json: { email: create.email, name: create.name || null, role: create.role } });
      setCreate(null);
      setNotice(t("{email} qo'shildi. U shu email bilan kod orqali kiradi va birinchi kirishda rozilik beradi.", { email: u.email || '' }));
      load();
    } catch (e) {
      setError(errText(e));
    } finally {
      setSaving(false);
    }
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <div className="space-y-4">
      {error && !create && <Alert tone="red">{error}</Alert>}
      {notice && <Alert tone="emerald">{notice}</Alert>}
      <div className="flex flex-wrap gap-3">
        <Input placeholder={t('Email, telefon yoki ism')} value={q} onChange={(e) => setQ(e.target.value)} className="max-w-sm" />
        <Select value={role} onChange={(e) => setRole(e.target.value)} className="max-w-[220px]">
          <option value="">{t('Barcha rollar')}</option>
          {ALL_ROLES.map((r) => <option key={r} value={r}>{roleLabel(t, r)}</option>)}
        </Select>
        <Button className="sm:ml-auto" onClick={() => { setCreate({ email: '', name: '', role: 'agronomist' }); setError(''); }}>
          <UserPlus className="h-4 w-4" />{t("Foydalanuvchi qo'shish")}
        </Button>
      </div>
      {!data ? <Spinner /> : (
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-400 text-left">
              <tr><th className="p-3">ID</th><th className="p-3">Email</th><th className="p-3">{t('Telefon')}</th><th className="p-3">{t('Ism')}</th><th className="p-3">{t('Tuman')}</th><th className="p-3">{t("Ro'yxatdan o'tgan")}</th><th className="p-3">{t('Rol')}</th><th className="p-3">{t('Holat')}</th></tr>
            </thead>
            <tbody>
              {data.items.map((u) => {
                const self = u.id === me?.id;
                const locked = self || (!isSuper && ADMIN_ROLES.includes(u.role));
                return (
                  <tr key={u.id} className={`border-t border-slate-50 ${u.is_active ? '' : 'opacity-60'}`}>
                    <td className="p-3 text-slate-400">{u.id}</td>
                    <td className="p-3">{u.email}{self && <Badge tone="emerald" className="ml-2">{t('Siz')}</Badge>}</td>
                    <td className="p-3 font-mono whitespace-nowrap">{u.phone}</td>
                    <td className="p-3">{u.name}</td>
                    <td className="p-3">{place(u.district)}</td>
                    <td className="p-3 whitespace-nowrap text-slate-500">{dateTime(u.created_at, lang)}</td>
                    <td className="p-3">
                      {locked ? (
                        <Badge tone={u.role === 'superadmin' ? 'violet' : u.role === 'admin' ? 'blue' : 'slate'}>{roleLabel(t, u.role)}</Badge>
                      ) : (
                        <Select value={u.role} onChange={(e) => update(u, { role: e.target.value })} className="py-1.5" aria-label={t('Rol')}>
                          {assignable.map((r) => <option key={r} value={r}>{roleLabel(t, r)}</option>)}
                        </Select>
                      )}
                    </td>
                    <td className="p-3">
                      {!locked && (
                        <Button size="sm" variant={u.is_active ? 'ghost' : 'secondary'} onClick={() => update(u, { is_active: !u.is_active })}>
                          {u.is_active ? t('Bloklash') : t('Faollashtirish')}
                        </Button>
                      )}
                      {locked && !u.is_active && <Badge tone="red">{t('Bloklangan')}</Badge>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <div className="p-3 flex items-center justify-between text-xs text-slate-400">
            <span>{t('Jami: {n}', { n: data.total })}</span>
            {pages > 1 && (
              <span className="flex items-center gap-2">
                <Button size="sm" variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)} aria-label={t('Oldingi')}><ChevronLeft className="h-4 w-4" /></Button>
                {page} / {pages}
                <Button size="sm" variant="ghost" disabled={page >= pages} onClick={() => setPage(page + 1)} aria-label={t('Keyingi')}><ChevronRight className="h-4 w-4" /></Button>
              </span>
            )}
          </div>
        </Card>
      )}
      <Modal open={!!create} onClose={() => setCreate(null)} title={t("Foydalanuvchi qo'shish")}>
        {create && (
          <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); submit(); }}>
            {error && <Alert tone="red">{error}</Alert>}
            <Field label="Email"><Input type="email" required autoFocus value={create.email} onChange={(e) => setCreate({ ...create, email: e.target.value })} placeholder="ism@gmail.com" /></Field>
            <Field label={t('Ism (ixtiyoriy)')}><Input value={create.name} onChange={(e) => setCreate({ ...create, name: e.target.value })} /></Field>
            <Field label={t('Rol')}>
              <Select value={create.role} onChange={(e) => setCreate({ ...create, role: e.target.value as Role })}>
                {assignable.map((r) => <option key={r} value={r}>{roleLabel(t, r)}</option>)}
              </Select>
            </Field>
            <Alert tone="blue">{t("Parol yo'q: foydalanuvchi shu email bilan kiradi, kod pochtasiga keladi. Birinchi kirishda shartlarga rozilik beradi.")}</Alert>
            <Button type="submit" loading={saving}>{t("Qo'shish")}</Button>
          </form>
        )}
      </Modal>
    </div>
  );
};

export default UsersTab;
