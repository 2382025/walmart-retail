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


# ----------------------------------------------------------------------------
# HELPER & HALAMAN DECISION SIMULATOR (TAB 6)
# ----------------------------------------------------------------------------
def prepare_decision_data(df):
    """Menyiapkan data tanpa mengubah dataframe utama."""
    d = df.copy()
    required = ["Store", "Date", "Weekly_Sales"]
    missing = [c for c in required if c not in d.columns]
    if missing:
        raise ValueError(f"Kolom berikut tidak ditemukan: {missing}")

    d["Date"] = pd.to_datetime(d["Date"], errors="coerce")
    d["Store"] = pd.to_numeric(d["Store"], errors="coerce")
    d["Weekly_Sales"] = pd.to_numeric(d["Weekly_Sales"], errors="coerce")
    d = d.dropna(subset=["Date", "Store", "Weekly_Sales"])

    d["Store"] = d["Store"].astype(int)
    d["Year"] = d["Date"].dt.year
    d["Month"] = d["Date"].dt.month
    return d.sort_values("Date")


def calculate_abc(d):
    """Menghitung klasifikasi ABC berdasarkan kontribusi sales."""
    summary = (
        d.groupby("Store")["Weekly_Sales"]
        .sum()
        .reset_index(name="Total_Sales")
        .sort_values("Total_Sales", ascending=False)
    )
    total = summary["Total_Sales"].sum()
    summary["Share"] = summary["Total_Sales"] / total
    summary["Cumulative_Share"] = summary["Share"].cumsum()

    # Kelas A: sampai dengan 70% kontribusi kumulatif; Kelas B: sampai dengan 90%; Kelas C: sisanya
    summary["Class"] = np.select(
        [
            summary["Cumulative_Share"].shift(1, fill_value=0) < 0.70,
            summary["Cumulative_Share"].shift(1, fill_value=0) < 0.90,
        ],
        ["A", "B"],
        default="C",
    )
    return summary


def calculate_declining_stores(d):
    """Membandingkan rata-rata Weekly Sales Februari-Oktober 2012 dengan periode yang sama pada 2011."""
    comparison = d[d["Year"].isin([2011, 2012]) & d["Month"].between(2, 10)].copy()
    result = (
        comparison.groupby(["Store", "Year"])["Weekly_Sales"]
        .mean()
        .unstack()
    )
    result = result.rename(columns={2011: "Sales_2011", 2012: "Sales_2012"}).reset_index()

    if not {"Sales_2011", "Sales_2012"}.issubset(result.columns):
        return pd.DataFrame()

    result = result.dropna(subset=["Sales_2011", "Sales_2012"])
    result["Growth"] = (
        (result["Sales_2012"] - result["Sales_2011"])
        / result["Sales_2011"].replace(0, np.nan)
    )
    result["Gap_Per_Week"] = (result["Sales_2011"] - result["Sales_2012"]).clip(lower=0)
    result["Status"] = np.where(result["Growth"] < 0, "Menurun", "Stabil / Meningkat")
    return result.sort_values("Growth")


def scenario_table(baseline, percentages):
    rows = []
    for name, rate in percentages.items():
        additional = baseline * rate
        rows.append({
            "Skenario": name,
            "Asumsi Kenaikan": rate * 100,
            "Potensi Tambahan": additional,
            "Simulasi Penjualan": baseline + additional,
        })
    return pd.DataFrame(rows)


def kpi_status(actual, target, higher_is_better=True):
    """Menentukan status KPI berdasarkan target."""
    if pd.isna(actual) or pd.isna(target):
        return "Belum tersedia"
    achieved = actual >= target if higher_is_better else actual <= target
    return "Tercapai" if achieved else "Belum tercapai"


