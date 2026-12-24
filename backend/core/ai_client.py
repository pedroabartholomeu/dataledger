from urllib.parse import urlparse

import httpx

from backend.core.config import settings
from backend.core.logging_config import get_logger

logger = get_logger(__name__)

ALLOWED_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def validate_loopback_url(url: str) -> str:
    """Garantiza que el cliente IA solo se comunique con un host loopback local."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in ALLOWED_LOOPBACK_HOSTS:
        raise ValueError("Solo se permiten hosts loopback locales para Ollama")
    return cleaned.rstrip("/")


class LocalAIClient:
    """
    Cliente estrictamente local (Ollama) reservado para tareas de apoyo textual
    (borradores y resúmenes). Nunca toma decisiones de cumplimiento normativo.
    """

    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = validate_loopback_url(base_url or settings.ollama_base_url)
        self.model = model or settings.ollama_model

    async def is_available(self) -> bool:
        if not settings.ollama_enabled:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except (httpx.HTTPError, OSError):
            logger.info("Ollama local no disponible; operando en modo determinista puro.")
            return False

    async def generate_draft(self, system_prompt: str, user_prompt: str) -> str:
        if not settings.ollama_enabled:
            return "[IA local desactivada: borrador manual requerido]"
        payload = {
            "model": self.model,
            "prompt": f"{system_prompt}\n\n{user_prompt}",
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.base_url}/api/generate", json=payload)
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
