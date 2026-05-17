"""Generate Construction_Labor_Documentation.xlsx (30-module edition).

Builds a litigation-support workbook spanning all 30 modules from the spec:

Configuration  Properties, Rooms, TradeRates, MileageRates, ActivityCodes,
               TradeFeatureProfiles
Transactions   Labor, Materials, Receipts, Transportation, StoreVisits,
               MovingLabor, TruckRentals, Storage, Loads
Evidence       Photos, PhotoGroups, PhotoScopePages, Imports, PdfDocuments,
               CsvImports, ImportMappingRules, DocumentLinks
Chronology     Schedule, GanttView, Calendar365
Reporting      ValueEngine, Exhibits, Summary, Instructions

Every summary total is a formula over its source sheet so numbers always
trace back to the underlying transaction rows.
"""

from __future__ import annotations

from datetime import date, timedelta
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
    for idx, h in enumerate(headers, start=1):
        ws.cell(row=1, column=idx, value=h)
    style_header(ws, 1, len(headers))

    last_col = get_column_letter(len(headers))
    ref = f"A1:{last_col}{rows + 1}"
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showRowStripes=True
    )
    ws.add_table(table)

    for idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(idx)].width = max(
            14, len(headers[idx - 1]) + 4
        )
    ws.freeze_panes = "A2"


def fill_formula(ws: Worksheet, col_letter: str, formula_template: str,
                 first_row: int, last_row: int) -> None:
    """Fill a formula down a column. `{r}` in the template becomes the row."""
    col_idx = ord(col_letter) - ord("A") + 1 if len(col_letter) == 1 else None
    if col_idx is None:
        from openpyxl.utils import column_index_from_string
        col_idx = column_index_from_string(col_letter)
    for r in range(first_row, last_row + 1):
        ws.cell(row=r, column=col_idx, value=formula_template.format(r=r))


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------


def build_instructions(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "Instructions"
    ws["A1"] = "Construction Labor Documentation — Data Dictionary"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:F1")

    lines: list[tuple[str, str]] = [
        ("Purpose",
         "Document labor, materials, receipts, transport, moving and photo "
         "evidence for court-ready exhibits."),
        ("Scope target", "~1,500 labor hours, ~$54,600 across properties."),
        ("", ""),
        ("Design rules", ""),
        ("  1", "Summary-first. Raw data separated."),
        ("  2", "Formulas, not hardcoded totals."),
        ("  3", "Stable IDs on every row."),
        ("  4", "Config sheets are the source of truth for rates and codes."),
        ("  5", "Print-friendly, audit-ready."),
        ("", ""),
        ("Module groups", ""),
        ("  Configuration",
         "Properties, Rooms, TradeRates, MileageRates, ActivityCodes, "
         "TradeFeatureProfiles"),
        ("  Transactions",
         "Labor, Materials, Receipts, Transportation, StoreVisits, "
         "MovingLabor, TruckRentals, Storage, Loads"),
        ("  Evidence",
         "Photos, PhotoGroups, PhotoScopePages, Imports, PdfDocuments, "
         "CsvImports, ImportMappingRules, DocumentLinks"),
        ("  Chronology", "Schedule, GanttView, Calendar365"),
        ("  Reporting", "ValueEngine, Exhibits, Summary"),
        ("", ""),
        ("Key formulas", ""),
        ("  Duration", "= (end_time - start_time) * 24"),
        ("  Active rate",
         "= IF(override<>\"\", override, IF(loaded<>\"\", loaded, base))"),
        ("  Labor value", "= duration_hours * active_rate"),
        ("  Material total", "= qty * unit_cost"),
        ("  Transport total",
         "= miles * mileage_rate + parking_toll + other_cost"),
        ("  Truck rental",
         "= base + addl_miles + fuel + damage + equipment + addl_day + tax"),
        ("  Storage total", "= monthly_rate * months"),
        ("  Effective EXIF date",
         "= IF(exif_date<>\"\", exif_date, user_date)"),
        ("  Sqft factor",
         "= IF(original_sqft=0, 1, adjusted_sqft / original_sqft)"),
        ("", ""),
        ("ID conventions", ""),
        ("  PROP-001", "Property"),
        ("  ROOM-001", "Room"),
        ("  TRD-001", "Trade"),
        ("  ACT-001", "Activity code"),
        ("  LAB-0001", "Labor entry"),
        ("  MAT-0001", "Material"),
        ("  RCP-0001", "Receipt"),
        ("  TRP-0001", "Trip"),
        ("  SV-0001", "Store visit"),
        ("  MOV-0001", "Moving labor"),
        ("  RNT-0001", "Truck rental"),
        ("  STG-0001", "Storage"),
        ("  LOAD-001", "Load/transfer"),
        ("  PHO-0001", "Photo"),
        ("  GRP-001", "Photo group"),
        ("  PSP-001", "Photo scope page"),
        ("  IMP-001", "Import batch"),
        ("  PDF-001", "PDF document"),
        ("  CSV-001", "CSV import"),
        ("  MAP-001", "Import mapping rule"),
        ("  LNK-001", "Document link"),
        ("  SCH-0001", "Schedule entry"),
        ("  EXH-001", "Exhibit"),
    ]

    row = 3
    for label, text in lines:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2, value=text)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
        row += 1

    ws.column_dimensions["A"].width = 20
    for col in "BCDEF":
        ws.column_dimensions[col].width = 22


