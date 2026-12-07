# cs598-pushback-test

**CS 598 HCI (Fall 2026) — Group 6, University of Illinois Urbana-Champaign**
*How Real People Push Back: testing and improving how chatbots respond to user disagreement.*

## Layout

| Folder | Contents |
|---|---|
| [`Devansh/`](Devansh/) | Devansh Agrawal's work: the Phase 2/Phase 3 pilot, Phase 1 filter measurement, instrument validation, midterm materials, and the progress log. |
| [`Sahil/`](Sahil/) | Sahil Sashi's work: WildChat-1M pushback retrieval (618 candidates), codebook v1 + agreement tooling, and two Gemini pilots (easy items; hard real-dispute items with 3-round persistence). |
| [`Master/`](Master/) | The combined group work: controlled tests, real-conversation replays, the hand-labeling round and its analysis, and the final presentation. |

Start with [`Devansh/README.md`](Devansh/README.md) for the findings and the repository map, and
[`Devansh/progress/PROGRESS.md`](Devansh/progress/PROGRESS.md) for the full progress log.

## Final presentation (December 7, 2026)

**Slides (Google Slides, Illinois template):** [How Real People Push Back: Final Presentation](https://docs.google.com/presentation/d/1c4d1hU5RV4x3Jqjz9NwEGq7wRHNpuZbqkoEtlfdjHZg/edit)

The slides are built from [`Master/presentation/`](Master/presentation/), where every number on them is checked against
its committed source (`python3 Master/presentation/check_numbers.py`).

## Final report

[`Master/report/`](Master/report/): the ACM sigconf report (`main.tex`, `references.bib`, figures), 6 pages.
Build it with `bash Master/report/build.sh` or on Overleaf; `python3 Master/report/check_report.py`
checks every number in it against the committed results.

## Contact

Devansh Agrawal — dagraw2@illinois.edu · GitHub [@Devansh63](https://github.com/Devansh63)
