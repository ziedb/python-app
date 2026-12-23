import pytest

from app import create_app


@pytest.fixture
def client():
    """Un client de test sur une application neuve (liste de tâches réinitialisée)."""
    return create_app().test_client()