# ---- Configuration -----------------------------------------------------

def build_properties(wb: Workbook) -> None:
    ws = wb.create_sheet("Properties")
    add_table(
        ws, "tblProperties",
        ["property_id", "name", "address", "city", "state", "zip",
         "total_sqft", "owner", "notes"],
    )


def build_rooms(wb: Workbook) -> None:
    ws = wb.create_sheet("Rooms")
    headers = ["room_id", "property_id", "name", "floor",
               "original_sqft", "adjusted_sqft", "sqft_factor", "notes"]
    add_table(ws, "tblRooms", headers, rows=300)
    fill_formula(ws, "G",
                 '=IF(OR(E{r}="",E{r}=0),"",IFERROR(F{r}/E{r},1))',
                 2, 301)


def build_trade_rates(wb: Workbook) -> None:
    ws = wb.create_sheet("TradeRates")
    headers = ["trade_id", "name", "base_rate", "loaded_rate",
               "override_rate", "active_rate", "notes"]
    add_table(ws, "tblTradeRates", headers, rows=100)
    fill_formula(
        ws, "F",
        '=IF(E{r}<>"",E{r},IF(D{r}<>"",D{r},C{r}))',
        2, 101,
    )


def build_mileage_rates(wb: Workbook) -> None:
    ws = wb.create_sheet("MileageRates")
    add_table(
        ws, "tblMileageRates",
        ["rate_id", "effective_date", "rate_per_mile", "source", "notes"],
        rows=50,
    )


def build_activity_codes(wb: Workbook) -> None:
    ws = wb.create_sheet("ActivityCodes")
    add_table(
        ws, "tblActivityCodes",
        ["activity_code", "trade_id", "description", "unit",
         "default_rate_per_unit", "notes"],
        rows=200,
    )


def build_trade_feature_profiles(wb: Workbook) -> None:
    ws = wb.create_sheet("TradeFeatureProfiles")
    add_table(
        ws, "tblTradeFeatureProfiles",
        ["trade_id", "suggested_photo_types", "key_metadata",
         "template_notes"],
        rows=50,
    )
    seeds = [
        ("TRD-001", "Painting: before, prep, primer, coats, trim, after",
         "Product used, sqft, finish condition", ""),
        ("TRD-002", "Drywall: damage, patch, tape, mud, sand, finish",
         "Patch location, finish level", ""),
        ("TRD-003", "Electrical: rough-in, outlet, switch, panel, fixture, final",
         "Panel location, circuit count", ""),
        ("TRD-004", "Plumbing/HVAC: rough-in, repair, fixture, thermostat, final",
         "Component type, location", ""),
        ("TRD-005", "Concrete: crack, form, patch, pour, finish, cure",
         "Damage severity, repair method", ""),
        ("TRD-006", "Moving: loading, unloading, truck, storage, transfer",
         "Load type, origin, destination", ""),
    ]
    for i, row in enumerate(seeds, start=2):
        for j, val in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=val)


# ---- Transactions ------------------------------------------------------

