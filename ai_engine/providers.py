"""AI Engine - Provider-independent AI/LLM architecture"""

import os
import time
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ProviderType(str, Enum):
    OLLAMA = "ollama"
    SENTENCE_TRANSFORMERS = "sentence_transformers"


class AIStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class ProviderCapabilities(BaseModel):
    """Capabilities of an AI provider"""
    supports_chat: bool = False
    supports_completion: bool = False
    supports_embeddings: bool = False
    supports_image_generation: bool = False
    supports_function_calling: bool = False


class LLMResponse(BaseModel):
    """Standardized LLM response format"""
    content: str
    usage: Optional[Dict[str, Any]] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    finish_reason: Optional[str] = None


class EmbeddingResponse(BaseModel):
    """Standardized embedding response format"""
    embedding: List[float]
    dimensions: int
    model: Optional[str] = None


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = base_url
        self.api_key = api_key
        self._status = AIStatus.UNAVAILABLE

    @property
    def status(self) -> AIStatus:
        return self._status

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name"""
        pass

    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Return provider capabilities"""
        pass

    @abstractmethod
    async def check_availability(self) -> bool:
        """Check if the provider is available"""
        pass

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate text from the provider"""
        pass

    @abstractmethod
    async def generate_embeddings(self, texts: List[str]) -> EmbeddingResponse:
        """Generate embeddings for texts"""
        pass


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name
        self._status = AIStatus.UNAVAILABLE

    @property
    def status(self) -> AIStatus:
        return self._status

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name"""
        pass

    @abstractmethod
    async def check_availability(self) -> bool:
        """Check if the provider is available"""
        pass

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts"""
        pass


class OllamaProvider(BaseLLMProvider):
    """Ollama LLM provider implementation"""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_model: str = "llama3.2",
        api_key: Optional[str] = None
    ):
        super().__init__(base_url=base_url, api_key=api_key)
        self.default_model = default_model
        self._http_client = None

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_chat=True,
            supports_completion=True,
            supports_embeddings=True,
            supports_function_calling=True
        )

    async def check_availability(self) -> bool:
        """Check if Ollama server is running"""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    self._status = AIStatus.AVAILABLE
                    return True
        except Exception:
            pass
        self._status = AIStatus.UNAVAILABLE
        return False

    async def _ensure_available(self) -> None:
        """Ensure provider is available, raise if not"""
        if self._status != AIStatus.AVAILABLE:
            available = await self.check_availability()
            if not available:
                raise RuntimeError(
                    f"Ollama is not available at {self.base_url}. "
                    "Please start Ollama server or install it from https://ollama.com"
                )

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate text using Ollama"""
        await self._ensure_available()

        model = model or self.default_model

        import httpx

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        request_body = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "num_predict": max_tokens or 1024,
            "stream": False
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=request_body
                )
                response.raise_for_status()
                result = response.json()

                return LLMResponse(
                    content=result.get("message", {}).get("content", ""),
                    usage=result.get("eval_count"),
                    model=model,
                    provider="ollama",
                    finish_reason=result.get("done_reason")
                )
        except Exception as e:
            self._status = AIStatus.ERROR
            raise RuntimeError(f"Ollama request failed: {str(e)}") from e

    async def generate_embeddings(self, texts: List[str]) -> EmbeddingResponse:
        """Generate embeddings using Ollama's embedding API"""
        await self._ensure_available()

        import httpx

        embeddings = []
        for text in texts:
            try:
                response = await httpx.AsyncClient().post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.default_model, "prompt": text}
                )
                response.raise_for_status()
                result = response.json()
                embeddings.append(result.get("embedding", []))
            except Exception as e:
                raise RuntimeError(f"Ollama embedding failed: {str(e)}") from e

        if embeddings:
            return EmbeddingResponse(
                embedding=embeddings[0],
                dimensions=len(embeddings[0]),
                model=self.default_model
            )
        raise RuntimeError("No embeddings generated")


class SentenceTransformersEmbedding(EmbeddingProvider):
    """Sentence Transformers embedding provider"""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        super().__init__(model_name=model_name)
        self._model = None

    @property
    def provider_name(self) -> str:
        return "sentence_transformers"

    @property
    def dimensions(self) -> int:
        """Return embedding dimensions"""
        if self._model:
            return self._model.get_sentence_embedding_mode()
        return 384  # Default for all-MiniLM-L6-v2

    async def check_availability(self) -> bool:
        """Check if sentence-transformers is available"""
        try:
            if self._model is None:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name)
            self._status = AIStatus.AVAILABLE
            return True
        except Exception:
            self._status = AIStatus.ERROR
            return False

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Sentence Transformers"""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)

        embeddings = self._model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()


class LLMService:
    """Service for managing LLM providers"""

    def __init__(self):
        self._providers: Dict[str, BaseLLMProvider] = {}
        self._embedding_providers: Dict[str, EmbeddingProvider] = {}
        self._active_llm_provider: Optional[BaseLLMProvider] = None
        self._active_embedding_provider: Optional[EmbeddingProvider] = None

    def register_llm(self, name: str, provider: BaseLLMProvider) -> None:
        """Register an LLM provider"""
        self._providers[name] = provider

    def register_embedding(self, name: str, provider: EmbeddingProvider) -> None:
        """Register an embedding provider"""
        self._embedding_providers[name] = provider

    def set_active_llm(self, name: str) -> None:
        """Set the active LLM provider"""
        if name not in self._providers:
            raise ValueError(f"LLM provider '{name}' not registered")
        self._active_llm_provider = self._providers[name]

    def set_active_embedding(self, name: str) -> None:
        """Set the active embedding provider"""
        if name not in self._embedding_providers:
            raise ValueError(f"Embedding provider '{name}' not registered")
        self._active_embedding_provider = self._embedding_providers[name]

    @property
    def active_llm(self) -> Optional[BaseLLMProvider]:
        return self._active_llm_provider

    @property
    def active_embedding(self) -> Optional[EmbeddingProvider]:
        return self._active_embedding_provider

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate text using the active LLM provider"""
        if not self._active_llm_provider:
            raise RuntimeError("No active LLM provider set")

        available = await self._active_llm_provider.check_availability()
        if not available:
            raise RuntimeError(
                f"LLM provider {self._active_llm_provider.provider_name} is not available. "
                f"Status: {self._active_llm_provider.status}"
            )

        return await self._active_llm_provider.generate_text(
            prompt, system_prompt=system_prompt, **kwargs
        )

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using the active embedding provider"""
        if not self._active_embedding_provider:
            raise RuntimeError("No active embedding provider set")

        available = await self._active_embedding_provider.check_availability()
        if not available:
            raise RuntimeError(
                f"Embedding provider {self._active_embedding_provider.provider_name} is not available. "
                f"Status: {self._active_embedding_provider.status}"
            )

        return await self._active_embedding_provider.embed(texts)


class EmbeddingService:
    """Service for text embedding operations"""

    def __init__(self, provider: Optional[EmbeddingProvider] = None):
        self._provider = provider

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts"""
        if not self._provider:
            raise RuntimeError("No embedding provider configured")

        if await self._provider.check_availability():
            return await self._provider.embed(texts)
        raise RuntimeError(
            f"Embedding provider {self._provider.provider_name} is not available"
        )
