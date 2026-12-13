# -*- coding: utf-8 -*-
"""Production-packaged Verified Dynamic Construction Planner & Model 2 package.

Docker-safe, self-contained package under `backend/app/simulation/construction/`
implementing:
- `verified-construction-graph/1` and `presentation-step-graph/1`
- `construction-operator/1` and `construction-exact-verifier/2` (`L0`–`L4`)
- `dynamic-construction-planner/2` with pre-BFS GoalSpec checks, alias resolution, and multi-goal closure
- Source-Gate-enforcing bridge (`verified-typed-facts-bridge/1`)
- `Scene3D` adapter (`construction-scene3d-bridge/1`) and multi-plan presentation validator
- Fail-closed Model 2 advisory interface (`model2-action-interface/1`, `model2-strategy-proposal/1`)
- Feature-flagged controlled integration (`off` default) and FastAPI router
"""
from __future__ import annotations

CONSTRUCTION_RUNTIME_STATUS = "CONTROLLED_PRODUCT_INTEGRATION"
VERIFIED_CONSTRUCTION_GRAPH_SCHEMA = "verified-construction-graph/1"
PRESENTATION_STEP_GRAPH_SCHEMA = "presentation-step-graph/1"
CONSTRUCTION_OPERATOR_SCHEMA = "construction-operator/1"
DYNAMIC_PLANNER_VERSION = "dynamic-construction-planner/1"
DYNAMIC_PLANNER_V2_VERSION = "dynamic-construction-planner/2"
EXACT_VERIFIER_VERSION = "construction-exact-verifier/1"
EXACT_VERIFIER_V2_VERSION = "construction-exact-verifier/2"
SCENE3D_BRIDGE_VERSION = "construction-scene3d-bridge/4"  # /2: learner names from geometry; a line depends only on planes containing it; /3: names also replace ids that end in a prime (ln_A_A'); /4: canonical student-method deduplication + derived line-plane angle foot + enriched 3-tier pedagogy & symbolic 1a formatting
PRESENTATION_VALIDATOR_VERSION = "presentation-step-validator/1"
MODEL2_INTERFACE_SCHEMA = "model2-action-interface/1"
MODEL2_STRATEGY_SCHEMA = "model2-strategy-proposal/1"
MODEL2_DETERMINISTIC_SELECTOR_VERSION = "model2-deterministic-selector/1"
VERIFIED_INPUT_BRIDGE_VERSION = "verified-typed-facts-bridge/1"
INTEGRATION_ADAPTER_VERSION = "dynamic-construction-integration-adapter/1"

__all__ = [
    "CONSTRUCTION_OPERATOR_SCHEMA",
    "CONSTRUCTION_RUNTIME_STATUS",
    "DYNAMIC_PLANNER_V2_VERSION",
    "DYNAMIC_PLANNER_VERSION",
    "EXACT_VERIFIER_V2_VERSION",
    "EXACT_VERIFIER_VERSION",
    "INTEGRATION_ADAPTER_VERSION",
    "MODEL2_DETERMINISTIC_SELECTOR_VERSION",
    "MODEL2_INTERFACE_SCHEMA",
    "MODEL2_STRATEGY_SCHEMA",
    "PRESENTATION_STEP_GRAPH_SCHEMA",
    "PRESENTATION_VALIDATOR_VERSION",
    "SCENE3D_BRIDGE_VERSION",
    "VERIFIED_CONSTRUCTION_GRAPH_SCHEMA",
    "VERIFIED_INPUT_BRIDGE_VERSION",
]
