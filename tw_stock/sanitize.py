"""Neutralizes untrusted external text before it reaches the console or a CSV file."""
import unicodedata

# 試算表軟體會把這些字元開頭的儲存格當成公式執行（CSV / Formula Injection）
_FORMULA_PREFIXES = ("=", "+", "-", "@", "＝", "＋", "－", "＠")


def clean_text(value: object, max_length: int) -> str:
    """移除控制字元（含 ANSI 跳脫、換行、雙向覆寫字元）並限制長度；非字串回傳空字串。"""
    if not isinstance(value, str):
        return ""
    value = value[: max_length * 4]  # 先截斷，避免超長輸入耗費 CPU
    printable = "".join(
        " " if unicodedata.category(ch)[0] in ("C", "Z") else ch for ch in value
    )
    return " ".join(printable.split())[:max_length]


def neutralize_formula(value: str) -> str:
    """若字串可能被試算表解讀為公式，前置單引號使其成為純文字。"""
    if value.lstrip().startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value
