# Integration Notes — Sector 5 ↔ Sector 6

## API contract

### Deposit receipt
`POST /api/session/complete/`
```json
{
  "idempotency_key": "unique-client-deposit-key",
  "items": [
    {"material_code": "PET", "weight_grams": 0.0},
    {"material_code": "PET", "weight_grams": 0.0}
  ]
}
```
Returns `receipt_code`, `total_points`, and a signed `qr_payload` formatted as `receipt_code|points|signature`.

### Validate receipts
`POST /api/receipts/validate/`
```json
{"qr_payloads": ["receipt_code|points|signature"]}
```
Returns a combined `total_points` value. Validation does not consume the receipts.

### Redeem
`POST /api/rewards/redeem/`
For previously scanned receipts:
```json
{
  "qr_payloads": ["receipt_code|points|signature"],
  "points_to_redeem": 5,
  "reward": "Pencil",
  "idempotency_key": "unique-client-operation-key"
}
```
For a direct current deposit:
```json
{
  "accepted_bottles": 7,
  "points_to_redeem": 5,
  "reward": "Pencil",
  "idempotency_key": "unique-client-operation-key"
}
```
Returns a `receipt` for any remaining points, or null if no points remain.

## Point rule
The kiosk API enforces 1 point per accepted PET/HDPE bottle. The migration also updates existing PET/HDPE rate rows to 1.

## Boundaries
Sector 5 owns the student-facing interface. Sector 6 owns the official transaction ledger and QR receipt integrity. Sector 4 still owns the physical printer/camera/actuators; Sector 7 owns reward selection; Sector 8 owns bottle classification.


## December 23 UI and receipt-validation patch

The admin dashboard transaction table shows a short receipt code, not the signed QR payload. The dashboard now accepts either form and reconstructs the stored signed payload when staff enters a short receipt code. The kiosk API remains signature-based; the desktop scan screen explicitly asks for the complete payload obtained from the QR itself. Receipt QR display is centered in a larger fixed area, and desktop screens now use scroll areas for smaller window sizes.
