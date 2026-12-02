import os
import re
import textwrap

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# KONFIGURASI HALAMAN
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Walmart BI - Decision Support",
    page_icon="🛒",
    layout="wide",
)


# ----------------------------------------------------------------------------
# MODE TAMPILAN: TERANG / GELAP
# ----------------------------------------------------------------------------
def _sync_theme_query():
    """Simpan pilihan mode pada URL (?theme=dark) agar bertahan saat halaman dimuat ulang."""
    try:
        if st.session_state.get("dark_mode"):
            st.query_params["theme"] = "dark"
        elif "theme" in st.query_params:
            del st.query_params["theme"]
    except Exception:
        pass


if "dark_mode" not in st.session_state:
    try:
        st.session_state["dark_mode"] = st.query_params.get("theme") == "dark"
    except Exception:
        st.session_state["dark_mode"] = False
DARK_MODE = bool(st.session_state["dark_mode"])

# Palet antarmuka (diubah menjadi CSS variable --nama-warna)
PALETTE_LIGHT = dict(
    bg1="#F8FAFD", bg2="#F1F6FB", glow1="#EAF4FC", glow2="#FFF5D6",
    sidebar_bg="#FFFFFF", surface="#FFFFFF", surface_2="#F8FAFD", input_bg="#FFFFFF",
    border="#E2E8F0", border_strong="#CBD5E1",
    text="#1E293B", muted="#475569", subtle="#64748B",
    heading="#041E42", accent_text="#0071CE", accent_fill="#0071CE",
    shadow="rgba(4, 30, 66, 0.06)", header_bg="rgba(255, 255, 255, 0.90)", hero_border="transparent",
    interp_bg1="#EAF4FC", interp_bg2="#F5FAFE", interp_text="#1A2B4A", interp_title="#0065BA",
    note_bg1="#FFF8E1", note_bg2="#FFF3C4", note_text="#5C4400", note_title="#8A5A00",
    tab_text="#334155", tab_hover_bg="#EAF4FC", tab_active_bg="#EAF4FC", tab_active_text="#0065BA",
    scroll_track="#F1F5F9", scroll_thumb="#78B9E7", hr="#CBD5E1",
    badge_hi_bg="#FEE2E2", badge_hi_fg="#B91C1C",
    badge_md_bg="#FEF3C7", badge_md_fg="#B45309",
    badge_lo_bg="#DCFCE7", badge_lo_fg="#15803D",
    area_bg="#EAF4FC", area_fg="#0057A8",
    code_bg="#EFF6FF", code_fg="#0057A8",
)
PALETTE_DARK = dict(
    bg1="#0A1424", bg2="#0D1B2F", glow1="rgba(0, 113, 206, 0.22)", glow2="rgba(255, 194, 32, 0.07)",
    sidebar_bg="#0E1B30", surface="#13243D", surface_2="#182D4A", input_bg="#182D4A",
    border="#243D5E", border_strong="#3A5A85",
    text="#E3EBF6", muted="#A8B8CE", subtle="#8FA3BD",
    heading="#FFFFFF", accent_text="#78B9E7", accent_fill="#0071CE",
    shadow="rgba(0, 0, 0, 0.35)", header_bg="rgba(10, 20, 36, 0.85)", hero_border="rgba(255, 255, 255, 0.10)",
    interp_bg1="rgba(0, 113, 206, 0.22)", interp_bg2="rgba(0, 113, 206, 0.09)",
    interp_text="#DCE9F8", interp_title="#8CC4F0",
    note_bg1="rgba(255, 194, 32, 0.17)", note_bg2="rgba(255, 194, 32, 0.08)",
    note_text="#F6E7B4", note_title="#FFC220",
    tab_text="#B6C6DA", tab_hover_bg="#182D4A", tab_active_bg="rgba(0, 113, 206, 0.30)", tab_active_text="#FFFFFF",
    scroll_track="#0D1B2F", scroll_thumb="#3A5A85", hr="#3A5A85",
    badge_hi_bg="rgba(222, 28, 36, 0.24)", badge_hi_fg="#FCA5A5",
    badge_md_bg="rgba(255, 194, 32, 0.22)", badge_md_fg="#FCD34D",
    badge_lo_bg="rgba(42, 135, 3, 0.26)", badge_lo_fg="#86EFAC",
    area_bg="rgba(0, 113, 206, 0.28)", area_fg="#93C5FD",
    code_bg="rgba(255, 255, 255, 0.09)", code_fg="#FFC220",
)

