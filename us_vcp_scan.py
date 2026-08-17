def detect_cup_handle(symbol: str, df: pd.DataFrame):
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 200:
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        return None

    def calculate_atr(df, period=14):
        high = df['High'].astype(float)
        low = df['Low'].astype(float)
        close = df['Close'].astype(float)
        prev_close = close.shift(1)

        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        return atr

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        return None

    min_price_to_year_high = MIN_PRICE_TO_YEAR_HIGH_PCT
    if DYNAMIC_ADJUSTMENT_ENABLED and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, MIN_PRICE_TO_YEAR_HIGH_PCT - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, MIN_PRICE_TO_YEAR_HIGH_PCT + 0.05)

    if not (latest_close > sma150 and sma150 > sma150_prev20):
        return None

    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    min_price_threshold = year_high * min_price_to_year_high
    if latest_close < min_price_threshold:
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        return None

    recent = df.tail(CUP_LOOKBACK).reset_index(drop=True)
    if len(recent) < CUP_MIN_BARS + HANDLE_MIN_BARS + 20:
        return None

    right_search_end = len(recent) - HANDLE_MIN_BARS
    if right_search_end <= 60:
        return None
    left_peak_idx = int(recent.iloc[: right_search_end - 20]['High'].astype(float).idxmax())
    left_peak = float(recent.iloc[left_peak_idx]['High'])
    right_search_start = max(left_peak_idx + 25, len(recent) // 2)
    if right_search_start >= right_search_end:
        return None
    right_peak_idx = int(recent.iloc[right_search_start:right_search_end]['High'].astype(float).idxmax())
    right_peak = float(recent.iloc[right_peak_idx]['High'])

    if right_peak < left_peak * RIM_ALIGNMENT_MIN or right_peak > left_peak * RIM_ALIGNMENT_MAX:
        return None
    if right_peak_idx - left_peak_idx < CUP_MIN_BARS:
        return None

    cup_low_idx = int(recent.iloc[left_peak_idx:right_peak_idx + 1]['Low'].astype(float).idxmin())
    cup_low = float(recent.iloc[cup_low_idx]['Low'])
    cup_peak = max(left_peak, right_peak)
    if cup_peak <= 0 or cup_low >= cup_peak:
        return None
    cup_depth = (cup_peak - cup_low) / cup_peak
    if not (CUP_DEPTH_MIN <= cup_depth <= CUP_DEPTH_MAX):
        return None
    if cup_low_idx - left_peak_idx < 12 or right_peak_idx - cup_low_idx < 12:
        return None

    bottom_left = max(left_peak_idx, cup_low_idx - 3)
    bottom_right = min(right_peak_idx, cup_low_idx + 3)
    bottom_zone = recent.iloc[bottom_left:bottom_right + 1]
    if len(bottom_zone) < 3 or int((bottom_zone['Low'].astype(float) <= cup_low * 1.05).sum()) < 3:
        return None

    handle = recent.iloc[right_peak_idx + 1:right_peak_idx + 1 + HANDLE_MAX_BARS].copy()
    if len(handle) < HANDLE_MIN_BARS:
        return None
    handle_low_idx = int(handle['Low'].astype(float).idxmin())
    handle_low = float(handle.loc[handle_low_idx, 'Low'])
    handle_depth = (right_peak - handle_low) / right_peak if right_peak > 0 else 0.0

    # ========== 新增嚴格柄檢查 ==========
    # 1. 柄深度範圍 (使用配置參數)
    if not (HANDLE_DEPTH_MIN <= handle_depth <= HANDLE_DEPTH_MAX):
        return None

    # 2. 柄必須在杯身上半部 (新增硬性約束)
    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_high = float(handle['High'].astype(float).max())
    if handle_high > cup_mid + (cup_peak - cup_low) * HANDLE_MAX_HEIGHT_PCT:
        return None

    # 3. 禁止柄跌破杯身中線 (硬性約束)
    if not HANDLE_ALLOW_BELOW_MIDLINE and handle_low < cup_mid:
        return None

    # 4. 柄區間震幅 ≤ 10% (收緊)
    handle_range_pct = (handle_high - handle_low) / handle_low * 100
    if handle_range_pct > TIGHT_RANGE_MAX_PCT:
        return None

    # 5. 柄成交量極度萎縮檢查
    handle_vol = float(handle['Volume'].mean())
    avg_vol_50 = float(vol.tail(50).mean())
    if handle_vol > avg_vol_50 * 0.75:
        return None

    # 6. 柄天數檢查
    handle_days = int(handle_low_idx - right_peak_idx)
    if not (HANDLE_MIN_BARS <= handle_days <= HANDLE_MAX_BARS):
        return None
    # ====================================

    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_below_mid = handle_low < cup_mid

    pivot = float(max(right_peak, handle['High'].astype(float).max()))
    if pivot <= 0:
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    if distance_to_pivot_pct < NEAR_PIVOT_MIN_PCT or distance_to_pivot_pct > NEAR_PIVOT_MAX_PCT:
        return None

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    volume_dry = avg_vol_10 < avg_vol_50 * VOLUME_DRY_THRESHOLD
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * BREAKOUT_VOL_MULTIPLIER if avg_vol_20 > 0 else False
    near_pivot = NEAR_PIVOT_MIN_PCT <= distance_to_pivot_pct <= NEAR_PIVOT_MAX_PCT
    if not (volume_dry or breakout_today or near_pivot):
        return None

    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        if vol_ratio < 1.5:
            return None

    breakout_date = None
    if breakout_today:
        breakout_date = pd.Timestamp(df.iloc[-1]['Date'])

    handle_days = int(handle_low_idx - right_peak_idx)
    last_pullback_date = pd.Timestamp(recent.loc[handle_low_idx, 'Date'])
    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            return None

    score = CUP_BASE_SCORE
    score += max(0.0, 12.0 - abs(distance_to_pivot_pct) * CUP_DISTANCE_WEIGHT)
    score += max(0.0, 12.0 - cup_depth * CUP_DEPTH_WEIGHT)
    score += max(0.0, 10.0 - handle_depth * CUP_HANDLE_DEPTH_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * CUP_TREND_STRENGTH_WEIGHT)
    if handle_below_mid:
        score += HANDLE_BELOW_MIDLINE_PENALTY
    if volume_dry:
        score += CUP_VOLUME_DRY_BONUS
    if breakout_today and breakout_vol:
        score += CUP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += CUP_BREAKOUT_TODAY_BONUS
    if handle_days >= 5:
        score += CUP_HANDLE_DAYS_BONUS

    return {
        'symbol': symbol,
        'stage': stage,
        'pattern': '杯柄',
        'feature_label': f'柄{handle_days}天',
        'cup_depth_pct': round(cup_depth * 100.0, 1),
        'handle_depth_pct': round(handle_depth * 100.0, 1),
        'handle_days': handle_days,
        'pivot': round(pivot, 2),
        'price': round(latest_close, 2),
        'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
        'volume_feature': '量縮乾淨' if volume_dry else ('突破放量' if breakout_today and breakout_vol else '一般'),
        'last_pullback_date': last_pullback_date.strftime('%Y-%m-%d'),
        'breakout_date': breakout_date.strftime('%Y-%m-%d') if breakout_date is not None else '',
        'avg_20d_dollar_volume_m': round(avg_dollar_vol_20 / 1_000_000, 1),
        'score': round(score, 1),
        '_sort_score': score,
        '_sort_breakout_date': breakout_date.isoformat() if breakout_date is not None else '',
        '_sort_pullback_date': pd.Timestamp(recent.loc[handle_low_idx, 'Date']).isoformat(),
    }