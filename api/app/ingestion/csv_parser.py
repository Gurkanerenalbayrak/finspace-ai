import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd
import yaml
from pydantic import BaseModel

TEMPLATES_DIR = Path(__file__).parent / "templates"


class ColumnAliases(BaseModel):
    value_date: list[str]
    description: list[str]
    debit: list[str] = []
    credit: list[str] = []
    amount: list[str] = []
    balance: list[str] = []


class BankTemplate(BaseModel):
    name: str
    display_name: str
    file_type: Literal["csv", "xlsx"]
    delimiter: str = ","
    encoding: str = "utf-8"
    decimal_separator: str = "."
    thousands_separator: str | None = None
    date_format: str
    header_row: int = 0
    columns: ColumnAliases


class RowError(BaseModel):
    row_number: int
    message: str


class ParsedRow(BaseModel):
    row_number: int
    value_date: date
    description: str
    debit: Decimal | None = None
    credit: Decimal | None = None
    amount: Decimal | None = None
    balance: Decimal | None = None


class ParseResult(BaseModel):
    template_name: str
    rows: list[ParsedRow]
    errors: list[RowError]


class UnknownTemplateError(Exception):
    """Raised when no configured BankTemplate matches the file's header row."""


@lru_cache
def _load_templates() -> tuple[BankTemplate, ...]:
    templates = []
    for path in sorted(TEMPLATES_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        templates.append(BankTemplate.model_validate(data))
    return tuple(templates)


def _normalize(text: str) -> str:
    return text.strip().casefold()


def _candidate_templates(filename: str | None) -> tuple[BankTemplate, ...]:
    templates = _load_templates()
    if filename is None:
        return templates
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        return tuple(t for t in templates if t.file_type == "csv")
    if suffix in (".xlsx", ".xls"):
        return tuple(t for t in templates if t.file_type == "xlsx")
    return templates


def _read_header_cells(content: bytes, template: BankTemplate) -> set[str]:
    if template.file_type == "csv":
        text = content.decode(template.encoding, errors="replace")
        lines = text.splitlines()
        if template.header_row >= len(lines):
            return set()
        cells = lines[template.header_row].split(template.delimiter)
    else:
        df = pd.read_excel(io.BytesIO(content), header=None, dtype=str, engine="openpyxl")
        if template.header_row >= len(df):
            return set()
        cells = [str(c) for c in df.iloc[template.header_row].tolist()]
    return {_normalize(c) for c in cells}


def _matches(template: BankTemplate, header_cells: set[str]) -> bool:
    def has_alias(aliases: list[str]) -> bool:
        return any(_normalize(alias) in header_cells for alias in aliases)

    if not has_alias(template.columns.value_date):
        return False
    if not has_alias(template.columns.description):
        return False

    has_debit_credit = (
        bool(template.columns.debit)
        and bool(template.columns.credit)
        and has_alias(template.columns.debit)
        and has_alias(template.columns.credit)
    )
    has_amount = bool(template.columns.amount) and has_alias(template.columns.amount)
    return has_debit_credit or has_amount


def _detect_template(content: bytes, filename: str | None) -> BankTemplate:
    for template in _candidate_templates(filename):
        if _matches(template, _read_header_cells(content, template)):
            return template
    suffix = f" ({filename})" if filename else ""
    raise UnknownTemplateError(f"No bank template matches this file's header row{suffix}")


def _rename_columns(df: pd.DataFrame, template: BankTemplate) -> pd.DataFrame:
    normalized_to_original = {_normalize(str(col)): col for col in df.columns}
    rename_map: dict[object, str] = {}
    for canonical, aliases in template.columns.model_dump().items():
        for alias in aliases:
            original = normalized_to_original.get(_normalize(alias))
            if original is not None:
                rename_map[original] = canonical
                break
    return df.rename(columns=rename_map)


def _read_dataframe(content: bytes, template: BankTemplate) -> pd.DataFrame:
    if template.file_type == "csv":
        df = pd.read_csv(
            io.BytesIO(content),
            sep=template.delimiter,
            encoding=template.encoding,
            header=template.header_row,
            dtype=str,
            keep_default_na=False,
        )
    else:
        df = pd.read_excel(
            io.BytesIO(content),
            header=template.header_row,
            dtype=str,
            engine="openpyxl",
        )
    return _rename_columns(df, template).fillna("")


def _parse_decimal(raw: object, template: BankTemplate) -> Decimal | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if template.thousands_separator:
        text = text.replace(template.thousands_separator, "")
    if template.decimal_separator != ".":
        text = text.replace(template.decimal_separator, ".")
    return Decimal(text)


def _parse_row(raw_row: dict[str, object], template: BankTemplate, row_number: int) -> ParsedRow:
    value_date_raw = str(raw_row.get("value_date", "")).strip()
    if not value_date_raw:
        raise ValueError("value_date is missing")

    return ParsedRow(
        row_number=row_number,
        value_date=datetime.strptime(value_date_raw, template.date_format).date(),
        description=str(raw_row.get("description", "")).strip(),
        debit=_parse_decimal(raw_row.get("debit"), template),
        credit=_parse_decimal(raw_row.get("credit"), template),
        amount=_parse_decimal(raw_row.get("amount"), template),
        balance=_parse_decimal(raw_row.get("balance"), template),
    )


def parse_bank_statement(content: bytes, filename: str | None = None) -> ParseResult:
    """Detect a bank template from the header row and parse all data rows.

    Rows that fail to parse (bad date/amount) are reported in `errors` with
    their 1-indexed file line number instead of raising — a malformed row
    must not fail the whole import batch.
    """
    template = _detect_template(content, filename)
    df = _read_dataframe(content, template)

    rows: list[ParsedRow] = []
    errors: list[RowError] = []
    for i, raw_row in enumerate(df.to_dict("records")):
        row_number = template.header_row + 2 + i
        try:
            rows.append(_parse_row(raw_row, template, row_number))
        except (ValueError, InvalidOperation) as exc:
            errors.append(RowError(row_number=row_number, message=str(exc)))

    return ParseResult(template_name=template.name, rows=rows, errors=errors)
