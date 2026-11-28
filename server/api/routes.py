"""Rutas HTTP del resumidor de noticias.

Expone la página de inicio y el endpoint ``/summarize_news/``. La lógica se
delega en :class:`server.services.news.NewsService`.
"""
import logging
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import FileResponse

from server.config import get_settings
from server.dependencies import NewsServiceDep
from server.schemas.responses import NewsSummaryResponse
from server.services.news import NewsConfigError, NewsServiceError
from server.services.ollama import OllamaRequestError, OllamaResponseError

logger = logging.getLogger(__name__)

router = APIRouter()
"""Enrutador con los endpoints públicos del servicio."""


@router.get("/", response_class=FileResponse, summary="Sirve la interfaz web")
def serve_homepage() -> FileResponse:
    """Devuelve el archivo ``static/index.html``."""
    settings = get_settings()
    return FileResponse(settings.static_dir / "index.html")


@router.post(
    "/summarize_news/",
    response_model=NewsSummaryResponse,
    summary="Resume la última noticia de una categoría",
)
def summarize_news(
    service: NewsServiceDep,
    category: Annotated[str, Form(description="Categoría de la noticia.")] = "technology",
    country: Annotated[str, Form(description="Código de país de dos letras.")] = "us",
) -> NewsSummaryResponse:
    """Obtiene la última noticia y la resume con el modelo local.

    :raises fastapi.HTTPException: ``503`` si falta la clave de NewsAPI;
        ``502`` si NewsAPI falla; ``500`` si falla Ollama.
    """
    try:
        result = service.summarize(category, country)
    except NewsConfigError as exc:
        logger.error("Configuración de noticias incompleta: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except NewsServiceError as exc:
        logger.error("Fallo al obtener la noticia: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except OllamaRequestError as exc:
        logger.error("Fallo al contactar con Ollama: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Request to Ollama failed: {exc}",
        ) from exc
    except OllamaResponseError as exc:
        logger.error("Respuesta inválida de Ollama: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return NewsSummaryResponse(
        title=result.title,
        category=result.category,
        summary=result.summary,
    )