# Palet grafik Plotly
PLOT_LIGHT = dict(
    template="plotly_white", paper="#FFFFFF", text="#1E293B", heading="#041E42", tick="#475569",
    grid="#EEF2F7", axis="#CBD5E1", zero="#E2E8F0", legend_bg="rgba(255, 255, 255, 0.92)",
    legend_border="#E2E8F0", hover_bg="#FFFFFF", hover_border="#CBD5E1", accent="#0071CE",
    chart_blue="#0071CE", ink="#041E42", fill_blue="rgba(0, 113, 206, 0.08)",
)
PLOT_DARK = dict(
    template="plotly_dark", paper="#13243D", text="#E3EBF6", heading="#FFFFFF", tick="#A8B8CE",
    grid="#223A5C", axis="#3A5A85", zero="#3A5A85", legend_bg="rgba(19, 36, 61, 0.92)",
    legend_border="#243D5E", hover_bg="#182D4A", hover_border="#3A5A85", accent="#78B9E7",
    chart_blue="#3B9CF2", ink="#E3EBF6", fill_blue="rgba(59, 156, 242, 0.18)",
)
PLOT = PLOT_DARK if DARK_MODE else PLOT_LIGHT

# Palet warna resmi Walmart
WALMART_BLUE   = "#0071CE"
WALMART_DARK   = "#041E42"
WALMART_YELLOW = "#FFC220"
WALMART_SUN    = "#FFA000"
WALMART_LIGHT  = "#78B9E7"
WALMART_GREEN  = "#2A8703"
WALMART_RED    = "#DE1C24"
WALMART_GREY   = "#9AA5B1"

BLUE, YELLOW, DARK = WALMART_BLUE, WALMART_YELLOW, WALMART_DARK
RED, GREEN, GREY = WALMART_RED, WALMART_GREEN, WALMART_GREY

CHART_BLUE, INK, FILL_BLUE = PLOT["chart_blue"], PLOT["ink"], PLOT["fill_blue"]
CLASS_COLOR = {"A": CHART_BLUE, "B": WALMART_YELLOW, "C": WALMART_GREY}

MONTH_ID = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
            7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}
HOLIDAY_NAMES = {2: "Super Bowl", 9: "Labor Day", 11: "Thanksgiving",
                 12: "Natal / Akhir Tahun (pekan 30-31 Des)"}
REQUIRED = ["Store", "Date", "Weekly_Sales", "Holiday_Flag", "Temperature",
            "Fuel_Price", "CPI", "Unemployment"]
DEFAULT_FILE = "Walmart_Cleaned.csv"


