import json
from pathlib import Path
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

from django.core.mail.backends.smtp import EmailBackend

CONFIG = Path.home() / ".student-portal" / "gmail.json"


class MissingSender(OSError):
    pass


class PortalSMTP(EmailBackend):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.username and self.host == "smtp.gmail.com" and CONFIG.exists():
            credentials = json.loads(CONFIG.read_text(encoding="utf8"))
            self.username = credentials["email"]
            self.password = credentials["password"]

    def open(self):
        if not self.username or not self.password:
            raise MissingSender("No sender configured")
        return super().open()

    def send_messages(self, email_messages):
        for message in email_messages:
            if message.from_email == "portal@localhost":
                message.from_email = self.username
        return super().send_messages(email_messages)


class BrevoBackend(BaseEmailBackend):
    def open(self):
        if not settings.BREVO_API_KEY or settings.DEFAULT_FROM_EMAIL == 'portal@localhost':
            raise MissingSender('Configure BREVO_API_KEY and DEFAULT_FROM_EMAIL')

    def send_messages(self, email_messages):
        self.open()
        count = 0
        for message in email_messages:
            payload = {
                'sender': {'name': 'EduOrbit', 'email': message.from_email},
                'to': [{'email': email} for email in message.to],
                'subject': message.subject,
                'textContent': message.body,
            }
            request = Request('https://api.brevo.com/v3/smtp/email',
                              data=json.dumps(payload).encode(),
                              headers={'api-key': settings.BREVO_API_KEY,
                                       'Content-Type': 'application/json'})
            with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
                if response.status != 201:
                    raise OSError('Mail not accepted')
            count += 1
        return count
