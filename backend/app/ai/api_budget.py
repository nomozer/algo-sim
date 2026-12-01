# -*- coding: utf-8 -*-
"""Offline request/attempt budget counter and cap guard (zero HTTP/provider code)."""
from __future__ import annotations

MAX_ATTEMPTS = 4


class BudgetExceeded(RuntimeError):
    """Raised before dispatch when a test/evaluation runner's logical or attempt cap is reached."""


class ApiBudget:
    """Tracks logical calls, total attempts, retries, and transient hits for offline budget tests."""

    def __init__(
        self,
        max_api_calls: int | None = None,
        max_attempts: int | None = None,
        max_logical_calls: int | None = None,
    ) -> None:
        self.max_api_calls = max_api_calls
        self.max_logical_calls = max_logical_calls
        self.max_attempts = max_attempts or MAX_ATTEMPTS
        self.http_requests = 0
        self.logical_calls = 0
        self.retry_requests = 0
        self.transient_hits = 0
        self.aborted = False

    def note_call(self) -> None:
        """Record a logical dispatch BEFORE execution; raises `BudgetExceeded` at cap."""
        if self.max_logical_calls is not None and self.logical_calls >= self.max_logical_calls:
            self.aborted = True
            raise BudgetExceeded(
                f"Đã chạm trần {self.max_logical_calls} lượt logic — dừng để bảo vệ ngân sách."
            )
        self.logical_calls += 1

    def note_request(self, is_retry: bool) -> None:
        """Record an attempt BEFORE dispatch; raises `BudgetExceeded` at cap."""
        if self.max_api_calls is not None and self.http_requests >= self.max_api_calls:
            self.aborted = True
            raise BudgetExceeded(
                f"Đã chạm trần {self.max_api_calls} lượt thử — dừng để bảo vệ ngân sách."
            )
        self.http_requests += 1
        if is_retry:
            self.retry_requests += 1

    def note_transient(self) -> None:
        self.transient_hits += 1


BUDGET: ApiBudget | None = None


def set_budget(budget: ApiBudget | None) -> None:
    global BUDGET
    BUDGET = budget
