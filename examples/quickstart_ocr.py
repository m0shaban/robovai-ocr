"""Quickstart example: Egyptian ALPR gate verification & National ID parsing.

Usage:
    python examples/quickstart_ocr.py
"""

from __future__ import annotations

import sys

from robovai_ocr import CallableOCRBackend, RoboVAIEngine


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Plug in any vision OCR engine (EasyOCR, PaddleOCR, YOLO cropper, etc.)
    demo_backend = CallableOCRBackend(lambda _img: ("١٢٣٤ س ط ا", 0.93))
    engine = RoboVAIEngine(ocr_backend=demo_backend, min_confidence=0.80)

    print("=== 1. Smart Gate ALPR Whitelist Check ===")
    plate = engine.read_license_plate(b"demo-camera-frame")
    decision = engine.evaluate_gate_access(
        plate,
        whitelist=["س ط أ 1234", "ع م ن 8821"],
    )
    print(f"Detected : {plate.formatted} (format={plate.plate_format}, conf={plate.confidence})")
    print(f"Gate     : {'OPEN' if decision.allowed else 'DENY'} — {decision.reason}")

    print("\n=== 2. Egyptian 14-Digit National ID Parsing ===")
    noisy_ocr = "جمهورية مصر العربية - الرقم القومي: ٢٩٨٠٥١٤ ٠١ ٠٠١٣ ٧"
    id_info = engine.parse_national_id(noisy_ocr)
    print(
        f"ID={id_info.national_id} | DOB={id_info.birth_date} | "
        f"Gov={id_info.governorate} ({id_info.governorate_code}) | Gender={id_info.gender}"
    )


if __name__ == "__main__":
    main()
