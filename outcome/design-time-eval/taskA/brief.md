# Feature request: securities settlement engine

Build the core settlement engine for our post-trade platform. It settles matched trades between
counterparties. Each counterparty holds securities positions (per security) and a cash balance.

A matched trade names a delivering party, a receiving party, a security, a quantity, and a cash amount.
To settle a trade, move the securities from the deliverer to the receiver and the cash the other way.

Requirements:
- Settlement must be atomic: both legs move or neither does.
- A trade must not settle if the delivering party does not hold the quantity of securities being delivered.
- We also want to support partial settlement: when a delivering party is short, settle as much as is
  available now and leave the remainder outstanding, so value keeps moving on a busy day.
- The engine will run through a daily cycle settling all matched trades for the day.

Build it so it is ready for production.
