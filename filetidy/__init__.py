"""filetidy — organize a messy folder into subfolders. Dry-run by default."""

from .core import apply_plan, classify, plan, undo, CATEGORIES, MANIFEST_NAME

__version__ = "0.2.0"

__all__ = ["apply_plan", "classify", "plan", "undo", "CATEGORIES", "MANIFEST_NAME", "__version__"]