# ----------------------------------------------------------------------------
# GAYA VISUAL — WALMART EDITION (TERANG & GELAP)
# ----------------------------------------------------------------------------
BASE_CSS = r"""
/* ============================== TIPOGRAFI =========================== */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}
p, li, .stMarkdown, label, .stText {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}
[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded {
    font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}
strong, b {
    font-weight: 700 !important;
}

/* ============================== TEKS UMUM (LIGHT & DARK) ============ */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stSidebar"] {
    color: var(--text) !important;
}
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] ol,
[data-testid="stMarkdownContainer"] ul,
[data-testid="stMarkdownContainer"] span {
    color: var(--text) !important;
}
[data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] b {
    color: var(--heading) !important;
}
[data-testid="stMarkdownContainer"] code {
    background: var(--code-bg) !important;
    color: var(--code-fg) !important;
    padding: 0.15rem 0.4rem !important;
    border-radius: 5px !important;
    font-weight: 600 !important;
}
.stApp label,
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] * {
    color: var(--text) !important;
}

/* ============================== LATAR & TATA LETAK ================== */
.stApp {
    background:
        radial-gradient(circle at 0% 0%, var(--glow1) 0%, transparent 45%),
        radial-gradient(circle at 100% 100%, var(--glow2) 0%, transparent 45%),
        linear-gradient(180deg, var(--bg1) 0%, var(--bg2) 100%);
    background-attachment: fixed;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: transparent !important;
}
[data-testid="stHeader"] {
    background: var(--header-bg) !important;
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
}
.stApp [data-testid="stHeader"] button,
.stApp [data-testid="stHeader"] a,
.stApp [data-testid="stToolbar"] * {
    color: var(--muted) !important;
}
[data-testid="stHeaderActionElements"] {
    display: none !important;
}
[data-testid="stMainBlockContainer"], .block-container {
    padding-top: 4.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1400px;
}

/* Tombol toggle mode */
.st-key-dark_mode {
    display: flex;
    justify-content: flex-end;
    margin-bottom: -0.2rem;
}
.st-key-dark_mode label {
    margin: 0;
    background: var(--surface);
    border: 1px solid var(--border);
    padding: 0.35rem 0.85rem;
    border-radius: 999px;
    box-shadow: 0 2px 8px var(--shadow);
}
.st-key-dark_mode p,
.st-key-dark_mode span {
    color: var(--heading) !important;
    font-weight: 600 !important;
    white-space: nowrap;
    font-size: 0.9rem !important;
}

/* ============================== HEADINGS ============================ */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Poppins', sans-serif !important;
    color: var(--heading) !important;
    line-height: 1.3 !important;
    overflow-wrap: anywhere;
}
h3 {
    font-weight: 700 !important;
    font-size: 1.3rem !important;
    margin: 1.2rem 0 0.9rem 0 !important;
    padding-bottom: 0.45rem !important;
    border-bottom: 3px solid #FFC220;
    display: block;
    width: fit-content;
    max-width: 100%;
}
h4 {
    font-weight: 700 !important;
    font-size: 1.08rem !important;
    color: var(--accent-text) !important;
    margin-top: 1.1rem !important;
}

/* ============================== HERO ================================= */
.hero {
    background: linear-gradient(135deg, #0057A8 0%, #043A74 55%, #041E42 100%);
    border: 1px solid var(--hero-border);
    border-radius: 20px;
    padding: 2rem 2.4rem 2.2rem 2.4rem;
    color: white;
    margin-bottom: 1.5rem;
    box-shadow: 0 12px 30px rgba(0, 113, 206, 0.25);
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -120px;
    right: -80px;
    width: 420px;
    height: 420px;
    background: radial-gradient(circle, rgba(255,194,32,0.22) 0%, transparent 65%);
    pointer-events: none;
}
.hero::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 6px;
    background: linear-gradient(90deg, #FFC220 0%, #FFA000 100%);
}
.hero-inner {
    display: flex;
    align-items: center;
    gap: 1.6rem;
    position: relative;
    z-index: 1;
}
.hero-spark {
    flex-shrink: 0;
    filter: drop-shadow(0 6px 16px rgba(255,194,32,0.55));
}
.hero-text {
    min-width: 0;
}
.hero .hero-text h1 {
    color: #FFFFFF !important;
    margin: 0 !important;
    padding: 0 !important;
    font-size: 1.7rem !important;
    text-shadow: 0 2px 8px rgba(0,0,0,0.15);
}
.stApp .hero .hero-text p {
    color: #E8F2FC !important;
    margin: 0.5rem 0 0 0 !important;
    font-size: 1rem !important;
}
.stApp .hero .hero-text .slogan {
    color: #FFC220 !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 700 !important;
    font-style: italic;
    font-size: 0.95rem !important;
    margin-top: 0.7rem !important;
}
.stApp .hero .hero-text .meta {
    color: #C4DBF0 !important;
    font-size: 0.85rem !important;
    margin-top: 0.5rem !important;
    line-height: 1.5;
}

/* ============================== INTERPRETASI & CATATAN ============== */
.interp {
    background: linear-gradient(135deg, var(--interp-bg1) 0%, var(--interp-bg2) 100%);
    border-left: 5px solid #0071CE;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin: 1rem 0;
    color: var(--interp-text) !important;
    box-shadow: 0 3px 12px var(--shadow);
    line-height: 1.6;
}
.interp > b:first-child {
    color: var(--interp-title) !important;
    font-family: 'Poppins', sans-serif;
    font-size: 0.8rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1px;
    display: block;
    margin-bottom: 0.4rem;
}
.note {
    background: linear-gradient(135deg, var(--note-bg1) 0%, var(--note-bg2) 100%);
    border-left: 5px solid #FFC220;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin: 1rem 0;
    color: var(--note-text) !important;
    box-shadow: 0 3px 12px var(--shadow);
    line-height: 1.6;
}
.note b {
    color: var(--note-title) !important;
    font-family: 'Poppins', sans-serif;
    font-size: 0.8rem;
    font-weight: 800;
    text-transform: uppercase;
}

/* ============================== KARTU KEPUTUSAN (PUSAT KEPUTUSAN) === */
.dec-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    margin-bottom: 0.95rem;
    box-shadow: 0 4px 14px var(--shadow);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.dec-card:hover {
    transform: translateY(-2px);
}
.dec-card.prio-tinggi {
    border-left: 5px solid #DE1C24;
}
.dec-card.prio-menengah {
    border-left: 5px solid #FFA000;
}
.dec-card.prio-rendah {
    border-left: 5px solid #2A8703;
}
.dec-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.55rem;
}
.dec-num {
    font-family: 'Poppins', sans-serif;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: var(--accent-text);
}
.dec-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.dec-badge {
    font-family: 'Poppins', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    line-height: 1.3;
}
.dec-badge.tinggi {
    background: var(--badge-hi-bg);
    color: var(--badge-hi-fg);
}
.dec-badge.menengah {
    background: var(--badge-md-bg);
    color: var(--badge-md-fg);
}
.dec-badge.rendah {
    background: var(--badge-lo-bg);
    color: var(--badge-lo-fg);
}
.dec-badge.area {
    background: var(--area-bg);
    color: var(--area-fg);
}
.dec-title {
    font-family: 'Poppins', sans-serif;
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--heading);
    margin: 0 0 0.75rem 0;
    line-height: 1.4;
}
.dec-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.85rem;
    margin-bottom: 0.7rem;
}
.dec-box {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
    font-size: 0.88rem;
    line-height: 1.55;
    color: var(--text);
}
.dec-box-label {
    font-family: 'Poppins', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--accent-text);
    margin-bottom: 0.3rem;
}
.dec-box ul {
    margin: 0.15rem 0 0 1.1rem;
    padding: 0;
}
.dec-box li {
    margin-bottom: 0.25rem;
}
.dec-kpi {
    font-size: 0.84rem;
    color: var(--muted);
    padding-top: 0.55rem;
    border-top: 1px dashed var(--border);
}
.dec-kpi strong {
    color: var(--heading);
}

/* ============================== METRICS (KPI) ======================= */
[data-testid="stMetric"] {
    background: var(--surface);
    border-radius: 14px;
    padding: 1.05rem 1.2rem;
    border: 1px solid var(--border);
    border-top: 4px solid var(--accent-fill);
    box-shadow: 0 4px 14px var(--shadow);
    transition: transform 0.2s ease, border-top-color 0.2s ease;
    box-sizing: border-box;
    min-height: 7.6rem;
    height: auto !important;
    overflow: visible;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-top-color: #FFC220;
}
.stApp [data-testid="stMetricLabel"],
.stApp [data-testid="stMetricLabel"] * {
    font-family: 'Poppins', sans-serif !important;
    color: var(--muted) !important;
    font-size: 0.75rem !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    white-space: normal !important;
    line-height: 1.3 !important;
    overflow-wrap: anywhere;
}
.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricValue"] * {
    font-family: 'Poppins', sans-serif !important;
    color: var(--accent-text) !important;
    font-size: clamp(1.25rem, 1rem + 0.7vw, 1.6rem) !important;
    font-weight: 800 !important;
    white-space: nowrap !important;
    line-height: 1.25 !important;
}
.stApp [data-testid="stMetricDelta"],
.stApp [data-testid="stMetricDelta"] * {
    color: var(--muted) !important;
    font-size: 0.8rem !important;
    white-space: normal !important;
}

/* ============================== SIDEBAR ============================= */
[data-testid="stSidebar"] {
    background: var(--sidebar-bg) !important;
    border-right: 1px solid var(--border);
    box-shadow: 2px 0 12px var(--shadow);
}
[data-testid="stSidebar"] h2 {
    color: var(--accent-text) !important;
    font-size: 1.2rem !important;
    border-bottom: 3px solid #FFC220;
    display: block;
    width: fit-content;
    max-width: 100%;
    padding-bottom: 0.4rem;
    margin-bottom: 0.9rem;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div:first-child {
    max-height: 9.5rem;
    overflow-y: auto;
}

/* ============================== EXPANDER ============================ */
[data-testid="stExpander"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
[data-testid="stExpander"] details {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 10px var(--shadow);
    overflow: hidden;
}
[data-testid="stExpander"] summary {
    background: var(--surface-2) !important;
    padding: 0.75rem 1rem !important;
    border-radius: 12px !important;
}
[data-testid="stExpander"] details[open] > summary {
    border-bottom: 1px solid var(--border);
    border-bottom-left-radius: 0 !important;
    border-bottom-right-radius: 0 !important;
}
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stExpander"] summary * {
    color: var(--accent-text) !important;
    font-weight: 600 !important;
}

/* ============================== INPUT, SELECT & UPLOADER ============ */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="base-input"],
textarea {
    background-color: var(--input-bg) !important;
    border-color: var(--border-strong) !important;
}
.stApp [data-baseweb="select"] input,
.stApp [data-baseweb="base-input"] input,
.stApp [data-baseweb="select"] > div {
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text);
}
.stApp [data-baseweb="select"] svg {
    fill: var(--muted) !important;
}
::placeholder {
    color: var(--subtle) !important;
    opacity: 1;
}

/* Dropdown & tooltip */
[data-baseweb="popover"] > div,
[data-baseweb="popover"] [data-baseweb="menu"],
[data-baseweb="popover"] ul {
    background: var(--surface) !important;
    color: var(--text) !important;
    border: 1px solid var(--border-strong) !important;
}
[data-baseweb="popover"] li,
[data-baseweb="popover"] [role="option"] {
    background: transparent !important;
    color: var(--text) !important;
}
[data-baseweb="popover"] li:hover,
[data-baseweb="popover"] [role="option"]:hover,
[data-baseweb="popover"] [aria-selected="true"] {
    background: var(--tab-active-bg) !important;
    color: var(--accent-text) !important;
}
.stApp [data-testid="stTooltipContent"],
[data-testid="stTooltipContent"] *,
[data-baseweb="popover"] p {
    color: var(--text) !important;
}

/* File Uploader (Sidebar) */
[data-testid="stFileUploaderDropzone"] {
    background: var(--surface-2) !important;
    border: 1.5px dashed var(--border-strong) !important;
    border-radius: 12px !important;
}
[data-testid="stFileUploaderDropzone"] *,
[data-testid="stFileUploader"] small {
    color: var(--muted) !important;
}
[data-testid="stFileUploaderDropzone"] svg {
    fill: var(--accent-text) !important;
}
[data-testid="stFileUploaderDropzone"] button {
    background: var(--surface) !important;
    border: 1px solid var(--border-strong) !important;
}
.stApp [data-testid="stFileUploaderDropzone"] button,
.stApp [data-testid="stFileUploaderDropzone"] button * {
    color: var(--heading) !important;
    font-weight: 600 !important;
}
[data-testid="stFileUploaderFile"] *,
[data-testid="stFileUploaderFileName"] {
    color: var(--text) !important;
}

/* Slider */
[data-testid="stSliderThumbValue"] {
    color: var(--accent-text) !important;
}
[data-testid="stSliderTickBarMin"],
[data-testid="stSliderTickBarMax"] {
    color: var(--muted) !important;
}

/* ============================== MULTISELECT TAG ===================== */
[data-baseweb="tag"] {
    background-color: #0071CE !important;
    border: none !important;
    border-radius: 6px !important;
}
.stApp [data-baseweb="tag"] span,
.stApp [data-baseweb="tag"] svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    font-family: 'Inter', sans-serif !important;
}

/* ============================== TABS ================================ */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: var(--surface) !important;
    padding: 6px 8px 0 8px !important;
    border-radius: 12px 12px 0 0 !important;
    border: 1px solid var(--border);
    border-bottom: 2px solid var(--border);
    margin-bottom: 1.4rem;
    overflow-x: auto;
    flex-wrap: nowrap;
    scrollbar-width: thin;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 10px 18px !important;
    font-family: 'Poppins', sans-serif !important;
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    color: var(--tab-text) !important;
    white-space: nowrap;
    flex-shrink: 0;
    transition: all 0.2s ease;
}
.stApp .stTabs [data-baseweb="tab"] p,
.stApp .stTabs [data-baseweb="tab"] span,
.stApp .stTabs [data-baseweb="tab"] * {
    color: inherit !important;
    font-family: inherit !important;
    font-weight: inherit !important;
}
.stTabs [data-baseweb="tab"]:hover {
    color: var(--accent-text) !important;
    background: var(--tab-hover-bg) !important;
}
.stTabs [aria-selected="true"] {
    background: var(--tab-active-bg) !important;
    color: var(--tab-active-text) !important;
    border-bottom: 3px solid var(--accent-text) !important;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

/* ============================== WRAPPER KOMPONEN ==================== */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface);
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    box-shadow: 0 4px 14px var(--shadow);
}
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 8px;
    box-shadow: 0 3px 12px var(--shadow);
    overflow: hidden;
}
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] * {
    color: var(--muted) !important;
}

/* Notifikasi / Alert */
.stApp [data-testid="stAlert"] {
    background: var(--interp-bg1) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 12px !important;
}
.stApp [data-testid="stAlert"] * {
    color: var(--text) !important;
}

/* ============================== TOMBOL UNDUH ======================== */
[data-testid="stDownloadButton"] button {
    background: #0071CE !important;
    border: 1px solid #0071CE !important;
    border-radius: 10px !important;
    padding: 0.55rem 1.1rem !important;
    transition: background 0.2s ease;
}
.stApp [data-testid="stDownloadButton"] button,
.stApp [data-testid="stDownloadButton"] button * {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
[data-testid="stDownloadButton"] button:hover {
    background: #0057A8 !important;
    border-color: #0057A8 !important;
}

/* ============================== SCROLLBAR & LAIN-LAIN =============== */
hr {
    border-top: 1px dashed var(--hr) !important;
    margin: 1.5rem 0 !important;
}
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}
::-webkit-scrollbar-track {
    background: var(--scroll-track);
}
::-webkit-scrollbar-thumb {
    background: var(--scroll-thumb);
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #0071CE;
}
#MainMenu, footer {
    visibility: hidden;
}

/* ============================== RESPONSIF =========================== */
@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"], .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }
    .hero {
        padding: 1.3rem 1.2rem 1.5rem 1.2rem;
        border-radius: 16px;
    }
    .hero-inner {
        flex-direction: column;
        align-items: flex-start;
        gap: 1rem;
    }
    .hero-spark {
        width: 48px;
        height: 48px;
    }
    .hero .hero-text h1 {
        font-size: 1.35rem !important;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 8px 12px !important;
        font-size: 0.82rem !important;
    }
    .st-key-dark_mode {
        justify-content: flex-start;
    }
    .dec-grid {
        grid-template-columns: 1fr;
    }
}
"""

