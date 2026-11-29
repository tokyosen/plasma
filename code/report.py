from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from common import fmt


def _jsonable(obj):
    if isinstance(obj, dict):
        return {str(key): _jsonable(item) for key, item in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(item) for item in obj]
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, np.ndarray):
        return [_jsonable(item) for item in obj.tolist()]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def write_results(path: Path, results: dict, order: list[str]) -> None:
    payload = {
        "steps": order,
        "results": {step: results[step] for step in order if step in results},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_jsonable(payload), indent=2))


def _escape(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def write_summary(path: Path, results: dict, order: list[str]) -> None:
    lines = ["# VESPA plasma analysis", ""]
    lines.append("Results produced by `code/main.py` from the configurations in `code/config/`.")
    lines.append("")

    for step in order:
        result = results.get(step)
        if result is None:
            continue
        lines.append(f"## {_escape(result['title'])}")
        lines.append("")
        if result["status"] != "ok":
            lines.append(f"**Status:** {result['status']} - {_escape(result.get('message', ''))}")
            lines.append("")
            for warning in result.get("warnings", []):
                lines.append(f"- {_escape(warning)}")
            lines.append("")
            continue

        if result["values"]:
            lines.append("| quantity | value | unit | note |")
            lines.append("|---|---|---|---|")
            for entry in result["values"]:
                lines.append(
                    "| {} | {} | {} | {} |".format(
                        _escape(entry["name"]),
                        fmt(entry["value"]),
                        _escape(entry.get("unit", "")),
                        _escape(entry.get("note", "")),
                    )
                )
            lines.append("")

        for block in result["tables"]:
            lines.append(f"**{_escape(block['title'])}**")
            lines.append("")
            lines.append("| " + " | ".join(_escape(column) for column in block["columns"]) + " |")
            lines.append("|" + "---|" * len(block["columns"]))
            for row in block["rows"]:
                lines.append("| " + " | ".join(_escape(fmt(cell)) for cell in row) + " |")
            lines.append("")

        figures = result.get("figures", [])
        if figures:
            for figure in figures:
                relative = Path(figure).resolve().relative_to(path.parent.resolve())
                lines.append(f"![{_escape(Path(figure).stem)}]({relative.as_posix()})")
                lines.append("")
                root_relative = relative.with_suffix(".root")
                if (path.parent / root_relative).exists():
                    lines.append(f"[ROOT canvas]({root_relative.as_posix()})")
                    lines.append("")

        warnings = result.get("warnings", [])
        if warnings:
            lines.append("**Warnings**")
            lines.append("")
            for warning in warnings:
                lines.append(f"- {_escape(warning)}")
            lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n")


def print_results(results: dict, order: list[str]) -> None:
    for step in order:
        result = results.get(step)
        if result is None:
            continue
        print()
        print(f"=== {result['title']} ===")
        if result["status"] != "ok":
            print(f"  [{result['status']}] {result.get('message', '')}")
            for warning in result.get("warnings", []):
                print(f"  ! {warning}")
            continue

        width = max((len(entry["name"]) for entry in result["values"]), default=0)
        for entry in result["values"]:
            text = fmt(entry["value"])
            unit = entry.get("unit", "")
            line = f"  {entry['name']:<{width}}  {text:>13}"
            if unit:
                line += f" {unit}"
            if entry.get("note"):
                line += f"   ({entry['note']})"
            print(line)
        for warning in result.get("warnings", []):
            print(f"  ! {warning}")
        for figure in result.get("figures", []):
            print(f"  figure: {figure}")
