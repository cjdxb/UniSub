"""Tests for node processing pipeline."""
import pytest
from app.services.node_pipeline import run_pipeline, resolve_name_conflicts


def _make_node(name, server="1.2.3.4", ntype="ss"):
    return {"name": name, "type": ntype, "server": server, "port": 443, "raw": {"name": name}}


# ── Filter ───────────────────────────────────────────────────────────────────

def test_filter_removes_info_nodes():
    nodes = [_make_node("套餐信息"), _make_node("HK 01")]
    settings = {"filterKeywords": ["套餐"], "keepKeywords": [], "renameRules": [],
                "removeEmoji": False, "removeMultiplier": False, "removeInfoNodes": True}
    result = run_pipeline(nodes, settings)
    assert len(result) == 1
    assert result[0]["name"] == "HK 01"


def test_keep_keyword_overrides_filter():
    nodes = [_make_node("香港 套餐")]
    settings = {"filterKeywords": ["套餐"], "keepKeywords": ["香港"], "renameRules": [],
                "removeEmoji": False, "removeMultiplier": False, "removeInfoNodes": True}
    result = run_pipeline(nodes, settings)
    assert len(result) == 1


# ── Clean ─────────────────────────────────────────────────────────────────────

def test_remove_emoji():
    nodes = [_make_node("🇭🇰 香港 01")]
    settings = {"filterKeywords": [], "keepKeywords": [], "renameRules": [],
                "removeEmoji": True, "removeMultiplier": False, "removeInfoNodes": False}
    result = run_pipeline(nodes, settings)
    assert "🇭🇰" not in result[0]["name"]


def test_remove_multiplier():
    nodes = [_make_node("香港 01 x1.5")]
    settings = {"filterKeywords": [], "keepKeywords": [], "renameRules": [],
                "removeEmoji": False, "removeMultiplier": True, "removeInfoNodes": False}
    result = run_pipeline(nodes, settings)
    assert "x1.5" not in result[0]["name"]


# ── Auto rename ──────────────────────────────────────────────────────────────

def test_auto_rename():
    nodes = [_make_node("HK 01")]
    settings = {"filterKeywords": [], "keepKeywords": [], "renameRules": [],
                "removeEmoji": False, "removeMultiplier": False, "removeInfoNodes": False}
    result = run_pipeline(nodes, settings, auto_rename=True, source_name="订阅A")
    assert result[0]["name"] == "订阅A-HK 01"


# ── Conflict resolution ──────────────────────────────────────────────────────

def test_resolve_conflicts():
    nodes = [_make_node("HK"), _make_node("HK"), _make_node("JP")]
    result = resolve_name_conflicts(nodes)
    names = [n["name"] for n in result]
    assert names.count("HK") == 1
    assert "HK #1" in names
    assert "JP" in names
