"""Core logic for filetidy: plan and apply folder organization."""

import json
import os
import time
import shutil
from datetime import datetime
from pathlib import Path

MANIFEST_NAME = ".filetidy-manifest.json"

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".ico", ".tiff", ".heic"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".pages", ".epub"},
    "Spreadsheets": {".csv", ".tsv", ".xls", ".xlsx", ".ods"},
    "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus"},
    "Video": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Code": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".rs", ".go", ".rb", ".php",
             ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".toml", ".sh"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".apk"},
}

EXT_TO_CATEGORY = {ext: cat for cat, exts in CATEGORIES.items() for ext in exts}

SIZE_BUCKETS = [(1_000_000, "< 1 MB"), (100_000_000, "1-100 MB"), (float("inf"), "> 100 MB")]


def classify(path, mode="category"):
    """Return the destination subfolder name for `path` under `mode`."""
    path = Path(path)
    if mode == "category":
        return EXT_TO_CATEGORY.get(path.suffix.lower(), "Other")
    if mode == "ext":
        suffix = path.suffix.lower().lstrip(".")
        return suffix.upper() if suffix else "NoExtension"
    if mode == "date":
        stamp = datetime.fromtimestamp(path.stat().st_mtime)
        return stamp.strftime("%Y-%m")
    if mode == "size":
        size = path.stat().st_size
        for limit, label in SIZE_BUCKETS:
            if size < limit:
                return label
        return "> 100 MB"
    raise ValueError(f"unknown mode {mode!r} (expected category, ext, date, size)")


def plan(folder, mode="category", recursive=False, include_hidden=False, min_age=0):
    """Build a list of (source, destination) Path pairs. Nothing is moved."""
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(str(folder))
    candidates = []
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    for entry in iterator:
        if entry.is_dir() or entry.is_symlink():
            continue
        if entry.name == MANIFEST_NAME:
            continue
        if not include_hidden and entry.name.startswith("."):
            continue
        rel = entry.relative_to(folder)
        if len(rel.parts) > 1 and not recursive:
            continue
        if min_age and time.time() - entry.stat().st_mtime < min_age:
            continue
        dest_dir = folder / classify(entry, mode)
        if recursive and len(rel.parts) > 1 and rel.parts[0] == classify(entry, mode):
            continue
        dest = dest_dir / entry.name
        if dest == entry:
            continue
        candidates.append((entry, dest))
    candidates.sort(key=lambda pair: str(pair[0]).lower())
    return candidates


def _unique_path(dest):
    if not dest.exists():
        return dest
    stem, suffix = dest.stem, dest.suffix
    counter = 1
    while True:
        candidate = dest.with_name(f"{stem}_{counter}{suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def apply_plan(folder, moves, dry_run=True):
    """Execute planned moves (or just report them when dry_run). Returns performed moves."""
    folder = Path(folder)
    performed = []
    for src, dest in moves:
        final = _unique_path(dest)
        performed.append((src, final))
        if not dry_run:
            final.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(final))
    if not dry_run and performed:
        manifest = {str(final.relative_to(folder)): str(src.relative_to(folder))
                    for src, final in performed}
        (folder / MANIFEST_NAME).write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return performed


def undo(folder):
    """Reverse the last apply_plan using its manifest. Returns restored pairs."""
    folder = Path(folder)
    manifest_path = folder / MANIFEST_NAME
    if not manifest_path.exists():
        raise FileNotFoundError(f"no manifest found in {folder} — nothing to undo")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    restored = []
    for dest_rel, src_rel in manifest.items():
        dest = folder / dest_rel
        src = folder / src_rel
        if dest.exists():
            src.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dest), str(_unique_path(src)))
            restored.append((dest, src))
    manifest_path.unlink()
    return restored
