from .config import SENDGRID_KEY


def send_receipt(member, book):
    if not SENDGRID_KEY:
        return
    # SendGrid call elided in this fixture
