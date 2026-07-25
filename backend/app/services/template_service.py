"""Platform-aware system output template management."""
import json

import yaml

from app.services.setup_service import get_config_value, set_config_value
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
        DEFAULT_SYSTEM_TEMPLATES,
        SYSTEM_TEMPLATE_CONFIG_KEYS,
    )

    output_format = validate_output_format(output_format)
    return (
        output_format,
        SYSTEM_TEMPLATE_CONFIG_KEYS[output_format],
        DEFAULT_SYSTEM_TEMPLATES[output_format],
    )


def get_template(output_format: str = "clash_meta") -> str:
    """Return the raw base template for one output platform."""
    _, key, default = _template_definition(output_format)
    return get_config_value(key, default)


def get_template_config_key(output_format: str = "clash_meta") -> str:
    """Return the SystemConfig key used by one output platform."""
    _, key, _ = _template_definition(output_format)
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
    output_format, key, _ = _template_definition(output_format)
    validate_template(content, output_format)
    set_config_value(key, content)
    return content
