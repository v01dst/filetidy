# filetidy

Organize any messy folder (Downloads, Desktop...) into subfolders in one command.
Dry-run by default, undoable, zero dependencies.

```bash
python -m filetidy ~/Downloads            # dry-run plan
python -m filetidy ~/Downloads --apply    # actually move
python -m filetidy ~/Downloads --undo     # reverse the last run
```

## Grouping modes (`--by`)

| Mode | Result |
|---|---|
| `category` (default) | Images / Documents / Audio / Video / Archives / Code / Spreadsheets / Installers / Other |
| `ext` | one folder per extension (`JPG/`, `PDF/`...) |
| `date` | `YYYY-MM` folders from the file's modified time |
| `size` | `< 1 MB`, `1-100 MB`, `> 100 MB` |

Options: `--recursive`, `--include-hidden`. Hidden dotfiles and symlinks are skipped
by default; name collisions get a `_1`, `_2` suffix instead of overwriting.

Every `--apply` writes `.filetidy-manifest.json` so `--undo` can restore the exact
original layout.

## Library

```python
from filetidy import plan, apply_plan, undo

moves = plan("Downloads", mode="category")          # dry-run by default
apply_plan("Downloads", moves, dry_run=False)
undo("Downloads")
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see `LICENSE`.
