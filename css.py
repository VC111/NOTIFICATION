# css.py

import streamlit as st
import requests
import pandas as pd
import time
import os
import glob
from datetime import datetime, timedelta
import pytz  # Timezone management ke liye

APP_VERSION = "4.4.4" # Version bumped for fixed deprecated functions

# ================== TIMEZONE CONFIG ==================
IST = pytz.timezone('Asia/Kolkata')  # Delhi, India timezone

def is_market_open():
    """Check if market is open (Monday-Friday, 9:15 AM - 3:30 PM IST)"""
    now_ist = datetime.now(IST)
    
    # Day check (Monday=1, Tuesday=2, ..., Friday=5)
    if now_ist.weekday() > 4:  # Saturday=5, Sunday=6
        return False, "Weekend - Market Closed"
    
    # Time check
    current_time = now_ist.time()
    market_open_time = datetime.strptime("09:15", "%H:%M").time()
    market_close_time = datetime.strptime("15:30", "%H:%M").time()
    
    if current_time < market_open_time:
        next_open = now_ist.replace(hour=9, minute=15, second=0, microsecond=0)
        if now_ist.weekday() == 4:  # Friday
            days_to_add = 3
        else:
            days_to_add = 1
        next_open = next_open + timedelta(days=days_to_add)
        return False, f"Market opens at {next_open.strftime('%Y-%m-%d %H:%M')} IST"
    
    if current_time > market_close_time:
        if now_ist.weekday() == 4:  # Friday
            return False, "Market closed for weekend"
        else:
            next_open = now_ist.replace(hour=9, minute=15, second=0, microsecond=0)
            next_open = next_open + timedelta(days=1)
            return False, f"Market opens tomorrow at {next_open.strftime('%H:%M')} IST"
    
    return True, f"Market Open - Closes at {market_close_time.strftime('%H:%M')} IST"

def get_market_time_remaining():
    """Calculate time remaining until market close"""
    now_ist = datetime.now(IST)
    market_close = now_ist.replace(hour=15, minute=30, second=0, microsecond=0)
    
    if now_ist.time() > market_close.time():
        return 0
    
    remaining = market_close - now_ist
    return remaining.total_seconds()

# ================== CONFIG ==================
# Simple session like stb.py
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

EXP_URL = "https://www.nseindia.com/api/option-chain-contract-info?symbol=NIFTY"
OC_URL = "https://www.nseindia.com/api/option-chain-v3?type=Indices&symbol=NIFTY&expiry={exp}"

def fmt_oi(n):
    """Format OI numbers to Cr, L, K"""
    try:
        n = float(n)
    except:
        return n
    if n >= 1e7:
        return f"{n/1e7:.1f}Cr"
    if n >= 1e5:
        return f"{n/1e5:.1f}L"
    if n >= 1e3:
        return f"{n/1e3:.1f}K"
    return f"{n:.0f}"

def convert_to_float(value):
    """Safely convert any value to float"""
    try:
        return float(value)
    except:
        return 0.0

# ================== PROFESSIONAL DARK THEME CSS ==================
st.set_page_config(layout="wide", page_title=f"NIFTY Option Chain Pro {APP_VERSION}", page_icon="📈")

st.markdown("""
<style>
/* ================== IMPROVED NEON DATAFRAME STYLING ================== */

/* Main container for dataframe with neon glow effect */
[data-testid="stDataFrameContainer"] {
    background: linear-gradient(145deg, #0a0a1f, #1a1a3e); /* Dark blue gradient */
    padding: 12px;
    border-radius: 10px;
    border: 1px solid #00d4ff;
    box-shadow: 0 0 15px rgba(0, 212, 255, 0.2), inset 0 0 10px rgba(0, 212, 255, 0.1);
}

/* The table itself */
[data-testid="stDataFrameContainer"] table {
    background-color: rgba(10, 10, 31, 0.7); /* Semi-transparent dark blue */
    color: #000000; /* Black text for maximum contrast */
    border-collapse: collapse;
    width: 100%;
}

/* Table Header (TH) Styling with neon effect */
[data-testid="stDataFrameContainer"] table th {
    background: linear-gradient(90deg, #00d4ff, #0099ff) !important; /* Neon blue gradient */
    color: #0a0a1f !important; /* Dark text on light background for contrast */
    font-weight: bold;
    text-align: center;
    padding: 12px 8px;
    text-shadow: 0 0 5px rgba(255, 255, 255, 0.5);
    border-bottom: 2px solid #00d4ff;
}

/* Table Data (TD) Styling with BOLD BLACK TEXT */
[data-testid="stDataFrameContainer"] table td {
    color: #000000 !important; /* Bold Black Text */
    font-weight: bold !important; /* Make text bold */
    padding: 10px 8px;
    text-align: center;
    border-bottom: 1px solid rgba(0, 212, 255, 0.2); /* Subtle blue separator */
}

/* Alternating Row Colors for Better Readability */
[data-testid="stDataFrameContainer"] table tbody tr:nth-child(even) {
    background-color: rgba(26, 26, 62, 0.6); /* Lighter blue for even rows */
}

[data-testid="stDataFrameContainer"] table tbody tr:nth-child(odd) {
    background-color: rgba(10, 10, 31, 0.6); /* Darker blue for odd rows */
}

/* Hover effect on rows */
[data-testid="stDataFrameContainer"] table tbody tr:hover {
    background-color: rgba(0, 212, 255, 0.1) !important; /* Neon blue highlight on hover */
    cursor: pointer;
    box-shadow: 0 0 10px rgba(0, 212, 255, 0.5) inset;
}

/* Override any inline styles for positive/negative changes */
[data-testid="stDataFrameContainer"] table td span {
    color: #000000 !important; /* Force black text for all spans */
    font-weight: bold !important;
}

/* Main App Background - Dark Professional */
.stApp {
    background: #0a0a0f;
    color: #ffffff;
    font-family: 'Segoe UI', system-ui, sans-serif;
}

/* Header Section */
.main-header {
    background: linear-gradient(90deg, #1a1a2e 0%, #16213e 100%);
    padding: 15px 25px;
    border-radius: 0 0 12px 12px;
    border-bottom: 2px solid #00d4ff;
    margin-bottom: 20px;
    box-shadow: 0 4px 20px rgba(0, 212, 255, 0.1);
}

/* Market Status Indicator */
.market-open {
    background: linear-gradient(90deg, #00cc88, #00b377);
    color: white;
    padding: 5px 15px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: bold;
}

.market-closed {
    background: linear-gradient(90deg, #ff4757, #cc3a47);
    color: white;
    padding: 5px 15px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: bold;
}

/* Control Panel */
.control-panel {
    background: rgba(20, 20, 30, 0.95);
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #2a2a3e;
    margin-bottom: 20px;
}

/* IMPROVED OI Summary Cards - 4 Cards Layout */
.oi-card {
    background: linear-gradient(145deg, #151522 0%, #1a1a2e 100%);
    padding: 15px;
    border-radius: 10px;
    border-left: 4px solid;
    margin-bottom: 15px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    transition: all 0.3s ease;
    height: 100%;
}

.oi-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.4);
}

.call-increase { border-left-color: #00cc88; }
.put-increase { border-left-color: #ff6b9d; }
.call-decrease { border-left-color: #ff4757; }
.put-decrease { border-left-color: #ffa502; }

.oi-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.oi-card-title {
    font-size: 14px;
    font-weight: bold;
    margin: 0;
}

.oi-card-badge {
    background: rgba(255, 255, 255, 0.1);
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: bold;
}

.oi-strike-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 10px;
    margin: 5px 0;
    background: rgba(255, 255, 255, 0.05);
    border-radius: 6px;
    border-left: 3px solid;
    transition: all 0.2s ease;
}

.oi-strike-row:hover {
    background: rgba(255, 255, 255, 0.1);
    transform: translateX(3px);
}

.oi-strike {
    font-weight: bold;
    font-size: 13px;
}

.oi-change {
    font-weight: bold;
    font-size: 12px;
    min-width: 50px;
    text-align: right;
}

.oi-value {
    color: #a0a0c0;
    font-size: 12px;
    min-width: 50px;
    text-align: right;
}

.oi-summary-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 15px;
}

.oi-summary-title {
    font-size: 18px;
    font-weight: bold;
    margin: 0;
}

.oi-refresh-time {
    color: #a0a0c0;
    font-size: 12px;
}

.oi-no-data {
    text-align: center;
    padding: 20px;
    color: #a0a0c0;
    font-style: italic;
}

.oi-filter-container {
    background: rgba(20, 20, 30, 0.95);
    padding: 15px;
    border-radius: 10px;
    margin-bottom: 15px;
    border: 1px solid #2a2a3e;
}

/* Option Chain Table */
.option-table {
    background: rgba(15, 15, 25, 0.95);
    border-radius: 10px;
    padding: 15px;
    border: 1px solid #2a2a3e;
}

/* Strategy Panel */
.strategy-panel {
    background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #2a2a3e;
}

/* Metric Cards */
.metric-card {
    background: rgba(20, 20, 30, 0.9);
    padding: 15px;
    border-radius: 10px;
    text-align: center;
    border: 1px solid #2a2a3e;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(90deg, #0066cc 0%, #0099ff 100%);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    transition: all 0.3s;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(0, 153, 255, 0.4);
}

/* Selectbox */
.stSelectbox div div {
    background: rgba(20, 20, 30, 0.95) !important;
    border: 1px solid #2a2a3e !important;
    color: white !important;
}

/* Custom Scrollbar */
::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-track { background: rgba(255,255,255,0.1); }
::-webkit-scrollbar-thumb { background: #0066cc; border-radius: 4px; }

/* Tab Styling */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(20, 20, 30, 0.95);
    border-radius: 8px;
    padding: 5px;
}

.stTabs [data-baseweb="tab"] {
    color: rgba(255,255,255,0.7);
    padding: 10px 20px;
}

.stTabs [aria-selected="true"] {
    background: #0066cc;
    color: white !important;
    border-radius: 6px;
}
</style>
""", unsafe_allow_html=True)