def build_labor(wb: Workbook) -> None:
    ws = wb.create_sheet("Labor")
    headers = [
        "labor_id", "date", "start_time", "end_time", "duration_hours",
        "property_id", "room_id", "trade_id", "activity_code", "worker",
        "base_rate", "loaded_rate", "override_rate", "active_rate",
        "labor_value", "description", "photo_ids", "receipt_ids",
        "exhibit_id", "notes",
    ]
    add_table(ws, "tblLabor", headers, rows=1000)
    last = 1001
    # duration_hours = (end - start) * 24
    fill_formula(
        ws, "E",
        '=IF(OR(C{r}="",D{r}=""),"",(D{r}-C{r})*24)',
        2, last,
    )
    # active_rate = IF(override, override, IF(loaded, loaded, base))
    fill_formula(
        ws, "N",
        '=IF(M{r}<>"",M{r},IF(L{r}<>"",L{r},K{r}))',
        2, last,
    )
    # labor_value = duration_hours * active_rate
    fill_formula(
        ws, "O",
        '=IFERROR(E{r}*N{r},"")',
        2, last,
    )


def build_materials(wb: Workbook) -> None:
    ws = wb.create_sheet("Materials")
    headers = [
        "material_id", "date", "property_id", "room_id", "trade_id",
        "activity_code", "item", "qty", "unit", "unit_cost", "total_cost",
        "vendor", "receipt_id", "labor_id", "notes",
    ]
    add_table(ws, "tblMaterials", headers, rows=1000)
    fill_formula(ws, "K", '=IFERROR(H{r}*J{r},"")', 2, 1001)


def build_receipts(wb: Workbook) -> None:
    ws = wb.create_sheet("Receipts")
    add_table(
        ws, "tblReceipts",
        [
            "receipt_id", "date", "vendor", "amount", "category",
            "property_id", "payment_method", "file_path", "ocr_status",
            "linked_material_ids", "linked_labor_ids", "linked_trip_ids",
            "notes",
        ],
        rows=1000,
    )


def build_transportation(wb: Workbook) -> None:
    ws = wb.create_sheet("Transportation")
    headers = [
        "trip_id", "date", "type", "property_id", "from_loc", "to_loc",
        "miles", "mileage_rate", "mileage_cost", "parking_toll",
        "other_cost", "total_cost", "hours", "vendor", "receipt_id",
        "notes",
    ]
    add_table(ws, "tblTransportation", headers, rows=500)
    fill_formula(ws, "I", '=IFERROR(G{r}*H{r},"")', 2, 501)
    fill_formula(
        ws, "L",
        '=IFERROR(IF(I{r}="",0,I{r})+IF(J{r}="",0,J{r})+IF(K{r}="",0,K{r}),"")',
        2, 501,
    )


def build_store_visits(wb: Workbook) -> None:
    ws = wb.create_sheet("StoreVisits")
    add_table(
        ws, "tblStoreVisits",
        ["visit_id", "date", "vendor", "property_id", "purpose",
         "spend", "receipt_id", "notes"],
        rows=500,
    )


def build_moving_labor(wb: Workbook) -> None:
    ws = wb.create_sheet("MovingLabor")
    headers = [
        "move_labor_id", "date", "property_id", "from_loc", "to_loc",
        "worker", "hours", "rate", "cost", "load_id", "description", "notes",
    ]
    add_table(ws, "tblMovingLabor", headers, rows=500)
    fill_formula(ws, "I", '=IFERROR(G{r}*H{r},"")', 2, 501)


def build_truck_rentals(wb: Workbook) -> None:
    ws = wb.create_sheet("TruckRentals")
    headers = [
        "rental_id", "start_date", "end_date", "vendor", "base_charge",
        "addl_mileage", "fuel", "damage_waiver", "equipment", "addl_day",
        "tax", "total_cost", "receipt_id", "notes",
    ]
    add_table(ws, "tblTruckRentals", headers, rows=200)
    fill_formula(
        ws, "L",
        '=IFERROR(SUM(E{r}:K{r}),"")',
        2, 201,
    )


def build_storage(wb: Workbook) -> None:
    ws = wb.create_sheet("Storage")
    headers = [
        "storage_id", "start_date", "end_date", "facility", "unit_size",
        "monthly_rate", "months", "total_cost", "receipt_id", "notes",
    ]
    add_table(ws, "tblStorage", headers, rows=100)
    fill_formula(ws, "H", '=IFERROR(F{r}*G{r},"")', 2, 101)


def build_loads(wb: Workbook) -> None:
    ws = wb.create_sheet("Loads")
    add_table(
        ws, "tblLoads",
        ["load_id", "date", "from_loc", "to_loc", "load_type",
         "rental_id", "move_labor_id", "notes"],
        rows=300,
    )


# ---- Evidence ----------------------------------------------------------

