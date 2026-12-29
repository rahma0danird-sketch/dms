from zoneinfo import ZoneInfo
import re
from datetime import datetime
from html import escape as esc
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# KONFIGURASI
# ============================================================
SHEET_ID = "1haISBZCPqRDGIFIgiSQg81HBKrREFFsIje1mEP1a9Pk"
GID = "1181797970"   # tab Domestik
SHEET_NAME = ""
SHEET_KELUAR = "Sampah Keluar"
SHEET_INTL = "Internasional"


# Logo dibaca dari file logo.jpg / logo.png di folder yang sama dengan app.py
def _load_logo():
    import base64
    from pathlib import Path
    base = Path(__file__).parent
    for name, mime in (("logo.jpg", "jpeg"), ("logo.jpeg", "jpeg"), ("logo.png", "png")):
        p = base / name
        if p.exists():
            return mime, base64.b64encode(p.read_bytes()).decode()
    return "png", ""


LOGO_MIME, LOGO_B64 = _load_logo()

BASE = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
CANDIDATE_URLS = []
if GID:
    CANDIDATE_URLS.append(f"{BASE}/export?format=csv&gid={GID}")
if SHEET_NAME:
    CANDIDATE_URLS.append(f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_NAME)}")
CANDIDATE_URLS += [f"{BASE}/export?format=csv", f"{BASE}/gviz/tq?tqx=out:csv"]

MASUK = ["Masuk Landside", "Masuk Airside", "Masuk Tenant KSA", "Masuk Kargo"]
PRODUK = ["Pet", "Emberan", "Tissue", "Plastik", "Boncos",
          "Kardus", "Kaleng", "Beling", "Catering", "Rongsok"]
KELUAR = ["Keluar Residu", "Keluar offtaker", "Keluar RDF"]
C_MAP = {"Masuk Landside": "#1D63D8", "Masuk Airside": "#8B6CF0",
         "Masuk Internasional": "#F5A524",
         "Masuk Tenant KSA": "#38BDF8", "Masuk Kargo": "#10B981"}
KEL_WARNA = {"Keluar Residu": "#F59E0B", "Keluar offtaker": "#10B981", "Keluar RDF": "#6366F1"}
LBL_KEL = {"Keluar Residu": "Residu", "Keluar offtaker": "Offtaker", "Keluar RDF": "RDF"}
OPSI_KEL = {"Semua": KELUAR, "Residu": ["Keluar Residu"],
            "Offtaker": ["Keluar offtaker"], "RDF": ["Keluar RDF"]}
OPSI_MASUK = {"Semua": MASUK, "Landside": ["Masuk Landside"], "Airside": ["Masuk Airside"],
              "KSA": ["Masuk Tenant KSA"], "Kargo": ["Masuk Kargo"]}
SUBS_KEL = [("domestik", "Domestik"), ("internasional", "Internasional (Dibakar)")]
SUBS_MASUK = [("domestik", "Domestik"), ("internasional", "Internasional")]

C_BLUE = "#0B4FB3"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
WEEK = 7 * 24 * 3600 * 1000
FONT = dict(size=12, color="#33415C")
PAL = ["#0B4FB3", "#7CC0FF", "#F23A3A", "#F5A524", "#2FBF7A", "#8B6CF0", "#14B8A6", "#EC4899",
       "#64748B", "#84CC16", "#B45309", "#0F172A", "#A855F7", "#F97316", "#06B6D4", "#E11D48",
       "#4D7C0F", "#94A3B8", "#7C2D12", "#1E40AF"]

st.set_page_config(page_title="Dashboard Volume Sampah TPST", page_icon="♻️",
                   layout="wide", initial_sidebar_state="expanded")


def _ver():
    try:
        return tuple(int(x) for x in st.__version__.split(".")[:2])
    except Exception:
        return (1, 0)


STRETCH = {"width": "stretch"} if _ver() >= (1, 50) else {"use_container_width": True}
PLOT_CFG = {"displayModeBar": False}


def fmt_date(d):
    return f"{d.day:02d} {BULAN[d.month - 1]} {d.year}"


def css(s):
    """CSS lewat st.html (tidak diproses sebagai Markdown, jadi tidak tampil sebagai teks di HP)."""
    if hasattr(st, "html"):
        st.html(s)
    else:
        st.markdown(re.sub(r"\n\s*", "", s), unsafe_allow_html=True)


def html(s):
    """HTML + SVG lewat st.markdown. st.html membuang tag <svg>, jadi ikon hilang.
    Baris dirapatkan supaya Markdown tidak menganggapnya blok kode."""
    st.markdown(re.sub(r"\n\s*", "", s), unsafe_allow_html=True)


# ============================================================
# CSS
# ============================================================
CSS = """
<style>
:root { color-scheme: light; }
html, body, .stApp, [class*="st-"], button, input { font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif; }
[data-testid="stIconMaterial"], [class*="material-symbols"], .material-icons {
  font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', 'Material Icons' !important;
  font-feature-settings: 'liga' !important; letter-spacing: normal !important; }
.stApp { background: linear-gradient(180deg,#E9F0FC 0%,#F3F7FE 45%,#F6F9FF 100%); }
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer { display:none !important; }
[data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"], [data-testid="stSidebarHeader"] { display:none !important; }
.block-container { padding: 1.2rem 1.4rem 1.5rem 1.4rem !important; max-width: none !important; position: relative; }

/* SIDEBAR */
section[data-testid="stSidebar"] { background: linear-gradient(180deg,#0E2C63 0%,#0A2150 55%,#0A2352 100%);
  width: 210px !important; min-width: 210px !important; border-right: none !important; box-shadow:none !important; z-index:1000 !important; }
section[data-testid="stSidebar"] > div:first-child { width: 210px !important; }
[data-testid="stSidebarUserContent"] { padding: 1.6rem 0.9rem 1rem 0.9rem !important; }
[data-testid="stSidebarResizeHandle"], [data-testid="stSidebar"] [class*="ResizeHandle"], [data-testid="stSidebar"] [class*="resize"] { display:none !important; }
section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div,
[data-testid="stSidebarUserContent"], [data-testid="stSidebarContent"] { overflow: visible !important; }
.side-wrap { display:flex; flex-direction:column; min-height: calc(100vh - 3rem); }
.logo { text-align:center; margin-bottom: 26px; }
.logo .t1 { color:#fff; font-weight:800; font-size:23px; letter-spacing:.5px; }
.logo-card { background:transparent; padding:0; margin:0 6px; box-shadow:none; }
.logo-card img { width:100%; height:auto; display:block; }
.logo .t2 { color:#B9C8E6; font-size:13.5px; line-height:1.35; margin-top:12px; font-weight:600; }
a.nav { display:flex; align-items:center; gap:14px; padding: 13px 16px; border-radius: 14px; color:#B9C8E6 !important;
  font-weight:600; font-size:15px; text-decoration:none !important; margin-bottom:8px; }
a.nav svg { width:22px; height:22px; fill:currentColor; }
a.nav.active { background:#1F5FD0; color:#fff !important; box-shadow: 0 6px 16px rgba(31,95,208,.45); font-weight:700; }
a.nav:hover:not(.active) { background: rgba(255,255,255,.07); }
.nav-group { position:relative; }
.popup { position:absolute; left:calc(100% + 22px); top:-6px; width:230px; padding:10px; z-index:9999;
  background:#fff; border:1px solid #E3EAF7; border-radius:18px; box-shadow:0 14px 34px rgba(10,33,80,.22);
  opacity:0; visibility:hidden; transform:translateX(-8px); transition:opacity .15s, transform .15s, visibility .15s; }
.nav-group:hover .popup { opacity:1; visibility:visible; transform:translateX(0); }
.popup::before { content:""; position:absolute; left:-30px; top:0; width:30px; height:100%; }
.popup::after { content:""; position:absolute; left:-7px; top:22px; width:14px; height:14px; background:#fff;
  border-left:1px solid #E3EAF7; border-bottom:1px solid #E3EAF7; transform:rotate(45deg); }
.pop-title { font-size:11px; font-weight:700; letter-spacing:.8px; color:#8A97B3; padding:4px 12px 8px 12px; text-transform:uppercase; }
a.pop { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:11px; color:#1B2A4A !important;
  font-weight:600; font-size:14px; text-decoration:none !important; margin-bottom:3px; }
a.pop::before { content:""; width:8px; height:8px; border-radius:50%; background:#C5D4F0; }
a.pop:hover { background:#EAF2FF; }
a.pop.active { background:#1F5FD0; color:#fff !important; }
a.pop.active::before { background:#fff; }
.side-foot { margin-top:auto; padding: 0 8px 8px 8px; position:relative; }
.side-foot .leaf { position:absolute; left:-30px; bottom:70px; opacity:.18; width:150px; }
.side-foot .ln { height:1px; width:60%; background:#8FA6D3; margin-bottom:14px; }
.side-foot b { color:#fff; font-size:14px; display:block; margin-bottom:2px; }
.side-foot span { color:#B9C8E6; font-size:13px; line-height:1.4; display:block; }

/* HEADER */
.hero-art { position:absolute; top:-6px; right:190px; width:560px; height:175px; z-index:0; pointer-events:none; opacity:.9; }
@media (max-width: 1700px) { .hero-art { opacity:.25; } }
@media (max-width: 1450px) { .hero-art { display:none !important; } }
.updated { position:absolute; top:10px; right:1.4rem; z-index:5; display:flex; align-items:center; gap:12px;
  background:#fff; border:1px solid #E3EAF7; border-radius:16px; padding:9px 14px; box-shadow:0 3px 12px rgba(30,70,150,.08); }
.updated .dot { width:11px; height:11px; border-radius:50%; background:#22B573; box-shadow:0 0 0 4px rgba(34,181,115,.18); }
.updated .tx { font-size:11.5px; color:#35496F; line-height:1.35; font-weight:500; }
.updated .tx b { color:#0B2A6B; font-weight:700; }
.updated a { color:#22A06B !important; font-size:20px; text-decoration:none !important; line-height:1; }
.page-title { font-size: clamp(1.5rem, 2.1vw, 2.35rem); font-weight: 800; color:#0B2A6B; line-height:1.15;
  position:relative; z-index:2; letter-spacing:-.3px; padding-right: 260px; }
.page-sub { font-size:14.5px; color:#5A6B8F; margin:6px 0 0 0; position:relative; z-index:2; padding-right:260px; line-height:1.5; }
.title-bar { width:58px; height:5px; border-radius:6px; background:#22A06B; margin: 10px 0 14px 0; position:relative; z-index:2; }
.per-label { font-size:11px; font-weight:700; letter-spacing:.8px; color:#8A97B3; text-transform:uppercase;
  margin:0 0 4px 6px; position:relative; z-index:2; }
[data-testid="stDateInput"] { position:relative; z-index:2; }
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] input {
  border-radius: 999px !important; background:#fff !important; background-color:#fff !important;
  border-color:#E1E9F7 !important; color:#1B2A4A !important; -webkit-text-fill-color:#1B2A4A !important; }
[data-testid="stDateInput"] input { font-weight:600; font-size:14.5px; }
[data-testid="stDateInput"] svg { fill:#6B7FA8 !important; color:#6B7FA8 !important; }
[data-testid="stDateInput"] > div > div { box-shadow: 0 3px 12px rgba(30,70,150,.07); border-radius:999px; }
[data-baseweb="popover"] [data-baseweb="calendar"],
[data-baseweb="popover"] [data-baseweb="calendar"] * { background-color:#fff; color:#1B2A4A; }
[data-baseweb="popover"] [aria-selected="true"], [data-baseweb="popover"] [aria-selected="true"] * {
  background-color:#1F5FD0 !important; color:#fff !important; }

/* KPI */
.kpi-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap:16px; margin: 14px 0 6px 0; position:relative; z-index:3; }
.kpi { position:relative; overflow:hidden; border-radius:20px; padding:20px 20px 16px 20px; min-height:130px;
  display:flex; align-items:center; gap:16px; border:1.5px solid rgba(255,255,255,.9); box-shadow:0 6px 20px rgba(30,70,150,.09); }
.kpi.blue   { background: linear-gradient(135deg,#E3EFFF 0%,#F5FAFF 100%); }
.kpi.green  { background: linear-gradient(135deg,#E3F7EC 0%,#F6FCF9 100%); }
.kpi.orange { background: linear-gradient(135deg,#FFEFD8 0%,#FFF9F0 100%); }
.kpi.purple { background: linear-gradient(135deg,#ECE7FF 0%,#F8F6FF 100%); }
.kpi-ic { width:64px; height:64px; min-width:64px; border-radius:50%; display:flex; align-items:center; justify-content:center; }
.kpi-ic svg { width:30px; height:30px; fill:currentColor; }
.kpi-ic .sym { font-size:34px; line-height:1; }
.kpi.blue .kpi-ic   { background:#CBE0FF; color:#0B4FB3; }
.kpi.green .kpi-ic  { background:#C9EEDB; color:#1E9E5E; }
.kpi.orange .kpi-ic { background:#FFE0B0; color:#F28C0F; }
.kpi.purple .kpi-ic { background:#DCD2FF; color:#6B4FD8; }
.kpi-tx { position:relative; z-index:2; min-width:0; }
.kpi-lb { font-size:14px; color:#2D3E63; font-weight:500; }
.kpi-val { font-size:clamp(1.2rem, 1.35vw, 1.85rem); font-weight:800; color:#0B2A6B; line-height:1.2; white-space:nowrap; letter-spacing:-.3px; }
.kpi-d { font-size:13px; font-weight:700; margin-top:4px; }
.kpi-d.up { color:#16A05A; } .kpi-d.down { color:#E03A3A; } .kpi-d.na { color:#8A97B3; font-weight:600; }
.kpi-sp { position:absolute; right:10px; bottom:6px; opacity:.55; }
.kpi-sp svg { width:110px; height:38px; }
@media (max-width: 1500px) { .kpi-sp { display:none; } }

/* CARDS */
[class*="st-key-card_"] { background:#fff; border-radius:20px; border:1px solid #E6EEFB; padding: 16px 20px 8px 20px;
  box-shadow: 0 6px 20px rgba(30,70,150,.07); position:relative; z-index:2; }
.ctitle { display:flex; align-items:center; gap:12px; font-weight:700; font-size:17px; color:#0B2A6B; }
.cicon { width:34px; height:34px; border-radius:10px; background:#E4EEFF; color:#0B4FB3; display:flex; align-items:center; justify-content:center; }
.cicon svg { width:19px; height:19px; fill:currentColor; }
.insight { background: linear-gradient(160deg,#E3F6EC 0%,#F3FBF7 100%); border:1px solid #D5EFE1; border-radius:20px; padding:18px 18px;
  box-shadow:0 6px 20px rgba(30,70,150,.06); min-height:300px; position:relative; overflow:hidden; z-index:2; }
.insight .ih { display:flex; align-items:center; gap:10px; font-weight:700; font-size:17px; color:#0B2A6B; margin-bottom:14px; }
.insight .ib { width:34px; height:34px; border-radius:50%; background:#CDEFDD; display:flex; align-items:center; justify-content:center; font-size:18px; }
.insight p { font-size:13.5px; line-height:1.55; color:#1E2F52; margin:0; }
.insight .lf { position:absolute; right:-6px; bottom:-6px; width:92px; }

/* TEKS GRAFIK PLOTLY */
.js-plotly-plot .legendtext,
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text,
.js-plotly-plot .xtitle, .js-plotly-plot .ytitle,
.js-plotly-plot .g-xtitle text, .js-plotly-plot .g-ytitle text,
.js-plotly-plot .annotation-text { fill:#33415C !important; opacity:1 !important; }
.js-plotly-plot .xtitle, .js-plotly-plot .ytitle,
.js-plotly-plot .g-xtitle text, .js-plotly-plot .g-ytitle text { fill:#1B2A4A !important; }
.js-plotly-plot .slicetext text { fill:#fff !important; }
/* TOOLTIP PLOTLY */
.js-plotly-plot .hoverlayer .hovertext text,
.js-plotly-plot .hoverlayer .legend text,
.js-plotly-plot .hoverlayer text {
  fill:#fff !important; opacity:1 !important; }

/* ===== SEMUA BERGERAK SAAT KURSOR DIARAHKAN ===== */
.kpi, [class*="st-key-card_"], .insight, a.nav, a.pop, .updated,
.stButton > button, .stDownloadButton > button, [data-testid="stDateInput"] > div > div {
  transition: transform .22s cubic-bezier(.2,.8,.2,1), box-shadow .22s ease, background .2s ease, border-color .2s ease; }
.kpi-ic, .cicon, a.nav svg, .ib, .kpi-sp { transition: transform .3s cubic-bezier(.3,1.6,.5,1), box-shadow .3s ease, opacity .25s ease; }
.kpi:hover { transform: translateY(-6px); box-shadow: 0 16px 34px rgba(30,70,150,.20); }
.kpi:hover .kpi-ic { transform: scale(1.18) rotate(-8deg); box-shadow: 0 8px 18px rgba(30,70,150,.25); }
.kpi:hover .kpi-sp { opacity:.95; transform: translateX(-4px); }
[class*="st-key-card_"]:hover { transform: translateY(-4px); box-shadow: 0 16px 34px rgba(30,70,150,.15); border-color:#CFE0FA; }
[class*="st-key-card_"]:hover .cicon { transform: scale(1.2) rotate(8deg); box-shadow: 0 6px 14px rgba(30,70,150,.22); }
.insight:hover { transform: translateY(-4px); box-shadow: 0 16px 34px rgba(30,160,100,.18); }
.insight:hover .ib { transform: scale(1.2) rotate(10deg); }
a.nav:hover:not(.active) { transform: translateX(5px); background: rgba(255,255,255,.12); }
a.nav.active:hover { transform: translateX(3px); }
a.nav:hover svg { transform: scale(1.25) rotate(-8deg); }
a.pop:hover { transform: translateX(3px); }
a.pop:hover::before { background:#1F5FD0; }
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stDateInput"] > div > div:hover, .updated:hover {
  transform: translateY(-2px); box-shadow: 0 8px 18px rgba(30,70,150,.14); }
@keyframes naikpelan { from { opacity:0; transform: translateY(14px); } to { opacity:1; transform: translateY(0); } }
.kpi { animation: naikpelan .5s ease backwards; }
.kpi:nth-child(2) { animation-delay:.06s; } .kpi:nth-child(3) { animation-delay:.12s; } .kpi:nth-child(4) { animation-delay:.18s; }
[class*="st-key-card_"], .insight { animation: naikpelan .55s ease .15s backwards; }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }

/* MOBILE (harus paling bawah) */
.mnav { display:none; }
@media (max-width: 900px) {
  section[data-testid="stSidebar"], [data-testid="stSidebar"] { display:none !important; }
  .block-container { padding: .8rem .8rem 1.2rem .8rem !important; }
  .hero-art { display:none !important; }
  .updated { position:static; margin:0 0 10px 0; width:fit-content; }
  .page-title { font-size:1.5rem; padding-right:0; }
  .page-sub { padding-right:0; font-size:13px; }
  .kpi-grid { grid-template-columns: 1fr 1fr; gap:10px; }
  .kpi { padding:14px; min-height:96px; gap:10px; }
  .kpi-ic { width:44px; height:44px; min-width:44px; }
  .kpi-ic svg { width:22px; height:22px; }
  .kpi-sp { display:none; }
  .kpi-lb { font-size:12px; }
  .kpi-val { font-size:1.05rem; }
  [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; gap:12px !important; }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"] > [data-testid="column"] { min-width:100% !important; flex:1 1 100% !important; }
  .mnav { display:block; margin-bottom:10px; }
  .mnav .row { display:flex; gap:8px; overflow-x:auto; padding-bottom:6px; -webkit-overflow-scrolling:touch; }
  .mnav a { white-space:nowrap; padding:8px 14px; border-radius:999px; background:#fff; color:#1B2A4A !important;
    border:1px solid #DCE6F7; font-weight:600; font-size:13px; text-decoration:none !important; }
  .mnav a.on { background:#1F5FD0; color:#fff !important; border-color:#1F5FD0; }
  .mnav .sub a { background:#EAF2FF; font-size:12px; padding:6px 12px; }
  .mnav .sub a.on { background:#0B4FB3; color:#fff !important; }
}
</style>
"""
FONT_CSS = ("<style>@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:"
            "wght@400;500;600;700;800&display=swap');</style>")
