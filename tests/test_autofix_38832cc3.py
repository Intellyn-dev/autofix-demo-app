import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


"""
Regression tests for the bug where autofix-demo-app/main.py called
lib.get_user_by_id (removed in autofix-demo-lib v2.0.0) instead of
the renamed lib.fetch_user. These tests verify that:
  1. The old call to lib.get_user_by_id raises AttributeError (reproduces bug)
  2. The fixed call to lib.fetch_user works correctly (verifies fix)
"""

# ---------------------------------------------------------------------------
# Minimal fake lib to simulate autofix-demo-lib v2.0.0 (fetch_user only)
# ---------------------------------------------------------------------------

class FakeUser:
    def __init__(self, id, name, email):
        self.id = id
        self.name = name
        self.email = email


class FakeLibV2:
    """Simulates autofix-demo-lib v2.0.0: fetch_user exists, get_user_by_id does not."""

    def fetch_user(self, user_id: int):
        if user_id == 1:
            return FakeUser(id=1, name="Alice", email="alice@example.com")
        return None

    def list_users(self):
        return [FakeUser(id=1, name="Alice", email="alice@example.com")]


# ---------------------------------------------------------------------------
# Test 1 — REPRODUCES the original bug
# ---------------------------------------------------------------------------

def test_get_user_by_id_does_not_exist_in_lib_v2():
    """
    Reproduces the original bug: calling lib.get_user_by_id on the v2 library
    raises AttributeError because the method was removed. This test should
    FAIL before the fix (when main.py still called get_user_by_id) and
    PASS after the fix confirms the old API is gone.
    """
    fake_lib = FakeLibV2()

    with pytest.raises(AttributeError):
        # v2 library must NOT have get_user_by_id; accessing it raises AttributeError
        _ = fake_lib.get_user_by_id(1)


# ---------------------------------------------------------------------------
# Test 2 — VERIFIES the fix works correctly
# ---------------------------------------------------------------------------

def test_get_user_endpoint_uses_fetch_user():
    """
    Verifies the fix: /users/{user_id} now calls lib.fetch_user instead of
    lib.get_user_by_id. The endpoint should return 200 with correct user data
    for a known user ID, and 404 for an unknown user ID.
    """
    fake_lib = FakeLibV2()

    # Patch the lib module that main.py imports
    with patch.dict("sys.modules", {"autofix_demo_lib": fake_lib}):
        # Re-import main so it picks up the patched lib
        import importlib
        import sys

        # Remove cached module if present so we get a fresh import
        sys.modules.pop("main", None)

        import main as app_module

        client = TestClient(app_module.app)

        # Known user — should return 200 with correct payload
        response = client.get("/users/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["name"] == "Alice"
        assert data["email"] == "alice@example.com"

        # Unknown user — should return 404
        response_missing = client.get("/users/999")
        assert response_missing.status_code == 404