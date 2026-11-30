# VESPA plasma analysis

## Requirements

- Python 3.12 (PyROOT does not support the system Python 3.14)
- `uv` (or any Python 3.12 environment with ROOT, matplotlib and scipy)

## Install

Run from the repository root:

```bash
uv venv --python 3.12 .venv
uv pip install -r code/requirements.txt
```

## Run

```bash
.venv/bin/python code/main.py              # all steps A-F
.venv/bin/python code/main.py --only A     # a single step
.venv/bin/python code/main.py --list       # list configured steps
.venv/bin/python code/main.py --verbose    # show tracebacks
```

Without a local venv:

```bash
uv run --python 3.12 --with root --with numpy --with openpyxl python code/main.py
```

### Interactive Langmuir refit (legacy GUI)

```bash
.venv/bin/python code/main.py --langmuir-gui data/vespa/group26/30-1.csv
```


## Outputs

- `code/output/<step>/` — every figure saved as `.png` and `.root`
- `code/output/results.json` — all values and fit parameters
- `code/output/summary.md` — tables and links to both figure formats

Configurations are in `code/config/`, one JSON file per step.