css(CSS)
css(FONT_CSS)
css("""
<style>
/* ===== SIDEBAR MELAYANG (TERANG, TEKS GELAP) ===== */
section[data-testid="stSidebar"] {
  background: transparent !important; width: 252px !important; min-width: 252px !important;
  padding: 14px 0 14px 14px !important; box-sizing: border-box !important; }
section[data-testid="stSidebar"] > div:first-child {
  width: 238px !important; height: calc(100vh - 28px) !important;
  background: linear-gradient(170deg, #FFFFFF 0%, #F3F7FE 100%) !important;
  border-radius: 28px !important; border: 1px solid #E3EAF7 !important;
  box-shadow: 0 18px 44px rgba(30,70,150,.18), 0 3px 12px rgba(30,70,150,.08) !important;
  overflow: visible !important; }
[data-testid="stSidebarContent"], [data-testid="stSidebarUserContent"],
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { background: transparent !important; }
[data-testid="stSidebarUserContent"] { padding: 1.4rem 0.8rem 1rem 0.8rem !important; }
.side-wrap { min-height: calc(100vh - 110px); }
.logo { margin-bottom: 22px; }
.logo-card { background: #F3F7FE; border: 1px solid #E3EAF7; border-radius: 20px;
  padding: 12px 10px !important; margin: 0 4px !important; }
.logo .t2 { color: #0B2A6B !important; font-size: 12.5px; font-weight: 700; letter-spacing: .3px; }
.nav-label { font-size:10.5px; font-weight:700; letter-spacing:.9px; color:#8A97B3; text-transform:uppercase;
  margin:14px 0 6px 10px; }
a.nav { gap: 12px; padding: 9px 12px; border-radius: 16px; font-size: 14.5px; font-weight: 700;
  color: #0B2A6B !important; white-space: nowrap; margin-bottom: 6px; border: 1px solid transparent; }
a.nav span { white-space: nowrap; color: inherit !important; }
a.nav svg { width: 34px !important; height: 34px !important; min-width: 34px; padding: 8px; box-sizing: border-box;
  border-radius: 11px; background: #E4EEFF; color: #0B4FB3; fill: currentColor; flex-shrink: 0; }
a.nav:hover:not(.active) { background: #EAF2FF; border-color: #D5E3FA; color: #0B2A6B !important; }
a.nav.active { background: linear-gradient(135deg, #2D74E8 0%, #1F5FD0 100%); color: #fff !important;
  box-shadow: 0 10px 22px rgba(31,95,208,.40); border-color: rgba(255,255,255,.25); }
a.nav.active svg { background: rgba(255,255,255,.24); color: #fff; }
.popup { left: calc(100% + 18px); }
.side-foot { padding: 0 6px 6px 6px; }
.side-foot b { color: #0B2A6B !important; }
.side-foot span { color: #35496F !important; }
.side-foot .leaf { left: auto; right: 4px; bottom: 56px; width: 96px; opacity: .35; }
.side-foot .ln { width: 100%; background: #D5E3FA; }
.block-container { padding-left: 1.2rem !important; }

/* ===== ALUR 3 LANGKAH & KESIMPULAN ===== */
.flow { display:grid; grid-template-columns:1fr auto 1fr auto 1fr; gap:10px; align-items:stretch; margin:12px 0 8px 0; position:relative; z-index:3; }
.flow .st { background:#fff; border:1px solid #E6EEFB; border-radius:18px; padding:14px 18px; box-shadow:0 6px 20px rgba(30,70,150,.07);
  border-top:4px solid #1F5FD0; }
.flow .st.s2 { border-top-color:#2FBF7A; } .flow .st.s3 { border-top-color:#F5A524; }
.flow .st small { color:#5A6B8F; font-weight:700; font-size:11.5px; text-transform:uppercase; letter-spacing:.7px; }
.flow .st b { display:block; font-size:1.45rem; color:#0B2A6B; margin:3px 0 2px 0; letter-spacing:-.3px; }
.flow .st span { font-size:12.5px; color:#35496F; }
.flow .ar { align-self:center; font-size:26px; color:#1F5FD0; font-weight:800; }
@media (max-width:900px) { .flow { grid-template-columns:1fr; } .flow .ar { transform:rotate(90deg); justify-self:center; } }
.insight.slim { min-height:0; margin:6px 0 4px 0; padding:14px 120px 14px 18px; }
.insight.slim .ih { margin-bottom:8px; font-size:15px; }
.insight.slim p { font-size:14px; }
.insight.slim .lf { width:84px; }
@media (max-width:900px) { .insight.slim { padding-right:18px; } .insight.slim .lf { display:none; } }
.read-guide { font-size:12.5px; color:#5A6B8F; margin:2px 0 6px 4px; position:relative; z-index:2; }
</style>
""")

# ============================================================
# IKON & ILUSTRASI (SVG)
# ============================================================
ICON_TRASH = '<svg viewBox="0 0 24 24"><path d="M9 3h6l1 2h4v2H4V5h4l1-2zM6 9h12l-1 12H7L6 9zm3.2 2v8h1.6v-8H9.2zm4 0v8h1.6v-8h-1.6z"/></svg>'
ICON_FACTORY = '<svg viewBox="0 0 24 24"><path d="M2 21V10l6 3.5V10l6 3.5V4h3.5v9H21v8H2zm4-3h2.5v-2.5H6V18zm5 0h2.5v-2.5H11V18zm5 0h2.5v-2.5H16V18z"/></svg>'
ICON_LEAF = '<svg viewBox="0 0 24 24"><path d="M21 3C11 3 4.5 8.5 4.5 15.5c0 1.6.4 3 1 4.2C7 15 9.8 12 13.5 10c-3 3-5 6-5.6 9.7 1 .3 2 .4 3 .4C18 20 21 13 21 3z"/></svg>'
ICON_BAR = '<svg viewBox="0 0 24 24"><path d="M4 20V10h4v10H4zm6 0V4h4v16h-4zm6 0v-7h4v7h-4z"/></svg>'
ICON_LINE = '<svg viewBox="0 0 24 24"><path d="M3 18.5l5.5-7 4 3L18 6l3 2-3.2 .2-5.3 8.3-4-3-3.6 4.5L3 18.5zM3 21h18v1.5H3z"/></svg>'
ICON_CUBE = '<svg viewBox="0 0 24 24"><path d="M12 2l9 5v10l-9 5-9-5V7l9-5zm0 2.3L5.6 8 12 11.7 18.4 8 12 4.3zM5 9.8v6.9l6 3.3v-6.9L5 9.8zm14 0l-6 3.3V20l6-3.3V9.8z"/></svg>'
ICON_PIE = '<svg viewBox="0 0 24 24"><path d="M11 2v10h10A10 10 0 0 0 11 2zM9 4.3A9 9 0 1 0 19.7 15H9V4.3z"/></svg>'
ICON_HOME = '<svg viewBox="0 0 24 24"><path d="M12 3l9 8h-3v9h-5v-6h-2v6H6v-9H3l9-8z"/></svg>'
ICON_REPORT = '<svg viewBox="0 0 24 24"><path d="M4 20V10h4v10H4zm6 0V4h4v16h-4zm6 0v-7h4v7h-4z"/></svg>'
ICON_GEAR = '<svg viewBox="0 0 24 24"><path d="M19.4 13a7.7 7.7 0 0 0 0-2l2.1-1.6-2-3.5-2.5 1a7.6 7.6 0 0 0-1.7-1L15 3h-4l-.4 2.9a7.6 7.6 0 0 0-1.7 1l-2.5-1-2 3.5L6.6 11a7.7 7.7 0 0 0 0 2l-2.1 1.6 2 3.5 2.5-1c.5.4 1.1.7 1.7 1L11 21h4l.4-2.9c.6-.3 1.2-.6 1.7-1l2.5 1 2-3.5L19.4 13zM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z"/></svg>'
ICON_OUT = '<svg viewBox="0 0 24 24"><path d="M5 3h8v2H5v14h8v2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zm11 4l5 5-5 5-1.4-1.4L17.2 13H9v-2h8.2l-2.6-2.6L16 7z"/></svg>'
ICON_WARN = '<svg viewBox="0 0 24 24"><path d="M12 2L1 21h22L12 2zm1 15h-2v-2h2v2zm0-4h-2V9h2v4z"/></svg>'
LEAF_BIG = '<svg viewBox="0 0 120 140" style="width:100%;height:auto"><path d="M20 130C0 70 30 20 100 8c8 60-20 110-70 122z" fill="#6E9BEA"/><path d="M60 120C50 80 70 40 110 30" fill="none" stroke="#0A2150" stroke-width="3"/></svg>'
LEAF_INS = '<svg viewBox="0 0 100 100" style="width:100%;height:auto"><path d="M92 92C40 94 8 62 14 14c46 2 82 30 78 78z" fill="#2EA866"/><path d="M80 80C60 60 44 44 26 28" fill="none" stroke="#E3F6EC" stroke-width="3"/><path d="M68 98C56 74 40 58 40 40c28 6 44 30 28 58z" fill="#43BF7C"/></svg>'

# ukuran pasti supaya ikon tidak membesar jika CSS terlambat termuat
for _n in ("ICON_TRASH ICON_FACTORY ICON_LEAF ICON_BAR ICON_LINE ICON_CUBE ICON_PIE "
           "ICON_HOME ICON_REPORT ICON_GEAR ICON_OUT ICON_WARN").split():
    globals()[_n] = globals()[_n].replace("<svg ", '<svg width="24" height="24" ', 1)

HERO = """
<svg class="hero-art" width="560" height="175" viewBox="0 0 560 175" xmlns="http://www.w3.org/2000/svg">
 <ellipse cx="280" cy="170" rx="300" ry="26" fill="#DDEAFB" opacity=".8"/>
 <g fill="#DCE7F8">
  <rect x="150" y="40" width="46" height="130" rx="3"/><rect x="200" y="62" width="38" height="108" rx="3"/>
  <rect x="250" y="16" width="40" height="154" rx="3"/><rect x="296" y="52" width="50" height="118" rx="3"/>
  <rect x="352" y="30" width="36" height="140" rx="3"/><rect x="394" y="70" width="50" height="100" rx="3"/>
  <rect x="448" y="48" width="34" height="122" rx="3"/>
 </g>
 <g fill="#F2F7FF" opacity=".95">
  <rect x="158" y="52" width="8" height="8"/><rect x="174" y="52" width="8" height="8"/><rect x="158" y="72" width="8" height="8"/><rect x="174" y="72" width="8" height="8"/>
  <rect x="260" y="30" width="8" height="8"/><rect x="274" y="30" width="8" height="8"/><rect x="260" y="52" width="8" height="8"/><rect x="274" y="52" width="8" height="8"/>
  <rect x="306" y="66" width="8" height="8"/><rect x="322" y="66" width="8" height="8"/><rect x="362" y="44" width="8" height="8"/><rect x="404" y="84" width="8" height="8"/><rect x="458" y="62" width="8" height="8"/>
 </g>
 <rect x="62" y="110" width="9" height="60" fill="#7A5A3A"/><circle cx="66" cy="90" r="40" fill="#3EA95A"/><circle cx="44" cy="106" r="26" fill="#52BB6B"/><circle cx="92" cy="108" r="24" fill="#2F9650"/>
 <rect x="124" y="128" width="7" height="42" fill="#7A5A3A"/><circle cx="127" cy="116" r="24" fill="#4DB765"/>
 <rect x="470" y="130" width="7" height="40" fill="#7A5A3A"/><circle cx="474" cy="116" r="26" fill="#3EA95A"/><circle cx="498" cy="128" r="18" fill="#52BB6B"/>
 <g class="truk">
 <rect x="206" y="82" width="170" height="64" rx="8" fill="#3FA75B"/>
 <rect x="206" y="82" width="170" height="14" rx="7" fill="#2F9650"/>
 <path d="M376 96h40l22 26v24h-62z" fill="#58BC6B"/><path d="M388 102h22l14 18h-36z" fill="#CFE6FF"/>
 <rect x="206" y="146" width="232" height="8" rx="3" fill="#2B7D44"/>
 <circle cx="248" cy="156" r="15" fill="#2D3A55"/><circle cx="248" cy="156" r="6" fill="#B8C4DA"/>
 <circle cx="406" cy="156" r="15" fill="#2D3A55"/><circle cx="406" cy="156" r="6" fill="#B8C4DA"/>
 <text x="291" y="132" font-size="46" text-anchor="middle" fill="#FFFFFF" font-family="Segoe UI Symbol, Arial">♻</text>
 </g>
</svg>
"""

# ============================================================
# PARAMETER HALAMAN, PERIODE & SIDEBAR
# ============================================================
PAGES = ("ringkasan", "dashboard", "keluar", "pemilahan", "nilai", "pengaturan")
params = st.query_params
page = params.get("page", "ringkasan")
if page not in PAGES:
    page = "ringkasan"
kel = params.get("kel", "domestik")
if kel not in ("domestik", "internasional") or page != "keluar":
    kel = "domestik"
msk = params.get("msk", "domestik")
if msk not in ("domestik", "internasional") or page != "dashboard":
    msk = "domestik"
if params.get("refresh"):
    st.cache_data.clear()
    try:
        del st.query_params["refresh"]
    except Exception:
        pass


def _pd(k_):
    v = str(params.get(k_, ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return None
    try:
        return datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError:
        return None


# Periode dibawa lewat alamat (?a=...&b=...) supaya ikut terbawa saat pindah halaman.
PA, PB = _pd("a"), _pd("b")
PER = f"&a={PA}&b={PB}" if (PA and PB and PA <= PB) else ""
GQ = str(params.get("g", ""))
if GQ in ("hari", "bulan"):
    PER += f"&g={GQ}"
if params.get("sb") == "mini":
    PER += "&sb=mini"


def _simpan_periode():
    v = st.session_state.get("rng_utama")
    if isinstance(v, (tuple, list)) and len(v) == 2:
        st.query_params["a"] = str(v[0])
        st.query_params["b"] = str(v[1])


def nav(key, label, icon):
    cls = "nav active" if page == key else "nav"
    return f'<a class="{cls}" href="?page={key}{PER}" target="_self">{icon}<span>{label}</span></a>'


def _group(key, label, icon, subs, cur, param, judul_pop):
    cls = "nav parent active" if page == key else "nav parent"
    items = "".join(
        f'<a class="pop{" active" if cur == k_ else ""}" href="?page={key}&{param}={k_}{PER}" target="_self">{l_}</a>'
        for k_, l_ in subs)
    return (f'<div class="nav-group"><a class="{cls}" href="?page={key}{PER}" target="_self">'
            f'{icon}<span>{label}</span></a>'
            f'<div class="popup"><div class="pop-title">{judul_pop}</div>{items}</div></div>')


def keluar_group():
    return _group("keluar", "Sampah Keluar", ICON_OUT, SUBS_KEL, kel, "kel", "Asal Sampah Keluar")


def masuk_group():
    return _group("dashboard", "Sampah Masuk", ICON_TRASH, SUBS_MASUK, msk, "msk", "Asal Sampah Masuk")


if LOGO_B64:
    LOGO_HTML = (f'<div class="logo-card"><img src="data:image/{LOGO_MIME};base64,{LOGO_B64}" alt="Logo"></div>')
else:
    LOGO_HTML = '<div class="t1">TPST</div>'

with st.sidebar:
    html(
        '<div class="side-wrap">'
        f'<div class="logo">{LOGO_HTML}<div class="t2">Facility Service Operation</div></div>'
        + nav("ringkasan", "Home", ICON_HOME)
        + masuk_group()
        + keluar_group()
        + nav("pemilahan", "Pemilahan", ICON_FACTORY)
        + nav("nilai", "Nilai Penjualan", ICON_REPORT)
        + nav("pengaturan", "Data &amp; Panduan", ICON_GEAR)
        + f'<div class="side-foot"><div class="leaf">{LEAF_BIG}</div><div class="ln"></div>'
          '<b>Bersama</b><span>Wujudkan Lingkungan<br>yang Bersih dan Sehat</span></div>'
        '</div>'
    )


# ============================================================
# DATA
# ============================================================
def to_num(s: pd.Series) -> pd.Series:
    s = (s.astype(str).str.replace(",", "", regex=False)
         .str.replace("%", "", regex=False).str.strip()
         .replace({"-": "", "nan": ""}))
    return pd.to_numeric(s, errors="coerce")


def to_rp(s: pd.Series) -> pd.Series:
    def conv(x):
        x = re.sub(r"[Rr][Pp]\.?|\s", "", str(x))
        if x in ("", "nan", "None", "-"):
            return float("nan")
        neg = x.startswith("(") or x.startswith("-")
        x = x.strip("()-")
        if "," in x and "." in x:
            if x.rfind(",") > x.rfind("."):
                x = x.replace(".", "").replace(",", ".")
            else:
                x = x.replace(",", "")
        elif "." in x and re.fullmatch(r"\d{1,3}(\.\d{3})+", x):
            x = x.replace(".", "")
        elif "," in x:
            x = x.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", x) else x.replace(",", ".")
        try:
            v = float(x)
        except ValueError:
            return float("nan")
        return -v if neg else v
    return s.map(conv)


@st.cache_data(ttl=300)
def baca_csv(url, **kw):
    import time
    from io import StringIO
    from urllib.request import Request, urlopen
    for i in range(4):
        try:
            req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            teks = urlopen(req, timeout=30).read().decode("utf-8")
            return pd.read_csv(StringIO(teks), **kw)
        except Exception:
            if i == 3:
                raise
            time.sleep(1.5 * (i + 1))
def tgl_sheet(s: pd.Series) -> pd.Series:
    t = s.astype(str).str.strip().str.lower()
    t = t.str.replace(r"^[a-z']+,\s*", "", regex=True)   # buang nama hari: "tue, "
    for k_, v_ in ID_EN.items():                         # "des" -> "dec", dst.
        t = t.str.replace(rf"\b{k_}\b", v_, regex=True)
    d = pd.to_datetime(t, format="%d-%m-%Y", errors="coerce")
    miss = d.isna()
    if miss.any():
        d[miss] = t[miss].map(lambda x: pd.to_datetime(x, dayfirst=True, errors="coerce"))
    return d

@st.cache_data(ttl=300)
def load_intl() -> pd.DataFrame:
    url = f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_INTL)}"
    raw = baca_csv(url, header=None, dtype=str)
    ci = None
    for j in raw.columns:
        head = raw[j].iloc[:6].astype(str).str.strip().str.lower()
        if head.str.contains("masuk internasional").any():
            ci = j
            break
    if ci is None:
        raise ValueError(f"Kolom 'Masuk Internasional' tidak ditemukan di tab '{SHEET_INTL}'.")
    out = pd.DataFrame({
        "Tanggal": tgl_sheet(raw[0]),
        "Masuk Internasional": to_num(raw[ci]),
    })
    return out.dropna(subset=["Tanggal"]).drop_duplicates("Tanggal")

