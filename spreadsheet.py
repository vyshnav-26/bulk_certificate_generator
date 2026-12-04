"""
spreadsheet.py
--------------
Lightweight CSV and XLSX parsing and validation without pandas.
"""

import csv
import io
from typing import IO

from openpyxl import load_workbook

REQUIRED_COLUMNS = ("name", "course", "date")


class SpreadsheetError(ValueError):
    """Base error for invalid or unreadable spreadsheet uploads."""


class MissingColumnsError(SpreadsheetError):
    """Raised when one or more required columns are absent."""

    def __init__(self, missing: list[str]) -> None:
        self.missing = missing
        super().__init__(f"Missing columns: {', '.join(missing)}")


class EmptySpreadsheetError(SpreadsheetError):
    """Raised when no rows remain after filtering blank-name entries."""


class TooManyRowsError(SpreadsheetError):
    """Raised when the number of valid rows exceeds the configured limit."""

    def __init__(self, count: int, max_rows: int) -> None:
        self.count = count
        self.max_rows = max_rows
        super().__init__(
            f"File contains {count} rows, which exceeds the limit of {max_rows}. "
            "Please split your file and try again."
        )


def _read_csv_rows(stream: IO[bytes]) -> list[list[str]]:
    """Decode a CSV byte stream (UTF-8-SIG with CP1252 fallback) into cell rows."""
    raw = stream.read()
    if b"\x00" in raw:
        raise SpreadsheetError("CSV file contains invalid NUL bytes.")
    last_err: UnicodeDecodeError | None = None

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text_stream = io.TextIOWrapper(
                io.BytesIO(raw), encoding=encoding, newline=""
            )
            reader = csv.reader(text_stream)
            return [
                [cell.strip() for cell in row]
                for row in reader
                if any(cell.strip() for cell in row)
            ]
        except UnicodeDecodeError as exc:
            last_err = exc
        except csv.Error as exc:
            raise SpreadsheetError("Could not parse CSV content.") from exc

    raise SpreadsheetError("Could not decode CSV file.") from last_err


def _read_xlsx_rows(stream: IO[bytes]) -> list[list[str]]:
    """Read an XLSX byte stream using openpyxl in read-only mode."""
    try:
        wb = load_workbook(stream, read_only=True, data_only=True)
    except Exception as exc:
        raise SpreadsheetError("Could not read XLSX file.") from exc

    try:
        ws = wb.active
        if ws is None:
            return []
        rows: list[list[str]] = []
        for raw_row in ws.iter_rows(values_only=True):
            cells = ["" if val is None else str(val).strip() for val in raw_row]
            if any(cells):
                rows.append(cells)
        return rows
    except Exception as exc:
        raise SpreadsheetError("Could not read XLSX worksheet.") from exc
    finally:
        wb.close()


def parse_spreadsheet(
    stream: IO[bytes], ext: str, max_rows: int = 500
) -> list[dict[str, str]]:
    """
    Parse a CSV or XLSX stream and return validated recipient row dicts.

    Normalises header names (lowercase + stripped), validates required columns
    (``name``, ``course``, ``date``), drops rows with blank ``name``, and
    enforces ``max_rows``.
    """
    ext_lower = ext.lower()
    if ext_lower == "csv":
        raw_rows = _read_csv_rows(stream)
    elif ext_lower == "xlsx":
        raw_rows = _read_xlsx_rows(stream)
    else:
        raise SpreadsheetError(f"Unsupported file extension: {ext}")

    if not raw_rows:
        raise MissingColumnsError(sorted(REQUIRED_COLUMNS))

    headers = [cell.strip().lower() for cell in raw_rows[0]]
    col_index: dict[str, int] = {}
    for idx, header in enumerate(headers):
        if header and header not in col_index:
            col_index[header] = idx

    missing = sorted(set(REQUIRED_COLUMNS) - set(col_index))
    if missing:
        raise MissingColumnsError(missing)

    parsed_rows: list[dict[str, str]] = []
    for raw_row in raw_rows[1:]:
        record = {
            col: (raw_row[idx] if idx < len(raw_row) else "")
            for col, idx in col_index.items()
        }
        if not record.get("name", ""):
            continue
        parsed_rows.append(record)

    if not parsed_rows:
        raise EmptySpreadsheetError(
            "No valid rows found after removing entries with an empty name."
        )

    if len(parsed_rows) > max_rows:
        raise TooManyRowsError(len(parsed_rows), max_rows)

    return parsed_rows
