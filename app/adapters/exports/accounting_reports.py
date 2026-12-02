"""Serialización de reportes contables a CSV y XLSX."""
import csv
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO


_REPORT_TITLES = {
    "journal": ("Libro Diario", "libro-diario"),
    "ledger": ("Libro Mayor", "libro-mayor"),
    "trial_balance": ("Balance de comprobación", "balance-de-comprobacion"),
}

_COLUMN_TITLES = {
    "operation_date": "Fecha",
    "entry_number": "N.º de asiento",
    "entry_id": "ID de asiento",
    "concept": "Concepto",
    "account_code": "Código de cuenta",
    "account_name": "Cuenta",
    "account_id": "ID de cuenta",
    "legacy_unlinked": "Cuenta histórica sin vincular",
    "debit": "Debe (S/)",
    "credit": "Haber (S/)",
    "status": "Estado",
    "reversal_of_entry_id": "ID del asiento revertido",
    "running_balance": "Saldo acumulado (S/)",
    "normal_balance": "Saldo normal",
    "opening_debit": "Debe inicial (S/)",
    "opening_credit": "Haber inicial (S/)",
    "closing_debit": "Debe final (S/)",
    "closing_credit": "Haber final (S/)",
}

_FILTER_TITLES = {
    "plan_id": "Plan contable (ID)",
    "account_id": "Cuenta (ID)",
    "account_code": "Código de cuenta",
    "account_name": "Cuenta",
    "status": "Estado",
}

_TOTAL_TITLES = {
    "debit": "Total Debe",
    "credit": "Total Haber",
    "opening_debit": "Debe inicial",
    "opening_credit": "Haber inicial",
    "closing_debit": "Debe final",
    "closing_credit": "Haber final",
}

_MONEY_COLUMNS = {
    "debit", "credit", "running_balance", "opening_debit", "opening_credit",
    "closing_debit", "closing_credit",
}
_MONEY_FORMAT = '"S/" #,##0.00;[Red]-"S/" #,##0.00'


def _columns(report):
    if report["report"] == "journal":
        return ["operation_date", "entry_number", "entry_id", "concept", "account_code", "account_name",
                "account_id", "legacy_unlinked", "debit", "credit", "status", "reversal_of_entry_id"]
    if report["report"] == "ledger":
        return ["operation_date", "entry_number", "entry_id", "concept", "account_code", "account_name",
                "debit", "credit", "running_balance", "status"]
    return ["account_id", "account_code", "account_name", "legacy_unlinked", "normal_balance",
            "opening_debit", "opening_credit", "debit", "credit", "closing_debit", "closing_credit"]


def _xlsx_value(column, value):
    if value is None:
        return None
    if column in _MONEY_COLUMNS:
        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError):
            return value
    if column == "operation_date" and isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return value
    if column == "legacy_unlinked":
        return "Sí" if value else "No"
    if column == "normal_balance":
        return {"DEBIT": "Deudor", "CREDIT": "Acreedor"}.get(value, value)
    if column == "status":
        return {"CONFIRMED": "Confirmado", "REVERSED": "Revertido"}.get(value, value)
    return value


def _filter_value(key, value):
    if key == "status":
        return {"CONFIRMED": "Confirmado", "REVERSED": "Revertido"}.get(value, value)
    return value