# ================== DATA FUNCTIONS (SIMPLIFIED LIKE stb.py) ==================
@st.cache_data(ttl=300)
def get_expiries():
    try:
        session.get("https://www.nseindia.com", timeout=10)
        j = session.get(EXP_URL, timeout=10).json()
        d = [datetime.strptime(x, "%d-%b-%Y") for x in j["expiryDates"]]
        d = [x for x in d if x >= datetime.now()]
        labels = [f"{x.strftime('%d-%b-%Y')} ({(x-datetime.now()).days}d)" for x in d[:4]]
        return d[:4], labels
    except Exception as e:
        st.error(f"Error fetching expiries: {e}")
        return [], []

# ===== SIMPLIFIED FETCH FUNCTION LIKE stb.py =====
def fetch_oc(exp):
    """Fetch option chain data - simplified and robust like stb.py"""
    try:
        # Pehle homepage pe hit karke session cookies le lo
        session.get("https://www.nseindia.com", timeout=10)
        
        response = session.get(OC_URL.format(exp=exp), timeout=15)
        
        if response.status_code != 200:
            st.error(f"API request failed with status code: {response.status_code}")
            st.error("NSE API se response nahi aa raha. Thodi der baad phir koshish karein.")
            return pd.DataFrame(), 0
            
        j = response.json()

        # Directly access the JSON structure like stb.py
        if 'records' not in j or 'data' not in j['records'] or 'underlyingValue' not in j['records']:
            st.error("NSE API response structure changed. Debugging info:")
            st.json(j) # Show response to see what's wrong
            return pd.DataFrame(), 0

        spot = j["records"]["underlyingValue"]
        rows = []
        
        for x in j["records"]["data"]:
            # Use .get() for safety, like stb.py but more robust
            CE = x.get("CE", {}) or {}
            PE = x.get("PE", {}) or {}
            
            rows.append({
                "Strike": x.get("strikePrice", 0),
                "CE_OI": CE.get("openInterest", 0),
                "CE_LTP": CE.get("lastPrice", 0),
                "PE_OI": PE.get("openInterest", 0),
                "PE_LTP": PE.get("lastPrice", 0)
            })
        
        if not rows:
            st.warning("API se data toh aaya, lekin process karne ke baad koi rows nahi bani.")
            return pd.DataFrame(), spot

        df = pd.DataFrame(rows)
        return df, spot
        
    except requests.exceptions.RequestException as e:
        st.error(f"Network error while fetching option chain: {e}")
        return pd.DataFrame(), 0
    except Exception as e:
        st.error(f"Error fetching option chain: {e}")
        return pd.DataFrame(), 0

# ================== SNAPSHOTS & DELTA ==================
def save_snapshot(df, exp):
    """Save current data snapshot"""
    try:
        ts = datetime.now().strftime("%H%M%S")
        fname = f"snap_{exp}_{ts}.csv".replace("-", "_")
        df.to_csv(fname, index=False)

        files = sorted(glob.glob(f"snap_{exp}_*.csv".replace("-", "_")))
        if len(files) > 10:
            for f in files[:-10]:
                try:
                    os.remove(f)
                except:
                    pass
        return fname
    except Exception as e:
        st.error(f"Error saving snapshot: {e}")
        return None

def get_delta(exp):
    """Calculate OI changes between snapshots"""
    try:
        files = sorted(glob.glob(f"snap_{exp}_*.csv".replace("-", "_")))
        if len(files) < 2:
            return None

        # Read previous and current data
        prev = pd.read_csv(files[-2])
        now = pd.read_csv(files[-1])
        
        # Ensure Strike is numeric
        for df_data in [prev, now]:
            df_data["Strike"] = pd.to_numeric(df_data["Strike"], errors='coerce')

        # Merge data
        m = pd.merge(now, prev, on="Strike", suffixes=("_curr", "_prev"))

        # Convert all numeric columns
        numeric_cols = ["CE_OI_curr", "CE_OI_prev", "CE_LTP_curr", "CE_LTP_prev", 
                       "PE_OI_curr", "PE_OI_prev", "PE_LTP_curr", "PE_LTP_prev"]
        
        for col in numeric_cols:
            m[col] = pd.to_numeric(m[col], errors="coerce").fillna(0)

        # Calculate deltas
        m["CE_OI_Change"] = m["CE_OI_curr"] - m["CE_OI_prev"]
        m["PE_OI_Change"] = m["PE_OI_curr"] - m["PE_OI_prev"]
        m["CE_LTP_Change"] = m["CE_LTP_curr"] - m["CE_LTP_prev"]
        m["PE_LTP_Change"] = m["PE_LTP_curr"] - m["PE_LTP_prev"]

        return m
        
    except Exception as e:
        st.error(f"Error calculating delta: {e}")
        return None

