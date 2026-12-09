"""Check the e-mail settings by sending a real test message.

    docker compose exec backend python -m app.mail_test siz@gmail.com
"""

from __future__ import annotations

import logging
import sys

from app.config import get_settings
from app.core.mailer import MailError, login_code_message, send_email
from app.core.text import EmailError, mask_email, normalize_email

HINTS = {
    "auth_failed": (
        "Gmail login rad etildi. Tekshiring:\n"
        "  1) SMTP_USER — to'liq Gmail manzil (ism@gmail.com);\n"
        "  2) SMTP_PASSWORD — oddiy parol EMAS, 16 belgili 'App password' (myaccount.google.com/apppasswords);\n"
        "  3) Google hisobida 2 bosqichli tasdiqlash yoqilgan bo'lishi kerak."
    ),
    "connection_failed": (
        "SMTP serverga ulanib bo'lmadi. SMTP_HOST / SMTP_PORT / SMTP_SECURITY ni tekshiring\n"
        "(Gmail: smtp.gmail.com, 587, starttls) va internet / antivirus 587-portni to'smayotganini tekshiring."
    ),
    "rejected": "Server xatni qabul qilmadi (qabul qiluvchi manzil yoki 'From' noto'g'ri). SMTP_FROM ni bo'sh qoldiring.",
    "send_failed": "Xat yuborilmadi. Backend logini tekshiring: docker compose logs backend",
}


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    if not argv:
        print("Foydalanish: python -m app.mail_test qabul@qiluvchi.uz")
        return 2
    try:
        to = normalize_email(argv[0])
    except EmailError:
        print("Email manzil noto'g'ri.")
        return 2
    s = get_settings()
    print(f"Provayder: {s.email_provider}")
    if s.email_provider == "smtp":
        print(f"Server:    {s.smtp_host}:{s.smtp_port} ({s.smtp_security})")
        print(f"Login:     {mask_email(s.smtp_user) if s.smtp_user else '(bo`sh)'}  parol: {'bor' if s.smtp_password else 'BO`SH'}")
        print(f"Kimdan:    {s.effective_smtp_from}")
        if not s.smtp_user or not s.smtp_password:
            print("\nXATO: .env da SMTP_USER va SMTP_PASSWORD to'ldirilmagan.")
            return 1
    subject, text, html = login_code_message("123456", max(1, s.otp_ttl_sec // 60))
    try:
        send_email(to, "Ko'rg'on AI: test xat — " + subject.split(": ", 1)[-1], "Bu test xat.\n\n" + text, html)
    except MailError as exc:
        print(f"\nXATO ({exc.reason}): {HINTS.get(exc.reason, HINTS['send_failed'])}")
        return 1
    print(f"\nOK: test xat {mask_email(to)} manziliga yuborildi. Pochtangizni (va Spam papkasini) tekshiring.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
