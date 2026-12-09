#!/usr/bin/env python3
"""Fit VectorCraft artboard tightly to the design's artwork bounds and optionally
scale uniformly (preserving exact aspect ratio) to hit microstock megapixel targets.

Usage:
  python fit_canvas_to_design.py --in asset.vectorcraft --padding-pct 6 --target-mp 16
  python fit_canvas_to_design.py --in asset.vectorcraft --padding-pct 0 --target-mp 0
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import subprocess
import sys
from typing import Any

DEFAULT_CLI = r"C:\Program Files\ArtCraft\VectorCraft\vectorcraft-cli.exe"


class McpClient:
    def __init__(self, cli_path: str):
        self.proc = subprocess.Popen(
            [cli_path, "mcp", "--headless"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.req_id = 0
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fit-canvas-to-design", "version": "1.0"},
            },
        )
        assert self.proc.stdin is not None
        self.proc.stdin.write(
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
        )
        self.proc.stdin.flush()

    def _rpc(self, method: str, params: dict[str, Any]) -> Any:
        self.req_id += 1
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(
            json.dumps(
                {"jsonrpc": "2.0", "id": self.req_id, "method": method, "params": params}
            )
            + "\n"
        )
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            stderr = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"MCP EOF: {stderr}")
        resp = json.loads(line)
        if "error" in resp:
            raise RuntimeError(f"MCP RPC error: {resp['error']}")
        return resp["result"]

    def call(self, name: str, arguments: dict[str, Any]) -> Any:
        res = self._rpc("tools/call", {"name": name, "arguments": arguments})
        if res.get("isError"):
            raise RuntimeError(f"MCP tool {name} failed: {res}")
        for item in res.get("content", []):
            if item.get("type") == "text":
                txt = item["text"]
                return json.loads(txt) if txt.startswith("{") else txt
        return res

    def close(self) -> None:
        self.proc.terminate()


def fit_and_scale(
    in_path: pathlib.Path,
    out_path: pathlib.Path,
    cli_path: str,
    padding_pct: float,
    target_mp: float,
    artboard_index: int = 0,
) -> dict[str, Any]:
    mc = McpClient(cli_path)
    try:
        mc.call("open_file", {"path": str(in_path)})
        mc.call("command_run", {"id": "artboard.fitToArt", "params": {"index": artboard_index}})
        doc = mc.call("doc_inspect", {"depth": 0})
        ab = doc["artboards"][artboard_index]

        w0 = float(ab["width"])
        h0 = float(ab["height"])
        pad = round(min(w0, h0) * (padding_pct / 100.0), 2) if padding_pct > 0 else 0.0

        dx = -float(ab["x"]) + pad
        dy = -float(ab["y"]) + pad
        if abs(dx) > 1e-4 or abs(dy) > 1e-4:
            mc.call("command_run", {"id": "select.all", "params": {}})
            mc.call("transform", {"dx": dx, "dy": dy})

        w_padded = round(w0 + 2.0 * pad, 2)
        h_padded = round(h0 + 2.0 * pad, 2)
        mc.call(
            "command_run",
            {
                "id": "artboard.setProps",
                "params": {
                    "index": artboard_index,
                    "x": 0.0,
                    "y": 0.0,
                    "width": w_padded,
                    "height": h_padded,
                    "moveArt": False,
                    "scaleArt": False,
                },
            },
        )

        scale_factor = 1.0
        w_final, h_final = w_padded, h_padded
        if target_mp > 0:
            current_area = w_padded * h_padded
            scale_factor = math.sqrt((target_mp * 1_000_000.0) / current_area)
            w_final = float(round(w_padded * scale_factor))
            h_final = float(round(h_padded * scale_factor))
            mc.call(
                "command_run",
                {
                    "id": "artboard.setProps",
                    "params": {
                        "index": artboard_index,
                        "x": 0.0,
                        "y": 0.0,
                        "width": w_final,
                        "height": h_final,
                        "scaleArt": True,
                        "strokes": True,
                        "corners": True,
                        "patterns": True,
                    },
                },
            )

        mc.call("save_file", {"path": str(out_path)})
        final_mp = round((w_final * h_final) / 1_000_000.0, 3)
        return {
            "ok": True,
            "in": str(in_path),
            "out": str(out_path),
            "artwork_fit_pt": [w0, h0],
            "padding_pt": pad,
            "padded_pt": [w_padded, h_padded],
            "scale_factor": round(scale_factor, 4),
            "final_pt": [w_final, h_final],
            "final_mp": final_mp,
            "aspect_ratio": round(w_final / h_final, 4) if h_final else None,
        }
    finally:
        mc.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fit VectorCraft artboard to design bounds + optional proportional MP scaling."
    )
    parser.add_argument("--in", dest="in_file", required=True, help="Input .vectorcraft path.")
    parser.add_argument("--out", dest="out_file", help="Output .vectorcraft path (default: overwrite input).")
    parser.add_argument(
        "--padding-pct",
        type=float,
        default=6.0,
        help="Proportional margin as percentage of shorter artwork side (default 6.0; use 0 for full-bleed).",
    )
    parser.add_argument(
        "--target-mp",
        type=float,
        default=16.0,
        help="Target canvas area in megapixels preserving aspect ratio (default 16.0; 0 keeps natural size).",
    )
    parser.add_argument("--artboard", type=int, default=0, help="0-based artboard index (default 0).")
    parser.add_argument("--cli-path", default=DEFAULT_CLI, help="Path to vectorcraft-cli.exe.")
    args = parser.parse_args()

    in_path = pathlib.Path(args.in_file).resolve()
    out_path = pathlib.Path(args.out_file).resolve() if args.out_file else in_path
    if not in_path.exists():
        print(json.dumps({"ok": False, "error": f"Input not found: {in_path}"}))
        return 1

    res = fit_and_scale(
        in_path=in_path,
        out_path=out_path,
        cli_path=args.cli_path,
        padding_pct=args.padding_pct,
        target_mp=args.target_mp,
        artboard_index=args.artboard,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
