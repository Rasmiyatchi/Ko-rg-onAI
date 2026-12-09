"""M8 Telegram bot (optional): photo -> the same diagnosis pipeline (M2) -> result + approved treatments.

Run: docker compose --profile bot up   (needs TELEGRAM_BOT_TOKEN)
Flow: /start -> consent button -> e-mail -> 6-digit code from the e-mail (same rules as the web, services/otp.py)
      -> Telegram is linked to that account -> send photos.
Long polling via the plain Bot API (no extra dependency).
"""

from __future__ import annotations

import logging
import time

import httpx
from sqlalchemy import select

from app.config import get_settings
from app.core import ratelimit
from app.core.images import ImageRejected, process_image
from app.core.text import mask_email
from app.db import session_factory
from app.models import Crop, Diagnosis, Disease, User
from app.models.user import REQUIRED_CONSENTS
from app.services.catalog import WARNING_TEXT_UZ, visible_treatments
from app.services.diagnosis import create_diagnosis, enqueue
from app.services.otp import OtpError, request_code, verify_code

log = logging.getLogger("korgon.bot")

CONSENT_TEXT = (
    "Ko'rg'on AI — o'simlik kasalligini rasm orqali aniqlash.\n\n"
    "Davom etish uchun roziligingiz kerak:\n"
    "• rasmingiz tashxis uchun tashqi AI xizmatiga (Google Gemini) yuboriladi; joylashuv (GPS) va "
    "boshqa metama'lumotlar olib tashlanadi, ism va email yuborilmaydi;\n"
    "• AI tashxisi maslahat xarakteriga ega; dorini ishlatishdan oldin yorliqni o'qiyman va agronomga murojaat qilaman."
)
OUTCOME_TEXT = {
    "bad_quality": "Rasm sifati yetarli emas (qorong'i, xira yoki juda kichik). Bargni yaqindan, kunduzgi yorug'likda qayta suratga oling.",
    "not_plant": "Rasmda o'simlik topilmadi. Barg, poya yoki mevani yaqindan suratga oling.",
    "not_detected": "Aniq aniqlanmadi. Taxmin asosida dori tavsiya qilinmaydi — yaxshiroq rasm yuboring yoki agronomga murojaat qiling.",
    "uncertain": "Aniq emas: AI ikki xil xulosaga keldi. Natija agronom ko'rigiga yuborildi.",
}


class Bot:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"
        self.file_base = f"https://api.telegram.org/file/bot{token}"
        self.http = httpx.Client(timeout=60)
        self.state: dict[int, dict] = {}  # telegram user id -> {"step": "email"|"code", "email": ...}

    def call(self, method: str, **params):
        r = self.http.post(f"{self.base}/{method}", json=params)
        r.raise_for_status()
        return r.json().get("result")

    def send(self, chat_id: int, text: str, **kw):
        return self.call("sendMessage", chat_id=chat_id, text=text[:4000], **kw)

    # ------------------------------------------------------------------ handlers
    def handle(self, upd: dict) -> None:
        if "callback_query" in upd:
            cq = upd["callback_query"]
            chat_id = cq["message"]["chat"]["id"]
            if cq.get("data") == "consent":
                self.state[cq["from"]["id"]] = {"step": "email"}
                self.call("answerCallbackQuery", callback_query_id=cq["id"])
                self.send(chat_id, "Rahmat! Email manzilingizni yozing (masalan: ism@gmail.com).")
            return
        msg = upd.get("message") or {}
        chat_id = (msg.get("chat") or {}).get("id")
        from_id = (msg.get("from") or {}).get("id")
        if not chat_id or not from_id:
            return
        text = (msg.get("text") or "").strip()
        if text.startswith("/start"):
            self.send(chat_id, CONSENT_TEXT, reply_markup={"inline_keyboard": [[{"text": "✅ Roziman", "callback_data": "consent"}]]})
        elif "photo" in msg:
            self.on_photo(chat_id, from_id, msg["photo"])
        elif text and from_id in self.state:
            self.on_text(chat_id, from_id, text)
        else:
            self.send(chat_id, "O'simlik bargining rasmini yuboring. Boshlash uchun: /start")

    def on_text(self, chat_id: int, from_id: int, text: str) -> None:
        st = self.state[from_id]
        db = session_factory()()
        try:
            if st["step"] == "email":
                try:
                    email, _ = request_code(db, text)
                except OtpError as exc:
                    self.send(chat_id, BOT_ERRORS.get(exc.code, BOT_ERRORS["default"]))
                    return
                self.state[from_id] = {"step": "code", "email": email}
                self.send(chat_id, f"{mask_email(email)} manziliga 6 xonali kod yubordik. Kodni shu yerga yozing.\n"
                                   "Xat kelmasa, Spam papkasini tekshiring.")
                return
            try:
                user, _ = verify_code(db, st["email"], text, REQUIRED_CONSENTS)
            except OtpError as exc:
                if exc.code in ("otp_expired", "otp_too_many_attempts"):
                    self.state[from_id] = {"step": "email"}
                self.send(chat_id, BOT_ERRORS.get(exc.code, BOT_ERRORS["default"]))
                return
            link_telegram(db, user, from_id)
            self.state.pop(from_id, None)
        finally:
            db.close()
        self.send(chat_id, "Tayyor! Endi kasallangan bargning rasmini yuboring.")

    def on_photo(self, chat_id: int, from_id: int, photos: list[dict]) -> None:
        s = get_settings()
        db = session_factory()()
        try:
            user = db.scalar(select(User).where(User.telegram_id == from_id))
            if user is None or not user.is_active:
                self.send(chat_id, "Avval ro'yxatdan o'ting: /start")
                return
            if not ratelimit.hit(f"dx:{user.id}", s.rate_diagnosis_per_min, 60).allowed:
                self.send(chat_id, "Juda ko'p so'rov. Bir daqiqadan keyin urinib ko'ring.")
                return
            file_id = max(photos, key=lambda p: p.get("file_size", 0))["file_id"]
            path = self.call("getFile", file_id=file_id)["file_path"]
            data = self.http.get(f"{self.file_base}/{path}").content
            try:
                img = process_image(data)
            except ImageRejected:
                self.send(chat_id, "Rasmni o'qib bo'lmadi. Boshqa rasm yuboring.")
                return
            self.send(chat_id, "⏳ Tahlil qilinmoqda...")
            dx = create_diagnosis(db, user, [img], source="telegram")
            dx_id = dx.id
        finally:
            db.close()
        enqueue(dx_id)
        self.send(chat_id, self.wait_and_format(dx_id))

    def wait_and_format(self, dx_id: int, timeout: int = 120) -> str:
        deadline = time.time() + timeout
        while time.time() < deadline:
            db = session_factory()()
            try:
                dx = db.get(Diagnosis, dx_id)
                if dx and dx.status in ("done", "failed"):
                    return format_result(db, dx)
            finally:
                db.close()
            time.sleep(2)
        return "Hozir band, bir necha daqiqadan keyin urinib ko'ring."

    def run(self) -> None:
        offset = 0
        log.info("telegram bot started")
        while True:
            try:
                for upd in self.call("getUpdates", offset=offset, timeout=30) or []:
                    offset = upd["update_id"] + 1
                    try:
                        self.handle(upd)
                    except Exception:  # noqa: BLE001
                        log.exception("update failed")
            except httpx.HTTPError:
                log.warning("telegram polling error, retrying")
                time.sleep(5)


