"""Entry point: 台股自動化分析器。詳細邏輯位於 tw_stock/ 套件中。"""
import logging
import sys

from tw_stock.report import run


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        # 舊版 Windows 主控台或導向檔案時，無法編碼的字元不可讓程式崩潰
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    logging.basicConfig(level=logging.WARNING, format="⚠️ %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    try:
        return 1 if run().empty else 0
    except KeyboardInterrupt:
        print("\n已中斷。")
        return 130


if __name__ == "__main__":
    sys.exit(main())
