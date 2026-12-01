from __future__ import annotations

import json

import numpy as np
import ROOT

import plotting
from common import ensure_dir, new_result, table, value

STEP = "E"
TITLE = "E) Langmuir probes - plasma parameters"

BOLTZMANN = 1.380649e-23

UNITS = {
    "_mbar": "mbar",
    "_pa": "Pa",
    "_v": "V",
    "_a": "A",
    "_ma": "mA",
    "_cm": "cm",
    "_mm": "mm",
    "_w": "W",
    "_khz": "kHz",
    "_mhz": "MHz",
}


def _condition_base(key: str) -> str:
    for suffix in UNITS:
        if key.endswith(suffix):
            return key[: -len(suffix)]
    return key


def _condition_label(key: str) -> str:
    for suffix, unit in UNITS.items():
        if key.endswith(suffix):
            return f"{_condition_base(key).replace('_', ' ')} [{unit}]"
    return key.replace("_", " ")


def _pressure_pa(condition: dict) -> float | None:
    if condition.get("pressure_mbar") is not None:
        return float(condition["pressure_mbar"]) * 100.0
    if condition.get("pressure_pa") is not None:
        return float(condition["pressure_pa"])
    return None


def _record(entry: dict, index: int, parameters: dict, result: dict):
    label = entry.get("label", f"measurement {index + 1}")
    temperature = entry.get(
        "electron_temperature_ev", entry.get("temperature_ev")
    )
    density = entry.get("electron_density_m3", entry.get("density_m3"))
    potential = entry.get("plasma_potential_v", entry.get("potential_v"))
    if temperature is None or density is None:
        result["warnings"].append(
            f"{label}: skipped, electron temperature and density are required"
        )
        return None
    if float(density) <= 0.0:
        result["warnings"].append(f"{label}: skipped, density must be positive")
        return None
    saturation = entry.get("saturation_current_a")
    if saturation is not None and float(saturation) <= 0.0:
        result["warnings"].append(
            f"{label}: negative saturation current in the fit; point kept but unreliable"
        )

    condition = dict(entry.get("condition", {}))
    neutral_density = None
    fraction = None
    pressure = _pressure_pa(condition)
    if pressure is not None:
        neutral_temperature = float(parameters.get("neutral_temperature_k", 300.0))
        neutral_density = pressure / (BOLTZMANN * neutral_temperature)
        fraction = float(density) / (float(density) + neutral_density)
    else:
        result["warnings"].append(
            f"{label}: no pressure given, ionization fraction not computed"
        )

    return {
        "label": label,
        "condition": condition,
        "temperature_ev": float(temperature),
        "density_m3": float(density),
        "plasma_potential_v": None if potential is None else float(potential),
        "neutral_density_m3": neutral_density,
        "ionization_fraction": fraction,
    }


def _condition_keys(records: list[dict]) -> list[str]:
    keys: list[str] = []
    for record in records:
        for key in record["condition"]:
            if key not in keys:
                keys.append(key)
    return keys


