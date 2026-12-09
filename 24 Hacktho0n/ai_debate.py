import json
import os


E1_URL = "https://www.ril.com/sites/default/files/2025-07/SE_MR.pdf#page=2"
E2_URL = (
    "https://www.reuters.com/world/india/"
    "indias-reliance-quarterly-profit-surges-78-tops-view-2025-07-18/"
)
RELIANCE_HISTORY_URL = "https://finance.yahoo.com/quote/RELIANCE.NS/history/"
NIFTY_HISTORY_URL = "https://finance.yahoo.com/quote/%5ENSEI/history/"

E1_LINK = f"[E1: Reliance filing, 18 July 2025]({E1_URL})"
E2_LINK = f"[E2: Reuters report, 18 July 2025]({E2_URL})"
RELIANCE_LINK = f"[Reliance price history]({RELIANCE_HISTORY_URL})"
NIFTY_LINK = f"[Nifty 50 price history]({NIFTY_HISTORY_URL})"

ALLOWED_METRIC_KEYS = (
    "latest_close",
    "trading_date",
    "stock_return",
    "index_return",
    "difference",
    "wins",
    "total",
    "rate",
)


def _get_gemini_api_key():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        return api_key

    try:
        import streamlit as st

        secret_key = st.secrets.get("GEMINI_API_KEY", "")
        if isinstance(secret_key, str) and secret_key.strip():
            return secret_key.strip()
    except Exception:
        pass

    return None


def _sanitize_metrics(metrics):
    """Extract only approved market metrics; never accept unverified inputs."""
    source = metrics if isinstance(metrics, dict) else {}
    return {key: source.get(key) for key in ALLOWED_METRIC_KEYS}


def _format_metrics_summary(m):
    lines = []
    if m["latest_close"] is not None and m["trading_date"]:
        lines.append(
            f"- Latest Reliance daily close: ₹{m['latest_close']:,.2f} "
            f"(trading date: {m['trading_date']}) [{RELIANCE_HISTORY_URL}]"
        )
    if (
        m["stock_return"] is not None
        and m["index_return"] is not None
        and m["difference"] is not None
    ):
        lines.append(
            f"- 1-month Reliance return: {m['stock_return']:+.2f}% "
            f"[{RELIANCE_HISTORY_URL}]"
        )
        lines.append(
            f"- 1-month Nifty 50 return: {m['index_return']:+.2f}% "
            f"[{NIFTY_HISTORY_URL}]"
        )
        lines.append(
            f"- 1-month spread (Reliance minus Nifty 50): "
            f"{m['difference']:+.2f} percentage points"
        )
    else:
        lines.append("- 1-month Reliance vs Nifty 50 comparison: unavailable")

    if (
        m["wins"] is not None
        and m["total"] is not None
        and m["rate"] is not None
    ):
        lines.append(
            f"- 1-year 20-trading-day historical win rate: "
            f"{m['rate']:.0%} ({m['wins']} of {m['total']} periods where "
            f"Reliance beat Nifty 50) [{RELIANCE_HISTORY_URL}, {NIFTY_HISTORY_URL}]"
        )
    else:
        lines.append(
            "- 1-year 20-trading-day historical win rate: unavailable "
            "(too few complete periods)"
        )
    return "\n".join(lines)


