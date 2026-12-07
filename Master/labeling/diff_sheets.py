"""Record what changed between two copies of the returned labeling sheets: ids and label values only.

  python3 labeling/diff_sheets.py OLD_DIR NEW_DIR --out results/labeling/labeler_edits_<date>.csv

Use it when labelers correct their own sheets after a round. OLD_DIR and NEW_DIR each hold
coding_*.xlsx (local only: they carry conversation text). The output (committed) has one row per
changed label cell, and one row per case removed from or added to a sheet:
  sheet, item_id, column, before, after
A removed case is written as column `(row)`, before `present`, after `removed`. The text columns
are never compared or written, and a change to `notes` is written only as blank / text / edited text.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling.common import READ_COLS, cell, read_sheet, write_sheet  # noqa: E402

COLS = ["sheet", "item_id", "column", "before", "after"]


def diff(old_path, new_path):
    ocols, orows = read_sheet(old_path)
    ncols, nrows = read_sheet(new_path)
    old = {cell(r.get("item_id")): r for r in orows if cell(r.get("item_id"))}
    new = {cell(r.get("item_id")): r for r in nrows if cell(r.get("item_id"))}
    labels = [c for c in ocols if c not in READ_COLS and c in ncols]
    name, out = Path(new_path).name, []
    for item in old:
        if item not in new:
            out.append({"sheet": name, "item_id": item, "column": "(row)", "before": "present", "after": "removed"})
            continue
        for c in labels:
            b, a = cell(old[item].get(c)), cell(new[item].get(c))
            if b != a:
                if c == "notes":                       # free text can quote the conversation
                    b, a = ("text" if b else "blank"), ("text" if a else "blank")
                    a = "edited text" if a == b == "text" else a
                out.append({"sheet": name, "item_id": item, "column": c, "before": b, "after": a})
    for item in new:
        if item not in old:
            out.append({"sheet": name, "item_id": item, "column": "(row)", "before": "absent", "after": "added"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("old_dir")
    ap.add_argument("new_dir")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = []
    for new_path in sorted(Path(a.new_dir).glob("coding_*.xlsx")):
        old_path = Path(a.old_dir) / new_path.name
        if not old_path.exists():
            sys.exit(f"{old_path} not found: both folders need the same sheet names")
        rows += diff(old_path, new_path)
    write_sheet(a.out, COLS, rows)
    print(f"{len(rows)} change(s) -> {a.out}")
    return rows


if __name__ == "__main__":
    main()
