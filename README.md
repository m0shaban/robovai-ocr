# `robovai-ocr`

<div align="center">

[![CI](https://github.com/m0shaban/robovai-ocr/actions/workflows/ci.yml/badge.svg)](https://github.com/m0shaban/robovai-ocr/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/robovai-ocr.svg?style=flat-square&color=blue)](https://pypi.org/project/robovai-ocr/)
[![Python Versions](https://img.shields.io/pypi/pyversions/robovai-ocr.svg?style=flat-square)](https://pypi.org/project/robovai-ocr/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json&style=flat-square)](https://github.com/astral-sh/ruff)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-blue.svg?style=flat-square)](https://mypy-lang.org/)
[![m0shaban/robovai-ocr MCP server](https://glama.ai/mcp/servers/m0shaban/robovai-ocr/badges/score.svg)](https://glama.ai/mcp/servers/m0shaban/robovai-ocr)

**v4.0.0 — Lightweight Egyptian National ID (KYC), Egyptian & GCC ALPR Normalizer, Pluggable OCR Core & MCP Server.**

Zero-dependency pure-Python domain engine — decouples deterministic Egyptian/Arabic/GCC parsing from heavy vision backends (`EasyOCR`, `PaddleOCR`, `YOLO`).

</div>

---

## Key Capabilities

- **Egyptian 14-Digit National ID Parser (`parse_egyptian_national_id`):** Decodes and validates century (`2`/`3`), exact calendar birth date, all 27 CAPMAS governorates + Born Abroad (`88`) in **both English and Arabic** (`governorate` / `governorate_ar`), gender, and age — with Arabic-Indic digit normalization (`٠-٩ -> 0-9`), OCR digit repair (`O->0`, `I/l->1`), and noisy-text extraction (`extract_national_id_candidates`).
- **Egyptian & GCC License Plate Engine (`parse_arabic_plate`, `parse_gulf_plate`, `plates_match`):** Normalizes RTL/LTR Egyptian plates plus Saudi Arabia (`3L + 1-4D`) and UAE/GCC plates into canonical matching keys.
- **Smart Gate Access Evaluation (`RoboVAIEngine.evaluate_gate_access`):** Enforces confidence thresholds (`min_confidence`) and normalized whitelist matching before triggering gate relays.
- **Pluggable Vision Backends (`OCRBackend` / `CallableOCRBackend`):** Bring your own YOLO + EasyOCR/PaddleOCR/Tesseract detector without forcing multi-gigabyte ML dependencies on core services.
- **Optional Image Preprocessing (`robovai-ocr[vision]`):** Grayscale, autocontrast, and width-normalized PNG preparation via Pillow (`preprocess_plate_image`).

---

## Installation

```bash
pip install robovai-ocr

# Optional Pillow image preprocessing extra
pip install "robovai-ocr[vision]"

# Or with uv
uv add robovai-ocr
```

---

## Quickstart

```python
from robovai_ocr import CallableOCRBackend, RoboVAIEngine

# 1. Plug in your vision OCR model (EasyOCR, PaddleOCR, YOLO cropper, etc.)
engine = RoboVAIEngine(
    ocr_backend=CallableOCRBackend(lambda _img: ("١٢٣٤ س ط ا", 0.93)),
    min_confidence=0.80,
)

# 2. Parse license plate & evaluate smart barrier whitelist
plate = engine.read_license_plate(b"camera-frame-bytes")
decision = engine.evaluate_gate_access(plate, whitelist=["س ط أ 1234", "ع م ن 8821"])
print(plate.formatted, "->", "OPEN" if decision.allowed else "DENY")
# س ط أ 1234 -> OPEN

# 3. Parse Egyptian 14-digit National ID from noisy OCR output
id_info = engine.parse_national_id("الرقم القومي: ٢٩٨٠٥١٤ ٠١ ٠٠١٣ ٧")
print(id_info.birth_date, id_info.governorate, id_info.gender)
# 1998-05-14 Cairo Male
```

### Run the Offline Demo

```bash
python examples/quickstart_ocr.py
```

---

## Reproducible Micro-Benchmark

Measured locally on Python 3.12.10, Windows 11 (`python benchmarks/run_benchmark.py`):

| Operation | Avg Latency (µs/op) | Throughput (ops/sec) |
|---|---:|---:|
| Egyptian 14-digit National ID parse + validate | 7.85 µs | 127,397 |
| Arabic/Egyptian license plate normalize + parse | 16.02 µs | 62,433 |
| Gate whitelist evaluation (50 plates) | 872.36 µs | 1,146 |

---

## MCP Server (Claude Desktop / Cursor / Antigravity)

`robovai-ocr` ships a zero-dependency **Model Context Protocol (MCP)** stdio server exposing `parse_egyptian_national_id`, `parse_arabic_plate`, `parse_gulf_plate`, and `evaluate_gate_access`:

```json
{
  "mcpServers": {
    "robovai-ocr": {
      "command": "robovai-ocr-mcp"
    }
  }
}
```

Or invoke directly: `python -m robovai_ocr.mcp_server`.

---

## Development & Verification

```bash
git clone https://github.com/m0shaban/robovai-ocr.git
cd robovai-ocr
pip install -e ".[dev]"

pytest -v
ruff check src tests examples benchmarks
mypy src
```

---

## License & Author

Distributed under the **MIT License**. See [LICENSE](LICENSE).

- **Author:** [Mohamed Shaban](https://github.com/m0shaban) — Forward Deployed Engineer (FDE) / AI Solutions Engineer · [Nisronix](https://nisronix.com) (`m.shaban@nisronix.com` · `info@nisronix.com`)