def _export_xlsx(report, columns, generated):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.utils import get_column_letter

    report_title, filename = _REPORT_TITLES.get(report["report"], ("Reporte contable", "reporte-contable"))
    rows = report.get("items", [])
    filters = report.get("filters", {})
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Reporte"
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.page_setup.orientation = "landscape"

    navy = "1F4E78"
    pale_blue = "EAF1F8"
    white = "FFFFFF"
    muted = "5B6573"
    bottom_rule = Side(style="thin", color="D9E2F3")
    last_column = len(columns)
    last_letter = get_column_letter(last_column)

    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_column)
    title = sheet.cell(1, 1, report_title)
    title.font = Font(name="Aptos Display", size=16, bold=True, color=white)
    title.fill = PatternFill("solid", fgColor=navy)
    title.alignment = Alignment(vertical="center")
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor=navy)
    sheet.row_dimensions[1].height = 30

    metadata = [
        ("Periodo", f"{report['from_date']} al {report['to_date']}"),
        ("Generado (UTC)", generated),
    ]
    metadata.extend((f"Filtro: {_FILTER_TITLES.get(key, key.replace('_', ' ').capitalize())}",
                     _filter_value(key, value)) for key, value in filters.items())
    for row_number, (label, value) in enumerate(metadata, start=2):
        sheet.cell(row_number, 1, label)
        sheet.cell(row_number, 1).font = Font(bold=True, color=navy)
        sheet.cell(row_number, 1).fill = PatternFill("solid", fgColor=pale_blue)
        sheet.cell(row_number, 1).alignment = Alignment(vertical="center")
        sheet.cell(row_number, 2, value)
        if isinstance(value, str):
            sheet.cell(row_number, 2).data_type = "s"
        if last_column > 2:
            sheet.merge_cells(start_row=row_number, start_column=2, end_row=row_number, end_column=last_column)
        sheet.cell(row_number, 2).alignment = Alignment(vertical="center", wrap_text=True)

    header_row = len(metadata) + 3
    sheet.print_title_rows = f"1:{header_row}"
    headers = [_COLUMN_TITLES.get(column, column.replace("_", " ").capitalize()) for column in columns]
    for column_number, header in enumerate(headers, start=1):
        cell = sheet.cell(header_row, column_number, header)
        cell.font = Font(bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=bottom_rule)
    sheet.row_dimensions[header_row].height = 32

    for row_number, row in enumerate(rows, start=header_row + 1):
        for column_number, column in enumerate(columns, start=1):
            value = _xlsx_value(column, row.get(column))
            cell = sheet.cell(row_number, column_number, value)
            if isinstance(value, str):
                cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=column in {"concept", "account_name"})
            cell.border = Border(bottom=bottom_rule)
            if column in _MONEY_COLUMNS:
                cell.number_format = _MONEY_FORMAT
                cell.alignment = Alignment(horizontal="right", vertical="top")
            elif column == "operation_date":
                cell.number_format = "dd/mm/yyyy"

    table_end = header_row + len(rows)
    table_ref = f"A{header_row}:{last_letter}{max(header_row, table_end)}"
    if rows:
        table_name = {
            "journal": "TablaLibroDiario",
            "ledger": "TablaLibroMayor",
            "trial_balance": "TablaBalanceComprobacion",
        }.get(report["report"], "TablaReporteContable")
        table = Table(displayName=table_name, ref=table_ref)
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showFirstColumn=False,
                                              showLastColumn=False, showRowStripes=True,
                                              showColumnStripes=False)
        sheet.add_table(table)
    else:
        sheet.auto_filter.ref = table_ref
        sheet.merge_cells(start_row=header_row + 1, start_column=1,
                          end_row=header_row + 1, end_column=last_column)
        empty = sheet.cell(header_row + 1, 1, "No hay registros para los filtros seleccionados.")
        empty.font = Font(italic=True, color=muted)

    sheet.freeze_panes = f"A{header_row + 1}"
    for column_number, column in enumerate(columns, start=1):
        values = [headers[column_number - 1]]
        values.extend(str(row.get(column) or "") for row in rows[:300])
        width = max(len(value) for value in values)
        if column in {"concept", "account_name"}:
            width = min(max(width, 20), 42)
        else:
            width = min(max(width, 13), 28)
        sheet.column_dimensions[get_column_letter(column_number)].width = width + 2

    summary = []
    if report["report"] == "ledger":
        summary.extend([("Saldo inicial", report.get("opening_balance", "0.00")),
                        ("Saldo final", report.get("closing_balance", "0.00"))])
    summary.extend((_TOTAL_TITLES.get(key, key.replace("_", " ").capitalize()), value)
                   for key, value in report.get("totals", {}).items())
    if summary:
        summary_row = max(header_row + len(rows) + 3, header_row + 3)
        sheet.merge_cells(start_row=summary_row, start_column=1, end_row=summary_row, end_column=2)
        summary_title = sheet.cell(summary_row, 1, "Resumen de totales")
        summary_title.font = Font(bold=True, color=white)
        summary_title.fill = PatternFill("solid", fgColor=navy)
        for row_number, (label, value) in enumerate(summary, start=summary_row + 1):
            sheet.cell(row_number, 1, label).font = Font(bold=True, color=navy)
            amount = sheet.cell(row_number, 2, Decimal(str(value)))
            amount.number_format = _MONEY_FORMAT
            amount.alignment = Alignment(horizontal="right")

    output = BytesIO()
    workbook.save(output)
    return (output.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"{filename}.xlsx")


def export_accounting_report(report, file_format):
    columns = _columns(report)
    generated = datetime.now(timezone.utc).isoformat()
    rows = report.get("items", [])
    if file_format == "csv":
        stream = StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(["report", report["report"]])
        writer.writerow(["from_date", report["from_date"]])
        writer.writerow(["to_date", report["to_date"]])
        writer.writerow(["generated_at", generated])
        for key, value in report.get("filters", {}).items():
            writer.writerow([f"filter_{key}", value])
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row.get(column, "") for column in columns])
        writer.writerow([])
        writer.writerow(["totals"])
        if report["report"] == "ledger":
            writer.writerow(["opening_balance", report.get("opening_balance", "")])
            writer.writerow(["closing_balance", report.get("closing_balance", "")])
        for key, value in report.get("totals", {}).items():
            writer.writerow([key, value])
        return stream.getvalue().encode("utf-8-sig"), "text/csv", "accounting-report.csv"
    if file_format != "xlsx":
        raise ValueError("Formato de exportación no admitido.")
    return _export_xlsx(report, columns, generated)
