from __future__ import annotations

import math
from pathlib import Path

import numpy as np


def new_result(step: str, title: str, status: str = "ok", message: str = "") -> dict:
    return {
        "step": step,
        "title": title,
        "status": status,
        "message": message,
        "values": [],
        "tables": [],
        "figures": [],
        "warnings": [],
        "series": {},
    }


def value(name: str, number, unit: str = "", note: str = "") -> dict:
    return {"name": name, "value": number, "unit": unit, "note": note}


def table(title: str, columns, rows) -> dict:
    return {
        "title": title,
        "columns": [str(column) for column in columns],
        "rows": [list(row) for row in rows],
    }


def fmt(number, digits: int = 4) -> str:
    if number is None:
        return "-"
    if isinstance(number, str):
        return number
    if isinstance(number, bool):
        return str(number)
    try:
        x = float(number)
    except (TypeError, ValueError):
        return str(number)
    if not math.isfinite(x):
        return "-"
    if x == 0.0:
        return "0"
    magnitude = abs(x)
    if magnitude < 1e-3 or magnitude >= 1e5:
        return f"{x:.{digits - 1}e}"
    return f"{x:.{digits}g}"


def fmt_with_unit(entry: dict) -> str:
    text = fmt(entry.get("value"))
    unit = entry.get("unit")
    return f"{text} {unit}".strip() if unit else text


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _running_median(values: np.ndarray, window: int) -> np.ndarray:
    if window % 2 == 0:
        window += 1
    half = window // 2
    padded = np.pad(values, half, mode="edge")
    stacked = np.lib.stride_tricks.sliding_window_view(padded, window)
    return np.median(stacked, axis=1)


def outlier_mask(y, window: int = 5, decades: float = 0.6) -> np.ndarray:
    y = np.asarray(y, dtype=float)
    good = np.isfinite(y) & (y > 0.0)
    mask = good.copy()
    if good.sum() < 3:
        return mask

    log_y = np.full(y.size, np.nan)
    log_y[good] = np.log10(y[good])
    filled = np.where(np.isfinite(log_y), log_y, np.nanmedian(log_y))
    running = _running_median(filled, max(3, int(window)))
    mask &= np.abs(log_y - running) <= decades
    return mask
