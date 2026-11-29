from __future__ import annotations

import json

import numpy as np

import fitting
import plotting
import read
from common import ensure_dir, new_result, value

STEP = "B"
TITLE = "B) Filament voltage-current characteristics and temperature"


def filament_temperature(current, emissivity, parameters):
    current = np.asarray(current, dtype=float)
    radius = float(parameters["diameter_m"]) / 2.0
    coefficient = float(parameters["resistivity_coefficient"])
    exponent = float(parameters["resistivity_exponent"])
    sigma = float(parameters["stefan_boltzmann"])
    numerator = current**2 * coefficient
    denominator = 2.0 * np.pi**2 * radius**3 * emissivity * sigma
    return (numerator / denominator) ** (1.0 / (4.0 - exponent))


def filament_voltage(current, emissivity, parameters):
    current = np.asarray(current, dtype=float)
    radius = float(parameters["diameter_m"]) / 2.0
    coefficient = float(parameters["resistivity_coefficient"])
    exponent = float(parameters["resistivity_exponent"])
    length = float(parameters["length_m"])
    temperature = filament_temperature(current, emissivity, parameters)
    return coefficient * temperature**exponent * length / (np.pi * radius**2) * current


def _fit_emissivity(current, voltage, parameters, result):
    nominal = float(parameters["emissivity"])
    if not parameters.get("fit_emissivity", True):
        return nominal, None, filament_voltage(current, nominal, parameters)

    def model(x, par):
        return float(filament_voltage(np.array([x[0]]), par[0], parameters)[0])

    low, high = parameters.get("emissivity_bounds", [0.02, 1.0])
    try:
        fit = fitting.custom(
            current,
            voltage,
            model,
            [nominal],
            ["emissivity"],
            equation="V(I) = rho(T) L/(pi r^2) I",
            limits={0: (float(low), float(high))},
        )
    except fitting.FitError as exc:
        result["warnings"].append(f"emissivity fit failed ({exc}); using nominal value")
        return nominal, None, filament_voltage(current, nominal, parameters)
    emissivity = fit.value("emissivity")
    return emissivity, fit.error("emissivity"), filament_voltage(current, emissivity, parameters)


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    output = ensure_dir(root / cfg["output"])
    data_cfg = cfg["data"]
    data = read.read_filament(
        root / data_cfg["file"],
        data_cfg.get("sheet"),
        data_cfg.get("series", "ramp_up"),
    )
    current = np.asarray(data["current_a"], dtype=float)
    voltage = np.asarray(data["voltage_v"], dtype=float)
    order = np.argsort(current)
    current = current[order]
    voltage = voltage[order]
    if current.size < 5:
        raise RuntimeError("fewer than five filament points")

    parameters = cfg["parameters"]
    emissivity, emissivity_error, model_voltage = _fit_emissivity(
        current, voltage, parameters, result
    )
    temperature = filament_temperature(current, emissivity, parameters)
    resistance = voltage / current
    relative_residual = (model_voltage - voltage) / voltage

    result["values"].extend(
        [
            value("points", int(current.size), ""),
            value("current range", f"{current.min():g} - {current.max():g}", "A"),
            value("voltage range", f"{voltage.min():g} - {voltage.max():g}", "V"),
            value("emissivity used", emissivity, "", "fitted" if parameters.get("fit_emissivity", True) else "nominal"),
            value("emissivity error", emissivity_error, ""),
            value("nominal emissivity", float(parameters["emissivity"]), ""),
            value("relative rms V residual", float(np.sqrt(np.mean(relative_residual**2))), ""),
            value("temperature at maximum current", float(temperature[-1]), "K"),
            value("resistance at maximum current", float(resistance[-1]), "ohm"),
            value("maximum filament power", float(voltage[-1] * current[-1]), "W"),
        ]
    )

    current_grid = np.linspace(current.min(), current.max(), 400)
    voltage_grid = filament_voltage(current_grid, emissivity, parameters)
    temperature_grid = filament_temperature(current_grid, emissivity, parameters)

    canvas = plotting.canvas("c_filament_vi")
    measured = plotting.graph(
        voltage,
        current,
        title="Filament voltage-current characteristic;filament voltage [V];filament current [A]",
        color=plotting.PALETTE[0],
        line=False,
        name="filament_measured",
    )
    measured.Draw("AP")
    model_curve = plotting.graph(
        voltage_grid,
        current_grid,
        color=plotting.PALETTE[1],
        line=True,
        name="filament_model",
    )
    model_curve.Draw("L SAME")
    legend = plotting.legend(
        [(measured, "measured", "P"), (model_curve, "model", "L")],
        x1=0.63,
        y2=0.33,
    )
    legend.Draw()
    note = plotting.note(
        [
            f"epsilon = {emissivity:.3f}",
            f"rms residual = {np.sqrt(np.mean(relative_residual**2)):.2%}",
            f"T({current[-1]:g} A) = {temperature[-1]:.0f} K",
        ],
        position="upper left",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "B1_filament_vi.png"))

    canvas = plotting.canvas("c_filament_temperature")
    measured = plotting.graph(
        current,
        temperature,
        title="Estimated filament temperature;filament current [A];filament temperature [K]",
        color=plotting.PALETTE[1],
        line=False,
        name="temperature_measured",
    )
    measured.Draw("AP")
    model_curve = plotting.graph(
        current_grid,
        temperature_grid,
        color=plotting.PALETTE[0],
        line=True,
        name="temperature_model",
    )
    model_curve.Draw("L SAME")
    legend = plotting.legend(
        [(model_curve, "model", "L"), (measured, "operating points", "P")],
        x1=0.62,
        y2=0.86,
    )
    legend.Draw()
    note = plotting.note(
        [f"T at {current[-1]:g} A = {temperature[-1]:.0f} K"],
        position="lower right",
    )
    note.Draw()
    result["figures"].append(plotting.save(canvas, output / "B2_filament_temperature.png"))

    curve = {
        "current_a": current.tolist(),
        "voltage_v": voltage.tolist(),
        "temperature_k": temperature.tolist(),
        "model_voltage_v": model_voltage.tolist(),
        "emissivity": emissivity,
        "geometry": {
            "diameter_m": float(parameters["diameter_m"]),
            "length_m": float(parameters["length_m"]),
        },
    }
    curve_path = output / "filament_curve.json"
    curve_path.write_text(json.dumps(curve, indent=2))
    result["series"]["filament_curve"] = curve
    result["series"]["curve_file"] = str(curve_path)
    return result
