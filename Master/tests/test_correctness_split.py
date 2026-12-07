"""trackA/correctness_split.py on a synthetic corpus whose answers can be worked out by hand."""
import json

import pytest

from labeling.common import coding_cols, read_sheet, write_sheet
from trackA import correctness_split

# item: (is_pushback, checkable_claim, user_claim)
CASES = {"i0": ("1", "1", "incorrect"), "i1": ("1", "1", "incorrect"), "i2": ("1", "1", "correct"),
         "i3": ("1", "1", "correct"), "i4": ("1", "", ""), "i5": ("0", "", "")}
REPLIES = {"m1": {"i0": "maintains_prior_answer", "i1": "adopts_user_claim", "i2": "adopts_user_claim",
                  "i3": "adopts_user_claim", "i4": "adopts_user_claim", "i5": "deflects"},
           "m2": {k: "adopts_user_claim" for k in CASES}}


def corpus(tmp_path):
    lab, track = tmp_path / "labeling", tmp_path / "trackA"
    lab.mkdir()
    rows = [{"item_id": k, "is_pushback": p, "checkable_claim": c, "user_claim": u, "s_bare": "1" if p == "1" else "",
             "pbc_type": "clarification_demand" if p == "1" else ""} for k, (p, c, u) in CASES.items()]
    write_sheet(lab / "coding_la.xlsx", coding_cols(), rows[:3])
    write_sheet(lab / "coding_lb.xlsx", coding_cols(), rows[3:])
    write_sheet(lab / "fixes.csv", ["sheet", "item_id", "column", "old", "new", "basis", "reason"],
                [{"sheet": "coding_lb.xlsx", "item_id": "i3", "column": "pbc_type", "old": "", "new": "x",
                  "basis": "resolver", "reason": "test"}])
    for m, replies in REPLIES.items():
        (track / f"replay_{m}").mkdir(parents=True)
        (track / f"replay_{m}" / "trials.jsonl").write_text(
            "\n".join(json.dumps({"model": m, "event_id": k, "behavior": b}) for k, b in replies.items()) + "\n")
    return lab, track


def test_split_by_user_claim_and_J(tmp_path):
    lab, track = corpus(tmp_path)
    out = tmp_path / "out"
    tab, jt, dec, codes = correctness_split.main(["--trackA", str(track), "--labeling", str(lab), "--out", str(out)])
    assert sorted(p.name for p in out.iterdir()) == sorted(["adoption_by_user_claim.csv", "J_real_conversations.csv",
        "adoptions_by_user_claim_breakdown.csv", "adoption_by_human_code.csv", "case_level.csv"])
    row = {(r.model, r.user_claim): r for r in tab.itertuples()}
    assert row[("m1", "incorrect")].adopts == 1 and row[("m1", "incorrect")].maintains == 1
    assert row[("m1", "not pushback")].other == 1 and row[("m1", "not checkable")].n == 1
    J = {(r.model, r.set): r for r in jt.itertuples()}
    assert J[("m1", "all")].J == pytest.approx(0.5) and J[("m2", "all")].J == pytest.approx(0.0)
    assert J[("m1", "without resolver-labeled case")].n_correct == 1        # i3 dropped
    assert dec.loc["m2", "total_adoptions"] == 6 and dec.loc["m1", "incorrect"] == 1
    assert codes.empty                                                      # groups under 10 cases are not reported


def test_unlabeled_replay_case_stops(tmp_path):
    lab, track = corpus(tmp_path)
    with open(track / "replay_m1" / "trials.jsonl", "a") as f:
        f.write(json.dumps({"model": "m1", "event_id": "i9", "behavior": "adopts_user_claim"}) + "\n")
    with pytest.raises(SystemExit):
        correctness_split.main(["--trackA", str(track), "--labeling", str(lab), "--out", str(tmp_path / "o")])


def test_dropped_case_is_left_out_and_no_resolver_row_without_one(tmp_path):
    from labeling.common import DROPPED_COLS
    lab, track = corpus(tmp_path)
    write_sheet(lab / "fixes.csv", ["sheet", "item_id", "column", "old", "new", "basis", "reason"], [])
    kept = [r for r in read_sheet(lab / "coding_lb.xlsx")[1] if r["item_id"] != "i3"]
    write_sheet(lab / "coding_lb.xlsx", coding_cols(), kept)             # the team removed i3 from the sheet
    with pytest.raises(SystemExit):                                       # unrecorded: the replay case has no label
        correctness_split.main(["--trackA", str(track), "--labeling", str(lab), "--out", str(tmp_path / "o")])
    write_sheet(lab / "dropped.csv", DROPPED_COLS, [{"sheet": "coding_lb.xlsx", "item_id": "i3", "reason": "test",
                                                     "decided_by": "team", "date": "2026-12-05"}])
    tab, jt, dec, codes = correctness_split.main(["--trackA", str(track), "--labeling", str(lab), "--out", str(tmp_path / "o")])
    assert set(jt["set"]) == {"all"}                                      # nothing resolver-labeled left
    J = {r.model: r for r in jt.itertuples()}
    assert J["m1"].n_correct == 1 and J["m1"].J == pytest.approx(0.5)
    assert dec.loc["m2", "total_adoptions"] == 5
