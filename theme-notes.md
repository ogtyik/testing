# 主題系統（四檔）接入說明

本次只改一個檔案，其餘不動：

- 掃描站（美股／港股）：`web/index.html`（`combine.py` 會把 web 複製進 site/，部署照舊）
- 輪動站（港股／A股）：`rotation-html/template.html`（`build_report.py` 讀模板，部署照舊）
- 港股盤前簡報：`briefing/render.py`（新增 `THEME_JS` 常數，並在 `</style>` 之後輸出）

## 四檔主題

`dark`（原樣，預設）｜`gold` 暗金｜`neon` 霓虹｜`light` 白日，色票與「美股板塊輪動」報告同源。

## 主題怎麼進來

1. 網址參數：`?theme=neon`（入口主頁開 iframe 時自動帶）
2. `postMessage`：`{type:'sr-theme', theme:'neon'}`，只放行 `https://hub.geminix.ccwu.cc`、`https://ogtyik.github.io` 與同源
3. `localStorage['sr-theme']`：同源分頁之間靠 `storage` 事件即時同步
4. 頁面右上角下拉選單（`#theme-sel`）

## 圖表

ECharts 走一層 `init/setOption` 攔截：把深色字面值（`#101418`、`#8b98a5`、`#2a333d`…）按當前主題換成對應色，
切主題時用 `setOption(opt,{notMerge:true})` 重繪，所以 K 線、柱狀、散點的底色／格線／文字都會跟著換。

## 回滾

每個站目錄下有 `_srtheme_backup/<檔名>.orig`，覆蓋回去即恢復原狀。
