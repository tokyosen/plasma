from __future__ import annotations

import json
import math

import numpy as np

import plotting
import read
from common import ensure_dir, new_result, table, value

STEP = "C"
TITLE = "C) DC discharge characteristics and Paschen curve"

BOLTZMANN_EV = 8.617333262e-5


def _current_at(voltage, current, target):
    voltage = np.asarray(voltage, dtype=float)
    current = np.asarray(current, dtype=float)
    order = np.argsort(voltage)
    voltage = voltage[order]
    current = current[order]
    if target < voltage.min() or target > voltage.max():
        return None
    return float(np.interp(target, voltage, current))


def _ignition_voltage(voltage, current, threshold):
    voltage = np.asarray(voltage, dtype=float)
    current = np.asarray(current, dtype=float)
    above = np.where(current >= threshold)[0]
    if above.size == 0:
        return None
    index = int(above[0])
    if index == 0:
        return float(voltage[0])
    low_current = current[index - 1]
    high_current = current[index]
    if low_current <= 0.0 or high_current <= low_current or threshold <= 0.0:
        return float(voltage[index])
    fraction = (math.log(threshold) - math.log(low_current)) / (
        math.log(high_current) - math.log(low_current)
    )
    return float(voltage[index - 1] + fraction * (voltage[index] - voltage[index - 1]))


def _richardson_current(temperature, area, coefficient, work_function):
    temperature = np.asarray(temperature, dtype=float)
    density = coefficient * temperature**2 * np.exp(
        -work_function / (BOLTZMANN_EV * temperature)
    )
    return density * area * 1e3


def _temperature_curve(cfg, root, prior, result):
    curve = (prior.get("B") or {}).get("series", {}).get("filament_curve")
    if curve:
        return curve
    relative = cfg["analysis"].get("temperature_curve")
    if not relative:
        return None
    path = root / relative
    if not path.exists():
        result["warnings"].append(
            f"filament temperature curve not found: {relative}; run step B first"
        )
        return None
    return json.loads(path.read_text())


def _select(blocks, key, target, tolerance, relative):
    selected = []
    for block in blocks:
        here = block.get(key)
        if here is None:
            continue
        if relative:
            if abs(here - target) <= tolerance * abs(target):
                selected.append(block)
        else:
            if abs(here - target) <= tolerance:
                selected.append(block)
    return selected


def _plot_curves(blocks, path, title, colour_offset=0):
    canvas = plotting.canvas(f"c_{path.stem}")
    canvas.SetLogy(1)
    graphs = []
    labels = []
    currents = []
    voltages = []
    for index, block in enumerate(blocks):
        voltage = [float(item) for item in block["voltage_v"]]
        current = [float(item) for item in block["current_ma"]]
        currents.extend(current)
        voltages.extend(voltage)
        graphs.append(
            plotting.graph(
                voltage,
                current,
                color=plotting.PALETTE[(index + colour_offset) % len(plotting.PALETTE)],
                marker=plotting.MARKERS[index % len(plotting.MARKERS)],
                line=True,
                name=f"curve_{index}",
            )
        )
        labels.append(block["label"])
    first = graphs[0]
    first.SetTitle(f"{title};discharge voltage [V];discharge current [mA]")
    plotting.set_range(
        first,
        min(voltages) - 1.0,
        max(voltages) + 1.0,
        max(0.1, min(currents) * 0.7),
        max(currents) * 1.5,
    )
    first.Draw("APL")
    for graph_ in graphs[1:]:
        graph_.Draw("PL SAME")
    legend = plotting.legend(
        [(graph_, label, "PL") for graph_, label in zip(graphs, labels)],
        x1=0.44,
        y2=0.31,
    )
    legend.Draw()
    return plotting.save(canvas, path)


def _curve_summary(blocks, discharge_voltage):
    rows = []
    for block in blocks:
        current = _current_at(block["voltage_v"], block["current_ma"], discharge_voltage)
        ignition = _ignition_voltage(
            block["voltage_v"], block["current_ma"], block.get("ignition_threshold", 50.0)
        )
        rows.append(
            [
                block["pressure_mbar"],
                block["filament_current_a"],
                block["filament_voltage_v"],
                len(block["voltage_v"]),
                current,
                ignition,
            ]
        )
    return rows


