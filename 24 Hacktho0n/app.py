import streamlit as st

from ai_debate import generate_ai_debate
from market_data import get_price_history


st.set_page_config(page_title="StockStage AI")


@st.cache_data(ttl=300, show_spinner=False)
def load_prices(symbol, period):
    return get_price_history(symbol, period=period)


def show_forecast(stock, benchmark):
    st.subheader("Four-week forecast baseline")
    forecast = {"wins": None, "total": None, "rate": None}

    try:
        stock_year = load_prices(stock, "1y")
        index_year = load_prices(benchmark, "1y")
    except Exception:
        st.warning("Could not load the one-year price history.")
        return forecast

    history = stock_year.rename("Reliance").to_frame().join(
        index_year.rename("Nifty 50"), how="inner"
    ).dropna()

    # Starting from the latest date, take one price every 20 trading days.
    endpoints = history.iloc[::-20].sort_index()
    periods = endpoints.pct_change().dropna()

    if len(periods) < 6:
        st.info("Too few complete periods to estimate a forecast.")
        return forecast

    wins = int((periods["Reliance"] > periods["Nifty 50"]).sum())
    total = len(periods)
    rate = wins / total

    st.metric("Estimated chance of beating Nifty 50", f"{rate:.0%}")
    st.write(
        f"Reliance beat Nifty 50 in {wins} of {total} past periods. "
        "Each period covered 20 trading days, or about four weeks."
    )
    st.caption(
        "This baseline uses the past year's win rate as a rough forecast "
        "for the next 20 trading days. The sample is small."
    )
    return {"wins": wins, "total": total, "rate": rate}


def show_market_analysis(stock, benchmark):
    metrics = {
        "latest_close": None,
        "trading_date": None,
        "stock_return": None,
        "index_return": None,
        "difference": None,
        "wins": None,
        "total": None,
        "rate": None,
    }

    try:
        stock_prices = load_prices(stock, "1mo")
    except Exception:
        st.error("Could not fetch Reliance prices. Please try again.")
        return metrics

    if stock_prices.empty:
        st.warning("No price data was returned for Reliance.")
        return metrics

    latest_close = float(stock_prices.iloc[-1])
    trading_date = stock_prices.index[-1].strftime("%d %b %Y")
    metrics["latest_close"] = latest_close
    metrics["trading_date"] = trading_date

    st.metric("Latest available daily close", f"₹{latest_close:,.2f}")
    st.caption(f"Trading date — {trading_date}")

    try:
        benchmark_prices = load_prices(benchmark, "1mo")
    except Exception:
        st.warning("Could not load Nifty 50 prices.")
        st.line_chart(stock_prices)
        return metrics

    prices = stock_prices.rename("Reliance").to_frame().join(
        benchmark_prices.rename("Nifty 50"), how="inner"
    ).dropna()

    st.subheader("Reliance vs Nifty 50")

    if len(prices) < 2:
        st.info("At least two shared trading dates are needed for comparison.")
        st.line_chart(stock_prices)
    else:
        returns = (prices / prices.iloc[0] - 1) * 100
        stock_return = float(returns["Reliance"].iloc[-1])
        index_return = float(returns["Nifty 50"].iloc[-1])

        left, right = st.columns(2)
        left.metric("Reliance price change", f"{stock_return:+.2f}%")
        right.metric("Nifty 50 price change", f"{index_return:+.2f}%")

        start = prices.index[0].strftime("%d %b")
        end = prices.index[-1].strftime("%d %b %Y")
        difference = stock_return - index_return

        metrics["stock_return"] = stock_return
        metrics["index_return"] = index_return
        metrics["difference"] = difference

        st.caption(
            f"{start} to {end} · Reliance minus Nifty 50: "
            f"{difference:+.2f} percentage points"
        )
        st.line_chart(returns, y_label="Price change (%)")

    metrics.update(show_forecast(stock, benchmark))
    return metrics


def show_ai_debate(metrics):
    if metrics["latest_close"] is None:
        return

    metrics_key = (
        metrics["latest_close"],
        metrics["trading_date"],
        metrics["stock_return"],
        metrics["index_return"],
        metrics["difference"],
        metrics["wins"],
        metrics["total"],
        metrics["rate"],
    )

    if st.session_state.get("debate_metrics_key") != metrics_key:
        with st.spinner("Running AI analyst debate..."):
            st.session_state["debate_result"] = generate_ai_debate(metrics)
            st.session_state["debate_metrics_key"] = metrics_key

    debate = st.session_state["debate_result"]

    st.subheader("AI Analyst Debate")
    st.caption(
        "Grounded strictly in verified filings (E1, E2) and live Yahoo Finance "
        "data. Unverified headlines are excluded."
    )

    with st.expander("Bullish Analyst", expanded=True):
        st.markdown(debate["bullish"])

    with st.expander("Bearish Analyst", expanded=True):
        st.markdown(debate["bearish"])

    with st.expander("Skeptical Analyst", expanded=True):
        st.markdown(debate["skeptical"])

    st.markdown("#### Judge's Conclusion")
    st.info(debate["judge"])


st.title("StockStage AI")
st.write("An AI research desk for Indian stocks.")

stock = st.selectbox("Choose a stock", ["RELIANCE.NS"])
benchmark = "^NSEI"

headline = st.text_input("Add a headline to test")
if headline.strip():
    st.warning("Unverified. This headline is excluded from the analysis.")

if st.button("Run Analysis"):
    st.session_state["analysis_started"] = True

if st.session_state.get("analysis_started", False):
    with st.spinner("Fetching market data..."):
        metrics = show_market_analysis(stock, benchmark)

    st.markdown(
        "[Reliance price history](https://finance.yahoo.com/quote/RELIANCE.NS/history/)"
        " · "
        "[Nifty 50 price history](https://finance.yahoo.com/quote/%5ENSEI/history/)"
    )

    show_ai_debate(metrics)

st.subheader("Paper portfolio stress test")

portfolio_value = 100000
st.caption("Simulated portfolio: ₹1,00,000. The remaining money stays in cash.")

weight = st.slider("Portfolio invested in Reliance (%)", 0, 20, 10)
drop = st.slider("Simulated fall in Reliance price (%)", 0, 50, 10)

invested = portfolio_value * weight / 100
loss = invested * drop / 100
loss_percent = loss / portfolio_value * 100

st.metric("Simulated portfolio loss", f"₹{loss:,.2f}")
st.metric("Portfolio value after the fall", f"₹{portfolio_value - loss:,.2f}")

if loss_percent >= 5:
    st.warning(
        f"Risk limit reached. The portfolio would lose {loss_percent:.1f}%."
    )
else:
    st.success(
        f"Within the 5% risk limit. Simulated loss: {loss_percent:.1f}%."
    )

st.caption("For education and paper trading only. No real trades are placed.")