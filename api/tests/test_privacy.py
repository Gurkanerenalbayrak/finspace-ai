"""Unit tests for privacy masking helpers."""

from app.core.privacy import mask_email, mask_tax_id


def test_mask_email_standard() -> None:
    result = mask_email("user@example.com")
    assert "@" in result
    assert "user@example.com" not in result
    assert result.startswith("us")


def test_mask_email_hides_domain() -> None:
    result = mask_email("alice@company.com")
    assert "alice@company.com" not in result
    assert "al" in result


def test_mask_email_no_at() -> None:
    result = mask_email("notanemail")
    assert result == "***"


def test_mask_tax_id_hides_prefix() -> None:
    result = mask_tax_id("1234567890")
    assert result == "******7890"


def test_mask_tax_id_short() -> None:
    result = mask_tax_id("123")
    assert "*" in result
    assert len(result) == 3


def test_mask_tax_id_preserves_length() -> None:
    tax_id = "9876543210"
    result = mask_tax_id(tax_id)
    assert len(result) == len(tax_id)
