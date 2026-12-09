"""Mailversand per SMTP (Konfiguration über Umgebungsvariablen MAIL_*).

In Tests (TESTING=True) werden Mails nicht versendet, sondern in app.extensions["outbox"] gesammelt.
"""

import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from flask import current_app

from .models.user import DEFAULT_LANGUAGE, LANGUAGES

VERIFY_EMAIL_PATH = "/verify-email"
RESET_PASSWORD_PATH = "/reset-password"

TEMPLATES = {
    "verify_email": {
        "de": (
            "Juggertube: E-Mail-Adresse bestätigen",
            "Hallo {username},\n\n"
            "bitte bestätige deine E-Mail-Adresse über diesen Link:\n{link}\n\n"
            "Der Link ist 24 Stunden gültig.\n\n"
            "Falls du das nicht angefordert hast, kannst du diese Mail ignorieren.\n",
        ),
        "en": (
            "Juggertube: Confirm your email address",
            "Hi {username},\n\n"
            "please confirm your email address using this link:\n{link}\n\n"
            "The link is valid for 24 hours.\n\n"
            "If you did not request this, you can ignore this email.\n",
        ),
    },
    "reset_password": {
        "de": (
            "Juggertube: Passwort zurücksetzen",
            "Hallo {username},\n\n"
            "über diesen Link kannst du ein neues Passwort setzen:\n{link}\n\n"
            "Der Link ist 1 Stunde gültig.\n\n"
            "Falls du das nicht angefordert hast, kannst du diese Mail ignorieren.\n",
        ),
        "en": (
            "Juggertube: Reset your password",
            "Hi {username},\n\n"
            "you can set a new password using this link:\n{link}\n\n"
            "The link is valid for 1 hour.\n\n"
            "If you did not request this, you can ignore this email.\n",
        ),
    },
}


@dataclass
class Mail:
    to: str
    subject: str
    body: str
    link: str


def link(path: str, token: str) -> str:
    return f"{current_app.config['APP_BASE_URL']}{path}?token={token}"


def send_template(template: str, to: str, language: str, username: str, url: str) -> None:
    language = language if language in LANGUAGES else DEFAULT_LANGUAGE
    subject, body = TEMPLATES[template][language]
    send_mail(Mail(to=to, subject=subject, body=body.format(username=username, link=url), link=url))


def send_mail(mail: Mail) -> None:
    config = current_app.config
    if config.get("TESTING"):
        current_app.extensions.setdefault("outbox", []).append(mail)
        return

    message = EmailMessage()
    message["From"] = config["MAIL_DEFAULT_SENDER"]
    message["To"] = mail.to
    message["Subject"] = mail.subject
    message.set_content(mail.body)

    with smtplib.SMTP(config["MAIL_SERVER"], config["MAIL_PORT"], timeout=10) as smtp:
        if config["MAIL_USE_TLS"]:
            smtp.starttls()
        if config["MAIL_USERNAME"]:
            smtp.login(config["MAIL_USERNAME"], config["MAIL_PASSWORD"])
        smtp.send_message(message)
