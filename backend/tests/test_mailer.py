import logging

import pytest

from app.config import get_settings
from app.core import mailer
from app.core.text import EmailError, mask_email, normalize_email


class FakeSMTP:
    instances: list = []

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port, self.calls, self.sent = host, port, [], []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.calls.append("quit")

    def starttls(self, context=None):
        self.calls.append("starttls")

    def login(self, user, password):
        self.calls.append(("login", user))

    def send_message(self, msg):
        self.sent.append(msg)


@pytest.fixture()
def smtp(monkeypatch):
    FakeSMTP.instances = []
    s = get_settings()
    for k, v in dict(email_provider="smtp", smtp_host="smtp.test", smtp_port=587, smtp_user="bot@test.uz",
                     smtp_password="secret", smtp_security="starttls", smtp_from="Ko'rg'on AI <no-reply@test.uz>").items():
        monkeypatch.setattr(s, k, v)
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", FakeSMTP)
    return FakeSMTP


def test_smtp_starttls_login_and_message(smtp):
    subject, text, html = mailer.login_code_message("123456", 10)
    mailer.send_email("ali@test.uz", subject, text, html)
    srv = smtp.instances[0]
    assert (srv.host, srv.port) == ("smtp.test", 587)
    assert srv.calls[:2] == ["starttls", ("login", "bot@test.uz")]
    msg = srv.sent[0]
    assert msg["To"] == "ali@test.uz" and "123456" in msg["Subject"]
    parts = {p.get_content_type(): p.get_content() for p in msg.iter_parts()}
    assert "123456" in parts["text/plain"] and "123456" in parts["text/html"]
    assert "10 daqiqa" in parts["text/plain"] and "10 минут" in parts["text/plain"]
    assert "<img" not in parts["text/html"]  # no tracking pixels


def test_smtp_plain_for_local_mailpit(smtp, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "smtp_security", "none")
    monkeypatch.setattr(s, "smtp_user", "")
    mailer.send_email("ali@test.uz", "s", "t")
    assert smtp.instances[0].calls == ["quit"]  # no TLS, no auth


def test_smtp_failure_raises_mail_error(smtp, monkeypatch):
    def broken(self, msg):
        raise OSError("connection reset")

    monkeypatch.setattr(FakeSMTP, "send_message", broken)
    with pytest.raises(mailer.MailError) as e:
        mailer.send_email("ali@test.uz", "s", "t")
    assert e.value.reason == "connection_failed"


def test_console_provider_masks_address(caplog):
    with caplog.at_level(logging.WARNING, logger="korgon.mail"):
        mailer.send_email("abdulla@example.com", "kod 111222", "kod 111222")
    assert "a***@example.com" in caplog.text and "abdulla@example.com" not in caplog.text


@pytest.mark.parametrize("raw,expected", [("  Ali@Gmail.COM ", "ali@gmail.com"), ("a.b+uz@mail.ru", "a.b+uz@mail.ru")])
def test_normalize_email(raw, expected):
    assert normalize_email(raw) == expected


@pytest.mark.parametrize("bad", ["", "a@b", "a@@b.uz", ".a@b.uz", "a.@b.uz", "a b@c.uz"])
def test_normalize_email_rejects(bad):
    with pytest.raises(EmailError):
        normalize_email(bad)


def test_mask_email():
    assert mask_email("zarina@mail.uz") == "z***@mail.uz" and mask_email(None) == "***"


def test_gmail_app_password_spaces_and_sender(smtp, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "smtp_host", "smtp.gmail.com")
    monkeypatch.setattr(s, "smtp_user", "korgon.uz@gmail.com")
    monkeypatch.setattr(s, "smtp_password", "abcd efgh ijkl mnop")
    monkeypatch.setattr(s, "smtp_from", "")
    logins = []
    monkeypatch.setattr(FakeSMTP, "login", lambda self, u, p: logins.append((u, p)))
    mailer.send_email("ali@test.uz", "s", "t")
    assert logins == [("korgon.uz@gmail.com", "abcdefghijklmnop")]
    assert smtp.instances[0].sent[0]["From"] == "Ko'rg'on AI <korgon.uz@gmail.com>"


def test_auth_failure_has_reason(smtp, monkeypatch):
    def bad_login(self, u, p):
        raise mailer.smtplib.SMTPAuthenticationError(535, b"5.7.8 Username and Password not accepted")

    monkeypatch.setattr(FakeSMTP, "login", bad_login)
    with pytest.raises(mailer.MailError) as e:
        mailer.send_email("ali@test.uz", "s", "t")
    assert e.value.reason == "auth_failed"


def test_mail_test_cli(smtp, monkeypatch, capsys):
    from app import mail_test

    assert mail_test.main(["ali@test.uz"]) == 0 and "OK" in capsys.readouterr().out
    monkeypatch.setattr(get_settings(), "smtp_password", "")
    assert mail_test.main(["ali@test.uz"]) == 1 and "SMTP_PASSWORD" in capsys.readouterr().out
    assert mail_test.main(["not-an-email"]) == 2