def _is_numeric(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _varying_numeric_keys(records: list[dict], keys: list[str]) -> list[str]:
    varying = []
    for key in keys:
        values = [
            record["condition"].get(key)
            for record in records
            if record["condition"].get(key) is not None
        ]
        if len(set(values)) > 1 and all(_is_numeric(item) for item in values):
            varying.append(key)
    return varying


def _series_key(records: list[dict], keys: list[str]) -> str | None:
    for key in keys:
        values = [
            record["condition"].get(key)
            for record in records
            if record["condition"].get(key) is not None
        ]
        if len(set(values)) > 1 and all(isinstance(item, str) for item in values):
            return key
    return None


def _parameter_plot(groups, xlabel, ylabel, title, path, log_y=False, percent=False):
    prepared = []
    all_x: list[float] = []
    all_y: list[float] = []
    for xs_in, ys_in, label in groups:
        pairs = [(x, y) for x, y in zip(xs_in, ys_in) if y is not None]
        if not pairs:
            continue
        xs = np.array([pair[0] for pair in pairs], dtype=float)
        ys = np.array([pair[1] for pair in pairs], dtype=float)
        if percent:
            ys = ys * 100.0
        order = np.argsort(xs)
        xs = xs[order]
        ys = ys[order]
        prepared.append((xs, ys, label))
        all_x.extend(xs.tolist())
        all_y.extend(ys.tolist())
    if not prepared:
        return None

    all_x = np.array(all_x, dtype=float)
    all_y = np.array(all_y, dtype=float)
    canvas = plotting.canvas(f"c_{path.stem}")
    if log_y and np.all(all_y > 0.0):
        canvas.SetLogy(1)
        ymin = float(np.min(all_y)) * 0.85
        ymax = float(np.max(all_y)) * 1.20
    else:
        span = float(np.max(all_y) - np.min(all_y))
        ymin = float(np.min(all_y)) - 0.08 * span
        ymax = float(np.max(all_y)) + 0.10 * span

    graphs = []
    for index, (xs, ys, _) in enumerate(prepared):
        graphs.append(
            plotting.graph(
                xs,
                ys,
                color=plotting.PALETTE[index % len(plotting.PALETTE)],
                marker=plotting.MARKERS[index % len(plotting.MARKERS)],
                line=True,
                name=f"parameter_{path.stem}_{index}",
            )
        )
    first = graphs[0]
    first.SetTitle(f"{title};{xlabel};{ylabel}")
    xspan = float(np.max(all_x) - np.min(all_x))
    plotting.set_range(
        first,
        float(np.min(all_x)) - 0.04 * xspan,
        float(np.max(all_x)) + 0.04 * xspan,
        ymin,
        ymax,
    )
    first.Draw("APL")
    for graph_ in graphs[1:]:
        graph_.Draw("PL SAME")
    if len(graphs) > 1:
        legend = plotting.legend(
            [(graph_, label, "PL") for graph_, (_, _, label) in zip(graphs, prepared)],
            x1=0.62,
            y2=0.33,
        )
        legend.Draw()
    return plotting.save(canvas, path)


def _condition_figures(records, key, output, counter, series_key=None, suffix=""):
    selected = [record for record in records if record["condition"].get(key) is not None]
    selected.sort(key=lambda record: float(record["condition"][key]))
    xlabel = _condition_label(key)
    slug = _condition_base(key)
    base = slug.replace("_", " ")

    series_values: list[str | None] = [None]
    if series_key:
        values: list[str] = []
        for record in selected:
            value_here = record["condition"].get(series_key)
            if value_here is not None and str(value_here) not in values:
                values.append(str(value_here))
        series_values = values

    def groups_for(getter):
        groups = []
        for series_value in series_values:
            subset = [
                record
                for record in selected
                if series_key is None
                or str(record["condition"].get(series_key)) == series_value
            ]
            xs = [float(record["condition"][key]) for record in subset]
            ys = [getter(record) for record in subset]
            label = series_value.replace("_", " ").capitalize() if series_value else ""
            groups.append((xs, ys, label))
        return groups

    densities = [record["density_m3"] for record in selected]
    density_log = max(densities) / min(densities) > 10.0
    if density_log:
        density_getter = lambda record: record["density_m3"]
        density_label = "#it{n}_{e} [m^{-3}]"
    else:
        exponent = int(np.floor(np.log10(max(densities))))
        density_getter = lambda record: record["density_m3"] / 10.0**exponent
        density_label = "#it{n}_{e} [10^{" + str(exponent) + "} m^{-3}]"

    fractions = [record["ionization_fraction"] for record in selected]
    positive = [item for item in fractions if item is not None and item > 0.0]
    fraction_log = len(positive) > 1 and max(positive) / min(positive) > 20.0

    panels = [
        (
            "temperature",
            lambda record: record["temperature_ev"],
            r"#it{T}_{e} [eV]",
            "Electron temperature",
            False,
            False,
        ),
        (
            "density",
            density_getter,
            density_label,
            "Electron density",
            density_log,
            False,
        ),
        (
            "potential",
            lambda record: record["plasma_potential_v"],
            r"#it{V}_{p} [V]",
            "Plasma potential",
            False,
            False,
        ),
        (
            "ionization",
            lambda record: record["ionization_fraction"],
            r"#it{f}" if fraction_log else r"#it{f} [%]",
            "Ionization fraction",
            fraction_log,
            not fraction_log,
        ),
    ]

    if suffix in ("right", "left"):
        mode_title = f"{base} ({suffix} probe)"
    elif suffix == "both":
        mode_title = f"{base} (both probes)"
    else:
        mode_title = base

    paths = []
    for name, getter, ylabel, title, log_y, percent in panels:
        file_suffix = f"_{suffix}" if suffix else ""
        path = output / f"E{counter}_{name}_vs_{slug}{file_suffix}.png"
        saved = _parameter_plot(
            groups_for(getter),
            xlabel,
            ylabel,
            f"{title} vs {mode_title}",
            path,
            log_y,
            percent,
        )
        if saved is not None:
            paths.append(saved)
            counter += 1
    return paths, counter


def _both_panel(records, output):
    selected = [
        record
        for record in records
        if str(record["condition"].get("position")) in ("left", "right")
        and record["condition"].get("discharge_voltage_v") is not None
    ]
    if not selected:
        return None

    canvas = plotting.canvas("c_E_summary")
    canvas.Divide(2, 2, 0.004, 0.004)
    keep = []
    panels = [
        (
            "temperature",
            "Electron temperature",
            lambda record: record["temperature_ev"],
            r"#it{T}_{e} [eV]",
            False,
            0.42,
        ),
        (
            "density",
            "Electron density",
            lambda record: record["density_m3"],
            r"#it{n}_{e} [m^{-3}]",
            True,
            0.50,
        ),
        (
            "potential",
            "Plasma potential",
            lambda record: record["plasma_potential_v"],
            r"#it{V}_{p} [V]",
            False,
            0.84,
        ),
        (
            "ionization",
            "Ionization fraction",
            lambda record: record["ionization_fraction"],
            r"#it{f}",
            True,
            0.45,
        ),
    ]
    positions = (
        ("left", plotting.PALETTE[0], 20),
        ("right", plotting.PALETTE[1], 21),
    )
    ROOT.gStyle.SetTitleSize(0.036, "t")
    for index, (slug, label, getter, ylabel, log_y, legend_y) in enumerate(panels, 1):
        pad = canvas.cd(index)
        pad.SetLeftMargin(0.19)
        pad.SetRightMargin(0.06)
        pad.SetTopMargin(0.14)
        pad.SetBottomMargin(0.17 if index <= 2 else 0.19)
        if log_y:
            pad.SetLogy(1)
        graphs = []
        xs_all = []
        ys_all = []
        for side, color, marker in positions:
            subset = sorted(
                (
                    record
                    for record in selected
                    if str(record["condition"].get("position")) == side
                ),
                key=lambda record: float(record["condition"]["discharge_voltage_v"]),
            )
            xs = []
            ys = []
            for record in subset:
                y = getter(record)
                if y is None:
                    continue
                xs.append(float(record["condition"]["discharge_voltage_v"]))
                ys.append(float(y))
            if not xs:
                continue
            graph = plotting.graph(
                xs,
                ys,
                color=color,
                marker=marker,
                line=True,
                name=f"E_summary_{slug}_{side}",
            )
            keep.append(graph)
            graphs.append((graph, side.capitalize()))
            xs_all.extend(xs)
            ys_all.extend(ys)
        if not graphs:
            continue
        xmin = float(min(xs_all)) - 3.0
        xmax = float(max(xs_all)) + 3.0
        if log_y:
            ymin = float(min(ys_all)) * 0.5
            ymax = float(max(ys_all)) * 2.0
        else:
            span = float(max(ys_all) - min(ys_all))
            ymin = float(min(ys_all)) - 0.12 * span
            ymax = float(max(ys_all)) + 0.18 * span
        first = graphs[0][0]
        first.SetTitle(
            f"({chr(96 + index)}) {label} vs discharge voltage (both probes);"
            f"discharge voltage [V];{ylabel}"
        )
        plotting.set_range(first, xmin, xmax, ymin, ymax)
        first.Draw("APL")
        for graph, _ in graphs[1:]:
            graph.Draw("PL SAME")
        legend = plotting.legend(
            [(graph, name, "PL") for graph, name in graphs],
            x1=0.55,
            y2=legend_y,
            text_size=0.036,
        )
        legend.Draw()
        keep.append(legend)
    saved = plotting.save(canvas, output / "E5_plasma_parameters_both.png")
    ROOT.gStyle.SetTitleSize(0.048, "t")
    return saved


def run(cfg, root, prior):
    result = new_result(STEP, TITLE)
    measurements = cfg.get("measurements", [])
    if not measurements:
        result["status"] = "skipped"
        result["message"] = "no plasma parameters listed in langmuir.json"
        result["warnings"].append(
            "Add the probe results under 'measurements' in code/config/langmuir.json to run step E."
        )
        return result

    output = ensure_dir(root / cfg["output"])
    parameters = cfg["parameters"]
    records = []
    for index, entry in enumerate(measurements):
        record = _record(entry, index, parameters, result)
        if record is not None:
            records.append(record)
    if not records:
        result["status"] = "failed"
        result["message"] = "no valid measurement in langmuir.json"
        return result

    condition_keys = _condition_keys(records)
    series_key = _series_key(records, condition_keys)
    rows = []
    for record in records:
        rows.append(
            [
                record["label"],
                *[record["condition"].get(key) for key in condition_keys],
                record["temperature_ev"],
                record["density_m3"],
                record["plasma_potential_v"],
                record["neutral_density_m3"],
                record["ionization_fraction"],
            ]
        )
    result["tables"].append(
        table(
            "Langmuir probe parameters",
            [
                "label",
                *[_condition_label(key) for key in condition_keys],
                "T_e [eV]",
                "n_e [m-3]",
                "V_p [V]",
                "n_0 [m-3]",
                "f",
            ],
            rows,
        )
    )

    temperatures = [record["temperature_ev"] for record in records]
    densities = [record["density_m3"] for record in records]
    fractions = [
        record["ionization_fraction"]
        for record in records
        if record["ionization_fraction"] is not None
    ]
    result["values"].extend(
        [
            value("measurements analysed", len(records), ""),
            value("median electron temperature", float(np.median(temperatures)), "eV"),
            value(
                "temperature range",
                f"{min(temperatures):.3f} - {max(temperatures):.3f}",
                "eV",
            ),
            value("median electron density", float(np.median(densities)), "m-3"),
            value(
                "density range",
                f"{min(densities):.2e} - {max(densities):.2e}",
                "m-3",
            ),
        ]
    )
    if series_key:
        for mode in ("right", "left"):
            subset = [
                record
                for record in records
                if str(record["condition"].get(series_key)) == mode
            ]
            if subset:
                result["values"].extend(
                    [
                        value(
                            f"median T_e ({mode})",
                            float(np.median([record["temperature_ev"] for record in subset])),
                            "eV",
                        ),
                        value(
                            f"median n_e ({mode})",
                            float(np.median([record["density_m3"] for record in subset])),
                            "m-3",
                        ),
                    ]
                )
    if fractions:
        result["values"].extend(
            [
                value("median ionization fraction", float(np.median(fractions)), ""),
                value(
                    "ionization fraction range",
                    f"{min(fractions):.2e} - {max(fractions):.2e}",
                    "",
                ),
            ]
        )

    varying = _varying_numeric_keys(records, condition_keys)
    if not varying:
        result["warnings"].append(
            "no operating condition varies between measurements, only the table is produced"
        )
    modes = cfg.get("analysis", {}).get("modes", ["both"])
    for mode in modes:
        if series_key and mode not in ("both", "right", "left"):
            result["warnings"].append(f"unknown mode {mode!r} ignored")
            continue
        if series_key is None:
            subset = list(records)
        elif mode == "both":
            subset = list(records)
        else:
            subset = [
                record
                for record in records
                if str(record["condition"].get(series_key)) == mode
            ]
        if not subset:
            result["warnings"].append(f"mode {mode!r}: no measurements")
            continue
        counter = 1
        for key in varying:
            paths, counter = _condition_figures(
                subset,
                key,
                output,
                counter,
                series_key if mode == "both" else None,
                mode if series_key else "",
            )
            result["figures"].extend(paths)

    if series_key:
        panel = _both_panel(records, output)
        if panel is not None:
            result["figures"].append(panel)

    series = {
        "median_temperature_ev": float(np.median(temperatures)),
        "median_density_m3": float(np.median(densities)),
        "median_ionization_fraction": (
            float(np.median(fractions)) if fractions else None
        ),
        "measurements": records,
        "conditions": condition_keys,
        "series_condition": series_key,
    }
    result["series"] = series
    (output / "langmuir.json").write_text(json.dumps(series, indent=2))
    return result
