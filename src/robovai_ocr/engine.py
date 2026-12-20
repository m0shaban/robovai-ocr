"""Lightweight image preprocessing and pluggable OCR engine for edge ALPR & ID parsing."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from .national_id import NationalIDInfo, extract_national_id_candidates, parse_egyptian_national_id
from .plate import PlateResult, parse_arabic_plate


@runtime_checkable
class OCRBackend(Protocol):
    """Protocol for pluggable OCR backends (EasyOCR, PaddleOCR, Tesseract, custom callables)."""

    def recognize(self, image_source: str | Path | bytes) -> tuple[str, float]:
        """Return `(extracted_text, confidence_0_to_1)` for an image path or bytes."""
        ...


class CallableOCRBackend:
    """Adapter turning any `fn(image_source) -> (text, confidence)` callable into an `OCRBackend`."""

    def __init__(self, fn: Callable[[str | Path | bytes], tuple[str, float]]) -> None:
        self._fn = fn

    def recognize(self, image_source: str | Path | bytes) -> tuple[str, float]:
        return self._fn(image_source)


@dataclass(frozen=True)
class GateAccessDecision:
    """Result of evaluating a vehicle license plate against an authorized whitelist."""

    allowed: bool
    plate: PlateResult
    matched_entry: str | None = None
    reason: str = ""


def preprocess_plate_image(image_path: str | Path, *, target_width: int = 320) -> bytes:
    """Convert a cropped plate/ID image to high-contrast grayscale PNG bytes using Pillow.

    Requires optional `pillow` dependency (`pip install "robovai-ocr[vision]"`).
    """
    try:
        from PIL import Image, ImageOps  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Image preprocessing requires Pillow. Install with: pip install 'robovai-ocr[vision]'"
        ) from exc

    import io

    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {path}")

    with Image.open(path) as img:
        gray = ImageOps.grayscale(img)
        enhanced = ImageOps.autocontrast(gray)
        if target_width > 0 and enhanced.width > 0:
            scale = target_width / enhanced.width
            new_height = max(1, int(enhanced.height * scale))
            enhanced = enhanced.resize((target_width, new_height))
        buf = io.BytesIO()
        enhanced.save(buf, format="PNG")
        return buf.getvalue()


class RoboVAIEngine:
    """Edge Computer Vision & OCR Orchestrator for Egyptian ALPR & National ID parsing.

    Separates deterministic domain parsing (zero heavy dependencies) from pluggable
    OCR vision backends so it runs seamlessly in lightweight microservices, tests,
    and GPU/edge gate controllers.
    """

    def __init__(
        self,
        *,
        ocr_backend: OCRBackend | None = None,
        min_confidence: float = 0.65,
    ) -> None:
        if not 0.0 <= min_confidence <= 1.0:
            raise ValueError(f"min_confidence must be in [0.0, 1.0], got {min_confidence}")
        self.ocr_backend: OCRBackend | None = ocr_backend
        self.min_confidence: float = min_confidence

    def _require_backend(self) -> OCRBackend:
        if self.ocr_backend is None:
            raise RuntimeError(
                "No OCRBackend configured. Pass `ocr_backend=...` to RoboVAIEngine or "
                "call `parse_plate_text()` / `parse_national_id()` directly on OCR text."
            )
        return self.ocr_backend

    def parse_plate_text(self, raw_text: str, *, confidence: float = 1.0) -> PlateResult:
        """Parse and normalize raw OCR text into a `PlateResult`."""
        return parse_arabic_plate(raw_text, confidence=confidence)

    def read_license_plate(self, image_source: str | Path | bytes) -> PlateResult:
        """Run the configured OCR backend on an image and parse the Egyptian/Arabic plate."""
        backend = self._require_backend()
        raw_text, confidence = backend.recognize(image_source)
        return self.parse_plate_text(raw_text, confidence=confidence)

    def evaluate_gate_access(
        self,
        plate_or_text: PlateResult | str,
        *,
        whitelist: Iterable[str],
    ) -> GateAccessDecision:
        """Decide whether a detected vehicle plate should trigger barrier gate opening."""
        plate = (
            plate_or_text
            if isinstance(plate_or_text, PlateResult)
            else self.parse_plate_text(plate_or_text)
        )
        if plate.confidence < self.min_confidence:
            return GateAccessDecision(
                allowed=False,
                plate=plate,
                reason=f"Confidence {plate.confidence:.2f} below threshold {self.min_confidence:.2f}",
            )

        normalized_whitelist: dict[str, str] = {}
        for entry in whitelist:
            try:
                parsed = parse_arabic_plate(entry)
                normalized_whitelist[parsed.canonical_key] = entry
            except ValueError:
                continue

        matched = normalized_whitelist.get(plate.canonical_key)
        if matched is not None:
            return GateAccessDecision(
                allowed=True,
                plate=plate,
                matched_entry=matched,
                reason="Authorized vehicle on whitelist",
            )
        return GateAccessDecision(
            allowed=False,
            plate=plate,
            reason=f"Plate {plate.formatted!r} not in authorized whitelist",
        )

    def parse_national_id(self, raw_text: str) -> NationalIDInfo:
        """Parse a direct 14-digit ID or extract the first valid Egyptian ID from OCR text."""
        candidates = extract_national_id_candidates(raw_text)
        if candidates:
            for cand in candidates:
                try:
                    return parse_egyptian_national_id(cand)
                except ValueError:
                    continue
        return parse_egyptian_national_id(raw_text)

    def extract_national_id(self, image_source: str | Path | bytes) -> NationalIDInfo:
        """Run the configured OCR backend on an ID image and decode structured Egyptian ID fields."""
        backend = self._require_backend()
        raw_text, _ = backend.recognize(image_source)
        return self.parse_national_id(raw_text)
