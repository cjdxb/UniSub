"""i18n configuration endpoint."""
from flask import Blueprint
from app.errors import success_response
from app.services.setup_service import get_config_value

bp = Blueprint("i18n", __name__)


@bp.get("/api/i18n/config")
def i18n_config():
    default_locale = get_config_value("default_locale", "zh-CN")
    supported_locales = get_config_value("supported_locales", ["zh-CN"])
    site_name = get_config_value("site_name", "UniSub")
    site_subtitle = get_config_value("site_subtitle", "订阅转换工具")
    return success_response({
        "siteName": site_name,
        "siteSubtitle": site_subtitle,
        "defaultLocale": default_locale,
        "supportedLocales": supported_locales,
    })
