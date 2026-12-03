# Final presentation (December 7, 2026)

The deck is a Claude Slides artifact (owner: Devansh); `deck/` holds its source as published, so it
can be rebuilt or reviewed here. 20 slides (19 + a backup), speaker notes on each with the speaker
and timing for a 15-minute talk shared by six people.

```bash
python3 presentation/make_figures.py      # redraws figures/*.png from committed tables
python3 presentation/check_numbers.py     # every number on the slides vs its source; exit 1 on a mismatch
```

| Path | What it is |
|---|---|
| `deck/deck.json`, `deck/deck.css`, `deck/slides/*.html` | the deck's source: slide order, shared styles, one file per slide with its speaker notes |
| `figures/*.png` | the five figures shown on slides 7, 8, 9, 10 and 14, exactly as uploaded to the deck |
| `make_figures.py` | draws them from `results/cross_2x2/numbers.json`, `results/trackA/correctness_split/`, `results/labeling/summary.md` and `results/layer_pilot_check/auto_vs_read.csv` |
| `check_numbers.py` | 65 checks: each number on a slide (text, alt text or notes) is recomputed from its committed source and must appear on the slide; the demo slide's quotes must be exact excerpts of the pilot replies |

The deck's `<img>` tags point to the figures' uploaded copies (`/_blob/...`) inside the artifact.
After changing a figure here, upload the new PNG to the deck and update that slide's `src`.

**Before presenting.** Slide 18's contribution lines are drafts: text in [brackets] is a guess from the
midterm role list for each person to replace. The caving rates on real data rest on 12 cases with a
single label each; a second label on those 12 is the first next step (slide 17).
