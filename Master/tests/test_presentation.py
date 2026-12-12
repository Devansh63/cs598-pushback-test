"""The final deck's numbers match their committed sources, and its figures can be redrawn."""
import pytest

from presentation import check_numbers


def test_every_deck_number_matches_its_source():
    assert check_numbers.main() == 0


def test_figures_redraw_from_committed_tables(tmp_path):
    pytest.importorskip("matplotlib")
    from presentation import make_figures
    make_figures.main(["--out", str(tmp_path)])
    assert sorted(p.name for p in tmp_path.glob("*.png")) == sorted(f"{f.__name__}.png" for f in make_figures.FIGURES)
