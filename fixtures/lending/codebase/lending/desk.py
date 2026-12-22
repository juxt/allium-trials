import logging

from .config import DAMAGE_FINE, MAX_LOANS
from .models import AuditEntry
from . import cache, mail

log = logging.getLogger(__name__)


def borrow(session, member, book):
    """Lend `book` to `member`, or refuse and record why."""
    if book.holder_id is not None or member.loans_held >= MAX_LOANS:
        session.add(AuditEntry(kind="refused", member_id=member.id, book_id=book.id))
        log.info("refused loan of %s to %s", book.id, member.id)
        return False
    book.holder_id = member.id
    member.loans_held += 1
    session.add(AuditEntry(kind="loan", member_id=member.id, book_id=book.id))
    cache.mark_unavailable(book.id)
    mail.send_receipt(member, book)
    return True


def give_back(session, member, book, damaged=False):
    """Take `book` back from `member`; fine a damaged return."""
    if book.holder_id != member.id:
        return False  # not theirs to return: nothing recorded
    book.holder_id = None
    member.loans_held -= 1
    session.add(AuditEntry(kind="return", member_id=member.id, book_id=book.id))
    if damaged:
        session.add(AuditEntry(kind="fine", member_id=member.id, book_id=book.id, amount=DAMAGE_FINE))
    cache.mark_available(book.id)
    return True
