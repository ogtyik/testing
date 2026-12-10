# -*- coding: utf-8 -*-
"""LLM 客戶端：雙通道 OpenAI 兼容串流（v5.3，2026-12-09）。

通道順序（用戶指定）：**Groq 主**（qwen/qwen3.8-27b @ api.groq.com）→ **NVIDIA NIM 備**
（nemotron-3-ultra-550b-a55b）；冇 key 嘅通道跳過。每通道內部仍有 3 次指數退避重试
（網絡抖動/429）；通道死透先換下一通道。

全部通道失敗 → 抛 `LLMUnavailableError`；main.py 接住佢改行「AI 罷工」placeholder 正文
（`strike_content`）——**簡報照出**：圖表/數據表/數字全部程式生成，唔受模型影響，
只有文字解讀嗰節顯示罷工提示。run 仍然 exit 0、Discord 照推。
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field

from . import config

log = logging.getLogger("briefing.llm")


class LLMConfigError(RuntimeError):
    """API Key 未配置等致命错误。"""


class LLMUnavailableError(RuntimeError):
    """所有 LLM 通道都失敗（v5.3）。

    调用方应降级为 AI 罢工 placeholder 正文继续发稿，唔准中断——图表/表/数字唔靠模型。
    """


# 网络类异常可重试；其余（参数/鉴权等）直接失败。
# 注意：isinstance 元组里只能放 type，关键词必须单独拆开判断。
_RETRYABLE_TYPES = (ConnectionError, TimeoutError, OSError)
_RETRYABLE_KEYWORDS = (
    "rate_limit_exceeded", "rate_limit", "insufficient_quota",
    "server_error", "internal_error", "timeout", "overloaded", "try_again",
    "429", "500", "502", "503", "504", "connection", "timed out",
    "unavailable", "too many",
)


def _is_retryable(e: Exception) -> bool:
    if isinstance(e, _RETRYABLE_TYPES):
        return True
    low = f"{type(e).__name__} {e}".lower()
    return any(k in low for k in _RETRYABLE_KEYWORDS)


@dataclass
class LLMResult:
    content: str = ""
    reasoning: str = ""
    finish_reason: str = ""
    messages: list = field(default_factory=list)
    provider: str = ""  # groq / nvidia / ""（placeholder 正文冇 provider）
    model: str = ""


def _providers() -> list[dict]:
    """(通道名, base_url, model, key, 采样参数) 列表；冇 key 嘅通道跳过。

    v5.7（用戶指定）：**NVIDIA 主、Groq 備**。Groq 免費層 ITPM=7000 食唔落全量 prompt
    （~200k chars），所以 groq 通道帶 `max_chars` 上限——超限時 generate_briefing 會改用
    `slim_user_prompt`（prompt.build_slim_user_prompt）；連 slim 都超限就跳過呢個通道。
    """
    out = []
    if config.NVIDIA_API_KEY:
        out.append({"name": "nvidia", "base_url": config.NVIDIA_BASE_URL,
                    "model": config.NVIDIA_MODEL, "key": config.NVIDIA_API_KEY,
                    "temp": config.NVIDIA_TEMPERATURE, "top_p": config.NVIDIA_TOP_P,
                    "max_tokens": config.NVIDIA_MAX_TOKENS,
                    "thinking": config.NVIDIA_ENABLE_THINKING,
                    "max_chars": None})  # 主通道：唔設上限（實測食到 127k tokens）
    if config.GROQ_API_KEY:
        out.append({"name": "groq", "base_url": config.GROQ_BASE_URL,
                    "model": config.GROQ_MODEL, "key": config.GROQ_API_KEY,
                    "temp": config.GROQ_TEMPERATURE, "top_p": config.GROQ_TOP_P,
                    "max_tokens": config.GROQ_MAX_TOKENS,
                    "thinking": config.GROQ_ENABLE_THINKING,
                    "max_chars": config.GROQ_MAX_PROMPT_CHARS})  # 備通道：.free 層 ITPM 上限
    return out


def _call_provider(p: dict, system_prompt: str, user_prompt: str,
                   model: str | None = None) -> LLMResult:
    """单通道串流调用：3 次尝试、指数退避重试（wait 2s、4s）；空白正文视为可重试。"""
    from openai import OpenAI

    client = OpenAI(base_url=p["base_url"], api_key=p["key"],
                    timeout=300)  # 思考链可能较长
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    use_model = model or p["model"]
    extra = ({"chat_template_kwargs": {"enable_thinking": p["thinking"]}}
             if p["thinking"] else None)
    result = LLMResult(messages=messages, provider=p["name"], model=use_model)
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            stream = client.chat.completions.create(
                model=use_model,
                messages=messages,
                temperature=p["temp"],
                top_p=p["top_p"],
                max_tokens=p["max_tokens"],
                **({"extra_body": extra} if extra else {}),
                stream=True,
            )
            result = LLMResult(messages=messages, provider=p["name"], model=use_model)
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
                # 空白正文是 API 抖动最常见表现 → 视为可重试
                raise ConnectionError("模型返回空白正文（finish_reason=%s），视为可重试"
                                      % result.finish_reason)
            log.info("LLM OK [%s/%s]: content=%d chars, reasoning=%d chars",
                     p["name"], use_model, len(result.content), len(result.reasoning))
            return result
        except Exception as e:  # noqa: BLE001
            last_err = e
            if not _is_retryable(e) or attempt >= 2:
                break
            wait = 2 * (2 ** attempt)
            log.warning("LLM call failed [%s] (attempt %d), retry in %ds: %s",
                        p["name"], attempt + 1, wait, e)
            time.sleep(wait)
    log.error("LLM provider %s failed after retries: %s", p["name"], last_err)
    raise last_err


def generate_briefing(system_prompt: str, user_prompt: str,
                      model: str | None = None,
                      slim_user_prompt: str | None = None) -> LLMResult:
    """按通道順序生成简报：**NVIDIA 主 → Groq 備**；全死抛 LLMUnavailableError。

    v5.7：通道帶 `max_chars` 上限時（groq 免費層 ITPM=7000），prompt 超限就改用
    `slim_user_prompt`（精簡 digest）；連 slim 都超限或冇 slim 就跳過呢個通道。
    """
    providers = _providers()
    if not providers:
        raise LLMConfigError(
            "未配置任何 LLM key：請在 GitHub Secrets / .env 設定 NVIDIA_API_KEY（主通道）"
            "或 GROQ_API_KEY（備通道）。"
        )
    last_err: Exception | None = None
    failed: list[str] = []  # v5.8：成功前失敗嘅通道（info 分層用）
    for p in providers:
        up = user_prompt
        lim = p.get("max_chars")
        if lim and len(up) > lim:
            up = slim_user_prompt or ""
            if not up or len(up) > lim:
                log.warning("provider %s：prompt %d chars 超上限 %d 且冇可用 slim 版 → 跳過呢個通道",
                            p["name"], len(user_prompt), lim)
                continue
            log.info("provider %s：改用 slim prompt（%d chars）", p["name"], len(up))
        try:
            res = _call_provider(p, system_prompt, up, model)
            res.failover = failed
            return res
        except Exception as e:  # noqa: BLE001
            last_err = e
            failed.append(p["name"])
            log.warning("LLM provider %s 整通道失敗：%s: %s", p["name"],
                        type(e).__name__, e)
    raise LLMUnavailableError(
        "所有 LLM 通道都失敗（試過：%s）：%s: %s"
        % ("、".join(p["name"] for p in providers), type(last_err).__name__, last_err))


def strike_content(note: str) -> str:
    """AI 罷工 placeholder 正文（v5.3，用戶指定「模型死掉照出報告」）。

    全部模組標題齊（`render.inject_tables` 照樣把程式表注入落去）、每模組一行罷工提示；
    圖表/數字唔受影響。note＝失敗原因摘要（写进 headline 俾读者知点解冇解讀）。
    """
    from . import prompt as _prompt
    mods = re.findall(r"^##\s*(.+?)\s*$", _prompt.MODULES_GUIDE, re.M)
    if not mods:  # prompt 结构改了都唔准静默出空正文
        mods = [f"模組 {i + 1}" for i in range(9)]
    head = ("> ⚠️ **AI 罷工**：" + (note or "模型不可用")
            + "。本期文字解讀缺失，但**數據表與圖表不受影響**"
            "（數字一律程式生成）；各模組見下方程式表與圖表區。\n")
    body = "\n\n".join(
        f"## {m}\n\n（AI 罷工：模型不可用，本模組無文字解讀；數據見下方程式表與圖表區。）"
        for m in mods)
    return head + "\n" + body + "\n"