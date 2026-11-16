"""Tests for ReconX explicitly authorized private lab CIDR handling.

Verifies that RFC 1918 private lab networks can be authorized via strict configuration,
while unauthorized internal networks and dangerous destinations (localhost, 127.0.0.1,
169.254.169.254 cloud metadata, ::1) remain unconditionally restricted.
"""

import os
import pytest

from reconx.core.config.manager import config_manager
from reconx.core.scope import ScopeEvaluator, is_restricted_target_address
from reconx.core.utils.http_client import is_private_ip


def test_unauthorized_private_ip_is_restricted():
    """Verify default fail-closed behavior: unauthorized private IPs are restricted."""
    assert is_restricted_target_address("10.10.10.5", authorized_lab_cidrs=[]) is True
    assert is_restricted_target_address("192.168.1.1", authorized_lab_cidrs=[]) is True
    assert is_restricted_target_address("172.16.50.1", authorized_lab_cidrs=[]) is True
    assert is_private_ip("10.10.10.5", authorized_lab_cidrs=[]) is True
    assert is_private_ip("192.168.1.1", authorized_lab_cidrs=[]) is True


def test_explicitly_authorized_lab_cidr_is_permitted():
    """Verify that specifying authorized_lab_cidrs permits targets within that CIDR."""
    lab_cidrs = ["10.10.10.0/24", "192.168.56.0/24"]
    # Addresses inside the authorized lab CIDR are permitted
    assert is_restricted_target_address("10.10.10.5", authorized_lab_cidrs=lab_cidrs) is False
    assert is_restricted_target_address("10.10.10.254", authorized_lab_cidrs=lab_cidrs) is False
    assert is_restricted_target_address("192.168.56.101", authorized_lab_cidrs=lab_cidrs) is False
    assert is_private_ip("10.10.10.5", authorized_lab_cidrs=lab_cidrs) is False
    assert is_private_ip("192.168.56.101", authorized_lab_cidrs=lab_cidrs) is False

    # Addresses outside the authorized lab CIDR remain restricted
    assert is_restricted_target_address("10.10.11.1", authorized_lab_cidrs=lab_cidrs) is True
    assert is_restricted_target_address("192.168.1.1", authorized_lab_cidrs=lab_cidrs) is True
    assert is_restricted_target_address("172.16.0.1", authorized_lab_cidrs=lab_cidrs) is True
    assert is_private_ip("10.10.11.1", authorized_lab_cidrs=lab_cidrs) is True


def test_localhost_and_metadata_unconditionally_restricted():
    """Verify security invariant: loopback, localhost, and cloud metadata can NEVER be authorized."""
    # Even if someone attempts to authorize loopback or wide ranges
    bypass_attempt = ["127.0.0.0/8", "169.254.0.0/16", "0.0.0.0/0"]

    assert is_restricted_target_address("127.0.0.1", authorized_lab_cidrs=bypass_attempt) is True
    assert is_restricted_target_address("localhost", authorized_lab_cidrs=bypass_attempt) is True
    assert is_restricted_target_address("169.254.169.254", authorized_lab_cidrs=bypass_attempt) is True
    assert is_restricted_target_address("0.0.0.0", authorized_lab_cidrs=bypass_attempt) is True
    assert is_restricted_target_address("::1", authorized_lab_cidrs=bypass_attempt) is True

    assert is_private_ip("127.0.0.1", authorized_lab_cidrs=bypass_attempt) is True
    assert is_private_ip("169.254.169.254", authorized_lab_cidrs=bypass_attempt) is True
    assert is_private_ip("0.0.0.0", authorized_lab_cidrs=bypass_attempt) is True


def test_scope_evaluator_with_authorized_lab_cidr():
    """Verify ScopeEvaluator permits authorized lab CIDRs when in project scope."""
    evaluator = ScopeEvaluator()
    rules = [
        {"id": "r1", "rule_type": "INCLUDE", "pattern": "10.10.10.0/24", "is_active": True}
    ]

    # Without authorized_lab_cidrs, SSRF boundary blocks the private address
    decision_blocked = evaluator.evaluate("10.10.10.42", rules=rules, authorized_lab_cidrs=[])
    assert decision_blocked.status == "OUT_OF_SCOPE"
    assert "restricted" in decision_blocked.reason.lower()

    # With authorized_lab_cidrs, the authorized lab target evaluates to IN_SCOPE
    decision_allowed = evaluator.evaluate(
        "10.10.10.42", rules=rules, authorized_lab_cidrs=["10.10.10.0/24"]
    )
    assert decision_allowed.status == "IN_SCOPE"
    assert decision_allowed.matched_rule_id == "r1"


def test_config_manager_env_override(monkeypatch):
    """Verify RECONX_AUTHORIZED_LAB_CIDRS environment variable dynamically configures lab CIDRs."""
    monkeypatch.setenv("RECONX_AUTHORIZED_LAB_CIDRS", "10.10.20.0/24, 192.168.100.0/24")
    cidrs = config_manager.get_authorized_lab_cidrs()
    assert "10.10.20.0/24" in cidrs
    assert "192.168.100.0/24" in cidrs