def _build_prompt(m):
    metrics_block = _format_metrics_summary(m)
    return f"""You are running a 4-agent stock research debate for Reliance Industries (RELIANCE.NS) vs Nifty 50 (^NSEI) over the next 20 trading days.

Use ONLY the verified evidence and live market metrics below. Do NOT invent any other facts, news, numbers, targets, or URLs.

VERIFIED EVIDENCE:
- E1 (Reliance filing, 18 July 2025): "Highest-Ever Consolidated Quarterly EBITDA And Net Profit"
  URL: {E1_URL}
- E2 (Reuters report, 18 July 2025): "Consolidated profit soared 78.3% to 269.94 billion rupees"
  URL: {E2_URL}

LIVE MARKET DATA:
{metrics_block}

REQUIREMENTS FOR EACH JSON FIELD (return valid Markdown strings):
1. "bullish" (Bullish Analyst):
   - Explain what supports a positive outlook for Reliance.
   - Cite E1, E2, and any supportive live market metrics (be honest if recent market numbers are weak—do not misstate them).
   - Attach clickable Markdown links behind every factual claim using ONLY the URLs above.
2. "bearish" (Bearish Analyst):
   - Explain the key risks: short-term underperformance or negative return if present (or pullback risk), the small sample size in the 1-year 20-trading-day win rate, and single-stock concentration/downside risk vs Nifty 50.
   - Attach clickable Markdown links behind every factual claim using ONLY the URLs above.
3. "skeptical" (Skeptical Analyst):
   - Fact-check which claims from the Bullish and Bearish analysts are directly supported by E1, E2, and the Yahoo Finance price data.
   - Clearly flag limitations (E1 and E2 are historical Q1 results from 18 July 2025, not a guarantee of the next 20 trading days; 1-month moves are noisy; the 1-year 20-day sample is small).
   - Attach clickable Markdown links to every claim checked using ONLY the URLs above.
4. "judge" (Judge):
   - Weigh all three analysts' arguments and explain in simple, beginner-friendly words how likely Reliance is to beat Nifty 50 over the next 20 trading days and why.
   - MUST start explicitly from the historical 20-day win rate baseline (exact wins out of total periods and percentage, if available) and explain why the final outlook stays close to, slightly above, or slightly below that baseline.
   - Include clickable Markdown links to the verified sources.

Keep each response concise (3-5 bullet points or 1-2 short paragraphs), clear, and free of hype or financial advice."""