DARK_EXTRA_CSS = r"""
/* ---------- Dropdown gelap ---------- */
[data-baseweb="popover"] > div,
[data-baseweb="popover"] [data-baseweb="menu"],
[data-baseweb="popover"] ul {
    background: var(--surface-2) !important;
}

/* ---------- Tabel gelap ---------- */
[data-testid="stDataFrame"] {
    padding: 0 !important;
}
[data-testid="stDataFrameResizable"] {
    filter: invert(0.92) hue-rotate(180deg);
    border-radius: 12px;
}
[data-testid="stDataFrame"]:not(:has([data-testid="stDataFrameResizable"])) canvas {
    filter: invert(0.92) hue-rotate(180deg);
}
"""


def build_css(dark: bool) -> str:
    """Susun CSS lengkap dengan formatting yang bersih dan valid."""
    pal = PALETTE_DARK if dark else PALETTE_LIGHT
    vars_css = "\n".join(f"    --{k.replace('_', '-')}: {v};" for k, v in pal.items())
    scheme = "dark" if dark else "light"
    root = f":root {{\n{vars_css}\n    color-scheme: {scheme};\n}}\n"

    css = BASE_CSS + ("\n" + DARK_EXTRA_CSS if dark else "")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    lines = [line.strip() for line in css.splitlines() if line.strip()]
    clean_css = "\n".join(lines)

    font_url = (
        "@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800"
        "&family=Inter:wght@400;500;600;700&display=swap');"
    )
    return f"<style>\n{font_url}\n{root}\n{clean_css}\n</style>"