def render_decision_simulator(df_all):
    d = prepare_decision_data(df_all)

    st.markdown("### 🧮 Decision Simulator & Implementation")
    st.markdown(
        "Simulasi ini membantu melihat potensi dampak dari **empat keputusan bisnis utama Walmart** "
        "serta indikator (KPI) yang dapat digunakan untuk mengevaluasi hasilnya setelah diterapkan."
    )

    st.info(
        "ℹ️ Seluruh simulasi merupakan **skenario hipotetis** berdasarkan data historis dan asumsi "
        "pengguna. Hasilnya merupakan gambaran potensi pendapatan (bukan laba bersih) dan bukan "
        "prediksi atau jaminan kenaikan penjualan."
    )

    # Data pendukung
    abc = calculate_abc(d)
    declining = calculate_declining_stores(d)
    total_stores = d["Store"].nunique()
    average_weekly_network = d.groupby("Date")["Weekly_Sales"].sum().mean()

    sim_tabs = st.tabs([
        "1. Thanksgiving",
        "2. Persiapan Natal",
        "3. Prioritas Toko A",
        "4. Perbaikan Toko",
        "5. KPI Monitoring",
    ])

    # ========================================================
    # SUB-TAB 1 - THANKSGIVING
    # ========================================================
    with sim_tabs[0]:
        st.markdown("#### 1. Persiapan Thanksgiving")
        st.markdown(
            "**Tujuan keputusan:** meningkatkan kesiapan persediaan, tenaga kerja, "
            "dan promosi sebelum periode Thanksgiving."
        )

        thanksgiving_dates = pd.to_datetime(["2010-11-26", "2011-11-25"])
        thanksgiving = d[d["Date"].isin(thanksgiving_dates)]

        if thanksgiving.empty:
            st.warning("Data pekan Thanksgiving tidak ditemukan. Periksa kembali format tanggal dataset.")
        else:
            thanksgiving_week = thanksgiving.groupby("Date")["Weekly_Sales"].sum()
            baseline = thanksgiving_week.mean()
            baseline_per_store = baseline / total_stores

            st.markdown("##### Bukti dari data historis")
            c1, c2, c3 = st.columns(3)
            c1.metric("Rata-rata penjualan jaringan", money(baseline))
            c2.metric("Rata-rata per toko", money(baseline_per_store))
            c3.metric("Jumlah pekan teramati", len(thanksgiving_week))
            st.caption(
                "Baseline dihitung dari rata-rata total penjualan seluruh toko pada pekan "
                "Thanksgiving 2010 (26 Nov) dan 2011 (25 Nov)."
            )

            divider()
            st.markdown("##### Rencana pelaksanaan")
            st.markdown(
                "1. **3–4 minggu sebelumnya:** menganalisis kategori produk dengan penjualan tinggi.\n"
                "2. **2–3 minggu sebelumnya:** memesan stok tambahan dan mengatur distribusi.\n"
                "3. **1 minggu sebelumnya:** menambah jadwal staf, kasir, dan memastikan kesiapan stok.\n"
                "4. **Minggu Thanksgiving:** memantau penjualan dan ketersediaan produk setiap hari."
            )

            divider()
            st.markdown("##### Simulasi potensi dampak")
            uplift = st.slider(
                "Asumsi kenaikan penjualan Thanksgiving (%)",
                min_value=0.0, max_value=15.0, value=5.0, step=0.5,
                key="thanksgiving_uplift",
            )

            additional = baseline * uplift / 100
            simulated = baseline + additional

            c1, c2, c3 = st.columns(3)
            c1.metric("Baseline", money(baseline))
            c2.metric("Potensi tambahan", money(additional), delta=f"{uplift:+.1f}%")
            c3.metric("Simulasi penjualan", money(simulated))

            scenarios = scenario_table(
                baseline,
                {"Konservatif": 0.03, "Moderat": 0.05, "Optimistis": 0.08},
            )
            fig = px.bar(
                scenarios, x="Skenario", y="Simulasi Penjualan", color="Skenario",
                title="Perbandingan Skenario Thanksgiving",
                text_auto=",.0f",
                color_discrete_sequence=[WALMART_GREY, CHART_BLUE, WALMART_YELLOW],
            )
            show(fig, 380)

            st.markdown("##### KPI keberhasilan")
            st.markdown(
                "- Pertumbuhan penjualan Thanksgiving dibandingkan pekan Thanksgiving tahun sebelumnya.\n"
                "- Tambahan penjualan dibandingkan baseline historis.\n"
                "- Stock-out rate dan service level sebagai KPI operasional tambahan."
            )
            st.caption("Stock-out rate dan service level belum dapat dihitung dari dataset penjualan.")

    # ========================================================
    # SUB-TAB 2 - CHRISTMAS
    # ========================================================
    with sim_tabs[1]:
        st.markdown("#### 2. Persiapan Menjelang Natal")
        st.markdown(
            "**Tujuan keputusan:** mempersiapkan persediaan, kapasitas gudang, tenaga kerja, "
            "dan promosi sebelum lonjakan penjualan November–Desember."
        )

        seasonal = d[d["Month"].isin([11, 12])].copy()
        yearly_seasonal = (
            seasonal.groupby("Year")["Weekly_Sales"]
            .sum()
            .reset_index(name="Sales_Nov_Dec")
        )

        month_check = seasonal.groupby("Year")["Month"].nunique()
        complete_years = month_check[month_check == 2].index
        yearly_seasonal = yearly_seasonal[yearly_seasonal["Year"].isin(complete_years)].copy()

        if yearly_seasonal.empty:
            st.warning("Tidak ditemukan periode November-Desember yang lengkap.")
        else:
            baseline = yearly_seasonal["Sales_Nov_Dec"].mean()

            st.markdown("##### Bukti dari data historis")
            c1, c2 = st.columns(2)
            c1.metric("Rata-rata penjualan Nov–Des", money(baseline))
            c2.metric("Tahun pembanding", ", ".join(yearly_seasonal["Year"].astype(str)))

            yearly_seasonal["Tahun"] = yearly_seasonal["Year"].astype(str)
            fig = px.bar(
                yearly_seasonal, x="Tahun", y="Sales_Nov_Dec",
                title="Penjualan November–Desember per Tahun",
                text_auto=",.0f",
                color_discrete_sequence=[CHART_BLUE],
            )
            show(fig, 360)

            divider()
            st.markdown("##### Rencana pelaksanaan")
            st.markdown(
                "1. **Awal November:** menyusun kalender promosi pra-Natal dan memetakan kebutuhan stok.\n"
                "2. **Pertengahan November:** mengamankan kapasitas gudang dan jadwal tenaga kerja.\n"
                "3. **Akhir November:** menyiapkan stok cadangan untuk toko dengan kontribusi tinggi.\n"
                "4. **Desember:** memantau penjualan dan melakukan penyesuaian distribusi.\n"
                "5. **Januari:** mengevaluasi sisa persediaan dan menyesuaikan pemesanan setelah musim puncak."
            )

            divider()
            st.markdown("##### Simulasi potensi dampak")
            uplift = st.slider(
                "Asumsi kenaikan penjualan November–Desember (%)",
                min_value=0.0, max_value=15.0, value=3.0, step=0.5,
                key="christmas_uplift",
            )

            additional = baseline * uplift / 100
            c1, c2, c3 = st.columns(3)
            c1.metric("Baseline", money(baseline))
            c2.metric("Potensi tambahan", money(additional), delta=f"{uplift:+.1f}%")
            c3.metric("Simulasi penjualan", money(baseline + additional))

            st.markdown("##### KPI keberhasilan")
            st.markdown(
                "- Pertumbuhan total penjualan November–Desember.\n"
                "- Pertumbuhan penjualan per toko.\n"
                "- Fill rate atau tingkat pemenuhan pesanan.\n"
                "- Jam lembur tenaga kerja.\n"
                "- Ketersediaan stok sebelum periode pra-Natal."
            )
            st.caption("Fill rate, jam lembur, dan ketersediaan stok membutuhkan data operasional tambahan.")

    # ========================================================
    # SUB-TAB 3 - CLASS A STORES
    # ========================================================
    with sim_tabs[2]:
        st.markdown("#### 3. Prioritas Toko Kelas A")
        st.markdown(
            "**Tujuan keputusan:** memprioritaskan alokasi sumber daya pada toko yang "
            "memiliki kontribusi penjualan terbesar."
        )

        class_a = abc[abc["Class"] == "A"].sort_values("Total_Sales", ascending=False).copy()
        class_a_sales = class_a["Total_Sales"].sum()
        class_a_share = class_a_sales / abc["Total_Sales"].sum()

        st.markdown("##### Bukti dari data historis")
        c1, c2, c3 = st.columns(3)
        c1.metric("Jumlah toko kelas A", len(class_a))
        c2.metric("Kontribusi penjualan", f"{class_a_share:.1%}")
        c3.metric("Total toko", total_stores)

        class_a["Toko"] = "Toko " + class_a["Store"].astype(str)
        fig = px.bar(
            class_a, x="Toko", y="Total_Sales",
            title="Total Penjualan Toko Kelas A",
            text_auto=",.0f",
            color_discrete_sequence=[CHART_BLUE],
        )
        fig.update_xaxes(type="category")
        show(fig, 380)

        divider()
        st.markdown("##### Rencana pelaksanaan")
        st.markdown(
            "1. Memprioritaskan toko kelas A dalam perencanaan distribusi ketika persediaan terbatas.\n"
            "2. Memantau penjualan dan pola permintaan setiap minggu.\n"
            "3. Menetapkan target layanan lebih tinggi untuk toko A.\n"
            "4. Mengidentifikasi toko kelas A yang mulai mengalami penurunan penjualan."
        )

        divider()
        st.markdown("##### Simulasi potensi dampak")
        uplift = st.slider(
            "Asumsi kenaikan penjualan toko kelas A (%)",
            min_value=0.0, max_value=15.0, value=3.0, step=0.5,
            key="class_a_uplift",
        )

        baseline = average_weekly_network * class_a_share
        additional = baseline * uplift / 100

        c1, c2, c3 = st.columns(3)
        c1.metric("Baseline kelas A / pekan", money(baseline))
        c2.metric("Potensi tambahan / pekan", money(additional), delta=f"{uplift:+.1f}%")
        c3.metric("Simulasi penjualan / pekan", money(baseline + additional))
        st.caption(
            "Simulasi menggunakan kontribusi kelas A historis sebagai proporsi baseline "
            "rata-rata penjualan mingguan jaringan."
        )

        st.markdown("##### KPI keberhasilan")
        st.markdown(
            "- Pertumbuhan penjualan toko kelas A.\n"
            "- Kontribusi kelas A terhadap total penjualan.\n"
            "- Jumlah toko kelas A yang mencapai target penjualan.\n"
            "- Stock-out rate.\n"
            "- Kepuasan pelanggan."
        )
        st.caption("KPI stock-out dan kepuasan pelanggan membutuhkan data operasional tambahan.")

    # ========================================================
    # SUB-TAB 4 - DECLINING STORES
    # ========================================================
    with sim_tabs[3]:
        st.markdown("#### 4. Perbaikan Toko yang Mengalami Penurunan")
        st.markdown(
            "**Tujuan keputusan:** mengidentifikasi toko yang mengalami penurunan dan "
            "menyusun target pemulihan penjualan."
        )

        if declining.empty:
            st.warning("Data pembanding Februari–Oktober 2011 dan 2012 tidak tersedia secara lengkap.")
        else:
            declining_only = declining[declining["Growth"] < 0].copy()

            c1, c2, c3 = st.columns(3)
            c1.metric("Jumlah toko menurun", len(declining_only))
            c2.metric(
                "Penurunan terdalam",
                percent(declining_only["Growth"].min() * 100) if not declining_only.empty else "-",
            )
            c3.metric("Toko yang dibandingkan", len(declining))

            plot_dec = declining.copy()
            plot_dec["Toko"] = plot_dec["Store"].astype(str)
            plot_dec["Pertumbuhan"] = plot_dec["Growth"] * 100
            fig = px.bar(
                plot_dec, x="Toko", y="Pertumbuhan", color="Status",
                title="Pertumbuhan Penjualan Feb–Okt 2012 vs 2011 (%)",
                labels={"Pertumbuhan": "Pertumbuhan (%)", "Toko": "Toko"},
                color_discrete_map={"Menurun": WALMART_RED, "Stabil / Meningkat": CHART_BLUE},
            )
            fig.add_hline(y=0, line_dash="dash", line_color=INK)
            fig.update_xaxes(type="category", tickangle=-90)
            show(fig, 380)

            st.markdown("##### Daftar toko yang perlu dievaluasi")
            display = declining_only.copy()
            display["Growth"] = display["Growth"] * 100
            table(
                display[["Store", "Sales_2011", "Sales_2012", "Growth"]],
                column_config={
                    "Store": st.column_config.NumberColumn("Toko"),
                    "Sales_2011": st.column_config.NumberColumn("Rata-rata 2011 ($)", format="$%.0f"),
                    "Sales_2012": st.column_config.NumberColumn("Rata-rata 2012 ($)", format="$%.0f"),
                    "Growth": st.column_config.NumberColumn("Pertumbuhan (%)", format="%.2f"),
                },
            )

            divider()
            st.markdown("##### Rencana pelaksanaan")
            st.markdown(
                "1. Mengidentifikasi toko dengan penurunan terbesar.\n"
                "2. Memeriksa stok, variasi produk, harga, dan kondisi lokal.\n"
                "3. Membandingkan toko menurun dengan toko sejenis yang mengalami pertumbuhan.\n"
                "4. Menjalankan tindakan perbaikan secara bertahap.\n"
                "5. Memantau hasil selama dua kuartal."
            )

            divider()
            st.markdown("##### Simulasi potensi pemulihan")
            s_rec1, s_rec2 = st.columns(2)
            recovery = s_rec1.slider(
                "Persentase penurunan yang diasumsikan berhasil dipulihkan (%)",
                min_value=0, max_value=100, value=50, step=5,
                key="store_recovery",
            )
            weeks = s_rec2.number_input(
                "Jumlah minggu untuk estimasi periode pembanding",
                min_value=1, max_value=52, value=39, step=1,
                key="store_recovery_weeks",
            )

            total_gap = declining_only["Gap_Per_Week"].sum() * weeks
            potential_recovery = total_gap * recovery / 100

            c1, c2, c3 = st.columns(3)
            c1.metric("Estimasi selisih penjualan", money(total_gap))
            c2.metric("Potensi pemulihan", money(potential_recovery), delta=f"{recovery}%")
            c3.metric("Sisa selisih", money(total_gap - potential_recovery))
            st.caption(
                "Estimasi menggunakan selisih rata-rata penjualan mingguan 2011 dan 2012 pada "
                "toko yang menurun, dikalikan jumlah minggu yang dipilih (default 39 minggu = "
                "periode Feb–Okt). Ini bukan penjualan aktual atau jaminan pemulihan."
            )

            st.markdown("##### KPI keberhasilan")
            st.markdown(
                "- Pertumbuhan penjualan toko setelah perbaikan.\n"
                "- Persentase pemulihan selisih penjualan.\n"
                "- Jumlah toko yang kembali mencapai pertumbuhan positif.\n"
                "- Ketersediaan produk.\n"
                "- Jumlah pengunjung toko."
            )
            st.caption("Jumlah pengunjung dan ketersediaan produk memerlukan data tambahan.")

    # ========================================================
    # SUB-TAB 5 - KPI MONITORING
    # ========================================================
    with sim_tabs[4]:
        st.markdown("#### 5. KPI Monitoring dan Evaluasi")
        st.markdown(
            "Bagian ini digunakan untuk menilai apakah keputusan bisnis berhasil setelah diterapkan. "
            "KPI penjualan dapat dihitung dari dataset, sedangkan KPI operasional dapat dimasukkan "
            "melalui data tambahan."
        )

        st.markdown("##### A. KPI yang tersedia dari dataset")
        kpi_sales = (
            d.groupby("Year")
            .agg(
                Total_Sales=("Weekly_Sales", "sum"),
                Average_Weekly=("Weekly_Sales", "mean"),
                Number_of_Stores=("Store", "nunique"),
            )
            .reset_index()
        )
        table(
            kpi_sales,
            column_config={
                "Year": st.column_config.NumberColumn("Tahun", format="%d"),
                "Total_Sales": st.column_config.NumberColumn("Total Penjualan ($)", format="$%.0f"),
                "Average_Weekly": st.column_config.NumberColumn("Rata-rata / Toko / Pekan ($)", format="$%.0f"),
                "Number_of_Stores": st.column_config.NumberColumn("Jumlah Toko"),
            },
        )

        st.markdown("##### B. KPI setelah implementasi")
        st.info(
            "Unggah data monitoring aktual setelah keputusan diterapkan. Data ini tidak tersedia "
            "dalam berkas historis Walmart_Cleaned.csv."
        )

        with st.expander("📄 Lihat format kolom CSV monitoring yang disarankan", expanded=False):
            st.markdown(
                "Gunakan satu baris untuk setiap toko pada setiap minggu dengan kolom berikut:\n"
                "- `Date`, `Store`, `Weekly_Sales` *(kolom wajib)*\n"
                "- `Stockout_Rate`, `Fill_Rate`, `Overtime_Hours`, `Customer_Satisfaction`, "
                "`Inventory_Turnover`, `Foot_Traffic` *(kolom operasional tambahan)*"
            )

        uploaded_kpi = st.file_uploader(
            "Unggah file KPI aktual (CSV)",
            type=["csv"],
            key="actual_kpi_upload",
        )

        if uploaded_kpi is not None:
            actual_kpi = pd.read_csv(uploaded_kpi)
            required_kpi = ["Date", "Store", "Weekly_Sales"]
            missing_kpi = [c for c in required_kpi if c not in actual_kpi.columns]

            if missing_kpi:
                st.error(f"Kolom wajib belum tersedia: {missing_kpi}")
            else:
                actual_kpi["Date"] = pd.to_datetime(actual_kpi["Date"], errors="coerce")
                actual_kpi["Weekly_Sales"] = pd.to_numeric(actual_kpi["Weekly_Sales"], errors="coerce")
                actual_kpi = actual_kpi.dropna(subset=["Date", "Weekly_Sales"])

                st.success(f"Berhasil membaca {len(actual_kpi):,} baris data monitoring.")

                st.markdown("###### Penjualan aktual")
                actual_total = actual_kpi["Weekly_Sales"].sum()
                st.metric("Total penjualan aktual", money(actual_total))

                actual_kpi["Period"] = actual_kpi["Date"].dt.to_period("W").astype(str)
                weekly_actual = (
                    actual_kpi.groupby("Period")["Weekly_Sales"]
                    .sum()
                    .reset_index()
                )
                fig = px.line(
                    weekly_actual, x="Period", y="Weekly_Sales",
                    title="Perkembangan Penjualan Setelah Implementasi",
                    markers=True,
                    color_discrete_sequence=[CHART_BLUE],
                )
                show(fig, 360)

                operational_kpis = {
                    "Stockout_Rate": ("Stock-out Rate (%)", False),
                    "Fill_Rate": ("Fill Rate (%)", True),
                    "Overtime_Hours": ("Jam Lembur", False),
                    "Customer_Satisfaction": ("Kepuasan Pelanggan", True),
                    "Inventory_Turnover": ("Inventory Turnover", True),
                    "Foot_Traffic": ("Jumlah Pengunjung", True),
                }
                available = [col for col in operational_kpis if col in actual_kpi.columns]

                if available:
                    st.markdown("###### Hasil KPI operasional aktual")
                    rows = []
                    for col in available:
                        actual_kpi[col] = pd.to_numeric(actual_kpi[col], errors="coerce")
                        rows.append({
                            "KPI": operational_kpis[col][0],
                            "Nilai Aktual": actual_kpi[col].mean(),
                        })
                    table(
                        pd.DataFrame(rows),
                        column_config={
                            "Nilai Aktual": st.column_config.NumberColumn("Nilai Aktual", format="%.2f"),
                        },
                    )
                else:
                    st.warning(
                        "Data operasional belum tersedia. Unggah kolom KPI tambahan untuk "
                        "mengevaluasi kinerja operasional."
                    )

                divider()
                st.markdown("##### D. Unduh hasil monitoring")
                st.download_button(
                    "⬇️ Unduh Data KPI",
                    data=actual_kpi.to_csv(index=False).encode("utf-8-sig"),
                    file_name="walmart_kpi_monitoring.csv",
                    mime="text/csv",
                )
        else:
            st.warning(
                "Belum ada data implementasi aktual. Status keberhasilan keputusan belum dapat "
                "ditentukan hanya dari simulasi."
            )

        divider()
        st.markdown("##### C. Cara menentukan keberhasilan")
        st.markdown(
            "Keputusan dapat dinilai berhasil apabila KPI aktual mencapai target yang sudah "
            "ditetapkan dan hasilnya dibandingkan dengan baseline yang sebanding, misalnya:\n"
            "- Pertumbuhan penjualan mencapai target.\n"
            "- Kontribusi penjualan toko kelas A tetap terjaga.\n"
            "- Penurunan toko menunjukkan pemulihan.\n"
            "- Stock-out berkurang dan fill rate meningkat."
        )
        st.caption(
            "Target KPI operasional harus ditentukan berdasarkan data internal Walmart, bukan "
            "diasumsikan sebagai hasil historis dataset ini."
        )

    divider()
    catatan(
        "Simulasi menunjukkan potensi tambahan penjualan, bukan laba bersih. Dataset historis "
        "Walmart hanya mencakup 2010–2012 dan tidak memuat biaya, margin, maupun data operasional persediaan."
    )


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
        st.caption("Filter berlaku untuk tab 1–4. Tab **Pusat Keputusan** dan **Decision Simulator** "
                   "selalu menggunakan seluruh data agar rekomendasi dan baseline stabil.")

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
st.sidebar.caption("Save Money. Live Better. · Walmart BI v2.5")

# ----------------------------------------------------------------------------
# TAB
# ----------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Ringkasan", "🏬 Analisis Toko", "📅 Musiman & Hari Libur",
    "🌡️ Faktor Eksternal", "🎯 Pusat Keputusan", "🧮 Decision Simulator"])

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
            f"{years_all[0]}–{years_all[-1]}) agar rekomendasi tetap stabil."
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
    st.markdown("#### Kesimpulan")
    st.markdown(
        "Berdasarkan seluruh analisis, **prioritas utama "
        "terletak pada pengelolaan musim puncak (Thanksgiving dan Desember), perlindungan "
        "toko kelas A, serta pemulihan toko yang menurun**. Faktor eksternal seperti suhu "
        "dan pengangguran berperan sebagai sinyal pendukung, bukan penentu utama. "
        "Untuk melihat simulasi dampak skenario serta evaluasi KPI, silakan buka tab "
        "**🧮 Decision Simulator**."
    )

# ============================================================================
# TAB 6 — DECISION SIMULATOR & IMPLEMENTATION
# ============================================================================
with tab6:
    render_decision_simulator(df_all)