def _build_fallback_debate(m):
    close_val = m["latest_close"]
    trading_date = m["trading_date"]
    stock_ret = m["stock_return"]
    index_ret = m["index_return"]
    diff = m["difference"]
    wins = m["wins"]
    total = m["total"]
    rate = m["rate"]

    has_1m = (
        stock_ret is not None
        and index_ret is not None
        and diff is not None
    )
    has_win_rate = (
        wins is not None
        and total is not None
        and rate is not None
    )

    # --- 1. Bullish Analyst ---
    bullish_points = [
        (
            f"- **Record operating profitability:** Reliance reported its "
            f"\"Highest-Ever Consolidated Quarterly EBITDA And Net Profit\" "
            f"for the June 2025 quarter ({E1_LINK})."
        ),
        (
            f"- **Sharp earnings expansion:** Consolidated profit rose 78.3% "
            f"to ₹269.94 billion, showing strong earnings capacity across the "
            f"business ({E2_LINK})."
        ),
    ]
    if has_1m:
        if diff > 0:
            bullish_points.append(
                f"- **Recent relative strength:** Over the past month, "
                f"Reliance returned {stock_ret:+.2f}% ({RELIANCE_LINK}) versus "
                f"{index_ret:+.2f}% for Nifty 50 ({NIFTY_LINK}), leading the "
                f"benchmark by {diff:+.2f} percentage points."
            )
        elif stock_ret > 0:
            bullish_points.append(
                f"- **Positive 1-month price trend:** Reliance gained "
                f"{stock_ret:+.2f}% over the past month ({RELIANCE_LINK}), "
                f"even though Nifty 50 rose {index_ret:+.2f}% ({NIFTY_LINK})."
            )
        else:
            close_note = (
                f" at ₹{close_val:,.2f} as of {trading_date}"
                if close_val is not None and trading_date
                else ""
            )
            bullish_points.append(
                f"- **Potential rebound from weaker pricing:** With shares"
                f"{close_note} after a {stock_ret:+.2f}% monthly move "
                f"({RELIANCE_LINK}), strong reported earnings ({E1_LINK}, "
                f"{E2_LINK}) could help support sentiment if selling pressure "
                f"eases."
            )
    elif close_val is not None and trading_date:
        bullish_points.append(
            f"- **Latest market reference:** Reliance last closed at "
            f"₹{close_val:,.2f} on {trading_date} ({RELIANCE_LINK})."
        )

    if has_win_rate and rate >= 0.5:
        bullish_points.append(
            f"- **Constructive 1-year track record:** Reliance beat Nifty 50 "
            f"in {wins} of {total} past 20-trading-day periods ({rate:.0%}) "
            f"({RELIANCE_LINK}, {NIFTY_LINK})."
        )

    # --- 2. Bearish Analyst ---
    bearish_points = []
    if has_1m:
        if diff < 0:
            bearish_points.append(
                f"- **Short-term underperformance:** Over the last month, "
                f"Reliance moved {stock_ret:+.2f}% ({RELIANCE_LINK}), lagging "
                f"Nifty 50's {index_ret:+.2f}% ({NIFTY_LINK}) by "
                f"{abs(diff):.2f} percentage points."
            )
        elif stock_ret < 0:
            bearish_points.append(
                f"- **Negative recent price action:** Reliance declined "
                f"{stock_ret:+.2f}% over the past month ({RELIANCE_LINK}) "
                f"alongside a {index_ret:+.2f}% move in Nifty 50 "
                f"({NIFTY_LINK}), showing near-term downside pressure."
            )
        else:
            bearish_points.append(
                f"- **Risk of short-term pullback:** Reliance's {stock_ret:+.2f}% "
                f"1-month move ({RELIANCE_LINK}) vs Nifty 50's {index_ret:+.2f}% "
                f"({NIFTY_LINK}) reflects a brief window that can quickly "
                f"reverse over the next 20 trading days."
            )
    else:
        bearish_points.append(
            f"- **Incomplete short-term benchmark comparison:** Without a full "
            f"1-month comparison against Nifty 50 ({NIFTY_LINK}), short-term "
            f"relative momentum in Reliance ({RELIANCE_LINK}) is harder to confirm."
        )

    if has_win_rate:
        losses = total - wins
        bearish_points.append(
            f"- **Small sample & real miss rate:** Over the past year, "
            f"Reliance trailed Nifty 50 in {losses} of {total} 20-trading-day "
            f"periods (a {rate:.0%} win rate across only {total} periods) "
            f"({RELIANCE_LINK}, {NIFTY_LINK}), leaving wide uncertainty."
        )
    else:
        bearish_points.append(
            f"- **Insufficient 1-year baseline history:** Too few complete "
            f"20-trading-day periods were available to measure a reliable win "
            f"rate ({RELIANCE_LINK}, {NIFTY_LINK})."
        )

    bearish_points.append(
        f"- **Single-stock concentration and dated catalyst:** Relying on one "
        f"stock carries sharper drawdown risk than holding the diversified "
        f"Nifty 50 ({NIFTY_LINK}), and the highlighted profit jump comes from "
        f"July 2025 filings ({E1_LINK}, {E2_LINK}) rather than fresh guidance."
    )

    # --- 3. Skeptical Analyst ---
    skeptical_points = [
        (
            f"- **Verified earnings claims — but historical only:** Both the "
            f"record consolidated EBITDA/net profit ({E1_LINK}) and the 78.3% "
            f"profit surge to ₹269.94 billion ({E2_LINK}) are directly "
            f"supported, **but** they cover the quarter ended June 2025 "
            f"(published 18 July 2025) and do not guarantee outperformance in "
            f"the next 20 trading days."
        ),
    ]
    if has_1m:
        skeptical_points.append(
            f"- **Verified 1-month market data — noisy signal:** The 1-month "
            f"figures (Reliance {stock_ret:+.2f}% vs Nifty 50 {index_ret:+.2f}%, "
            f"spread {diff:+.2f} percentage points) are directly backed by "
            f"Yahoo Finance daily closes ({RELIANCE_LINK}, {NIFTY_LINK}), but "
            f"one month of price action is too short to predict the next four "
            f"weeks on its own."
        )
    elif close_val is not None and trading_date:
        skeptical_points.append(
            f"- **Partial price data verified:** Reliance's latest close "
            f"(₹{close_val:,.2f} on {trading_date}, {RELIANCE_LINK}) is "
            f"verified, while the 1-month benchmark spread against Nifty 50 "
            f"({NIFTY_LINK}) could not be verified."
        )
    else:
        skeptical_points.append(
            f"- **Market price comparison unavailable:** Live 1-month price "
            f"figures could not be verified from Yahoo Finance "
            f"({RELIANCE_LINK}, {NIFTY_LINK})."
        )

    if has_win_rate:
        skeptical_points.append(
            f"- **Small-sample caveat on the win rate:** The {wins}-of-{total} "
            f"({rate:.0%}) 20-trading-day win rate is accurately computed from "
            f"1-year Yahoo Finance data ({RELIANCE_LINK}, {NIFTY_LINK}), but "
            f"{total} observations is a small sample—neither the Bullish nor "
            f"Bearish view can treat it as a certainty."
        )
    else:
        skeptical_points.append(
            f"- **No verified 1-year win rate:** Because fewer than 6 complete "
            f"20-trading-day periods were available ({RELIANCE_LINK}, "
            f"{NIFTY_LINK}), any strong directional claim lacks a historical "
            f"base rate."
        )

    # --- 4. Judge ---
    if has_win_rate:
        base_sentence = (
            f"Starting from the app's historical baseline, Reliance beat "
            f"Nifty 50 in **{wins} out of {total} past 20-trading-day periods "
            f"({rate:.0%})** ({RELIANCE_LINK}, {NIFTY_LINK})."
        )
        if has_1m and diff >= 2.0:
            stance = (
                f"Over the past month, Reliance also outperformed Nifty 50 by "
                f"{diff:+.2f} percentage points ({RELIANCE_LINK}, "
                f"{NIFTY_LINK}), and past filings confirm strong profitability "
                f"({E1_LINK}, {E2_LINK}). Even so, because those earnings are "
                f"from July 2025 and {total} periods is a small sample, the "
                f"most realistic outlook stays **close to—or only slightly "
                f"above—that {rate:.0%} baseline** rather than assuming a sure "
                f"win."
            )
        elif has_1m and diff <= -2.0:
            stance = (
                f"While Reliance posted strong historical profits in July 2025 "
                f"({E1_LINK}, {E2_LINK}), the stock has trailed Nifty 50 by "
                f"{abs(diff):.2f} percentage points over the last month "
                f"({RELIANCE_LINK}, {NIFTY_LINK}). Weighing that recent "
                f"weakness against the small {total}-period sample, a prudent "
                f"outlook stays **close to—or slightly below—that {rate:.0%} "
                f"baseline**."
            )
        else:
            stance = (
                f"Strong July 2025 earnings ({E1_LINK}, {E2_LINK}) support the "
                f"long-term business, while recent 1-month moves "
                f"({RELIANCE_LINK}, {NIFTY_LINK}) and the small {total}-period "
                f"sample argue against overreacting in either direction. "
                f"Overall, the outlook for Reliance beating Nifty 50 over the "
                f"next 20 trading days stays **right around that {rate:.0%} "
                f"historical baseline**—treat it as an uncertain estimate, not "
                f"a guarantee."
            )
        judge_text = f"{base_sentence}\n\n{stance}"
    else:
        judge_text = (
            f"A 1-year 20-trading-day historical win rate could not be "
            f"calculated from the available price history ({RELIANCE_LINK}, "
            f"{NIFTY_LINK}). While July 2025 filings show strong past profits "
            f"({E1_LINK}, {E2_LINK}), there is not enough recent baseline "
            f"history to estimate the chance of Reliance beating Nifty 50 "
            f"over the next 20 trading days with confidence—so the outlook "
            f"remains **uncertain (roughly a coin flip)**."
        )

    return {
        "bullish": "\n".join(bullish_points),
        "bearish": "\n".join(bearish_points),
        "skeptical": "\n".join(skeptical_points),
        "judge": judge_text,
        "mode": "fallback",
    }