def _plot_paschen(settings, cfg, root, output, result):
    data = read.read_paschen_dc(root / settings["file"], settings.get("sheet"))
    pressure = np.asarray(data["pressure_mbar"], dtype=float)
    voltage = np.asarray(data["voltage_v"], dtype=float)
    order = np.argsort(pressure)
    pressure = pressure[order]
    voltage = voltage[order]
    if pressure.size < 4:
        raise RuntimeError("DC Paschen table has fewer than four points")

    index = int(np.argmin(voltage))
    minimum_pressure = float(pressure[index])
    minimum_voltage = float(voltage[index])

    result["values"].extend(
        [
            value("Paschen minimum pressure", minimum_pressure, "mbar"),
            value("Paschen minimum voltage", minimum_voltage, "V"),
            value("Paschen points", int(pressure.size), ""),
            value("filament current (Paschen run)", data["filament_current_a"], "A"),
            value("filament voltage (Paschen run)", data["filament_voltage_v"], "V"),
        ]
    )

    canvas = plotting.canvas("c_paschen_dc")
    canvas.SetLogx(1)
    curve = plotting.graph(
        pressure,
        voltage,
        title="DC Paschen curve;argon pressure [mbar];breakdown voltage [V]",
        color=plotting.PALETTE[0],
        line=True,
        name="paschen_dc",
    )
    plotting.set_range(
        curve,
        None,
        None,
        float(np.min(voltage)) - 1.5,
        float(np.max(voltage)) + 2.5,
    )
    curve.Draw("APL")
    star = plotting.marker_at(minimum_pressure, minimum_voltage, color=plotting.PALETTE[1], marker=29, size=2.2)
    star.Draw("P SAME")
    guide = plotting.line(
        minimum_pressure,
        float(np.min(voltage)) - 1.5,
        minimum_pressure,
        minimum_voltage,
        color=plotting.PALETTE[1],
        style=3,
    )
    guide.Draw()

    theory = settings.get("theory", {})
    gap = settings.get("gap_m")
    if theory.get("enabled"):
        if not gap:
            result["warnings"].append(
                "paschen.theory.enabled but paschen.gap_m is null; theoretical curve not drawn"
            )
        else:
            pd = pressure * 100.0 * float(gap)
            coefficient_a = float(theory["A_per_m_pa"])
            coefficient_b = float(theory["B_v_per_m_pa"])
            gamma = float(theory["gamma"])
            denominator = np.log(coefficient_a * pd) - np.log(np.log(1.0 + 1.0 / gamma))
            with np.errstate(divide="ignore", invalid="ignore"):
                theory_curve = coefficient_b * pd / denominator
            valid = np.isfinite(theory_curve) & (theory_curve > 0.0)
            theory_graph = plotting.graph(
                pressure[valid],
                theory_curve[valid],
                color=plotting.PALETTE[2],
                line=True,
                name="paschen_theory",
            )
            theory_graph.Draw("L SAME")

    legend = plotting.legend(
        [(curve, "measured", "PL"), (star, "minimum", "P")],
        x1=0.17,
        y2=0.86,
    )
    legend.Draw()
    note = plotting.note(
        [
            f"p_min = {minimum_pressure:.2e} mbar",
            f"V_min = {minimum_voltage:.1f} V",
        ],
        position="lower left",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "C4_paschen_dc.png"))
    result["tables"].append(
        table(
            "DC Paschen curve",
            ["p [mbar]", "V breakdown [V]"],
            zip(pressure.tolist(), voltage.tolist()),
        )
    )
    result["series"]["paschen"] = {
        "pressure_mbar": pressure.tolist(),
        "voltage_v": voltage.tolist(),
        "minimum_pressure_mbar": minimum_pressure,
        "minimum_voltage_v": minimum_voltage,
    }


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    output = ensure_dir(root / cfg["output"])
    data = read.read_discharge_blocks(root / cfg["data"]["file"], cfg["data"].get("sheet"))

    analysis = cfg["analysis"]
    discharge_voltage = float(cfg["parameters"]["discharge_voltage_v"])
    threshold = float(analysis.get("ignition_current_ma", 50.0))
    for block in data:
        block["ignition_threshold"] = threshold
        result["warnings"].extend(block.get("warnings", []))

    filament_scan_cfg = analysis["filament_scan"]
    filament_blocks = _select(
        data,
        "pressure_mbar",
        float(filament_scan_cfg["pressure_mbar"]),
        float(filament_scan_cfg.get("relative_tolerance", 0.15)),
        relative=True,
    )
    filament_blocks.sort(key=lambda block: block["filament_current_a"] or 0.0)

    pressure_scan_cfg = analysis["pressure_scan"]
    pressure_blocks = _select(
        data,
        "filament_current_a",
        float(pressure_scan_cfg["filament_current_a"]),
        float(pressure_scan_cfg.get("absolute_tolerance_a", 0.05)),
        relative=False,
    )
    excluded_pressures = pressure_scan_cfg.get("exclude_pressures_mbar", [])
    if excluded_pressures:
        pressure_blocks = [
            block
            for block in pressure_blocks
            if not any(
                abs(block["pressure_mbar"] - float(pressure))
                <= 0.01 * abs(float(pressure))
                for pressure in excluded_pressures
            )
        ]
    pressure_blocks.sort(key=lambda block: block["pressure_mbar"])

    if len(filament_blocks) < 2:
        result["warnings"].append("fewer than two curves in the filament-current scan")
    if len(pressure_blocks) < 2:
        result["warnings"].append("fewer than two curves in the pressure scan")

    result["values"].extend(
        [
            value("discharge curves parsed", len(data), ""),
            value("discharge voltage for comparison", discharge_voltage, "V"),
            value("ignition current threshold", threshold, "mA"),
            value("filament scan pressure", float(filament_scan_cfg["pressure_mbar"]), "mbar"),
            value("filament scan curves", len(filament_blocks), ""),
            value("pressure scan filament current", float(pressure_scan_cfg["filament_current_a"]), "A"),
            value("pressure scan curves", len(pressure_blocks), ""),
        ]
    )

    result["tables"].append(
        table(
            "Discharge curves",
            ["p [mbar]", "I_f [A]", "V_f [V]", "points", f"I at {discharge_voltage:g} V [mA]", "ignition [V]"],
            _curve_summary(data, discharge_voltage),
        )
    )

    if filament_blocks:
        result["figures"].append(
            _plot_curves(
                filament_blocks,
                output / "C1_filament_current_curves.png",
                "Discharge characteristics at fixed pressure, varying filament current",
            )
        )
    if pressure_blocks:
        result["figures"].append(
            _plot_curves(
                pressure_blocks,
                output / "C2_pressure_curves.png",
                "Discharge characteristics at fixed filament current, varying pressure",
                2,
            )
        )

    curve = _temperature_curve(cfg, root, prior, result)
    richardson_rows = []
    if curve is None:
        result["warnings"].append("Richardson comparison skipped: no filament temperature curve")
    else:
        curve_current = np.asarray(curve["current_a"], dtype=float)
        curve_temperature = np.asarray(curve["temperature_k"], dtype=float)
        area = math.pi * float(cfg["parameters"]["filament_diameter_m"]) * float(
            cfg["parameters"]["filament_length_m"]
        )
        coefficient = float(cfg["parameters"]["richardson_coefficient_a_m2_k2"])
        work_function = float(cfg["parameters"]["work_function_ev"])

        for block in filament_blocks:
            filament_current = block["filament_current_a"]
            temperature = float(np.interp(filament_current, curve_current, curve_temperature))
            measured = _current_at(block["voltage_v"], block["current_ma"], discharge_voltage)
            predicted = float(
                _richardson_current(temperature, area, coefficient, work_function)
            )
            ratio = None if not measured else predicted / measured
            richardson_rows.append(
                [filament_current, temperature, measured, predicted, ratio]
            )

        result["values"].extend(
            [
                value("emitting area", area * 1e4, "cm2"),
                value("Richardson coefficient", coefficient, "A m-2 K-2"),
                value("work function", work_function, "eV"),
            ]
        )
        result["tables"].append(
            table(
                "Richardson-law comparison",
                ["I_f [A]", "T [K]", f"I measured at {discharge_voltage:g} V [mA]", "I Richardson [mA]", "ratio"],
                richardson_rows,
            )
        )

        if richardson_rows:
            filaments = np.array([row[0] for row in richardson_rows], dtype=float)
            measured_values = np.array([row[2] or np.nan for row in richardson_rows], dtype=float)
            grid = np.linspace(filaments.min() - 0.05, filaments.max() + 0.05, 200)
            temperatures = np.interp(grid, curve_current, curve_temperature)
            predicted_values = _richardson_current(
                temperatures, area, coefficient, work_function
            )

            canvas = plotting.canvas("c_richardson")
            canvas.SetLogy(1)
            measured_graph = plotting.graph(
                filaments,
                measured_values,
                title=f"Thermionic emission against the measured discharge current;filament current [A];discharge current at {discharge_voltage:g} V [mA]",
                color=plotting.PALETTE[0],
                marker=20,
                line=False,
                name="richardson_measured",
            )
            measured_graph.Draw("AP")
            model_graph = plotting.graph(
                grid,
                predicted_values,
                color=plotting.PALETTE[1],
                line=True,
                name="richardson_model",
            )
            model_graph.Draw("L SAME")
            all_values = np.concatenate([measured_values[np.isfinite(measured_values)], predicted_values])
            plotting.set_range(
                measured_graph,
                filaments.min() - 0.06,
                filaments.max() + 0.06,
                float(np.min(all_values)) * 0.7,
                float(np.max(all_values)) * 1.6,
            )
            legend = plotting.legend(
                [(measured_graph, "measured", "P"), (model_graph, "Richardson", "L")],
                x1=0.60,
                y2=0.86,
            )
            legend.Draw()
            ratios = [row[4] for row in richardson_rows if row[4] is not None]
            if ratios:
                note = plotting.note(
                    [f"I_R/I_meas = {min(ratios):.3f} - {max(ratios):.3f}"],
                    position="lower right",
                )
                note.Draw()
            result["figures"].append(
                plotting.save(canvas, output / "C3_richardson.png")
            )
        result["series"]["richardson"] = richardson_rows

    _plot_paschen(cfg["paschen"], cfg, root, output, result)

    result["series"]["blocks"] = [
        {
            "pressure_mbar": block["pressure_mbar"],
            "filament_current_a": block["filament_current_a"],
            "filament_voltage_v": block["filament_voltage_v"],
            "voltage_v": block["voltage_v"],
            "current_ma": block["current_ma"],
        }
        for block in data
    ]
    return result
