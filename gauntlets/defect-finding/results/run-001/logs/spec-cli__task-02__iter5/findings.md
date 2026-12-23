# Findings

No bugs found that I am confident of.

I checked the three `Remittance` guarantees (`debited-at-most-once`, `credited-at-most-once`, `completed-only-if-credited`) and deadlock-freedom with `allium-explore`. I ran the default scope and two wider ones: 2 Transfers with numbers up to 2 and 14 steps, and 2 Transfers with 24 steps. Every run reported no violation within its scope.

The bounds still limit this. The run with numbers up to 2 cut short the re-check of the sender-machine "together" assumption, so that one was not settled. The three `received-is-a-prefix-of-sent` claims are only vacuously proved, because nothing in the scope triggers them.

My reading of the spec agrees with the search:
- The debit and the first instruction are sent in one step.
- The receiver dedups on a sequence number from the journalled `next-seq`, and the sequence number is unique per transfer.
- A completion needs an ack, and an ack is only sent after a credit.
