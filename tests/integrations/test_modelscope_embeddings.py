import unittest

from backend.integrations.embeddings import (
    ModelScopeEmbeddingError,
    ModelScopeEmbeddingClient,
    ModelScopeRateLimitError,
)


class ModelScopeEmbeddingClientTests(unittest.TestCase):
    def test_embeds_documents_with_the_openai_compatible_endpoint(self) -> None:
        captured: dict[str, object] = {}

        def fake_post(url, headers, payload):
            captured.update(url=url, headers=headers, payload=payload)
            return {
                "data": [
                    {"index": 1, "embedding": [0.0, 1.0, 0.0]},
                    {"index": 0, "embedding": [1.0, 0.0, 0.0]},
                ]
            }

        client = ModelScopeEmbeddingClient(
            api_token="secret-token",
            expected_dimension=3,
            http_post=fake_post,
        )

        embeddings = client.embed_documents(("第一块", "第二块"))

        self.assertEqual(embeddings, ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
        self.assertEqual(
            captured["url"],
            "https://api-inference.modelscope.cn/v1/embeddings",
        )
        self.assertEqual(captured["headers"]["Authorization"], "Bearer secret-token")
        self.assertEqual(
            captured["payload"],
            {
                "model": "Qwen/Qwen3-Embedding-0.6B",
                "input": ["第一块", "第二块"],
                "encoding_format": "float",
            },
        )

    def test_splits_document_requests_into_provider_safe_batches(self) -> None:
        batch_sizes: list[int] = []

        def fake_post(_url, _headers, payload):
            inputs = payload["input"]
            batch_sizes.append(len(inputs))
            return {
                "data": [
                    {"index": index, "embedding": [float(index), 0.0, 0.0]}
                    for index, _text in enumerate(inputs)
                ]
            }

        client = ModelScopeEmbeddingClient(
            api_token="secret-token",
            expected_dimension=3,
            http_post=fake_post,
        )

        embeddings = client.embed_documents(tuple(f"知识块 {index}" for index in range(9)))

        self.assertEqual(batch_sizes, [4, 4, 1])
        self.assertEqual(len(embeddings), 9)

    def test_retries_rate_limits_with_bounded_backoff(self) -> None:
        calls = 0
        delays: list[float] = []

        def fake_post(_url, _headers, _payload):
            nonlocal calls
            calls += 1
            if calls < 3:
                raise ModelScopeRateLimitError("rate limited")
            return {"data": [{"index": 0, "embedding": [1.0, 0.0, 0.0]}]}

        client = ModelScopeEmbeddingClient(
            api_token="secret-token",
            expected_dimension=3,
            http_post=fake_post,
            sleep=delays.append,
        )

        embeddings = client.embed_documents(("知识块",))

        self.assertEqual(embeddings, ((1.0, 0.0, 0.0),))
        self.assertEqual(calls, 3)
        self.assertEqual(delays, [5.0, 10.0])

    def test_rejects_duplicate_or_out_of_range_response_indices(self) -> None:
        def fake_post(_url, _headers, _payload):
            return {
                "data": [
                    {"index": 0, "embedding": [1.0, 0.0, 0.0]},
                    {"index": 0, "embedding": [0.0, 1.0, 0.0]},
                ]
            }

        client = ModelScopeEmbeddingClient(
            api_token="secret-token",
            expected_dimension=3,
            http_post=fake_post,
        )

        with self.assertRaisesRegex(ModelScopeEmbeddingError, "indices"):
            client.embed_documents(("第一块", "第二块"))


if __name__ == "__main__":
    unittest.main()
