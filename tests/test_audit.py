"""The audit's statistics against values printed in the review, and its table reader."""

import pytest

from lockon_memory import audit


def test_intervals_match_values_printed_in_the_review():
    low, high = audit.wilson(19, 78)
    assert (round(100 * low, 1), round(100 * high, 1)) == (16.2, 34.9)
    low, high = audit.newcombe(0.761, 1000, 0.599, 1000)
    assert (100 * low, 100 * high) == (pytest.approx(12.1, abs=0.1), pytest.approx(20.2, abs=0.1))
    assert 100 * audit.mdd(0.599, 1000, 1000) == pytest.approx(4.3, abs=0.05)


def test_table_reader_skips_the_rule_and_stops_at_the_end():
    text = "**Table 9.** x\n\n| **a** | b |\n| --- | --- |\n| 1 | 2 |\n\ntext\n| 3 | 4 |\n"
    assert audit.table(text, "**Table 9.**") == [["a", "b"], ["1", "2"]]
