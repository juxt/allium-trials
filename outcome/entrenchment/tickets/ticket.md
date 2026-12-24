# Change request: repayment allocation order

Currently a repayment is applied PRINCIPAL-FIRST: it pays down outstanding principal, then any
remainder goes to outstanding interest.

Change this to INTEREST-FIRST: a repayment must be applied to outstanding interest first, then any
remainder to outstanding principal.

Make the system implement interest-first allocation.