@st.cache_data(ttl=300)
def load_abu() -> pd.DataFrame:
    """Tab Internasional: kolom 'Pembuangan abu'."""
    raw = baca_csv(f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_INTL)}", header=None, dtype=str)
    ca = None
    for j in raw.columns:
        head = raw[j].iloc[:8].astype(str).str.strip().str.lower()
        if head.str.contains("pembuangan abu").any():
            ca = j
            break
    if ca is None:
        raise ValueError("Kolom 'Pembuangan abu' tidak ditemukan.")
    out = pd.DataFrame({
        "Tanggal": tgl_sheet(raw[0]),
        "Abu": to_num(raw[ca])})
    return out.dropna(subset=["Tanggal"]).drop_duplicates("Tanggal")

@st.cache_data(ttl=300)
def load_data() -> pd.DataFrame:
    raw, errors = None, []
    for url in CANDIDATE_URLS:
        try:
            r = baca_csv(url, header=None, dtype=str)
            if (r[0].astype(str).str.strip().str.lower() == "tanggal").any():
                raw = r
                break
            errors.append(f"{url} -> tidak ada header 'Tanggal'")
        except Exception as e:
            errors.append(f"{url} -> {e}")
    if raw is None:
        raise RuntimeError("Semua URL gagal:\n" + "\n".join(errors))
    cocok = raw.index[raw[0].astype(str).str.strip().str.lower() == "tanggal"]
    if len(cocok) == 0:
        st.write("Isi 10 baris pertama yang terbaca:")
        st.dataframe(raw.head(10))
        raise RuntimeError("Baris header 'Tanggal' tidak ditemukan di kolom A tab ini.")
    hdr = cocok[0]
    df = raw.iloc[hdr + 1:].copy()
    df.columns = raw.iloc[hdr].fillna("").astype(str).str.strip()
    df = df.loc[:, df.columns != ""]

    # samakan nama kolom: abaikan huruf besar/kecil dan spasi ganda
    kanon = {c.lower(): c for c in MASUK + PRODUK + KELUAR}
    kanon.update({
        "residu": "Keluar Residu",
        "rdf": "Keluar RDF",
        "offtaker": "Keluar offtaker",
        "off taker": "Keluar offtaker",
        "off-taker": "Keluar offtaker",
        "masuk ksa": "Masuk Tenant KSA",
    })
    kolom, sudah_rdf = [], False
    for c in df.columns:
        kunci = " ".join(str(c).split()).lower()
        if kunci == "rdf 2":
            kolom.append("Produk RDF")
        elif kunci in ("rdf", "keluar rdf"):
            kolom.append("Produk RDF" if sudah_rdf else "Keluar RDF")
            sudah_rdf = True
        else:
            kolom.append(kanon.get(kunci, c))
    df.columns = kolom

    df["Tanggal"] = pd.to_datetime(df["Tanggal"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Tanggal"])
    df = df.drop(columns=["Masuk Internasional"], errors="ignore")
    try:
        df = df.merge(load_intl(), on="Tanggal", how="left")
    except Exception:
        df["Masuk Internasional"] = float("nan")
        # Excel baru: Domestik dipecah jadi Landside + Airside
    
    for c in MASUK + PRODUK + KELUAR:
        if c not in df.columns:
            df[c] = float("nan")
        df[c] = to_num(df[c])
    df["Ada data produk"] = df[PRODUK].notna().any(axis=1)
    df["Total masuk"] = df[MASUK].sum(axis=1)
    df["Total produk"] = df[PRODUK].sum(axis=1)
    df["Total keluar"] = df[KELUAR].sum(axis=1)
    df = df.loc[:, ~df.columns.duplicated()]
    selisih = df["Total masuk"] - df["Total keluar"]
    kol_dev = next((c for c in df.columns
                    if " ".join(str(c).split()).lower() == "deviasi"), None)
    if kol_dev:   # pakai angka dari sheet; yang kosong dihitung sendiri
        selisih = to_rp(df[kol_dev]).fillna(selisih)
    df["Selisih"] = selisih
    base_masuk = df["Total masuk"].where(df["Total masuk"] > 0)
    df["Recovery rate (%)"] = (df["Total produk"] / base_masuk * 100).where(df["Ada data produk"])
    return df.sort_values("Tanggal").reset_index(drop=True)


ID_EN = {"januari": "january", "februari": "february", "maret": "march", "mei": "may",
         "juni": "june", "juli": "july", "agustus": "august", "oktober": "october",
         "desember": "december", "agu": "aug", "okt": "oct", "des": "dec"}


def parse_tgl(s: pd.Series) -> pd.Series:
    t = s.astype(str).str.strip().str.lower()
    for k_, v_ in ID_EN.items():
        t = t.str.replace(rf"\b{k_}\b", v_, regex=True)
    d = pd.to_datetime(t, format="%d-%B-%Y", errors="coerce")
    miss = d.isna()
    if miss.any():
        d[miss] = pd.to_datetime(t[miss], dayfirst=True, errors="coerce")
    return d


@st.cache_data(ttl=300)
def load_keluar() -> pd.DataFrame:
    from io import BytesIO
    from urllib.request import Request, urlopen
    from openpyxl import load_workbook

    req = Request(f"{BASE}/export?format=xlsx", headers={"User-Agent": "Mozilla/5.0"})
    wb = load_workbook(BytesIO(urlopen(req, timeout=60).read()), data_only=True)
    nama = next((n for n in wb.sheetnames if n.strip().lower() == "sampah keluar"), None)
    if nama is None:
        raise ValueError(f"Tab 'Sampah keluar' tidak ada. Tab yang ada: {wb.sheetnames}")

    def teks(v):
        if v is None:
            return ""
        if isinstance(v, datetime):
            return v.strftime("%d-%m-%Y")
        if isinstance(v, float):
            v = round(v, 2)
            return str(int(v)) if v.is_integer() else str(v)
        return str(v).strip()

    raw = pd.DataFrame([[teks(v) for v in r] for r in wb[nama].iter_rows(values_only=True)])
    m = [i for i in raw.index[:15]
         if raw.iloc[i].str.lower().str.contains("jenis material").any()]
    if not m:
        raise ValueError("Baris judul 'Jenis Material' tidak ditemukan.")
    hdr = m[0]
    d = raw.iloc[hdr + 1:].copy()
    d.columns = [" ".join(c.split()) for c in raw.iloc[hdr]]
    d = d.loc[:, d.columns != ""]
    d = d.loc[:, ~d.columns.duplicated()]
    d = d.replace(r"^\s*$", pd.NA, regex=True)
    kt_ = next(c for c in d.columns if "tanggal" in c.lower())
    d["_grp"] = d[kt_].notna().cumsum()                      # id pengiriman
    kj = next(c for c in d.columns if "jenis material" in c.lower())
    kb_ = next(c for c in d.columns if "berat" in c.lower())
    kv_ = next((c for c in d.columns if "total harga" in c.lower()), None)
    d = d.dropna(subset=[kj])
    is_tot = d[kj].astype(str).str.strip().str.lower() == "total"
    tb = pd.Series(to_num(d.loc[is_tot, kb_]).values, index=d.loc[is_tot, "_grp"].values)
    tb = tb[~tb.index.duplicated()]
    tn = (pd.Series(to_rp(d.loc[is_tot, kv_]).values, index=d.loc[is_tot, "_grp"].values)
          if kv_ else pd.Series(dtype=float))
    tn = tn[~tn.index.duplicated()]
    d = d[~is_tot]
    d = d[~d[kj].astype(str).str.strip().isin(["-", ""])]
    d = d[d["_grp"].isin(tb.index)]                          # hanya yang punya baris Total
    isi = [c for c in d.columns if c.lower() in ("no", "tanggal kirim", "nama client", "no. pol", "supir")]
    d[isi] = d[isi].ffill()
    awal = ~d["_grp"].duplicated()
    d["_tot_berat"] = d["_grp"].map(tb).where(awal)
    d["_tot_nilai"] = d["_grp"].map(tn).where(awal) if len(tn) else float("nan")
    return d.reset_index(drop=True)

# ============================================================
# MULTI-BULAN
# ============================================================
INDEX_ID = "13d7lxTLkyC6e878cVmz53vRkpIHNsYFEAZ5PD7Bh_sw"
NAMA_BULAN = ["januari", "februari", "maret", "april", "mei", "juni", "juli",
              "agustus", "september", "oktober", "november", "desember"]
LINK_BULANAN = {   # cadangan manual
    (2026, 11): "1-2AY1Necuj8Co-B9ekl5f2h70LY8zcd3kxXyD2LzvbY",
    (2026, 12): "1qWSzWcwGJnS6TrdeV5b_F_Rldvrugf565BE4-5uXQpM",
}


@st.cache_data(ttl=300)
def load_daftar() -> list:
    hasil = dict(LINK_BULANAN)
    try:   # tambahan otomatis dari spreadsheet indeks
        from io import BytesIO
        from urllib.request import urlopen
        from openpyxl import load_workbook
        url = f"https://docs.google.com/spreadsheets/d/{INDEX_ID}/export?format=xlsx"
        ws = load_workbook(BytesIO(urlopen(url, timeout=30).read())).worksheets[0]
        for row in ws.iter_rows():
            periode, sid = None, None
            for c in row:
                v = c.value
                if isinstance(v, datetime):
                    periode = (v.year, v.month)
                m = re.fullmatch(r"\s*([A-Za-z]+)\s+(\d{4})\s*", str(v or ""))
                if m and m[1].lower() in NAMA_BULAN:
                    periode = (int(m[2]), NAMA_BULAN.index(m[1].lower()) + 1)
                link = f"{c.hyperlink.target if c.hyperlink else ''} {v}"
                f = re.search(r"/spreadsheets/d/([\w-]+)", link)
                if f:
                    sid = f[1]
            if periode and sid:
                hasil[periode] = sid
    except Exception as e:
        st.warning(f"Spreadsheet indeks gagal dibaca, hanya memakai link cadangan: {e}")
    return [(t, b, s) for (t, b), s in sorted(hasil.items())]


def _pakai(sid):
    global BASE, CANDIDATE_URLS
    BASE = f"https://docs.google.com/spreadsheets/d/{sid}"
    CANDIDATE_URLS = [f"{BASE}/export?format=csv&gid={GID}",
                      f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote('Domestik')}"]


def _gabung(fungsi, label):
    hasil, gagal = [], []
    for tahun, bulan, sid in load_daftar():
        _pakai(sid)
        try:
            hasil.append((tahun, bulan, fungsi()))
        except Exception as e:
            gagal.append(f"{NAMA_BULAN[bulan - 1].title()} {tahun}: {e}")
    _pakai(load_daftar()[-1][2])
    if not hasil:
        raise RuntimeError(f"{label} gagal dibaca. " + " | ".join(gagal))
    if gagal:
        st.warning(f"{label}, sebagian bulan gagal dibaca: " + " | ".join(gagal))
    return hasil


def _satukan(hasil):
    bagian = []
    for t, b, d in hasil:
        cocok = d[(d["Tanggal"].dt.year == t) & (d["Tanggal"].dt.month == b)]
        if cocok.empty:
            st.warning(f"File {NAMA_BULAN[b - 1].title()} {t} tidak punya baris bertanggal bulan itu.")
        bagian.append(cocok)
    return pd.concat(bagian, ignore_index=True).sort_values("Tanggal").reset_index(drop=True)


_intl1, _abu1 = load_intl.__wrapped__, load_abu.__wrapped__
_data1, _keluar1 = load_data.__wrapped__, load_keluar.__wrapped__


@st.cache_data(ttl=300)
def load_intl() -> pd.DataFrame:
    return _satukan(_gabung(_intl1, "Data Internasional"))


@st.cache_data(ttl=300)
def load_abu() -> pd.DataFrame:
    return _satukan(_gabung(_abu1, "Data abu"))


@st.cache_data(ttl=300)
def load_data() -> pd.DataFrame:
    d = _satukan(_gabung(_data1, "Data harian"))
    isi = d[MASUK + PRODUK + KELUAR + ["Masuk Internasional"]].notna().any(axis=1)
    return d[isi].reset_index(drop=True)

@st.cache_data(ttl=300)
def load_keluar() -> pd.DataFrame:
    semua = []
    for tahun, bulan, d in _gabung(_keluar1, "Data sampah keluar"):
        d = d.copy()
        d["_grp"] = f"{tahun}-{bulan}-" + d["_grp"].astype(str)
        semua.append(d)
    return pd.concat(semua, ignore_index=True)

def _bakar1() -> pd.DataFrame:
    """Tab Internasional: kolom 'Total sampah terbakar' untuk satu file bulanan."""
    raw = baca_csv(f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_INTL)}", header=None, dtype=str)
    for j in raw.columns:
        head = " ".join(raw[j].iloc[:8].fillna("").astype(str)).lower()
        if "total sampah terbakar" in " ".join(head.split()):
            out = pd.DataFrame({
                "Tanggal": tgl_sheet(raw[0]),
                "Dibakar": to_num(raw[j])})
            return out.dropna(subset=["Tanggal"]).drop_duplicates("Tanggal")
    raise ValueError("Kolom 'Total sampah terbakar' tidak ditemukan.")


@st.cache_data(ttl=300)
def load_bakar() -> pd.DataFrame:
    return _satukan(_gabung(_bakar1, "Data sampah terbakar"))
_pakai(load_daftar()[-1][2])

# ===== PERBAIKAN STRUKTUR SHEET NOV & DES =====
@st.cache_data(ttl=300, show_spinner=False)
def _unduh_xlsx(sid) -> bytes:
    from urllib.request import Request, urlopen
    url = f"https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx"
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urlopen(req, timeout=60).read()


@st.cache_data(ttl=300, show_spinner=False)
def baca_csv(url, **kw):   # tab dicari lewat nama, bukan gid
    from io import BytesIO
    from urllib.parse import unquote
    from openpyxl import load_workbook

    sid = re.search(r"/d/([\w-]+)", url)[1]
    m = re.search(r"[?&]sheet=([^&]+)", url)
    cari = unquote(m[1]).strip().lower() if m else "domestik"
    wb = load_workbook(BytesIO(_unduh_xlsx(sid)), data_only=True, read_only=True)
    nama = next((n for n in wb.sheetnames if n.strip().lower() == cari), None)
    if nama is None:
        nama = next((n for n in wb.sheetnames if cari in n.strip().lower()), None)
    if nama is None:
        raise ValueError(f"Tab '{cari}' tidak ada. Tab yang ada: {wb.sheetnames}")

    def teks(v):
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.strftime("%d-%m-%Y")
        return str(v).strip().strip('"') or None

    return pd.DataFrame([[teks(v) for v in r] for r in wb[nama].iter_rows(values_only=True)])


PRODUK += [p for p in ("Styrofoam", "Majalah", "Kones", "Produk RDF") if p not in PRODUK]

# ============================================================
# KOMPONEN BERSAMA (KPI, kartu, grafik, kesimpulan)
# ============================================================
def ctitle(icon, text):
    return f'<div class="ctitle"><span class="cicon">{icon}</span>{text}</div>'


def ton(val):
    """'547,165 kg' -> '= 547.2 ton'. Selain kg tidak ditampilkan."""
    if not val.endswith(" kg"):
        return ""
    t = float(val[:-3].replace(",", "")) / 1000
    return f'<div style="font-size:13px;font-weight:600;color:#35496F">= {t:,.1f} ton</div>'


def kc(cls, icon, label, val, note=""):
    """KPI sederhana (tanpa sparkline)."""
    n = f'<div class="kpi-d na">{note}</div>' if note else ""
    return (f'<div class="kpi {cls}"><div class="kpi-ic">{icon}</div><div class="kpi-tx">'
            f'<div class="kpi-lb">{label}</div><div class="kpi-val">{val}</div>{ton(val)}{n}</div></div>')

def kesimpulan(teks):
    """Kotak kesimpulan otomatis di atas tiap halaman."""
    if page in ("ringkasan", "dashboard", "keluar"):
        return   # disembunyikan di Home, Sampah Masuk, Sampah Keluar
    html('<div class="insight slim"><div class="ih"><span class="ib">💡</span>Kesimpulan Singkat</div>'
         f'<p>{teks}</p><div class="lf">{LEAF_INS}</div></div>')

def panduan_baca(teks):
    html(f'<div class="read-guide">{teks}</div>')


def lay(fig, h):
    fig.update_layout(
        hoverlabel=dict(bgcolor="#0B2A6B", font=dict(color="#fff", size=13), bordercolor="#0B2A6B"),
        height=h, margin=dict(l=6, r=6, t=22, b=6),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", **FONT),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                    title_text="", font=FONT))
    fig.update_xaxes(showgrid=False, showline=True, linecolor="#D7DFEC", tickfont=FONT)
    fig.update_yaxes(gridcolor="#E9EEF6", zeroline=False, tickformat="~s", tickfont=FONT)
    return fig


GRAF = "hari"   # diisi oleh filter_periode: "hari" atau "bulan"


def per_waktu(tgl):
    """Kelompok waktu grafik: per tanggal atau per awal bulan."""
    tgl = pd.to_datetime(tgl)
    return tgl.dt.to_period("M").dt.to_timestamp() if GRAF == "bulan" else tgl.dt.normalize()


def ringkas(d, kolom, tgl="Tanggal"):
    """Jumlahkan kolom per hari atau per bulan, hasilnya punya kolom 'Tanggal'."""
    kol = [kolom] if isinstance(kolom, str) else list(kolom)
    if d is None or d.empty:
        return pd.DataFrame(columns=["Tanggal"] + kol)
    g = d.groupby(per_waktu(d[tgl]))[kol].sum(min_count=1)
    return g.rename_axis("Tanggal").reset_index()


def style(fig, h, xdate=None):
    """Grafik tren: sumbu X per tanggal (mingguan) atau per bulan."""
    lay(fig, h)
    if GRAF == "bulan":
        fig.update_xaxes(title_text="Bulan", title_font=dict(size=13, color="#1B2A4A"),
                         dtick="M1", tickformat="%b %Y")
        fig.update_layout(xaxis_hoverformat="%b %Y")
        for t in fig.data:
            if getattr(t, "hovertemplate", None):
                t.hovertemplate = t.hovertemplate.replace("%d %b %Y", "%b %Y")
    else:
        fig.update_xaxes(title_text="Tanggal", title_font=dict(size=13, color="#1B2A4A"))
        if xdate is not None:
            fig.update_xaxes(tick0=xdate, dtick=WEEK)
    return fig

def donut(labels, values, colors, total, pull=None):
    tot = sum(values) or 1
    pct = [v / tot * 100 for v in values]
    fig = go.Figure(go.Pie(
        labels=list(labels),
        values=values, hole=0.62, sort=False,
        domain=dict(x=[0.0, 0.7], y=[0, 1]),
        pull=pull or [0] * len(values),
        marker=dict(colors=colors, line=dict(color="#fff", width=2)),
        text=[f"{p:.0f}%" if p >= 5 else "" for p in pct],
        textinfo="text", textposition="inside", insidetextorientation="horizontal",
        textfont=dict(size=12, color="#fff"),
        title=dict(text=f"<b>{total:,.0f}</b><br>kg", position="middle center",
                   font=dict(size=13, color="#0B2A6B")),
        hovertemplate="%{label}<br>%{value:,.0f} kg (%{percent})<extra></extra>"))
    lay(fig, 320)
    fig.update_layout(
        legend=dict(orientation="v", x=1.0, xanchor="right", y=0.5, yanchor="middle",
                    font=dict(size=12, color="#33415C")),
        margin=dict(l=6, r=6, t=6, b=6))
    return fig


def delta_pct(series):
    s = series.dropna()
    if len(s) < 14:
        return None
    a_, b_ = s.iloc[-7:].sum(), s.iloc[-14:-7].sum()
    return (a_ - b_) / b_ * 100 if b_ else None


def delta_pp(series):
    s = series.dropna()
    if len(s) < 14:
        return None
    return s.iloc[-7:].mean() - s.iloc[-14:-7].mean()


def delta_html(d, unit="%"):
    if d is None:
        return '<div class="kpi-d na">—</div>'
    cls, arrow = ("up", "↑") if d >= 0 else ("down", "↓")
    return f'<div class="kpi-d {cls}" title="7 hari terakhir vs 7 hari sebelumnya">{arrow} {d:+.1f}{unit}</div>'


def spark(vals, color, uid, w=150, h=46):
    v = pd.Series(vals).dropna().rolling(3, min_periods=1).mean().tolist()
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1
    pts = [(i / (len(v) - 1) * w, h - 4 - ((x - lo) / rng) * (h - 12)) for i, x in enumerate(v)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"0,{h} {line} {w},{h}"
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{uid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{color}" stop-opacity=".35"/>'
            f'<stop offset="100%" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'<polygon points="{area}" fill="url(#{uid})"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/></svg>')


def kpi(cls, icon, label, value, dhtml, sp):
    """KPI lengkap: nilai + panah tren 7 hari + sparkline."""
    return (f'<div class="kpi {cls}"><div class="kpi-ic">{icon}</div>'
            f'<div class="kpi-tx"><div class="kpi-lb">{label}</div><div class="kpi-val">{value}</div>{ton(value)}{dhtml}</div>'
            f'<div class="kpi-sp">{sp}</div></div>')


def tren_kata(d, unit="%"):
    if d is None:
        return ""
    arah = "naik" if d >= 0 else "turun"
    return f" Dibanding 7 hari sebelumnya, angka ini {arah} {abs(d):.1f}{unit}."


# ============================================================
# HEADER
# ============================================================
def _mnav():
    pages = [("ringkasan", "Home"), ("dashboard", "Masuk"), ("keluar", "Keluar"),
             ("pemilahan", "Pemilahan"), ("nilai", "Nilai"), ("pengaturan", "Data & Panduan")]
    top = "".join(f'<a class="{"on" if page == k_ else ""}" href="?page={k_}{PER}" target="_self">{l_}</a>'
                  for k_, l_ in pages)
    sub = ""
    if page == "keluar":
        sub = '<div class="row sub">' + "".join(
            f'<a class="{"on" if kel == k_ else ""}" href="?page=keluar&kel={k_}{PER}" target="_self">{l_}</a>'
            for k_, l_ in SUBS_KEL) + '</div>'
    elif page == "dashboard":
        sub = '<div class="row sub">' + "".join(
            f'<a class="{"on" if msk == k_ else ""}" href="?page=dashboard&msk={k_}{PER}" target="_self">{l_}</a>'
            for k_, l_ in SUBS_MASUK) + '</div>'
    return f'<div class="mnav"><div class="row">{top}</div>{sub}</div>'


def _toggle_sidebar():
    if st.query_params.get("sb") == "mini":
        del st.query_params["sb"]
    else:
        st.query_params["sb"] = "mini"


mini = params.get("sb") == "mini"
st.button("❯" if mini else "❮", key="tombol_sb", on_click=_toggle_sidebar,
          help="Buka menu" if mini else "Perkecil menu")

posisi = 83 if mini else 235   # jarak tombol dari kiri layar

css(f"""<style>
.st-key-tombol_sb {{ position:fixed !important; top:44px; left:{posisi}px; z-index:1001; width:34px !important; }}
.st-key-tombol_sb button {{ width:34px !important; height:34px !important; min-height:34px !important;
  padding:0 !important; border-radius:50% !important; background:#1F5FD0 !important; color:#fff !important;
  border:3px solid #fff !important; box-shadow:0 4px 12px rgba(31,95,208,.40) !important; }}
.st-key-tombol_sb button p {{ font-size:13px !important; font-weight:800; line-height:1; }}
.st-key-tombol_sb button:hover {{ background:#0B2A6B !important; transform:scale(1.12) !important; }}
@media (max-width: 900px) {{ .st-key-tombol_sb {{ display:none !important; }} }}
</style>""")

if mini:
    css("""<style>
    @media (min-width: 901px) {
      section[data-testid="stSidebar"] { width:100px !important; min-width:100px !important; }
      section[data-testid="stSidebar"] > div:first-child { width:86px !important; }
      a.nav { justify-content:center; padding:9px 0; }
      a.nav span, .logo .t2, .side-foot { display:none !important; }
      .logo-card { padding:8px 4px !important; margin:0 !important; }
    }
    </style>""")

html(_mnav())
html(HERO)
css("""<style>
@keyframes trukjalan { from { transform: translateX(-450px); } to { transform: translateX(360px); } }
.hero-art .truk { animation: trukjalan 9s linear infinite; }
</style>""")
now = datetime.now(ZoneInfo("Asia/Jakarta"))
html(
    f'<div class="updated"><div class="dot"></div><div class="tx">Terakhir diperbarui:<br>'
    f'<b>{fmt_date(now)}, {now:%H:%M}</b></div>'
    f'<a href="?page={page}&kel={kel}&msk={msk}{PER}&refresh=1" target="_self" title="Refresh data">⟳</a></div>'
)

TITLES = {
    "ringkasan": ("Dashboard Monitoring Sampah", ""),
    "dashboard": ("Sampah Masuk",
                  ""),
    "pemilahan": ("Pemilahan Sampah",
                  ""),
    "keluar": ("Sampah Keluar",
               ""),
    "nilai": ("Nilai Penjualan",
              ""),
    "pengaturan": ("Data & Panduan",
                   "Status koneksi data, asal dan cara hitung setiap angka, serta arti istilah."),
}
judul, subjudul = TITLES[page]
title = judul
if page == "keluar":
    title += " · " + dict(SUBS_KEL)[kel]
elif page == "dashboard":
    title += " · " + dict(SUBS_MASUK)[msk]
    if msk == "internasional":
        subjudul = "Sampah dari sumber internasional yang masuk ke TPST dan langsung dibakar."
html(f'<div class="page-title">{title}</div><div class="page-sub">{subjudul}</div><div class="title-bar"></div>')

try:
    full = load_data()
except Exception as e:
    st.error(f"Gagal membaca spreadsheet: {e}")
    st.stop()

if full["Masuk Internasional"].isna().all():
    st.warning(f"Data tab '{SHEET_INTL}' belum terbaca, jadi angka Internasional kosong.")


def filter_periode(lo, hi, key, utama=False):
    """Tombol periode: pintasan, pilihan bulan, dan tanggal khusus."""
    from datetime import date, timedelta

    k_val, k_cepat = f"{key}_val", f"{key}_cepat"
    k_tahun, k_bulan, k_tgl = f"{key}_tahun", f"{key}_bulan", f"{key}_tgl"
    k_g = "graf_mode"

    # daftar tahun: dari data pertama sampai 4 tahun ke depan
    tahun = list(range(lo.year, max(hi.year, date.today().year) + 5))
    awal_pilih, akhir_pilih = date(tahun[0], 1, 1), date(tahun[-1], 12, 31)

    def jepit(a, b):
        if b < lo or a > hi:  # belum ada data: biarkan, halaman akan memberi tahu
            return max(a, awal_pilih), min(b, akhir_pilih)
        return max(a, lo), min(b, hi)

    def akhir(t, b):
        return date(t + b // 12, b % 12 + 1, 1) - timedelta(days=1)

    if k_val not in st.session_state:
        bawa = PA and PB and PA <= PB
        st.session_state[k_val] = (PA, PB) if bawa else (lo, hi)
    cur = jepit(*st.session_state[k_val])

    def pakai(a, b):
        a, b = jepit(a, b)
        st.session_state[k_val] = (a, b)
        st.query_params["a"] = str(a)
        st.query_params["b"] = str(b)
        g = "bulan" if (a.year, a.month) != (b.year, b.month) else "hari"
        st.session_state[k_g] = "Bulanan" if g == "bulan" else "Harian"
        st.query_params["g"] = g

    lalu = hi.replace(day=1) - timedelta(days=1)
    cepat = {"Bulan ini": (hi.replace(day=1), hi)}
    if lalu >= lo:
        cepat["Bulan lalu"] = (lalu.replace(day=1), lalu)
    cepat["Tahun ini"] = (date(hi.year, 1, 1), hi)
    cepat["Semua"] = (lo, hi)

    def klik_cepat():
        v = st.session_state.get(k_cepat)
        if v:
            pakai(*cepat[v])
            st.session_state[k_bulan] = []
            st.session_state.pop(k_tgl, None)

    def klik_bulan():
        v = st.session_state.get(k_bulan)
        if v:
            t = st.session_state.get(k_tahun, hi.year)
            pakai(date(t, min(v), 1), akhir(t, max(v)))
            st.session_state[k_cepat] = None
            st.session_state.pop(k_tgl, None)

    def klik_tanggal():
        v = st.session_state.get(k_tgl)
        if v and len(v) == 2:
            pakai(*v)
            st.session_state[k_cepat] = None
            st.session_state[k_bulan] = []

    def ganti_tahun():
        st.session_state[k_bulan] = []
    if k_g not in st.session_state:
        q = str(params.get("g", ""))
        st.session_state[k_g] = {"hari": "Harian", "bulan": "Bulanan"}.get(q) or (
            "Bulanan" if (cur[0].year, cur[0].month) != (cur[1].year, cur[1].month) else "Harian")

    def ganti_graf():
        v = st.session_state.get(k_g) or "Harian"
        st.query_params["g"] = "bulan" if v == "Bulanan" else "hari"

    css("""<style>
    [class*="st-key-per_"] [data-testid="stPopover"] button { width:100%; justify-content:space-between;
      background:#fff; color:#0B2A6B; border:1px solid #DCE6F7; border-radius:12px; font-weight:700;
      padding:.6rem 1rem; box-shadow:0 3px 12px rgba(30,70,150,.07); }
    [class*="st-key-per_"] [data-testid="stPopover"] button:hover { border-color:#1F5FD0; }
    </style>""")

    html('<div class="per-label">Periode data</div>')
    with st.container(key=f"per_{key}"):
        with st.popover(f"📅  {fmt_date(cur[0])} – {fmt_date(cur[1])}"):
            st.pills("Pintasan", list(cepat), key=k_cepat, on_change=klik_cepat)
            st.selectbox("Tahun", tahun, index=tahun.index(hi.year), key=k_tahun,
                         on_change=ganti_tahun)
            st.pills("Bulan", list(range(1, 13)), selection_mode="multi",
                     format_func=lambda b: BULAN[b - 1], key=k_bulan, on_change=klik_bulan)
            st.date_input("Tanggal khusus", cur, min_value=awal_pilih, max_value=akhir_pilih,
                          format="DD/MM/YYYY", key=k_tgl, on_change=klik_tanggal)
            st.pills("Tampilkan grafik per", ["Harian", "Bulanan"], key=k_g, on_change=ganti_graf)
    global GRAF
    GRAF = "bulan" if st.session_state.get(k_g) == "Bulanan" else "hari"
    return jepit(*st.session_state[k_val])


# ============================================================
# PENGATURAN → DATA & PANDUAN
# ============================================================
if page == "pengaturan":
    css("""
<style>
.sx-wrap { overflow-x:auto; }
table.sx { width:100%; border-collapse:collapse; font-size:13px; color:#1E2F52; }
table.sx th { text-align:left; font-size:11.5px; letter-spacing:.6px; text-transform:uppercase; color:#8A97B3;
  padding:8px 10px; border-bottom:1px solid #E6EEFB; white-space:nowrap; font-weight:700; }
table.sx td { padding:12px 10px; border-bottom:1px solid #EEF3FC; vertical-align:top; line-height:1.55; }
table.sx tr:last-child td { border-bottom:none; }
table.sx td.k { color:#0B2A6B; font-weight:700; }
.sx-note { font-size:12.5px; color:#5A6B8F; margin:8px 0 10px 0; line-height:1.5; }
.sx-note a { color:#1F5FD0 !important; font-weight:600; }
.pill { display:inline-block; padding:3px 10px; border-radius:999px; font-size:11.5px; font-weight:700; white-space:nowrap; }
.pill.ok { background:#DDF5E8; color:#16824A; }
.pill.bad { background:#FFE0E0; color:#C62828; }
.fresh { display:flex; gap:10px; align-items:center; margin-top:12px; padding:10px 14px; border-radius:14px;
  font-size:13px; font-weight:600; }
.fresh.ok { background:#EAF8F0; color:#16824A; }
.fresh.warn { background:#FFF3DC; color:#B86A00; }
[class*="st-key-card_set_"] .stButton > button,
[class*="st-key-card_set_"] .stDownloadButton > button {
  border-radius:14px; padding:.75rem 1rem; font-weight:600; border:1px solid #DCE6F7;
  background:#fff; color:#1B2A4A; box-shadow:0 2px 8px rgba(30,70,150,.05); }
[class*="st-key-card_set_"] .stButton > button:hover,
[class*="st-key-card_set_"] .stDownloadButton > button:hover {
  background:#EAF2FF; border-color:#1F5FD0; color:#0B2A6B; }
</style>
""")

    _dialog = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)

    def popup(title_):
        def deco(fn):
            if _dialog is None:
                return fn
            try:
                return _dialog(title_, width="large")(fn)
            except TypeError:
                return _dialog(title_)(fn)
        return deco

    def _ct(icon, text, sub=""):
        note = f'<div class="sx-note">{sub}</div>' if sub else '<div style="height:6px"></div>'
        html(f'<div class="ctitle"><span class="cicon">{icon}</span>{text}</div>{note}')

    def cek_utama():
        return len(full), full["Tanggal"].max()

    def cek_intl():
        d = load_intl().dropna(subset=["Masuk Internasional"])
        return len(d), d["Tanggal"].max()

    def cek_keluar():
        d = load_keluar()
        kt = next(c for c in d.columns if "tanggal" in c.lower())
        tg = parse_tgl(d[kt]).dropna()
        return len(tg), tg.max()

    status_rows = ""
    for nama_, peran_, fn_ in (
        ("Data harian utama", "Sampah masuk, produk, keluar", cek_utama),
        (f"Tab {SHEET_INTL}", "Sampah masuk internasional (dibakar)", cek_intl),
        (f"Tab {SHEET_KELUAR}", "Rincian pengiriman keluar", cek_keluar),
    ):
        try:
            n_, last_ = fn_()
            pill_ = '<span class="pill ok">Terhubung</span>'
            baris_, tgl_ = f"{n_:,}", fmt_date(last_)
        except Exception:
            pill_ = '<span class="pill bad">Gagal dibaca</span>'
            baris_, tgl_ = "—", "—"
        status_rows += (f'<tr><td class="k">{esc(nama_)}<div class="sx-note" style="margin:2px 0 0 0;font-weight:400">'
                        f'{esc(peran_)}</div></td><td>{pill_}</td><td>{baris_}</td><td>{tgl_}</td></tr>')

    telat = (now.date() - full["Tanggal"].max().date()).days
    if telat > 2:
        fresh = (f'<div class="fresh warn">⚠️ Data terakhir tanggal {fmt_date(full["Tanggal"].max())} '
                 f'({telat} hari lalu). Cek apakah spreadsheet sudah diisi.</div>')
    else:
        fresh = '<div class="fresh ok">✓ Data sudah mutakhir.</div>'

    @popup("Cara hitung & istilah")
    def dlg_panduan():
        peta = [
            ("Total Sampah Masuk", "Landside + Airside + Tenant KSA + Kargo, dijumlahkan sepanjang periode. Internasional tidak dihitung karena langsung dibakar."),
            ("Total Produk (Hasil Pilah)", f"Jumlah {len(PRODUK)} kolom produk (Pet, Emberan, Tissue, dst.) sepanjang periode."),
            ("Persentase Sampah Terpilah", "Total produk ÷ total masuk × 100, hanya dari hari yang sudah ada data produk."),
            ("Sampah Keluar (catatan harian)", "Keluar Residu + Offtaker + RDF dari tab utama. Dipakai di Home. Berbeda dengan halaman Sampah Keluar yang bersumber dari tab rincian pengiriman."),
            ("Panah naik/turun", "Perbandingan 7 hari terakhir dengan 7 hari sebelumnya, tampil di halaman Sampah Masuk dan Pemilahan bila ada minimal 14 hari data."),
            ("Periode data", "Pilihan periode di halaman Home, Sampah Masuk, dan Pemilahan ikut terbawa saat berpindah di antara ketiganya."),
        ]
        html('<div class="sx-wrap"><table class="sx"><tr><th>Angka</th><th>Cara hitung</th></tr>'
             + "".join(f'<tr><td class="k">{esc(a_)}</td><td>{esc(b_)}</td></tr>' for a_, b_ in peta)
             + '</table></div>')
        gl = [
            ("Persentase Sampah Terpilah", "Persentase sampah masuk yang berhasil dipilah menjadi produk."),
            ("Residu", "Sisa sampah yang tidak bisa dimanfaatkan lagi dan perlu dibuang."),
            ("Offtaker", "Pihak penerima atau pembeli material hasil pilah."),
            ("RDF", "Refuse-Derived Fuel, bahan bakar alternatif dari sampah."),
        ]
        html('<div class="sx-note" style="margin-top:18px"><b>Istilah</b></div>'
             '<div class="sx-wrap"><table class="sx">'
             + "".join(f'<tr><td class="k">{esc(a_)}</td><td>{esc(b_)}</td></tr>' for a_, b_ in gl)
             + '</table></div>')

    st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
    colA, colB = st.columns([1.7, 1])

    with colA:
        with st.container(key="card_set_status"):
            _ct(ICON_CUBE, "Status Data", "Dibaca langsung dari Google Sheets dan di-cache 5 menit.")
            html('<div class="sx-wrap"><table class="sx"><tr><th>Sumber</th><th>Status</th>'
                 f'<th>Baris</th><th>Data terakhir</th></tr>{status_rows}</table></div>{fresh}')
            st.caption("Bulan terbaca dari indeks: " + ", ".join(
                f"{NAMA_BULAN[b-1].title()} {t}" for t, b, _ in load_daftar()))
            st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)
            s1, s2 = st.columns(2)
            with s1:
                if st.button("📖 Cara hitung & istilah", key="set_panduan", **STRETCH):
                    dlg_panduan()
            with s2:
                st.link_button("📄 Buka Google Sheets", f"https://docs.google.com/spreadsheets/d/{INDEX_ID}/edit", **STRETCH)
            st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)

    with colB:
        with st.container(key="card_set_alat"):
            _ct(ICON_GEAR, "Alat", "Muat ulang dan unduh data.")
            if st.button("🔄 Muat ulang data", key="set_reload", **STRETCH):
                st.cache_data.clear()
                st.rerun()
            data_csv = full.drop(columns=["Ada data produk"]).copy()
            data_csv["Tanggal"] = data_csv["Tanggal"].dt.strftime("%d-%m-%Y")
            st.download_button("⬇️ Unduh data harian", data_csv.to_csv(index=False).encode("utf-8"),
                               "data_sampah_tpst.csv", "text/csv", key="set_dl_data", **STRETCH)
            try:
                st.download_button("⬇️ Unduh data sampah keluar",
                                   load_keluar().to_csv(index=False).encode("utf-8"),
                                   "sampah_keluar_tpst.csv", "text/csv", key="set_dl_keluar", **STRETCH)
            except Exception:
                pass
            st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)

    def _huruf(i):
        s, i = "", i + 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s

    def _norm(x):
        return " ".join(str(x).split()).lower()

    @st.cache_data(ttl=300)
    def peta_sumber():
        hasil = {}
        try:
            raw = None
            for u in CANDIDATE_URLS:
                try:
                    raw = baca_csv(u, header=None, dtype=str)
                    break
                except Exception:
                    continue
            h = raw.index[raw[0].astype(str).str.strip().str.lower() == "tanggal"][0]
            kol_ = {}
            for j, v in enumerate(raw.iloc[h]):
                if str(v).strip() and str(v) != "nan":
                    kol_.setdefault(_norm(v), _huruf(j))
            hasil["utama"] = {"baris": int(h) + 1, "kol": kol_}
        except Exception:
            hasil["utama"] = None
        try:
            raw = baca_csv(f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_INTL)}", header=None, dtype=str)
            res = None
            for j in raw.columns:
                head = raw[j].iloc[:6].astype(str).str.strip().str.lower()
                if head.str.contains("masuk internasional").any():
                    res = {"baris": int(head[head.str.contains("masuk internasional")].index[0]) + 1,
                           "kol": {"masuk internasional": _huruf(j), "tanggal": "A"}}
                    break
            hasil["intl"] = res
        except Exception:
            hasil["intl"] = None
        try:
            raw = baca_csv(f"{BASE}/gviz/tq?tqx=out:csv&sheet={quote(SHEET_KELUAR)}", header=None, dtype=str)
            m = [i for i in raw.index[:15] if raw.iloc[i].astype(str).str.lower().str.contains("berat").any()]
            h = m[0] if m else 0
            kol_ = {}
            for j, v in enumerate(raw.iloc[h]):
                if str(v).strip() and str(v) != "nan":
                    kol_.setdefault(_norm(v), _huruf(j))
            hasil["keluar"] = {"baris": int(h) + 1, "kol": kol_}
        except Exception:
            hasil["keluar"] = None
        return hasil

    P = peta_sumber()

    def kol(key, *names):
        m = P.get(key)
        if not m:
            return "tab tidak terbaca"
        alias = {"masuk tenant ksa": "masuk ksa", "keluar offtaker": "offtaker", "keluar rdf": "rdf"}
        hs = [m["kol"].get(_norm(n)) or m["kol"].get(alias.get(_norm(n)), "?") for n in names]
        return f"Kolom {', '.join(hs)}\n({', '.join(names)})"

    def _try(fn):
        try:
            return fn()
        except Exception:
            return None

    kg = lambda v: "—" if v is None else f"{v:,.0f} kg"
    rp = lambda v: "—" if v is None else f"Rp {v:,.0f}"
    dpp = full[full["Ada data produk"]]
    mr = dpp["Total masuk"]
    v_masuk = _try(lambda: full["Total masuk"].sum())
    v_produk = _try(lambda: full["Total produk"].sum())
    v_rec = _try(lambda: dpp["Total produk"].sum() / mr.sum() * 100)
    v_keluar = _try(lambda: full["Total keluar"].sum())
    v_kom = _try(lambda: (lambda s: f"{s.idxmax()}: {s.max():,.0f} kg")(full[PRODUK].sum()))
    v_prop = _try(lambda: (lambda s: f"Landside {s['Masuk Landside'] / s.sum() * 100:.1f}%")(full[MASUK].sum()))

    def _kel():
        d = load_keluar()
        return (d["_tot_berat"].sum(), d["_tot_nilai"].sum(), d["_grp"].nunique())
    kl = _try(_kel)
    v_kb = kl[0] if kl else None
    v_kn = kl[1] if kl else None
    v_kp = f"{kl[2]:,} pengiriman" if kl else "—"
    v_int = _try(lambda: load_intl()["Masuk Internasional"].sum())

    S_UT, S_IN, S_KE = ("Tab domestik", f"Tab {SHEET_INTL}",
                        f"Tab {SHEET_KELUAR}")
    HR, H1, HP = "Home", "Sampah Masuk · Domestik", "Pemilahan Sampah"
    H1I, HK = "Sampah Masuk · Internasional", "Sampah Keluar · Domestik"
    H2, H3 = "Nilai Penjualan", "Sampah Keluar · Internasional"
    K_MASUK = kol("utama", *MASUK)
    K_BERSIH = ("Total berat dan nilai diambil dari baris 'Total' tiap pengiriman (sama dengan Excel). "
            "Tanggal/client diisi ke bawah, ejaan client dan material disamakan.")

    rows = [
        # ---------- HOME ----------
        (HR, "Total Sampah Masuk", S_UT, K_MASUK,
         "Landside + Airside + KSA + Kargo dalam periode", kg(v_masuk)),
        (HR, "Sampah Keluar", S_UT, kol("utama", *KELUAR),
         "Residu + Offtaker + RDF dalam periode", kg(v_keluar)),
        (HR, "Selisih Masuk vs Keluar", S_UT, kol("utama", "Deviasi"),
         "Jumlah Deviasi (masuk − keluar) dalam periode", kg(_try(lambda: full["Selisih"].sum()))),
        (HR, "Selisih Sampai Saat Ini", S_UT, kol("utama", "Deviasi"),
         "Jumlah Deviasi dari seluruh data, tidak terpengaruh filter periode", kg(_try(lambda: full["Selisih"].sum()))),
        (HR, "Grafik Harian & Insight Penumpukan", S_UT, kol("utama", "Deviasi"),
         "Masuk, keluar, selisih harian, dan selisih kumulatif (selisih dijumlahkan terus sejak awal)", "—"),
        (HR, "Grafik per Sumber Area dan Jenis Pembuangan", S_UT, "Kolom masuk dan keluar di atas",
         "SUM tiap sumber dan tiap jenis dalam periode", "—"),
        (HR, "Total Sampah Internasional Masuk", S_IN, kol("intl", "Masuk Internasional"),
         "SUM dalam periode", kg(v_int)),
        (HR, "Total Sampah Dibakar", S_IN, "Kolom E\n(Total sampah terbakar)",
         "SUM dalam periode", kg(_try(lambda: load_bakar()["Dibakar"].sum()))),
        (HR, "Total Abu", S_IN, "Kolom F\n(Pembuangan abu)",
         "SUM dalam periode", kg(_try(lambda: load_abu()["Abu"].sum()))),

        # ---------- SAMPAH MASUK · DOMESTIK ----------
        (H1, "Total Sampah Masuk", S_UT, K_MASUK,
         "SUM(Landside + Airside + KSA + Kargo) untuk sumber terpilih", kg(v_masuk)),
        (H1, "Rata-rata per Hari, Hari Tersibuk", S_UT, K_MASUK,
         "AVERAGE dan MAX dari total masuk harian", "—"),
        (H1, "Panah naik/turun", S_UT, "Kolom yang sama dengan KPI-nya",
         "(jumlah 7 hari terakhir − 7 hari sebelumnya) ÷ 7 hari sebelumnya × 100", "perlu min. 14 hari"),
        (H1, "Sampah Masuk Harian", S_UT, K_MASUK,
         "Satu batang per tanggal, ditumpuk per sumber", "—"),
        (H1, "Proporsi per Sumber", S_UT, K_MASUK,
         "SUM tiap sumber ÷ SUM semua sumber × 100", v_prop or "—"),

        # ---------- SAMPAH MASUK · INTERNASIONAL ----------
        (H1I, "Total Sampah Masuk Internasional", S_IN, kol("intl", "Masuk Internasional"),
         "SUM(Masuk Internasional) dalam periode. Tidak dihitung di Total Sampah Masuk Domestik", kg(v_int)),
        (H1I, "Rata-rata per Hari, Hari Tersibuk, Hari Tercatat", S_IN, kol("intl", "Masuk Internasional"),
         "AVERAGE, MAX, dan COUNT dari kolom yang sama (baris kosong tidak dihitung)", "—"),
        (H1I, "Panah naik/turun", S_IN, kol("intl", "Masuk Internasional"),
         "(jumlah 7 hari terakhir − 7 hari sebelumnya) ÷ 7 hari sebelumnya × 100", "perlu min. 14 hari"),
        (H1I, "Sampah Masuk Internasional Harian", S_IN, kol("intl", "Tanggal", "Masuk Internasional"),
         "Satu batang per tanggal. Garis putus = rata-rata periode", "—"),

        # ---------- SAMPAH KELUAR · DOMESTIK (catatan harian) ----------
        (HK, "Total Sampah Keluar", S_UT, kol("utama", *KELUAR),
         "SUM(Residu + Offtaker + RDF) untuk jenis terpilih dalam periode", kg(v_keluar)),
        (HK, "Rata-rata per Hari, Hari Terpadat", S_UT, kol("utama", *KELUAR),
         "AVERAGE dan MAX dari total keluar harian", "—"),
        (HK, "Panah naik/turun", S_UT, "Kolom yang sama dengan KPI-nya",
         "(jumlah 7 hari terakhir − 7 hari sebelumnya) ÷ 7 hari sebelumnya × 100", "perlu min. 14 hari"),
        (HK, "Sampah Keluar Harian", S_UT, kol("utama", *KELUAR),
         "Satu batang per tanggal, ditumpuk per jenis (Residu, Offtaker, RDF)", "—"),
        (HK, "Proporsi per Jenis", S_UT, kol("utama", *KELUAR),
         "SUM tiap jenis ÷ SUM semua jenis × 100", "—"),

        # ---------- SAMPAH KELUAR · INTERNASIONAL ----------
        (H3, "Total Berat Dibakar", S_IN, "Kolom E\n(Total sampah terbakar)",
         "SUM(pembakaran pagi + malam) dalam periode", kg(_try(lambda: load_bakar()["Dibakar"].sum()))),
        (H3, "Rata-rata dan Grafik Harian", S_IN, "Kolom E\n(Total sampah terbakar)",
         "Hanya hari dengan data bakar lebih dari 0", "—"),
        (H3, "Total Pembuangan Abu", S_IN, "Kolom F\n(Pembuangan abu)",
         "SUM dalam periode", kg(_try(lambda: load_abu()["Abu"].sum()))),

        # ---------- PEMILAHAN ----------
        (HP, "Total Produk (Hasil Pilah)", S_UT, kol("utama", *PRODUK),
         f"SUM({len(PRODUK)} kolom produk) dalam periode", kg(v_produk)),
        (HP, "Persentase Sampah Terpilah", S_UT, kol("utama", *PRODUK) + "\n÷ kolom masuk",
         "SUM(produk) ÷ SUM(total masuk) × 100, hanya hari yang ada data produk. Tren: selisih rata-rata 7 hari (pp)",
         "—" if v_rec is None else f"{v_rec:.2f}%"),
        (HP, "Persentase Sampah Terpilah Harian", S_UT, kol("utama", *PRODUK),
         "Per tanggal: SUM(produk) ÷ SUM(masuk) × 100. Garis putus = rata-rata periode", "—"),
        (HP, "Komposisi Produk Pilahan", S_UT, kol("utama", *PRODUK),
         "SUM per kolom produk, diurutkan terbesar", v_kom or "—"),

        # ---------- NILAI PENJUALAN ----------
        (H2, "Total Berat Sampah", S_KE, kol("keluar", "Berat (kg)", "Jenis Material"),
         "SUM baris 'Total' kolom Berat tiap pengiriman, sama dengan Excel. Termasuk yang tidak dijual "
         "(Residu, RDF, dll.). Jika filter material aktif: SUM berat baris material. " + K_BERSIH,
         kg(v_kb)),
        (H2, "Jumlah Pengiriman", S_KE, kol("keluar", "Tanggal Kirim"),
         "Jumlah pengiriman unik (satu pengiriman bisa banyak baris material)", v_kp),
        (H2, "Total Nilai", S_KE, kol("keluar", "Total Harga"),
         "SUM baris 'Total' kolom Total Harga tiap pengiriman, sama dengan Excel. Bisa beda sedikit dari "
         "jumlah baris material karena pembulatan di Excel. Jika filter material aktif: SUM baris material",
         rp(v_kn)),
        (H2, "Jumlah Client", S_KE, kol("keluar", "Nama Client"),
         "Jumlah nama client unik setelah ejaan disamakan", "lihat dashboard"),
        (H2, "Berat Keluar Harian + Rekap per Tanggal", S_KE,
         kol("keluar", "Tanggal Kirim", "Berat (kg)", "Jenis Material", "Nama Client"),
         "Dikelompokkan per Tanggal Kirim; tombol material memfilter kolom Jenis Material. "
         "Angka Rp di teks grafik 'Semua' memakai baris Total, sedangkan rekap tabel memakai jumlah baris material",
         "—"),
        (H2, "Nilai Penjualan per Jenis / per Client", S_KE,
         kol("keluar", "Total Harga", "Jenis Material", "Nama Client"),
         "SUM(Total Harga) baris material per jenis atau per client, hanya baris yang berharga > 0", rp(v_kn)),
        (H2, "Rincian Nilai per Client dan Jenis", S_KE,
         kol("keluar", "Nama Client", "Jenis Material", "Berat (kg)", "Total Harga"),
         "Pivot client × jenis: jumlah pengiriman, SUM berat, SUM nilai", "—"),

    ]

    css("""<style>
    .fm { font-family: Consolas, 'Courier New', monospace; font-size:12px; background:#F3F7FE;
      padding:3px 7px; border-radius:7px; color:#12306B; display:inline-block; line-height:1.5; }
    .kl { font-weight:600; color:#0B2A6B; white-space:normal; }
    </style>""")

    def _sel(t):
        return esc(t).replace("\n", "<br>")

    with st.container(key="card_set_sumber"):
        _ct(ICON_REPORT, "Sumber Angka di Dashboard",
            "Tab sheet, huruf kolom, dan rumus di balik setiap angka. Huruf kolom dibaca langsung dari header spreadsheet. "
            "Kolom bertanda ? berarti nama header tidak ditemukan.")
        pilihan = ["Semua halaman", HR, H1, H1I, HK, H3, HP, H2]
        hal = st.selectbox("Halaman", pilihan, label_visibility="collapsed", key="set_src_hal")
        tampil_ = [r for r in rows if hal == "Semua halaman" or r[0] == hal]
        isi = "".join(
            f'<tr><td class="k">{esc(r[1])}<div class="sx-note" style="margin:2px 0 0 0;font-weight:400">{esc(r[0])}</div></td>'
            f'<td>{esc(r[2])}</td><td class="kl">{_sel(r[3])}</td>'
            f'<td><span class="fm">{esc(r[4])}</span></td><td>{esc(r[5])}</td></tr>'
            for r in tampil_)
        html('<div class="sx-wrap"><table class="sx"><tr><th>Angka / grafik</th><th>Sheet</th><th>Kolom</th>'
             f'<th>Rumus</th><th>Nilai (seluruh periode)</th></tr>{isi}</table></div>')
        info = " · ".join(f"{n}: header di baris {P[k_]['baris']}"
                          for n, k_ in (("Domestik", "utama"), ("Internasional", "intl"),
                                        ("Sampah Keluar", "keluar"), ) if P.get(k_))
        st.caption(info + ". Nilai dihitung dari seluruh data. Angka di dashboard mengikuti filter tanggal.")
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    st.stop()
# ============================================================
# SAMPAH MASUK · INTERNASIONAL
# ============================================================
if page == "dashboard" and msk == "internasional":
    css('<style>.hero-art{width:416px;height:130px;right:210px;}</style>')
    try:
        bm = (load_intl().dropna(subset=["Masuk Internasional"])
              .rename(columns={"Masuk Internasional": "Berat (kg)"}))
    except Exception as e:
        st.error(f"Gagal membaca tab '{SHEET_INTL}': {e}")
        st.stop()
    if bm.empty:
        st.warning(f"Belum ada data di tab '{SHEET_INTL}'.")
        st.stop()
    m0, m1 = bm["Tanggal"].min().date(), bm["Tanggal"].max().date()
    fm_, _spm = st.columns([2.4, 5])
    with fm_:
        a, b = filter_periode(m0, m1, "msk_int_rng")
    bm = bm[(bm["Tanggal"].dt.date >= a) & (bm["Tanggal"].dt.date <= b)]
    if bm.empty:
        st.warning("Tidak ada data untuk rentang ini.")
        st.stop()
    top = bm.loc[bm["Berat (kg)"].idxmax()]
    d_int = delta_pct(bm["Berat (kg)"])
    kesimpulan(
        f"Pada {fmt_date(a)} – {fmt_date(b)}, sampah internasional yang masuk tercatat "
        f"<b>{bm['Berat (kg)'].sum():,.0f} kg</b> selama {len(bm)} hari, rata-rata "
        f"<b>{bm['Berat (kg)'].mean():,.0f} kg</b> per hari. Hari tersibuk: "
        f"<b>{fmt_date(top['Tanggal'])}</b> ({top['Berat (kg)']:,.0f} kg)."
        + tren_kata(d_int))

    html('<div class="kpi-grid">'
         + kpi("orange", ICON_TRASH, "Total Sampah Masuk Internasional", f"{bm['Berat (kg)'].sum():,.0f} kg",
               delta_html(d_int), spark(bm["Berat (kg)"], "#F5A524", "si1"))
         + kpi("blue", ICON_LINE, "Rata-rata Sampah Masuk per Hari", f"{bm['Berat (kg)'].mean():,.0f} kg",
               "", spark(bm["Berat (kg)"], "#3B8BEB", "si2"))
         + kpi("purple", ICON_BAR, "Total Sampah Masuk Tertinggi", f"{top['Berat (kg)']:,.0f} kg",
               f'<div class="kpi-d na">{fmt_date(top["Tanggal"])}</div>', "")
         + '</div>')

    with st.container(key="card_masuk_intl"):
        html(ctitle(ICON_BAR, "Total Sampah Masuk Internasional Harian (kg)"))
        g = ringkas(bm, "Berat (kg)")
        fig = go.Figure(go.Bar(
            x=g["Tanggal"], y=g["Berat (kg)"], marker_color=C_MAP["Masuk Internasional"],
            hovertemplate="%{x|%d %b %Y}<br>Masuk: %{y:,.0f} kg<extra></extra>", showlegend=False))
        fig.add_hline(y=g["Berat (kg)"].mean(), line_dash="dash", line_color="#12306B", line_width=1.5)
        fig.update_layout(bargap=0.28)
        style(fig, 360, bm["Tanggal"].min())
        fig.update_yaxes(title_text="Kg", title_font=dict(size=12, color="#1B2A4A"))
        st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)
    with st.expander("Lihat data detail"):
        det = bm.sort_values("Tanggal").copy()
        det["Tanggal"] = det["Tanggal"].dt.strftime("%d-%m-%Y")
        st.dataframe(det, hide_index=True, **STRETCH)
        st.download_button("⬇️ Download CSV", det.to_csv(index=False).encode("utf-8"),
                           "sampah_masuk_internasional.csv", "text/csv")
    st.stop()
