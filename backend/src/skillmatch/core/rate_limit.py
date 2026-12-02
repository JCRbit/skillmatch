"""Fixed-window rate limiting (NFR-005, task B-09).

Why a limiter at all
--------------------
Authentication endpoints can be guessed at, and every other write endpoint can be used to flood
the database. NFR-005 asks for a limit that holds **inside one process** and degrades safely: when
the limiter cannot decide, the request is allowed rather than refused, because a broken limiter
must never take the whole API down.

The window is fixed, not sliding
--------------------------------
A fixed window is what a single process can implement without extra storage and without unbounded
memory: the counter for a key lives in a dict, resets when its window expires, and is swept when
the dict grows past :data:`SWEEP_THRESHOLD`. Its known weakness (a burst that straddles the
boundary can reach twice the limit) is acceptable for the threats it covers here, which are
password guessing and accidental floods, not a determined adversary with a clock.

What is never stored
--------------------
Keys are opaque strings built by the caller from the client address and the route. The counter
keeps a key and an integer, never a request body, so no personal data reaches it (FR-012).

Limits are per process
----------------------
Several workers each keep their own counters, so the effective limit is the configured one times
the number of workers. That is stated in the settings and in the docs instead of being hidden:
making it global would need shared storage, which this task does not add.
"""

import math
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Final, Protocol

SWEEP_THRESHOLD: Final = 10_000
"""Number of tracked keys above which expired windows are dropped on the next decision."""


class RateLimiter(Protocol):
    """What the middleware needs from a limiter."""

    def check(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        """Count one hit for ``key``.

        Args:
            key: Opaque key identifying who is being limited, for example ``"login:1.2.3.4"``.
            limit: Maximum number of hits allowed inside one window.
            window_seconds: Length of the window, in seconds.

        Returns:
            ``None`` when the hit is allowed, otherwise the number of seconds the caller should
            wait before retrying.
        """
        ...


@dataclass
class _Window:
    """Hits counted for one key inside its current window."""

    hits: int
    reset_at: float


@dataclass
class FixedWindowRateLimiter:
    """In-memory fixed-window limiter, safe to share between requests of one process.

    Attributes:
        _clock: Source of monotonic time. Injected in tests so windows can be advanced without
            sleeping.
    """

    _clock: Callable[[], float] = time.monotonic
    _windows: dict[str, _Window] = field(default_factory=dict)

    def check(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        """Count one hit for ``key``, see :meth:`RateLimiter.check`.

        Args:
            key: Opaque key identifying who is being limited.
            limit: Maximum number of hits allowed inside one window.
            window_seconds: Length of the window, in seconds.

        Returns:
            ``None`` when the hit is allowed, otherwise the seconds until the window resets.
        """
        if limit <= 0 or window_seconds <= 0:
            # A disabled limit is not an error: the caller asked for no limit.
            return None

        now = self._clock()
        window = self._windows.get(key)

        if window is None or now >= window.reset_at:
            self._sweep(now)
            self._windows[key] = _Window(hits=1, reset_at=now + window_seconds)
            return None

        window.hits += 1
        if window.hits <= limit:
            return None
        return max(1, math.ceil(window.reset_at - now))

    def reset(self) -> None:
        """Forget every counted window. Used between tests."""
        self._windows.clear()

    def _sweep(self, now: float) -> None:
        """Drop the expired windows, once the dict has grown past :data:`SWEEP_THRESHOLD`.

        Sweeping only above the threshold keeps the common case free: with a handful of active
        clients the dict is small and walking it on every new key would be pure overhead.

        Args:
            now: Current instant of the injected clock.
        """
        if len(self._windows) < SWEEP_THRESHOLD:
            return
        expired = [key for key, window in self._windows.items() if now >= window.reset_at]
        for key in expired:
            del self._windows[key]


def rules_for_path(rules: Mapping[str, int], path: str) -> int | None:
    """Return the limit that applies to ``path``, if any.

    The comparison is by suffix, because the router prefix (``/api/v1``) is mounted at request
    time and the rules are written as the routes are named in the API documentation.

    Args:
        rules: Mapping of path suffix to requests allowed per window.
        path: Path of the incoming request.

    Returns:
        The configured limit, or ``None`` when no rule matches.
    """
    for suffix, limit in rules.items():
        if path == suffix or path.endswith(suffix):
            return limit
    return None


__all__: tuple[str, ...] = (
    "SWEEP_THRESHOLD",
    "FixedWindowRateLimiter",
    "RateLimiter",
    "rules_for_path",
)
