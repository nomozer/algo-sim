# -*- coding: utf-8 -*-
"""Authoritative product display brand configuration for backend surfaces.

Keeps user-facing copy (emails, learner refusal messages, admin display metadata,
CSV filenames, User-Agent) decoupled from technical compatibility identifiers
(`algosim_session`, `ALGOSIM_*` env vars, database schema, cookie/header contracts).
"""

from __future__ import annotations

import os
import re
import unicodedata

DEFAULT_BRAND_NAME = "Axo"
DEFAULT_BRAND_SLUG = "axo"


def _clean_env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1].strip()
    return val


def _normalize_slug(raw: str) -> str:
    decomposed = unicodedata.normalize("NFKD", raw.replace("đ", "d").replace("Đ", "D"))
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug or "app"


def brand_name() -> str:
    return _clean_env("APP_BRAND_NAME") or DEFAULT_BRAND_NAME


def brand_slug() -> str:
    explicit = _clean_env("APP_BRAND_SLUG")
    if explicit:
        return _normalize_slug(explicit)
    override_name = _clean_env("APP_BRAND_NAME")
    if override_name:
        return _normalize_slug(override_name)
    return DEFAULT_BRAND_SLUG


def brand_user_agent() -> str:
    return f"{brand_slug()}-backend"


def brand_export_filename(suffix: str) -> str:
    clean_suffix = suffix.lstrip("-")
    return f"{brand_slug()}-{clean_suffix}" if clean_suffix else brand_slug()


def brand_admin_display_name() -> str:
    return f"Quản trị viên {brand_name()}"


def brand_system_label() -> str:
    return f"Hệ thống {brand_name()}"


def brand_default_admin_email() -> str:
    return f"admin@{brand_slug()}.edu.vn"
