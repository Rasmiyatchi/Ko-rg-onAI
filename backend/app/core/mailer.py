"""E-mail delivery for login codes.

EMAIL_PROVIDER=console  dev: the message is written to the server log (address masked)
EMAIL_PROVIDER=smtp     any SMTP server: Gmail (app password), domain mailbox, transactional service,
                        or the local Mailpit container (docker compose profile "dev").
"""

from __future__ import annotations

import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.config import get_settings
from app.core.text import mask_email

log = logging.getLogger("korgon.mail")


class MailError(Exception):
    """reason: auth_failed | connection_failed | rejected | send_failed"""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


def send_email(to: str, subject: str, text: str, html_body: str | None = None) -> None:
    s = get_settings()
    if s.email_provider == "console":
        log.warning("[DEV MAIL] to %s | %s\n%s", mask_email(to), subject, text)
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = s.effective_smtp_from
    msg["To"] = to
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=(s.effective_smtp_from.rsplit("@", 1)[-1].strip(" >") or "korgon.local"))
    msg.set_content(text)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
    try:
        if s.smtp_security == "ssl":
            server: smtplib.SMTP = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=s.smtp_timeout_sec,
                                                    context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=s.smtp_timeout_sec)
        with server:
            if s.smtp_security == "starttls":
                server.starttls(context=ssl.create_default_context())
            if s.smtp_user:
                server.login(s.smtp_user, s.effective_smtp_password)
            server.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        log.error("SMTP login failed for %s (code %s)", mask_email(s.smtp_user), exc.smtp_code)
        raise MailError("auth_failed", f"{exc.smtp_code}") from exc
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused, smtplib.SMTPDataError) as exc:
        log.error("SMTP rejected e-mail to %s: %s", mask_email(to), type(exc).__name__)
        raise MailError("rejected", type(exc).__name__) from exc
    except (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError, OSError) as exc:
        log.error("SMTP connection to %s:%s failed: %s", s.smtp_host, s.smtp_port, type(exc).__name__)
        raise MailError("connection_failed", type(exc).__name__) from exc
    except smtplib.SMTPException as exc:
        log.error("e-mail to %s failed: %s", mask_email(to), type(exc).__name__)
        raise MailError("send_failed", type(exc).__name__) from exc
    log.info("e-mail sent to %s", mask_email(to))


def login_code_message(code: str, ttl_min: int) -> tuple[str, str, str]:
    """(subject, text, html) — Uzbek (Latin) + Russian. No tracking pixels or external links."""
    subject = f"Ko'rg'on AI: tasdiqlash kodi {code}"
    text = (
        f"Ko'rg'on AI ga kirish uchun tasdiqlash kodi: {code}\n"
        f"Kod {ttl_min} daqiqa amal qiladi. Uni hech kimga bermang.\n"
        "Agar siz so'ramagan bo'lsangiz, bu xatni e'tiborsiz qoldiring.\n\n"
        f"Код подтверждения для входа в Ko'rg'on AI: {code}\n"
        f"Код действует {ttl_min} минут. Никому его не сообщайте.\n"
        "Если вы не запрашивали код, просто проигнорируйте это письмо.\n"
    )
    c = html.escape(code)
    html_body = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#f8fafc;font-family:Arial,Helvetica,sans-serif;color:#0f172a">
  <table role="presentation" width="100%" style="max-width:480px;margin:0 auto;background:#ffffff;border-radius:16px;padding:32px">
    <tr><td>
      <p style="font-size:22px;font-weight:bold;margin:0 0 16px">Ko'rg'on <span style="color:#059669">AI</span></p>
      <p style="margin:0 0 8px">Tizimga kirish uchun tasdiqlash kodi:</p>
      <p style="font-size:36px;font-weight:bold;letter-spacing:8px;margin:8px 0 16px;color:#059669">{c}</p>
      <p style="margin:0 0 4px;color:#475569">Kod {ttl_min} daqiqa amal qiladi. Uni hech kimga bermang.</p>
      <p style="margin:0 0 24px;color:#475569">Agar siz so'ramagan bo'lsangiz, bu xatni e'tiborsiz qoldiring.</p>
      <hr style="border:none;border-top:1px solid #e2e8f0;margin:0 0 16px">
      <p style="margin:0 0 4px;color:#475569">Код для входа: <b>{c}</b>. Действует {ttl_min} минут. Никому его не сообщайте.</p>
      <p style="margin:0;color:#94a3b8;font-size:12px">Если вы не запрашивали код, проигнорируйте это письмо.</p>
    </td></tr>
  </table>
</body></html>"""
    return subject, text, html_body
