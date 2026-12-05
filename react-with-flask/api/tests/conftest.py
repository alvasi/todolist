"""Shared pytest fixtures / env for the API suite."""

import os

import pytest


@pytest.fixture(autouse=True)
def _default_test_env(monkeypatch):
    """Keep unit tests on a safe default secret unless a test overrides env."""
    monkeypatch.setenv("FLASK_ENV", os.environ.get("FLASK_ENV", "development"))
    if "SECRET_KEY" not in os.environ:
        monkeypatch.setenv("SECRET_KEY", "test-secret-key")
