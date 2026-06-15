from datetime import date
from decimal import Decimal
from io import BytesIO

import pandas as pd
import pytest

from app.ingestion.csv_parser import UnknownTemplateError, parse_bank_statement


def test_isbank_template_parses_debit_credit_rows() -> None:
    content = (
        "Tarih;Açıklama;Borç;Alacak;Bakiye\n"
        "01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n"
        "02.01.2026;Müşteri Tahsilatı;;3.250,75;11.750,75\n"
    ).encode("cp1254")

    result = parse_bank_statement(content, filename="ekstre.csv")

    assert result.template_name == "isbank_csv"
    assert result.errors == []
    assert [r.value_date for r in result.rows] == [date(2026, 1, 1), date(2026, 1, 2)]
    assert result.rows[0].debit == Decimal("1500.00")
    assert result.rows[0].credit is None
    assert result.rows[1].credit == Decimal("3250.75")
    assert result.rows[1].debit is None
    assert [r.balance for r in result.rows] == [Decimal("8500.00"), Decimal("11750.75")]


def test_garanti_template_parses_signed_amount() -> None:
    content = (
        "İşlem Tarihi;Açıklama;Tutar;Bakiye\n"
        "01/01/2026;Kira Ödemesi;-1.500,00;8.500,00\n"
        "02/01/2026;Müşteri Tahsilatı;3.250,75;11.750,75\n"
    ).encode("cp1254")

    result = parse_bank_statement(content, filename="hesap_hareketleri.csv")

    assert result.template_name == "garanti_csv"
    assert result.errors == []
    assert result.rows[0].amount == Decimal("-1500.00")
    assert result.rows[1].amount == Decimal("3250.75")
    assert result.rows[0].debit is None
    assert result.rows[0].credit is None


def test_yapikredi_xlsx_with_header_offset() -> None:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        meta = pd.DataFrame(
            [
                ["Hesap Sahibi:", "Finspace Demo A.Ş."],
                ["IBAN:", "TR00 0000 0000 0000 0000 0000 00"],
                ["Dönem:", "Ocak 2026"],
            ]
        )
        meta.to_excel(writer, index=False, header=False, startrow=0)

        data = pd.DataFrame(
            {
                "Tarih": ["01.01.2026", "02.01.2026"],
                "Açıklama": ["Kira", "Tahsilat"],
                "Borç": [1500.00, None],
                "Alacak": [None, 3250.75],
                "Bakiye": [8500.00, 11750.75],
            }
        )
        data.to_excel(writer, index=False, header=True, startrow=3)

    result = parse_bank_statement(buf.getvalue(), filename="ekstre.xlsx")

    assert result.template_name == "yapikredi_xlsx"
    assert result.errors == []
    assert [r.value_date for r in result.rows] == [date(2026, 1, 1), date(2026, 1, 2)]
    assert result.rows[0].debit == Decimal("1500")
    assert result.rows[1].credit == Decimal("3250.75")


def test_malformed_row_reported_not_raised() -> None:
    content = (
        "Tarih;Açıklama;Borç;Alacak;Bakiye\n"
        "01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n"
        "BADDATE;Bozuk satır;abc;;11.750,75\n"
        "03.01.2026;Tahsilat;;500,00;12.250,75\n"
    ).encode("cp1254")

    result = parse_bank_statement(content, filename="ekstre.csv")

    assert result.template_name == "isbank_csv"
    assert [r.row_number for r in result.rows] == [2, 4]
    assert len(result.errors) == 1
    assert result.errors[0].row_number == 3


def test_unknown_template_raises() -> None:
    content = b"Foo;Bar\n1;2\n"

    with pytest.raises(UnknownTemplateError):
        parse_bank_statement(content, filename="weird.csv")
