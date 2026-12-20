"""Unit and integration tests for robovai-ocr (Egyptian National ID, ALPR plates, and Engine)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from robovai_ocr import (
    CallableOCRBackend,
    RoboVAIEngine,
    extract_national_id_candidates,
    parse_arabic_plate,
    parse_egyptian_national_id,
    parse_gulf_plate,
    plates_match,
    preprocess_plate_image,
)


def test_parse_valid_egyptian_national_ids_1900s_and_2000s() -> None:
    # 1998-05-14, Cairo (01), Male (13th digit=3)
    info = parse_egyptian_national_id("29805140100137")
    assert info.national_id == "29805140100137"
    assert info.birth_date == date(1998, 5, 14)
    assert info.governorate_code == "01"
    assert info.governorate == "Cairo"
    assert info.governorate_ar == "القاهرة"
    assert info.gender == "Male"
    assert info.century == 20
    assert info.age_on(date(2026, 12, 20)) == 28

    # 2002-11-03, Alexandria (02), Female (13th digit=4), Arabic-Indic digits
    info_ar = parse_egyptian_national_id("٣٠٢١١٠٣٠٢٠١٢٤٨")
    assert info_ar.birth_date == date(2002, 11, 3)
    assert info_ar.governorate == "Alexandria"
    assert info_ar.governorate_ar == "الإسكندرية"
    assert info_ar.gender == "Female"
    assert info_ar.century == 21

    # Born Abroad (88) with OCR noise O->0 and I->1
    info_abroad = parse_egyptian_national_id("301O2158800I29")
    assert info_abroad.birth_date == date(2001, 2, 15)
    assert info_abroad.governorate == "Born Abroad"
    assert info_abroad.governorate_ar == "خارج الجمهورية"
    assert info_abroad.gender == "Female"


def test_parse_invalid_egyptian_national_ids_raise() -> None:
    with pytest.raises(ValueError, match="14 digits"):
        parse_egyptian_national_id("2980514")
    with pytest.raises(ValueError, match="century"):
        parse_egyptian_national_id("19805140100137")
    with pytest.raises(ValueError, match="birth date"):
        parse_egyptian_national_id("29902300100137")  # Feb 30 invalid
    with pytest.raises(ValueError, match="governorate"):
        parse_egyptian_national_id("29805149900137")


def test_extract_national_id_from_noisy_ocr_block() -> None:
    ocr_blob = "جمهورية مصر العربية\nبطاقة تحقيق الشخصية\nالرقم القومي: ٢٩٩٠٧٢١ ٢١ ٠٠٣٥ ١\nالقاهرة"
    candidates = extract_national_id_candidates(ocr_blob)
    assert candidates == ["29907212100351"]

    engine = RoboVAIEngine()
    parsed = engine.parse_national_id(ocr_blob)
    assert parsed.governorate == "Giza"
    assert parsed.birth_date == date(1999, 7, 21)
    assert parsed.gender == "Male"


def test_egyptian_license_plate_parsing_and_matching() -> None:
    p1 = parse_arabic_plate("س ط أ 1 2 3 4", confidence=0.94)
    assert p1.is_valid_egyptian is True
    assert p1.plate_format == "egypt_modern_3L_4D"
    assert p1.letters == ("س", "ط", "أ")
    assert p1.digits == "1234"
    assert p1.canonical_key == "سطأ-1234"
    assert p1.formatted == "س ط أ 1234"

    # Arabic digits + unhamzated Alef variant ("ا" -> "أ") must match identically
    assert plates_match("س ط أ 1234", "١٢٣٤ س ط ا") is True
    assert plates_match("س ط أ 1234", "س ط أ 9999") is False

    # Legacy numeric Egyptian plate
    legacy = parse_arabic_plate("٤٥٦٧٨٩")
    assert legacy.is_valid_egyptian is True
    assert legacy.plate_format == "egypt_numeric"
    assert legacy.canonical_key == "456789"


def test_engine_with_pluggable_ocr_backend_and_gate_whitelist() -> None:
    backend = CallableOCRBackend(lambda _img: ("١٢٣٤ س ط ا", 0.91))
    engine = RoboVAIEngine(ocr_backend=backend, min_confidence=0.80)

    plate = engine.read_license_plate(b"fake-jpeg-bytes")
    decision = engine.evaluate_gate_access(plate, whitelist=["س ط أ 1234", "ب ج د 555"])
    assert decision.allowed is True
    assert decision.matched_entry == "س ط أ 1234"

    # Low-confidence read must be denied even if plate is on whitelist
    low_conf_engine = RoboVAIEngine(
        ocr_backend=CallableOCRBackend(lambda _img: ("س ط أ 1234", 0.50)),
        min_confidence=0.80,
    )
    low_plate = low_conf_engine.read_license_plate(b"blurry-frame")
    denied = low_conf_engine.evaluate_gate_access(low_plate, whitelist=["س ط أ 1234"])
    assert denied.allowed is False
    assert "below threshold" in denied.reason


def test_preprocess_real_image_with_pillow(tmp_path: Path) -> None:
    pil = pytest.importorskip("PIL.Image")
    img_path = tmp_path / "plate_crop.png"
    pil.new("RGB", (640, 200), color=(240, 240, 240)).save(img_path)

    png_bytes = preprocess_plate_image(img_path, target_width=320)
    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png_bytes) > 100


def test_gulf_plate_parsing_saudi_and_uae() -> None:
    sa = parse_gulf_plate("أ ب ج 1234", country="sa", confidence=0.92)
    assert sa.plate_format == "saudi_3L"
    assert sa.canonical_key == "أبج-1234"
    assert sa.confidence == 0.92

    uae = parse_gulf_plate("DXB 4821", country="ae")
    assert uae.plate_format == "gcc_alphanumeric"
    assert uae.canonical_key == "DXB-4821"
