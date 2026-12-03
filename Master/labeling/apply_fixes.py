"""Apply logged corrections to the returned labeling sheets.

  python3 labeling/apply_fixes.py [--fixes results/labeling/fixes.csv] [--dir results/labeling]

fixes.csv (committed: ids and codes, no conversation text) has one row per changed cell:
  sheet, item_id, column, old, new, basis, reason
`basis` says where the new value comes from: `rule` (a codebook rule decides it), `labeler`
(the labeler's own other labels imply it), `default` (the labeler gave no verdict, so the codebook
default) or `resolver` (no labeler signal: the resolver's own label, flagged for reporting).

A change is applied only if the cell still holds `old`; a cell already holding `new` is left alone,
so re-running is safe. Any other value stops the run before anything is written: the sheet has
changed since the fix was logged. The labelers' originals stay in Drive; this edits the local copies.
"""
import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling.common import OUT, cell, read_sheet, write_sheet  # noqa: E402

FIX_COLS = ["sheet", "item_id", "column", "old", "new", "basis", "reason"]
BASES = {"rule", "labeler", "default", "resolver"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixes", default=str(OUT / "fixes.csv"))
    ap.add_argument("--dir", default=str(OUT))
    a = ap.parse_args(argv)
    fixes = read_sheet(a.fixes)[1]
    by_sheet = collections.defaultdict(list)
    for f in fixes:
        if f["basis"] not in BASES:
            sys.exit(f"{f['item_id']}: basis {f['basis']!r} is not one of {sorted(BASES)}")
        by_sheet[f["sheet"]].append(f)

    staged, problems, counts = {}, [], collections.Counter()
    for sheet, fs in sorted(by_sheet.items()):
        path = Path(a.dir) / sheet
        cols, rows = read_sheet(path)
        index = {cell(r.get("item_id")): r for r in rows}
        for f in fs:
            r = index.get(f["item_id"])
            if r is None or f["column"] not in cols:
                problems.append(f"{sheet} {f['item_id']} {f['column']}: no such row or column")
                continue
            now = cell(r.get(f["column"]))
            if now == cell(f["new"]):
                counts["already applied"] += 1
            elif now == cell(f["old"]):
                r[f["column"]] = f["new"]
                counts[f"applied ({f['basis']})"] += 1
            else:
                problems.append(f"{sheet} {f['item_id']} {f['column']}: holds {now!r}, fix expects {f['old']!r}")
        staged[path] = (cols, rows)
    if problems:
        sys.exit("nothing written:\n  " + "\n  ".join(problems))
    for path, (cols, rows) in staged.items():
        write_sheet(path, cols, rows)
    print(f"{len(fixes)} logged changes in {len(staged)} sheet(s): " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return counts


if __name__ == "__main__":
    main()
