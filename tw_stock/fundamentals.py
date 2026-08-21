"""Pure scoring logic for fundamental metrics (no I/O, easy to unit test)."""
from . import config


def score_fundamentals(growth: float, roe: float | None, pe: float | None) -> int:
    """財務評分：ROE、本益比、10 年成長性。"""
    score = 0
    if roe and roe > config.ROE_THRESHOLD:
        score += config.ROE_SCORE
    if pe and 0 < pe < config.PE_MAX_THRESHOLD:
        score += config.PE_SCORE
    if growth > config.GROWTH_DOUBLE_THRESHOLD:
        score += config.GROWTH_SCORE
    return score