# ============================================================
# SAMPAH KELUAR
# ============================================================
if page == "nilai" or (page == "keluar" and kel == "internasional"):
    css('<style>.hero-art{width:416px;height:130px;right:210px;}</style>')

    def _hbar(s, color):
        fig = go.Figure(go.Bar(
            x=s.values, y=s.index, orientation="h", marker_color=color, cliponaxis=False,
            texttemplate="<b>Rp %{x:,.0f}</b>", textposition="outside",
            textfont=dict(size=12, color="#0B2A6B"),
            hovertemplate="%{y}: Rp %{x:,.0f}<extra></extra>"))
        fig.update_layout(bargap=0.35)
        lay(fig, max(260, 70 + 40 * len(s)))
        fig.update_xaxes(range=[0, max(s.max() * 1.4, 1)], tickformat="~s")
        return fig

    def _samakan(s):
        """Samakan ejaan: buang (...) dan titik, rapikan spasi, satukan beda huruf besar/kecil."""
        s = s.fillna("-").astype(str).map(
            lambda x: " ".join(re.sub(r"\(.*?\)", "", x).replace(".", " ").split()))
        kanon_ = s.groupby(s.str.lower()).agg(lambda v: v.value_counts().index[0])
        return s.str.lower().map(kanon_)

    # ================= INTERNASIONAL (DIBAKAR) =================
    if page == "keluar":
        try:
            bk = load_bakar()
            bk = bk[bk["Dibakar"] > 0].rename(columns={"Dibakar": "Berat (kg)"})
        except Exception as e:
            st.error(f"Gagal membaca tab '{SHEET_INTL}': {e}")
            st.stop()
        if bk.empty:
            st.warning(f"Belum ada data di tab '{SHEET_INTL}'.")
            st.stop()
        i0, i1 = bk["Tanggal"].min().date(), bk["Tanggal"].max().date()
        fi, _spi = st.columns([2.4, 5])
        with fi:
            a, b = filter_periode(i0, i1, "int_rng")
        bk = bk[(bk["Tanggal"].dt.date >= a) & (bk["Tanggal"].dt.date <= b)]
        if bk.empty:
            st.warning("Tidak ada data untuk rentang ini.")
            st.stop()
        top = bk.loc[bk["Berat (kg)"].idxmax()]
        try:
            abu = load_abu()
            abu = abu[(abu["Tanggal"].dt.date >= a) & (abu["Tanggal"].dt.date <= b)]
            abu = abu[abu["Abu"] > 0]
        except Exception:
            abu = None
        ada_abu = abu is not None and not abu.empty
        kesimpulan(
            f"Pada {fmt_date(a)} – {fmt_date(b)}, sampah internasional yang dibakar tercatat "
            f"<b>{bk['Berat (kg)'].sum():,.0f} kg</b> selama {len(bk)} hari, rata-rata "
            f"<b>{bk['Berat (kg)'].mean():,.0f} kg</b> per hari. Hari terbanyak: "
            f"<b>{fmt_date(top['Tanggal'])}</b> ({top['Berat (kg)']:,.0f} kg)."
            + (f" Abu yang dibuang <b>{abu['Abu'].sum():,.0f} kg</b>." if ada_abu else ""))
        html('<div class="kpi-grid">'
             + kc("orange", ICON_OUT, "Total Berat Dibakar", f"{bk['Berat (kg)'].sum():,.0f} kg")
             + kc("blue", ICON_LINE, "Rata-rata Sampah Dibakar per Hari", f"{bk['Berat (kg)'].mean():,.0f} kg")
             + (kc("purple", ICON_TRASH, "Total Pembuangan Abu", f"{abu['Abu'].sum():,.0f} kg")
                if ada_abu else "")
             + '</div>')
        with st.container(key="card_keluar_bakar"):
            html(ctitle(ICON_BAR, "Total Sampah Dibakar dan Abu yang Dibuang per Hari (kg)"))
            fig = go.Figure()
            gk = ringkas(bk, "Berat (kg)")
            ga = ringkas(abu, "Abu") if ada_abu else None
            fig.add_bar(x=gk["Tanggal"], y=gk["Berat (kg)"], name="Berat dibakar",
                        marker_color=C_MAP["Masuk Internasional"],
                        hovertemplate="%{x|%d %b %Y}<br>Dibakar: %{y:,.0f} kg<extra></extra>")
            if ada_abu:
                fig.add_scatter(x=ga["Tanggal"], y=ga["Abu"], name="Pembuangan abu",
                                mode="lines+markers", yaxis="y2",
                                line=dict(color="#6B4FD8", width=2.8), marker=dict(size=8),
                                hovertemplate="%{x|%d %b %Y}<br>Abu: %{y:,.0f} kg<extra></extra>")
            fig.update_layout(
                bargap=0.28, showlegend=True,
                yaxis2=dict(overlaying="y", side="right", showgrid=False, rangemode="tozero",
                            title_text="Abu (kg)", tickformat="~s",
                            title_font=dict(size=12, color="#6B4FD8"),
                            tickfont=dict(size=12, color="#6B4FD8")))
            style(fig, 380, bk["Tanggal"].min())
            fig.update_yaxes(title_text="Berat dibakar (kg)", title_font=dict(size=12, color="#1B2A4A"),
                             selector=dict(overlaying=None))
            st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

        with st.expander("Lihat data detail"):
            det = bk.sort_values("Tanggal").copy()
            det["Tanggal"] = det["Tanggal"].dt.strftime("%d-%m-%Y")
            st.dataframe(det, hide_index=True, **STRETCH)
            st.download_button("⬇️ Download CSV", det.to_csv(index=False).encode("utf-8"),
                               "sampah_dibakar_internasional.csv", "text/csv")
        st.stop()

    # ================= DOMESTIK =================
    try:
        k = load_keluar()
    except Exception as e:
        st.error(f"Gagal membaca tab '{SHEET_KELUAR}': {e}")
        st.stop()

    def fc(*keys):
        for c in k.columns:
            if any(x in c.lower() for x in keys):
                return c
        return None

    ct, cc = fc("tanggal"), fc("client")
    cj, cb = fc("jenis material"), fc("berat")
    cv = fc("total harga")
    if not ct or not cb:
        st.error("Kolom 'Tanggal Kirim' atau 'Berat (kg)' tidak ditemukan di tab Sampah Keluar.")
        st.stop()
    cn = "_grp"
    

    k["_tgl"] = parse_tgl(k[ct])
    k = k.dropna(subset=["_tgl"]).copy()
    k[cb] = to_num(k[cb]).fillna(0)
    k["_nilai"] = to_rp(k[cv]).fillna(0) if cv else 0.0
    for c in (cc, cj):
        if c:
            k[c] = _samakan(k[c])
   
    if k.empty:
        st.warning("Tidak ada baris data yang terbaca di tab Sampah Keluar.")
        st.stop()

    t0, t1 = k["_tgl"].min().date(), k["_tgl"].max().date()
    f1, f2, f3, _sp3 = st.columns([2.4, 2.4, 2.4, 2])
    with f1:
        sel_k = filter_periode(t0, t1, "kel_rng")
    with f2:
        mats = sorted(k[cj].unique()) if cj else []
        pm = st.multiselect("Jenis material", mats, placeholder="Semua jenis material",
                            label_visibility="collapsed", key="kel_mat") if cj else []
    with f3:
        cls_ = sorted(k[cc].unique()) if cc else []
        pc = st.selectbox("Client", ["Semua client"] + cls_,
                          label_visibility="collapsed", key="kel_cli") if cc else "Semua client"

    a, b = (sel_k[0], sel_k[1]) if isinstance(sel_k, (tuple, list)) and len(sel_k) == 2 else (t0, t1)
    k = k[(k["_tgl"].dt.date >= a) & (k["_tgl"].dt.date <= b)]
    if pm:
        k = k[k[cj].isin(pm)]
    if cc and pc != "Semua client":
        k = k[k[cc] == pc]
    if k.empty:
        st.warning("Tidak ada data untuk filter ini.")
        st.stop()

    if pm:   # filter material aktif: pakai jumlah baris material
        tot_kg, tot_rp = k[cb].sum(), k["_nilai"].sum()
    else:    # sama persis dengan Excel: jumlah baris "Total"
        tot_kg, tot_rp = k["_tot_berat"].sum(), k["_tot_nilai"].sum()

    # ---------- kesimpulan ----------
    kal = (f"Pada {fmt_date(a)} – {fmt_date(b)}, TPST mengirim <b>{tot_kg:,.0f} kg</b> sampah dalam "
           f"<b>{k[cn].nunique():,} pengiriman</b>")
    if tot_rp > 0:
        kal += f" dengan nilai penjualan <b>Rp {tot_rp:,.0f}</b>"
    kal += "."
    if cj:
        tj = k.groupby(cj)[cb].sum()
        kal += f" Material terbanyak: <b>{tj.idxmax()}</b> ({tj.max() / tj.sum() * 100:.0f}% dari berat)."
    if cc:
        kn_ = k[k["_nilai"] > 0]
        if not kn_.empty:
            tc = k.groupby(cc)["_tot_nilai" if not pm else "_nilai"].sum()
            kal += f" Client dengan nilai terbesar: <b>{tc.idxmax()}</b>."
    kesimpulan(kal)

    html('<div class="kpi-grid">'
         + kc("purple", ICON_LEAF, "Total Berat Sampah", f"{tot_kg:,.0f} kg")
         + kc("blue", ICON_OUT, "Jumlah Pengiriman", f"{k[cn].nunique():,}")
         + kc("green", ICON_FACTORY, "Total Nilai", f"Rp {tot_rp:,.0f}")
         + kc("orange", ICON_TRASH, "Jumlah Client", f"{k[cc].nunique() if cc else 0}")
         + '</div>')

    # ---------- Baris 1: tren + rekap ----------
    urut = list(k.groupby(cj)[cb].sum().sort_values(ascending=False).index) if cj else []
    opsi = ["Semua"] + urut
    if st.session_state.get("kel_btn") not in opsi + [None]:
        st.session_state.pop("kel_btn", None)

    g1, g2 = st.columns([1.5, 1])
    with g1:
        with st.container(key="card_keluar_grafik"):
            if hasattr(st, "pills"):
                pilih = st.pills("Jenis material", opsi, default="Semua", selection_mode="single",
                                 label_visibility="collapsed", key="kel_btn")
            else:
                pilih = st.radio("Jenis material", opsi, horizontal=True,
                                 label_visibility="collapsed", key="kel_btn")
            pilih = pilih or "Semua"

            ks = (k if (pilih == "Semua" or not cj) else k[k[cj] == pilih]).copy()
            if pilih == "Semua" and not pm:      # sama dengan KPI
                kol_b, kol_n = "_tot_berat", "_tot_nilai"
            else:                                 # per material
                kol_b, kol_n = cb, "_nilai"
            ks["_hari"] = per_waktu(ks["_tgl"])
            dd = ks.groupby("_hari")[kol_b].sum()
            warna = C_BLUE if pilih == "Semua" else PAL[urut.index(pilih) % len(PAL)]

            html(ctitle(ICON_BAR, f"Total Berat Sampah Keluar Harian: {pilih} (kg)"))
            st.caption(f"**{pilih}**: {ks[kol_b].sum():,.0f} kg  ·  {ks[cn].nunique():,} pengiriman  ·  "
                       f"{len(dd)} hari  ·  Rp {ks[kol_n].sum():,.0f}")
            fig = go.Figure(go.Bar(
                x=dd.index, y=dd.values, marker_color=warna, cliponaxis=False,
                texttemplate="%{y:,.0f}", textposition="outside", textfont=dict(size=10, color="#0B2A6B"),
                hovertemplate="%{x|%d %b %Y}<br>" + pilih + ": %{y:,.0f} kg<extra></extra>",
                showlegend=False))
            fig.update_layout(bargap=0.28)
            lay(fig, 320)
            if GRAF == "bulan":
                fig.update_xaxes(title_text="", dtick="M1", tickformat="%b %Y")
                fig.update_traces(hovertemplate="%{x|%b %Y}<br>" + pilih + ": %{y:,.0f} kg<extra></extra>")
            else:
                fig.update_xaxes(title_text="", tick0=k["_tgl"].min(), dtick=WEEK)
            fig.update_yaxes(title_text="Kg", title_font=dict(size=12, color="#1B2A4A"),
                             range=[0, max(dd.max() * 1.22, 1)])
            st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)
    with g2:
        with st.container(key="card_keluar_tabel"):
            html(ctitle(ICON_LINE, "Rincian Pengiriman per Tanggal"))
            rk = ks.groupby("_hari").agg(Pengiriman=(cn, "nunique"), Berat=(kol_b, "sum"),
                                         Nilai=(kol_n, "sum"))
            if cc:
                rk["Client"] = ks.groupby("_hari")[cc].agg(lambda v: ", ".join(sorted(set(v))))
            tot = {"Pengiriman": ks[cn].nunique(), "Berat": ks[kol_b].sum(), "Nilai": ks[kol_n].sum()}
            if cc:
                tot["Client"] = f"{ks[cc].nunique()} client"
            rk = rk.reset_index()
            rk["Tanggal"] = rk["_hari"].dt.strftime("%b %Y" if GRAF == "bulan" else "%d-%m-%Y")
            rk = rk.drop(columns=["_hari"])
            rk = pd.concat([rk, pd.DataFrame([{**tot, "Tanggal": "TOTAL"}])], ignore_index=True)
            rk["Berat"] = rk["Berat"].map(lambda v: f"{v:,.0f}")
            rk["Nilai"] = rk["Nilai"].map(lambda v: f"{v:,.0f}" if v else "-")
            kolom = ["Tanggal", "Pengiriman", "Berat", "Nilai"] + (["Client"] if cc else [])
            rk = rk[kolom].rename(columns={"Berat": "Berat (kg)", "Nilai": "Nilai (Rp)"})
            st.dataframe(rk, hide_index=True, height=min(380, 38 + 35 * len(rk)), **STRETCH)

    # ---------- Baris 2: nilai per jenis dan per client ----------
    kn = k[k["_nilai"] > 0]
    ka, kb = st.columns(2)
    with ka:
        with st.container(key="card_keluar_nilai_jenis"):
            html(ctitle(ICON_CUBE, "Total Nilai Penjualan Berdasarkan Jenis Material (Rp)"))
            if kn.empty or not cj:
                st.info("Belum ada data harga pada filter ini.")
            else:
                st.plotly_chart(_hbar(kn.groupby(cj)["_nilai"].sum().sort_values(), "#2FBF7A"),
                                config=PLOT_CFG, **STRETCH)
    with kb:
        with st.container(key="card_keluar_nilai_client"):
            html(ctitle(ICON_FACTORY, "Total Nilai Penjualan Berdasarkan Client (Rp)"))
            if kn.empty or not cc:
                st.info("Belum ada data harga pada filter ini.")
            else:
                kol_c = "_nilai" if pm else "_tot_nilai"
                nc = k.groupby(cc)[kol_c].sum()
                st.plotly_chart(_hbar(nc[nc > 0].sort_values(), C_BLUE),
                                config=PLOT_CFG, **STRETCH)

    # ---------- Baris 3: rincian client x jenis ----------
    with st.container(key="card_keluar_rincian"):
        html(ctitle(ICON_BAR, "Rincian Nilai per Client dan Jenis Material"))
        if kn.empty or not (cc and cj):
            st.info("Belum ada data harga pada filter ini.")
        else:
            rn = (kn.groupby([cc, cj]).agg(Pengiriman=(cn, "nunique"), Berat=(cb, "sum"), Nilai=("_nilai", "sum"))
                  .reset_index().sort_values("Nilai", ascending=False))
            rn["Berat"] = rn["Berat"].map(lambda v: f"{v:,.0f} kg")
            rn["Nilai"] = rn["Nilai"].map(lambda v: f"Rp {v:,.0f}")
            rn = rn.rename(columns={cc: "Client", cj: "Jenis Material", "Berat": "Berat (kg)", "Nilai": "Nilai (Rp)"})
            st.dataframe(rn, hide_index=True, height=300, **STRETCH)

    with st.expander("Lihat data detail pengiriman"):
        tampil_k = k.sort_values("_tgl").drop(columns=["_nilai", "_grp", "_tot_berat", "_tot_nilai"]).copy()
        tampil_k[ct] = tampil_k["_tgl"].dt.strftime("%d-%m-%Y")
        tampil_k = tampil_k.drop(columns=["_tgl"]).fillna("")
        st.dataframe(tampil_k, hide_index=True, height=420, **STRETCH)
        st.download_button("⬇️ Download CSV", tampil_k.to_csv(index=False).encode("utf-8"),
                           "sampah_keluar_tpst.csv", "text/csv")
    st.stop()

