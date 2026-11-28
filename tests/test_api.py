"""Pruebas de integración del resumidor de noticias."""
import pytest
from fastapi.testclient import TestClient

from server.application import app
from server.config import Settings
from server.dependencies import get_news_service
from server.services.news import (
    NewsConfigError,
    NewsService,
    NewsServiceError,
    NewsSummary,
)


class FakeOllamaClient:
    """Doble del cliente de Ollama."""

    def generate(self, prompt: str, fallback: str) -> str:
        return "resumen simulado"


class FakeNewsService:
    """Doble del servicio de noticias con resultado o error configurables."""

    def __init__(self, result: NewsSummary | None = None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error

    def summarize(self, category: str, country: str) -> NewsSummary:
        if self._error is not None:
            raise self._error
        assert self._result is not None
        return self._result


@pytest.fixture(autouse=True)
def _clear_dependency_overrides():
    yield
    app.dependency_overrides.clear()


def build_client(service: FakeNewsService) -> TestClient:
    app.dependency_overrides[get_news_service] = lambda: service
    return TestClient(app)


def test_homepage_returns_html() -> None:
    result = NewsSummary("Titular", "Technology", "Resumen")
    with build_client(FakeNewsService(result)) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_static_assets_are_served() -> None:
    result = NewsSummary("Titular", "Technology", "Resumen")
    with build_client(FakeNewsService(result)) as client:
        assert client.get("/static/style.css").status_code == 200
        assert client.get("/static/script.js").status_code == 200


def test_summarize_news_returns_result() -> None:
    result = NewsSummary("Titular", "Technology", "Resumen simulado")
    with build_client(FakeNewsService(result)) as client:
        response = client.post("/summarize_news/", data={"category": "technology", "country": "us"})
    assert response.status_code == 200
    assert response.json() == {
        "title": "Titular",
        "category": "Technology",
        "summary": "Resumen simulado",
    }


def test_summarize_news_handles_missing_key() -> None:
    error = NewsConfigError("NEWS_API_KEY is not configured.")
    with build_client(FakeNewsService(error=error)) as client:
        response = client.post("/summarize_news/", data={"category": "technology"})
    assert response.status_code == 503
    assert "NEWS_API_KEY" in response.json()["detail"]


def test_summarize_news_handles_newsapi_failure() -> None:
    error = NewsServiceError("NewsAPI error: 429")
    with build_client(FakeNewsService(error=error)) as client:
        response = client.post("/summarize_news/", data={"category": "technology"})
    assert response.status_code == 502
    assert "429" in response.json()["detail"]


def test_service_requires_api_key() -> None:
    service = NewsService(FakeOllamaClient(), Settings(news_api_key=""))
    with pytest.raises(NewsConfigError):
        service.fetch_latest_news("technology", "us")
