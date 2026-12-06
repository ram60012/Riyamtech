"""Email notifications for RiyamTech.

``send_notification`` returns ``False`` (and never raises) when mail is
not configured, so routes can honestly tell the user whether an email
was actually sent. It returns ``True`` only after smtplib accepts the
message.
"""
import smtplib
from email.message import EmailMessage

from flask import current_app


def is_mail_configured():
    """True only when the minimum SMTP settings are present."""
    cfg = current_app.config
    return bool(cfg.get("MAIL_SERVER") and cfg.get("MAIL_USERNAME") and cfg.get("MAIL_PASSWORD"))


def send_notification(subject, body, to_addr=None):
    """Send a plain-text notification email.

    Returns True on success, False if mail is not configured or sending
    fails. Never raises.
    """
    try:
        if not is_mail_configured():
            current_app.logger.info("Mail not configured; skipping notification: %s", subject)
            return False

        cfg = current_app.config
        to_addr = to_addr or cfg.get("MAIL_NOTIFICATION_TO") or cfg.get("MAIL_DEFAULT_SENDER")
        if not to_addr:
            return False

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = cfg.get("MAIL_DEFAULT_SENDER")
        msg["To"] = to_addr
        msg.set_content(body)

        port = int(cfg.get("MAIL_PORT") or 587)
        if cfg.get("MAIL_USE_SSL"):
            server = smtplib.SMTP_SSL(cfg["MAIL_SERVER"], port, timeout=15)
        else:
            server = smtplib.SMTP(cfg["MAIL_SERVER"], port, timeout=15)
        try:
            if cfg.get("MAIL_USE_TLS"):
                server.starttls()
            server.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            server.send_message(msg)
        finally:
            try:
                server.quit()
            except Exception:
                pass
        return True
    except Exception:
        current_app.logger.exception("Failed to send notification email: %s", subject)
        return False
