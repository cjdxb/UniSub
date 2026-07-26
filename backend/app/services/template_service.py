"""Platform-aware system output template management."""
import json

import yaml

from app.extensions import db_session
from app.services.setup_service import set_config_value
from app.services.output_formats import (
    OUTPUT_FORMAT_SING_BOX,
    validate_output_format,
)


class TemplateValidationError(Exception):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.details = details or {}


def _template_definition(output_format: str):
    from app.services.setup_service import (
        SYSTEM_TEMPLATE_CONFIG_KEYS,
    )

    output_format = validate_output_format(output_format)
    return output_format, SYSTEM_TEMPLATE_CONFIG_KEYS[output_format]


def get_template(output_format: str = "clash_meta") -> str:
    """Return one validated DB template or fail when it is unavailable."""
    from app.models.system_config import SystemConfig

    output_format, key = _template_definition(output_format)
    cfg = db_session.get(SystemConfig, key)
    if cfg is None or not isinstance(cfg.value, str) or not cfg.value.strip():
        raise TemplateValidationError(
            f"Output template is not configured in the database: {output_format}"
        )
    validate_template(cfg.value, output_format)
    return cfg.value


def get_template_config_key(output_format: str = "clash_meta") -> str:
    """Return the SystemConfig key used by one output platform."""
    _, key = _template_definition(output_format)
    return key


def validate_template(content: str, output_format: str = "clash_meta") -> dict:
    """
    Parse and basic-validate the output template YAML.
    Returns the parsed dict on success, raises TemplateValidationError on failure.
    """
    output_format = validate_output_format(output_format)
    if output_format == OUTPUT_FORMAT_SING_BOX:
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise TemplateValidationError(
                f"JSON syntax error: {exc}",
                {"line": exc.lineno, "column": exc.colno, "jsonError": str(exc)},
            )
    else:
        try:
            parsed = yaml.safe_load(content)
        except yaml.YAMLError as exc:
            raise TemplateValidationError(f"YAML syntax error: {exc}", {"yamlError": str(exc)})

    if not isinstance(parsed, dict):
        raise TemplateValidationError("Template must be an object/mapping")

    return parsed


def update_template(content: str, output_format: str = "clash_meta") -> str:
    """Validate and save a new output template."""
    output_format, key = _template_definition(output_format)
    validate_template(content, output_format)
    set_config_value(key, content)
    from app.services.subscription_cache import (
        invalidate_all_cached_output_subscriptions,
    )

    invalidate_all_cached_output_subscriptions()
    return content