def build_photos(wb: Workbook) -> None:
    ws = wb.create_sheet("Photos")
    headers = [
        "photo_id", "file_path", "exif_date", "exif_time", "user_date",
        "user_time", "effective_date", "effective_time", "exif_lat",
        "exif_lon", "property_id", "room_id", "trade_id", "activity_code",
        "caption", "tags", "labor_id", "receipt_id", "group_id",
        "exhibit_id", "notes",
    ]
    add_table(ws, "tblPhotos", headers, rows=2000)
    fill_formula(ws, "G", '=IF(C{r}<>"",C{r},E{r})', 2, 2001)
    fill_formula(ws, "H", '=IF(D{r}<>"",D{r},F{r})', 2, 2001)


def build_photo_groups(wb: Workbook) -> None:
    ws = wb.create_sheet("PhotoGroups")
    add_table(
        ws, "tblPhotoGroups",
        ["group_id", "title", "property_id", "room_id", "trade_id",
         "activity_code", "date_range_start", "date_range_end",
         "description", "notes"],
        rows=200,
    )


def build_photo_scope_pages(wb: Workbook) -> None:
    ws = wb.create_sheet("PhotoScopePages")
    add_table(
        ws, "tblPhotoScopePages",
        ["page_id", "group_id", "labor_id", "receipt_ids", "material_ids",
         "hours", "labor_value", "material_value", "narrative",
         "output_path", "notes"],
        rows=200,
    )


def build_imports(wb: Workbook) -> None:
    ws = wb.create_sheet("Imports")
    add_table(
        ws, "tblImports",
        ["import_id", "date", "source_type", "file", "rows_imported",
         "target_sheet", "operator", "status", "notes"],
        rows=300,
    )


def build_pdf_documents(wb: Workbook) -> None:
    ws = wb.create_sheet("PdfDocuments")
    add_table(
        ws, "tblPdfDocuments",
        ["pdf_id", "import_id", "file_path", "doc_type", "ocr_date",
         "ocr_confidence", "extracted_date", "extracted_vendor",
         "extracted_amount", "extracted_description", "confirmed",
         "link_target_type", "link_target_id", "notes"],
        rows=500,
    )


def build_csv_imports(wb: Workbook) -> None:
    ws = wb.create_sheet("CsvImports")
    add_table(
        ws, "tblCsvImports",
        ["csv_id", "import_id", "file_path", "target_sheet", "mapping_id",
         "rows_in", "rows_imported", "errors", "notes"],
        rows=200,
    )


def build_import_mapping_rules(wb: Workbook) -> None:
    ws = wb.create_sheet("ImportMappingRules")
    add_table(
        ws, "tblImportMappingRules",
        ["mapping_id", "name", "source_pattern", "target_sheet",
         "source_field", "target_field", "transform", "notes"],
        rows=200,
    )


def build_document_links(wb: Workbook) -> None:
    ws = wb.create_sheet("DocumentLinks")
    add_table(
        ws, "tblDocumentLinks",
        ["link_id", "from_type", "from_id", "to_type", "to_id",
         "relationship", "notes"],
        rows=500,
    )


# ---- Chronology --------------------------------------------------------

def build_schedule(wb: Workbook) -> None:
    ws = wb.create_sheet("Schedule")
    add_table(
        ws, "tblSchedule",
        ["schedule_id", "date", "property_id", "room_id", "trade_id",
         "activity_code", "labor_id", "duration_hours", "notes"],
        rows=1000,
    )


def build_gantt_view(wb: Workbook) -> None:
    ws = wb.create_sheet("GanttView")
    ws["A1"] = "Gantt View"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:E1")

    ws["A3"] = (
        "Create a PivotTable from the Schedule sheet using the fields below, "
        "then apply conditional-formatting data bars on the duration_hours "
        "column grouped by date."
    )
    ws.merge_cells("A3:H3")

    headers = ["property_id", "room_id", "trade_id", "activity_code",
               "start_date", "end_date", "total_hours", "bar"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=5, column=i, value=h)
    style_header(ws, 5, len(headers))
    ws.column_dimensions["H"].width = 40
    ws.freeze_panes = "A6"