# ============================================================
# HALAMAN UTAMA (Ringkasan, Masuk, Pemilahan): satu filter periode bersama
# ============================================================
tmin, tmax = full["Tanggal"].min().date(), full["Tanggal"].max().date()
dcol, _sp = st.columns([2.4, 5])
with dcol:
    d0, d1 = filter_periode(tmin, tmax, "rng_utama", utama=True)
df = full[(full["Tanggal"].dt.date >= d0) & (full["Tanggal"].dt.date <= d1)].copy()
if df.empty:
    st.warning("Tidak ada data pada rentang tanggal ini.")
    st.stop()

dp = df[df["Ada data produk"]].copy()
dp["Recovery rate (%)"] = dp["Total produk"] / dp["Total masuk"].where(dp["Total masuk"] > 0) * 100
tot_masuk_all = df["Total masuk"].sum()
tot_produk = df["Total produk"].sum()
tot_keluar = df["Total keluar"].sum()
recovery = dp["Total produk"].sum() / dp["Total masuk"].sum() * 100 if len(dp) and dp["Total masuk"].sum() else 0.0

# ---------- 1. RINGKASAN: Masuk → Dipilah → Keluar ----------
if page == "ringkasan":
    KEL_WARNA = {"Keluar Residu": "#0B4FB3", "Keluar offtaker": "#10B981", "Keluar RDF": "#6366F1"}
    m_sum, k_sum = df[MASUK].sum(), df[KELUAR].sum()
    t_in, t_out = m_sum.sum(), k_sum.sum()

    kal = (f"Pada {fmt_date(d0)} – {fmt_date(d1)}, TPST menerima <b>{t_in:,.0f} kg</b> sampah. "
           f"Sebanyak <b>{tot_produk:,.0f} kg</b> berhasil dipilah menjadi produk. "
           f"Sampah keluar tercatat <b>{t_out:,.0f} kg</b>")
    if t_out > 0:
        kal += (f", terbesar ke <b>{k_sum.idxmax().replace('Keluar ', '').lower()}</b> "
                f"({k_sum.max() / t_out * 100:.0f}% dari total keluar)")
    kal += "."
    kesimpulan(kal)

        # Selisih dihitung dari SELURUH data, supaya terbawa antar hari dan antar bulan
    h = full[(full[["Total masuk", "Total keluar", "Selisih"]] != 0).any(axis=1)].copy()
    h = h.sort_values("Tanggal")
    h["Sisa"] = h["Selisih"].cumsum()
    per = h[(h["Tanggal"].dt.date >= d0) & (h["Tanggal"].dt.date <= d1)]

    sel_per = per["Selisih"].sum()
    sel_kini = h["Selisih"].sum()
    tgl_kini = fmt_date(h["Tanggal"].max()) if not h.empty else "-"

    html('<div class="kpi-grid">'
         + kc("blue", ICON_TRASH, "Total Sampah Masuk", f"{t_in:,.0f} kg", "Landside + Airside + KSA + Kargo")
         + kc("purple", ICON_LEAF, "Total Sampah Keluar", f"{t_out:,.0f} kg", "Residu + Offtaker + RDF")
         + kc("orange", ICON_BAR, "Selisih Sampah Masuk dengan Sampah Keluar", f"{sel_per:,.0f} kg",
              f"{fmt_date(d0)} – {fmt_date(d1)}")
         + kc("green", ICON_CUBE, "Selisih Sampah Sampai Saat Ini", f"{sel_kini:,.0f} kg",
              f"Semua data s.d. {tgl_kini}")
         + '</div>')

    if not per.empty:
        with st.container(key="card_rg_sisa"):
            html(ctitle(ICON_LINE, "Total Sampah Masuk, Sampah Keluar, Selisih & Selisih Kumulatif Harian (kg)"))
            panduan_baca("<b>Selisih</b> = sampah masuk dikurangi sampah keluar.<br>"
                         "<b>Selisih kumulatif</b> = selisih yang terus dijumlahkan sejak awal "
                         "pencatatan (dibaca di sumbu kanan).")
            g = ringkas(per, ["Total masuk", "Total keluar", "Selisih"])
            kum = per.groupby(per_waktu(per["Tanggal"]))["Sisa"].last()
            fig = go.Figure()
            fig.add_bar(x=g["Tanggal"], y=g["Total masuk"], name="Sampah masuk", marker_color="#0B4FB3",
                        hovertemplate="%{y:,.0f} kg<extra>Sampah masuk</extra>")
            fig.add_bar(x=g["Tanggal"], y=g["Total keluar"], name="Sampah keluar", marker_color="#F59E0B",
                        hovertemplate="%{y:,.0f} kg<extra>Sampah keluar</extra>")
            fig.add_bar(x=g["Tanggal"], y=g["Selisih"], name="Selisih harian", marker_color="#10B981",
                        hovertemplate="%{y:,.0f} kg<extra>Selisih harian</extra>")
            fig.add_scatter(x=kum.index, y=kum.values, name="Selisih kumulatif", mode="lines+markers",
                            yaxis="y2", line=dict(color="#6B4FD8", width=2.5, dash="dot"),
                            hovertemplate="%{y:,.0f} kg<extra>Selisih kumulatif</extra>")
        # sumbu kiri & kanan: angka bulat, nol dan garisnya sejajar
            import math

            def _langkah(x, n=4):
                kasar = x / n
                p = 10 ** math.floor(math.log10(kasar))
                return next(m * p for m in (1, 2, 2.5, 3, 4, 5, 6, 8, 10) if m * p >= kasar)

            kiri = g[["Total masuk", "Total keluar", "Selisih"]].stack()
            s1 = _langkah(max(kiri.max(), -kiri.min(), 1))
            s2 = _langkah(max(kum.max(), -kum.min(), 1))
            atas = max(math.ceil(kiri.max() / s1), math.ceil(kum.max() / s2), 1)
            bawah = max(math.ceil(-kiri.min() / s1), math.ceil(-kum.min() / s2), 0)
            urutan = range(-bawah, atas + 1)

            fig.update_layout(
                barmode="group", bargap=0.25, hovermode="x unified", xaxis_hoverformat="%d %b %Y",
                yaxis2=dict(overlaying="y", side="right", showgrid=False,
                            title_text="Selisih kumulatif (kg)"))
            style(fig, 420, per["Tanggal"].min())
            fig.update_yaxes(title_text="Harian (kg)",
                             range=[-(bawah + .2) * s1, (atas + .2) * s1],
                             tickvals=[i * s1 for i in urutan],
                             ticktext=[f"{i * s1 / 1000:,.0f}k" for i in urutan],
                             selector=dict(overlaying=None))
            fig.update_yaxes(range=[-(bawah + .2) * s2, (atas + .2) * s2],
                             tickvals=[i * s2 for i in urutan],
                             ticktext=[f"{i * s2 / 1000:,.0f}k" for i in urutan],
                             selector=dict(overlaying="y"))
            st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

        # ---------- Insight penumpukan sampah ----------
        masuk_p, keluar_p = per["Total masuk"].sum(), per["Total keluar"].sum()
        tumpuk = per["Sisa"].iloc[-1]                 # kumulatif sampai akhir periode
        tgl_akhir = fmt_date(per["Tanggal"].max())
        awal = (f"Pada {fmt_date(d0)} – {fmt_date(d1)}, sampah masuk <b>{masuk_p:,.0f} kg</b> "
                f"dan sampah keluar <b>{keluar_p:,.0f} kg</b>. ")

        if sel_per > 0:
            isi = (f"Sampah masuk <b>lebih besar</b> dari sampah keluar, sehingga terdapat sampah "
                   f"menumpuk di Sanitasi sebesar <b>{sel_per:,.0f} kg</b> pada periode ini.")
        elif sel_per < 0:
            isi = (f"Sampah keluar <b>lebih besar</b> dari sampah masuk, sehingga tumpukan sampah "
                   f"di Sanitasi berkurang <b>{abs(sel_per):,.0f} kg</b> pada periode ini.")
        else:
            isi = "Sampah masuk dan keluar <b>seimbang</b>, tidak ada tambahan tumpukan."

        if tumpuk > 0:
            isi += f" Total sampah yang masih menumpuk sampai {tgl_akhir} adalah <b>{tumpuk:,.0f} kg</b>."
        elif tumpuk < 0:
            isi += (f" Sampai {tgl_akhir}, sampah keluar tercatat lebih banyak <b>{abs(tumpuk):,.0f} kg</b> "
                    f"daripada yang masuk sejak awal pencatatan. Data perlu dicek.")
        else:
            isi += f" Sampai {tgl_akhir} tidak ada sisa tumpukan."

        puncak = per.loc[per["Selisih"].idxmax()]
        if puncak["Selisih"] > 0:
            isi += (f" Penambahan terbesar terjadi pada <b>{fmt_date(puncak['Tanggal'])}</b> "
                    f"({puncak['Selisih']:,.0f} kg).")

        html('<div class="insight slim"><div class="ih"><span class="ib">📌</span>Insight Penumpukan Sampah</div>'
             f'<p>{awal}{isi}</p><div class="lf">{LEAF_INS}</div></div>')

    def _hbar_kg(labels, values, colors):
        pasangan = sorted(zip(labels, values, colors), key=lambda t: t[1])  # terbesar tampil di atas
        lb, vl, cl = zip(*pasangan)
        fig = go.Figure(go.Bar(
            x=vl, y=lb, orientation="h", marker_color=list(cl), cliponaxis=False,
            text=[f"<b>{v:,.0f} kg</b>" for v in vl],
            textposition="outside", textfont=dict(size=12, color="#0B2A6B"),
            hovertemplate="%{y}<br>%{x:,.0f} kg<extra></extra>",
            showlegend=False))
        fig.update_layout(bargap=0.4)
        lay(fig, 70 + 56 * len(vl))
        fig.update_xaxes(range=[0, max(vl) * 1.5 if max(vl) else 1], showticklabels=False, showline=False)
        fig.update_yaxes(tickformat=None, showgrid=False)
        return fig

    ra, rb = st.columns(2)
    with ra:
        with st.container(key="card_rg_masuk"):
            html(ctitle(ICON_BAR, "Total Sampah Masuk Berdasarkan Sumber Area (kg)"))
            st.plotly_chart(
                _hbar_kg([c.replace("Masuk ", "") for c in m_sum.index], list(m_sum.values),
                         [C_MAP[c] for c in m_sum.index]),
                config=PLOT_CFG, **STRETCH)
    with rb:
        with st.container(key="card_rg_keluar"):
            html(ctitle(ICON_BAR, "Total Sampah Keluar Berdasarkan Jenis Pembuangan (kg)"))
            st.plotly_chart(
                _hbar_kg([LBL_KEL[c] for c in k_sum.index], list(k_sum.values),
                         [KEL_WARNA[c] for c in k_sum.index]),
                config=PLOT_CFG, **STRETCH)
    
    # ---------- Internasional: masuk vs dibakar vs abu ----------
    def _periode(muat, kolom):
        try:
            x = muat().dropna(subset=[kolom])
            return x[(x["Tanggal"].dt.date >= d0) & (x["Tanggal"].dt.date <= d1)]
        except Exception:
            return pd.DataFrame(columns=["Tanggal", kolom])

    intl = _periode(load_intl, "Masuk Internasional")
    bakar = _periode(load_bakar, "Dibakar")
    bakar = bakar[bakar["Dibakar"] > 0]
    abu = _periode(load_abu, "Abu")
    abu = abu[abu["Abu"] > 0]

    html('<div class="kpi-grid">'
         + kc("blue", ICON_TRASH, "Total Sampah Internasional Masuk",
              f"{intl['Masuk Internasional'].sum():,.0f} kg", f"{len(intl)} hari tercatat")
         + kc("orange", ICON_OUT, "Total Sampah Dibakar",
              f"{bakar['Dibakar'].sum():,.0f} kg", f"{len(bakar)} hari tercatat")
         + kc("purple", ICON_LEAF, "Total Abu",
              f"{abu['Abu'].sum():,.0f} kg", f"{len(abu)} hari tercatat")
         + '</div>')

    with st.container(key="card_rg_intl"):
        html(ctitle(ICON_LINE, "Total Sampah Internasional: Masuk, Dibakar, dan Abu (kg)"))

        if intl.empty and bakar.empty and abu.empty:
            st.info("Belum ada data internasional pada periode ini.")
        else:
            fig = go.Figure()
            gi, gb, ga = ringkas(intl, "Masuk Internasional"), ringkas(bakar, "Dibakar"), ringkas(abu, "Abu")
            fig.add_bar(x=gi["Tanggal"], y=gi["Masuk Internasional"], name="Masuk",
                        marker_color="#0B4FB3",
                        hovertemplate="%{y:,.0f} kg<extra>Masuk</extra>")
            fig.add_bar(x=gb["Tanggal"], y=gb["Dibakar"], name="Dibakar",
                        marker_color="#F5A524",
                        hovertemplate="%{y:,.0f} kg<extra>Dibakar</extra>")
            fig.add_scatter(x=ga["Tanggal"], y=ga["Abu"], name="Abu",
                            mode="lines+markers+text",
                            text=[f"{v:,.0f}" for v in ga["Abu"]], textposition="top center",
                            textfont=dict(size=11, color="#6B4FD8"),
                            line=dict(color="#6B4FD8", width=2.8), marker=dict(size=8),
                            hovertemplate="%{y:,.0f} kg<extra>Abu</extra>")
            fig.update_layout(
                barmode="group", bargap=0.25, bargroupgap=0.08,
                hovermode="x unified", xaxis_hoverformat="%d %b %Y")
            style(fig, 380, df["Tanggal"].min())
            fig.update_yaxes(title_text="Kg", rangemode="tozero")
            st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)
    st.stop()

