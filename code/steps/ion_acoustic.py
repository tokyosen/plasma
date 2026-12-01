from __future__ import annotations

import json
import math

import numpy as np

import fitting
import plotting
import read
from common import ensure_dir, new_result, table, value

STEP = "F"
TITLE = "F) Ion acoustic wave propagation"


def _electron_temperature(cfg, root, prior, warnings):
    configured = cfg["parameters"].get("electron_temperature_ev")
    if configured:
        return float(configured), "langmuir.json"

    section = prior.get("E") or {}
    series = section.get("series", {})
    if section.get("status") == "ok" and series.get("median_temperature_ev"):
        return float(series["median_temperature_ev"]), "Langmuir probes"

    relative = cfg["analysis"].get("electron_temperature_result")
    if relative:
        path = root / relative
        if path.exists():
            data = json.loads(path.read_text())
            if data.get("median_temperature_ev"):
                return float(data["median_temperature_ev"]), "Langmuir probe result file"

    configured = cfg["parameters"].get("electron_temperature_ev")
    if configured:
        return float(configured), "langmuir.json"

    warnings.append(
        "electron temperature not available; the ion sound speed estimate uses the measured phase velocity"
    )
    return None, None


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    output = ensure_dir(root / cfg["output"])
    data = read.read_ion_acoustic(root / cfg["data"]["file"], cfg["data"].get("sheet"))

    distance_cm = np.asarray(data["phase_distance_cm"], dtype=float)
    time_us = np.asarray(data["phase_time_us"], dtype=float)
    if distance_cm.size < 2:
        raise RuntimeError("fewer than two phase points")

    distance_m = distance_cm * 0.01
    time_s = time_us * 1e-6
    phase_fit = fitting.linear(distance_m, time_s)
    slope = phase_fit.value("slope")
    if slope <= 0.0:
        raise RuntimeError("phase fit has a non-positive slope")
    velocity = 1.0 / slope
    slope_error = phase_fit.error("slope")
    velocity_error = None if slope_error is None else abs(slope_error / slope**2)

    parameters = cfg["parameters"]
    charge = 1.602176634e-19
    ion_mass = float(parameters["ion_mass_kg"])
    boltzmann = 1.380649e-23
    electron_mass = 9.1093837015e-31
    cross_section = float(parameters["neutral_cross_section_m2"])
    neutral_temperature = float(parameters["neutral_temperature_k"])
    pressure_mbar = float(data["pressure_mbar"])

    temperature_used, source = _electron_temperature(cfg, root, prior, result["warnings"])
    temperature_implied = ion_mass * velocity**2 / charge
    sound_speed = (
        math.sqrt(charge * temperature_used / ion_mass)
        if temperature_used
        else velocity
    )

    amplitude_distance = np.asarray(data["amplitude_distance_cm"], dtype=float) * 0.01
    amplitude_voltage = np.asarray(data["amplitude_voltage_vpp"], dtype=float)
    if amplitude_distance.size < 3:
        raise RuntimeError("fewer than three amplitude points")
    damping_fit = fitting.exponential_damping(amplitude_distance, amplitude_voltage)
    damping_length = damping_fit.value("length")

    damping_rate = 2.0 * sound_speed / damping_length
    electron_thermal_speed = math.sqrt(8.0 * charge * temperature_implied / (math.pi * electron_mass))
    neutral_density = damping_rate / (electron_thermal_speed * cross_section)
    ideal_density = pressure_mbar * 100.0 / (boltzmann * neutral_temperature)

    result["values"].extend(
        [
            value("argon pressure", pressure_mbar, "mbar"),
            value("RF voltage", data["rf_voltage_v"], "V"),
            value("RF current", data["rf_current_a"], "A"),
            value("filament current", data["filament_current_a"], "A"),
            value("phase points", int(distance_cm.size), ""),
            value("phase velocity", velocity, "m/s"),
            value("phase velocity error", velocity_error, "m/s"),
            value("electron temperature used", temperature_used, "eV", source or ""),
            value("electron temperature implied by v_phase", temperature_implied, "eV"),
            value(
                "ion sound speed",
                sound_speed if temperature_used else None,
                "m/s",
                "from T_e" if temperature_used else "T_e unavailable",
            ),
            value(
                "mach number",
                velocity / sound_speed if temperature_used and sound_speed else None,
                "",
            ),
            value("damping length", damping_length, "m"),
            value("damping length error", damping_fit.error("length"), "m"),
            value("electron-neutral collision frequency", damping_rate, "s-1"),
            value("neutral density from damping", neutral_density, "m-3"),
            value("neutral density from ideal gas", ideal_density, "m-3"),
            value("density ratio", neutral_density / ideal_density, "", "damping / ideal gas"),
            value("damping fit R2", damping_fit.r2, ""),
        ]
    )

    result["tables"].extend(
        [
            table(
                "Phase measurements",
                ["distance [cm]", "arrival time [us]"],
                zip(distance_cm.tolist(), time_us.tolist()),
            ),
            table(
                "Amplitude measurements",
                ["distance [cm]", "V pp [V]"],
                zip(
                    (amplitude_distance * 100.0).tolist(),
                    amplitude_voltage.tolist(),
                ),
            ),
        ]
    )

    canvas = plotting.canvas("c_phase_velocity")
    measured = plotting.graph(
        distance_cm,
        time_us,
        title="Phase delay of the ion acoustic wave;distance from grid [cm];arrival time [us]",
        color=plotting.PALETTE[0],
        line=False,
        name="phase_measured",
    )
    plotting.set_range(
        measured,
        0.0,
        float(distance_cm.max()) * 1.1,
        float(time_us.min()) - 0.5,
        float(time_us.max()) + 0.8,
    )
    measured.Draw("AP")
    phase_grid = np.linspace(0.0, float(distance_cm.max()) * 1.05, 100)
    phase_values = (
        phase_fit.value("slope") * phase_grid * 0.01 + phase_fit.value("intercept")
    ) * 1e6
    phase_line = plotting.graph(
        phase_grid,
        phase_values,
        color=plotting.PALETTE[1],
        line=True,
        name="phase_fit",
    )
    phase_line.Draw("L SAME")
    legend = plotting.legend(
        [(measured, "measured", "P"), (phase_line, "linear fit", "L")],
        x1=0.20,
        y2=0.86,
    )
    legend.Draw()
    note_lines = [f"v_phase = {velocity:.0f} m/s"]
    if temperature_used:
        note_lines.append(f"c_s = {sound_speed:.0f} m/s at T_e = {temperature_used:.2f} eV")
    else:
        note_lines.append(f"T_e from v_phase = {temperature_implied:.2f} eV")
    note = plotting.note(note_lines, position="lower right")
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "F1_phase_velocity.png"))

    canvas = plotting.canvas("c_damping")
    measured = plotting.graph(
        amplitude_distance * 100.0,
        amplitude_voltage,
        title="Damping of the ion acoustic wave;distance from grid [cm];amplitude [V pp]",
        color=plotting.PALETTE[0],
        line=False,
        name="amplitude_measured",
    )
    plotting.set_range(
        measured,
        0.0,
        float(amplitude_distance.max() * 100.0) * 1.05,
        float(amplitude_voltage.min()) * 0.96,
        float(amplitude_voltage.max()) * 1.03,
    )
    measured.Draw("AP")
    damping_grid = np.linspace(
        0.0, float(amplitude_distance.max() * 100.0) * 1.05, 200
    )
    damping_values = damping_fit.value("amplitude") * np.exp(
        -(damping_grid * 0.01) / damping_length
    )
    damping_line = plotting.graph(
        damping_grid,
        damping_values,
        color=plotting.PALETTE[1],
        line=True,
        name="damping_fit",
    )
    damping_line.Draw("L SAME")
    legend = plotting.legend(
        [(measured, "measured", "P"), (damping_line, "exponential fit", "L")],
        x1=0.60,
        y2=0.86,
    )
    legend.Draw()
    note = plotting.note(
        [
            "A(x) = A_{0} exp(-x/#delta)",
            f"#delta = -x/ln(A/A_{{0}}) = {damping_length * 100:.1f} cm",
            f"#nu_{{e0}} = 2c_{{s}}/#delta = {damping_rate:.1e} s^{{-1}}",
        ],
        position="lower left",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "F2_damping.png"))

    result["series"] = {
        "phase_velocity_m_s": velocity,
        "sound_speed_m_s": sound_speed,
        "temperature_used_ev": temperature_used,
        "temperature_implied_ev": temperature_implied,
        "damping_length_m": damping_length,
        "neutral_density_m3": neutral_density,
        "ideal_density_m3": ideal_density,
    }
    return result
