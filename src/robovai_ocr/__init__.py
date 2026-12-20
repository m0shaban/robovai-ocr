"""robovai-ocr: Lightweight Egyptian ALPR, Arabic License Plate & National ID OCR Core."""

from .engine import (
    CallableOCRBackend,
    GateAccessDecision,
    OCRBackend,
    RoboVAIEngine,
    preprocess_plate_image,
)
from .national_id import (
    EGYPT_GOVERNORATES,
    EGYPT_GOVERNORATES_AR,
    NationalIDInfo,
    extract_national_id_candidates,
    normalize_id_digits,
    parse_egyptian_national_id,
)
from .plate import (
    EGYPT_PLATE_LETTERS,
    PlateResult,
    normalize_plate_text,
    parse_arabic_plate,
    parse_gulf_plate,
    plates_match,
)

__version__ = "4.0.0"
__author__ = "Mohamed Shaban"
__all__ = [
    "EGYPT_GOVERNORATES",
    "EGYPT_GOVERNORATES_AR",
    "EGYPT_PLATE_LETTERS",
    "CallableOCRBackend",
    "GateAccessDecision",
    "NationalIDInfo",
    "OCRBackend",
    "PlateResult",
    "RoboVAIEngine",
    "extract_national_id_candidates",
    "normalize_id_digits",
    "normalize_plate_text",
    "parse_arabic_plate",
    "parse_egyptian_national_id",
    "parse_gulf_plate",
    "plates_match",
    "preprocess_plate_image",
]
