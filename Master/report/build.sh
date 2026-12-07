#!/usr/bin/env bash
# Build the report PDF into build/ (needs TeX Live with the acmart class, as on Overleaf).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
cp references.bib build/
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build main >/dev/null
(cd build && BIBINPUTS=.. bibtex main >/dev/null)
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build main >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build main >/dev/null
echo "build/main.pdf: $(pdfinfo build/main.pdf | awk '/Pages/ {print $2}') pages"
