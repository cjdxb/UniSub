"""Supported output subscription formats and their response metadata."""

import re
import unicodedata
from urllib.parse import quote

OUTPUT_FORMAT_CLASH = "clash"
OUTPUT_FORMAT_CLASH_META = "clash_meta"
OUTPUT_FORMAT_SING_BOX = "sing_box"

SUPPORTED_OUTPUT_FORMATS = {
    OUTPUT_FORMAT_CLASH,
    OUTPUT_FORMAT_CLASH_META,
    OUTPUT_FORMAT_SING_BOX,
}

DEFAULT_OUTPUT_FORMAT = OUTPUT_FORMAT_CLASH_META

OUTPUT_FORMAT_META = {
    OUTPUT_FORMAT_CLASH: {
        "label": "Clash",
        "extension": "yaml",
        "mimetype": "application/x-yaml",
    },
    OUTPUT_FORMAT_CLASH_META: {
        "label": "Clash Meta / Mihomo / OpenClash",
        "extension": "yaml",
        "mimetype": "application/x-yaml",
    },
    OUTPUT_FORMAT_SING_BOX: {
        "label": "Sing-Box",
        "extension": "json",
        "mimetype": "application/json",
    },
}


def validate_output_format(value: str | None) -> str:
    """Return a normalized output format or raise ValueError."""
    normalized = (value or DEFAULT_OUTPUT_FORMAT).strip().lower().replace("-", "_")
    if normalized not in SUPPORTED_OUTPUT_FORMATS:
        raise ValueError(f"Unsupported output format: {value}")
    return normalized


def output_format_meta(value: str | None) -> dict:
    return OUTPUT_FORMAT_META[validate_output_format(value)]


def attachment_content_disposition(name: str | None, extension: str) -> str:
    """Build a safe, UTF-8 aware attachment filename response header."""
    normalized = unicodedata.normalize("NFKC", name or "").strip()
    normalized = re.sub(r"[\x00-\x1f\x7f/\\]+", "_", normalized)
    normalized = normalized.strip(" .") or "subscription"

    safe_extension = re.sub(r"[^A-Za-z0-9]+", "", extension) or "yaml"
    filename = f"{normalized}.{safe_extension}"

    # RFC 6266 requires the plain filename parameter to be ISO-8859-1 safe.
    # Keep it useful for older clients while filename* carries the exact UTF-8 name.
    ascii_name = (
        unicodedata.normalize("NFKD", normalized)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    ascii_name = re.sub(r"[^A-Za-z0-9._-]+", "_", ascii_name).strip("._")
    ascii_name = re.sub(r"_+", "_", ascii_name)
    ascii_name = ascii_name or "subscription"
    ascii_filename = f"{ascii_name}.{safe_extension}"
    encoded_filename = quote(filename, safe="")

    return (
        f'attachment; filename="{ascii_filename}"; '
        f"filename*=UTF-8''{encoded_filename}"
    )
