# Final report (ACM sigconf, two columns, at most 8 pages)

`main.tex` is the report; `references.bib` its references (every DOI or arXiv ID resolved and
checked against the paper's title, first author and year on 2026-12-06); `figures/*.pdf` its
figures, drawn by `presentation/make_figures.py --profile paper` from the same committed tables as
the slides.

```bash
python3 presentation/make_figures.py --profile paper --out report/figures   # redraw the figures
python3 report/check_report.py                                               # every number vs its source; exit 1 on a mismatch
bash report/build.sh                                                         # -> report/build/main.pdf (needs TeX Live with acmart)
```

On Overleaf: upload `main.tex`, `references.bib` and `figures/` (the acmart class and
`ACM-Reference-Format.bst` are built in) and compile with pdfLaTeX and BibTeX.

`check_report.py` recomputes 61 pieces of text (rates, intervals, counts, kappas, the strategy table)
from the committed result files and requires each to appear in `main.tex`, as
`presentation/check_numbers.py` does for the slides.
