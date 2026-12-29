from abc import ABC, abstractmethod
import httpx
from .config import Settings


class LLMUnavailable(RuntimeError):
    pass


class LLMClient(ABC):
    provider: str
    model: str

    @abstractmethod
    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        raise NotImplementedError


class OllamaClient(LLMClient):
    def __init__(self, settings: Settings):
        self.provider = "ollama"
        self.model = settings.ollama_model
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.timeout = settings.request_timeout_seconds

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        payload = {"model": self.model, "stream": False, "messages": [{"role": "system", "content": system}, *messages]}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                return resp.json()["message"]["content"].strip()
        except Exception as exc:
            raise LLMUnavailable(f"Ollama is unavailable or model '{self.model}' is not pulled: {exc}") from exc


class OpenAIClient(LLMClient):
    def __init__(self, settings: Settings):
        self.provider = "openai"
        self.model = settings.openai_model
        self.api_key = settings.openai_api_key
        self.timeout = settings.request_timeout_seconds

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            raise LLMUnavailable("OPENAI_API_KEY is not configured.")
        payload = {"model": self.model, "messages": [{"role": "system", "content": system}, *messages]}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise LLMUnavailable(f"OpenAI request failed: {exc}") from exc


class AnthropicClient(LLMClient):
    def __init__(self, settings: Settings):
        self.provider = "anthropic"
        self.model = settings.anthropic_model
        self.api_key = settings.anthropic_api_key
        self.timeout = settings.request_timeout_seconds

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            raise LLMUnavailable("ANTHROPIC_API_KEY is not configured.")
        payload = {"model": self.model, "max_tokens": 1600, "system": system, "messages": messages}
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
                resp.raise_for_status()
                return "".join(block.get("text", "") for block in resp.json().get("content", [])).strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise LLMUnavailable(f"Provider request failed: {exc}") from exc


def make_llm(settings: Settings) -> LLMClient:
    provider = settings.llm_provider.lower()
    if provider == "openai":
        return OpenAIClient(settings)
    if provider == "anthropic":
        return AnthropicClient(settings)
    return OllamaClient(settings)
