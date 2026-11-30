# -*- coding: utf-8 -*-
"""Low-overhead opt-in observability utilities outside core evaluation modules."""
from .pipeline_profiler import (
    CANONICAL_STAGES,
    PROFILER_SCHEMA_VERSION,
    RequestProfile,
    current_profile,
    format_server_timing,
    profile_scope,
    profiling_env_enabled,
    record_stage,
)

__all__ = [
    "CANONICAL_STAGES",
    "PROFILER_SCHEMA_VERSION",
    "RequestProfile",
    "current_profile",
    "format_server_timing",
    "profile_scope",
    "profiling_env_enabled",
    "record_stage",
]
