"""Rule CRUD, validation, and preview helpers."""
import re

import yaml

from app.extensions import db_session
from app.errors import ErrorCode
from app.models.subscription_rule import SubscriptionRule

BUILTIN_POLICIES = {
    "DIRECT",
    "REJECT",
    "REJECT-DROP",
}
SUPPORTED_PROXY_GROUP_TYPES = {
    "select",
    "url-test",
    "fallback",
    "load-balance",
}


class RuleValidationError(Exception):
    def __init__(self, code: str, message: str, details: dict = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


def validate_rule_content(content: str) -> list:
    """
    Parse and validate Clash-format rule YAML.
    Returns the list of rule strings on success.
    Raises RuleValidationError on failure.
    """
    try:
        parsed = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            f"YAML syntax error: {exc}",
            {"yamlError": str(exc)},
        )

    if not isinstance(parsed, dict) or "rules" not in parsed:
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "Missing 'rules' key in rule content",
        )

    proxy_groups = parsed.get("proxy-groups", [])
    if not isinstance(proxy_groups, list):
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "'proxy-groups' must be a list",
        )

    group_names = set()
    for i, group in enumerate(proxy_groups):
        if not isinstance(group, dict):
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Proxy group at index {i} must be an object",
            )
        name = group.get("name")
        group_type = group.get("type")
        if not isinstance(name, str) or not name.strip():
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Proxy group at index {i} must have a non-empty name",
            )
        if name in group_names:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Duplicate proxy group name: '{name}'",
            )
        if group_type not in SUPPORTED_PROXY_GROUP_TYPES:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Unsupported proxy group type for '{name}': '{group_type}'",
            )
        proxies = group.get("proxies", [])
        if not isinstance(proxies, list) or not all(
            isinstance(target, str) and target.strip()
            for target in proxies
        ):
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"'proxies' for proxy group '{name}' must be a list of names",
            )
        if not proxies and not (
            group.get("include-all")
            or group.get("include-all-proxies")
        ):
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Proxy group '{name}' must include proxies or enable include-all-proxies",
            )
        for filter_key in ("filter", "exclude-filter", "exclude-type"):
            pattern = group.get(filter_key)
            if pattern:
                try:
                    re.compile(str(pattern))
                except re.error as exc:
                    raise RuleValidationError(
                        ErrorCode.CONFIG_VALIDATION_FAILED,
                        f"Invalid {filter_key} for proxy group '{name}': {exc}",
                    ) from exc
        group_names.add(name)

    rule_providers = parsed.get("rule-providers", {})
    if not isinstance(rule_providers, dict):
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "'rule-providers' must be an object",
        )
    for name, provider in rule_providers.items():
        if not isinstance(name, str) or not name.strip():
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                "Rule provider names must be non-empty strings",
            )
        if not isinstance(provider, dict) or not provider:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Rule provider '{name}' must be a non-empty object",
            )
        sing_box = provider.get("sing-box")
        if sing_box is not None and not isinstance(sing_box, dict):
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"'sing-box' definition for rule provider '{name}' must be an object",
            )

    rules = parsed["rules"]
    if not isinstance(rules, list) or not rules:
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "'rules' must be a non-empty list",
        )

    has_match = False
    for i, rule in enumerate(rules):
        if not isinstance(rule, str):
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Rule at index {i} must be a string",
            )
        parts = rule.split(",")
        if len(parts) < 2:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Invalid rule format at index {i}: '{rule}'",
            )
        rule_type = parts[0].strip().upper()
        if rule_type != "MATCH" and len(parts) < 3:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Invalid rule format at index {i}: '{rule}'",
            )
        policy = parts[1].strip() if rule_type == "MATCH" else parts[2].strip()

        if policy.upper() not in BUILTIN_POLICIES and policy not in group_names:
            raise RuleValidationError(
                ErrorCode.CONFIG_VALIDATION_FAILED,
                f"Rule at index {i} references undefined proxy group '{policy}'",
            )
        if rule_type == "RULE-SET":
            provider_name = parts[1].strip()
            if provider_name not in rule_providers:
                raise RuleValidationError(
                    ErrorCode.CONFIG_VALIDATION_FAILED,
                    f"Rule at index {i} references undefined rule provider "
                    f"'{provider_name}'",
                )

        if rule_type == "MATCH":
            has_match = True

    if not has_match:
        raise RuleValidationError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "Rules must contain a MATCH catch-all entry",
        )

    return rules


def create_rule(user_id: str, name: str, content: str) -> SubscriptionRule:
    """Create a user rule after validation."""
    validate_rule_content(content)
    rule = SubscriptionRule(user_id=user_id, name=name, content=content)
    db_session.add(rule)
    db_session.commit()
    return rule


def update_rule(rule: SubscriptionRule, data: dict) -> SubscriptionRule:
    if "name" in data:
        rule.name = data["name"]
    if "content" in data:
        validate_rule_content(data["content"])
        rule.content = data["content"]
    if "enabled" in data:
        rule.enabled = data["enabled"]
    db_session.commit()
    if "content" in data or "enabled" in data:
        from app.models.conversion import Conversion
        from app.services.subscription_cache import (
            invalidate_cached_output_subscription,
        )

        conversion_ids = (
            db_session.query(Conversion.id)
            .filter(
                Conversion.rule_id == rule.id,
                Conversion.status != "deleted",
            )
            .all()
        )
        for (conversion_id,) in conversion_ids:
            invalidate_cached_output_subscription(conversion_id)
    return rule


def delete_rule(rule: SubscriptionRule):
    """Delete a rule, raising an error if it is still referenced by a conversion."""
    from app.models.conversion import Conversion
    in_use = db_session.query(Conversion).filter(
        Conversion.rule_id == rule.id,
        Conversion.status != "deleted",
    ).first()
    if in_use:
        raise RuleValidationError(
            ErrorCode.RULE_IN_USE,
            f"Rule '{rule.name}' is still in use by conversion '{in_use.name}'",
        )
    db_session.delete(rule)
    db_session.commit()
