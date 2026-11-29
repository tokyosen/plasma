from __future__ import annotations

from array import array
from pathlib import Path

import ROOT

PALETTE = (
    ROOT.TColor.GetColor("#2563EB"),
    ROOT.TColor.GetColor("#DC2626"),
    ROOT.TColor.GetColor("#059669"),
    ROOT.TColor.GetColor("#7C3AED"),
    ROOT.TColor.GetColor("#D97706"),
    ROOT.TColor.GetColor("#0891B2"),
    ROOT.TColor.GetColor("#6B7280"),
)

MARKERS = (20, 21, 22, 33, 23, 34, 24)

INK = ROOT.TColor.GetColor("#1F2937")
MUTED = ROOT.TColor.GetColor("#6B7280")
GRID = ROOT.TColor.GetColor("#D1D5DB")


def apply_style() -> None:
    ROOT.gROOT.SetBatch(True)
    style = ROOT.gStyle
    style.SetOptStat(0)
    style.SetOptFit(0)
    style.SetCanvasColor(ROOT.kWhite)
    style.SetFrameFillColor(ROOT.kWhite)
    style.SetFrameLineWidth(1)
    style.SetTitleFont(42, "t")
    style.SetTitleSize(0.048, "t")
    style.SetTitleFont(42, "x")
    style.SetTitleFont(42, "y")
    style.SetTitleSize(0.046, "x")
    style.SetTitleSize(0.046, "y")
    style.SetTitleOffset(1.10, "x")
    style.SetTitleOffset(1.35, "y")
    style.SetLabelFont(42, "x")
    style.SetLabelFont(42, "y")
    style.SetLabelSize(0.040, "x")
    style.SetLabelSize(0.040, "y")
    style.SetTickLength(0.018, "x")
    style.SetTickLength(0.018, "y")
    style.SetGridStyle(3)
    style.SetGridColor(ROOT.kGray + 2)
    style.SetGridWidth(1)
    style.SetLegendFont(42)
    style.SetLegendTextSize(0.032)
    style.SetLineWidth(2)
    style.SetMarkerSize(1.1)


_WINDOW_OFFSETS = None


def _window_offsets():
    global _WINDOW_OFFSETS
    if _WINDOW_OFFSETS is None:
        probe = ROOT.TCanvas("_canvas_probe", "", 200, 200)
        _WINDOW_OFFSETS = (200 - probe.GetWw(), 200 - probe.GetWh())
        probe.Close()
    return _WINDOW_OFFSETS


def canvas(name: str, width: int = 1200, height: int = 1050):
    offset_width, offset_height = _window_offsets()
    canvas_ = ROOT.TCanvas(name, "", width + offset_width, height + offset_height)
    canvas_.SetLeftMargin(0.15)
    canvas_.SetRightMargin(0.05)
    canvas_.SetBottomMargin(0.15)
    canvas_.SetTopMargin(0.10)
    canvas_.SetTicks(1, 1)
    canvas_.SetGridx()
    canvas_.SetGridy()
    return canvas_


def graph(x, y, title: str = "", color=None, marker: int = 20, line: bool = True, name: str = "graph"):
    xs = [float(item) for item in x]
    ys = [float(item) for item in y]
    if color is None:
        color = PALETTE[0]
    graph_ = ROOT.TGraph(len(xs), array("d", xs), array("d", ys))
    graph_.SetName(name)
    graph_.SetTitle(title)
    graph_.SetMarkerStyle(marker)
    graph_.SetMarkerSize(1.1)
    graph_.SetMarkerColor(color)
    graph_.SetLineColor(color)
    graph_.SetLineWidth(2 if line else 0)
    return graph_


def set_range(graph_, xmin=None, xmax=None, ymin=None, ymax=None) -> None:
    if xmin is not None and xmax is not None:
        graph_.GetXaxis().SetLimits(float(xmin), float(xmax))
    if ymin is not None:
        graph_.SetMinimum(float(ymin))
    if ymax is not None:
        graph_.SetMaximum(float(ymax))


def legend(entries, x1: float = 0.62, y2: float = 0.86, x2: float = 0.93, text_size: float = 0.032):
    count = len(entries)
    height = min(0.55, 0.058 * count + 0.025)
    if y2 - height < 0.16:
        y2 = 0.16 + height
    legend_ = ROOT.TLegend(x1, y2 - height, x2, y2)
    legend_.SetBorderSize(0)
    legend_.SetMargin(0.08)
    legend_.SetFillStyle(0)
    legend_.SetTextFont(42)
    legend_.SetTextSize(text_size)
    for obj, label, option in entries:
        legend_.AddEntry(obj, label, option)
    return legend_


def note(lines, position: str = "upper left", text_size: float = 0.030):
    lines = [line for line in lines if line]
    longest = max((len(line) for line in lines), default=0)
    width = min(0.60, 0.0115 * longest + 0.04)
    height = min(0.42, 0.045 * len(lines) + 0.025)
    if position == "upper left":
        x, y = 0.17, 0.87
    elif position == "upper right":
        x, y = 0.93 - width, 0.87
    elif position == "lower left":
        x, y = 0.17, 0.17 + height
    else:
        x, y = 0.93 - width, 0.17 + height
    pave = ROOT.TPaveText(x, y - height, x + width, y, "NDC")
    pave.SetFillColor(ROOT.kWhite)
    pave.SetFillStyle(1001)
    pave.SetBorderSize(1)
    pave.SetLineColor(GRID)
    pave.SetTextFont(42)
    pave.SetTextSize(text_size)
    pave.SetTextAlign(12)
    for line in lines:
        pave.AddText(line)
    return pave


def line(x1, y1, x2, y2, color=None, style: int = 2, width: int = 1):
    if color is None:
        color = MUTED
    line_ = ROOT.TLine(float(x1), float(y1), float(x2), float(y2))
    line_.SetLineColor(color)
    line_.SetLineStyle(style)
    line_.SetLineWidth(width)
    return line_


def arrow(x1, y1, x2, y2, color=None, width: int = 1, size: float = 0.018):
    if color is None:
        color = MUTED
    arrow_ = ROOT.TArrow(float(x1), float(y1), float(x2), float(y2), float(size), "<>")
    arrow_.SetLineColor(color)
    arrow_.SetLineWidth(width)
    return arrow_


def marker_at(x, y, color=None, marker: int = 29, size: float = 1.8):
    if color is None:
        color = PALETTE[1]
    point = ROOT.TGraph(1, array("d", [float(x)]), array("d", [float(y)]))
    point.SetMarkerStyle(marker)
    point.SetMarkerSize(size)
    point.SetMarkerColor(color)
    return point


def save(canvas_, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas_.SaveAs(str(path))
    canvas_.SaveAs(str(path.with_suffix(".root")))
    canvas_.Close()
    return path
