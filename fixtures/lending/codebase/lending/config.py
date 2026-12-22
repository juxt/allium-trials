import os

# Circulation policy CP-2 (library board, 2026): a member holds at most this many books at once.
MAX_LOANS = 3

# Fines policy FP-1: a book returned damaged is fined exactly this, in whole pounds.
DAMAGE_FINE = 4

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
SENDGRID_KEY = os.environ.get("SENDGRID_KEY", "")
RESERVATIONS_ENABLED = False  # the reservations pilot was switched off in 2025 and never shipped
