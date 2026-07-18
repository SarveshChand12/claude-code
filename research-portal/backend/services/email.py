"""Email notification stub.

Not wired to a real SMTP server yet. When ready, fill in send_email() with a
smtplib call using EMAIL_* env vars, and call it from:
  - routers/meetings.py: after a Meeting is created (upcoming meeting reminder)
  - backend/tasks.py: in the daily overdue-milestone / upcoming-meeting check
"""

import os
import smtplib
from email.message import EmailMessage

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "no-reply@research-portal.local")


def send_email(to: str, subject: str, body: str) -> None:
    """Send a plaintext email. No-op (logs only) until SMTP_HOST is configured."""
    if not SMTP_HOST:
        print(f"[email stub] Would send to={to} subject={subject!r}")
        return

    msg = EmailMessage()
    msg["From"] = EMAIL_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
