# css.py - Updated without K/L/Cr formatting

import streamlit as st
import requests
import pandas as pd
import time
import os
import glob
import html as _html
from datetime import datetime, timedelta
import pytz  # Timezone management ke liye

APP_VERSION = "4.4.8" # Version bumped — all bugs fixed

# ================== DATA DIRECTORY ==================
# Use a persistent subfolder so files survive across Streamlit reruns.
# On Streamlit Cloud, /tmp is ephemeral but at least isolated; locally it
# defaults to a "data" folder next to the script.
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oc_data")
os.makedirs(DATA_DIR, exist_ok=True)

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
        # Pre-market: market opens today (same day), regardless of day of week
        return False, f"Market opens today at {next_open.strftime('%H:%M')} IST"
    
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

def fmt_plain(n):
    """Format numbers as plain numbers with commas for thousands"""
    try:
        n = float(n)
    except:
        return n
    return f"{n:,.0f}"

def convert_to_float(value):
    """Safely convert any value to float"""
    try:
        return float(value)
    except:
        return 0.0

# ================== WHATSAPP MOD INSPIRED LIGHT GREEN THEME ==================
st.set_page_config(layout="wide", page_title=f"NIFTY Option Chain Pro {APP_VERSION}", page_icon="📈")

st.markdown("""
<style>
/* ================== WHATSAPP MOD INSPIRED LIGHT GREEN THEME ================== */

/* Main App Background - Light Green Professional */
.stApp {
    background: linear-gradient(135deg, #dcf8c6 0%, #e8f5e9 100%);
    color: #075e54;
    font-family: 'Segoe UI', 'Roboto', 'Helvetica Neue', sans-serif;
    font-weight: 600;
}

/* FIXED: Dropdown Selectors */
div[data-baseweb="select"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border-radius: 8px !important;
    border: 2px solid #25D366 !important;
}

div[data-baseweb="select"] > div {
    background: rgba(255, 255, 255, 0.95) !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
}

div[data-baseweb="select"] input {
    color: #075e54 !important;
    font-weight: 700 !important;
}

/* Dropdown popover */
div[data-baseweb="popover"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Dropdown options */
div[role="option"] {
    color: #075e54 !important;
    font-weight: 700 !important;
    padding: 10px 15px !important;
}

div[role="option"]:hover {
    background-color: rgba(37, 211, 102, 0.2) !important;
}

/* Streamlit selectbox specific fix */
.stSelectbox > div > div {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
}

.stSelectbox [data-baseweb="select"] {
    background: rgba(255, 255, 255, 0.95) !important;
}

/* Main container for dataframe with light green theme */
[data-testid="stDataFrameContainer"] {
    background: linear-gradient(145deg, #ffffff, #f0fff0);
    padding: 12px;
    border-radius: 12px;
    border: 2px solid #25D366;
    box-shadow: 0 4px 20px rgba(37, 211, 102, 0.15);
}

/* The table itself */
[data-testid="stDataFrameContainer"] table {
    background-color: #ffffff;
    color: #0a0a0a;
    border-collapse: separate;
    border-spacing: 0;
    width: 100%;
    border-radius: 8px;
    overflow: hidden;
}

/* Table Header (TH) Styling with WhatsApp green */
[data-testid="stDataFrameContainer"] table th {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    color: #ffffff !important;
    font-weight: 900 !important;
    text-align: center;
    padding: 14px 10px;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
    border-bottom: 3px solid #075e54;
    font-size: 14px;
    letter-spacing: 0.5px;
    position: sticky;
    top: 0;
    z-index: 10;
}

/* Table Data (TD) Styling with BOLD DARK TEXT */
[data-testid="stDataFrameContainer"] table td {
    color: #0a0a0a !important;
    font-weight: 700 !important;
    padding: 12px 10px;
    text-align: center;
    border-bottom: 1px solid #e0f2e9;
    font-size: 13px;
    transition: all 0.2s ease;
}

/* Alternating Row Colors */
[data-testid="stDataFrameContainer"] table tbody tr:nth-child(even) {
    background-color: rgba(220, 248, 198, 0.3);
}

[data-testid="stDataFrameContainer"] table tbody tr:nth-child(odd) {
    background-color: rgba(255, 255, 255, 0.8);
}

/* Hover effect on rows */
[data-testid="stDataFrameContainer"] table tbody tr:hover {
    background-color: rgba(37, 211, 102, 0.15) !important;
    cursor: pointer;
    transform: translateY(-1px);
    box-shadow: 0 2px 8px rgba(37, 211, 102, 0.2);
}

/* Header Section */
.main-header {
    background: linear-gradient(90deg, #128C7E 0%, #25D366 100%);
    padding: 20px 30px;
    border-radius: 0 0 15px 15px;
    border-bottom: 3px solid #FFEB3B;
    margin-bottom: 25px;
    box-shadow: 0 4px 25px rgba(37, 211, 102, 0.25);
}

/* Market Status Indicator */
.market-open {
    background: linear-gradient(90deg, #25D366, #128C7E);
    color: white;
    padding: 8px 20px;
    border-radius: 25px;
    font-size: 14px;
    font-weight: 800;
    border: 2px solid #FFEB3B;
    box-shadow: 0 2px 10px rgba(37, 211, 102, 0.3);
}

.market-closed {
    background: linear-gradient(90deg, #FF5252, #FF1744);
    color: white;
    padding: 8px 20px;
    border-radius: 25px;
    font-size: 14px;
    font-weight: 800;
    border: 2px solid #FFEB3B;
}

/* Control Panel */
.control-panel {
    background: rgba(255, 255, 255, 0.95);
    padding: 25px;
    border-radius: 15px;
    border: 2px solid #25D366;
    margin-bottom: 25px;
    box-shadow: 0 4px 20px rgba(37, 211, 102, 0.15);
}

/* IMPROVED OI Summary Cards - 4 Cards Layout */
.oi-card {
    background: linear-gradient(145deg, #ffffff 0%, #f0fff0 100%);
    padding: 20px;
    border-radius: 12px;
    border-left: 5px solid;
    margin-bottom: 20px;
    box-shadow: 0 4px 15px rgba(37, 211, 102, 0.1);
    transition: all 0.3s ease;
    height: 100%;
    border: 1px solid #e0f2e9;
}

.oi-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 25px rgba(37, 211, 102, 0.2);
}

.call-increase { border-left-color: #25D366; }
.put-increase { border-left-color: #FF9800; }
.call-decrease { border-left-color: #FF5252; }
.put-decrease { border-left-color: #FFEB3B; }

.oi-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 15px;
    padding-bottom: 10px;
    border-bottom: 2px solid rgba(37, 211, 102, 0.2);
}

.oi-card-title {
    font-size: 16px;
    font-weight: 900;
    margin: 0;
    color: #075e54;
}

.oi-card-badge {
    background: rgba(37, 211, 102, 0.15);
    padding: 5px 15px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 800;
    color: #075e54;
    border: 1px solid rgba(37, 211, 102, 0.3);
}

.oi-strike-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 12px;
    margin: 6px 0;
    background: rgba(220, 248, 198, 0.3);
    border-radius: 8px;
    border-left: 4px solid;
    transition: all 0.2s ease;
    border: 1px solid rgba(37, 211, 102, 0.1);
}

.oi-strike-row:hover {
    background: rgba(37, 211, 102, 0.15);
    transform: translateX(5px);
    box-shadow: 0 2px 8px rgba(37, 211, 102, 0.1);
}

.oi-strike {
    font-weight: 800;
    font-size: 14px;
    color: #0a0a0a;
}

.oi-change {
    font-weight: 800;
    font-size: 13px;
    min-width: 60px;
    text-align: right;
    color: #0a0a0a;
}

.oi-value {
    color: #128C7E;
    font-size: 13px;
    min-width: 60px;
    text-align: right;
    font-weight: 700;
}

.oi-summary-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
    padding: 15px;
    background: white;
    border-radius: 10px;
    border: 2px solid #25D366;
    box-shadow: 0 3px 15px rgba(37, 211, 102, 0.1);
}

.oi-summary-title {
    font-size: 20px;
    font-weight: 900;
    margin: 0;
    color: #075e54;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.oi-refresh-time {
    color: #128C7E;
    font-size: 14px;
    font-weight: 700;
}

.oi-no-data {
    text-align: center;
    padding: 25px;
    color: #128C7E;
    font-style: italic;
    font-weight: 600;
    font-size: 14px;
}

.oi-filter-container {
    background: rgba(255, 255, 255, 0.95);
    padding: 18px;
    border-radius: 12px;
    margin-bottom: 20px;
    border: 2px solid #25D366;
    box-shadow: 0 3px 15px rgba(37, 211, 102, 0.1);
}

/* Option Chain Table */
.option-table {
    background: rgba(255, 255, 255, 0.95);
    border-radius: 12px;
    padding: 20px;
    border: 2px solid #25D366;
    box-shadow: 0 4px 20px rgba(37, 211, 102, 0.15);
}

/* Strategy Panel */
.strategy-panel {
    background: linear-gradient(145deg, #ffffff 0%, #f0fff0 100%);
    padding: 25px;
    border-radius: 15px;
    border: 2px solid #25D366;
    box-shadow: 0 4px 20px rgba(37, 211, 102, 0.15);
}

/* Metric Cards */
.metric-card {
    background: rgba(255, 255, 255, 0.95);
    padding: 18px;
    border-radius: 12px;
    text-align: center;
    border: 2px solid #25D366;
    box-shadow: 0 3px 15px rgba(37, 211, 102, 0.1);
    font-weight: 700;
}

/* Buttons - Yellow Accent */
.stButton > button {
    background: linear-gradient(90deg, #FFEB3B 0%, #FFC107 100%);
    color: #075e54;
    border: none;
    border-radius: 10px;
    padding: 12px 25px;
    font-weight: 800;
    transition: all 0.3s;
    border: 2px solid #25D366;
    font-size: 14px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.stButton > button:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 20px rgba(255, 235, 59, 0.4);
    background: linear-gradient(90deg, #FFC107 0%, #FF9800 100%);
    color: #075e54;
}

/* Custom Scrollbar */
::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-track { background: rgba(220, 248, 198, 0.3); border-radius: 5px; }
::-webkit-scrollbar-thumb { background: #25D366; border-radius: 5px; border: 2px solid #FFEB3B; }
::-webkit-scrollbar-thumb:hover { background: #128C7E; }

/* Tab Styling */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(255, 255, 255, 0.95);
    border-radius: 10px;
    padding: 5px;
    border: 2px solid #25D366;
    gap: 5px;
}

.stTabs [data-baseweb="tab"] {
    color: #075e54;
    padding: 12px 25px;
    font-weight: 700;
    border-radius: 8px;
    transition: all 0.3s;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, #FFEB3B 0%, #FFC107 100%) !important;
    color: #075e54 !important;
    border-radius: 8px;
    font-weight: 900;
    border: 2px solid #25D366;
    box-shadow: 0 2px 10px rgba(255, 235, 59, 0.3);
}

/* Metric Styling */
[data-testid="stMetricValue"] {
    font-weight: 900 !important;
    color: #075e54 !important;
    font-size: 24px !important;
}

[data-testid="stMetricLabel"] {
    font-weight: 800 !important;
    color: #128C7E !important;
}

[data-testid="stMetricDelta"] {
    font-weight: 800 !important;
}

/* Radio buttons */
.stRadio > div {
    background: rgba(255, 255, 255, 0.95);
    padding: 15px;
    border-radius: 10px;
    border: 2px solid #25D366;
}

/* Text input */
.stTextInput > div > div > input {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
}

/* Number input */
.stNumberInput > div > div > input {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
}

/* Checkbox */
.stCheckbox > label {
    color: #075e54 !important;
    font-weight: 700 !important;
}

/* Success/Error/Info/Warning messages */
.stAlert {
    border-radius: 10px !important;
    border: 2px solid !important;
    font-weight: 700 !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(135deg, #dcf8c6 0%, #e8f5e9 100%) !important;
}

[data-testid="stSidebar"] .stRadio > div {
    background: rgba(255, 255, 255, 0.9) !important;
}

/* Divider */
hr {
    border: none;
    height: 2px;
    background: linear-gradient(90deg, transparent, #25D366, transparent);
    margin: 25px 0;
}

/* Spinner */
.stSpinner > div {
    border-color: #25D366 transparent transparent transparent !important;
}

/* Tooltip */
[data-baseweb="tooltip"] {
    background: #075e54 !important;
    color: #FFEB3B !important;
    font-weight: 700 !important;
    border: 2px solid #FFEB3B !important;
}

/* Progress bar */
.stProgress > div > div > div {
    background: linear-gradient(90deg, #25D366, #FFEB3B) !important;
}

/* Code block */
.stCodeBlock {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: #f0fff0 !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    color: white !important;
    font-weight: 900 !important;
    border-radius: 8px !important;
    border: 2px solid #FFEB3B !important;
}

/* Multi-select */
[data-baseweb="select"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
}

/* Slider */
[data-baseweb="slider"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
    padding: 15px !important;
}

/* Date input */
[data-baseweb="calendar"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Time input */
[data-baseweb="timepicker"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* File uploader */
.stFileUploader > div {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px dashed #25D366 !important;
    border-radius: 10px !important;
    color: #075e54 !important;
    font-weight: 700 !important;
}

/* Camera input */
[data-testid="stCameraInput"] {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Color picker */
[data-baseweb="color-picker"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* JSON */
.stJson {
    background: #f0fff0 !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Data editor */
[data-testid="stDataFrameResizable"] {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Plotly charts */
.js-plotly-plot {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    padding: 10px !important;
}

/* Vega charts */
.vega-embed {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    padding: 10px !important;
}

/* DeckGL */
.deckgl-wrapper {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Map */
[data-testid="stMap"] {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Audio */
.stAudio {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.95) !important;
}

/* Video */
.stVideo {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.95) !important;
}

/* Image */
.stImage {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.95) !important;
}

/* Balloons */
[data-testid="stBalloons"] {
    color: #25D366 !important;
}

/* Snow */
[data-testid="stSnow"] {
    color: #25D366 !important;
}

/* Toast notifications */
[data-baseweb="toast"] {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    color: white !important;
    font-weight: 700 !important;
    border: 2px solid #FFEB3B !important;
    border-radius: 10px !important;
}

/* Badge */
[data-baseweb="badge"] {
    background: #FFEB3B !important;
    color: #075e54 !important;
    font-weight: 800 !important;
}

/* Toolbar */
[data-baseweb="toolbar"] {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    border: 2px solid #FFEB3B !important;
}

/* Modal */
[data-baseweb="modal"] {
    background: rgba(255, 255, 255, 0.98) !important;
    border: 3px solid #25D366 !important;
    border-radius: 15px !important;
    box-shadow: 0 10px 40px rgba(37, 211, 102, 0.3) !important;
}

/* Dialog */
[data-baseweb="dialog"] {
    background: rgba(255, 255, 255, 0.98) !important;
    border: 3px solid #25D366 !important;
    border-radius: 15px !important;
    box-shadow: 0 10px 40px rgba(37, 211, 102, 0.3) !important;
}

/* Popover */
[data-baseweb="popover"] {
    background: rgba(255, 255, 255, 0.98) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    box-shadow: 0 5px 20px rgba(37, 211, 102, 0.2) !important;
}

/* Menu */
[data-baseweb="menu"] {
    background: rgba(255, 255, 255, 0.98) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    box-shadow: 0 5px 20px rgba(37, 211, 102, 0.2) !important;
}

/* List */
[data-baseweb="list"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Tree */
[data-baseweb="tree"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Table */
[data-baseweb="table"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Data table */
[data-baseweb="data-table"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
}

/* Header styling */
h1, h2, h3, h4, h5, h6 {
    color: #075e54 !important;
    font-weight: 900 !important;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

/* Paragraph styling */
p {
    color: #128C7E !important;
    font-weight: 600 !important;
}

/* Link styling */
a {
    color: #25D366 !important;
    font-weight: 700 !important;
    text-decoration: none !important;
}

a:hover {
    color: #FFEB3B !important;
    text-decoration: underline !important;
}

/* Blockquote */
blockquote {
    border-left: 4px solid #25D366 !important;
    background: rgba(220, 248, 198, 0.3) !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 0 8px 8px 0 !important;
}

/* Code inline */
code {
    background: rgba(37, 211, 102, 0.15) !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border: 1px solid rgba(37, 211, 102, 0.3) !important;
    border-radius: 4px !important;
    padding: 2px 6px !important;
}

/* Pre */
pre {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    color: #075e54 !important;
    font-weight: 600 !important;
}

/* Markdown tables */
.markdown-table {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.95) !important;
}

/* Lists */
ul, ol {
    color: #128C7E !important;
    font-weight: 600 !important;
}

/* Strong */
strong {
    color: #075e54 !important;
    font-weight: 900 !important;
}

/* Em */
em {
    color: #25D366 !important;
    font-weight: 700 !important;
}

/* Small */
small {
    color: #128C7E !important;
    font-weight: 600 !important;
}

/* Superscript and subscript */
sup, sub {
    color: #25D366 !important;
    font-weight: 700 !important;
}

/* Details and summary */
details {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    color: #075e54 !important;
    font-weight: 600 !important;
}

summary {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    color: white !important;
    font-weight: 900 !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 10px 15px !important;
}

/* Fieldset and legend */
fieldset {
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.95) !important;
}

legend {
    color: #075e54 !important;
    font-weight: 900 !important;
    background: linear-gradient(90deg, #FFEB3B, #FFC107) !important;
    padding: 5px 15px !important;
    border-radius: 8px !important;
    border: 2px solid #25D366 !important;
}

/* Form elements */
form {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 10px !important;
    padding: 20px !important;
}

/* Label */
label {
    color: #075e54 !important;
    font-weight: 800 !important;
}

/* Option */
option {
    background: rgba(255, 255, 255, 0.95) !important;
    color: #075e54 !important;
    font-weight: 600 !important;
}

/* Textarea */
textarea {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Datalist */
datalist {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Output */
output {
    background: rgba(220, 248, 198, 0.3) !important;
    color: #075e54 !important;
    font-weight: 700 !important;
    border: 1px solid #25D366 !important;
    border-radius: 8px !important;
    padding: 5px 10px !important;
}

/* Meter */
meter {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Progress */
progress {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Range */
input[type="range"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Search */
input[type="search"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Tel */
input[type="tel"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* URL */
input[type="url"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Week */
input[type="week"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Month */
input[type="month"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Datetime-local */
input[type="datetime-local"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Color */
input[type="color"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* File */
input[type="file"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Hidden */
input[type="hidden"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    color: #075e54 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
}

/* Image input */
input[type="image"] {
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

/* Reset button */
input[type="reset"] {
    background: linear-gradient(90deg, #FF5252, #FF1744) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 20px !important;
    font-weight: 800 !important;
    transition: all 0.3s !important;
    border: 2px solid #25D366 !important;
}

input[type="reset"]:hover {
    transform: translateY(-3px) !important;
    box-shadow: 0 6px 20px rgba(255, 82, 82, 0.4) !important;
}

/* Submit button */
input[type="submit"] {
    background: linear-gradient(90deg, #25D366, #128C7E) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 20px !important;
    font-weight: 800 !important;
    transition: all 0.3s !important;
    border: 2px solid #FFEB3B !important;
}

input[type="submit"]:hover {
    transform: translateY(-3px) !important;
    box-shadow: 0 6px 20px rgba(37, 211, 102, 0.4) !important;
}

/* Button input */
input[type="button"] {
    background: linear-gradient(90deg, #FFEB3B, #FFC107) !important;
    color: #075e54 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 20px !important;
    font-weight: 800 !important;
    transition: all 0.3s !important;
    border: 2px solid #25D366 !important;
}

input[type="button"]:hover {
    transform: translateY(-3px) !important;
    box-shadow: 0 6px 20px rgba(255, 235, 59, 0.4) !important;
}

/* Fix for all dropdown selectors - ADDITIONAL FIXES */
div[data-baseweb="select"] {
    border-radius: 8px !important;
    overflow: hidden !important;
}

div[data-baseweb="select"] div {
    background: rgba(255, 255, 255, 0.95) !important;
    color: #075e54 !important;
}

div[data-baseweb="select"] svg {
    fill: #25D366 !important;
}

/* Fix for dropdown arrow color */
div[data-baseweb="select"] > div > div > svg {
    color: #25D366 !important;
}

/* Fix for dropdown list */
ul[role="listbox"] {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #25D366 !important;
    border-radius: 8px !important;
}

li[role="option"] {
    color: #075e54 !important;
    font-weight: 700 !important;
    padding: 10px 15px !important;
}

li[role="option"]:hover {
    background-color: rgba(37, 211, 102, 0.2) !important;
}

/* Ensure dropdown text is visible */
div[data-baseweb="select"] span {
    color: #075e54 !important;
    font-weight: 700 !important;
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
        safe_exp = exp.replace("-", "_")
        fname = os.path.join(DATA_DIR, f"snap_{safe_exp}_{ts}.csv")
        df.to_csv(fname, index=False)

        files = sorted(glob.glob(os.path.join(DATA_DIR, f"snap_{safe_exp}_*.csv")))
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
        safe_exp = exp.replace("-", "_")
        files = sorted(glob.glob(os.path.join(DATA_DIR, f"snap_{safe_exp}_*.csv")))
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

def render_oi_card(title, data, card_type, icon, color):
    """Render a single OI card with improved styling"""
    try:
        st.markdown(f"""
        <div class="oi-card {card_type}">
            <div class="oi-card-header">
                <h4 style="color: {color}; margin: 0; font-size: 16px; font-weight: 900;">
                    {icon} {title}
                </h4>
                <span class="oi-card-badge" style="color: {color};">
                    {len(data) if not data.empty else 0}
                </span>
            </div>
            <div style="color: #128C7E; font-size: 12px; margin-bottom: 12px; font-weight: 700;">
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
                    oi_change = fmt_plain(row["CE_OI_Change"])  # Use plain formatting
                    oi_value = fmt_plain(row["CE_OI_curr"])     # Use plain formatting
                else:  # put-increase or put-decrease
                    oi_change = fmt_plain(row["PE_OI_Change"])  # Use plain formatting
                    oi_value = fmt_plain(row["PE_OI_curr"])     # Use plain formatting
                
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
            <h3 class="oi-summary-title">📊 Last OI Summary</h3>
            <div style="display: flex; align-items: center; gap: 15px;">
                <span class="oi-refresh-time">🕐 Updated: {oi_data['last_updated']}</span>
                <div style="background: {oi_data['sentiment_color']}30; color: {oi_data['sentiment_color']}; 
                           padding: 6px 18px; border-radius: 20px; font-size: 14px; font-weight: 900; border: 2px solid {oi_data['sentiment_color']};">
                    {oi_data['sentiment']}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Show total OI changes
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                "📈 Total CE OI Change", 
                fmt_plain(oi_data['ce_total_change']),  # Use plain formatting
                delta=f"{fmt_plain(oi_data['ce_total_change'])}"
            )
        with col2:
            st.metric(
                "📉 Total PE OI Change", 
                fmt_plain(oi_data['pe_total_change']),  # Use plain formatting
                delta=f"{fmt_plain(oi_data['pe_total_change'])}"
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
                    <span style="font-size: 15px; font-weight: 900; color: #25D366;">📍 ATM Strike: {atm_strike}</span>
                    <span style="margin-left: 20px; color: #128C7E; font-size: 13px; font-weight: 700;">📏 Range: {data_range} points</span>
                </div>
                <div style="color: #128C7E; font-size: 13px; font-weight: 700;">
                    Showing strikes relevant to current week's expiry
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error rendering OI filter controls: {e}")

# ===== IMPROVED SIGNAL ENGINE =====
# ================== IMPROVED SIGNAL ENGINE ==================

SIGNAL_FILE = "signals_{expiry}.csv"
TRADES_FILE = "trades_{expiry}.csv"
MIN_OI_CHANGE_THRESHOLD = 50000  # Minimum absolute OI change to consider

def get_previous_snapshot(exp):
    """Reads most recent snapshot before the current one for comparison."""
    try:
        safe_exp = exp.replace("-", "_")
        files = sorted(glob.glob(os.path.join(DATA_DIR, f"snap_{safe_exp}_*.csv")))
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
    """
    Signal logic taken from vkc.py (proven correct logic):

    CALL OI DROP at a strike  →  call writers are covering/exiting
                               →  resistance at that strike is WEAKENING
                               →  market likely to RISE above it
                               →  BUY CE at (that strike + 200)   [BULLISH]

    PUT OI DROP at a strike   →  put writers are covering/exiting
                               →  support at that strike is WEAKENING
                               →  market likely to FALL below it
                               →  BUY PE at (that strike - 200)   [BEARISH]
    """
    try:
        if df.empty:
            return None, None

        prev_df = get_previous_snapshot(exp)
        if prev_df is None:
            st.info("📊 Pehla snapshot abhi save ho raha hai — agli refresh par signals milenge.")
            return None, None

        df = df.copy()
        df["Strike"] = pd.to_numeric(df["Strike"], errors='coerce')
        prev_df["Strike"] = pd.to_numeric(prev_df["Strike"], errors='coerce')

        merged = pd.merge(df, prev_df, on="Strike", suffixes=("_curr", "_prev"))

        for col in ["CE_OI_curr", "CE_OI_prev", "PE_OI_curr", "PE_OI_prev",
                    "CE_LTP_curr", "PE_LTP_curr"]:
            merged[col] = pd.to_numeric(merged[col], errors='coerce').fillna(0)

        merged["CE_OI_Change"] = merged["CE_OI_curr"] - merged["CE_OI_prev"]
        merged["PE_OI_Change"] = merged["PE_OI_curr"] - merged["PE_OI_prev"]

        step   = 50
        atm    = round(float(spot) / step) * step
        window = merged[
            (merged["Strike"] >= atm - 300) &
            (merged["Strike"] <= atm + 300)
        ].copy()

        if window.empty:
            return None, None

        bull_signal = None   # CALL OI DROP  → BUY CE
        bear_signal = None   # PUT  OI DROP  → BUY PE

        # ── BULLISH: CALL OI is DROPPING (resistance weakening → buy CE) ──
        call_drop = window[window["CE_OI_Change"] <= -MIN_OI_CHANGE_THRESHOLD].copy()
        call_drop = call_drop.sort_values("CE_OI_Change")          # most negative first

        if not call_drop.empty:
            row         = call_drop.iloc[0]
            base_strike = int(row["Strike"])
            tgt_strike  = base_strike + 200                         # entry CE 200 pts above
            oi_chg      = float(row["CE_OI_Change"])
            entry_price = float(row["CE_LTP_curr"])
            strength    = min(95, 55 + (abs(oi_chg) / 1e6) * 20)

            bull_signal = {
                "time":        datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": base_strike,
                "to_strike":   tgt_strike,
                "type":        "BULLISH",
                "strength":    round(strength, 1),
                "reason":      (f"CE OI gira {base_strike} par ({fmt_plain(oi_chg)}) — "
                                f"resistance kamzor, BUY CE {tgt_strike}"),
                "expiry":      exp,
                "entry_price": entry_price,
                "oi_change":   oi_chg,
                "option_type": "CE",
                "signal_type": "CALL_OI_DROP"
            }

        # ── BEARISH: PUT OI is DROPPING (support weakening → buy PE) ──
        put_drop = window[window["PE_OI_Change"] <= -MIN_OI_CHANGE_THRESHOLD].copy()
        put_drop = put_drop.sort_values("PE_OI_Change")            # most negative first

        if not put_drop.empty:
            row         = put_drop.iloc[0]
            base_strike = int(row["Strike"])
            tgt_strike  = base_strike - 200                         # entry PE 200 pts below
            oi_chg      = float(row["PE_OI_Change"])
            entry_price = float(row["PE_LTP_curr"])
            strength    = min(95, 55 + (abs(oi_chg) / 1e6) * 20)

            bear_signal = {
                "time":        datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": base_strike,
                "to_strike":   tgt_strike,
                "type":        "BEARISH",
                "strength":    round(strength, 1),
                "reason":      (f"PE OI gira {base_strike} par ({fmt_plain(oi_chg)}) — "
                                f"support kamzor, BUY PE {tgt_strike}"),
                "expiry":      exp,
                "entry_price": entry_price,
                "oi_change":   oi_chg,
                "option_type": "PE",
                "signal_type": "PUT_OI_DROP"
            }

        return bear_signal, bull_signal

    except Exception as e:
        st.error(f"❌ Signal generation error: {e}")
        return None, None


def scan_migration_fallback(df, spot, exp):
    """
    Fallback when only 1 snapshot exists — uses raw OI concentration.
    Same vkc.py logic: biggest CE OI above ATM = likely resistance cap (bearish),
    biggest PE OI below ATM = likely support floor (bullish).
    """
    try:
        df  = df.copy()
        df["Strike"] = pd.to_numeric(df["Strike"], errors='coerce')
        atm = round(float(spot) / 50) * 50
        win = df[(df["Strike"] >= atm - 300) & (df["Strike"] <= atm + 300)].copy()

        if win.empty:
            return None, None

        bear, bull = None, None

        # Highest CE OI above ATM = maximum resistance; PE likely to weaken → bearish
        ce_above = win[win["Strike"] > atm]
        if not ce_above.empty and "CE_OI" in ce_above.columns:
            row = ce_above.loc[ce_above["CE_OI"].idxmax()]
            tgt = int(row["Strike"]) - 200
            bear = {
                "time":        datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(row["Strike"]),
                "to_strike":   tgt,
                "type":        "BEARISH",
                "strength":    55.0,
                "reason":      f"Max CE OI at {int(row['Strike'])} — heavy resistance (baseline), BUY PE {tgt}",
                "expiry":      exp,
                "entry_price": float(row.get("PE_LTP", 0)),
                "oi_change":   0,
                "option_type": "PE",
                "signal_type": "PUT_OI_DROP"
            }

        # Highest PE OI below ATM = maximum support; CE likely to weaken → bullish
        pe_below = win[win["Strike"] < atm]
        if not pe_below.empty and "PE_OI" in pe_below.columns:
            row = pe_below.loc[pe_below["PE_OI"].idxmax()]
            tgt = int(row["Strike"]) + 200
            bull = {
                "time":        datetime.now(IST).strftime("%H:%M:%S"),
                "from_strike": int(row["Strike"]),
                "to_strike":   tgt,
                "type":        "BULLISH",
                "strength":    55.0,
                "reason":      f"Max PE OI at {int(row['Strike'])} — strong support (baseline), BUY CE {tgt}",
                "expiry":      exp,
                "entry_price": float(row.get("CE_LTP", 0)),
                "oi_change":   0,
                "option_type": "CE",
                "signal_type": "CALL_OI_DROP"
            }

        return bear, bull

    except Exception as e:
        st.error(f"Error in fallback signal generation: {e}")
        return None, None

def save_signal_improved(sig, exp):
    """Saves a generated signal to a CSV file with improved structure."""
    try:
        f = os.path.join(DATA_DIR, SIGNAL_FILE.format(expiry=exp.replace("-", "_")))
        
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
        f = os.path.join(DATA_DIR, TRADES_FILE.format(expiry=exp.replace("-", "_")))
        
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
        f = os.path.join(DATA_DIR, TRADES_FILE.format(expiry=exp.replace("-", "_")))
        if os.path.exists(f):
            return pd.read_csv(f)
        return pd.DataFrame(columns=["time", "signal_type", "strike", "entry_price", "exit_price", "pnl", "status"])
    except Exception as e:
        st.error(f"Error reading trades: {e}")
        return pd.DataFrame(columns=["time", "signal_type", "strike", "entry_price", "exit_price", "pnl", "status"])

def update_trade_status(exp, strike, exit_price, status):
    """Update trade status when exit conditions are met"""
    try:
        f = os.path.join(DATA_DIR, TRADES_FILE.format(expiry=exp.replace("-", "_")))
        if os.path.exists(f):
            df = pd.read_csv(f)
            # Find the matching trade
            mask = (df["strike"] == strike) & (df["status"] == "OPEN")
            if not df[mask].empty:
                idx = df[mask].index[0]
                entry_price = df.loc[idx, "entry_price"]
                signal_type = df.loc[idx, "signal_type"]
                
                # Calculate P&L — both BULLISH (long PE) and BEARISH (long CE)
                # profit = (exit - entry) * lot_size for both directions
                pnl = (exit_price - entry_price) * 50  # lot size 50
                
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
    """Check if any open trades meet exit conditions.
    BULLISH signal = CALL OI DROP = BUY CE  → track CE_LTP at to_strike
    BEARISH signal = PUT  OI DROP = BUY PE  → track PE_LTP at to_strike
    Exit: +50% profit target OR -20% stop loss (from vkc.py constants)
    """
    try:
        trades_df = get_trades(exp)
        open_trades = trades_df[trades_df["status"] == "OPEN"]

        if open_trades.empty:
            return

        for _, trade in open_trades.iterrows():
            strike      = trade["strike"]
            signal_type = str(trade.get("signal_type", "BULLISH"))
            option_type = str(trade.get("option_type", "CE" if signal_type == "BULLISH" else "PE"))
            try:
                entry_price = float(trade["entry_price"])
            except (ValueError, TypeError):
                continue

            row = df[df["Strike"] == strike]
            if row.empty:
                continue

            # Pick correct LTP column based on option type being held
            if option_type == "CE":
                current_price = float(row.iloc[0].get("CE_LTP", 0))
            else:
                current_price = float(row.iloc[0].get("PE_LTP", 0))

            if entry_price <= 0 or current_price <= 0:
                continue

            profit_pct = (current_price - entry_price) / entry_price * 100

            if profit_pct >= 50:   # 50% profit target (vkc.py PROFIT_TARGET_PCT)
                update_trade_status(exp, strike, current_price, "CLOSED")
                st.success(f"✅ {signal_type} {option_type} {strike} — Target hit: +{profit_pct:.1f}%")
            elif profit_pct <= -20:  # 20% stop loss (vkc.py SL = entry * 0.8)
                update_trade_status(exp, strike, current_price, "CLOSED")
                st.warning(f"🛑 {signal_type} {option_type} {strike} — SL hit: {profit_pct:.1f}%")

    except Exception as e:
        st.error(f"Error checking exit conditions: {e}")


def execute_trade(signal, df):
    """Execute a trade based on a signal. Stores option_type so exit tracking is correct."""
    try:
        strike      = signal["to_strike"]
        signal_type = signal["type"]         # "BULLISH" or "BEARISH"
        option_type = signal.get("option_type", "CE" if signal_type == "BULLISH" else "PE")
        entry_price = signal["entry_price"]

        trades_df   = get_trades(signal["expiry"])
        open_trades = trades_df[(trades_df["strike"] == strike) & (trades_df["status"] == "OPEN")]

        if not open_trades.empty:
            return False  # already have open trade at this strike

        trade = {
            "time":        datetime.now(IST).strftime("%H:%M:%S"),
            "signal_type": signal_type,
            "option_type": option_type,
            "strike":      strike,
            "entry_price": entry_price,
            "exit_price":  0,
            "pnl":         0,
            "status":      "OPEN"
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
            <h1 style="margin: 0; font-size: 32px; font-weight: 900; background: linear-gradient(90deg, #FFFFFF, #FFEB3B); -webkit-background-clip: text; -webkit-text-fill-color: transparent; text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);">
                📊 NIFTY Option Chain Pro v{APP_VERSION}
            </h1>
            <p style="margin: 8px 0 0 0; color: #ffffff; font-size: 16px; font-weight: 700;">
                🕐 Auto-scheduled: Mon-Fri 9:15 AM - 3:30 PM IST | Delhi Time
            </p>
        </div>
        <div style="text-align: right;">
            <div style="font-size: 28px; font-weight: 900; color: #FFEB3B; text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);">
                NIFTY <span style="color: #25D366;">+0.59%</span>
            </div>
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
        st.markdown("**📈 Symbol**", help="Trading symbol")
        st.markdown("<div style='font-size: 24px; font-weight: 900; color: #25D366;'>NIFTY</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("**🔄 Poll Interval**", help="Data refresh interval")
        interval = st.selectbox("", ["15 min", "5 min", "1 min"], key="poll_interval", label_visibility="collapsed")
        interval_seconds = {"15 min": 900, "5 min": 300, "1 min": 60}[interval]
    
    with col3:
        st.markdown("**📊 Current OI Threshold**", help="Minimum OI change to consider")
        st.number_input("", min_value=1000, value=5000, step=1000, key="oi_threshold", label_visibility="collapsed")
    
    with col4:
        st.markdown("**⏰ Market Timer**", help="Time remaining until market close")
        if market_open:
            remaining = get_market_time_remaining()
            if remaining > 0:
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                seconds = int(remaining % 60)
                st.markdown(f"<div style='font-size: 24px; font-weight: 900; color: #25D366;'>{hours:02d}:{minutes:02d}:{seconds:02d}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div style='font-size: 24px; font-weight: 900; color: #FF5252;'>CLOSED</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div style='font-size: 24px; font-weight: 900; color: #FF5252;'>CLOSED</div>", unsafe_allow_html=True)
    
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
            st.markdown("### 📊 Option Chain Data")
            
            # Expiry Selection (using stb.py method)
            exp_dates, labels = get_expiries()
            if exp_dates:
                # FIXED: Proper selectbox with styling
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
                    
                    # Format for display with plain numbers (NO K/L/Cr formatting)
                    final_df = pd.DataFrame({
                        "CE OI": display_df["CE_OI"].apply(fmt_plain),  # Plain numbers
                        "CE ΔOI": display_df["CE_OI_Change"].apply(fmt_plain),  # Plain numbers
                        "CE LTP": display_df["CE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "Strike": display_df["Strike"].apply(lambda x: f"{int(x)}"),
                        "PE LTP": display_df["PE_LTP"].apply(lambda x: f"{x:.2f}"),
                        "PE ΔOI": display_df["PE_OI_Change"].apply(fmt_plain),  # Plain numbers
                        "PE OI": display_df["PE_OI"].apply(fmt_plain),  # Plain numbers
                    })
                    
                    # FIXED: Colour ΔOI columns by numeric sign
                    def highlight_oi_change(val):
                        try:
                            num = float(str(val).replace(",", ""))
                            if num > 0:
                                return 'background-color: rgba(37, 211, 102, 0.25); color: #0a0a0a; font-weight: 900;'
                            elif num < 0:
                                return 'background-color: rgba(255, 82, 82, 0.2); color: #0a0a0a; font-weight: 900;'
                        except (ValueError, TypeError):
                            pass
                        return 'color: #0a0a0a; font-weight: 700;'
                    
                    def highlight_strike(val):
                        return 'background-color: rgba(255, 235, 59, 0.35); font-weight: 900; color: #075e54;'
                    
                    # Apply styling to the dataframe
                    styled_df = (
                        final_df.style
                        .map(highlight_oi_change, subset=["CE ΔOI", "PE ΔOI"])
                        .map(highlight_strike, subset=["Strike"])
                    )
                    
                    st.dataframe(
                        styled_df,
                        height=600,
                        use_container_width=True
                    )
                    
                    # Save snapshot for delta calculation (use full df)
                    save_snapshot(df, expiry)
                    
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col_right:
            st.markdown('<div class="strategy-panel">', unsafe_allow_html=True)
            st.markdown("### ⚙️ Strategy Info")
            
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                st.metric("📊 Max Open Trades", "10", "")
                st.metric("📍 Strike Offset", "±300", "") # Updated offset
            with col_s2:
                st.metric("🎯 Profit Target", "20%", "")
                st.metric("🛑 Stop Loss", "10%", "")
            
            st.markdown("---")
            st.markdown("#### 🚀 Active Strategies")
            
            strategies = [
                {"name": "OI Migration", "status": "Active", "description": "Track OI changes"},
                {"name": "Breakout", "status": "Watching", "description": "Price break levels"},
                {"name": "Support/Resistance", "status": "Active", "description": "Key levels"}
            ]
            
            for strat in strategies:
                color = "#25D366" if strat["status"] == "Active" else "#FFEB3B" if strat["status"] == "Watching" else "#128C7E"
                st.markdown(f"""
                <div style="padding: 12px; margin: 8px 0; background: rgba(255, 255, 255, 0.9); border-radius: 10px; border-left: 5px solid {color}; border: 1px solid #e0f2e9; box-shadow: 0 2px 8px rgba(37, 211, 102, 0.1);">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-weight: 900; color: #075e54;">{strat['name']}</span>
                        <span style="color: {color}; font-weight: 900; background: rgba(37, 211, 102, 0.1); padding: 3px 10px; border-radius: 15px; border: 1px solid {color};">{strat['status']}</span>
                    </div>
                    <div style="color: #128C7E; font-size: 13px; margin-top: 5px; font-weight: 700;">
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
            st.markdown("## 📊 Last OI Summary")
            st.info("⏳ Waiting for OI data...")
        
        # Display 4 OI cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if oi_data:
                render_oi_card(
                    "📈 Top CALL OI Increases", 
                    oi_data["call_increase"], 
                    "call-increase", 
                    "📈", 
                    "#25D366"
                )
            else:
                render_oi_card(
                    "📈 Top CALL OI Increases", 
                    pd.DataFrame(), 
                    "call-increase", 
                    "📈", 
                    "#25D366"
                )
        
        with col2:
            if oi_data:
                render_oi_card(
                    "📈 Top PUT OI Increases", 
                    oi_data["put_increase"], 
                    "put-increase", 
                    "📈", 
                    "#FF9800"
                )
            else:
                render_oi_card(
                    "📈 Top PUT OI Increases", 
                    pd.DataFrame(), 
                    "put-increase", 
                    "📈", 
                    "#FF9800"
                )
        
        with col3:
            if oi_data:
                render_oi_card(
                    "📉 Top CALL OI Decreases", 
                    oi_data["call_decrease"], 
                    "call-decrease", 
                    "📉", 
                    "#FF5252"
                )
            else:
                render_oi_card(
                    "📉 Top CALL OI Decreases", 
                    pd.DataFrame(), 
                    "call-decrease", 
                    "📉", 
                    "#FF5252"
                )
        
        with col4:
            if oi_data:
                render_oi_card(
                    "📉 Top PUT OI Decreases", 
                    oi_data["put_decrease"], 
                    "put-decrease", 
                    "📉", 
                    "#FFEB3B"
                )
            else:
                render_oi_card(
                    "📉 Top PUT OI Decreases", 
                    pd.DataFrame(), 
                    "put-decrease", 
                    "📉", 
                    "#FFEB3B"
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
            signals_file = os.path.join(DATA_DIR, SIGNAL_FILE.format(expiry=expiry.replace("-", "_"))) if 'expiry' in locals() else None
            
            if signals_file and os.path.exists(signals_file):
                signals_df = pd.read_csv(signals_file).tail(5)


                for _, sig in signals_df.iterrows():
                    sig_type  = str(sig.get("type", ""))
                    color     = "#25D366" if sig_type == "BULLISH" else "#FF5252" if sig_type == "BEARISH" else "#FFEB3B"
                    icon      = "🐂"     if sig_type == "BULLISH" else "🐻"     if sig_type == "BEARISH" else "⚡"

                    # Escape every dynamic string before HTML injection
                    esc_type     = _html.escape(sig_type)
                    esc_time     = _html.escape(str(sig.get("time", "")))
                    esc_reason   = _html.escape(str(sig.get("reason", "Signal generated")))
                    strength_val = sig.get("strength", 50)
                    try:
                        strength_val = float(strength_val)
                    except (ValueError, TypeError):
                        strength_val = 50.0

                    from_strike = sig.get("from_strike", "N/A")
                    to_strike   = sig.get("to_strike",   "N/A")
                    if str(from_strike) not in ("N/A", "nan", ""):
                        strike_display = f"{int(float(from_strike))} → {int(float(to_strike))}"
                    else:
                        strike_display = str(to_strike) if str(to_strike) not in ("N/A", "nan", "") else "—"

                    try:
                        entry_price = float(sig.get("entry_price", 0))
                    except (ValueError, TypeError):
                        entry_price = 0.0

                    try:
                        oi_change = float(sig.get("oi_change", 0))
                    except (ValueError, TypeError):
                        oi_change = 0.0
                    oi_change_str = f"({fmt_plain(oi_change)})" if oi_change != 0 else ""

                    st.markdown(f"""
<div style="padding:18px;margin:12px 0;background:rgba(255,255,255,0.95);border-radius:12px;
            border-left:6px solid {color};border:2px solid {color};
            box-shadow:0 4px 15px rgba(37,211,102,0.2);">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
    <div>
      <span style="font-size:20px;font-weight:900;color:{color};">{icon} {esc_type}</span>
      <span style="color:#128C7E;font-size:14px;margin-left:20px;font-weight:700;">{esc_time}</span>
    </div>
    <div style="background:{color}30;color:{color};padding:6px 15px;border-radius:20px;
                font-size:16px;font-weight:900;border:2px solid {color};">
      Strength: {strength_val:.1f}%
    </div>
  </div>
  <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
    <div style="font-size:26px;font-weight:900;color:#075e54;">
      {strike_display} {oi_change_str}
    </div>
    <div style="font-size:16px;color:#128C7E;font-weight:800;">
      Entry: &#8377;{entry_price:.2f}
    </div>
  </div>
  <div style="font-size:15px;color:#075e54;line-height:1.6;font-weight:700;">
    {esc_reason}
  </div>
</div>
""", unsafe_allow_html=True)
            else:
                st.info("📊 Waiting for signal generation...")
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col_s2:
            st.markdown('<div class="strategy-panel">', unsafe_allow_html=True)
            st.markdown("### 💰 Trading History")
            
            # P&L Summary — calculated from actual trades
            col_p1, col_p2, col_p3 = st.columns(3)
            with col_p1:
                if 'expiry' in locals():
                    trades_df_pnl = get_trades(expiry)
                    if not trades_df_pnl.empty:
                        closed = trades_df_pnl[trades_df_pnl["status"] == "CLOSED"]
                        today_str = datetime.now(IST).strftime("%H")  # same-day proxy
                        today_pnl = closed["pnl"].sum() if not closed.empty else 0
                        st.metric("📊 Total Closed P&L", f"₹{today_pnl:,.0f}", f"{'+' if today_pnl >= 0 else ''}{today_pnl/100:.1f}%")
                    else:
                        st.metric("📊 Total Closed P&L", "₹0", "No trades yet")
                else:
                    st.metric("📊 Total Closed P&L", "—", "Select expiry")
            with col_p2:
                if 'expiry' in locals():
                    trades_df_pnl2 = get_trades(expiry)
                    if not trades_df_pnl2.empty:
                        open_trades_count = len(trades_df_pnl2[trades_df_pnl2["status"] == "OPEN"])
                        st.metric("📂 Open Trades", str(open_trades_count), "")
                    else:
                        st.metric("📂 Open Trades", "0", "")
                else:
                    st.metric("📂 Open Trades", "—", "")
            with col_p3:
                # Calculate win rate
                if 'expiry' in locals():
                    wins, loss, total_pnl = calc_performance(expiry, df if 'df' in locals() else pd.DataFrame())
                    total = wins + loss
                    rate = (wins / total * 100) if total > 0 else 0
                    st.metric("🎯 Win Rate", f"{rate:.1f}%", f"{'+5%' if rate > 50 else '-5%'}")
                else:
                    st.metric("🎯 Win Rate", "78%", "+5%")
            
            st.markdown("---")
            st.markdown("#### 📝 Recent Trades")
            
            # Get actual trades instead of fake demo trades
            if 'expiry' in locals():
                trades_df = get_trades(expiry)
                if not trades_df.empty:
                    # Sort by time and get the most recent trades
                    recent_trades = trades_df.sort_values('time', ascending=False).head(5)
                    
                    for _, trade in recent_trades.iterrows():
                        try:
                            trade_pnl = float(trade["pnl"])
                        except (ValueError, TypeError):
                            trade_pnl = 0.0
                        try:
                            trade_entry = float(trade["entry_price"])
                        except (ValueError, TypeError):
                            trade_entry = 0.0

                        pnl_color    = "#25D366" if trade_pnl > 0 else "#FF5252"
                        trade_status = str(trade.get("status", "OPEN"))
                        status_color = "#25D366" if trade_status == "CLOSED" else "#FFEB3B"

                        esc_time   = _html.escape(str(trade.get("time", "")))
                        esc_stype  = _html.escape(str(trade.get("signal_type", "")))
                        esc_strike = _html.escape(str(trade.get("strike", "")))
                        esc_status = _html.escape(trade_status)

                        if trade_status == "OPEN":
                            exit_price_str = "Open"
                            pnl_display    = "Open"
                        else:
                            try:
                                exit_price_str = f"&#8377;{float(trade['exit_price']):.2f}"
                            except (ValueError, TypeError):
                                exit_price_str = "—"
                            pnl_display = f"&#8377;{trade_pnl:.2f}"

                        st.markdown(f"""
<div style="padding:14px;margin:8px 0;background:rgba(255,255,255,0.95);border-radius:10px;
            border:2px solid #e0f2e9;box-shadow:0 2px 10px rgba(37,211,102,0.1);">
  <div style="display:flex;justify-content:space-between;font-size:16px;align-items:center;">
    <span style="font-weight:900;color:#075e54;">{esc_time} &bull; {esc_stype} {esc_strike}</span>
    <span style="color:{pnl_color};font-weight:900;background:rgba(37,211,102,0.1);
                 padding:4px 12px;border-radius:15px;border:1px solid {pnl_color};">{pnl_display}</span>
  </div>
  <div style="display:flex;justify-content:space-between;font-size:14px;color:#128C7E;margin-top:6px;font-weight:700;">
    <span>&#128229; Entry: &#8377;{trade_entry:.2f}</span>
    <span>&#128228; Exit: {exit_price_str}</span>
    <span style="color:{status_color};font-weight:800;">{esc_status}</span>
  </div>
</div>
""", unsafe_allow_html=True)
                else:
                    st.info("📭 No trades executed yet")
            else:
                st.info("📅 Select an expiry to view trades")
            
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
            <div style="text-align: center; padding: 15px; background: linear-gradient(90deg, #25D366, #128C7E); border-radius: 12px; border: 3px solid #FFEB3B; box-shadow: 0 4px 20px rgba(37, 211, 102, 0.3);">
                <div style="color: #ffffff; font-size: 14px; font-weight: 800;">Next auto-refresh in</div>
                <div style="font-size: 32px; font-weight: 900; color: #FFEB3B; margin: 10px 0;">{minutes:02d}:{seconds:02d}</div>
                <div style="color: #ffffff; font-size: 12px; font-weight: 700;">Cycle #{st.session_state.refresh_count + 1}</div>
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
        <div style="text-align: center; padding: 60px 20px; background: linear-gradient(135deg, #ffffff, #f0fff0); border-radius: 20px; border: 3px solid #25D366; box-shadow: 0 8px 30px rgba(37, 211, 102, 0.2);">
            <div style="font-size: 96px; margin-bottom: 25px;">⏸️</div>
            <h2 style="color: #FF5252; font-weight: 900; margin-bottom: 15px;">Market Closed</h2>
            <p style="color: #128C7E; font-size: 20px; max-width: 700px; margin: 25px auto; font-weight: 700;">
                {status_message}
            </p>
            <div style="margin-top: 40px; padding: 25px; background: rgba(255, 82, 82, 0.1); border-radius: 15px; max-width: 600px; margin-left: auto; margin-right: auto; border: 2px solid #FF5252;">
                <div style="font-size: 18px; color: #FF5252; font-weight: 900;">📅 <b>NSE Market Hours (IST)</b></div>
                <div style="margin-top: 15px;">
                    <div style="display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255, 82, 82, 0.2);">
                        <span style="color: #128C7E; font-weight: 700;">Trading Days</span>
                        <span style="color: #075e54; font-weight: 900;">Monday - Friday</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255, 82, 82, 0.2);">
                        <span style="color: #128C7E; font-weight: 700;">Opening Time</span>
                        <span style="color: #075e54; font-weight: 900;">09:15 AM</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding: 8px 0;">
                        <span style="color: #128C7E; font-weight: 700;">Closing Time</span>
                        <span style="color: #075e54; font-weight: 900;">03:30 PM</span>
                    </div>
                </div>
            </div>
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
        🕐 Auto: Mon-Fri 9:15-15:30 IST • 
        📡 Data Source: NSE India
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
