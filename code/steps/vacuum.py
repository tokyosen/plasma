from __future__ import annotations

import numpy as np

import fitting
import plotting
import read
from common import ensure_dir, new_result, outlier_mask, value

STEP = "A"
TITLE = "A) Vacuum - outgassing flux and effective pumping speed"

MABAR_LITRE_TO_PA_M3 = 0.1


def chamber_volume_l(parameters: dict) -> float:
    if parameters.get("volume_l"):
        return float(parameters["volume_l"])
    length = float(parameters["chamber_length_m"])
    diameter = float(parameters["chamber_diameter_m"])
    return float(np.pi * (diameter / 2.0) ** 2 * length * 1000.0)


def _clean_and_select(time, pressure, settings, fit_range, warnings, label):
    mask = outlier_mask(
        pressure,
        settings.get("outlier_window", 5),
        settings.get("outlier_decades", 0.6),
    )
    for index in np.where(~mask)[0]:
        warnings.append(
            f"{label}: dropped point t = {time[index]:g} s, p = {pressure[index]:g} mbar"
        )
    selection = mask
    if fit_range is not None:
        low, high = (float(item) for item in fit_range)
        selection = selection & (time >= low) & (time <= high)
    return mask, selection


def _growth_analysis(result, output, time, pressure, volume, settings):
    mask, selection = _clean_and_select(
        time,
        pressure,
        settings,
        settings.get("fit_range_s"),
        result["warnings"],
        "growth",
    )
    if selection.sum() < 3:
        raise RuntimeError("fewer than three points in the growth fit window")

    low, high = (float(item) for item in settings["fit_range_s"])
    fit = fitting.linear(time[selection], pressure[selection], xmin=low, xmax=high)
    slope = fit.value("slope")
    flux = volume * slope

    result["values"].extend(
        [
            value("chamber volume", volume, "L"),
            value("growth points used", int(selection.sum()), ""),
            value("pressure growth rate", slope, "mbar/s", "linear fit"),
            value("growth rate error", fit.error("slope"), "mbar/s"),
            value("outgassing flux F0", flux, "mbar L/s", "V * dp/dt"),
            value("outgassing flux F0", flux * MABAR_LITRE_TO_PA_M3, "Pa m3/s"),
            value("linear fit R2", fit.r2, ""),
        ]
    )

    canvas = plotting.canvas("c_pressure_growth")
    measured = plotting.graph(
        time[mask],
        pressure[mask],
        title="Switch-off phase: pressure growth with the chamber isolated;time [s];pressure [mbar]",
        color=plotting.PALETTE[0],
        line=False,
        name="growth_measured",
    )
    plotting.set_range(
        measured,
        float(time.min()) - 10.0,
        float(time.max()) + 10.0,
        0.0,
        float(pressure.max()) * 1.05,
    )
    measured.Draw("AP")
    if (~mask).any():
        excluded_points = plotting.graph(
            time[~mask],
            pressure[~mask],
            color=plotting.MUTED,
            marker=20,
            line=False,
            name="growth_excluded",
        )
        excluded_points.Draw("P SAME")
    fit.function.SetLineColor(plotting.PALETTE[1])
    fit.function.SetLineWidth(2)
    fit.function.Draw("SAME")
    legend = plotting.legend(
        [(measured, "measured", "P"), (fit.function, "linear fit", "L")],
        x1=0.62,
        y2=0.33,
    )
    legend.Draw()
    note = plotting.note(
        [
            f"dp/dt = {slope:.3e} mbar/s",
            f"F0 = {flux:.3e} mbar L/s",
            f"R2 = {fit.r2:.4f}" if fit.r2 is not None else "",
        ],
        position="upper left",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "A1_pressure_growth.png"))
    result["series"]["growth"] = {
        "time_s": time.tolist(),
        "pressure_mbar": pressure.tolist(),
        "kept": mask.tolist(),
        "slope_mbar_s": slope,
        "intercept_mbar": fit.value("intercept"),
        "r2": fit.r2,
    }


