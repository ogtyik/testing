The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided. I must not fabricate numbers, only interpret. I need to output in Traditional Chinese, Markdown format, with second-level headings for each module (## 1. ...). I must reference data fields in parentheses. I must handle missing data appropriately. I must follow the specific rules for each module, especially the complex ones like Module 10 and 11.

Let me parse the data and start writing.

First, note the timing: collected at 2026-11-20 11:05 UTC (19:05 HKT). HK phase is post_close. US phase is us_pre (pre-market). Target date is 2026-11-23 (next trading day). So this briefing is for the next trading day (Monday Nov 23) open prediction.

Module 1: Overnight US analysis. US indices closed on Nov 19 (regular close). US pre-market is ongoing (as of 06:05 ET). The after-hours data in us_afterhours is actually pre-market (window=pre_market). So I must describe as "pre-market" not "after-hours". The indices: DJI -2.19%, SPX -2.02%, IXIC -2.25%. Sectors: Tech -1.9%, Financial -1.49%, Energy -0.65%, Consumer Discretionary -2.79%, Industrial -2.0%, Consumer Staples -1.45%, Utilities -1.24%, Healthcare -2.05%, Materials -2.06%. Megacaps: NVDA -3.3%, AAPL -0.92%, MSFT -1.78%, GOOGL -3.46%, AMZN -3.87%, META -3.27%, TSLA -2.43%. Pre-market (after_hours) shows: NVDA -2.14%, AAPL +0.41%, MSFT -1.21%, GOOGL +0.72%, AMZN -1.47%, META -1.7%, TSLA -1.44%. Futures: ES -0.46%, NQ -1.29%, YM +0.18%, VIX futures -1.09%, A50 -0.03%. VIX spot is suspect (28.44, +15.8% flagged suspect). So use VIX futures.

Transmission to Asia: US equities sold off, tech heavy. Futures mixed (ES slightly down, NQ down more, YM up slightly). A50 flat. Pre-market shows some recovery in AAPL, GOOGL but NVDA, AMZN, META lower. Overall negative bias.

Module 2: Macro & Assets. Yields: 10Y 5.052%, 5Y 4.866%, 3M 4.147%. 10Y-3M spread +90.5bp (positive, not inverted). 2Y missing. DXY 103.90 (+0.04%). WTI 81.53 (-1.11%). Gold 3595.56 (-2.44%). VIX futures 24.27 (-1.09%). VIX spot suspect.

Module 3: ADR pre-market discount. ADR rows: Tencent (OTC, no AH), Alibaba (regular discount -2.06%, AH discount -1.11%), Meituan (OTC, no AH), JD (regular +2.6%, AH +0.43%), Baidu (regular +1.55%, AH -0.17%), NetEase (regular +6.83%, AH -0.26%), PDD (no HK ref). USD/HKD 7.8387. Need to compare regular vs AH discount. For those with AH: Alibaba discount narrowed from -2.06% to -1.11% (less discount), JD narrowed from +2.6% to +0.43% (less premium), Baidu flipped from +1.55% to -0.17% (premium to discount), NetEase flipped from +6.83% to -0.26% (big premium to slight discount). Overall ADR discount mean regular +1.815%, AH mean -0.278% (common 4 stocks delta -2.508pp). So AH shows significant narrowing of discount/premium.

Module 4: Night session & futures. HSI futures last 22378.32, cash 22410.80, basis -32.48 (futures discount). Futures down -0.15%. OI missing.

Module 5: Southbound. Latest (2026-11-20): total net inflow 118.11bn RMB (Shenzhen 52.49, Shanghai 65.62). History shows 4 consecutive days inflow (Nov 17-20). Trend: strong inflow.

Module 6: Sector outlook. Based on US sectors, ADR discounts, HK stock performance. Tech: US tech down, ADR mixed (BABA up in HK, Tencent down, Meituan down). Financial: US financials down slightly but pre-market up. Energy: US energy down slightly. Property: not directly covered. Consumption: US consumer discretionary down.

Module 7: HK today focus. Asia indices: Nikkei -5.06%, Kospi -5.21%, Taiwan -6.23% (all closed). A-shares: SH -1.22%, SZ -3.09%, ChiNext -3.54%. HK stocks: Tencent -1.26%, Alibaba +3.48%, Meituan -1.55%, JD -0.66%, Baidu -4.05%, Xiaomi -3.09%, HSBC -3.08%, banks mixed. HSI -1.89%, HSTECH -3.7% (approx). Focus: heavy selloff in Asia, HK tech weak, southbound inflow supporting.

Module 8: CCASS. Status missing. No diff. Write "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

Module 9: CBBC street. Data as of 2026-11-19. Bull heavy 22500-22599 (1134.9), bear heavy 23600-23699 (583.9). Ratio bull 52.8% vs bear 47.2%. 6-day trend: both decreasing (bull -18.2%, bear -16.3%). Attack bear target 23600-23699 (dist 1239 pts), attack bull target 22500-22599 (dist 139 pts). Since bull heavy closer, downside support at 22500. Bear heavy far above.

Module 10: Three systems technical. Need to interpret the injected tables (10A, 10B, 10C). The data includes systems.plans for each system and composite. Also intraday (10D) for today (2026-11-23? Actually today session_date_last_done 2026-11-20, as_of_daily_bar 2026-11-19). The intraday today systems: 量價系統: 觀望; 動量系統: 做空 (entry 22410.8, stop 22821.7, target 21588.9, half_at 22308.3); 纏論系統: 做空 (entry 22907.7, stop 25150.7, target 18421.7, half_at 22888.7). Also auxiliary: gap stats (last gap -359.2, side short, gap_atr 5.35, held true, follow_cum_points 71.6). CBBC bias: side short, band 22400, dist 82 pts.

Need to write for each system: side, entry, stop, target, RR, win rate, cum points, track win rate, track cum points, invalidation condition. Then composite: votes (量價觀望, 動量做空, 纏論做空) -> 2 short, 1 neutral -> threshold >=2 and more than opposite -> short. Median entry/stop/target. Two stats: 10A (落單式) and 10A-2 (逐日方向記帳). Need to reference systems.ledger for ≥2票 stats: n=30, hits=18, hit_rate=60%, cum_points=3944.2. And daily ledger: ≥1票 hit_rate 48.3%. Also note 30m stats: only 60 days sample. For each system with direction, include 30m execution plan from intraday.today.systems.

Module 11: Opening prediction for 2026-11-23. Use derived.open_bias, derived.box, derived.reversal_risk_score (1), derived.reversal_clues, derived.structure, derived.flow, derived.technicals, derived.ladder. Five paths: high-open-high, high-open-low, low-open-high, low-open-low, range-bound. Probabilities sum to 100%. Derived.box.oscillation_score=0, so range-bound low probability. Reversal_risk_score=1 (low). Open bias: implied_gap_pts null (not pre-open). Since is_pre_open=false, we are predicting next trading day open. The derived.open_bias shows US megacap close mean -2.719%, AH mean -0.954%, ES -0.46%, NQ -1.29%, A50 -0.03%, VIX futures -1.09%, ADR discount mean regular 1.815%, AH -0.278%, KWEB AH -1.12%, FXI AH -0.91%. Ext is pre-market. So external signals negative. Southbound inflow 4 days. Last day path: low-open-low (gap -359, close below open -72). Box: box_low 22281, box_high 22540. Ladder resistances: 22540 (box high), 22549.5 (bull heavy), 22550 (attack bull), 23161 (MA5). Supports: 22307 (5d low), 22281 (box low). Structure: bull heavy at 22500-22599 (139 pts above spot), bear heavy at 23600-23699 (1239 pts above). Attack bull at 22550 (139 pts), attack bear at 23650 (1239 pts). CBBC bias short (band 22400, 82 pts below spot? Actually spot 22410, band 22400 is 10 pts below? Wait derived.structure.attack_bull mid 22550, dist 139.2. intraday.today.cbbc_bias band 22400, dist_pts 82.0, side short. That means bearish bias from CBBC (nearby band 22400 is bear? Actually cbbc_bias.other shows 做空: [22400, 82.0] meaning the nearest band is 22400 with 82 pts distance, side short. So CBBC suggests downside.

Now compute probabilities. Let's think: External negative, southbound positive, technicals bearish (below MA5, MA10), last day low-open-low, gap down large (5.35 ATR), CBBC bias short, futures slightly down (ES -0.46%, NQ -1.29%, YM +0.18%, A50 flat). ADR AH discount narrowed (less discount) which is positive for HK open? Actually ADR discount narrowing means ADR outperforming HK, so HK may open higher relative to previous close? But HK closed at 22410, ADR AH implied discount -0.278% vs regular +1.815% -> ADR AH implies HK higher? Wait discount_pct = (implied_hkd - hk_ref_close)/hk_ref_close *100. Positive discount means ADR implied > HK (premium). Negative discount means ADR implied < HK (discount). Regular mean +1.815% (ADR premium). AH mean -0.278% (ADR slight discount). So AH shows ADR discount narrowed (from premium to slight discount) -> ADR weaker relative to HK -> HK may open stronger? Actually if ADR discount narrows (less premium), that means ADR price fell relative to HK, so HK may open lower? Let's think: ADR price drops more than HK, so ADR implied HK drops, discount narrows. That suggests HK may open lower? But the AH discount is -0.278% (ADR implied below HK), meaning ADR is pricing HK lower than current HK close. So HK may gap down. However, the derived.open_bias.adr_discount_ah_mean = -0.278% (discount). The regular was +1.815% (premium). So shift of -2.1pp. That's a significant negative shift for HK open.

But southbound inflow strong. Reversal clues: ADR common delta -2.508pp (AH more discount), last day low-open-low (trend continuation), southbound inflow (supports low-open-high), rates curve normal.

Given the large gap down yesterday (-359 pts), and futures slightly down, A50 flat, I'd lean towards low open. But southbound inflow may support. The box is 22281-22540. Spot 22410. So open likely within box.

Let's assign probabilities:
- Low open low walk (trend continuation): 35%
- Low open high walk (dip buy): 25%
- High open high walk: 10%
- High open low walk: 10%
- Range bound: 20%

But need to base on derived. Derived.reversal_risk_score=1 (low). Oscillation_score=0. So trend continuation more likely. Last day path low-open-low. Gap down large. Futures slightly down. So low open low walk highest. Southbound inflow adds chance of low open high walk. Range bound possible if open within box.

I'll write the five paths with conditions.

Now, I must write the briefing in the required format. Let's start.