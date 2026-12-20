"""Zero-dependency Model Context Protocol (MCP) stdio server for robovai-ocr.

Run directly:
    robovai-ocr-mcp
    python -m robovai_ocr.mcp_server
"""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from . import __version__
from .engine import RoboVAIEngine
from .plate import parse_arabic_plate, parse_gulf_plate

MCP_PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "parse_egyptian_national_id",
        "description": (
            "Extract and validate a 14-digit Egyptian National ID from raw digits or noisy OCR text "
            "(returns birth date, English & Arabic governorate name, gender, and century)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"raw_text": {"type": "string"}},
            "required": ["raw_text"],
        },
    },
    {
        "name": "parse_arabic_plate",
        "description": "Normalize and validate an Egyptian/Arabic vehicle license plate string from OCR output.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_text": {"type": "string"},
                "confidence": {"type": "number", "default": 1.0},
            },
            "required": ["raw_text"],
        },
    },
    {
        "name": "parse_gulf_plate",
        "description": "Normalize and parse Saudi Arabia / UAE / GCC license plate strings from OCR output.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_text": {"type": "string"},
                "country": {"type": "string", "enum": ["auto", "sa", "ae", "gcc"], "default": "auto"},
                "confidence": {"type": "number", "default": 1.0},
            },
            "required": ["raw_text"],
        },
    },
    {
        "name": "evaluate_gate_access",
        "description": "Evaluate an OCR-detected license plate against an authorized whitelist and confidence threshold.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_text": {"type": "string"},
                "whitelist": {"type": "array", "items": {"type": "string"}},
                "confidence": {"type": "number", "default": 1.0},
                "min_confidence": {"type": "number", "default": 0.65},
            },
            "required": ["raw_text", "whitelist"],
        },
    },
]


def _plate_to_dict(res: Any) -> dict[str, Any]:
    return {
        "formatted": res.formatted,
        "canonical_key": res.canonical_key,
        "letters": list(res.letters),
        "digits": res.digits,
        "plate_format": res.plate_format,
        "is_valid_egyptian": res.is_valid_egyptian,
        "confidence": res.confidence,
    }


def _call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "parse_egyptian_national_id":
        info = RoboVAIEngine().parse_national_id(str(arguments["raw_text"]))
        return {
            "national_id": info.national_id,
            "birth_date": info.birth_date.isoformat(),
            "governorate_code": info.governorate_code,
            "governorate": info.governorate,
            "governorate_ar": info.governorate_ar,
            "gender": info.gender,
            "century": info.century,
            "is_valid": info.is_valid,
        }

    if name == "parse_arabic_plate":
        res = parse_arabic_plate(
            str(arguments["raw_text"]),
            confidence=float(arguments.get("confidence", 1.0)),
        )
        return _plate_to_dict(res)

    if name == "parse_gulf_plate":
        res = parse_gulf_plate(
            str(arguments["raw_text"]),
            country=str(arguments.get("country", "auto")),
            confidence=float(arguments.get("confidence", 1.0)),
        )
        return _plate_to_dict(res)

    if name == "evaluate_gate_access":
        engine = RoboVAIEngine(min_confidence=float(arguments.get("min_confidence", 0.65)))
        plate = engine.parse_plate_text(
            str(arguments["raw_text"]),
            confidence=float(arguments.get("confidence", 1.0)),
        )
        whitelist = [str(w) for w in arguments["whitelist"]]
        decision = engine.evaluate_gate_access(plate, whitelist=whitelist)
        return {
            "allowed": decision.allowed,
            "matched_entry": decision.matched_entry,
            "reason": decision.reason,
            "plate": _plate_to_dict(decision.plate),
        }

    raise ValueError(f"Unknown tool: {name!r}")


def handle_jsonrpc_message(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}

    if msg_id is None and isinstance(method, str) and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "robovai-ocr", "version": __version__},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        try:
            payload = _call_tool(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method!r}"},
    }


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            stdout.flush()
            continue

        response = handle_jsonrpc_message(request)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> None:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    serve_stdio()


if __name__ == "__main__":
    main()
