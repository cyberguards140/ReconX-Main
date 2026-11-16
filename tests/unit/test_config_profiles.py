"""Tests for ReconX authoritative configuration profile consistency.

Verifies that the configuration directory, CLI, and config manager adhere to exactly
one authoritative profile set: 'passive', 'standard', 'deep', and 'custom'.
"""

import pytest
from reconx.core.config.manager import config_manager


def test_authoritative_profile_set():
    """Verify that exactly the four authoritative profiles are registered."""
    profiles = config_manager.list_profiles()
    assert sorted(profiles) == ["custom", "deep", "passive", "standard"], (
        f"Expected exact profiles ['custom', 'deep', 'passive', 'standard'], got {profiles}"
    )


@pytest.mark.parametrize("profile_name", ["passive", "standard", "deep", "custom"])
def test_each_profile_loads_and_has_required_keys(profile_name):
    """Verify each profile loads cleanly and has name, description, and engine configurations."""
    prof = config_manager.get_profile(profile_name)
    assert prof.get("name") == profile_name
    assert "description" in prof
    assert "engines" in prof
    assert isinstance(prof["engines"], dict)

    # Test unified load_profile overlay
    merged = config_manager.load_profile(profile_name)
    assert merged["active_profile"] == profile_name
    assert "engines" in merged
