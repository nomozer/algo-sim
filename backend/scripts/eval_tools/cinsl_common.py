# -*- coding: utf-8 -*-
"""Top-level alias for migrated `cinsl_common` module."""
from __future__ import annotations

import importlib.util as _iu
import sys
from pathlib import Path

_TOOLS = Path(__file__).resolve().parent / "runs" / "construction-intelligence-neuro-symbolic-learning" / "tools"
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

_SPEC = _iu.spec_from_file_location("_eval_tools_cinsl_common_impl", _TOOLS / "cinsl_common.py")
assert _SPEC and _SPEC.loader
_MOD = _iu.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)
globals().update({k: getattr(_MOD, k) for k in dir(_MOD) if not k.startswith("__")})
