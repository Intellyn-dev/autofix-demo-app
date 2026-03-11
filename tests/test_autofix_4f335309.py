import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


"""
Regression tests for the breaking rename of `get_user_by_id` -> `fetch_user`
in autofix-demo-lib v2.0.0.

Bug: main.py called lib.get_user_by_id() which was removed in demo-lib v2.0.0,
causing an AttributeError at runtime on GET /users/{user_id}.

Fix: updated the call site to use lib.fetch_user(user_id) instead.
"""


@pytest.fixture
def mock_lib():
    """Provide a mock autofix_demo_lib with the v2.0.0 API (fetch_user, no get_user_by_id)."""
    mock = MagicMock()
    mock.list_users.return_value = []
    # Simulate v2.0.0: get_user_by_id does NOT exist
    del mock.get_user_by_id
    return mock


@pytest.fixture
def client(mock_lib):
    with patch.dict("sys.modules", {"autofix_demo_lib": mock_lib}):
        # Re-import app after patching the module
        import importlib
        import main
        importlib.reload(main)
        yield TestClient(main.app), mock_lib


def test_bug_reproduced_get_user_by_id_raises_attribute_error(mock_lib):
    """
    REPRODUCES THE BUG: Calling lib.get_user_by_id on the v2.0.0 lib
    (which only has fetch_user) raises AttributeError.
    This test confirms the old call pattern is broken.
    """
    # Simulate the removed method by ensuring it raises AttributeError
    del mock_lib.get_user_by_id  # already deleted, but explicit for clarity
    with pytest.raises(AttributeError):
        _ = mock_lib.get_user_by_id(1)


def test_fix_fetch_user_called_correctly(client):
    """
    VERIFIES THE FIX: GET /users/{user_id} now calls lib.fetch_user(user_id)
    instead of the removed lib.get_user_by_id(user_id), and returns the
    correct user data without raising an AttributeError.
    """
    test_client, mock_lib = client

    fake_user = MagicMock()
    fake_user.id = 42
    fake_user.name = "Alice"
    fake_user.email = "alice@example.com"
    mock_lib.fetch_user.return_value = fake_user

    response = test_client.get("/users/42")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 42
    assert data["name"] == "Alice"
    assert data["email"] == "alice@example.com"

    # Confirm fetch_user was called with the correct argument
    mock_lib.fetch_user.assert_called_once_with(42)

    # Confirm the old removed method was never called
    mock_lib.get_user_by_id.assert_not_called()