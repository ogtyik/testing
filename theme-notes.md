# 主題系統（四檔 v5.9）

四檔：`dark`（原樣）｜`gold` 暗金｜`neon` 霓虹｜`light` 白日。
全部落在 `briefing/render.py`，內容鏈路（採集／LLM／表格注入／Discord PNG）零改動。

## 改動位置

| 位置 | 內容 |
| --- | --- |
| `DARK_CSS` 尾部（約 L153） | `html[data-theme="gold|neon|light"]` 變數覆寫；`dark` 只補缺失語義變數 |
| 常數 `THEME_JS`（約 L231） | 主題橋：解析次序、ECharts 換色、下拉、postMessage |
| 模板 `</style>` 之後（約 L1312） | `{THEME_JS}` 佔位。**必須在 `</style>` 之外**，否則 script 被當 CSS 吃掉 |

## 換色機制

- `PAL[theme]`：hex 字面值 → 主題色（底、卡、線、字、accent、漲跌、牛熊、南向綠等）。
- `RGBA[theme]`：`rgba()` 字面值 → 主題色。覆蓋四種：
  - 未補裂口帶 `rgba(255,255,255,0.22)`
  - dataZoom 滑條底 `rgba(22,27,34,0.6)`
  - 區間陰影 `rgba(48,54,61,0.35)`
  - 滑條 filler `rgba(227,179,65,0.12)`
- `CAND[neon]`＋`fixC()`：霓虹下 `type==='candlestick'` 強制陽綠 `#0FA958`／陰紅 `#F0355A`；
  白日沿用陽燭橘黃 `#F2A93B`／陰燭黑 `#1C1C1A`；暗金琥珀／灰藍。
- 做法是攔 `echarts.init/setOption`（`patchEC`），所有圖表登記在 `window.__srCharts`，
  切主題時 `setOption(opt,{notMerge:true})` 重繪，所以 SVG/Canvas 圖表一齊轉色。

## 入口

`?theme=neon`（hub 開 iframe 時自動帶）→ `localStorage['sr-theme']` → `dark`。
右上角下拉 `#theme-sel`（`.sr-theme-pick`，箭頭用 CSS 三角形）。
`postMessage({type:'sr-theme',theme})` 只放行 hub 白名單域／同源／`file:`；同域另有 `storage` 同步。

## 回滾與重出

- 原檔備份：`_srtheme_backup/render.py.orig`
- 重出某一期：`python scripts/rerender_html.py --date 2026-12-14 --out <dir>`
  （讀 `output/<date>/data_full.json.gz` ＋ `briefing.md`，不重採集、不燒 LLM）
