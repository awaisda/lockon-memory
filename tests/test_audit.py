"""The audit's statistics against values printed in the review, and its table reader."""

import pytest

from lockon_memory import audit, kappa


def test_intervals_match_values_printed_in_the_review():
    low, high = audit.wilson(19, 78)
    assert (round(100 * low, 1), round(100 * high, 1)) == (16.2, 34.9)
    low, high = audit.newcombe(0.761, 1000, 0.599, 1000)
    assert (100 * low, 100 * high) == (pytest.approx(12.1, abs=0.1), pytest.approx(20.2, abs=0.1))
    assert 100 * audit.mdd(0.599, 1000, 1000) == pytest.approx(4.3, abs=0.05)


def test_table_reader_skips_the_rule_and_stops_at_the_end():
    text = "**Table 9.** x\n\n| **a** | b |\n| --- | --- |\n| 1 | 2 |\n\ntext\n| 3 | 4 |\n"
    assert audit.table(text, "**Table 9.**") == [["a", "b"], ["1", "2"]]


def test_kappa_against_values_worked_by_hand():
    assert kappa.kappa("YYNN", "YYNN") == (1, 1)
    assert kappa.kappa("YYNN", "YNYN") == (0.5, 0)
    assert kappa.kappa("YY", "YY") == (1, None)


def test_kappa_compares_only_filled_cells_and_rejects_unknown_methods():
    codes = {"A": dict.fromkeys(kappa.ITEMS, "Y"), "B": dict.fromkeys(kappa.ITEMS, "N")}
    results, differ = kappa.compare(codes, [{"method": "A", "C3": "Y"}, {"method": "B", "C3": "Y", "C5": ""}])
    assert list(results) == ["C3"] and results["C3"][0] == 2
    assert differ == [("B", "C3", "Y", "N")]
    with pytest.raises(ValueError):
        kappa.compare(codes, [{"method": "Z"}])
