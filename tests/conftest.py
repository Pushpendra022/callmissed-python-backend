import pytest
import os
from unittest.mock import MagicMock, AsyncMock
from fastapi.testclient import TestClient

# Set up mandatory test environment variables before importing app
os.environ["CALLMISSED_API_KEY"] = "cm_test_api_key_for_unit_tests"
os.environ["CALLMISSED_BASE_URL"] = "https://api.callmissed.com/v1"
os.environ["HOST"] = "127.0.0.1"
os.environ["PORT"] = "8001"
os.environ["DEBUG"] = "False"

from app.main import app
from app.services.callmissed import get_callmissed_service

@pytest.fixture
def mock_service():
    """
    Provides a mock CallMissedService singleton.
    """
    mock = MagicMock()
    mock.chat_completion = AsyncMock()
    mock.generate_image = AsyncMock()
    mock.vision_completion = AsyncMock(return_value="mock answer")
    return mock

@pytest.fixture
def client(mock_service):
    """
    Exposes a TestClient with the mocked service dependency injected.
    """
    app.dependency_overrides[get_callmissed_service] = lambda: mock_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
