import os
import time
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from streamlit_folium import st_folium

from styles import inject_chizora_styles
from research_core import (
    siapkan_folder_dataset,
    DatasetLapindo,
    QLearning,
    RandomForest,
    Evaluasi,
    ekstrak_skor_spasial,
    ekstrak_mask_historis,
    buat_prediksi_spasial,
    ubah_ke_peta,
    buat_peta_folium,
)

st.set_page_config(
    page_title="CHIZORA — Prediksi Persebaran Lumpur Lapindo",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_chizora_styles()

st.markdown(
    """
    <style>
    @keyframes craterBoil {
        0%, 100% { transform: scaleX(1) scaleY(0.95); }
        50% { transform: scaleX(1.06) scaleY(1.08); }
    }
    @keyframes mudCascadeDown {
        0%, 100% { transform: scaleY(0.96) translateY(0px); }
        50% { transform: scaleY(1.05) translateY(2px); }
    }
    @keyframes mudStreamDash {
        0% { stroke-dashoffset: 60; }
        100% { stroke-dashoffset: 0; }
    }
    @keyframes lapindoSteam {
        0% { transform: translateY(3px) scale(0.88); opacity: 0.25; }
        50% { transform: translateY(-6px) scale(1.1); opacity: 0.58; }
        100% { transform: translateY(-13px) scale(1.22); opacity: 0; }
    }
    @keyframes mudRushLeftA {
        0% { transform: translateX(0px); }
        100% { transform: translateX(-160px); }
    }
    @keyframes mudRushLeftB {
        0% { transform: translateX(-80px); }
        100% { transform: translateX(-240px); }
    }
    @keyframes mudBubblePop {
        0%, 100% { transform: scale(0.75); opacity: 0.45; }
        50% { transform: scale(1.2); opacity: 0.95; }
    }
    .lapindo-hero-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #FFFCF6 0%, #F4ECDC 58%, #EADCC3 100%);
        border: 1.5px solid rgba(154, 113, 56, 0.42);
        border-radius: 18px;
        padding: 26px 265px 48px 32px;
        margin-bottom: 18px;
        box-shadow: 0 14px 36px rgba(56, 41, 31, 0.08);
    }
    .lapindo-hero-card::after {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: linear-gradient(90deg, #38291F, #9A7138, #D8C5A5, #B38A4A, #38291F);
    }
    .lapindo-crater-inside {
        position: absolute;
        right: 22px;
        bottom: 14px;
        width: 245px;
        height: 135px;
        pointer-events: none;
        z-index: 3;
    }
    .lapindo-floor-melt {
        position: absolute;
        left: 0;
        bottom: 0;
        width: 100%;
        height: 36px;
        pointer-events: none;
        z-index: 2;
    }
    .crater-swell { transform-origin: 122px 72px; animation: craterBoil 1.7s ease-in-out infinite; }
    .mud-cascade { transform-origin: 122px 72px; animation: mudCascadeDown 1.6s ease-in-out infinite; }
    .flow-streak {
        stroke-dasharray: 14 16;
        animation: mudStreamDash 1.15s linear infinite;
    }
    .flow-streak-fast {
        stroke-dasharray: 18 12;
        animation: mudStreamDash 0.85s linear infinite;
    }
    .steam-a { animation: lapindoSteam 2.5s ease-out infinite; }
    .steam-b { animation: lapindoSteam 2.9s ease-out infinite 1.1s; }
    .mud-rush-back { animation: mudRushLeftA 3.4s linear infinite; }
    .mud-rush-front { animation: mudRushLeftB 2.5s linear infinite; }
    .bubble-a { transform-origin: center; animation: mudBubblePop 1.8s ease-in-out infinite; }
    .bubble-b { transform-origin: center; animation: mudBubblePop 2.2s ease-in-out infinite 0.7s; }
    @media (max-width: 900px) {
        .lapindo-hero-card { padding-right: 32px; padding-bottom: 160px; }
        .lapindo-crater-inside { right: 50%; transform: translateX(50%); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def temukan_aset_dataset():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_aoi = ""
    folder_s1 = ""
    folder_s2 = ""

    for root, _, files in os.walk(base_dir):
        if "/tmp" in root or "__pycache__" in root:
            continue
        for f in files:
            if f.endswith(".geojson") and not file_aoi:
                file_aoi = os.path.join(root, f)
            elif f.startswith("Sentinel1_") and not folder_s1:
                folder_s1 = root
            elif f.startswith("Sentinel2_") and not folder_s2:
                folder_s2 = root

    if file_aoi and folder_s1 and folder_s2:
        return file_aoi, folder_s1, folder_s2

    for root, _, files in os.walk(base_dir):
        for f in files:
            if f.endswith(".zip"):
                zip_path = os.path.join(root, f)
                extract_dir = os.path.join(base_dir, ".cache_dataset")
                return siapkan_folder_dataset(zip_path, folder_kerja=extract_dir)

    raise FileNotFoundError("File AOI dan raster Sentinel-1/2 tidak ditemukan.")


@st.cache_resource(show_spinner="Memuat citra satelit Sentinel-1/2 & melatih model geospasial...")
def muat_dan_latih_semua():
    file_aoi, folder_s1, folder_s2 = temukan_aset_dataset()
    dataset = DatasetLapindo(file_aoi, folder_s1, folder_s2)

    df_tahunan = dataset.hitung_data_tahunan()
    df_pasangan = dataset.susun_pasangan_tahun(df_tahunan)

    luas_aoi = dataset.luas_aoi_ha
    tahun_uji = []
    y_awal_ha = []
    y_asli_ha = []
    rf_pred_ha = []
    rl_pred_ha = []
    rf_time = 0.0
    rl_time = 0.0

    # Walk-Forward Validation (2019-2025) persis seperti di .ipynb
    for idx in range(3, len(df_pasangan)):
        latih = df_pasangan.iloc[:idx].reset_index(drop=True)
        uji = df_pasangan.loc[idx]

        t0 = time.perf_counter()
        ql = QLearning()
        ql.latih(latih)
        pred_ql = ql.prediksi(uji["Persen_Awal"]) * luas_aoi
        rl_time += time.perf_counter() - t0

        t0 = time.perf_counter()
        rf = RandomForest()
        rf.latih(latih)
        pred_rf = rf.prediksi(uji) * luas_aoi
        rf_time += time.perf_counter() - t0

        tahun_uji.append(int(uji["Tahun_Target"]))
        y_awal_ha.append(float(uji["Persen_Awal"] * luas_aoi))
        y_asli_ha.append(float(uji["Persen_Target"] * luas_aoi))
        rl_pred_ha.append(float(pred_ql))
        rf_pred_ha.append(float(pred_rf))

    ev = Evaluasi()
    rf_rec, rf_f1 = ev.hitung_recall_f1(y_awal_ha, y_asli_ha, rf_pred_ha)
    rl_rec, rl_f1 = ev.hitung_recall_f1(y_awal_ha, y_asli_ha, rl_pred_ha)

    metrics_rf = {
        "MAE": ev.hitung_mae(y_asli_ha, rf_pred_ha),
        "RMSE": ev.hitung_rmse(y_asli_ha, rf_pred_ha),
        "R2": ev.hitung_r2(y_asli_ha, rf_pred_ha),
        "Recall": rf_rec,
        "F1": rf_f1,
        "Runtime_s": rf_time,
    }
    metrics_rl = {
        "MAE": ev.hitung_mae(y_asli_ha, rl_pred_ha),
        "RMSE": ev.hitung_rmse(y_asli_ha, rl_pred_ha),
        "R2": ev.hitung_r2(y_asli_ha, rl_pred_ha),
        "Recall": rl_rec,
        "F1": rl_f1,
        "Runtime_s": rl_time,
    }

    df_eval = pd.DataFrame(
        {
            "Year": tahun_uji,
            "Actual_ha": y_asli_ha,
            "RF_Pred_ha": rf_pred_ha,
            "RL_Pred_ha": rl_pred_ha,
        }
    )

    rf_full = RandomForest()
    rf_full.latih(df_pasangan)
    rl_full = QLearning()
    rl_full.latih(df_pasangan)

    row_2024 = df_tahunan[df_tahunan["Tahun"] == 2024].iloc[0]
    row_2025 = df_tahunan[df_tahunan["Tahun"] == 2025].iloc[0]
    fitur_2025 = {
        "Persen_Awal": row_2025["Persen_Lumpur"],
        "Delta_Lalu": row_2025["Persen_Lumpur"] - row_2024["Persen_Lumpur"],
        "NDVI": row_2025["NDVI"],
        "NDWI": row_2025["NDWI"],
        "S1_VH": row_2025["S1_VH"],
        "S1_VV": row_2025["S1_VV"],
    }

    pct_rf_2026 = rf_full.prediksi(fitur_2025)
    pct_rl_2026 = rl_full.prediksi(fitur_2025["Persen_Awal"])

    luas_2025 = float(row_2025["Luas_Lumpur_ha"])
    luas_rf_2026 = pct_rf_2026 * luas_aoi
    luas_rl_2026 = pct_rl_2026 * luas_aoi

    spasial = ekstrak_skor_spasial(dataset, folder_s2, file_aoi)
    mask_rf_2026 = buat_prediksi_spasial(
        luas_rf_2026, spasial["valid"], spasial["skor"], spasial["luas_piksel"]
    )
    mask_rl_2026 = buat_prediksi_spasial(
        luas_rl_2026, spasial["valid"], spasial["skor"], spasial["luas_piksel"]
    )

    gdf_rf_2026 = ubah_ke_peta(mask_rf_2026, dataset.transform)
    gdf_rl_2026 = ubah_ke_peta(mask_rl_2026, dataset.transform)

    hist_gdf = {}
    for th in dataset.daftar_tahun:
        m_th = ekstrak_mask_historis(dataset, folder_s2, th)
        hist_gdf[int(th)] = ubah_ke_peta(m_th, dataset.transform)

    df_hist = df_tahunan.copy()
    df_hist["Delta_ha"] = df_hist["Luas_Lumpur_ha"].diff().fillna(0.0)
    df_hist["Coverage_AOI_pct"] = df_hist["Persen_Lumpur"] * 100.0
    df_hist["Status_Perubahan"] = np.where(
        df_hist["Delta_ha"] > 1.0,
        "Ekspansi",
        np.where(df_hist["Delta_ha"] < -1.0, "Penyusutan", "Stabil"),
    )

    return {
        "luas_aoi_ha": luas_aoi,
        "aoi_gdf": spasial["aoi"],
        "pusat": spasial["pusat"],
        "df_hist": df_hist,
        "df_eval": df_eval,
        "metrics_rf": metrics_rf,
        "metrics_rl": metrics_rl,
        "luas_2025": luas_2025,
        "pred_rf_2026": {
            "area_ha": luas_rf_2026,
            "delta_ha": luas_rf_2026 - luas_2025,
            "coverage_pct": pct_rf_2026 * 100.0,
        },
        "pred_rl_2026": {
            "area_ha": luas_rl_2026,
            "delta_ha": luas_rl_2026 - luas_2025,
            "coverage_pct": pct_rl_2026 * 100.0,
        },
        "gdf_rf_2026": gdf_rf_2026,
        "gdf_rl_2026": gdf_rl_2026,
        "hist_gdf": hist_gdf,
        "available_years": [int(t) for t in dataset.daftar_tahun],
    }


data = muat_dan_latih_semua()
luas_aoi_ha = data["luas_aoi_ha"]
aoi_gdf = data["aoi_gdf"]
pusat = data["pusat"]
df_hist = data["df_hist"]
df_eval = data["df_eval"]
metrics_rf = data["metrics_rf"]
metrics_rl = data["metrics_rl"]
luas_2025 = data["luas_2025"]
pred_rf_2026 = data["pred_rf_2026"]
pred_rl_2026 = data["pred_rl_2026"]
gdf_rf_2026 = data["gdf_rf_2026"]
gdf_rl_2026 = data["gdf_rl_2026"]
hist_gdf = data["hist_gdf"]
available_years = data["available_years"]

if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"

if "selected_model" not in st.session_state:
    st.session_state.selected_model = "Random Forest"

with st.sidebar:
    st.markdown(
        """
<div style="padding: 8px 4px 14px 4px; border-bottom: 1px solid rgba(179,138,74,0.3); margin-bottom: 14px;">
<div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 2px; color: #D8C5A5;">GEOSPATIAL OBSERVATORY</div>
<div style="font-family: 'Cinzel', serif; font-size: 1.55rem; font-weight: 800; color: #FFFCF6; letter-spacing: 1.5px; margin-top: 2px;">CHIZORA</div>
<div style="font-size: 0.78rem; color: #D8CEBE; margin-top: 2px;">Porong Mudflow Monitoring &amp; 2026 Spatial Forecast</div>
</div>
""",
        unsafe_allow_html=True,
    )

    nav_items = [
        ("Overview", "01  Overview"),
        ("Geospatial Map", "02  Geospatial Map"),
        ("Model Evaluation", "03  Model Evaluation"),
        ("Data & Report", "04  Data & Report"),
    ]

    for page_key, page_label in nav_items:
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if st.button(page_label, key=f"nav_{page_key}", use_container_width=True, type=btn_type):
            st.session_state.active_page = page_key
            st.rerun()

    st.markdown("<hr style='border-color: rgba(179,138,74,0.25); margin: 1.1rem 0;'>", unsafe_allow_html=True)

    active_pred_area = (
        pred_rf_2026["area_ha"]
        if st.session_state.selected_model == "Random Forest"
        else pred_rl_2026["area_ha"]
    )
    active_model_short = (
        "Random Forest"
        if st.session_state.selected_model == "Random Forest"
        else "RL (Q-Learning)"
    )

    st.markdown(
        f"""
<div style="background: rgba(255,252,246,0.06); border: 1px solid rgba(179,138,74,0.35); border-radius: 12px; padding: 12px 14px;">
<div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 1.5px; color: #D8C5A5;">ACTIVE TELEMETRY</div>
<div style="font-size: 1.05rem; font-weight: 800; color: #FFFCF6; margin-top: 3px;">AOI: {luas_aoi_ha:.2f} ha</div>
<div style="font-size: 0.78rem; color: #D8CEBE; margin-top: 4px;">
Model: <b>{active_model_short}</b><br>
Est. 2026: <b>{active_pred_area:.2f} ha</b>
</div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_overview():
    lapindo_mud_svg = """
<svg width="245" height="135" viewBox="0 0 245 135" fill="none" xmlns="http://www.w3.org/2000/svg">
<defs>
  <linearGradient id="embankmentBase" x1="122" y1="68" x2="122" y2="135" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="#6B4D38"/>
    <stop offset="55%" stop-color="#4F3829"/>
    <stop offset="100%" stop-color="#38291F"/>
  </linearGradient>
  <linearGradient id="mudOverflowGrad" x1="122" y1="66" x2="122" y2="135" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="#9A7138"/>
    <stop offset="45%" stop-color="#755338"/>
    <stop offset="100%" stop-color="#493527"/>
  </linearGradient>
</defs>

<g class="steam-a">
  <circle cx="108" cy="48" r="8" fill="#D8C5A5" opacity="0.45"/>
  <circle cx="122" cy="40" r="10" fill="#E6D7BE" opacity="0.4"/>
</g>
<g class="steam-b">
  <circle cx="136" cy="46" r="8.5" fill="#D8C5A5" opacity="0.42"/>
  <circle cx="116" cy="34" r="7" fill="#E6D7BE" opacity="0.35"/>
</g>

<path d="M8 135 C 32 112, 60 76, 86 72 L 158 72 C 184 76, 212 112, 236 135 Z" fill="url(#embankmentBase)"/>

<g class="mud-cascade">
  <path d="M82 72 C 58 84, 34 110, 6 135 L 238 135 C 210 110, 186 84, 162 72 Z" fill="url(#mudOverflowGrad)" opacity="0.95"/>
  <path d="M92 74 C 76 92, 60 114, 42 135 L 78 135 C 90 114, 98 92, 106 74 Z" fill="#8C6746" opacity="0.65"/>
  <path d="M114 75 C 110 94, 106 114, 102 135 L 142 135 C 138 114, 134 94, 130 75 Z" fill="#8C6746" opacity="0.72"/>
  <path d="M138 74 C 146 92, 154 114, 166 135 L 202 135 C 184 114, 168 92, 152 74 Z" fill="#8C6746" opacity="0.65"/>
</g>

<g class="crater-swell">
  <ellipse cx="122" cy="72" rx="40" ry="9" fill="#8C6746" stroke="#38291F" stroke-width="1.5"/>
  <ellipse cx="122" cy="72" rx="28" ry="5.5" fill="#5D4230"/>
  <ellipse cx="122" cy="71" rx="16" ry="3.5" fill="#9A7138"/>
</g>

<path class="flow-streak" d="M94 77 C 76 94, 58 114, 34 132" stroke="#D8C5A5" stroke-width="2.2" stroke-linecap="round" opacity="0.75"/>
<path class="flow-streak-fast" d="M112 79 C 106 98, 98 116, 88 133" stroke="#E8D8BC" stroke-width="2.5" stroke-linecap="round" opacity="0.82"/>
<path class="flow-streak" d="M122 80 C 122 98, 122 116, 122 134" stroke="#D8C5A5" stroke-width="2.4" stroke-linecap="round" opacity="0.78"/>
<path class="flow-streak-fast" d="M132 79 C 138 98, 146 116, 156 133" stroke="#E8D8BC" stroke-width="2.5" stroke-linecap="round" opacity="0.82"/>
<path class="flow-streak" d="M150 77 C 168 94, 186 114, 210 132" stroke="#D8C5A5" stroke-width="2.2" stroke-linecap="round" opacity="0.75"/>

<ellipse class="bubble-a" cx="72" cy="116" rx="5.5" ry="2.4" fill="#B38A4A"/>
<ellipse class="bubble-b" cx="122" cy="112" rx="6" ry="2.5" fill="#B38A4A"/>
<ellipse class="bubble-a" cx="172" cy="116" rx="5.5" ry="2.4" fill="#B38A4A"/>
</svg>
"""

    st.markdown(
        f"""
<div class="lapindo-hero-card">
<div style="position:relative; z-index:4;">
<div class="hero-kicker">🛰️ SATELLITE OBSERVATION &amp; SPATIAL MODELING</div>
<h1 class="hero-title">CHIZORA</h1>
<div style="font-family:'JetBrains Mono',monospace; font-size:0.86rem; font-weight:700; color:#9A7138; letter-spacing:2px; margin-top:4px;">GEOSPATIAL INTELLIGENCE</div>
<div class="hero-subtitle">Prediksi Persebaran Lumpur Lapindo</div>
<div class="hero-meta-strip">
<span class="hero-pill">📍 Porong, Sidoarjo, Jawa Timur</span>
<span class="hero-pill">🧭 7°32'S 112°42'E</span>
<span class="hero-pill">🌐 CRS UTM 49S / WGS84</span>
</div>
</div>

<div class="lapindo-crater-inside">
{lapindo_mud_svg}
</div>

<svg class="lapindo-floor-melt" viewBox="0 0 1200 36" preserveAspectRatio="none">
<g class="mud-rush-back">
  <path d="M0,36 L0,14 C50,6 110,20 160,13 C210,6 270,20 320,13 C370,6 430,20 480,13 C530,6 590,20 640,13 C690,6 750,20 800,13 C850,6 910,20 960,13 C1010,6 1070,20 1120,13 C1170,6 1230,20 1280,13 C1330,6 1390,20 1440,13 L1440,36 Z" fill="#6B4D38" opacity="0.82"/>
</g>
<g class="mud-rush-front">
  <path d="M0,36 L0,20 C40,27 80,13 120,20 C160,27 200,13 240,20 C280,27 320,13 360,20 C400,27 440,13 480,20 C520,27 560,13 600,20 C640,27 680,13 720,20 C760,27 800,13 840,20 C880,27 920,13 960,20 C1000,27 1040,13 1080,20 C1120,27 1160,13 1200,20 C1240,27 1280,13 1320,20 C1360,27 1400,13 1440,20 L1440,36 Z" fill="#493527"/>
  <path d="M20,27 Q90,21 160,27 T300,27 T440,27 T580,27 T720,27 T860,27 T1000,27 T1140,27 T1280,27 T1420,27" stroke="#9A7138" stroke-width="2" fill="none" opacity="0.65"/>
</g>
</svg>
</div>
""",
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (
            "01 TEMPORAL ARCHIVE",
            "HISTORICAL DATA",
            "2015–2025",
            "Serial observasi tahunan (11 tahun data)",
        ),
        (
            "02 AOI BOUNDARY",
            "STUDY AREA",
            f"{luas_aoi_ha:.2f} ha",
            "Luas poligon AOI aktual (AOI_Lapindo.geojson)",
        ),
        (
            "03 MULTI-SENSOR FUSION",
            "SATELLITE IMAGERY",
            "Sentinel-1 & 2",
            "SAR (VV, VH) & Multispektral (NDVI, NDWI)",
        ),
        (
            "04 FORECAST HORIZON",
            "PREDICTION TARGET",
            "2026",
            f"Baseline lumpur 2025: {luas_2025:.2f} ha",
        ),
    ]

    for col, (idx_tag, lbl, val, sub) in zip([c1, c2, c3, c4], cards):
        with col:
            st.markdown(
                f"""
<div class="metric-card" style="min-height: 158px; display: flex; flex-direction: column; justify-content: space-between;">
<div class="metric-corner-tr"></div>
<div>
<div class="metric-idx">{idx_tag}</div>
<div class="metric-label">{lbl}</div>
<div class="metric-value" style="font-size: 1.48rem; white-space: nowrap;">{val}</div>
</div>
<div class="metric-foot">{sub}</div>
</div>
""",
                unsafe_allow_html=True,
            )

    st.markdown(
        """
<div class="section-header-box">
<div class="section-kicker">SPATIAL FORECAST ENGINE</div>
<div class="section-title">Mud Flow Prediction</div>
</div>
""",
        unsafe_allow_html=True,
    )

    m_col1, m_col2 = st.columns(2)
    is_rf = st.session_state.selected_model == "Random Forest"

    with m_col1:
        sel_cls = "selected" if is_rf else ""
        badge = '<span class="badge-selected">SELECTED MODEL</span>' if is_rf else '<span class="badge-standby">ENSEMBLE REGRESSOR</span>'
        st.markdown(
            f"""
<div class="model-card {sel_cls}" style="min-height: 175px; display: flex; flex-direction: column; justify-content: space-between;">
<div>
{badge}
<div style="font-size:1.25rem; font-weight:800; color:#38291F; margin-top:10px;">Random Forest</div>
<div style="font-family:'JetBrains Mono',monospace; font-size:0.78rem; color:#9A7138; margin-bottom:8px;">Spatial-Temporal Ensemble Regressor</div>
</div>
<div style="font-size:0.88rem; color:#493527; line-height:1.5;">
Memodelkan perubahan luasan lumpur berbasis fitur spektral (NDVI, NDWI, VV, VH), jarak spasial dari tanggul aktif, dan histori tahunan.
</div>
</div>
""",
            unsafe_allow_html=True,
        )
        if st.button(
            "✓ Random Forest Aktif" if is_rf else "Pilih Random Forest",
            key="btn_select_rf",
            use_container_width=True,
            type="primary" if is_rf else "secondary",
        ):
            st.session_state.selected_model = "Random Forest"
            st.rerun()

    with m_col2:
        sel_cls = "selected" if not is_rf else ""
        badge = '<span class="badge-selected">SELECTED MODEL</span>' if not is_rf else '<span class="badge-standby">ADAPTIVE POLICY AGENT</span>'
        st.markdown(
            f"""
<div class="model-card {sel_cls}" style="min-height: 175px; display: flex; flex-direction: column; justify-content: space-between;">
<div>
{badge}
<div style="font-size:1.25rem; font-weight:800; color:#38291F; margin-top:10px;">Reinforcement Learning</div>
<div style="font-family:'JetBrains Mono',monospace; font-size:0.78rem; color:#9A7138; margin-bottom:8px;">Tabular Q-Learning Expansion Policy</div>
</div>
<div style="font-size:0.88rem; color:#493527; line-height:1.5;">
Mengoptimalkan kebijakan pertumbuhan spasial tahunan berdasarkan tingkat saturasi tanggul dan dinamika perubahan luasan historis.
</div>
</div>
""",
            unsafe_allow_html=True,
        )
        if st.button(
            "✓ Reinforcement Learning Aktif" if not is_rf else "Pilih Reinforcement Learning",
            key="btn_select_rl",
            use_container_width=True,
            type="primary" if not is_rf else "secondary",
        ):
            st.session_state.selected_model = "Reinforcement Learning"
            st.rerun()

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    active_model = st.session_state.selected_model
    pred_res = pred_rf_2026 if active_model == "Random Forest" else pred_rl_2026
    eval_res = metrics_rf if active_model == "Random Forest" else metrics_rl
    delta_val = pred_res["delta_ha"]
    delta_sign = "+" if delta_val >= 0 else ""
    trend_label = "Ekspansi Area" if delta_val > 0 else ("Penyusutan Area" if delta_val < 0 else "Stabil")

    st.markdown(
        f"""
<div style="position:relative; overflow:hidden; background:linear-gradient(135deg, #38291F 0%, #493527 52%, #2F2118 100%); border:1.5px solid #B38A4A; border-radius:16px; padding:22px 26px; color:#FFFCF6; box-shadow:0 14px 32px rgba(56,41,31,0.18);">
<div style="position:absolute; top:0; left:0; right:0; height:3px; background:linear-gradient(90deg, #9A7138, #F5E6C8, #B38A4A);"></div>
<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:18px;">
<div>
<div style="display:inline-flex; align-items:center; gap:8px; background:rgba(179,138,74,0.18); border:1px solid rgba(179,138,74,0.5); padding:4px 12px; border-radius:999px; margin-bottom:8px;">
<span style="width:7px; height:7px; border-radius:50%; background:#E5B567; display:inline-block;"></span>
<span style="font-family:'JetBrains Mono',monospace; font-size:10.5px; letter-spacing:1.4px; color:#F5E6C8; font-weight:700;">HASIL DETEKSI &amp; PROYEKSI SPASIAL 2026</span>
</div>
<div style="font-size:0.9rem; color:#D8C5A5; font-weight:600;">Algoritma Aktif: <span style="color:#FFFCF6; font-weight:700;">{active_model}</span></div>
<div style="display:flex; align-items:baseline; gap:10px; margin-top:4px;">
<span style="font-size:2.35rem; font-weight:800; color:#FFFCF6; letter-spacing:-0.5px; line-height:1.1;">{pred_res['area_ha']:.2f}</span>
<span style="font-size:1.05rem; font-weight:700; color:#D8C5A5;">hektar (ha)</span>
</div>
</div>
<div style="display:grid; grid-template-columns:repeat(3, minmax(135px, 1fr)); gap:12px; flex:1; max-width:520px;">
<div style="background:rgba(255,252,246,0.07); border:1px solid rgba(179,138,74,0.35); border-radius:12px; padding:12px 14px;">
<div style="font-family:'JetBrains Mono',monospace; font-size:10px; color:#D8C5A5; letter-spacing:1px;">PERUBAHAN (VS 2025)</div>
<div style="font-size:1.25rem; font-weight:800; color:#F5E6C8; margin-top:4px;">{delta_sign}{delta_val:.2f} ha</div>
<div style="font-size:11px; color:#CBB99D; margin-top:2px;">{trend_label}</div>
</div>
<div style="background:rgba(255,252,246,0.07); border:1px solid rgba(179,138,74,0.35); border-radius:12px; padding:12px 14px;">
<div style="font-family:'JetBrains Mono',monospace; font-size:10px; color:#D8C5A5; letter-spacing:1px;">CAKUPAN WILAYAH AOI</div>
<div style="font-size:1.25rem; font-weight:800; color:#F5E6C8; margin-top:4px;">{pred_res['coverage_pct']:.2f}%</div>
<div style="font-size:11px; color:#CBB99D; margin-top:2px;">Dari total {luas_aoi_ha:.2f} ha</div>
</div>
<div style="background:rgba(255,252,246,0.07); border:1px solid rgba(179,138,74,0.35); border-radius:12px; padding:12px 14px;">
<div style="font-family:'JetBrains Mono',monospace; font-size:10px; color:#D8C5A5; letter-spacing:1px;">WAKTU KOMPUTASI</div>
<div style="font-size:1.25rem; font-weight:800; color:#F5E6C8; margin-top:4px;">{eval_res['Runtime_s']:.3f} s</div>
<div style="font-size:11px; color:#CBB99D; margin-top:2px;">Status: Converged</div>
</div>
</div>
</div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    if st.button("🗺️  Buka Peta Persebaran Spasial 2026 →", key="goto_map_cta"):
        st.session_state.active_page = "Geospatial Map"
        st.rerun()


def render_geospatial_map():
    st.markdown(
        """
<div class="section-header-box" style="margin-top:0;">
<div class="section-kicker">CARTOGRAPHIC VIEWPORT</div>
<div class="section-title">Geospatial Map — Persebaran Lumpur Porong</div>
</div>
""",
        unsafe_allow_html=True,
    )

    ctrl1, ctrl2 = st.columns(2)

    with ctrl1:
        model_choice = st.selectbox(
            "1. Pilih Model",
            ["Random Forest", "Reinforcement Learning (Q-Learning)"],
            index=0 if st.session_state.selected_model == "Random Forest" else 1,
        )
        st.session_state.selected_model = (
            "Random Forest" if model_choice == "Random Forest" else "Reinforcement Learning"
        )

    year_options = ["2026 (Prediksi)"] + [str(y) for y in sorted(available_years, reverse=True)]
    with ctrl2:
        selected_year_label = st.selectbox(
            "2. Pilih Tahun",
            year_options,
            index=0,
        )

    if selected_year_label == "2026 (Prediksi)":
        if model_choice == "Random Forest":
            zona_aktif = gdf_rf_2026
            judul_aktif = "Prediksi Random Forest (2026)"
            warna_aktif = "#C85A32"
            luas_aktif = pred_rf_2026["area_ha"]
            cakupan_aktif = pred_rf_2026["coverage_pct"]
            badge_tahun = "2026 (Prediksi)"
        else:
            zona_aktif = gdf_rl_2026
            judul_aktif = "Prediksi Reinforcement Learning (2026)"
            warna_aktif = "#B38A4A"
            luas_aktif = pred_rl_2026["area_ha"]
            cakupan_aktif = pred_rl_2026["coverage_pct"]
            badge_tahun = "2026 (Prediksi)"
    else:
        yr_int = int(selected_year_label)
        zona_aktif = hist_gdf[yr_int]
        judul_aktif = f"Observasi Historis ({yr_int})"
        warna_aktif = "#3A6B7E"
        luas_aktif = float(df_hist.loc[df_hist["Tahun"] == yr_int, "Luas_Lumpur_ha"].values[0])
        cakupan_aktif = (luas_aktif / luas_aoi_ha) * 100.0
        badge_tahun = f"{yr_int} (Observasi)"

    map_col, panel_col = st.columns([2.6, 1.0])

    with map_col:
        fmap = buat_peta_folium(
            aoi=aoi_gdf,
            pusat=pusat,
            zona_utama=zona_aktif,
            judul_utama=judul_aktif,
            warna_utama=warna_aktif,
            luas_utama=luas_aktif,
            luas_2025=luas_2025,
        )
        st_folium(fmap, height=560, use_container_width=True, returned_objects=[])

    with panel_col:
        panel_html = f"""
<div class="map-side-panel">
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
<span style="font-family:'JetBrains Mono',monospace; font-size:11px; font-weight:700; letter-spacing:1.5px; color:#9A7138;">SPATIAL TELEMETRY</span>
<svg width="26" height="26" viewBox="0 0 36 36" fill="none">
<circle cx="18" cy="18" r="16" stroke="#9A7138" stroke-width="1.2"/>
<polygon points="18,4 21,18 18,15 15,18" fill="#B84A27"/>
<polygon points="18,32 21,18 18,21 15,18" fill="#6E5D4F"/>
</svg>
</div>
<div style="background:#F5F1E8; border-radius:10px; padding:12px; border:1px solid rgba(154,113,56,0.25); margin-bottom:14px;">
<div style="font-size:11px; color:#6E5D4F; text-transform:uppercase; letter-spacing:0.08em;">Layer Aktif</div>
<div style="font-size:13.5px; font-weight:700; color:#2C221A; margin-top:2px;">{judul_aktif}</div>
<div style="margin-top:6px;">
<span style="background:#38291F; color:#F5E6C8; padding:2px 9px; border-radius:999px; font-size:11px; font-family:'JetBrains Mono',monospace;">{badge_tahun}</span>
</div>
</div>
<div style="background:linear-gradient(135deg,#38291F,#4E392B); color:#FFFCF6; border-radius:12px; padding:14px; margin-bottom:14px;">
<div style="font-size:11px; color:#D8C39E; letter-spacing:0.08em; text-transform:uppercase;">Luas Genangan Lumpur</div>
<div style="font-size:1.85rem; font-weight:800; color:#F5E6C8; line-height:1.15; margin-top:4px;">{luas_aktif:.2f} ha</div>
<div style="font-size:12px; color:#D8CEBE; margin-top:4px;">Cakupan AOI: <b>{cakupan_aktif:.2f}%</b> dari {luas_aoi_ha:.2f} ha</div>
</div>
<div style="border-top:1px solid rgba(154,113,56,0.25); padding-top:12px; margin-bottom:14px;">
<div style="font-family:'JetBrains Mono',monospace; font-size:11px; color:#9A7138; letter-spacing:0.08em; margin-bottom:8px;">LEGENDA PETA</div>
<div style="display:flex; align-items:center; gap:8px; margin-bottom:7px;">
<span style="width:14px; height:14px; border-radius:3px; background:{warna_aktif}; display:inline-block; border:1px solid #2C221A;"></span>
<span style="font-size:12.5px; color:#2C221A;">{judul_aktif}</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
<span style="width:14px; height:14px; border-radius:3px; border:2px dashed #B84A27; display:inline-block;"></span>
<span style="font-size:12.5px; color:#2C221A;">Batas Wilayah AOI Porong</span>
</div>
</div>
<div style="background:#F5F1E8; border-radius:10px; padding:11px; font-family:'JetBrains Mono',monospace; font-size:11.5px; color:#4A3B30;">
<div style="font-weight:700; color:#2C221A; margin-bottom:4px;">KOORDINAT PUSAT AOI</div>
<div>Lat : {pusat.y:.6f}° S</div>
<div>Lon : {pusat.x:.6f}° E</div>
<div style="color:#9A7138; margin-top:4px;">Basemap: Esri World Imagery</div>
</div>
</div>
"""
        st.markdown(panel_html, unsafe_allow_html=True)


def render_model_evaluation():
    st.markdown(
        """
<div class="section-header-box" style="margin-top:0;">
<div class="section-kicker">EMPIRICAL VALIDATION METRICS</div>
<div class="section-title">Model Evaluation — Random Forest vs Reinforcement Learning</div>
</div>
""",
        unsafe_allow_html=True,
    )

    table_html = f"""
<div class="chizora-table-wrap">
<table class="chizora-table">
<thead>
<tr>
<th>Algoritma Model</th>
<th>MAE (ha)</th>
<th>RMSE (ha)</th>
<th>R² Score</th>
<th>Recall</th>
<th>F1-Score</th>
<th>Waktu Komputasi</th>
</tr>
</thead>
<tbody>
<tr>
<td><b>Random Forest</b></td>
<td>{metrics_rf['MAE']:.4f} ha</td>
<td>{metrics_rf['RMSE']:.4f} ha</td>
<td>{metrics_rf['R2']:.4f}</td>
<td>{metrics_rf['Recall']:.4f}</td>
<td>{metrics_rf['F1']:.4f}</td>
<td style="font-family:'JetBrains Mono',monospace; color:#9A7138; font-weight:700;">{metrics_rf['Runtime_s']:.4f} s</td>
</tr>
<tr>
<td><b>Reinforcement Learning (Q-Learning)</b></td>
<td>{metrics_rl['MAE']:.4f} ha</td>
<td>{metrics_rl['RMSE']:.4f} ha</td>
<td>{metrics_rl['R2']:.4f}</td>
<td>{metrics_rl['Recall']:.4f}</td>
<td>{metrics_rl['F1']:.4f}</td>
<td style="font-family:'JetBrains Mono',monospace; color:#9A7138; font-weight:700;">{metrics_rl['Runtime_s']:.4f} s</td>
</tr>
</tbody>
</table>
</div>
"""
    st.markdown(table_html, unsafe_allow_html=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    g1, g2 = st.columns([1.45, 1.0])

    with g1:
        fig_line = go.Figure()
        fig_line.add_trace(
            go.Scatter(
                x=df_eval["Year"],
                y=df_eval["Actual_ha"],
                mode="lines+markers",
                name="Observasi Aktual",
                line=dict(color="#2C221A", width=3),
                marker=dict(size=9, color="#2C221A"),
            )
        )
        fig_line.add_trace(
            go.Scatter(
                x=df_eval["Year"],
                y=df_eval["RF_Pred_ha"],
                mode="lines+markers",
                name="Random Forest",
                line=dict(color="#B84A27", width=2.5, dash="dash"),
                marker=dict(size=8, color="#B84A27"),
            )
        )
        fig_line.add_trace(
            go.Scatter(
                x=df_eval["Year"],
                y=df_eval["RL_Pred_ha"],
                mode="lines+markers",
                name="Reinforcement Learning",
                line=dict(color="#9A7138", width=2.5, dash="dot"),
                marker=dict(size=8, color="#9A7138"),
            )
        )

        fig_line.update_layout(
            title=dict(
                text="Perbandingan Luas Aktual vs Prediksi (2019–2025)",
                font=dict(family="Plus Jakarta Sans", size=15, color="#2C221A"),
            ),
            paper_bgcolor="#FFFCF6",
            plot_bgcolor="#F5F1E8",
            font=dict(family="Plus Jakarta Sans", color="#2C221A"),
            xaxis=dict(title="Tahun", dtick=1, gridcolor="rgba(154,113,56,0.18)"),
            yaxis=dict(title="Luas Lumpur (ha)", gridcolor="rgba(154,113,56,0.18)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=45, r=25, t=60, b=45),
            height=380,
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with g2:
        max_err = max(metrics_rf["RMSE"], metrics_rl["RMSE"])
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                name="Random Forest",
                x=["MAE (ha)", "RMSE (ha)"],
                y=[metrics_rf["MAE"], metrics_rf["RMSE"]],
                marker_color="#B84A27",
                text=[f"{metrics_rf['MAE']:.2f}", f"{metrics_rf['RMSE']:.2f}"],
                textposition="outside",
            )
        )
        fig_bar.add_trace(
            go.Bar(
                name="Reinforcement Learning",
                x=["MAE (ha)", "RMSE (ha)"],
                y=[metrics_rl["MAE"], metrics_rl["RMSE"]],
                marker_color="#38291F",
                text=[f"{metrics_rl['MAE']:.2f}", f"{metrics_rl['RMSE']:.2f}"],
                textposition="outside",
            )
        )

        fig_bar.update_layout(
            title=dict(
                text="Perbandingan Galat Prediksi (MAE & RMSE)",
                font=dict(family="Plus Jakarta Sans", size=15, color="#2C221A"),
            ),
            barmode="group",
            paper_bgcolor="#FFFCF6",
            plot_bgcolor="#F5F1E8",
            font=dict(family="Plus Jakarta Sans", color="#2C221A"),
            yaxis=dict(
                title="Hektar (ha)",
                gridcolor="rgba(154,113,56,0.18)",
                range=[0, max(60, max_err * 1.18)],
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=45, r=20, t=60, b=45),
            height=380,
        )
        st.plotly_chart(fig_bar, use_container_width=True)


def render_data_and_report():
    st.markdown(
        """
<div class="section-header-box" style="margin-top:0;">
<div class="section-kicker">OBSERVATION ARCHIVE &amp; EXPORT</div>
<div class="section-title">Data &amp; Report — Inventaris Observasi &amp; Ekspor Geospasial</div>
</div>
""",
        unsafe_allow_html=True,
    )

    f1, f2, f3 = st.columns([1.2, 1.2, 1.0])
    min_yr, max_yr = int(df_hist["Tahun"].min()), int(df_hist["Tahun"].max())

    with f1:
        year_range = st.slider(
            "Filter Rentang Tahun Observasi",
            min_value=min_yr,
            max_value=max_yr,
            value=(min_yr, max_yr),
        )

    with f2:
        search_txt = st.text_input(
            "Pencarian Tahun / Keterangan",
            placeholder="Contoh: 2024 atau Ekspansi...",
        )

    with f3:
        min_area_filter = st.number_input(
            "Luas Minimum (ha)",
            min_value=0.0,
            max_value=float(luas_aoi_ha),
            value=0.0,
            step=10.0,
        )

    filtered_df = df_hist[
        (df_hist["Tahun"] >= year_range[0])
        & (df_hist["Tahun"] <= year_range[1])
        & (df_hist["Luas_Lumpur_ha"] >= min_area_filter)
    ].copy()

    if search_txt.strip():
        q = search_txt.strip().lower()
        filtered_df = filtered_df[
            filtered_df["Tahun"].astype(str).str.contains(q)
            | filtered_df["Status_Perubahan"].str.lower().str.contains(q)
        ]

    st.dataframe(
        filtered_df[
            [
                "Tahun",
                "Luas_Lumpur_ha",
                "Delta_ha",
                "Coverage_AOI_pct",
                "NDVI",
                "NDWI",
                "S1_VV",
                "S1_VH",
                "Status_Perubahan",
            ]
        ].rename(
            columns={
                "Luas_Lumpur_ha": "Luas Lumpur (ha)",
                "Delta_ha": "Perubahan Tahunan (ha)",
                "Coverage_AOI_pct": "Cakupan AOI (%)",
                "NDVI": "Rerata NDVI",
                "NDWI": "Rerata NDWI",
                "S1_VV": "SAR VV (dB)",
                "S1_VH": "SAR VH (dB)",
                "Status_Perubahan": "Status Dinamika",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    st.markdown(
        """
<div class="section-header-box">
<div class="section-kicker">EXPORT DELIVERABLES</div>
<div class="section-title">Unduh Laporan &amp; Layer Prediksi 2026</div>
</div>
""",
        unsafe_allow_html=True,
    )

    d1, d2, d3 = st.columns(3)

    with d1:
        csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📄  Download Tabel Observasi (CSV)",
            data=csv_bytes,
            file_name="CHIZORA_Observasi_Lumpur_Porong.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with d2:
        rf_gj_str = gdf_rf_2026.to_json() if gdf_rf_2026 is not None else "{}"
        st.download_button(
            label="🗺️  Download Prediksi RF 2026 (GeoJSON)",
            data=rf_gj_str,
            file_name="CHIZORA_Prediksi_2026_RandomForest.geojson",
            mime="application/geo+json",
            use_container_width=True,
        )

    with d3:
        rl_gj_str = gdf_rl_2026.to_json() if gdf_rl_2026 is not None else "{}"
        st.download_button(
            label="🗺️  Download Prediksi RL 2026 (GeoJSON)",
            data=rl_gj_str,
            file_name="CHIZORA_Prediksi_2026_ReinforcementLearning.geojson",
            mime="application/geo+json",
            use_container_width=True,
        )


if st.session_state.active_page == "Overview":
    render_overview()
elif st.session_state.active_page == "Geospatial Map":
    render_geospatial_map()
elif st.session_state.active_page == "Model Evaluation":
    render_model_evaluation()
elif st.session_state.active_page == "Data & Report":
    render_data_and_report()s