#!/usr/bin/env python3
"""post_discord 的分段/渲染測試（不發網路請求）。"""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pd_", ROOT / "scripts" / "post_discord.py")
pd_ = importlib.util.module_from_spec(spec)
sys.modules["pd_"] = pd_
spec.loader.exec_module(pd_)

SAMPLE = """# 📊 全市場每周簡報
## 🎯 核心信號速覽
📅 **數據日期**：2026-11-27

## 🌍 大類資產概覽
```text
代碼      20日
SPY     -5.3%
XLV     +0.1%
```

## 🧱 市場結構分析
### ① 廣度
- 小盤跑贏

## 👀 下周優先順序
```text
優先留意：A、B、C
```

## 🔎 資料品質與口徑
- 共用日曆 264 個交易日
"""


class TestChunking(unittest.TestCase):
    def test_order_preserved(self):
        """舊版會把「優先段落」搬到前面，導致章節順序錯亂。"""
        parts = pd_.chunk_message(SAMPLE, limit=300, max_chunks=8)
        joined = "\n".join(parts)
        for title in ("核心信號速覽", "大類資產概覽", "市場結構分析", "下周優先順序", "資料品質與口徑"):
            self.assertIn(title, joined)
        idx = [joined.index(t) for t in ("核心信號速覽", "大類資產概覽", "下周優先順序")]
        self.assertEqual(idx, sorted(idx))

    def test_limits_respected(self):
        for p in pd_.chunk_message(SAMPLE, limit=300, max_chunks=8):
            self.assertLessEqual(len(p), 300 + 120)  # 允許補 fence 的餘量

    def test_code_fence_balanced(self):
        """切在 code block 中間會讓 Discord 破圖。"""
        big = "## 大表\n```text\n" + "\n".join(f"ROW {i}     +1.2%" for i in range(120)) + "\n```"
        parts = pd_.chunk_message(big, limit=300, max_chunks=20)
        for p in parts:
            self.assertEqual(p.count("```") % 2, 0, f"未閉合的 code fence:\n{p[:120]}")

    def test_headings_not_left_as_markdown(self):
        out = pd_.md_to_discord("## 標題\n文字\n```text\n# 這是不該被改的\n```")
        self.assertIn("**標題**", out)
        self.assertIn("# 這是不該被改的", out)

    def test_digest_keeps_key_sections(self):
        d = pd_.digest_of(SAMPLE)
        self.assertIn("核心信號速覽", d)
        self.assertIn("下周優先順序", d)
        self.assertIn("市場結構分析", d)
        # 輪動細節不在摘要清單裡（手機端先讀重點，細節看附件）
        d2 = pd_.digest_of(SAMPLE + "\n## 🔄 板塊輪動訊號\n### 🟡 滯漲\nUSO、WCLD\n")
        self.assertNotIn("USO、WCLD", d2)

    def test_retry_after_float(self):
        class R:
            headers = {"Retry-After": "0.5"}
        self.assertEqual(pd_._retry_after(R()), 0.5)

        class Bad:
            headers = {"Retry-After": "abc"}
        self.assertEqual(pd_._retry_after(Bad()), 1.0)


if __name__ == "__main__":
    unittest.main()
