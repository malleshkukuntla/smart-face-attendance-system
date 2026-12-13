import smtplib
from email.message import EmailMessage

from flask import current_app


def email_enabled():
    c = current_app.config
    return bool(c.get("SMTP_HOST") and c.get("SMTP_FROM"))


def send_email(to, subject, text):
    """Returns True only if the message was really handed to an SMTP server."""
    if not email_enabled():
        return False
    c = current_app.config
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = c["SMTP_FROM"], to, subject
    msg.set_content(text)
    try:
        with smtplib.SMTP(c["SMTP_HOST"], c["SMTP_PORT"], timeout=15) as s:
            if c["SMTP_USE_TLS"]:
                s.starttls()
            if c["SMTP_USER"]:
                s.login(c["SMTP_USER"], c["SMTP_PASSWORD"])
            s.send_message(msg)
        return True
    except Exception:
        current_app.logger.warning("Email delivery failed for a message (details omitted)")
        return False
