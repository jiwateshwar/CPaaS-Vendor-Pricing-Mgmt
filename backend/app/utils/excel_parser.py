"""
Excel file parsing for quote uploads.
"""
import logging
from datetime import date, datetime
from typing import List, Optional, Dict, Any
import io

import pandas as pd

logger = logging.getLogger(__name__)

EXPECTED_COLUMNS = [
    "Date of Quote",
    "Vendor Name",
    "Country Name",
    "Use Case",
    "Setup Fee",
    "Monthly Fee",
    "MT Fee",
    "MO Fee",
    "Remarks",
]

COLUMN_ALIASES = {
    "date of quote": "Date of Quote",
    "date": "Date of Quote",
    "quote date": "Date of Quote",
    "vendor name": "Vendor Name",
    "vendor": "Vendor Name",
    "country name": "Country Name",
    "country": "Country Name",
    "use case": "Use Case",
    "usecase": "Use Case",
    "use_case": "Use Case",
    "setup fee": "Setup Fee",
    "setup fee (annual)": "Setup Fee",
    "setup": "Setup Fee",
    "monthly fee": "Monthly Fee",
    "monthly": "Monthly Fee",
    "mt fee": "MT Fee",
    "mt": "MT Fee",
    "mo fee": "MO Fee",
    "mo": "MO Fee",
    "remarks": "Remarks",
    "notes": "Remarks",
    "comment": "Remarks",
    "comments": "Remarks",
}


def _normalize_col(col: str) -> str:
    return col.strip().lower()


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def _safe_date(val: Any) -> Optional[date]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (datetime, pd.Timestamp)):
        return val.date()
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        val = val.strip()
        if not val:
            return None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d %b %Y"):
            try:
                return datetime.strptime(val, fmt).date()
            except ValueError:
                continue
    return None


def parse_quotes_excel(file_content: bytes) -> List[Dict[str, Any]]:
    """
    Parse an Excel file containing quotes.

    Returns a list of raw row dicts with normalized keys.
    Raises ValueError on critical parse errors.
    """
    try:
        df = pd.read_excel(io.BytesIO(file_content), engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Could not read Excel file: {e}")

    if df.empty:
        raise ValueError("Uploaded Excel file is empty.")

    # Normalize column headers
    col_map: Dict[str, str] = {}
    for col in df.columns:
        normalized = _normalize_col(str(col))
        canonical = COLUMN_ALIASES.get(normalized)
        if canonical:
            col_map[col] = canonical

    df = df.rename(columns=col_map)

    # Check mandatory columns
    missing = [c for c in EXPECTED_COLUMNS[:4] if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    rows = []
    today = date.today()

    for idx, row in df.iterrows():
        parsed_date = _safe_date(row.get("Date of Quote"))
        if parsed_date is None:
            parsed_date = today

        vendor_name = str(row.get("Vendor Name", "") or "").strip()
        country_name = str(row.get("Country Name", "") or "").strip()
        use_case = str(row.get("Use Case", "") or "").strip()

        # Skip completely empty rows
        if not country_name and not use_case and not vendor_name:
            continue

        rows.append(
            {
                "row_index": int(idx),
                "raw_date": parsed_date.isoformat(),
                "vendor_name": vendor_name or None,
                "country_name": country_name or None,
                "use_case": use_case or None,
                "setup_fee": _safe_float(row.get("Setup Fee")),
                "monthly_fee": _safe_float(row.get("Monthly Fee")),
                "mt_fee": _safe_float(row.get("MT Fee")),
                "mo_fee": _safe_float(row.get("MO Fee")),
                "remarks": str(row.get("Remarks", "") or "").strip() or None,
            }
        )

    if not rows:
        raise ValueError("No data rows found in the uploaded file.")

    logger.info("Parsed %d rows from Excel upload", len(rows))
    return rows
