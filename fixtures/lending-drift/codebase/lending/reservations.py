from .config import RESERVATIONS_ENABLED
from .models import WaitlistEntry


def reserve(session, member, book):
    # Pilot code, switched off (RESERVATIONS_ENABLED is False); no route calls it.
    if not RESERVATIONS_ENABLED:
        raise RuntimeError("reservations are disabled")
    session.add(WaitlistEntry(member_id=member.id, book_id=book.id))
