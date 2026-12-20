"""Deterministic Egyptian 14-digit National ID parser and validator."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

# Official Egyptian CAPMAS governorate codes (positions 7-8 of the 14-digit National ID)
EGYPT_GOVERNORATES: dict[str, str] = {
    "01": "Cairo",
    "02": "Alexandria",
    "03": "Port Said",
    "04": "Suez",
    "11": "Damietta",
    "12": "Dakahlia",
    "13": "Sharqia",
    "14": "Qalyubia",
    "15": "Kafr El Sheikh",
    "16": "Gharbia",
    "17": "Monufia",
    "18": "Beheira",
    "19": "Ismailia",
    "21": "Giza",
    "22": "Beni Suef",
    "23": "Fayoum",
    "24": "Minya",
    "25": "Assiut",
    "26": "Sohag",
    "27": "Qena",
    "28": "Aswan",
    "29": "Luxor",
    "31": "Red Sea",
    "32": "New Valley",
    "33": "Matrouh",
    "34": "North Sinai",
    "35": "South Sinai",
    "88": "Born Abroad",
}

EGYPT_GOVERNORATES_AR: dict[str, str] = {
    "01": "القاهرة",
    "02": "الإسكندرية",
    "03": "بورسعيد",
    "04": "السويس",
    "11": "دمياط",
    "12": "الدقهلية",
    "13": "الشرقية",
    "14": "القليوبية",
    "15": "كفر الشيخ",
    "16": "الغربية",
    "17": "المنوفية",
    "18": "البحيرة",
    "19": "الإسماعيلية",
    "21": "الجيزة",
    "22": "بني سويف",
    "23": "الفيوم",
    "24": "المنيا",
    "25": "أسيوط",
    "26": "سوهاج",
    "27": "قنا",
    "28": "أسوان",
    "29": "الأقصر",
    "31": "البحر الأحمر",
    "32": "الوادي الجديد",
    "33": "مطروح",
    "34": "شمال سيناء",
    "35": "جنوب سيناء",
    "88": "خارج الجمهورية",
}

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_OCR_DIGIT_CORRECTIONS = str.maketrans(
    {
        "O": "0",
        "o": "0",
        "I": "1",
        "l": "1",
        "|": "1",
        "S": "5",
        "B": "8",
    }
)


@dataclass(frozen=True)
class NationalIDInfo:
    """Validated structured fields decoded from an Egyptian 14-digit National ID."""

    national_id: str
    birth_date: date
    governorate_code: str
    governorate: str
    gender: str
    century: int
    governorate_ar: str = ""
    is_valid: bool = True

    def age_on(self, reference_date: date | None = None) -> int:
        ref = reference_date or date.today()
        years = ref.year - self.birth_date.year
        if (ref.month, ref.day) < (self.birth_date.month, self.birth_date.day):
            years -= 1
        return years


def normalize_id_digits(raw_text: str) -> str:
    """Normalize Arabic-Indic digits, common OCR letter-digit confusions, and strip non-digits."""
    if not raw_text:
        return ""
    translated = raw_text.translate(_ARABIC_DIGITS).translate(_OCR_DIGIT_CORRECTIONS)
    return re.sub(r"\D+", "", translated)


def extract_national_id_candidates(raw_ocr_text: str) -> list[str]:
    """Extract all 14-digit Egyptian National ID candidates from noisy OCR text."""
    if not raw_ocr_text:
        return []
    translated = raw_ocr_text.translate(_ARABIC_DIGITS)
    # Match 14 digits allowing optional single spaces/hyphens inserted by OCR
    matches = re.findall(r"(?<!\d)([23](?:[\s\-]?\d){13})(?!\d)", translated)
    seen: set[str] = set()
    candidates: list[str] = []
    for raw in matches:
        digits = re.sub(r"\D+", "", raw)
        if len(digits) == 14 and digits not in seen:
            seen.add(digits)
            candidates.append(digits)
    return candidates


def parse_egyptian_national_id(raw_id: str) -> NationalIDInfo:
    """Parse and validate a 14-digit Egyptian National ID.

    Raises:
        ValueError: If length, century digit, birth date, or governorate code is invalid.
    """
    digits = normalize_id_digits(raw_id)
    if len(digits) != 14:
        raise ValueError(f"Egyptian National ID must contain exactly 14 digits, got {len(digits)}.")

    century_digit = digits[0]
    if century_digit == "2":
        century_base = 1900
        century_num = 20
    elif century_digit == "3":
        century_base = 2000
        century_num = 21
    else:
        raise ValueError(f"Invalid century digit {century_digit!r}; expected '2' (1900s) or '3' (2000s).")

    year = century_base + int(digits[1:3])
    month = int(digits[3:5])
    day = int(digits[5:7])
    try:
        dob = date(year, month, day)
    except ValueError as exc:
        raise ValueError(f"Invalid birth date encoded in National ID: {year:04d}-{month:02d}-{day:02d}") from exc

    gov_code = digits[7:9]
    gov_name = EGYPT_GOVERNORATES.get(gov_code)
    if gov_name is None:
        raise ValueError(f"Unknown Egyptian governorate code: {gov_code!r}.")

    # 13th digit (index 12): odd = Male, even = Female
    gender = "Male" if int(digits[12]) % 2 == 1 else "Female"

    return NationalIDInfo(
        national_id=digits,
        birth_date=dob,
        governorate_code=gov_code,
        governorate=gov_name,
        gender=gender,
        century=century_num,
        governorate_ar=EGYPT_GOVERNORATES_AR.get(gov_code, ""),
    )
