from tw_stock.fundamentals import score_fundamentals


def test_all_criteria_met():
    assert score_fundamentals(growth=1.5, roe=0.20, pe=10) == 80


def test_no_criteria_met():
    assert score_fundamentals(growth=0.1, roe=0.05, pe=30) == 0


def test_roe_none_is_handled():
    assert score_fundamentals(growth=0, roe=None, pe=None) == 0


def test_pe_zero_does_not_score():
    assert score_fundamentals(growth=0, roe=0.2, pe=0) == 40


def test_growth_exactly_at_threshold_does_not_score():
    assert score_fundamentals(growth=1.0, roe=None, pe=None) == 0
