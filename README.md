# Python File Automation Toolkit
[![Tests](https://github.com/Emxq7/-python-automation-toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/Emxq7/-python-automation-toolkit/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A command-line file inventory and organization utility with explicit execution controls, collision-safe destination handling, and reliable CSV reporting.

## Capabilities

- Deterministic inventory of regular files with normalized extensions and file sizes.
- Optional recursive traversal.
- Symlink exclusion and inaccessible-path diagnostics.
- CSV report generation using atomic file replacement.
- Dry-run behavior by default.
- Explicit `--apply` switch for file moves.
- Collision-safe destination naming; existing files are not overwritten.
- Unit tests for inventory, reporting, collisions, and organization behavior.

## Requirements

Python 3.10 or later. Runtime uses the Python standard library.

## Usage

```bash
python main.py /path/to/folder
python main.py /path/to/folder --recursive
python main.py /path/to/folder --report output/inventory.csv
python main.py /path/to/folder --recursive --apply
```

The default mode only creates a report. File movement occurs only when `--apply` is supplied. Review the report before applying changes. Use only directories you own or are authorized to manage, and maintain backups for important data.

## Execution model

The tool first builds a stable inventory, then writes the report. When `--apply` is enabled, inventory records are moved into extension-named folders under the selected root. Files already in their corresponding destination folder are left in place. Destination names are made unique to avoid overwriting existing files.

## Tests

```bash
python -m unittest discover -s . -p "test_*.py" -v
```

## Operational notes

- Symlinks are excluded from file operations.
- Files that become unavailable after inventory are skipped with a warning.
- The report contains absolute paths from the scanned environment.
- A move can still be interrupted by filesystem errors; review output and retain backups when organizing important directories.

## License

MIT. See [LICENSE](LICENSE).
