"""Read immutable initialization seed resources from the application package."""

from pathlib import Path


SEED_ROOT = Path(__file__).resolve().parent.parent / "seeds"
DEFAULT_RULE_SEED = "default_rule.yaml"
TEMPLATE_SEEDS = {
    "clash": "templates/clash.yaml",
    "clash_meta": "templates/clash_meta.yaml",
    "sing_box": "templates/sing_box.json",
}


class SeedDataError(RuntimeError):
    """Raised when an initialization seed is missing or empty."""


def load_seed_text(relative_path: str) -> str:
    path = SEED_ROOT / relative_path
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SeedDataError(f"Unable to read seed file: {relative_path}") from exc
    if not content.strip():
        raise SeedDataError(f"Seed file is empty: {relative_path}")
    return content


def load_default_rule_seed() -> str:
    return load_seed_text(DEFAULT_RULE_SEED)


def load_template_seeds() -> dict[str, str]:
    return {
        output_format: load_seed_text(relative_path)
        for output_format, relative_path in TEMPLATE_SEEDS.items()
    }
