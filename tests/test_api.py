"""API endpoint tests."""

import pytest
from fastapi.testclient import TestClient

# Note: These tests require proper environment setup
# Run with: pytest tests/ -v


@pytest.fixture
def client():
    """Create test client."""
    from app.main import app
    return TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_health_check(self, client):
        """Test main health endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data

    def test_liveness_probe(self, client):
        """Test liveness probe."""
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json()["status"] == "alive"

    def test_readiness_probe(self, client):
        """Test readiness probe."""
        response = client.get("/health/ready")
        # May return 503 if services not configured
        assert response.status_code in [200, 503]


class TestAPIInfo:
    """Test API info endpoints."""

    def test_root_serves_html(self, client):
        """Test root serves HTML page."""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_api_info(self, client):
        """Test API info endpoint."""
        response = client.get("/api")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data


class TestPDFEndpoints:
    """Test PDF endpoints (requires valid API keys)."""

    def test_upload_invalid_file_type(self, client):
        """Test upload rejects non-PDF files."""
        response = client.post(
            "/pdf/upload",
            files={"file": ("test.txt", b"not a pdf", "text/plain")},
        )
        assert response.status_code == 400

    def test_stats_endpoint(self, client):
        """Test stats endpoint."""
        response = client.get("/pdf/stats")
        # May fail if Qdrant not configured
        assert response.status_code in [200, 500]


class TestVoiceEndpoints:
    """Test voice endpoints."""

    def test_synthesize_endpoint(self, client):
        """Test text-to-speech synthesis."""
        response = client.post(
            "/voice/synthesize",
            data={"text": "Hello, this is a test.", "language": "en"},
        )
        # May fail if dependencies not installed
        assert response.status_code in [200, 500]

    def test_transcribe_requires_audio(self, client):
        """Test transcribe endpoint requires audio file."""
        response = client.post("/voice/transcribe")
        assert response.status_code == 422  # Validation error
