# Findings

## 1. `completed-only-if-credited` broken: sequence numbers collide across transfers

**Guarantee:** `Remittance.completed-only-if-credited` — a transfer is reported complete only once the receiving bank has credited it.

**Cause:** `Sender.next-seq` is a single counter that advances only when an ack arrives (`on acks.receive`), not when a sequence number is allocated in `initiate`. `Receiver` deduplicates on `seen(s)` keyed by the sequence number alone, not by (transfer, seq). Any ack for a seen seq is treated as a duplicate and acked without crediting.

**Run (2 transfers, no crashes or losses needed):**
1. `initiate(T1)`: seq-of(T1)=0, instruction `credit(T1,0)` sent. next-seq is still 0, since no ack has arrived.
2. `initiate(T2)`: step(T2)==idle, so it proceeds. seq-of(T2)=0 and `credit(T2,0)` is sent.
3. The receiver handles `credit(T1,0)`: seen(0) is false, so it sets seen(0), credits T1 and acks `(T1,0)`.
4. The receiver handles `credit(T2,0)`: seen(0) is true, so it acks `(T2,0)` and sends no `credited(T2)`.
5. The sender handles `acked(T2,_)`: T2 is waiting, so it sets done and sends `completed(T2)`.

T2 is reported complete, and the customer is debited, but no credit for T2 was ever issued. The explorer confirms this with `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 10`: `completed-only-if-credited` fails in 6 steps. The default scope has one transfer, so it misses this.

**Related weakness:** `acked(t, _)` ignores the acked seq, so the sender can't tell which instruction an ack answers.

**Fix:** allocate the seq in `initiate` and increment `next-seq` there, and key the receiver's dedup on the transfer (or (t, seq)).
