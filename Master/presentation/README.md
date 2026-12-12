# Final presentation (December 7, 2026)

**Slides: [Google Slides, Illinois template](https://docs.google.com/presentation/d/1c4d1hU5RV4x3Jqjz9NwEGq7wRHNpuZbqkoEtlfdjHZg/edit)** (the version to present).

The deck's source is `deck/`: one HTML file per slide with its speaker notes, also published as a
Claude Slides artifact (owner: Devansh). The Google Slides version has 26 slides: the 20 slides of
the talk, the template's photo section divider before each of parts 2 to 6, and a backup. The
15-minute talk is in six parts, one per presenter. Speaker notes give each slide's part and time but
no names; the cover and each divider carry a blank "Presenter:" line to fill in.

| Part | Slides | Time | Content |
|---|---|---|---|
| 1 | 1–3 | 0:00–2:30 | the problem, who it affects, the three questions |
| 2 | 4–7 | 2:30–5:00 | approach, what changed since the midterm and why, finding real pushback |
| 3 | 8–11 | 5:00–7:15 | the codebook, human vs AI codes, controlled tests |
| 4 | 12–15 | 7:15–9:30 | real conversations: adoption by whether the user was right, by strategy |
| 5 | 16–19 | 9:30–11:50 | the response layer, the demo, the pilot |
| 6 | 20–24 | 11:50–14:30 | human-centered implications, limits, next steps, contributions |
| all | 25 | 14:30–15:00 | questions; slide 26 is a backup |

Against the course's split: introduction (part 1), approach and changes since the midterm (part 2),
findings (parts 3 to 5), human-centered considerations, limits and takeaway (part 6). The notes are
written for about 150 words a minute or less.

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
| `figures/*.png` | the five figures shown on slides 10, 11, 13, 14 and 19 of the Google Slides deck, exactly as uploaded to the Claude deck |
| `make_figures.py` | draws them from `results/cross_2x2/numbers.json`, `results/trackA/correctness_split/`, `results/labeling/summary.md` and `results/layer_pilot_check/auto_vs_read.csv` |
| `make_pptx.py` | builds the Illinois-template PowerPoint (for Google Slides) from `deck/` and `figures/` |
| `check_numbers.py` | 73 checks: each number on a slide (text, alt text or notes) is recomputed from its committed source and must appear on the slide; the demo slide's quotes must be exact excerpts of the pilot replies |

The deck's `<img>` tags point to the figures' uploaded copies (`/_blob/...`) inside the artifact.
After changing a figure here, upload the new PNG to the deck and update that slide's `src`.

**Before presenting.** Assign a presenter to each part (cover and divider notes). Slide 24's contribution lines are drafts: text in [brackets] is a guess from the
midterm role list for each person to replace. The caving rates on real data rest on 12 cases with a
single label each; a second label on those 12 is the first next step (slide 23).
