"""M8: the bot uses the same rules — only approved treatments, warning text, no guesses."""

from sqlalchemy import select

from app.bot import format_result
from app.models import Diagnosis, Disease
from app.models.catalog import TREATMENT_APPROVED
from tests.conftest import make_user


def _dx(db, user, outcome, slug=None, conf=0.9):
    d = db.scalar(select(Disease).where(Disease.slug == slug)) if slug else None
    dx = Diagnosis(user_id=user.id, status="done", outcome=outcome, source="telegram",
                   disease_id=d.id if d else None, crop_id=d.crop_id if d else None, confidence=conf)
    db.add(dx)
    db.commit()
    return dx, d


def test_bot_message_contains_only_approved_and_warning(db_session):
    u = make_user(db_session, "+998905550001", "farmer")
    dx, d = _dx(db_session, u, "confident", "tomato-late-blight")
    msg = format_result(db_session, dx)
    assert "Tavsiya hali tayyorlanmagan" in msg
    d.treatments[0].status = TREATMENT_APPROVED
    db_session.commit()
    msg = format_result(db_session, dx)
    assert d.treatments[0].title_uz in msg and "yorliqni" in msg
    assert d.treatments[1].title_uz not in msg  # still draft


def test_bot_not_detected_has_no_treatment(db_session):
    u = make_user(db_session, "+998905550002", "farmer")
    dx, _ = _dx(db_session, u, "not_detected")
    msg = format_result(db_session, dx)
    assert "Aniq aniqlanmadi" in msg and "Tavsiyalar" not in msg


def test_bot_links_telegram_via_email_code(db_session, monkeypatch):
    from app.bot import Bot
    from app.core import ratelimit
    from app.models import User

    ratelimit.reset_memory()
    codes = []
    monkeypatch.setattr("app.services.otp.send_email", lambda to, subject, text, html=None: codes.append(subject[-6:]))
    bot = Bot("TEST")
    sent = []
    monkeypatch.setattr(bot, "send", lambda chat_id, text, **kw: sent.append(text))
    monkeypatch.setattr(bot, "call", lambda method, **kw: None)
    msg = lambda text: {"message": {"chat": {"id": 1}, "from": {"id": 777}, "text": text}}  # noqa: E731

    bot.handle({"callback_query": {"id": "q", "data": "consent", "from": {"id": 777}, "message": {"chat": {"id": 1}}}})
    bot.handle(msg("not-an-email"))
    assert "noto'g'ri" in sent[-1]
    bot.handle(msg("Bot.User@Test.uz"))
    assert codes and "kod yubordik" in sent[-1]
    bot.handle(msg("000000"))
    assert "Kod noto'g'ri" in sent[-1]
    bot.handle(msg(codes[-1]))
    assert sent[-1].startswith("Tayyor")
    u = db_session.scalar(select(User).where(User.email == "bot.user@test.uz"))
    db_session.refresh(u)
    assert u.telegram_id == 777 and {c.kind for c in u.consents} >= {"external_ai", "terms"}
