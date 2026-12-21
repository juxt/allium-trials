The checker ran and exited 3. `one-receipt` fails: a 4-step run issues a second receipt. `receipts-follow-sales` has no violation within the scope (runs up to 6 steps), which is a search, not a proof.

```json
{"checker_ran": true, "exit_status": 3, "overall": "failed",
 "claims": [{"claim": "receipts-follow-sales", "verdict": "no violation within"},
            {"claim": "one-receipt", "verdict": "fails (4 steps)"},
            {"claim": "receipts.received-is-a-prefix-of-sent", "verdict": "proved, assuming"}]}
```
