from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _env_flag(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class LLMClient:
    """Small optional OpenAI-compatible chat client.

    The client deliberately returns ``None`` on disabled or failed calls so the
    rule-based generation path can remain the stable default.
    """

    enabled: bool = False
    provider: str = "custom"
    model: str = ""
    api_key: str | None = None
    base_url: str | None = None
    timeout: float = 20.0
    last_error: str | None = None

    @classmethod
    def from_env(cls, enabled_override: bool | None = None) -> "LLMClient":
        dotenv_values = _load_dotenv_values()
        enabled = _env_flag(_config_value("LLM_ENABLED", dotenv_values), default=False)
        if enabled_override is not None:
            enabled = enabled_override

        return cls(
            enabled=enabled,
            provider=_config_value("LLM_PROVIDER", dotenv_values, "custom").strip() or "custom",
            model=_config_value("LLM_MODEL", dotenv_values).strip(),
            api_key=_config_value("LLM_API_KEY", dotenv_values).strip() or None,
            base_url=_config_value("LLM_BASE_URL", dotenv_values).strip() or None,
        )

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 900,
    ) -> str | None:
        """Generate text or return ``None`` when LLM enhancement is unavailable."""
        self.last_error = None
        if not self.enabled:
            return None
        if not self.api_key:
            self.last_error = "LLM 已启用，但未配置 LLM_API_KEY，已回退到规则版内容。"
            return None
        if not self.model:
            self.last_error = "LLM 已启用，但未配置 LLM_MODEL，已回退到规则版内容。"
            return None

        url = self._chat_completions_url()
        if not url:
            self.last_error = "LLM 已启用，但未配置可用的 LLM_BASE_URL，已回退到规则版内容。"
            return None

        payload = {
            "model": self.model,
            "messages": self._messages(prompt, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        request = Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except HTTPError as exc:
            self.last_error = f"LLM HTTP 调用失败（{exc.code}）：{self._safe_error_body(exc)}"
            return None
        except URLError as exc:
            self.last_error = f"LLM 网络调用失败：{exc.reason}"
            return None
        except TimeoutError:
            self.last_error = "LLM 调用超时，已回退到规则版内容。"
            return None
        except Exception as exc:  # pragma: no cover - defensive fallback.
            self.last_error = f"LLM 调用异常：{exc}"
            return None

        try:
            data = json.loads(body)
            content = self._extract_content(data)
        except Exception as exc:
            self.last_error = f"LLM 响应解析失败：{exc}"
            return None

        if not content:
            self.last_error = "LLM 返回内容为空，已回退到规则版内容。"
            return None
        return content.strip()

    def _chat_completions_url(self) -> str | None:
        base_url = self.base_url
        if not base_url and self.provider.lower() == "openai":
            base_url = "https://api.openai.com/v1"
        if not base_url:
            return None

        normalized = base_url.rstrip("/")
        if normalized.endswith("/chat/completions"):
            return normalized
        return f"{normalized}/chat/completions"

    @staticmethod
    def _messages(prompt: str, system_prompt: str | None) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    @staticmethod
    def _extract_content(data: dict[str, Any]) -> str | None:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return None
        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            return None
        message = first_choice.get("message", {})
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str):
                return content
        text = first_choice.get("text")
        if isinstance(text, str):
            return text
        return None

    @staticmethod
    def _safe_error_body(exc: HTTPError) -> str:
        try:
            body = exc.read().decode("utf-8", errors="replace").strip()
        except Exception:
            body = ""
        return body[:300] if body else "无响应正文"


def _config_value(name: str, dotenv_values: dict[str, str], default: str = "") -> str:
    env_value = os.getenv(name)
    if env_value is not None:
        return env_value
    return dotenv_values.get(name, default)


def _load_dotenv_values() -> dict[str, str]:
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[1] / ".env",
    ]
    values: dict[str, str] = {}
    for path in candidates:
        if not path.exists() or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            parsed = _parse_env_line(line)
            if parsed:
                key, value = parsed
                values.setdefault(key, value)
    return values


def _parse_env_line(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    key = key.strip()
    value = value.strip().strip('"').strip("'")
    if not key:
        return None
    return key, value
