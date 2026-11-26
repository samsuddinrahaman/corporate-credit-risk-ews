"""Automated Management Information System (MIS) report exporter (CSV & formatted Excel)."""

from io import BytesIO

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Export a DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def dataframe_to_formatted_excel(
    sheets: dict[str, pd.DataFrame],
    report_title: str = "CreditWatch EWS — MIS Report",
) -> bytes:
    """Export one or more DataFrames to a styled banking-grade Excel workbook."""
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="0F172A")
    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

    for sheet_name, df in sheets.items():
        ws = wb.create_sheet(title=sheet_name[:31])
        ws["A1"] = f"{report_title} — {sheet_name}"
        ws["A1"].font = title_font
        ws.append([])

        headers = list(df.columns)
        ws.append(headers)
        header_row_idx = 3
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=header_row_idx, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row_idx, row_vals in enumerate(df.itertuples(index=False, name=None), start=4):
            ws.append(list(row_vals))
            if row_idx % 2 == 0:
                for col_idx in range(1, len(headers) + 1):
                    ws.cell(row=row_idx, column=col_idx).fill = alt_fill

        for col_cells in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col_cells), default=12)
            col_letter = openpyxl.utils.get_column_letter(col_cells[0].column)
            ws.column_dimensions[col_letter].width = min(max_len + 4, 42)

        ws.freeze_panes = "A4"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
