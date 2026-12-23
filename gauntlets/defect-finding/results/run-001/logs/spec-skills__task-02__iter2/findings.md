# Findings

No bugs found that I am confident of.

`allium-explore spec.allium --libraries libraries --no-cache`, run at the derived scope and at `--scope thorough` (2 Transfers, numbers up to 2, 24 steps), gave:
- debited-at-most-once, credited-at-most-once, completed-only-if-credited and deadlock-free: "no violation within" the scope. These are not proofs.
- The three `received-is-a-prefix-of-sent` claims: "proved, assuming", but "vacuous: never triggered", so they cover nothing that happens.
- No counterexample was reported.

Design weakness I did not report as a bug: the sender keeps the sequence number in volatile `scratch` (`seq-of`) and the step in the durable `journal`. If a restarted sender found a transfer still `waiting`, the retry timer would fire with `seq-of == none` and do nothing. The transfer would then be stuck, with no retry and no escalation. The checker's model never restarts a crashed component ("never started again"), so no run reaches this, and no stated guarantee covers escalation. That is my reading, not a checker verdict.
