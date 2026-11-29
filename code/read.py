from __future__ import annotations

import csv
import math
import re
from pathlib import Path

from openpyxl import load_workbook

_NUMBER = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")
_BROKEN_EXPONENT = re.compile(r"^([+-]?)(\d+\.?\d*)-(\d+)$")
_QUANTITY = re.compile(
    r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*([a-zA-Z/%µμ]*)$"
)


def _norm(raw) -> str:
    return re.sub(r"[^a-z0-9]", "", str(raw).lower())


def _cell(rows, row_index: int, column_index: int):
    if row_index < 0 or row_index >= len(rows):
        return None
    return _at(rows[row_index], column_index)


def _at(row, column_index: int):
    if column_index < 0 or column_index >= len(row):
        return None
    return row[column_index]


def load_rows(path: Path, sheet: str | None = None) -> list[list]:
    if path.suffix.lower() in (".csv", ".txt", ".dat", ".tsv"):
        return _load_text_rows(path)
    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        worksheet = workbook[sheet] if sheet else workbook[workbook.sheetnames[0]]
        return [list(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()


def _load_text_rows(path: Path) -> list[list]:
    text = path.read_text(errors="replace")
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        rows = [list(row) for row in csv.reader(text.splitlines(), dialect)]
    except csv.Error:
        rows = [line.split() for line in text.splitlines()]
    return [row for row in rows if any(str(cell).strip() for cell in row)]


def parse_number(raw):
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        number = float(raw)
        return number if math.isfinite(number) else None
    text = str(raw).strip().replace("−", "-").replace("µ", "u")
    if not text:
        return None
    text = text.replace(" ", "").replace("μ", "u")
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    if _NUMBER.match(text):
        return float(text)
    broken = _BROKEN_EXPONENT.match(text)
    if broken:
        return float(f"{broken.group(1)}{broken.group(2)}e-{broken.group(3)}")
    return None


def parse_quantity(raw):
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return (parse_number(raw), "")
    text = str(raw).strip().replace("−", "-").replace("µ", "u")
    text = text.replace("μ", "u")
    match = _QUANTITY.match(text.replace(" ", ""))
    if match is None:
        number = parse_number(text)
        return (number, "") if number is not None else None
    number = parse_number(match.group(1))
    if number is None:
        return None
    return number, match.group(2).lower()


def _to_microseconds(number: float, unit: str) -> float | None:
    if unit in ("", "us"):
        return number
    if unit == "ms":
        return number * 1e3
    if unit == "ns":
        return number * 1e-3
    if unit == "s":
        return number * 1e6
    return None


def _to_centimetres(number: float, unit: str) -> float | None:
    if unit in ("", "cm"):
        return number
    if unit == "mm":
        return number / 10.0
    if unit == "m":
        return number * 100.0
    return None


def _to_volts(number: float, unit: str) -> float:
    if unit == "mv":
        return number / 1e3
    if unit == "kv":
        return number * 1e3
    return number


def _to_ma(number: float, unit: str, dominant: str) -> tuple[float, bool]:
    unit = unit or dominant
    if unit == "ma":
        return number, False
    if unit == "a":
        if dominant == "ma" and number < 100.0:
            return number, True
        return number * 1e3, False
    if unit in ("ua", "microamp", "microamps"):
        return number / 1e3, False
    return number, False


def _select_block(labels: list[str], block) -> int:
    if block is None:
        return 0
    if isinstance(block, int):
        return block
    key = _norm(block).replace("switch", "")
    if key in ("off", "of"):
        key = "of"
    for index, label in enumerate(labels):
        candidate = label.replace("switch", "")
        if candidate == key or candidate.startswith(key):
            return index
    raise ValueError(f"block {block!r} not found (available: {labels})")


def read_vacuum(path: Path, sheet: str | None = None, block=None) -> dict:
    rows = load_rows(path, sheet)
    header = None
    for index, row in enumerate(rows):
        names = [_norm(cell) for cell in row]
        has_time = any(name.startswith("time") for name in names)
        has_pressure = any(name.startswith(("pressure", "presure")) for name in names)
        if has_time and has_pressure:
            header = index
            break
    if header is None:
        raise ValueError(f"{path.name}: no time/pressure header row found")

    header_row = rows[header]
    names = [_norm(cell) for cell in header_row]
    time_columns = [index for index, name in enumerate(names) if name.startswith("time")]
    pressure_columns = [
        index
        for index, name in enumerate(names)
        if name.startswith(("pressure", "presure"))
    ]
    pairs = []
    for time_column in time_columns:
        pressure_column = next(
            (column for column in pressure_columns if column > time_column), None
        )
        if pressure_column is not None:
            pairs.append((time_column, pressure_column))
    if not pairs:
        raise ValueError(f"{path.name}: no time/pressure column pair found")

    labels = []
    if header > 0:
        group_row = rows[header - 1]
        labels = [_norm(_at(group_row, time_column)) for time_column, _ in pairs]
    selected = _select_block(labels, block)
    time_column, pressure_column = pairs[selected]

    times: list[float] = []
    pressures: list[float] = []
    for row in rows[header + 1:]:
        time_value = parse_number(_at(row, time_column))
        pressure_value = parse_number(_at(row, pressure_column))
        if time_value is None or pressure_value is None:
            continue
        times.append(time_value)
        pressures.append(pressure_value)
    return {"time_s": times, "pressure_mbar": pressures, "block": labels[selected] if labels else ""}


def read_filament(path: Path, sheet: str | None = None, series: str = "ramp_up") -> dict:
    rows = load_rows(path, sheet)
    target = "vrampup" if series == "ramp_up" else "vrampdone"
    header = None
    voltage_column = None
    for index, row in enumerate(rows):
        for column, cell in enumerate(row):
            if _norm(cell) == target:
                header = index
                voltage_column = column
                break
        if header is not None:
            break
    if header is None or voltage_column is None:
        raise ValueError(f"{path.name}: series {series!r} not found")

    current_column = None
    for column in range(voltage_column + 1, len(rows[header])):
        if _norm(_cell(rows, header, column)) == "a":
            current_column = column
            break
    if current_column is None:
        raise ValueError(f"{path.name}: current column for {series!r} not found")

    voltages: list[float] = []
    currents: list[float] = []
    for row_index in range(header + 1, len(rows)):
        voltage = parse_number(_cell(rows, row_index, voltage_column))
        current = parse_number(_cell(rows, row_index, current_column))
        if voltage is None or current is None:
            continue
        voltages.append(voltage)
        currents.append(current)
    return {"voltage_v": voltages, "current_a": currents}


def read_discharge_blocks(path: Path, sheet: str | None = None) -> list[dict]:
    rows = load_rows(path, sheet)
    if not rows:
        raise ValueError(f"{path.name}: empty sheet")

    blocks: list[dict] = []
    for column, cell in enumerate(rows[0]):
        if _norm(cell) not in ("pressure", "presure"):
            continue
        pressure = parse_number(_cell(rows, 0, column + 1))
        if pressure is None:
            continue

        header_row = None
        for row_index in range(1, min(6, len(rows))):
            if _norm(_cell(rows, row_index, column)).startswith("current"):
                header_row = row_index
                break
        if header_row is None:
            continue
        if not _norm(_cell(rows, header_row, column + 1)).startswith("voltage"):
            continue

        filament_current = None
        filament_voltage = None
        width = max(len(row) for row in rows)
        for index in range(column + 2, min(column + 8, width)):
            label = _norm(_cell(rows, 0, index))
            quantity = parse_quantity(_cell(rows, 0, index + 1))
            if quantity is None:
                continue
            if label.startswith("currentforf"):
                filament_current = quantity[0] * (1e-3 if quantity[1] == "ma" else 1.0)
            elif label.startswith("voltage"):
                filament_voltage = _to_volts(quantity[0], quantity[1])

        raw_pairs: list[tuple[float, str, float, str]] = []
        blanks = 0
        row_index = header_row + 1
        while row_index < len(rows):
            current_cell = _cell(rows, row_index, column)
            voltage_cell = _cell(rows, row_index, column + 1)
            if current_cell is None and voltage_cell is None:
                blanks += 1
                if blanks >= 2:
                    break
                row_index += 1
                continue
            blanks = 0
            current = parse_quantity(current_cell)
            voltage = parse_quantity(voltage_cell)
            if current is not None and voltage is not None:
                raw_pairs.append((current[0], current[1], voltage[0], voltage[1]))
            row_index += 1

        if not raw_pairs:
            continue

        units = [pair[1] for pair in raw_pairs]
        dominant = "ma" if units.count("ma") >= units.count("a") else "a"
        warnings: list[str] = []
        currents_ma: list[float] = []
        voltages_v: list[float] = []
        for current_value, current_unit, voltage_value, voltage_unit in raw_pairs:
            current_ma, corrected = _to_ma(current_value, current_unit, dominant)
            if corrected:
                warnings.append(
                    f"{pressure:g} mbar: current {current_value:g} labelled 'A', read as {current_value:g} mA"
                )
            currents_ma.append(current_ma)
            voltages_v.append(_to_volts(voltage_value, voltage_unit))

        label_parts = [f"p = {pressure:g} mbar"]
        if filament_current is not None:
            label_parts.append(f"I_{{f}} = {filament_current:g} A")
        blocks.append(
            {
                "label": ", ".join(label_parts),
                "pressure_mbar": pressure,
                "filament_current_a": filament_current,
                "filament_voltage_v": filament_voltage,
                "voltage_v": voltages_v,
                "current_ma": currents_ma,
                "warnings": warnings,
            }
        )
    if not blocks:
        raise ValueError(f"{path.name}: no discharge blocks found")
    return blocks


def read_paschen_dc(path: Path, sheet: str | None = None) -> dict:
    rows = load_rows(path, sheet)
    header = None
    pressure_column = None
    voltage_column = None
    for index, row in enumerate(rows):
        names = [_norm(cell) for cell in row]
        pressure_index = next(
            (c for c, name in enumerate(names) if name.startswith(("pressure", "presure"))),
            None,
        )
        voltage_index = next(
            (c for c, name in enumerate(names) if name.startswith("voltage")), None
        )
        if pressure_index is not None and voltage_index is not None:
            header = index
            pressure_column = pressure_index
            voltage_column = voltage_index
            break
    if header is None:
        raise ValueError(f"{path.name}: Paschen table not found")

    filament_current = None
    filament_voltage = None
    for row in rows[:header]:
        for cell in row:
            if not isinstance(cell, str):
                continue
            current = re.search(r"current\s*([\d.]+)\s*a", cell, re.IGNORECASE)
            voltage = re.search(r"voltage\s*([\d.]+)", cell, re.IGNORECASE)
            if current:
                filament_current = float(current.group(1))
            if voltage:
                filament_voltage = float(voltage.group(1))

    pressures: list[float] = []
    voltages: list[float] = []
    for row_index in range(header + 1, len(rows)):
        pressure = parse_number(_cell(rows, row_index, pressure_column))
        voltage = parse_number(_cell(rows, row_index, voltage_column))
        if pressure is None or voltage is None:
            continue
        pressures.append(pressure)
        voltages.append(voltage)
    return {
        "pressure_mbar": pressures,
        "voltage_v": voltages,
        "filament_current_a": filament_current,
        "filament_voltage_v": filament_voltage,
    }


def read_resonance(path: Path, sheet: str | None = None) -> dict:
    rows = load_rows(path, sheet)
    pressure = None
    for cell in rows[0]:
        if isinstance(cell, str) and ":" in cell and "res" in _norm(cell):
            pressure = parse_number(cell.split(":")[-1])

    header = None
    frequency_column = None
    voltage_column = None
    for index, row in enumerate(rows):
        names = [_norm(cell) for cell in row]
        frequency_index = next(
            (c for c, name in enumerate(names) if name.startswith(("frequncy", "frequency", "freq"))),
            None,
        )
        voltage_index = next(
            (c for c, name in enumerate(names) if name.startswith("peakpeak")), None
        )
        if frequency_index is not None and voltage_index is not None:
            header = index
            frequency_column = frequency_index
            voltage_column = voltage_index
            break
    if header is None:
        raise ValueError(f"{path.name}: resonance table not found")

    frequencies: list[float] = []
    voltages: list[float] = []
    for row_index in range(header + 1, len(rows)):
        frequency = parse_number(_cell(rows, row_index, frequency_column))
        voltage = parse_number(_cell(rows, row_index, voltage_column))
        if frequency is None or voltage is None:
            continue
        frequencies.append(frequency)
        voltages.append(voltage)
    return {"frequency_mhz": frequencies, "voltage_vpp": voltages, "pressure_mbar": pressure}


def read_rf_paschen(path: Path, sheet: str | None = None) -> dict:
    rows = load_rows(path, sheet)
    header = None
    voltage_column = None
    pressure_column = None
    for index, row in enumerate(rows):
        names = [_norm(cell) for cell in row]
        voltage_index = next(
            (c for c, name in enumerate(names) if name.startswith("peakpeak")), None
        )
        pressure_index = next(
            (c for c, name in enumerate(names) if name.startswith(("presure", "pressure"))),
            None,
        )
        if voltage_index is not None and pressure_index is not None:
            header = index
            voltage_column = voltage_index
            pressure_column = pressure_index
            break
    if header is None:
        raise ValueError(f"{path.name}: RF Paschen table not found")

    pressures: list[float] = []
    voltages: list[float] = []
    for row_index in range(header + 1, len(rows)):
        voltage = parse_number(_cell(rows, row_index, voltage_column))
        pressure = parse_number(_cell(rows, row_index, pressure_column))
        if pressure is None or voltage is None:
            continue
        pressures.append(pressure)
        voltages.append(voltage)
    return {"pressure_mbar": pressures, "voltage_vpp": voltages}


def read_ion_acoustic(path: Path, sheet: str | None = None) -> dict:
    rows = load_rows(path, sheet)
    pressure = parse_number(_cell(rows, 0, 1))

    rf_voltage = None
    rf_current = None
    rf_cell = _cell(rows, 0, 2)
    if isinstance(rf_cell, str):
        voltage = re.search(r"([\d.]+)\s*v", rf_cell, re.IGNORECASE)
        current = re.search(r"([\d.]+)\s*a", rf_cell, re.IGNORECASE)
        if voltage:
            rf_voltage = float(voltage.group(1))
        if current:
            rf_current = float(current.group(1))

    filament_current = None
    filament_voltage = None
    filament_cell = _cell(rows, 0, 4)
    if isinstance(filament_cell, str):
        current = re.search(r"([\d.]+)\s*a", filament_cell, re.IGNORECASE)
        voltage = re.search(r"([\d.]+)\s*v", filament_cell, re.IGNORECASE)
        if current:
            filament_current = float(current.group(1))
        if voltage:
            filament_voltage = float(voltage.group(1))

    phase_distance: list[float] = []
    phase_time: list[float] = []
    amplitude_distance: list[float] = []
    amplitude_voltage: list[float] = []
    for row in rows:
        distance = parse_quantity(_at(row, 5))
        time = parse_quantity(_at(row, 6))
        if distance is not None and time is not None:
            distance_cm = _to_centimetres(distance[0], distance[1])
            time_us = _to_microseconds(time[0], time[1])
            if distance_cm is not None and time_us is not None:
                phase_distance.append(distance_cm)
                phase_time.append(time_us)

        amplitude_x = parse_quantity(_at(row, 8))
        amplitude_y = parse_quantity(_at(row, 9))
        if amplitude_x is not None and amplitude_y is not None:
            x_cm = _to_centimetres(amplitude_x[0], amplitude_x[1])
            if x_cm is not None:
                amplitude_distance.append(x_cm)
                amplitude_voltage.append(amplitude_y[0])

    return {
        "pressure_mbar": pressure,
        "rf_voltage_v": rf_voltage,
        "rf_current_a": rf_current,
        "filament_current_a": filament_current,
        "filament_voltage_v": filament_voltage,
        "phase_distance_cm": phase_distance,
        "phase_time_us": phase_time,
        "amplitude_distance_cm": amplitude_distance,
        "amplitude_voltage_vpp": amplitude_voltage,
    }
