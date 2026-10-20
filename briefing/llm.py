# -*- coding: utf-8 -*-
"""美股盤前簡報 — NVIDIA 模型調用（OpenAI 兼容、流式、思考鏈、退避重試）"""
import json
import time

from openai import OpenAI

from . import config

_MODEL_NAME = config.NVIDIA_MODEL


def _client():
    if not config.NVIDIA_API_KEY:
        raise RuntimeError("未設定 NVIDIA_API_KEY。請在 GitHub Secrets 中新增 NVIDIA_API_KEY（或本機 .env）。")
    return OpenAI(base_url=config.NVIDIA_BASE_URL, api_key=config.NVIDIA_API_KEY, timeout=config.LLM_TIMEOUT)


def generate_briefing(messages, mock=False):
    """調用 NVIDIA 模型生成簡報正文。
    返回 (content, reasoning)。流式收集 delta.content 與 delta.reasoning_content。
    mock=True 時返回固定文本（本地測試用）。
    """
    if mock:
        return (
            "【測試用固定正文】美股盤前：指數期貨小幅波動，重點股盤前報價整體平穩。"
            "VIX 處於中性區間，美債長端收益率上行，油金比維持近期水準。"
            "今日關注：宏觀數據發布與財報日曆。本簡報由測試模式生成，數據詳見上方表格。",
            "【測試推理鏈】此為 mock 模式輸出，用於驗證渲染流程。",
        )
    client = _client()
    body = dict(messages=messages,
                model=_MODEL_NAME,
                temperature=config.LLM_TEMPERATURE,
                top_p=config.LLM_TOP_P,
                max_tokens=config.LLM_MAX_TOKENS,
                stream=True)
    body["extra_body"] = {"chat_template_kwargs": {"enable_thinking": config.LLM_ENABLE_THINKING}}

    last_err = None
    for attempt in range(config.LLM_RETRIES):
        try:
            completion = client.chat.completions.create(**body)
            content, reasoning = [], []
            for chunk in completion:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                r = getattr(delta, "reasoning_content", None)
                if r:
                    reasoning.append(r)
                if delta.content is not None:
                    content.append(delta.content)
            c, r = "".join(content), "".join(reasoning)
            if not c:
                raise RuntimeError("模型返回空正文")
            return c, r
        except Exception as e:
            last_err = e
            wait = 10 * (2 ** attempt)
            print(f"LLM 調用第 {attempt + 1} 次失敗: {e}，{wait}s 後重試")
            time.sleep(wait)
    raise RuntimeError(f"LLM 重試 {config.LLM_RETRIES} 次仍失敗: {last_err}")
