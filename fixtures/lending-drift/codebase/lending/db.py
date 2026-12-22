from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from .models import Book, Member

_engine = create_engine("sqlite:///lending.db")


@contextmanager
def session_scope():
    with Session(_engine) as s:
        yield s
        s.commit()


def get_member(s, member_id):
    return s.get(Member, member_id)


def get_book(s, book_id):
    return s.get(Book, book_id)
