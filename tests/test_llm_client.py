from __future__ import annotations

import unittest
from unittest.mock import patch

from llm.llm_client import LLMClient


class LLMClientTest(unittest.TestCase):
    def test_disabled_client_does_not_call_network(self) -> None:
        client = LLMClient(
            enabled=False,
            provider="custom",
            model="demo-model",
            api_key="test-key",
            base_url="https://example.test/v1",
        )
        with patch("llm.llm_client.urlopen") as mocked_urlopen:
            self.assertIsNone(client.generate("请生成一段中文求职材料。"))
            mocked_urlopen.assert_not_called()

    def test_missing_api_key_returns_none_with_error(self) -> None:
        client = LLMClient(
            enabled=True,
            provider="custom",
            model="demo-model",
            api_key=None,
            base_url="https://example.test/v1",
        )

        self.assertIsNone(client.generate("请生成一段中文求职材料。"))
        self.assertIsNotNone(client.last_error)
        self.assertIn("LLM_API_KEY", str(client.last_error))


if __name__ == "__main__":
    unittest.main()

