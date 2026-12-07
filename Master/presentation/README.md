# Final presentation (December 7, 2026)

**Slides: [Google Slides, Illinois template](https://docs.google.com/presentation/d/1cYrmsaqvO1DMSsOAjesqwO5Jv-dVKgvmatCsJ6vD9cE/edit)** (the version to present).

The deck's source is `deck/`: one HTML file per slide with its speaker notes, also published as a
Claude Slides artifact (owner: Devansh). 21 slides (20 + a backup), with the speaker and timing for a
15-minute talk shared by six people, following the course's split: introduction about 3 minutes
(slides 1–3), approach and changes since the midterm about 3 (4–7), findings about 6 (8–15), and
human-centered considerations, limits and takeaway about 3 (16–20).

```bash
python3 presentation/make_figures.py      # redraws figures/*.png from committed tables
python3 presentation/check_numbers.py     # every number on the slides vs its source; exit 1 on a mismatch
python3 presentation/make_pptx.py --template <Illinois template .pptx> --out <deck.pptx>
                                          # the Google Slides version: same slides on the Illinois template
```

`make_pptx.py` reads the slide files above, so the PowerPoint carries the checked numbers. The
template is the university's Illinois PowerPoint template (exported from Google Slides as .pptx); it
is not in the repo, and neither is the output. Upload the output to Google Drive with conversion to
get the Google Slides deck.

| Path | What it is |
|---|---|
| `deck/deck.json`, `deck/deck.css`, `deck/slides/*.html` | the deck's source: slide order, shared styles, one file per slide with its speaker notes |
| `figures/*.png` | the five figures shown on slides 8, 9, 10, 11 and 15, exactly as uploaded to the deck |
| `make_figures.py` | draws them from `results/cross_2x2/numbers.json`, `results/trackA/correctness_split/`, `results/labeling/summary.md` and `results/layer_pilot_check/auto_vs_read.csv` |
| `make_pptx.py` | builds the Illinois-template PowerPoint (for Google Slides) from `deck/` and `figures/` |
| `check_numbers.py` | 73 checks: each number on a slide (text, alt text or notes) is recomputed from its committed source and must appear on the slide; the demo slide's quotes must be exact excerpts of the pilot replies |

The deck's `<img>` tags point to the figures' uploaded copies (`/_blob/...`) inside the artifact.
After changing a figure here, upload the new PNG to the deck and update that slide's `src`.

**Before presenting.** Slide 19's contribution lines are drafts: text in [brackets] is a guess from the
midterm role list for each person to replace. The caving rates on real data rest on 12 cases with a
single label each; a second label on those 12 is the first next step (slide 18).
