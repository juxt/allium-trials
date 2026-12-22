from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    loans_held = Column(Integer, nullable=False, default=0)


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    holder_id = Column(Integer, ForeignKey("members.id"), nullable=True)  # who has it, if anyone


class AuditEntry(Base):
    # What finance reconciles: one row per decision the desk makes.
    __tablename__ = "audit"
    id = Column(Integer, primary_key=True)
    kind = Column(String, nullable=False)  # "loan", "return", "fine", "refused"
    member_id = Column(Integer, nullable=False)
    book_id = Column(Integer, nullable=False)
    amount = Column(Integer, nullable=False, default=0)


class WaitlistEntry(Base):
    # Left over from the reservations pilot; nothing reads or writes it.
    __tablename__ = "waitlist"
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer)
    book_id = Column(Integer)
