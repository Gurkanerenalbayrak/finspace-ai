from __future__ import annotations


def mask_email(email: str) -> str:
    """us**@ex*****.com pattern for KVKK log masking."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    masked_local = local[:2] + "*" * max(len(local) - 2, 2)
    if "." in domain:
        dot_idx = domain.rfind(".")
        domain_name = domain[:dot_idx]
        tld = domain[dot_idx:]
        masked_domain = domain_name[:2] + "*" * max(len(domain_name) - 2, 3) + tld
    else:
        masked_domain = domain[:2] + "*" * max(len(domain) - 2, 3)
    return f"{masked_local}@{masked_domain}"


def mask_tax_id(tax_id: str) -> str:
    """Shows only last 4 digits: ******7890."""
    digits = tax_id.strip()
    if len(digits) <= 4:
        return "*" * len(digits)
    return "*" * (len(digits) - 4) + digits[-4:]