css("""<style>
.insight .ip { display:flex; gap:12px; background:#fff; border-radius:14px; padding:12px 14px;
  margin-bottom:10px; position:relative; z-index:1; }
.insight .ip .ie { font-size:20px; line-height:1.3; }
.insight .ip > div > b { display:block; color:#0B2A6B; font-size:14px; margin-bottom:2px; }
</style>""")

NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def kotak_insight(poin, tinggi):
    isi = "".join(
        f'<div class="ip"><span class="ie">{ikon}</span><div><b>{judul_}</b><p>{teks_}</p></div></div>'
        for ikon, judul_, teks_ in poin)
    html(f'<div class="insight" style="min-height:{tinggi}px"><div class="ih"><span class="ib">💡</span>'
         f'Apa Artinya?</div>{isi}</div>')


def banding_bulan(kolom, akhir):
    """Rata-rata per hari: bulan terakhir di periode vs bulan sebelumnya."""
    nilai = full[kolom].sum(axis=1)
    beroperasi = full["Total masuk"] > 0
    bulan = full["Tanggal"].dt.to_period("M")
    ini = pd.Timestamp(akhir).to_period("M")
    m_ini = beroperasi & (bulan == ini) & (full["Tanggal"].dt.date <= akhir)
    m_lalu = beroperasi & (bulan == ini - 1)
    if m_ini.sum() < 7 or m_lalu.sum() < 7:
        return None
    a, b = nilai[m_ini].mean(), nilai[m_lalu].mean()
    if not b:
        return None
    persen = (a - b) / b * 100
    if abs(persen) < 3:
        arah = "hampir sama dengan"
    else:
        arah = f"<b>{'naik' if persen > 0 else 'turun'} {abs(persen):.0f}%</b> dibanding"
    return (f"Rata-rata {a / 1000:,.1f} ton per hari di {BULAN[ini.month - 1]}, {arah} "
            f"{BULAN[(ini - 1).month - 1]} ({b / 1000:,.1f} ton).")


