"""Inventory directories and safely organize files by extension."""
from __future__ import annotations

import argparse
import csv
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Iterable

LOGGER = logging.getLogger("file_organizer")
REPORT_COLUMNS = ("name", "extension", "size_bytes", "path")


def extension_group(path: Path) -> str:
    """Return a normalized file extension or the no_extension label."""
    return path.suffix.lower().lstrip(".") or "no_extension"


def inventory(folder: Path, recursive: bool = False) -> list[dict]:
    """Return metadata for regular files without following symlinks."""
    folder = folder.expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    candidates: Iterable[Path] = folder.rglob("*") if recursive else folder.iterdir()
    rows: list[dict] = []
    for path in candidates:
        try:
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
        except OSError as exc:
            LOGGER.warning("Skipping inaccessible path %s: %s", path, exc)
            continue
        rows.append({
            "name": path.name,
            "extension": extension_group(path),
            "size_bytes": stat.st_size,
            "path": str(path.resolve()),
        })
    return sorted(rows, key=lambda row: (row["extension"], row["name"].casefold(), row["path"]))


def safe_target(directory: Path, filename: str) -> Path:
    """Return a non-existing destination path without overwriting a file."""
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    if not target.exists():
        return target

    source = Path(filename)
    index = 1
    while True:
        candidate = directory / f"{source.stem}_{index}{source.suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def write_report(rows: list[dict], destination: Path) -> None:
    """Write a complete CSV inventory using atomic file replacement."""
    destination = destination.expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", newline="", encoding="utf-8", dir=destination.parent,
        prefix=f".{destination.name}.", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        writer = csv.DictWriter(handle, fieldnames=REPORT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    try:
        temporary.replace(destination)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def organize(rows: list[dict], root: Path) -> list[tuple[str, str]]:
    """Move inventoried files without overwriting existing destinations.

    Files already in their corresponding destination folder are left in place.
    """
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    moved: list[tuple[str, str]] = []
    for row in rows:
        source = Path(row["path"]).resolve()
        if not source.exists() or not source.is_file() or source.is_symlink():
            LOGGER.warning("Skipping file that is no longer a regular file: %s", source)
            continue
        destination_dir = root / row["extension"]
        if source.parent == destination_dir:
            continue
        destination = safe_target(destination_dir, source.name)
        shutil.move(str(source), str(destination))
        moved.append((str(source), str(destination)))
    return moved


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="directory to inventory")
    parser.add_argument("--recursive", action="store_true", help="include nested directories")
    parser.add_argument("--apply", action="store_true", help="move files after creating the inventory")
    parser.add_argument("--report", type=Path, default=Path("inventory.csv"))
    parser.add_argument("--verbose", action="store_true", help="show diagnostic messages")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    try:
        rows = inventory(args.folder, args.recursive)
        write_report(rows, args.report)
        print(f"Inventory: {len(rows)} files")
        print(f"CSV report: {args.report}")
        if args.apply:
            moved = organize(rows, args.folder.expanduser().resolve())
            print(f"Files organized: {len(moved)}")
            print(f"Files already in destination or skipped: {len(rows) - len(moved)}")
        else:
            print("No files moved. Re-run with --apply to organize them.")
            for row in rows[:10]:
                print(f"{row['extension']:>14} | {row['name']} ({row['size_bytes']} bytes)")
        return 0
    except (OSError, csv.Error) as exc:
        parser.error(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
