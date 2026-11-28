"""Lógica de dominio: obtención y resumen de noticias con NewsAPI."""
from dataclasses import dataclass

import requests

from server.config import Settings
from server.services.ollama import OllamaClient


class NewsServiceError(Exception):
    """No se pudo obtener o resumir la noticia."""


class NewsConfigError(NewsServiceError):
    """Falta la configuración necesaria para consultar NewsAPI."""


@dataclass
class NewsSummary:
    """Titular, categoría y resumen de una noticia."""

    title: str
    category: str
    summary: str


class NewsService:
    """Consulta NewsAPI y resume el primer artículo con el modelo local."""

    FALLBACK = "No summary generated."

    def __init__(self, client: OllamaClient, settings: Settings) -> None:
        """Guarda el cliente de Ollama y la configuración.

        :param client: Cliente configurado para el modelo local.
        :type client: server.services.ollama.OllamaClient
        :param settings: Configuración con la clave y la URL de NewsAPI.
        :type settings: server.config.Settings
        """
        self._client = client
        self._settings = settings

    def fetch_latest_news(self, category: str, country: str) -> tuple[str, str]:
        """Obtiene el titular y el contenido del primer artículo.

        :param category: Categoría de NewsAPI.
        :type category: str
        :param country: Código de país de dos letras.
        :type country: str
        :returns: Tupla ``(titular, contenido)``.
        :rtype: tuple[str, str]
        :raises NewsConfigError: Si falta ``NEWS_API_KEY``.
        :raises NewsServiceError: Si la petición falla o no hay artículos.
        """
        if not self._settings.news_api_key.strip():
            raise NewsConfigError(
                "NEWS_API_KEY is not configured. Add it to the .env file."
            )

        params = {
            "category": category,
            "country": country,
            "apiKey": self._settings.news_api_key,
        }

        try:
            response = requests.get(
                self._settings.news_api_url,
                params=params,
                timeout=self._settings.news_timeout,
            )
        except requests.exceptions.RequestException as exc:
            raise NewsServiceError(f"Request to NewsAPI failed: {exc}") from exc

        if response.status_code != 200:
            raise NewsServiceError(f"NewsAPI error: {response.status_code}")

        articles = response.json().get("articles", [])
        if not articles:
            raise NewsServiceError("No news articles found.")

        article = articles[0]
        title = article.get("title") or "Untitled"
        content = article.get("description") or article.get("content") or ""
        if not content.strip():
            raise NewsServiceError("The article has no content to summarize.")

        return title, content

    def summarize(self, category: str = "technology", country: str = "us") -> NewsSummary:
        """Obtiene la última noticia y la resume con el modelo local.

        :param category: Categoría de NewsAPI.
        :type category: str
        :param country: Código de país de dos letras.
        :type country: str
        :returns: Titular, categoría y resumen.
        :rtype: NewsSummary
        :raises NewsConfigError: Si falta ``NEWS_API_KEY``.
        :raises NewsServiceError: Si falla NewsAPI.
        """
        title, content = self.fetch_latest_news(category, country)
        full_prompt = (
            "Summarize the following news article:\n\n"
            f"Title: {title}\n\nContent: {content}\n\n"
            "Provide a short and informative summary."
        )
        summary = self._client.generate(full_prompt, self.FALLBACK)
        return NewsSummary(
            title=title,
            category=category.capitalize(),
            summary=summary,
        )
