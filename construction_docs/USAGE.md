# Construction Labor Documentation — Usage Guide

How to use `Construction_Labor_Documentation.xlsx`.

Open the workbook in Excel, Google Sheets (upload via Drive), Numbers, or
LibreOffice. Start on the **Summary** tab — you'll see zeros until you add
data.

## Fill in this order

### 1. Configuration first (source of truth)

- **Properties** — one row per property. Assign IDs like `PROP-001`.
- **Rooms** — one row per room, reference its `property_id`. `sqft_factor`
  auto-calculates.
- **TradeRates** — trades you use (Painting, Drywall, Electrical…). Fill
  `base_rate`; optionally `loaded_rate` or `override_rate`. `active_rate`
  resolves automatically (override > loaded > base).
- **MileageRates** — current IRS or chosen rate.
- **ActivityCodes** — work types per trade (e.g., `ACT-001` = "drywall
  patch", unit = `sqft`).
- **TradeFeatureProfiles** — pre-seeded photo prompts per trade.

### 2. Log daily work

- **Labor** — enter `date`, `start_time`, `end_time`; `duration_hours` and
  `labor_value` fill themselves. Reference `property_id`, `room_id`,
  `trade_id`, `activity_code`.
- **Materials** — `qty × unit_cost` auto-fills `total_cost`. Link to a
  `receipt_id` and optionally a `labor_id`.
- **Receipts** — one row per receipt; put the scanned file path in
  `file_path`.
- **Transportation** — `mileage_cost` = miles × rate; `total_cost` adds
  parking/other.
- **StoreVisits**, **MovingLabor**, **TruckRentals**, **Storage**,
  **Loads** — fill only when relevant.

### 3. Photo evidence

- **Photos** — one row per photo. If EXIF date exists, `effective_date`
  uses it; otherwise your `user_date`. Tag with `property_id`, `room_id`,
  `trade_id`, `activity_code`.
- **PhotoGroups** — bundle related photos (e.g., "Kitchen drywall
  sequence").
- **PhotoScopePages** — one row = one printable page combining a group +
  labor + receipts.

### 4. Chronology

- **Schedule** — paste labor events here for timeline views.
- **GanttView** — create a PivotTable from `Schedule`
  (property/room/trade rows, date columns, sum of `duration_hours`); add
  conditional-format data bars.
- **Calendar365** — set the year in `B3`; daily totals populate
  automatically from `Labor`.

### 5. Reporting

- **ValueEngine** — market-rate benchmarks per activity for cost
  justification.
- **Exhibits** — one row per court exhibit; list the IDs of
  labor/photos/receipts you're including.
- **Summary** — totals, target tracking (1,500 hrs / $54,600), per-property
  and per-trade breakdowns. Type property IDs in the breakdown column to
  see their subtotals.

## Rules to follow

- Never overwrite a formula cell (`duration_hours`, `active_rate`,
  `labor_value`, totals). Leave them alone and they stay correct.
- Always use the IDs from the config sheets — don't retype property or
  trade names.
- One event = one row. Don't combine multiple days or trades into a single
  row.
- Save incrementally. If you import via CSV, log the import in the
  `Imports` sheet so the paper trail stays intact.

## Key formulas (already wired in)

| Field | Formula |
|---|---|
| `Labor.duration_hours` | `(end_time - start_time) * 24` |
| `Labor.active_rate` | `IF(override<>"", override, IF(loaded<>"", loaded, base))` |
| `Labor.labor_value` | `duration_hours * active_rate` |
| `Materials.total_cost` | `qty * unit_cost` |
| `Transportation.mileage_cost` | `miles * mileage_rate` |
| `Transportation.total_cost` | `mileage_cost + parking_toll + other_cost` |
| `TruckRentals.total_cost` | `SUM(base, addl_miles, fuel, damage, equip, addl_day, tax)` |
| `Storage.total_cost` | `monthly_rate * months` |
| `Photos.effective_date` | `IF(exif_date<>"", exif_date, user_date)` |
| `Rooms.sqft_factor` | `IF(original_sqft=0, 1, adjusted_sqft / original_sqft)` |

## Regenerating the workbook

If the schema changes, regenerate:

```bash
pip install openpyxl
python3 construction_docs/generate_workbook.py
```

## CSV import

Each sheet has a matching header-only CSV in `csv_templates/`. Fill one of
these, then import via your spreadsheet app (Data → From Text/CSV) or via
the Python app layer described in the spec.