BOT_ERRORS = {
    "invalid_email": "Email manzil noto'g'ri. Qaytadan yozing.",
    "rate_limited": "Juda ko'p urinish. Bir daqiqadan keyin qayta urinib ko'ring.",
    "email_send_failed": "Xat yuborilmadi. Birozdan keyin qayta urinib ko'ring.",
    "otp_invalid": "Kod noto'g'ri. Qaytadan yozing.",
    "otp_expired": "Kod muddati tugagan. Email manzilingizni qayta yozing.",
    "otp_too_many_attempts": "Urinishlar ko'p bo'ldi. Email manzilingizni qayta yozing.",
    "user_blocked": "Hisobingiz bloklangan. Administratorga murojaat qiling.",
    "default": "Xatolik yuz berdi. /start bilan qayta boshlang.",
}


def link_telegram(db, user: User, telegram_id: int) -> None:
    """One Telegram account belongs to one Ko'rg'on account (moved if it was linked elsewhere)."""
    other = db.scalar(select(User).where(User.telegram_id == telegram_id, User.id != user.id))
    if other is not None:
        other.telegram_id = None
        db.flush()
    user.telegram_id = telegram_id
    db.commit()
    log.info("telegram linked to %s", mask_email(user.email))


def format_result(db, dx: Diagnosis) -> str:
    s = get_settings()
    link = f"\n\nBatafsil: {s.public_app_url}/diagnoses/{dx.id}"
    if dx.status == "failed":
        return "Hozir band, bir necha daqiqadan keyin urinib ko'ring." if dx.error_code == "busy" else "Tahlil amalga oshmadi."
    if dx.outcome in OUTCOME_TEXT:
        return OUTCOME_TEXT[dx.outcome] + link
    disease = db.get(Disease, dx.disease_id) if dx.disease_id else None
    crop = db.get(Crop, dx.crop_id) if dx.crop_id else None
    if disease is None:
        return OUTCOME_TEXT["not_detected"] + link
    if disease.is_healthy:
        return f"🌿 {crop.name_uz if crop else ''}: o'simlik sog'lom ({round((dx.confidence or 0) * 100)}%)." + link
    owner = db.get(User, dx.user_id)
    lines = [f"🔎 {crop.name_uz if crop else ''} — {disease.name_uz}", f"Ishonch: {round((dx.confidence or 0) * 100)}%"]
    if dx.needs_review:
        lines.append("Natija agronom tomonidan qo'shimcha tekshiriladi.")
    ts = visible_treatments(db, disease.id, owner.farm_type if owner else None)
    if ts:
        lines.append("\nTavsiyalar:")
        for t in ts:
            line = f"• {t.title_uz}"
            if t.method != "agrotechnical" and t.product_name:
                line += f"\n  {t.product_name} (ro'yxat № {t.registry_no})"
                if t.dosage:
                    line += f"\n  Yorliqdagi doza: {t.dosage}"
            lines.append(line)
        lines.append(f"\n⚠️ {WARNING_TEXT_UZ}")
    else:
        lines.append("\nTavsiya hali tayyorlanmagan, agronomga murojaat qiling.")
    return "\n".join(lines) + link


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    token = get_settings().telegram_bot_token
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set")
    Bot(token).run()


if __name__ == "__main__":
    main()
