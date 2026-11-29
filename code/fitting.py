from __future__ import annotations

import math
from array import array
from dataclasses import dataclass

import numpy as np
import ROOT


class FitError(RuntimeError):
    pass


@dataclass
class FitResult:
    name: str
    equation: str
    parameters: dict[str, float]
    errors: dict[str, float | None]
    r2: float | None
    n_points: int
    function: ROOT.TF1 | None = None

    def value(self, name: str) -> float:
        return float(self.parameters[name])

    def error(self, name: str) -> float | None:
        return self.errors.get(name)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "equation": self.equation,
            "parameters": self.parameters,
            "errors": self.errors,
            "r2": self.r2,
            "n_points": self.n_points,
        }


def _graph(x, y):
    xs = [float(item) for item in x]
    ys = [float(item) for item in y]
    return ROOT.TGraph(len(xs), array("d", xs), array("d", ys))


def _r2(y, model) -> float | None:
    y = np.asarray(y, dtype=float)
    model = np.asarray(model, dtype=float)
    residuals = float(np.sum((y - model) ** 2))
    total = float(np.sum((y - np.mean(y)) ** 2))
    if total <= 0.0:
        return None
    return 1.0 - residuals / total


def _fit(
    name,
    equation,
    x,
    y,
    formula,
    initial,
    parameter_names,
    limits=None,
    xmin=None,
    xmax=None,
):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < len(initial):
        raise FitError(f"{name} fit needs at least {len(initial)} points")

    low = float(np.min(x)) if xmin is None else float(xmin)
    high = float(np.max(x)) if xmax is None else float(xmax)
    function_name = f"tf1_{name}_{abs(hash((name, float(low), float(high)))) % 1000000}"
    if callable(formula):
        function = ROOT.TF1(function_name, formula, low, high, len(initial))
    else:
        function = ROOT.TF1(function_name, formula, low, high)
    for index, value in enumerate(initial):
        function.SetParameter(index, float(value))
    for index, (lower, upper) in (limits or {}).items():
        function.SetParLimits(int(index), float(lower), float(upper))

    try:
        _graph(x, y).Fit(function, "Q0R")
    except Exception as exc:
        raise FitError(f"{name} fit failed: {exc}") from exc

    parameters = {
        parameter_names[index]: float(function.GetParameter(index))
        for index in range(len(parameter_names))
    }
    errors: dict[str, float | None] = {}
    constrained = function.GetNDF() > 0
    for index, parameter_name in enumerate(parameter_names):
        error = float(function.GetParError(index))
        errors[parameter_name] = error if constrained and math.isfinite(error) else None

    model = np.array([function.Eval(float(value)) for value in x], dtype=float)
    if not np.all(np.isfinite(model)):
        raise FitError(f"{name} fit returned non-finite values")

    return FitResult(
        name=name,
        equation=equation,
        parameters=parameters,
        errors=errors,
        r2=_r2(y, model),
        n_points=int(x.size),
        function=function,
    )


def linear(x, y, xmin=None, xmax=None) -> FitResult:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    return _fit(
        "linear",
        "y = a*x + b",
        x,
        y,
        "[0]*x+[1]",
        [slope, intercept],
        ["slope", "intercept"],
        xmin=xmin,
        xmax=xmax,
    )


def exponential_decay(t, y) -> FitResult:
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    offset = float(np.min(y))
    excess = y - offset
    amplitude = float(excess[0])
    if amplitude <= 0.0:
        amplitude = float(np.max(excess))
    span = float(np.max(t) - np.min(t))
    decayed = np.where(excess <= amplitude / math.e)[0]
    tau = float(t[decayed[0]]) if decayed.size else span / 3.0
    if tau <= 0.0:
        tau = span / 3.0
    scale = 10.0 ** math.floor(math.log10(float(np.max(np.abs(y)))))
    result = _fit(
        "exponential_decay",
        "p(t) = p0 + (pi - p0)*exp(-t/tau)",
        t,
        y / scale,
        "[0]+[1]*exp(-x/[2])",
        [offset / scale, amplitude / scale, tau],
        ["offset", "amplitude", "tau"],
        limits={2: (1e-12, 1e12)},
    )
    for name in ("offset", "amplitude"):
        result.parameters[name] *= scale
        if result.errors.get(name) is not None:
            result.errors[name] *= scale
    if result.function is not None:
        result.function.SetParameter(0, result.parameters["offset"])
        result.function.SetParameter(1, result.parameters["amplitude"])
    return result


def exponential_damping(x, y) -> FitResult:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    positive = y > 0.0
    if positive.sum() < 3:
        raise FitError("damping fit needs at least three positive points")
    log_fit = linear(x[positive], np.log(y[positive]))
    slope = log_fit.value("slope")
    if slope >= 0.0:
        raise FitError("damping fit needs a decreasing amplitude")

    length = -1.0 / slope
    amplitude = float(np.exp(log_fit.value("intercept")))
    slope_error = log_fit.error("slope")
    length_error = None if slope_error is None else abs(slope_error / slope**2)
    amplitude_error = None
    if log_fit.error("intercept") is not None:
        amplitude_error = amplitude * float(log_fit.error("intercept"))

    model = amplitude * np.exp(-x / length)
    function = ROOT.TF1("tf1_damping", "[0]*exp(-x/[1])", float(x.min()), float(x.max()))
    function.SetParameter(0, amplitude)
    function.SetParameter(1, length)

    return FitResult(
        name="exponential_damping",
        equation="A(x) = A0*exp(-x/L)",
        parameters={"amplitude": amplitude, "length": float(length)},
        errors={"amplitude": amplitude_error, "length": length_error},
        r2=_r2(y[positive], model[positive]),
        n_points=int(positive.sum()),
        function=function,
    )


def lorentzian(f, v) -> FitResult:
    f = np.asarray(f, dtype=float)
    v = np.asarray(v, dtype=float)
    peak = int(np.argmax(v))
    baseline = float(np.min(v))
    amplitude = float(np.max(v)) - baseline
    width = max(float(np.max(f) - np.min(f)) / 10.0, 1e-9)
    return _fit(
        "lorentzian",
        "V(f) = c + A*(w/2)^2/((f-f0)^2 + (w/2)^2)",
        f,
        v,
        "[3]+[2]*(0.5*[1])**2/((x-[0])**2+(0.5*[1])**2)",
        [float(f[peak]), width, amplitude, baseline],
        ["centre", "width", "amplitude", "baseline"],
        limits={
            0: (float(np.min(f)), float(np.max(f))),
            1: (1e-3, float(np.max(f) - np.min(f))),
            2: (0.0, 5.0 * amplitude),
            3: (0.0, 2.0 * float(np.max(v))),
        },
    )


def custom(x, y, model, initial, parameter_names, equation="model", limits=None, xmin=None, xmax=None) -> FitResult:
    return _fit(
        "custom",
        equation,
        x,
        y,
        model,
        initial,
        parameter_names,
        limits=limits,
        xmin=xmin,
        xmax=xmax,
    )