def build_calendar_365(wb: Workbook) -> None:
    ws = wb.create_sheet("Calendar365")
    ws["A1"] = "365-Day Calendar"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:E1")

    ws["A3"] = "Reference year"
    ws["B3"] = date.today().year
    ws["B3"].font = Font(bold=True)

    headers = ["date", "day_of_week", "total_hours", "total_labor_value",
               "property_filter", "trade_filter"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=5, column=i, value=h)
    style_header(ws, 5, len(headers))

    start_row = 6
    for i in range(365):
        r = start_row + i
        ws.cell(row=r, column=1,
                value=f'=DATE($B$3,1,1)+{i}')
        ws.cell(row=r, column=1).number_format = "yyyy-mm-dd"
        ws.cell(row=r, column=2,
                value=f'=TEXT(A{r},"ddd")')
        ws.cell(row=r, column=3,
                value=f'=SUMIF(Labor!B:B,A{r},Labor!E:E)').number_format = "0.00"
        ws.cell(row=r, column=4,
                value=f'=SUMIF(Labor!B:B,A{r},Labor!O:O)').number_format = "$#,##0.00"

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 8
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 18
    ws.column_dimensions["F"].width = 18
    ws.freeze_panes = "A6"


# ---- Reporting ---------------------------------------------------------

def build_value_engine(wb: Workbook) -> None:
    ws = wb.create_sheet("ValueEngine")
    add_table(
        ws, "tblValueEngine",
        ["activity_code", "trade_id", "unit", "benchmark_labor_rate",
         "benchmark_material_rate", "low", "mid", "high", "basis",
         "source", "date_checked", "notes"],
        rows=300,
    )


def build_exhibits(wb: Workbook) -> None:
    ws = wb.create_sheet("Exhibits")
    add_table(
        ws, "tblExhibits",
        ["exhibit_id", "title", "property_id", "room_id", "trade_id",
         "activity_code", "date_range_start", "date_range_end",
         "labor_ids", "photo_ids", "receipt_ids", "trip_ids",
         "move_ids", "rental_ids", "storage_ids", "total_hours",
         "labor_value", "materials_value", "transport_value",
         "moving_value", "narrative", "evidentiary_purpose",
         "output_path", "notes"],
        rows=100,
    )


