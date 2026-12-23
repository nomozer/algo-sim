import logging
import os


def adopt_renamed_settings() -> None:
    """Settings lost their `AXO_` prefix in v1.0.0. An old name still counts when the new one is unset.

    Bridge for existing `.env` files only: remove it, its call in `persistence/db.py` and its test in v1.1.0.
    """
    old = sorted(k for k in os.environ if k.startswith("AXO_") and k[4:] not in os.environ)
    for name in old:
        os.environ[name[4:]] = os.environ[name]
    if old:
        logging.getLogger(__name__).warning("Renamed settings, drop the AXO_ prefix before v1.1.0: %s", ", ".join(old))


adopt_renamed_settings()
