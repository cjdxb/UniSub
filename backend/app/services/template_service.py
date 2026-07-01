"""System output template management."""
import yaml

from app.services.setup_service import get_config_value, set_config_value


class TemplateValidationError(Exception):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.details = details or {}


def get_template() -> str:
    """Return the raw YAML template string."""
    from app.services.setup_service import DEFAULT_SYSTEM_TEMPLATE
    return get_config_value("system_output_template", DEFAULT_SYSTEM_TEMPLATE)


def validate_template(content: str) -> dict:
    """
    Parse and basic-validate the output template YAML.
    Returns the parsed dict on success, raises TemplateValidationError on failure.
    """
    try:
        parsed = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise TemplateValidationError(f"YAML syntax error: {exc}", {"yamlError": str(exc)})

    if not isinstance(parsed, dict):
        raise TemplateValidationError("Template must be a YAML mapping")

    return parsed


def update_template(content: str) -> str:
    """Validate and save a new output template."""
    validate_template(content)
    set_config_value("system_output_template", content)
    return content
