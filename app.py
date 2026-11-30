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


# Nilai awal diambil dari URL; setelahnya dikendalikan oleh tombol toggle (key="dark_mode").
# Status dibaca SEBELUM CSS dibuat, sehingga seluruh halaman langsung memakai mode yang dipilih.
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
    border="#E6ECF3", border_strong="#CBD5E0",
    text="#2E2F32", muted="#4A5568", subtle="#64748B",
    heading="#041E42", accent_text="#0071CE", accent_fill="#0071CE",
    shadow="rgba(4, 30, 66, 0.05)", header_bg="rgba(255, 255, 255, 0.85)", hero_border="transparent",
    interp_bg1="#EAF4FC", interp_bg2="#F5FAFE", interp_text="#1A2B4A", interp_title="#0065BA",
    note_bg1="#FFF8E1", note_bg2="#FFF3C4", note_text="#5C4400", note_title="#8A5A00",
    tab_text="#64748B", tab_hover_bg="#F8FAFD", tab_active_bg="#EAF4FC", tab_active_text="#0065BA",
    scroll_track="#F1F5F9", scroll_thumb="#78B9E7", hr="#CBD5E0",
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
    tab_text="#9FB3CC", tab_hover_bg="#182D4A", tab_active_bg="rgba(0, 113, 206, 0.30)", tab_active_text="#FFFFFF",
    scroll_track="#0D1B2F", scroll_thumb="#3A5A85", hr="#3A5A85",
)

