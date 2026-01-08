import streamlit as st
import requests
import pandas as pd
import time
import os
import glob
from datetime import datetime, timedelta
import pytz

APP_VERSION = "5.0"  # Fully threshold-based signal generation

# ================== TIMEZONE CONFIG ==================
IST = pytz.timezone('Asia/Kolkata')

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
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

EXP_URL = "https://www.nseindia.com/api/option-chain-contract-info?symbol=NIFTY"
OC_URL = "https://www.nseindia.com/api/option-chain-v3?type=Indices&symbol=NIFTY&expiry={exp}"

def fmt_plain(n):
    """Format numbers as plain numbers with commas for thousands"""
    try:
        n = float(n)
        return f"{n:,.0f}"
    except:
        return n

def convert_to_float(value):
    """Safely convert any value to float"""
    try:
        return float(value)
    except:
        return 0.0

# ================== WHATSAPP MOD THEME ==================
st.set_page_config(layout="wide", page_title=f"NIFTY Option Chain Pro {APP_VERSION}", page_icon="📈")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #dcf8c6 0%, #e8f5e9 100%); }
.main-header { background: linear-gradient(90deg, #128C7E 0%, #25D366 100%); padding: 20px; border-radius: 0 0 15px 15px; }
.market-open { background: linear-gradient(90deg, #25D366, #128C7E); color: white; padding: 8px 20px; border-radius: 25px; }
.market-closed { background: linear-gradient(90deg, #FF5252, #FF1744); color: white; padding: 8px 20px; border-radius: 25px; }
.stButton > button { background: linear-gradient(90deg, #FFEB3B 0%, #FFC107 100%); color: #075e54; }
.control-panel { background: rgba(255, 255, 255, 0.95); padding: 20px; border-radius: 15px; border: 2px solid #25D366; }
.oi-card { background: white; padding: 15px; border-radius: 12px; border-left: 5px solid; margin-bottom: 15px; }
.call-increase { border-left-color: #25D366; }
.put-increase { border-left-color: #FF9800; }
.call-decrease { border-left-color: #FF5252; }
.put-decrease { border-left-color: #FFEB3B; }
</style>
""", unsafe_allow_html=True)

# ================== DATA FUNCTIONS ==================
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

def fetch_oc(exp):
    """Fetch option chain data"""
    try:
        session.get("https://www.nseindia.com", timeout=10)
        response = session.get(OC_URL.format(exp=exp), timeout=15)
        
        if response.status_code != 200:
            st.error(f"API request failed with status code: {response.status_code}")
            return pd.DataFrame(), 0
            
        j = response.json()

        if 'records' not in j or 'data' not in j['records'] or 'underlyingValue' not in j['records']:
            return pd.DataFrame(), 0

        spot = j["records"]["underlyingValue"]
        rows = []
        
        for x in j["records"]["data"]:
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
            return pd.DataFrame(), spot

        df = pd.DataFrame(rows)
        return df, spot
        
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

# ================== IMPROVED OI SUMMARY ==================
def prepare_oi_summary_data(delta_df, spot=None, expiry=None):
    """Prepare and organize OI summary data for display"""
    try:
        if delta_df is None or delta_df.empty:
            return None
        
        # Ensure numeric columns
        delta_df["CE_OI_Change"] = pd.to_numeric(delta_df["CE_OI_Change"], errors='coerce').fillna(0)
        delta_df["PE_OI_Change"] = pd.to_numeric(delta_df["PE_OI_Change"], errors='coerce').fillna(0)
        
        # Calculate ATM (At-The-Money) strike
        if spot:
            atm = round(float(spot) / 50) * 50
        else:
            atm = round(delta_df["Strike"].median() / 50) * 50
        
        # Filter data to focus on relevant strikes
        relevant_df = delta_df[(delta_df["Strike"] >= atm - 500) & (delta_df["Strike"] <= atm + 500)].copy()
        
        if expiry:
            exp_date = datetime.strptime(expiry, "%d-%b-%Y")
            days_to_expiry = (exp_date - datetime.now()).days
            
            if days_to_expiry <= 7:
                relevant_df = delta_df[(delta_df["Strike"] >= atm - 300) & (delta_df["Strike"] <= atm + 300)].copy()
        
        # Filter out zero changes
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
        
        # Determine market sentiment
        sentiment = "NEUTRAL"
        sentiment_color = "#FFEB3B"
        if ce_total_change > 0 and pe_total_change < 0:
            sentiment = "BEARISH"
            sentiment_color = "#FF5252"
        elif pe_total_change > 0 and ce_total_change < 0:
            sentiment = "BULLISH"
            sentiment_color = "#25D366"
        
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

# ================== CORRECTED SIGNAL GENERATION ==================
def generate_signals_threshold_based(delta_df, df, OI_THRESHOLD, expiry, spot, MIN_STRENGTH=70):
    """
    ✅ CORRECTED: Fully threshold-based signal generation
    Strength = 50% base + (|ΔOI| / |OI_THRESHOLD|) × 45
    """
    try:
        if delta_df is None or delta_df.empty:
            return []
        
        signals = []
        
        # Calculate ATM strike
        atm = round(float(spot) / 50) * 50
        
        # Focus on strikes around ATM (±300)
        relevant_delta = delta_df[
            (delta_df["Strike"] >= atm - 300) & 
            (delta_df["Strike"] <= atm + 300)
        ].copy()
        
        if relevant_delta.empty:
            return []
        
        # Show threshold info
        st.info(f"**📊 Signal Generation Parameters:**")
        st.info(f"- Threshold: {fmt_plain(OI_THRESHOLD)}")
        st.info(f"- Min Strength: {MIN_STRENGTH}%")
        st.info(f"- Formula: Strength = 50% + (|ΔOI| / |Threshold|) × 45")
        
        for _, row in relevant_delta.iterrows():
            strike = int(row["Strike"])
            pe_oi_change = convert_to_float(row["PE_OI_Change"])
            ce_oi_change = convert_to_float(row["CE_OI_Change"])
            
            # ========== CORRECTED THRESHOLD LOGIC ==========
            # 1. PUT OI UNWINDING (PE_OI_Change <= OI_THRESHOLD)
            if pe_oi_change <= OI_THRESHOLD:
                # ✅ CORRECTED STRENGTH CALCULATION
                base_strength = 50
                if OI_THRESHOLD != 0:
                    # Calculate ratio of OI change to threshold
                    ratio = abs(pe_oi_change) / abs(OI_THRESHOLD)
                    strength_factor = ratio * 45
                    strength = min(95, base_strength + strength_factor)
                else:
                    strength = base_strength
                
                # Only generate signal if strength meets minimum
                if strength >= MIN_STRENGTH:
                    buy_strike = strike - 200
                    
                    # Find the target strike in current data
                    target_row = df[df["Strike"] == buy_strike]
                    if not target_row.empty:
                        entry_price = convert_to_float(target_row.iloc[0]["PE_LTP"])
                        
                        signal = {
                            "time": datetime.now(IST).strftime("%H:%M:%S"),
                            "strike": strike,
                            "buy_strike": buy_strike,
                            "type": "BUY PE",
                            "strength": round(strength, 1),
                            "reason": f"PUT OI unwinding at {strike} (ΔOI: {fmt_plain(pe_oi_change)})",
                            "expiry": expiry,
                            "entry_price": entry_price,
                            "oi_change": pe_oi_change,
                            "threshold_used": OI_THRESHOLD,
                            "strength_calc": f"50% + ({abs(pe_oi_change):,.0f}/{abs(OI_THRESHOLD):,.0f})×45 = {strength:.1f}%"
                        }
                        signals.append(signal)
            
            # 2. CALL OI UNWINDING (CE_OI_Change <= OI_THRESHOLD)
            if ce_oi_change <= OI_THRESHOLD:
                # ✅ CORRECTED STRENGTH CALCULATION
                base_strength = 50
                if OI_THRESHOLD != 0:
                    # Calculate ratio of OI change to threshold
                    ratio = abs(ce_oi_change) / abs(OI_THRESHOLD)
                    strength_factor = ratio * 45
                    strength = min(95, base_strength + strength_factor)
                else:
                    strength = base_strength
                
                # Only generate signal if strength meets minimum
                if strength >= MIN_STRENGTH:
                    buy_strike = strike + 200
                    
                    # Find the target strike in current data
                    target_row = df[df["Strike"] == buy_strike]
                    if not target_row.empty:
                        entry_price = convert_to_float(target_row.iloc[0]["CE_LTP"])
                        
                        signal = {
                            "time": datetime.now(IST).strftime("%H:%M:%S"),
                            "strike": strike,
                            "buy_strike": buy_strike,
                            "type": "BUY CE",
                            "strength": round(strength, 1),
                            "reason": f"CALL OI unwinding at {strike} (ΔOI: {fmt_plain(ce_oi_change)})",
                            "expiry": expiry,
                            "entry_price": entry_price,
                            "oi_change": ce_oi_change,
                            "threshold_used": OI_THRESHOLD,
                            "strength_calc": f"50% + ({abs(ce_oi_change):,.0f}/{abs(OI_THRESHOLD):,.0f})×45 = {strength:.1f}%"
                        }
                        signals.append(signal)
        
        # Sort signals by strength (highest first)
        signals.sort(key=lambda x: x["strength"], reverse=True)
        
        return signals[:5]  # Return top 5 signals
        
    except Exception as e:
        st.error(f"Error in signal generation: {e}")
        return []

# ================== TRADING FUNCTIONS ==================
SIGNAL_FILE = "signals_{expiry}.csv".replace("-", "_")
TRADES_FILE = "trades_{expiry}.csv".replace("-", "_")

def save_signal(signal, exp):
    """Save generated signal to CSV file"""
    try:
        f = SIGNAL_FILE.format(expiry=exp)
        
        if os.path.exists(f):
            old_df = pd.read_csv(f)
        else:
            old_df = pd.DataFrame(columns=[
                "time", "strike", "buy_strike", "type", "strength", 
                "reason", "expiry", "entry_price", "oi_change", "threshold_used", "strength_calc"
            ])
        
        new_signal_df = pd.DataFrame([signal])
        updated_df = pd.concat([old_df, new_signal_df], ignore_index=True)
        updated_df.to_csv(f, index=False)
        
    except Exception as e:
        st.error(f"Error saving signal: {e}")

def execute_trade(signal, df):
    """Execute a trade based on a signal"""
    try:
        strike = signal["buy_strike"]
        signal_type = signal["type"]
        
        # Initialize trades in session state
        if 'trades' not in st.session_state:
            st.session_state.trades = []
        
        # Check if we already have an open trade for this strike
        for trade in st.session_state.trades:
            if (trade["buy_strike"] == strike and 
                trade["status"] == "OPEN" and 
                trade["signal_type"] == signal_type):
                return False  # Already have an open trade
        
        # Create new trade record
        trade = {
            "time": datetime.now(IST).strftime("%H:%M:%S"),
            "signal_type": signal_type,
            "strike": signal["strike"],
            "buy_strike": strike,
            "entry_price": signal["entry_price"],
            "exit_price": 0,
            "pnl": 0,
            "status": "OPEN",
            "highest_price": signal["entry_price"],
            "trailing_stop": signal["entry_price"],
            "profit_pct": 0
        }
        
        st.session_state.trades.append(trade)
        return True
        
    except Exception as e:
        st.error(f"Error executing trade: {e}")
        return False

def check_exit_conditions(df, exp, OI_THRESHOLD):
    """Check if any open trades meet exit conditions"""
    try:
        if 'trades' not in st.session_state:
            return
        
        open_trades = [t for t in st.session_state.trades if t["status"] == "OPEN"]
        
        if not open_trades:
            return
        
        for trade in open_trades:
            strike = trade["buy_strike"]
            signal_type = trade["signal_type"]
            
            # Find current price for this strike
            row = df[df["Strike"] == strike]
            if row.empty:
                continue
            
            # Get current price based on signal type
            if signal_type == "BUY PE":
                current_price = convert_to_float(row.iloc[0]["PE_LTP"])
            else:  # BUY CE
                current_price = convert_to_float(row.iloc[0]["CE_LTP"])
            
            entry_price = trade["entry_price"]
            
            # Update trailing stop loss
            profit_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Update highest price if current price is higher
            if current_price > trade["highest_price"]:
                trade["highest_price"] = current_price
            
            # Calculate trailing stop based on profit levels
            if profit_pct >= 45:
                new_trailing_stop = entry_price * 1.30
            elif profit_pct >= 30:
                new_trailing_stop = entry_price * 1.15
            elif profit_pct >= 15:
                new_trailing_stop = entry_price
            else:
                new_trailing_stop = entry_price
            
            # Update trailing stop if new one is higher
            if new_trailing_stop > trade["trailing_stop"]:
                trade["trailing_stop"] = new_trailing_stop
            
            # Check exit conditions
            exit_trade = False
            exit_reason = ""
            
            # Condition 1: Profit target reached (50%)
            if profit_pct >= 50:
                exit_trade = True
                exit_reason = f"🎯 Target Hit: {profit_pct:.1f}% profit"
            
            # Condition 2: Trailing stop loss hit
            elif current_price <= trade["trailing_stop"]:
                exit_trade = True
                exit_reason = f"🛑 Trailing Stop: Price {current_price:.2f} ≤ Stop {trade['trailing_stop']:.2f}"
            
            if exit_trade:
                # Calculate P&L
                pnl = (current_price - entry_price) * 50  # Assuming lot size of 50
                
                # Update trade status
                trade["exit_price"] = current_price
                trade["pnl"] = pnl
                trade["status"] = "CLOSED"
                trade["profit_pct"] = profit_pct
                
                st.success(f"✅ {signal_type} trade at {strike} closed: {exit_reason}")
            else:
                trade["profit_pct"] = profit_pct
                
                # Show trailing stop update if changed
                if new_trailing_stop > trade.get("prev_trailing_stop", entry_price):
                    st.info(f"📈 {signal_type} at {strike}: Trailing stop updated to ₹{trade['trailing_stop']:.2f} (Profit: {profit_pct:.1f}%)")
                    trade["prev_trailing_stop"] = trade["trailing_stop"]
        
    except Exception as e:
        st.error(f"Error checking exit conditions: {e}")

def calc_performance():
    """Calculate trading performance"""
    try:
        if 'trades' not in st.session_state:
            return 0, 0, 0
            
        closed_trades = [t for t in st.session_state.trades if t["status"] == "CLOSED"]
        if not closed_trades:
            return 0, 0, 0
            
        wins = len([t for t in closed_trades if t["pnl"] > 0])
        loss = len([t for t in closed_trades if t["pnl"] <= 0])
        total_pnl = sum(t["pnl"] for t in closed_trades)
        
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
            <h1 style="margin: 0; font-size: 32px; font-weight: 900; color: white;">
                📊 NIFTY Option Chain Pro v{APP_VERSION}
            </h1>
            <p style="margin: 8px 0 0 0; color: #ffffff; font-size: 16px; font-weight: 700;">
                🕐 Auto-scheduled: Mon-Fri 9:15 AM - 3:30 PM IST
            </p>
        </div>
        <div style="text-align: right;">
            <div class="{'market-open' if market_open else 'market-closed'}" style="margin-top: 10px;">
                {'🟢 MARKET OPEN' if market_open else '🔴 MARKET CLOSED'}
            </div>
            <div style="font-size: 14px; color: #ffffff; margin-top: 8px; font-weight: 700;">
                ⏰ IST: {current_time_ist}
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Display market status
if not market_open:
    st.warning(f"⏳ **{status_message}** - Auto-refresh paused")

# Control Panel
with st.container():
    st.markdown('<div class="control-panel">', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("**📈 Symbol**")
        st.markdown("<div style='font-size: 24px; font-weight: 900; color: #25D366;'>NIFTY</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("**🔄 Poll Interval**")
        interval = st.selectbox(
            "Poll Interval",
            ["15 min", "5 min", "1 min"], 
            key="poll_interval", 
            label_visibility="collapsed"
        )
        interval_seconds = {"15 min": 900, "5 min": 300, "1 min": 60}[interval]
    
    with col3:
        st.markdown("**📊 OI Threshold**")
        OI_THRESHOLD = st.number_input(
            "OI Threshold",
            min_value=-1000000, 
            max_value=0, 
            value=-50000, 
            step=1000, 
            key="oi_threshold", 
            label_visibility="collapsed"
        )
        st.caption(f"Signal when ΔOI ≤ {fmt_plain(OI_THRESHOLD)}")
    
    with col4:
        st.markdown("**🎯 Min Strength**")
        MIN_STRENGTH = st.slider(
            "Min Strength for Trade",
            min_value=50, 
            max_value=95, 
            value=70, 
            step=5,
            key="min_strength",
            label_visibility="collapsed"
        )
        st.caption(f"Trade when strength ≥ {MIN_STRENGTH}%")
    
    st.markdown('</div>', unsafe_allow_html=True)

# Initialize session state
if "run" not in st.session_state:
    st.session_state.run = market_open
if "refresh_count" not in st.session_state:
    st.session_state.refresh_count = 0
if "trades" not in st.session_state:
    st.session_state.trades = []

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
            st.markdown("### 📊 Option Chain Data")
            
            # Expiry Selection
            exp_dates, labels = get_expiries()
            if exp_dates:
                id_sel = st.selectbox(
                    "📅 Select Expiry", 
                    range(len(labels)), 
                    format_func=lambda i: labels[i], 
                    key="expiry_select"
                )
                expiry = exp_dates[id_sel].strftime("%d-%b-%Y")
                
                # Fetch and display data
                with st.spinner("🔄 Fetching live option chain data..."):
                    df, spot = fetch_oc(expiry)
                
                if not df.empty and spot > 0:
                    atm = round(float(spot) / 50) * 50
                    st.success(f"📍 **Spot Price:** {spot:.2f} | **ATM Strike:** {atm}")
                    
                    # Filter data for ATM ±300
                    df_filtered = df[(df['Strike'] >= atm - 300) & (df['Strike'] <= atm + 300)].copy()
                    
                    # Calculate deltas for display if available
                    delta_df = get_delta(expiry)
                    if delta_df is not None:
                        display_df = pd.merge(df_filtered, delta_df[['Strike', 'CE_OI_Change', 'PE_OI_Change']], on='Strike', how='left').fillna(0)
                    else:
                        display_df = df_filtered.copy()
                        display_df['CE_OI_Change'] = 0
                        display_df['PE_OI_Change'] = 0
                    
                    # Format for display
                    final_df = pd.DataFrame({
                        "CE OI": display_df["CE_OI"].apply(fmt_plain),
                        "CE ΔOI": display_df["CE_OI_Change"].apply(fmt_plain),
                        "CE LTP": display_df["CE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "Strike": display_df["Strike"].apply(lambda x: f"{int(x)}"),
                        "PE LTP": display_df["PE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "PE ΔOI": display_df["PE_OI_Change"].apply(fmt_plain),
                        "PE OI": display_df["PE_OI"].apply(fmt_plain),
                    })
                    
                    st.dataframe(final_df, height=600, use_container_width=True)
                    
                    # Save snapshot for delta calculation
                    save_snapshot(df, expiry)
        
        with col_right:
            st.markdown("### ⚡ Strategy Info")
            
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                st.metric("📊 Max Open Trades", "10", "")
                st.metric("📍 Strike Offset", "±200", "")
            with col_s2:
                st.metric("🎯 Profit Target", "50%", "")
                st.metric("🛑 Trailing Stop", "15% steps", "")
    
    with tab2:
        # OI Summary
        if 'expiry' in locals() and 'spot' in locals():
            delta_df = get_delta(expiry)
            oi_data = prepare_oi_summary_data(delta_df, spot, expiry)
            
            if oi_data:
                # Display sentiment
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("📈 Total CE OI Change", fmt_plain(oi_data['ce_total_change']))
                with col2:
                    st.metric("📉 Total PE OI Change", fmt_plain(oi_data['pe_total_change']))
                with col3:
                    st.metric("📊 Market Sentiment", oi_data['sentiment'], delta="", delta_color="off")
                
                # Display OI cards
                st.markdown("### 📊 Top OI Changes")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.markdown('<div class="oi-card call-increase">', unsafe_allow_html=True)
                    st.markdown("**📈 Top CALL OI Increases**")
                    if not oi_data["call_increase"].empty:
                        for _, row in oi_data["call_increase"].iterrows():
                            st.markdown(f"{int(row['Strike'])} | {fmt_plain(row['CE_OI_Change'])}")
                    else:
                        st.markdown("No data")
                    st.markdown('</div>', unsafe_allow_html=True)
                
                with col2:
                    st.markdown('<div class="oi-card put-increase">', unsafe_allow_html=True)
                    st.markdown("**📈 Top PUT OI Increases**")
                    if not oi_data["put_increase"].empty:
                        for _, row in oi_data["put_increase"].iterrows():
                            st.markdown(f"{int(row['Strike'])} | {fmt_plain(row['PE_OI_Change'])}")
                    else:
                        st.markdown("No data")
                    st.markdown('</div>', unsafe_allow_html=True)
                
                with col3:
                    st.markdown('<div class="oi-card call-decrease">', unsafe_allow_html=True)
                    st.markdown("**📉 Top CALL OI Decreases**")
                    if not oi_data["call_decrease"].empty:
                        for _, row in oi_data["call_decrease"].iterrows():
                            st.markdown(f"{int(row['Strike'])} | {fmt_plain(row['CE_OI_Change'])}")
                    else:
                        st.markdown("No data")
                    st.markdown('</div>', unsafe_allow_html=True)
                
                with col4:
                    st.markdown('<div class="oi-card put-decrease">', unsafe_allow_html=True)
                    st.markdown("**📉 Top PUT OI Decreases**")
                    if not oi_data["put_decrease"].empty:
                        for _, row in oi_data["put_decrease"].iterrows():
                            st.markdown(f"{int(row['Strike'])} | {fmt_plain(row['PE_OI_Change'])}")
                    else:
                        st.markdown("No data")
                    st.markdown('</div>', unsafe_allow_html=True)
    
    with tab3:
        # Signals and Trading
        col_s1, col_s2 = st.columns(2)
        
        with col_s1:
            st.markdown("### 📡 Live Signals")
            
            # Generate signals if data is available
            if 'df' in locals() and 'spot' in locals() and df is not None and 'expiry' in locals():
                delta_df = get_delta(expiry)
                if delta_df is not None:
                    # ✅ USE CORRECTED FUNCTION
                    signals = generate_signals_threshold_based(delta_df, df, OI_THRESHOLD, expiry, spot, MIN_STRENGTH)
                    
                    if signals:
                        for signal in signals:
                            # Save signal
                            save_signal(signal, expiry)
                            
                            # Display signal
                            color = "#25D366" if signal["type"] == "BUY CE" else "#FF5252"
                            
                            st.markdown(f"""
                            <div style="padding: 15px; margin: 10px 0; border-radius: 10px; border-left: 5px solid {color}; background: white;">
                                <div style="display: flex; justify-content: space-between;">
                                    <div>
                                        <span style="font-size: 18px; font-weight: 900; color: {color};">
                                            {signal['type']} at {signal['buy_strike']}
                                        </span>
                                        <div style="color: #666; font-size: 12px; margin-top: 5px;">
                                            Strength: {signal['strength']}%
                                        </div>
                                    </div>
                                    <div style="color: #25D366; font-weight: 900;">
                                        {signal['strength']}%
                                    </div>
                                </div>
                                <div style="margin-top: 10px; font-size: 14px;">
                                    <div>📊 {signal['reason']}</div>
                                    <div>💰 Entry: ₹{signal['entry_price']:.2f}</div>
                                    <div>🧮 {signal['strength_calc']}</div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Execute trade if strong enough
                            if signal["strength"] >= MIN_STRENGTH:
                                if execute_trade(signal, df):
                                    st.success(f"✅ Trade Executed: {signal['type']} at {signal['buy_strike']}")
                    
                    # Check exit conditions for open trades
                    check_exit_conditions(df, expiry, OI_THRESHOLD)
        
        with col_s2:
            st.markdown("### 💰 Trading History")
            
            # P&L Summary
            col_p1, col_p2, col_p3 = st.columns(3)
            wins, loss, total_pnl = calc_performance()
            total = wins + loss
            rate = (wins / total * 100) if total > 0 else 0
            
            with col_p1:
                st.metric("📊 Total P&L", f"₹{total_pnl:,.2f}")
            with col_p2:
                st.metric("📈 Total Trades", f"{total}")
            with col_p3:
                st.metric("🎯 Win Rate", f"{rate:.1f}%")
            
            st.markdown("---")
            st.markdown("#### 📝 Recent Trades")
            
            # Display trades
            if 'trades' in st.session_state and st.session_state.trades:
                recent_trades = sorted(st.session_state.trades, key=lambda x: x.get('time', ''), reverse=True)[:5]
                
                for trade in recent_trades:
                    pnl_color = "#25D366" if trade.get("pnl", 0) > 0 else "#FF5252"
                    status_color = "#25D366" if trade.get("status") == "CLOSED" else "#FFEB3B"
                    
                    if trade.get("status") == "OPEN":
                        exit_price = "Open"
                        pnl_display = "Open"
                    else:
                        exit_price = f"₹{trade.get('exit_price', 0):.2f}"
                        pnl_display = f"₹{trade.get('pnl', 0):.2f}"
                    
                    st.markdown(f"""
                    <div style="padding: 10px; margin: 5px 0; background: white; border-radius: 8px; border: 1px solid #e0e0e0;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-weight: 700;">{trade.get('time', '')} • {trade.get('signal_type', '')} {trade.get('buy_strike', '')}</span>
                            <span style="color: {pnl_color}; font-weight: 900;">{pnl_display}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; font-size: 12px; color: #666;">
                            <span>Entry: ₹{trade.get('entry_price', 0):.2f}</span>
                            <span>Exit: {exit_price}</span>
                            <span style="color: {status_color};">{trade.get('status', '')}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("📭 No trades executed yet")
    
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
            <div style="text-align: center; padding: 10px; background: #25D366; border-radius: 10px; color: white;">
                <div>Next refresh in</div>
                <div style="font-size: 24px; font-weight: 900;">{minutes:02d}:{seconds:02d}</div>
                <div>Cycle #{st.session_state.refresh_count + 1}</div>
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
        <div style="text-align: center; padding: 40px;">
            <div style="font-size: 72px;">⏸️</div>
            <h2 style="color: #FF5252;">Market Closed</h2>
            <p style="color: #128C7E; font-size: 18px;">
                {status_message}
            </p>
        </div>
        """, unsafe_allow_html=True)

# Footer
st.markdown("---")
col_footer1, col_footer2, col_footer3 = st.columns([2, 1, 1])

with col_footer1:
    market_status_color = "#25D366" if market_open else "#FF5252"
    market_status_text = "🟢 LIVE" if market_open else "🔴 PAUSED"
    
    st.markdown(f"""
    <div style="color: #128C7E; font-size: 14px; font-weight: 700;">
        📊 NIFTY Option Chain Pro v{APP_VERSION} • 
        <span style="color: {market_status_color}; font-weight: 900;">{market_status_text}</span> • 
        🕐 Auto: Mon-Fri 9:15-15:30 IST
    </div>
    """, unsafe_allow_html=True)

with col_footer2:
    st.markdown(f"""
    <div style="text-align: center; color: #128C7E; font-size: 14px; font-weight: 700;">
        🔄 Refresh Count: {st.session_state.refresh_count}
    </div>
    """, unsafe_allow_html=True)

with col_footer3:
    st.markdown(f"""
    <div style="text-align: right; color: #128C7E; font-size: 14px; font-weight: 700;">
        ⏰ {current_time_ist} IST
    </div>
    """, unsafe_allow_html=True)
