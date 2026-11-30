from __future__ import annotations

import numpy as np

import fitting
import plotting
import read
from common import ensure_dir, new_result, table, value

STEP = "D"
TITLE = "D) RF discharge - resonance curve and RF Paschen curve"


def _half_level_width(frequency, voltage, peak_index):
    baseline = float(np.min(voltage))
    level = baseline + 0.5 * (float(voltage[peak_index]) - baseline)
    left = None
    right = None
    for index in range(peak_index, 0, -1):
        if voltage[index - 1] <= level <= voltage[index]:
            span = voltage[index] - voltage[index - 1]
            if span != 0.0:
                left = frequency[index - 1] + (level - voltage[index - 1]) * (
                    frequency[index] - frequency[index - 1]
                ) / span
            break
    for index in range(peak_index, len(voltage) - 1):
        if voltage[index + 1] <= level <= voltage[index]:
            span = voltage[index] - voltage[index + 1]
            if span != 0.0:
                right = frequency[index + 1] + (level - voltage[index + 1]) * (
                    frequency[index] - frequency[index + 1]
                ) / span
            break
    if left is None or right is None:
        return None
    return float(right - left)


def _resonance(settings, root, output, result):
    data = read.read_resonance(root / settings["file"], settings.get("sheet"))
    frequency = np.asarray(data["frequency_mhz"], dtype=float)
    voltage = np.asarray(data["voltage_vpp"], dtype=float)
    order = np.argsort(frequency)
    frequency = frequency[order]
    voltage = voltage[order]
    if frequency.size < 5:
        raise RuntimeError("resonance curve has fewer than five points")

    peak_index = int(np.argmax(voltage))
    centre = float(frequency[peak_index])
    width = _half_level_width(frequency, voltage, peak_index)
    fit_curve = None
    try:
        fit = fitting.lorentzian(frequency, voltage)
        centre = fit.value("centre")
        width = fit.value("width")
        fit_curve = fit
    except fitting.FitError as exc:
        result["warnings"].append(f"Lorentzian fit failed ({exc}); using half-maximum estimate")

    quality = None if not width or width <= 0.0 else centre / width
    result["values"].extend(
        [
            value("pressure of the resonance run", data["pressure_mbar"], "mbar"),
            value("resonance frequency", centre, "MHz"),
            value("resonance FWHM", width, "MHz"),
            value("quality factor Q", quality, ""),
            value("peak-to-peak voltage at resonance", float(np.max(voltage)), "V"),
        ]
    )
    if fit_curve is not None:
        result["values"].append(value("Lorentzian fit R2", fit_curve.r2, ""))

    canvas = plotting.canvas("c_resonance")
    measured = plotting.graph(
        frequency,
        voltage,
        title="RF electrode circuit resonance;frequency [MHz];peak-to-peak voltage [V]",
        color=plotting.PALETTE[0],
        line=False,
        name="resonance_measured",
    )
    plotting.set_range(
        measured,
        float(np.min(frequency)) - 0.1,
        float(np.max(frequency)) + 0.1,
        float(np.min(voltage)) * 0.9,
        float(np.max(voltage)) * 1.08,
    )
    measured.Draw("AP")
    if fit_curve is not None:
        fit_curve.function.SetLineColor(plotting.PALETTE[1])
        fit_curve.function.SetLineWidth(2)
        fit_curve.function.Draw("SAME")

    baseline = float(np.min(voltage))
    level = baseline + 0.5 * (float(np.max(voltage)) - baseline)
    if width:
        level_line = plotting.line(
            float(np.min(frequency)),
            level,
            float(np.max(frequency)),
            level,
            color=plotting.MUTED,
            style=3,
        )
        level_line.Draw()
        width_arrow = plotting.arrow(
            centre - width / 2.0,
            level,
            centre + width / 2.0,
            level,
            color=plotting.MUTED,
            size=0.015,
        )
        width_arrow.Draw()
    centre_line = plotting.line(
        centre,
        baseline * 0.95,
        centre,
        float(np.max(voltage)) * 1.05,
        color=plotting.PALETTE[2],
        style=2,
    )
    centre_line.Draw()

    entries = [(measured, "measured", "P")]
    if fit_curve is not None:
        entries.append((fit_curve.function, "Lorentzian fit", "L"))
    legend = plotting.legend(entries, x1=0.17, y2=0.86)
    legend.Draw()
    note = plotting.note(
        [
            f"f0 = {centre:.3f} MHz",
            f"FWHM = {width:.3f} MHz" if width else "",
            f"Q = {quality:.2f}" if quality else "",
        ],
        position="upper right",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "D1_resonance.png"))
    result["tables"].append(
        table(
            "Resonance curve",
            ["f [MHz]", "V pp [V]"],
            zip(frequency.tolist(), voltage.tolist()),
        )
    )
    result["series"]["resonance"] = {
        "frequency_mhz": frequency.tolist(),
        "voltage_vpp": voltage.tolist(),
        "centre_mhz": centre,
        "fwhm_mhz": width,
        "quality": quality,
    }


