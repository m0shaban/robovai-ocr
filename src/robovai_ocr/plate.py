"""Egyptian & Arabic vehicle license plate normalization, parsing, and matching."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Official 17 Arabic letters used on standard Egyptian traffic license plates
EGYPT_PLATE_LETTERS: frozenset[str] = frozenset(
    {"أ", "ب", "ج", "د", "ر", "س", "ص", "ط", "ع", "ف", "ق", "ك", "ل", "م", "ن", "ه", "و", "ي"}
)

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_HARAKAT_TATWEEL_RE = re.compile(r"[\u0640\u064B-\u065F\u0670]")

# Map OCR-confused Arabic letter variants to canonical Egyptian traffic plate letters
_ARABIC_LETTER_NORM = str.maketrans(
    {
        "ا": "أ",
        "إ": "أ",
        "آ": "أ",
        "ٱ": "أ",
        "ى": "ي",
        "ة": "ه",
        "ئ": "ي",
        "ؤ": "و",
    }
)


@dataclass(frozen=True)
class PlateResult:
    """Normalized vehicle license plate parsed from OCR output."""

    raw_text: str
    letters: tuple[str, ...]
    digits: str
    formatted: str
    canonical_key: str
    plate_format: str
    is_valid_egyptian: bool
    confidence: float = 1.0


def normalize_plate_text(raw_text: str) -> str:
    """Canonicalize raw OCR plate string (NFKC, Arabic digits -> ASCII, strip noise)."""
    if not raw_text:
        return ""
    cleaned = unicodedata.normalize("NFKC", raw_text)
    cleaned = _HARAKAT_TATWEEL_RE.sub("", cleaned)
    cleaned = cleaned.translate(_ARABIC_DIGITS)
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_arabic_plate(raw_text: str, *, confidence: float = 1.0) -> PlateResult:
    """Parse an Egyptian/Arabic (or alphanumeric) license plate from noisy OCR output.

    Handles both RTL and LTR OCR orderings (e.g. `"س ط أ 1 2 3 4"`, `"١٢٣٤ س ط ا"`,
    or `"أبج-567"`) and validates against official Egyptian license plate formats.
    """
    normalized = normalize_plate_text(raw_text)
    if not normalized:
        raise ValueError("Plate text must be non-empty.")

    # Extract Arabic letters (normalized to canonical traffic forms) and ASCII digits
    arabic_chars = [ch.translate(_ARABIC_LETTER_NORM) for ch in re.findall(r"[\u0621-\u064A]", normalized)]
    latin_chars = re.findall(r"[A-Za-z]", normalized.upper())
    digits = "".join(re.findall(r"\d", normalized))

    letters: tuple[str, ...] = tuple(arabic_chars) if arabic_chars else tuple(latin_chars)

    # Validate official Egyptian plate rules:
    # - Modern Cairo/Giza/Governorates: 2-3 official Arabic letters + 3-4 digits (total 5-7 chars)
    # - Legacy numeric plates: 0 letters + 4-6 digits
    all_official_arabic = bool(arabic_chars) and all(ch in EGYPT_PLATE_LETTERS for ch in arabic_chars)

    if all_official_arabic and 2 <= len(arabic_chars) <= 3 and 3 <= len(digits) <= 4:
        plate_format = f"egypt_modern_{len(arabic_chars)}L_{len(digits)}D"
        is_valid_eg = True
    elif not letters and 4 <= len(digits) <= 6:
        plate_format = "egypt_numeric"
        is_valid_eg = True
    elif letters and digits:
        plate_format = "generic_alphanumeric"
        is_valid_eg = False
    else:
        plate_format = "unrecognized"
        is_valid_eg = False

    parts = []
    if letters:
        parts.append(" ".join(letters))
    if digits:
        parts.append(digits)
    formatted = " ".join(parts)
    canonical_key = f"{''.join(letters)}-{digits}" if letters and digits else f"{''.join(letters)}{digits}"

    return PlateResult(
        raw_text=raw_text,
        letters=letters,
        digits=digits,
        formatted=formatted,
        canonical_key=canonical_key,
        plate_format=plate_format,
        is_valid_egyptian=is_valid_eg,
        confidence=round(max(0.0, min(1.0, confidence)), 4),
    )


def plates_match(plate_a: str, plate_b: str) -> bool:
    """Return True if two raw plate strings represent the same normalized plate."""
    try:
        parsed_a = parse_arabic_plate(plate_a)
        parsed_b = parse_arabic_plate(plate_b)
    except ValueError:
        return False
    return parsed_a.canonical_key == parsed_b.canonical_key
