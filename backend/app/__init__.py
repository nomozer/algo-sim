import logging
import os
from collections.abc import Callable

_adopted: set[str] = set()


def adopt_renamed_settings(read_env_file: Callable[[], object] | None = None) -> None:
    """Settings lost their `AXO_` prefix in v1.0.0. An old name still counts when the new one is unset.

    `read_env_file` runs without what an earlier call adopted, so that a new name in the file beats an old one outside it.
    Bridge for existing settings only: remove it, its call in `persistence/db.py` and its test in v1.1.0.
    """
    if read_env_file is not None:
        for name in _adopted:
            if os.environ.get(name) == os.environ.get("AXO_" + name):  # else it was set on purpose since then
                os.environ.pop(name, None)
        read_env_file()
    old = sorted(k for k in os.environ if k.startswith("AXO_") and k[4:] not in os.environ)
    for name in old:
        os.environ[name[4:]] = os.environ[name]
        _adopted.add(name[4:])
    if old:
        logging.getLogger(__name__).warning("Renamed settings, drop the AXO_ prefix before v1.1.0: %s", ", ".join(old))


adopt_renamed_settings()
