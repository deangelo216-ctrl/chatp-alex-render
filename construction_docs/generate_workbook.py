"""Generate Construction_Labor_Documentation.xlsx.

Builds a court-ready workbook: reference tables (Properties, Rooms, Trades),
logs (Labor, Materials, Receipts, Transportation, Photos), a Timeline view,
a Value Engine benchmarking sheet, an Exhibits builder, an Imports log, a
formula-driven Summary dashboard, and a README.

All totals are formulas over Excel tables, so summaries stay traceable to
source rows as data is added.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.worksheet import Worksheet

OUTPUT = Path(__file__).parent / "Construction_Labor_Documentation.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F3A5F")
HEADER_FONT = Font(bold=True, color="FFFFFF")
SECTION_FILL = PatternFill("solid", fgColor="E8EEF7")
SECTION_FONT = Font(bold=True, size=12)
TITLE_FONT = Font(bold=True, size=16)


def style_header(ws: Worksheet, row: int, cols: int) -> None:
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")


def add_table(ws: Worksheet, name: str, headers: list[str], rows: int = 200) -> None:
    """Write headers and register an Excel Table covering headers + empty rows."""
    for idx, h in enumerate(headers, start=1):
        ws.cell(row=1, column=idx, value=h)
    style_header(ws, 1, len(headers))

    last_col = get_column_letter(len(headers))
    ref = f"A1:{last_col}{rows + 1}"
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showRowStripes=True,
    )
    ws.add_table(table)

    for idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(idx)].width = max(14, len(headers[idx - 1]) + 4)
    ws.freeze_panes = "A2"


def build_readme(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "README"
    ws["A1"] = "Construction Labor Documentation"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:F1")

    lines: list[tuple[str, str]] = [
        ("Purpose", "Document labor, materials, receipts, transport, and photo evidence "
                    "for court-ready exhibits."),
        ("Scope target", "~1,500 labor hours, ~$54,600 across properties."),
        ("", ""),
        ("Design rules", ""),
        ("  1", "Summary first, raw data separated."),
        ("  2", "Formula-driven totals. Never hardcode sums."),
        ("  3", "Stable IDs on every row so summaries trace back to source."),
        ("  4", "Reference tables (Properties, Rooms, Trades) are the source of truth."),
        ("  5", "Print-friendly and audit-ready: one row = one event."),
        ("", ""),
        ("Workflow", ""),
        ("  Step 1", "Fill Properties, Rooms, Trades reference sheets first."),
        ("  Step 2", "Log work daily into Labor, Materials, Receipts, Transportation."),
        ("  Step 3", "Register each photo in Photos with property/room/trade tags."),
        ("  Step 4", "Timeline is a feed view — paste rows from other logs for Gantt/calendar."),
        ("  Step 5", "Value Engine stores market-rate benchmarks per trade/task."),
        ("  Step 6", "Exhibits groups IDs from any log into a court-ready bundle."),
        ("  Step 7", "Summary pulls totals automatically."),
        ("", ""),
        ("Sheets", ""),
        ("  Summary", "Dashboard: totals and breakdowns."),
        ("  Properties", "Reference: property_id -> address."),
        ("  Rooms", "Reference: room_id -> property_id, name."),
        ("  Trades", "Reference: trade_id -> name, default rate."),
        ("  Labor", "One row per labor event (hours, rate, cost)."),
        ("  Materials", "One row per material purchase (qty, unit cost)."),
        ("  Receipts", "One row per receipt (vendor, amount, file path)."),
        ("  Transportation", "Moves, truck rentals, storage, mileage."),
        ("  Photos", "Photo evidence with EXIF and trade tags."),
        ("  Timeline", "Chronological feed for Gantt/calendar views."),
        ("  ValueEngine", "Market-rate benchmarks for cost justification."),
        ("  Exhibits", "Grouped IDs for court exhibits."),
        ("  Imports", "Log of bulk imports (CSV, OCR, EXIF runs)."),
        ("", ""),
        ("ID conventions", ""),
        ("  Properties", "PROP-001, PROP-002, ..."),
        ("  Rooms", "ROOM-001 (scoped to property)."),
        ("  Trades", "TRD-001."),
        ("  Labor", "LAB-0001."),
        ("  Materials", "MAT-0001."),
        ("  Receipts", "RCP-0001."),
        ("  Transportation", "TRP-0001."),
        ("  Photos", "PHO-0001."),
        ("  Exhibits", "EXH-001."),
    ]

    row = 3
    for label, text in lines:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2, value=text)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
        row += 1

    ws.column_dimensions["A"].width = 16
    for col in "BCDEF":
        ws.column_dimensions[col].width = 22


def build_properties(wb: Workbook) -> None:
    ws = wb.create_sheet("Properties")
    add_table(
        ws,
        "tblProperties",
        ["property_id", "name", "address", "city", "state", "zip", "owner", "notes"],
    )


def build_rooms(wb: Workbook) -> None:
    ws = wb.create_sheet("Rooms")
    add_table(
        ws,
        "tblRooms",
        ["room_id", "property_id", "name", "floor", "sqft", "notes"],
    )


def build_trades(wb: Workbook) -> None:
    ws = wb.create_sheet("Trades")
    add_table(
        ws,
        "tblTrades",
        ["trade_id", "name", "default_rate_per_hour", "notes"],
    )


def build_labor(wb: Workbook) -> None:
    ws = wb.create_sheet("Labor")
    headers = [
        "labor_id", "date", "property_id", "room_id", "trade_id", "worker",
        "hours", "rate_per_hour", "cost", "description", "photo_ids", "notes",
    ]
    add_table(ws, "tblLabor", headers, rows=500)
    for r in range(2, 502):
        ws.cell(row=r, column=9, value=f"=IFERROR(G{r}*H{r},\"\")")


def build_materials(wb: Workbook) -> None:
    ws = wb.create_sheet("Materials")
    headers = [
        "material_id", "date", "property_id", "room_id", "trade_id", "item",
        "qty", "unit", "unit_cost", "total_cost", "vendor", "receipt_id", "notes",
    ]
    add_table(ws, "tblMaterials", headers, rows=500)
    for r in range(2, 502):
        ws.cell(row=r, column=10, value=f"=IFERROR(G{r}*I{r},\"\")")


def build_receipts(wb: Workbook) -> None:
    ws = wb.create_sheet("Receipts")
    add_table(
        ws,
        "tblReceipts",
        [
            "receipt_id", "date", "vendor", "amount", "category", "property_id",
            "payment_method", "file_path", "ocr_status", "notes",
        ],
        rows=500,
    )


def build_transportation(wb: Workbook) -> None:
    ws = wb.create_sheet("Transportation")
    add_table(
        ws,
        "tblTransportation",
        [
            "trip_id", "date", "type", "property_id", "from_loc", "to_loc",
            "miles", "hours", "cost", "vendor", "receipt_id", "notes",
        ],
        rows=300,
    )


def build_photos(wb: Workbook) -> None:
    ws = wb.create_sheet("Photos")
    add_table(
        ws,
        "tblPhotos",
        [
            "photo_id", "date_taken", "property_id", "room_id", "trade_id",
            "file_path", "caption", "exif_lat", "exif_lon", "tags", "notes",
        ],
        rows=1000,
    )


def build_timeline(wb: Workbook) -> None:
    ws = wb.create_sheet("Timeline")
    add_table(
        ws,
        "tblTimeline",
        [
            "date", "property_id", "activity_type", "ref_id", "description",
            "hours", "cost",
        ],
        rows=1000,
    )


def build_value_engine(wb: Workbook) -> None:
    ws = wb.create_sheet("ValueEngine")
    add_table(
        ws,
        "tblValueEngine",
        [
            "trade_id", "task", "market_rate_low", "market_rate_high", "unit",
            "source", "date_checked", "notes",
        ],
        rows=200,
    )


def build_exhibits(wb: Workbook) -> None:
    ws = wb.create_sheet("Exhibits")
    add_table(
        ws,
        "tblExhibits",
        [
            "exhibit_id", "title", "description", "ref_ids", "date_generated",
            "output_path", "notes",
        ],
        rows=100,
    )


def build_imports(wb: Workbook) -> None:
    ws = wb.create_sheet("Imports")
    add_table(
        ws,
        "tblImports",
        [
            "import_id", "date", "source", "file", "rows_imported",
            "target_sheet", "operator", "notes",
        ],
        rows=200,
    )


def build_summary(wb: Workbook) -> None:
    ws = wb.create_sheet("Summary", 0)
    ws["A1"] = "Summary"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:D1")

    totals = [
        ("Total labor hours", "=SUM(Labor!G:G)", "0.0"),
        ("Total labor cost", "=SUM(Labor!I:I)", "$#,##0.00"),
        ("Total materials cost", "=SUM(Materials!J:J)", "$#,##0.00"),
        ("Total receipts", "=SUM(Receipts!D:D)", "$#,##0.00"),
        ("Total transportation", "=SUM(Transportation!I:I)", "$#,##0.00"),
        ("Grand total (labor + materials + transport)",
         "=SUM(Labor!I:I)+SUM(Materials!J:J)+SUM(Transportation!I:I)",
         "$#,##0.00"),
        ("Photo count", "=COUNTA(Photos!A:A)-1", "0"),
        ("Exhibit count", "=COUNTA(Exhibits!A:A)-1", "0"),
    ]

    ws["A3"] = "Totals"
    ws["A3"].font = SECTION_FONT
    ws["A3"].fill = SECTION_FILL
    ws.merge_cells("A3:D3")

    for idx, (label, formula, fmt) in enumerate(totals, start=4):
        ws.cell(row=idx, column=1, value=label).font = Font(bold=True)
        cell = ws.cell(row=idx, column=2, value=formula)
        cell.number_format = fmt

    start = 4 + len(totals) + 2
    ws.cell(row=start, column=1, value="Breakdown by property").font = SECTION_FONT
    ws.cell(row=start, column=1).fill = SECTION_FILL
    ws.merge_cells(start_row=start, start_column=1, end_row=start, end_column=4)

    headers = ["property_id", "labor_cost", "materials_cost", "transport_cost"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=start + 1, column=i, value=h)
    style_header(ws, start + 1, len(headers))

    for r in range(start + 2, start + 12):
        pid = ws.cell(row=r, column=1)
        pid.value = ""
        ws.cell(row=r, column=2,
                value=f'=IF(A{r}="","",SUMIF(Labor!C:C,A{r},Labor!I:I))').number_format = "$#,##0.00"
        ws.cell(row=r, column=3,
                value=f'=IF(A{r}="","",SUMIF(Materials!C:C,A{r},Materials!J:J))').number_format = "$#,##0.00"
        ws.cell(row=r, column=4,
                value=f'=IF(A{r}="","",SUMIF(Transportation!D:D,A{r},Transportation!I:I))').number_format = "$#,##0.00"

    trade_start = start + 14
    ws.cell(row=trade_start, column=1, value="Breakdown by trade").font = SECTION_FONT
    ws.cell(row=trade_start, column=1).fill = SECTION_FILL
    ws.merge_cells(start_row=trade_start, start_column=1, end_row=trade_start, end_column=4)

    trade_headers = ["trade_id", "labor_hours", "labor_cost", "materials_cost"]
    for i, h in enumerate(trade_headers, start=1):
        ws.cell(row=trade_start + 1, column=i, value=h)
    style_header(ws, trade_start + 1, len(trade_headers))

    for r in range(trade_start + 2, trade_start + 12):
        ws.cell(row=r, column=1, value="")
        ws.cell(row=r, column=2,
                value=f'=IF(A{r}="","",SUMIF(Labor!E:E,A{r},Labor!G:G))').number_format = "0.0"
        ws.cell(row=r, column=3,
                value=f'=IF(A{r}="","",SUMIF(Labor!E:E,A{r},Labor!I:I))').number_format = "$#,##0.00"
        ws.cell(row=r, column=4,
                value=f'=IF(A{r}="","",SUMIF(Materials!E:E,A{r},Materials!J:J))').number_format = "$#,##0.00"

    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18


def main() -> None:
    wb = Workbook()
    build_readme(wb)
    build_properties(wb)
    build_rooms(wb)
    build_trades(wb)
    build_labor(wb)
    build_materials(wb)
    build_receipts(wb)
    build_transportation(wb)
    build_photos(wb)
    build_timeline(wb)
    build_value_engine(wb)
    build_exhibits(wb)
    build_imports(wb)
    build_summary(wb)

    wb.save(OUTPUT)
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
