# Sector 5 + 6 + 7 Integration Notes

## Responsibility split
- Sector 5: PySide6 student UI and shuffle/reveal animation. The animation displays the result and does not perform the draw.
- Sector 6: Django source of truth for receipts, points, conversion settings, reward inventory and redemption records.
- Sector 7: uniform random reward selection over the six approved reward IDs.
- Sector 4 / Sector 3: physical dispense integration remains pending; the current Sector 4 adapter is still demo-only.

## Sector 7 source adaptation
The submitted Sector 7 code used weighted random selection (`Prize.weight`), its own Receipt/PointLedger database, and direct hardware dispensing. It also mapped slot 6 to Compass. Those behaviors were not imported because they conflict with the agreed Sector 6 ledger, equal 1/6 probability, six-item list including Glue, and separation of mechanical dispensing. The Sector 7 selection responsibility is implemented in `desktop_app/services/sector7_interface.py` using `secrets.choice` over the six fixed rewards.

## Admin settings and inventory
After migration, the Django admin has `EcoTradeSettings` (default 1 point/bottle and 5 points/reward) and `RewardInventory` for the six items. Inventory starts at zero intentionally. An administrator must enter actual stock quantities. To preserve equal probability, the system pauses draws unless all six approved items have stock. It does not silently remove an item from the draw pool. A successful redemption decrements the selected reward stock in the same database transaction as the points redemption.

## API additions
- `GET /api/config/`: returns authoritative points-per-bottle, points-per-reward, six reward stock values and draw readiness.
- `POST /api/rewards/redeem/`: now reads the points threshold from `EcoTradeSettings`; a client-supplied threshold is ignored. It only accepts the six approved reward names.

## Important limitations
- Physical dispensing is still simulated through Sector 4. The backend currently decrements stock when redemption commits, before physical dispense confirmation. This must be redesigned with a reserve/confirm/compensate protocol before connecting real motors.
- Sector 7's original Django wallet, weighted prize settings, own receipt QR flow and GPIO hardware functions are intentionally not merged.
- The desktop Sector 7 draw is made after reading stock/config from Sector 6. The current API does not create a server-side draw reservation. Before real hardware deployment, the draw result should be persisted and idempotently bound to the redemption request to prevent a changed result on retry.


## Sector 7 MP4 playback in Sector 5 (updated)

The Sector 5 reward screen now plays the matching Sector 7 MP4 after its shuffle sequence: Pencil, Black Ballpen (using `ballpen.mp4`), Eraser, Sharpener, and Correction Tape. The supplied Sector 7 archive does not contain a Glue animation, so Glue is revealed with a clear text fallback rather than showing an unrelated clip. The player uses Qt Multimedia; supported codecs depend on the Windows Qt multimedia backend. If playback fails, the selected reward remains visible and Continue stays available. The dispensing screen refreshes its reward label whenever opened, avoiding a stale startup value.
