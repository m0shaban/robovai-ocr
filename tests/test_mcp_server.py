"""End-to-end stdio JSON-RPC 2.0 MCP server tests for robovai-ocr."""

from __future__ import annotations

import json
import subprocess
import sys


def test_mcp_stdio_id_plate_gulf_and_gate() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "parse_egyptian_national_id",
                "arguments": {"raw_text": "الرقم القومي: ٢٩٨٠٥١٤ ٠١ ٠٠١٣ ٧"},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "parse_arabic_plate", "arguments": {"raw_text": "١٢٣٤ س ط ا"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "parse_gulf_plate", "arguments": {"raw_text": "أ ب ج 1234", "country": "sa"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "evaluate_gate_access",
                "arguments": {"raw_text": "س ط أ 1234", "whitelist": ["١٢٣٤ س ط ا"], "confidence": 0.9},
            },
        },
    ]
    stdin_payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "robovai_ocr.mcp_server"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=20,
    )
    responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(responses) == 6
    assert responses[0]["result"]["serverInfo"]["name"] == "robovai-ocr"
    assert responses[0]["result"]["serverInfo"]["version"] == "4.0.0"

    id_data = json.loads(responses[2]["result"]["content"][0]["text"])
    assert id_data["governorate"] == "Cairo"
    assert id_data["governorate_ar"] == "القاهرة"

    eg_plate = json.loads(responses[3]["result"]["content"][0]["text"])
    assert eg_plate["canonical_key"] == "سطأ-1234"

    sa_plate = json.loads(responses[4]["result"]["content"][0]["text"])
    assert sa_plate["plate_format"] == "saudi_3L"

    gate = json.loads(responses[5]["result"]["content"][0]["text"])
    assert gate["allowed"] is True
