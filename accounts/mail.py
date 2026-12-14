import json
from pathlib import Path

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
