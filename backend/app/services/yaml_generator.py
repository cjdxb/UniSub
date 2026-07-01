"""Clash/Mihomo YAML config generator."""
import copy
import logging

import yaml

from app.services.node_pipeline import classify_node_region
from app.services.template_service import get_template

logger = logging.getLogger(__name__)

# Default proxy groups (order matters for UI display)
DEFAULT_GROUPS = [
    {
        "name": "节点选择",
        "type": "select",
        "proxies": ["自动选择", "故障转移", "DIRECT"],
    },
    {
        "name": "自动选择",
        "type": "url-test",
        "url": "http://www.gstatic.com/generate_204",
        "interval": 300,
        "proxies": [],
    },
    {
        "name": "故障转移",
        "type": "fallback",
        "url": "http://www.gstatic.com/generate_204",
        "interval": 300,
        "proxies": [],
    },
    {"name": "香港节点", "type": "select", "proxies": []},
    {"name": "日本节点", "type": "select", "proxies": []},
    {"name": "美国节点", "type": "select", "proxies": []},
    {"name": "新加坡节点", "type": "select", "proxies": []},
    {"name": "台湾节点", "type": "select", "proxies": []},
    {"name": "DIRECT", "type": "select", "proxies": ["DIRECT"]},
    {"name": "REJECT", "type": "select", "proxies": ["REJECT"]},
]

ALL_GROUP_NAMES = {g["name"] for g in DEFAULT_GROUPS}


def generate_yaml(nodes: list, rule_content: str = None, template_override: str = None) -> str:
    """
    Generate a complete Clash/Mihomo YAML configuration.

    Parameters
    ----------
    nodes : list of ProxyNode dicts (post-pipeline)
    rule_content : optional YAML string containing a 'rules:' key
    template_override : optional raw YAML string to use instead of the stored template

    Returns the YAML string.
    """
    # Load base template
    template_str = template_override if template_override is not None else get_template()
    try:
        config = yaml.safe_load(template_str) or {}
    except yaml.YAMLError:
        config = {}

    # Build proxy list (Clash format)
    proxy_list = []
    proxy_names = []
    for node in nodes:
        raw = copy.deepcopy(node.get("raw", {}))
        raw["name"] = node["name"]
        proxy_list.append(raw)
        proxy_names.append(node["name"])

    config["proxies"] = proxy_list

    # Build proxy groups
    groups = copy.deepcopy(DEFAULT_GROUPS)

    # Map group name → group dict for quick lookup
    group_map = {g["name"]: g for g in groups}

    # Region groups: collect nodes per region
    region_groups = {"香港节点", "日本节点", "美国节点", "新加坡节点", "台湾节点"}
    all_region_nodes = []  # nodes that belong to at least one region group

    for node in nodes:
        name = node["name"]
        regions = classify_node_region(name)
        for region in regions:
            if region in group_map:
                group_map[region]["proxies"].append(name)
        if regions:
            all_region_nodes.append(name)

    # 自动选择 and 故障转移 use all nodes
    for gname in ("自动选择", "故障转移"):
        if gname in group_map:
            group_map[gname]["proxies"] = proxy_names[:]

    # 节点选择: DIRECT + all nodes after auto/fallback
    select_group = group_map.get("节点选择")
    if select_group:
        select_group["proxies"] = ["自动选择", "故障转移"] + proxy_names + ["DIRECT"]

    # Remove empty region groups
    groups = [g for g in groups if g["proxies"] or g["name"] in ("DIRECT", "REJECT",
                                                                   "节点选择", "自动选择", "故障转移")]

    config["proxy-groups"] = groups

    # Apply rules
    rules = []
    if rule_content:
        try:
            parsed = yaml.safe_load(rule_content)
            if isinstance(parsed, dict) and "rules" in parsed:
                rules = parsed["rules"]
        except yaml.YAMLError:
            logger.warning("Failed to parse rule content; using empty rules")

    config["rules"] = rules

    return yaml.dump(config, allow_unicode=True, sort_keys=False, default_flow_style=False)
