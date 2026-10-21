# -*- coding: utf-8 -*-
"""NVIDIA nemotron API 客户端（OpenAI 兼容、流式、捕获思考过程）。

配置参考（用户提供）：
    from openai import OpenAI
    client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key="$NVIDIA_API_KEY")
    completion = client.chat.completions.create(
        model="nvidia/nemotron-3-ultra-550b-a55b",
        temperature=1, top_p=0.95, max_tokens=16384,
        extra_body={"chat_template_kwargs": {"enable_thinking": True}},
        stream=True)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from . import config

log = logging.getLogger("briefing.llm")


class LLMConfigError(RuntimeError):
    """API Key 未配置等致命错误。"""


@dataclass
class LLMResult:
    content: str = ""
    reasoning: str = ""
    finish_reason: str = ""
    messages: list = field(default_factory=list)


def generate_briefing(system_prompt: str, user_prompt: str, model: str | None = None) -> LLMResult:
    """调用 NVIDIA nemotron 生成简报（流式），返回正文 + 思考过程。"""
    if not config.NVIDIA_API_KEY:
        raise LLMConfigError(
            "未配置 NVIDIA_API_KEY：請在 GitHub Secrets 中新增 NVIDIA_API_KEY，"
            "或於本地 .env 設定（參考 .env.example）。"
        )

    from openai import OpenAI

    client = OpenAI(
        base_url=config.NVIDIA_BASE_URL,
        api_key=config.NVIDIA_API_KEY,
        timeout=300,  # 思考链可能较长
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    result = LLMResult(messages=messages)
    try:
        stream = client.chat.completions.create(
            model=model or config.NVIDIA_MODEL,
            messages=messages,
            temperature=config.NVIDIA_TEMPERATURE,
            top_p=config.NVIDIA_TOP_P,
            max_tokens=config.NVIDIA_MAX_TOKENS,
            extra_body={"chat_template_kwargs": {"enable_thinking": config.NVIDIA_ENABLE_THINKING}},
            stream=True,
        )
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            reasoning = getattr(delta, "reasoning_content", None)
            if reasoning:
                result.reasoning += reasoning
            if delta.content is not None:
                result.content += delta.content
            if chunk.choices[0].finish_reason:
                result.finish_reason = chunk.choices[0].finish_reason
        if not result.content.strip():
            raise RuntimeError("模型返回空白正文（finish_reason=%s）" % result.finish_reason)
        log.info("LLM OK: content=%d chars, reasoning=%d chars", len(result.content), len(result.reasoning))
        return result
    except Exception as e:
        log.error("LLM call failed: %s", e)
        raise
