"""Pure scoring logic for fundamental metrics (no I/O, easy to unit test)."""
import math

from . import config


def to_finite(value: object) -> float | None:
    """將外部數值轉為有限浮點數；None、NaN、Infinity、非數字一律回傳 None。"""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def score_fundamentals(growth: float, roe: float | None, pe: float | None) -> int:
    """財務評分：ROE、本益比、10 年成長性。"""
    score = 0
    if roe is not None and roe > config.ROE_THRESHOLD:
        score += config.ROE_SCORE
    if pe is not None and 0 < pe < config.PE_MAX_THRESHOLD:
        score += config.PE_SCORE
    if growth > config.GROWTH_DOUBLE_THRESHOLD:
        score += config.GROWTH_SCORE
    return score
