"""backend/tests/test_cicd_agent_parsing.py"""

from services.cicd_agent_service import _strip_code_fences


def test_clean_yaml_passes_through():
    raw = "name: CI\non: [push]\n"
    assert _strip_code_fences(raw) == raw.strip()


def test_yaml_fenced_block_stripped():
    raw = "```yaml\nname: CI\non: [push]\n```"
    assert _strip_code_fences(raw) == "name: CI\non: [push]"


def test_bare_fenced_block_stripped():
    raw = "```\nname: CI\n```"
    assert _strip_code_fences(raw) == "name: CI"
