import os, time, datetime, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

RAW = r"C:\Users\Administrator\AppData\Local\Temp\hsiopt\raw"
os.makedirs(RAW, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

START = datetime.date(2025, 9, 20)
END   = datetime.date(2026, 12, 9)

dates = []
cur = START
while cur <= END:
    if cur.weekday() < 5:
        dates.append(cur)
    cur += datetime.timedelta(days=1)

log = open(r"C:\Users\Administrator\AppData\Local\Temp\hsiopt\progress.log", "w", encoding="utf-8")

def download(d):
    path = os.path.join(RAW, d.isoformat() + ".htm")
    if os.path.exists(path) and os.path.getsize(path) > 100000:
        return d, "cached"
    url = f"https://www.hkex.com.hk/chi/stat/dmstat/dayrpt/hsioc{d.strftime('%y%m%d')}.htm"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HDR)
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read()
            if len(body) > 100000:
                with open(path, "wb") as f:
                    f.write(body)
                return d, "ok"
            return d, "small"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return d, "404"
            time.sleep(1 + attempt * 2)
        except Exception:
            time.sleep(1 + attempt * 2)
    return d, "fail"

t0 = time.time()
stats = {}
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(download, d): d for d in dates}
    n = 0
    for f in as_completed(futs):
        d, st = f.result()
        stats[st] = stats.get(st, 0) + 1
        n += 1
        if n % 30 == 0:
            log.write(f"{n}/{len(dates)} {st} {time.time()-t0:.0f}s {stats}\n"); log.flush()

log.write(f"DONE {len(dates)} {time.time()-t0:.0f}s {stats}\n"); log.flush()
print("DONE", stats, f"{time.time()-t0:.0f}s")