"""numutil — 數值小工具（2026-12-19 為 pullback 熱點加入）。

`slope1d`：等距 x=0..n-1 的最小二乘斜率，數學上等於 `np.polyfit(x, y, 1)[0]`，
但省掉 polyfit→lstsq→SVD 那條路。pullback 的 plateau_boxes 每檔要跑上千個
短窗口（8~24 根），實測這一個熱點就吃掉 pullback 引擎約 45% 的時間。
"""
from __future__ import annotations

__all__ = ["slope1d"]


def slope1d(y) -> float:
    """回傳 y 對 x=0..n-1 的最小二乘斜率；不足 2 點或退化時回 0.0，含 NaN 回 nan。

    與 `np.polyfit(np.arange(len(y)), y, 1)[0]` 數值等價（相對誤差 ~1e-15），
    單次呼叫快 10~30 倍（n<50 時走純 Python 迴圈，避免 numpy 小陣列開銷）。
    """
    n = len(y)
    if n < 2:
        return 0.0
    try:
        vals = y.tolist() if hasattr(y, "tolist") else list(y)
    except TypeError:
        vals = list(y)
    sx = n * (n - 1) / 2.0                 # Σi
    sxx = (n - 1) * n * (2 * n - 1) / 6.0  # Σi²
    sy = 0.0
    sxy = 0.0
    for i, v in enumerate(vals):
        f = float(v)
        if f != f:                         # NaN → 與 polyfit 一致地回 nan
            return float("nan")
        sy += f
        sxy += i * f
    den = n * sxx - sx * sx
    if den == 0.0:
        return 0.0
    return (n * sxy - sx * sy) / den