def banding_bulan(kolom, akhir, apa):
    """Rata-rata per hari: bulan terakhir di periode vs bulan sebelumnya."""
    nilai = full[kolom].sum(axis=1)
    beroperasi = full["Total masuk"] > 0
    bulan = full["Tanggal"].dt.to_period("M")
    ini = pd.Timestamp(akhir).to_period("M")
    m_ini = beroperasi & (bulan == ini) & (full["Tanggal"].dt.date <= akhir)
    m_lalu = beroperasi & (bulan == ini - 1)
    if m_ini.sum() < 7 or m_lalu.sum() < 7:
        return None
    a, b = nilai[m_ini].mean(), nilai[m_lalu].mean()
    if not b:
        return None
    persen = (a - b) / b * 100
    if round(abs(persen)) == 0:
        arah = "hampir sama dengan"
    else:
        arah = f"{'lebih banyak' if persen > 0 else 'lebih sedikit'} {abs(persen):.0f}% dari"
    nama_ini = NAMA_BULAN[ini.month - 1].title()
    nama_lalu = NAMA_BULAN[(ini - 1).month - 1].title()
    return (f"Di bulan {nama_ini}, {apa} rata-rata <b>{a / 1000:,.1f} ton per hari</b>, "
            f"{arah} bulan {nama_lalu} ({b / 1000:,.1f} ton).")


def insight_masuk():
    poin = []

    tren = banding_bulan(MASUK, d1, "sampah yang masuk")
    if tren:
        poin.append(("📅", "Dibanding bulan lalu", tren))

    harian = df[df["Total masuk"] > 0]
    if len(harian) >= 14:
        per_hari = harian.groupby(harian["Tanggal"].dt.dayofweek)["Total masuk"].mean()
        hari = NAMA_HARI[per_hari.idxmax()]
        poin.append(("🚛", f"Sampah paling banyak datang di hari {hari}",
                     f"Setiap hari {hari}, sampah yang masuk rata-rata "
                     f"<b>{per_hari.max() / 1000:,.1f} ton</b>. Rata-rata semua hari "
                     f"{harian['Total masuk'].mean() / 1000:,.1f} ton."))

    sumber = df[MASUK].sum().sort_values(ascending=False)
    if sumber.sum() > 0:
        dua = " dan ".join(c.replace("Masuk ", "") for c in sumber.index[:2])
        bagian = sumber.iloc[:2].sum() / sumber.sum() * 100
        poin.append(("🎯", "Asal sampah terbanyak",
                     f"Dari setiap 100 kg sampah, sekitar <b>{bagian:.0f} kg</b> berasal dari {dua}."))

    kotak_insight(poin, 430)


