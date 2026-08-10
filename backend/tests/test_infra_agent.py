"""backend/tests/test_infra_agent.py"""

import pytest
from services.infra_agent_service import _normalize_platform, _parse_iac_response, InvalidPlatformError


@pytest.mark.parametrize("input_val,expected", [
    ("aws", "AWS"), ("AWS", "AWS"), ("Railway", "Railway"),
    ("digitalocean", "DigitalOcean"), ("  render  ", "Render"),
])
def test_platform_normalization(input_val, expected):
    assert _normalize_platform(input_val) == expected


def test_invalid_platform_rejected():
    with pytest.raises(InvalidPlatformError):
        _normalize_platform("heroku")


def test_iac_response_splits_correctly():
    raw = 'resource "aws_ecs_service" "app" {}\n---KUBERNETES---\napiVersion: apps/v1\nkind: Deployment'
    tf, k8s = _parse_iac_response(raw)
    assert tf == 'resource "aws_ecs_service" "app" {}'
    assert k8s == "apiVersion: apps/v1\nkind: Deployment"


def test_iac_response_missing_marker_degrades_gracefully():
    raw = 'resource "aws_ecs_service" "app" {}'
    tf, k8s = _parse_iac_response(raw)
    assert tf == raw
    assert k8s == ""