def _rf_paschen(settings, root, output, result, prior):
    data = read.read_rf_paschen(root / settings["file"], settings.get("sheet"))
    pressure = np.asarray(data["pressure_mbar"], dtype=float)
    gain = float(settings.get("voltage_gain", 1.0))
    voltage = np.asarray(data["voltage_vpp"], dtype=float) * gain / 2.0
    order = np.argsort(pressure)
    pressure = pressure[order]
    voltage = voltage[order]
    if pressure.size < 4:
        raise RuntimeError("RF Paschen curve has fewer than four points")

    index = int(np.argmin(voltage))
    minimum_pressure = float(pressure[index])
    minimum_voltage = float(voltage[index])

    result["values"].extend(
        [
            value("RF Paschen points", int(pressure.size), ""),
            value("RF electrode voltage gain", gain, ""),
            value("RF Paschen minimum pressure", minimum_pressure, "mbar"),
            value("RF Paschen minimum voltage", minimum_voltage, "V", "amplitude"),
        ]
    )

    canvas = plotting.canvas("c_paschen_rf")
    canvas.SetLogx(1)
    curve = plotting.graph(
        pressure,
        voltage,
        title="RF Paschen curve;argon pressure [mbar];breakdown voltage [V]",
        color=plotting.PALETTE[3],
        marker=21,
        line=True,
        name="paschen_rf",
    )
    plotting.set_range(
        curve,
        None,
        None,
        float(np.min(voltage)) * 0.82,
        float(np.max(voltage)) * 1.08,
    )
    curve.Draw("APL")
    star = plotting.marker_at(minimum_pressure, minimum_voltage, color=plotting.PALETTE[1], marker=29, size=2.2)
    star.Draw("P SAME")
    guide = plotting.line(
        minimum_pressure,
        float(np.min(voltage)) * 0.92,
        minimum_pressure,
        minimum_voltage,
        color=plotting.PALETTE[1],
        style=3,
    )
    guide.Draw()
    legend = plotting.legend(
        [(curve, "measured", "PL"), (star, "minimum", "P")],
        x1=0.62,
        y2=0.86,
    )
    legend.Draw()
    note = plotting.note(
        [
            f"p_min = {minimum_pressure:.2e} mbar",
            f"V_min = {minimum_voltage:.2f} V",
        ],
        position="lower left",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "D2_paschen_rf.png"))

    result["tables"].append(
        table(
            "RF Paschen curve",
            ["p [mbar]", "amplitude [V]"],
            zip(pressure.tolist(), voltage.tolist()),
        )
    )
    result["series"]["paschen_rf"] = {
        "pressure_mbar": pressure.tolist(),
        "voltage_amplitude_v": voltage.tolist(),
        "minimum_pressure_mbar": minimum_pressure,
        "minimum_voltage_amplitude_v": minimum_voltage,
    }

    dc_paschen = (prior.get("C") or {}).get("series", {}).get("paschen")
    if dc_paschen is None:
        result["warnings"].append(
            "DC Paschen curve not available; RF and DC curves are not compared"
        )
        return

    dc_pressure = np.asarray(dc_paschen["pressure_mbar"], dtype=float)
    dc_voltage = np.asarray(dc_paschen["voltage_v"], dtype=float)
    dc_minimum_pressure = float(dc_paschen["minimum_pressure_mbar"])

    canvas = plotting.canvas("c_paschen_comparison")
    canvas.SetLogx(1)
    dc_graph = plotting.graph(
        dc_pressure,
        dc_voltage,
        title="DC and RF Paschen curves;argon pressure [mbar];breakdown voltage [V]",
        color=plotting.PALETTE[0],
        marker=20,
        line=True,
        name="paschen_dc",
    )
    plotting.set_range(
        dc_graph,
        float(min(dc_pressure.min(), pressure.min())) * 0.7,
        float(max(dc_pressure.max(), pressure.max())) * 1.3,
        float(min(dc_voltage.min(), voltage.min())) * 0.75,
        float(max(dc_voltage.max(), voltage.max())) * 1.12,
    )
    dc_graph.Draw("APL")
    rf_graph = plotting.graph(
        pressure,
        voltage,
        color=plotting.PALETTE[3],
        marker=21,
        line=True,
        name="paschen_rf",
    )
    rf_graph.Draw("PL SAME")
    dc_line = plotting.line(
        dc_minimum_pressure,
        float(min(dc_voltage.min(), voltage.min())) * 0.75,
        dc_minimum_pressure,
        float(max(dc_voltage.max(), voltage.max())) * 1.12,
        color=plotting.PALETTE[0],
        style=3,
    )
    dc_line.Draw()
    rf_line = plotting.line(
        minimum_pressure,
        float(min(dc_voltage.min(), voltage.min())) * 0.75,
        minimum_pressure,
        float(max(dc_voltage.max(), voltage.max())) * 1.12,
        color=plotting.PALETTE[3],
        style=3,
    )
    rf_line.Draw()
    legend = plotting.legend(
        [(dc_graph, "DC", "PL"), (rf_graph, "RF (amplitude)", "PL")],
        x1=0.17,
        y2=0.78,
    )
    legend.Draw()
    result["figures"].append(plotting.save(canvas, output / "D3_paschen_comparison.png"))

    result["values"].extend(
        [
            value("DC Paschen minimum pressure", dc_minimum_pressure, "mbar"),
            value(
                "RF/DC minimum pressure ratio",
                minimum_pressure / dc_minimum_pressure if dc_minimum_pressure else None,
                "",
            ),
        ]
    )


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    output = ensure_dir(root / cfg["output"])
    _resonance(cfg["data"]["resonance"], root, output, result)
    _rf_paschen(cfg["data"]["paschen"], root, output, result, prior)
    return result
