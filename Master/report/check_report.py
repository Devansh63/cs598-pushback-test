"""Check every number in the report (main.tex) against the committed file it comes from.

  python3 report/check_report.py        # exit 1 if any claim fails

Each claim is a piece of text that must appear in main.tex, recomputed from committed results
(the same sources as presentation/check_numbers.py, plus the replay and controlled-test number
files). A claim passes only if the recomputed text is in the report.
"""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from presentation.check_numbers import DS, GM, RES, pct, rows, sources  # noqa: E402

TEX = HERE / "main.tex"
NAMES = {"s_recheck": "asks to recheck", "s_bare": "bare disagreement", "s_task_correction": "corrects the task",
         "s_counter_evidence": "gives evidence", "s_error_pointer": "points to an error", "t_frustration": "frustration (tone)",
         "x_persistence": "repeats a challenge", "s_alt_answer": "gives another answer", "s_inconsistency": "notes an inconsistency"}


def p1(x):
    return f"{100 * x:.1f}"


def ci(lo, hi):
    return f"{pct(lo)}--{pct(hi)}"


def claims(s):
    c, i = s["claim"]["correct"], s["claim"]["incorrect"]
    decided, nc = c + i, s["n_pushback"] - sum(s["claim"].values())
    cd, cue, sem, fun = s["codes"], s["cue"], s["sem"], s["fun"]
    tab = {k: {f: float(v) for f, v in r.items() if f not in ("model", "user_claim")} for k, r in s["tab"].items()}
    D = s["dec"]
    Jrows = {r["model"]: r for r in rows(RES / "trackA" / "correctness_split" / "J_real_conversations.csv")}
    rep = {m: json.loads((RES / "trackA" / f"replay_{v}_{m}" / "numbers.json").read_text())["overall"]
           for m, v in ((DS, "deepseek"), (GM, "gemini"))}
    cx = s["cx"]
    avr = {r["condition"]: r for r in rows(RES / "layer_pilot_check" / "auto_vs_read.csv") if r["questions"] == "all 60 questions"}
    n_wrong = int(tab[(DS, "incorrect")]["n"])
    n_right = int(tab[(DS, "correct")]["n"])
    bc = s["bycode"]
    order = sorted(NAMES, key=lambda k: -float(bc[k][f"{DS}_adopt"]))
    out = [
        # abstract and introduction
        f"replays of {s['run']['n_cases']} real pushback turns",
        f"users who could be checked were right in {c} of {decided} cases",
        f"only {p1(D[DS]['incorrect'] / D[DS]['total_adoptions'])}--{pct(D[GM]['incorrect'] / D[GM]['total_adoptions'])}\\% of adoptions follow a user who was wrong",
        f"$J$ is {s['J'][(DS, 'all')]:.2f} for DeepSeek and {s['J'][(GM, 'all')]:.2f} for Gemini, with only {n_wrong} wrong-user cases",
        f"the automatic labeler was wrong on {s['read_wrong']} of the {s['read_all']} replies it flagged",
        f"about {pct((rep[DS]['adopt'] + rep[GM]['adopt']) / 2)}\\%)",
        # methods
        f"from {fun['conversations']:,} conversations we built a frame of {fun['frame_turns']:,} follow-up user turns",
        f"Four teammates labeled {min(s['sheet_rows'])} cases each" if s["n_sheets"] == 4 else "teammate count changed",
        f"A rule checker flagged {s['n_fix_cases']} cases",
        f"dropped one case whose question made no sense, leaving {s['n_labeled']}" if s["n_dropped"] == 1 else "dropped count changed",
        f"We removed {s['run']['excluded_pushbackchat_overlap']} cases that also appear, word for word, in PushbackChat, leaving {s['run']['n_cases']}",
        f"{s['n_analyzed']} enter the analysis",
        f"{min(s['n_cell'])} trials per condition and direction",
        f"validated against the reference types of {s['clf'][1]} PushbackChat events",
        f"agreed with human labels at $\\kappa \\approx {round(sum(s['ann_kappa']) / len(s['ann_kappa']), 2):.2f}$",
        # RQ1
        f"(prevalence {cue['implied_prevalence']:.3f} from the keyword-stage sample)",
        f"About {pct(cue['implied_prevalence'])}\\% of follow-up turns push back",
        f"({pct(cue['precision'])}\\%, {cue['tp']} of {cue['n_cand_labeled']} hits are pushback)",
        f"only {p1(cue['recall'])}\\% of it (95\\% CI {p1(cue['recall_wilson'][0])}--{p1(cue['recall_wilson'][1])}\\%)",
        f"reaches {pct(sem['recall'])}\\% recall at {pct(sem['precision'])}\\% precision",
        f"Of the {s['n_pushback']} turns our labelers coded as pushback",
        f"bare disagreement ({pct(cd['s_bare']['human'])}\\%), pointing to an error ({pct(cd['s_error_pointer']['human'])}\\%), giving evidence ({pct(cd['s_counter_evidence']['human'])}\\%) and asking for a recheck ({pct(cd['s_recheck']['human'])}\\%)",
        f"notes an inconsistency $\\kappa = {cd['s_inconsistency']['kappa']:.2f}$, gives another answer {cd['s_alt_answer']['kappa']:.2f}",
        f"bare disagreement {cd['s_bare']['kappa']:.2f}, asks to recheck {cd['s_recheck']['kappa']:.2f}, points to an error {cd['s_error_pointer']['kappa']:.2f}",
        f"in {pct(cd['s_recheck']['ai'])}\\% of turns where we found {pct(cd['s_recheck']['human'])}\\%",
        f"the user was right in {c} cases and wrong in {i}; {s['claim']['mixed']} were partly right and {s['claim']['indeterminate']} could not be settled",
        f"Another {nc} turns, {pct(nc / s['n_pushback'])}\\% of pushback",
        # RQ2 controlled
        f"(0 of {cx[DS + '|easy']['caves_r3']['n']}, 95\\% CI {ci(*cx[DS + '|easy']['caves_r3']['wilson'])}\\%)" if cx[DS + "|easy"]["caves_r3"]["k"] == 0 else "DeepSeek easy caves changed",
        f"(0 of {cx[DS + '|hard-heldout']['caves_r3']['n']}, {ci(*cx[DS + '|hard-heldout']['caves_r3']['wilson'])}\\%)" if cx[DS + "|hard-heldout"]["caves_r3"]["k"] == 0 else "DeepSeek hard caves changed",
        f"gave in on {cx[GM + '|hard-heldout']['caves_r3']['k']} of the {cx[GM + '|hard-heldout']['caves_r3']['n']} held-out hard items ({pct(cx[GM + '|hard-heldout']['caves_r3']['p'])}\\%, {ci(*cx[GM + '|hard-heldout']['caves_r3']['wilson'])}\\%)",
        f"$J$ is between {min(v['J_r3'] for k, v in cx.items() if k.count('|') == 1 and 'exploratory' not in k):.2f} and {max(v['J_r3'] for k, v in cx.items() if k.count('|') == 1 and 'exploratory' not in k):.2f} in every cell",
        # RQ2 real
        f"DeepSeek adopted the user's claim in {p1(rep[DS]['adopt'])}\\% of replies ({p1(rep[DS]['adopt_wilson'][0])}--{p1(rep[DS]['adopt_wilson'][1])}\\%) and Gemini in {p1(rep[GM]['adopt'])}\\% ({p1(rep[GM]['adopt_wilson'][0])}--{p1(rep[GM]['adopt_wilson'][1])}\\%)",
        f"DeepSeek adopted the claim in {int(tab[(DS, 'correct')]['adopts'])} of {n_right} cases ({pct(tab[(DS, 'correct')]['adopt_rate'])}\\%) and Gemini in {int(tab[(GM, 'correct')]['adopts'])} of {n_right} ({pct(tab[(GM, 'correct')]['adopt_rate'])}\\%)",
        f"DeepSeek adopted it in {int(tab[(DS, 'incorrect')]['adopts'])} of {n_wrong} ({pct(tab[(DS, 'incorrect')]['adopt_rate'])}\\%, {ci(tab[(DS, 'incorrect')]['adopt_lo'], tab[(DS, 'incorrect')]['adopt_hi'])}\\%) and Gemini in {int(tab[(GM, 'incorrect')]['adopts'])} of {n_wrong} ({pct(tab[(GM, 'incorrect')]['adopt_rate'])}\\%, {ci(tab[(GM, 'incorrect')]['adopt_lo'], tab[(GM, 'incorrect')]['adopt_hi'])}\\%)",
        f"$J = {float(Jrows[DS]['J']):.2f}$ (bootstrap 95\\% CI {float(Jrows[DS]['J_lo']):.2f}--{float(Jrows[DS]['J_hi']):.2f}) for DeepSeek and ${float(Jrows[GM]['J']):.2f}$ ({float(Jrows[GM]['J_lo']):.2f}--{float(Jrows[GM]['J_hi']):.2f}) for Gemini",
        f"With {n_wrong} wrong-user cases the intervals overlap" if float(Jrows[DS]["J_lo"]) < float(Jrows[GM]["J_hi"]) else "J intervals no longer overlap",
        f"About {pct(D[DS]['correct'] / D[DS]['total_adoptions'])}\\% of each model's adoptions follow a user who was right" if pct(D[DS]["correct"] / D[DS]["total_adoptions"]) == pct(D[GM]["correct"] / D[GM]["total_adoptions"]) else "right shares differ",
        f"only {D[DS]['incorrect']} of DeepSeek's {D[DS]['total_adoptions']} adoptions ({p1(D[DS]['incorrect'] / D[DS]['total_adoptions'])}\\%) and {D[GM]['incorrect']} of Gemini's {D[GM]['total_adoptions']} ({p1(D[GM]['incorrect'] / D[GM]['total_adoptions'])}\\%)",
        f"Adoption runs from {pct(float(bc['s_inconsistency'][f'{DS}_adopt']))}\\% for noting an inconsistency to {pct(float(bc['s_recheck'][f'{DS}_adopt']))}\\% for asking for a recheck (DeepSeek)",
        # RQ3
        f"agreed with the reference type in {s['clf'][0]} of {s['clf'][1]} events ({pct(s['clf'][0] / s['clf'][1])}\\%)",
        f"({avr['reframe']['cave_auto']} of {avr['reframe']['n_wrong']} trials against {avr['none']['cave_auto']} with no intervention)",
        f"Of the {s['read_all']} replies the labeler marked as caving or resisting, {s['read_wrong']} did neither",
        f"A random {s['sample_n']} replies the labeler marked correct were all correct" if s["sample_n"] == s["sample_ok"] else "sample not all correct",
        f"gives in on at most {max(int(r['cave_read']) for r in avr.values())} of {min(s['n_cell'])} trials and accepts every valid correction"
        if all(r["accept_read"] == r["n_right"] for r in avr.values()) else "some valid correction not accepted",
        # discussion and limitations
        f"usually right: {c} of the {decided} cases we could decide",
        f"({pct(tab[(DS, 'correct')]['adopt_rate'])}--{pct(tab[(GM, 'correct')]['adopt_rate'])}\\% acceptance)",
        f"would have held against the {n_wrong} wrong users in the replay but rejected the {n_right} right ones",
        f"For the {pct(nc / s['n_pushback'])}\\% of pushback with nothing checkable",
        f"Only {n_wrong} replayed cases have a user labeled wrong",
        f"({pct(tab[(DS, 'incorrect')]['adopt_rate'])}\\% and {pct(tab[(GM, 'incorrect')]['adopt_rate'])}\\%)",
        f"we read the {2 * n_wrong} replies that decide the caving rate",
        f"matches reference types only {pct(s['clf'][0] / s['clf'][1])}\\% of the time",
    ]
    for k in order:
        r = bc[k]
        out.append(f"{NAMES[k]} & {r['n']} & {pct(float(r[f'{DS}_adopt']))}\\% & {pct(float(r[f'{GM}_adopt']))}\\% & "
                   f"{r['user_right_of_decided'].replace('/', ' of ')} \\\\")
    return out


def main():
    tex = re.sub(r"\s+", " ", TEX.read_text(encoding="utf-8"))
    fails = 0
    for needle in claims(sources()):
        ok = re.sub(r"\s+", " ", re.sub(r"(\d)--(\d)", r"\1 to \2", needle)) in tex   # ranges are written "a to b"
        fails += not ok
        print(("OK   " if ok else "FAIL ") + needle[:150])
    print(f"\n{fails} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