def _generate_with_gemini(m, api_key):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "bullish": {"type": "STRING"},
            "bearish": {"type": "STRING"},
            "skeptical": {"type": "STRING"},
            "judge": {"type": "STRING"},
        },
        "required": ["bullish", "bearish", "skeptical", "judge"],
    }

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=_build_prompt(m),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=0.2,
        ),
    )

    data = json.loads(response.text)
    required_roles = ("bullish", "bearish", "skeptical", "judge")
    if not all(
        isinstance(data.get(role), str) and data[role].strip()
        for role in required_roles
    ):
        raise ValueError("Incomplete structured debate returned by Gemini.")

    return {
        "bullish": data["bullish"].strip(),
        "bearish": data["bearish"].strip(),
        "skeptical": data["skeptical"].strip(),
        "judge": data["judge"].strip(),
        "mode": "gemini",
    }


def generate_ai_debate(metrics):
    """Build a 4-agent debate grounded strictly in verified evidence & market data.

    Never accepts or uses unverified user headlines.
    Uses Gemini 2.5 Flash when GEMINI_API_KEY is available and falls back
    deterministically on missing keys or API errors.
    """
    clean_metrics = _sanitize_metrics(metrics)
    api_key = _get_gemini_api_key()

    if api_key:
        try:
            return _generate_with_gemini(clean_metrics, api_key)
        except Exception:
            pass

    return _build_fallback_debate(clean_metrics)
