# scripts/deploy_pages.ps1 — 把 site/ 成品推到 public 倉庫（GitHub Pages）
#
# 對齊美股版 scripts/deploy_pages.sh 的語意：推的是 **orphan 提交**（只含成品），
# Pages 倉庫裡不會出現源碼、抓數腳本或 K 線快取。
#
# 用法（PowerShell）：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\deploy_pages.ps1 -DryRun
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\deploy_pages.ps1
#   （不想被互動提示就先 $env:DEPLOY_TOKEN="github_pat_..." 再跑）
#
# Token：fine-grained PAT，只授權 ogtyik/hk-all-scanner-site 這一個倉，
#        Permissions → Contents: Read and write，其它 Not permitted。
#
# Pages 前提：Settings → Pages → Source = Deploy from a branch、Branch = main /(root)。
# 本機已實測 https://hkscanner.geminix.ccwu.cc 就是這倉的 Pages（CNAME 生效，現在顯示的是 README 那頁），
# 所以推完 1–2 分鐘就進線。
#
# 重要：推的是 orphan 提交，`push -f` 會把 main 的內容整個換掉。
#   腳本因此會先從遠端把 CNAME／README.md 抓下來一起放進提交，
#   否則自訂網域會被這次推送拆掉。
[CmdletBinding()]
param(
    [string]$Repo = "ogtyik/hk-all-scanner-site",
    [string]$Branch = "main",
    [string]$SiteDir = "site",
    [string]$Token = $env:DEPLOY_TOKEN,
    [switch]$DryRun,
    [switch]$NoStandalone          # 不傳單檔版看板（省 2.3 MB；Pages 上用 index.html 就夠）
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSCommandPath | Split-Path -Parent)

if (-not (Test-Path (Join-Path $SiteDir "index.html"))) {
    throw "$SiteDir 不存在或缺 index.html（先跑 run_local.py 或 combine.py）"
}
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) {
    $sec = Read-Host "DEPLOY_TOKEN（fine-grained PAT，Contents: write）" -AsSecureString
    $Token = [Net.NetworkCredential]::new('', $sec).Password
    if ([string]::IsNullOrWhiteSpace($Token)) { throw "沒給 token，取消" }
}

$anon = "https://github.com/${Repo}.git"
$auth = if ($Token) { "https://x-access-token:${Token}@github.com/${Repo}.git" } else { $anon }
$stage = Join-Path $env:TEMP ("hkpages-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Path $stage -Force | Out-Null

try {
    # ---- 1) 先保留遠端已有的 CNAME／README（自訂網域靠 CNAME 檔）----
    git init -q $stage
    git -C $stage remote add origin $anon
    git -C $stage fetch -q --depth=1 origin $Branch 2>$null
    if ($LASTEXITCODE -eq 0) {
        foreach ($keep in @("CNAME", "README.md")) {
            $txt = (git -C $stage show "FETCH_HEAD:$keep" 2>$null)
            if ($LASTEXITCODE -eq 0 -and $txt) {
                Set-Content -Path (Join-Path $stage $keep) -Value ($txt -join "`r`n") -Encoding ascii
                Write-Host "[keep] 由遠端保留 $keep"
            }
        }
    } else {
        Write-Host "[warn] 讀不到遠端 ${Branch}（全新倉或網路問題）。若是既有倉且設了 CNAME，先人工確認再推"
    }

    # ---- 2) 拷成品（只拷成品）----
    Copy-Item -Recurse -Force (Join-Path $SiteDir "*") $stage
    Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $stage "start_board.bat")  # 本地 http 啟動器，Pages 用不到
    Get-ChildItem -Recurse -File $stage | Where-Object { $_.Name -like "_shot*" -or $_.Extension -eq ".log" } |
        Remove-Item -Force -ErrorAction SilentlyContinue                                   # 調試截圖／日誌不進站
    if ($NoStandalone) { Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $stage "board-standalone.html") }
    # .nojekyll：不關的話 Jekyll 會重建站台，data/ 底下上百個 .json 會被它處理、延遲也變長
    Set-Content -Path (Join-Path $stage ".nojekyll") -Value "" -NoNewline -Encoding ascii

    # ---- 3) commit 訊息用榜單自己的元資料（避免推了舊的一份還以為是新的）----
    $meta = Get-Content (Join-Path $SiteDir "data\results.json") -Raw -Encoding UTF8 | ConvertFrom-Json
    $ss = $meta.meta.short_sell
    $msg = "site {0}｜命中 {1}｜池 {2}｜做空 {3}（可賣空 {4}／不可 {5}｜名單 {6}）｜{7}" -f `
        $meta.meta.as_of_trade_date, $meta.hits.Count, $meta.meta.downloaded_symbols,
        $ss.short_hits, ($ss.short_hits - $ss.short_not_eligible - $ss.short_unknown),
        $ss.short_not_eligible, $ss.flags_as_of, [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")

    $files = Get-ChildItem -Recurse -File $stage | Where-Object { $_.FullName -notmatch '\\\.git\\' }
    $bytes = ($files | Measure-Object Length -Sum).Sum
    Write-Host "[stage] $($files.Count) 檔 / $([math]::Round($bytes/1MB,2)) MB → $Repo`:$Branch"
    Write-Host "[msg ] $msg"
    $big = $files | Sort-Object Length -Descending | Select-Object -First 3
    Write-Host ("[size] 最大檔：" + (($big | ForEach-Object { $_.Name + " " + [math]::Round($_.Length/1MB,2) + "MB" }) -join "、") + "（Pages 單檔上限約 10 MB）")

    if ($DryRun) {
        $k = @(Get-ChildItem (Join-Path $stage "data\klines") -File -ErrorAction SilentlyContinue)
        $cn = if (Test-Path (Join-Path $stage "CNAME")) { "、CNAME(保留)" } else { "" }
        Write-Host "[tree] index.html、board-standalone.html、assets/echarts.min.js、data/{results,ranks,summary}.json、data/klines/$($k.Count) 檔$cn"
        Write-Host "[dry-run] 未推送。去掉 -DryRun 就會 push -f 到 ${Branch}。"
        return
    }

    # ---- 4) orphan 提交並推送（token 只出現在這個階段的 remote URL，stage 目錄隨後刪除）----
    git -C $stage remote set-url origin $auth
    git -C $stage -c user.name="hk-all-scanner" -c user.email="github-actions@users.noreply.github.com" add -A
    git -C $stage -c user.name="hk-all-scanner" -c user.email="github-actions@users.noreply.github.com" `
        commit -q -m $msg
    git -C $stage push -f origin "HEAD:$Branch"

    Write-Host ""
    Write-Host "已推送 site/ → ${Repo}:${Branch}"
    Write-Host "看板：https://ogtyik.github.io/hk-all-scanner-site/ （會 301 到 CNAME https://hkscanner.geminix.ccwu.cc）"
    Write-Host "1–2 分鐘後還是舊內容：Settings → Pages 確認 Source = main /(root)；或看 Pages 的建置紀錄。"
}
finally {
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $stage
}
