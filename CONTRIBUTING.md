# Contributing to `robovai-ocr`

Contributions, Egyptian/MENA plate edge cases, and OCR backend adapters are welcome!

## Development Setup

```bash
git clone https://github.com/m0shaban/robovai-ocr.git
cd robovai-ocr
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Verification Before Opening a PR

```bash
pytest -v
ruff check src tests examples benchmarks
mypy src
python examples/quickstart_ocr.py
python benchmarks/run_benchmark.py
```
