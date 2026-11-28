"""Dependencias reutilizables para inyección en las rutas HTTP."""
from typing import Annotated

from fastapi import Depends

from server.config import Settings, get_settings
from server.services.news import NewsService
from server.services.ollama import OllamaClient

SettingsDep = Annotated[Settings, Depends(get_settings)]
"""Alias de tipo para inyectar la configuración del servicio."""


def get_ollama_client(settings: SettingsDep) -> OllamaClient:
    """Construye un cliente de Ollama con la configuración actual."""
    return OllamaClient(settings)


OllamaClientDep = Annotated[OllamaClient, Depends(get_ollama_client)]
"""Alias de tipo para inyectar el cliente de Ollama en una ruta."""


def get_news_service(settings: SettingsDep, client: OllamaClientDep) -> NewsService:
    """Construye el servicio de noticias con la configuración y el cliente."""
    return NewsService(client, settings)


NewsServiceDep = Annotated[NewsService, Depends(get_news_service)]
"""Alias de tipo para inyectar el servicio de noticias en una ruta."""
