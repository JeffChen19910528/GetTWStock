"""Thread-safe request pacing and retry for the shared upstream API."""
import threading
import time
from typing import Callable, TypeVar

from yfinance.exceptions import YFRateLimitError

from . import config

T = TypeVar("T")

_TRANSIENT_NAMES = {"Timeout", "ConnectTimeout", "ReadTimeout", "ConnectionError",
                    "ChunkedEncodingError", "RemoteDisconnected", "YFDataException"}


class ScanAborted(Exception):
    """上游持續限流，停止整個掃描。"""


def is_transient(error: BaseException) -> bool:
    return isinstance(error, (TimeoutError, ConnectionError, OSError)) \
        or type(error).__name__ in _TRANSIENT_NAMES


class RateLimiter:
    """所有 worker 共用：保證請求間隔，被限流時全體退避，持續限流則斷路。"""

    def __init__(self, interval: float = config.MIN_REQUEST_INTERVAL_SECONDS,
                 max_interval: float = config.MAX_REQUEST_INTERVAL_SECONDS,
                 cooldown: float = config.RATE_LIMIT_COOLDOWN_SECONDS,
                 max_strikes: int = config.MAX_RATE_LIMIT_STRIKES,
                 clock: Callable[[], float] = time.perf_counter,
                 sleep: Callable[[float], None] | None = None):
        self.interval = interval
        self.max_interval = max_interval
        self.cooldown = cooldown
        self.max_strikes = max_strikes
        self._clock = clock
        self._stop = threading.Event()
        self._sleep = sleep or self._wait
        self._lock = threading.Lock()
        self._next_slot = 0.0
        self._cooldown_until = 0.0
        self._strikes = 0
        self.aborted = False

    def _wait(self, seconds: float) -> None:
        if seconds < 0.5:
            time.sleep(seconds)  # Windows 上 Event.wait 精度僅約 15ms
        else:
            self._stop.wait(seconds)  # 長時間退避可被中止立即喚醒

    def acquire(self) -> None:
        """阻塞直到輪到自己發出下一個請求。"""
        while True:
            with self._lock:
                if self.aborted:
                    raise ScanAborted()
                now = self._clock()
                wait = max(self._next_slot, self._cooldown_until) - now
                if wait <= 0:
                    self._next_slot = now + self.interval
                    return
            self._sleep(wait)

    def rate_limited(self) -> None:
        with self._lock:
            now = self._clock()
            if now < self._cooldown_until:
                return  # 同一波限流只計一次
            self._strikes += 1
            if self._strikes > self.max_strikes:
                self._abort_locked()
                return
            self._cooldown_until = now + self.cooldown * 2 ** (self._strikes - 1)
            self.interval = min(self.interval * 2, self.max_interval)

    def succeeded(self) -> None:
        with self._lock:
            if self._clock() >= self._cooldown_until:
                self._strikes = 0

    def abort(self) -> None:
        with self._lock:
            self._abort_locked()

    def _abort_locked(self) -> None:
        self.aborted = True
        self._stop.set()


def call_with_retry(fn: Callable[[], T], limiter: RateLimiter,
                    backoff: float = config.TRANSIENT_BACKOFF_SECONDS,
                    sleep: Callable[[float], None] = time.sleep) -> T:
    """經節流器呼叫 fn；限流與暫時性網路錯誤會重試，其他錯誤直接拋出。"""
    rate_limit_hits = transient_hits = 0
    while True:
        limiter.acquire()
        try:
            result = fn()
        except YFRateLimitError:
            rate_limit_hits += 1
            limiter.rate_limited()
            if rate_limit_hits >= config.MAX_ATTEMPTS:
                raise
        except Exception as error:
            transient_hits += 1
            if not is_transient(error) or transient_hits >= config.MAX_TRANSIENT_ATTEMPTS:
                raise
            sleep(backoff * 2 ** (transient_hits - 1))
        else:
            limiter.succeeded()
            return result
