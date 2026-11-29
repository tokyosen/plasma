from __future__ import annotations

import argparse
import json
import subprocess
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plotting
from report import print_results, write_results, write_summary
from steps import discharge, filament, ion_acoustic, langmuir, rf, vacuum

MODULES = (vacuum, filament, discharge, rf, langmuir, ion_acoustic)
VALID_STEPS = {module.STEP for module in MODULES}

LEGACY_LANGMUIR = (
    Path(__file__).resolve().parent / "anlang_Rhode_Schwarz_RTH1004_vespa_lab.py"
)


def run_langmuir_gui(csv_path: Path | None = None) -> int:
    if not LEGACY_LANGMUIR.is_file():
        print(f"legacy Langmuir script not found: {LEGACY_LANGMUIR}", file=sys.stderr)
        return 1
    if csv_path is None:
        return subprocess.run([sys.executable, str(LEGACY_LANGMUIR)]).returncode

    csv_path = csv_path.resolve()
    if not csv_path.is_file():
        print(f"CSV file not found: {csv_path}", file=sys.stderr)
        return 1

    loader = (
        "import runpy\n"
        "import tkinter.filedialog as filedialog\n"
        f"filedialog.askopenfilename = lambda **kwargs: {str(csv_path)!r}\n"
        f"runpy.run_path({str(LEGACY_LANGMUIR)!r}, run_name='__main__')\n"
    )
    return subprocess.run(
        [sys.executable, "-c", loader], cwd=str(csv_path.parent)
    ).returncode


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="VESPA plasma laboratory analysis, following experimental activities A-F."
    )
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=None,
        help="directory holding the per-activity JSON files (default: code/config)",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        metavar="STEP",
        help="run only the given steps, e.g. --only A B",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list the configured steps and exit",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print the full traceback of failing steps",
    )
    parser.add_argument(
        "--langmuir-gui",
        nargs="?",
        const="",
        default=None,
        metavar="CSV",
        help="run the interactive legacy Langmuir refit, optionally for a given CSV",
    )
    return parser.parse_args(argv)


def load_configs(config_dir: Path) -> dict:
    configs: dict[str, tuple[Path, dict]] = {}
    for path in sorted(config_dir.glob("*.json")):
        config = json.loads(path.read_text())
        step = str(config.get("step", "")).strip().upper()
        if step not in VALID_STEPS:
            raise SystemExit(f"{path}: 'step' must be one of {sorted(VALID_STEPS)}")
        if step in configs:
            raise SystemExit(f"{path}: step {step} is already defined by {configs[step][0]}")
        configs[step] = (path, config)
    if not configs:
        raise SystemExit(f"no JSON configuration found in {config_dir}")
    return configs


def _empty_result(module, status: str, message: str, config: dict | None = None) -> dict:
    return {
        "step": module.STEP,
        "title": (config or {}).get("title", module.TITLE),
        "status": status,
        "message": message,
        "values": [],
        "tables": [],
        "figures": [],
        "warnings": [],
        "series": {},
    }


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.langmuir_gui is not None:
        csv_path = Path(args.langmuir_gui) if args.langmuir_gui else None
        return run_langmuir_gui(csv_path)

    code_dir = Path(__file__).resolve().parent
    root = code_dir.parent
    config_dir = args.config_dir or code_dir / "config"

    if not config_dir.is_dir():
        raise SystemExit(f"config directory not found: {config_dir}")

    configs = load_configs(config_dir)
    if args.list:
        for module in MODULES:
            path, _ = configs.get(module.STEP, (None, None))
            name = path.name if path else "-"
            print(f"{module.STEP}  {name:<22} {module.TITLE}")
        return 0

    selected = None
    if args.only:
        selected = {item.strip().upper() for item in args.only}
        unknown = selected - VALID_STEPS
        if unknown:
            raise SystemExit(f"unknown step(s): {', '.join(sorted(unknown))}")

    plotting.apply_style()
    results: dict[str, dict] = {}
    order: list[str] = []

    for module in MODULES:
        if selected is not None and module.STEP not in selected:
            continue
        order.append(module.STEP)

        if module.STEP not in configs:
            results[module.STEP] = _empty_result(
                module, "skipped", f"no configuration file for step {module.STEP}"
            )
            continue

        path, config = configs[module.STEP]
        print(f"[{module.STEP}] {config.get('title', module.TITLE)}  ({path.name})")
        try:
            results[module.STEP] = module.run(config, root, results)
        except Exception as exc:
            results[module.STEP] = _empty_result(
                module, "failed", f"{type(exc).__name__}: {exc}", config
            )
            if args.verbose:
                traceback.print_exc()

    print_results(results, order)
    output_dir = code_dir / "output"
    write_results(output_dir / "results.json", results, order)
    write_summary(output_dir / "summary.md", results, order)
    print()
    print(f"results: {output_dir / 'results.json'}")
    print(f"summary: {output_dir / 'summary.md'}")

    return 1 if any(result["status"] == "failed" for result in results.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