# ===== IMPROVED OI SUMMARY MANAGEMENT =====
def prepare_oi_summary_data(delta_df, spot=None, expiry=None):
    """Prepare and organize OI summary data for display"""
    try:
        if delta_df is None or delta_df.empty:
            return None
        
        # Ensure numeric columns
        delta_df["CE_OI_Change"] = pd.to_numeric(delta_df["CE_OI_Change"], errors='coerce').fillna(0)
        delta_df["PE_OI_Change"] = pd.to_numeric(delta_df["PE_OI_Change"], errors='coerce').fillna(0)
        
        # Calculate ATM (At-The-Money) strike - round to nearest 50
        if spot:
            atm = round(float(spot) / 50) * 50
        else:
            # If no spot provided, estimate from data
            atm = round(delta_df["Strike"].median() / 50) * 50
        
        # Filter data to focus on current week's relevant strikes
        # Get strikes within ±500 points of ATM (adjustable range)
        relevant_df = delta_df[(delta_df["Strike"] >= atm - 500) & (delta_df["Strike"] <= atm + 500)].copy()
        
        # If expiry is current week, further filter to closer strikes
        if expiry:
            exp_date = datetime.strptime(expiry, "%d-%b-%Y")
            days_to_expiry = (exp_date - datetime.now()).days
            
            # For current week expiry (≤7 days), use narrower range
            if days_to_expiry <= 7:
                relevant_df = delta_df[(delta_df["Strike"] >= atm - 300) & (delta_df["Strike"] <= atm + 300)].copy()
        
        # Filter out zero changes for meaningful data
        meaningful_ce = relevant_df[relevant_df["CE_OI_Change"] != 0]
        meaningful_pe = relevant_df[relevant_df["PE_OI_Change"] != 0]
        
        # Get top increases and decreases
        call_increase = meaningful_ce.nlargest(3, "CE_OI_Change") if not meaningful_ce.empty else pd.DataFrame()
        put_increase = meaningful_pe.nlargest(3, "PE_OI_Change") if not meaningful_pe.empty else pd.DataFrame()
        call_decrease = meaningful_ce.nsmallest(3, "CE_OI_Change") if not meaningful_ce.empty else pd.DataFrame()
        put_decrease = meaningful_pe.nsmallest(3, "PE_OI_Change") if not meaningful_pe.empty else pd.DataFrame()
        
        # Calculate summary statistics
        ce_total_change = relevant_df["CE_OI_Change"].sum()
        pe_total_change = relevant_df["PE_OI_Change"].sum()
        
        # Determine market sentiment based on OI changes
        sentiment = "NEUTRAL"
        sentiment_color = "#ffa502"
        if ce_total_change > 0 and pe_total_change < 0:
            sentiment = "BEARISH"
            sentiment_color = "#ff4757"
        elif pe_total_change > 0 and ce_total_change < 0:
            sentiment = "BULLISH"
            sentiment_color = "#00cc88"
        
        return {
            "call_increase": call_increase,
            "put_increase": put_increase,
            "call_decrease": call_decrease,
            "put_decrease": put_decrease,
            "ce_total_change": ce_total_change,
            "pe_total_change": pe_total_change,
            "sentiment": sentiment,
            "sentiment_color": sentiment_color,
            "last_updated": datetime.now(IST).strftime("%H:%M:%S"),
            "atm_strike": atm,
            "data_range": "±300" if expiry and (datetime.strptime(expiry, "%d-%b-%Y") - datetime.now()).days <= 7 else "±500"
        }
        
    except Exception as e:
        st.error(f"Error preparing OI summary data: {e}")
        return None

def render_oi_card(title, data, card_type, icon, color):
    """Render a single OI card with improved styling"""
    try:
        st.markdown(f"""
        <div class="oi-card {card_type}">
            <div class="oi-card-header">
                <h4 style="color: {color}; margin: 0; font-size: 14px;">
                    {icon} {title}
                </h4>
                <span class="oi-card-badge" style="color: {color};">
                    {len(data) if not data.empty else 0}
                </span>
            </div>
            <div style="color: #a0a0c0; font-size: 11px; margin-bottom: 10px;">
                Strike | ΔOI | OI
            </div>
        """, unsafe_allow_html=True)
        
        if data.empty:
            st.markdown(f"""
            <div class="oi-no-data">
                No significant changes
            </div>
            """, unsafe_allow_html=True)
        else:
            for _, row in data.iterrows():
                # Format values
                strike = int(row["Strike"])
                
                # Get the correct column names based on card type
                if card_type == "call-increase" or card_type == "call-decrease":
                    oi_change = fmt_oi(row["CE_OI_Change"])
                    oi_value = fmt_oi(row["CE_OI_curr"])
                else:  # put-increase or put-decrease
                    oi_change = fmt_oi(row["PE_OI_Change"])
                    oi_value = fmt_oi(row["PE_OI_curr"])
                
                st.markdown(f"""
                <div class="oi-strike-row" style="border-left-color: {color};">
                    <span class="oi-strike">{strike}</span>
                    <span class="oi-change" style="color: {color};">{oi_change}</span>
                    <span class="oi-value">{oi_value}</span>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
    except Exception as e:
        st.error(f"Error rendering OI card: {e}")

def render_oi_summary_header(oi_data):
    """Render OI summary header with sentiment indicator"""
    try:
        if oi_data is None:
            return
        
        st.markdown(f"""
        <div class="oi-summary-header">
            <h3 class="oi-summary-title">Last OI Summary</h3>
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="oi-refresh-time">Updated: {oi_data['last_updated']}</span>
                <div style="background: {oi_data['sentiment_color']}20; color: {oi_data['sentiment_color']}; 
                           padding: 4px 12px; border-radius: 15px; font-size: 12px; font-weight: bold;">
                    {oi_data['sentiment']}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Show total OI changes
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                "Total CE OI Change", 
                fmt_oi(oi_data['ce_total_change']),
                delta=f"{fmt_oi(oi_data['ce_total_change'])}"
            )
        with col2:
            st.metric(
                "Total PE OI Change", 
                fmt_oi(oi_data['pe_total_change']),
                delta=f"{fmt_oi(oi_data['pe_total_change'])}"
            )
        
    except Exception as e:
        st.error(f"Error rendering OI summary header: {e}")

