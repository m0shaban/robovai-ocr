# Changelog

All notable changes to `robovai-ocr` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [4.0.0] - 2026-12-20

### Breaking & Architecture Change
- Replaced legacy `3.0.0` monolithic bundle (which forced 11 heavy ML/web dependencies) with a **zero-dependency pure-Python domain core** plus optional `robovai-ocr[vision]` extra.

### Added
- Arabic governorate names (`EGYPT_GOVERNORATES_AR`, `NationalIDInfo.governorate_ar`) for all 27 Egyptian governorates + Born Abroad (`88`).
- GCC / Saudi / UAE license plate parser (`parse_gulf_plate`).
- Zero-dependency MCP (`stdio` JSON-RPC 2.0) server (`robovai_ocr.mcp_server`) and `robovai-ocr-mcp` CLI entry point exposing `parse_egyptian_national_id`, `parse_arabic_plate`, `parse_gulf_plate`, and `evaluate_gate_access`.
- End-to-end subprocess stdio MCP server test suite (`tests/test_mcp_server.py`).

## [0.2.0] - 2026-12-20

### Added
- Real zero-dependency core source code under `src/robovai_ocr/` (`national_id.py`, `plate.py`, `engine.py`).
- Deterministic Egyptian 14-digit National ID parser & validator (`parse_egyptian_national_id`, `extract_national_id_candidates`) decoding century, validated birth date, all 27 CAPMAS governorates + Born Abroad (`88`), gender, and OCR digit-noise correction.
- Egyptian & Arabic vehicle license plate parser, canonical normalizer, and gate whitelist matcher (`parse_arabic_plate`, `plates_match`).
- Pluggable `OCRBackend` protocol (`CallableOCRBackend`), `RoboVAIEngine`, gate access decisioning (`evaluate_gate_access`), and optional Pillow grayscale/autocontrast preprocessor (`preprocess_plate_image`).
- Unit tests, runnable quickstart (`examples/quickstart_ocr.py`), micro-benchmark (`benchmarks/run_benchmark.py`), and GitHub Actions CI (`ruff`, `mypy`, `pytest`, `build`).

### Changed
- Removed legacy `setup.py` with heavy forced ML dependencies in favor of zero-dependency core + optional `robovai-ocr[vision]` extra in PEP 621/639 `pyproject.toml`.
- Replaced broken README screenshot references and static test badge with real CI badge and measured metrics.