def build_summary(wb: Workbook) -> None:
    ws = wb.create_sheet("Summary", 0)
    ws["A1"] = "Summary"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:D1")

    ws["A3"] = "Totals vs targets"
    ws["A3"].font = SECTION_FONT
    ws["A3"].fill = SECTION_FILL
    ws.merge_cells("A3:D3")

    # Target cells the user can edit
    ws["C4"] = "Target hours"
    ws["D4"] = 1500
    ws["C5"] = "Target labor value"
    ws["D5"] = 54600
    ws["D5"].number_format = "$#,##0.00"

    totals = [
        ("Total labor hours", "=SUM(Labor!E:E)", "0.0"),
        ("Total labor value", "=SUM(Labor!O:O)", "$#,##0.00"),
        ("Total materials", "=SUM(Materials!K:K)", "$#,##0.00"),
        ("Total receipts", "=SUM(Receipts!D:D)", "$#,##0.00"),
        ("Total transportation", "=SUM(Transportation!L:L)", "$#,##0.00"),
        ("Total moving labor", "=SUM(MovingLabor!I:I)", "$#,##0.00"),
        ("Total truck rentals", "=SUM(TruckRentals!L:L)", "$#,##0.00"),
        ("Total storage", "=SUM(Storage!H:H)", "$#,##0.00"),
        ("Grand total (labor+materials+transport+moving+truck+storage)",
         "=SUM(Labor!O:O)+SUM(Materials!K:K)+SUM(Transportation!L:L)"
         "+SUM(MovingLabor!I:I)+SUM(TruckRentals!L:L)+SUM(Storage!H:H)",
         "$#,##0.00"),
    ]

    start = 7
    for idx, (label, formula, fmt) in enumerate(totals, start=start):
        ws.cell(row=idx, column=1, value=label).font = Font(bold=True)
        cell = ws.cell(row=idx, column=2, value=formula)
        cell.number_format = fmt

    ev_start = start + len(totals) + 2
    ws.cell(row=ev_start, column=1, value="Evidence status").font = SECTION_FONT
    ws.cell(row=ev_start, column=1).fill = SECTION_FILL
    ws.merge_cells(start_row=ev_start, start_column=1, end_row=ev_start, end_column=4)

    evidence = [
        ("Photos logged", "=COUNTA(Photos!A:A)-1", "0"),
        ("Receipts documented", "=COUNTA(Receipts!A:A)-1", "0"),
        ("Exhibits prepared", "=COUNTA(Exhibits!A:A)-1", "0"),
        ("Scope pages", "=COUNTA(PhotoScopePages!A:A)-1", "0"),
        ("Photo groups", "=COUNTA(PhotoGroups!A:A)-1", "0"),
        ("Imports logged", "=COUNTA(Imports!A:A)-1", "0"),
    ]
    for i, (label, formula, fmt) in enumerate(evidence, start=ev_start + 1):
        ws.cell(row=i, column=1, value=label).font = Font(bold=True)
        c = ws.cell(row=i, column=2, value=formula)
        c.number_format = fmt

    bp_start = ev_start + len(evidence) + 3
    ws.cell(row=bp_start, column=1, value="Breakdown by property").font = SECTION_FONT
    ws.cell(row=bp_start, column=1).fill = SECTION_FILL
    ws.merge_cells(start_row=bp_start, start_column=1, end_row=bp_start, end_column=4)

    headers = ["property_id", "labor_hours", "labor_value",
               "materials + transport"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=bp_start + 1, column=i, value=h)
    style_header(ws, bp_start + 1, len(headers))
    for r in range(bp_start + 2, bp_start + 12):
        ws.cell(row=r, column=1, value="")
        ws.cell(
            row=r, column=2,
            value=f'=IF(A{r}="","",SUMIF(Labor!F:F,A{r},Labor!E:E))',
        ).number_format = "0.0"
        ws.cell(
            row=r, column=3,
            value=f'=IF(A{r}="","",SUMIF(Labor!F:F,A{r},Labor!O:O))',
        ).number_format = "$#,##0.00"
        ws.cell(
            row=r, column=4,
            value=(
                f'=IF(A{r}="","",'
                f'SUMIF(Materials!C:C,A{r},Materials!K:K)'
                f'+SUMIF(Transportation!D:D,A{r},Transportation!L:L))'
            ),
        ).number_format = "$#,##0.00"

    bt_start = bp_start + 14
    ws.cell(row=bt_start, column=1, value="Breakdown by trade").font = SECTION_FONT
    ws.cell(row=bt_start, column=1).fill = SECTION_FILL
    ws.merge_cells(start_row=bt_start, start_column=1, end_row=bt_start, end_column=4)
    trade_headers = ["trade_id", "labor_hours", "labor_value", "materials"]
    for i, h in enumerate(trade_headers, start=1):
        ws.cell(row=bt_start + 1, column=i, value=h)
    style_header(ws, bt_start + 1, len(trade_headers))
    for r in range(bt_start + 2, bt_start + 12):
        ws.cell(row=r, column=1, value="")
        ws.cell(
            row=r, column=2,
            value=f'=IF(A{r}="","",SUMIF(Labor!H:H,A{r},Labor!E:E))',
        ).number_format = "0.0"
        ws.cell(
            row=r, column=3,
            value=f'=IF(A{r}="","",SUMIF(Labor!H:H,A{r},Labor!O:O))',
        ).number_format = "$#,##0.00"
        ws.cell(
            row=r, column=4,
            value=f'=IF(A{r}="","",SUMIF(Materials!E:E,A{r},Materials!K:K))',
        ).number_format = "$#,##0.00"

    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 22


# ---------------------------------------------------------------------------

def main() -> None:
    wb = Workbook()
    build_instructions(wb)

    build_properties(wb)
    build_rooms(wb)
    build_trade_rates(wb)
    build_mileage_rates(wb)
    build_activity_codes(wb)
    build_trade_feature_profiles(wb)

    build_labor(wb)
    build_materials(wb)
    build_receipts(wb)
    build_transportation(wb)
    build_store_visits(wb)
    build_moving_labor(wb)
    build_truck_rentals(wb)
    build_storage(wb)
    build_loads(wb)

    build_photos(wb)
    build_photo_groups(wb)
    build_photo_scope_pages(wb)
    build_imports(wb)
    build_pdf_documents(wb)
    build_csv_imports(wb)
    build_import_mapping_rules(wb)
    build_document_links(wb)

    build_schedule(wb)
    build_gantt_view(wb)
    build_calendar_365(wb)

    build_value_engine(wb)
    build_exhibits(wb)
    build_summary(wb)

    wb.save(OUTPUT)
    print(f"wrote {OUTPUT} with {len(wb.sheetnames)} sheets")


if __name__ == "__main__":
    main()