st.markdown(build_css(DARK_MODE), unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# TOMBOL MODE TERANG / GELAP
# ----------------------------------------------------------------------------
_bar_left, _bar_right = st.columns([7, 2])
with _bar_right:
    (st.toggle if hasattr(st, "toggle") else st.checkbox)(
        "🌙 Mode gelap",
        key="dark_mode",
        on_change=_sync_theme_query,
        help="Beralih antara tampilan terang dan gelap.",
    )

st.markdown(
    """
    <div class="hero">
      <div class="hero-inner">
        <svg class="hero-spark" viewBox="0 0 100 100" width="64" height="64" aria-hidden="true">
          <g fill="#FFC220" transform="translate(50 50)">
            <rect x="-4.5" y="-46" width="9" height="22" rx="4.5"/>
            <rect x="-4.5" y="24" width="9" height="22" rx="4.5"/>
            <g transform="rotate(60)">
              <rect x="-4.5" y="-46" width="9" height="22" rx="4.5"/>
              <rect x="-4.5" y="24" width="9" height="22" rx="4.5"/>
            </g>
            <g transform="rotate(120)">
              <rect x="-4.5" y="-46" width="9" height="22" rx="4.5"/>
              <rect x="-4.5" y="24" width="9" height="22" rx="4.5"/>
            </g>
          </g>
        </svg>
        <div class="hero-text">
          <h1>Decision Making for Walmart</h1>
          <p>Dashboard Pendukung Pengambilan Keputusan Berbasis Data Penjualan Mingguan</p>
          <div class="slogan">✦ Save Money. Live Better.</div>
          <div class="meta">Kelompok 2 &middot; Bryan, Hizkia, Rico, Grace, Loyar &nbsp;·&nbsp; Business Intelligence / Analitik Data</div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# HELPER TAMPILAN
# ----------------------------------------------------------------------------
def show(fig, height=420, wrap=70):
    """Tampilkan grafik Plotly sesuai mode tampilan."""
    T = PLOT
    raw = (fig.layout.title.text or "") if fig.layout.title is not None else ""
    raw = str(raw).replace("<b>", "").replace("</b>", "").replace("<br>", " ")
    lines = textwrap.wrap(raw, width=wrap) or []
    title_html = "<b>" + "<br>".join(lines) + "</b>" if lines else ""

    n_leg = sum(1 for tr in fig.data
                if getattr(tr, "showlegend", None) is not False and getattr(tr, "name", None))
    has_legend = n_leg >= 2
    top = 26 + 20 * max(len(lines), 1) + (40 if has_legend else 0)

    fig.update_layout(
        template=T["template"],
        height=height,
        margin=dict(l=12, r=16, t=top, b=14),
        title=dict(
            text=title_html, x=0, xref="container", xanchor="left",
            y=1, yref="container", yanchor="top", pad=dict(t=14, l=6),
            font=dict(family="Poppins, sans-serif", size=15, color=T["heading"]),
        ),
        showlegend=has_legend,
        legend=dict(
            orientation="h", x=0, xanchor="left", y=1.0, yanchor="bottom",
            title=dict(text=""),
            bgcolor=T["legend_bg"], bordercolor=T["legend_border"], borderwidth=1,
            font=dict(family="Inter, sans-serif", size=12, color=T["text"]),
        ),
        font=dict(family="Inter, sans-serif", size=12, color=T["text"]),
        plot_bgcolor=T["paper"],
        paper_bgcolor=T["paper"],
        hoverlabel=dict(bgcolor=T["hover_bg"], bordercolor=T["hover_border"],
                        font=dict(family="Inter, sans-serif", color=T["text"])),
        modebar=dict(bgcolor="rgba(0,0,0,0)", color=T["tick"], activecolor=T["accent"]),
    )
    axis_style = dict(
        gridcolor=T["grid"], linecolor=T["axis"], zerolinecolor=T["zero"],
        tickfont=dict(family="Inter, sans-serif", color=T["tick"], size=11),
        title_font=dict(family="Inter, sans-serif", color=T["tick"], size=12),
        title_standoff=8,
        automargin=True,
    )
    if not DARK_MODE:
        fig.for_each_trace(lambda t: t.update(marker_line_color="#B27B00", marker_line_width=1)
                           if t.type == "bar" and getattr(t.marker, "color", None) == WALMART_YELLOW else None)
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)

    cfg = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
    try:
        st.plotly_chart(fig, width="stretch", theme=None, config=cfg)
    except Exception:
        st.plotly_chart(fig, use_container_width=True, theme=None, config=cfg)


def table(df, **kwargs):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def fmt_usd(x, d=1):
    if x is None or pd.isna(x):
        return "-"
    ax = abs(x)
    if ax >= 1e9:
        return f"${x / 1e9:,.{d}f}B"
    if ax >= 1e6:
        return f"${x / 1e6:,.{d}f}M"
    if ax >= 1e3:
        return f"${x / 1e3:,.0f}K"
    return f"${x:,.0f}"


def money(value):
    if value is None or pd.isna(value):
        return "-"
    return f"${value:,.0f}"


def pct(x, d=1, sign=True):
    if x is None or pd.isna(x):
        return "-"
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def percent(value):
    if value is None or pd.isna(value):
        return "-"
    return f"{value:+.2f}%"


def md_to_html(text: str) -> str:
    """Konversi sintaks bold Markdown (**teks**) menjadi tag HTML <strong> agar tidak tampil mentah."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", str(text))


def interpretasi(judul, teks):
    st.markdown(
        f'<div class="interp"><b>💡 {md_to_html(judul)}</b>{md_to_html(teks)}</div>',
        unsafe_allow_html=True,
    )


def catatan(teks):
    st.markdown(
        f'<div class="note"><b>Catatan</b><br>{md_to_html(teks)}</div>',
        unsafe_allow_html=True,
    )


def render_decision_card(idx: int, d: dict):
    """Render kartu keputusan ringkas & terstruktur menggunakan HTML bersih (tanpa raw markdown)."""
    prio = d["prio"]
    prio_cls = {"Tinggi": "tinggi", "Menengah": "menengah", "Rendah": "rendah"}.get(prio, "menengah")
    prio_icon = {"Tinggi": "🔴", "Menengah": "🟠", "Rendah": "🟢"}.get(prio, "🟠")

    aksi_items = "".join(f"<li>{md_to_html(a)}</li>" for a in d["aksi"])
    html = (
        f'<div class="dec-card prio-{prio_cls}">'
        f'<div class="dec-head">'
        f'<span class="dec-num">Keputusan #{idx}</span>'
        f'<div class="dec-badges">'
        f'<span class="dec-badge {prio_cls}">{prio_icon} Prioritas {prio}</span>'
        f'<span class="dec-badge area">{md_to_html(d["area"])}</span>'
        f'</div>'
        f'</div>'
        f'<div class="dec-title">{md_to_html(d["keputusan"])}</div>'
        f'<div class="dec-grid">'
        f'<div class="dec-box">'
        f'<div class="dec-box-label">Bukti Utama</div>'
        f'<div>{md_to_html(d["bukti"])}</div>'
        f'</div>'
        f'<div class="dec-box">'
        f'<div class="dec-box-label">Langkah Tindakan</div>'
        f'<ul>{aksi_items}</ul>'
        f'</div>'
        f'</div>'
        f'<div class="dec-kpi"><strong>KPI Pemantauan:</strong> {md_to_html(d["kpi"])}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def divider():
    st.markdown("---")


# ----------------------------------------------------------------------------
# PEMUATAN DATA
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_data(src):
    df = pd.read_csv(src)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing)}")
    df["Date"] = pd.to_datetime(df["Date"])
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    df["Week"] = df["Date"].dt.isocalendar().week.astype(int)
    return df.sort_values(["Store", "Date"]).reset_index(drop=True)


