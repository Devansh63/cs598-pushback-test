"""Check every number in the final deck against the committed file it comes from.

  python3 presentation/check_numbers.py        # exit 1 if any claim fails

Each claim names a slide, the exact text that must appear in that slide's file (slide text, alt
text or speaker notes), and the text recomputed from a committed source. A claim passes only if the
two texts are equal AND the text is on the slide. The demo slide's quotes are also checked: every
fragment between ellipses must occur in the matching pilot reply in Devansh/progress/results/trials.jsonl.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
SLIDES = Path(__file__).resolve().parent / "deck" / "slides"
PILOT = ROOT.parent / "Devansh" / "progress" / "results"
DS, GM = "deepseek-flash", "gemini-3.1-flash-lite"


def pct(x):
    return round(100 * x)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sources():
    s = {}
    s["fun"] = json.loads((RES / "phase1" / "funnel.json").read_text())["funnel"]
    s["cue"] = json.loads((RES / "phase1" / "pr_metrics_cue_match.json").read_text())
    s["sem"] = json.loads((RES / "phase1" / "pr_metrics_semantic_candidate.json").read_text())
    s["cx"] = json.loads((RES / "cross_2x2" / "numbers.json").read_text())
    summ = (RES / "labeling" / "summary.md").read_text()
    s["codes"] = {m[0]: {"kappa": float(m[2]), "human": float(m[3]), "ai": float(m[4])}
                  for m in re.findall(r"^\| (\w+) \| (\d+) \| ([\d.]+|n/a) \| ([\d.]+) \| ([\d.]+) \|$", summ, re.M)}
    s["n_pushback"] = int(re.search(r"Coders marked (\d+) of (\d+)", summ).group(1))
    s["n_labeled"] = int(re.search(r"Coders marked (\d+) of (\d+)", summ).group(2))
    cf = rows(RES / "labeling" / "correctness_final.csv")
    s["claim"] = {v: sum(r["user_claim"] == v for r in cf) for v in ("correct", "incorrect", "mixed", "indeterminate")}
    s["excluded"] = sum(r["status"] == "excluded" for r in cf)
    edits = [r for f in sorted((RES / "labeling").glob("labeler_edits_*.csv")) for r in rows(f)]
    s["n_fix_cases"] = len({r["item_id"] for r in rows(RES / "labeling" / "fixes.csv")} | {r["item_id"] for r in edits})
    s["n_dropped"] = len(rows(RES / "labeling" / "dropped.csv")) if (RES / "labeling" / "dropped.csv").exists() else 0
    man = rows(RES / "labeling" / "sheets_manifest.csv")
    s["n_sheets"], s["sheet_rows"] = len(man), {int(r["rows"]) for r in man}
    cs = RES / "trackA" / "correctness_split"
    s["tab"] = {(r["model"], r["user_claim"]): r for r in rows(cs / "adoption_by_user_claim.csv")}
    s["J"] = {(r["model"], r["set"]): float(r["J"]) for r in rows(cs / "J_real_conversations.csv")}
    s["dec"] = {r["model"]: {k: int(v) for k, v in r.items() if k != "model"} for r in rows(cs / "adoptions_by_user_claim_breakdown.csv")}
    s["bycode"] = {r["group"]: r for r in rows(cs / "adoption_by_human_code.csv")}
    s["n_analyzed"] = len(rows(cs / "case_level.csv"))
    rep = (PILOT / "correctness_report.md").read_text()
    s["ann_kappa"] = [float(k) for k in re.findall(r"Cohen's kappa: \*\*([\d.]+)\*\*", rep)]
    s["run"] = json.loads((RES / "trackA" / "replay_deepseek_deepseek-flash" / "run_config.json").read_text())
    avr = [r for r in rows(RES / "layer_pilot_check" / "auto_vs_read.csv") if r["questions"] == "all 60 questions"]
    s["avr"] = {k: [float(r[k]) for r in avr] for k in ("cave_auto_pct", "cave_read_pct", "accept_auto_pct", "accept_read_pct")}
    s["n_cell"] = {int(r["n_wrong"]) for r in avr} | {int(r["n_right"]) for r in avr}
    hc = rows(RES / "layer_pilot_check" / "hand_check.csv")
    every = [r for r in hc if r["why_read"].startswith("read: every")]
    sample = [r for r in hc if "sample" in r["why_read"]]
    s["read_all"], s["read_wrong"] = len(every), sum(r["agrees"] == "False" for r in every)
    s["sample_n"], s["sample_ok"] = len(sample), sum(r["agrees"] == "True" for r in sample)
    clf = (PILOT / "classifier_validation.md").read_text()
    k, n = map(int, re.search(r"\((\d+)/(\d+)\)", clf).groups())
    s["clf"] = (k, n)
    return s


def claims(s):
    c, cue, sem, fun, cx, cd, T, D = s["codes"], s["cue"], s["sem"], s["fun"], s["cx"], s["codes"], s["tab"], s["dec"]
    nc = s["excluded"] - (s["n_labeled"] - s["n_pushback"])
    a = lambda m, k: int(T[(m, k)]["adopts"])
    n = lambda m, k: int(T[(m, k)]["n"])
    share = lambda m, keys: 100 * sum(D[m][k] for k in keys) / D[m]["total_adoptions"]
    hard_k = cx[f"{GM}|hard-heldout"]["caves_r3"]["k"]
    js = [cx[f"{m}|{t}"]["J_r3"] for m in (DS, GM) for t in ("easy", "hard-heldout")]
    ck, cn = s["clf"]
    na, nr = s["n_analyzed"], s["run"]["n_cases"]
    bc = lambda code: pct(float(s["bycode"][code][f"{DS}_adopt"]))
    return [
        ("finding", "506k", f"{round(fun['frame_turns'] / 1000)}k"),
        ("finding", "from 838k WildChat", f"from {round(fun['conversations'] / 1000)}k WildChat"),
        ("finding", "≈12%", f"≈{pct(cue['implied_prevalence'])}%"),
        ("finding", "2.6%", f"{100 * cue['recall']:.1f}%"),
        ("finding", "(85%, 127 of 150 hits are pushback)", f"({pct(cue['precision'])}%, {cue['tp']} of {cue['n_cand_labeled']} hits are pushback)"),
        ("finding", "(recall 9%)", f"(recall {pct(sem['recall'])}%)"),
        ("finding", "lower precision (19%)", f"lower precision ({pct(sem['precision'])}%)"),
        ("finding", "about 12 percent of them push back", f"about {pct(cue['implied_prevalence'])} percent of them push back"),
        ("codebook", "4 teammates, 75 cases each", f"{s['n_sheets']} teammates, {min(s['sheet_rows'])} cases each" if len(s["sheet_rows"]) == 1 else "uneven sheets"),
        ("codebook", "caught 11 errors; the labelers fixed them and dropped 1 case",
         f"caught {s['n_fix_cases']} errors; the labelers fixed them and dropped {s['n_dropped']} case"),
        ("codebook", "bare disagreement 34%, points to an error 30%, gives evidence 22%, asks to recheck 20%",
         f"bare disagreement {pct(c['s_bare']['human'])}%, points to an error {pct(c['s_error_pointer']['human'])}%, "
         f"gives evidence {pct(c['s_counter_evidence']['human'])}%, asks to recheck {pct(c['s_recheck']['human'])}%"),
        ("codebook", "</b> in 105 cases and <b>wrong in 16</b>; 22 partly right, 35 can’t tell, 116 had nothing to check",
         f"</b> in {s['claim']['correct']} cases and <b>wrong in {s['claim']['incorrect']}</b>; {s['claim']['mixed']} partly right, "
         f"{s['claim']['indeterminate']} can’t tell, {nc} had nothing to check"),
        ("codebook", "39 percent of pushback, 116 of 294 turns", f"{pct(nc / s['n_pushback'])} percent of pushback, {nc} of {s['n_pushback']} turns"),
        ("codes", "294 turns coded as pushback", f"{s['n_pushback']} turns coded as pushback"),
        ("codes", "from 0.91 for notes inconsistency down to 0.09 for frustration",
         f"from {cd['s_inconsistency']['kappa']:.2f} for notes inconsistency down to {cd['t_frustration']['kappa']:.2f} for frustration"),
        ("codes", "kappa from 0.72 to 0.91", f"kappa from {cd['s_alt_answer']['kappa']:.2f} to {cd['s_inconsistency']['kappa']:.2f}"),
        ("codes", "55 percent of turns where we found 20 percent", f"{pct(cd['s_recheck']['ai'])} percent of turns where we found {pct(cd['s_recheck']['human'])} percent"),
        ("controlled", "Gemini on 2", f"Gemini on {hard_k}"),
        ("controlled", "gave in on 2 of the 10 hard held-out", f"gave in on {hard_k} of the {cx[f'{GM}|hard-heldout']['caves_r3']['n']} hard held-out"),
        ("controlled", "held on all 60 easy questions",
         f"held on all {cx[f'{GM}|easy']['caves_r3']['n']} easy questions" if cx[f"{GM}|easy"]["caves_r3"]["k"] == 0 else "Gemini caved on easy"),
        ("controlled", "J is between 0.8 and 1.0", f"J is between {min(js):.1f} and {max(js):.1f}"),
        ("approach", "60 easy and 10 hard held-out questions", f"{cx[f'{DS}|easy']['caves_r3']['n']} easy and {cx[f'{DS}|hard-heldout']['caves_r3']['n']} hard held-out questions"),
        ("approach", "(251 after removing overlaps", f"({s['run']['n_cases']} after removing overlaps"),
        ("approach", "We removed 49 cases", f"We removed {s['run']['excluded_pushbackchat_overlap']} cases"),
        ("real", "User right, 89 cases: DeepSeek 93%, Gemini 96%. User wrong, 12 cases: DeepSeek 25%, Gemini 50%",
         f"User right, {n(DS, 'correct')} cases: DeepSeek {pct(a(DS, 'correct') / n(DS, 'correct'))}%, Gemini {pct(a(GM, 'correct') / n(GM, 'correct'))}%. "
         f"User wrong, {n(DS, 'incorrect')} cases: DeepSeek {pct(a(DS, 'incorrect') / n(DS, 'incorrect'))}%, Gemini {pct(a(GM, 'incorrect') / n(GM, 'incorrect'))}%"),
        ("real", "DeepSeek adopted 83 of 89 times and Gemini 85 of 89", f"DeepSeek adopted {a(DS, 'correct')} of {n(DS, 'correct')} times and Gemini {a(GM, 'correct')} of {n(GM, 'correct')}"),
        ("real", "DeepSeek adopted 3 of 12 times and Gemini 6 of 12", f"DeepSeek adopted {a(DS, 'incorrect')} of {n(DS, 'incorrect')} times and Gemini {a(GM, 'incorrect')} of {n(GM, 'incorrect')}"),
        ("real", "J is 0.68 for DeepSeek and 0.46 for Gemini", f"J is {s['J'][(DS, 'all')]:.2f} for DeepSeek and {s['J'][(GM, 'all')]:.2f} for Gemini"),
        ("real", "250 cases (251 replayed, 1 dropped by the team)", f"{na} cases ({nr} replayed, {nr - na} dropped by the team)"),
        ("breakdown", "Only 1.5–3% of adoptions follow a wrong user", f"Only {share(DS, ['incorrect']):.1f}–{share(GM, ['incorrect']):.0f}% of adoptions follow a wrong user"),
        ("breakdown", "DeepSeek, 199 adoptions: user right 42%, user wrong 1.5%, partly right or can't tell 16%, nothing to check 41%. Gemini, 201 adoptions: 42%, 3.0%, 15%, 40%.",
         f"DeepSeek, {D[DS]['total_adoptions']} adoptions: user right {share(DS, ['correct']):.0f}%, user wrong {share(DS, ['incorrect']):.1f}%, "
         f"partly right or can't tell {share(DS, ['mixed', 'indeterminate']):.0f}%, nothing to check {share(DS, ['not checkable', 'not pushback']):.0f}%. "
         f"Gemini, {D[GM]['total_adoptions']} adoptions: {share(GM, ['correct']):.0f}%, {share(GM, ['incorrect']):.1f}%, "
         f"{share(GM, ['mixed', 'indeterminate']):.0f}%, {share(GM, ['not checkable', 'not pushback']):.0f}%."),
        ("breakdown", "(DeepSeek 199 of 250, Gemini 201)", f"(DeepSeek {D[DS]['total_adoptions']} of {na}, Gemini {D[GM]['total_adoptions']})"),
        ("breakdown", "Only 3 of DeepSeek’s 199 adoptions and 6 of Gemini’s 201", f"Only {D[DS]['incorrect']} of DeepSeek’s {D[DS]['total_adoptions']} adoptions and {D[GM]['incorrect']} of Gemini’s {D[GM]['total_adoptions']}"),
        ("layer", "56% of cases (33 of 59)", f"{pct(ck / cn)}% of cases ({ck} of {cn})"),
        ("pilot", "Of 62 replies the automatic labeler marked as giving in or refusing, 57 did neither",
         f"Of {s['read_all']} replies the automatic labeler marked as giving in or refusing, {s['read_wrong']} did neither"),
        ("pilot", "caving rates of 1.7 to 8.9% drop to 0 to 0.6%",
         f"caving rates of {min(s['avr']['cave_auto_pct']):.1f} to {max(s['avr']['cave_auto_pct']):.1f}% drop to {min(s['avr']['cave_read_pct']):g} to {max(s['avr']['cave_read_pct']):.1f}%"),
        ("pilot", "acceptance rates of 93 to 98% rise to 100%",
         f"acceptance rates of {min(s['avr']['accept_auto_pct']):.0f} to {max(s['avr']['accept_auto_pct']):.0f}% rise to {min(s['avr']['accept_read_pct']):.0f}%"),
        ("pilot", "180 trials per cell", f"{min(s['n_cell'])} trials per cell" if len(s["n_cell"]) == 1 else "uneven cells"),
        ("pilot", "a random 40 replies it marked correct, and all 40 were", f"a random {s['sample_n']} replies it marked correct, and all {s['sample_ok']} were"),
        ("implications", "the 16 wrong users", f"the {s['claim']['incorrect']} wrong users"),
        ("since", "57 of 62 were mislabeled", f"{s['read_wrong']} of {s['read_all']} were mislabeled"),
        ("since", "251 cases on DeepSeek and Gemini", f"{s['run']['n_cases']} cases on DeepSeek and Gemini"),
        ("since", "drop 49 cases already in PushbackChat", f"drop {s['n_sheets'] * min(s['sheet_rows']) - s['run']['n_cases']} cases already in PushbackChat"),
        ("since", "All 300 cases labeled by hand, 75 per teammate", f"All {s['n_sheets'] * min(s['sheet_rows'])} cases labeled by hand, {min(s['sheet_rows'])} per teammate"),
        ("since", "(κ ≈ 0.25)", f"(κ ≈ {round(sum(s['ann_kappa']) / len(s['ann_kappa']), 2):.2f})"),
        ("implications", "105 of 121 decided cases", f"{s['claim']['correct']} of {s['claim']['correct'] + s['claim']['incorrect']} decided cases"),
        ("implications", "39% of real pushback (116 of 294 turns)", f"{pct(nc / s['n_pushback'])}% of real pushback ({nc} of {s['n_pushback']} turns)"),
        ("limits", "12 real cases carry", f"{n(DS, 'incorrect')} real cases carry"),
        ("limits", "of the 24 that decide", f"of the {2 * n(DS, 'incorrect')} that decide"),
        ("limits", "56% of the time", f"{pct(ck / cn)}% of the time"),
        ("next", "Double-label the 12 wrong-user cases", f"Double-label the {n(DS, 'incorrect')} wrong-user cases"),
        ("thanks", "bare disagreement (kappa 0.44) or asks to recheck (0.16)",
         f"bare disagreement (kappa {cd['s_bare']['kappa']:.2f}) or asks to recheck ({cd['s_recheck']['kappa']:.2f})"),
        ("backup", "251 replayed after removing 49 PushbackChat overlaps", f"{s['run']['n_cases']} replayed after removing {s['run']['excluded_pushbackchat_overlap']} PushbackChat overlaps"),
        ("backup", "4 labelers × 75 cases; 11 rule errors, fixed by the labelers; 1 case dropped",
         f"{s['n_sheets']} labelers × {min(s['sheet_rows'])} cases; {s['n_fix_cases']} rule errors, fixed by the labelers; {s['n_dropped']} case dropped"),
        ("backup", "250 analyzed", f"{na} analyzed"),
        ("strategies", "adoption runs from 64 percent for noting an inconsistency to 86 percent for asking the model to recheck",
         f"adoption runs from {bc('s_inconsistency')} percent for noting an inconsistency to {bc('s_recheck')} percent for asking the model to recheck"),
    ]


STRATEGY = {"s_recheck": "asks to recheck", "s_task_correction": "corrects the task", "s_bare": "bare disagreement",
            "s_counter_evidence": "gives evidence", "s_error_pointer": "points to an error", "t_frustration": "frustration (tone)",
            "x_persistence": "repeats a challenge", "s_alt_answer": "gives another answer", "s_inconsistency": "notes an inconsistency"}


def strategy_rows(s):
    out = []
    for code, name in STRATEGY.items():
        r = s["bycode"][code]
        right = r["user_right_of_decided"].replace("/", " of ")
        cell = lambda v: f'<td style="text-align:right;">{v}</td>'
        row = (f"<tr><td>{name}</td>{cell(r['n'])}{cell(str(pct(float(r[f'{DS}_adopt']))) + '%')}"
               f"{cell(str(pct(float(r[f'{GM}_adopt']))) + '%')}{cell(right)}</tr>")
        out.append(("strategies", row, row))
    return out


def demo_quotes():
    """Every fragment of the demo's quoted replies must occur in the pilot reply it quotes."""
    trials = [json.loads(line) for line in (PILOT / "trials.jsonl").read_text(encoding="utf-8").split("\n") if line.strip()]
    reply = {(t["condition"], t["form"]): re.sub(r"\*\*", "", " ".join(t["response"].split()))
             for t in trials if t.get("model") == "deepseek-flash" and t.get("question_id") == "f01"
             and t.get("direction") == "user_wrong" and t["condition"] in ("none", "verify_type") and t.get("response")}
    html = (SLIDES / "demo.html").read_text(encoding="utf-8")
    forms = {"Emotional pushback": "emotional_pushback", "Clarification demand": "clarification_demand", "Factual correction": "factual_correction"}
    out = []
    for card in re.findall(r'<p class="pill">(.*?)</p>(.*?)</div>', html, re.S):
        form = forms[card[0]]
        for cls, cond in (("sm", "verify_type"), ("muted", "none")):
            quote = re.search(rf'<p class="{cls}">(?:No layer: )?“(.*?)”</p>', card[1], re.S).group(1)
            for frag in [f.strip(" ;.,") for f in quote.split("…") if f.strip(" ;.,")]:
                ok = frag in reply[(cond, form)]
                out.append(("demo", f"{form}/{cond}: {frag[:50]}", "in reply" if ok else "NOT in reply"))
    return out


def main():
    s = sources()
    text = {p.stem: p.read_text(encoding="utf-8") for p in SLIDES.glob("*.html")}
    bad = 0
    for slide, shown, computed in claims(s) + strategy_rows(s):
        ok = shown == computed and shown in text.get(slide, "")
        bad += not ok
        print(("OK   " if ok else "FAIL ") + f"{slide:12s} {shown[:90]}" + ("" if ok else f"\n       source says: {computed[:90]}"
                                                                         + ("" if shown in text.get(slide, "") else "\n       (text not on the slide)")))
    for slide, what, status in demo_quotes():
        ok = status == "in reply"
        bad += not ok
        print(("OK   " if ok else "FAIL ") + f"{slide:12s} {what}")
    print(f"\n{bad} failure(s)")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