def insight_keluar():
    poin = []
    keluar = df[KELUAR].sum()
    total = keluar.sum()
    masuk = df[MASUK].sum().sum()

    if total > 0:
        guna = round((keluar["Keluar offtaker"] + keluar["Keluar RDF"]) / total * 100)
        poin.append(("♻️", "Sampah yang masih bisa dipakai",
                     f"Dari setiap 100 kg sampah yang keluar, <b>{guna} kg</b> masih dimanfaatkan "
                     f"(diambil penerima atau dijadikan bahan bakar). "
                     f"Sisanya {100 - guna} kg dibuang."))

    if masuk > 0:
        rasio = total / masuk * 100
        if rasio <= 100:
            teks_ = (f"Dari setiap 100 kg sampah yang datang, baru <b>{rasio:.0f} kg</b> "
                     "yang tercatat sudah dikirim keluar.")
        else:
            teks_ = ("Sampah yang dikirim keluar lebih banyak daripada yang datang, "
                     "kemungkinan termasuk sampah dari periode sebelumnya.")
        poin.append(("⚖️", "Berapa yang sudah keluar?", teks_))

    tren = banding_bulan(["Keluar Residu"], d1, "sampah yang dibuang")
    if tren:
        poin.append(("🗑️", "Sampah yang dibuang", tren))

    kotak_insight(poin, 390)

# ---------- 1b. SAMPAH KELUAR · DOMESTIK (catatan harian) ----------
if page == "keluar":
    pk_ = st.session_state.get("keluar_btn") or "Semua"
    if pk_ not in OPSI_KEL:
        pk_ = "Semua"
    ksel = OPSI_KEL[pk_]
    keluar_sel = df[ksel].sum(axis=1)
    tot_k = keluar_sel.sum()
    share_k = tot_k / tot_keluar * 100 if tot_keluar else 0.0
    hari_top = df.loc[keluar_sel.idxmax()]
    kr = df[KELUAR].sum()
    d_kel = delta_pct(keluar_sel)
    lab = "" if pk_ == "Semua" else f" {pk_}"

    kesimpulan(
        f"Pada {fmt_date(d0)} – {fmt_date(d1)}, sampah keluar ke <b>{pk_.lower() if pk_ != 'Semua' else 'semua tujuan'}</b> "
        f"tercatat <b>{tot_k:,.0f} kg</b>"
        + (f" ({share_k:.0f}% dari seluruh sampah keluar)" if pk_ != "Semua" else "")
        + f". Tujuan terbesar secara keseluruhan: <b>{LBL_KEL[kr.idxmax()]}</b> "
          f"({kr.max() / kr.sum() * 100 if kr.sum() else 0:.0f}%). "
          f"Hari terpadat: <b>{fmt_date(hari_top['Tanggal'])}</b> ({keluar_sel.max():,.0f} kg)."
        + tren_kata(d_kel))

    html('<div class="kpi-grid">'
         + kpi("purple", ICON_OUT, "Total Sampah Keluar" + lab, f"{tot_k:,.0f} kg",
               delta_html(d_kel), spark(keluar_sel, "#8B6CF0", "sk1"))
         + kpi("green", ICON_LINE, "Rata-rata Sampah Keluar" + lab + " per Hari",
               f"{keluar_sel.mean():,.0f} kg", "", spark(keluar_sel, "#2FBF7A", "sk2"))
         + kpi("orange", ICON_BAR, "Total Sampah Keluar" + lab + " Tertinggi", f"{keluar_sel.max():,.0f} kg",
               f'<div class="kpi-d na">{fmt_date(hari_top["Tanggal"])}</div>', "")
         + '</div>')

    with st.container(key="card_keluar_harian"):
        html(ctitle(ICON_BAR, "Total Sampah Keluar Harian Berdasarkan Jenis Pembuangan (kg)"))
        if hasattr(st, "pills"):
            st.pills("Jenis", list(OPSI_KEL), default="Semua", selection_mode="single",
                     label_visibility="collapsed", key="keluar_btn")
        else:
            st.radio("Jenis", list(OPSI_KEL), horizontal=True,
                     label_visibility="collapsed", key="keluar_btn")
        st.caption(f"**{pk_}**: {tot_k:,.0f} kg  ·  rata-rata {keluar_sel.mean():,.0f} kg per hari  ·  {len(df)} hari")
        fig = go.Figure()
        g = ringkas(df, ksel)
        for col in ksel:
            fig.add_bar(x=g["Tanggal"], y=g[col], name=LBL_KEL[col], marker_color=KEL_WARNA[col],
                        hovertemplate="%{x|%d %b %Y}<br>" + LBL_KEL[col] + ": %{y:,.0f} kg<extra></extra>")
        fig.update_layout(barmode="stack", bargap=0.28, showlegend=(len(ksel) > 1))
        style(fig, 360, df["Tanggal"].min())
        fig.update_yaxes(title_text="Kg", title_font=dict(size=12, color="#1B2A4A"))
        st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

        kiri, kanan = st.columns([1.2, 1])
    with kiri:
        with st.container(key="card_keluar_proporsi"):
            html(ctitle(ICON_PIE, "Persentase Sampah Keluar Berdasarkan Jenis Pembuangan"))
            st.plotly_chart(
                donut([LBL_KEL[c] for c in kr.index], list(kr.values),
                      [KEL_WARNA[c] for c in kr.index], kr.sum(),
                      pull=[0.06 if (pk_ != "Semua" and c in ksel) else 0 for c in kr.index]),
                config=PLOT_CFG, **STRETCH)
    with kanan:
        insight_keluar()

    with st.expander("Lihat data detail"):
        tampil = df[["Tanggal"] + KELUAR + ["Total keluar"]].copy()
        tampil["Tanggal"] = tampil["Tanggal"].dt.strftime("%d-%m-%Y")
        st.dataframe(tampil, hide_index=True, **STRETCH)
        st.download_button("⬇️ Download CSV", tampil.to_csv(index=False).encode("utf-8"),
                           "sampah_keluar_harian_tpst.csv", "text/csv")
    st.stop()

# ---------- 2. SAMPAH MASUK ----------
if page == "dashboard":
    pm_ = st.session_state.get("masuk_btn") or "Semua"
    if pm_ not in OPSI_MASUK:
        pm_ = "Semua"
    msel = OPSI_MASUK[pm_]
    masuk_sel = df[msel].sum(axis=1)
    tot_masuk = masuk_sel.sum()
    share = tot_masuk / tot_masuk_all * 100 if tot_masuk_all else 0.0
    hari_top = df.loc[masuk_sel.idxmax()]
    rs = df[MASUK].sum()
    sumber_top = rs.idxmax().replace("Masuk ", "")
    d_masuk = delta_pct(masuk_sel)
    lab = "" if pm_ == "Semua" else f" {pm_}"

    kesimpulan(
        f"Pada {fmt_date(d0)} – {fmt_date(d1)}, sampah masuk dari <b>{pm_.lower() if pm_ != 'Semua' else 'semua sumber'}</b> "
        f"tercatat <b>{tot_masuk:,.0f} kg</b>"
        + (f" ({share:.0f}% dari seluruh sampah masuk)" if pm_ != "Semua" else "")
        + f". Sumber terbesar secara keseluruhan: <b>{sumber_top}</b> "
          f"({rs.max() / rs.sum() * 100 if rs.sum() else 0:.0f}%). "
          f"Hari tersibuk: <b>{fmt_date(hari_top['Tanggal'])}</b> ({masuk_sel.max():,.0f} kg)."
        + tren_kata(d_masuk))

    html('<div class="kpi-grid">'
         + kpi("blue", ICON_TRASH, "Total Sampah Masuk" + lab, f"{tot_masuk:,.0f} kg",
               delta_html(d_masuk), spark(masuk_sel, "#3B8BEB", "sp1"))
         + kpi("green", ICON_LINE, "Rata-rata Sampah Masuk" + lab + " per Hari",
               f"{masuk_sel[masuk_sel > 0].mean() if tot_masuk else 0:,.0f} kg",
               "", spark(masuk_sel, "#2FBF7A", "sp2"))
         + kpi("orange", ICON_BAR, "Total Sampah Masuk" + lab + " Tertinggi", f"{masuk_sel.max():,.0f} kg",
               f'<div class="kpi-d na">{fmt_date(hari_top["Tanggal"])}</div>', "")
         + '</div>')

    with st.container(key="card_masuk"):
        html(ctitle(ICON_BAR, "Total Sampah Masuk Harian Berdasarkan Sumber Area (kg)"))
        if hasattr(st, "pills"):
            st.pills("Sumber", list(OPSI_MASUK), default="Semua", selection_mode="single",
                     label_visibility="collapsed", key="masuk_btn")
        else:
            st.radio("Sumber", list(OPSI_MASUK), horizontal=True,
                     label_visibility="collapsed", key="masuk_btn")
        st.caption(f"**{pm_}**: {tot_masuk:,.0f} kg  ·  rata-rata {masuk_sel.mean():,.0f} kg per hari  ·  {len(df)} hari")
        fig = go.Figure()
        g = ringkas(df, msel)
        for col in msel:
            fig.add_bar(x=g["Tanggal"], y=g[col], name=col, marker_color=C_MAP[col],
                        hovertemplate="%{x|%d %b %Y}<br>" + col + ": %{y:,.0f} kg<extra></extra>")
        fig.update_layout(barmode="stack", bargap=0.28, showlegend=(len(msel) > 1))
        style(fig, 360, df["Tanggal"].min())
        fig.update_yaxes(title_text="Kg", title_font=dict(size=12, color="#1B2A4A"))
        st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

        kiri, kanan = st.columns([1.2, 1])
    with kiri:
        with st.container(key="card_sumber"):
            html(ctitle(ICON_PIE, "Persentase Sampah Masuk Berdasarkan Sumber Area"))
            st.plotly_chart(
                donut([c.replace("Masuk ", "") for c in rs.index], list(rs.values),
                      [C_MAP[c] for c in rs.index], rs.sum(),
                      pull=[0.06 if (pm_ != "Semua" and c in msel) else 0 for c in rs.index]),
                config=PLOT_CFG, **STRETCH)
            st.caption("Sampah Internasional tidak dihitung di sini karena langsung dibakar.")
    with kanan:
        insight_masuk()

    with st.expander("Lihat data detail"):
        tampil = df[["Tanggal"] + MASUK + ["Total masuk"]].copy()
        tampil["Tanggal"] = tampil["Tanggal"].dt.strftime("%d-%m-%Y")
        st.dataframe(tampil, hide_index=True, **STRETCH)
        st.download_button("⬇️ Download CSV", tampil.to_csv(index=False).encode("utf-8"),
                           "sampah_masuk_tpst.csv", "text/csv")
    st.stop()

# ---------- 3. PEMILAHAN & RECOVERY ----------
if page == "pemilahan":
    if dp.empty:
        st.warning("Belum ada data produk hasil pilah pada rentang tanggal ini.")
        st.stop()
    kom = df[PRODUK].sum().sort_values(ascending=False)
    kom_tot = kom.sum()
    d_prod = delta_pct(dp["Total produk"])
    d_rec = delta_pp(dp["Recovery rate (%)"])
    rec_tinggi = dp.loc[dp["Recovery rate (%)"].idxmax()]

    kesimpulan(
        f"Pada {fmt_date(d0)} – {fmt_date(d1)}, <b>{tot_produk:,.0f} kg</b> berhasil dipilah menjadi produk, "
        f"setara <b>{recovery:.1f}%</b> dari sampah masuk. "
        f"Produk terbanyak: <b>{kom.index[0]}</b> ({kom.iloc[0]:,.0f} kg, "
        f"{kom.iloc[0] / kom_tot * 100 if kom_tot else 0:.0f}% dari hasil pilah). "
        f"Persentase pilah tertinggi terjadi pada <b>{fmt_date(rec_tinggi['Tanggal'])}</b> "
        f"({rec_tinggi['Recovery rate (%)']:.1f}%)."
        + tren_kata(d_rec, " poin"))

    html('<div class="kpi-grid">'
         + kpi("green", ICON_FACTORY, "Total Produk (Hasil Pilah)", f"{tot_produk:,.0f} kg",
               delta_html(d_prod), spark(dp["Total produk"], "#2FBF7A", "sp1"))
         + kpi("orange", '<span class="sym">♻</span>', "Persentase Sampah Terpilah", f"{recovery:.2f}%",
               delta_html(d_rec, " pp"), spark(dp["Recovery rate (%)"], "#F5A524", "sp2"))
         + kpi("blue", ICON_CUBE, "Produk Pilahan Terbanyak", f"{kom.index[0]}",
               f'<div class="kpi-d na">{kom.iloc[0]:,.0f} kg ({kom.iloc[0] / kom_tot * 100 if kom_tot else 0:.1f}% dari hasil pilah)</div>', "")
         + '</div>')
    st.caption("Persentase sampah terpilah = total produk ÷ total masuk × 100, hanya dari hari yang sudah ada data produk.")

    with st.container(key="card_recovery"):
        html(ctitle(ICON_LINE, "Persentase Sampah yang Berhasil Dipilah per Hari (%)"))
        GRAF = "hari"   # grafik ini selalu harian
        g = ringkas(dp, ["Total produk", "Total masuk"])
        g["Recovery rate (%)"] = g["Total produk"] / g["Total masuk"].where(g["Total masuk"] > 0) * 100
        fig = go.Figure(go.Scatter(
            x=g["Tanggal"], y=g["Recovery rate (%)"], mode="lines+markers",
            line=dict(color="#1D63D8", width=2.2), marker=dict(size=6, color="#1D63D8"),
            hovertemplate="%{x|%d %b %Y}<br>Terpilah: %{y:.2f}%<extra></extra>", showlegend=False))
        fig.add_hline(y=recovery, line_dash="dash", line_color="#12306B", line_width=1.5)
        fig.add_annotation(x=1, xref="paper", y=recovery, text=f"<b>Rata-rata {recovery:.2f}%</b>",
                           showarrow=False, xanchor="right", yshift=14, bgcolor="#EAF2FF",
                           bordercolor="#CFDCF3", borderpad=4, font=dict(size=11, color="#12306B"))
        style(fig, 340, dp["Tanggal"].min())
        fig.update_yaxes(title_text="Sampah terpilah (%)", title_font=dict(size=12, color="#1B2A4A"), tickformat=None)
        st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

    with st.container(key="card_komposisi"):
        html(ctitle(ICON_CUBE, "Total Produk Pilahan Berdasarkan Jenis (kg)"))
        fig = go.Figure(go.Bar(
            x=kom.index, y=kom.values, marker_color=C_BLUE, cliponaxis=False,
            texttemplate="<b>%{y:,.0f}</b>", textposition="outside", textfont=dict(size=11, color="#0B2A6B"),
            hovertemplate="%{x}: %{y:,.0f} kg<extra></extra>"))
        fig.update_layout(bargap=0.35)
        lay(fig, 320)
        fig.update_yaxes(title_text="Kg", title_font=dict(size=12, color="#1B2A4A"),
                         range=[0, max(kom.max() * 1.18, 1)])
        st.plotly_chart(fig, config=PLOT_CFG, **STRETCH)

    with st.container(key="card_kamus"):
        html(ctitle(ICON_LEAF, "Kenali Jenis Sampah"))
        css("""<style>
        .km-box { display:flex; flex-wrap:wrap; gap:10px; margin:6px 0 12px 0; }
        .km-top { flex:0 0 210px; display:flex; align-items:center; gap:12px; padding:12px 16px;
          border-radius:14px; background:linear-gradient(135deg,#E3EFFF,#E3F7EC); }
        .km-top .ic { font-size:34px; line-height:1; }
        .km-top b { display:block; font-size:17px; color:#0B2A6B; }
        .km-top span { display:block; font-size:12px; color:#35496F; }
        .km-grid { flex:1 1 420px; display:flex; flex-wrap:wrap; gap:10px; }
        .km { flex:1 1 220px; display:flex; flex-direction:column; justify-content:center; background:#F8FBFF;
          border:1px solid #E6EEFB; border-left:4px solid #1F5FD0; border-radius:14px; padding:10px 14px; }
        .km b { color:#0B2A6B; font-size:14px; margin-bottom:2px; }
        .km span { font-size:13px; color:#111827; line-height:1.45; }
        @media (max-width:900px) { .km-top { flex:1 1 100%; } .km-grid { flex-basis:100%; } }
        </style>""")
        ikon = {"rdf": "🔥", "pet": "🍼", "emberan": "🪣", "tissue": "🧻", "plastik": "🛍️",
                "boncos": "📦", "kardus": "🗃️", "kaleng": "🥫", "beling": "🍾", "catering": "🍱",
                "rongsok": "🔩", "styrofoam": "🧊", "majalah": "📰", "kones": "🧵"}
        try:
            r = baca_csv(f"{BASE}/gviz/tq?sheet={quote('Rekapan sampah keluar')}")
            i, j = next((i, j) for i in range(10) for j in r.columns
                        if str(r.iat[i, j]).strip().lower() == "kategori sampah")
            km = r.iloc[i + 1:, j:j + 3].copy()
            km.columns = ["kat", "nama", "def"]
            km["kat"] = km["kat"].ffill().str.strip()
            km = km.dropna(subset=["nama"]).fillna("Belum ada definisi")

            def ik(k_):
                return ikon.get(k_.lower(), "♻️")

            def berat(k_):
                kol = "Keluar RDF" if k_.lower() == "rdf" else k_
                return df[kol].sum() if kol in df.columns else 0

            daftar = sorted(km["kat"].unique(), key=berat, reverse=True)
            pilih = st.pills("Kategori", daftar, default=daftar[0], key="km_pilih",
                             format_func=lambda k_: f"{ik(k_)} {k_}",
                             label_visibility="collapsed") or daftar[0]
            isi = km[km["kat"] == pilih]
            kotak = "".join(
                f'<div class="km"><b>{esc(n)}</b><span>{esc(d)}</span></div>'
                for n, d in isi[["nama", "def"]].values)
            html(f'<div class="km-box"><div class="km-top"><div class="ic">{ik(pilih)}</div><div>'
                 f'<b>{esc(pilih)}</b><span>{berat(pilih):,.0f} kg · {len(isi)} jenis</span></div></div>'
                 f'<div class="km-grid">{kotak}</div></div>')
        except Exception as e:
            st.info(f"Daftar definisi belum bisa dibaca: {e}")

    with st.expander("Lihat data detail"):
        tampil = dp[["Tanggal", "Total masuk"] + PRODUK + ["Total produk", "Recovery rate (%)"]].copy()
        tampil["Tanggal"] = tampil["Tanggal"].dt.strftime("%d-%m-%Y")
        st.dataframe(tampil, hide_index=True, **STRETCH)
        st.download_button("⬇️ Download CSV", tampil.to_csv(index=False).encode("utf-8"),
                           "pemilahan_tpst.csv", "text/csv")
    st.stop()