# ----------------------------------------------------------------------------
# FUNGSI ANALISIS
# ----------------------------------------------------------------------------
def data_coverage(df):
    """Ringkas cakupan bulan & jumlah pekan untuk setiap tahun pada dataset."""
    rows = []
    for y, g in df.groupby("Year"):
        months = sorted(g["Month"].unique())
        m_range = f"{MONTH_ID[months[0]]}–{MONTH_ID[months[-1]]}" if len(months) > 1 else MONTH_ID[months[0]]
        rows.append(dict(
            Tahun=int(y),
            Periode=f"{m_range} {int(y)}",
            Pekan=int(g["Date"].nunique()),
            Lengkap_Nov_Des={11, 12}.issubset(set(months)),
        ))
    return pd.DataFrame(rows)


def weekly_table(df):
    w = (df.groupby("Date")
           .agg(Sales=("Weekly_Sales", "mean"),
                Total=("Weekly_Sales", "sum"),
                Holiday=("Holiday_Flag", "max"))
           .reset_index())
    w["Year"] = w["Date"].dt.year
    w["Month"] = w["Date"].dt.month
    w["Week"] = w["Date"].dt.isocalendar().week.astype(int)
    w["Tanggal"] = w["Date"].apply(fmt_date)
    w["Keterangan"] = np.where(
        w["Holiday"] == 1,
        w["Month"].map(HOLIDAY_NAMES).fillna("Pekan libur"),
        np.where((w["Month"] == 12) & (w["Date"].dt.day.between(15, 25)),
                 "Puncak Pra-Natal (tanpa flag libur)", "Pekan biasa"),
    )
    return w


def store_summary(df):
    g = (df.groupby("Store").Weekly_Sales
           .agg(Total="sum", Rata2="mean", Std="std").reset_index())
    g["CV"] = g["Std"] / g["Rata2"]
    g = g.sort_values("Total", ascending=False).reset_index(drop=True)
    g["Share"] = g["Total"] / g["Total"].sum()
    g["CumShare"] = g["Share"].cumsum()
    prev = g["CumShare"] - g["Share"]
    g["Kelas"] = np.select([prev < 0.70, prev < 0.90], ["A", "B"], "C")
    return g


def store_growth(df):
    core = df[df["Month"].between(2, 10)]
    p = core.pivot_table(index="Store", columns="Year",
                         values="Weekly_Sales", aggfunc="mean")
    ys = sorted(p.