def _decay_analysis(result, output, root, settings, volume, flux_growth, nominal_speed):
    relative = settings.get("file")
    if not relative:
        result["warnings"].append(
            "decay phase not analysed: set analysis.decay.file in vacuum.json to the pressure-decrease record"
        )
        return

    path = root / relative
    if not path.exists():
        result["warnings"].append(f"decay file not found: {relative}")
        return

    data = read.read_vacuum(path, settings.get("sheet"), settings.get("block"))
    time = np.asarray(data["time_s"], dtype=float)
    pressure = np.asarray(data["pressure_mbar"], dtype=float)
    if time.size == 0:
        result["warnings"].append(f"decay file contains no usable rows: {relative}")
        return

    time = time - time[0] + float(settings.get("time_offset_s", 0.0))
    mask, selection = _clean_and_select(
        time,
        pressure,
        settings,
        settings.get("fit_range_s"),
        result["warnings"],
        "decay",
    )
    if selection.sum() < 4:
        result["warnings"].append("decay: fewer than four points in the fit window")
        return

    fit = fitting.exponential_decay(time[selection], pressure[selection])
    tau = fit.value("tau")
    limit_pressure = fit.value("offset")
    initial_pressure = limit_pressure + fit.value("amplitude")
    speed = volume / tau
    flux_decay = speed * limit_pressure
    conductance = None
    if 0.0 < speed < nominal_speed:
        conductance = speed * nominal_speed / (nominal_speed - speed)
    elif speed >= nominal_speed:
        result["warnings"].append(
            f"effective pumping speed {speed:.1f} L/s is not below the nominal "
            f"{nominal_speed:.1f} L/s; the connection conductance is not defined"
        )

    flux_ratio = flux_decay / flux_growth
    if flux_ratio > 2.0 or flux_ratio < 0.5:
        result["warnings"].append(
            f"F0 from the pump-down phase ({flux_decay:.3e} mbar L/s) differs from the "
            f"growth value ({flux_growth:.3e} mbar L/s) by a factor {flux_ratio:.1f}; "
            "the limit pressure is not set by the outgassing load alone"
        )

    result["values"].extend(
        [
            value("decay time constant tau", tau, "s"),
            value("limit pressure p0", limit_pressure, "mbar"),
            value("initial pressure pi", initial_pressure, "mbar"),
            value("effective pumping speed S", speed, "L/s"),
            value("S / nominal speed", speed / nominal_speed if nominal_speed else None, ""),
            value("nominal pumping speed", nominal_speed, "L/s"),
            value("connection conductance C", conductance, "L/s"),
            value("outgassing flux F0", flux_decay, "mbar L/s", "S * p0"),
            value("flux ratio decay/growth", flux_ratio, "", "should be close to 1"),
            value("exponential fit R2", fit.r2, ""),
        ]
    )

    canvas = plotting.canvas("c_pressure_decay")
    measured = plotting.graph(
        time[mask],
        pressure[mask],
        title="Switch-on phase: pressure decrease with the pump connected;time after switch-on [s];pressure [mbar]",
        color=plotting.PALETTE[0],
        line=False,
        name="decay_measured",
    )
    measured.Draw("AP")
    fit.function.SetLineColor(plotting.PALETTE[1])
    fit.function.SetLineWidth(2)
    fit.function.Draw("SAME")
    limit_line = plotting.line(
        time[selection].min(),
        limit_pressure,
        time[selection].max(),
        limit_pressure,
        color=plotting.PALETTE[2],
        style=2,
    )
    limit_line.Draw()
    legend = plotting.legend(
        [
            (measured, "measured", "P"),
            (fit.function, "exponential fit", "L"),
            (limit_line, "limit pressure", "L"),
        ],
        x1=0.60,
        y2=0.92,
    )
    legend.Draw()
    note = plotting.note(
        [
            f"tau = {tau:.1f} s",
            f"S = {speed:.1f} L/s",
            f"F0 = {flux_decay:.3e} mbar L/s",
        ],
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "A2_pressure_decay.png"))

    result["series"]["decay"] = {
        "time_s": time.tolist(),
        "pressure_mbar": pressure.tolist(),
        "tau_s": tau,
        "limit_pressure_mbar": limit_pressure,
        "pumping_speed_l_s": speed,
    }


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    output = ensure_dir(root / cfg["output"])
    data = read.read_vacuum(
        root / cfg["data"]["file"],
        cfg["data"].get("sheet"),
        cfg["data"].get("block"),
    )
    time = np.asarray(data["time_s"], dtype=float)
    pressure = np.asarray(data["pressure_mbar"], dtype=float)
    if time.size < 4:
        raise RuntimeError("pressure growth record has fewer than four rows")

    parameters = cfg["parameters"]
    volume = chamber_volume_l(parameters)
    nominal_speed = float(parameters["nominal_pump_speed_l_s"])

    _growth_analysis(result, output, time, pressure, volume, cfg["analysis"]["growth"])

    growth_flux = next(
        float(entry["value"]) for entry in result["values"] if entry["name"] == "outgassing flux F0"
    )
    _decay_analysis(
        result,
        output,
        root,
        cfg["analysis"]["decay"],
        volume,
        growth_flux,
        nominal_speed,
    )

    return result
