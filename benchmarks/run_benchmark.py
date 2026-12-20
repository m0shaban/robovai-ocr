"""Reproducible micro-benchmark for robovai-ocr parsing & gate matching.

Usage:
    python benchmarks/run_benchmark.py
"""

from __future__ import annotations

import platform
import time

from robovai_ocr import RoboVAIEngine, parse_arabic_plate, parse_egyptian_national_id


def _bench(label: str, iterations: int, fn: object) -> tuple[str, float, float]:
    assert callable(fn)
    for _ in range(500):
        fn()
    t0 = time.perf_counter()
    for _ in range(iterations):
        fn()
    elapsed = time.perf_counter() - t0
    return label, (elapsed / iterations) * 1_000_000.0, iterations / elapsed


def main() -> None:
    engine = RoboVAIEngine(min_confidence=0.80)
    whitelist = [f"س ط أ {1000 + i}" for i in range(50)]

    print(
        f"Environment: Python {platform.python_version()} | "
        f"OS: {platform.system()} {platform.release()}\n"
    )
    results = [
        _bench(
            "Egyptian 14-digit National ID parse + validate",
            50_000,
            lambda: parse_egyptian_national_id("٢٩٨٠٥١٤٠١٠٠١٣٧"),
        ),
        _bench(
            "Arabic/Egyptian license plate normalize + parse",
            50_000,
            lambda: parse_arabic_plate("١٢٣٤ س ط ا", confidence=0.94),
        ),
        _bench(
            "Gate whitelist evaluation (50 plates)",
            5_000,
            lambda: engine.evaluate_gate_access("١٠٢٥ س ط ا", whitelist=whitelist),
        ),
    ]

    print("| Operation | Avg Latency (µs/op) | Throughput (ops/sec) |")
    print("|---|---:|---:|")
    for label, us_op, ops_sec in results:
        print(f"| {label} | {us_op:.2f} µs | {ops_sec:,.0f} |")


if __name__ == "__main__":
    main()
