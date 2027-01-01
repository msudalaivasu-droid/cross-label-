"""Limit the AI questions, so that strangers cannot use up our free AI quota."""
from __future__ import annotations

import time
from collections import deque
from threading import Lock

MINUTE, DAY = 60, 24 * 60 * 60


class AskLimit:
    """A few questions a minute for one visitor, and a fixed number a day for everybody together."""

    def __init__(self, per_minute: int = 5, per_day: int = 150, clock=time.monotonic):
        self.per_minute, self.per_day, self._clock = per_minute, per_day, clock
        self._visitors: dict[str, deque] = {}
        self._everybody: deque = deque()
        self._lock = Lock()   # two questions can arrive at the same time

    def problem(self, visitor: str) -> str | None:
        """Count this question. Return None when it is allowed, or the reason when it is not."""
        with self._lock:
            now = self._clock()
            while self._everybody and now - self._everybody[0] >= DAY:
                self._everybody.popleft()
            self._visitors = {v: times for v, times in self._visitors.items() if now - times[-1] < MINUTE}
            mine = self._visitors.get(visitor, deque())
            while mine and now - mine[0] >= MINUTE:
                mine.popleft()
            if len(mine) >= self.per_minute:
                return "You asked many questions in one minute. Wait a minute for the next AI answer."
            if len(self._everybody) >= self.per_day:
                return "The AI limit for today is reached. Try again tomorrow."
            mine.append(now)
            self._visitors[visitor] = mine
            self._everybody.append(now)
            return None
