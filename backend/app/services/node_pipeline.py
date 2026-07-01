"""Node processing pipeline: filter → rename → clean → deduplicate."""
import fnmatch
import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

# ── Region keyword patterns for proxy group auto-classification ───────────────
REGION_PATTERNS = {
    "香港节点": re.compile(r"HK|Hong Kong|香港|港", re.IGNORECASE),
    "日本节点": re.compile(r"JP|Japan|Tokyo|Osaka|日本|日[^期]", re.IGNORECASE),
    "美国节点": re.compile(r"US|United States|America|Los Angeles|美国|美[^食]", re.IGNORECASE),
    "新加坡节点": re.compile(r"SG|Singapore|新加坡|狮城", re.IGNORECASE),
    "台湾节点": re.compile(r"TW|Taiwan|台湾|台[^风]", re.IGNORECASE),
}

# Multiplier pattern: e.g. x1.5, ×2, 1.5x
_MULTIPLIER_RE = re.compile(r"[x×Xx]\s*[\d.]+|[\d.]+\s*[x×Xx]", re.IGNORECASE)
# Emoji pattern (any character with Emoji property)
_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002600-\U000027BF"
    "\U0001F900-\U0001F9FF"
    "\U00002702-\U000027B0"
    "\U0000FE00-\U0000FE0F"
    "]+",
    re.UNICODE,
)


def run_pipeline(nodes: list, settings: dict, auto_rename: bool = False,
                 source_name: str = "") -> list:
    """
    Run the full node processing pipeline.

    Parameters
    ----------
    nodes : list of ProxyNode dicts
    settings : dict from UserSettings.to_dict()
    auto_rename : bool – prefix node names with subscription name
    source_name : str – name of the source subscription (used for auto_rename and dedup)

    Returns
    -------
    Processed list of ProxyNode dicts
    """
    filter_kw = settings.get("filterKeywords") or []
    keep_kw = settings.get("keepKeywords") or []
    rename_rules = settings.get("renameRules") or []
    remove_emoji = settings.get("removeEmoji", True)
    remove_multiplier = settings.get("removeMultiplier", True)
    remove_info = settings.get("removeInfoNodes", True)

    # 1. Filter information/advertising nodes
    if remove_info:
        nodes = _filter_info_nodes(nodes, filter_kw, keep_kw)

    # 2. Apply user rename rules
    if rename_rules:
        nodes = _apply_rename_rules(nodes, rename_rules)

    # 3. Clean: remove emoji, multiplier info, extra spaces
    nodes = _clean_names(nodes, remove_emoji=remove_emoji, remove_multiplier=remove_multiplier)

    # 4. Auto-rename: prefix with subscription name
    if auto_rename and source_name:
        nodes = _prefix_source_name(nodes, source_name)

    return nodes


def resolve_name_conflicts(all_nodes: list) -> list:
    """
    Ensure all node names in the combined list are unique.
    Appends a sequence number to duplicates.
    """
    seen: dict[str, int] = {}
    result = []
    for node in all_nodes:
        name = node["name"]
        if name not in seen:
            seen[name] = 0
            result.append(node)
        else:
            seen[name] += 1
            new_name = f"{name} #{seen[name]}"
            node = dict(node)
            node["name"] = new_name
            node["raw"] = dict(node.get("raw", {}))
            node["raw"]["name"] = new_name
            result.append(node)
    return result


def classify_node_region(name: str) -> list:
    """Return a list of region proxy-group names this node belongs to."""
    groups = []
    for group, pattern in REGION_PATTERNS.items():
        if pattern.search(name):
            groups.append(group)
    return groups


# ── Private helpers ───────────────────────────────────────────────────────────

def _filter_info_nodes(nodes: list, filter_kw: list, keep_kw: list) -> list:
    """Remove nodes whose names match filter_kw but not keep_kw."""
    if not filter_kw:
        return nodes
    result = []
    for node in nodes:
        name = node["name"]
        matched_filter = any(kw.lower() in name.lower() for kw in filter_kw)
        if matched_filter:
            matched_keep = any(kw.lower() in name.lower() for kw in keep_kw)
            if not matched_keep:
                logger.debug("Filtered info node: %s", name)
                continue
        result.append(node)
    return result


def _apply_rename_rules(nodes: list, rename_rules: list) -> list:
    """Apply rename rules (wildcard or regex) to node names."""
    result = []
    for node in nodes:
        name = node["name"]
        for rule in rename_rules:
            rule_type = rule.get("type", "wildcard")
            pattern = rule.get("pattern", "")
            replacement = rule.get("replacement", "")
            try:
                if rule_type == "regex":
                    name = re.sub(pattern, replacement, name)
                else:  # wildcard
                    # Convert wildcard to regex and apply
                    regex = fnmatch.translate(pattern)
                    if re.fullmatch(regex, name):
                        name = replacement
            except Exception as exc:
                logger.warning("Rename rule error (pattern=%s): %s", pattern, exc)
        if name != node["name"]:
            node = dict(node)
            node["name"] = name
            node["raw"] = dict(node.get("raw", {}))
            node["raw"]["name"] = name
        result.append(node)
    return result


def _clean_names(nodes: list, remove_emoji: bool, remove_multiplier: bool) -> list:
    """Clean node names: remove emoji, multiplier strings, extra whitespace."""
    result = []
    for node in nodes:
        name = node["name"]
        if remove_emoji:
            name = _EMOJI_RE.sub("", name)
        if remove_multiplier:
            name = _MULTIPLIER_RE.sub("", name)
        name = " ".join(name.split())  # collapse whitespace
        name = name.strip()
        if not name:
            name = f"{node.get('type', 'node').upper()}-{node.get('server', 'unknown')}"
        if name != node["name"]:
            node = dict(node)
            node["name"] = name
            node["raw"] = dict(node.get("raw", {}))
            node["raw"]["name"] = name
        result.append(node)
    return result


def _prefix_source_name(nodes: list, source_name: str) -> list:
    """Prefix every node name with the source subscription name."""
    result = []
    for node in nodes:
        new_name = f"{source_name}-{node['name']}"
        node = dict(node)
        node["name"] = new_name
        node["raw"] = dict(node.get("raw", {}))
        node["raw"]["name"] = new_name
        result.append(node)
    return result