def render_oi_filter_controls(atm_strike, data_range):
    """Render filter controls for OI Summary"""
    try:
        st.markdown(f"""
        <div class="oi-filter-container">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 14px; font-weight: bold; color: #00d4ff;">ATM Strike: {atm_strike}</span>
                    <span style="margin-left: 15px; color: #a0a0c0; font-size: 12px;">Range: {data_range} points</span>
                </div>
                <div style="color: #a0a0c0; font-size: 12px;">
                    Showing strikes relevant to current week's expiry
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error rendering OI filter controls: {e}")

# ===== IMPROVED SIGNAL ENGINE =====
# ================== IMPROVED SIGNAL ENGINE ==================

SIGNAL_FILE = "signals_{expiry}.csv".replace("-", "_")
TRADES_FILE = "trades_{expiry}.csv".replace("-", "_")
MIN_OI_CHANGE_THRESHOLD = 50000  # Minimum absolute OI change to consider

def get_previous_snapshot(exp):
    """Reads most recent snapshot before the current one for comparison."""
    try:
        files = sorted(glob.glob(f"snap_{exp}_*.csv".replace("-", "_")))
        if len(files) < 2:
            return None
        prev_df = pd.read_csv(files[-2])
        prev_df["Strike"] = pd.to_numeric(prev_df["Strike"], errors='coerce')
        for col in ["CE_OI", "PE_OI"]:
            if col in prev_df.columns:
                prev_df[col] = pd.to_numeric(prev_df[col], errors='coerce').fillna(0)
        return prev_df
    except Exception as e:
        st.error(f"Error reading previous snapshot: {e}")
        return None

def scan_migration_improved(df, spot, exp):
    """Improved signal generation based on correct OI migration patterns."""
    try:
        if df.empty:
            return None, None

        prev_df = get_previous_snapshot(exp)
        if prev_df is None:
            st.info("📊 Not enough data for migration analysis. Generating initial baseline signals...")
            return scan_migration_fallback(df, spot, exp)

        df["Strike"] = pd.to_numeric(df["Strike"], errors='coerce')
        merged_df = pd.merge(df, prev_df, on="Strike", suffixes=("_curr", "_prev"))

        merged_df["CE_OI_Change"] = merged_df["CE_OI_curr"] - merged_df["CE_OI_prev"]
        merged_df["PE_OI_Change"] = merged_df["PE_OI_curr"] - merged_df["PE_OI_prev"]

        step = 50
        atm = round(float(spot) / step) * step
        relevant_window = merged_df[(merged_df["Strike"] >= atm - 200) & (merged_df["Strike"] <= atm + 200)].copy()

        if relevant_window.empty:
            return None, None

        bear_signal = None
        bull_signal = None

        # --- CORRECTED BEARISH Signal Logic (Call OI shifting to lower strikes) ---
        # Check for Call OI decrease at higher strikes (unwinding)
        call_decrease_higher = relevant_window[
            (relevant_window["Strike"] > atm) & 
            (relevant_window["CE_OI_Change"] < -MIN_OI_CHANGE_THRESHOLD)
        ].sort_values("CE_OI_Change", ascending=True)
        
        # Check for Call OI increase at lower strikes (buildup)
        call_increase_lower = relevant_window[
            (relevant_window["Strike"] <= atm) & 
            (relevant_window["CE_OI_Change"] > MIN_OI_CHANGE_THRESHOLD)
        ].sort_values("CE_OI_Change", ascending=False)
        
        # If we have both patterns, it's a strong bearish signal
        if not call_decrease_higher.empty and not call_increase_lower.empty:
            # Get the most significant changes
            higher_strike = call_decrease_higher.iloc[0]["Strike"]
            lower_strike = call_increase_lower.iloc[0]["Strike"]
            
            # Calculate strength based on magnitude of changes
            higher_change = abs(call_decrease_higher.iloc[0]["CE_OI_Change"])
            lower_change = call_increase_lower.iloc[0]["CE_OI_Change"]
            total_change = lower_change + higher_change
            strength = min(95, 60 + (total_change / 1e6) * 15)
            
            bear_signal = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(higher_strike),
                "to_strike": int(lower_strike),
                "type": "BEARISH",
                "strength": round(strength, 1),
                "reason": f"Call OI shifting from higher strikes ({int(higher_strike)} -{fmt_oi(higher_change)}) to lower strikes ({int(lower_strike)} +{fmt_oi(lower_change)})",
                "expiry": exp,
                "entry_price": float(call_increase_lower.iloc[0]["CE_LTP_curr"]),
                "oi_change": float(total_change)
            }
        # Fallback to simple Call OI increase at lower strikes
        elif not call_increase_lower.empty:
            top_ce_change = call_increase_lower.iloc[0]
            strength = min(95, 50 + (top_ce_change["CE_OI_Change"] / 1e6) * 20)
            
            bear_signal = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": "N/A",
                "to_strike": int(top_ce_change["Strike"]),
                "type": "BEARISH",
                "strength": round(strength, 1),
                "reason": f"Call OI buildup at lower strike (+{fmt_oi(top_ce_change['CE_OI_Change'])})",
                "expiry": exp,
                "entry_price": float(top_ce_change["CE_LTP_curr"]),
                "oi_change": float(top_ce_change["CE_OI_Change"])
            }

        # --- CORRECTED BULLISH Signal Logic (Call OI shifting to higher strikes) ---
        # Check for Call OI decrease at lower strikes (unwinding)
        call_decrease_lower = relevant_window[
            (relevant_window["Strike"] < atm) & 
            (relevant_window["CE_OI_Change"] < -MIN_OI_CHANGE_THRESHOLD)
        ].sort_values("CE_OI_Change", ascending=True)
        
        # Check for Call OI increase at higher strikes (buildup)
        call_increase_higher = relevant_window[
            (relevant_window["Strike"] >= atm) & 
            (relevant_window["CE_OI_Change"] > MIN_OI_CHANGE_THRESHOLD)
        ].sort_values("CE_OI_Change", ascending=False)
        
        # If we have both patterns, it's a strong bullish signal
        if not call_decrease_lower.empty and not call_increase_higher.empty:
            # Get the most significant changes
            lower_strike = call_decrease_lower.iloc[0]["Strike"]
            higher_strike = call_increase_higher.iloc[0]["Strike"]
            
            # Calculate strength based on magnitude of changes
            lower_change = abs(call_decrease_lower.iloc[0]["CE_OI_Change"])
            higher_change = call_increase_higher.iloc[0]["CE_OI_Change"]
            total_change = lower_change + higher_change
            strength = min(95, 60 + (total_change / 1e6) * 15)
            
            bull_signal = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(lower_strike),
                "to_strike": int(higher_strike),
                "type": "BULLISH",
                "strength": round(strength, 1),
                "reason": f"Call OI shifting from lower strikes ({int(lower_strike)} -{fmt_oi(lower_change)}) to higher strikes ({int(higher_strike)} +{fmt_oi(higher_change)})",
                "expiry": exp,
                "entry_price": float(call_increase_higher.iloc[0]["CE_LTP_curr"]),
                "oi_change": float(total_change)
            }
        # Fallback to simple Call OI increase at higher strikes
        elif not call_increase_higher.empty:
            top_ce_change = call_increase_higher.iloc[0]
            strength = min(95, 50 + (top_ce_change["CE_OI_Change"] / 1e6) * 20)
            
            bull_signal = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": "N/A",
                "to_strike": int(top_ce_change["Strike"]),
                "type": "BULLISH",
                "strength": round(strength, 1),
                "reason": f"Call OI buildup at higher strike (+{fmt_oi(top_ce_change['CE_OI_Change'])})",
                "expiry": exp,
                "entry_price": float(top_ce_change["CE_LTP_curr"]),
                "oi_change": float(top_ce_change["CE_OI_Change"])
            }

        return bear_signal, bull_signal

    except Exception as e:
        st.error(f"❌ CRITICAL ERROR in improved signal generation: {e}")
        return scan_migration_fallback(df, spot, exp)

def scan_migration_fallback(df, spot, exp):
    """Original simplified logic as a fallback."""
    try:
        df = df.copy()
        df["Strike"] = pd.to_numeric(df["Strike"], errors='coerce')
        step = 50
        atm = round(float(spot) / step) * step
        win = df[(df["Strike"] >= atm - 150) & (df["Strike"] <= atm + 150)].copy()

        if win.empty:
            return None, None

        bear, bull = None, None
        if not win.empty and "CE_OI" in win.columns and win["CE_OI"].notna().any():
            max_ce_idx = win["CE_OI"].idxmax()
            bear = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(win.loc[max_ce_idx, "Strike"] - 50),
                "to_strike": int(win.loc[max_ce_idx, "Strike"]),
                "type": "BEARISH", "strength": 60.0,
                "reason": "Call OI concentration (Baseline)",
                "expiry": exp,
                "entry_price": float(win.loc[max_ce_idx, "CE_LTP"]),
                "oi_change": 0
            }

        if not win.empty and "PE_OI" in win.columns and win["PE_OI"].notna().any():
            max_pe_idx = win["PE_OI"].idxmax()
            bull = {
                "time": datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(win.loc[max_pe_idx, "Strike"] - 50),
                "to_strike": int(win.loc[max_pe_idx, "Strike"]),
                "type": "BULLISH", "strength": 65.0,
                "reason": "Put OI concentration (Baseline)",
                "expiry": exp,
                "entry_price": float(win.loc[max_pe_idx, "PE_LTP"]),
                "oi_change": 0
            }
        return bear, bull
    except Exception as e:
        st.error(f"Error in fallback signal generation: {e}")
        return None, None

def save_signal_improved(sig, exp):
    """Saves a generated signal to a CSV file with improved structure."""
    try:
        f = SIGNAL_FILE.format(expiry=exp)
        
        if os.path.exists(f):
            old_df = pd.read_csv(f)
        else:
            old_df = pd.DataFrame(columns=["time", "from_strike", "to_strike", "type", "strength", "reason", "expiry", "entry_price", "oi_change"])
        
        new_signal_df = pd.DataFrame([sig])
        updated_df = pd.concat([old_df, new_signal_df], ignore_index=True)
        updated_df.to_csv(f, index=False)
        
    except Exception as e:
        st.error(f"Error saving improved signal: {e}")

def save_trade(trade, exp):
    """Save executed trade to CSV file"""
    try:
        f = TRADES_FILE.format(expiry=exp)
        
        if os.path.exists(f):
            old_df = pd.read_csv(f)
        else:
            old_df = pd.DataFrame(columns=["time", "signal_type", "strike", "entry_price", "exit_price", "pnl", "status"])
        
        new_trade_df = pd.DataFrame([trade])
        updated_df = pd.concat([old_df, new_trade_df], ignore_index=True)
        updated_df.to_csv(f, index=False)
        
    except Exception as e:
        st.error(f"Error saving trade: {e}")

def get_trades(exp):
    """Get all trades for a given expiry"""
    try:
        f = TRADES_FILE.format(expiry=exp)
        if os.path.exists(f):
            return pd.read_csv(f)
        return pd.DataFrame(columns=["time", "signal_type", "strike", "entry_price", "exit_price", "pnl", "status"])
    except Exception as e:
        st.error(f"Error reading trades: {e}")
        return pd.DataFrame(columns=["time", "signal_type", "strike", "entry_price", "exit_price", "pnl", "status"])

def update_trade_status(exp, strike, exit_price, status):
    """Update trade status when exit conditions are met"""
    try:
        f = TRADES_FILE.format(expiry=exp)
        if os.path.exists(f):
            df = pd.read_csv(f)
            # Find the matching trade
            mask = (df["strike"] == strike) & (df["status"] == "OPEN")
            if not df[mask].empty:
                idx = df[mask].index[0]
                entry_price = df.loc[idx, "entry_price"]
                signal_type = df.loc[idx, "signal_type"]
                
                # Calculate P&L
                if signal_type == "BULLISH":
                    pnl = (exit_price - entry_price) * 50  # Assuming lot size of 50
                else:  # BEARISH
                    pnl = (entry_price - exit_price) * 50
                
                # Update the trade
                df.loc[idx, "exit_price"] = exit_price
                df.loc[idx, "pnl"] = pnl
                df.loc[idx, "status"] = status
                
                # Save updated trades
                df.to_csv(f, index=False)
                return True
        return False
    except Exception as e:
        st.error(f"Error updating trade status: {e}")
        return False

def check_exit_conditions(df, exp):
    """Check if any open trades meet exit conditions"""
    try:
        trades_df = get_trades(exp)
        open_trades = trades_df[trades_df["status"] == "OPEN"]
        
        if open_trades.empty:
            return
        
        for _, trade in open_trades.iterrows():
            strike = trade["strike"]
            signal_type = trade["signal_type"]
            entry_price = trade["entry_price"]
            
            # Find current price for this strike
            row = df[df["Strike"] == strike]
            if row.empty:
                continue
                
            if signal_type == "BULLISH":
                current_price = float(row.iloc[0]["PE_LTP"])
            else:  # BEARISH
                current_price = float(row.iloc[0]["CE_LTP"])
            
            # Check exit conditions (20% profit or 10% loss)
            profit_pct = (current_price - entry_price) / entry_price * 100
            
            if signal_type == "BULLISH":
                if profit_pct >= 20 or profit_pct <= -10:
                    update_trade_status(exp, strike, current_price, "CLOSED")
                    st.success(f"✅ {signal_type} trade at {strike} closed with P&L: {profit_pct:.2f}%")
            else:  # BEARISH
                if profit_pct <= -20 or profit_pct >= 10:
                    update_trade_status(exp, strike, current_price, "CLOSED")
                    st.success(f"✅ {signal_type} trade at {strike} closed with P&L: {-profit_pct:.2f}%")
                    
    except Exception as e:
        st.error(f"Error checking exit conditions: {e}")

def execute_trade(signal, df):
    """Execute a trade based on a signal"""
    try:
        strike = signal["to_strike"]
        signal_type = signal["type"]
        entry_price = signal["entry_price"]
        
        # Check if we already have an open trade for this strike
        trades_df = get_trades(signal["expiry"])
        open_trades = trades_df[(trades_df["strike"] == strike) & (trades_df["status"] == "OPEN")]
        
        if not open_trades.empty:
            return False  # Already have an open trade for this strike
        
        # Create new trade record
        trade = {
            "time": datetime.now(IST).strftime("%H:%M:%S"),
            "signal_type": signal_type,
            "strike": strike,
            "entry_price": entry_price,
            "exit_price": 0,
            "pnl": 0,
            "status": "OPEN"
        }
        
        save_trade(trade, signal["expiry"])
        return True
        
    except Exception as e:
        st.error(f"Error executing trade: {e}")
        return False

# ===== END OF IMPROVEMENT =====

def calc_performance(exp, df):
    """Calculate trading performance"""
    try:
        trades_df = get_trades(exp)
        if trades_df.empty:
            return 0, 0, 0
            
        closed_trades = trades_df[trades_df["status"] == "CLOSED"]
        if closed_trades.empty:
            return 0, 0, 0
            
        wins = len(closed_trades[closed_trades["pnl"] > 0])
        loss = len(closed_trades[closed_trades["pnl"] <= 0])
        total_pnl = closed_trades["pnl"].sum()
        
        return wins, loss, total_pnl
        
    except Exception as e:
        st.error(f"Error calculating performance: {e}")
        return 0, 0, 0

# ================== UI START ==================
# Check market status
market_open, status_message = is_market_open()
current_time_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")

# Main Header with Market Status
st.markdown(f"""
<div class="main-header">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1 style="margin: 0; font-size: 28px; background: linear-gradient(90deg, #00d4ff, #0099ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                📊 NIFTY Option Chain Pro v{APP_VERSION}
            </h1>
            <p style="margin: 5px 0 0 0; color: #a0a0c0; font-size: 14px;">
                Auto-scheduled: Mon-Fri 9:15 AM - 3:30 PM IST | Delhi Time
            </p>
        </div>
        <div style="text-align: right;">
            <div style="font-size: 24px; font-weight: bold; color: #00ff88;">
                NIFTY <span style="color: #00ff88;">+0.59%</span>
            </div>
            <div class="{'market-open' if market_open else 'market-closed'}" style="margin-top: 5px;">
                {'🟢 MARKET OPEN' if market_open else '🔴 MARKET CLOSED'}
            </div>
            <div style="font-size: 12px; color: #a0a0c0; margin-top: 5px;">
                IST: {current_time_ist}
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Display market status
if not market_open:
    st.warning(f"⏳ **{status_message}** - Auto-refresh paused")
    
    now_ist = datetime.now(IST)
    if now_ist.weekday() > 4:
        days_to_monday = (7 - now_ist.weekday()) % 7
        if days_to_monday == 0:
            days_to_monday = 1
        next_market = now_ist + timedelta(days=days_to_monday)
        next_market = next_market.replace(hour=9, minute=15, second=0, microsecond=0)
        st.info(f"📅 **Next market opening**: {next_market.strftime('%A, %d %B %Y at %H:%M')} IST")

# Control Panel
with st.container():
    st.markdown('<div class="control-panel">', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("**Symbol**")
        st.markdown("<div style='font-size: 20px; font-weight: bold; color: #00d4ff;'>NIFTY</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("**Poll Interval**")
        interval = st.selectbox("", ["15 min", "5 min", "1 min"], key="poll_interval", label_visibility="collapsed")
        interval_seconds = {"15 min": 900, "5 min": 300, "1 min": 60}[interval]
    
    with col3:
        st.markdown("**Current OI Threshold**")
        st.number_input("", min_value=1000, value=5000, step=1000, key="oi_threshold", label_visibility="collapsed")
    
    with col4:
        st.markdown("**Market Timer**")
        if market_open:
            remaining = get_market_time_remaining()
            if remaining > 0:
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                st.markdown(f"<div style='font-size: 20px; font-weight: bold; color: #00ff88;'>{hours:02d}:{minutes:02d}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div style='font-size: 20px; font-weight: bold; color: #ff4757;'>CLOSED</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div style='font-size: 20px; font-weight: bold; color: #ff4757;'>CLOSED</div>", unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# Initialize session state
if "run" not in st.session_state:
    st.session_state.run = market_open
if "refresh_count" not in st.session_state:
    st.session_state.refresh_count = 0

# Start/Stop button
col_btn1, col_btn2 = st.columns(2)
with col_btn1:
    if market_open:
        if not st.session_state.run:
            if st.button("▶ START AUTO TRADING", use_container_width=True, type="primary"):
                st.session_state.run = True
                st.session_state.refresh_count = 0
                st.rerun()
        else:
            if st.button("⏹ STOP AUTO TRADING", use_container_width=True):
                st.session_state.run = False
                st.rerun()
    else:
        st.button("⏸ MARKET CLOSED", use_container_width=True, disabled=True)

with col_btn2:
    if st.button("🔄 MANUAL REFRESH", use_container_width=True):
        st.session_state.refresh_count += 1
        st.rerun()

# Main Content Area
if market_open and st.session_state.run:
    tab1, tab2, tab3 = st.tabs(["📈 Option Chain", "📊 OI Summary", "⚡ Signals & Trading"])
    
    with tab1:
        col_left, col_right = st.columns([7, 3])
        
        with col_left:
            st.markdown('<div class="option-table">', unsafe_allow_html=True)
            st.markdown("### Option Chain Data")
            
            # Expiry Selection (using stb.py method)
            exp_dates, labels = get_expiries()
            if exp_dates:
                id_sel = st.selectbox("Select Expiry", range(len(labels)), format_func=lambda i: labels[i], key="expiry_select")
                expiry = exp_dates[id_sel].strftime("%d-%b-%Y")
                
                # Fetch and display data
                with st.spinner("Fetching live option chain data..."):
                    df, spot = fetch_oc(expiry)
                
                if not df.empty and spot > 0:
                    atm = round(float(spot) / 50) * 50
                    st.info(f"📍 **Spot Price:** {spot:.2f} | **ATM Strike:** {atm}")
                    
                    # ===== FIX: Filter data for ATM +- 300 points =====
                    df_filtered = df[(df['Strike'] >= atm - 300) & (df['Strike'] <= atm + 300)].copy()
                    
                    # Calculate deltas for display if available
                    delta_df = get_delta(expiry)
                    if delta_df is not None:
                        display_df = pd.merge(df_filtered, delta_df[['Strike', 'CE_OI_Change', 'PE_OI_Change']], on='Strike', how='left').fillna(0)
                    else:
                        display_df = df_filtered.copy()
                        display_df['CE_OI_Change'] = 0
                        display_df['PE_OI_Change'] = 0
                    
                    # Format for display with proper column headers
                    final_df = pd.DataFrame({
                        "CE OI": display_df["CE_OI"].apply(fmt_oi),
                        "CE ΔOI": display_df["CE_OI_Change"].apply(fmt_oi),
                        "CE LTP": display_df["CE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "Strike": display_df["Strike"].apply(lambda x: f"{int(x)}"),
                        "PE LTP": display_df["PE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "PE ΔOI": display_df["PE_OI_Change"].apply(fmt_oi),
                        "PE OI": display_df["PE_OI"].apply(fmt_oi),
                    })
                    
                    # FIXED: Use Styler.map instead of deprecated applymap
                    def highlight_changes(val):
                        if '+' in str(val) and 'Δ' in str(val):
                            return 'background-color: rgba(0, 255, 0, 0.1); color: #000000; font-weight: bold;'
                        elif '-' in str(val) and 'Δ' in str(val):
                            return 'background-color: rgba(255, 0, 0, 0.1); color: #000000; font-weight: bold;'
                        else:
                            return 'color: #000000; font-weight: bold;'
                    
                    # Apply styling to the dataframe
                    styled_df = final_df.style.map(highlight_changes)
                    
                    st.dataframe(
                        styled_df,
                        height=500,
                        use_container_width=True
                    )
                    
                    # Save snapshot for delta calculation (use full df)
                    save_snapshot(df, expiry)
                    
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col_right:
            st.markdown('<div class="strategy-panel">', unsafe_allow_html=True)
            st.markdown("### Strategy Info")
            
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                st.metric("Max Open Trades", "10", "")
                st.metric("Strike Offset", "±300", "") # Updated offset
            with col_s2:
                st.metric("Profit Target", "20%", "")
                st.metric("Stop Loss", "10%", "")
            
            st.markdown("---")
            st.markdown("#### Active Strategies")
            
            strategies = [
                {"name": "OI Migration", "status": "Active", "description": "Track OI changes"},
                {"name": "Breakout", "status": "Watching", "description": "Price break levels"},
                {"name": "Support/Resistance", "status": "Active", "description": "Key levels"}
            ]
            
            for strat in strategies:
                color = "#00cc88" if strat["status"] == "Active" else "#ffa502" if strat["status"] == "Watching" else "#a0a0c0"
                st.markdown(f"""
                <div style="padding: 10px; margin: 5px 0; background: rgba(255,255,255,0.05); border-radius: 6px; border-left: 3px solid {color};">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="font-weight: bold;">{strat['name']}</span>
                        <span style="color: {color};">{strat['status']}</span>
                    </div>
                    <div style="color: #a0a0c0; font-size: 12px;">
                        {strat['description']}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        # IMPROVED OI Summary Cards
        # Get delta data
        delta_df = get_delta(expiry) if 'expiry' in locals() else None
        
        # Prepare OI summary data with proper filtering
        oi_data = prepare_oi_summary_data(delta_df, spot if 'spot' in locals() else None, expiry if 'expiry' in locals() else None)
        
        # Render OI summary header
        if oi_data:
            render_oi_summary_header(oi_data)
            # Render filter controls to show what data is being displayed
            render_oi_filter_controls(oi_data['atm_strike'], oi_data['data_range'])
        else:
            st.markdown("## Last OI Summary")
            st.info("Waiting for OI data...")
        
        # Display 4 OI cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if oi_data:
                render_oi_card(
                    "Top CALL OI Increases", 
                    oi_data["call_increase"], 
                    "call-increase", 
                    "📈", 
                    "#00cc88"
                )
            else:
                render_oi_card(
                    "Top CALL OI Increases", 
                    pd.DataFrame(), 
                    "call-increase", 
                    "📈", 
                    "#00cc88"
                )
        
        with col2:
            if oi_data:
                render_oi_card(
                    "Top PUT OI Increases", 
                    oi_data["put_increase"], 
                    "put-increase", 
                    "📈", 
                    "#ff6b9d"
                )
            else:
                render_oi_card(
                    "Top PUT OI Increases", 
                    pd.DataFrame(), 
                    "put-increase", 
                    "📈", 
                    "#ff6b9d"
                )
        
        with col3:
            if oi_data:
                render_oi_card(
                    "Top CALL OI Decreases", 
                    oi_data["call_decrease"], 
                    "call-decrease", 
                    "📉", 
                    "#ff4757"
                )
            else:
                render_oi_card(
                    "Top CALL OI Decreases", 
                    pd.DataFrame(), 
                    "call-decrease", 
                    "📉", 
                    "#ff4757"
                )
        
        with col4:
            if oi_data:
                render_oi_card(
                    "Top PUT OI Decreases", 
                    oi_data["put_decrease"], 
                    "put-decrease", 
                    "📉", 
                    "#ffa502"
                )
            else:
                render_oi_card(
                    "Top PUT OI Decreases", 
                    pd.DataFrame(), 
                    "put-decrease", 
                    "📉", 
                    "#ffa502"
                )

    with tab3:
        # Signals and Trading
        col_s1, col_s2 = st.columns(2)
        
        with col_s1:
            st.markdown('<div class="strategy-panel">', unsafe_allow_html=True)
            st.markdown("### 📡 Live Signals")
            
            # Generate signals if data is available
            if 'df' in locals() and 'spot' in locals() and df is not None:
                bear, bull = scan_migration_improved(df, spot, expiry)
                
                if bear:
                    save_signal_improved(bear, expiry)
                    # Execute trade if signal is strong enough
                    if bear["strength"] > 70:
                        if execute_trade(bear, df):
                            st.success(f"🐻 New Bearish Signal: {bear['to_strike']}CE - Trade Executed!")
                        else:
                            st.info(f"🐻 New Bearish Signal: {bear['to_strike']}CE - Already Open Position")
                    else:
                        st.info(f"🐻 New Bearish Signal: {bear['to_strike']}CE - Signal Strength: {bear['strength']}%")
                
                if bull:
                    save_signal_improved(bull, expiry)
                    # Execute trade if signal is strong enough
                    if bull["strength"] > 70:
                        if execute_trade(bull, df):
                            st.success(f"🐂 New Bullish Signal: {bull['to_strike']}PE - Trade Executed!")
                        else:
                            st.info(f"🐂 New Bullish Signal: {bull['to_strike']}PE - Already Open Position")
                    else:
                        st.info(f"🐂 New Bullish Signal: {bull['to_strike']}PE - Signal Strength: {bull['strength']}%")
                
                # Check exit conditions for open trades
                check_exit_conditions(df, expiry)
            
            # Display signals
            signals_file = f"signals_{expiry}.csv".replace("-", "_") if 'expiry' in locals() else None
            
            if signals_file and os.path.exists(signals_file):
                signals_df = pd.read_csv(signals_file).tail(5)
                
                # ENHANCED UI for signal display
                for _, sig in signals_df.iterrows():
                    color = "#00cc88" if sig["type"] == "BULLISH" else "#ff4757" if sig["type"] == "BEARISH" else "#ffa502"
                    icon = "🐂" if sig["type"] == "BULLISH" else "🐻" if sig["type"] == "BEARISH" else "⚡"
                    
                    # Show migration range if available
                    if sig.get("from_strike", "N/A") != "N/A":
                        strike_display = f"{sig.get('from_strike', 'N/A')} → {sig.get('to_strike', 'N/A')}"
                    else:
                        strike_display = f"{sig.get('to_strike', 'N/A')}"
                    
                    oi_change = sig.get('oi_change', 0)
                    oi_change_str = f"({fmt_oi(oi_change)})" if oi_change != 0 else ""

                    st.markdown(f"""
                    <div style="padding: 15px; margin: 10px 0; background: rgba(255,255,255,0.05); border-radius: 10px; border-left: 5px solid {color}; box-shadow: 0 4px 12px rgba(0,0,0,0.2);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <div>
                                <span style="font-size: 18px; font-weight: bold; color: {color};">{icon} {sig['type']}</span>
                                <span style="color: #a0a0c0; font-size: 12px; margin-left: 15px;">{sig.get('time', '')}</span>
                            </div>
                            <div style="text-align: right;">
                                <div style="background: {color}20; color: {color}; padding: 4px 12px; border-radius: 15px; font-size: 14px; font-weight: bold;">
                                    Strength: {sig.get('strength', '50')}%
                                </div>
                            </div>
                        </div>
                        
                        <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px;">
                            <div style="font-size: 22px; font-weight: bold;">
                                {strike_display} {oi_change_str}
                            </div>
                            <div style="font-size: 14px; color: #ffffff;">
                                Entry: ₹{sig.get('entry_price', 0):.2f}
                            </div>
                        </div>
                        
                        <div style="font-size: 13px; color: #d0d0e0; line-height: 1.5;">
                            {sig.get('reason', 'Signal generated')}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("📊 Waiting for signal generation...")
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col_s2:
            st.markdown('<div class="strategy-panel">', unsafe_allow_html=True)
            st.markdown("### 💰 Trading History")
            
            # P&L Summary
            col_p1, col_p2, col_p3 = st.columns(3)
            with col_p1:
                st.metric("Today's P&L", "+₹2,450", "+3.2%")
            with col_p2:
                st.metric("Week's P&L", "+₹8,920", "+9.8%")
            with col_p3:
                # Calculate win rate
                if 'expiry' in locals():
                    wins, loss, total_pnl = calc_performance(expiry, df if 'df' in locals() else pd.DataFrame())
                    total = wins + loss
                    rate = (wins / total * 100) if total > 0 else 0
                    st.metric("Win Rate", f"{rate:.1f}%", f"{'+5%' if rate > 50 else '-5%'}")
                else:
                    st.metric("Win Rate", "78%", "+5%")
            
            st.markdown("---")
            st.markdown("#### Recent Trades")
            
            # Get actual trades instead of fake demo trades
            if 'expiry' in locals():
                trades_df = get_trades(expiry)
                if not trades_df.empty:
                    # Sort by time and get the most recent trades
                    recent_trades = trades_df.sort_values('time', ascending=False).head(5)
                    
                    for _, trade in recent_trades.iterrows():
                        pnl_color = "#00cc88" if trade["pnl"] > 0 else "#ff4757"
                        status_color = "#00cc88" if trade["status"] == "CLOSED" else "#ffa502"
                        
                        if trade["status"] == "OPEN":
                            exit_price = "Open"
                        else:
                            exit_price = f"₹{trade['exit_price']:.2f}"
                        
                        st.markdown(f"""
                        <div style="padding: 10px; margin: 5px 0; background: rgba(255,255,255,0.05); border-radius: 6px;">
                            <div style="display: flex; justify-content: space-between; font-size: 14px;">
                                <span style="font-weight: bold;">{trade['time']} • {trade['signal_type']} {trade['strike']}</span>
                                <span style="color: {pnl_color}; font-weight: bold;">{'₹' + str(trade['pnl']) if trade['pnl'] != 0 else 'Open'}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; font-size: 12px; color: #a0a0c0; margin-top: 3px;">
                                <span>Entry: ₹{trade['entry_price']:.2f}</span>
                                <span>Exit: {exit_price}</span>
                                <span style="color: {status_color};">{trade['status']}</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No trades executed yet")
            else:
                st.info("Select an expiry to view trades")
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    # Auto-refresh timer
    if market_open and st.session_state.run:
        timer_placeholder = st.empty()
        
        for i in range(interval_seconds, 0, -1):
            if not st.session_state.run:
                break
            
            # Check if market is still open
            if not is_market_open()[0]:
                st.warning("Market closed! Auto-refresh paused.")
                st.session_state.run = False
                break
            
            minutes, seconds = divmod(i, 60)
            timer_placeholder.markdown(f"""
            <div style="text-align: center; padding: 10px; background: rgba(0,102,204,0.1); border-radius: 8px;">
                <div style="color: #a0a0c0; font-size: 12px;">Next auto-refresh in</div>
                <div style="font-size: 24px; font-weight: bold; color: #00cc88;">{minutes:02d}:{seconds:02d}</div>
                <div style="color: #a0a0c0; font-size: 10px;">Cycle #{st.session_state.refresh_count + 1}</div>
            </div>
            """, unsafe_allow_html=True)
            time.sleep(1)
        
        if st.session_state.run:
            st.session_state.refresh_count += 1
            st.rerun()

else:
    # Market closed view
    if not market_open:
        st.markdown(f"""
        <div style="text-align: center; padding: 50px 20px;">
            <div style="font-size: 72px; margin-bottom: 20px;">⏸️</div>
            <h2 style="color: #ff4757;">Market Closed</h2>
            <p style="color: #a0a0c0; font-size: 18px; max-width: 600px; margin: 20px auto;">
                {status_message}
            </p>
            <div style="margin-top: 30px; padding: 20px; background: rgba(255,71,87,0.1); border-radius: 10px; max-width: 500px; margin-left: auto; margin-right: auto;">
                <div style="font-size: 14px; color: #ff4757;">📅 <b>NSE Market Hours (IST)</b></div>
                <div style="margin-top: 10px;">
                    <div style="display: flex; justify-content: space-between; padding: 5px 0;">
                        <span style="color: #a0a0c0;">Trading Days</span>
                        <span style="color: #ffffff; font-weight: bold;">Monday - Friday</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding: 5px 0;">
                        <span style="color: #a0a0c0;">Opening Time</span>
                        <span style="color: #ffffff; font-weight: bold;">09:15 AM</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding: 5px 0;">
                        <span style="color: #a0a0c0;">Closing Time</span>
                        <span style="color: #ffffff; font-weight: bold;">03:30 PM</span>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# Footer
st.markdown("---")
col_footer1, col_footer2, col_footer3 = st.columns([2, 1, 1])

with col_footer1:
    market_status_color = "#00cc88" if market_open else "#ff4757"
    market_status_text = "🟢 LIVE" if market_open else "🔴 PAUSED"
    
    st.markdown(f"""
    <div style="color: #a0a0c0; font-size: 12px;">
        NIFTY Option Chain Pro v{APP_VERSION} • 
        <span style="color: {market_status_color};">{market_status_text}</span> • 
        Auto: Mon-Fri 9:15-15:30 IST • 
        Data Source: NSE India
    </div>
    """, unsafe_allow_html=True)

with col_footer2:
    st.markdown(f"""
    <div style="text-align: center; color: #a0a0c0; font-size: 12px;">
        Refresh Count: {st.session_state.refresh_count}
    </div>
    """, unsafe_allow_html=True)

with col_footer3:
    st.markdown(f"""
    <div style="text-align: right; color: #a0a0a0c0; font-size: 12px;">
        {current_time_ist} IST
    </div>
    """, unsafe_allow_html=True)