# Palet grafik Plotly (grafik tidak membaca CSS, sehingga perlu diatur terpisah)
PLOT_LIGHT = dict(
    template="plotly_white", paper="#FFFFFF", text="#2E2F32", heading="#041E42", tick="#4A5568",
    grid="#EEF2F7", axis="#CBD5E0", zero="#E2E8F0", legend_bg="rgba(255, 255, 255, 0.92)",
    legend_border="#E6ECF3", hover_bg="#FFFFFF", hover_border="#CBD5E0", accent="#0071CE",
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
html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
p, li, .stMarkdown, label, .stText { font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }
[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded { font-family: 'Material Symbols Rounded', 'Material Icons' !important; }

/* ============================== LATAR & TATA LETAK ================== */
.stApp {
    background:
        radial-gradient(circle at 0% 0%, var(--glow1) 0%, transparent 45%),
        radial-gradient(circle at 100% 100%, var(--glow2) 0%, transparent 45%),
        linear-gradient(180deg, var(--bg1) 0%, var(--bg2) 100%);
    background-attachment: fixed;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent !important; }
[data-testid="stHeader"] {
    background: var(--header-bg) !important;
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
}
.stApp [data-testid="stHeader"] button, .stApp [data-testid="stHeader"] a, .stApp [data-testid="stToolbar"] * { color: var(--muted) !important; }
[data-testid="stHeaderActionElements"] { display: none !important; }
[data-testid="stMainBlockContainer"], .block-container {
    padding-top: 4.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1400px;
}

/* Tombol toggle mode: rata kanan, tidak terpotong */
.st-key-dark_mode { display: flex; justify-content: flex-end; margin-bottom: -0.2rem; }
.st-key-dark_mode label { margin: 0; }
.st-key-dark_mode p { font-weight: 600; white-space: nowrap; font-size: 0.92rem; }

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
    top: -120px; right: -80px;
    width: 420px; height: 420px;
    background: radial-gradient(circle, rgba(255,194,32,0.22) 0%, transparent 65%);
    pointer-events: none;
}
.hero::after {
    content: '';
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 6px;
    background: linear-gradient(90deg, #FFC220 0%, #FFA000 100%);
}
.hero-inner { display: flex; align-items: center; gap: 1.6rem; position: relative; z-index: 1; }
.hero-spark { flex-shrink: 0; filter: drop-shadow(0 6px 16px rgba(255,194,32,0.55)); }
.hero-text { min-width: 0; }
.hero .hero-text h1 {
    color: #FFFFFF !important;
    margin: 0 !important;
    padding: 0 !important;
    font-size: 1.7rem !important;
    text-shadow: 0 2px 8px rgba(0,0,0,0.15);
}
.hero .hero-text p { color: #E8F2FC !important; margin: 0.5rem 0 0 0 !important; font-size: 1rem !important; }
.hero .hero-text .slogan {
    color: #FFC220 !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 700 !important;
    font-style: italic;
    font-size: 0.95rem !important;
    margin-top: 0.7rem !important;
}
.hero .hero-text .meta { color: #C4DBF0 !important; font-size: 0.85rem !important; margin-top: 0.5rem !important; line-height: 1.5; }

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
[data-testid="stMetric"]:hover { transform: translateY(-2px); border-top-color: #FFC220; }
.stApp [data-testid="stMetricLabel"], .stApp [data-testid="stMetricLabel"] * {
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
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricValue"] * {
    font-family: 'Poppins', sans-serif !important;
    color: var(--accent-text) !important;
    font-size: clamp(1.25rem, 1rem + 0.7vw, 1.6rem) !important;
    font-weight: 800 !important;
    white-space: nowrap !important;
    line-height: 1.25 !important;
}
.stApp [data-testid="stMetricDelta"], .stApp [data-testid="stMetricDelta"] * {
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
[data-testid="stSidebar"] [data-baseweb="select"] > div:first-child { max-height: 9.5rem; overflow-y: auto; }

/* ============================== EXPANDER ============================ */
[data-testid="stExpander"] { background: transparent !important; border: none !important; box-shadow: none !important; }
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
.stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary * {
    color: var(--accent-text) !important;
    font-weight: 600 !important;
}

/* ============================== MULTISELECT TAG ===================== */
[data-baseweb="tag"] { background-color: #0071CE !important; border: none !important; border-radius: 6px !important; }
.stApp [data-baseweb="tag"] span, .stApp [data-baseweb="tag"] svg { color: #FFFFFF !important; fill: #FFFFFF !important; font-family: 'Inter', sans-serif !important; }

/* ============================== TABS ================================ */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: transparent !important;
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
.stApp .stTabs [data-baseweb="tab"] p, .stApp .stTabs [data-baseweb="tab"] * { color: inherit !important; font-family: inherit !important; font-weight: inherit !important; }
.stTabs [data-baseweb="tab"]:hover { color: var(--accent-text) !important; background: var(--tab-hover-bg) !important; }
.stTabs [aria-selected="true"] {
    background: var(--tab-active-bg) !important;
    color: var(--tab-active-text) !important;
    border-bottom: 3px solid var(--accent-text) !important;
}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }

/* ============================== WRAPPER KOMPONEN ==================== */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface);
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    box-shadow: 0 4px 14px var(--shadow);
}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 8px;
    box-shadow: 0 3px 12px var(--shadow);
    overflow: hidden;
}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] * { color: var(--muted) !important; }

/* ============================== TOMBOL UNDUH ======================== */
[data-testid="stDownloadButton"] button {
    background: #0071CE !important;
    border: 1px solid #0071CE !important;
    border-radius: 10px !important;
    padding: 0.55rem 1.1rem !important;
    transition: background 0.2s ease;
}
.stApp [data-testid="stDownloadButton"] button, .stApp [data-testid="stDownloadButton"] button * { color: #FFFFFF !important; font-weight: 600 !important; }
[data-testid="stDownloadButton"] button:hover { background: #0057A8 !important; border-color: #0057A8 !important; }

/* ============================== SCROLLBAR & LAIN-LAIN =============== */
hr { border-top: 1px dashed var(--hr) !important; margin: 1.5rem 0 !important; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: var(--scroll-track); }
::-webkit-scrollbar-thumb { background: var(--scroll-thumb); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #0071CE; }
#MainMenu, footer { visibility: hidden; }

/* ============================== RESPONSIF =========================== */
@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"], .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
    .hero { padding: 1.3rem 1.2rem 1.5rem 1.2rem; border-radius: 16px; }
    .hero-inner { flex-direction: column; align-items: flex-start; gap: 1rem; }
    .hero-spark { width: 48px; height: 48px; }
    .hero .hero-text h1 { font-size: 1.35rem !important; }
    .stTabs [data-baseweb="tab"] { padding: 8px 12px !important; font-size: 0.82rem !important; }
    .st-key-dark_mode { justify-content: flex-start; }
}
"""

DARK_EXTRA_CSS = r"""
/* ---------- Teks umum ---------- */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stSidebar"] { color: var(--text) !important; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] ol, [data-testid="stMarkdownContainer"] ul,
[data-testid="stMarkdownContainer"] strong { color: var(--text) !important; }
[data-testid="stMarkdownContainer"] code { background: rgba(255,255,255,0.08) !important; color: #FFC220 !important; }
.stApp label, .stApp [data-testid="stWidgetLabel"], .stApp [data-testid="stWidgetLabel"] * { color: var(--text) !important; }
.stApp .hero .hero-text p { color: #E8F2FC !important; }
.stApp .hero .hero-text .slogan { color: #FFC220 !important; }
.stApp .hero .hero-text .meta { color: #C4DBF0 !important; }

/* ---------- Input, select, multiselect ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="base-input"], textarea {
    background-color: var(--input-bg) !important;
    border-color: var(--border-strong) !important;
}
.stApp [data-baseweb="select"] input, .stApp [data-baseweb="base-input"] input, .stApp [data-baseweb="select"] > div {
    color: var(--text) !important;
    -webkit-text-fill-color: var(--text);
}
.stApp [data-baseweb="select"] svg { fill: var(--muted) !important; }
.stApp [data-baseweb="tag"] svg { fill: #FFFFFF !important; }
::placeholder { color: var(--subtle) !important; opacity: 1; }

/* ---------- Dropdown & tooltip ---------- */
[data-baseweb="popover"] > div, [data-baseweb="popover"] [data-baseweb="menu"], [data-baseweb="popover"] ul {
    background: var(--surface-2) !important;
    color: var(--text) !important;
    border-color: var(--border-strong) !important;
}
[data-baseweb="popover"] li, [data-baseweb="popover"] [role="option"] { background: transparent !important; color: var(--text) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] [role="option"]:hover, [data-baseweb="popover"] [aria-selected="true"] {
    background: rgba(0, 113, 206, 0.32) !important;
}
.stApp [data-testid="stTooltipContent"], [data-testid="stTooltipContent"] *, [data-baseweb="popover"] p { color: var(--text) !important; }

/* ---------- Slider ---------- */
[data-testid="stSliderThumbValue"] { color: var(--accent-text) !important; }
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] { color: var(--muted) !important; }

/* ---------- Uploader ---------- */
[data-testid="stFileUploaderDropzone"] {
    background: var(--input-bg) !important;
    border: 1px dashed var(--border-strong) !important;
    border-radius: 12px !important;
}
[data-testid="stFileUploaderDropzone"] *, [data-testid="stFileUploader"] small { color: var(--muted) !important; }
[data-testid="stFileUploaderDropzone"] svg { fill: var(--muted) !important; }
[data-testid="stFileUploaderDropzone"] button {
    background: var(--surface) !important;
    border: 1px solid var(--border-strong) !important;
}
.stApp [data-testid="stFileUploaderDropzone"] button, .stApp [data-testid="stFileUploaderDropzone"] button * { color: var(--text) !important; }
[data-testid="stFileUploaderFile"] *, [data-testid="stFileUploaderFileName"] { color: var(--text) !important; }

/* ---------- Notifikasi ---------- */
.stApp [data-testid="stAlert"] {
    background: rgba(0, 113, 206, 0.16) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 12px !important;
}
.stApp [data-testid="stAlert"] * { color: var(--text) !important; }

/* ---------- Tabel ---------- */
[data-testid="stDataFrame"] { padding: 0 !important; }
[data-testid="stDataFrameResizable"] { filter: invert(0.92) hue-rotate(180deg); border-radius: 12px; }
[data-testid="stDataFrame"]:not(:has([data-testid="stDataFrameResizable"])) canvas { filter: invert(0.92) hue-rotate(180deg); }
"""


def build_css(dark: bool) -> str:
    """Susun CSS lengkap (font + variable warna + aturan dasar + tambahan mode gelap)."""
    pal = PALETTE_DARK if dark else PALETTE_LIGHT
    root = ":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in pal.items())
    root += "color-scheme:dark;}" if dark else "color-scheme:light;}"
    css = BASE_CSS + (DARK_EXTRA_CSS if dark else "")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css).strip()
    font_url = ("@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800"
                "&family=Inter:wght@400;500;600;700&display=swap');")
    return f"<style>{font_url}{root}{css}</style>"


st.markdown(build_css(DARK_MODE), unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# TOMBOL MODE TERANG / GELAP (kanan atas, tepat di atas hero)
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


def pct(x, d=1, sign=True):
    if x is None or pd.isna(x):
        return "-"
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def interpretasi(judul, teks):
    st.markdown(
        f'<div class="interp"><b>💡 {judul}</b>{teks}</div>',
        unsafe_allow_html=True,
    )


def catatan(teks):
    st.markdown(f'<div class="note"><b>📌 Catatan Metodologis</b><br>{teks}</div>',
                unsafe_allow_html=True)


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
    # Menggunakan periode Feb-Okt karena rentang bulan tersebut tersedia lengkap di semua tahun
    core = df[df["Month"].between(2, 10)]
    p = core.pivot_table(index="Store", columns="Year",
                         values="Weekly_Sales", aggfunc="mean")
    ys = sorted(p.columns.tolist())
    out = pd.DataFrame({"Store": p.index})
    out["Rata_Terakhir"] = p[ys[-1]].values if len(ys) >= 1 else np.nan
    out["Rata_Sebelum"] = p[ys[-2]].values if len(ys) >= 2 else np.nan
    out["G_last"] = out["Rata_Terakhir"] / out["Rata_Sebelum"] - 1
    if len(ys) >= 3:
        out["G_prev"] = p[ys[-2]].values / p[ys[-3]].values - 1
    else:
        out["G_prev"] = np.nan
    out.attrs["years"] = ys
    return out


def overall_growth(df):
    core = df[df["Month"].between(2, 10)]
    m = core.groupby("Year").Weekly_Sales.mean().sort_index()
    if len(m) < 2:
        return np.nan, m.index.tolist()
    return m.iloc[-1] / m.iloc[-2] - 1, m.index.tolist()


def seasonality(df):
    m = df.groupby("Month").Weekly_Sales.mean()
    return m / df.Weekly_Sales.mean() - 1


def holiday_events(df):
    w = weekly_table(df)
    nonhol = w[w.Holiday == 0]
    base_g = nonhol.Sales.mean()
    rows = []
    for _, r in w[w.Holiday == 1].iterrows():
        win = nonhol[(nonhol.Date >= r.Date - pd.Timedelta(days=28)) &
                     (nonhol.Date <= r.Date + pd.Timedelta(days=28))]
        base_l = win.Sales.mean() if len(win) else np.nan
        rows.append(dict(
            Date=r.Date,
            Event=HOLIDAY_NAMES.get(r.Date.month, "Libur lain"),
            Sales=r.Sales,
            Lift_Global=r.Sales / base_g - 1,
            Lift_Local=r.Sales / base_l - 1 if pd.notna(base_l) else np.nan,
        ))
    return pd.DataFrame(rows, columns=["Date", "Event", "Sales", "Lift_Global", "Lift_Local"])


def holiday_summary(ev):
    if ev.empty:
        return pd.DataFrame(columns=["Event", "Rata2_Toko", "Lift_Global", "Lift_Local", "N"])
    return (ev.groupby("Event")
              .agg(Rata2_Toko=("Sales", "mean"), Lift_Global=("Lift_Global", "mean"),
                   Lift_Local=("Lift_Local", "mean"), N=("Date", "count"))
              .reset_index().sort_values("Lift_Global", ascending=False))


def driver_table(df):
    d = df.copy()
    d["Indeks"] = d["Weekly_Sales"] / d.groupby("Store")["Weekly_Sales"].transform("mean")
    cols = ["Temperature", "Fuel_Price", "CPI", "Unemployment"]
    return pd.DataFrame({
        "Faktor": cols,
        "Korelasi dgn Penjualan": [d["Weekly_Sales"].corr(d[c]) for c in cols],
        "Korelasi dgn Indeks Toko": [d["Indeks"].corr(d[c]) for c in cols],
    }), d


def variance_explained(df):
    y = df["Weekly_Sales"]
    sst = ((y - y.mean()) ** 2).sum()
    store_mean = df.groupby("Store")["Weekly_Sales"].transform("mean")
    r2_store = 1 - ((y - store_mean) ** 2).sum() / sst if sst > 0 else np.nan
    idx = y / store_mean
    wk_mean = idx.groupby(df["Week"]).transform("mean")
    sst_i = ((idx - idx.mean()) ** 2).sum()
    r2_week = 1 - ((idx - wk_mean) ** 2).sum() / sst_i if sst_i > 0 else np.nan
    return r2_store, r2_week


def fmt_date(d):
    return f"{d.day} {MONTH_ID[d.month]} {d.year}"


def store_actions(ss, gr):
    m = ss.merge(gr[["Store", "Rata_Sebelum", "Rata_Terakhir", "G_last", "G_prev"]],
                 on="Store", how="left")
    # Estimasi selisih pendapatan tahunan (disetahunkan * 52 pekan) dibanding tahun sebelumnya
    m["Selisih_Tahunan"] = (m["Rata_Terakhir"] - m["Rata_Sebelum"]) * 52

    def act(r):
        g = r["G_last"]
        if pd.isna(g):
            return "⚪ Pantau"
        if r["Kelas"] == "A" and g < 0:
            return "🔴 Prioritaskan - audit penyebab penurunan"
        if r["Kelas"] == "A":
            return "🟢 Pertahankan - jaga stok & layanan"
        if g >= 0.03:
            return "🔵 Kembangkan - tambah stok/ruang & promo"
        if r["Kelas"] == "B" and g < 0:
            return "🟠 Perbaiki - tinjau assortment & promo lokal"
        if r["Kelas"] == "C" and g < 0:
            return "🟠 Evaluasi efisiensi biaya"
        return "⚪ Pantau"

    m["Rekomendasi"] = m.apply(act, axis=1)
    return m


def store_list(gr, n=5, ascending=True, ss=None):
    t = gr.dropna(subset=["G_last"]).sort_values("G_last", ascending=ascending).head(n)
    parts = []
    for _, r in t.iterrows():
        extra = ""
        if ss is not None:
            k = ss.loc[ss.Store == r.Store, "Kelas"]
            extra = f", kelas {k.iloc[0]}" if len(k) else ""
        parts.append(f"Toko {int(r.Store)} ({pct(r.G_last)}{extra})")
    return "; ".join(parts)


# ----------------------------------------------------------------------------
# MESIN KEPUTUSAN
# ----------------------------------------------------------------------------
def build_decisions(df):
    ss, gr = store_summary(df), store_growth(df)
    ev = holiday_events(df)
    hs = holiday_summary(ev)
    si = seasonality(df)
    w = weekly_table(df)
    drv, _ = driver_table(df)
    ys = gr.attrs.get("years", [])
    y_last, y_prev = (ys[-1], ys[-2]) if len(ys) >= 2 else ("?", "?")
    D = []

    def hs_val(name, col):
        r = hs[hs.Event == name]
        return r[col].iloc[0] if len(r) else np.nan

    # 1 — Thanksgiving
    tg_lift, tg_loc = hs_val("Thanksgiving", "Lift_Global"), hs_val("Thanksgiving", "Lift_Local")
    tg_sales = hs_val("Thanksgiving", "Rata2_Toko")
    if pd.notna(tg_lift):
        D.append(dict(
            prio="Tinggi", area="Inventori & Tenaga Kerja",
            keputusan=("Merekomendasikan pekan Thanksgiving dijadikan sebagai "
                       "prioritas utama dalam perencanaan inventori dan penjadwalan tenaga kerja."),
            bukti=(f"Berdasarkan pengolahan data, pekan Thanksgiving menghasilkan rata-rata "
                   f"{fmt_usd(tg_sales, 2)} per toko, yaitu {pct(tg_lift, 0, False)} di atas pekan "
                   f"non-libur dan {pct(tg_loc, 0, False)} di atas rata-rata empat pekan di sekitarnya. "
                   f"Pola ini konsisten pada seluruh tahun pengamatan "
                   f"({int(hs_val('Thanksgiving', 'N'))} pekan Thanksgiving), sehingga temuan ini dapat dinilai "
                   f"cukup andal sebagai dasar keputusan."),
            aksi=["Mengusulkan pemesanan stok untuk kategori permintaan tinggi dilakukan "
                  "3–4 pekan sebelum pekan Thanksgiving.",
                  "Penambahan jadwal karyawan dan kasir sementara pada pekan tersebut perlu "
                  "direncanakan lebih awal.",
                  "Anggaran promosi sebaiknya dipusatkan pada pekan Thanksgiving, bukan pada "
                  "pekan libur yang dampaknya lemah."],
            kpi="Tingkat stock-out, service level, dan perbandingan penjualan pekan Thanksgiving antar tahun."))

    # 2 — Puncak Natal & minggu pra-Natal
    dec_idx = si.get(12, np.nan)
    top = w.nlargest(5, "Total")
    unflag = top[top.Holiday == 0]
    if pd.notna(dec_idx):
        top_txt = ", ".join(f"{fmt_date(d)} ({fmt_usd(t)})" for d, t in zip(top.Date, top.Total)) if len(top) else "-"
        D.append(dict(
            prio="Tinggi", area="Perencanaan Puncak Musim",
            keputusan=("Menyarankan pembentukan 'kalender puncak' internal: pekan "
                       "pra-Natal perlu diperlakukan sebagai periode puncak meskipun tidak "
                       "tertandai oleh Holiday_Flag."),
            bukti=(f"Hasil analisis menunjukkan penjualan Desember {pct(dec_idx, 0, False)} di atas "
                   f"rata-rata keseluruhan. Pekan tertinggi: {top_txt}. "
                   f"{len(unflag)} dari {len(top)} pekan tertinggi tidak ditandai sebagai hari libur, "
                   f"yang berarti pekan pra-Natal tidak tertangkap oleh Holiday_Flag."),
            aksi=["Mengusulkan penambahan flag 'Pra-Natal' (pekan 3 dan 4 Desember) pada data "
                  "maupun model peramalan.",
                  "Kapasitas gudang, transportasi, dan tenaga kerja sebaiknya dikunci sejak awal November.",
                  "Rencana cadangan stok untuk toko kelas A perlu disiapkan sebelum 15 Desember."],
            kpi="Fill rate pekan pra-Natal, lembur karyawan, penjualan per toko."))

    # 3 — Januari & pasca-Natal
    jan_idx = si.get(1, np.nan)
    ny = hs_val("Natal / Akhir Tahun (pekan 30-31 Des)", "Lift_Global")
    if pd.notna(jan_idx):
        D.append(dict(
            prio="Menengah", area="Efisiensi Biaya",
            keputusan=("Merekomendasikan pengurangan stok dan jam kerja setelah Natal, "
                       "serta pemanfaatan Januari untuk clearance, pelatihan, dan perawatan toko."),
            bukti=(f"Data menunjukkan penjualan Januari {pct(abs(jan_idx), 0, False)} di bawah rata-rata "
                   f"keseluruhan{' (bulan terlemah)' if jan_idx == si.min() else ''}. "
                   f"Pekan 30-31 Desember tercatat {pct(ny, 0)} terhadap pekan non-libur, padahal "
                   f"ditandai sebagai pekan libur."),
            aksi=["Mengusulkan promo clearance akhir Desember untuk menghabiskan stok musiman.",
                  "Pesanan pembelian Januari sebaiknya diturunkan mengikuti indeks musiman.",
                  "Renovasi toko dan pelatihan staf sebaiknya dijadwalkan pada Januari."],
            kpi="Inventory turnover, labor cost ratio, sisa stok musiman."))

    # 4 — Lindungi toko kelas A
    nA = int((ss.Kelas == "A").sum())
    shareA = ss.loc[ss.Kelas == "A", "Share"].sum()
    top5 = ss.head(5)
    D.append(dict(
        prio="Tinggi", area="Alokasi Sumber Daya",
        keputusan=("Merekomendasikan prioritas alokasi stok, tenaga kerja, dan "
                   "investasi pada toko kelas A (prinsip Pareto)."),
        bukti=(f"Hasil klasifikasi ABC menunjukkan {nA} dari {len(ss)} toko (kelas A) menyumbang "
               f"{pct(shareA, 0, False)} penjualan. Lima toko teratas "
               f"({', '.join('Toko ' + str(int(s)) for s in top5.Store)}) menyumbang "
               f"{pct(top5.Share.sum(), 1, False)}, sedangkan 10 toko terbawah hanya "
               f"{pct(ss.tail(10).Share.sum(), 1, False)}."),
        aksi=["Mengusulkan target service level yang lebih tinggi untuk toko kelas A.",
              "Saat pasokan terbatas di musim puncak, toko kelas A perlu didahulukan.",
              "Pemantauan toko kelas A sebaiknya dilakukan mingguan dengan alert penurunan."],
        kpi="Penjualan toko kelas A, stock-out rate, kepuasan pelanggan."))

    # 5 — Toko menurun
    dec = gr[gr.G_last < 0]
    if len(gr.dropna(subset=["G_last"])):
        bigA = dec.merge(ss[["Store", "Kelas"]], on="Store")
        bigA = bigA[bigA.Kelas.isin(["A", "B"])]
        two = gr[(gr.G_last < 0) & (gr.G_prev < 0)]
        D.append(dict(
            prio="Tinggi", area="Perbaikan Kinerja Toko",
            keputusan=("Mengusulkan audit khusus pada toko yang menurun, terutama "
                       "toko bernilai besar atau yang turun dua tahun berturut-turut."),
            bukti=(f"Analisis pertumbuhan (Feb–Okt) menunjukkan {len(dec)} dari {len(gr)} toko "
                   f"mengalami penurunan pada {y_last} dibandingkan {y_prev}. "
                   f"Penurunan terbesar: {store_list(gr, 4, True, ss)}. "
                   f"Sebanyak {len(two)} toko turun dua tahun berturut-turut"
                   f"{' (' + ', '.join('Toko ' + str(int(s)) for s in two.Store) + ')' if len(two) else ''}, "
                   f"dan {len(bigA)} di antaranya tergolong kelas A/B sehingga berdampak besar pada pendapatan."),
            aksi=["Audit mencakup ketersediaan stok, assortment, harga kompetitor, dan kondisi lokal.",
                  "Praktik toko yang menurun sebaiknya dibandingkan dengan toko sebanding yang tumbuh.",
                  "Target pemulihan dapat ditetapkan untuk dua kuartal dengan evaluasi setiap bulan."],
            kpi="Pertumbuhan YoY toko, traffic, dan ketersediaan stok."))

    # 6 — Replikasi toko tumbuh
    if len(gr.dropna(subset=["G_last"])):
        D.append(dict(
            prio="Menengah", area="Pertumbuhan",
            keputusan=("Merekomendasikan pembelajaran dan replikasi praktik toko "
                       "dengan pertumbuhan tertinggi, sekaligus evaluasi potensi ekspansi kapasitas."),
            bukti=(f"Pertumbuhan tertinggi dicapai oleh: {store_list(gr, 5, False, ss)}. "
                   f"Sebagian besar memiliki basis penjualan kecil (kelas B/C), sehingga masih "
                   f"terdapat ruang tumbuh yang cukup besar."),
            aksi=["Faktor keberhasilan (assortment, promosi, lokasi, manajemen) perlu didokumentasikan.",
                  "Uji coba (pilot) praktik tersebut di toko serupa yang stagnan.",
                  "Penambahan stok/ruang rak di toko tumbuh sebaiknya dilakukan sebelum musim puncak."],
            kpi="Pertumbuhan toko hasil pilot dibandingkan toko kontrol."))

    # 7 — Toko kelas C
    c = ss[ss.Kelas == "C"]
    if len(c):
        D.append(dict(
            prio="Menengah", area="Efisiensi Biaya",
            keputusan=("Menyarankan peninjauan efisiensi toko kelas C (biaya, ukuran, "
                       "assortment) sebelum menambah investasi baru."),
            bukti=(f"Toko kelas C berjumlah {len(c)} unit dan hanya menyumbang "
                   f"{pct(c.Share.sum(), 1, False)} penjualan; penjualan terendah: "
                   f"{', '.join('Toko ' + str(int(s)) for s in c.tail(3).Store)} "
                   f"(rata-rata {fmt_usd(c.Rata2.min())}/pekan)."),
            aksi=["Profitabilitas perlu dihitung terlebih dahulu (memerlukan data biaya & margin "
                  "yang belum tersedia pada dataset).",
                  "Assortment dan jam operasional sebaiknya disesuaikan dengan permintaan lokal.",
                  "Keputusan penutupan sebaiknya tidak hanya didasarkan pada data penjualan."],
            kpi="Margin per toko, biaya operasional per dolar penjualan."))

    # 8 — Volatilitas
    hi, lo = ss.nlargest(4, "CV"), ss.nsmallest(4, "CV")
    D.append(dict(
        prio="Menengah", area="Manajemen Stok",
        keputusan=("Mengusulkan pembedaan kebijakan safety stock: toko berfluktuasi "
                   "tinggi membutuhkan buffer dan jadwal fleksibel, sedangkan toko stabil dapat "
                   "diterapkan kebijakan lean."),
        bukti=(f"Fluktuasi (CV) tertinggi: {', '.join(f'Toko {int(r.Store)} ({r.CV:.2f})' for _, r in hi.iterrows())}. "
               f"Toko paling stabil: {', '.join(f'Toko {int(r.Store)} ({r.CV:.2f})' for _, r in lo.iterrows())}."),
        aksi=["Safety stock dan peramalan mingguan dinaikkan untuk toko dengan CV tinggi.",
              "Replenishment otomatis/just-in-time dapat diterapkan untuk toko stabil.",
              "Tenaga kerja fleksibel lebih sesuai untuk toko dengan CV tinggi."],
        kpi="Forecast accuracy (MAPE), stock-out, dan overstock."))

    # 9 — Promo hari libur lemah
    sb, lb = hs_val("Super Bowl", "Lift_Global"), hs_val("Labor Day", "Lift_Global")
    if pd.notna(sb) or pd.notna(lb):
        D.append(dict(
            prio="Menengah", area="Promosi & Pemasaran",
            keputusan=("Merekomendasikan pengalihan anggaran promosi dari hari libur "
                       "berdampak rendah ke pekan Thanksgiving dan Desember."),
            bukti=(f"Dampak Super Bowl {pct(sb, 1)} dan Labor Day {pct(lb, 1)} terhadap pekan non-libur "
                   f"jauh lebih rendah dibandingkan Thanksgiving ({pct(tg_lift, 0)})."),
            aksi=["Diskon luas pada Super Bowl dan Labor Day sebaiknya dikurangi.",
                  "A/B test promo perlu dilakukan untuk menguji apakah ada kategori yang responsif.",
                  "Anggaran sebaiknya direalokasikan ke pekan puncak."],
            kpi="ROI promosi per event dan incremental sales."))

    # 10 — Faktor makro
    mx = drv["Korelasi dgn Indeks Toko"].abs().max()
    unemp = drv.loc[drv.Faktor == "Unemployment", "Korelasi dgn Indeks Toko"].iloc[0]
    r2_store, r2_week = variance_explained(df)
    D.append(dict(
        prio="Rendah", area="Monitoring Eksternal",
        keputusan=("Faktor makro (suhu, BBM, CPI, pengangguran) tidak "
                   "dijadikan dasar utama keputusan, melainkan sebagai sinyal pendukung."),
        bukti=(f"Korelasi terhadap indeks penjualan toko tergolong lemah (|r| maksimum = {mx:.2f}; "
               f"pengangguran r = {unemp:.2f}). Sebaliknya, identitas toko saja menjelaskan "
               f"{pct(r2_store, 0, False)} variasi penjualan, dan pekan dalam tahun menjelaskan "
               f"{pct(r2_week, 0, False)} variasi sisanya (setelah skala toko dihilangkan)."),
        aksi=["Model peramalan sebaiknya difokuskan pada toko, musim, dan event.",
              "Pengangguran regional dipantau sebagai early-warning, bukan sebagai driver utama.",
              "Pengaruh lokal (per wilayah) perlu diuji sebelum strategi diubah."],
        kpi="Peningkatan akurasi peramalan saat faktor makro ditambahkan."))

    order = {"Tinggi": 0, "Menengah": 1, "Rendah": 2}
    return sorted(D, key=lambda d: order[d["prio"]])


def simulate(df, uplift_peak, recovery):
    """Hitung simulasi skala dampak pendapatan beserta rincian asal angkanya.

    Komponen perhitungan:
      1. Pendapatan Nov-Des (per tahun):
         Rata-rata total penjualan bulan November & Desember hanya pada tahun-tahun yang
         memiliki data kedua bulan tersebut secara lengkap (pada dataset standar: 2010 dan 2011;
         tahun 2012 berhenti di Oktober sehingga tidak ikut dirata-ratakan agar tidak bias).
      2. Tambahan dari Kesiapan Musim Puncak:
         Pendapatan Nov-Des (per tahun) * persentase kenaikan (slider 1).
      3. Tambahan dari Pemulihan Toko Menurun:
         Menghitung selisih rata-rata penjualan mingguan periode Feb-Okt pada toko yang mengalami
         penurunan di tahun terakhir dibanding tahun sebelumnya, lalu disetahunkan (* 52 pekan)
         untuk memperoleh total potensi pemulihan tahunan (gap), kemudian dikalikan persentase
         pemulihan (slider 2).
    """
    # 1) Pendapatan Nov-Des dari tahun dengan data Nov & Des lengkap
    full = sorted([
        int(y) for y in df.Year.unique()
        if {11, 12}.issubset(set(df.loc[df.Year == y, "Month"]))
    ])
    peak = df[df.Month.isin([11, 12]) & df.Year.isin(full)]
    per_year_peak = peak.groupby("Year").Weekly_Sales.sum() if len(full) else pd.Series(dtype=float)
    peak_rev = per_year_peak.mean() if len(full) else np.nan
    peak_gain = peak_rev * uplift_peak if pd.notna(peak_rev) else np.nan

    # 2) Selisih penjualan toko menurun (periode Feb-Okt, disetahunkan * 52 pekan)
    gr = store_growth(df)
    ys = gr.attrs.get("years", [])
    dec = gr[gr.G_last < 0].copy()
    if len(dec):
        dec["Selisih_Mingguan"] = dec["Rata_Sebelum"] - dec["Rata_Terakhir"]
        dec["Gap_Tahunan"] = dec["Selisih_Mingguan"] * 52
        dec = dec.sort_values("Gap_Tahunan", ascending=False)
        gap = dec["Gap_Tahunan"].sum()
        # Selisih murni pada periode amatan Feb-Okt (~39 pekan) sebagai pembanding tanpa proyeksi 52 pekan
        n_weeks_core = int(df[(df["Year"] == ys[-1]) & (df["Month"].between(2, 10))]["Date"].nunique())
        gap_observed = (dec["Selisih_Mingguan"] * n_weeks_core).sum()
    else:
        gap = 0.0
        gap_observed = 0.0
        n_weeks_core = 0

    gap_gain = gap * recovery

    info = {
        "full_years": full,
        "per_year_peak": {int(k): float(v) for k, v in per_year_peak.items()},
        "years_cmp": (int(ys[-2]), int(ys[-1])) if len(ys) >= 2 else (None, None),
        "n_declining": int(len(dec)),
        "n_total_stores": int(len(gr)),
        "gap_observed": float(gap_observed),
        "n_weeks_core": n_weeks_core,
        "declining_df": dec[["Store", "Rata_Sebelum", "Rata_Terakhir", "G_last", "Gap_Tahunan"]] if len(dec) else pd.DataFrame(),
    }
    return peak_rev, peak_gain, gap, gap_gain, info


# ----------------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------------
st.sidebar.markdown("## 🛒 Panel Pengaturan")
st.sidebar.caption("Pilih berkas data serta filter periode dan toko yang ingin dianalisis.")

with st.sidebar:
    with st.expander("📂 Sumber Data", expanded=True):
        uploaded = st.file_uploader("Unggah berkas CSV (opsional)", type="csv")
        st.caption(f"Jika tidak diunggah, sistem membaca `{DEFAULT_FILE}` dari folder aplikasi.")

try:
    if uploaded is not None:
        df_all = load_data(uploaded)
    else:
        here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
        path = next((p for p in (os.path.join(here, DEFAULT_FILE), DEFAULT_FILE) if os.path.exists(p)), None)
        if path is None:
            st.error(f"Berkas '{DEFAULT_FILE}' tidak ditemukan. Silakan letakkan pada folder yang sama "
                     f"dengan app.py atau unggah melalui sidebar.")
            st.stop()
        df_all = load_data(path)
except ValueError as e:
    st.error(str(e))
    st.stop()

years_all = sorted(df_all.Year.unique().tolist())
stores_all = sorted(df_all.Store.unique().tolist())
cov_all = data_coverage(df_all)

with st.sidebar:
    with st.expander("🔎 Filter Data", expanded=True):
        sel_years = st.multiselect("Tahun", years_all, default=years_all)
        sel_stores = st.multiselect("Toko", stores_all, default=stores_all)
        st.caption("Filter berlaku untuk tab 1–4. Tab **Pusat Keputusan** selalu menggunakan "
                   "seluruh data agar rekomendasi stabil.")

    with st.expander("🗓️ Cakupan Dataset", expanded=False):
        cov_txt = "\n".join(
            f"- **{r.Tahun}**: {r.Periode} ({r.Pekan} pekan)"
            + ("" if r.Lengkap_Nov_Des else " — *belum mencakup Nov–Des*")
            for _, r in cov_all.iterrows()
        )
        st.markdown(cov_txt)

df = df_all[df_all.Year.isin(sel_years) & df_all.Store.isin(sel_stores)]
if df.empty:
    st.warning("Tidak ada data yang sesuai dengan filter yang dipilih. Silakan sesuaikan filter pada sidebar.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.caption(f"🛒 **Data aktif:** {len(df):,} baris · "
                   f"{df.Store.nunique()} toko · {df.Year.nunique()} tahun")
st.sidebar.caption("Save Money. Live Better. · Walmart BI v2.4")

# ----------------------------------------------------------------------------
# TAB
# ----------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Ringkasan", "🏬 Analisis Toko", "📅 Musiman & Hari Libur",
    "🌡️ Faktor Eksternal", "🎯 Pusat Keputusan"])

# ============================================================================
# TAB 1 — RINGKASAN EKSEKUTIF
# ============================================================================
with tab1:
    st.markdown("### Gambaran Umum Kinerja Penjualan")

    g_all, g_years = overall_growth(df_all[df_all.Store.isin(sel_stores)])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Penjualan", fmt_usd(df.Weekly_Sales.sum(), 2),
              help="Akumulasi penjualan seluruh toko terpilih selama periode amatan.")
    c2.metric("Rata-rata / Toko / Pekan", fmt_usd(df.Weekly_Sales.mean(), 0),
              help="Rata-rata penjualan mingguan per toko; menggambarkan skala tipikal operasional.")
    c3.metric("Jumlah Toko", f"{df.Store.nunique()}",
              help="Banyaknya toko yang dianalisis pada filter saat ini.")
    c4.metric("Pertumbuhan (Feb–Okt)", pct(g_all) if pd.notna(g_all) else "-",
              help=(f"Perbandingan rata-rata penjualan periode Feb–Okt "
                    f"{g_years[-1] if g_years else ''} terhadap tahun sebelumnya. "
                    f"Periode dipilih agar perbandingan bersifat apple-to-apple."))

    divider()
    st.markdown("#### Tren Penjualan Mingguan")
    st.caption("Total penjualan seluruh toko terpilih per pekan. Titik kuning menandai pekan "
               "yang diberi flag libur (Holiday_Flag = 1).")

    w = weekly_table(df)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=w.Date, y=w.Total, mode="lines", name="Total penjualan jaringan",
        line=dict(color=CHART_BLUE, width=3),
        fill="tozeroy", fillcolor=FILL_BLUE,
        customdata=np.stack([w["Tanggal"], w["Keterangan"]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>Total: $%{y:,.0f}<br>Status: %{customdata[1]}<extra></extra>",
    ))
    hol = w[w.Holiday == 1]
    fig.add_trace(go.Scatter(
        x=hol.Date, y=hol.Total, mode="markers", name="Pekan libur (flag)",
        marker=dict(color=WALMART_YELLOW, size=13, line=dict(color=INK, width=2), symbol="circle"),
        customdata=np.stack([hol["Tanggal"], hol["Keterangan"]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>Total: $%{y:,.0f}<br>Event: %{customdata[1]}<extra></extra>",
    ))
    fig.update_layout(title="Tren Penjualan Mingguan (Total Semua Toko Terpilih)",
                      yaxis_title="USD", xaxis_title="Tanggal")
    show(fig)

    interpretasi(
        "Interpretasi",
        "Pola grafik memperlihatkan adanya lonjakan berulang pada periode akhir tahun, "
        "khususnya menjelang Thanksgiving dan Natal. Lonjakan ini perlu menjadi perhatian "
        "utama dalam perencanaan kapasitas maupun stok, karena berdampak langsung pada "
        "kesiapan operasional toko."
    )

    divider()
    st.markdown("#### Distribusi Penjualan Antar Toko")
    st.caption("Sepuluh toko dengan penjualan tertinggi dan terendah selama periode amatan.")

    ss = store_summary(df)
    colA, colB = st.columns(2)
    with colA:
        t = ss.head(10).copy()
        t["Store"] = "Toko " + t.Store.astype(int).astype(str)
        fig = px.bar(t.iloc[::-1], x="Total", y="Store", orientation="h",
                     title="10 Toko dengan Penjualan Tertinggi",
                     color_discrete_sequence=[CHART_BLUE])
        show(fig, 380, wrap=40)
    with colB:
        t = ss.tail(10).copy()
        t["Store"] = "Toko " + t.Store.astype(int).astype(str)
        fig = px.bar(t, x="Total", y="Store", orientation="h",
                     title="10 Toko dengan Penjualan Terendah",
                     color_discrete_sequence=[WALMART_GREY])
        show(fig, 380, wrap=40)

    interpretasi(
        "Interpretasi",
        "Terdapat kesenjangan yang sangat mencolok antara toko berpenjualan tinggi dan rendah. "
        "Ketimpangan ini menjadi alasan penggunaan klasifikasi ABC pada tab "
        "berikutnya, sehingga alokasi sumber daya dapat lebih tepat sasaran."
    )

# ============================================================================
# TAB 2 — ANALISIS TOKO
# ============================================================================
with tab2:
    st.markdown("### Klasifikasi dan Kinerja per Toko")
    st.markdown(
        "Karakteristik setiap toko dari tiga sudut pandang: kontribusi "
        "penjualan (Pareto/ABC), pertumbuhan antar tahun, dan volatilitas penjualan. "
        "Ketiga sudut pandang ini menjadi dasar dalam menentukan prioritas tindakan."
    )

    divider()
    st.markdown("#### 1) Pareto dan Klasifikasi ABC")
    st.caption("Kelas A mencakup sekitar 70% kumulatif penjualan, kelas B sampai 90%, "
               "dan sisanya kelas C.")

    ss = store_summary(df)
    gr_sel = store_growth(df_all[df_all.Store.isin(sel_stores)])

    fig = go.Figure()
    fig.add_bar(x=ss.Store.astype(int).astype(str), y=ss.Total, name="Total penjualan",
                marker_color=[CLASS_COLOR[k] for k in ss.Kelas])
    fig.add_trace(go.Scatter(x=ss.Store.astype(int).astype(str), y=ss.CumShare * 100,
                             name="Kumulatif (%)", yaxis="y2", mode="lines+markers",
                             line=dict(color=INK, width=3),
                             marker=dict(size=7)))
    fig.update_layout(title="Diagram Pareto Penjualan per Toko (biru = A, kuning = B, abu = C)",
                      xaxis=dict(type="category", title="Toko"),
                      yaxis=dict(title="USD"),
                      yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Kumulatif (%)",
                                  showgrid=False))
    fig.update_xaxes(tickangle=-90)
    show(fig)

    k1, k2, k3 = st.columns(3)
    for col, k in zip((k1, k2, k3), ("A", "B", "C")):
        sub = ss[ss.Kelas == k]
        col.metric(f"Kelas {k}", f"{len(sub)} toko",
                   f"{pct(sub.Share.sum(), 1, False)} penjualan", delta_color="off")

    interpretasi(
        "Interpretasi",
        "Sebagian kecil toko menyumbang mayoritas "
        "penjualan. Oleh karena itu, prioritas alokasi sumber daya sebaiknya "
        "diberikan kepada toko kelas A, tanpa mengabaikan upaya efisiensi pada kelas C."
    )

    divider()
    st.markdown("#### 2) Pertumbuhan vs Skala Toko")
    st.caption("Setiap titik mewakili satu toko. Garis merah putus-putus menandai pertumbuhan 0%.")

    gm = ss.merge(gr_sel[["Store", "G_last"]], on="Store", how="left").dropna(subset=["G_last"])
    if len(gm):
        gm = gm.assign(Pertumbuhan=gm.G_last * 100, Label=gm.Store.astype(int).astype(str))
        fig = px.scatter(gm, x="Pertumbuhan", y="Rata2", size="Total", color="Kelas", text="Label", size_max=30,
                         hover_name="Label", color_discrete_map=CLASS_COLOR,
                         labels={"Pertumbuhan": "Pertumbuhan terakhir (%)",
                                 "Rata2": "Rata-rata penjualan/pekan (USD)"},
                         title="Kuadran Toko: Skala Penjualan vs Pertumbuhan")
        fig.add_vline(x=0, line_dash="dash", line_color=WALMART_RED)
        fig.update_traces(textposition="top center", textfont=dict(size=10))
        fig.update_layout(legend_itemsizing="constant")
        show(fig, 480)
        interpretasi(
            "Interpretasi",
            "Toko yang berada di kuadran kiri-atas (skala besar namun menurun) merupakan "
            "prioritas audit tertinggi karena potensi kehilangan pendapatan paling besar. "
            "Sebaliknya, toko di kuadran kanan-bawah menawarkan peluang pertumbuhan yang layak "
            "dipelajari dan direplikasi."
        )
    else:
        st.info("Data tidak mencukupi untuk menghitung pertumbuhan (memerlukan minimal dua tahun).")

    divider()
    st.markdown("#### 3) Volatilitas Penjualan per Toko")
    st.caption("CV (coefficient of variation) = simpangan baku dibagi rata-rata. Semakin tinggi "
               "nilai CV, semakin sulit penjualan diprediksi.")

    t = ss.sort_values("CV", ascending=False).copy()
    t["Toko"] = t.Store.astype(int).astype(str)
    fig = px.bar(t, x="Toko", y="CV", color_discrete_sequence=[WALMART_YELLOW],
                 title="Volatilitas Penjualan per Toko (CV)")
    fig.update_xaxes(type="category", tickangle=-90)
    show(fig, 340)

    interpretasi(
        "Interpretasi",
        "Toko dengan CV tinggi membutuhkan buffer stok dan jadwal tenaga kerja yang lebih "
        "fleksibel, sementara toko dengan CV rendah dapat diterapkan kebijakan lean atau "
        "just-in-time."
    )

    divider()
    st.markdown("#### 4) Tabel Rincian Kinerja Toko")

    disp = ss.merge(gr_sel[["Store", "G_last"]], on="Store", how="left")
    disp["Share"] = disp.Share * 100
    disp["CumShare"] = disp.CumShare * 100
    disp["G_last"] = disp.G_last * 100
    table(disp[["Store", "Kelas", "Total", "Rata2", "CV", "Share", "CumShare", "G_last"]],
          column_config={"Total": st.column_config.NumberColumn("Total ($)", format="$%.0f"),
                         "Rata2": st.column_config.NumberColumn("Rata2/pekan ($)", format="$%.0f"),
                         "CV": st.column_config.NumberColumn("CV", format="%.3f"),
                         "Share": st.column_config.NumberColumn("Share (%)", format="%.2f"),
                         "CumShare": st.column_config.NumberColumn("Kumulatif (%)", format="%.1f"),
                         "G_last": st.column_config.NumberColumn("Pertumbuhan (%)", format="%.1f")})

# ============================================================================
# TAB 3 — MUSIMAN & HARI LIBUR
# ============================================================================
with tab3:
    st.markdown("### Pola Musiman dan Dampak Hari Libur")
    st.markdown(
        "Penjualan berfluktuasi sepanjang tahun serta sejauh "
        "mana pekan-pekan libur memberikan dampak berbeda dibanding pekan biasa. Hasil analisis "
        "menjadi dasar penentuan kalender puncak dan realokasi anggaran promosi."
    )

    divider()
    st.markdown("#### 1) Indeks Musiman Bulanan")
    st.caption("Nilai positif menunjukkan penjualan di atas rata-rata keseluruhan; "
               "nilai negatif menunjukkan sebaliknya.")

    si = seasonality(df)
    sdf = pd.DataFrame({"Bulan": [MONTH_ID[m] for m in si.index], "Indeks": si.values * 100,
                        "Arah": np.where(si.values >= 0, "Di atas rata-rata", "Di bawah rata-rata")})
    fig = px.bar(sdf, x="Bulan", y="Indeks", color="Arah",
                 color_discrete_map={"Di atas rata-rata": CHART_BLUE,
                                     "Di bawah rata-rata": WALMART_GREY},
                 title="Indeks Musiman Bulanan (Penyimpangan vs Rata-rata, %)")
    show(fig, 360)

    interpretasi(
        "Interpretasi",
        "Puncak musiman terkonsentrasi pada November–Desember, sedangkan Januari menjadi "
        "bulan terlemah. Pola ini dapat menjadi acuan dalam menyusun kalender pengadaan dan "
        "promosi tahunan."
    )

    divider()
    st.markdown("#### 2) Pola Mingguan per Tahun")
    st.caption("Sumbu X menunjukkan pekan ke-n dalam tahun, sehingga pola antar tahun dapat "
               "dibandingkan secara langsung (arahkan kursor ke titik grafik untuk melihat tanggal dan event).")

    w = weekly_table(df)
    w["Tahun"] = w.Year.astype(str)
    fig = px.line(
        w.sort_values(["Year", "Date"]), x="Week", y="Total", color="Tahun",
        title="Total Penjualan per Pekan ke-n dalam Tahun",
        custom_data=["Tanggal", "Keterangan"],
        color_discrete_sequence=[CHART_BLUE, WALMART_YELLOW, INK, WALMART_RED],
    )
    fig.update_traces(
        hovertemplate="<b>%{customdata[0]}</b> (Pekan %{x})<br>Total: $%{y:,.0f}<br>%{customdata[1]}<extra></extra>"
    )
    show(fig, 380)

    divider()
    st.markdown("#### 3) Dampak Hari Libur")
    st.caption("Lift dihitung sebagai selisih relatif pekan libur terhadap pekan non-libur.")

    ev = holiday_events(df)
    hs = holiday_summary(ev)
    if len(hs):
        fig = px.bar(hs.assign(Lift=hs.Lift_Global * 100), x="Event", y="Lift",
                     title="Rata-rata Dampak Pekan Libur vs Pekan Non-Libur (%)",
                     color_discrete_sequence=[CHART_BLUE], text="Lift")
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False,
                          textfont=dict(color=INK, family="Poppins"))
        _lift = hs.Lift_Global * 100
        fig.update_yaxes(range=[min(0, _lift.min() * 1.3), max(_lift.max() * 1.25, 1)])
        show(fig, 380)

        t = hs.copy()
        t["Lift_Global"] *= 100
        t["Lift_Local"] *= 100
        table(t, column_config={
            "Rata2_Toko": st.column_config.NumberColumn("Rata2/toko ($)", format="$%.0f"),
            "Lift_Global": st.column_config.NumberColumn("Lift vs non-libur (%)", format="%.1f"),
            "Lift_Local": st.column_config.NumberColumn("Lift vs ±4 pekan (%)", format="%.1f"),
            "N": st.column_config.NumberColumn("Jumlah pekan")})

        interpretasi(
            "Interpretasi",
            "Thanksgiving tercatat sebagai pekan libur dengan dampak terbesar, sementara "
            "Super Bowl dan Labor Day relatif lemah. Realokasi anggaran promosi "
            "dari kedua event terakhir ke pekan Thanksgiving perlu dipertimbangkan."
        )
    else:
        st.info("Tidak terdapat pekan libur pada filter yang dipilih.")

    divider()
    st.markdown("#### 4) Sepuluh Pekan dengan Penjualan Tertinggi")

    top = w.nlargest(10, "Total")[["Tanggal", "Total", "Holiday", "Keterangan"]].copy()
    top["Holiday"] = np.where(top.Holiday == 1, "Ya", "Tidak")
    table(top, column_config={
        "Total": st.column_config.NumberColumn("Total ($)", format="$%.0f"),
        "Holiday": st.column_config.TextColumn("Ditandai libur?"),
        "Keterangan": st.column_config.TextColumn("Periode / Event"),
    })

    catatan(
        "Pekan puncak sebelum Natal sering tidak ditandai sebagai libur pada kolom "
        "Holiday_Flag. Oleh karena itu, analisis puncak musim sebaiknya tidak "
        "hanya bergantung pada flag tersebut."
    )

# ============================================================================
# TAB 4 — FAKTOR EKSTERNAL
# ============================================================================
with tab4:
    st.markdown("### Pengaruh Faktor Eksternal")
    st.markdown(
        "Bagian ini mengukur sejauh mana faktor makro (suhu, harga BBM, CPI, dan tingkat "
        "pengangguran) berkorelasi dengan penjualan. Tujuannya adalah menilai apakah "
        "faktor-faktor tersebut layak dijadikan pertimbangan utama dalam peramalan."
    )

    drv, dd = driver_table(df)

    divider()
    st.markdown("#### 1) Korelasi Faktor Eksternal dengan Penjualan")
    st.caption("Korelasi Pearson dihitung terhadap penjualan asli maupun terhadap indeks toko "
               "(penjualan yang telah dinormalisasi terhadap rata-rata tokonya).")

    long = drv.melt(id_vars="Faktor", var_name="Metode", value_name="r")
    fig = px.bar(long, x="Faktor", y="r", color="Metode", barmode="group",
                 color_discrete_sequence=[CHART_BLUE, WALMART_YELLOW],
                 title="Koefisien Korelasi Pearson")
    fig.update_yaxes(range=[-1, 1])
    show(fig, 360)

    catatan(
        "Indeks toko = penjualan dibagi rata-rata tokonya, sehingga perbedaan skala antar "
        "toko tidak mengacaukan analisis. Nilai |r| di bawah 0.3 termasuk dalam kategori "
        "hubungan lemah."
    )

    divider()
    st.markdown("#### 2) Visualisasi Hubungan Faktor Eksternal")

    left, right = st.columns(2)
    with left:
        samp = dd.sample(min(len(dd), 2500), random_state=1)
        fig = px.scatter(samp, x="Unemployment", y="Indeks", opacity=0.35,
                         color_discrete_sequence=[CHART_BLUE],
                         title="Pengangguran vs Indeks Penjualan Toko")
        if dd.Unemployment.nunique() > 1:
            k, b = np.polyfit(dd.Unemployment, dd.Indeks, 1)
            xs = np.array([dd.Unemployment.min(), dd.Unemployment.max()])
            fig.add_trace(go.Scatter(x=xs, y=k * xs + b, mode="lines", name="Garis Tren",
                                     line=dict(color=WALMART_RED, width=3)))
        show(fig, 380, wrap=40)
    with right:
        bins = pd.cut(dd.Temperature, [-20, 40, 60, 80, 120],
                      labels=["<40°F", "40-60°F", "60-80°F", ">80°F"])
        tb = dd.groupby(bins, observed=True).Indeks.mean().reset_index()
        tb.columns = ["Suhu", "Indeks"]
        fig = px.bar(tb, x="Suhu", y="Indeks", color_discrete_sequence=[WALMART_YELLOW],
                     title="Indeks Penjualan Menurut Rentang Suhu")
        show(fig, 380, wrap=40)

    interpretasi(
        "Interpretasi",
        "Nilai korelasi yang rendah menunjukkan bahwa faktor eksternal bukan penentu utama "
        "penjualan. Faktor internal—seperti identitas toko dan pekan dalam "
        "tahun—lebih menentukan, sebagaimana akan ditunjukkan pada tab Pusat Keputusan."
    )

    catatan(
        "Suhu berkorelasi dengan musim (Desember dingin sekaligus puncak belanja). "
        "Oleh karena itu, hubungan pada grafik tidak boleh ditafsirkan sebagai hubungan "
        "sebab-akibat."
    )

# ============================================================================
# TAB 5 — PUSAT KEPUTUSAN
# ============================================================================
with tab5:
    st.markdown("### 🎯 Pusat Keputusan")
    st.markdown(
        "Bagian ini merangkum keputusan berdasarkan seluruh temuan pada "
        "tab-tab sebelumnya. Setiap keputusan disertai bukti data, usulan tindakan, dan "
        "indikator pemantauan (KPI) agar dapat ditindaklanjuti secara terukur."
    )

    if len(sel_years) < len(years_all) or len(sel_stores) < len(stores_all):
        st.info(
            f"ℹ️ Filter sidebar sedang aktif ({len(sel_stores)} dari {len(stores_all)} toko, "
            f"{len(sel_years)} dari {len(years_all)} tahun), namun seluruh perhitungan pada tab "
            f"**Pusat Keputusan** tetap menggunakan data lengkap ({len(stores_all)} toko, "
            f"{years_all[0]}–{years_all[-1]}) agar rekomendasi dan skala prioritas tetap stabil."
        )

    with st.expander("📘 Metodologi Penyusunan Keputusan", expanded=False):
        st.markdown(
            "Rekomendasi disusun melalui tahapan berikut:\n"
            "1. **Klasifikasi ABC** untuk mengelompokkan toko berdasarkan kontribusi penjualan "
            "(Pareto 70%/90%).\n"
            "2. **Analisis pertumbuhan** pada periode yang sebanding (Februari–Oktober) untuk "
            "menghindari bias tahun yang tidak lengkap (2012 hanya tercatat hingga Oktober).\n"
            "3. **Dekomposisi musiman** untuk mengidentifikasi pekan dan bulan puncak.\n"
            "4. **Uji lift hari libur** dengan pembanding global maupun lokal (±4 pekan) agar "
            "dampak tidak dipengaruhi tren musiman.\n"
            "5. **Analisis korelasi** untuk memverifikasi apakah faktor eksternal layak "
            "dijadikan pertimbangan utama.\n\n"
            "Seluruh perhitungan dilakukan pada data lengkap (bukan subset filter) agar "
            "rekomendasi tetap stabil."
        )

    icon = {"Tinggi": "🔴", "Menengah": "🟠", "Rendah": "🟢"}
    decisions = build_decisions(df_all)

    n_hi = sum(d["prio"] == "Tinggi" for d in decisions)
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Keputusan", len(decisions),
              help="Jumlah keputusan yang dihasilkan berdasarkan analisis data.")
    m2.metric("Prioritas Tinggi", n_hi,
              help="Keputusan yang perlu segera ditindaklanjuti.")
    m3.metric("Area Tercakup", len({d["area"] for d in decisions}),
              help="Banyaknya area fungsional yang tercakup dalam rekomendasi.")

    divider()
    st.markdown("#### Rincian Keputusan dan Usulan Tindakan")

    for i, d in enumerate(decisions, 1):
        with st.container(border=True):
            st.markdown(f"**{icon[d['prio']]} Keputusan {i} — {d['keputusan']}**")
            st.caption(f"Prioritas: {d['prio']}  ·  Area: {d['area']}")
            st.markdown(f"**Bukti Data:** {d['bukti']}")
            st.markdown("**Usulan Tindakan:**\n" + "\n".join(f"- {a}" for a in d["aksi"]))
            st.markdown(f"**KPI Pemantauan:** {d['kpi']}")

    divider()
    st.markdown("#### Rekomendasi Tindakan per Toko")
    st.caption("Rekomendasi dihasilkan dari kombinasi kelas ABC dan pertumbuhan terakhir masing-masing toko.")

    ss_all, gr_all = store_summary(df_all), store_growth(df_all)
    acts = store_actions(ss_all, gr_all)
    pick = st.multiselect("Filter rekomendasi", sorted(acts.Rekomendasi.unique()),
                          default=sorted(acts.Rekomendasi.unique()))
    view = acts[acts.Rekomendasi.isin(pick)].copy()
    view["Share"] *= 100
    view["G_last"] *= 100
    view["G_prev"] *= 100
    table(
        view[["Store", "Kelas", "Rata2", "Share", "CV", "G_prev", "G_last", "Selisih_Tahunan", "Rekomendasi"]],
        column_config={
            "Rata2": st.column_config.NumberColumn("Rata2/pekan ($)", format="$%.0f"),
            "Share": st.column_config.NumberColumn("Share (%)", format="%.2f"),
            "CV": st.column_config.NumberColumn("CV", format="%.3f"),
            "G_prev": st.column_config.NumberColumn("Pertumbuhan sebelumnya (%)", format="%.1f"),
            "G_last": st.column_config.NumberColumn("Pertumbuhan terakhir (%)", format="%.1f"),
            "Selisih_Tahunan": st.column_config.NumberColumn("Selisih YoY / thn ($)", format="$%.0f"),
        },
    )
    st.download_button("⬇️ Unduh Rekomendasi per Toko (CSV)",
                       acts.to_csv(index=False).encode("utf-8"),
                       file_name="rekomendasi_toko.csv", mime="text/csv")

    divider()
    st.markdown("#### 🧮 Simulasi Dampak Keputusan (What-If)")
    st.markdown(
        "Simulasi berikut memberikan gambaran skala dampak apabila keputusan yang telah direkomendasikan "
        "dijalankan. Perlu ditegaskan bahwa simulasi ini mengukur **pendapatan**, "
        "bukan laba, karena dataset tidak memuat informasi biaya atau margin."
    )

    s1, s2 = st.columns(2)
    up = s1.slider("Kenaikan penjualan Nov–Des dari kesiapan stok dan staf yang lebih baik (%)",
                   min_value=0.0, max_value=10.0, value=3.0, step=0.5)
    rec = s2.slider("Persentase penurunan toko yang berhasil dipulihkan (%)",
                    min_value=0, max_value=100, value=50, step=5)
    peak_rev, peak_gain, gap, gap_gain, sim_info = simulate(df_all, up / 100, rec / 100)
    r1, r2, r3 = st.columns(3)
    r1.metric("Pendapatan Nov–Des (per tahun)", fmt_usd(peak_rev),
              help="Rata-rata total penjualan November–Desember pada tahun dengan data Nov–Des lengkap (2010 & 2011).")
    r2.metric("Tambahan dari Kesiapan Musim Puncak", fmt_usd(peak_gain),
              help=f"Dihitung dari {fmt_usd(peak_rev, 2)} × {up:.1f}%.")
    r3.metric("Tambahan dari Pemulihan Toko Menurun", fmt_usd(gap_gain),
              help=f"Dihitung dari {rec}% × total selisih tahunan toko menurun ({fmt_usd(gap, 2)}).")

    with st.expander("🔍 Rincian & Asal Angka Simulasi", expanded=False):
        yr_list = ", ".join(str(y) for y in sim_info["full_years"]) or "-"
        yr_detail = ", ".join(f"{y}: **{fmt_usd(v, 2)}**" for y, v in sim_info["per_year_peak"].items()) or "-"
        y_prev_s, y_last_s = sim_info["years_cmp"]
        st.markdown(
            f"1. **Pendapatan Nov–Des (per tahun) = `{fmt_usd(peak_rev, 2)}`**\n"
            f"   - Diambil dari rata-rata total penjualan bulan November dan Desember pada tahun yang datanya lengkap (**{yr_list}**).\n"
            f"   - Rincian per tahun: {yr_detail}.\n"
            f"   - Tahun 2012 tidak ikut dirata-ratakan karena catatan data berakhir pada Oktober 2012.\n"
            f"2. **Tambahan dari Kesiapan Musim Puncak = `{fmt_usd(peak_gain, 2)}`**\n"
            f"   - Rumus: `Pendapatan Nov–Des × Kenaikan (%)` = `{fmt_usd(peak_rev, 2)} × {up:.1f}%`.\n"
            f"3. **Tambahan dari Pemulihan Toko Menurun = `{fmt_usd(gap_gain, 2)}`**\n"
            f"   - Pada periode yang sebanding (Feb–Okt), terdapat **{sim_info['n_declining']} dari {sim_info['n_total_stores']} toko** "
            f"yang rata-rata penjualan mingguannya turun di tahun **{y_last_s}** dibanding **{y_prev_s}**.\n"
            f"   - Akumulasi selisih penjualan selama **{sim_info['n_weeks_core']} pekan** amatan Feb–Okt adalah **`{fmt_usd(sim_info['gap_observed'], 2)}`**, "
            f"yang jika disetahunkan (`× 52 pekan`) setara dengan potensi selisih **`{fmt_usd(gap, 2)}`** per tahun.\n"
            f"   - Dengan asumsi pemulihan sebesar **{rec}%**, tambahan pendapatannya menjadi `{fmt_usd(gap, 2)} × {rec}% = {fmt_usd(gap_gain, 2)}`."
        )
        if not sim_info["declining_df"].empty:
            dec_view = sim_info["declining_df"].copy()
            dec_view["Store"] = "Toko " + dec_view["Store"].astype(int).astype(str)
            dec_view["G_last"] *= 100
            table(
                dec_view,
                column_config={
                    "Store": st.column_config.TextColumn("Toko Menurun"),
                    "Rata_Sebelum": st.column_config.NumberColumn(f"Rata2/pekan {y_prev_s} ($)", format="$%.0f"),
                    "Rata_Terakhir": st.column_config.NumberColumn(f"Rata2/pekan {y_last_s} ($)", format="$%.0f"),
                    "G_last": st.column_config.NumberColumn("Pertumbuhan (%)", format="%.1f"),
                    "Gap_Tahunan": st.column_config.NumberColumn("Selisih Disetahunkan ($)", format="$%.0f"),
                },
            )

    interpretasi(
        "Interpretasi",
        "Angka simulasi di atas merupakan gambaran skala prioritas, bukan "
        "ramalan. Tujuannya adalah membantu stakeholder memahami besaran dampak "
        "relatif antar keputusan, sehingga alokasi perhatian dan sumber daya dapat "
        "diprioritaskan secara lebih rasional."
    )

    divider()
    st.markdown("#### Kesimpulan")
    st.markdown(
        "Berdasarkan seluruh analisis, **prioritas utama "
        "terletak pada pengelolaan musim puncak (Thanksgiving dan Desember), perlindungan "
        "toko kelas A, serta pemulihan toko yang menurun**. Faktor eksternal seperti suhu "
        "dan pengangguran berperan sebagai sinyal pendukung, bukan penentu utama. "
        "Rekomendasi ini bersifat indikatif dan sebaiknya dilengkapi dengan data biaya, "
        "margin, dan konteks operasional sebelum diimplementasikan secara penuh."
    )
