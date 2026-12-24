# PayGate API — Integration Guide

PayGate is our card-charging service. Integrate over HTTPS/JSON.

## Charging a card

`POST /v1/charges`

| field | type | notes |
|---|---|---|
| `amount` | integer (minor units) | the amount to charge |
| `currency` | string | ISO 4217, e.g. `GBP` |
| `customer` | string | your customer id |
| `idempotency_key` | string | see Idempotency below |

Returns `201` with a `charge` object: `{ "id", "amount", "currency", "status" }`.
`status` is `succeeded` for an approved charge.

## Idempotency

Network calls can fail after the server has already processed them. To make retries safe, send an
`idempotency_key` with each charge. PayGate uses the key to make sure a charge is **processed once**:
if you send a request with a key it has seen before, PayGate returns the result of the original
request instead of charging the card again. Keys are retained for 24 hours.

We recommend generating one idempotency key per logical operation and reusing it when you retry that
same operation, so a timeout or a dropped connection never results in a double charge.

## Errors

`4xx` for client errors (bad amount, unknown customer), `5xx` for transient server errors — these are
safe to retry with the same idempotency key. Rate limit: 100 req/s per account.

## Timeouts

If a request times out, retry it with the same idempotency key. The key guarantees you will not be
charged twice for the same operation.
