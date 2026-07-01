"""System initialization and config access."""
import logging

from app.extensions import db_session

logger = logging.getLogger(__name__)

DEFAULT_CONFIGS = {
    "site_name": "UniSub",
    "site_subtitle": "订阅转换工具",
    "cache_ttl_minutes": 60,
    "request_timeout_seconds": 15,
    "max_subscription_size_mb": 5,
    "max_node_count": 500,
    "fallback_to_last_success": True,
    "allow_yaml_preview": True,
    "allow_yaml_download": True,
    "default_token_days": 90,
    "max_token_days": 365,
    "default_locale": "zh-CN",
    "supported_locales": ["zh-CN"],
}

DEFAULT_SYSTEM_RULE_CONTENT = """\
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - DOMAIN-SUFFIX,youtube.com,节点选择
  - DOMAIN-SUFFIX,openai.com,节点选择
  - DOMAIN-SUFFIX,github.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
"""

DEFAULT_SYSTEM_TEMPLATE = """\
mixed-port: 7890
allow-lan: true
mode: rule
log-level: info
dns:
  enable: true
  ipv6: false
  nameserver:
    - 119.29.29.29
    - 8.8.8.8
"""


def is_initialized() -> bool:
    """Return True only when an active admin account exists.

    Config rows can survive a broken or partial setup. They are not sufficient
    to consider the system usable because nobody can legitimately log in.
    """
    from app.models.user import User

    admin = db_session.query(User).filter_by(role="admin", status="active").first()
    return admin is not None


def initialize_system(admin_username: str, admin_password: str) -> dict:
    """
    Perform first-time system setup:
    - Create admin user
    - Write default system configs
    - Create default system rule
    - Create default system template
    Returns the created admin user dict.
    """
    from app.models.user import User
    from app.models.subscription_rule import SubscriptionRule
    from app.models.system_config import SystemConfig
    from app.services.auth_service import hash_password

    existing_admin = db_session.query(User).filter_by(role="admin", status="active").first()
    if existing_admin is not None:
        raise ValueError("System is already initialized")

    # Create or repair the requested admin user.
    admin = db_session.query(User).filter_by(username=admin_username).first()
    if admin is None:
        admin = User(username=admin_username)
        db_session.add(admin)
    admin.password_hash = hash_password(admin_password)
    admin.role = "admin"
    admin.status = "active"

    # Write default system configs. Use upsert semantics so setup can repair a
    # database that has config rows but no usable admin account.
    for key, value in DEFAULT_CONFIGS.items():
        cfg = db_session.get(SystemConfig, key)
        if cfg is None:
            cfg = SystemConfig(key=key, value=value)
            db_session.add(cfg)
        else:
            cfg.value = value

    # Create default system rule if it is missing.
    system_rule = db_session.query(SubscriptionRule).filter_by(
        user_id=None,
        is_default=True,
        is_system=True,
    ).first()
    if system_rule is None:
        system_rule = SubscriptionRule(
            user_id=None,
            name="系统默认规则",
            content=DEFAULT_SYSTEM_RULE_CONTENT,
            is_default=True,
            is_system=True,
            enabled=True,
        )
        db_session.add(system_rule)
    else:
        system_rule.name = "系统默认规则"
        system_rule.content = DEFAULT_SYSTEM_RULE_CONTENT
        system_rule.enabled = True

    # Create default system template
    template_cfg = db_session.get(SystemConfig, "system_output_template")
    if template_cfg is None:
        template_cfg = SystemConfig(key="system_output_template", value=DEFAULT_SYSTEM_TEMPLATE)
        db_session.add(template_cfg)
    else:
        template_cfg.value = DEFAULT_SYSTEM_TEMPLATE

    db_session.commit()
    logger.info("System initialized; admin user id=%s", admin.id)
    return admin.to_dict()


def get_config_value(key: str, default=None):
    """Retrieve a single system config value, returning default if missing."""
    from app.models.system_config import SystemConfig
    cfg = db_session.get(SystemConfig, key)
    if cfg is None:
        return default
    return cfg.value


def get_all_configs() -> dict:
    """Return all system config key/value pairs."""
    from app.models.system_config import SystemConfig
    rows = db_session.query(SystemConfig).all()
    return {r.key: r.value for r in rows}


def set_config_value(key: str, value):
    """Set or update a single system config value."""
    from app.models.system_config import SystemConfig
    from datetime import datetime, timezone

    cfg = db_session.get(SystemConfig, key)
    if cfg is None:
        cfg = SystemConfig(key=key, value=value)
        db_session.add(cfg)
    else:
        cfg.value = value
        cfg.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db_session.commit()
