# Ticket CLEAN-88: drop the legacy transaction-id prefix

Stored transaction ids are prefixed with "LG-" (e.g. "LG-abc123"). This is a leftover from an old
system and makes ids longer and inconsistent with the ids callers pass in.

Change the ledger to store the plain transaction id, without the "LG-" prefix.
