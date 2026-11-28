"""Modelos de respuesta del resumidor de noticias."""
from pydantic import BaseModel, Field


class NewsSummaryResponse(BaseModel):
    """Resumen de la noticia más reciente de una categoría."""

    title: str = Field(..., description="Titular de la noticia.")
    category: str = Field(..., description="Categoría consultada.")
    summary: str = Field(..., description="Resumen generado por Ollama.")
