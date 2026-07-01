"""Tests for node processing pipeline."""
import pytest
from app.services.node_pipeline import run_pipeline, resolve_name_conflicts, classify_node_region


def _make_node(name, server="1.2.3.4", ntype="ss"):
    return {"name": name, "type": ntype, "server": server, "port": 443, "raw": {"name": name}}


# ── Region classification ────────────────────────────────────────────────────

def test_classify_hong_kong():
    assert "香港节点" in classify_node_region("HK 01")
    assert "香港节点" in classify_node_region("香港 节点")


def test_classify_japan():
    assert "日本节点" in classify_node_region("JP Tokyo")
    assert "日本节点" in classify_node_region("日本 01")


def test_classify_us():
    assert "美国节点" in classify_node_region("US Los Angeles")


def test_classify_singapore():
    assert "新加坡节点" in classify_node_region("SG Singapore")


def test_classify_taiwan():
    assert "台湾节点" in classify_node_region("TW 01")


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
