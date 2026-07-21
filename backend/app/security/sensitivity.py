
from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.enums import SensitivityType

_NAME_RULES: list[tuple[SensitivityType, re.Pattern[str], float, str]] = [
    (SensitivityType.EMAIL, re.compile(r"(?i)(e[_-]?mail|email_address)"), 0.95, "column name"),
    (SensitivityType.PHONE_NUMBER, re.compile(r"(?i)(phone|mobile|cell|tel)"), 0.9, "column name"),
    (
        SensitivityType.PERSON_NAME,
        re.compile(r"(?i)(first_?name|last_?name|full_?name|surname)"),
        0.85,
        "column name",
    ),
    (
        SensitivityType.ADDRESS,
        re.compile(r"(?i)(address|street|city|postal_?code|zip)"),
        0.8,
        "column name",
    ),
    (
        SensitivityType.NATIONAL_IDENTIFIER,
        re.compile(r"(?i)(ssn|national_?id|tc_?kimlik|nin)"),
        0.95,
        "column name",
    ),
    (
        SensitivityType.TAX_IDENTIFIER,
        re.compile(r"(?i)(tax_?id|vat_?number|tin)"),
        0.9,
        "column name",
    ),
    (
        SensitivityType.CREDIT_CARD,
        re.compile(r"(?i)(credit_?card|card_?number|pan)"),
        0.95,
        "column name",
    ),
    (
        SensitivityType.BANK_ACCOUNT,
        re.compile(r"(?i)(bank_?account|account_?number)"),
        0.9,
        "column name",
    ),
    (SensitivityType.IBAN, re.compile(r"(?i)\biban\b"), 0.98, "column name"),
    (
        SensitivityType.IP_ADDRESS,
        re.compile(r"(?i)(ip_?address|source_?ip|client_?ip|registration_?ip)"),
        0.95,
        "column name",
    ),
    (
        SensitivityType.GEOLOCATION,
        re.compile(r"(?i)(latitude|longitude|geo_?loc|gps)"),
        0.85,
        "column name",
    ),
    (
        SensitivityType.DATE_OF_BIRTH,
        re.compile(r"(?i)(birth_?date|dob|date_?of_?birth)"),
        0.95,
        "column name",
    ),
    (SensitivityType.USERNAME, re.compile(r"(?i)(user_?name|login_?name)"), 0.75, "column name"),
    (SensitivityType.PASSWORD, re.compile(r"(?i)(password|passwd|pwd)"), 0.99, "column name"),
    (
        SensitivityType.SECRET,
        re.compile(r"(?i)(secret|api_?key|private_?key)"),
        0.95,
        "column name",
    ),
    (
        SensitivityType.ACCESS_TOKEN,
        re.compile(r"(?i)(access_?token|refresh_?token|auth_?token)"),
        0.95,
        "column name",
    ),
]

_VALUE_PATTERNS: list[tuple[SensitivityType, re.Pattern[str], float]] = [
    (SensitivityType.EMAIL, re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$"), 0.9),
    (SensitivityType.IBAN, re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{10,30}$"), 0.95),
    (SensitivityType.IP_ADDRESS, re.compile(r"^\d{1,3}(\.\d{1,3}){3}$"), 0.85),
    (SensitivityType.PHONE_NUMBER, re.compile(r"^\+?\d[\d\s\-]{7,}$"), 0.7),
]

@dataclass
class SensitivityHit:
    sensitivity_type: SensitivityType
    confidence: float
    reason: str

def detect_column_sensitivity(
    column_name: str,
    native_type: str | None = None,
    sample_values: list[str] | None = None,
) -> SensitivityHit | None:
    for stype, pattern, confidence, reason in _NAME_RULES:
        if pattern.search(column_name):
            return SensitivityHit(stype, confidence, f"Matched {reason} pattern for {stype.value}")

    if sample_values:
        for stype, pattern, confidence in _VALUE_PATTERNS:
            matches = sum(1 for v in sample_values if v and pattern.match(str(v).strip()))
            if matches >= max(1, len(sample_values) // 3):
                return SensitivityHit(
                    stype,
                    confidence,
                    f"Matched value pattern for {stype.value} on sampled values",
                )
    _ = native_type
    return None

def mask_value(value: str | None, sensitivity: str | None = None) -> str | None:
    if value is None:
        return None
    s = str(value)
    if sensitivity == SensitivityType.EMAIL.value and "@" in s:
        local, _, domain = s.partition("@")
        return f"{local[:1]}***@{domain}"
    if len(s) <= 4:
        return "****"
    return s[:2] + "*" * (len(s) - 4) + s[-2:]
