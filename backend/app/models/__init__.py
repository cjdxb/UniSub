"""Models package — import everything so SQLAlchemy metadata is populated."""


def _import_all_models():
    from . import (  # noqa: F401
        user,
        subscription_rule,
        source_subscription,
        conversion,
        conversion_source,
        user_settings,
        system_config,
        conversion_log,
    )
