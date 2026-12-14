import json
from getpass import getpass
from smtplib import SMTPException

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from accounts.mail import CONFIG, PortalSMTP


class Command(BaseCommand):
    help = "Verify Gmail SMTP and save local sender settings outside the repository."

    def handle(self, **options):
        if settings.EMAIL_HOST_USER or settings.EMAIL_HOST != "smtp.gmail.com":
            raise CommandError("SMTP environment settings already take precedence.")
        email = input("Sender Gmail address: ").strip()
        try:
            validate_email(email)
        except ValidationError:
            raise CommandError("Invalid sender email.") from None
        password = getpass("Gmail App Password (hidden): ").replace(" ", "")
        if len(password) != 16:
            raise CommandError("Expected a 16-character Google App Password.")
        try:
            with PortalSMTP(username=email, password=password):
                pass
        except (OSError, SMTPException):
            raise CommandError("Gmail connection failed. Check network, sender and App Password.") from None
        CONFIG.parent.mkdir(mode=0o700, exist_ok=True)
        temp = CONFIG.with_suffix(".tmp")
        with temp.open("w", encoding="utf8") as stream:
            temp.chmod(0o600)
            json.dump({"email": email, "password": password}, stream)
        temp.replace(CONFIG)
        self.stdout.write(self.style.SUCCESS("Gmail verified. Request a new password reset link."))
