import os
from datetime import date, timedelta

import finnhub
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv

from tools import (
    get_company_news,
    get_market_news,
    get_stock_quote,
    scrape_url,
    symbol_lookup,
    web_search,
)

load_dotenv()

st.set_page_config(
    page_title="MarketX | Stock Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- THEME ---------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: Inter, sans-serif; }
    .stApp { background: #080b13; color: #edf2f7; }
    [data-testid="stSidebar"] { background: #0d1220; border-right: 1px solid #202a3b; }
    [data-testid="stHeader"] { background: rgba(8,11,19,0.9); }
    .block-container { padding-top: 1.25rem; padding-bottom: 2rem; max-width: 1600px; }
    .topbar {
        background: linear-gradient(110deg,#111a2b,#101827);
        border: 1px solid #26334a; border-radius: 16px;
        padding: 17px 22px; margin-bottom: 14px;
        display:flex; justify-content:space-between; align-items:center;
    }
    .brand { font-size: 23px; font-weight: 800; letter-spacing: .4px; color:#f8fafc; }
    .brand span { color:#a3f36b; }
    .muted { color:#8d9bb0; font-size:12px; }
    .panel {
        background: linear-gradient(145deg,#121a29,#0e1522);
        border: 1px solid #263248; border-radius: 15px;
        padding: 17px 18px; margin-bottom: 13px;
    }
    .panel-title { color:#dce6f3; font-size:14px; font-weight:700; margin-bottom:10px; }
    .metric-label { color:#91a0b5; font-size:12px; margin-bottom:5px; }
    .metric-value { color:#f8fafc; font-size:25px; font-weight:800; line-height:1.2; }
    .positive { color:#a3f36b; font-weight:700; }
    .negative { color:#ff657a; font-weight:700; }
    .pill {
        display:inline-block; padding:4px 9px; border-radius:20px;
        background:#1b3023; color:#a3f36b; font-size:11px; font-weight:700;
    }
    div[data-testid="stMetric"] {
        background:#121a29; border:1px solid #263248;
        padding:13px 15px; border-radius:13px;
    }
    div[data-testid="stMetricLabel"] { color:#93a2b7; }
    div[data-testid="stMetricValue"] { color:#f8fafc; }
    .stButton button {
        border-radius:9px; border:1px solid #34445e;
        background:#182438; color:#edf2f7; font-weight:600;
    }
    .stButton button:hover { border-color:#a3f36b; color:#a3f36b; }
    div[data-testid="stDataFrame"] { border:1px solid #263248; border-radius:12px; }
    a { color:#a3f36b !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

GREEN = "#a3f36b"
RED = "#ff657a"
YELLOW = "#f4df70"
GRID = "rgba(148,163,184,.12)"
PLOT_BG = "rgba(0,0,0,0)"


def parse_quote(raw_text: str) -> dict:
    """Parse the text returned by the Finnhub tool."""
    result = {"raw": raw_text}
    if not raw_text or "|" not in raw_text:
        result["error"] = raw_text or "No quote returned."
        return result

    parts = [p.strip() for p in raw_text.split("|")]
    result["symbol"] = parts[0]
    for item in parts[1:]:
        try:
            if item.startswith("Price:"):
                result["price"] = float(item.split(":", 1)[1].strip())
            elif item.startswith("Change:"):
                value = item.split(":", 1)[1].strip()
                result["change"] = float(value.split("(")[0].strip())
                result["change_pct"] = float(value.split("(")[1].replace("%)", "").strip())
            elif item.startswith("Open:"):
                result["open"] = float(item.split(":", 1)[1].strip())
            elif item.startswith("High:"):
                result["high"] = float(item.split(":", 1)[1].strip())
            elif item.startswith("Low:"):
                result["low"] = float(item.split(":", 1)[1].strip())
            elif item.startswith("Prev close:"):
                result["prev_close"] = float(item.split(":", 1)[1].strip())
            elif item.startswith("Time:"):
                result["time"] = item.split(":", 1)[1].strip()
        except (ValueError, IndexError):
            continue
    return result


@st.cache_data(ttl=90, show_spinner=False)
def load_quote(symbol: str) -> dict:
    return parse_quote(get_stock_quote.invoke(symbol.upper()))


@st.cache_data(ttl=300, show_spinner=False)
def load_history(symbol: str, period: str, interval: str) -> pd.DataFrame:
    frame = yf.download(
        symbol, period=period, interval=interval,
        auto_adjust=False, progress=False, threads=False
    )
    if frame is None or frame.empty:
        return pd.DataFrame()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame.reset_index()
    date_col = "Datetime" if "Datetime" in frame.columns else "Date"
    frame = frame.rename(columns={date_col: "Date"})
    required = ["Date", "Open", "High", "Low", "Close", "Volume"]
    if not all(col in frame.columns for col in required):
        return pd.DataFrame()
    frame = frame[required].dropna()
    frame["Volume_M"] = frame["Volume"] / 1_000_000
    return frame


def chart_layout(fig, height=340):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=18, b=8),
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color="#b9c6d8", size=11),
        xaxis=dict(showgrid=False, zeroline=False, color="#8291a7"),
        yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, color="#8291a7"),
        legend=dict(orientation="h", y=1.12, x=0),
        hovermode="x unified",
    )
    return fig


def panel_title(title, right_text=""):
    st.markdown(
        f'<div class="panel-title">{title}<span style="float:right;color:#8d9bb0;font-weight:500">{right_text}</span></div>',
        unsafe_allow_html=True,
    )


# ----------------------------- SIDEBAR --------------------------------
with st.sidebar:
    st.markdown("## <span style='color:#a3f36b'>◈</span> MarketX", unsafe_allow_html=True)
    st.caption("STOCK INTELLIGENCE TERMINAL")
    page = st.radio(
        "Navigation",
        ["Overview", "Technical Analysis", "Company News", "Market News", "Research Tools"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("### Find a company")
    company_query = st.text_input("Company name", placeholder="e.g. NVIDIA")
    if st.button("Find ticker", use_container_width=True) and company_query.strip():
        with st.spinner("Searching symbols..."):
            st.session_state["symbol_results"] = symbol_lookup.invoke(company_query.strip())
    if st.session_state.get("symbol_results"):
        st.caption(st.session_state["symbol_results"])
    st.divider()
    st.caption("Market data is provided by Finnhub / Yahoo Finance. This dashboard is for information only.")

# ----------------------------- TOP BAR --------------------------------
left, right = st.columns([3.5, 1.2])
with left:
    st.markdown(
        '<div class="topbar"><div><div class="brand">MARKET<span>X</span></div>'
        '<div class="muted">REAL-TIME MARKET MONITOR &nbsp; • &nbsp; STOCK INTELLIGENCE</div></div>'
        '<div class="pill">● MARKET WATCH</div></div>',
        unsafe_allow_html=True,
    )
with right:
    ticker = st.selectbox(
        "Select stock",
        ["NVDA", "AAPL", "MSFT", "TSLA", "GOOGL", "AMZN", "META", "AMD"],
        index=0,
    )

filter1, filter2, filter3 = st.columns([1.1, 1.1, 2.8])
with filter1:
    period_label = st.selectbox("Chart period", ["1D", "5D", "1M", "3M", "6M", "1Y", "5Y"], index=3)
with filter2:
    interval = st.selectbox("Interval", ["5m", "15m", "1h", "1d", "1wk"], index=3)
period_map = {"1D": "1d", "5D": "5d", "1M": "1mo", "3M": "3mo", "6M": "6mo", "1Y": "1y", "5Y": "5y"}
if period_label in ["1D", "5D"]:
    interval = "5m" if period_label == "1D" else "15m"
elif period_label == "5Y":
    interval = "1wk"

with st.spinner(f"Loading {ticker} market data..."):
    quote = load_quote(ticker)
    history = load_history(ticker, period_map[period_label], interval)

if "price" not in quote:
    st.error(f"Finnhub quote unavailable for {ticker}. Check FINHUB_API_KEY in your environment and try again.")
    st.code(quote.get("error", quote.get("raw", "No quote data returned.")))
    st.stop()

price = quote["price"]
change = quote.get("change", 0.0)
change_pct = quote.get("change_pct", 0.0)
delta_class = "positive" if change >= 0 else "negative"
delta_sign = "+" if change >= 0 else ""

# ----------------------------- PRICE HEADER ----------------------------
st.markdown(
    f'<div class="panel"><div class="muted">{ticker} &nbsp; • &nbsp; US EQUITY &nbsp; • &nbsp; FINNHUB QUOTE</div>'
    f'<div style="display:flex;align-items:baseline;gap:16px;flex-wrap:wrap">'
    f'<span style="font-size:36px;font-weight:800;color:#fff">${price:,.2f}</span>'
    f'<span class="{delta_class}">{delta_sign}{change:,.2f} ({delta_sign}{change_pct:.2f}%) today</span>'
    f'<span class="muted">Updated: {quote.get("time", "time unavailable")}</span></div></div>',
    unsafe_allow_html=True,
)

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Open", f"${quote.get('open', 0):,.2f}" if "open" in quote else "—")
m2.metric("Previous close", f"${quote.get('prev_close', 0):,.2f}" if "prev_close" in quote else "—")
m3.metric("Day high", f"${quote.get('high', 0):,.2f}" if "high" in quote else "—")
m4.metric("Day low", f"${quote.get('low', 0):,.2f}" if "low" in quote else "—")
m5.metric("Daily change", f"{change_pct:+.2f}%")

# ----------------------------- OVERVIEW --------------------------------
if page == "Overview":
    top_left, top_right = st.columns([1.75, 1])
    with top_left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title(f"{ticker} Price Chart", f"{period_label} • {interval}")
        if history.empty:
            st.warning("Historical candles are unavailable from Yahoo Finance right now. The live quote above is separate.")
        else:
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=history["Date"], open=history["Open"], high=history["High"],
                low=history["Low"], close=history["Close"], name=ticker,
                increasing_line_color=GREEN, decreasing_line_color=RED,
                increasing_fillcolor=GREEN, decreasing_fillcolor=RED,
            ))
            fig.update_layout(
                height=390, margin=dict(l=8, r=8, t=10, b=8),
                paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
                font=dict(color="#b9c6d8", size=11),
                xaxis=dict(showgrid=False, rangeslider_visible=False),
                yaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="$"),
            )
            st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with top_right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Price performance")
        if not history.empty and len(history) > 1:
            series = history["Close"].astype(float)
            base = float(series.iloc[0])
            perf = ((float(series.iloc[-1]) / base) - 1) * 100 if base else 0
            line_color = GREEN if perf >= 0 else RED
            area = go.Figure(go.Scatter(
                x=history["Date"], y=series, mode="lines",
                line=dict(color=line_color, width=2.5),
                fill="tozeroy", fillcolor="rgba(163,243,107,.10)" if perf >= 0 else "rgba(255,101,122,.10)",
            ))
            area.update_layout(
                height=255, margin=dict(l=3, r=3, t=8, b=8),
                paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
                font=dict(color="#b9c6d8", size=10),
                xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="$"),
            )
            st.plotly_chart(area, use_container_width=True)
            st.metric(f"{period_label} return", f"{perf:+.2f}%")
            st.caption("Calculated from the first and last available historical closes.")
        else:
            st.info("Performance chart will appear when historical data is available.")
        st.markdown("</div>", unsafe_allow_html=True)

    a, b = st.columns([1.15, 1])
    with a:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Trading volume")
        if not history.empty:
            volume_fig = go.Figure(go.Bar(
                x=history["Date"], y=history["Volume_M"],
                marker_color=[GREEN if c >= o else RED for c, o in zip(history["Close"], history["Open"])],
                name="Volume",
            ))
            volume_fig.update_layout(
                height=230, margin=dict(l=5, r=5, t=5, b=5),
                paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
                font=dict(color="#b9c6d8", size=10),
                xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor=GRID, title="Millions"),
            )
            st.plotly_chart(volume_fig, use_container_width=True)
        else:
            st.info("No volume history available.")
        st.markdown("</div>", unsafe_allow_html=True)
    with b:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_title("Market snapshot")
        st.write(f"**Selected symbol:** `{ticker}`")
        st.write(f"**Quote source:** Finnhub")
        st.write(f"**Historical source:** Yahoo Finance")
        st.write(f"**Selected range:** {period_label}")
        st.caption("The dashboard does not fabricate missing quotes or historical candles. If a provider has no data, the relevant chart is left empty.")
        st.markdown("</div>", unsafe_allow_html=True)

# ----------------------------- TECHNICAL ANALYSIS ---------------------
elif page == "Technical Analysis":
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title(f"{ticker} Technical Analysis")
    if history.empty:
        st.warning("No historical data available for technical analysis.")
    else:
        data = history.copy()
        data["SMA 20"] = data["Close"].rolling(20).mean()
        data["SMA 50"] = data["Close"].rolling(50).mean()
        fig = go.Figure()
        fig.add_trace(go.Candlestick(
            x=data["Date"], open=data["Open"], high=data["High"], low=data["Low"],
            close=data["Close"], name="Candles",
            increasing_line_color=GREEN, decreasing_line_color=RED,
        ))
        fig.add_trace(go.Scatter(x=data["Date"], y=data["SMA 20"], name="SMA 20", line=dict(color=YELLOW, width=1.5)))
        fig.add_trace(go.Scatter(x=data["Date"], y=data["SMA 50"], name="SMA 50", line=dict(color="#66b8ff", width=1.5)))
        fig.update_layout(
            height=480, margin=dict(l=8, r=8, t=10, b=8),
            paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
            font=dict(color="#b9c6d8", size=11),
            xaxis_rangeslider_visible=False,
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor=GRID, tickprefix="$"),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.subheader("Historical OHLCV data")
        st.dataframe(data.sort_values("Date", ascending=False), use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ----------------------------- COMPANY NEWS ---------------------------
elif page == "Company News":
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title(f"Latest company news • {ticker}")
    with st.spinner("Fetching company news..."):
        news_text = get_company_news.invoke(ticker)
    st.text(news_text)
    st.markdown("</div>", unsafe_allow_html=True)

# ----------------------------- MARKET NEWS ----------------------------
elif page == "Market News":
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Market headlines")
    category = st.selectbox("News category", ["general", "forex", "crypto", "merger"])
    if st.button("Refresh market news"):
        st.cache_data.clear()
    with st.spinner("Fetching market news..."):
        st.text(get_market_news.invoke(category))
    st.markdown("</div>", unsafe_allow_html=True)

# ----------------------------- RESEARCH TOOLS -------------------------
elif page == "Research Tools":
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Web research")
    research_query = st.text_input("Research topic", value=f"{ticker} stock outlook and latest developments")
    if st.button("Search with Tavily", type="primary") and research_query.strip():
        with st.spinner("Searching the web..."):
            st.text(web_search.invoke(research_query.strip()))
    st.divider()
    panel_title("Read a webpage")
    url_input = st.text_input("Article URL", placeholder="https://example.com/article")
    if st.button("Extract article text") and url_input.strip():
        if not url_input.startswith(("http://", "https://")):
            st.error("Enter a valid URL beginning with http:// or https://")
        else:
            with st.spinner("Reading webpage..."):
                st.text(scrape_url.invoke(url_input.strip()))
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown(
    '<div style="text-align:center;color:#68778d;font-size:11px;padding:18px 0 4px">'
    'MARKETX • DATA MAY BE DELAYED • FOR EDUCATIONAL AND INFORMATIONAL USE ONLY'
    '</div>',
    unsafe_allow_html=True,
)
