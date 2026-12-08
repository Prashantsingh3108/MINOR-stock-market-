import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import finnhub
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv
from plotly.subplots import make_subplots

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
    page_title="Niveshak AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- THEME ---------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }

/* ---------- app background with soft glows ---------- */
.stApp {
    background:
        radial-gradient(1100px 520px at 6% -8%, rgba(163,243,107,.09), transparent 60%),
        radial-gradient(900px 480px at 100% 0%, rgba(99,102,241,.12), transparent 55%),
        radial-gradient(700px 400px at 50% 120%, rgba(56,189,248,.07), transparent 60%),
        #070a12;
    color: #edf2f7;
}
[data-testid="stHeader"] { background: rgba(7,10,18,0.6); backdrop-filter: blur(8px); }
.block-container { padding-top: 1.1rem; padding-bottom: 2rem; max-width: 1650px; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: #26334a; border-radius: 8px; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0e1424 0%,#0a0f1b 100%);
    border-right: 1px solid #1d2840;
}
[data-testid="stSidebar"] .stRadio label {
    background: rgba(255,255,255,.02); border: 1px solid transparent;
    border-radius: 10px; padding: 8px 12px; margin-bottom: 4px; width: 100%;
    transition: all .18s ease;
}
[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(163,243,107,.07); border-color: rgba(163,243,107,.25);
}
[data-testid="stSidebar"] .stRadio label:has(input:checked) {
    background: linear-gradient(90deg, rgba(163,243,107,.16), rgba(163,243,107,.03));
    border-color: rgba(163,243,107,.45);
}
.side-brand { display:flex; align-items:center; gap:10px; margin-bottom:2px; }
.side-logo {
    width:38px; height:38px; border-radius:11px; display:flex; align-items:center; justify-content:center;
    background: linear-gradient(135deg,#a3f36b,#38bdf8); color:#07101a; font-weight:800; font-size:18px;
    box-shadow: 0 6px 22px rgba(163,243,107,.35);
}
.side-name { font-size:19px; font-weight:800; color:#f8fafc; line-height:1.1; }
.side-sub { font-size:10px; letter-spacing:1.6px; color:#7b8ba3; }

/* ---------- top bar ---------- */
.topbar {
    position: relative; overflow: hidden;
    background: linear-gradient(110deg,rgba(20,30,50,.95),rgba(14,22,38,.95));
    border: 1px solid #26334a; border-radius: 18px;
    padding: 18px 24px; margin-bottom: 14px;
    display:flex; justify-content:space-between; align-items:center;
    box-shadow: 0 10px 40px rgba(0,0,0,.35);
}
.topbar::before {
    content:""; position:absolute; inset:0 auto 0 0; width:4px;
    background: linear-gradient(180deg,#a3f36b,#38bdf8);
}
.brand { font-size: 26px; font-weight: 800; letter-spacing: .6px; color:#f8fafc; }
.brand span {
    background: linear-gradient(90deg,#a3f36b,#38bdf8);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.muted { color:#8d9bb0; font-size:12px; letter-spacing:.3px; }
.live-pill {
    display:inline-flex; align-items:center; gap:8px; padding:7px 14px; border-radius:30px;
    background: rgba(163,243,107,.10); border:1px solid rgba(163,243,107,.35);
    color:#a3f36b; font-size:11px; font-weight:700; letter-spacing:1px;
}
.live-dot {
    width:8px; height:8px; border-radius:50%; background:#a3f36b;
    box-shadow:0 0 0 0 rgba(163,243,107,.7); animation:pulse 1.8s infinite;
}
@keyframes pulse {
    0% { box-shadow:0 0 0 0 rgba(163,243,107,.6); }
    70% { box-shadow:0 0 0 10px rgba(163,243,107,0); }
    100% { box-shadow:0 0 0 0 rgba(163,243,107,0); }
}

/* ---------- bordered containers act as panels ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(150deg,rgba(21,30,48,.92),rgba(13,20,34,.92));
    border: 1px solid #263248 !important; border-radius: 18px;
    box-shadow: 0 8px 30px rgba(0,0,0,.28);
    transition: border-color .2s ease;
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover { border-color: #34476a !important; }
.panel-title {
    color:#e6eef9; font-size:14px; font-weight:700; margin-bottom:8px;
    display:flex; justify-content:space-between; align-items:center;
}
.panel-title small { color:#8d9bb0; font-weight:500; font-size:12px; }
.panel-title::before {
    content:""; display:inline-block; width:4px; height:15px; border-radius:3px; margin-right:9px;
    background: linear-gradient(180deg,#a3f36b,#38bdf8);
}
.panel-title > span { flex:1; }

/* ---------- hero price card ---------- */
.hero {
    display:flex; justify-content:space-between; align-items:center; gap:30px; flex-wrap:wrap;
    padding: 4px 2px;
}
.tkr-badge {
    display:inline-block; padding:5px 12px; border-radius:9px; margin-right:10px;
    background: linear-gradient(135deg,#a3f36b,#38bdf8); color:#07101a;
    font-weight:800; font-size:13px; letter-spacing:1px;
}
.price { font-family:'JetBrains Mono',monospace; font-size:46px; font-weight:700; color:#fff; letter-spacing:-1px; }
.price-row { display:flex; align-items:center; gap:16px; flex-wrap:wrap; margin:8px 0 4px; }
.chg { padding:6px 13px; border-radius:11px; font-weight:700; font-size:15px; }
.chg.up { background:rgba(163,243,107,.13); color:#a3f36b; border:1px solid rgba(163,243,107,.35); }
.chg.down { background:rgba(255,101,122,.13); color:#ff657a; border:1px solid rgba(255,101,122,.35); }
.range-wrap { min-width:300px; flex:1; max-width:520px; }
.range-label { display:flex; justify-content:space-between; font-size:12px; color:#9aa9bf; margin-bottom:8px; }
.range-label b { color:#f1f5f9; font-family:'JetBrains Mono',monospace; }
.range-track {
    position:relative; height:9px; border-radius:9px;
    background: linear-gradient(90deg,#ff657a,#f4df70 50%,#a3f36b);
    box-shadow: inset 0 0 0 1px rgba(255,255,255,.06);
}
.range-dot {
    position:absolute; top:50%; width:17px; height:17px; border-radius:50%;
    transform:translate(-50%,-50%); background:#fff; border:3px solid #0b1220;
    box-shadow:0 0 12px rgba(255,255,255,.7);
}

/* ---------- KPI cards ---------- */
.kpi {
    position:relative; overflow:hidden;
    background: linear-gradient(150deg,#141d31,#0e1626);
    border:1px solid #263248; border-radius:15px; padding:15px 17px;
    transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
}
.kpi:hover { transform: translateY(-3px); border-color:#3a4f75; box-shadow:0 12px 28px rgba(0,0,0,.4); }
.kpi::after {
    content:""; position:absolute; right:-24px; top:-24px; width:80px; height:80px; border-radius:50%;
    background: var(--accent, #38bdf8); opacity:.13; filter: blur(6px);
}
.kpi-label { color:#91a0b5; font-size:11px; letter-spacing:.9px; text-transform:uppercase; margin-bottom:7px; font-weight:600; }
.kpi-value { color:#f8fafc; font-size:23px; font-weight:700; font-family:'JetBrains Mono',monospace; }
.kpi-sub { font-size:11px; color:#7f8ea5; margin-top:4px; }
.up-text { color:#a3f36b !important; }
.down-text { color:#ff657a !important; }

/* ---------- signal badges ---------- */
.sig-card { background:#101828; border:1px solid #263248; border-radius:13px; padding:13px 15px; height:100%; }
.sig-name { color:#91a0b5; font-size:11px; letter-spacing:.8px; text-transform:uppercase; font-weight:600; }
.sig-val { color:#f8fafc; font-size:19px; font-weight:700; font-family:'JetBrains Mono',monospace; margin:4px 0; }
.badge { display:inline-block; padding:3px 10px; border-radius:20px; font-size:11px; font-weight:700; }
.badge.bull { background:rgba(163,243,107,.14); color:#a3f36b; }
.badge.bear { background:rgba(255,101,122,.14); color:#ff657a; }
.badge.neut { background:rgba(244,223,112,.14); color:#f4df70; }
.verdict {
    border-radius:16px; padding:16px 20px; margin-bottom:12px; display:flex; justify-content:space-between;
    align-items:center; border:1px solid #263248;
}
.verdict.bull { background:linear-gradient(100deg,rgba(163,243,107,.14),rgba(163,243,107,.02)); border-color:rgba(163,243,107,.4); }
.verdict.bear { background:linear-gradient(100deg,rgba(255,101,122,.14),rgba(255,101,122,.02)); border-color:rgba(255,101,122,.4); }
.verdict.neut { background:linear-gradient(100deg,rgba(244,223,112,.12),rgba(244,223,112,.02)); border-color:rgba(244,223,112,.4); }
.verdict-title { font-size:22px; font-weight:800; color:#f8fafc; }

/* ---------- watchlist ---------- */
.wl {
    background:#101828; border:1px solid #243049; border-radius:13px; padding:12px 14px;
    transition: all .18s ease;
}
.wl:hover { border-color:#a3f36b; transform: translateY(-2px); }
.wl-sym { font-weight:800; color:#f1f5f9; font-size:14px; }
.wl-px { font-family:'JetBrains Mono',monospace; color:#cbd5e1; font-size:15px; margin-top:3px; }
.wl-chg { font-size:12px; font-weight:700; margin-top:2px; }

/* ---------- native widgets ---------- */
.stButton button {
    border-radius:11px; border:1px solid #34445e; background:#172338; color:#edf2f7;
    font-weight:600; transition: all .18s ease;
}
.stButton button:hover { border-color:#a3f36b; color:#a3f36b; transform: translateY(-1px); }
.stButton button[kind="primary"] {
    background: linear-gradient(90deg,#a3f36b,#4ade80); color:#07101a; border:none; font-weight:700;
}
div[data-baseweb="select"] > div, .stTextInput input {
    background:#101828 !important; border-radius:11px !important; border-color:#2a3a56 !important;
}
div[data-testid="stMetric"] {
    background:#121a29; border:1px solid #263248; padding:13px 15px; border-radius:13px;
}
div[data-testid="stMetricLabel"] { color:#93a2b7; }
div[data-testid="stMetricValue"] { color:#f8fafc; }
div[data-testid="stDataFrame"] { border:1px solid #263248; border-radius:12px; overflow:hidden; }
div[data-testid="stExpander"] { border:1px solid #263248; border-radius:13px; background:#0f1626; }
a { color:#a3f36b !important; }
hr { border-color:#1f2a40 !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

GREEN = "#a3f36b"
RED = "#ff657a"
YELLOW = "#f4df70"
BLUE = "#66b8ff"
PURPLE = "#a78bfa"
GRID = "rgba(148,163,184,.10)"
PLOT_BG = "rgba(0,0,0,0)"
UP_FILL = "rgba(163,243,107,.14)"
DOWN_FILL = "rgba(255,101,122,.14)"

WATCHLIST = ["NVDA", "AAPL", "MSFT", "TSLA", "GOOGL", "AMZN", "META", "AMD"]


# ----------------------------- DATA HELPERS ---------------------------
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


@st.cache_data(ttl=120, show_spinner=False)
def load_watchlist(symbols: tuple) -> list:
    """Fetch several quotes in parallel (cached) for the watchlist strip."""
    def fetch(sym):
        try:
            return parse_quote(get_stock_quote.invoke(sym.upper())) | {"symbol": sym}
        except Exception:
            return {"symbol": sym, "error": "unavailable"}

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(fetch, symbols))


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


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """SMA, Bollinger Bands, RSI(14) and MACD(12,26,9)."""
    d = df.copy()
    close = d["Close"].astype(float)
    d["SMA 20"] = close.rolling(20).mean()
    d["SMA 50"] = close.rolling(50).mean()
    std = close.rolling(20).std()
    d["BB_U"] = d["SMA 20"] + 2 * std
    d["BB_L"] = d["SMA 20"] - 2 * std

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    d["RSI"] = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    d["MACD"] = ema12 - ema26
    d["MACD_SIGNAL"] = d["MACD"].ewm(span=9, adjust=False).mean()
    d["MACD_HIST"] = d["MACD"] - d["MACD_SIGNAL"]
    return d


def trend_signals(d: pd.DataFrame) -> tuple:
    """Return (list of signal dicts, overall verdict, class). Educational only."""
    last = d.iloc[-1]
    signals, score = [], 0

    rsi = last.get("RSI")
    if pd.notna(rsi):
        if rsi < 30:
            label, cls, pts = "Oversold", "bull", 1
        elif rsi > 70:
            label, cls, pts = "Overbought", "bear", -1
        else:
            label, cls, pts = "Neutral", "neut", 0
        score += pts
        signals.append({"name": "RSI (14)", "value": f"{rsi:.1f}", "label": label, "cls": cls})

    hist = last.get("MACD_HIST")
    if pd.notna(hist):
        bull = hist > 0
        score += 1 if bull else -1
        signals.append({"name": "MACD", "value": f"{last['MACD']:+.2f}",
                        "label": "Bullish momentum" if bull else "Bearish momentum",
                        "cls": "bull" if bull else "bear"})

    close = float(last["Close"])
    for key in ("SMA 20", "SMA 50"):
        val = last.get(key)
        if pd.notna(val):
            above = close > val
            score += 1 if above else -1
            signals.append({"name": key, "value": f"${val:,.2f}",
                            "label": "Price above" if above else "Price below",
                            "cls": "bull" if above else "bear"})

    if not signals:
        return [], "Not enough data", "neut"
    if score >= 2:
        return signals, "Bullish bias", "bull"
    if score <= -2:
        return signals, "Bearish bias", "bear"
    return signals, "Mixed / Neutral", "neut"


# ----------------------------- UI HELPERS -----------------------------
def style_fig(fig, height=340, rows=1):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=14, b=8),
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color="#b9c6d8", size=11, family="Inter"),
        legend=dict(orientation="h", y=1.06, x=0, bgcolor="rgba(0,0,0,0)"),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0f1626", bordercolor="#2a3a56", font_size=12),
        xaxis_rangeslider_visible=False,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, color="#8291a7",
                     showspikes=True, spikecolor="#4b5d7a", spikethickness=1, spikedash="dot")
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, color="#8291a7")
    return fig


def hide_gaps(fig, interval):
    """Remove weekend (and overnight, for intraday) gaps so candles sit together."""
    breaks = [dict(bounds=["sat", "mon"])]
    if interval in ("5m", "15m", "1h"):
        breaks.append(dict(bounds=[16, 9.5], pattern="hour"))
    if interval != "1wk":
        fig.update_xaxes(rangebreaks=breaks)
    return fig


def panel_title(title, right_text=""):
    st.markdown(
        f'<div class="panel-title"><span>{title}</span><small>{right_text}</small></div>',
        unsafe_allow_html=True,
    )


def kpi(label, value, sub="", accent="#38bdf8", tone=""):
    tone_cls = f" {tone}-text" if tone else ""
    return (
        f'<div class="kpi" style="--accent:{accent}"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value{tone_cls}">{value}</div><div class="kpi-sub">{sub}</div></div>'
    )


def money(quote, key):
    return f"${quote[key]:,.2f}" if key in quote else "—"


# ----------------------------- SIDEBAR --------------------------------
with st.sidebar:
    st.markdown(
        '<div class="side-brand"><div class="side-logo">N</div>'
        '<div><div class="side-name">Niveshak AI</div>'
        '<div class="side-sub">STOCK INTELLIGENCE</div></div></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    page = st.radio(
        "Navigation",
        ["📊  Overview", "📐  Technical Analysis", "📰  Company News", "🌐  Market News", "🔎  Research Tools"],
        label_visibility="collapsed",
    )
    page = page.split("  ", 1)[1]
    st.divider()
    st.markdown("##### Custom ticker")
    custom_ticker = st.text_input("Ticker symbol", placeholder="e.g. NFLX (overrides dropdown)",
                                  label_visibility="collapsed")
    st.markdown("##### Find a company")
    company_query = st.text_input("Company name", placeholder="e.g. NVIDIA", label_visibility="collapsed")
    if st.button("Find ticker", use_container_width=True) and company_query.strip():
        with st.spinner("Searching symbols..."):
            st.session_state["symbol_results"] = symbol_lookup.invoke(company_query.strip())
    if st.session_state.get("symbol_results"):
        st.caption(st.session_state["symbol_results"])
    st.divider()
    show_watchlist = st.toggle("Show watchlist strip", value=True)
    st.divider()
    st.caption("Market data is provided by Finnhub / Yahoo Finance. This dashboard is for information only.")

# ----------------------------- TOP BAR --------------------------------
left, right = st.columns([3.5, 1.2])
with left:
    st.markdown(
        '<div class="topbar"><div><div class="brand">NIVESHAK<span> AI</span></div>'
        '<div class="muted">REAL-TIME MARKET MONITOR &nbsp; • &nbsp; STOCK INTELLIGENCE &nbsp; • &nbsp; '
        f'{date.today().strftime("%d %b %Y").upper()}</div></div>'
        '<div class="live-pill"><span class="live-dot"></span>MARKET WATCH</div></div>',
        unsafe_allow_html=True,
    )
with right:
    selected = st.selectbox("Select stock", WATCHLIST, index=0)
ticker = custom_ticker.strip().upper() if custom_ticker.strip() else selected

filter1, filter2, filter3 = st.columns([1.1, 1.1, 2.8])
with filter1:
    period_label = st.selectbox("Chart period", ["1D", "5D", "1M", "3M", "6M", "1Y", "5Y"], index=3)
with filter2:
    interval = st.selectbox("Interval", ["5m", "15m", "1h", "1d", "1wk"], index=3)
with filter3:
    chart_style = st.radio("Chart style", ["Candles", "Line"], horizontal=True)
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
is_up = change >= 0
delta_sign = "+" if is_up else ""
arrow = "▲" if is_up else "▼"

# ----------------------------- PRICE HERO ------------------------------
range_html = ""
if "low" in quote and "high" in quote and quote["high"] > quote["low"]:
    pos = max(0.0, min(100.0, (price - quote["low"]) / (quote["high"] - quote["low"]) * 100))
    range_html = (
        '<div class="range-wrap"><div class="range-label">'
        f'<span>Day low <b>${quote["low"]:,.2f}</b></span><span>Day high <b>${quote["high"]:,.2f}</b></span></div>'
        f'<div class="range-track"><div class="range-dot" style="left:{pos:.1f}%"></div></div></div>'
    )

with st.container(border=True):
    st.markdown(
        '<div class="hero"><div>'
        f'<div><span class="tkr-badge">{ticker}</span><span class="muted">US EQUITY &nbsp;•&nbsp; FINNHUB QUOTE</span></div>'
        f'<div class="price-row"><span class="price">${price:,.2f}</span>'
        f'<span class="chg {"up" if is_up else "down"}">{arrow} {delta_sign}{change:,.2f} ({delta_sign}{change_pct:.2f}%)</span></div>'
        f'<div class="muted">Updated: {quote.get("time", "time unavailable")}</div></div>'
        f'{range_html}</div>',
        unsafe_allow_html=True,
    )

st.write("")
k1, k2, k3, k4, k5 = st.columns(5)
k1.markdown(kpi("Open", money(quote, "open"), "Session open", "#38bdf8"), unsafe_allow_html=True)
k2.markdown(kpi("Previous close", money(quote, "prev_close"), "Last session", "#a78bfa"), unsafe_allow_html=True)
k3.markdown(kpi("Day high", money(quote, "high"), "Intraday peak", "#a3f36b", "up"), unsafe_allow_html=True)
k4.markdown(kpi("Day low", money(quote, "low"), "Intraday trough", "#ff657a", "down"), unsafe_allow_html=True)
k5.markdown(
    kpi("Daily change", f"{change_pct:+.2f}%", f"{delta_sign}{change:,.2f} USD",
        GREEN if is_up else RED, "up" if is_up else "down"),
    unsafe_allow_html=True,
)
st.write("")

# ----------------------------- OVERVIEW --------------------------------
if page == "Overview":
    if show_watchlist:
        with st.container(border=True):
            panel_title("Watchlist", "Live quotes • auto-cached 2 min")
            with st.spinner("Loading watchlist..."):
                wl = load_watchlist(tuple(WATCHLIST))
            cols = st.columns(len(wl))
            for col, item in zip(cols, wl):
                if "price" in item:
                    pct = item.get("change_pct", 0.0)
                    cls = "up-text" if pct >= 0 else "down-text"
                    col.markdown(
                        f'<div class="wl"><div class="wl-sym">{item["symbol"]}</div>'
                        f'<div class="wl-px">${item["price"]:,.2f}</div>'
                        f'<div class="wl-chg {cls}">{"▲" if pct >= 0 else "▼"} {pct:+.2f}%</div></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    col.markdown(
                        f'<div class="wl"><div class="wl-sym">{item["symbol"]}</div>'
                        '<div class="muted">n/a</div></div>',
                        unsafe_allow_html=True,
                    )

    top_left, top_right = st.columns([1.9, 1])
    with top_left:
        with st.container(border=True):
            panel_title(f"{ticker} Price Chart", f"{period_label} • {interval}")
            if history.empty:
                st.warning("Historical candles are unavailable from Yahoo Finance right now. The live quote above is separate.")
            else:
                ind = add_indicators(history)
                fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                                    row_heights=[0.76, 0.24], vertical_spacing=0.03)
                if chart_style == "Candles":
                    fig.add_trace(go.Candlestick(
                        x=ind["Date"], open=ind["Open"], high=ind["High"],
                        low=ind["Low"], close=ind["Close"], name=ticker,
                        increasing_line_color=GREEN, decreasing_line_color=RED,
                        increasing_fillcolor=GREEN, decreasing_fillcolor=RED,
                    ), row=1, col=1)
                else:
                    fig.add_trace(go.Scatter(
                        x=ind["Date"], y=ind["Close"], name=ticker, mode="lines",
                        line=dict(color=GREEN if ind["Close"].iloc[-1] >= ind["Close"].iloc[0] else RED, width=2.4),
                    ), row=1, col=1)
                if ind["SMA 20"].notna().any():
                    fig.add_trace(go.Scatter(x=ind["Date"], y=ind["SMA 20"], name="SMA 20",
                                             line=dict(color=YELLOW, width=1.3, dash="dot")), row=1, col=1)
                fig.add_trace(go.Bar(
                    x=ind["Date"], y=ind["Volume_M"], name="Volume (M)",
                    marker_color=[GREEN if c >= o else RED for c, o in zip(ind["Close"], ind["Open"])],
                    marker_line_width=0, opacity=0.75,
                ), row=2, col=1)
                style_fig(fig, height=500)
                hide_gaps(fig, interval)
                fig.update_yaxes(tickprefix="$", row=1, col=1)
                fig.update_yaxes(title_text="Vol (M)", row=2, col=1)
                st.plotly_chart(fig, use_container_width=True)

    with top_right:
        with st.container(border=True):
            panel_title("Price performance", f"{period_label} return")
            if not history.empty and len(history) > 1:
                series = history["Close"].astype(float)
                base = float(series.iloc[0])
                perf = ((float(series.iloc[-1]) / base) - 1) * 100 if base else 0
                up = perf >= 0
                line_color = GREEN if up else RED
                lo, hi = float(series.min()), float(series.max())
                pad = (hi - lo) * 0.08 or hi * 0.01
                area = go.Figure()
                area.add_trace(go.Scatter(x=history["Date"], y=[lo - pad] * len(history),
                                          mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
                area.add_trace(go.Scatter(
                    x=history["Date"], y=series, mode="lines", name="Close",
                    line=dict(color=line_color, width=2.6, shape="spline", smoothing=0.6),
                    fill="tonexty", fillcolor=UP_FILL if up else DOWN_FILL,
                ))
                style_fig(area, height=240)
                hide_gaps(area, interval)
                area.update_layout(showlegend=False, margin=dict(l=3, r=3, t=8, b=8))
                area.update_yaxes(tickprefix="$", range=[lo - pad, hi + pad])
                st.plotly_chart(area, use_container_width=True)

                drawdown = ((series / series.cummax()) - 1).min() * 100
                s1, s2 = st.columns(2)
                s1.markdown(kpi(f"{period_label} return", f"{perf:+.2f}%", "First vs last close",
                                line_color, "up" if up else "down"), unsafe_allow_html=True)
                s2.markdown(kpi("Max drawdown", f"{drawdown:.2f}%", "Peak to trough", RED, "down"),
                            unsafe_allow_html=True)
                st.write("")
                s3, s4 = st.columns(2)
                s3.markdown(kpi("Period high", f"${history['High'].max():,.2f}", "Highest print", GREEN),
                            unsafe_allow_html=True)
                s4.markdown(kpi("Period low", f"${history['Low'].min():,.2f}", "Lowest print", YELLOW),
                            unsafe_allow_html=True)
                st.caption("Calculated from the first and last available historical closes.")
            else:
                st.info("Performance chart will appear when historical data is available.")

    with st.container(border=True):
        panel_title("Market snapshot")
        c1, c2, c3, c4 = st.columns(4)
        avg_vol = f"{history['Volume_M'].mean():,.1f}M" if not history.empty else "—"
        c1.markdown(kpi("Symbol", ticker, "Selected stock", "#38bdf8"), unsafe_allow_html=True)
        c2.markdown(kpi("Quote source", "Finnhub", "Live price feed", "#a3f36b"), unsafe_allow_html=True)
        c3.markdown(kpi("History source", "Yahoo", "Candles & volume", "#a78bfa"), unsafe_allow_html=True)
        c4.markdown(kpi("Avg volume", avg_vol, f"Over {period_label}", "#f4df70"), unsafe_allow_html=True)
        st.caption("The dashboard does not fabricate missing quotes or historical candles. If a provider has no data, the relevant chart is left empty.")

# ----------------------------- TECHNICAL ANALYSIS ---------------------
elif page == "Technical Analysis":
    if history.empty:
        with st.container(border=True):
            panel_title(f"{ticker} Technical Analysis")
            st.warning("No historical data available for technical analysis.")
    else:
        data = add_indicators(history)
        signals, verdict, vcls = trend_signals(data)

        if signals:
            st.markdown(
                f'<div class="verdict {vcls}"><div><div class="muted">TECHNICAL SUMMARY • {ticker}</div>'
                f'<div class="verdict-title">{verdict}</div></div>'
                f'<span class="badge {vcls}">{len(signals)} INDICATORS</span></div>',
                unsafe_allow_html=True,
            )
            sig_cols = st.columns(len(signals))
            for col, s in zip(sig_cols, signals):
                col.markdown(
                    f'<div class="sig-card"><div class="sig-name">{s["name"]}</div>'
                    f'<div class="sig-val">{s["value"]}</div><span class="badge {s["cls"]}">{s["label"]}</span></div>',
                    unsafe_allow_html=True,
                )
            st.write("")

        with st.container(border=True):
            panel_title(f"{ticker} Technical Analysis", f"{period_label} • {interval}")
            o1, o2, o3 = st.columns(3)
            show_sma = o1.checkbox("Moving averages", value=True)
            show_bb = o2.checkbox("Bollinger Bands", value=False)
            show_sub = o3.checkbox("RSI & MACD panels", value=True)

            rows = 3 if show_sub else 1
            heights = [0.56, 0.22, 0.22] if show_sub else [1]
            fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                                row_heights=heights, vertical_spacing=0.035)
            if chart_style == "Candles":
                fig.add_trace(go.Candlestick(
                    x=data["Date"], open=data["Open"], high=data["High"], low=data["Low"],
                    close=data["Close"], name="Candles",
                    increasing_line_color=GREEN, decreasing_line_color=RED,
                ), row=1, col=1)
            else:
                fig.add_trace(go.Scatter(x=data["Date"], y=data["Close"], name="Close",
                                         line=dict(color=GREEN, width=2.2)), row=1, col=1)
            if show_sma:
                fig.add_trace(go.Scatter(x=data["Date"], y=data["SMA 20"], name="SMA 20",
                                         line=dict(color=YELLOW, width=1.5)), row=1, col=1)
                fig.add_trace(go.Scatter(x=data["Date"], y=data["SMA 50"], name="SMA 50",
                                         line=dict(color=BLUE, width=1.5)), row=1, col=1)
            if show_bb:
                fig.add_trace(go.Scatter(x=data["Date"], y=data["BB_U"], name="BB upper",
                                         line=dict(color="rgba(167,139,250,.7)", width=1)), row=1, col=1)
                fig.add_trace(go.Scatter(x=data["Date"], y=data["BB_L"], name="BB lower",
                                         line=dict(color="rgba(167,139,250,.7)", width=1),
                                         fill="tonexty", fillcolor="rgba(167,139,250,.08)"), row=1, col=1)
            if show_sub:
                fig.add_trace(go.Scatter(x=data["Date"], y=data["RSI"], name="RSI",
                                         line=dict(color=PURPLE, width=1.6)), row=2, col=1)
                fig.add_hline(y=70, line=dict(color=RED, width=1, dash="dash"), row=2, col=1)
                fig.add_hline(y=30, line=dict(color=GREEN, width=1, dash="dash"), row=2, col=1)
                fig.add_trace(go.Bar(
                    x=data["Date"], y=data["MACD_HIST"], name="MACD hist",
                    marker_color=[GREEN if v >= 0 else RED for v in data["MACD_HIST"].fillna(0)],
                    opacity=0.6,
                ), row=3, col=1)
                fig.add_trace(go.Scatter(x=data["Date"], y=data["MACD"], name="MACD",
                                         line=dict(color=BLUE, width=1.4)), row=3, col=1)
                fig.add_trace(go.Scatter(x=data["Date"], y=data["MACD_SIGNAL"], name="Signal",
                                         line=dict(color=YELLOW, width=1.4)), row=3, col=1)
                fig.update_yaxes(title_text="RSI", range=[0, 100], row=2, col=1)
                fig.update_yaxes(title_text="MACD", row=3, col=1)
            style_fig(fig, height=760 if show_sub else 500)
            hide_gaps(fig, interval)
            fig.update_yaxes(tickprefix="$", row=1, col=1)
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Indicators are calculated from historical data for education only — not investment advice.")

        with st.expander("Historical OHLCV data", expanded=False):
            st.dataframe(
                data[["Date", "Open", "High", "Low", "Close", "Volume", "RSI", "MACD"]]
                .sort_values("Date", ascending=False),
                use_container_width=True, hide_index=True,
            )

# ----------------------------- COMPANY NEWS ---------------------------
elif page == "Company News":
    with st.container(border=True):
        panel_title(f"Latest company news", ticker)
        with st.spinner("Fetching company news..."):
            news_text = get_company_news.invoke(ticker)
        st.text(news_text)

# ----------------------------- MARKET NEWS ----------------------------
elif page == "Market News":
    with st.container(border=True):
        panel_title("Market headlines")
        nc1, nc2 = st.columns([3, 1])
        category = nc1.selectbox("News category", ["general", "forex", "crypto", "merger"])
        nc2.write("")
        nc2.write("")
        if nc2.button("Refresh market news", use_container_width=True):
            st.cache_data.clear()
        with st.spinner("Fetching market news..."):
            st.text(get_market_news.invoke(category))

# ----------------------------- RESEARCH TOOLS -------------------------
elif page == "Research Tools":
    with st.container(border=True):
        panel_title("Web research")
        research_query = st.text_input("Research topic", value=f"{ticker} stock outlook and latest developments")
        if st.button("Search with Tavily", type="primary") and research_query.strip():
            with st.spinner("Searching the web..."):
                st.text(web_search.invoke(research_query.strip()))
    with st.container(border=True):
        panel_title("Read a webpage")
        url_input = st.text_input("Article URL", placeholder="https://example.com/article")
        if st.button("Extract article text") and url_input.strip():
            if not url_input.startswith(("http://", "https://")):
                st.error("Enter a valid URL beginning with http:// or https://")
            else:
                with st.spinner("Reading webpage..."):
                    st.text(scrape_url.invoke(url_input.strip()))

st.markdown(
    '<div style="text-align:center;color:#68778d;font-size:11px;padding:22px 0 4px;letter-spacing:.6px">'
    'NIVESHAK AI • DATA MAY BE DELAYED • FOR EDUCATIONAL AND INFORMATIONAL USE ONLY'
    '</div>',
    unsafe_allow_html=True,
)
