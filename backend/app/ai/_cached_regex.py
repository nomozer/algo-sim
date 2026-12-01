# -*- coding: utf-8 -*-
"""Module-local bounded LRU regex cache avoiding Python stdlib `re._MAXCACHE=512` eviction thrashing.

100% semantically identical to Python's stdlib ``re`` module: every call compiles through a bounded
``@functools.lru_cache(maxsize=4096)`` and delegates cleanly without altering any pattern or flag.
"""
from __future__ import annotations

from functools import lru_cache
import re as _re
from typing import Any


@lru_cache(maxsize=4096)
def _compile_cached(pattern: str, flags: int = 0) -> _re.Pattern[str]:
    return _re.compile(pattern, flags)


class _CachedRegexNamespace:
    IGNORECASE = _re.IGNORECASE
    I = _re.I
    UNICODE = _re.UNICODE
    U = _re.U
    MULTILINE = _re.MULTILINE
    M = _re.M
    DOTALL = _re.DOTALL
    S = _re.S
    VERBOSE = _re.VERBOSE
    X = _re.X
    ASCII = _re.ASCII
    A = _re.A
    Pattern = _re.Pattern
    Match = _re.Match
    error = _re.error

    @staticmethod
    def escape(pattern: str) -> str:
        return _re.escape(pattern)

    @staticmethod
    def compile(pattern: str | _re.Pattern[str], flags: int = 0) -> _re.Pattern[str]:
        if isinstance(pattern, _re.Pattern):
            if flags:
                raise ValueError("cannot process flags argument with a compiled pattern")
            return pattern
        return _compile_cached(pattern, int(flags))

    @classmethod
    def search(cls, pattern: str | _re.Pattern[str], string: str, flags: int = 0) -> _re.Match[str] | None:
        return cls.compile(pattern, flags).search(string)

    @classmethod
    def match(cls, pattern: str | _re.Pattern[str], string: str, flags: int = 0) -> _re.Match[str] | None:
        return cls.compile(pattern, flags).match(string)

    @classmethod
    def fullmatch(cls, pattern: str | _re.Pattern[str], string: str, flags: int = 0) -> _re.Match[str] | None:
        return cls.compile(pattern, flags).fullmatch(string)

    @classmethod
    def finditer(cls, pattern: str | _re.Pattern[str], string: str, flags: int = 0):
        return cls.compile(pattern, flags).finditer(string)

    @classmethod
    def findall(cls, pattern: str | _re.Pattern[str], string: str, flags: int = 0) -> list[Any]:
        return cls.compile(pattern, flags).findall(string)

    @classmethod
    def sub(
        cls,
        pattern: str | _re.Pattern[str],
        repl: Any,
        string: str,
        count: int = 0,
        flags: int = 0,
    ) -> str:
        return cls.compile(pattern, flags).sub(repl, string, count=count)

    @classmethod
    def split(
        cls,
        pattern: str | _re.Pattern[str],
        string: str,
        maxsplit: int = 0,
        flags: int = 0,
    ) -> list[str]:
        return cls.compile(pattern, flags).split(string, maxsplit=maxsplit)


cached_re = _CachedRegexNamespace()
