# 主題系統（四檔 v3）

四檔：`dark`（原樣）｜`gold` 暗金｜`neon` 霓虹｜`light` 白日。

v3 改動：霓虹版陰陽燭的陽燭統一改綠（#0FA958），陰燭紅（#F0355A）。
做法在 bridge 內：`setOption` 前對 `type==='candlestick'` 的 series 直接指定 `itemStyle.color/color0/borderColor/borderColor0`，
所以不論各站原本把燭色寫成什麼（琥珀、灰、藍），霓虹下一律綠／紅；其他主題不動。

v2 已含：表格選中列、警示徽章、數字欄、分數欄的深色修正。

入口：`?theme=neon`｜`postMessage({type:'sr-theme',theme})`｜`localStorage['sr-theme']`＋storage 同步｜右上角下拉 `#theme-sel`。
回滾：站目錄 `_srtheme_backup/<檔名>.orig`。
