from __future__ import annotations

from collections.abc import Callable
import json
from time import sleep as default_sleep
import urllib.error
import urllib.request


class ModelScopeEmbeddingError(RuntimeError):
    pass


class ModelScopeRateLimitError(ModelScopeEmbeddingError):
    pass


HttpPost = Callable[[str, dict[str, str], dict[str, object]], dict[str, object]]
Sleep = Callable[[float], None]


class ModelScopeEmbeddingClient:
    _BATCH_SIZE = 4

    def __init__(
        self,
        api_token: str,
        base_url: str = "https://api-inference.modelscope.cn/v1",
        model: str = "Qwen/Qwen3-Embedding-0.6B",
        expected_dimension: int = 1024,
        http_post: HttpPost | None = None,
        sleep: Sleep = default_sleep,
    ) -> None:
        if not api_token:
            raise ModelScopeEmbeddingError("MODEL_SCOPE_API_KEY is required.")
        self._api_token = api_token
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._expected_dimension = expected_dimension
        self._http_post = http_post or _urllib_json_post
        self._sleep = sleep

    def embed_documents(self, texts: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
        return tuple(
            embedding
            for start in range(0, len(texts), self._BATCH_SIZE)
            for embedding in self._embed_batch(texts[start : start + self._BATCH_SIZE])
        )

    def _embed_batch(self, texts: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
        for retry_delay in (5.0, 10.0, 20.0, None):
            try:
                response = self._http_post(
                    f"{self._base_url}/embeddings",
                    {
                        "Authorization": f"Bearer {self._api_token}",
                        "Content-Type": "application/json",
                    },
                    {
                        "model": self._model,
                        "input": list(texts),
                        "encoding_format": "float",
                    },
                )
                break
            except ModelScopeRateLimitError:
                if retry_delay is None:
                    raise
                self._sleep(retry_delay)
        return self._parse_embeddings(response, len(texts))

    def _parse_embeddings(
        self,
        response: object,
        expected_count: int,
    ) -> tuple[tuple[float, ...], ...]:
        if not isinstance(response, dict) or not isinstance(response.get("data"), list):
            raise ModelScopeEmbeddingError("ModelScope response did not contain embedding data.")
        records = response["data"]
        try:
            indices = [record["index"] for record in records]
            if sorted(indices) != list(range(expected_count)):
                raise ModelScopeEmbeddingError(
                    "ModelScope embedding indices did not match the requested inputs."
                )
            ordered = sorted(records, key=lambda record: record["index"])
            embeddings = tuple(
                tuple(float(value) for value in record["embedding"])
                for record in ordered
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ModelScopeEmbeddingError("ModelScope returned malformed embedding data.") from exc
        if len(embeddings) != expected_count:
            raise ModelScopeEmbeddingError("ModelScope returned an unexpected embedding count.")
        if any(len(embedding) != self._expected_dimension for embedding in embeddings):
            raise ModelScopeEmbeddingError(
                f"ModelScope embedding dimension must be {self._expected_dimension}."
            )
        return embeddings


def _urllib_json_post(
    url: str,
    headers: dict[str, str],
    payload: dict[str, object],
) -> dict[str, object]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            decoded = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise ModelScopeRateLimitError("ModelScope embedding rate limit exceeded.") from exc
        raise ModelScopeEmbeddingError(
            f"ModelScope embedding request failed with HTTP {exc.code}."
        ) from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ModelScopeEmbeddingError("ModelScope embedding request failed.") from exc
    if not isinstance(decoded, dict):
        raise ModelScopeEmbeddingError("ModelScope embedding response was not a JSON object.")
    return decoded
